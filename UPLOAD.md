# Getting this onto GitHub

Five steps. Budget about ten minutes.

---

## 0. Unzip, and check the hidden files survived

```bash
unzip twistlab.zip
cd twistlab
ls -a
```

You must see `.github`, `.gitignore`, `LICENSE`, `README.md`, `ROADMAP.md`.

**If `.github` and `.gitignore` are missing, stop.** Some unzip tools and most
macOS Finder double-clicks silently drop dotfiles. Without `.github` you get no
CI; without `.gitignore` you will commit a 30MB generated cache. Use the
command-line `unzip` above rather than the Finder if they are missing.

---

## 1. Fill in the three placeholders

The repo ships with your GitHub handle, your name, and your surname left
blank, because nobody else can fill those in. One command does all three:

```bash
./scripts/personalize.sh your-github-username "Your Full Name"
```

It rewrites README.md, pyproject.toml, CITATION.cff and LICENSE, then verifies
nothing was left behind and exits non-zero if anything was. That verification
is the whole point: a stray placeholder in a citation file is the kind of
thing nobody notices until someone tries to cite you.

## 2. Confirm it works before you publish

```bash
pip install -r requirements.txt
python -m pytest -q
```

Expect about 110 passing tests in under a minute. The first run of anything
touching `fmc/` rebuilds a cache and takes an extra minute; that is normal and
only happens once.

---

## 3. Create the repo and push

**Option A, command line** (needs `gh`, the GitHub CLI):

```bash
git init
git add -A
git commit -m "twistlab: computational research on twisty puzzles"
git branch -M main
gh repo create twistlab --public --source=. --push
```

**Option B, no CLI:**

1. Go to https://github.com/new
2. Name it `twistlab`, set it Public, and **do not** tick "Add a README",
   "Add .gitignore", or "Choose a license". You already have all three, and
   ticking them creates a merge conflict on your first push.
3. Then locally:

```bash
git init
git add -A
git commit -m "twistlab: computational research on twisty puzzles"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/twistlab.git
git push -u origin main
```

**Do not use the drag-and-drop web uploader.** It skips dotfiles, so you lose
`.github/workflows/tests.yml` and `.gitignore` without any warning.

---

## 4. Set the description and topics

On the repo page, click the gear icon beside "About".

Description (this line shows in search results, so it leads with the finding
rather than the tech):

> Measuring things about twisty puzzles that were previously assumed: diameter
> bounds, algorithm optimality, execution-time modelling, fewest-moves search

Topics:

```
twisty-puzzles  rubiks-cube  speedcubing  cubing
group-theory  cayley-graph  gods-number  megaminx
```

`twisty-puzzles` is deliberately first: about 19 repos carry it, against 749
for `rubiks-cube` and 149 for `speedcubing`. Being one of nineteen is worth far
more than being one of seven hundred, and it is also the most accurate label
for a repo whose headline results are Megaminx, Pyraminx and Skewb.

### Social preview

**Settings -> General -> Social preview -> Upload an image**, and pick
`assets/social-preview.png`. It is already in the repo at the required
1280x640.

This is what renders when the repo is linked on Reddit, Discord, Slack or
Twitter/X. Without it you get a grey placeholder, which is the single most
common reason a good repo gets scrolled past.

The card is not decoration: the five ridges are the real BFS depth
distributions from `twistlab/solvers/diameter/_bfs_cache.json`. The way each
one crowds against its own right edge is finding #1 -- the distance
distribution concentrates near the diameter. Anyone who knows the domain reads
that instantly; everyone else sees five clean curves. Regenerate it with
`python assets/make_social_preview.py` (needs the fonts noted in that file).

---

## 5. Check CI went green

Open the **Actions** tab. The `tests` workflow should run on your first push
and pass on Python 3.10 and 3.12.

If it says workflows are disabled, click "I understand my workflows, go ahead
and enable them". GitHub disables Actions by default on some forked or
imported repos.

Once green, the badge at the top of the README goes green too.

---

## Afterwards

`FINDINGS.md` is the artifact to share. It is written to stand alone, so it
can be linked directly in a forum post without the reader needing the code.

`ROADMAP.md` has seven ranked next projects. The first one, auditing the
54-move 4x4x4 claim, is the highest value and needs no new machinery.

### Where to post

speedsolving.com is where this audience actually is, not arXiv. That is the
lesson from the Megaminx miss documented in `FINDINGS.md`. A thread there on
the D/mu tightness result would get real scrutiny from people who know the
literature. r/Cubers is the secondary venue.

One thing to get right when you post about this anywhere: **do not lead with
the Megaminx number.** It is 5.7x worse than the published bound and that
community will spot it immediately. Lead with the `D/mu` tightness study or
the WCA best-of-5 bias finding. Both are yours and both are new. The README is
already written that way.
