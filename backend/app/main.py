import asyncio
from contextlib import asynccontextmanager, suppress
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from .config import Settings
from .engine import Engine
from .api import routes_targets, routes_events, routes_video

def create_app(settings=None):
    settings = settings or Settings()

    @asynccontextmanager
    async def lifespan(app):
        engine = Engine(settings)
        app.state.engine = engine
        engine.task = asyncio.create_task(engine.run())
        try:
            if settings.video_source == "demo":
                await engine.start()
            yield
        finally:
            await engine.close()

    app = FastAPI(title="AERIS Drone Monitor", version="0.1.0", lifespan=lifespan)
    app.add_middleware(CORSMiddleware, allow_origins=settings.allowed_origins,
                       allow_methods=["GET", "POST"], allow_headers=["Content-Type"])
    app.include_router(routes_targets.router)
    app.include_router(routes_events.router)
    app.include_router(routes_video.router)

    @app.websocket("/ws/live")
    async def live(socket: WebSocket):
        origin = socket.headers.get("origin")
        if origin and origin not in settings.allowed_origins:
            await socket.close(code=1008)
            return
        await socket.accept()
        engine = app.state.engine
        queue = engine.manager.subscribe()

        async def send():
            await socket.send_json(engine.snapshot("system_status"))
            while True:
                await socket.send_text(await queue.get())

        async def receive():
            while True:
                await socket.receive_text()

        tasks = [asyncio.create_task(send()), asyncio.create_task(receive())]
        try:
            done, pending = await asyncio.wait(tasks, return_when=asyncio.FIRST_COMPLETED)
            for task in done:
                with suppress(WebSocketDisconnect, RuntimeError):
                    task.result()
        finally:
            engine.manager.unsubscribe(queue)
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    return app

app = create_app()

