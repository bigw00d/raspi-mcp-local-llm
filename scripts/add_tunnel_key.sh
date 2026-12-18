#!/usr/bin/env bash
# Register a tunnel-only SSH public key on the Raspberry Pi.
# The key can only forward to 127.0.0.1:8001, and only from the LAN.
# This needs sshd/10-raspi-mcp.conf to be installed first (see docs/03-local-llm.md).
#
# Usage: bash scripts/add_tunnel_key.sh <public key file> <LAN CIDR>
#   e.g. bash scripts/add_tunnel_key.sh ~/tunnel.pub 192.168.1.0/24
set -euo pipefail
[ $# -eq 2 ] || { sed -n '6,7p' "$0" >&2; exit 2; }

key=$(tr -d '\r' < "$1")
cidr=$2
[[ $key =~ ^ssh-ed25519\ [A-Za-z0-9+/=]+(\ [A-Za-z0-9@._-]+)?$ ]] || { echo "Not a single ed25519 public key (the comment must not contain spaces): $1" >&2; exit 1; }
python3 -c 'import ipaddress, sys; n = ipaddress.IPv4Network(sys.argv[1]); sys.exit(not ("/" in sys.argv[1] and n.is_private and n.prefixlen >= 8))' "$cidr" 2>/dev/null \
    || { echo "Not a private IPv4 network address such as 192.168.1.0/24: $cidr" >&2; exit 1; }
sshd_dir=${SSHD_DIR:-/etc/ssh}
grep -qsiE '^[[:space:]]*AllowStreamLocalForwarding[[:space:]]+no' "$sshd_dir"/sshd_config.d/*.conf "$sshd_dir"/sshd_config \
    || { echo "Install sshd/10-raspi-mcp.conf first. Without it the key could also reach Unix sockets." >&2; exit 1; }

auth="$HOME/.ssh/authorized_keys"
blob=$(cut -d' ' -f2 <<< "$key")
[ -f "$auth" ] || { echo "Missing $auth (register your normal SSH key first)" >&2; exit 1; }
if grep -qF "$blob" "$auth"; then echo "This key is already registered in $auth" >&2; exit 1; fi

cp -p "$auth" "$auth.bak"
printf '\n%s %s\n' "restrict,port-forwarding,permitopen=\"127.0.0.1:8001\",permitlisten=\"127.0.0.1:1\",from=\"$cidr\",command=\"/usr/sbin/nologin\"" "$key" >> "$auth"
echo "Added. Backup: $auth.bak"
ssh-keygen -lf "$auth"
