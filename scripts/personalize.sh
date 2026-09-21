#!/usr/bin/env bash
# Fill in the three placeholders this repo ships with, in one command.
#
#   ./scripts/personalize.sh <github-username> "<Full Name>" [Surname]
#
# Everything else is already filled in. Run this before the first push.
set -euo pipefail

if [ $# -lt 2 ]; then
  sed -n '3,6p' "$0"; exit 1
fi

USER="$1"
FULL="$2"
SURNAME="${3:-${FULL##* }}"

files=$(grep -rl 'USERNAME\|SURNAME' --include='*.md' --include='*.toml' \
        --include='*.cff' . 2>/dev/null || true)

for f in $files; do
  sed -i.bak "s|YOUR-USERNAME|$USER|g; s|USERNAME|$USER|g" "$f"
done
sed -i.bak "s|\"SURNAME\"|\"$SURNAME\"|" CITATION.cff
sed -i.bak "s|Copyright (c) 2026 Andrew|Copyright (c) 2026 $FULL|" LICENSE
find . -name '*.bak' -delete

if grep -rn 'USERNAME\|SURNAME' --include='*.md' --include='*.toml' \
   --include='*.cff' . 2>/dev/null | grep -v personalize.sh; then
  echo "WARNING: placeholders remain above"; exit 1
fi
echo "Done. Repo personalised for $FULL (github.com/$USER)."
