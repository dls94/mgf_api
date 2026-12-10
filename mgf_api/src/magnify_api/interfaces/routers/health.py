from fastapi import APIRouter

router = APIRouter(prefix="/api/v1/health", tags=["health"])


@router.get("")
async def health() -> dict[str, str]:
    """Sonde de vie utilisée par Docker et le reverse proxy."""
    return {"status": "ok"}
