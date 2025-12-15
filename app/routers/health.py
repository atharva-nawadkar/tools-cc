# app/routers/health.py
from fastapi import APIRouter

router = APIRouter(prefix="/health", tags=["Health"])


@router.get("")
def read_health():
    """Liveness probe. Public via public.map.json."""
    return {"status": "ok"}



