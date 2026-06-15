"""Tests for the taxonomy loader + the JSON fixture itself.

The fixture is an editorial artifact; these tests guard against (a) malformed
edits to the JSON and (b) regressions in the loader's validation rules.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from app.taxonomy import (
    DATA_PATH,
    EXPECTED_DEPARTMENTS,
    EXPECTED_PRIORITIES,
    MIN_TASKS_PER_ROLE,
    Taxonomy,
    get_taxonomy,
    load_taxonomy,
)


def test_fixture_loads() -> None:
    tx = load_taxonomy()
    assert isinstance(tx, Taxonomy)


def test_fixture_has_14_departments() -> None:
    assert len(load_taxonomy().departments) == EXPECTED_DEPARTMENTS


def test_fixture_has_8_priorities() -> None:
    assert len(load_taxonomy().priorities) == EXPECTED_PRIORITIES


def test_every_role_has_min_tasks() -> None:
    for d in load_taxonomy().departments:
        for r in d.roles:
            assert len(r.tasks) >= MIN_TASKS_PER_ROLE, f"{d.key}/{r.key}"


def test_role_tasks_all_resolve() -> None:
    tx = load_taxonomy()
    valid = tx.task_keys()
    for d in tx.departments:
        for r in d.roles:
            for t in r.tasks:
                assert t in valid, f"{d.key}/{r.key} → unknown task {t!r}"


def test_get_taxonomy_is_cached() -> None:
    get_taxonomy.cache_clear()
    a = get_taxonomy()
    b = get_taxonomy()
    assert a is b


def test_role_keys_for_department() -> None:
    tx = load_taxonomy()
    assert "frontend" in tx.role_keys_for("software_development")
    assert "frontend" not in tx.role_keys_for("marketing")
    assert tx.role_keys_for("not_a_dept") == set()


# ---------------------------------------------------------------------------
# Negative — make sure the loader actually catches bad edits
# ---------------------------------------------------------------------------


def _write(tmp_path: Path, payload: dict) -> Path:
    p = tmp_path / "taxonomy.json"
    p.write_text(json.dumps(payload), encoding="utf-8")
    return p


def _base_payload() -> dict:
    return json.loads(DATA_PATH.read_text(encoding="utf-8"))


def test_rejects_unknown_role_task(tmp_path: Path) -> None:
    payload = _base_payload()
    payload["departments"][0]["roles"][0]["tasks"][0] = "nonexistent_task"
    with pytest.raises(ValueError):
        load_taxonomy(_write(tmp_path, payload))


def test_rejects_wrong_priority_count(tmp_path: Path) -> None:
    payload = _base_payload()
    payload["priorities"] = payload["priorities"][:5]
    with pytest.raises(ValueError):
        load_taxonomy(_write(tmp_path, payload))


def test_rejects_too_few_tasks_for_role(tmp_path: Path) -> None:
    payload = _base_payload()
    payload["departments"][0]["roles"][0]["tasks"] = ["coding", "debugging"]
    with pytest.raises(ValueError):
        load_taxonomy(_write(tmp_path, payload))


def test_rejects_duplicate_department_keys(tmp_path: Path) -> None:
    payload = _base_payload()
    payload["departments"][1]["key"] = payload["departments"][0]["key"]
    with pytest.raises(ValueError):
        load_taxonomy(_write(tmp_path, payload))


def test_rejects_invalid_slug(tmp_path: Path) -> None:
    payload = _base_payload()
    payload["departments"][0]["key"] = "Bad Slug!"
    with pytest.raises(ValueError):
        load_taxonomy(_write(tmp_path, payload))
