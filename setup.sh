#!/usr/bin/env bash
set -euo pipefail
trap 'echo "Setup/update failed at line $LINENO. Fix the reported error and rerun the same command; no OS reinstall is needed." >&2' ERR
[[ ${EUID} -eq 0 ]] || { echo 'Run as root (sudo bash setup.sh).' >&2; exit 1; }
command -v apt-get >/dev/null || { echo 'This installer supports Debian/Ubuntu with apt-get.' >&2; exit 1; }
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
settings_dir=/etc/codynick
saved_domain=$settings_dir/domain
domain=${CODYNICK_DOMAIN:-}
if [[ -z $domain && -f $saved_domain ]]; then domain=$(cat "$saved_domain"); fi
domain=${domain:-codynick.kheradedu.ir}
if [[ -z $domain ]]; then
 [[ -t 0 ]] || { echo 'Set CODYNICK_DOMAIN or run from an interactive terminal on first setup.' >&2; exit 1; }
 read -rp 'Website domain (for example code.codynick.com): ' domain
fi
domain=${domain,,}
[[ ${#domain} -le 253 && "$domain" == *.* ]] || { echo 'Enter a domain without https://, path or port.' >&2; exit 1; }
IFS='.' read -r -a labels <<< "$domain"
for label in "${labels[@]}"; do
 [[ ${#label} -le 63 && $label =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]] || { echo "Invalid domain: $domain" >&2; exit 1; }
done
[[ $domain != *. && ! $domain =~ ^[0-9.]+$ ]] || exit 1
exec 9>/run/codynick-kherad-upgrade.lock
flock -n 9 || { echo 'Another CodyNick upgrade is running.' >&2; exit 1; }
for location in /root /var; do
 available=$(df -B1 --output=avail "$location" | tail -n 1)
 if (( available < 2147483648 )); then
  echo "Upgrade stopped before downloads. Free at least 2 GiB on $location and retry." >&2
  exit 1
 fi
done
export DEBIAN_FRONTEND=noninteractive
webroot=/var/www/$domain
printf 'Installing/updating CodyNick for %s\n' "$domain"
existing=false
if [[ -e /etc/codynick-cas/config.json || -e /opt/codynick-cas/start.py || -e $webroot/blocks/blocks.js ]]; then
 existing=true
else
echo '[1/6] Installing server dependencies'
apt-get -o DPkg::Lock::Timeout=600 update
apt-get -o DPkg::Lock::Timeout=600 install -y git ca-certificates apache2 python3-venv python3-pip curl

fi
echo '[2/6] Selecting complete source package'
# A full ZIP installs its own source. A raw setup.sh download fetches GitHub.
if [[ -f $source_dir/VERSION && -f $source_dir/install.sh && -f $source_dir/cas/update.sh ]]; then
 repo=$source_dir
 echo "Using the supplied complete package: $repo"
else
 repo=/root/platform-server-browser-upload-kherad
 if ! $existing; then
  apt-get -o DPkg::Lock::Timeout=600 install -y git-lfs
  git lfs install --skip-repo
 fi
 export GIT_LFS_SKIP_SMUDGE=1
 if [[ -e $repo ]]; then
  [[ -d $repo/.git ]] || { echo "$repo is not a Git checkout. Use the complete package setup.sh instead." >&2; exit 1; }
  [[ $(git -C "$repo" remote get-url origin) =~ ^https://github.com/codynick/platform-server-browser-upload(\.git)?$ ]] || { echo 'Unexpected repository origin.' >&2; exit 1; }
  [[ -z $(git -C "$repo" status --porcelain) ]] || { echo 'Server checkout has local changes; preserve them before updating.' >&2; exit 1; }
  [[ $(git -C "$repo" branch --show-current) == Kherad ]] || { echo 'Server checkout must be on Kherad.' >&2; exit 1; }
  git -C "$repo" pull --ff-only origin Kherad
 else
  git clone --branch Kherad --single-branch https://github.com/codynick/platform-server-browser-upload.git "$repo"
 fi
 git -C "$repo" lfs pull --include="blocks/ai/llm/models/**" --exclude=""
fi
for required in blocks/features.js tools/kherad_update.py tools/upgrade_storage.py blocks/compact-toolbar.js blocks/compact-toolbar.css blocks/examples/demo-temperature-monitor-sim.codynick blocks/examples/demo-temperature-monitor-hw.codynick blocks/examples/demo-temperature-monitor-mixed.codynick assets/split-panels.js assets/split-panels.css simulator/split-view.js simulator/split-view.css assets/hardware-timing.js upgrade-codynick.sh blocks/examples/test-bench-cjp.codynick blocks/examples/test-bench-cjp.py TEST_BENCH.md assets/theme.js assets/theme.css assets/menu-icons.svg cas/backend/example_packages.py assets/full-page-controls.js assets/full-page-controls.css blocks/example-publishing.js blocks/ai/ocr/samples/alice.jpg sharing/index.html sharing/gallery.html sharing/editor.js sharing/covers.js simulator/gadgets84.png simulator/relay-id81.png sharing/icons.svg cas/backend/sharing.py VERSION install.sh cas/bootstrap_admin.py admin/index.html blocks/access.js blocks/access.css simulator/world-assets.js simulator/world-assets.css simulator/soil-world.js simulator/soil-world.css cas/update.sh cas/patch_frontend.py cas/backend/app.py cas/frontend/accounts.js cas/frontend/accounts.css blocks/index.html blocks/examples/hello.codynick blocks/examples/sim-dashboard.codynick blocks/examples/mixed.codynick blocks/examples/Real-temperature-Sim-distance.codynick blocks/examples/blink.codynick blocks/examples/temperature.codynick blocks/examples/joystick.codynick blocks/examples/stage-keyboard.codynick blocks/examples/stage-temperature.codynick blocks/examples/stage-joystick.codynick blocks/examples/dashboard-controls.codynick blocks/examples/dashboard-sprite.codynick blocks/stage.html blocks/stage-page.css blocks/stage-link.js dashboard/push-button.css dashboard/inputs.js blocks/examples/dashboard-controls.codynick blocks/examples/dashboard-sprite.codynick blocks/sprite-looks.js blocks/project-archive.js blocks/project-files.js blocks/vendor/jszip.min.js blocks/vendor/JSZIP-LICENSE.md blocks/sprites/appearances/rocket.svg blocks/sprites/appearances/ball.svg blocks/sprites/appearances/bee.svg blocks/sprites/appearances/bird.svg blocks/sprites/appearances/dog.svg blocks/sprites/appearances/athlete.svg blocks/sprites/appearances/cactus.svg blocks/sprites/appearances/apple.svg blocks/sprites/appearances/apartment.svg blocks/sprites/appearances/bike.svg blocks/sprites/appearances/diamond.svg blocks/sprite-model.js blocks/sprite-view.js blocks/sprite-blocks.js blocks/sprite-stage.css blocks/examples/stage-keyboard.codynick blocks/examples/stage-temperature.codynick blocks/examples/stage-joystick.codynick blocks/python-pilot.css blocks/python-pilot.js blocks/python-pilot-config.js blocks/python-color.js blocks/python-bridge.js blocks/python-worker.mjs blocks/codynick.py blocks/python-examples.json blocks/my-blocks.js blocks/my-blocks-python.js blocks/MY_BLOCKS.md blocks/editor-interactions.js blocks/block-icons.js assets/codynick-block-icon.png simulator/light-world.js simulator/light-world.css simulator/light-sensor-photo.png simulator/hand-light.png simulator/air-world.js simulator/air-world.css simulator/air-th-probe.png simulator/air-mist.svg simulator/air-heater.svg blocks/examples/WELCOME_DEMOS.md blocks/dfplayer.js simulator/dfplayer/catalog.json simulator/dfplayer/player.png simulator/dfplayer/ui.js blocks/examples/DFPLAYER_EXAMPLES.md tools/verify-dfplayer-assets.py blocks/examples/demo-dfplayer-basics-hw.codynick blocks/examples/demo-dfplayer-basics-sim.codynick blocks/examples/demo-dfplayer-joystick-hw.codynick blocks/examples/demo-dfplayer-joystick-sim.codynick blocks/examples/demo-dfplayer-plant-hw.codynick blocks/examples/demo-dfplayer-plant-sim.codynick blocks/examples/demo-dfplayer-weather-hw.codynick blocks/examples/demo-dfplayer-weather-sim.codynick blocks/examples/demo-countdown-signal-hw.codynick blocks/examples/demo-countdown-signal-sim.codynick blocks/examples/demo-joy-pixel-walker-hw.codynick blocks/examples/demo-joy-pixel-walker-sim.codynick blocks/examples/demo-mood-light-composer-hw.codynick blocks/examples/demo-mood-light-composer-sim.codynick blocks/examples/demo-pattern-memory-hw.codynick blocks/examples/demo-pattern-memory-sim.codynick blocks/examples/demo-speed-switch-hw.codynick blocks/examples/demo-speed-switch-sim.codynick; do
 [[ -f $repo/$required ]] || { echo "Incomplete source package: $required" >&2; exit 1; }
done

if $existing; then
 # Never run provisioning or the authentication bootstrap on a working server.
 exec python3 "$repo/tools/kherad_update.py" upgrade "$domain"
fi
install -d -m 700 "$settings_dir"
printf '%s\n' "$domain" > "$saved_domain"
chmod 600 "$saved_domain"
# Local superadmin credentials are established by cas/update.sh.

echo '[3/6] Creating/checking HTTP site'
mkdir -p "$webroot"
# Match exact ServerName declarations rather than substring matches in -S output.
if ! python3 - "$domain" <<'PY'
import pathlib,re,sys
for link in pathlib.Path('/etc/apache2/sites-enabled').glob('*'):
 text=link.read_text()
 for block in re.findall(r'<VirtualHost\b[^>]*>.*?</VirtualHost>',text,re.S|re.I):
  if re.search(r'<VirtualHost\s+[^>]*:80\s*>',block,re.I) and re.search(r'^\s*ServerName\s+'+re.escape(sys.argv[1])+r'\s*$',block,re.M|re.I):sys.exit(0)
sys.exit(1)
PY
then
 config=/etc/apache2/sites-available/codynick-$domain.conf
 if [[ ! -e $config ]]; then
  cat > "$config" <<EOF
<VirtualHost *:80>
    ServerName $domain
    DocumentRoot $webroot
    <Directory $webroot>
        Options -Indexes +FollowSymLinks
        AllowOverride None
        Require all granted
    </Directory>
    ErrorLog \${APACHE_LOG_DIR}/codynick-$domain-error.log
    CustomLog \${APACHE_LOG_DIR}/codynick-$domain-access.log combined
</VirtualHost>
EOF
 else
  echo "Re-enabling existing site: $config"
 fi
 a2ensite "codynick-$domain.conf"
fi
apache2ctl configtest
systemctl enable --now apache2
systemctl reload apache2

echo '[4/6] Checking reverse-proxy origin (HTTP port 80)'
echo 'Public HTTPS and certificates are managed by the external reverse proxy.'
echo 'Forward codynick.kheradedu.ir to this server on port 80; preserve Host.'
echo 'No local certificate or inbound port 443 is required.'
python3 - "$domain" <<'PY'
import pathlib,re,sys
for link in pathlib.Path('/etc/apache2/sites-enabled').glob('*'):
 for block in re.findall(r'<VirtualHost\b[^>]*>.*?</VirtualHost>',link.read_text(),re.S|re.I):
  if re.search(r'<VirtualHost\s+[^>]*:80\s*>',block,re.I) and re.search(r'^\s*ServerName\s+'+re.escape(sys.argv[1])+r'\s*$',block,re.M|re.I):
   if re.search(r'^\s*(Redirect|RewriteRule|RewriteCond)\b',block,re.M|re.I):
    raise SystemExit('Remove redirects/rewrite rules from the HTTP origin site before deployment; HTTPS is handled by the external proxy.')
   sys.exit(0)
raise SystemExit('No enabled HTTP VirtualHost for '+sys.argv[1]+'; deployment has not started.')
PY

echo '[5/6] Deploying complete website with backup'
python3 "$repo/tools/upgrade_storage.py" check "$domain"
deploy_log=$(mktemp /tmp/codynick-deploy-XXXXXXXX.log)
CODYNICK_DOMAIN="$domain" bash "$repo/install.sh" | tee "$deploy_log"
website_backup=$(sed -n 's/^Backup: //p' "$deploy_log" | tail -n 1)

echo '[6/6] Installing/updating CAS and private projects'
if ! CODYNICK_DOMAIN="$domain" bash "$repo/cas/update.sh"; then
 if [[ -n $website_backup && -f $website_backup/rollback.sh ]]; then
  echo 'Account update failed; restoring the previous website.' >&2
  bash "$website_backup/rollback.sh"
 fi
 exit 1
fi
install -D -m 755 -- "$repo/upgrade-codynick.sh" /usr/local/bin/upgrade-codynick
rm -f -- "$deploy_log"
if ! python3 "$repo/tools/upgrade_storage.py" retain "$domain"; then
 echo 'Upgrade deployed. Backup retention incomplete. Check remaining space and the error above.' >&2
 df -h /root "$webroot"
fi
echo 'Future Kherad updates: upgrade-codynick'
printf '\nCodyNick %s ready: https://%s/blocks/\n' "$(cat "$repo/VERSION")" "$domain"
echo 'Close old tabs, reopen the editor and press Ctrl+F5.'
echo 'Rerun this same setup command to retry or reinstall this package.'
