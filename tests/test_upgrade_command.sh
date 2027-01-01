#!/usr/bin/env bash
set -euo pipefail
root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
test_dir=$(mktemp -d)
trap 'rm -rf -- "$test_dir"' EXIT
export TEST_DIR="$test_dir"
# Avoid sudo and redirect installation into the fixture, never the host.
sed -e 's/\$EUID/0/g' -e "s|/usr/local/bin/upgrade-codynick|$test_dir/bin/upgrade-codynick|g" "$root/upgrade-codynick.sh" > "$test_dir/command.sh"
wget(){
 [[ $1 == -4 && $2 == -O && $4 == https://raw.githubusercontent.com/codynick/platform-server-browser-upload/Kherad/setup.sh* ]]
 printf '%s' "$3" > "$TEST_DIR/download-path"
 [[ ${FAIL_DOWNLOAD:-0} == 0 ]] || return 8
 printf 'echo executed > "%s/executed"\nexit "${SETUP_EXIT:-0}"\n' "$TEST_DIR" > "$3"
}
export -f wget
/bin/bash "$test_dir/command.sh" --install
test -x "$test_dir/bin/upgrade-codynick"
test ! -e "$test_dir/download-path"
/bin/bash "$test_dir/command.sh"
test -f "$test_dir/executed"
test ! -e "$(cat "$test_dir/download-path")"
rm "$test_dir/executed"
if FAIL_DOWNLOAD=1 /bin/bash "$test_dir/command.sh"; then exit 1; fi
test ! -e "$test_dir/executed"
test ! -e "$(cat "$test_dir/download-path")"
if SETUP_EXIT=17 /bin/bash "$test_dir/command.sh"; then exit 1; else test $? == 17; fi
test ! -e "$(cat "$test_dir/download-path")"
if /bin/bash "$test_dir/command.sh" --unknown; then exit 1; fi
echo 'PASS: shortcut install, Kherad download, success, failure propagation and cleanup'
