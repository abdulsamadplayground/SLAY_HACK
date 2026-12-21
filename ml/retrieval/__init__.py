"""Similar-case retrieval (S2). Public surface for the diagnosis service."""
from .index import RetrievalIndex, RetrievedCase, load_default, retrieve, summarize

__all__ = ["RetrievalIndex", "RetrievedCase", "load_default", "retrieve", "summarize"]
