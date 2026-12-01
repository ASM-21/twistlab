# Contributing

Scoped first contributions, none of which needs the blocked WCA data. Each has
a file to start in and a finish line.

## 1. Test finding 5 on your own scrambles (most valuable)

The shortest-EO result rests on 44 random scrambles. The most useful thing
anyone can do is run it on theirs, for example the scrambles from past WCA
fewest-moves rounds.

    twistlab eo --scrambles your_scrambles.txt

One scramble per line in standard notation. It writes `eo_axes_mine.jsonl`
and prints the summary; it checkpoints, so rerun it to continue.

- **Start in:** `twistlab/fmc/axes.py`
- **Finish line:** a summary over at least 40 scrambles posted as an issue,
  with where the scrambles came from.

## 2. Compare the modeled speed verdicts with trangium's MCC

M2 in MODELED.md uses an uncalibrated grip model. The community standard is
trangium's Movecount Coefficient Calculator.

- **Start in:** `twistlab/ergonomics/rank.py`, which lists the nine pairs.
- **Finish line:** a table of MCC scores for all nine taught/shorter pairs and
  whether each verdict agrees with `robustness.py`.

## 3. Add exactly enumerable groups to finding 1

Finding 6 added three groups of 75 to 88 million states, but they are a
cover and a product chosen on purpose. Finding 1 would be most strengthened
now by generic (non-product, non-cover) groups between 10^7 and 10^9 states.

- **Start in:** `twistlab/solvers/diameter/large.py` (`LARGE`), which uses the
  coordinate BFS in `coord.py`; small groups go in `sweep.py` (`GROUPS`).
- **Finish line:** new rows in `results/dmu.json` via
  `python scripts/build_results.py dmu`, with `scripts/check_claims.py`
  passing after FINDINGS.md is updated to match.

## 4. Certify the phase-3 exit domain of the OBTM claim (hard)

Finding 4 shows the whole 4x4x4 OBTM <= 54 composition rests on phase 3
delivering a parity-free state.

- **Start in:** `twistlab/audit/obtm54.py` and the upstream repository.
- **Finish line:** a certificate, or a counterexample state.

## Before opening a pull request

    python -m pytest -q
    python scripts/check_claims.py

If you change a number, change it in `results/` through
`scripts/build_results.py`, never by hand, and the claims check will tell you
which prose to update.
