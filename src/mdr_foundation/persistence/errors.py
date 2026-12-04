"""Errors raised by the persistence base."""


class PersistenceError(Exception):
    """Base error for persistence concerns."""


class DatabaseConnectionError(PersistenceError):
    """Raised when the database cannot be reached after bounded retries."""


class RepositoryError(PersistenceError):
    """Base error for repository operations."""


class TenantIsolationError(RepositoryError):
    """Raised when an operation is not explicitly tenant-scoped."""


class MigrationError(PersistenceError):
    """Base error for migration discovery/application."""


class MigrationOrderError(MigrationError):
    """Raised when migration numbering is invalid or out of order."""


class DestructiveMigrationError(MigrationError):
    """Raised when a released migration contains destructive DDL/DML."""


class DuplicateTableError(MigrationError):
    """Raised when a table is created by more than one released migration."""


class ManifestMismatchError(MigrationError):
    """Raised when released DDL does not cover the persistence manifest."""


class MigrationChecksumError(MigrationError):
    """Raised when an applied migration's contents changed (forward-only)."""
