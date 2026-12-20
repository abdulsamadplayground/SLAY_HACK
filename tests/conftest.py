"""Make the API package importable in the root test run.

The API code lives in ``services/api/fixfirst`` (served as top-level
``fixfirst`` via ``make dev``'s ``--project services/api`` / PYTHONPATH). The
root ``conftest.py`` already puts the repo root on ``sys.path`` for ``import
ml``; this adds ``services/api`` so ``import fixfirst`` works under pytest too.
"""

from __future__ import annotations

import sys
from pathlib import Path

_API_ROOT = Path(__file__).resolve().parent.parent / "services" / "api"
if str(_API_ROOT) not in sys.path:
    sys.path.insert(0, str(_API_ROOT))
