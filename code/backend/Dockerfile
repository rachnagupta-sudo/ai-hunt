FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Install runtime deps from pyproject.toml only — no [dev] extras in prod.
COPY pyproject.toml ./
RUN pip install -e .

COPY . .

# Make the deploy script executable.
RUN chmod +x scripts/deploy.sh

EXPOSE 8000

# Render runs preDeployCommand (./scripts/deploy.sh) BEFORE swapping
# traffic, then this CMD becomes the persistent web process.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "2"]
