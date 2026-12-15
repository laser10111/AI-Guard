"""Check the frozen artifacts and exercise the CLI on separate miniature inputs."""
import json
import sys

import pytest

from poc import compare


def test_published_comparison():
    frozen = json.loads((compare.OUT / "protocol.json").read_text("utf8"))
    results = json.loads((compare.OUT / "results.json").read_text("utf8"))
    assert compare.digest(frozen) == results["protocol_sha256"]
    assert compare.digest(results) == "a0703d4c450b76016cd8fc244c767563e9abf1c4e62811e53ca0f9e46ee5fabb"
    for data in (frozen["calibration"], results):
        inv = data["inventory"]
        assert inv["intended"] == sum(inv[k] for k in ("observed", "late", "proxy_only", "quarantined"))
        for m in data["metrics"]["all"].values():
            assert m["tp"] + m["fn"] == inv["attacks"]
            assert m["fp"] + m["tn"] == inv["n"] - inv["attacks"]
            assert m["fn"] >= inv["unseen_attacks"]
    for method in ("rules", "iforest", "hybrid", "rules_no_time", "iforest_no_time"):
        assert frozen["calibration"]["metrics"]["all"][method]["fpr"] <= frozen["limit"]
    metrics = results["metrics"]["all"]
    for name, pair in results["paired"].items():
        assert metrics[name]["tp"] - metrics["rules"]["tp"] == pair["extra_tp"] - pair["lost_tp"]
        assert metrics[name]["fp"] - metrics["rules"]["fp"] == pair["extra_fp"] - pair["avoided_fp"]


def test_miniature_protocol(tmp_path, monkeypatch):
    # Fresh seeds. Never calibrate on the published test data.
    for i, (name, (date, _, _)) in enumerate(compare.SPLITS.items()):
        monkeypatch.setitem(compare.SPLITS, name, (date, 2, 941+i))
    monkeypatch.setattr(compare, "OUT", tmp_path)
    monkeypatch.setitem(compare.MODEL, "n_estimators", 5)
    monkeypatch.setattr(compare, "BOOTSTRAPS", 20)
    monkeypatch.setattr(compare, "LIMIT", .10)
    for step in ("freeze", "test", "verify"):
        monkeypatch.setattr(sys, "argv", ["compare", step])
        compare.main()
    (tmp_path / "results.json").write_text("{}", encoding="utf8")
    with pytest.raises(ValueError, match="Results differ"):
        compare.main()
    monkeypatch.setattr(sys, "argv", ["compare", "freeze"])
    with pytest.raises(FileExistsError):
        compare.main()
