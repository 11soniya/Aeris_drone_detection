import time
import cv2

class VideoManager:
    def __init__(self, source, frame_skip=0):
        self.webcam = isinstance(source, int)
        self.capture = cv2.VideoCapture(source)
        if not self.capture.isOpened():
            self.capture.release()
            raise ValueError("Cannot open video source. Check camera permissions or video encoding.")
        self.capture.set(cv2.CAP_PROP_BUFFERSIZE, 1)
        self.fps = self.capture.get(cv2.CAP_PROP_FPS)
        if not 1 <= self.fps <= 240:
            self.fps = 30.
        self.skip = frame_skip
        self.interval = (1 + frame_skip) / self.fps
        self.frame_index = 0
        self.started = time.perf_counter()

    def read(self):
        for _ in range(self.skip):
            if not self.capture.grab():
                if self.webcam:
                    raise RuntimeError("Camera disconnected")
                return None
            self.frame_index += 1
        ok, frame = self.capture.read()
        if not ok:
            if self.webcam:
                raise RuntimeError("Camera disconnected or frame capture failed")
            return None
        self.frame_index += 1
        timestamp = time.perf_counter() - self.started if self.webcam else self.frame_index / self.fps
        # Bound JPEG transport and tracker geometry independently of YOLO resolution.
        h, w = frame.shape[:2]
        scale = min(1., 1280 / w, 720 / h)
        if scale < 1:
            frame = cv2.resize(frame, (int(w * scale), int(h * scale)))
        return frame, timestamp

    def close(self):
        self.capture.release()

