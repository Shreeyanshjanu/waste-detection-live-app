"""Face embedding extraction and matching (dlib / face_recognition)."""
import logging

import face_recognition
import numpy as np
from PIL import Image

log = logging.getLogger(__name__)


class FaceError(ValueError):
    pass


def extract_embedding(img: Image.Image) -> list[float]:
    arr = np.asarray(img)
    locations = face_recognition.face_locations(arr, model="hog", number_of_times_to_upsample=1)
    if not locations:
        # retry with more upsampling for small/far faces
        locations = face_recognition.face_locations(arr, model="hog", number_of_times_to_upsample=2)
    if not locations:
        raise FaceError("No face detected. Face the camera in good lighting and try again.")
    if len(locations) > 1:
        raise FaceError("Multiple faces detected. Only one person should be in the frame.")
    encodings = face_recognition.face_encodings(arr, locations)
    if not encodings:
        raise FaceError("Could not read facial features. Please try again.")
    return encodings[0].astype(float).tolist()


def best_match(probe: list[float], candidates: list[tuple[int, list[float]]],
               threshold: float) -> tuple[int, float] | None:
    """Return (user_id, distance) of the closest candidate under threshold (vectorised)."""
    if not candidates:
        return None
    ids = [c[0] for c in candidates]
    known = np.asarray([c[1] for c in candidates], dtype=float)
    distances = np.linalg.norm(known - np.asarray(probe, dtype=float), axis=1)
    idx = int(np.argmin(distances))
    if distances[idx] < threshold:
        return ids[idx], float(distances[idx])
    return None
