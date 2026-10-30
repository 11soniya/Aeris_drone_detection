import asyncio
import re
from pathlib import Path
from typing import Literal
from uuid import uuid4
from fastapi import APIRouter, Request, HTTPException, UploadFile, File
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/video", tags=["video"])
EXTENSIONS = {".mp4", ".mov", ".avi", ".mkv", ".webm"}

class StartVideo(BaseModel):
    mode: Literal["demo", "webcam", "upload"] = "demo"
    camera_index: int = Field(0, ge=0, le=10)
    upload_id: str | None = None

@router.post("/start")
async def start(body: StartVideo, request: Request):
    engine = request.app.state.engine
    source = None
    if body.mode == "webcam":
        source = body.camera_index
    if body.mode == "upload":
        if not body.upload_id or not re.fullmatch(r"[a-f0-9]{32}\.(mp4|mov|avi|mkv|webm)", body.upload_id):
            raise HTTPException(422, "Upload a video first")
        source = engine.settings.resolve(engine.settings.upload_directory) / body.upload_id
        if not source.is_file():
            raise HTTPException(404, "Uploaded video not found")
        source = str(source)
    try:
        await engine.start(body.mode, source)
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    return engine.snapshot("system_status")

@router.post("/stop")
async def stop(request: Request):
    engine = request.app.state.engine
    await engine.stop()
    return engine.snapshot("system_status")

@router.post("/upload")
async def upload(request: Request, file: UploadFile = File(...)):
    engine = request.app.state.engine
    suffix = Path(file.filename or "").suffix.lower()
    if suffix not in EXTENSIONS:
        await file.close()
        raise HTTPException(415, "Choose MP4, MOV, AVI, MKV, or WebM")
    folder = engine.settings.resolve(engine.settings.upload_directory)
    folder.mkdir(parents=True, exist_ok=True)
    if len(list(folder.iterdir())) >= 20:
        await file.close()
        raise HTTPException(507, "Upload storage is full. Stop video and clear backend/data/uploads.")
    upload_id = uuid4().hex + suffix
    path = folder / upload_id
    total = 0
    try:
        with path.open("wb") as output:
            while chunk := await file.read(1024 * 1024):
                total += len(chunk)
                if total > engine.settings.upload_limit_mb * 1024 * 1024:
                    raise HTTPException(413, f"Video exceeds {engine.settings.upload_limit_mb} MB")
                await asyncio.to_thread(output.write, chunk)
        def validate():
            import cv2
            capture = cv2.VideoCapture(str(path))
            try:
                ok, _ = capture.read()
                return ok
            finally:
                capture.release()
        if not await asyncio.to_thread(validate):
            raise HTTPException(422, "Video is empty, corrupt, or uses an unsupported codec")
    except BaseException:
        path.unlink(missing_ok=True)
        raise
    finally:
        await file.close()
    engine.emit("video_uploaded", None, f"Video uploaded ({total} bytes)")
    return {"upload_id": upload_id, "bytes": total}

