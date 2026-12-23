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
from fixfirst.repair.models import AgentTurn, RepairEventType, RepairSession
from fixfirst.repair.service import (
    CaseNotFoundError,
    EligibilityError,
    get_service,
)
from fixfirst.repair.state_machine import InvalidTransition
from fixfirst.schema import DiagnosisReport, IntakeRequest, NearbyResult
from fixfirst.uploads import (
    MAX_AUDIO_CLIPS,
    MAX_IMAGE_BYTES,
    MAX_IMAGES,
    IncomingFile,
    UploadError,
    process_uploads,
    sniff_image,
    strip_image_metadata,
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


# --- S13 Live Guided Repair (additive; kept entirely OUT of POST /cases) -----
_SESSION_TEXT_MAX = 2000


@router.post("/sessions", response_model=RepairSession)
async def create_session(request: Request) -> RepairSession:
    """Start a guided-repair session from a diagnosis. Eligibility is re-checked
    server-side from the case's verdict snapshot — DO_NOT_DIY is refused (403).

    Body (JSON): ``{case_id, postcode?, report?}``. ``report`` is the live UI
    path (the report the client already holds); otherwise ``case_id`` resolves a
    demo case re-run server-side."""
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="invalid JSON body") from exc
    if not isinstance(body, dict):
        raise HTTPException(status_code=400, detail="body must be a JSON object")
    case_id = str(body.get("case_id") or "").strip()
    report = body.get("report")
    if not case_id and report is None:
        raise HTTPException(status_code=400, detail="case_id or report is required")
    postcode = str(body.get("postcode") or "")[:_POSTCODE_MAX]
    try:
        return get_service().create_session(
            case_id=case_id or "inline",
            postcode=postcode,
            report=report if isinstance(report, dict) else None,
        )
    except EligibilityError as exc:
        raise HTTPException(status_code=403, detail=str(exc)) from exc
    except CaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail=f"unknown case: {exc}") from exc


@router.get("/sessions/{session_id}", response_model=RepairSession)
def get_session(session_id: str) -> RepairSession:
    session = get_service().get(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="unknown session")
    return session


@router.post("/sessions/{session_id}/advance", response_model=RepairSession)
async def advance_session(session_id: str, request: Request) -> RepairSession:
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="invalid JSON body") from exc
    event_raw = str((body or {}).get("event") or "").strip()
    try:
        event = RepairEventType(event_raw)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=f"unknown event: {event_raw}") from exc
    try:
        return get_service().advance(session_id, event)
    except CaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail="unknown session") from exc
    except InvalidTransition as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc


@router.post("/sessions/{session_id}/turn", response_model=AgentTurn)
async def session_turn(session_id: str, request: Request) -> AgentTurn:
    """Ask the agent for one turn. Accepts optional ``user_message`` and an
    optional camera frame (an ordinary uploaded image works as "what the camera
    sees"). The frame is EXIF-stripped with the same code path as diagnosis
    uploads before it ever reaches the agent."""
    if get_service().get(session_id) is None:
        raise HTTPException(status_code=404, detail="unknown session")

    user_message = ""
    frame_bytes: bytes | None = None
    frame_mime = "image/jpeg"

    ctype = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if ctype == "multipart/form-data":
        form = await request.form()
        user_message = str(form.get("user_message") or "")[:_SESSION_TEXT_MAX]
        for _key, value in form.multi_items():
            if isinstance(value, (UploadFile, StarletteUploadFile)):
                data = await value.read()
                if not data:
                    continue
                if len(data) > MAX_IMAGE_BYTES:
                    raise HTTPException(status_code=413, detail="frame exceeds the size limit")
                sniffed = sniff_image(data)
                if sniffed is None:
                    raise HTTPException(
                        status_code=415, detail="frame must be a JPEG or PNG image"
                    )
                frame_bytes = strip_image_metadata(data, sniffed)
                frame_mime = sniffed
                break
    else:
        try:
            body = await request.json()
        except Exception:  # noqa: BLE001 - a bodyless turn request is fine
            body = {}
        if isinstance(body, dict):
            user_message = str(body.get("user_message") or "")[:_SESSION_TEXT_MAX]

    return get_service().turn(
        session_id,
        user_message=user_message,
        frame_bytes=frame_bytes,
        frame_mime=frame_mime,
    )


@router.post("/sessions/{session_id}/complete")
async def complete_session(session_id: str, request: Request) -> dict:
    try:
        body = await request.json()
    except Exception as exc:
        raise HTTPException(status_code=400, detail="invalid JSON body") from exc
    outcome = bool((body or {}).get("outcome_reported_by_user"))
    try:
        return get_service().complete(session_id, outcome_reported_by_user=outcome)
    except CaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail="unknown session") from exc


@router.get("/sessions/{session_id}/summary")
def session_summary(session_id: str) -> dict:
    try:
        return get_service().summary(session_id)
    except CaseNotFoundError as exc:
        raise HTTPException(status_code=404, detail="unknown session") from exc


@router.get("/demo")
def list_demo() -> dict[str, list[str]]:
    return {"cases": demo_ids()}


@router.get("/demo/{case_id}", response_model=DiagnosisReport)
def run_demo(case_id: str) -> DiagnosisReport:
    case = DEMO_CASES.get(case_id)
    if case is None:
        raise HTTPException(status_code=404, detail=f"unknown demo case: {case_id}")
    return run_diagnosis(case["intake"], request_id=f"demo-{case_id}", mode_hint="demo")
