# audit

Independent checks of published claims by other people, using twistlab's own
machinery.

```
python -m twistlab.audit.obtm54
```

The point of doing this here rather than re-running the claimant's code is
independence: twistlab's 4x4x4 is derived from cube geometry, so it shares no
lineage with the solver a claim was built on. Agreement between two unrelated
implementations is evidence; agreement between a tool and itself is not.

## obtm54

Audits `AnanasClassic/4x4x4-obtm-54-research`, which improves the 4x4x4 OBTM
upper bound from 55 to 54 via `18 + 16 + 20`.

Audited: the composition step. **Result: sound.** The outer-turn subgroup is
exactly `|3x3x3| x 2048`, so a 3x3x3 face turn is one OBTM move and the
20-move theorem lifts without surcharge. Because it is exactly that and not
twice it, the subgroup contains no parity states — which means the whole
composition depends on phase 3 delivering a parity-free state, the one term
with no retained local certificate.

Also checked: artifact integrity. Every retained file matches the SHA-256
manifest in the claim's own composition certificate (3 of 8 present, 0
mismatched, 5 held in the release), and the retained phase-2 depth histogram
matches the published `6, 18, 270, 3654, 45646, 632858, 9044007`. That is a
file-integrity result, not a mathematical one, but it would catch a silent
substitution.

Run it against a clone of the upstream repo:

```python
from twistlab.audit.obtm54 import verify_certificates
verify_certificates("/path/to/4x4x4-obtm-54-research")
```

Nothing is vendored, so it reports `available: False` rather than a vacuous
pass when the clone is absent.

Not audited: the 18 (needs the claim's SAT certificates and a 3.45 GB proof
payload) and the 16 (no local certificate exists anywhere, by the author's own
account).

The claim is not falsified. Full write-up as finding #6 in
[FINDINGS.md](../../FINDINGS.md).

## Attribution

The audited work is *A 54-move OBTM upper bound for the 4x4x4 cube* by
Vladislav Kuznetsov (2026), MIT licensed, at
`https://github.com/AnanasClassic/4x4x4-obtm-54-research` (release
`proof-artifacts-v1`). Nothing from it is vendored here: the audit re-derives
its own numbers from twistlab's geometry-derived 4x4x4, and the claim's
values are quoted only as the target under test. Anyone reproducing the
uncovered terms should clone the upstream repo directly and cite its own
CITATION.cff.
