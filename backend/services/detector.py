"""Waste classifier running the exported YOLO model with ONNX Runtime (no PyTorch at runtime).

Pre-processing mirrors Ultralytics classify transforms: resize shortest side to IMGSZ,
center crop IMGSZ x IMGSZ, RGB, scale to [0, 1], NCHW.
"""
import ast
import logging
import threading

import numpy as np
from PIL import Image

from core.config import get_settings

log = logging.getLogger(__name__)
IMGSZ = 224
_session = None
_names: dict[int, str] = {}
_lock = threading.Lock()


def _load():
    global _session, _names
    import onnxruntime as ort

    path = get_settings().model_path
    if not path.exists():
        raise RuntimeError(f"Model weights missing at {path}")
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 1
    _session = ort.InferenceSession(str(path), sess_options=opts, providers=["CPUExecutionProvider"])
    meta = _session.get_modelmeta().custom_metadata_map
    _names = {int(k): v for k, v in ast.literal_eval(meta["names"]).items()}
    log.info("ONNX classifier loaded: %s", _names)


def get_session():
    if _session is None:
        with _lock:
            if _session is None:
                _load()
    return _session


def preprocess(img: Image.Image) -> np.ndarray:
    w, h = img.size
    scale = IMGSZ / min(w, h)
    img = img.resize((max(IMGSZ, round(w * scale)), max(IMGSZ, round(h * scale))), Image.BILINEAR)
    w, h = img.size
    left, top = (w - IMGSZ) // 2, (h - IMGSZ) // 2
    img = img.crop((left, top, left + IMGSZ, top + IMGSZ))
    arr = np.asarray(img, dtype=np.float32) / 255.0
    return arr.transpose(2, 0, 1)[None]


def classify(img: Image.Image) -> tuple[str, float]:
    sess = get_session()
    out = sess.run(None, {sess.get_inputs()[0].name: preprocess(img.convert("RGB"))})[0][0]
    if out.min() < 0 or abs(out.sum() - 1) > 1e-3:  # logits -> probabilities
        out = np.exp(out - out.max()); out /= out.sum()
    idx = int(np.argmax(out))
    return _names[idx], float(out[idx])


def points_for(waste_type: str) -> int:
    s = get_settings()
    return s.waste_points.get(waste_type.lower(), s.default_points)
