"""Smoke tests for scripts/deploy.sh (E03-Th01-S01-T04).

bash scripts can't be unit-tested cheaply; we just check the surface
contract:
  - the file exists and is shell
  - both stages (alembic + seed) are present
  - both env switches (SKIP_MIGRATIONS / SKIP_SEED) gate their stage
  - the script uses 'set -euo pipefail' so a stage failure aborts
"""

from __future__ import annotations

import os
import subprocess
from pathlib import Path

import pytest

BACKEND_DIR = Path(__file__).resolve().parents[1]
DEPLOY_SCRIPT = BACKEND_DIR / "scripts" / "deploy.sh"


def test_deploy_script_exists() -> None:
    assert DEPLOY_SCRIPT.exists()
    assert DEPLOY_SCRIPT.is_file()


def test_deploy_script_has_shebang() -> None:
    assert DEPLOY_SCRIPT.read_text(encoding="utf-8").startswith("#!")


def test_deploy_script_runs_set_strict_mode() -> None:
    body = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    assert "set -euo pipefail" in body, (
        "deploy.sh must abort on first error so a half-applied schema doesn't ship"
    )


def test_deploy_script_invokes_alembic() -> None:
    body = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    assert "alembic upgrade head" in body


def test_deploy_script_invokes_seed() -> None:
    body = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    assert "app.seed" in body


def test_deploy_script_honors_skip_migrations() -> None:
    body = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    assert "SKIP_MIGRATIONS" in body


def test_deploy_script_honors_skip_seed() -> None:
    body = DEPLOY_SCRIPT.read_text(encoding="utf-8")
    assert "SKIP_SEED" in body


def _bash_available() -> bool:
    """True if `bash` is on PATH. Skip rather than fail on machines that
    don't have bash installed (CI on Render does; some Windows devs may
    not). Tested via subprocess instead of shutil.which so PATH-quirky
    environments behave the same as the real shell call below."""
    try:
        subprocess.run(["bash", "--version"], capture_output=True, timeout=5, check=True)
    except (FileNotFoundError, subprocess.SubprocessError):
        return False
    return True


@pytest.mark.skipif(not _bash_available(), reason="Requires bash on PATH")
def test_deploy_script_skip_both_runs_clean() -> None:
    """With both SKIPs set, the script should print its banners and
    exit 0 without invoking python or alembic."""
    env = {
        **os.environ,
        "SKIP_MIGRATIONS": "1",
        "SKIP_SEED": "1",
        # Prevent any accidental python import side-effects if it ever runs.
        "DATABASE_URL": "sqlite:///:memory:",
    }
    result = subprocess.run(
        ["bash", str(DEPLOY_SCRIPT)],
        capture_output=True,
        text=True,
        env=env,
        timeout=15,
    )
    assert result.returncode == 0, result.stderr
    assert "skipping alembic upgrade" in result.stdout
    assert "skipping app.seed" in result.stdout
    assert "[deploy] done" in result.stdout
