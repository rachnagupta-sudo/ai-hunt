# AI Editorial — backend

FastAPI service for the AI Editorial platform.

## Stack

- Python 3.11+ (target 3.11; works on 3.12/3.13/3.14)
- FastAPI + Uvicorn
- Pydantic v2 + pydantic-settings
- SQLAlchemy 2 + Alembic (Postgres via psycopg 3)
- structlog (JSON in prod, console-rendered in dev)
- pytest + httpx for tests

## Local dev

```bash
cd code/backend
python -m venv .venv
source .venv/Scripts/activate   # Windows Git Bash; use .venv/bin/activate on macOS/Linux
pip install -e ".[dev]"
cp .env.example .env

# Run
uvicorn app.main:app --reload --port 8000

# Tests
pytest

# Lint / type-check
ruff check .
mypy app
```

## Migrations

```bash
alembic revision --autogenerate -m "<message>"
alembic upgrade head
```

`alembic.ini` reads `DATABASE_URL` via `app.core.config.get_settings()`.

## Layout

```
backend/
├── app/
│   ├── core/        # config, logging
│   ├── routers/     # FastAPI routers (health, ...)
│   ├── db.py        # SQLAlchemy engine + Base
│   └── main.py      # FastAPI factory
├── migrations/      # Alembic
├── tests/
└── pyproject.toml
```
