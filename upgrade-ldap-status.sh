#!/usr/bin/env bash
# Scoped authentication update; no static editor or firmware update.
set -Eeuo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo bash.'; exit 1; }
command -v curl >/dev/null
command -v python3 >/dev/null
work=$(mktemp -d /tmp/codynick-auth-update-XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
curl --fail --silent --show-error --location --retry 3 'https://raw.githubusercontent.com/codynick/platform-server-browser-upload/AI/releases/codynick-ldap-kflag-3.21.1-ai.48.zip' -o "$work/update.zip"
printf '%s  %s\n' 'c77de2a53d0bd4bec88aaa5def4bb3b7e67f0ec9da300f96a21819fccdf1e76b' "$work/update.zip" | sha256sum --check --status
python3 -m zipfile -e "$work/update.zip" "$work/patch"
python3 "$work/patch/install-ldap-status.py"
