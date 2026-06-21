# =============================================================================
# UniversalAI Layer — Multi-Stage Production Dockerfile
# Build: docker build --target prod -t universalai-layer:latest .
# Dev:   docker build --target dev -t universalai-layer:dev .
# Test:  docker build --target test -t universalai-layer:test .
# =============================================================================

# ---- Base Stage ----
FROM python:3.11-slim AS base
WORKDIR /app

# Install system deps (minimal, no build tools unless needed)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy only dependency file first for better layer caching
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -e ".[dev]" && \
    pip install --no-cache-dir ".[mlops,aws,gcp,azure]" || true

# ---- Development Stage ----
FROM base AS dev
COPY . .
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
CMD ["python", "main.py", "--mode", "web", "--host", "0.0.0.0", "--port", "8080"]

# ---- Staging Stage ----
FROM base AS staging
COPY . .
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1
HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -sf http://localhost:8080/health || exit 1
CMD ["python", "main.py", "--mode", "web", "--host", "0.0.0.0", "--port", "8080"]

# ---- Production Stage ----
FROM base AS prod
COPY . .
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONHASHSEED=random \
    DEBIAN_FRONTEND=noninteractive

# Create non-root user
RUN addgroup --system app && adduser --system --ingroup app app && \
    chown -R app:app /app
USER app

HEALTHCHECK --interval=30s --timeout=10s --start-period=15s --retries=3 \
    CMD curl -sf http://localhost:8080/health || exit 1

EXPOSE 8080
CMD ["python", "main.py", "--mode", "web", "--host", "0.0.0.0", "--port", "8080"]

# ---- RAG Service Stage ----
FROM base AS rag-service
COPY . .
ENV PYTHONUNBUFFERED=1
CMD ["python", "main.py", "--mode", "rag"]

# ---- MCP Service Stage ----
FROM base AS mcp-service
COPY . .
ENV PYTHONUNBUFFERED=1
CMD ["python", "main.py", "--mode", "mcp"]

# ---- Test Stage ----
FROM base AS test
COPY . .
ENV PYTHONUNBUFFERED=1
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*
CMD ["python", "-m", "pytest", "tests/", "-v", "--tb=short", "-x"]

# ---- Benchmark Stage ----
FROM base AS benchmark
COPY . .
ENV PYTHONUNBUFFERED=1
CMD ["python", "main.py", "--mode", "benchmark", "--target", "hi", "--samples", "100"]
