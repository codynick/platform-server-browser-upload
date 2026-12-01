#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || exit 1
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
read -r domain < domain
root=/var/www/$domain
systemctl stop codynick-cas || true
for section in blocks simulator dashboard admin sharing; do
 rm -rf -- "$root/$section"
 if [[ -e "$section" ]]; then cp -a "$section" "$root/$section"; fi
done
cp -a apache/sites-available/. /etc/apache2/sites-available/
for base in opt etc; do
 rm -rf -- "/$base/codynick-cas"
 if [[ -d codynick-cas-$base ]]; then cp -a "codynick-cas-$base" "/$base/codynick-cas"; fi
done
if [[ -f database.sqlite3 && -f database-path ]]; then
 read -r database < database-path
 python3 - "$database" <<'PY'
from pathlib import Path
import shutil,sys
p=Path(sys.argv[1])
if not p.is_absolute():raise SystemExit('Invalid database restore path')
for suffix in ('-wal','-shm'):Path(str(p)+suffix).unlink(missing_ok=True)
shutil.copyfile('database.sqlite3',p)
PY
 chown codynick-cas:codynick-cas "$database"
fi
if [[ -f codynick-cas.service ]]; then
 cp -a codynick-cas.service /etc/systemd/system/
 systemctl daemon-reload
 systemctl restart codynick-cas
else
 systemctl disable codynick-cas || true
 rm -f /etc/systemd/system/codynick-cas.service
 systemctl daemon-reload
fi
apache2ctl configtest
systemctl reload apache2
echo 'Previous website/configuration restored. If present, the pre-upgrade database snapshot was restored; later account/project changes are not retained.'
