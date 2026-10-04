#!/bin/bash
# M7u step 2: create the normal (NOT admin) macOS user "jevagent". The USER runs this, not an agent:
#   sudo bash ~/try/jev/experiments/m7u-user-box/user/create_jevagent.sh            # does it
#   bash ~/try/jev/experiments/m7u-user-box/user/create_jevagent.sh --dry-run       # only prints the commands
# It asks you to type a new password for jevagent (twice). It changes nothing else: no project sharing,
# no ACL on your home, no Claude Code settings (those come later, printed by `jevgate install --user`).
# Undo: sudo bash ~/try/jev/experiments/m7u-user-box/user/delete_jevagent.sh
set -euo pipefail
NAME=jevagent
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1
run() { echo "+ $*"; [ "$DRY" = 1 ] || "$@"; }

if [ "$DRY" = 0 ] && [ "$(id -u)" != 0 ]; then echo "run with sudo (or add --dry-run)"; exit 1; fi
if id "$NAME" >/dev/null 2>&1; then
  echo "user $NAME already exists; nothing to do"; exit 0
else
  run /usr/sbin/sysadminctl -addUser "$NAME" -fullName "Jev agent" -shell /bin/zsh -home "/Users/$NAME" -password -
  run /usr/sbin/createhomedir -c -u "$NAME"
fi
[ "$DRY" = 1 ] && exit 0

# checks: the user exists, is NOT an admin, and has its own home
id "$NAME"
if /usr/sbin/dseditgroup -o checkmember -m "$NAME" admin >/dev/null 2>&1; then
  echo "ERROR: $NAME is an admin. Remove it with delete_jevagent.sh and tell the builder."; exit 1
fi
ls -ld "/Users/$NAME"
echo "OK: $NAME created (normal user, not admin)."
echo "Next (closes your home to it): sudo chmod +a \"user:$NAME deny list,search\" $(eval echo ~${SUDO_USER:-$USER})"
