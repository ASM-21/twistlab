"""twistlab command line.

    twistlab findings        print the citable findings
    twistlab dmu             exact D/mu across enumerable groups
    twistlab dmu-large       D/mu on three groups of 75-88 million states
    twistlab eo [--scrambles FILE]   shortest-EO test, all six axis assignments
    twistlab audit-obtm54    independent audit of the 4x4x4 OBTM <= 54 claim
"""

from __future__ import annotations

import sys


def main(argv=None) -> None:
    argv = list(sys.argv[1:] if argv is None else argv)
    cmd = argv.pop(0) if argv else "help"
    if cmd == "findings":
        from twistlab.paths import FINDINGS_URL, repo_root
        path = repo_root() / "FINDINGS.md"
        if not path.is_file():
            sys.exit(f"FINDINGS.md not found in {path.parent}. Run this from a "
                     f"clone of the repository, set TWISTLAB_ROOT to one, or "
                     f"read it at {FINDINGS_URL}")
        print(path.read_text(encoding="utf-8"))
    elif cmd == "dmu":
        from twistlab.solvers.diameter.sweep import main as m
        m()
    elif cmd == "dmu-large":
        from twistlab.solvers.diameter.large import main as m
        m()
    elif cmd == "eo":
        from twistlab.fmc.axes import main as m
        sys.argv = ["twistlab eo"] + argv
        m()
    elif cmd == "audit-obtm54":
        from twistlab.audit.obtm54 import main as m
        m()
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
