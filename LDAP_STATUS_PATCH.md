# LDAP status patch 3.21.1-ai.50

For existing platforms 3.21.1-ai.38 through ai.48 with compatible authentication files. Install on the platform host, not the LDAP host.
This release promotes the locally tested patch to the Git repository with user authorization. The ZIP also contains
source.patch for review and source-tests/test_ldap_status.py.

Upload the ZIP, then run from that directory:

    python3 -m zipfile -e codynick-ldap-kflag-3.21.1-ai.50.zip codynick-ldap-kflag-ai50 && sudo python3 codynick-ldap-kflag-ai50/install-ldap-status.py

Installation validates checksums and reviewed authentication files, runs isolated backend
tests, backs up changed files under /root/codynick-kflag-backup-*, restarts codynick-cas,
and automatically restores files if deployment or the local health check fails.
No dependency downloads, database migration, LDAP modifications or settings changes.
The installer prints the exact rollback command. Rollback restores files, not account data.

After installation, refresh /admin/superadmin.html with Ctrl+F5. Under LDAP account status:
- Enable Check LDAP account status before sign-in.
- Status attribute: kflag
- Allowed value: 0
- Save authentication settings.

The switch defaults OFF to preserve existing behavior. It must be enabled explicitly.
Only LDAP sign-in is checked. Local/CAS sign-in and existing sessions remain unaffected.
Missing, unreadable, multiple or mismatched values deny LDAP login. After correct password verification, status rejection displays "User access denied.".
Wrong passwords retain "Username/email or password is incorrect.". Directory errors may display organization sign-in unavailable.
Lookup mode uses the reader account. Direct mode reads the user's own entry after password
verification and therefore requires self-read permission for the status attribute.
The connection-test button still verifies connectivity, not an individual user's status.
No new test-user login UI is included.

Verification: existing backend suite plus tests for both modes, rejection before provisioning,
missing/invalid values, custom attribute/value, disabled checks, local login independence,
read failures, and installer checksum/preflight/restore behavior. Live platform deployment
and end-to-end browser sign-in on the installed patch remain pending.

Reset to Defaults loads installation defaults for every authentication field without saving.
Save applies them and clears the LDAP lookup password. User data and passwords are preserved.

LDAP TCP/TLS and response timeouts are 15 seconds; LDAP search time limit is ten seconds.
Certificate validation remains mandatory. This accommodates slower handshakes, not unreachable servers.

SNI fix: real LDAP TLS connections now send the configured server hostname as SNI.
CA and hostname validation remain enabled. No live installation is performed by building this ZIP.

The new VPS passes connectivity tests. Intermittent TLS timeouts on the original VPS
remain a server/network-path issue; this update does not claim to resolve them.
This updater requires an existing CodyNick platform installation; it does not install
the platform on an empty Ubuntu VPS.
