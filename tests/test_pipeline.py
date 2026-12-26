"""Pipeline tests on the invented example data. Run: python -m pytest tests"""
import copy
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from aggregate import band_for, compute  # noqa: E402
from benchlib import cohen_kappa, load_config, load_dir, validate, wilson  # noqa: E402

EX = ROOT / "examples" / "synthetic"


def _load():
    return load_dir(str(EX / "chunks"), "chunk"), load_dir(str(EX / "labels"), "labels"), load_config()


def test_example_labels_are_valid():
    sessions, labels, cfg = _load()
    assert validate(sessions, labels, cfg) == []


def test_validation_catches_bad_labels():
    sessions, labels, cfg = _load()
    bad = copy.deepcopy(labels)
    bad[0]["tasks"] = ["T77"]
    bad[1]["events"] = [{"i": 999, "label": "C-FACT", "sev": 2, "task": bad[1]["tasks"][0]}]
    problems = validate(sessions, bad[:-1], cfg)
    assert any("unknown task" in p for p in problems)
    assert any("out of range" in p for p in problems)
    assert any("not labelled" in p for p in problems)


def test_metrics_and_bands():
    sessions, labels, cfg = _load()
    res = compute(sessions, labels, cfg)
    assert res["legal_sessions"] == 77 and res["labelled_sessions"] == 83
    tasks = res["tasks"]
    assert tasks["T16"]["band"] == "insufficient"          # fewer than five instances
    assert tasks["T13"]["band"] == "lead"                  # uncheckable and binding
    assert tasks["T09"]["band"] == "draft"                 # heavy correction, mostly language
    assert tasks["T01"]["band"] in ("hand_over", "source_open")
    for m in tasks.values():
        assert sum(m["by_label"].values()) == m["corrections"]
        assert 0 <= m["clean_rate_ci90"][0] <= m["clean_rate"] <= m["clean_rate_ci90"][1] <= 1 or m["n"] == 0


def test_declared_ratings_override_a_clean_record():
    clean = {"n": 30, "critical_rate": 0.0, "substantive_per_instance": 0.0, "clean_rate": 1.0}
    task = {"checkability": 3, "stakes": 3, "source_dependent": False}
    assert band_for(clean, task)[0] == "lead"
    assert band_for(clean, {"checkability": 1, "stakes": 1, "source_dependent": False})[0] == "hand_over"


def test_statistics():
    lo, hi = wilson(8, 10)
    assert 0.5 < lo < 0.8 < hi < 0.95
    assert cohen_kappa([("a", "a"), ("b", "b"), ("a", "a"), ("b", "b")]) == 1.0
    assert abs(cohen_kappa([("a", "a"), ("a", "b"), ("b", "a"), ("b", "b")])) < 1e-9


def test_tools_mark_a_task():
    from toolmap import tools_for_task
    roles = [{"match": ["mcp:lawdb"], "name": "Law database", "role": "source"},
             {"match": ["cli:pandoc"], "name": "Pandoc", "role": "produce"}]
    used = {"a": {"mcp:lawdb": 3, "cli:pandoc": 1}, "b": {"mcp:lawdb": 1}, "c": {"cli:pandoc": 2}, "d": {}}
    out = tools_for_task(["a", "b", "c", "d"], used, roles)
    assert out["tool_dependent"] is True
    assert [t["name"] for t in out["tools"]] == ["Law database", "Pandoc"]
    assert tools_for_task(["c", "d", "a"], used, roles[1:])["tool_dependent"] is False
