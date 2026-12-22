"""FastAPI application entrypoint.

``make dev`` serves this as ``fixfirst.main:app``. S0 provides the health
endpoint and app skeleton; S5 mounts the diagnosis routes (see
``fixfirst.routes``). The app must import and serve with no LLM configured.
"""

from __future__ import annotations

import logging
from pathlib import Path

from dotenv import find_dotenv, load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from fixfirst import __version__

logger = logging.getLogger("fixfirst.main")


def _load_env() -> None:
    """Load the repo-root ``.env`` into ``os.environ`` at import time, before the
    app or any :class:`LLMProvider` is constructed, so a configured key reaches
    the provider. A no-op when no ``.env`` exists (template mode stays working);
    never overrides a variable already set in the real environment.
    """
    # Explicit repo-root candidate (…/<repo>/.env), robust to the current dir.
    # main.py lives at services/api/fixfirst/main.py → repo root is parents[3].
    repo_root_env = Path(__file__).resolve().parents[3] / ".env"
    if repo_root_env.is_file():
        load_dotenv(repo_root_env)
        return
    # Fall back to an upward search from the working dir (uvicorn run from root).
    found = find_dotenv(usecwd=True)
    if found:
        load_dotenv(found)


_load_env()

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
def health() -> dict[str, object]:
    """Liveness probe. Must stay dependency-free so it answers even if the
    model/index artefacts or the LLM are unavailable.

    Reports LLM status for the UI without ever exposing the key: ``llm_enabled``
    is whether a key is configured, ``llm_model`` the model id when enabled else
    null. Probed defensively so this endpoint answers regardless.
    """
    llm_enabled = False
    llm_model: str | None = None
    try:
        from fixfirst.explain.provider import LLMProvider

        provider = LLMProvider()
        llm_enabled = provider.enabled
        llm_model = provider.config.model if provider.enabled else None
    except Exception as exc:  # noqa: BLE001 - health must answer regardless
        logger.warning("llm status probe failed: %s", exc)
    return {
        "status": "ok",
        "service": "fixfirst-api",
        "version": __version__,
        "llm_enabled": llm_enabled,
        "llm_model": llm_model,
    }


# --- Diagnosis routes (S5). Imported lazily so the app skeleton (S0) still
# serves /api/health even before the pipeline's optional deps are present. ---
try:  # pragma: no cover - exercised once S5 routes land
    from fixfirst.routes import router as diagnosis_router

    app.include_router(diagnosis_router)
except Exception as exc:  # noqa: BLE001  # pragma: no cover - keep health alive regardless
    # Routes are optional for the S0 skeleton; a failure here must not stop
    # the health endpoint from serving.
    logger.warning("diagnosis routes not mounted: %s", exc)
