import asyncio
import json
from app.websocket.manager import ConnectionManager

def test_slow_client_keeps_only_latest_snapshot():
    manager = ConnectionManager()
    queue = manager.subscribe()
    for sequence in range(100):
        manager.publish({"type":"detection_update","sequence":sequence})
    assert queue.qsize() == 1
    assert json.loads(queue.get_nowait())["sequence"] == 99
    manager.unsubscribe(queue)
    assert not manager.clients

def test_idle_heartbeat(client):
    with client.websocket_connect("/ws/live") as ws:
        assert ws.receive_json()["type"] == "system_status"
        heartbeat = ws.receive_json()
        assert heartbeat["type"] == "system_status"
        assert not heartbeat["status"]["running"]

def test_upload_size_limit(client):
    client.app.state.engine.settings.upload_limit_mb = 1
    response = client.post("/api/video/upload",files={"file":("large.mp4",b"0"*(1024*1024+1))})
    assert response.status_code == 413
    folder = client.app.state.engine.settings.resolve(client.app.state.engine.settings.upload_directory)
    assert list(folder.iterdir()) == []

