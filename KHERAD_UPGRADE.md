# Kherad.5 upgrade and recovery

This release targets an existing 3.21.1-kherad.3 or .4 installation or a repeat of .5.
It leaves Apache, external TLS, LDAP code, the Python environment, service unit
and CAS configuration in place. The account service is restarted, so allow
a maintenance window. No LDAP probe, bind or credential reset is part of setup.

## Before deployment

1. Keep the site in maintenance mode at the external proxy until checks finish.
   Quiesce all writers including any other service using the database. Keep an
   independent, encrypted server or VM snapshot and verify it can be restored.
   This is the fallback for disk loss, a power interruption or system changes.
2. Confirm that the saved domain, HTTP origin, checkout and installed version
   match the intended Kherad server. Use the committed Kherad branch only.
   Do not run standalone authentication installers. If the updater reports
   drift, stop and review it. Never copy default LDAP settings over live ones.
3. Check free space for the checkout, model, website, backup and a recovery copy.
   The previous Kherad checkout must be clean, with Git LFS already installed.
   A Git bundle alone does not include the model weights.

## Deploy once the release is on the Kherad branch

Use the setup command in README.md or run the following from the verified
Kherad checkout on the server.

    sudo bash setup.sh

The installer takes the deployment lock. It validates assets and installed
authentication modules, stops codynick-cas and makes a private, checksummed
snapshot in a unique /root/kherad-recovery-* directory. Record its full path.
It includes managed website files, app.py, sharing.py, the old upgrade command
if present, and SQLite data including sidecar files. It contains sensitive
account data. Keep it private and copy it to encrypted off-host storage.
These recovery directories are deliberately excluded from routine pruning.

After the service restarts, the updater checks local endpoints and compares
authentication settings and bind-secret values without logging them. A handled
deployment or health-check failure attempts to restore the prior snapshot
automatically. A failed recovery needs operator intervention. Check service
status and logs before reopening traffic. Check the editor, an existing
account, projects, roles, theme, Features and journeys. Validate sign-in through
the normal school process without changing any LDAP settings. A local test
cannot establish live LDAP availability.

Future upgrades use the Kherad-specific upgrade-codynick installed on success.
Do not use a previously installed AI shortcut for the first Kherad upgrade.

## Roll back

Keep traffic paused and use the exact recovery directory printed for the
desired release. Replace the placeholder below with that path. Use the saved
domain if the server uses a different domain.

    SNAP=/root/kherad-recovery-REPLACE_WITH_ACTUAL_SUFFIX
    sudo python3 "$SNAP/restore.py" rollback codynick.kheradedu.ir

This restores the application while retaining the current database, including
new projects and additive tables. The old editor may not recognize newer
project types. The rollback creates a separate safety snapshot first.

Only if the database also needs to return to the pre-upgrade point, use this
command instead. Changes made after that point will no longer be active,
including projects, accounts and progress. A second snapshot preserves them.

    sudo python3 "$SNAP/restore.py" restore-snapshot codynick.kheradedu.ir

Recovery refuses changes to protected files, and a point-in-time database
restore refuses mismatched authentication settings or LDAP bind secrets.
Never bypass these guards. Recheck the website version and service, then
hard-refresh the browser. The source checkout, OS, proxy, physical firmware
and unrelated files are outside the application rollback.
