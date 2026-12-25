"""Vercel serverless entrypoint for the FixFirst template-mode API.

Exposes the FastAPI ASGI app. The knowledge base (kb/) and the application
package (fixfirst/) are copied in alongside this file by ``sync.sh`` before a
deploy, so there is no second source of truth checked into git. The safety
registry is pointed at the bundled kb/ before the app is imported.

Template mode: no LLM key is set here, so reports are deterministic and the
app runs with only the six runtime deps in requirements.txt (no torch / ML
artifacts). See README.md for the deploy steps.
"""
import os
from pathlib import Path

os.environ.setdefault("FIXFIRST_KB_DIR", str(Path(__file__).parent / "kb"))

from fixfirst.main import app  # noqa: E402

# @vercel/python serves the module-level ASGI `app`.
__all__ = ["app"]
