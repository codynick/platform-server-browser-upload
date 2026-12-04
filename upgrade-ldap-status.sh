#!/usr/bin/env bash
# Scoped authentication update; no static editor or firmware update.
set -Eeuo pipefail
[[ $EUID -eq 0 ]] || { echo 'Run with sudo bash.'; exit 1; }
command -v curl >/dev/null
command -v python3 >/dev/null
work=$(mktemp -d /tmp/codynick-auth-update-XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
curl --fail --silent --show-error --location --retry 3 'https://raw.githubusercontent.com/codynick/platform-server-browser-upload/AI/releases/codynick-ldap-kflag-3.21.1-ai.50.zip' -o "$work/update.zip"
printf '%s  %s\n' '7de4e27d76cee895b0453e769baccd651fbcc0f5d263e787c0bd2aad83db23ba' "$work/update.zip" | sha256sum --check --status
python3 -m zipfile -e "$work/update.zip" "$work/patch"
python3 "$work/patch/install-ldap-status.py"
