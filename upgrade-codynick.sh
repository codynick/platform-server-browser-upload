#!/usr/bin/env bash
set -euo pipefail
case ${1:-} in
 --help|-h)
  echo 'Usage: upgrade-codynick [--install]'
  echo 'Updates the Kherad CodyNick IDE from GitHub branch Kherad using the saved server domain.'
  echo '--install installs this command without updating the website.'
  exit 0 ;;
 ''|--install) ;;
 *) echo 'Usage: upgrade-codynick [--install]' >&2; exit 2 ;;
esac
[[ $# -le 1 ]] || { echo 'Too many arguments.' >&2; exit 2; }
if [[ $EUID -ne 0 ]]; then
 exec sudo bash "${BASH_SOURCE[0]}" "$@"
fi
if [[ ${1:-} == --install ]]; then
 install -D -m 755 -- "${BASH_SOURCE[0]}" /usr/local/bin/upgrade-codynick
 echo 'Installed. Run: upgrade-codynick'
 exit 0
fi
command -v wget >/dev/null || { echo 'Install wget first: sudo apt-get install -y wget' >&2; exit 1; }
# Each run uses a private temporary directory and fetches the current installer.
work=$(mktemp -d /tmp/codynick-upgrade-XXXXXXXX)
trap 'rm -rf -- "$work"' EXIT
url="https://raw.githubusercontent.com/codynick/platform-server-browser-upload/Kherad/setup.sh?$(date +%s)"
echo 'Updating Kherad CodyNick IDE from Kherad...'
wget -4 -O "$work/setup.sh" "$url"
bash "$work/setup.sh"
