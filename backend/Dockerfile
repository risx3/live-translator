# ---------------------------------------------------------------------------
# Live Translator — Backend
#
# CPU-only image (works on any x86-64 or ARM64 host).
# For NVIDIA GPU support see the "CUDA variant" section in README.md.
# ---------------------------------------------------------------------------
FROM python:3.11-slim

# ---------- system dependencies ----------
RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

# ---------- install uv ----------
COPY --from=ghcr.io/astral-sh/uv:latest /uv /usr/local/bin/uv

WORKDIR /app

# ---------- install Python deps (cached layer) ----------
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

# ---------- copy application source ----------
COPY . .

# ---------- runtime config ----------
ENV PYTHONUNBUFFERED=1 \
    # Silently fall back to CPU for any op not yet in the MPS kernel set
    PYTORCH_ENABLE_MPS_FALLBACK=1 \
    # Cache HuggingFace and Whisper models in a named volume
    HF_HOME=/app/models/huggingface \
    WHISPER_MODEL=tiny \
    HOST=0.0.0.0 \
    PORT=8000

EXPOSE 8000

# Healthcheck so docker-compose / orchestrators know when the server is ready
HEALTHCHECK --interval=30s --timeout=10s --start-period=120s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

CMD ["uv", "run", "python", "run.py"]
