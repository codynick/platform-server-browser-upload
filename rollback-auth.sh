#!/usr/bin/env bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run with sudo.'; exit 1; }
backup=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
[[ $backup =~ ^/root/codynick-auth-backup-[A-Za-z0-9]+$ && -f $backup/database.sqlite3 && -d $backup/backend ]] || { echo 'Run the rollback script inside the printed backup directory.'; exit 1; }
read -r domain < "$backup/domain"
read -r database < "$backup/database-path"
[[ $domain =~ ^[a-z0-9][a-z0-9.-]+\.[a-z]{2,}$ && $domain != *..* && $database == /* ]] || exit 1
webroot=/var/www/$domain
systemctl stop codynick-cas
cp -a "$backup/backend/." /opt/codynick-cas/
for name in local_auth.py ldap_auth.py manage_auth.py; do [[ -e $backup/backend/$name ]] || rm -f -- "/opt/codynick-cas/$name"; done
cp -a "$backup/apache-sites/." /etc/apache2/sites-available/
cp -a "$backup/web/." "$webroot/"
for name in superadmin.html superadmin.js; do [[ -e $backup/web/admin/$name ]] || rm -f -- "$webroot/admin/$name"; done
python3 - "$database" "$backup/database.sqlite3" <<'PY'
from pathlib import Path
import shutil,sys
dst=Path(sys.argv[1])
for suffix in ('-wal','-shm'):Path(str(dst)+suffix).unlink(missing_ok=True)
shutil.copyfile(sys.argv[2],dst)
PY
chown codynick-cas:codynick-cas "$database"
apache2ctl configtest
systemctl start codynick-cas
systemctl reload apache2
echo 'Restored code, website settings and the pre-upgrade database snapshot.'
echo 'Changes made after that backup, including new projects and passwords, are not retained.'
