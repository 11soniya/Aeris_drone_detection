# Jetson Orin Nano preparation

The laptop application and Jetson use the same Python modules and browser contract.

1. Install the supported JetPack release for the board. Use its supported Python version (3.10+ for this app).
2. Install NVIDIA's matching PyTorch wheel/container following [NVIDIA's Jetson PyTorch installation guide](https://docs.nvidia.com/deeplearning/frameworks/install-pytorch-jetson-platform/index.html). Match Python, CUDA, and JetPack explicitly; a desktop x86 wheel is unsuitable.
3. Create /opt/drone-monitor and an unprivileged service account named aeris. Copy the project and create its virtual environment. Make backend/data writable by that account.
4. Install backend/requirements-jetson.txt in that environment after the platform's PyTorch/torchvision. The NumPy/OpenCV bounds preserve compatibility with older JetPack Python/NumPy stacks; revise only after testing against the chosen NVIDIA image.
5. Install Ultralytics with dependencies compatible with the NVIDIA runtime. Inspect pip's proposed changes before installation so it does not replace the working CUDA-enabled torch/torchvision. Confirm both GPU availability and a real inference on the supplied drone weights.
6. Copy deploy/jetson.env.example to backend/.env. Supply trained weights at backend/models/drone.pt. Start on CPU if GPU compatibility is not yet verified.
7. Run the backend tests and verify a local video before connecting a camera.
8. Adapt deploy/aeris.service for your installation and service account. It runs one worker and binds to 127.0.0.1.
9. Build the frontend on a development machine or the Jetson with npm ci && npm run build. Serve dist behind a local reverse proxy that sends /api and /ws to FastAPI. Configure authentication/TLS before network exposure and adjust ALLOWED_ORIGINS. Vite's development proxy is not applied to a production dist bundle.

Verify: python -c "import torch; print(torch.cuda.is_available())"
Launch: .venv/bin/python -m uvicorn app.main:app (from backend, adjust executable path).

Tune INFERENCE_RESOLUTION=416, WEBSOCKET_FPS=10, and FRAME_SKIP=1 first. Set DEVICE=0 and HALF_PRECISION=true only for a supported CUDA model. Measure detection accuracy as well as speed after changing resolution or precision. TensorRT export is optional; if used, build the engine for that JetPack/TensorRT/board combination and point MODEL_PATH to it. Consult the relevant Ultralytics export docs for your installed version.

Camera source indexes refer to devices on the Jetson. Remote browser camera capture is not implemented. The screen-only simulation remains unchanged and never controls hardware.

Hardware validation, thermal/power testing, camera drivers, trained-model performance, and GPU inference have not been performed by this project build.

