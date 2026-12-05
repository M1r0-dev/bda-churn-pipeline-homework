"""Delivery contracts that do not require Google credentials or Docker."""
import hashlib
import json
from pathlib import Path
import importlib.util
import shutil
import re
from zipfile import ZipFile
from xml.etree import ElementTree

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
    verified = json.loads((ROOT / "docs/dvc-verification.json").read_text())["snapshot"]
    assert verified["bytes"] == output["size"]
    assert verified["md5"] == output["md5"]
    assert verified["sha256"] == hashlib.sha256(payload).hexdigest()


@pytest.mark.parametrize("output", ["metrics", "log"])
@pytest.mark.parametrize("alias", ["direct", "hardlink", "symlink"])
@pytest.mark.parametrize("entrypoint, label", [("compose_pipeline.py", "compose_entrypoint"), ("setup_bi.py", "bi_entrypoint")])
def test_custom_config_cannot_overwrite_runtime_entrypoint(tmp_path, output, alias, entrypoint, label):
    shutil.copyfile(ROOT / "pipeline.py", tmp_path / "pipeline.py")
    wrapper = tmp_path / entrypoint
    wrapper.write_bytes(b"entrypoint must survive")
    destination = wrapper
    if alias != "direct":
        destination = tmp_path / "entrypoint-alias.py"
        if alias == "hardlink":
            destination.hardlink_to(wrapper)
        else:
            destination.symlink_to(wrapper)
    import pandas as pd

    config = json.loads((ROOT / "config.json").read_text())
    data = tmp_path / "data"
    data.mkdir()
    keys = [f"SUB{i}" for i in range(120)]
    features = {name: [float(i) for i in range(120)] for name in config["data"]["feature_columns"]}
    pd.DataFrame({"subscriber_key": keys, **features}).to_parquet(data / "churn_features.parquet")
    pd.DataFrame({"subscriber_key": keys, "churned": [i % 2 for i in range(120)]}).to_csv(
        data / "churn_truth.csv", index=False
    )
    config["model"]["n_estimators"] = 2
    config["artifacts"]["dir"] = "."
    if output == "metrics":
        config["artifacts"]["metrics_name"] = destination.name
    else:
        config["logging"]["log_name"] = destination.name
    path = tmp_path / "config.json"
    path.write_text(json.dumps(config))
    spec = importlib.util.spec_from_file_location("isolated_pipeline", tmp_path / "pipeline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    with pytest.raises(ValueError, match=label):
        module.run_pipeline(path)
    assert wrapper.read_bytes() == b"entrypoint must survive"


def test_compose_pipeline_uses_configurable_host_file_owner():
    compose = yaml.safe_load((ROOT / "docker-compose.yml").read_text())
    assert compose["services"]["pipeline"].get("user") == "${LOCAL_UID:-1000}:${LOCAL_GID:-1000}"


def test_submission_contains_six_editable_slides_and_documentation():
    with ZipFile(ROOT / "docs/defense.pptx") as deck:
        slides = [name for name in deck.namelist() if re.fullmatch(r"ppt/slides/slide\d+\.xml", name)]
        assert len(slides) == 6
        namespace = {"a": "http://schemas.openxmlformats.org/drawingml/2006/main"}
        text = "\n".join(
            node.text or "" for name in slides
            for node in ElementTree.fromstring(deck.read(name)).findall(".//a:t", namespace)
        )
        for required in ("bi-init", "110", "DataLens", "0.969582", "не реализован", "DVC → pytest → Compose → Docker build"):
            assert required in text, required
        for obsolete in ("81 тест", "подключить в UI", "Google Drive upload не подтверждён", "BI-дашборд пока не настроен"):
            assert obsolete not in text, obsolete
        notes = [name for name in deck.namelist() if re.fullmatch(r"ppt/notesSlides/notesSlide\d+\.xml", name)]
        assert len(notes) == 6
        presentation_text = text + " " + " ".join(ElementTree.fromstring(deck.read("docProps/core.xml")).itertext())
        for name in notes:
            speaker_text = " ".join(node.text or "" for node in ElementTree.fromstring(deck.read(name)).findall(".//a:t", namespace))
            assert len(speaker_text) > 200
            presentation_text += " " + speaker_text
        for removed_label in ("неофициальный макет", "требуется перенос", "корпоративному шаблону"):
            assert removed_label not in presentation_text.lower(), removed_label
    assert (ROOT / "docs/defense.pdf").read_bytes().startswith(b"%PDF-")
    for name in ("README.md", "architecture.md", "architecture.html", "docs/submission-verification.md"):
        assert (ROOT / name).is_file(), name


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
