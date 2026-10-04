#!/bin/bash
# jevgate separate-user box (M7u): the ONE admin step. YOU run it, after `jevgate install claude-code --sandbox --user NAME`:
#   sudo bash /Users/Shared/jevgate/doors/claude_code/setup_user.sh jevagent /Users/Shared/jev-work/<project>
# It: 1) creates NAME as a normal (not admin) user if missing, and denies it your home (ACL);
#     2) closes the project to everyone but you and NAME (ACL, inherited by new files);
#     3) makes the door-key folder: yours, NAME may only read the key;
#     4) installs NAME's Claude Code user settings (from the staged agent-settings.json) and git safe.directory.
# In your home it only adds ONE deny entry for NAME. It never touches your other files or your Keychain. Facts: research_notes/M7u-user-box/.
set -euo pipefail
NAME=${1:?usage: sudo bash setup_user.sh NAME PROJECT}
PROJ=${2:?usage: sudo bash setup_user.sh NAME PROJECT}
SHARE=${JEVGATE_SHARE:-/Users/Shared/jevgate}
KEY="$SHARE/key"
die() { echo "setup_user: $*" >&2; exit 1; }
[ "$(id -u)" = 0 ] || die "run with sudo"
OWNER=${SUDO_USER:-}; [ -n "$OWNER" ] && [ "$OWNER" != root ] || die "run with sudo from your own account"
[ "$NAME" != "$OWNER" ] || die "NAME must be a separate user, not you"
PROJ=$(cd "$PROJ" && pwd -P) || die "no such project folder"
case "$PROJ/" in "$(eval echo ~"$OWNER")"/*) die "project is inside your home; use /Users/Shared/jev-work/<project>";; esac
[ -f "$SHARE/agent-settings.json" ] || die "run 'jevgate install claude-code --sandbox --user $NAME' first"

echo "1) user $NAME (normal, not admin; your home denied to it)"
if ! id "$NAME" >/dev/null 2>&1; then
  /usr/sbin/sysadminctl -addUser "$NAME" -fullName "Jev agent" -shell /bin/zsh -home "/Users/$NAME" -password -
  /usr/sbin/createhomedir -c -u "$NAME"
fi
[ "$(id -u "$NAME")" -ge 501 ] || die "$NAME has a system UID"
# sysadminctl puts new users in "staff" (maybe nested too); your home is group staff r-x. One deny ACE closes it.
OHOME=$(eval echo ~"$OWNER")
chmod +a "user:$NAME deny list,search" "$OHOME"

echo "2) project $PROJ: only $OWNER and $NAME"
D=list,search,add_file,add_subdirectory,delete_child,readattr,writeattr,readextattr,writeextattr,readsecurity,delete,file_inherit,directory_inherit
F=read,write,append,execute,readattr,writeattr,readextattr,writeextattr,readsecurity,delete
chmod go-rwx "$PROJ"   # the top folder closes everything below it to others
for U in "$OWNER" "$NAME"; do   # chmod +a skips an entry that is already there
  find "$PROJ" -type d -exec chmod +a "user:$U allow $D" {} +
  find "$PROJ" -type f -exec chmod +a "user:$U allow $F" {} +
done

echo "3) door key folder $KEY: $OWNER's, $NAME may only read the key"
install -d -o "$OWNER" -m 700 "$KEY"
chmod +a "user:$NAME allow search" "$KEY"
chmod +a "user:$NAME allow read,file_inherit,only_inherit" "$KEY"   # the engine makes door.key later: inherits read
[ -f "$KEY/door.key" ] && chmod +a "user:$NAME allow read" "$KEY/door.key"

echo "4) $NAME's Claude Code user settings + git"
install -d -o "$NAME" -g "$(id -g "$NAME")" -m 700 "/Users/$NAME/.claude"
S="/Users/$NAME/.claude/settings.json"
[ -f "$S" ] && cp -p "$S" "$S.bak.$(date +%Y%m%d%H%M%S)" && echo "   old settings kept as $S.bak.*"
install -o "$NAME" -g "$(id -g "$NAME")" -m 600 "$SHARE/agent-settings.json" "$S"   # ponytail: replaces, not merges (dedicated user)
sudo -u "$NAME" -H git config --global --get-all safe.directory 2>/dev/null | grep -qx "$PROJ" \
  || sudo -u "$NAME" -H git config --global --add safe.directory "$PROJ"   # repo owned by you (U3.5)

echo "checks"
dseditgroup -o checkmember -m "$NAME" admin >/dev/null 2>&1 && die "$NAME is an admin"
sudo -u "$NAME" ls "$OHOME" >/dev/null 2>&1 && die "$NAME can still list your home"
id "$NAME"; ls -led "$PROJ" "$KEY"
echo "OK. Start the engine with JEVGATE_KEY_FILE=$KEY/door.key; start the agent with: sudo -u $NAME -i  (then cd $PROJ; claude)"
