from collections import deque
from dataclasses import dataclass, field
from typing import Protocol
import numpy as np
from scipy.optimize import linear_sum_assignment
from .detector import Detection

@dataclass
class Track:
    id: int
    detection: Detection
    last_seen: float
    history: deque = field(default_factory=lambda: deque(maxlen=90))
    visible: bool = True
    velocity: np.ndarray = field(default_factory=lambda: np.zeros(2))

class Tracker(Protocol):
    def update(self, detections: list[Detection], timestamp: float) -> list[Track]: ...

class MotionTracker:
    """One-to-one Hungarian association with motion prediction and a distance gate.
    IDs are session-monotonic and never recycled, including after source changes.
    Geometric association is conservative but cannot guarantee identity through crossings.
    """
    def __init__(self, max_age=3.0, gate=110):
        self.max_age, self.gate = max_age, gate
        self.tracks = {}
        self.next_id = 1

    def reset(self):
        self.tracks.clear()

    def update(self, detections, timestamp):
        self.tracks = {k: t for k, t in self.tracks.items()
                       if timestamp - t.last_seen <= self.max_age}
        previous = list(self.tracks.values())
        for track in previous:
            track.visible = False
        matched = set()
        if previous and detections:
            predicted = np.array([np.array(t.detection.center) +
                                  t.velocity * (timestamp - t.last_seen) for t in previous])
            centers = np.array([d.center for d in detections])
            costs = np.linalg.norm(predicted[:, None, :] - centers[None, :, :], axis=2)
            # Gate before assignment so impossible pairs cannot steal valid matches.
            gated = np.where(costs <= self.gate, costs, 1e9)
            rows, cols = linear_sum_assignment(gated)
            for row, col in zip(rows, cols):
                if gated[row, col] >= 1e9:
                    continue
                track, detection = previous[row], detections[col]
                dt = timestamp - track.last_seen
                if dt > 0:
                    measured = (np.array(detection.center) - track.detection.center) / dt
                    track.velocity = .65 * measured + .35 * track.velocity
                track.detection, track.last_seen, track.visible = detection, timestamp, True
                track.history.append((timestamp, *detection.center))
                matched.add(col)
        for index, detection in enumerate(detections):
            if index not in matched:
                track = Track(self.next_id, detection, timestamp)
                track.history.append((timestamp, *detection.center))
                self.tracks[track.id] = track
                self.next_id += 1
        return list(self.tracks.values())

