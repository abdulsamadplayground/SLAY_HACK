# FixFirst API — lightweight template-mode image.
#
# Template mode needs only the API's 7 declared dependencies: the retrieval
# index, scikit-learn and sentence-transformers/torch are deliberately left out
# (ml_adapter.py imports `ml` lazily and falls back cleanly when it is absent),
# so this image stays small enough for a free-tier container.
#
# The deterministic safety gate, the full report pipeline, Live Guided Repair
# and the nearby-shops lookup all work here; retrieved ORA cases and calibrated
# outcome odds do not (that is the full-fidelity build).
FROM python:3.12-slim

WORKDIR /app

# Pins mirror services/api/pyproject.toml. No ML stack, no system libs needed.
RUN pip install --no-cache-dir \
    "fastapi==0.115.6" \
    "uvicorn[standard]==0.34.0" \
    "pydantic==2.10.4" \
    "pyyaml==6.0.2" \
    "httpx==0.28.1" \
    "python-multipart==0.0.20" \
    "python-dotenv==1.2.4"

# Only the API package and the knowledge base ship in the image.
COPY services/api /app/services/api
COPY kb /app/kb

ENV PYTHONPATH=/app/services/api \
    FIXFIRST_KB_DIR=/app/kb \
    PYTHONUNBUFFERED=1

EXPOSE 8000

# Railway (and most hosts) inject $PORT; default to 8000 for local runs.
CMD ["sh", "-c", "uvicorn fixfirst.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
