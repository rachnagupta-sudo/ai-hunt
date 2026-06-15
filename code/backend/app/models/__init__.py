"""SQLAlchemy ORM models. Importing this package registers all models on
`app.db.Base.metadata` so Alembic autogenerate sees them.
"""

from app.models.audit import AuditLog
from app.models.bookmark import Bookmark
from app.models.news import NewsItem
from app.models.profile import Profile
from app.models.review import Review
from app.models.taxonomy import TaxonomyTerm
from app.models.tool import Tool
from app.models.user import User

__all__ = [
    "AuditLog",
    "Bookmark",
    "NewsItem",
    "Profile",
    "Review",
    "TaxonomyTerm",
    "Tool",
    "User",
]
