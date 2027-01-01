#!/usr/bin/env bash
set -euo pipefail
if [[ ${EUID} -ne 0 ]]; then echo 'Run as root: bash install.sh' >&2; exit 1; fi
source_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
version="$(cat "$source_dir/VERSION")"
domain=${CODYNICK_DOMAIN:-codynick.kheradedu.ir}
domain=${domain,,}
[[ ${#domain} -le 253 && "$domain" == *.* ]] || { echo 'Enter a valid domain name, without https://, a path, or a port.' >&2; exit 1; }
IFS='.' read -r -a labels <<< "$domain"
for label in "${labels[@]}"; do
 [[ ${#label} -le 63 && "$label" =~ ^[a-z0-9]([a-z0-9-]*[a-z0-9])?$ ]] || { echo "Invalid domain name: $domain" >&2; exit 1; }
done
[[ "$domain" != *. && ! "$domain" =~ ^[0-9.]+$ ]] || { echo 'Use a DNS domain name, not an IP address.' >&2; exit 1; }
target_dir=/var/www/$domain
for name in blocks/features.js blocks/examples/demo-temperature-monitor-sim.codynick blocks/examples/demo-temperature-monitor-hw.codynick blocks/examples/demo-temperature-monitor-mixed.codynick assets/split-panels.js assets/split-panels.css simulator/split-view.js simulator/split-view.css assets/hardware-timing.js blocks/examples/test-bench-cjp.codynick blocks/examples/test-bench-cjp.py TEST_BENCH.md assets/theme.js assets/theme.css assets/menu-icons.svg sharing/index.html sharing/gallery.html sharing/manage.html sharing/editor.js sharing/editor.css sharing/viewer.js sharing/gallery.js sharing/covers.js simulator/gadgets84.png simulator/relay-id81.png sharing/manage.js sharing/import.js sharing/sharing.css sharing/icons.svg sharing/block-definitions.js sharing/landing.css admin/index.html admin/admin.js admin/admin.css blocks/access.js blocks/access.css blocks/sensor-examples.js simulator/world-assets.js simulator/world-assets.css simulator/soil-world.js simulator/soil-world.css VERSION README.md RELEASE_NOTES.md START_HERE.txt AI_IMAGE_DETECTION.md PROJECT_FORMAT.md index.html landing.css blocks/version.js blocks/accounts.js blocks/accounts.css blocks/index.html blocks/editor.css blocks/serial.js blocks/examples/hello.codynick blocks/examples/sim-dashboard.codynick blocks/examples/mixed.codynick blocks/examples/Real-temperature-Sim-distance.codynick blocks/examples/blink.codynick blocks/examples/temperature.codynick blocks/examples/joystick.codynick blocks/examples/stage-keyboard.codynick blocks/examples/stage-temperature.codynick blocks/examples/stage-joystick.codynick blocks/examples/dashboard-controls.codynick blocks/examples/dashboard-sprite.codynick blocks/stage.html blocks/stage-page.css blocks/stage-link.js dashboard/push-button.css dashboard/inputs.js blocks/examples/dashboard-controls.codynick blocks/examples/dashboard-sprite.codynick blocks/sprite-looks.js blocks/project-archive.js blocks/project-files.js blocks/vendor/jszip.min.js blocks/vendor/JSZIP-LICENSE.md blocks/sprites/appearances/rocket.svg blocks/sprites/appearances/ball.svg blocks/sprites/appearances/bee.svg blocks/sprites/appearances/bird.svg blocks/sprites/appearances/dog.svg blocks/sprites/appearances/athlete.svg blocks/sprites/appearances/cactus.svg blocks/sprites/appearances/apple.svg blocks/sprites/appearances/apartment.svg blocks/sprites/appearances/bike.svg blocks/sprites/appearances/diamond.svg blocks/sprite-model.js blocks/sprite-view.js blocks/sprite-blocks.js blocks/sprite-stage.css blocks/examples/stage-keyboard.codynick blocks/examples/stage-temperature.codynick blocks/examples/stage-joystick.codynick blocks/python-pilot.css blocks/python-pilot.js blocks/python-pilot-config.js blocks/python-color.js blocks/python-bridge.js blocks/python-worker.mjs blocks/codynick.py blocks/python-examples.json blocks/firmware.js blocks/firmware/manifest.json blocks/blocks.js blocks/hardware.js blocks/runtime.js blocks/block-specs.js blocks/vendor/blockly/blockly.min.js blocks/stage.css blocks/webserial.css blocks/python-preview.js blocks/project-menu.js blocks/ch340-usb.js blocks/linux-help.js blocks/live-store.js blocks/live-scheduler.js blocks/live-timer-worker.js blocks/live-router.js blocks/dashboard-blocks.js blocks/examples/Real-temperature-Sim-distance.codynick simulator/index.html simulator/app.js simulator/viewport.js dashboard/index.html dashboard/layout.js dashboard/layout-ui.js assets/tool-navigation.css assets/favicon.ico assets/codynick-logo.png assets/full-page-controls.js assets/full-page-controls.css blocks/example-publishing.js blocks/ai/ocr/samples/alice.jpg blocks/my-blocks.js blocks/my-blocks-python.js blocks/MY_BLOCKS.md blocks/editor-interactions.js blocks/block-icons.js assets/codynick-block-icon.png simulator/light-world.js simulator/light-world.css simulator/light-sensor-photo.png simulator/hand-light.png simulator/air-world.js simulator/air-world.css simulator/air-th-probe.png simulator/air-mist.svg simulator/air-heater.svg blocks/examples/WELCOME_DEMOS.md blocks/dfplayer.js simulator/dfplayer/catalog.json simulator/dfplayer/player.png simulator/dfplayer/ui.js blocks/examples/DFPLAYER_EXAMPLES.md tools/verify-dfplayer-assets.py blocks/examples/demo-dfplayer-basics-hw.codynick blocks/examples/demo-dfplayer-basics-sim.codynick blocks/examples/demo-dfplayer-joystick-hw.codynick blocks/examples/demo-dfplayer-joystick-sim.codynick blocks/examples/demo-dfplayer-plant-hw.codynick blocks/examples/demo-dfplayer-plant-sim.codynick blocks/examples/demo-dfplayer-weather-hw.codynick blocks/examples/demo-dfplayer-weather-sim.codynick blocks/examples/demo-countdown-signal-hw.codynick blocks/examples/demo-countdown-signal-sim.codynick blocks/examples/demo-joy-pixel-walker-hw.codynick blocks/examples/demo-joy-pixel-walker-sim.codynick blocks/examples/demo-mood-light-composer-hw.codynick blocks/examples/demo-mood-light-composer-sim.codynick blocks/examples/demo-pattern-memory-hw.codynick blocks/examples/demo-pattern-memory-sim.codynick blocks/examples/demo-speed-switch-hw.codynick blocks/examples/demo-speed-switch-sim.codynick; do
 [[ -f "$source_dir/$name" ]] || { echo "Missing package file: $name" >&2; exit 1; }
done
# Validate all recorded media before taking backups or replacing the website.
python3 "$source_dir/tools/verify-dfplayer-assets.py" "$source_dir/simulator/dfplayer"
# Check the LLM weights before taking backups or replacing the live website.
python3 - "$source_dir/blocks/ai/llm" <<'PYMODEL'
import hashlib
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
files = json.loads((root / "ASSETS.json").read_text())["files"]
for name, expected in files.items():
    path = root / name
    if not path.is_file():
        raise SystemExit(f"Missing language model asset: {path}")
    with path.open("rb") as asset:
        digest = hashlib.sha256()
        for chunk in iter(lambda: asset.read(1024 * 1024), b""):
            digest.update(chunk)
        actual = digest.hexdigest()
    if actual != expected:
        raise SystemExit(f"Invalid language model asset: {path}. Fetch Git LFS objects before retrying.")
PYMODEL
firmware_file="$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["file"])' "$source_dir/blocks/firmware/manifest.json")"
[[ "$firmware_file" =~ ^CodyPi\.[a-f0-9]{64}\.hex$ && -f "$source_dir/blocks/firmware/$firmware_file" ]] || { echo 'Missing firmware image.' >&2; exit 1; }
if [[ ${1:-} == --validate-only ]]; then exit 0; fi
[[ -d "$target_dir" ]] || { echo "Website directory does not exist: $target_dir" >&2; exit 1; }
backup_dir="$(mktemp -d /root/codynick-portal-backup-XXXXXXXX)"
printf '%s\n' "$domain" > "$backup_dir/deploy-domain"
staging_dir="$(mktemp -d "$target_dir/.codynick-install-XXXXXXXX")"
trap 'rm -rf -- "$staging_dir"' EXIT
for section in blocks simulator dashboard admin sharing; do cp -a -- "$source_dir/$section" "$staging_dir/$section"; done
chmod -R u+rwX,go+rX "$staging_dir"
chown -R root:root "$staging_dir"
# Preserve the old root page and all obsolete assets from our earlier releases.
for name in VERSION README.md RELEASE_NOTES.md START_HERE.txt TEST_BENCH.md AI_IMAGE_DETECTION.md PROJECT_FORMAT.md index.html landing.css app.js style.css hardware.js runtime.js block-specs.js blocks.js; do
 if [[ -e "$target_dir/$name" || -L "$target_dir/$name" ]]; then cp -a -- "$target_dir/$name" "$backup_dir/$name"; fi
done
for section in blocks simulator dashboard admin sharing; do
 if [[ -e "$target_dir/$section" || -L "$target_dir/$section" ]]; then mv -- "$target_dir/$section" "$backup_dir/$section"; fi
 if ! mv -- "$staging_dir/$section" "$target_dir/$section"; then
  for restore in blocks simulator dashboard admin sharing; do
   if [[ -e "$backup_dir/$restore" ]]; then rm -rf -- "$target_dir/$restore"; mv -- "$backup_dir/$restore" "$target_dir/$restore"; fi
  done
  echo 'Installation failed; previous sections restored.' >&2; exit 1
 fi
done
mkdir -p "$target_dir/assets" "$backup_dir/assets"
for name in split-panels.js split-panels.css hardware-timing.js theme.js theme.css menu-icons.svg tool-navigation.css favicon.ico codynick-logo.png full-page-controls.js full-page-controls.css codynick-block-icon.png; do
 if [[ -e "$target_dir/assets/$name" ]]; then cp -a -- "$target_dir/assets/$name" "$backup_dir/assets/$name"; fi
 install -m 644 -o root -g root -- "$source_dir/assets/$name" "$target_dir/assets/"
done
install -m 644 -o root -g root -- "$source_dir/index.html" "$source_dir/landing.css" "$source_dir/VERSION" "$source_dir/README.md" "$source_dir/RELEASE_NOTES.md" "$source_dir/START_HERE.txt" "$source_dir/TEST_BENCH.md" "$source_dir/PROJECT_FORMAT.md" "$source_dir/AI_IMAGE_DETECTION.md" "$target_dir/"
for name in app.js style.css hardware.js runtime.js block-specs.js blocks.js; do rm -f -- "$target_dir/$name"; done
# Remove only the old root-level Blockly directory, preserving other vendor assets.
if [[ -e "$target_dir/vendor/blockly" || -L "$target_dir/vendor/blockly" ]]; then
 mkdir -p "$backup_dir/vendor"
 mv -- "$target_dir/vendor/blockly" "$backup_dir/vendor/blockly"
fi
cp -- "$source_dir/rollback.sh" "$backup_dir/rollback.sh"
printf '\nInstalled CodyNick Portal %s\nHome: https://%s/\nEditor: https://%s/blocks/\nBackup: %s\nRollback: bash %s/rollback.sh\n\nOpen the site and press Ctrl+F5. Website deployment complete.\n' "$version" "$domain" "$domain" "$backup_dir" "$backup_dir"
