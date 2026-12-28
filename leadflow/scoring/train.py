"""Train the lead scoring model and save it to disk.

    python -m leadflow.scoring.train
"""
import argparse
from pathlib import Path

import joblib
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import brier_score_loss, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from .features import build_features
from .synthetic import generate

DEFAULT_PATH = Path("models/lead_score.joblib")
MODEL_VERSION = "logreg-v1"


def train(n: int = 6000, seed: int = 7):
    leads, labels = generate(n, seed)
    X = [build_features(lead) for lead in leads]
    X_train, X_test, y_train, y_test = train_test_split(
        X, labels, test_size=0.25, random_state=seed, stratify=labels
    )
    model = make_pipeline(StandardScaler(), LogisticRegression(max_iter=1000))
    model.fit(X_train, y_train)
    probs = model.predict_proba(X_test)[:, 1]
    metrics = {
        "auc": float(roc_auc_score(y_test, probs)),
        "brier": float(brier_score_loss(y_test, probs)),
    }
    return model, metrics


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=DEFAULT_PATH)
    args = parser.parse_args()
    model, metrics = train()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"model": model, "version": MODEL_VERSION, "metrics": metrics}, args.out)
    print(f"saved {args.out}  auc={metrics['auc']:.3f}  brier={metrics['brier']:.3f}")


if __name__ == "__main__":
    main()
