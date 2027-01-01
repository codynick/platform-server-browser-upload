#!/bin/bash
set -euo pipefail
[[ $EUID == 0 ]] || { echo 'Run as root.'; exit 1; }
cd -- "$(dirname -- "${BASH_SOURCE[0]}")"
domain=${CODYNICK_DOMAIN:-}
if [[ -z $domain && -f /etc/codynick-cas/config.json ]]; then
 domain=$(python3 - <<'PYDOMAIN'
import json
from urllib.parse import urlsplit
with open('/etc/codynick-cas/config.json') as f:c=json.load(f)
print(c.get('DOMAIN') or urlsplit(c.get('PUBLIC_ORIGIN','')).hostname or '')
PYDOMAIN
)
fi
if [[ -z $domain && -f /etc/codynick/domain ]]; then read -r domain < /etc/codynick/domain; fi
if [[ -z $domain ]]; then read -rp 'Existing website domain (e.g. ide.codynick.com): ' domain; fi
[[ $domain =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$ && $domain != *..* ]] || exit 1
domain=${domain,,}
root=/var/www/$domain
[[ -f $root/blocks/blocks.js ]] || { echo "Existing editor not found: $root"; exit 1; }
for required in backend/local_auth.py backend/ldap_auth.py manage_auth.py ../admin/superadmin.html ../admin/superadmin.js backend/app.py backend/sharing.py backend/example_packages.py frontend/accounts.js frontend/accounts.css ../sharing/index.html ../sharing/gallery.html ../sharing/covers.js ../sharing/editor.js; do
 [[ -f $required ]] || { echo "Incomplete account/Community release: $required" >&2; exit 1; }
done
# Defaults allow unattended setup; environment overrides customize a new server.
cas=${CAS_BASE_URL:-https://id.codynick.com/cas}
validate=${CAS_VALIDATE_URL:-$cas/p3/serviceValidate}
idattr=${CAS_ID_ATTRIBUTE:-__principal__}
nameattr=${CAS_NAME_ATTRIBUTE:-name}
emailattr=${CAS_EMAIL_ATTRIBUTE:-email}
if [[ ! -f /etc/codynick-cas/config.json && -t 0 ]]; then
 echo 'First installation: confirm the settings of your existing CAS server.'
 read -rp "CAS base URL [$cas]: " cas_input
 cas=${cas_input:-$cas}
 validate=${CAS_VALIDATE_URL:-$cas/p3/serviceValidate}
 read -rp "CAS validation URL [$validate]: " cas_input
 validate=${cas_input:-$validate}
 read -rp "Stable CodyNick ID attribute [$idattr; __principal__ means CAS user]: " cas_input
 idattr=${cas_input:-$idattr}
 read -rp "Name attribute [$nameattr]: " cas_input
 nameattr=${cas_input:-$nameattr}
 read -rp "Email attribute [$emailattr]: " cas_input
 emailattr=${cas_input:-$emailattr}
fi
# Prompt before backups or deployment when no admin is configured.
# Local superadmin is provisioned with an interactive password below.

apt-get -o DPkg::Lock::Timeout=600 update
apt-get -o DPkg::Lock::Timeout=600 install -y python3-venv python3-pip apache2 curl
backup=$(mktemp -d /root/codynick-cas-backup-XXXXXXXX)
for section in blocks simulator dashboard admin sharing; do
 if [[ -e "$root/$section" ]]; then cp -a "$root/$section" "$backup/"; fi
done
mkdir -p "$backup/apache"
cp -a /etc/apache2/sites-available "$backup/apache/"
for dir in /opt/codynick-cas /etc/codynick-cas; do
 if [[ -e $dir ]]; then cp -a "$dir" "$backup/$(basename "$dir")-$(basename "$(dirname "$dir")")"; fi
done
[[ ! -e /etc/systemd/system/codynick-cas.service ]] || cp -a /etc/systemd/system/codynick-cas.service "$backup/"
printf '%s\n' "$domain" > "$backup/domain"
cp rollback.sh "$backup/rollback.sh"
echo "Backup: $backup"
trap 'echo "Update failed. Restoring previous deployment."; bash "$backup/rollback.sh"' ERR
systemctl stop codynick-cas || true
id codynick-cas >/dev/null 2>&1 || useradd --system --home-dir /var/lib/codynick-cas --shell /usr/sbin/nologin codynick-cas
install -d -m 750 -o codynick-cas -g codynick-cas /var/lib/codynick-cas
install -d -m 755 /opt/codynick-cas
install -d -m 700 /etc/codynick-cas
database=$(python3 - <<'PYDB'
import json,pathlib
p=pathlib.Path('/etc/codynick-cas/config.json')
print(json.loads(p.read_text()).get('DATABASE','/var/lib/codynick-cas/projects.sqlite3') if p.exists() else '/var/lib/codynick-cas/projects.sqlite3')
PYDB
)
printf '%s\n' "$database" > "$backup/database-path"
if [[ -f $database ]]; then
 python3 - "$database" "$backup/database.sqlite3" <<'PY'
import sqlite3,sys
with sqlite3.connect(sys.argv[1]) as src, sqlite3.connect(sys.argv[2]) as dst:src.backup(dst)
PY
fi
if [[ ! -f /etc/codynick-cas/config.json ]]; then
 python3 - "$domain" "$cas" "$validate" "$idattr" "$nameattr" "$emailattr" <<'PY'
import json,sys
from urllib.parse import urlsplit
v=sys.argv[1:]
for u in v[1:3]:
 p=urlsplit(u)
 if p.scheme!='https' or not p.hostname or p.query or p.fragment or p.username:raise SystemExit('CAS URLs must be plain HTTPS URLs without query/userinfo')
c=dict(zip(['DOMAIN','CAS_BASE_URL','CAS_VALIDATE_URL','CAS_ID_ATTRIBUTE','CAS_NAME_ATTRIBUTE','CAS_EMAIL_ATTRIBUTE'],v))
c['PUBLIC_ORIGIN']='https://'+v[0]
with open('/etc/codynick-cas/config.json','w') as f:json.dump(c,f,indent=2)
PY
fi
# Derive deployment-specific URLs on EVERY install, including another VPS.
python3 - "$domain" <<'PYCFG'
import json,sys
from urllib.parse import urlsplit,urlunsplit,parse_qsl,urlencode
p='/etc/codynick-cas/config.json'
with open(p) as f:c=json.load(f)
c['DOMAIN']=sys.argv[1];c['PUBLIC_ORIGIN']='https://'+sys.argv[1]
u=urlsplit(c.get('CAS_LOGOUT_URL') or c['CAS_BASE_URL'].rstrip('/')+'/logout')
q=[(k,v) for k,v in parse_qsl(u.query,keep_blank_values=True) if k!='service']
q.append(('service',c['PUBLIC_ORIGIN']+'/blocks/'))
c['CAS_LOGOUT_URL']=urlunsplit((u.scheme,u.netloc,u.path,urlencode(q),u.fragment))
with open(p,'w') as f:json.dump(c,f,indent=2)
PYCFG
chmod 600 /etc/codynick-cas/config.json
# Read root-only configuration here, not in the unprivileged bootstrap process.
database=$(python3 -c 'import json; print(json.load(open("/etc/codynick-cas/config.json")).get("DATABASE","/var/lib/codynick-cas/projects.sqlite3"))')
install -m 644 backend/app.py backend/sharing.py backend/example_packages.py backend/local_auth.py backend/ldap_auth.py backend/requirements.txt bootstrap_admin.py manage_auth.py /opt/codynick-cas/
python3 -m venv /opt/codynick-cas/venv
(umask 022; /opt/codynick-cas/venv/bin/pip install -r /opt/codynick-cas/requirements.txt)
/opt/codynick-cas/venv/bin/python - <<'PYPERMS'
from pathlib import Path
import sysconfig
base=Path(sysconfig.get_paths()['purelib'])
for pattern in ('ldap3','pyasn1','ldap3-*.dist-info','pyasn1-*.dist-info'):
 for root in base.glob(pattern):
  for p in (root,*root.rglob('*')):
   if not p.is_symlink():p.chmod(0o755 if p.is_dir() else 0o644)
PYPERMS
cat > /opt/codynick-cas/start.py <<'PY'
import json,os
with open('/etc/codynick-cas/config.json') as f:config=json.load(f)
for k,v in config.items():os.environ[k]=v
os.umask(0o077)
# Loaded as root only to read configuration, then gunicorn drops privileges.
os.execv('/opt/codynick-cas/venv/bin/gunicorn',['gunicorn','--bind','127.0.0.1:8791','--workers','2','--user','codynick-cas','--group','codynick-cas','--chdir','/opt/codynick-cas','--error-logfile','-','--timeout','30','app:app'])
PY
cat > /etc/systemd/system/codynick-cas.service <<'UNIT'
[Unit]
Description=CodyNick CAS and private projects
After=network.target
[Service]
ExecStart=/opt/codynick-cas/venv/bin/python /opt/codynick-cas/start.py
Restart=on-failure
UMask=0077
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
ReadWritePaths=/var/lib/codynick-cas
[Install]
WantedBy=multi-user.target
UNIT
python3 patch_frontend.py "$root"
install -m 644 frontend/accounts.js frontend/accounts.css "$root/blocks/"
install -d -m 755 "$root/sharing"
cp -a ../sharing/. "$root/sharing/"
chmod -R u+rwX,go+rX "$root/sharing"
chown -R root:root "$root/sharing"
a2enmod proxy proxy_http headers
python3 - "$domain" <<'PY'
import pathlib,re,sys
name=sys.argv[1]
found=False
for link in pathlib.Path('/etc/apache2/sites-enabled').glob('*'):
 p=link.resolve();s=p.read_text()
 def edit(m):
  global found
  block=m.group()
  if not re.search(r'^\s*ServerName\s+'+re.escape(name)+r'\s*$',block,re.M|re.I) or not re.search(r'<VirtualHost\s+[^>]*:80\s*>',block,re.I):return block
  found=True
  # Refresh older integration settings as well as first-time installations.
  block=re.sub(r'\n # CodyNick CAS integration.*?</FilesMatch>\n', '', block, flags=re.S)
  block=re.sub(r'\n <Location "/auth/confirm">.*?</Location>\n', '', block, flags=re.S)
  block=re.sub(r'\n <LocationMatch "\^/\(auth/\(login.*?</LocationMatch>\n', '', block, flags=re.S)
  block=re.sub(r'\n # CodyNick form origin policy\n.*? # End CodyNick form origin policy\n', '', block, flags=re.S)
  # Preserve access logs without recording query strings (CAS tickets).
  block=re.sub(r'(^\s*CustomLog\s+\S+)\s+\S+.*$',r'\1 codynick_private',block,flags=re.M)
  settings='''
 # CodyNick CAS integration
 ProxyRequests Off
 ProxyPreserveHost On
 RequestHeader set X-Forwarded-Proto "https"
 LogFormat "%h %l %u %t \\"%m %U %H\\" %>s %b" codynick_private
 ProxyPass /superadmin/ http://127.0.0.1:8791/superadmin/
 ProxyPassReverse /superadmin/ http://127.0.0.1:8791/superadmin/
 ProxyPass /auth/ http://127.0.0.1:8791/auth/
 ProxyPassReverse /auth/ http://127.0.0.1:8791/auth/
 ProxyPass /api/ http://127.0.0.1:8791/api/
 ProxyPassReverse /api/ http://127.0.0.1:8791/api/
 <LocationMatch "^/(auth|api)/">
  Header always set Cache-Control "no-store"
  Header always set Referrer-Policy "no-referrer"
 </LocationMatch>
 <FilesMatch "^(index\\.html|blocks\\.js|accounts\\.js)$">
  Header always set Cache-Control "no-store"
 </FilesMatch>
 <LocationMatch "^/(auth/(login|direct|ldap|password|confirm)|superadmin/sign-in)$">
  Header always set Referrer-Policy "same-origin"
 </LocationMatch>
'''
  return block.replace('</VirtualHost>',settings+'\n</VirtualHost>')
 new=re.sub(r'<VirtualHost\b[^>]*>.*?</VirtualHost>',edit,s,flags=re.S|re.I)
 if new!=s:p.write_text(new)
if not found:raise SystemExit('No enabled HTTP VirtualHost with exact ServerName '+name+'. Configure it first.')
PY
apache2ctl configtest
systemctl daemon-reload
# Initialize/migrate and prompt only when the local superadmin is not configured.
/opt/codynick-cas/venv/bin/python /opt/codynick-cas/manage_auth.py --bootstrap
chown -R codynick-cas:codynick-cas /var/lib/codynick-cas
install -d -m 755 "$root/assets"
install -m 644 ../assets/theme.js ../assets/theme.css ../assets/tabler-LICENSE.txt ../assets/menu-icons.svg "$root/assets/"
install -d -m 755 "$root/admin"
install -m 644 ../admin/index.html ../admin/admin.js ../admin/admin.css ../admin/superadmin.html ../admin/superadmin.js "$root/admin/"
systemctl enable --now codynick-cas
systemctl restart codynick-cas
systemctl reload apache2
curl --fail --silent --retry 10 --retry-connrefused --retry-delay 1 http://127.0.0.1:8791/api/me
curl --fail --silent --show-error --output /dev/null http://127.0.0.1:8791/api/examples/hello/package
trap - ERR
printf '\nInstalled CodyNick accounts and access controls. Open https://%s/blocks/ and Ctrl+F5.\nRollback: bash %s/rollback.sh\n' "$domain" "$backup"
printf 'CAS exact login service: https://%s/auth/callback\nCAS exact logout return service: https://%s/blocks/\n' "$domain" "$domain"
