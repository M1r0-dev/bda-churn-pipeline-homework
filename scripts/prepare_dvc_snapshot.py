"""Restore the DVC snapshot from the bundled, SHA-256-verified source."""
import hashlib
import json
from pathlib import Path
import shutil


def prepare_snapshot(root: Path) -> Path:
    data = root / "data"
    source = data / "churn_features.parquet"
    expected = json.loads((data / "source_manifest.json").read_text(encoding="utf-8"))[
        "churn_features.parquet"
    ]
    payload = source.read_bytes()
    if len(payload) != expected["bytes"] or hashlib.sha256(payload).hexdigest() != expected["sha256"]:
        raise ValueError("Bundled features do not match source_manifest.json")
    target = data / "features.parquet"
    if target.exists():
        if target.read_bytes() != payload:
            raise FileExistsError("Refusing to overwrite a different data/features.parquet")
    else:
        # Exclusive creation protects any existing snapshot, including a concurrent writer.
        with target.open("xb") as output, source.open("rb") as input_file:
            shutil.copyfileobj(input_file, output)
    return target


if __name__ == "__main__":
    print(prepare_snapshot(Path(__file__).resolve().parents[1]))
