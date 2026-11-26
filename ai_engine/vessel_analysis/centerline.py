"""
AI Engine: Vessel Structure & Centerline Analysis Module
Performs skeletonization, path-ordered centerline extraction and lumen diameter profiling.

The skeleton is decomposed into ordered vessel segments (longest path first, then branches).
Ordering along the vessel is required for the rolling reference diameter in the stenosis
engine to be meaningful; sorting by image coordinates mixes unrelated vessel parts.
"""

from typing import List, Dict, Any, Tuple
import numpy as np
from scipy import ndimage
from skimage.morphology import skeletonize
import networkx as nx
from backend.app.core.logger import logger

MAX_SEGMENTS = 64


class VesselAnalyzer:
    """Extracts centerline trajectories, detects bifurcations, and calculates lumen diameters."""

    @staticmethod
    def extract_skeleton(binary_mask: np.ndarray) -> np.ndarray:
        """Computes topological 1-pixel wide medial skeleton from binary lumen mask."""
        skeleton = skeletonize(binary_mask > 0.5)
        return skeleton.astype(np.uint8)

    @staticmethod
    def compute_distance_transform(binary_mask: np.ndarray, pixel_spacing: Tuple[float, float] = (1.0, 1.0)) -> np.ndarray:
        """
        Computes Euclidean Distance Transform (EDT).
        At each lumen pixel, value is the shortest distance to the vessel wall in millimeters.
        """
        dist_voxels = ndimage.distance_transform_edt(binary_mask > 0.5)
        avg_spacing = (pixel_spacing[0] + pixel_spacing[1]) / 2.0
        return dist_voxels * avg_spacing

    @staticmethod
    def _build_graph(skeleton: np.ndarray, dist_map: np.ndarray) -> nx.Graph:
        coords = [(int(y), int(x)) for y, x in np.argwhere(skeleton > 0)]
        coord_set = set(coords)
        graph = nx.Graph()
        for y, x in coords:
            radius_mm = float(dist_map[y, x])
            graph.add_node((y, x), radius_mm=radius_mm, diameter_mm=radius_mm * 2.0)
        for y, x in coords:
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if dy == 0 and dx == 0:
                        continue
                    neighbor = (y + dy, x + dx)
                    if neighbor in coord_set and not graph.has_edge((y, x), neighbor):
                        graph.add_edge((y, x), neighbor, weight=float(np.hypot(dy, dx)))
        return graph

    @staticmethod
    def _find_junctions(graph: nx.Graph, clear_radius: int = 3, min_branch_points: int = 4) -> List[Tuple[int, int]]:
        """
        Finds true bifurcations.

        Pixels with degree >= 3 also occur on diagonal staircases of an 8-connected skeleton,
        so raw degree over-reports. For each cluster of such pixels, the surrounding area is
        cut out and the number of separate branches leaving it is counted; three or more
        branches of at least `min_branch_points` pixels make a real junction.
        """
        candidates = {node for node in graph.nodes if graph.degree(node) >= 3}
        if not candidates:
            return []
        junctions: List[Tuple[int, int]] = []
        for cluster in nx.connected_components(graph.subgraph(candidates)):
            area = set(cluster)
            for node in cluster:
                area.update(nx.single_source_shortest_path_length(graph, node, cutoff=clear_radius))
            border = {nb for node in area for nb in graph[node] if nb not in area}
            rest = graph.subgraph(set(graph.nodes) - area)
            branches = sum(
                1 for comp in nx.connected_components(rest)
                if len(comp) >= min_branch_points and comp & border
            )
            if branches >= 3:
                junctions.append(sorted(cluster)[len(cluster) // 2])
        return junctions

    @staticmethod
    def _farthest(graph: nx.Graph, source: Tuple[int, int]) -> Tuple[int, int]:
        lengths = nx.single_source_shortest_path_length(graph, source)
        return max(lengths, key=lengths.get)

    @classmethod
    def _decompose_into_paths(cls, graph: nx.Graph, min_points: int) -> List[List[Tuple[int, int]]]:
        """Repeatedly extracts the longest path from the largest remaining component."""
        remaining = graph.copy()
        paths: List[List[Tuple[int, int]]] = []
        while remaining.number_of_nodes() and len(paths) < MAX_SEGMENTS:
            component = max(nx.connected_components(remaining), key=len)
            if len(component) < min_points:
                break
            sub = remaining.subgraph(component)
            end_a = cls._farthest(sub, next(iter(component)))
            end_b = cls._farthest(sub, end_a)
            path = nx.shortest_path(sub, end_a, end_b)
            if len(path) >= min_points:
                paths.append(path)
            remaining.remove_nodes_from(path)
        return paths

    @classmethod
    def extract_centerline_graph(
        cls,
        skeleton: np.ndarray,
        dist_map: np.ndarray,
        min_segment_points: int = 8,
    ) -> Tuple[List[Dict[str, Any]], List[Tuple[int, int]]]:
        """
        Returns (centerline_points, bifurcations).
        Points are grouped by `segment_id` and ordered along the vessel inside each segment.
        Each point carries local radius/diameter in mm and a flag for proximity to a junction.
        """
        if not np.any(skeleton > 0):
            return [], []

        graph = cls._build_graph(skeleton, dist_map)
        bifurcations = cls._find_junctions(graph)
        near_junction = set()
        for node in bifurcations:
            near_junction.update(graph.subgraph(nx.single_source_shortest_path_length(graph, node, cutoff=2)).nodes)

        centerline_points: List[Dict[str, Any]] = []
        for segment_id, path in enumerate(cls._decompose_into_paths(graph, min_segment_points)):
            for position, (y, x) in enumerate(path):
                attrs = graph.nodes[(y, x)]
                centerline_points.append({
                    "index": len(centerline_points),
                    "segment_id": segment_id,
                    "segment_position": position,
                    "y": y,
                    "x": x,
                    "radius_mm": round(attrs["radius_mm"], 2),
                    "diameter_mm": round(attrs["diameter_mm"], 2),
                    "is_bifurcation": (y, x) in near_junction,
                })

        logger.debug(f"Centerline extracted: {len(centerline_points)} points | Bifurcations: {len(bifurcations)}")
        return centerline_points, bifurcations
