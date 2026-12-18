#!/usr/bin/env bash
# Check the running LAN-only server without going through an LLM. Run on the Raspberry Pi.
# Needs test.txt in the shared folder, and this repository cloned to ~/raspi-mcp.
set -u
U=http://127.0.0.1:8001/mcp
fail=0
post() { curl -s -m 10 -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' "$@" "$U"; }
call() { post "${@:2}" -d "{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/call\",\"params\":{\"name\":\"read_shared_file\",\"arguments\":{\"path\":\"$1\"}}}"; }
report() { if [ "$2" = "$3" ]; then echo "PASS  $1"; else echo "FAIL  $1 (expected $2, got $3)"; fail=1; fi; }
is_error() { grep -o '"isError":[a-z]*' | cut -d: -f2; }

report "read test.txt"                    false "$(call test.txt | is_error)"
report "reject path outside the folder"   true  "$(call ../raspi-mcp/README.md | is_error)"
report "reject unknown Host (421)"        421   "$(call test.txt -o /dev/null -w '%{http_code}' -H 'Host: example.com')"
report "reject unknown Origin (403)"      403   "$(call test.txt -o /dev/null -w '%{http_code}' -H 'Origin: https://example.com')"
exit $fail
