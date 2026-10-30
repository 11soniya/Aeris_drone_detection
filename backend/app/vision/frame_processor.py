import base64
import time
from .detector import MockDetector

class FrameProcessor:
    def __init__(self, settings):
        self.settings = settings
        self.detector = MockDetector()
        self.video = None
        self.mode = "demo"
        self.started = time.perf_counter()

    def close(self):
        if self.video:
            self.video.close()
            self.video = None

    def open(self, mode, source=None):
        self.close()
        self.mode = mode
        if mode == "demo":
            self.detector = MockDetector()
        else:
            from .yolo import YoloDetector
            from .video import VideoManager
            detector = YoloDetector(self.settings)
            video = VideoManager(source, self.settings.frame_skip)
            self.detector, self.video = detector, video
        self.started = time.perf_counter()

    def step(self):
        import cv2
        import numpy as np
        if self.mode == "demo":
            timestamp = time.perf_counter() - self.started
            frame = np.zeros((540, 960, 3), dtype=np.uint8)
            # Synthetic scene is clearly labeled in both video and UI.
            for y in range(540):
                frame[y, :] = (45 + y // 13, 37 + y // 16, 25 + y // 20)
            cv2.rectangle(frame, (0, 418), (960, 540), (36, 44, 40), -1)
            cv2.putText(frame, "SYNTHETIC TRAINING SCENE", (24, 510),
                        cv2.FONT_HERSHEY_SIMPLEX, .45, (130, 148, 143), 1)
            for x in range(0, 960, 120):
                cv2.line(frame, (x, 418), (x-100, 540), (47, 56, 51), 1)
        else:
            item = self.video.read()
            if item is None:
                return None
            frame, timestamp = item
        begin = time.perf_counter()
        detections = self.detector.detect(frame, timestamp)
        latency = (time.perf_counter() - begin) * 1000
        if self.mode == "demo":
            for detection in detections:
                x, y = map(int, detection.center)
                cv2.line(frame, (x-17, y-9), (x+17, y+9), (190, 207, 213), 2)
                cv2.line(frame, (x-17, y+9), (x+17, y-9), (190, 207, 213), 2)
                for dx, dy in [(-17,-9),(17,9),(-17,9),(17,-9)]:
                    cv2.ellipse(frame, (x+dx,y+dy), (9,3), 0, 0, 360, (140, 158, 163), 1)
                cv2.rectangle(frame, (x-5,y-4), (x+5,y+4), (220,230,230), -1)
        height, width = frame.shape[:2]
        ok, jpeg = cv2.imencode(".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, 75])
        if not ok:
            raise RuntimeError("Failed to encode video frame")
        return dict(detections=detections, timestamp=timestamp, width=width, height=height,
                    frame=base64.b64encode(jpeg).decode("ascii"), latency=latency)

