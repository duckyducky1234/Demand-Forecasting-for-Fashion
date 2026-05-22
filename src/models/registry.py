from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import joblib


def save_model_bundle(
    model: Any,
    metadata: dict[str, Any],
    *,
    artifact_path: Path,
    metadata_path: Path,
) -> None:
    artifact_path.parent.mkdir(parents=True, exist_ok=True)
    metadata_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(model, artifact_path)
    metadata_path.write_text(json.dumps(metadata, indent=2, ensure_ascii=False), encoding="utf-8")


def load_model_bundle(artifact_path: Path, metadata_path: Path) -> tuple[Any, dict[str, Any]]:
    model = joblib.load(artifact_path)
    metadata = json.loads(metadata_path.read_text(encoding="utf-8"))
    return model, metadata
