"""FixFirst API package: intake, deterministic safety gate, diagnosis pipeline.

Serve with ``uvicorn fixfirst.main:app`` (``make dev``). The LLM only writes
prose and has no tool access; every number shown to users is injected by code,
and the app produces a valid report with no LLM and no photo/audio (template
mode). Safety is deterministic YAML-driven code, never the LLM.
"""

__version__ = "0.1.0"
