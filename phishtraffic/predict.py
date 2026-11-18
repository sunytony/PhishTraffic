"""Apply a trained PhishTraffic detector to a feature table."""

from __future__ import annotations

import argparse
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

from train_model import FORMAT_VERSION


def predict(frame: pd.DataFrame, artifact: dict) -> pd.DataFrame:
    if artifact.get("format_version") != FORMAT_VERSION:
        raise ValueError("unsupported model artifact format")
    features = list(artifact["fusion_features"])
    missing = set(features) - set(frame.columns)
    if missing:
        raise ValueError(
            f"missing {len(missing)} model features: {sorted(missing)[:10]}"
        )
    values = frame[features].replace([np.inf, -np.inf], np.nan)
    transformed = artifact["fusion_imputer"].transform(values)
    classifier = artifact["classifier"]
    prediction = classifier.predict(transformed).astype(int)
    if not hasattr(classifier, "predict_proba"):
        raise TypeError("saved classifier does not provide probabilities")
    score = classifier.predict_proba(transformed)[:, 1]
    return pd.DataFrame(
        {
            "score": np.asarray(score, dtype=float),
            "prediction": prediction,
        }
    )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--model", type=Path, required=True)
    parser.add_argument("--id-column")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    if args.id_column and args.id_column not in frame:
        raise ValueError(f"missing identifier column: {args.id_column}")
    artifact = joblib.load(args.model)
    output = predict(frame, artifact)
    if args.id_column:
        output.insert(0, args.id_column, frame[args.id_column].values)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    output.to_csv(args.output, index=False)


if __name__ == "__main__":
    main()

