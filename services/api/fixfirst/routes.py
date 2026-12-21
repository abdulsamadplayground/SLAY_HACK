"""Diagnosis API routes (S5), mounted by ``fixfirst.main``.

- ``POST /api/cases``    — run a diagnosis from an intake JSON body.
- ``GET  /api/demo``     — list cached demo case ids (demo mode).
- ``GET  /api/demo/{id}``— run a cached demo case end-to-end (template/demo).
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from fixfirst.demo_mode import DEMO_CASES, demo_ids
from fixfirst.pipeline import run_diagnosis
from fixfirst.schema import DiagnosisReport, IntakeRequest

router = APIRouter(prefix="/api", tags=["diagnosis"])


@router.post("/cases", response_model=DiagnosisReport)
def create_case(intake: IntakeRequest) -> DiagnosisReport:
    return run_diagnosis(intake)


@router.get("/demo")
def list_demo() -> dict[str, list[str]]:
    return {"cases": demo_ids()}


@router.get("/demo/{case_id}", response_model=DiagnosisReport)
def run_demo(case_id: str) -> DiagnosisReport:
    case = DEMO_CASES.get(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail=f"unknown demo case: {case_id}")
    return run_diagnosis(case["intake"], request_id=f"demo-{case_id}", mode_hint="demo")
