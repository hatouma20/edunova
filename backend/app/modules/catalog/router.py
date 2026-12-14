from fastapi import APIRouter

from app.modules.catalog.data import CATALOG

router = APIRouter(prefix="/catalog", tags=["catalog"])


@router.get("")
def catalog() -> dict[str, list[dict[str, str]]]:
    return CATALOG
