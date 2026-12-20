"""Importe tous les modèles pour qu'Alembic voie le schéma complet."""

from app.modules.assessments import models as assessments
from app.modules.booking import models as booking
from app.modules.classroom import models as classroom
from app.modules.courses import models as courses
from app.modules.moderation import models as moderation
from app.modules.notifications import models as notifications
from app.modules.resources import models as resources
from app.modules.teachers import models as teachers
from app.modules.users import models as users

__all__ = [
    "assessments",
    "booking",
    "classroom",
    "courses",
    "moderation",
    "notifications",
    "resources",
    "teachers",
    "users",
]
