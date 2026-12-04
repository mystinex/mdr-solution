"""Forward-only SQL migration discovery, validation and application.

Rules (ADR-0009, ADR-0011):
- migrations are versioned ``NNNN_name.sql`` files applied in order;
- applied migrations are immutable (checksum mismatch is an error);
- destructive statements are rejected;
- a table may be created by only one released migration;
- released DDL must cover every table in ``postgres-schema.manifest.json``;
- drafts (``Status: DRAFT`` / ``DO NOT APPLY``) are excluded unless explicitly
  opted in.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text

from mdr_foundation.persistence.database import Database
from mdr_foundation.persistence.errors import (
    DestructiveMigrationError,
    DuplicateTableError,
    ManifestMismatchError,
    MigrationChecksumError,
    MigrationError,
    MigrationOrderError,
)

_MIGRATION_FILENAME = re.compile(r"^(\d{4})_([a-z0-9_]+)\.sql$")
_CREATE_TABLE = re.compile(
    r"^\s*CREATE\s+TABLE\s+(?:IF\s+NOT\s+EXISTS\s+)?mdr\.([a-zA-Z0-9_]+)",
    re.IGNORECASE | re.MULTILINE,
)
_DESTRUCTIVE = (
    re.compile(r"\bDROP\s+TABLE\b", re.IGNORECASE),
    re.compile(r"\bDROP\s+SCHEMA\b", re.IGNORECASE),
    re.compile(r"\bDROP\s+COLUMN\b", re.IGNORECASE),
    re.compile(r"\bTRUNCATE\b", re.IGNORECASE),
    re.compile(r"\bDELETE\s+FROM\b", re.IGNORECASE),
)
_DRAFT_MARKERS = ("status: draft", "do not apply")

_TRACKING_DDL = """
CREATE TABLE IF NOT EXISTS public.schema_migrations (
  version INTEGER PRIMARY KEY,
  name TEXT NOT NULL,
  checksum TEXT NOT NULL,
  applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
)
"""


def default_migrations_dir() -> Path:
    override = os.environ.get("MDR_MIGRATIONS_DIR")
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parents[3] / "db" / "migrations"


def default_manifest_path() -> Path:
    return (
        Path(__file__).resolve().parents[3]
        / "contracts"
        / "persistence"
        / "postgres-schema.manifest.json"
    )


def strip_transaction_control(sql: str) -> str:
    """Remove top-level BEGIN;/COMMIT; so the runner can own the transaction.

    Only standalone transaction lines are removed; ``END;`` inside PL/pgSQL
    function bodies is preserved.
    """

    kept: list[str] = []
    for line in sql.splitlines():
        token = line.strip().upper()
        if token in {"BEGIN;", "START TRANSACTION;", "COMMIT;"}:
            continue
        kept.append(line)
    return "\n".join(kept)


def split_sql_statements(sql: str) -> list[str]:
    """Split a SQL script into individual statements.

    asyncpg cannot execute multiple commands in one prepared statement
    (SQLAlchemy ``f405`` / PostgreSQL ProgrammingError). This splitter respects
    single/double quoted strings, dollar-quoted bodies (``$$``/``$tag$``), line
    comments and nested block comments so semicolons inside them do not split.
    """

    statements: list[str] = []
    buffer: list[str] = []
    index = 0
    length = len(sql)

    while index < length:
        char = sql[index]

        if char == "-" and index + 1 < length and sql[index + 1] == "-":
            end = sql.find("\n", index)
            if end == -1:
                buffer.append(sql[index:])
                index = length
            else:
                buffer.append(sql[index : end + 1])
                index = end + 1
            continue

        if char == "/" and index + 1 < length and sql[index + 1] == "*":
            depth = 1
            buffer.append("/*")
            index += 2
            while index < length and depth > 0:
                if sql.startswith("/*", index):
                    depth += 1
                    buffer.append("/*")
                    index += 2
                elif sql.startswith("*/", index):
                    depth -= 1
                    buffer.append("*/")
                    index += 2
                else:
                    buffer.append(sql[index])
                    index += 1
            continue

        if char == "'":
            buffer.append(char)
            index += 1
            while index < length:
                buffer.append(sql[index])
                if sql[index] == "'":
                    index += 1
                    if index < length and sql[index] == "'":
                        buffer.append("'")
                        index += 1
                        continue
                    break
                index += 1
            continue

        if char == '"':
            buffer.append(char)
            index += 1
            while index < length:
                buffer.append(sql[index])
                if sql[index] == '"':
                    index += 1
                    if index < length and sql[index] == '"':
                        buffer.append('"')
                        index += 1
                        continue
                    break
                index += 1
            continue

        if char == "$":
            tag_end = index + 1
            while tag_end < length and (sql[tag_end].isalnum() or sql[tag_end] == "_"):
                tag_end += 1
            if tag_end < length and sql[tag_end] == "$":
                tag = sql[index : tag_end + 1]
                closing = sql.find(tag, tag_end + 1)
                if closing == -1:
                    buffer.append(sql[index:])
                    index = length
                else:
                    buffer.append(sql[index : closing + len(tag)])
                    index = closing + len(tag)
                continue

        if char == ";":
            statement = "".join(buffer).strip()
            if statement:
                statements.append(statement)
            buffer = []
            index += 1
            continue

        buffer.append(char)
        index += 1

    trailing = "".join(buffer).strip()
    if trailing:
        statements.append(trailing)
    return statements


def _strip_comments(sql: str) -> str:
    without_line_comments = re.sub(r"--[^\n]*", "", sql)
    return re.sub(r"/\*.*?\*/", "", without_line_comments, flags=re.DOTALL)


def _create_table_names(sql: str) -> list[str]:
    return _CREATE_TABLE.findall(_strip_comments(sql))


@dataclass(frozen=True, slots=True)
class Migration:
    version: int
    name: str
    path: Path
    sql: str
    checksum: str
    is_draft: bool

    @property
    def filename(self) -> str:
        return f"{self.version:04d}_{self.name}.sql"

    @property
    def executable_sql(self) -> str:
        return strip_transaction_control(self.sql)


@dataclass(frozen=True, slots=True)
class MigrationResult:
    version: int
    name: str
    applied: bool
    checksum: str


class MigrationRunner:
    """Discover, validate and apply forward-only SQL migrations."""

    def __init__(
        self,
        database: Database | None = None,
        *,
        migrations_dir: str | Path | None = None,
        manifest_path: str | Path | None = None,
        include_drafts: bool = False,
        verify_manifest: bool = True,
    ) -> None:
        self._database = database
        self._migrations_dir = (
            Path(migrations_dir).expanduser().resolve()
            if migrations_dir is not None
            else default_migrations_dir()
        )
        self._manifest_path = (
            Path(manifest_path).expanduser().resolve()
            if manifest_path is not None
            else default_manifest_path()
        )
        self._include_drafts = include_drafts
        self._verify_manifest = verify_manifest

    @property
    def migrations_dir(self) -> Path:
        return self._migrations_dir

    @property
    def manifest_path(self) -> Path:
        return self._manifest_path

    def discover(self) -> list[Migration]:
        if not self._migrations_dir.is_dir():
            raise MigrationError(f"migrations directory not found: {self._migrations_dir}")

        migrations: list[Migration] = []
        for path in sorted(self._migrations_dir.glob("*.sql")):
            match = _MIGRATION_FILENAME.match(path.name)
            if match is None:
                raise MigrationOrderError(f"invalid migration filename: {path.name}")
            version = int(match.group(1))
            name = match.group(2)
            sql = path.read_text(encoding="utf-8")
            checksum = hashlib.sha256(sql.encode("utf-8")).hexdigest()
            header = "\n".join(sql.splitlines()[:40]).lower()
            is_draft = any(marker in header for marker in _DRAFT_MARKERS)
            migrations.append(
                Migration(
                    version=version,
                    name=name,
                    path=path,
                    sql=sql,
                    checksum=checksum,
                    is_draft=is_draft,
                )
            )

        migrations.sort(key=lambda migration: migration.version)
        versions = [migration.version for migration in migrations]
        if versions != list(range(1, len(versions) + 1)):
            raise MigrationOrderError(
                f"migration versions must be unique and contiguous from 0001: {versions}"
            )
        return migrations

    def released(self) -> list[Migration]:
        discovered = self.discover()
        return [
            migration for migration in discovered if self._include_drafts or not migration.is_draft
        ]

    def validate(self) -> list[Migration]:
        released = self.released()
        if not released:
            raise MigrationError("no released migrations to apply")

        for migration in released:
            body = _strip_comments(migration.executable_sql)
            for pattern in _DESTRUCTIVE:
                if pattern.search(body):
                    raise DestructiveMigrationError(
                        f"{migration.filename}: destructive statement {pattern.pattern!r}"
                    )

        tables: dict[str, str] = {}
        for migration in released:
            for table in _create_table_names(migration.executable_sql):
                if table in tables:
                    raise DuplicateTableError(
                        f"table mdr.{table} created by both "
                        f"{tables[table]} and {migration.filename}"
                    )
                tables[table] = migration.filename

        if self._verify_manifest:
            self._verify_manifest_coverage(set(tables))

        return released

    def _verify_manifest_coverage(self, ddl_tables: set[str]) -> None:
        if not self._manifest_path.is_file():
            raise ManifestMismatchError(f"manifest not found: {self._manifest_path}")
        try:
            manifest = json.loads(self._manifest_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            raise ManifestMismatchError(f"manifest is not valid JSON: {exc}") from exc
        if not isinstance(manifest, dict):
            raise ManifestMismatchError("manifest must be a JSON object")

        version = manifest.get("contract_version")
        if not isinstance(version, str) or not re.match(r"^\d+\.\d+\.\d+$", version):
            raise ManifestMismatchError("manifest contract_version must be semver")
        if manifest.get("migration_policy") != "forward_only":
            raise ManifestMismatchError("manifest migration_policy must be forward_only")

        manifest_tables = {
            table["name"]
            for table in manifest.get("tables", [])
            if isinstance(table, dict) and isinstance(table.get("name"), str)
        }
        if not manifest_tables:
            raise ManifestMismatchError("manifest declares no tables")

        missing = manifest_tables - ddl_tables
        if missing:
            raise ManifestMismatchError(
                f"released DDL does not create manifest tables: {sorted(missing)}"
            )

    def _require_database(self) -> Database:
        if self._database is None:
            raise MigrationError("a Database instance is required to apply migrations")
        return self._database

    async def applied(self) -> dict[int, str]:
        database = self._require_database()
        await self.ensure_tracking_table()
        async with database.engine.connect() as connection:
            result = await connection.execute(
                text("SELECT version, checksum FROM public.schema_migrations")
            )
            return {int(row[0]): str(row[1]) for row in result.all()}

    async def ensure_tracking_table(self) -> None:
        database = self._require_database()
        async with database.engine.begin() as connection:
            await connection.exec_driver_sql(_TRACKING_DDL)

    async def apply_pending(self) -> list[MigrationResult]:
        database = self._require_database()
        released = self.validate()
        await self.ensure_tracking_table()
        applied = await self.applied()
        released_by_version = {migration.version: migration for migration in released}

        for version, checksum in applied.items():
            migration = released_by_version.get(version)
            if migration is None:
                raise MigrationOrderError(
                    f"applied migration {version:04d} is not in the released set"
                )
            if migration.checksum != checksum:
                raise MigrationChecksumError(
                    f"{migration.filename}: checksum changed after application "
                    "(migrations are forward-only)"
                )

        max_applied = max(applied, default=0)
        results: list[MigrationResult] = []
        for migration in released:
            if migration.version in applied:
                results.append(
                    MigrationResult(
                        version=migration.version,
                        name=migration.name,
                        applied=False,
                        checksum=migration.checksum,
                    )
                )
                continue
            if migration.version < max_applied:
                raise MigrationOrderError(
                    f"{migration.filename} is unapplied but a later migration is applied"
                )

            async with database.engine.begin() as connection:
                for statement in split_sql_statements(migration.executable_sql):
                    if not _strip_comments(statement).strip():
                        continue
                    await connection.exec_driver_sql(statement)
                await connection.execute(
                    text(
                        "INSERT INTO public.schema_migrations (version, name, checksum) "
                        "VALUES (:version, :name, :checksum)"
                    ),
                    {
                        "version": migration.version,
                        "name": migration.name,
                        "checksum": migration.checksum,
                    },
                )
            results.append(
                MigrationResult(
                    version=migration.version,
                    name=migration.name,
                    applied=True,
                    checksum=migration.checksum,
                )
            )
        return results
