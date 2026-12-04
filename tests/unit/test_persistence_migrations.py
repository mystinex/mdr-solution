"""Unit tests for migration discovery, guards, checksums and manifest coverage."""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

import pytest

from mdr_foundation.persistence import (
    DestructiveMigrationError,
    DuplicateTableError,
    ManifestMismatchError,
    MigrationError,
    MigrationOrderError,
    MigrationRunner,
)
from mdr_foundation.persistence.migrations import (
    split_sql_statements,
    strip_transaction_control,
)

REPO_ROOT = Path(__file__).resolve().parents[2]


def test_discovers_real_migrations_and_excludes_draft() -> None:
    runner = MigrationRunner()
    discovered = runner.discover()
    assert [migration.version for migration in discovered] == [1, 2]

    released = runner.released()
    assert [migration.filename for migration in released] == ["0001_init.sql"]
    assert released[0].is_draft is False

    drafts = [migration for migration in discovered if migration.is_draft]
    assert [migration.filename for migration in drafts] == ["0002_rag_fts.sql"]


def test_real_migrations_validate_and_cover_manifest() -> None:
    runner = MigrationRunner()
    released = runner.validate()
    assert released
    assert runner.manifest_path == (
        REPO_ROOT / "contracts/persistence/postgres-schema.manifest.json"
    )


def test_strip_transaction_control_preserves_function_end() -> None:
    sql = "\n".join(
        [
            "BEGIN;",
            "CREATE OR REPLACE FUNCTION f() RETURNS trigger AS $$",
            "BEGIN",
            "  RETURN NEW;",
            "END;",
            "$$ LANGUAGE plpgsql;",
            "COMMIT;",
        ]
    )
    stripped = strip_transaction_control(sql)
    assert "BEGIN;" not in stripped
    assert "COMMIT;" not in stripped
    assert "END;" in stripped
    assert "$$ LANGUAGE plpgsql;" in stripped


def _write_migration(directory: Path, filename: str, sql: str) -> None:
    (directory / filename).write_text(sql, encoding="utf-8")


def test_invalid_filename_and_version_gap_are_rejected(tmp_path: Path) -> None:
    _write_migration(tmp_path, "oops.sql", "SELECT 1;")
    with pytest.raises(MigrationOrderError):
        MigrationRunner(migrations_dir=tmp_path, verify_manifest=False).discover()

    gap_dir = tmp_path / "gap"
    gap_dir.mkdir()
    _write_migration(gap_dir, "0001_init.sql", "CREATE TABLE mdr.a (tenant_id text);")
    _write_migration(gap_dir, "0003_init.sql", "CREATE TABLE mdr.c (tenant_id text);")
    with pytest.raises(MigrationOrderError):
        MigrationRunner(migrations_dir=gap_dir, verify_manifest=False).discover()


def test_destructive_statement_is_rejected(tmp_path: Path) -> None:
    _write_migration(
        tmp_path,
        "0001_init.sql",
        "CREATE TABLE mdr.a (tenant_id text);\nDROP TABLE mdr.a;",
    )
    with pytest.raises(DestructiveMigrationError):
        MigrationRunner(migrations_dir=tmp_path, verify_manifest=False).validate()


def test_duplicate_table_is_rejected(tmp_path: Path) -> None:
    _write_migration(tmp_path, "0001_init.sql", "CREATE TABLE mdr.a (tenant_id text);")
    _write_migration(tmp_path, "0002_more.sql", "CREATE TABLE mdr.a (tenant_id text);")
    with pytest.raises(DuplicateTableError):
        MigrationRunner(migrations_dir=tmp_path, verify_manifest=False).validate()


def test_manifest_mismatch_is_rejected(tmp_path: Path) -> None:
    _write_migration(tmp_path, "0001_init.sql", "CREATE TABLE mdr.a (tenant_id text);")
    with pytest.raises(ManifestMismatchError):
        MigrationRunner(migrations_dir=tmp_path).validate()


def test_checksum_is_stable_and_changes_with_content(tmp_path: Path) -> None:
    _write_migration(tmp_path, "0001_init.sql", "SELECT 1;")
    runner = MigrationRunner(migrations_dir=tmp_path, verify_manifest=False)
    first = runner.discover()[0].checksum
    assert runner.discover()[0].checksum == first

    _write_migration(tmp_path, "0001_init.sql", "SELECT 2;")
    assert runner.discover()[0].checksum != first


def test_apply_requires_database() -> None:
    runner = MigrationRunner()
    with pytest.raises(MigrationError):
        # apply_pending is async; the requirement check runs before any await.
        asyncio.run(runner.apply_pending())


def test_invalid_manifest_version_is_rejected(tmp_path: Path) -> None:
    _write_migration(tmp_path, "0001_init.sql", "CREATE TABLE mdr.a (tenant_id text);")
    manifest = tmp_path / "manifest.json"
    manifest.write_text(
        json.dumps(
            {
                "contract_version": "not-semver",
                "migration_policy": "forward_only",
                "tables": [{"name": "a"}],
            }
        ),
        encoding="utf-8",
    )
    with pytest.raises(ManifestMismatchError):
        MigrationRunner(migrations_dir=tmp_path, manifest_path=manifest).validate()


def test_split_sql_statements_respects_quotes_comments_and_dollar_bodies() -> None:
    sql = "\n".join(
        [
            "-- comment with ; semicolon",
            "CREATE TABLE mdr.a (tenant_id text, note text DEFAULT 'a;b');",
            "/* block ; comment */",
            "CREATE OR REPLACE FUNCTION f() RETURNS trigger AS $$",
            "BEGIN",
            "  RETURN NEW;  -- inner ; semicolon",
            "END;",
            "$$ LANGUAGE plpgsql;",
            "SET search_path = mdr, public;",
        ]
    )
    statements = split_sql_statements(sql)
    assert len(statements) == 3
    assert "DEFAULT 'a;b'" in statements[0]
    assert "RETURN NEW;" in statements[1]
    assert statements[2] == "SET search_path = mdr, public"


def test_real_migration_splits_into_individual_statements() -> None:
    migration = MigrationRunner().released()[0]
    statements = split_sql_statements(migration.executable_sql)
    assert len(statements) > 50
    assert any("CREATE OR REPLACE FUNCTION" in statement for statement in statements)
    assert any("SET search_path" in statement for statement in statements)
    assert not any("BEGIN;" in statement for statement in statements)
    assert not any("COMMIT;" in statement for statement in statements)
