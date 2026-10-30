# AERIS · Drone observation MVP

A local, human-in-the-loop drone monitoring application. React displays timestamped video frames, persistent track IDs, image-space trajectories, operator review, and a **screen-only camera simulation**. FastAPI owns every target state and records events in SQLite.

## Quick start (Windows PowerShell)

Python 3.10+ and Node.js 20.19+ are required. This workspace was verified with Python 3.13.

From the project folder:

~~~powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
Copy-Item backend/.env.example backend/.env
cd frontend
npm install
~~~

Backend terminal:

~~~powershell
cd C:\Users\Soniya\Downloads\drone-monitor\backend
..\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
~~~

Frontend terminal:

~~~powershell
cd C:\Users\Soniya\Downloads\drone-monitor\frontend
npm run dev
~~~

Open **http://127.0.0.1:5173**. API documentation: **http://127.0.0.1:8000/docs**.
With the environment activated, use `python -m uvicorn app.main:app --reload`. Uvicorn requires the `:app` entry point after the module name.

On Linux/macOS, activate with `source .venv/bin/activate`, use `python -m pip install -r backend/requirements-dev.txt`, and run the same Uvicorn/Vite commands in backend/frontend respectively.

## Try the complete workflow

1. The backend starts in Demo mode with three moving synthetic drones.
2. Click a bounding box or a row in Detected objects. This records SELECTED then AWAITING_CONFIRMATION.
3. Click **Confirm track**. The backend changes that track to LOCKED. The virtual camera indicator follows it.
4. Demo drone 01 disappears for two seconds at seconds 16–18 of each 24-second cycle. Confirm it to exercise TEMPORARILY_LOST → REACQUIRED → LOCKED. The simulator idles during loss.
5. Reject or release a track. Rejected tracks require another selection and explicit confirmation.
6. Stop monitoring to release all tracks. Start again to create new IDs within the current backend session.
7. Filter Activity log or export the most recent 1,000 events as JSON.

Tracks that disappear longer than TRACKING_MAX_AGE expire; a replacement gets a new ID and is **never automatically confirmed**. Confidence never causes a lock. Only one track may be confirmed at a time. Confirmation of another track releases the previous one. Lost pending selections require a fresh review.

## Architecture

~~~text
React / Vite dashboard
    REST operator actions + bounded WebSocket snapshots
FastAPI
    FrameProcessor → Detector protocol → MotionTracker
        → StateManager → Trajectory estimator → ConnectionManager
        → SQLite EventStore
        → screen-only simulation
    VideoManager → webcam / uploaded file
~~~

- **vision/detector.py** defines a replaceable detector protocol and synthetic detector.
- **vision/yolo.py** adapts Ultralytics inference without coupling the dashboard to its results.
- **vision/tracker.py** provides a tracker protocol and a lightweight motion-predicted Hungarian association tracker. It assigns detections one-to-one, gates implausible matches, keeps bounded histories, and expires old tracks.
- **vision/trajectory.py** estimates velocity with time-based least squares on recent positions and linearly extrapolates a configurable horizon.
- **targets/state_manager.py** validates transitions and operator actions.
- **engine.py** coordinates processing; capture, inference, and JPEG encoding run off the ASGI event loop. Source changes and state mutation are serialized.
- **websocket/manager.py** retains only the newest queued snapshot per browser. Slow clients cannot create a backlog. Each snapshot contains recent durable events, all targets, status, simulation, and the matching frame.
- **database/database.py** initializes SQLite automatically with WAL and parameterized queries.
- Frontend components separately implement video, SVG detection overlays, review, metrics, trajectories, simulation, and event history. Reconnecting/stale clients disable operator actions.

Coordinates refer to the streamed image, resized to at most 1280 × 720. Velocity is pixels/second. Direction is 0° right, 90° down. Prediction is an **Image-space trajectory estimate**, with no depth, physical speed, geolocation, or interception calculations.

## Real model setup

Demo mode does not install or require PyTorch or a model.

For webcam/upload inference:

~~~powershell
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-yolo.txt
~~~

Place your **trained drone detector** at `backend/models/drone.pt`, or change MODEL_PATH in `backend/.env`. Set DRONE_CLASS_NAMES to the exact comma-separated model label names, such as `drone,uav`. Models without a matching label are rejected. Generic COCO weights are not substituted as drone detectors.

The adapter calls Ultralytics `model.predict` and reads `boxes.xyxy` / `boxes.conf`; see [Ultralytics prediction documentation](https://docs.ultralytics.com/modes/predict/). Review the model/library licensing for your distribution. No trained weights are included, and real-world detection quality has not been validated.

## Video and webcam

- **Uploaded video:** choose Uploaded video → Upload video. MP4, MOV, AVI, MKV, and WebM are accepted only when OpenCV can decode a frame. Once uploaded, inference starts automatically. End of video stops processing and releases all tracks.
- Uploads have opaque server-generated filenames; APIs do not accept arbitrary filesystem paths or network camera URLs.
- The default limit is 250 MB/file and 20 stored uploads. Files remain in `backend/data/uploads`. Stop the source before manually removing unneeded uploads.
- **Webcam:** choose Webcam → Switch source/Start monitoring. The UI uses camera index 0 on the **backend machine**, not the browser. The REST start endpoint supports camera_index 0–10.
- Closing or stopping the source releases the OpenCV capture. A camera failure stops processing and surfaces an error.
- Unsupported codecs may need conversion to a conventional H.264 MP4 or MJPEG AVI.
- File velocities use source frame timestamps. Webcam/demo use monotonic elapsed time.

## Configuration

Copy `backend/.env.example` to `backend/.env`; restart the backend after changes.

| Variable | Default | Meaning |
|---|---|---|
| MODEL_PATH | models/drone.pt | Drone-trained weights, relative to backend |
| DRONE_CLASS_NAMES | drone,uav | Accepted model class labels |
| CONFIDENCE_THRESHOLD | 0.45 | Minimum YOLO confidence |
| TRACKING_MAX_AGE | 3.0 | Lost track retention in source-time seconds |
| TRACKING_GATE_PIXELS | 110 | Association distance gate |
| PREDICTION_HORIZON | 1.5 | Image-space extrapolation seconds |
| VIDEO_SOURCE | demo | demo starts automatically; none starts idle |
| WEBSOCKET_FPS | 15 | Maximum processing/publish rate |
| SIMULATION_MODE | true | Enables the on-screen indicator only |
| INFERENCE_RESOLUTION | 640 | YOLO inference image size |
| FRAME_SKIP | 0 | Frames discarded before each real input frame |
| DEVICE | cpu | Ultralytics device; use 0 for CUDA |
| HALF_PRECISION | false | Enable only with supported GPU/model |
| DATABASE_PATH | data/events.sqlite3 | SQLite location |
| UPLOAD_DIRECTORY | data/uploads | Managed uploaded video directory |
| UPLOAD_LIMIT_MB | 250 | Per-file upload limit |
| ALLOWED_ORIGINS | localhost/127.0.0.1:5173 | Browser origin allowlist |

The frontend Vite proxy forwards /api and /ws to port 8000. It has its own PostCSS configuration to avoid inheriting parent-directory settings.

## REST and WebSocket contract

- GET /api/health
- GET /api/system/status
- GET /api/targets
- GET /api/targets/{id}
- POST /api/targets/{id}/select
- POST /api/targets/{id}/confirm
- POST /api/targets/{id}/reject
- POST /api/targets/{id}/release
- POST /api/video/upload (multipart file)
- POST /api/video/start: `{"mode":"demo"}`, `{"mode":"webcam","camera_index":0}`, or `{"mode":"upload","upload_id":"..."}`
- POST /api/video/stop
- GET /api/events?limit=100&before=123 (newest first, exclusive cursor; limit ≤1,000)
- WebSocket /ws/live

WebSocket messages have types detection_update, system_status, and operator action types. Loss, reacquisition, and every state transition appear as typed records in the embedded events array and SQLite. Snapshot payload:

~~~json
{
  "type": "detection_update",
  "sequence": 42,
  "timestamp": "UTC ISO-8601 timestamp",
  "selected_id": 1,
  "targets": [{"id":1,"track_id":1,"class":"drone","state":"LOCKED",
    "confidence":0.94,"visible":true,"bbox":[100,120,180,190],
    "center":[140,155],"trajectory":{"label":"Image-space trajectory estimate"}}],
  "video": {"width":960,"height":540,"frame":"base64 JPEG"},
  "status": {"running":true,"mode":"demo","detector":"MOCK"},
  "simulation": {"active":true,"hardware_connected":false},
  "events": []
}
~~~

The example abbreviates target trajectory/status fields. Frame sequence increments only for processed frames. UTC event timestamps are displayed in browser local time. Idle heartbeats keep connection status accurate. Recent snapshot events are bounded at 80; REST offers durable pagination. REST errors use 404 for missing IDs and 409 for invalid transitions. Source failures return 400 with an actionable message.

## Tests and build

~~~powershell
cd backend
..\.venv\Scripts\python.exe -m pytest -q
cd ../frontend
npm run build
~~~

Tests cover ID stability and one-to-one assignment, loss/expiry/reacquisition, time-based trajectory fitting, confirmation guards, rejection/release, single-confirmed-target behavior, SQLite persistence, REST validation, WebSocket snapshots/origins, upload validation, and actual OpenCV video decoding. The uploaded-video pipeline test substitutes the detector; it does not claim to validate trained YOLO accuracy. Test data uses temporary directories.

A Windows dependency snapshot is in `backend/requirements-lock-windows.txt`; other platforms should resolve the appropriate requirements file. Frontend dependencies are pinned by package-lock.json.

## Performance and deployment boundaries

The MVP processes one video source and supports multiple viewing clients. Frame history and client queues are bounded; JPEG transport is deliberately simple. Lower INFERENCE_RESOLUTION, enable supported CUDA/FP16, or increase FRAME_SKIP when the detector is slow. Displayed FPS includes pipeline overhead; inference latency measures only detection (near zero for mock).

Uploaded playback is paced using source FPS and the publish ceiling. Under heavy inference it runs slower than real time; frames do not accumulate in an inference queue. This is a local development service, not a hardened multi-tenant deployment. It does not include accounts, authentication, per-operator identities, or TLS. Bind to loopback. Add authenticated transport and a deployment-specific upload/body limit before exposing it to other machines.

Geometric tracking can switch IDs during crossings, long occlusions, or visually ambiguous motion. Reacquisition reuses a retained geometric track; it does not prove object identity. For field use, validate on representative footage and replace the tracker behind its interface with a validated appearance-aware or ByteTrack implementation.

## Jetson Orin Nano

See [deployment notes](deploy/JETSON.md), [Jetson environment](deploy/jetson.env.example), and [systemd unit](deploy/aeris.service). The detector interface, REST contract, and frontend remain unchanged. Jetson deployment is prepared but has not been tested on physical hardware.

## Troubleshooting

- **Dashboard reconnecting:** start FastAPI on 8000 and Vite on 5173. Use localhost or 127.0.0.1 consistently; custom origins must be added to ALLOWED_ORIGINS.
- **Source unavailable:** verify weights/classes first, then camera permissions or encoding. Switch to Demo to validate the rest of the application.
- **Missing YOLO:** install requirements-yolo.txt in the same virtual environment used by Uvicorn.
- **No detections:** check trained weights, class names, threshold, lighting, and object size. Demo is not evidence of real model accuracy.
- **Track lost:** the last observed geometry remains dimmed briefly; confirmation is unavailable while invisible. After expiry, reselect and confirm the new ID.
- **Busy port:** stop the existing project server or choose another port and update the Vite proxy/origin allowlist.
- **Windows activation policy:** use the explicit .venv/Scripts/python.exe commands above; no execution-policy change is necessary.
- **Older dependency warnings:** the installed Starlette emits a TestClient/httpx deprecation warning; current tests still pass.
- **Database:** schema initialization is automatic. Back up the SQLite database with SQLite backup tools before manual maintenance.

## Scope

No firearm, firing, trigger, ammunition, ballistic, real-world targeting, or physical engagement controls exist. The simulator returns only display data and never opens a hardware connection.

