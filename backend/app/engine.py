import asyncio
import logging
import time
from collections import deque
from datetime import datetime, timezone
from .vision.frame_processor import FrameProcessor
from .vision.tracker import MotionTracker
from .vision.trajectory import estimate
from .targets.state_manager import StateManager
from .simulation.simulator import simulate
from .database.database import EventStore
from .websocket.manager import ConnectionManager

log = logging.getLogger(__name__)

class Engine:
    def __init__(self, settings):
        self.settings = settings
        self.store = EventStore(settings.resolve(settings.database_path))
        self.events = deque(reversed(self.store.list(80)), maxlen=80)
        self.manager = ConnectionManager()
        self.states = StateManager(self.emit)
        self.tracker = MotionTracker(settings.tracking_max_age, settings.tracking_gate_pixels)
        self.processor = FrameProcessor(settings)
        self.lock = asyncio.Lock()
        self.running = False
        self.closed = False
        self.task = None
        self.mode = "demo"
        self.error = None
        self.frame = None
        self.width, self.height = 960, 540
        self.fps, self.latency = 0., 0.
        self.track_data = []
        self.sequence = 0
        self.last_frame_at = None
        self.last_idle_broadcast = 0.

    def emit(self, kind, target_id, message):
        self.events.append(self.store.append(kind, target_id, message))

    def status(self):
        return dict(running=self.running, mode=self.mode, error=self.error,
                    fps=round(self.fps, 1), inference_ms=round(self.latency, 1),
                    active_targets=sum(t["visible"] for t in self.track_data),
                    state="TRACKING" if self.track_data and self.running else "SEARCHING",
                    detector="MOCK" if self.mode == "demo" else "YOLO",
                    prediction_horizon=self.settings.prediction_horizon,
                    last_frame_at=self.last_frame_at)

    def targets(self):
        return [{**data, "state": self.states.targets[data["id"]].state,
                 "selected": data["id"] == self.states.selected_id}
                for data in self.track_data if data["id"] in self.states.targets]

    def snapshot(self, kind="detection_update"):
        targets = self.targets()
        return dict(type=kind, sequence=self.sequence, timestamp=datetime.now(timezone.utc).isoformat(),
                    targets=targets, selected_id=self.states.selected_id, status=self.status(),
                    video=dict(frame=self.frame, width=self.width, height=self.height),
                    simulation=simulate(targets, self.width, self.height, self.settings.simulation_mode),
                    events=list(reversed(self.events)))

    async def start(self, mode="demo", source=None):
        async with self.lock:
            self.running = False
            self.states.reset()
            self.tracker.reset()
            self.track_data = []
            self.frame = None
            self.fps, self.latency = 0., 0.
            self.last_frame_at = None
            try:
                await asyncio.to_thread(self.processor.open, mode, source)
            except Exception as exc:
                self.error = str(exc)
                self.emit("system_error", None, f"Source start failed: {exc}")
                self.manager.publish(self.snapshot("system_status"))
                raise ValueError(str(exc)) from exc
            self.mode, self.error, self.running = mode, None, True
            self.emit("system_status", None, f"{mode.upper()} source started")
            self.manager.publish(self.snapshot("system_status"))

    async def stop(self):
        async with self.lock:
            self.running = False
            await asyncio.to_thread(self.processor.close)
            self.states.reset()
            self.tracker.reset()
            self.track_data = []
            self.frame = None
            self.fps = 0.
            self.emit("system_status", None, "Video stopped; all tracks released")
            self.manager.publish(self.snapshot("system_status"))

    async def action(self, target_id, action):
        async with self.lock:
            self.states.action(target_id, action)
            kind = {"select":"target_selected", "confirm":"target_confirmed",
                    "reject":"target_rejected", "release":"target_released"}[action]
            snapshot = self.snapshot(kind)
            self.manager.publish(snapshot)
            return snapshot

    async def run(self):
        previous = None
        while not self.closed:
            begin = time.perf_counter()
            interval = 1 / self.settings.websocket_fps
            async with self.lock:
                if self.running:
                    try:
                        result = await asyncio.to_thread(self.processor.step)
                        if result is None:
                            self.running = False
                            await asyncio.to_thread(self.processor.close)
                            self.states.reset()
                            self.tracker.reset()
                            self.track_data = []
                            self.frame = None
                            self.fps = 0.
                            self.emit("system_status", None, "End of video; tracks released")
                        else:
                            tracks = self.tracker.update(result["detections"], result["timestamp"])
                            self.states.sync(tracks)
                            now_iso = datetime.now(timezone.utc).isoformat()
                            self.track_data = [
                                dict(id=t.id, track_id=t.id, **{"class":t.detection.label},
                                     confidence=t.detection.confidence, bbox=t.detection.bbox,
                                     center=t.detection.center, visible=t.visible,
                                     timestamp=now_iso, last_seen=t.last_seen,
                                     trajectory=estimate(t.history, self.settings.prediction_horizon))
                                for t in tracks]
                            self.frame, self.width, self.height = result["frame"], result["width"], result["height"]
                            self.latency = result["latency"]
                            now = time.perf_counter()
                            self.fps = 1 / (now - previous) if previous else 0.
                            previous = now
                            self.last_frame_at = now_iso
                            self.sequence += 1
                            if self.processor.video and self.mode == "upload":
                                interval = max(interval, self.processor.video.interval)
                        self.manager.publish(self.snapshot())
                    except Exception as exc:
                        log.exception("Frame processing failed")
                        self.running = False
                        self.error = str(exc)
                        await asyncio.to_thread(self.processor.close)
                        self.states.reset()
                        self.tracker.reset()
                        self.track_data = []
                        self.frame = None
                        self.fps = 0.
                        self.emit("system_error", None, f"Processing stopped: {exc}")
                        self.manager.publish(self.snapshot("system_status"))
                else:
                    previous = None
                    if begin - self.last_idle_broadcast >= 1:
                        self.manager.publish(self.snapshot("system_status"))
                        self.last_idle_broadcast = begin
            await asyncio.sleep(max(.001, interval - (time.perf_counter() - begin)))

    async def close(self):
        self.closed = True
        if self.task:
            await self.task
        await self.stop()
        self.store.close()

