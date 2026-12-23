"""The CLI as `pip install .` lays it out: package in site-packages, no checkout.

The README's quickstart installs non-editable and then runs `twistlab
findings` from the clone. Paths built from the package's own location pointed
at site-packages/FINDINGS.md and site-packages/results/, so that command
crashed, and so did `twistlab eo --summary`.
"""

from __future__ import annotations

import os
import pathlib
import shutil
import subprocess
import sys

ROOT = pathlib.Path(__file__).resolve().parents[1]


def _installed_copy(tmp_path: pathlib.Path) -> pathlib.Path:
    site = tmp_path / "site-packages"
    shutil.copytree(ROOT / "twistlab", site / "twistlab",
                    ignore=shutil.ignore_patterns("__pycache__", "_bfs_cache.json"))
    return site


def _run(site, cwd, *args):
    # Put the copy ahead of the current directory, so running from the clone
    # cannot import the checkout's package instead.
    code = (f"import sys; sys.path.insert(0, {str(site)!r}); "
            "import twistlab; "
            f"assert twistlab.__file__.startswith({str(site)!r}), twistlab.__file__; "
            "from twistlab.__main__ import main; main(sys.argv[1:])")
    env = {k: v for k, v in os.environ.items()
           if k not in ("TWISTLAB_ROOT", "PYTHONPATH")}
    return subprocess.run([sys.executable, "-c", code, *args], cwd=cwd,
                          env=env, capture_output=True, text=True, timeout=120)


def test_findings_runs_from_the_clone_after_a_plain_install(tmp_path):
    out = _run(_installed_copy(tmp_path), ROOT, "findings")
    assert out.returncode == 0, out.stderr
    assert out.stdout.strip() == (ROOT / "FINDINGS.md").read_text(encoding="utf-8").strip()


def test_eo_summary_reads_the_clones_results_after_a_plain_install(tmp_path):
    out = _run(_installed_copy(tmp_path), ROOT, "eo", "--summary")
    assert out.returncode == 0, out.stderr
    assert '"all_axes"' in out.stdout


def test_findings_outside_a_checkout_says_where_to_read_them(tmp_path):
    elsewhere = tmp_path / "elsewhere"
    elsewhere.mkdir()
    out = _run(_installed_copy(tmp_path), elsewhere, "findings")
    assert out.returncode != 0
    assert "Traceback" not in out.stderr
    assert "github.com/ASM-21/twistlab" in out.stderr
