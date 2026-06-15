#!/usr/bin/env bash
# Render pre-deploy hook (E03-Th01-S01-T04).
#
# Runs once per release, BEFORE Render swaps traffic to the new
# instance. Two stages, in order:
#
#   1. alembic upgrade head   -- bring the schema forward
#   2. python -m app.seed     -- mirror data/{taxonomy,tools,news}.json
#                                into the DB. Each loader upserts by its
#                                natural key (slug / source_url / kind+key)
#                                so re-running on every deploy is safe.
#
# Both stages are idempotent. Re-running on a no-op release does no
# damage; failing midway leaves the prior release's traffic running
# (Render holds the swap until this script exits 0).
#
# Env knobs:
#   SKIP_MIGRATIONS=1    skip stage 1 (hotfix path; not recommended)
#   SKIP_SEED=1          skip stage 2 (e.g. roll back without losing data)
#
# Add as Render's "Pre-Deploy Command" on the backend service:
#       bash scripts/deploy.sh

set -euo pipefail

echo "[deploy] starting at $(date -u +%Y-%m-%dT%H:%M:%SZ)"

if [[ "${SKIP_MIGRATIONS:-0}" == "1" ]]; then
  echo "[deploy] SKIP_MIGRATIONS=1 -- skipping alembic upgrade"
else
  echo "[deploy] running migrations: alembic upgrade head"
  python -m alembic upgrade head
fi

if [[ "${SKIP_SEED:-0}" == "1" ]]; then
  echo "[deploy] SKIP_SEED=1 -- skipping app.seed"
else
  echo "[deploy] running seed: python -m app.seed"
  python -m app.seed
fi

echo "[deploy] done"
