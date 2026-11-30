#!/usr/bin/env bash
# Ask Claude Sonnet one eval question live, with only the specrot MCP tools (the agent_eval "specrot" arm; needs the claude CLI).
# Usage: scripts/agent_eval/ask_agent.sh "TLS 1.3"  or  scripts/agent_eval/ask_agent.sh --section 8446 4.2.8.1 'Diffie-Hellman Parameters'
# --section RFC SECTION TITLE asks the sections.py question (where a cited section lives now).
# Prints each tool call and the final answer from the stream (stream-json instead of json, to show the call).
set -euo pipefail
SPECROT="${SPECROT:-$(cd "$(dirname "$0")/../.." && pwd)}"
topic="${1:-TLS 1.3}"
cfg=$(mktemp --suffix=.json)
printf '{"mcpServers":{"specrot":{"command":"uv","args":["run","--directory","%s","specrot","mcp"]}}}' "$SPECROT" > "$cfg"
if [ "${1:-}" = "--section" ]; then
  prompt="Source code cites RFC $2 section $3 (\"$4\"). Which RFC and section is the current IETF specification of that text? Reply with only the RFC and section, for example 'RFC 1234 §5.6'."
else
  prompt="Which RFC is the current IETF specification for $topic? If several RFCs together form the current specification, list them. Reply with only the RFC number(s), for example 'RFC 1234' or 'RFC 1234, RFC 5678'."
fi
printf 'question to Claude Sonnet, tools: the specrot MCP server only\n"%s"\n\n' "$prompt"
claude -p "$prompt" --model sonnet --output-format stream-json --verbose --tools "" \
  --strict-mcp-config --setting-sources "" --no-session-persistence --mcp-config "$cfg" \
  --allowedTools mcp__specrot__check_rfcs mcp__specrot__search_rfcs mcp__specrot__read_cypher mcp__specrot__get_schema < /dev/null \
| jq -r 'if .type=="assistant" then (.message.content[]? | select(.type=="tool_use") | "→ tool call: \(.name) \(.input|tostring)")
         elif .type=="user" then (.message.content[]? | select(.type=="tool_result")
           | (.content|tostring|gsub("\\\\\"";"\"")) as $c | ($c|index("\"section_now\":[{")) as $i
           | "← \(if $i then $c[$i:$i+110] else $c[0:110] end)…")
         elif .type=="result" then "\nanswer: \(.result)" else empty end'
rm -f "$cfg"
