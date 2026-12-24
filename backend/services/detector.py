"""Lazy-loaded YOLO waste classifier."""
import logging
import threading

from PIL import Image

from core.config import get_settings

log = logging.getLogger(__name__)
_model = None
_lock = threading.Lock()


def _ensure_weights() -> None:
    s = get_settings()
    if s.model_path.exists():
        return
    if not s.model_file_id:
        raise RuntimeError(f"Model weights missing at {s.model_path} and MODEL_FILE_ID not set")
    import gdown

    s.model_path.parent.mkdir(parents=True, exist_ok=True)
    log.info("Downloading model weights from Google Drive")
    gdown.download(id=s.model_file_id, output=str(s.model_path), quiet=True)


def get_model():
    global _model
    if _model is None:
        with _lock:
            if _model is None:
                _ensure_weights()
                from ultralytics import YOLO

                _model = YOLO(str(get_settings().model_path))
                log.info("YOLO model loaded: %s", _model.names)
    return _model


def classify(img: Image.Image) -> tuple[str, float]:
    model = get_model()
    result = model.predict(img, verbose=False, imgsz=224)[0]
    probs = result.probs
    return model.names[probs.top1], float(probs.top1conf.item())


def points_for(waste_type: str) -> int:
    s = get_settings()
    return s.waste_points.get(waste_type.lower(), s.default_points)
