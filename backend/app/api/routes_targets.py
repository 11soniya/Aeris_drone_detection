from fastapi import APIRouter, Request, HTTPException
router = APIRouter(prefix="/api/targets", tags=["targets"])

@router.get("")
async def targets(request: Request):
    return request.app.state.engine.targets()

@router.get("/{target_id}")
async def target(target_id: int, request: Request):
    item = next((t for t in request.app.state.engine.targets() if t["id"] == target_id), None)
    if item is None:
        raise HTTPException(404, "Target is no longer available")
    return item

@router.post("/{target_id}/{action}")
async def action(target_id: int, action: str, request: Request):
    if action not in {"select", "confirm", "reject", "release"}:
        raise HTTPException(404, "Unknown action")
    try:
        return await request.app.state.engine.action(target_id, action)
    except KeyError:
        raise HTTPException(404, "Target is no longer available")
    except ValueError as exc:
        raise HTTPException(409, str(exc))

