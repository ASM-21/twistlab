"""Where the CLI finds FINDINGS.md and writes results/.

Both live at the top of a source checkout, next to the package. After
``pip install .``, which is how the README's quickstart installs, the package
sits in site-packages instead, and paths built from ``__file__`` pointed at
``site-packages/FINDINGS.md`` and ``site-packages/results/``: ``twistlab
findings`` crashed, and ``twistlab eo`` crashed after its first scramble.
"""

from __future__ import annotations

import os
import pathlib

FINDINGS_URL = "https://github.com/ASM-21/twistlab/blob/main/FINDINGS.md"


def repo_root() -> pathlib.Path:
    """The checkout that holds FINDINGS.md and results/.

    ``TWISTLAB_ROOT`` if set; else the directory above the package when that
    is a checkout (running from source or an editable install); else the
    current directory, which in the README's quickstart is the clone.
    """
    env = os.environ.get("TWISTLAB_ROOT")
    if env:
        return pathlib.Path(env)
    here = pathlib.Path(__file__).resolve().parents[1]
    if (here / "FINDINGS.md").is_file():
        return here
    return pathlib.Path.cwd()


def results_dir() -> pathlib.Path:
    return repo_root() / "results"
