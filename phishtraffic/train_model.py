"""Train the PhishTraffic RF-RFE-20 and LightGBM fusion detector."""

from __future__ import annotations

import argparse
import json
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from lightgbm import LGBMClassifier
from sklearn.ensemble import RandomForestClassifier
from sklearn.feature_selection import RFE
from sklearn.impute import SimpleImputer

from feature_schema import (
    CONTENT_FEATURES,
    TRAFFIC_FEATURES,
    URL_FEATURES,
)


FORMAT_VERSION = 1


def validate_training_frame(
    frame: pd.DataFrame, label_column: str
) -> np.ndarray:
    required = set(URL_FEATURES + CONTENT_FEATURES + TRAFFIC_FEATURES)
    missing = required - set(frame.columns)
    if missing:
        raise ValueError(
            f"missing {len(missing)} feature columns: {sorted(missing)[:10]}"
        )
    if label_column not in frame:
        raise ValueError(f"missing label column: {label_column}")
    labels = pd.to_numeric(frame[label_column], errors="raise").to_numpy(
        dtype=int
    )
    if set(np.unique(labels)) != {0, 1}:
        raise ValueError("training labels must contain both 0 and 1")
    return labels


def train_detector(
    frame: pd.DataFrame,
    label_column: str = "Label",
    seed: int = 42,
    jobs: int = -1,
) -> dict:
    """Fit the deployment pipeline on all records supplied by the caller."""
    frame = frame.replace([np.inf, -np.inf], np.nan)
    labels = validate_training_frame(frame, label_column)

    traffic_imputer = SimpleImputer(
        strategy="median", keep_empty_features=True
    )
    traffic_values = traffic_imputer.fit_transform(
        frame[TRAFFIC_FEATURES]
    )
    selector = RFE(
        estimator=RandomForestClassifier(
            n_estimators=300,
            class_weight="balanced",
            random_state=seed,
            n_jobs=jobs,
        ),
        n_features_to_select=20,
        step=1,
    )
    selector.fit(traffic_values, labels)
    selected_traffic = [
        feature
        for feature, keep in zip(TRAFFIC_FEATURES, selector.support_)
        if keep
    ]
    if len(selected_traffic) != 20:
        raise RuntimeError("RF-RFE did not retain exactly 20 traffic features")

    fused_features = URL_FEATURES + CONTENT_FEATURES + selected_traffic
    fusion_imputer = SimpleImputer(
        strategy="median", keep_empty_features=True
    )
    fused_values = fusion_imputer.fit_transform(frame[fused_features])
    classifier = LGBMClassifier(
        n_estimators=300,
        learning_rate=0.05,
        num_leaves=31,
        max_depth=-1,
        min_child_samples=20,
        subsample=0.9,
        colsample_bytree=0.9,
        reg_lambda=1.0,
        class_weight="balanced",
        random_state=seed,
        n_jobs=jobs,
        verbosity=-1,
        deterministic=True,
        force_col_wise=True,
    )
    classifier.fit(fused_values, labels)

    return {
        "format_version": FORMAT_VERSION,
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "seed": seed,
        "url_features": list(URL_FEATURES),
        "content_features": list(CONTENT_FEATURES),
        "traffic_features": list(TRAFFIC_FEATURES),
        "selected_traffic_features": selected_traffic,
        "fusion_features": fused_features,
        "traffic_imputer": traffic_imputer,
        "traffic_selector": selector,
        "fusion_imputer": fusion_imputer,
        "classifier": classifier,
        "versions": {
            package: version(package)
            for package in (
                "joblib",
                "lightgbm",
                "numpy",
                "pandas",
                "scikit-learn",
            )
        },
    }


def public_metadata(artifact: dict) -> dict:
    return {
        key: value
        for key, value in artifact.items()
        if key
        not in {
            "traffic_imputer",
            "traffic_selector",
            "fusion_imputer",
            "classifier",
        }
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--label-column", default="Label")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--jobs", type=int, default=-1)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--metadata", type=Path)
    args = parser.parse_args()

    frame = pd.read_csv(args.input)
    artifact = train_detector(
        frame,
        label_column=args.label_column,
        seed=args.seed,
        jobs=args.jobs,
    )
    args.output.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifact, args.output)

    metadata_path = args.metadata or args.output.with_suffix(
        args.output.suffix + ".json"
    )
    metadata_path.write_text(
        json.dumps(public_metadata(artifact), indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()

