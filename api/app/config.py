import os

from dotenv import load_dotenv
from pydantic import BaseModel

load_dotenv()


class Settings(BaseModel):
    vision_provider: str = os.getenv("VISION_PROVIDER", "openrouter")
    vision_base_url: str = os.getenv("VISION_BASE_URL", "https://openrouter.ai/api/v1")
    vision_api_key: str = os.getenv("VISION_API_KEY", "")
    vision_model: str = os.getenv("VISION_MODEL", "google/gemini-2.5-flash")
    vision_timeout_seconds: float = float(os.getenv("VISION_TIMEOUT_SECONDS", "30"))
    yolo_model_path: str = os.getenv("YOLO_MODEL_PATH", "models/yolo_dice.onnx")
    hybrid_confidence_threshold: float = float(os.getenv("HYBRID_CONFIDENCE_THRESHOLD", "0.85"))
    api_token: str = os.getenv("API_TOKEN", "")
    host: str = os.getenv("HOST", "0.0.0.0")
    port: int = int(os.getenv("PORT", "8000"))


settings = Settings()
