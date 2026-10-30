from dataclasses import dataclass
from typing import Protocol
import math

@dataclass
class Detection:
    bbox: list[float]
    confidence: float
    label: str = "drone"

    @property
    def center(self):
        x1, y1, x2, y2 = self.bbox
        return [(x1 + x2) / 2, (y1 + y2) / 2]

class Detector(Protocol):
    def detect(self, frame, timestamp: float) -> list[Detection]: ...

class MockDetector:
    """Synthetic image-space objects; no ground-truth IDs are passed to tracking."""
    def detect(self, frame, timestamp):
        result = []
        for i in range(3):
            # Drone 01 disappears for two seconds each 24-second cycle.
            if i == 0 and 16 <= timestamp % 24 < 18:
                continue
            x = 480 + 300 * math.sin(timestamp * 0.10 + i * 2.1)
            y = 250 + 125 * math.sin(timestamp * 0.14 + i * 1.7)
            result.append(Detection([x-27, y-16, x+27, y+16], 0.94 - i * 0.025))
        return result

