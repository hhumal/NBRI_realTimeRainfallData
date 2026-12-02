#!/usr/bin/env bash
# Runs the collector, commits locally, and pushes when an SSH remote is configured.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

out="$(python3 -I scripts/archive.py --root .)"
printf '%s\n' "$out"
rows="$(printf '%s\n' "$out" | sed -n 's/.*appended=\([0-9][0-9]*\).*/\1/p' | tail -1)"
rows="${rows:-0}"

git add -A -- data
if [ -f stations.csv ]; then git add -A -- stations.csv; fi
if [ -f stations.md ]; then git add -A -- stations.md; fi
if [ -d state ]; then git add -A -- state; fi

if git diff --cached --quiet; then
  echo "no new data"
  exit 0
fi

git commit -m "data: $(date -u +%Y-%m-%dT%H:%MZ) (+${rows} rows)"

remote="$(git remote get-url origin 2>/dev/null || true)"
case "$remote" in
  git@* | ssh://*)
    for attempt in 1 2 3; do
      if git push; then exit 0; fi
      echo "push failed (attempt $attempt); rebasing on origin"
      git pull --rebase --autostash
    done
    echo "push failed after 3 attempts" >&2
    exit 1
    ;;
  *)
    echo "push skipped: origin is '$remote' (configure a deploy-key SSH remote to enable)"
    ;;
esac
