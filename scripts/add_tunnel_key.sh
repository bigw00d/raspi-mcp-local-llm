#!/usr/bin/env bash
# Register a tunnel-only SSH public key on the Raspberry Pi.
# The key can do nothing except forward to 127.0.0.1:8001, and only from the LAN.
#
# Usage: bash scripts/add_tunnel_key.sh <public key file> <LAN CIDR>
#   e.g. bash scripts/add_tunnel_key.sh ~/shared/tunnel.pub 192.168.1.0/24
set -euo pipefail
[ $# -eq 2 ] || { sed -n '5,6p' "$0" >&2; exit 2; }

key=$(tr -d '\r' < "$1")
cidr=$2
[[ $key =~ ^ssh-ed25519\ [A-Za-z0-9+/=]+(\ [A-Za-z0-9@._-]+)?$ ]] || { echo "Not a single ed25519 public key: $1" >&2; exit 1; }
[[ $cidr =~ ^[0-9.]+/[0-9]+$ ]] || { echo "Not an IPv4 CIDR: $cidr" >&2; exit 1; }

auth="$HOME/.ssh/authorized_keys"
blob=$(cut -d' ' -f2 <<< "$key")
[ -f "$auth" ] || { echo "Missing $auth (register your normal SSH key first)" >&2; exit 1; }
if grep -qF "$blob" "$auth"; then echo "This key is already registered in $auth" >&2; exit 1; fi

cp -p "$auth" "$auth.bak"
printf '\n%s %s\n' "restrict,port-forwarding,permitopen=\"127.0.0.1:8001\",permitlisten=\"127.0.0.1:1\",from=\"$cidr\",command=\"/usr/sbin/nologin\"" "$key" >> "$auth"
echo "Added. Backup: $auth.bak"
ssh-keygen -lf "$auth"
