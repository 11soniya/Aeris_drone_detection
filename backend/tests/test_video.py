import cv2
import numpy as np
from app.vision.video import VideoManager
from app.vision.yolo import YoloDetector
from app.vision.detector import Detection

def make_video(path, frames=8):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"MJPG"), 20, (320,240))
    assert writer.isOpened()
    for i in range(frames):
        writer.write(np.full((240,320,3), (i*20)%256, dtype=np.uint8))
    writer.release()

def test_video_time_and_end_of_file(tmp_path):
    path = tmp_path / "sample.avi"
    make_video(path,4)
    video = VideoManager(str(path),frame_skip=1)
    frame, timestamp = video.read()
    assert frame.shape == (240,320,3)
    assert timestamp == .1
    assert video.read()[1] == .2
    assert video.read() is None
    video.close()

def test_upload_and_processing_pipeline(client, tmp_path, monkeypatch):
    path = tmp_path / "sample.avi"
    make_video(path,40)
    monkeypatch.setattr(YoloDetector,"__init__",lambda self,settings:None)
    monkeypatch.setattr(YoloDetector,"detect",lambda self,frame,timestamp:[Detection([30,30,80,60],.9)])
    with path.open("rb") as file:
        response = client.post("/api/video/upload",files={"file":("sample.avi",file,"video/avi")})
    assert response.status_code == 200
    assert client.post("/api/video/start",json={"mode":"upload","upload_id":response.json()["upload_id"]}).status_code == 200
    with client.websocket_connect("/ws/live") as ws:
        for _ in range(30):
            payload = ws.receive_json()
            if payload["targets"]: break
        assert payload["targets"][0]["center"] == [55,45]
        assert payload["video"]["width"] == 320
        assert payload["status"]["detector"] == "YOLO"

