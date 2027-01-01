# CodyNick Portal 3.21.1-ai.113

Authentication upgrade: see [AUTH_UPGRADE.md](AUTH_UPGRADE.md) for the local ZIP command, permissions, superadmin setup/recovery and test steps. Existing CAS settings and project ownership are preserved.

Use only Soil Moisture I2C ID104 (0x68), with CodyPi 1.19.11. Missing, timed-out or invalid soil gadget readings return zero without stopping the program. Keep existing Blocks/Python APIs and soil simulation. Retain all earlier cumulative features. Physical CJP/gadget validation remains pending.

Add General > My Blocks > Make a Block for reusable command stacks with Number, Text and Boolean inputs. Custom blocks support nested calls, local parameters, rename/edit/reorder, duplication, native undo/redo, project save/load and published viewer rendering. Generate async browser Python and transfer it explicitly to the Python editor. Hardware/Simulation targets remain on the blocks inside the definition. Stop interrupts calls and loops; recursion is limited to 32 frames. Retain all prior gadgets, audio and Demo projects. Firmware remains CodyPi 1.19.11.

See [My Blocks guide](blocks/MY_BLOCKS.md).

DFPlayer now supports prerecorded phrases, numbers, emotions, playback controls
and real-audio simulation. Four switchable examples are under Demo. Hardware
requires bundled CodyPi 1.19.11. See blocks/examples/DFPLAYER_EXAMPLES.md.

Air Temp/Hum also provides temperature and humidity blocks, with mist spray and
heater simulation assets. Hardware requires bundled CodyPi firmware 1.19.11.

The five earlier welcome projects are also available in Examples > Demo, each with a switchable target and matching Blocks/Python. See blocks/examples/WELCOME_DEMOS.md.

This release includes a Light Sensor intensity block for Hardware and Simulation.
The simulator uses the supplied gadget photo and draggable hand lights: moving
a light toward the marked sensing point increases the measured percentage.
Below the photo are the intensity label, numeric box and progress bar.
All earlier editor, RGB LED, display and branded-block improvements are retained.

CodyPi 1.19.11 is bundled for Sound Player, Light Sensor and Air Temp/Hum hardware.
Reconnect the CJP and accept its firmware update. Simulation needs no board.

Cumulative hardware block update: number/variable sockets, RGB LED naming, and
seven-segment character text. Hardware text requires CodyPi 1.19.7; reconnect
the CJP and accept its firmware update. Simulation requires no firmware update.

Cumulative browser AI workbench trial. See [AI_IMAGE_DETECTION.md](AI_IMAGE_DETECTION.md).

CodyNick is a browser-based programming environment with Blocks and Python editors
for real CodyNick gadgets, simulated gadgets, live dashboards and a sprite stage.

Repository: [codynick/platform-server-browser-upload](https://github.com/codynick/platform-server-browser-upload)

The standard IDE release uses the `AI` branch; the school installation uses
`Kherad`. The separate `main` branch is the older standard release, not an alias
for `AI`. Use the matching command below on the intended server.

The searchable example library groups projects into Demo, General, Sensors, Hardware, Dashboards,
Sprites and Combined projects. A fresh editor starts with empty Blocks and Python programs and only CJP in Simulation;
landing-page cards open their selected example explicitly. Every example is an editable
personal copy containing both programs and complete panel setup, initially stopped.
See [the project table](blocks/examples/ZONE_EXAMPLES.md) for the fifteen zone examples.

## Installation and upgrades

Run the matching command in an interactive terminal on the Debian/Ubuntu server.
Both commands install or update, reuse the saved domain and CAS configuration,
and create backups.

### Standard IDE installation (AI)

Use this for the main CodyNick IDE site (`ide.codynick.com`), from branch `AI`:

```bash
wget -4 -O /tmp/codynick-ai-setup.sh "https://raw.githubusercontent.com/codynick/platform-server-browser-upload/AI/setup.sh?$(date +%s)" && sudo bash /tmp/codynick-ai-setup.sh
```

After one successful update with this installer, future standard AI updates are:

```bash
upgrade-codynick
```

### Standard upgrade storage and retention

The installer requires at least 2 GiB free on /root and /var before downloading dependencies. Before deployment it estimates the space needed for staging, backups and database work, with a 1 GiB reserve on each affected filesystem. It stops if space is insufficient. Cleanup happens after successful deployment, so a full server needs space freed before retrying.

For the current domain the installer keeps the five most recent complete backups of each type in /root, ordered by backup directory modification time. Older full backups are removed. Older CAS snapshots remain indefinitely under `/root/codynick-cas-snapshots/<domain>/<original-backup-name>/` with their database path when available. These snapshots contain private account and project data. They support database recovery only. Use a retained full backup for complete rollback.

The command requests sudo when needed and reuses the existing setup process,
saved domain, backups and configuration. To install only the shortcut on an
existing server, run this once (it does not deploy the website):

```bash
wget -4 -O /tmp/upgrade-codynick.sh "https://raw.githubusercontent.com/codynick/platform-server-browser-upload/AI/upgrade-codynick.sh?$(date +%s)" && sudo bash /tmp/upgrade-codynick.sh --install
```

This shortcut always uses `AI`. Use the separate command below for Kherad.

### Kherad installation (Kherad)

Use this on the Kherad server (`codynick.kheradedu.ir`), from branch `Kherad`:

```bash
wget -4 -O /tmp/codynick-kherad-setup.sh "https://raw.githubusercontent.com/codynick/platform-server-browser-upload/Kherad/setup.sh?$(date +%s)" && sudo bash /tmp/codynick-kherad-setup.sh
```

Each updater uses its own checkout: `/root/platform-server-browser-upload-ai`
or `/root/platform-server-browser-upload-kherad`. Run it on the intended server;
the saved domain selects the website, not the branch name.

Package installation waits up to 10 minutes for the dpkg frontend lock when
Ubuntu unattended upgrades are using it. If that wait expires, let the other
package operation finish and rerun the same command. No separate workaround
configuration is required.

The updater keeps a separate AI checkout at /root/platform-server-browser-upload-ai,
installs Git LFS, and downloads the language model before deploying the website.
It reuses the saved domain and CAS configuration and creates a website backup.
Allow disk space for the checkout, LFS cache, deployed files, and backups.
Close old tabs and hard-refresh /blocks/ after deployment.
The developer checks and reference results are in tests/ai.

## Split view controls

Simulation has floating **Add gadget** and **Add asset** buttons at top left.
Simulation, Dashboard and Sprites each have a top-right **Open in new tab** icon.
The old three-button opening row is hidden to give the panels more space.
Standalone views keep their headings and controls; keep the IDE tab open when
using them. Simulation's heading and status toolbar are hidden only in split view.

## Temperature Monitor examples

Under **Examples > Demo**, Temperature Monitor starts in Simulation and can switch to Hardware. Mixed has its own card. All three direct links still work.

- [Simulation](https://ide.codynick.com/blocks/?example=demo-temperature-monitor-sim): simulated temperature sensor to simulated seven-segment; no hardware.
- [Hardware](https://ide.codynick.com/blocks/?example=demo-temperature-monitor-hw): real sensor to real standalone seven-segment; requires CJP and both gadgets.
- [Mixed](https://ide.codynick.com/blocks/?example=demo-temperature-monitor-mixed): real sensor to simulated seven-segment; requires CJP and a temperature sensor only.

Each contains matching Blocks and Python, rounds readings to one decimal place,
and pauses 0.2 seconds per loop. Dashboard contains exactly one temperature-history
graph showing the latest 200 samples of the displayed reading. Both cards appear under Sensors and Hardware. The advanced **Temperature sensor: HW and SIM**
example remains available separately.

## Included in this release

- Blocks and browser Python, syntax colouring, examples, runtime alerts and CJP
  firmware checking/upload support.
- Simulation and live dashboards, including momentary/toggle buttons, sliders,
  graphs and red/green LED indicators.
- One sprite with eleven appearances, motion/sensing/speech, and Open Stage in a
  separate tab. Keep the originating editor open to run the program.
- Complete .codynick ZIP projects and account snapshots with both programs and
  scene configuration; all thirty-two examples restore both editors and initial state.

See [SPRITES.md](SPRITES.md), [DASHBOARD_WIDGETS.md](DASHBOARD_WIDGETS.md),
[APPEARANCES.md](APPEARANCES.md), [PROJECT_FORMAT.md](PROJECT_FORMAT.md) and
[VALIDATION.md](VALIDATION.md).

## Alternative: manual ZIP upgrade

Upload codynick-platform-upgrade-3.18.0.zip to /root/ on the existing server and run:

```bash
sudo unzip -o /root/codynick-platform-upgrade-3.18.0.zip -d /root/ && sudo bash /root/codynick-platform-upgrade-3.18.0/update-local.sh
```

The ZIP verifies its payload, reuses the saved domain and preserves the account
backend/settings/database. It prints a website backup location. Roll back the
latest manual update with `sudo bash /root/codynick-python-rollback.sh`.
For the GitHub installer, use the exact website and CAS backup/rollback paths
printed during that installation. No new compilation/backend service is added.

## Server requirements

Use a Debian/Ubuntu VPS with `apt-get`, systemd, and root or sudo access.
`wget` must be available to run the command above. If it is missing, install it
with `sudo apt-get update && sudo apt-get install -y wget`.

Before installation:

1. Point the chosen domain's DNS A record to the VPS public IPv4 address.
2. If an AAAA record exists, ensure it points to a working IPv6 address on this
   VPS; otherwise remove the incorrect record.
3. Allow inbound TCP ports **80 and 443** through server/provider firewalls.
4. Keep the separate CAS identity server available at `id.codynick.com`.

The installer installs dependencies, creates the Apache website, obtains/checks
HTTPS, deploys the application, and installs the CAS backend and private project
storage. **HTTPS is configured before application/CAS deployment.**

If installation stops, fix the reported error and run the same command again.
A failed installation does not require reinstalling the OS.

## First-installation CAS settings

Use these working settings for the CodyNick identity server:

| Setting | Value |
| --- | --- |
| CAS base URL | `https://id.codynick.com/cas` |
| CAS validation URL | `https://id.codynick.com/cas/serviceValidate` |
| Stable CodyNick ID attribute | `cn_id` |
| Name attribute | `first_name` |
| Email attribute | `email` |

The first-installation prompts look like this. Text after the colon shows what
to enter; an empty response accepts the displayed default.

```text
First installation: confirm the settings of your existing CAS server.
CAS base URL [https://id.codynick.com/cas]:
CAS validation URL [https://id.codynick.com/cas/p3/serviceValidate]: https://id.codynick.com/cas/serviceValidate
Stable CodyNick ID attribute [__principal__; __principal__ means CAS user]: cn_id
Name attribute [name]: first_name
Email attribute [email]:
```

**Override the suggested `/p3/serviceValidate` URL with `/serviceValidate`.**
Also enter `cn_id` and `first_name` instead of accepting `__principal__` and
`name`. Press Enter for the base URL and email attribute shown above.

These are configuration values to enter at the prompts; documenting them does
not change the installer's built-in defaults. Existing configurations are reused
during upgrades, so the first-installation questions are not repeated.

## CAS service registration

On `id.codynick.com`, allow these exact URLs for `code.codynick.com`:

```text
https://code.codynick.com/auth/callback
https://code.codynick.com/blocks/
```

- `/auth/callback` is the login service URL.
- `/blocks/` is the return destination after central logout. CAS must permit
  post-logout redirection.

No URL patterns are required. For another website domain, register the same paths
with that hostname. Moving to another VPS while keeping the domain does not
change these registered URLs. The installer cannot edit the separate CAS server's
service registry.

## Features and account behavior

- Blockly editor with per-block Hardware/Simulation routing.
- Real hardware connection through the browser; programs execute in the editor
  tab, which must remain open.
- Simulator and dashboard, including separate live-view tabs.
- CAS login, private account projects, account Save/Load, and project deletion.
- Guest editing and portable `.codynick` file upload/download; sign in for private account saving.
- Every free/guest run has a maximum duration and independent cooldown, including examples. Defaults are 60 seconds running and 10 seconds waiting; saved per-user runtime overrides are preserved. Admins can configure both values for signed-in users.
- Active dated subscriptions and Unlimited grants allow unrestricted runs. Admins can set UTC subscription dates; Unlimited overrides but preserves those dates.
- Sign out clears the local workspace/account state and visits central CAS
  logout. Its return to the editor depends on the CAS redirect policy above.
- Header: **Logo · File · Advanced · Examples · Show/Hide Spaces · Connect · Run ·
  Sign in/out**, with only the username below the account button.
- File, Advanced, Examples, and Spaces controls are vertically centered against
  the logo on desktop. Examples opens the example chooser.
- Legacy browser-copy import/removal buttons are absent.

The fixed-callback CAS flow retains its explicit identity confirmation step at
`/auth/confirm`. This release does not remove that extra click.

## Hardware timing

As superadmin, open `/admin/superadmin.html` and use **Hardware timing**.
Set **Command delay** and **Read delay** to integer values from 0 to 200 ms,
then click **Save timing**. **Reset to 5 ms** restores both defaults.
Settings apply platform-wide to Blocks and Python; open editors refresh within
five seconds. Values saved by the earlier local timing patch are preserved.
Command delay applies to
individual RGB LEDs. Read delay follows each successful joystick reply.
Each direction check still polls separately. The main Blocks loop pauses 50 ms.

## Superadmin sign-in

For the standard IDE, open [Superadmin sign-in](https://ide.codynick.com/superadmin/sign-in).
For Kherad, open [Superadmin sign-in](https://codynick.kheradedu.ir/superadmin/sign-in).
For another domain, use `https://YOUR-DOMAIN/superadmin/sign-in`.

Sign in with username `admin` (or `info@codynick.com`) and the local superadmin
password set during installation. There is no default password. This dedicated
login remains available when regular sign-in methods are disabled.
After signing in, open `/admin/` for Accounts and runtime limits, or
`/admin/superadmin.html` for authentication settings.
For password recovery, see [Sign-in and management](AUTH_UPGRADE.md#sign-in-and-management).

## Set the no-subscription runtime

Sign in as **superadmin**, open **Accounts** (`/admin/`), and under **Default
limits** set **Default runtime (seconds)** to `15`, then click **Save defaults**.
Keep the cooldown at the desired value (for example `10` seconds).
This applies to guests and users without custom limits, starting with their next
run. Existing user overrides stay unchanged: select each affected account and
set **Maximum runtime (seconds)** to `15` and save. Active subscriptions,
Unlimited access and admin accounts remain unrestricted. No redeployment is needed.

## Maintainer publishing procedure

1. Copy the complete cumulative release contents into the root of your local
   repository. Keep the existing `.git` directory; do not add a nested package
   folder around the source.
2. Review, commit, and push the release to `AI` using your own GitHub account.
3. Close all old CodyNick editor, simulator, and dashboard tabs.
4. Run the same single-line VPS command shown above.
5. Open the editor at your domain's `/blocks/` path and press **Ctrl+F5**.

Example commands from your local repository, with `AI` checked out:

```bash
git status
git add .
git commit -m "Upgrade CodyNick Portal"
git push origin AI
```

For a README-only change, stage only that file:

```bash
git add README.md
git commit -m "Document setup command and working CAS settings"
git push origin AI
```

An upgrade preserves existing CAS configuration and private project data. The
VPS Git checkout must be clean and on `AI`; setup stops instead of overwriting
uncommitted server-checkout changes. Already-open tabs keep running old scripts
until closed/reloaded.

## Server locations and diagnostics

| Item | Location |
| --- | --- |
| Repository checkout used by GitHub setup | `/root/platform-server-browser-upload-ai` |
| Saved domain | `/etc/codynick/domain` |
| Website | `/var/www/<your-domain>/` |
| CAS configuration | `/etc/codynick-cas/config.json` |
| Private project database | `/var/lib/codynick-cas/projects.sqlite3` |
| Backend service | `codynick-cas` |

Check the account service and its logs:

```bash
sudo systemctl status codynick-cas --no-pager
sudo journalctl -u codynick-cas --since "10 minutes ago" --no-pager
```

Authentication responses include `Server-Timing`; sanitized logs record request
path, status, and duration. Do not share ticket query strings or session cookies
when reporting a problem. The previously reported roughly 10-second sign-in
delay has not been independently diagnosed by the packaged tests.

Installation prints backup locations and rollback commands. Static deployment
and CAS deployment have separate backups. A rollback preserves the private
project database; it does not restore deleted projects. For a complete backup,
include the CAS configuration and database using a consistent SQLite backup.
A clean OS reinstall without restoring those files creates fresh local settings
and an empty project database; accounts on the separate CAS server remain there.

## Development checks

With Python backend dependencies and Node installed, run:

```bash
python3 tests/test_setup.py
python3 cas/test_install.py
node cas/test_accounts.cjs
(cd cas/backend && python3 -m unittest -q)
```

The setup fixture tests use temporary files and mocked server services, including
fresh setup, repeated setup, DNS/TLS failures, and retry behavior. Existing Node
suites cover editor, runtime, connection, simulation, and dashboard behavior.
See `VALIDATION.md` for scope and limitations. These tests do not replace live
HTTPS, CAS, hardware, and browser verification.

## CJP firmware updates

The editor checks the bundled CodyPi release when connecting and offers confirmed Uno firmware installation when needed. See [firmware release instructions and device validation](blocks/firmware/README.md).

## Browser Python

See [PYTHON_PILOT.md](PYTHON_PILOT.md) for ZIP installation, testing and rollback instructions.

## Recorded audio and matching microSD

DFPlayer recordings are checked against catalogue SHA256 values before deployment.
Only selected non-Hafez audio is bundled; recordings load on demand in Simulation.
For a matching SD folder tree, run `python3 tools/prepare-dfplayer-sd.py EMPTY_OUTPUT_DIRECTORY`
from this checkout. The destination must be empty; source recordings are preserved.
See [DFPlayer examples and mapping](blocks/examples/DFPLAYER_EXAMPLES.md) for the
emotion duplicate choices, number ranges and hardware stop limitation.

## CJP production test bench

Open **Examples > Test Benches > CJP Production Test Bench**, connect CJP, choose Blocks or Python and press Run. Open Dashboard for sensor readings and output tests. See [TEST_BENCH.md](TEST_BENCH.md) for gadget requirements, operation and limitations.

## Examples and journeys

Open **Examples** to browse all 54 illustrated projects or sign in for a guided journey.
The three setup questions suggest a starting point. **Change journey** lets you
revise your answers. Your assessments stay with the examples you have tried.

Each chapter has five stops. Click any stop to preview it, or use **Previous** and
**Next** across chapters. Choose **Show all chapters** to jump between chapters.
**Start** loads the example and replaces the workspace after confirmation. Save your edits separately. **Resume** remembers the journey step. Browsing the map keeps your place.

Each progress segment corresponds to one stop. **I did it myself** and
**I had help** count toward completion. **Still practicing** stays open and
**Skip for now** marks the stop with a red cross. You can repeat a project and update your
answer. Choose **Review journey** at the last stop to revisit any of the 15 stops.

Admins can use **Examples → Student journeys** to grant Teacher access and
assign students. Teachers see only their assigned students’ progress and
self-assessments. Choosing **I’m a teacher** during setup only
personalizes the journey.

## Revision history

### 3.21.1-ai.115 - Easier water controls

- The water tap now controls the flow. Turn the blue wheel clockwise for more water, from closed to 30 L/min. Click it to close or reopen it; the mouse wheel and arrow keys also work. This replaces the tap flow and water speed settings.
- Shortened the water pipe so the gadgets appear larger, and made water examples open with the whole scene in view. Scenes saved with ai.114 keep their sensor, valve and tank fitted to the pipe.
- Added an Empty button on the tank, a Leak checkbox on the pipe and a Reset button beside the water volume on the Flow Meter.
- Listed the six water examples under Sensors as well as Demo and Dashboards, and updated their instructions.
- Moved the sensor cable away from the USB plug. The Flow Meter remains simulation only; no physical Flow Meter has been tested with the platform.

### 3.21.1-ai.114 - Flow Meter in the simulator

- Added the Flow Meter (I2C ID 65) to the simulator. Set the flow with its slider, or drag its sensor onto a water pipe to measure the water there. The card shows litres per minute and litres since the last reset.
- Added three water assets: a pipe with a tap, an adjustable flow, an optional leak and a 10× speed; a valve opened by Relay Port 1 or 2; and a 10-litre tank that can overflow and be emptied.
- Added Flow Meter blocks for water flow rate, water volume and reset, with matching Python: `flow.rate()`, `flow.total()` and `flow.reset()`.
- Added six water examples in Blocks and Python with dashboards: Flow Meter Test, Fill the Bottle, Water Bill, Automatic Tank Filler, Daily Water Budget and Leak Detective.
- The Flow Meter works in Simulation only in this release. With a Hardware target, its blocks stop with a message that the next CodyPi update is needed. CodyPi is unchanged, and no physical Flow Meter has been tested with the platform.

### 3.21.1-ai.113 - Share example links

- Copy a link from a catalog card or the selected journey project. Links open the original example in the editor on the current site. A checkmark and message confirm copying, with manual copying available when clipboard access is unavailable.

### 3.21.1-ai.112 - Journey navigation

- Added Back to Examples to the journey header so learners can return to the opening choices without closing the dialog or changing their saved progress.
- Added Change journey to the opening Examples window for signed-in learners with a saved journey.

### 3.21.1-ai.111 - Journey feedback button contrast

- Gave the floating “How did it go?” button a solid purple background and bold white text across editor themes.

### 3.21.1-ai.110 - Open journey projects in the editor

- Click a journey icon to preview the project or double-click to open it in the editor. The Open in editor button provides the same action for touch and keyboard users.
- Kept the workspace replacement confirmation and existing journey progress rules.

### 3.21.1-ai.109 - Four-season journeys

- Added Spring, Summer, Autumn and Winter tabs with five projects each, seasonal landscapes, progress indicators and completion badges.
- Kept the first 15 projects in order on existing journeys and added five Winter projects per path. Browsing seasons leaves saved progress intact.
- Updated student reports to use season names and added a celebration for finishing all 20 projects.

### 3.21.1-ai.108 - Explore examples caption

- The Explore examples card now reads "Pick any of the 100+ examples." The catalog still shows exact counts.

### 3.21.1-ai.107 - Learning projects and expanded journeys

- Added 51 paired Blocks and Python projects, bringing the visible catalog to 105. Added butterfly, bear, monster and star appearances.
- Added ten audience paths with three five-step chapters each. Learners can keep their existing route or switch to an expanded journey. Reports use the saved route.
- Retained ai.106 simulator gadget sizing and optimized images. The learning projects support simulation. No physical device validation was performed.

### 3.21.1-ai.106 - Simulator gadget sizing and smaller images

- Reduced nine PNG files from 15.11 MB to 3.28 MB combined. Each is under 600 KB.
- Matched the visible area of gadget bodies across the simulator, with roughly twice the area for CodyJoy Pro. The Ultrasonic sensor uses a sharper 506 KB close-up on the stage and keeps its full photo in the picker.
- Run `upgrade-codynick` and hard-refresh the editor to load the updated images.

### 3.21.1-ai.105 - Journey progress and resume

- Each chapter shows five progress segments. Independent work and assisted work count as done. Skips have a red cross. Practice stays open.
- Previous and Next cross chapters. A blue ring and pointer highlight the selected stop. Map browsing preserves the resume step. Next asks for self-assessment on unfinished attempts. Repeating a previous project keeps its rating until feedback and returns to the saved stop.
- Review all 15 stops from the last stop. Saved ai.104 journeys start from the existing recorded step.
- Run `upgrade-codynick` for the full AI branch update and reload the editor. The standalone ai.104 patch is `codynick-journeys-3.21.1-ai.105.zip`.

### 3.21.1-ai.104 - Examples choices for signed-in users

- Each visit to Examples offers browsing or starting or resuming a journey. My journey returns directly to the saved step.
- On ai.103 run `sudo python3 codynick-examples-3.21.1-ai.104.zip` and reload the editor.

### 3.21.1-ai.103 - Direct editor sign-in

- Sign-in automatically keeps the guest project in this tab without a confirmation. If the snapshot fails, the editor stays open.
- On ai.102 run `sudo python3 codynick-examples-3.21.1-ai.103.zip` and reload the editor.

### 3.21.1-ai.102 - Examples heading

- Keep the Examples heading above the guest choices when reopening the window from the catalog.
- On ai.101 run `sudo python3 codynick-examples-3.21.1-ai.102.zip` and reload the editor.

### 3.21.1-ai.101 - Examples controls and sign-in recovery

- Swapped Load Example and Cancel, emphasized the catalog title and added a header sign-in button and close control.
- Guest sign-in in the editor uses a one-time same-tab project snapshot for up to 30 minutes. Save after returning to keep a private account copy. Running programs must stop first. Temporary AI inputs are excluded.
- Run `sudo python3 codynick-examples-3.21.1-ai.101.zip` on ai.100 and reload the editor.

### 3.21.1-ai.100 - Illustrated guest choices

- Guests opening Examples can sign in for a saved journey or browse the full catalog without signing in. The catalog keeps its sign-in shortcut.
- Run `sudo python3 codynick-guest-3.21.1-ai.100.zip` on ai.99 and reload the editor.

### 3.21.1-ai.99 - Journey access and artwork

- Guests open the example library with a sign-in shortcut. Journeys require an account.
- Illustrated all setup and change cards, added round chapter artwork, moved Change journey to the header and fitted the journey to the editor window.
- Run `sudo python3 codynick-journeys-3.21.1-ai.99.zip` on ai.98 and reload the editor.

### 3.21.1-ai.98 - Example journeys

- Examples offers three setup questions, three five-stop chapters, free navigation, repeat visits, skipping and self-assessment. Browse all opens the original catalog.
- Guests resume in the same browser. Signed-in users save their place and feedback to their account. Save edited designs separately.
- In Examples > Student journeys, admins can grant Teacher reporting access, select a teacher and assign students by account. Teachers see only assigned students. Removing Teacher clears their assignments.
- Run `sudo python3 codynick-journeys-3.21.1-ai.98.zip` on ai.97. The installer restarts codynick-cas. Reload the editor.

### 3.21.1-ai.97 - Save As and Load sign-in prompt

- Signed-out users can click Save As and Load to see the same “Please sign in first.” message as Save.
- On ai.96 run `sudo python3 codynick-save-3.21.1-ai.97.zip` and reload the editor.

### 3.21.1-ai.96 - Signed-out Save prompt

- Toolbar Save and File > Save show “Please sign in first.” for signed-out users.
- On ai.95 run `sudo python3 codynick-save-3.21.1-ai.96.zip` and reload the editor.

### 3.21.1-ai.95 - Illustrated example cards

- Added 54 illustrated previews using simulator gadget images and sprite assets. The Examples window loads local previews on demand and keeps the text visible if a file is missing.
- On the ai.94 host, run `sudo python3 codynick-illustrated-examples-3.21.1-ai.95.zip` and reload the editor. The installer backs up changed files under /root.

### 3.21.1-ai.94 - Tabler controls and workspace layout

- Tabler uses compact editor commands, larger menu rows, spaced panels, distinct active tabs and consistent buttons, forms and dialogs. Connect, Run and Stop retain separate states.
- Updated the home page, community and account forms, AI tools, simulator, dashboard and sprite stage. Preserved block categories, syntax colors and live gadget indicators. All appearance changes are scoped to Tabler.
- Upload codynick-tabler-3.21.1-ai.94.zip to an ai.93 platform host and run `sudo python3 codynick-tabler-3.21.1-ai.94.zip` from that directory. The patch backs up the affected web files under /root. Reload the page after installation. The server keeps its selected theme.

### 3.21.1-ai.93 - Tabler platform theme

- Superadmins can select Tabler in Accounts > Platform theme. The existing selection persists across upgrades. Open pages apply the shared setting on focus or within 30 seconds while visible.
- Fold the desktop sidebar to icons or open the mobile drawer for platform links. Project menus, workspace tabs, Run and Connect stay in the editor.
- Navigation adapts Tabler 1.8.8 from tabler-dev.zip (core/scss/layout/_navbar.scss, sidebar variables and core/js/src/sidebar.ts). The MIT license is in assets/tabler-LICENSE.txt.
- From the upload directory on a 3.21.1-ai.92 platform server, run `sudo python3 codynick-tabler-3.21.1-ai.93.zip`. The installer backs up affected files under /root, restarts codynick-cas and restores the files if the health check fails.

### 3.21.1-ai.92 - Community project covers

- Publish with a 16:9 preview. Automatic combines up to three project views or uses a code preview. Choose Simulation, Dashboard, Sprites, Blocks or Python to override it.
- Upload a JPEG, PNG or WebP up to 5 MB. The center crop is stored with the publication. Review the image and avoid private information.
- Existing projects get automatic previews from public snapshots as cards enter view. Republish to save a cover.

### 3.21.1-ai.91 - Interactive simulator gadgets

- Move the standalone joystick knob or use arrow keys. Tap it for Click. Toggle motion at the PIR dome and present or remove an RFID card with an editable eight-digit hexadecimal UID.
- Show UltraSeg output on its four-digit display and indicate Wi-Fi and cloud connection status.
- Compact borderless controls for these five gadgets and the temperature, soil moisture and ultrasonic sensors.

### 3.21.1-ai.90 - Two cooling fans with Air Temp/Hum

- Open Examples > Relay for Hardware and Simulation projects in Blocks and Python.
- Port 1 runs at 28 °C or higher. Port 2 runs at 30 °C or higher. Each turns off below its threshold.
- Green indicates zero fans, yellow one and red two. Stop leaves the last command active.

### 3.21.1-ai.89 - Automatic simulation setup and Relay examples

- Run in Blocks adds required simulation gadgets, keeps their positions and removes unused gadgets. The new layout persists after Stop.
- Hardware-only runs leave the simulator alone. Added a Relay category and two temperature examples.

### 3.21.1-ai.88 - Relay ID81 in the simulator

- Add Relay to the stage to see a bulb for each port. Red, yellow and green LEDs respond independently.
- Read either commanded port state in Blocks or browser Python.

### 3.21.1-ai.87 - Dual Relay ID81 and independent LEDs

Use CodyPi 1.19.15 and dual ID81 firmware v2.1.0. Turn Relay selects Port 1
or Port 2. Turn LED controls red, yellow and green independently. Both menus
accept 0/1 or false/true. Other connected values leave the output unchanged.
Removing a connected block restores the previous ON/OFF selection.
Outputs hold their commands after Stop or disconnect until changed or reset.

### 3.21.1-ai.83 - Simulator gadget dragging and Sound Player

- Drag gadgets by their image or header. Controls remain interactive.
- Show the lime-green Sound Player in the gadget list and on the stage.
- Remove panel borders, keep the progress bar within the panel and group Volume and Mute on one row.

### 3.21.1-ai.82 - Duplicate placement and category scrolling

- Keep duplicates under the pointer when Blockly scrolls the workspace during placement.
- Keep category blocks at their original size while scrolling.
- Scroll vertically in the workspace, use Shift + wheel for horizontal movement and Ctrl + wheel to zoom at the pointer.

### 3.21.1-ai.81 - Switchable example targets

- All 40 single-target gadget programs start with one Set default target to block. Change the first import in the independent Python program to select hardware or simulation.
- Twelve equivalent pairs share Simulation-first cards. Existing example links retain their initial target. The library now lists 52 examples, including all nine mixed-target examples.
- Before Run, Blocks checks the startup target so Simulation can run disconnected and Hardware checks for required gadgets.

### 3.21.1-ai.80 - Upgrade storage protection and compact toolbar

- Upgrade directly from ai.78. The standard AI installer includes the compact toolbar from the ai.79 trial. Use the chevron or Ctrl+Shift+H to toggle it and move the mouse to the top edge for temporary access.
- Check available space before downloads and deployment. After successful service checks, keep the five newest full Portal and five newest full CAS backups per domain. Preserve older CAS database snapshots separately and report remaining space.

### 3.21.1-ai.79 - Compact editor toolbar (local trial)

- Use the chevron beside Blocks and Python or Ctrl+Shift+H to hide or restore the top toolbar. The browser remembers the preference.
- Compact mode keeps USB and Run/Stop accessible. Move the mouse to the top edge to reveal the toolbar temporarily without shifting the workspace.

### 3.21.1-ai.78 - Runtime target switching and Trim Bar input dropdown

- Under General > Target, use Set default target to switch between Hardware and Simulation during a run, including inside loops, conditions and custom blocks. Each run starts with Hardware. New gadget blocks follow Default. Explicit targets in existing projects take precedence.
- For Trim Bar segment, select OFF or ON or insert a variable or reporter. The input accepts OFF/ON, false/true and 0/1. Variables stay oval and Boolean reporters stay hexagonal. Removing the reporter restores the dropdown.
- Existing segment selections load in the editor and shared project viewer. Generated browser Python follows runtime target changes.

### 3.21.1-ai.77 - CJP joystick recovery and RGB timing

- Individual RGB writes use the superadmin command delay. Successful joystick reads use the read delay. Both default to 5 ms in Blocks and Python. Standard upgrades migrate untouched 60 ms defaults and preserve saved timings.
- Onboard joystick 05 retries once after a 100 ms reply timeout. The next poll can run immediately after two misses. Standalone gadgets retain their existing timeout and backoff.
- The user confirmed responsive joystick-to-LED operation on a physical CJP with both delays at 5 ms. Automated tests cover missed replies and recovery.

### 3.21.1-ai.76 — Opposite displays and Sound Player test bench

- Send simulated distance to both physical displays, with paced LED Matrix scrolling and unchanged simulated temperature display.
- Add 99 selected audio recordings to the bench dropdown and non-blocking playback. Volume 0 is silent; positive values map to 40–100%.
- Preserve existing APIs and firmware. Mocked software regression tests passed; physical hardware and VPS deployment validation remain pending.

### 3.21.1-ai.75 — Trim Bar photo refinement

- Removed background, cable tips and simulator border. LEDs illuminate red, orange and green. Enabled buzzer sound after user interaction.


### 3.21.1-ai.73 — Trim Bar simulation

- Added simulated Trim Bar knob, ten LEDs and buzzer indication, plus a dashboard test example. Trim Bar commands use HIGH polarity.


### 3.21.1-ai.72 â€” Trim Bar missing device handling

- Trim Bar ID101 warns once per run and continues when a gadget request fails. The dashboard marks unavailable readings and skips history samples until readings resume.


### 3.21.1-ai.66 — Continuous LED matrix test

Add the off-by-default Matrix continuous test dashboard toggle to the CJP Production Test Bench in matching Blocks/Python. Light one row-major pixel per main-loop iteration until all 64 are on, clear on the following iteration and repeat. Keep sensor polling active without added waits; discard manual matrix clicks while enabled and clear on disable before restoring manual control. Retain existing tests and Stop behavior. Automated mocked validation only; physical LED matrix validation remains pending.

### 3.21.1-ai.65 — Temperature Monitor history

Add exactly one Temperature history graph card to each Temperature Monitor example, with matching Blocks/Python setup and updates. Plot the same rounded reading as the display, retain the latest 200 samples, and save a wide single-card layout. Mixed graphs only the real temperature and still needs no physical display. Preserve simulator-first opening and the existing sensor/display routes. Automated mocked execution and archive checks pass; physical hardware/browser validation is not claimed.

### 3.21.1-ai.64 — Temperature Monitor examples

Add Temperature Monitor (Simulation), (Hardware) and (Mixed) together at the start of Demo, with matching Blocks/Python programs, one-decimal rounding and a 0.2-second refresh pause. Mixed reads only real temperature and shows it on the simulated seven-segment; no physical display is needed. Include all three under Sensors and real-hardware entries under Hardware, provide direct example links, preserve the advanced HW/SIM temperature example, and validate new archives during setup/deployment. Mocked execution checks only; physical CJP and interactive browser validation are not claimed.

### 3.21.1-ai.63 — Compact split panels

Integrate compact split-panel controls into standard installation and upgrades. In split Simulation, hide the heading/status toolbar and float existing Add gadget/Add asset controls top left and a new-tab icon top right. Add matching Dashboard and Sprite new-tab icons and hide the old three-link row. Retain internal editor links for session/opener handling and preserve standalone layouts. Include assets in deployment and rollback. Automated fixture and syntax checks pass; interactive browser validation is not claimed.

### 3.21.1-ai.62 — Joy Pixel Walker movement pacing

Add exactly one 0.1-second wait after each valid Joy Pixel Walker coordinate change and before clearing/redrawing, in Blocks and Python for Hardware and Simulation. Idle loops and boundary-blocked inputs add no movement wait; independent directions each receive their own wait. Preserve example layouts, simulation state and other examples. Update the example builder, help text and movement timing checks. Automated mocked checks only; physical hardware and interactive browser validation are not claimed.

### 3.21.1-ai.61 — CJP-only simulation startup

Start plain IDE visits with a clean simulation containing only CJP, LEDs off and no leftover environment assets or sensor gadgets. Refit the simulator view to CJP. Preserve explicit example/shared/project scenes and do not reset a live program active in another tab. Keep existing dashboard widgets. Local automated startup checks pass; interactive browser and physical CJP validation are not claimed.

### 3.21.1-ai.60 — Hardware timing and empty IDE startup

Integrate superadmin hardware command/read timing controls (0-200 ms, defaults/reset 60 ms) into standard setup, upgrades and rollback. Persist platform-wide values with superadmin/CSRF checks, revision conflicts and audit entries; preserve timing values saved by the local patch and apply to Blocks/Python. Remove automatic Blink, Python Hello and first-catalog-example startup programs; explicit example/shared/project loading remains available. User reports improved responsiveness with the timing patch; no new physical CJP validation is claimed.

### 3.21.1-ai.59 — Simple server upgrade command

Add upgrade-codynick for standard AI server updates, with sudo elevation, a fresh installer download and temporary-file cleanup. Support --install for installing only the shortcut; install it automatically after successful setup. Document one-time installation and future use. Existing setup preserves its backup and configuration behavior. Live server deployment is not claimed.

### 3.21.1-ai.58 — Polished Joy Pixel Walker

Update paired Joy Pixel Walker examples from the polished Simulation project: independent Down/Right/Up/Left checks, Down decreases y, Up increases y, clear only after valid movement, and remove the extra movement delay. Match Python to Blocks in both targets; preserve polished Simulation layout and view. Update the builder and boundary expectations. Mocked Python checks and archive integrity verification pass; physical CJP and interactive browser validation remain pending.

### 3.21.1-ai.57 — Admin-only Advanced menu

Show the Advanced menu only for signed-in admins, including superadmin. Hide it initially and for guests and ordinary users, and close it when admin visibility is removed. Menu visibility only; direct feature access is unchanged. JavaScript syntax and focused role-visibility checks pass. Existing account tests are blocked by their missing document.addEventListener mock; live deployment and browser validation are not claimed.

### 3.21.1-ai.56 — Superadmin sign-in documentation

Add superadmin sign-in links for the standard IDE and Kherad, local credential guidance, management paths and a password recovery reference. Documentation only; authentication behavior is unchanged.

### 3.21.1-ai.55 — Installation and runtime documentation

Document separate standard AI and Kherad installation/update commands, clarify that main is a separate older branch, and explain the superadmin setting for a 15-second no-subscription runtime and existing per-user overrides. Documentation only; runtime defaults are unchanged.

### 3.21.1-ai.54 — Integrated CJP test bench

Integrate the CJP Production Test Bench into Examples > Test Benches with matching Blocks/Python programs and a saved compact dashboard. Include live sensor readings/graphs, RGB and joystick tests, 7seg, LED matrix, multilingual Sound Player and buzzer controls. Carry forward required hardware preflight, recoverable missing-gadget defaults, timeout backoff and disconnect enforcement. Preserve the latest CodyNick theme and menus. Standard setup/upgrade checks and deploys the example; see TEST_BENCH.md. Automated validation uses mocked hardware; physical CJP validation and live server deployment are not claimed.

### 3.21.1-ai.53 — Approved CodyNick menus

Implement the approved CodyNick menu design: purple toolbar, section headers, coherent SVG line icons, highlighted menu rows, an account identity header and initials, and a separate sign-out treatment. Add arrow/Home/End navigation to File and Advanced menus in CodyNick. Preserve Default presentation, existing actions and permission-based visibility. Include the icon sprite in setup/upgrade deployment. Local automated checks only; no physical device validation.

### 3.21.1-ai.52 — CodyNick control redesign

Redesign CodyNick theme controls with capsule buttons, distinct execution and connection states, grouped dropdowns with icon tiles, segmented tabs, rounded forms and dialogs, and responsive and reduced-motion treatments. Keep all overrides scoped to CodyNick so Default remains unchanged. Preserve block, syntax, gadget and dashboard data colors. Local software verification only; no physical device validation.

### 3.21.1-ai.51 — Platform themes

Superadmin can switch the platform between Default and CodyNick themes in Accounts. Persist and audit the shared setting, enforce superadmin and CSRF checks, and refresh open pages within 30 seconds. Preserve existing Default styling and functional block, syntax, sensor and gadget colors. Local automated validation only; no server deployment or physical device validation.


### 3.21.1-ai.50 — LDAP SNI fix

Send the configured LDAP hostname as TLS SNI for real LDAP binds, matching the successful TLS connectivity check. Preserve CA and hostname validation, 15-second connection timeouts, kflag enforcement and authentication defaults. Add SNI regression coverage. Promote the locally tested SNI patch to the repository and scoped server updater with user authorization. User diagnostics confirmed successful binds and kflag checks, but intermittent TLS timeouts remain specific to the original VPS/network path; a new VPS passed connectivity tests. This update does not fix that network condition.

### 3.21.1-ai.49 — LDAP TLS handshake timeout

Allow 15 seconds for LDAP TCP/TLS connection and LDAP responses instead of the previous four/six-second limits; allow ten seconds for LDAP searches. Preserve certificate and hostname validation, status enforcement, and authentication defaults. Add timeout regression coverage. Local automated validation; live Kherad login remains pending.

### 3.21.1-ai.48 — Authentication defaults and LDAP status

Add configurable LDAP status enforcement (kflag=0) and the User access denied message after correct password verification. Add superadmin Reset to Defaults for all authentication fields: preview first, Save to apply, and clear the saved LDAP lookup credential. Preserve users, local passwords, local/CAS sign-in, and existing sessions. Provide a scoped online/offline update with checksums, isolated tests, backup and rollback. Local automated validation; live platform deployment pending.

### 3.21.1-ai.47 — LDAP access-denied message

Display "User access denied." when LDAP account status rejects a correctly authenticated user. Keep incorrect-password errors unchanged. Verify the password before disclosing status in lookup mode. Include the configurable kflag check from ai.46; local/CAS sign-in and existing sessions remain unaffected. Local verification only; live deployment pending.

### 3.21.1-ai.46 — Configurable LDAP account status

Add a superadmin-configurable LDAP status check with attribute kflag and allowed value 0. Enforce a single matching value in lookup and direct-bind login before provisioning or issuing a session; deny missing or unreadable status. Default off to preserve existing settings. Local/CAS login and existing sessions remain unchanged. Local automated verification only; live platform deployment remains pending.

### 3.21.1-ai.45 — Simplified compact test bench dashboard

Remove Bench notes, every result card and the operator checklist controls/instructions from the CJP test bench. Reduce ordinary card widths from four to three grid columns (top RGB/joystick cards from six to three) and value text from 32 to 24 pixels; retain graph width, height, text size and history. Keep live sensor readings, graphs, test buttons, one joystick card, startup missing-gadget warning and CJP disconnect enforcement. Update matching Python/Blocks and saved layout. Existing commands and firmware remain unchanged. Local patch supports ai.38 through ai.44; physical CJP validation remains pending.

### 3.21.1-ai.44 — CJP connection enforcement and updated bench tests

Require CJP connectivity for hardware programs and stop with an error on disconnect; restore normal USB/Run button states. Add one startup popup listing confirmed unavailable gadgets using existing read commands, while retaining zero defaults for individual gadget failures. Rename 7seg Display controls, test decimal positions with 888.8, 88.88 and 8.888, and add Show 7SEG. Replace raw Sound Player track selectors with a language selector and Play Hello for English, Arabic, German, French, Persian or All languages. Retain RGB test/off and one joystick card. Existing command set and CodyPi 1.19.11 firmware stay unchanged. Local patch supports ai.38 through ai.43; physical CJP and live server validation remain pending.

### 3.21.1-ai.43 — RGB completion off and one joystick card

Turn all CJP RGB LEDs off after the red/green/blue test using the existing clear command. Show one live CJP joystick status card beside the RGB test button as the second dashboard card; remove joystick click/count cards and its separate checklist result. Joystick text shows directions, combinations, center click and neutral through the existing states reporter. Update matching Python/Blocks and saved layout; retain existing commands, firmware and RGB pacing fix. Local patch supports ai.38 through ai.42. Software uses mocked hardware; physical CJP validation remains pending.

### 3.21.1-ai.42 — Remove per-LED RGB pacing delay

Preserve the existing RGB command set and CodyPi 1.19.11 firmware. Remove the browser-added 60 ms delay after individual RGB writes so the Test RGB LEDs button sends each color as a rapid sequence of existing commands. Retain the two-second red, green and blue holds, the single top button and other test bench behavior. No new protocol commands or firmware update. The per-LED protocol still cannot perform an atomic whole-array change. Local patch supports ai.38 through ai.41; physical CJP validation remains pending.

### 3.21.1-ai.41 — One-button RGB LED test

Place Test RGB LEDs alone at the top of the test bench dashboard. One press fills all sixteen LEDs with full red, holds two seconds, then full green for two seconds and full blue for two seconds. Leave blue at completion. Remove RGB sliders, per-LED/fill/clear controls, color guide and RGB checklist card; keep the other eleven checks. Update matching Python/Blocks, saved layout and cumulative local patch for ai.38 through ai.40. Physical CJP validation remains pending.

### 3.21.1-ai.40 — CJP onboard tests and simpler test bench

Remove device-availability status cards from the CJP test bench dashboard. Add individual/all-LED RGB controls with eight color codes, live CJP joystick directions/center click and click count, and a C4 buzzer test with adjustable duration. Extend matching Python/Blocks and the operator checklist to twelve checks. Keep missing-gadget defaults and warnings. Supply a cumulative local patch for ai.38/ai.39 with checksums, backup and rollback. Physical CJP validation and live server installation remain pending.

### 3.21.1-ai.39 — CJP production test bench and missing-gadget defaults

Add Examples > Test Benches > CJP Production Test Bench with matching Python/Blocks, saved dashboard, soil moisture and all requested devices, plus a nine-device operator checklist. Shared browser hardware routing returns zero (False for Boolean sensors) for unavailable sensors, continues on missing outputs/disconnects, warns once per gadget per run and retries sensor timeouts with backoff. Preserve Stop and programming errors. Report legacy presence as unverified. Targeted local ai.38 patch includes checksums, backup and rollback; account services and CodyPi 1.19.11 remain unchanged. Automated software validation uses mocked hardware; physical CJP validation and live server installation remain pending. See [test bench setup](TEST_BENCH_PATCH.md).

### 3.21.1-ai.38 — LDAP username provisioning

Add per-installation LDAP search/direct-bind modes and email/username matching. Direct bind supports a configurable escaped user DN template without a lookup account. Verified unmatched usernames automatically create ordinary platform users without invented email or local passwords; existing usernames retain ownership and privileges. Block LDAP admin/superadmin access and retain prior TLS, CSRF and library-permission fixes.

### 3.21.1-ai.37 — LDAP dependency permissions

Install LDAP dependencies with readable library permissions rather than the restrictive credential-file umask. Repair LDAP package permissions left by earlier patches so the unprivileged account service can import ldap3/pyasn1. Preserve private database/backup permissions and all existing authentication settings.

### 3.21.1-ai.36 — Sign-in form origin fix

Fix browser sign-in form rejection caused by the no-referrer policy suppressing Origin. Preserve same-origin form submission headers for direct, LDAP, password-change and superadmin recovery forms in both backend responses and Apache integration. Retain strict Origin/CSRF checks and CAS ticket privacy. Keep all ai.35 LDAP features and package the corrected local upgrade.

### 3.21.1-ai.35 — Optional OpenLDAP sign-in

Add optional OpenLDAP sign-in through a branded username/email and password page, with portal.codynick.com defaults. Superadmin controls directory settings, the protected lookup credential and connection tests. Link directory identities by stable ID and unique email while preserving projects, subscriptions and roles; keep superadmin recovery independent. Bundle pure-Python dependencies in the local upgrade ZIP. No LDAP user passwords are stored. Live end-user login and physical device validation remain pending.

### 3.21.1-ai.34 — Branded sign-in and CAS label

Brand login, recovery and password pages with the existing CodyNick logotype and a responsive styled card. Add a configurable CAS sign-in display label defaulting to CodyNick ID, rendering Sign in with CodyNick ID. Retain previous authentication settings, account ownership and permissions; package upgrades from ai.32/ai.33. Live server/device validation remains pending.

### 3.21.1-ai.33 — Local accounts and configurable CAS

Add direct username/email and password sign-in alongside CAS; persistent per-installation CAS settings; independent superadmin recovery login (ID 1); email-linked project ownership; audited local account creation/password resets; superadmin-only numeric limits and role changes; admin subscription, unlimited-runtime and cooldown-bypass controls. Include a targeted ai.32 upgrade ZIP workflow with backup, rollback and automated tests. LDAP is deferred; no mail service is required. Live server and physical device validation remain pending.

### 3.21.1-ai.32 — Soil Moisture ID104 and missing sensor zero

Use only Soil Moisture I2C ID104 (0x68), with CodyPi 1.19.11. Missing, timed-out or invalid soil gadget readings return zero without stopping the program. Keep existing Blocks/Python APIs and soil simulation. Retain all earlier cumulative features. Physical CJP/gadget validation remains pending.


### 3.21.1-ai.31 — Toolbox action appearance

Polish toolbox actions with larger rounded buttons, comfortable padding, clear hover/pressed/focus states, and a pink primary Make a Block action. Generate Python and similar actions use a coordinated pale teal appearance. Retain all My Blocks functionality, prior gadgets and Demo projects. Firmware remains CodyPi 1.19.10.

### 3.21.1-ai.30 — My Blocks

Add General > My Blocks > Make a Block for reusable command stacks with Number, Text and Boolean inputs. Custom blocks support nested calls, local parameters, rename/edit/reorder, duplication, native undo/redo, project save/load and published viewer rendering. Generate async browser Python and transfer it explicitly to the Python editor. Hardware/Simulation targets remain on the blocks inside the definition. Stop interrupts calls and loops; recursion is limited to 32 frames. Retain all prior gadgets, audio and Demo projects. Firmware remains CodyPi 1.19.10.

### 3.21.1-ai.29 — DFPlayer recorded-audio simulation and examples

- Add DFPlayer sound-player blocks and Python APIs with Hardware/Simulation targets, recorded-audio playback and signed/two-decimal number sequencing matching the supplied gadget firmware. Include 838 selected recordings with explicitly named emotion files, a speaker gadget, playback status/progress/volume and four paired Demo projects. Exclude Hafez and folder 16 voice recordings. CodyPi 1.19.10 adds a short I2C bridge; browser-managed waits remain interruptible. Retain every prior cumulative feature. Physical gadget validation remains pending.


### 3.21.1-ai.28 — Air Temp/Hum with mist and heater

- Add Air Temp/Hum numeric temperature and relative-humidity reporters with Hardware/Simulation routing and Python hardware.air/simulation.air APIs. Include the supplied probe cutout, draggable water mist spray and heater, gradual coupled environmental behavior, ambient/manual settings and saved state. CodyPi 1.19.9 reads and validates the shared four-byte I2C 98 payload with caching and timeout handling. Retain all five paired Demo projects and every prior cumulative feature. Physical sensor validation remains pending.


### 3.21.1-ai.27 — Five welcome projects in Demo

- Add Joy Pixel Walker, Mood Light Composer, Speed Switch, Countdown Signal and Pattern Memory to Examples > Demo. Each has matching editable Blocks/Python programs and separate Simulation/Hardware entries. Retain all earlier demos and cumulative Light Sensor, RGB LED, display and editor features. Pattern Memory uses a numeric base-4 sequence, grows to six steps, detects wrong answers and enforces a ten-second answer timeout. No new runtime blocks or firmware are required.


### 3.21.1-ai.26 — Restore Light Sensor photo

- Restore the supplied Light Sensor photo and the marked sensing point on the gadget image. Hand lights automatically aim at that point. Keep the simplified controls below the image: intensity label, numeric box and measured-intensity progress bar only.

### 3.21.1-ai.25 — Compact Light sensor window

- Simplify the Light sensor window to its intensity label, numeric box and measured-intensity progress bar. Remove the photo, slider, sensing/ambient controls and help text. Preserve automatic hand-light sensing, saved worlds and manual numeric entry when sensing is inactive.

### 3.21.1-ai.24 — Light sensor photo and hand-light world

- Use the supplied Light Sensor photo and add a body-draggable hand-light asset. Proximity raises the simulated percentage, distance lowers it, with automatic aim, on/off, ambient light and manual-control fallback. Keep the model active without the simulator panel and save flashlight state with projects. Retain all earlier cumulative features. Firmware remains 1.19.8.


### 3.21.1-ai.23 — Light intensity sensor

- Add a Light sensor percentage block with Hardware/Simulation routing, a 0–100% simulation gadget and Python light.read(). Hardware uses the supplied Light Sensor library at logical device 1 / I2C address 103 and requires CodyPi 1.19.8. Sensor errors are reported rather than converted to percentages. Retain every earlier cumulative editor/RGB/display/icon change. Physical validation remains pending.


### 3.21.1-ai.22 — Branded block headers

- Package installs in both setup stages wait up to 600 seconds for the dpkg frontend lock, reducing rollbacks caused by unattended Ubuntu upgrades. The full installer preflights, deploys, backs up and restores the block icon asset.

- Place the supplied transparent CodyNick icon at the left of statement and event block headers, including toolbox and shared read-only views. Keep inline values, reporters, number/text inputs and shadows plain. Retain all .21 and earlier cumulative changes.


### 3.21.1-ai.21 — RGB percentage labels

- Format the RGB percentage block as RGB LED [n] color Red [R]%, Green [G]%, Blue [B]% target [t]. Retain the numeric/variable sockets, Hardware/Simulation selector, and every earlier cumulative change.


### 3.21.1-ai.20 — RGB LED numeric colors

- Add RGB LED blocks for indexed color codes, x/y color codes and RGB percentages. All numeric sockets accept direct numbers, variables or calculations, and all three blocks include Hardware/Simulation selection. Preserve 7Segment Display naming, typed variable assignments and pointer-following chain duplication from .19, plus all earlier cumulative changes. Color codes: 0 red, 1 cyan, 2 blue, 3 yellow, 4 magenta, 5 green, 6 orange, 7 white. Firmware remains 1.19.7.
- Local software validation only; physical hardware and production deployment were not tested.


### 3.21.1-ai.19 — Variable entry and chain duplication

- Rename Seven Segment to 7Segment Display. Add directly editable number/text values to variable assignments, replaceable with variables or expressions. Duplicate copies the selected block and its following statement chain with nested contents, floats under the pointer until placement, and cancels with Escape while preserving enclosing/preceding blocks. Retain all earlier hardware inputs and seven-segment text support.
- Local automated validation only; physical hardware and production deployment were not tested.


### 3.21.1-ai.18 — Seven-segment text

- Restore seven-segment character strings through an editable text shadow and string variables, add a distinct CN@@7TXT@@ command and CodyPi 1.19.7 firmware using write_to_sevensegment_Text_V2, retain numeric-block formatting and all cumulative hardware-input changes, and render character glyphs in simulation. Physical hardware validation remains pending.


### 3.21.1-ai.17 — Hardware numeric sockets

- Add number-or-variable sockets for RGB LED indices/coordinates, LED Matrix pixel coordinates, Sound durations, and seven-segment display numbers. Give the seven-segment show reading block a directly editable number shadow. Rename RGB Matrix to RGB LED. Retain the previous RGB LED variable patch and migrate old project fields on load.
- Local automated checks only; physical hardware and production deployment were not tested.


### 3.21.1-ai.16 — RGB LED numeric socket

- RGB matrix LED number accepts a typed number, numeric variable or calculation; existing JSON project LED fields migrate without changing their values. Color selection and 0–15 validation are retained.
- Local automated validation only; physical hardware and production deployment were not tested.


### 3.21.1-ai.15 — Compact view controls and Alice sample

- Move linked view controls beside the editor link, use green Run and red Stop, and replace the Alice OCR sample with the page without the illustration.

### 3.21.1-ai.14 — Linked views and OCR preview

- Add linked Connect and Run controls to all full-page views and display the Alice sample before OCR.

### 3.21.1-ai.13 — Dashboard image picker

- Add a programmable image picker to Dashboard and use it with an illustrated Alice book page in Read English Text.

### 3.21.1-ai.12 — Built-in example publishing

- Add versioned publishing for complete built-in examples in the Advanced menu. Admins can download the active package and restore a prior revision or the bundled example.

### 3.21.1-ai.11 — AI example catalogue

- Clarify the AI example cards, remove a duplicate Text to Speech option, and document how to run all eight examples.

### 3.21.1-ai.10 — Voice Q&A

- Link to the standard branch and its installation command.

- Add a local voice turn that captures one English question, stops the microphone, generates an answer with the local model, and reads it aloud with a local system voice.
- Add Voice Q&A Blocks and Python APIs and the paired five-widget Talk and Hear an AI Answer example.

### 3.21.1-ai.9 — small local CPU language model

- Publish the cumulative trial on the AI branch with a one-command server update and Git LFS model delivery.

- Add on-demand SmolLM2 360M Instruct (q8) text generation using the shared CPU/WASM runtime, with streamed answers, bounded prompts/output, Stop/unload and metrics.
- Add six Blocks, Python start/poll/stop and a waiting generate() helper, plus a paired five-widget Small Local Text Assistant example.
- Compare 135M and 360M CPU exports; retain explicit experimental-model and memory/download limitations. No model reply is executed or sent to cloud inference.
- Use revision-pinned local model assets, release inactive engines and use streaming installer hashes for large files. Preserve all previous tools and cumulative upgrade/rollback support through ai.8.

### 3.21.1-ai.8 — local system text to speech

- Add Text to Speech with local-only voice selection, speed, Speak/Stop, direct-gesture recovery and status; no remote fallback or bundled voice download.
- Add five Blocks, Python calls and a paired five-widget Local Text to Speech example with editable text/speed and unavailable-voice handling.
- Interlock microphone capture with spoken output and cancel owned playback on Stop/tool change. Bound text and native playback timers.
- Include all earlier AI tools, assets and examples, with cumulative install and exact rollback from base 3.21.0 and trials ai.1 through ai.7.

### 3.21.1-ai.7 — English speech to text

- Add Voice Commands / Speech to Text modes using the same local Vosk model; separate live preview from accumulated completed text, with Copy/Clear/Download.
- Add four Blocks/Python operations and a paired five-widget English Speech to Text example.
- Flush the worklet tail and finalize the recognizer on normal Stop; keep immediate cancellation for Stop All AI. Reset active phrase on Clear and bound transcript storage.
- Include every earlier AI tool/model/example and verified cumulative upgrades/rollback from base 3.21.0 and trials ai.1 through ai.6.

### 3.21.1-ai.6 — local English voice commands

- Add on-demand Vosk CPU/WASM command recognition, microphone selection, Start/Stop, live partial feedback and final exact-match command queues. No audio upload/recording or user installation.
- Add a compact Voice Commands tool, six Blocks and asynchronous Python calls; include a paired five-widget Voice Controlled Light example.
- Bound audio backlog; clean up late microphone grants, capture nodes and engine workers on Stop/tool switch. Persistent model cache is best effort.
- Include every previous AI tool/model/example and cumulative upgrade/rollback from base 3.21.0 and trials ai.1 through ai.5. No backend, firmware or server-header changes.

### 3.21.1-ai.5 — lightweight OCR image enhancement

- Add optional grayscale/contrast preparation, a white crop margin and bounded enlargement of short selected text areas; keep the same English fast model and one recognition pass.
- Make layout selection visible beside OCR actions. Select a tight crop and Single line for short labels; processing a whole scene still includes background clutter.
- Add an Enhance option to Blocks and `ai.read_text(..., enhance=True)`; existing calls enable it by default. Word boxes map back through crop, scale and margin to the original image.
- Retain all previous tools, assets and examples; support cumulative install and exact rollback from 3.21.0 and trials ai.1 through ai.4.

### 3.21.1-ai.4 — lightweight English OCR

- Add lazy, reusable Tesseract.js 7 English-fast OCR, normalized crop support, optional word boxes, timing and copy/download.
- Replace the long AI panel with a Tool dropdown and Image/Process/Results tabs; share high-resolution source images while retaining bounded fast detection.
- Add OCR Blocks/Python and a complete five-widget sample. Include every previous tool/model/example in the cumulative installer.
- Bound named-image memory, release inactive engines, preserve local-only processing, and support exact upgrade/rollback from base or any earlier AI trial.
- Benchmark scope and real-browser/mobile acceptance limits are documented in AI_IMAGE_DETECTION.md.


### 3.21.1-ai.3 — bounded CPU inference and timing

- Fix unintended inference upscaling using explicit image dimensions. Add Fast/Balanced/Detailed modes with 512/640/960-pixel long-edge caps; default Fast.
- Display loading, preprocessing, inference, finish, total time and actual input shape; include mode/inference time in workbench summaries.
- Transfer inference pixels without an extra structured-clone copy; release temporary tensors. Retain one-thread WASM compatibility and leave Apache headers unchanged.
- Cumulative patch supports original 3.21.0 and both previous AI trials, with exact rollback. Lower resolution can change predictions; benchmark scope is documented.


### 3.21.1-ai.2 — cumulative named-image workbench

- Reorganize the AI panel into camera, named images, detection and results sections.
- Add a paired dashboard example with camera selection, editable capture title, named capture/upload, source selection, annotated image and results table.
- Add reusable text/dropdown/image/table dashboard support, ephemeral image transport and sanitized project snapshots.
- Include all previous AI model/runtime files; install directly on 3.21.0 or upgrade the previous AI trial, with verified backups/rollback. OCR remains deferred.


### 3.21.1-ai.1 — browser CPU image detection trial

- Add AI space, CPU detector, Blocks/Python operations and one paired example.
- Bundle model/runtime; include verified ZIP patch, backup and rollback.
- Retain accounts, Community, limits and firmware. See AI_IMAGE_DETECTION.md for validation scope.


Keep this history current in every revision, with the newest revision first.
Entries below describe the documented changes; earlier test limitations apply to
their original releases. Desktop and mobile firmware uploads have since been
confirmed by the user, as recorded in 3.11.5.

### 3.21.0 — Community publishing and configurable default limits

- Promote the approved p5 trial into the standard Git installation: Community search/filter/pagination, two-field Publish with server-verified SSO names, automatic publication updates, File > My published projects and link copying, read-only code pages opening stopped projects in the standard editor, and report/admin removal.
- Add persistent Admin default runtime/cooldown settings while preserving custom limits, subscription exemptions and active-run leases. Use button navigation and small local SVG graphics.
- Keep account/sign-in as the rightmost header control on desktop and mobile, retaining account menu, subscription and admin behavior.
- Deploy and back up Community assets and the sharing backend through the normal setup/install/CAS updater; retain data and configuration on update/rollback. Validate locally and through release checks; production Linux and physical device acceptance remain manual.

### 3.20.5-patch.5 — File menu and Community navigation

- Move My published projects from the toolbar into File, after Load Project; retain its existing publication management and link-copying behavior.
- Rename the toolbar and navigation caption to Community and use Community Projects as the browsing-page heading. Retain existing URLs and published links.
- Supply a cumulative server-only patch for 3.20.4 and p1–p4, including compatibility checks, backup and rollback. Original local source and Git remain unchanged.

### 3.20.5-patch.4 — simple SSO publishing and editable default limits

- Reduce Publish to Title and Description, automatically identify an update or new publication, include both programs in the public gallery, and take designer credit from authenticated SSO identity on the server.
- Add small SVG graphics and button-style navigation with no underlined links on publication pages, dialogs, menus and Admin.
- Add Admin default runtime and cooldown controls backed by SQLite, with validation, optimistic concurrency and audit records. Preserve per-user overrides and Unlimited/admin exemptions; active runs retain their original limits.
- Provide a cumulative server-only patch for 3.20.4 and p1/p2/p3, retaining publication records, protected-file checks, backup and rollback. Original local source and Git remain unchanged.

### 3.20.5-patch.3 — publish directly to the existing editor (server-only trial patch)

- Show Designed by on gallery cards and the publication information page. Replace the separate simulation player with read-only visual Blocks/Python source and an Open in editor button; open the complete project in the standard editor stopped.
- Rename Share to Publish. Retain a private publication reference in account/project saves and restore owner associations when opening an owned publication. Reuse existing designer, description, source selection, visibility and link when publishing changes; settings remain editable without re-entry.
- Add My published projects to the toolbar and Copy link controls. Keep public/unlisted visibility, gallery search, reporting and administrator removal.
- Supply a cumulative local patch for 3.20.4 and the previous two sharing trial patches, including protected-file checks, database backup, removal of the obsolete player, failure recovery and rollback. Original local source and Git remain unchanged.

### 3.20.5-patch.2 — searchable public student gallery (server-only trial patch)

- Add an opt-in public gallery with keyword search across titles, descriptions and chosen display names; include language filters, sorting and 20-project pagination. Unlisted snapshots are excluded from gallery responses.
- Keep new and existing publications unlisted by default. Require explicit public confirmation; let owners remove gallery listings while retaining share links, or unpublish entirely. Public updates remain explicit snapshots.
- Add gallery navigation from the landing page, editor, shared viewer and management page. Retain report/admin removal and isolated Blocks/Python playback.
- Supply a replacement cumulative patch for deployed 3.20.4 with compatibility checks, backup and rollback. No original local source or Git changes; production server validation remains manual.

### 3.20.5-patch.1 — unlisted student sharing (server-only trial patch)

- Publish selected Blocks/Python programs and saved scene/dashboard/sprite state as an explicit unlisted snapshot, with review, revision updates, copying, downloads and unpublishing.
- Add an isolated simulation player with physical USB and account access disabled, report submission and administrator removal. Public gallery remains deferred.
- Keep private projects separate; exclude account metadata, console history, runtime leases and credential metadata from snapshots. Students must review code and saved values for embedded personal information or secrets.
- Add server snapshot ownership/CSRF checks, bounded storage, additive database tables, baseline-checked deployment, backups and rollback. Local source repository and Git are unchanged by this trial package.

### 3.20.4 — Demo project category

- Add Demo as an inclusive category alongside Hardware and the existing topic categories. Keep the initial example unchanged.
- Add paired Blocks/Python temperature crossover: real temperature to simulated seven-segment, simulated temperature to real seven-segment, four square LEDs (12–15) on each CJP colored by its own sensor at 18/25/30 C, and independent dashboard gauges/history logs.
- Add simulated-soil-to-hardware demo using the existing pot/probe/can scene: both displays show moisture, CJP emits a short low C3 beep below 25%, and dashboard shows/logs moisture. No real soil sensor is read.
- Reuse and rename the existing paired real-joystick sprite example as Move Sprite with HW Joystick; do not duplicate it. The library now has 32 projects.
- Validate behavior with mocked hardware/services; physical devices and production Linux deployment remain manual. No account policy, firmware or database change.

### 3.20.3 — independent cooldown and body dragging

- Default guest/free runs to 60 seconds with a separate 10-second cooldown after completion or early Stop. Preserve existing saved per-user runtime values. Add per-user Cooldown immediately after Maximum runtime in Admin; Unlimited/admin access ignores both settings.
- Store cooldown preferences and per-run snapshots in separate additive tables, preserving the existing access/run schemas for rollback. Optional DEFAULT_RUN_SECONDS and DEFAULT_COOLDOWN_SECONDS server configuration persists across upgrades.
- Remove target headers/footers and pot/cup headers. Drag their bodies with mouse, touch or keyboard; keep pot moisture/cup temperatures and settings/remove overlays. Controls and probes remain independent; existing sensing coordinates are retained.
- Preserve the 3.20.2 source revision for rollback. The installer still prints separate backend and website rollback commands; restore backend first, website second, retaining private projects/database.
- Automated checks use mocked services and sensors. Production Linux and physical-device validation remain manual.

### 3.20.2 — hardware examples and shared project information

- Remove numeric prefixes from example titles in the library, editor choices, saved names, Python title comments and reproducible zone builder. Refresh the fifteen affected archive checksums.
- Add an inclusive Hardware category containing all fourteen real-hardware projects, including mixed projects; retain their other categories.
- Show the project description info button in both Blocks and Python, including Blocks-only mode. Both views use the saved project description and the same popover.
- Check archive integrity and all thirty examples in both editors using mocked services; physical hardware and Linux production deployment remain manual.

### 3.20.1 — subscription dates and example library

- Add UTC subscription start/end fields and a date-independent Unlimited override; preserve CAS email in admin list and account details.
- Add searchable example categories and editable personal copies; load the first catalog example or the requested landing-page example automatically.
- Apply per-run limits and the existing cooldown to every free/guest run, including examples; guests have 20 seconds per run and local project download.
- Adopt the supplied interactive landing page with direct featured-example links. Published example archives remain unchanged.
- Automated checks use mocked services/hardware. Physical device and Linux production deployment validation remain manual.

### 3.20.0 — cumulative sensor worlds, account access and first-admin setup

- Publish the accepted local releases: water cups and extendable temperature probe; ultrasonic targets; soil pots, automatic watering can and moisture bar; three paired Sensor Test examples; Save As; read-only example code; per-user free runtime/cooldown; username menu; and the simple Unlimited checkbox admin panel. Admin accounts are unlimited automatically. Stopping preserves Hardware, Simulation and Dashboard outputs.
- Ask for the first admin CodyNick ID during installation/update only when no admin is configured. Collect it before website deployment; support CODYNICK_ADMIN_ID for unattended installs. A fresh-install ID is reserved for matching CAS sign-in without creating a password, account or session. Existing admins and private projects are retained.
- Deploy and roll back the admin page with the rest of the website. Keep frontend/backend cache references aligned. Validation and limits are recorded in VALIDATION.md; no physical-device or production VPS validation is claimed.

### 3.19.7 — simple unlimited subscription checkbox (local patch)

- Replace subscription names, dates, Unlimited action and Cancel subscription action with a single Unlimited subscription checkbox and Save. Ticking/unticking is applied only by Save.
- Disable run/cooldown seconds when Unlimited is checked. Admin accounts show a checked, disabled checkbox automatically; switching back to User restores the explicit user selection.
- Retain account access checks, code/example protections and data-preserving rollback. No pushed deployment or physical-device validation.

### 3.19.6 — unlimited administrator and manual unlimited access (local patch)

- Automatically grant unlimited runtime and no cooldown to admin accounts, regardless of subscription dates.
- Add an Unlimited button to the admin panel to save permanent unlimited subscription access for any account, without granting the Admin role. Show Unlimited in subscription status and the account list.
- Retain Save As, in-button countdowns, read-only examples, environment interaction, output-preserving stop, compatibility checks and rollback. Accept 3.19.3, 3.19.4 and 3.19.5. No pushed deployment or physical-device validation.

### 3.19.5 — Save As dialog, button countdowns and account menu (local patch)

- Open a named Save As dialog, save a complete independent copy, and load that saved copy as the active editable project. Keep the original example unchanged.
- Show free-account runtime and cooldown inside the Run button: Run, Stop (n sec), disabled Wait (n sec), Run. Remove the separate status/countdown text.
- Replace separate account controls with the username button and a Subscription/Sign out menu. Show subscription status and end date; include Admin Panel only for admins.
- Retain the access policy, default 20-second duration, per-user admin settings, output-preserving stop, compatibility checks and data-preserving rollback. Accept 3.19.3 or 3.19.4. No pushed deployment or physical-device validation.

### 3.19.4 — Save As and manual account access (local patch)

- Add Save As for an independent cloud copy of both programs and complete environment. Keep example Blocks/Python read-only for all accounts until Save As; allow environment interaction.
- Guests can run original examples without a time limit but cannot create, edit, import or save code/projects. Free users can edit/save personal projects with a default 20-second run and matching cooldown; admins set the duration per user. Subscribed users have no policy run/cooldown limit. Example runs remain unlimited for everyone.
- Add server-backed account roles, subscription dates, run admission/cooldown persistence, original-example code verification, and an admin page with audited manual changes. Never remove the last admin. Stop execution without clearing Hardware, Simulation or Dashboard outputs.
- Use short colored access labels and preserve horizontal category tabs. Deliver only a local checked patch, backup and rollback; no pushed upgrade or physical-device validation.

### 3.19.3 — soil moisture and automatic watering (local patch)

- Add soil pots and a reusable bare watering can; overlap tilts the can 45 degrees and waters automatically. Double-click the can to remove it or a pot to reset moisture to zero.
- Show moisture with a bottom progress bar. Remove soil timing/speed controls; double drying and drainage rates for sandy, loamy and clay soil while retaining soaking differences and the extendable two-prong probe.
- Include all three simulation-only Sensor Test examples: Temperature, Ultrasonic and Soil Moisture, with paired Blocks/Python programs.
- Targeted cumulative patch accepts supported 3.19.1 and 3.19.2 files, preserves deployed editor HTML, and includes backup and rollback. No backend, firmware or database changes. See patch VALIDATION.txt for test limits.

### 3.19.3-preview.3 — interactive soil and watering can (local preview only)

- Simplify the can to an unframed, button-free reusable draggable image; overlapping a pot tilts it 45 degrees and waters automatically, while moving away stops watering. Double-click removes the can.
- Remove soil timing, speed and pause controls. Show live moisture as a bar in the pot bottom strip instead of a header number; double all three soil types’ drying/drainage rates; double-click a pot to reset its soil and surface water to zero. Retain the extendable two-prong probe, soil-type settings and other existing assets.
- Include Sensor Test: Soil Moisture with matching simulation-only Blocks/Python, saved garden state, simulated display and threshold LED. Rebase saved state on load; automatic watering depends only on can/pot overlap.
- This build is isolated localhost preview work. No production deployment, installer, physical-device validation or original-project modification is claimed.

### 3.19.3-preview.2 — simplified watering and dry reset (local preview only)

- Replace the framed watering can and Pour/Refill buttons with a reusable draggable image that tilts 45 degrees and waters automatically on pot overlap. Double-click removes the can.
- Remove soil time, speed and pause controls; display live moisture in the pot header. Double-click the pot to reset moisture and surface water to zero.
- Preserve soil types, the two-prong probe and the simulation-only example. Verify the interactions in the browser; no original project or server changes.

### 3.19.3-preview.1 — interactive soil and watering can (local preview only)

- Add separate soil pots and finite 500 ml watering cans. Hold Pour/Refill, placement-dependent water landing, gradual soaking, soil-type drainage/drying, surface pooling and overflow.
- Add an extendable two-prong soil probe, world/manual sensing, a simulation clock with 1x/10x/60x/300x speeds and pause, and per-pot gear settings for soil type and starting moisture. Preserve the existing simulator and previous assets.
- Include Sensor Test: Soil Moisture with matching simulation-only Blocks/Python, saved garden state, simulated display and threshold LED. Rebase saved clocks and cancel held pours on project load; short pour leases and pointer/keyboard/visibility cleanup prevent stuck watering.
- This build is isolated localhost preview work. No production deployment, installer, physical-device validation or original-project modification is claimed.


### 3.19.2 — simulation-only sensor tests and ultrasonic targets (local patch)

- Add a movable/resizable target block, rotatable 30-degree ultrasonic detection cone, scale-independent 2–400 cm surface-distance sensing, and zero for no echo. Preserve manual ultrasonic inputs unless world sensing is enabled. UltraSeg remains manual in this patch.
- Add a Sensor tests Examples group with Sensor Test: Temperature and Sensor Test: Ultrasonic, each containing matching Blocks/Python and complete simulation-only scenes, simulated seven-segment readings, and CJP LED warnings. No dashboard, sprites or hardware actions.
- Keep water cups/temperature probe, include world state in saved projects, and perform sensor calculations in shared live state even with the simulator hidden.
- Deliver a targeted 3.19.1-to-3.19.2 patch with baseline checks, original-file backup, failure recovery and rollback. Preserve deployed editor HTML while updating required script references and adding the example-group script. No backend, firmware or database changes.
- Validation and production/physical-device test limits are listed in VALIDATION.txt in the patch.

### 3.19.1 — interactive water assets (local server upgrade)

- Add movable hot/cold water cups, per-cup gear temperature dialogs, and an extendable temperature probe without replacing the simulator stage or gadget controls.
- Save cups and probe state inside complete projects. Compute gradual water/air response in shared live state so sensor reads also work without an active simulator view. Keep manual temperature controls when no cups are present.
- Supply a checksum-verified, baseline-checked local upgrade with file backups, automatic recovery on installation failure, and explicit rollback. Installer revision r2 preserves deployed editor HTML and patches only the two required local script cache versions. Accounts, projects database, firmware and services are not modified.
- Browser and automated validation are documented in the upgrade package; physical hardware and production Linux deployment are not claimed as tested.

### 3.19.0 — numbered zone examples

- Publish fifteen complete numbered examples covering each of Hardware, Simulation, Dashboard and Sprite, every pair, every triple and all four together.
- Include matching Blocks/Python code, Design names, help, clean simulation scenes, dashboard widgets/layout and sprite setup in each `.codynick` archive. Put these examples first and retain the twelve existing choices.
- Add a shared-program example builder and thirty browser execution checks with mocked CJP responses; confirm all thirty examples restore correctly from both editors. Physical CJP/Android and Linux deployment checks remain manual.
- Promote the tested local preview, update versioned assets and release documentation, and retain the existing GitHub upgrade and local ZIP rollback paths. No firmware/backend/schema changes are included.

### 3.19.0-preview.1 — numbered zone examples (local update only)

- Add fifteen complete `.codynick` projects covering four individual zones, six pairs, four triples and all four together. Titles use number, target zones and project title; new examples use “simulated” terminology.
- Every new archive contains matching Blocks/Python programs, Design names, instructions, clean simulation/dashboard/sprite configuration and saved dashboard layout. Put the numbered examples first in both editors and retain the twelve existing choices.
- Include a reproducible shared-program builder, usage table and browser regressions for all thirty program runs. Hardware interactions are mocked in automated tests; physical CJP/sensor and Linux deployment validation remain manual.
- Supply separate project files and a cumulative checked ZIP with the existing local update/rollback scripts. GitHub remains unchanged; no firmware/backend/schema change is included.

### 3.18.0 — cumulative browser platform release

- Preserve the supplied HEX file's exact bytes in Git so firmware download checksums match; AVR program content/version is unchanged.

- Publish all local previews since 3.12.0: the browser-native sprite stage, eleven appearances, Blocks/Python stage APIs and keyboard/pointer/touch controls.
- Add Open Stage, a separate tab linked to its originating editor, with live pose/appearance/speech and forwarded inputs; preserve editor isolation and invalidate held input on Stop/reset/disconnection.
- Add momentary buttons, persistent toggles, stepped numeric sliders and red/green boolean LED outputs, including the round metallic push-button appearance and paired no-hardware examples.
- Replace .codynick JSON with complete ZIP project archives containing both programs, names, editor and dashboard/simulation/sprite state. Account Save/Load stores the same logical snapshot; momentary input is restored released.
- Convert all twelve supplied examples to complete archived projects. Load both programs and the full initial scene from either editor, preserve the chosen language and leave execution stopped. Validate before replacement and block Run while loading.
- Rename the Python tab, retain syntax colouring/compact layout and .py import/export, and version shared editor/stage assets together.
- Provide the normal GitHub one-command upgrade and a checked cumulative ZIP. Retain older revision history. No backend schema migration or firmware change is required; old project formats are not converted.
- Software browser/Node and package checks are recorded in VALIDATION.md. Physical hardware/Android and production deployment of this revision are not claimed.

### 3.17.0-preview.1 — Open Stage in a separate tab (local update only)

- Add Open Stage beside Open Simulator/Open Dashboard, opening a responsive standalone stage linked to its originating editor.
- Reuse the existing sprite renderer/assets and mirror current pose, appearance, size, backdrop, visibility and speech for both Blocks and Python programs; forward focused keyboard, pointer and touch inputs to the editor.
- Keep controls working when the embedded stage is hidden; release input on focus loss/cancellation/close and expire abandoned holds. Stop, Run and project resets invalidate stale input messages.
- Isolate editor sessions with separate channels, detach and clear stage views on account reset, and show connection/program status. The program continues to run in the original editor, which must remain open.
- Version editor/stage script and stylesheet URLs so updated shared rendering code loads consistently after an upgrade.
- Supply a cumulative checked ZIP with the previous complete-example and dashboard improvements. GitHub and the original checkout remain unchanged; physical CJP/Android and VPS deployment are unvalidated.

### 3.16.0-preview.1 — complete archived examples (local update only)

- Convert all 12 supplied examples to full .codynick ZIP projects containing both Blocks and Python source, matching Design names, dashboard configuration/layout, a clean simulation scene and sprite setup.
- Use one complete-project loading path for Examples in both editors, preserving the selected language and leaving execution stopped.
- Confirm replacement of both programs and all scene configuration; verify archive integrity and validate state before applying. Cancelled/invalid loads preserve the current project.
- Populate dashboard controls/indicators/readings and saved layouts immediately before Run; remove unrelated widgets and gadgets from prior projects. Restore momentary inputs released and use example initial toggle/slider/LED values.
- Make the shared chooser metadata point to authoritative archive files rather than loading separate Python-only source. Add Hello to Blocks and align mixed-temperature colour logic and sensor/dashboard counterparts.
- Include all earlier local features and original round push-button artwork in a cumulative checked ZIP. GitHub/original checkout are unchanged. Physical hardware/Android and VPS deployment remain unvalidated.

### 3.15.1-preview.1 — round dashboard push button (local update only)

- Replace the rectangular momentary button with original CSS artwork: a raised red circular cap and metallic rim, inspired by the supplied visual reference.
- Add a depressed appearance while held and a visible Pressed/Released label; retain an accessible button name, keyboard focus ring and reduced-motion support.
- Allocate enough card height for the round control, title and state label. Preserve momentary/tap behaviour and both examples in Blocks/Python.
- Supply a cumulative checked local ZIP; GitHub and the original checkout remain unchanged. Physical hardware/Android and VPS deployment of this revision are unvalidated.

### 3.15.0-preview.1 — dashboard inputs and boolean LED indicators (local update only)

- Add momentary buttons, persistent toggle buttons, numeric sliders and boolean LED outputs; green means True and red means False.
- Add Dashboard Inputs/LED Blocks categories and browser Python creation/read/write APIs; input reads use await in Python while output writes retain the existing ordered notification API.
- Support held-state reads plus queued/consumable button taps, pointer/touch and keyboard input, slider range/step/initial values and direct numeric entry.
- Release momentary inputs on focus loss, touch cancellation, hidden pages, Stop and project restore; owner isolation and a short heartbeat lease prevent stuck presses. LEDs reject user-input writes.
- Share inputs/outputs with embedded and separate dashboards in the same browser. Save toggle/slider/LED values in .codynick/account snapshots; exclude held buttons, input ownership and queued taps.
- Add two no-hardware examples in both languages: Dashboard buttons/slider/LEDs with tap counting, and dashboard control of a sprite.
- Deliver a cumulative checked local server ZIP, with existing website rollback. GitHub and the original checkout remain unchanged. Browser/Node software checks pass; physical CJP/Android and VPS deployment of this revision remain pending.

### 3.14.0-preview.1 — complete projects and sprite appearances (local update only)

- Rename the Python tab to Python.
- Add Ball, Bee, Bird, Dog, Athlete, Cactus, Apple, Apartment, Bike and Diamond alongside Rocket; select appearances in the stage or change them with Blocks/Python.
- Add original local SVG assets and an extendable catalogue, documented in APPEARANCES.md.
- Replace .codynick JSON with a ZIP container holding both programs, independent Design names, editor selection, Python console/cursor, simulation gadget positions/readings/outputs, dashboard widgets/history/layout, simulator camera and sprite starting/current state.
- Unify File New/Upload/Download and private account Save/Load across both editors; retain separate Import/Export Python .py items. Reopening restores state with programs stopped; connections, held inputs, pending sounds and Python runtime memory are excluded.
- Validate ZIP size, directory, streamed expansion, CRC and SHA-256 before applying; reject old project formats and malformed state. Convert supplied project examples to the new ZIP format.
- Include the previous local sprite preview and all published browser Python improvements. No GitHub push or original-checkout change. Browser software checks pass; physical CJP/Android and production deployment of this revision remain unvalidated.

### 3.13.0-preview.1 — browser-native sprite stage (local update only)

- Add a Sprites space with one rocket, 480×360 coordinates, three backdrops, motion, glides, edge bouncing, speech, size and visibility controls.
- Add Motion, Looks and Sensing blocks plus an awaited codynick.stage Python API using the existing worker bridge.
- Support focused keyboard input, pointer sensing and touch direction buttons; release input on blur, hidden views and Stop.
- Save Block starting settings with project files/account designs; Python examples configure the stage in their source. Runtime motion does not overwrite saved settings.
- Include keyboard, simulated-temperature and real-CJP-joystick examples in both languages; retain shared simulation/dashboard functionality.
- Supply a standalone server ZIP with integrity checks and website rollback. The original Git checkout and GitHub are unchanged; no older sprite compatibility is included.
- Desktop and emulated-touch software validation is performed locally. Physical Python CJP/Android acceptance remains pending.

### 3.12.0 — cumulative platform upgrade

- Combine all firmware, Python pilot, dashboard and interface updates through 3.12.0-pilot.6 in one complete manual upgrade package.
- Include confirmed CodyPi firmware updates with integrity checks, progress, read-back verification, Android bootloader synchronization and retry diagnostics.
- Include browser Python, seven prepared examples, syntax coloring, shared hardware/simulation/dashboard routing, Run/Stop, Console and meaningful errors.
- Preserve gauge animation state on live updates, display example names in Design, and remember separate Blocks/Python names.
- Include compact Python layout: status below Console, click-to-open example information, and context-sensitive File actions.
- Update README revision history and provide package integrity verification, website backup and rollback; publish the cumulative source on GitHub main.
- Python account Save/Load remains unavailable; physical Python CJP/Android validation is still pending.

### 3.12.0-pilot.6 — compact Python editor controls

- Move Python status messages below the Console and remove the empty category/status row above the editor.
- Put example descriptions in a click-to-open information bubble beside Design; support outside-click and Escape dismissal.
- Remove the separate Open/Download toolbar; route File menu actions to Open Python File, Download Python File and New Python Program in Python mode.
- Restore Blocks file actions when switching back; keep Python account Save/Load unavailable and document this in the info bubble.
- Name opened Python files in Design and use the current Design name for Python downloads.

### 3.12.0-pilot.5 — show example names in Design

- Set the Design field to the selected example title after successful loading in Blocks and Python.
- Preserve each editor's Design name when switching between their independent programs.
- Keep the existing name when an example replacement is cancelled or fails.

### 3.12.0-pilot.4 — stable live dashboard updates

- Update values in existing dashboard widgets instead of rebuilding all cards on each sensor reading or graph sample.
- Preserve the gauge needle/fill animation state so readings transition directly without restarting at zero.
- Continue rebuilding when widgets are added, removed or reconfigured; retain live info and graph updates.
- Apply to both Blocks and Python, including embedded and standalone dashboards.

### 3.12.0-pilot.3 — Python syntax coloring

- Add locally bundled coloring for Python keywords, await, strings, multiline strings, comments, numbers, built-ins and definition names.
- Preserve native typing, text selection, file operations, line numbers, error selection and horizontal/vertical scrolling; provide a forced-colors fallback.
- Include the change in the manual server ZIP with package checksums, backup and rollback support.
- No Python API, firmware or account-storage changes.

### 3.12.0-pilot.2 — manual server test package

- Provide a complete ZIP and update-local.sh for updating the existing website directly from extracted files, without fetching GitHub.
- Enable the Python tab by default through a small configuration file; allow ?python=0 to hide it for a visit.
- Verify package and firmware checksums before installation; reuse the website backup/rollback mechanism and print a simple rollback command.
- Keep CAS configuration, backend and private project storage unchanged; no firmware is flashed during installation.
- Python account saving and physical Python hardware/Android validation remain pending.

### 3.12.0-pilot.1 — local browser Python pilot

- Add opt-in Blocks/Python tabs with a basic Python editor, line numbers, Open/Download .py, Console and error-line selection.
- Run Python in a dedicated worker with top-level await, shared hardware/simulation/dashboard routing, and worker termination for Stop.
- Provide Python counterparts of all six block examples plus a no-hardware introduction; no AI or IoT API.
- Keep Blocks project formats and account saving unchanged; Python file saving is explicit and separate in this pilot.
- Disabled at ordinary URLs; enable locally with /blocks/?python=1. No deployment or GitHub push is part of this revision.
- Physical Python hardware/Android validation remains pending. See PYTHON_PILOT.md for setup, test scope and rollback.

### 3.11.5 — program error alerts and revision history

- Show a browser alert as well as status/Console output when a program fails to start or ends with an error, including missing sensors and hardware disconnection.
- Restore program controls and stop live updates before displaying a runtime error alert.
- Keep normal completion and the user's Stop action free of error alerts.
- Include documented revision history at the end of README.md; require updates for every release.
- User confirmed successful desktop firmware upload after 3.11.3 and mobile upload after 3.11.4.

### 3.11.4 — Android bootloader synchronization

- Retry STK500 synchronization within each reset window instead of one early probe.
- Match CH340 driver control-line values using the complete 16-bit complement.
- Log synchronization attempts and failing upload stage; freeze progress on error.
- Physical Android acceptance remains required; this addresses identified handshake weaknesses, not a confirmed device diagnosis.

### 3.11.3 — firmware download integrity and visible progress

- Preserve exact HEX bytes in Git and normalize new releases before hashing.
- Correct the deployed firmware checksum mismatch caused by Git line endings.
- Show persistent download, upload/read-back, restart, completion and failure progress.

### 3.11.2 — CJP firmware installation

- Check the deployed CodyPi firmware version on connection; bundle release 1.19.6.
- Request confirmation before installing older or unidentified firmware.
- Add Uno STK500v1 upload through Web Serial and CH340 WebUSB, with MCU signature checks, page read-back verification, post-reset identity confirmation and retry handling.
- Keep simulation available after declining installation; block hardware for mismatched versions without downgrading newer firmware.
- Add checksum-addressed firmware packaging and update instructions.
- Use codynick/platform-server-browser-upload for bootstrap, checkout, and documentation.
- Automated upload/connection tests pass; physical CJP desktop/Android acceptance remains required.

### 3.11.1 — clean installation repair

- Create HTTP and HTTPS site before deploying any application/CAS components.
- Correct bootstrap repository to codynick/platform-server-browser-upload.
- Install complete extracted ZIP directly without fetching other source.
- Retry/repeat installation tests and early DNS/TLS failure checks.
- Include latest centered header controls and dedicated Examples button.
- First-install CAS endpoint/attribute prompts; preserve configured installs.

### 3.11.0

- Bundle CAS and private projects into the same setup.sh install/update flow.
- Derive callback and central-logout return URLs from the selected domain.
- Place account controls at top right with username only below the button.
- Remove legacy-browser import and cleanup controls.
- Preserve 3.10.2 compact standalone tool headers and current simulator features.
- Refresh Apache integration on repeat installs, including confirmation policy.
- Add sanitized request timing diagnostics; live login latency remains unverified.
- Retain identity confirmation until CAS supports correlated automatic login.

### 3.10.2 — 2026-10-27

- Keep standalone tool branding, title and Block Editor on one compact header row.
- Remove the forced empty navigation row; allow natural wrapping on narrow screens.
- Preserve compact logo-free headers in embedded views.
- Verify both desktop headers stay within 80 px in Chrome.

### 3.10.1 — 2026-10-27

- Right-align Block Editor in the top navigation row of standalone tool pages.
- Hide simulator/dashboard logos in embedded views and reduce header height.
- Isolate the coding workspace stacking context so scrollbars stay behind menus.
- Add actual scrollbar/menu overlap hit-testing to the Chrome regression suite.

### 3.10.0 — 2026-10-27

- Added the supplied transparent wide CodyNick logo across page headers and About.
- Put standalone Block Editor navigation on a separate left-aligned row.
- Added pointer-anchored simulator wheel zoom and background drag-to-pan.
- Added double-click/Home fit recovery and keyboard camera controls.
- Added left-side gadget removal crosses and right-side drag grips.
- Removed Fit Stage, 1:1, the global remove button and Browser simulator text.
- Included the new logo in installer backups and rollback.

### 3.9.0 — 2026-10-27

- Matched simulator/dashboard headers; hide Block Editor links in embedded views.
- Styled and left-aligned the panel's new-tab buttons.
- Added grouped, polished File/Advanced menus with icons and clear focus states.
- Use each graph title for its default legend, preserving named multi-series data.
- Added child-friendly built-in example names without changing their IDs.
- Enabled plain mouse-wheel canvas zoom; toolbox wheel scrolling is preserved.
- Keep block arguments and target choices inline, including imported projects.

### 3.8.0 — 2026-10-27

- Replaced Project menu with File; added Project suffix to file actions.
- Added an Examples chooser and moved Console/Python/Linux help into Advanced.
- Removed Main Panel from the blocks toolbar; moved Hide Spaces before Connect.
- Combined Run/Stop into one green/red button, with connection status beneath it.
- Replaced the simulator's permanent gadget sidebar with an Add gadget picker.
- Styled About with a border, version badge and release date.
- Python reference preview behavior is unchanged.

### 3.7.0

- Added Edit/Lock layout, grid-snapped card movement and corner resizing.
- Added keyboard arrow controls, drag cancellation and Reset layout.
- Preserve per-widget layout separately from program state across runs and tabs.
- Compact info, medium gauge and wide graph defaults with responsive placement.
- Smaller independent graph axis text, compact numbers and adaptive tick labels.
- Make the mixed-display regression wait for a complete sample before Stop.

### 3.6.1

- Ask for the website domain during first setup; remember it for updates.
- Use the selected domain for deployment paths, Apache, HTTPS and rollback.
- Let Certbot reuse a valid matching certificate or obtain/renew it as needed.
- Show version 3.6.1 in Project > About.

### 3.6.0

- Added setup.sh for fresh Debian/Ubuntu server setup and existing installations.
- Install dependencies, clone/update main, deploy with backup, configure Apache
  when needed, and request HTTPS through Certbot.
- Preserve existing domain site configuration and stop on local repository changes.
- Added Project > About with the installed application version.
- Aligned VERSION, About and installer output at 3.6.0.

### 3.5.1

- Fixed background-page scheduling that could stall Live programs when viewing a separate dashboard tab.
- Added cross-tab change notifications and focus/visibility refresh for dashboards.
- Kept polling as recovery, and avoided redraws when widget data is unchanged.
- Added worker/scheduler and separate-tab info/graph regression checks.
- No project migration or obsolete-file cleanup required; extract the full ZIP into the Git repository, commit and push as usual.
- Browser tab freezing/suspension and device sleep remain outside Live-mode guarantees.
