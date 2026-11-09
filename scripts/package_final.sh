#!/bin/sh
# Final submission zip: dist/swarm-comms-monitor.zip = working tree minus .git, .env, runs/, data/real/, dist/, __pycache__ (and .venv, caches, .DS_Store).
# Then scans the staged tree for secrets (the .env value and common key shapes). Fails (no zip) on any hit.
set -eu
cd "$(dirname "$0")/.."
OUT=dist/swarm-comms-monitor.zip
STAGE=$(mktemp -d)/swarm-comms-monitor
mkdir -p "$STAGE" dist
rm -f "$OUT"
rsync -a --exclude='.git/' --exclude='.env' --exclude='runs/' --exclude='data/real/' --exclude='dist/' \
  --exclude='__pycache__/' --exclude='.venv/' --exclude='.pytest_cache/' --exclude='.DS_Store' ./ "$STAGE/"
# secret scan: (1) literal values from .env, (2) key-shaped strings
HITS=""
if [ -f .env ]; then
  while IFS='=' read -r k v; do
    v=$(printf '%s' "$v" | sed -e "s/^[\"']//" -e "s/[\"']$//")
    [ ${#v} -ge 8 ] && HITS="$HITS$(grep -rIlF -- "$v" "$STAGE" || true)"
  done < .env
fi
HITS="$HITS$(grep -rIlE '(sk-[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{30,}|(api[_-]?key|secret|token)[\"'"'"' ]*[:=][\"'"'"' ]*[A-Za-z0-9_-]{24,})' "$STAGE" | grep -v 'check_keys.py' || true)"
if [ -n "$HITS" ]; then echo "SECRET SCAN FAILED, files:"; echo "$HITS"; exit 1; fi
(cd "$(dirname "$STAGE")" && zip -qr "$OLDPWD/$OUT" swarm-comms-monitor)
if unzip -l "$OUT" | grep -E '/(\.git|runs|dist)/|/data/real/|\.env$|__pycache__' >/dev/null; then echo "FORBIDDEN PATH IN ZIP"; rm -f "$OUT"; exit 1; fi
ZS=$(unzip -p "$OUT" | grep -acF "$(grep -E '^[A-Z_]+KEY=' .env | head -1 | cut -d= -f2-)" || true)
echo "SECRET SCAN PASSED (0 .env values, 0 key-shaped strings); zip re-grep count: $ZS"
echo "ZIP: $PWD/$OUT ($(unzip -l "$OUT" | tail -1))"
