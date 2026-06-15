# Which AI Tool Is Actually Worth Using For My Work?

Personalized AI-tool discovery platform. A 4-step onboarding captures your role, daily tasks, and
priorities; the platform returns a ranked, scored list of tools genuinely worth your time.

| | |
|---|---|
| **ID** | `ai-hunt` |
| **Frontend** | Next.js 14 (App Router) + Tailwind + shadcn/ui — `code/frontend/` |
| **Backend** | FastAPI + Pydantic v2 + SQLAlchemy 2 + Alembic — `code/backend/` |
| **Infra (dev)** | Postgres 15 · Redis 7 · Typesense 0.25 (docker-compose) |
| **Auth (later)** | Clerk |
| **Hosting (later)** | Vercel · Render · Supabase · Upstash · Clerk |

## Repo layout

```
.
├── code/                 # all runnable code
│   ├── backend/          # FastAPI app
│   ├── frontend/         # Next.js app
│   ├── runbooks/         # ops + admin runbooks
│   ├── docker-compose.yml
│   └── Makefile
├── project-docs/         # planning artifacts (briefs, status, change requests)
└── designs/              # design references (HTML mocks per screen)
```

The active session always starts in `code/` because that's where the dev playbook
(`code/CLAUDE.md`) and the Makefile live. The planning artifacts in `project-docs/`
are read by tools like `/task-brief`, `/task-complete`, etc. — don't edit them by hand.

## First-time setup

Requirements:

- **Docker Desktop** (Compose v2) — the only hard requirement for `make dev`
- **Python 3.11** + **Node 20** — only if you want to run backend/frontend without Docker

```bash
# clone, then:
cd code
cp .env.example .env          # tweak ports if 3000/8000/5432/6379/8108 are taken
git config core.hooksPath .githooks    # enables the branch-name pre-push hook
```

## Dev loop — `make dev`

```bash
cd code
make dev          # docker compose up — frontend, backend, postgres, redis, typesense
```

Then:

| Service   | URL                            |
|-----------|--------------------------------|
| Frontend  | http://localhost:3000          |
| Backend   | http://localhost:8000          |
| API docs  | http://localhost:8000/docs     |
| Health    | http://localhost:8000/healthz  |
| Typesense | http://localhost:8108/health   |

Useful targets (run from `code/`):

```
make help              # list everything
make dev-build         # rebuild containers and start
make down              # stop the stack
make logs              # tail all services
make ps                # show running services
make backend-shell     # bash into backend
make db-shell          # psql into the dev DB
make redis-shell       # redis-cli into dev Redis
make clean             # down + remove volumes (nukes local data)
```

## Tests / lint / types

```bash
cd code

make test         # backend pytest + frontend tests
make lint         # ruff + next lint
make typecheck    # mypy + tsc --noEmit
make format       # ruff format + prettier
```

Or per-side:

```bash
make be-test be-lint be-typecheck    # backend
make fe-test fe-lint fe-typecheck    # frontend
```

The aggregate targets assume you've created the backend venv once with `make be-install` (or
followed `code/backend/README.md`). Frontend uses host `npm`.

## Migrations

```bash
make be-revision M="add reviews table"   # alembic revision --autogenerate
make be-migrate                           # alembic upgrade head
```

`alembic.ini` reads `DATABASE_URL` via `app.core.config.get_settings()`, so the same command
works against the docker-compose Postgres or any remote one — just point `DATABASE_URL` at it.

## Workflow per task

1. Read `project-docs/_briefs/INDEX.md` — pick the lowest-numbered ⏳ task with no unmet deps.
2. Read `project-docs/_briefs/<task-id>.md` — the brief is self-contained.
3. `git checkout -b task/<task-id>-<slug>` — the pre-push hook validates this format.
4. Implement → tests → PR with title `[<task-id>] <verb> <object>`.
5. After merge: `/task-complete <task-id> --pr "#NN"` regenerates `INDEX.md`.

Conventions live in `code/CLAUDE.md`.

## Where to read more

- `code/CLAUDE.md` — full dev playbook for AI dev tools
- `code/backend/README.md` — backend setup, layout, migrations
- `code/frontend/README.md` — frontend setup
- `code/runbooks/ops.md` — logs, alerts, rollbacks
- `code/runbooks/admin.md` — day-to-day commands
- `project-docs/_briefs/00_PROJECT_OVERVIEW.md` — full project bootstrap
- `project-docs/_briefs/INDEX.md` — task list / status
