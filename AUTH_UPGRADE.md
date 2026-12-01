# Local authentication patch — 3.21.1-ai.38

This ZIP upgrades one existing **3.21.1-ai.32** CodyNick installation. It also
upgrades ai.33 through ai.37 and allows reinstalling ai.38. Other versions are rejected before deployment.
LDAP is optional and disabled until configured; no outgoing email service is used. No passwords are included in the ZIP.

Upload `codynick-ldap-username-3.21.1-ai.38.zip` to the platform server (not the separate
CAS or LDAP server). From an interactive SSH terminal, in the upload directory:

```bash
python3 -m zipfile -e codynick-ldap-username-3.21.1-ai.38.zip codynick-ldap-upgrade && sudo bash codynick-ldap-upgrade/upgrade-auth.sh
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

- User login: `https://YOUR-DOMAIN/auth/login` — username or email/password, CAS, or LDAP when enabled.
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

The targeted patch installs bundled ldap3/pyasn1 dependencies without downloading them, and does not touch firmware/editor logic.
It requires the existing backend's Python environment, systemd, Apache proxy
integration and curl. All automated tests run before production files change.

## Enable LDAP after installing

Open Authentication settings as superadmin. LDAP defaults to:

- Server: `ldaps://portal.codynick.com:636`
- Search base: `ou=people,dc=codynick,dc=com`
- Lookup DN: `cn=codynick-reader,ou=services,dc=codynick,dc=com`
- Username/email/name/permanent identity: `uid` / `mail` / `cn` / `entryUUID`
- Display label: Organization account

Enter the lookup-account password, click **Test LDAP connection**, enable LDAP
and save. The test uses the entered settings without saving them. The password
is not bundled in the ZIP. On the LDAP server it is held in the root-only file
`/root/codynick-ldap/bind.password` (not the directory administrator password).
A blank password field retains the existing saved lookup password.

The lookup password is held server-side in the restricted account SQLite
file, separate from public configuration. It is never returned to the browser
or written in the audit log. Backups therefore contain this reusable credential
and must remain root-only. LDAP user passwords are used only for that request
and are never stored. Certificate/hostname validation is required; plaintext
LDAP and credential forwarding through referrals are not supported.

Users select **Sign in with Organization account** and see a branded form at
`/auth/ldap` inside the platform. LDAP never redirects users to LAM. It searches
for exactly one account, checks the supplied password against that account,
and uses its single valid email to access the same projects/subscription as
local/CAS login. Missing/ambiguous identities fail; incorrect credentials never
fall back to a local password. LDAP cannot acquire superadmin privileges.
Directory roles/groups never change platform roles. Manage directory users and
passwords in LAM; platform password reset changes local credentials only.

Automated tests simulate directory bind/search success, failures, duplicate
matches, certificate errors, filter escaping, permissions and email linking.
A live end-user LDAP password login must be checked after enabling the provider.

## ai.36 sign-in fix

Correct same-origin referrer policy on all login/password forms and the Apache overrides. Strict Origin and CSRF validation remain enabled; CAS callback ticket URLs retain no-referrer. Reload the sign-in page after upgrading before entering credentials.

## ai.37 dependency permissions

Library code is installed under umask 022; only ldap3/pyasn1 code and metadata permissions are repaired. The credential database and backups retain their restrictive permissions.

## Username matching and direct bind (ai.38)

For Kherad, choose Direct user DN bind and Username matching, then enter:
- URL: ldaps://ldap.kheradedu.ir:636
- Search base: ou=people,dc=kherad,dc=internal
- User DN template: uid={username},ou=people,dc=kherad,dc=internal

No lookup DN/password is required for direct mode. LDAP v3 is used automatically.
The connection test checks TLS only in direct mode; user passwords are verified
at sign-in. A publicly trusted server certificate is required (or install the
organization's CA into the platform server trust store). Certificate checks
cannot be disabled.

Username matching is case-insensitive, like local usernames. Username values
must be 3–64 letters/numbers/dots/underscores/hyphens. The original entered case
is used for the directory DN. Admin is blocked regardless of case.
Verified missing users are created with an empty email, ordinary role, default
limits and no subscription. No local password is created. Existing platform
usernames retain their email, projects, role and subscription. New LDAP users
appear in account management. Local password controls apply only after local
credentials have explicitly been added. Search/email mode remains the default
and all existing settings are retained. Changing a directory username in direct
mode is a new identity; coordinate renames before changing directory usernames.

For portal.codynick.com users created in LAM with full-name cn DNs, use **Lookup account and user search** with **Username** matching and username attribute `uid`. This supports email-free users such as merat. Direct bind is appropriate only when the user DN template matches actual directory DNs. User confirmed portal username sign-in works.
