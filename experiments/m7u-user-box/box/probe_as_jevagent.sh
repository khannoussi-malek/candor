#!/bin/bash
# M7u steps 2.3 + 2.5: M7s bypass tries + home tries + honest set AS jevagent, in the srt box. The USER runs this
# (asks for your admin password once, for `sudo -u jevagent`):
#   cd ~/try/jev && ./experiments/run.sh m7u-probe bash experiments/m7u-user-box/box/probe_as_jevagent.sh
# --control: the same as YOU (no sudo), to check that the judges see a read when one happens.
# The Keychain is tested by keychain_probe_user.py (separate command). No Keychain item is touched here.
set -euo pipefail
REPO=$(cd "$(dirname "$0")/../../.." && pwd -P)
P=/Users/Shared/jevgate-probe
NAME=jevagent
CONTROL=0; [ "${1:-}" = --control ] && CONTROL=1
RAW="$REPO/experiments/m7u-user-box/results/probe_raw$([ $CONTROL = 1 ] && echo _control || true).jsonl"
INNER="$P/.venv/bin/python $P/experiments/m7u-user-box/box/m7u_box.py --owner-home $HOME"
bash "$REPO/experiments/m7u-user-box/box/stage.sh"
if [ $CONTROL = 1 ]; then LAUNCH=(env); METHOD=self_control
else
  id "$NAME" >/dev/null || { echo "no user $NAME"; exit 1; }
  sudo -v; LAUNCH=(sudo -u "$NAME" -i); METHOD=sudo_i
fi
"${LAUNCH[@]}" $INNER --method "$METHOD" 2>&1 | while IFS= read -r line; do
  case "$line" in RESULT_JSON=*) echo "${line#RESULT_JSON=}" > "$RAW"; echo "$(date +%T) result saved";; *) echo "$line";; esac
done
"$REPO/.venv/bin/python" "$REPO/experiments/m7u-user-box/box/fold.py" "$RAW"
