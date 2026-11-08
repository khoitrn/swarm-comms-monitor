#!/bin/sh
# Build an anonymous submission zip: dist/swarm-comms-monitor-anon.zip
# Excludes .git, .env, runs/, data/, caches, venv, agent-instruction/handoff files. Scans for identifying strings.
set -eu
cd "$(dirname "$0")/.."
OUT=dist/swarm-comms-monitor-anon.zip
STAGE=$(mktemp -d)/swarm-comms-monitor
mkdir -p "$STAGE" dist
rm -f "$OUT"
for p in bastion configs docs eval harness monitors scripts tests results report pyproject.toml uv.lock check_keys.py; do
  [ -e "$p" ] && cp -R "$p" "$STAGE/"
done
find "$STAGE" \( -name __pycache__ -o -name .pytest_cache -o -name .DS_Store -o -name .git -o -name .env -o -name .venv -o -name runs -o -name real \) -prune -exec rm -rf {} + 2>/dev/null || true
rm -f "$STAGE/scripts/package_submission.sh"  # holds the scan patterns themselves
# identity patterns: name, email, GitHub username, local home path
PAT='khoi|tamu\.edu|khoitrn|/Users/trn|Khoi Tran'
HITS=$(grep -rIniE "$PAT" "$STAGE" || true)
NAMEHITS=$(cd "$STAGE" && find . | grep -iE 'khoi|khoitrn|tamu' || true)
if [ -n "$HITS$NAMEHITS" ]; then
  echo "SCAN FAILED: identifying strings found (no zip written):"; echo "$HITS" | head -40; echo "$NAMEHITS"
  exit 1
fi
(cd "$(dirname "$STAGE")" && zip -qr "$OLDPWD/$OUT" swarm-comms-monitor)
# final checks on the zip itself
if unzip -l "$OUT" | grep -E '/(\.git|runs|data)/|\.env$' >/dev/null; then echo "SCAN FAILED: forbidden path in zip"; rm -f "$OUT"; exit 1; fi
ZH=$(unzip -p "$OUT" | grep -aiE "$PAT" || true)
if [ -n "$ZH" ]; then echo "SCAN FAILED: identifying strings in zip"; rm -f "$OUT"; exit 1; fi
echo "SCAN PASSED: no name/email/GitHub username/home path, no .git/.env/runs/data/real"
echo "ZIP: $PWD/$OUT ($(unzip -l "$OUT" | tail -1))"
