"""Vessel table, reviewer verdicts (append-only, role-gated) and case history."""

import numpy as np
import cv2
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app

client = TestClient(app)


def _login(email):
    r = client.post("/api/v1/auth/login", data={"username": email, "password": "Password123!"})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


def _vessel_png() -> bytes:
    """Synthetic angiogram: dark tube with a narrowed middle, so the detector has something to find."""
    img = np.full((256, 256), 200, np.uint8)
    for x in range(30, 226):
        half = 3 if 118 < x < 138 else 7
        cv2.line(img, (x, 128 - half), (x, 128 + half), 60, 1)
    cv2.line(img, (128, 40), (128, 120), 60, 9)
    ok, buf = cv2.imencode(".png", img)
    return buf.tobytes()


@pytest.fixture(scope="module")
def analysed_case():
    headers = _login("dr.laukik@cardio.ai")
    files = {"file": ("vessel.png", _vessel_png(), "image/png")}
    data = {"patient_id": "PT-REVIEW-TEST", "age": 60, "gender": "Male", "imaging_modality": "XA",
            "anatomical_region": "Coronary Arteries"}
    up = client.post("/api/v1/cases/upload", data=data, files=files, headers=headers)
    assert up.status_code == 201, up.text
    uid = up.json()["case_uid"]
    run = client.post(f"/api/v1/analysis/run/{uid}", headers=headers)
    assert run.status_code == 200, run.text
    return uid, run.json(), headers


def test_vessel_table_and_input_overlay(analysed_case):
    uid, analysis, headers = analysed_case
    segs = analysis["vessel_segments_json"]
    assert isinstance(segs, list)
    for s in segs:
        assert s["min_diameter"] <= s["mean_diameter"] <= s["max_diameter"]
        assert {"x", "y"} <= set(s["centre"])
    img = client.get(f"/api/v1/analysis/overlay/{uid}/input", headers=headers)
    assert img.status_code == 200 and img.content.startswith(b"\x89PNG")


def test_verdicts_are_append_only_and_validated(analysed_case):
    uid, analysis, headers = analysed_case
    findings = analysis["stenosis_findings_json"] or []
    if not findings:
        pytest.skip("synthetic image produced no candidates")
    lesion = findings[0]["lesion_id"]
    url = f"/api/v1/review/{uid}/verdicts"

    assert client.post(url, json={"lesion_id": lesion, "verdict": "maybe"}, headers=headers).status_code == 422
    assert client.post(url, json={"lesion_id": "LESION_999", "verdict": "confirmed"}, headers=headers).status_code == 404
    assert client.post(url, json={"lesion_id": "../x", "verdict": "confirmed"}, headers=headers).status_code == 422

    assert client.post(url, json={"lesion_id": lesion, "verdict": "unsure", "note": "faint"}, headers=headers).status_code == 201
    assert client.post(url, json={"lesion_id": lesion, "verdict": "confirmed"}, headers=headers).status_code == 201
    state = client.get(url, headers=headers).json()
    assert state["current"][lesion]["verdict"] == "confirmed"
    assert [h["verdict"] for h in state["history"] if h["lesion_id"] == lesion][:2] == ["confirmed", "unsure"]
    assert state["can_review"] is True


def test_researcher_can_read_but_not_record_verdicts(analysed_case):
    uid, analysis, _ = analysed_case
    researcher = _login("researcher@cardio.ai")
    findings = analysis["stenosis_findings_json"] or []
    lesion = findings[0]["lesion_id"] if findings else "LESION_001"
    r = client.post(f"/api/v1/review/{uid}/verdicts", json={"lesion_id": lesion, "verdict": "confirmed"}, headers=researcher)
    assert r.status_code == 403


def test_history_lists_runs_and_events(analysed_case):
    uid, _, headers = analysed_case
    h = client.get(f"/api/v1/review/{uid}/history", headers=headers)
    assert h.status_code == 200
    body = h.json()
    assert body["runs"] and body["runs"][0]["candidates"] >= 0
    actions = {e["action"] for e in body["events"]}
    assert {"CASE_UPLOADED", "AI_ANALYSIS_EXECUTED"} <= actions
    assert all(set(e) == {"timestamp", "action", "role"} for e in body["events"])  # no free-text details leak


def test_unknown_case_is_404(analysed_case):
    _, _, headers = analysed_case
    assert client.get("/api/v1/review/CASE-NOPE/history", headers=headers).status_code == 404
