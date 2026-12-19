"""NEXUS SQLAlchemy models — one class per table (ARCHITECTURE.md section 5.2).

Importing this package registers all tables on ``Base.metadata`` so
Alembic autogenerate and ``Base.metadata.create_all`` see the full DAG:

    users -> sessions / api_keys -> sources -> entities
    -> observations / relationships -> investigations
    -> investigation_entities -> saved_searches / watchlists
    -> watchlist_items -> notifications -> audit_logs
"""

from apps.api.src.models.api_keys import ApiKey
from apps.api.src.models.audit_logs import AuditLog
from apps.api.src.models.entities import Entity
from apps.api.src.models.investigation_entities import InvestigationEntity
from apps.api.src.models.investigations import Investigation
from apps.api.src.models.notifications import Notification
from apps.api.src.models.observations import Observation
from apps.api.src.models.relationships import Relationship
from apps.api.src.models.saved_searches import SavedSearch
from apps.api.src.models.sessions import Session
from apps.api.src.models.sources import Source
from apps.api.src.models.users import User
from apps.api.src.models.watchlist_items import WatchlistItem
from apps.api.src.models.watchlists import Watchlist

__all__ = [
    "ApiKey",
    "AuditLog",
    "Entity",
    "Investigation",
    "InvestigationEntity",
    "Notification",
    "Observation",
    "Relationship",
    "SavedSearch",
    "Session",
    "Source",
    "User",
    "Watchlist",
    "WatchlistItem",
]
