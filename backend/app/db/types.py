"""
Cross-dialect JSON column type.

Uses native JSONB on PostgreSQL (production/Docker/K8s target) and falls back
to generic JSON elsewhere (e.g. SQLite, used only for fast local unit tests).
"""
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import JSON, TypeDecorator


class PortableJSON(TypeDecorator):
    impl = JSON
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == "postgresql":
            return dialect.type_descriptor(JSONB())
        return dialect.type_descriptor(JSON())
