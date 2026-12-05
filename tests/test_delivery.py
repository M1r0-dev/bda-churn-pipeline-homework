"""Delivery contracts that do not require Google credentials or Docker."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

import pytest
import yaml

from scripts.prepare_dvc_snapshot import prepare_snapshot

ROOT = Path(__file__).resolve().parents[1]


def test_snapshot_is_restored_from_verified_bundled_source(tmp_path):
    data = tmp_path / "data"
    data.mkdir()
    payload = b"known snapshot bytes"
    (data / "churn_features.parquet").write_bytes(payload)
    (data / "source_manifest.json").write_text(json.dumps({
        "churn_features.parquet": {
            "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)
        }
    }))
    destination = prepare_snapshot(tmp_path)
    assert destination.read_bytes() == payload
    assert prepare_snapshot(tmp_path) == destination


@pytest.mark.parametrize("corrupt_source", [False, True])
def test_snapshot_never_overwrites_divergent_data(tmp_path, corrupt_source):
    data = tmp_path / "data"
    data.mkdir()
    payload = b"source"
    (data / "churn_features.parquet").write_bytes(payload)
    (data / "source_manifest.json").write_text(json.dumps({
        "churn_features.parquet": {
            "sha256": hashlib.sha256(payload).hexdigest(), "bytes": len(payload)
        }
    }))
    if corrupt_source:
        (data / "churn_features.parquet").write_bytes(b"corrupt")
    target = data / "features.parquet"
    target.write_bytes(b"do not destroy")
    with pytest.raises(ValueError if corrupt_source else FileExistsError):
        prepare_snapshot(tmp_path)
    assert target.read_bytes() == b"do not destroy"


def test_dvc_pointer_matches_bundled_training_features():
    pointer = yaml.safe_load((ROOT / "data/features.parquet.dvc").read_text())
    output = pointer["outs"][0]
    payload = (ROOT / "data/churn_features.parquet").read_bytes()
    assert output["path"] == "features.parquet"
    assert output["md5"] == hashlib.md5(payload, usedforsecurity=False).hexdigest()
    assert output["size"] == len(payload)


def test_ci_tests_before_build_on_every_push():
    # BaseLoader preserves GitHub's YAML 1.2 'on' key rather than YAML 1.1 bool.
    workflow = yaml.load((ROOT / ".github/workflows/ci.yml").read_text(), Loader=yaml.BaseLoader)
    assert {"push", "pull_request"} <= set(workflow["on"])
    steps = workflow["jobs"]["test-and-build"]["steps"]
    commands = [step.get("run", "") for step in steps]
    tests = next(i for i, command in enumerate(commands) if "python -m pytest" in command)
    build = next(i for i, command in enumerate(commands) if "docker build" in command)
    assert tests < build
    assert workflow["permissions"]["contents"] == "read"
