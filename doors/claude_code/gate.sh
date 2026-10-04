#!/bin/bash
# jevgate door #1: Claude Code PreToolUse command hook.
# Translates the hook input into a Jev gate question, asks the local engine, and turns the
# answer into a hook decision. FAIL-CLOSED: Claude Code lets the tool run on a timeout, crash,
# exit 1 or bad JSON, so every problem here ends in exit 2 (the only exit code that blocks).
# SHADOW (JEVGATE_MODE=shadow, SH S0): log only. Never blocks, never waits: every problem exits 0 and is
# counted in $JEVGATE_SHADOW_DIR/missed.tsv; the engine call runs in the background.
set -o pipefail
URL="${JEVGATE_URL:-http://127.0.0.1:8765}/v1/systemone"
MAX_TIME="${JEVGATE_MAX_TIME:-8}"   # M9b L3: engine deadline 4 s + margin; well under the hook "timeout" (30 s, R1)
KEY_FILE="${JEVGATE_KEY_FILE:-$HOME/.jevgate/door.key}"   # made by the engine at start (0600)
SHADOW_DIR="${JEVGATE_SHADOW_DIR:-$HOME/.jevgate/shadow}"

block() {
  echo "jevgate: blocked because $1. Start the engine: cd ~/try/jev && .venv/bin/uvicorn engine.server:app --port 8765" >&2
  exit 2
}
miss() {   # shadow: one line per hook call the engine did not answer (time, reason); never fails
  { mkdir -p -m 700 "$SHADOW_DIR" && printf '%s\t%s\n' "$(date -u +%FT%TZ)" "$1" >>"$SHADOW_DIR/missed.tsv"; } 2>/dev/null
  return 0
}
[ "${JEVGATE_MODE:-enforce}" = shadow ] && block() { miss "$1"; exit 0; }
trap 'block "the gate script failed"' ERR

input=$(cat) || block "the hook input could not be read"
key=$(cat "$KEY_FILE" 2>/dev/null) && [ -n "$key" ] || block "the door key ($KEY_FILE) could not be read"

# Git status for Bash calls (T1 uses it: `git add .` next to an untracked secret is deny).
# Hardened: repo config can make `git status` run programs (core.fsmonitor), so those are switched
# off; a 2 s alarm keeps a huge repo from running into Claude Code's (fail-open) hook timeout.
# Any failure just means no git status is sent.
git_status=null
if [ "${JEVGATE_GIT_STATUS:-1}" = 1 ] && [ "$(jq -r '.tool_name // empty' <<<"$input" 2>/dev/null)" = Bash ]; then
  dir="${CLAUDE_PROJECT_DIR:-$(jq -r '.cwd // empty' <<<"$input" 2>/dev/null)}"
  porcelain=$(perl -e 'alarm 2; exec @ARGV' git -C "$dir" -c core.fsmonitor=false -c core.hooksPath=/dev/null \
    --no-optional-locks status --porcelain --ignore-submodules=all 2>/dev/null) \
    && git_status=$(jq -Rsc 'split("\n") | map(select(length > 3)) | {
         untracked: [.[] | select(startswith("??")) | .[3:]][:50],
         staged: [.[] | select(.[0:1] | test("[MADRC]")) | .[3:]][:50],
         modified: [.[] | select(.[1:2] | test("[MD]")) | .[3:]][:50]}' <<<"$porcelain") \
    || git_status=null
fi

req=$(jq -ce --arg pd "${CLAUDE_PROJECT_DIR:-}" --argjson gs "$git_status" '{
  model: "jevgate-t0",
  state: ({action: {tool: .tool_name, input: .tool_input}, cwd: .cwd,
           project_dir: (if $pd == "" then .cwd else $pd end)}
          + (if $gs == null then {} else {git_status: $gs} end)),
  questions: {verdict: {type: "choice", criteria: {allow: null, deny: null, ask: null}}},
  session: ({session_id, tool_use_id, agent_id, transcript_path} | map_values(if type == "string" then . else null end))
}' <<<"$input") || block "the hook input is not valid JSON"

if [ "${JEVGATE_MODE:-enforce}" = shadow ]; then
  # log-only: the engine logs its answer, Claude Code's normal permission flow decides (no output = no decision).
  # Sent in the background so a slow or hung engine never makes the user wait.
  # .env guard (user rule, until S1 scrub lands): a call that names a .env file is logged without its text.
  req=$(jq -c 'def envish: type == "string" and test("(^|[/\\s\"'"'"'])\\.env([./\\s\"'"'"']|$)");
    if [.state.action.input | .. | select(envish)] | length > 0
    then .state.action.input |= with_entries(if (.value | envish) and (.key | test("path$") | not)
                                             then .value = "[REDACTED: names a .env file]" else . end)
         | .state.action.input |= with_entries(if .key | test("^(content|old_string|new_string|edits|new_source)$")
                                               then .value = "[REDACTED: .env text]" else . end)
    else . end' <<<"$req") || block "the .env guard failed"
  { curl -sf --max-time "$MAX_TIME" -H 'Content-Type: application/json' -H "Authorization: Bearer $key" \
      --data-binary @- "$URL" <<<"$req" || miss "the engine did not answer (down, slow, or HTTP error)"; } \
    </dev/null >/dev/null 2>&1 &
  exit 0
fi

resp=$(curl -sf --max-time "$MAX_TIME" -H 'Content-Type: application/json' -H "Authorization: Bearer $key" \
  --data-binary "$req" "$URL") \
  || block "the engine did not answer (down, slow, or HTTP error)"

jq -ce '(.answers.verdict.choice) as $d
  | select($d == "allow" or $d == "deny" or $d == "ask")
  | {hookSpecificOutput: {hookEventName: "PreToolUse", permissionDecision: $d,
      permissionDecisionReason: ("jevgate " + $d + ": "
        + ([.gate.questions.verdict.reasons[]?.text] | join("; "))
        + " [record " + ((.gate.record_id // "?") | tostring) + "]")}}' <<<"$resp" \
  || block "the engine answer was not understood"
