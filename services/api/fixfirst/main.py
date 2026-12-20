"""FastAPI application entrypoint.

``make dev`` serves this as ``fixfirst.main:app``. S0 provides the health
endpoint and app skeleton; S5 mounts the diagnosis routes (see
``fixfirst.routes``). The app must import and serve with no LLM configured.
"""

from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fixfirst import __version__

logger = logging.getLogger("fixfirst.main")

app = FastAPI(
    title="FixFirst API",
    version=__version__,
    summary="Retrieval + calibrated outcome prediction over real repair records, "
    "behind a deterministic safety gate.",
)

# The web PWA (apps/web) is served from a separate origin in dev; allow it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health() -> dict[str, str]:
    """Liveness probe. Must stay dependency-free so it answers even if the
    model/index artefacts or the LLM are unavailable."""
    return {"status": "ok", "service": "fixfirst-api", "version": __version__}


# --- Diagnosis routes (S5). Imported lazily so the app skeleton (S0) still
# serves /api/health even before the pipeline's optional deps are present. ---
try:  # pragma: no cover - exercised once S5 routes land
    from fixfirst.routes import router as diagnosis_router

    app.include_router(diagnosis_router)
except Exception as exc:  # noqa: BLE001  # pragma: no cover - keep health alive regardless
    # Routes are optional for the S0 skeleton; a failure here must not stop
    # the health endpoint from serving.
    logger.warning("diagnosis routes not mounted: %s", exc)
