"""Persistence base: async Database, tenant-safe Repository and migrations."""

from mdr_foundation.persistence.database import (
    Database,
    DatabaseRetryPolicy,
    DatabaseSettings,
    compute_db_backoff_ms,
    normalize_dsn,
)
from mdr_foundation.persistence.errors import (
    DatabaseConnectionError,
    DestructiveMigrationError,
    DuplicateTableError,
    ManifestMismatchError,
    MigrationChecksumError,
    MigrationError,
    MigrationOrderError,
    PersistenceError,
    RepositoryError,
    TenantIsolationError,
)
from mdr_foundation.persistence.migrations import (
    Migration,
    MigrationResult,
    MigrationRunner,
    default_migrations_dir,
)
from mdr_foundation.persistence.repository import Repository, apply_tenant_scope

__all__ = [
    "Database",
    "DatabaseConnectionError",
    "DatabaseRetryPolicy",
    "DatabaseSettings",
    "DestructiveMigrationError",
    "DuplicateTableError",
    "ManifestMismatchError",
    "Migration",
    "MigrationChecksumError",
    "MigrationError",
    "MigrationOrderError",
    "MigrationResult",
    "MigrationRunner",
    "PersistenceError",
    "Repository",
    "RepositoryError",
    "TenantIsolationError",
    "apply_tenant_scope",
    "compute_db_backoff_ms",
    "default_migrations_dir",
    "normalize_dsn",
]
