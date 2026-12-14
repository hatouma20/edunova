"""Importe tous les modèles pour qu'Alembic voie le schéma complet."""

from app.modules.users import models as users

__all__ = ["users"]
