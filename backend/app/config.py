from pathlib import Path
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT = Path(__file__).resolve().parents[1]

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ROOT / ".env", env_file_encoding="utf-8-sig", extra="ignore")
    model_path: str = "models/drone.pt"
    drone_class_names: str = "drone,uav"
    confidence_threshold: float = Field(0.45, ge=0.01, le=1)
    tracking_max_age: float = Field(3.0, ge=0.2, le=30)
    tracking_gate_pixels: float = Field(110, ge=10, le=1000)
    prediction_horizon: float = Field(1.5, ge=0.1, le=10)
    video_source: str = "demo"
    websocket_fps: int = Field(15, ge=1, le=30)
    simulation_mode: bool = True
    inference_resolution: int = Field(640, ge=160, le=1920)
    frame_skip: int = Field(0, ge=0, le=10)
    device: str = "cpu"
    half_precision: bool = False
    database_path: str = "data/events.sqlite3"
    upload_directory: str = "data/uploads"
    upload_limit_mb: int = Field(250, ge=1, le=2000)
    allowed_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    def resolve(self, value: str) -> Path:
        path = Path(value)
        return path if path.is_absolute() else ROOT / path

