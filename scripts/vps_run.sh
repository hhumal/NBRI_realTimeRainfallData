#!/usr/bin/env bash
# Collects every 5 minutes but pushes at most once an hour (24/day).
# A failed push is retried on the next run regardless of the interval.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PUSH_INTERVAL="${NBRI_PUSH_INTERVAL:-3600}" # seconds between pushes; 3600 = hourly
STATE_FILE="${NBRI_PUSH_STATE:-$HOME/.nbri-rainfall-last-push}"

out="$(python3 -I scripts/archive.py --root .)"
printf '%s\n' "$out"

git add -A -- data
if [ -f stations.csv ]; then git add -A -- stations.csv; fi
if [ -f stations.md ]; then git add -A -- stations.md; fi
if [ -d state ]; then git add -A -- state; fi

if [ -f stations.csv ] && ! git diff --cached --quiet -- stations.csv; then
  python3 -I scripts/make_map.py
  git add -A -- assets
fi

ahead=0
if git rev-parse --verify --quiet origin/main >/dev/null; then
  ahead="$(git rev-list --count origin/main..HEAD)"
fi

if git diff --cached --quiet && [ "$ahead" -eq 0 ]; then
  echo "no new data"
  exit 0
fi

now="$(date -u +%s)"
last="$(cat "$STATE_FILE" 2>/dev/null || echo 0)"
waiting=$((PUSH_INTERVAL - (now - last)))

if [ "$ahead" -eq 0 ] && [ "$waiting" -gt 0 ]; then
  echo "holding local changes: next push in $((waiting / 60)) min (hourly)"
  exit 0
fi

if ! git diff --cached --quiet; then
  rows="$(git diff --cached --numstat -- data | awk '{s += $1} END {print s + 0}')"
  git commit -m "data: $(date -u +%Y-%m-%dT%H:%MZ) (+${rows} rows)"
fi

remote="$(git remote get-url origin 2>/dev/null || true)"
case "$remote" in
  git@* | ssh://*)
    for attempt in 1 2 3; do
      if git push; then
        date -u +%s >"$STATE_FILE"
        exit 0
      fi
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
