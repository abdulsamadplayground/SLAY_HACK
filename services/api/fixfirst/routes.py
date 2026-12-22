"""Diagnosis API routes (S5 + S8), mounted by ``fixfirst.main``.

- ``POST /api/cases``     — run a diagnosis. Accepts EITHER an intake JSON body
  OR multipart/form-data with text + category + optional photos + one short
  audio clip. Uploaded media is validated, EXIF-stripped and fed through the
  ml extractors into the same deterministic pipeline.
- ``GET  /api/demo``      — list cached demo case ids (demo mode).
- ``GET  /api/demo/{id}`` — run a cached demo case end-to-end (template/demo).
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, UploadFile
from pydantic import ValidationError
from starlette.datastructures import UploadFile as StarletteUploadFile

from fixfirst import media_adapter
from fixfirst.demo_mode import DEMO_CASES, demo_ids
from fixfirst.nearby import find_nearby_shops
from fixfirst.pipeline import run_diagnosis
from fixfirst.schema import DiagnosisReport, IntakeRequest, NearbyResult
from fixfirst.uploads import (
    MAX_AUDIO_CLIPS,
    MAX_IMAGES,
    IncomingFile,
    UploadError,
    process_uploads,
)

logger = logging.getLogger("fixfirst.routes")

router = APIRouter(prefix="/api", tags=["diagnosis"])

_TEXT_MAX = 4000


@router.post("/cases", response_model=DiagnosisReport)
async def create_case(request: Request) -> DiagnosisReport:
    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype == "application/json" or ctype == "":
        try:
            body = await request.json()
        except Exception as exc:
            raise HTTPException(status_code=400, detail="invalid JSON body") from exc
        try:
            intake = IntakeRequest.model_validate(body)
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors()) from exc
        return run_diagnosis(intake)
    if ctype == "multipart/form-data":
        return await _handle_multipart(request)
    raise HTTPException(
        status_code=415,
        detail="send application/json or multipart/form-data",
    )


async def _handle_multipart(request: Request) -> DiagnosisReport:
    form = await request.form()
    category = str(form.get("category") or "").strip()
    if not category:
        raise HTTPException(status_code=400, detail="category is required")
    text = str(form.get("text") or "")[:_TEXT_MAX]
    ocr_text = str(form.get("ocr_text") or "")[:_TEXT_MAX]

    image_parts: list[IncomingFile] = []
    audio_parts: list[IncomingFile] = []
    for _key, value in form.multi_items():
        if not isinstance(value, (UploadFile, StarletteUploadFile)):
            continue
        data = await value.read()
        declared = (value.content_type or "").split(";")[0].strip().lower()
        incoming = IncomingFile(
            filename=value.filename or "upload",
            declared_mime=declared,
            data=data,
        )
        if declared.startswith("image/"):
            image_parts.append(incoming)
        elif declared.startswith("audio/"):
            audio_parts.append(incoming)
        else:
            raise HTTPException(
                status_code=415,
                detail=(
                    "only image/* and audio/* files are accepted "
                    f"(max {MAX_IMAGES} images, {MAX_AUDIO_CLIPS} audio clip)"
                ),
            )

    try:
        stored = process_uploads(image_parts, audio_parts)
    except UploadError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc

    try:
        findings = [media_adapter.extract_photo(f.path) for f in stored.images]
        findings += [media_adapter.extract_audio(f.path) for f in stored.audio]
        media = media_adapter.merge(findings)
        merged_ocr = ocr_text
        if media.ocr_text:
            merged_ocr = (ocr_text + "\n" + media.ocr_text).strip()[:_TEXT_MAX]
        try:
            intake = IntakeRequest(
                category=category,
                text=text,
                photo_flags=media.photo_flags,
                audio_flags=media.audio_flags,
                ocr_text=merged_ocr,
            )
        except ValidationError as exc:
            raise HTTPException(status_code=422, detail=exc.errors()) from exc
        return run_diagnosis(intake, media=media)
    finally:
        stored.cleanup()


_POSTCODE_MAX = 32
_CATEGORY_MAX = 64


@router.get("/nearby", response_model=NearbyResult)
def nearby(postcode: str = "", category: str = "") -> NearbyResult:
    """Live "repair shops near me" lookup over OpenStreetMap (additive).

    Deliberately kept OUT of ``POST /cases`` so the deterministic diagnosis never
    blocks on the network. Always returns HTTP 200 with a valid ``NearbyResult``:
    an empty/garbage postcode or any network failure degrades gracefully to a
    non-"ok" status with an empty shop list (the static help links remain the
    fallback in the UI).
    """
    # Bound the inputs defensively; the lookup itself never raises.
    pc = postcode[:_POSTCODE_MAX]
    cat = category[:_CATEGORY_MAX]
    return find_nearby_shops(pc, cat)


@router.get("/demo")
def list_demo() -> dict[str, list[str]]:
    return {"cases": demo_ids()}


@router.get("/demo/{case_id}", response_model=DiagnosisReport)
def run_demo(case_id: str) -> DiagnosisReport:
    case = DEMO_CASES.get(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail=f"unknown demo case: {case_id}")
    return run_diagnosis(case["intake"], request_id=f"demo-{case_id}", mode_hint="demo")
