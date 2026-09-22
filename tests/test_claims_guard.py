"""A guard that has never fired is an assumption. Each test here injects the
failure a guard in scripts/check_claims.py claims to catch, into a copy of the
repository, and asserts that it is caught."""

from __future__ import annotations

import importlib.util
import json
import pathlib
import shutil

import pytest

ROOT = pathlib.Path(__file__).resolve().parents[1]
FILES = ["README.md", "FINDINGS.md", "MODELED.md", "LITERATURE.md",
         "CITATION.cff", "pyproject.toml"]


def _checker():
    spec = importlib.util.spec_from_file_location(
        "check_claims", ROOT / "scripts" / "check_claims.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.check


@pytest.fixture
def repo(tmp_path):
    for f in FILES:
        shutil.copy(ROOT / f, tmp_path / f)
    shutil.copytree(ROOT / "results", tmp_path / "results")
    return tmp_path


def _edit(path, old, new, count=1):
    t = path.read_text()
    assert old in t, f"injection target not found: {old!r}"
    path.write_text(t.replace(old, new, count))


def test_clean_repository_passes(repo):
    assert _checker()(repo) == []


def test_drift_in_prose_is_caught(repo):
    e = json.loads((repo / "results" / "eo.json").read_text())["all_axes"]
    _edit(repo / "FINDINGS.md", f"({e['pct']}%, 95% CI", f"({e['pct'] + 1}%, 95% CI")
    assert any(x.startswith("DRIFT FINDINGS.md") for x in _checker()(repo))


def test_drift_in_results_is_caught(repo):
    p = repo / "results" / "dmu.json"
    d = json.loads(p.read_text())
    d["overshoot_max_pct"] += 3
    p.write_text(json.dumps(d))
    errs = _checker()(repo)
    assert any("DRIFT README.md" in x for x in errs)
    assert any("DRIFT pyproject.toml" in x for x in errs)


def test_deleted_caveat_is_caught(repo):
    # Remove every occurrence, including ones wrapped across a line break: the
    # checker normalises whitespace so reflowed prose still passes, so a
    # caveat stated twice, once wrapped, survives a naive single deletion.
    import re
    p = repo / "FINDINGS.md"
    t, n = re.subn(r"not\s+a\s+function\s+of\s+size", "a function of size", p.read_text())
    assert n >= 2
    p.write_text(t)
    assert any(x.startswith("CAVEAT FINDINGS.md") for x in _checker()(repo))


def test_overclaim_outside_quotation_is_caught(repo):
    p = repo / "README.md"
    p.write_text(p.read_text() + "\nThis is a novel result.\n")
    assert any(x.startswith("OVERCLAIM README.md") for x in _checker()(repo))


def test_overclaim_inside_quotation_is_allowed(repo):
    p = repo / "README.md"
    p.write_text(p.read_text() + "\n> Superseded: this was a novel result.\n")
    assert _checker()(repo) == []


def test_modeled_figure_on_findings_page_is_caught(repo):
    m = json.loads((repo / "results" / "modeled.json").read_text())
    p = repo / "FINDINGS.md"
    p.write_text(p.read_text() + f"\nWCA singles bias rates by {m['wca_bias_best_of_5_pct']:+.1f}%.\n")
    assert any("quotes modeled figure" in x for x in _checker()(repo))


def test_modeled_provenance_on_exact_result_is_caught(repo):
    p = repo / "results" / "dmu.json"
    d = json.loads(p.read_text())
    d["provenance"] = "simulated"
    p.write_text(json.dumps(d))
    assert any(x.startswith("PROVENANCE") for x in _checker()(repo))


def test_missing_provenance_field_is_caught(repo):
    p = repo / "results" / "vt.json"
    d = json.loads(p.read_text())
    d.pop("provenance")
    p.write_text(json.dumps(d))
    assert any("no provenance field" in x for x in _checker()(repo))
