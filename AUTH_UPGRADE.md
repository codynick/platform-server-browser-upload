# Local authentication patch — 3.21.1-ai.34

This ZIP upgrades one existing **3.21.1-ai.32** CodyNick installation. It also
upgrades ai.33 and allows reinstalling ai.34. Other versions are rejected before deployment.
No LDAP or outgoing email service is used. No passwords are included in the ZIP.

Upload `codynick-auth-3.21.1-ai.34.zip` to the platform server (not the separate
CAS or LDAP server). From an interactive SSH terminal, in the upload directory:

```bash
python3 -m zipfile -e codynick-auth-3.21.1-ai.34.zip codynick-auth-upgrade && sudo bash codynick-auth-upgrade/upgrade-auth.sh
```

The script verifies checksums, runs isolated automated tests, checks existing
emails, stops account writes, and backs up code, the affected website files,
Apache settings and the SQLite database. Then it deploys and asks you to choose
the superadmin password (12–256 characters). Existing superadmin credentials are
retained on reinstall. There is no default superadmin password.

CAS settings are seeded from the installation's existing configuration. A fresh
installation defaults to `https://id.codynick.com/cas` with
`/p3/serviceValidate`, principal identity, `name` and `email` attributes.
The CAS sign-in display label defaults to **CodyNick ID**; the button reads
**Sign in with CodyNick ID**. Change the label in the superadmin panel.
Changes in the panel persist across restarts and upgrades. CAS must return an
email; register the exact `https://YOUR-DOMAIN/auth/callback` service on CAS.

## Sign-in and management

- User login: `https://YOUR-DOMAIN/auth/login` — username or email/password, or CAS.
- Recovery login: `https://YOUR-DOMAIN/superadmin/sign-in` — only the local
  superadmin, even if both regular methods are disabled. No menu links advertise it.
- Superadmin: internal ID `1`, username `admin`, email `info@codynick.com`.
- Authentication settings: `https://YOUR-DOMAIN/admin/superadmin.html`.
- Accounts and subscriptions: `https://YOUR-DOMAIN/admin/`.
- Own password: `https://YOUR-DOMAIN/auth/password` (current password required;
  all sessions are revoked after changing it).
- Forgotten superadmin password: over SSH, run
  `sudo /opt/codynick-cas/venv/bin/python /opt/codynick-cas/manage_auth.py`.
  This prompts securely; it does not accept passwords on the command line.

Admins and superadmin can create local user access, reset user/admin passwords,
manage subscription dates, grant unlimited runtime and bypass cooldown.
Only superadmin can edit numeric default/individual runtime or cooldown, or
promote/demote admins. Admins cannot modify/reset the superadmin account.
Superadmin changes its own password through the password-change page or console.

In Accounts, use **Create local access**. If its email already belongs to a CAS
user, the credentials immediately access that user's existing projects and
subscription. No email confirmation is performed, intentionally. Admin actions
are audited without storing passwords. Existing local users use the reset form.
Email matching is case-insensitive and trims surrounding whitespace.

An existing `info@codynick.com` account is explicitly adopted during console
bootstrap and its owned data retained. An unrelated legacy CAS principal `1`
is moved to a new internal ID with its data preserved. Matching email alone on
a later CAS login cannot create superadmin privileges; only previously linked
CAS identities may access the superadmin account. Duplicate existing non-empty
emails stop the upgrade for manual resolution instead of merging owners.

## Check this server after upgrading

1. Close old editor tabs, reopen and press Ctrl+F5. Sign in at the recovery URL.
2. In Accounts, create local access for an existing CAS user's email. Sign in
   using the local username, then email; check the user's saved projects.
3. Sign out, sign in with CAS, confirm the displayed identity, and check that
   the same projects and subscription appear.
4. As an ordinary admin, check subscription/unlimited/bypass management, password
   reset for another admin, and the locked numeric limit/role controls.
5. As superadmin, change numeric limits, promote an account, disable direct
   sign-in, and verify that the recovery URL still works. Re-enable it afterward.

Automated tests cover these backend permissions and simulated CAS ticket flows.
Live CAS/browser/device validation is not claimed by the local package.

## Rollback

The installer prints `sudo bash /root/codynick-auth-backup-XXXXXXXX/rollback.sh`.
The latest backup path is also in `/root/codynick-auth-last-backup`.
Rollback restores the **pre-upgrade database snapshot** as well as code/settings.
It discards changes made after the snapshot, including projects, passwords and
subscriptions. Use it immediately during this test upgrade if needed.

The targeted patch does not install dependencies or touch firmware/editor logic.
It requires the existing backend's Python environment, systemd, Apache proxy
integration and curl. All automated tests run before production files change.
