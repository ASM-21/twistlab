# Academic positioning

Where each finding sits in the literature, what gap it fills, and where it
could be published. [LITERATURE.md](../LITERATURE.md) is the record of what
was searched and how it changed the claims; this page is the forward-looking
companion.

**How citations are marked.** Works listed plainly are ones the author of
this page is confident exist as cited (authors, title or venue, year).
Anything marked **(unverified)** is believed to exist but its details were not
checked against the source, because network access was restricted when this
page was written. Check those before citing them anywhere.

---

## Finding 1: exact D/mu against the demigod bound

**Closest literature.**

- Merino and Subercaseaux, the demigod-number bound `D < 2 mu` and its
  application to the 3x3x3, FUN 2026, arXiv:2501.00144.
- Rokicki, Kociemba, Davidson and Dethridge, "The diameter of the Rubik's
  Cube group is twenty", SIAM Journal on Discrete Mathematics, 2013 (the
  D = 20 anchor).
- Hirata, probabilistic and graph-theoretic diameter estimates for cube
  groups, arXiv:2404.07337 and arXiv:2407.12961 (titles unverified; the
  arXiv numbers are the ones the repository's tests reproduce).
- Babai and Seress, "On the diameter of permutation groups", European Journal
  of Combinatorics, 1992; Helfgott and Seress, "On the diameter of permutation
  groups", Annals of Mathematics, 2014 (worst-case diameter theory for
  permutation groups, the asymptotic backdrop).
- Exact distance distributions for the 2x2x2, Pyraminx and Skewb, published
  on community puzzle sites such as Jaap Scherphuis's puzzle pages
  (unverified as to which tables are there).

**Gap filled.** The demigod paper validates on one puzzle whose `mu` is only
estimated. Finding 1 measures the slack of the factor of two exactly on 14
groups that vary size, branching and metric independently.

## Finding 2: vertex-transitivity fails with interchangeable pieces

**Closest literature.**

- Godsil and Royle, *Algebraic Graph Theory*, Springer, 2001 (Cayley graphs
  are vertex-transitive; coset graphs and their automorphisms).
- Joyner, *Adventures in Group Theory*, Johns Hopkins University Press (cube
  groups, the supercube and centre orientation).

**Gap filled.** No discussion was found of the interchangeable-centre problem
for mean-distance diameter bounds on NxNxN cubes. The result is likely
standard to specialists in Schreier coset graphs; its contribution is the
explicit non-normal stabilizer and an enumerable counterexample (eccentricities
8 and 9) on a puzzle the method would plausibly be applied to.

## Finding 3: structural versus statistical error

**Closest literature.**

- Hoeffding, "Probability inequalities for sums of bounded random variables",
  Journal of the American Statistical Association, 1963 (the concentration
  step the demigod method uses).
- Merino and Subercaseaux, as above, for the two-stage sampling design.

**Gap filled.** A decomposition of the bound's error into factor-of-two,
sampling and solver terms, computed exactly where `mu` is known, showing the
sampling term is negligible.

## Finding 4: independent audit of the 4x4x4 OBTM <= 54 composition

**Closest literature.**

- The claim itself (Kuznetsov, July 2026, MIT-licensed repository
  `AnanasClassic/4x4x4-obtm-54-research`), which is not peer reviewed.
- Rokicki et al. 2013 above for the 20-move term that is lifted.
- Hales et al., "A formal proof of the Kepler conjecture", Forum of
  Mathematics, Pi, 2017, as the standard example of independently checking a
  large computer-assisted proof.

**Gap filled.** Independent support, sharing no code with the claim, for the
metric-composition step and artifact integrity. It is a verification note,
not a new bound.

## Finding 5: shortest edge orientation is usually suboptimal

**Closest literature.**

- Korf, "Finding optimal solutions to Rubik's Cube using pattern databases",
  AAAI 1997 (exact search with pattern databases, the machinery used here).
- Korf, "Macro-operators: a weak method for learning", Artificial
  Intelligence, 1985 (subgoal decomposition and its cost).
- Kociemba's two-phase algorithm (published on the author's website rather
  than in a journal) and Thistlethwaite's subgroup method (circulated notes).
- Community fewest-moves practice: Tronto's Nissy and the Domino Reduction
  guides cited in LITERATURE.md (not peer reviewed).

**Gap filled.** The cost of greedy first-phase choice in a two-phase
decomposition, measured under exact optimality with a confidence interval.
Practitioners knew the direction; the frequency and size had not been
located in print.

## Finding 6: D/mu above ten million states follows structure, not size

**Closest literature.**

- Hammack, Imrich and Klavzar, *Handbook of Product Graphs*, 2nd edition, CRC
  Press, 2011 (distance is additive on Cartesian products).
- Godsil and Royle, as above (quotients and covers of graphs).
- Rokicki, "Towards God's number for Rubik's Cube in the quarter-turn
  metric", The College Mathematics Journal, 2014 (unverified as to exact
  title; exact depth distributions of large cube groups).

**Gap filled.** The earlier table stopped at 3.7 million states. Finding 6
reaches 88 million and shows, with predictions fixed in advance and met
exactly, that a 24-fold cover leaves D/mu unchanged and an 81-fold product
raises it. That separates group size from group structure as causes of the
demigod bound's slack, which the mean-distance literature does not do.

---

## Candidate venues

| venue | fits | one-line reason |
|---|---|---|
| FUN (International Conference on Fun with Algorithms, LIPIcs) | 1, 3, 6 | The demigod paper appeared there; a measured follow-up answers its open question in its own venue. Check the next call's year. |
| Experimental Mathematics (journal) | 1, 6 | Exact computation that tests a conjectured trend is its core scope. |
| SoCS (Symposium on Combinatorial Search) | 5, 6 | Multi-phase search cost and benchmark-instance structure are search-community questions. |
| ICAPS or AAAI workshops on heuristic search and planning | 5, 6 | Greedy subgoal choice and size-versus-hardness in benchmarks transfer to planning. |
| The College Mathematics Journal or Mathematics Magazine (MAA) | 2, 6 | Short, self-contained group-theory arguments with a puzzle hook. |
| Recreational Mathematics Magazine | 2, 5 | Accessible and open access; the right audience for the EO result. |
| Journal of Open Source Software (JOSS) | the repository | Tested, documented research software with guarded results. |
| OEIS submissions | 1, 6 | Exact depth distributions are integer sequences; check which are already present before submitting. |

## Closest to a submittable short paper

**Findings 1, 3 and 6 together**, as one note: "How loose is the demigod
bound? Exact D/mu on 14 twisty-puzzle groups up to 88 million states." The
measurements, tests and guarded prose already exist. What it still needs:

1. **One generic group above 10^7 states** that is neither a cover nor a
   product, so the size question is tested on a typical group and not only
   on two constructions (ROADMAP, first entry).
2. **A prior-art check on the depth distributions**, especially the 3x3x3
   corner group, against community enumeration pages and the OEIS, done with
   network access.
3. **Written proofs** of the two structural lemmas used (distribution of a
   product is a convolution; a cover cannot shorten distances) and of the
   vertex-transitivity counterexample, short enough for an appendix.
4. **A comparison with Hirata's model predictions** of `mu` on the same
   groups, which the repository already reproduces for diameters.
5. **One figure**: D/mu against log size, with covers and products marked.

Finding 5 is the second candidate, for a search venue, but it needs a larger
and independent scramble set (ideally past WCA fewest-moves scrambles) before
the 77% figure is worth a paper.
