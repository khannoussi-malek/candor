#!/bin/bash
# jevgate door: context hook for UserPromptSubmit, PostToolUse, PostToolUseFailure and PostToolBatch.
# Sends what the agent read (the user's prompt, tool results) to the engine for T2 (POST /v1/context).
# It NEVER decides and never blocks: always exit 0 with no output. Safety does not depend on it:
# a lost send leaves a gap in the engine's context, the session becomes "incomplete", and T2 says "ask".
URL="${JEVGATE_URL:-http://127.0.0.1:8765}/v1/context"
MAX_TIME="${JEVGATE_CONTEXT_MAX_TIME:-5}"
KEY_FILE="${JEVGATE_KEY_FILE:-$HOME/.jevgate/door.key}"   # made by the engine at start (0600)
trap 'exit 0' ERR

input=$(cat) || exit 0
key=$(cat "$KEY_FILE" 2>/dev/null) || exit 0     # no key: nothing is sent; the session stays incomplete (ask)

# On a prompt: how many assistant messages the transcript already holds. If the engine has never seen
# this session but it has history, the engine missed its start (restart) and keeps it "incomplete".
history=0
if [ "$(jq -r '.hook_event_name // empty' <<<"$input" 2>/dev/null)" = UserPromptSubmit ]; then
  tp=$(jq -r '.transcript_path // empty' <<<"$input" 2>/dev/null)
  if [ -n "$tp" ] && [ -e "$tp" ]; then
    history=$(grep -cE '"(type|role)":"assistant"' "$tp" 2>/dev/null) || { [ -r "$tp" ] && history=0 || history=null; }
  fi
fi

body=$(jq -c --argjson hist "$history" '
  def txt: if type == "string" then . elif . == null then "" else tojson end;
  {session_id, agent_id} + (
    if .hook_event_name == "UserPromptSubmit" then {event: "prompt", text: (.prompt | txt), history: $hist}
    elif .hook_event_name == "PostToolUse" then {event: "result", tool_use_id, tool_name, text: (.tool_response | txt)}
    elif .hook_event_name == "PostToolUseFailure" then {event: "result", tool_use_id, tool_name, text: (.error | txt)}
    elif .hook_event_name == "PostToolBatch" then
      {event: "batch", calls: [.tool_calls[]? | {tool_use_id, tool_name, text: (.tool_response | txt)}]}
    else error("unknown event") end)' <<<"$input" 2>/dev/null) || exit 0

send() {
  curl -s -o /dev/null --max-time "$MAX_TIME" -H 'Content-Type: application/json' -H "Authorization: Bearer $key" \
    --data-binary @- "$URL" <<<"$body" || true
}
if [ "${JEVGATE_MODE:-enforce}" = shadow ]; then   # SH: shadow never makes the user wait
  send </dev/null >/dev/null 2>&1 &
else
  send
fi
exit 0
