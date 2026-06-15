---
schema_version: "0.4"
---

# Which AI Tool Is Actually Worth Using For My Work? — code

> Project root for the runnable code. Planning artifacts live at `../project-docs/`.

| | |
|---|---|
| **Project** | Which AI Tool Is Actually Worth Using For My Work? |
| **ID** | `ai-hunt` |
| **Lead** | Cowork 3P |

The repo-root [`README.md`](../README.md) covers the dev loop end-to-end. This file
focuses on the conventions inside `code/`.

---

## Layout

```
code/
├── CLAUDE.md             ← READ FIRST if you're an AI dev tool
├── README.md             ← (this file)
├── Makefile              ← make help
├── docker-compose.yml    ← postgres, redis, typesense, backend, frontend
├── .env.example          ← copy to .env to override compose ports/creds
├── .github/
│   └── PULL_REQUEST_TEMPLATE.md
├── .githooks/
│   └── pre-push          ← validates branch names
├── backend/              ← FastAPI app (Python 3.11)
├── frontend/             ← Next.js 14 app
└── runbooks/
    ├── ops.md
    └── admin.md
```

## Setup (once)

```bash
git config core.hooksPath code/.githooks   # enable the branch-name pre-push hook
cd code && cp .env.example .env            # tweak ports if needed
```

## Run the stack

```bash
make dev            # starts everything via docker compose
```

| Service   | URL                            |
|-----------|--------------------------------|
| Frontend  | http://localhost:3000          |
| Backend   | http://localhost:8000          |
| API docs  | http://localhost:8000/docs     |
| Health    | http://localhost:8000/healthz  |
| Typesense | http://localhost:8108/health   |

`make help` lists every target.

## Branch & PR conventions

- Branches: `task/E##-Th##-S##-T##-<slug>`
- PR titles: `[E##-Th##-S##-T##] <verb> <object>`
- After every merge: `/task-complete E##-Th##-S##-T## --pr "#NN"`

## Tests

```bash
make test           # backend pytest + frontend tests
make lint           # ruff + next lint
make typecheck      # mypy + tsc

# pytest with JUnit (for the lifecycle ingester)
cd backend && .venv/Scripts/python -m pytest --junitxml=../runs/junit.xml
/test-run-ingest runs/junit.xml
```

## Where to read more

- `CLAUDE.md` — full dev playbook for AI tools
- `backend/README.md` — backend specifics
- `frontend/README.md` — frontend specifics
- `../README.md` — repo-root overview
- `../project-docs/_briefs/00_PROJECT_OVERVIEW.md` — project bootstrap
- `../project-docs/_briefs/INDEX.md` — what's next
