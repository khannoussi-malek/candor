#!/bin/bash
# M7u: delete the test user "jevagent" and its home folder (undo of create_jevagent.sh). The USER runs this:
#   sudo bash ~/try/jev/experiments/m7u-user-box/user/delete_jevagent.sh            # does it
#   bash ~/try/jev/experiments/m7u-user-box/user/delete_jevagent.sh --dry-run       # only prints the commands
# Only ever touches the user named "jevagent". Your own user and files are not touched.
set -euo pipefail
NAME=jevagent
DRY=0; [ "${1:-}" = "--dry-run" ] && DRY=1
run() { echo "+ $*"; [ "$DRY" = 1 ] || "$@"; }

if ! id "$NAME" >/dev/null 2>&1; then echo "user $NAME does not exist; nothing to do"; exit 0; fi
if [ "$DRY" = 0 ] && [ "$(id -u)" != 0 ]; then echo "run with sudo (or add --dry-run)"; exit 1; fi
if [ "$(id -u "$NAME")" -lt 501 ]; then echo "refusing: $NAME has a system UID"; exit 1; fi

run /usr/sbin/sysadminctl -deleteUser "$NAME"
H=$(eval echo ~"${SUDO_USER:-$USER}"); run chmod -a "user:$NAME deny list,search" "$H" || true   # the home deny ACE
[ "$DRY" = 1 ] && exit 0
if id "$NAME" >/dev/null 2>&1; then echo "ERROR: $NAME still exists"; exit 1; fi
[ -e "/Users/$NAME" ] && echo "note: /Users/$NAME still there; remove with: sudo rm -rf /Users/$NAME"
echo "OK: $NAME deleted."
