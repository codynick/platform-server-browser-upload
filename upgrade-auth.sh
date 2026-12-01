#!/usr/bin/env bash
# Targeted, offline-source authentication patch for an existing CodyNick server.
set -Eeuo pipefail
[[ $EUID == 0 ]] || { echo 'Run this script with sudo.'; exit 1; }
source_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
config=/etc/codynick-cas/config.json
python=/opt/codynick-cas/venv/bin/python
[[ -f $config && -x $python ]] || { echo 'An existing CodyNick account backend is required.'; exit 1; }
python3 - "$source_dir" <<'PY'
import hashlib,json,pathlib,sys
root=pathlib.Path(sys.argv[1]).resolve()
for name,expected in json.loads((root/'PATCH_MANIFEST.json').read_text()).items():
    p=(root/name).resolve();p.relative_to(root)
    if hashlib.sha256(p.read_bytes()).hexdigest()!=expected:raise SystemExit('Patch checksum mismatch: '+name)
print('Patch checksums verified.')
PY
domain=$(python3 - "$config" <<'PY'
import json,re,sys
from urllib.parse import urlsplit
c=json.load(open(sys.argv[1]));d=c.get('DOMAIN') or urlsplit(c['PUBLIC_ORIGIN']).hostname
if not d or not re.fullmatch(r'[a-z0-9][a-z0-9.-]+\.[a-z]{2,}',d) or '..' in d:raise SystemExit('Invalid installation domain')
print(d)
PY
)
database=$(python3 - "$config" <<'PY'
import json,pathlib,sys
p=pathlib.Path(json.load(open(sys.argv[1])).get('DATABASE','/var/lib/codynick-cas/projects.sqlite3'))
if not p.is_absolute() or not p.is_file():raise SystemExit('Existing account database is missing')
print(p.resolve())
PY
)
webroot=/var/www/$domain
[[ -f $webroot/blocks/index.html && -f $webroot/VERSION ]] || { echo 'Existing website/version not found.'; exit 1; }
version=$(tr -d '\r\n' < "$webroot/VERSION")
[[ $version == 3.21.1-ai.32 || $version == 3.21.1-ai.33 || $version == 3.21.1-ai.34 ]] || { echo "This patch requires 3.21.1-ai.32, ai.33 or ai.34. Found $version. Nothing changed."; exit 1; }
[[ -t 0 ]] || { echo 'Run in an interactive SSH terminal to establish the superadmin password.'; exit 1; }
systemctl is-active --quiet codynick-cas || { echo 'Existing account service must be running before upgrade.'; exit 1; }

echo 'Running isolated authentication, project and access-policy tests before changing the server...'
(cd "$source_dir/payload/cas/backend" && "$python" -m unittest discover -p 'test_*.py' -q)
python3 - "$database" <<'PY'
import sqlite3,sys
from contextlib import closing
with closing(sqlite3.connect('file:'+sys.argv[1]+'?mode=ro',uri=True)) as db:
    rows=db.execute("SELECT lower(trim(email)),count(*) FROM users WHERE trim(coalesce(email,''))<>'' GROUP BY lower(trim(email)) HAVING count(*)>1").fetchall()
    if rows:raise SystemExit('Duplicate emails require manual resolution before this patch: '+repr(rows))
print('Existing account email preflight passed.')
PY

umask 077
backup=$(mktemp -d /root/codynick-auth-backup-XXXXXXXX)
printf '%s\n' "$backup" > /root/codynick-auth-last-backup
printf '%s\n' "$domain" > "$backup/domain"
printf '%s\n' "$database" > "$backup/database-path"
echo "Backup: $backup"
# Stop writers before the backup. Rollback restores this exact database snapshot.
systemctl stop codynick-cas
trap 'systemctl start codynick-cas; echo "Backup failed; service restarted without deploying."' ERR
cp "$source_dir/rollback-auth.sh" "$backup/rollback.sh"
cp -a /opt/codynick-cas "$backup/backend"
cp -a /etc/apache2/sites-available "$backup/apache-sites"
mkdir "$backup/web"
for name in admin assets/codynick-logo.png blocks/accounts.js blocks/version.js VERSION README.md RELEASE_NOTES.md START_HERE.txt; do
 if [[ -e $webroot/$name ]]; then
  mkdir -p "$backup/web/$(dirname "$name")"
  cp -a "$webroot/$name" "$backup/web/$name"
 fi
done
python3 - "$database" "$backup/database.sqlite3" <<'PY'
import sqlite3,sys
from contextlib import closing
with closing(sqlite3.connect(sys.argv[1])) as src, closing(sqlite3.connect(sys.argv[2])) as dst:src.backup(dst)
PY
trap 'echo "Upgrade failed; restoring snapshot."; bash "$backup/rollback.sh"' ERR

install -m 644 "$source_dir/payload/cas/backend/"{app.py,local_auth.py,sharing.py,example_packages.py} /opt/codynick-cas/
install -m 644 "$source_dir/payload/cas/manage_auth.py" /opt/codynick-cas/
"$python" /opt/codynick-cas/manage_auth.py --bootstrap
chown codynick-cas:codynick-cas "$database"
for sidecar in "$database-wal" "$database-shm"; do [[ ! -f $sidecar ]] || chown codynick-cas:codynick-cas "$sidecar"; done
install -d -m 755 "$webroot/admin" "$webroot/assets"
install -m 644 "$source_dir/payload/assets/codynick-logo.png" "$webroot/assets/codynick-logo.png"
install -m 644 "$source_dir/payload/admin/"* "$webroot/admin/"
install -m 644 "$source_dir/payload/cas/frontend/accounts.js" "$webroot/blocks/accounts.js"
install -m 644 "$source_dir/payload/blocks/version.js" "$webroot/blocks/version.js"
for name in VERSION README.md RELEASE_NOTES.md START_HERE.txt; do install -m 644 "$source_dir/payload/$name" "$webroot/$name"; done

python3 - "$domain" <<'PY'
from pathlib import Path
import re,sys
found=False
for link in Path('/etc/apache2/sites-enabled').glob('*'):
    p=link.resolve();s=p.read_text()
    def edit(match):
        global found
        block=match.group()
        if not re.search(r'^\s*ServerName\s+'+re.escape(sys.argv[1])+r'\s*$',block,re.M|re.I) or not re.search(r'<VirtualHost\s+[^>]*:443\s*>',block,re.I):return block
        found=True
        # Replace only the dedicated recovery proxy lines, idempotently.
        block=re.sub(r'^\s*ProxyPass(?:Reverse)?\s+/superadmin/[^\n]*\n','',block,flags=re.M)
        proxy='\n ProxyPass /superadmin/ http://127.0.0.1:8791/superadmin/\n ProxyPassReverse /superadmin/ http://127.0.0.1:8791/superadmin/\n'
        return block.replace('</VirtualHost>',proxy+'</VirtualHost>')
    updated=re.sub(r'<VirtualHost\b[^>]*>.*?</VirtualHost>',edit,s,flags=re.S|re.I)
    if updated!=s:p.write_text(updated)
if not found:raise SystemExit('No exact HTTPS virtual host found for '+sys.argv[1])
PY
apache2ctl configtest
systemctl start codynick-cas
systemctl reload apache2
curl --fail --silent --show-error --retry 10 --retry-connrefused --retry-delay 1 http://127.0.0.1:8791/api/me
curl --fail --silent --show-error --output /dev/null "https://$domain/auth/login"
curl --fail --silent --show-error --output /dev/null "https://$domain/superadmin/sign-in"
trap - ERR
printf '\nAuthentication upgrade complete.\nSign in: https://%s/auth/login\nSuperadmin: https://%s/superadmin/sign-in\nUsername: admin (or info@codynick.com); use the password you just chose.\nSettings: https://%s/admin/superadmin.html\nRollback: sudo bash %s/rollback.sh\n' "$domain" "$domain" "$domain" "$backup"
echo 'CAS needs a live sign-in test. Close old editor tabs and reopen with Ctrl+F5.'
