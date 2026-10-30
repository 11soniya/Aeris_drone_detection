from .detector import Detection

class YoloDetector:
    def __init__(self, settings):
        path = settings.resolve(settings.model_path)
        if not path.is_file():
            raise ValueError(f"Drone model not found: {path}. Add trained weights or use Demo.")
        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise ValueError("YOLO is not installed. Install requirements-yolo.txt first.") from exc
        self.settings = settings
        self.model = YOLO(str(path), task="detect")
        accepted = {name.strip().lower() for name in settings.drone_class_names.split(",")}
        self.class_ids = [int(i) for i, name in self.model.names.items() if name.lower() in accepted]
        if not self.class_ids:
            raise ValueError("The model has no configured drone class. Set DRONE_CLASS_NAMES to its exact class names.")

    def detect(self, frame, timestamp):
        result = self.model.predict(
            frame, conf=self.settings.confidence_threshold,
            imgsz=self.settings.inference_resolution, device=self.settings.device,
            half=self.settings.half_precision, classes=self.class_ids, verbose=False)[0]
        if result.boxes is None:
            return []
        boxes = result.boxes.xyxy.cpu().tolist()
        scores = result.boxes.conf.cpu().tolist()
        return [Detection(box, float(score)) for box, score in zip(boxes, scores)]

