import asyncio
from fastapi import APIRouter, Request, Query
router = APIRouter(prefix="/api", tags=["system"])

@router.get("/events")
async def events(request: Request, limit: int = Query(100, ge=1, le=1000),
                 before: int | None = Query(None, ge=1)):
    return await asyncio.to_thread(request.app.state.engine.store.list, limit, before)

@router.get("/health")
async def health():
    return {"status": "ok", "service": "aeris"}

@router.get("/system/status")
async def status(request: Request):
    return request.app.state.engine.status()

