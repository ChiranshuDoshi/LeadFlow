"""Load the trained model and score a lead."""
import os
from functools import lru_cache
from pathlib import Path

import joblib

from .features import build_features
from .train import DEFAULT_PATH, MODEL_VERSION, train

HOT_THRESHOLD = 0.55
WARM_THRESHOLD = 0.30


@lru_cache(maxsize=1)
def load_model() -> dict:
    path = Path(os.getenv("MODEL_PATH", DEFAULT_PATH))
    if path.exists():
        return joblib.load(path)
    model, metrics = train()
    return {"model": model, "version": MODEL_VERSION, "metrics": metrics}


def band(score: float) -> str:
    if score >= HOT_THRESHOLD:
        return "hot"
    if score >= WARM_THRESHOLD:
        return "warm"
    return "cold"


def score_lead(lead: dict) -> dict:
    bundle = load_model()
    score = float(bundle["model"].predict_proba([build_features(lead)])[0][1])
    return {"score": round(score, 4), "band": band(score), "model_version": bundle["version"]}
