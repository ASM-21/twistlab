#!/usr/bin/env bash
# Publish twistlab to GitHub, preserving the history and the citable tag.
#
#   ./scripts/push.sh
#
# Safe to re-run. It never rewrites history and never force-pushes.
set -euo pipefail

REPO="ASM-21/twistlab"
cd "$(dirname "$0")/.."

if [ -n "$(git status --porcelain)" ]; then
  echo "Working tree is dirty. Commit or stash first:"; git status --short; exit 1
fi

echo "Checking the prose matches the results before publishing..."
python3 scripts/check_claims.py

git branch -M main

if git remote get-url origin >/dev/null 2>&1; then
  echo "origin is already set: $(git remote get-url origin)"
  git push -u origin main
elif command -v gh >/dev/null 2>&1; then
  gh repo create "$REPO" --public --source=. --push
else
  echo "Create an EMPTY repo at https://github.com/new named twistlab"
  echo "(do not add a README, .gitignore or licence), then press Enter."
  read -r _
  git remote add origin "https://github.com/$REPO.git"
  git push -u origin main
fi

git push origin v1.0

cat <<'DONE'

Pushed. Two things left, both on the repo page:

  1. About (gear icon): paste the description and topics from UPLOAD.md
     step 4, and set Settings > General > Social preview to
     assets/social-preview.png.
  2. Releases > Draft a new release > choose tag v1.0. A release is what
     makes the tag citable and what Zenodo archives for a DOI.

DONE
