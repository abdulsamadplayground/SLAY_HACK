"""Make the API package importable in the root test run.

The API code lives in ``services/api/fixfirst`` (served as top-level
``fixfirst`` via ``make dev``'s ``--project services/api`` / PYTHONPATH). The
root ``conftest.py`` already puts the repo root on ``sys.path`` for ``import
ml``; this adds ``services/api`` so ``import fixfirst`` works under pytest too.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

_API_ROOT = Path(__file__).resolve().parent.parent / "services" / "api"
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))


# fixfirst.main loads the repo-root .env at import, so a developer's real key
# would leak into every test (making the pipeline hit the live LLM and turning
# template-mode assertions into llm-mode). Clear all LLM credentials before each
# test so the suite is deterministic and never calls the network. Tests that
# exercise LLM mode set their own dummy key / inject a stub provider after this.
_LLM_ENV_VARS = (
    "LLM_API_KEY", "LLM_API_BASE_URL", "LLM_MODEL", "LLM_TIMEOUT",
    "FIXFIRST_LLM_API_KEY", "FIXFIRST_LLM_BASE_URL",
    "FIXFIRST_LLM_MODEL", "FIXFIRST_LLM_TIMEOUT",
)


@pytest.fixture(autouse=True)
def _isolate_llm_env(monkeypatch):
    for var in _LLM_ENV_VARS:
        monkeypatch.delenv(var, raising=False)
