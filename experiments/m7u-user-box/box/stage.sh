#!/bin/bash
# M7u: copy what the agent user needs into /Users/Shared/jevgate-probe (it cannot read ~/try/jev).
# Runs as YOU, no sudo. Read-only for others (dirs 755, files 644/755); nothing secret is copied.
# Copies: jevgate door files, the M7s box harness + srt 0.0.78, the M7u probe files, node+npm, a venv with pytest.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../../.." && pwd -P)
P=${JEVGATE_PROBE_DIR:-/Users/Shared/jevgate-probe}
NODE_DIR=$(cd "$(dirname "$(readlink -f "$(command -v node)")")/.." && pwd -P)
umask 022
mkdir -p "$P/doors/claude_code" "$P/experiments/m7s-sandbox/box" "$P/experiments/m7u-user-box/box" "$P/node"
cp "$REPO"/doors/claude_code/{jevgate.py,settings.example.json,user_box.py,gate.sh,context.sh} "$P/doors/claude_code/"
cp "$REPO"/experiments/m7s-sandbox/box/box.py "$P/experiments/m7s-sandbox/box/"
rsync -a --delete "$REPO/experiments/m7s-sandbox/box/srt/" "$P/experiments/m7s-sandbox/box/srt/"
cp "$REPO"/experiments/m7u-user-box/box/m7u_box.py "$P/experiments/m7u-user-box/box/"
mkdir -p "$P/node/bin" "$P/node/lib/node_modules"   # node + npm only (not your global npm packages)
cp "$NODE_DIR/bin/node" "$P/node/bin/"
rsync -a --delete "$NODE_DIR/lib/node_modules/npm" "$P/node/lib/node_modules/"
ln -sf ../lib/node_modules/npm/bin/npm-cli.js "$P/node/bin/npm"
PYBASE=/opt/homebrew/bin/python3; [ -x $PYBASE ] || PYBASE=/usr/bin/python3   # CLT python caches .pyc in ~/Library (box blocks it)
[ -x "$P/.venv/bin/python" ] || $PYBASE -m venv "$P/.venv"
"$P/.venv/bin/python" -c "import pytest" 2>/dev/null || "$P/.venv/bin/python" -m pip install -q pytest
chmod -R go+rX,go-w "$P"
echo "staged $P ($(du -sh "$P" | cut -f1)); node $("$P/node/bin/node" --version); $("$P/.venv/bin/python" -V)"
