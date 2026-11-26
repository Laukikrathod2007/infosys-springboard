"""
AI Engine: DICOM & Medical Image Loader Module
Handles loading, metadata extraction, de-identification, and Hounsfield Unit (HU) calibration.
"""

from typing import Dict, Any, Tuple
from io import BytesIO
import os
import numpy as np
import pydicom
from pydicom.dataset import FileDataset
from pydicom.uid import generate_uid
from backend.app.core.logger import logger

class DicomLoader:
    """Medical DICOM loader supporting CT Angiography (CTA) and X-ray Angiography (XCA)."""

    @staticmethod
    def deidentify_dicom_bytes(contents: bytes, anonymized_patient_id: str) -> bytes:
        """Remove common direct identifiers and private tags before a DICOM is persisted.

        This performs header de-identification only. It cannot detect identifying text
        burned into pixel data and is not a substitute for a validated DICOM de-id profile.
        """
        try:
            dataset: FileDataset = pydicom.dcmread(BytesIO(contents), force=False)
        except Exception as exc:
            raise ValueError("The uploaded .dcm file is not a readable DICOM object.") from exc

        dataset.remove_private_tags()
        identifiers_to_remove = {
            "PatientBirthDate", "PatientBirthTime", "PatientAddress", "PatientTelephoneNumbers",
            "OtherPatientIDs", "OtherPatientNames", "PatientMotherBirthName", "IssuerOfPatientID",
            "AccessionNumber", "StudyID", "InstitutionName", "InstitutionAddress",
            "InstitutionalDepartmentName", "ReferringPhysicianName", "PerformingPhysicianName",
            "OperatorsName", "StationName", "StudyDate", "SeriesDate", "AcquisitionDate",
            "ContentDate", "StudyTime", "SeriesTime", "AcquisitionTime", "ContentTime",
        }
        for keyword in identifiers_to_remove:
            if keyword in dataset:
                del dataset[keyword]
        dataset.PatientName = "ANONYMIZED"
        dataset.PatientID = anonymized_patient_id

        # Remap instance/study/series/reference UIDs consistently, preserving SOP class
        # and transfer syntax identifiers which describe encoding rather than a patient.
        uid_map: Dict[str, str] = {}
        preserved_uid_keywords = {
            "SOPClassUID", "MediaStorageSOPClassUID", "TransferSyntaxUID",
            "ImplementationClassUID", "RelatedGeneralSOPClassUID",
        }

        def remap_uid(ds, element):
            if element.VR == "UI" and element.keyword not in preserved_uid_keywords:
                values = element.value if isinstance(element.value, (list, tuple)) else [element.value]
                replaced = []
                for value in values:
                    original = str(value)
                    if not original:
                        replaced.append(value)
                        continue
                    uid_map.setdefault(original, generate_uid())
                    replaced.append(uid_map[original])
                element.value = replaced if isinstance(element.value, (list, tuple)) else replaced[0]

        dataset.walk(remap_uid)
        if getattr(dataset, "SOPInstanceUID", None) and getattr(dataset, "file_meta", None):
            dataset.file_meta.MediaStorageSOPInstanceUID = dataset.SOPInstanceUID
        output = BytesIO()
        dataset.save_as(output, enforce_file_format=True)
        return output.getvalue()

    @staticmethod
    def read_dicom_file(filepath: str, deidentify: bool = True) -> Tuple[np.ndarray, Dict[str, Any]]:
        """
        Reads a DICOM file, parses metadata, extracts pixel array, and calibrates to HU.
        """
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"DICOM file not found: {filepath}")

        ds: FileDataset = pydicom.dcmread(filepath, force=True)

        # Extract Core Medical Image Attributes
        metadata: Dict[str, Any] = {
            "sop_instance_uid": str(getattr(ds, "SOPInstanceUID", "UNKNOWN")),
            "modality": str(getattr(ds, "Modality", "CT")),
            "rows": int(getattr(ds, "Rows", 512)),
            "columns": int(getattr(ds, "Columns", 512)),
            "pixel_spacing": [float(x) for x in getattr(ds, "PixelSpacing", [1.0, 1.0])],
            "slice_thickness": float(getattr(ds, "SliceThickness", 1.0)),
            "rescale_intercept": float(getattr(ds, "RescaleIntercept", 0.0)),
            "rescale_slope": float(getattr(ds, "RescaleSlope", 1.0)),
            "window_center": float(getattr(ds, "WindowCenter", 300.0) if hasattr(ds, "WindowCenter") and not isinstance(ds.WindowCenter, pydicom.multival.MultiValue) else 300.0),
            "window_width": float(getattr(ds, "WindowWidth", 700.0) if hasattr(ds, "WindowWidth") and not isinstance(ds.WindowWidth, pydicom.multival.MultiValue) else 700.0),
        }

        # Safe De-Identification for Research / Decision Support (HIPAA Compliance)
        if deidentify:
            metadata["patient_id"] = "ANON_" + str(abs(hash(str(getattr(ds, "PatientID", "ANONYMOUS")))) % 100000)
            metadata["study_instance_uid"] = "ANON_STUDY_" + str(abs(hash(str(getattr(ds, "StudyInstanceUID", "")))) % 100000)
        else:
            metadata["patient_id"] = str(getattr(ds, "PatientID", "ANONYMOUS"))

        pixel_array = ds.pixel_array.astype(np.float32)

        # Calibrate to Hounsfield Units (HU) for CT: HU = pixel_value * slope + intercept
        if metadata["modality"] == "CT":
            pixel_array = pixel_array * metadata["rescale_slope"] + metadata["rescale_intercept"]

        logger.debug(f"Loaded DICOM: {filepath} | Shape: {pixel_array.shape} | Modality: {metadata['modality']}")
        return pixel_array, metadata

    @staticmethod
    def apply_cardiac_angio_window(pixel_array: np.ndarray, window_center: float = 300.0, window_width: float = 700.0) -> np.ndarray:
        """
        Applies cardiac CTA windowing: preserves contrast-enhanced lumen (+100 to +600 HU)
        and normalizes values linearly into [0.0, 1.0].
        """
        lower_bound = window_center - (window_width / 2.0)
        upper_bound = window_center + (window_width / 2.0)

        windowed = np.clip(pixel_array, lower_bound, upper_bound)
        normalized = (windowed - lower_bound) / (upper_bound - lower_bound)
        return normalized.astype(np.float32)
