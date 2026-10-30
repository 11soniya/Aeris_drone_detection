import io
import time
import pytest
from starlette.websockets import WebSocketDisconnect

def wait_targets(client):
    for _ in range(100):
        targets = client.get("/api/targets").json()
        if targets: return targets
        time.sleep(.02)
    pytest.fail("Demo did not produce tracks")

def test_health_validation_and_not_found(client):
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/targets/999").status_code == 404
    assert client.post("/api/targets/999/select").status_code == 404
    assert client.post("/api/video/start", json={"mode":"remote"}).status_code == 422
    assert client.post("/api/video/start", json={"mode":"webcam","camera_index":-1}).status_code == 422
    assert client.get("/api/events?limit=1001").status_code == 422

def test_full_operator_workflow_and_logging(client):
    assert client.post("/api/video/start",json={"mode":"demo"}).status_code == 200
    target_id = wait_targets(client)[0]["id"]
    assert client.post(f"/api/targets/{target_id}/confirm").status_code == 409
    assert client.post(f"/api/targets/{target_id}/select").status_code == 200
    response = client.post(f"/api/targets/{target_id}/confirm").json()
    assert response["simulation"]["active"]
    assert response["type"] == "target_confirmed"
    assert client.get(f"/api/targets/{target_id}").json()["state"] == "LOCKED"
    assert client.post(f"/api/targets/{target_id}/reject").status_code == 200
    events = client.get("/api/events").json()
    assert {"target_selected","target_confirmed","target_rejected"} <= {e["type"] for e in events}
    assert client.post("/api/video/stop").json()["targets"] == []
    assert not client.get("/api/system/status").json()["running"]

def test_websocket_snapshots_and_cleanup(client):
    with client.websocket_connect("/ws/live") as websocket:
        initial = websocket.receive_json()
        assert initial["type"] == "system_status"
        client.post("/api/video/start",json={"mode":"demo"})
        for _ in range(30):
            message = websocket.receive_json()
            if message["targets"]:
                break
        assert message["type"] == "detection_update"
        assert len(message["targets"]) == 3
        assert message["video"]["frame"]
        assert message["targets"][0]["trajectory"]["label"] == "Image-space trajectory estimate"

def test_websocket_rejects_untrusted_origin(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/live", headers={"origin":"https://unknown.example"}):
            pass

def test_upload_validation(client):
    assert client.post("/api/video/upload",files={"file":("bad.exe",b"abc")}).status_code == 415
    assert client.post("/api/video/upload",files={"file":("bad.mp4",b"abc")}).status_code == 422
    assert client.post("/api/video/start",json={"mode":"upload","upload_id":"../../secret.mp4"}).status_code == 422
    assert client.post("/api/video/start",json={"mode":"upload","upload_id":"a"*32+".mp4"}).status_code == 404

def test_missing_model_is_actionable(client):
    response = client.post("/api/video/start",json={"mode":"webcam"})
    assert response.status_code == 400
    assert "model" in response.json()["detail"].lower()
    assert not client.get("/api/system/status").json()["running"]

def test_sqlite_history_persists(settings):
    from fastapi.testclient import TestClient
    from app.main import create_app
    with TestClient(create_app(settings)) as first:
        first.post("/api/video/start",json={"mode":"demo"})
    with TestClient(create_app(settings)) as second:
        assert any("DEMO source started" in e["message"] for e in second.get("/api/events").json())

def test_new_source_uses_new_ids(client):
    client.post("/api/video/start",json={"mode":"demo"})
    old = {t["id"] for t in wait_targets(client)}
    client.post("/api/video/stop")
    client.post("/api/video/start",json={"mode":"demo"})
    assert old.isdisjoint({t["id"] for t in wait_targets(client)})

