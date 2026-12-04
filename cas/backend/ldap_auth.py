"""Read-only LDAPS lookup followed by user bind; no directory passwords persisted."""
import hashlib
import secrets
import ssl
import time
from urllib.parse import urlsplit
from flask import request, jsonify, abort, redirect

LDAP_CONNECT_TIMEOUT = 15
LDAP_READ_TIMEOUT = 15
LDAP_SEARCH_TIMEOUT = 10

LDAP_DEFAULTS = dict(
    ldap_auth_mode='search', ldap_match_by='email', ldap_user_dn='uid={username},ou=people,dc=codynick,dc=com',
    ldap_enabled=False, ldap_label='Organization account',
    ldap_status_check=False, ldap_status_attribute='kflag', ldap_status_allowed_value='0',
    ldap_url='ldaps://portal.codynick.com:636',
    ldap_base='ou=people,dc=codynick,dc=com',
    ldap_bind_dn='cn=codynick-reader,ou=services,dc=codynick,dc=com',
    ldap_username_attribute='uid', ldap_email_attribute='mail',
    ldap_name_attribute='cn', ldap_identity_attribute='entryUUID',
)


class LDAPCredentialsError(Exception): pass
class LDAPAccessDenied(LDAPCredentialsError): pass
class LDAPUnavailable(Exception): pass


def validate_ldap(cfg):
    import re
    if type(cfg['ldap_enabled']) is not bool: raise ValueError('LDAP switch must be true or false.')
    if type(cfg['ldap_status_check']) is not bool: raise ValueError('LDAP status switch must be true or false.')
    value = cfg['ldap_status_allowed_value']
    if not isinstance(value, str) or not 1 <= len(value) <= 128 or value != value.strip() or any(ord(c) < 32 or ord(c) == 127 for c in value):
        raise ValueError('LDAP allowed status must be 1-128 characters without surrounding whitespace or control characters.')
    if cfg['ldap_auth_mode'] not in ('search','direct') or cfg['ldap_match_by'] not in ('email','username'):
        raise ValueError('Invalid LDAP authentication or matching mode.')
    if cfg['ldap_auth_mode']=='direct' and cfg['ldap_match_by']!='username':
        raise ValueError('Direct bind requires username matching.')
    template=cfg['ldap_user_dn']
    if not isinstance(template,str) or template.count('{username}')!=1 or len(template)>1024 or '{' in template.replace('{username}','') or '}' in template.replace('{username}',''):
        raise ValueError('User DN template must contain exactly one {username}.')
    for key in ('ldap_label', 'ldap_base', 'ldap_bind_dn'):
        value = cfg[key]
        if key=='ldap_bind_dn' and cfg['ldap_auth_mode']=='direct' and value=='': continue
        maximum = 80 if key == 'ldap_label' else 1024
        if not isinstance(value, str) or not 1 <= len(value.strip()) <= maximum or any(ord(c) < 32 for c in value):
            raise ValueError('Enter a valid LDAP label, search base and lookup DN.')
        cfg[key] = value.strip()
    from ldap3.utils.dn import parse_dn
    try:
        parse_dn(cfg['ldap_base']); parse_dn(template.replace('{username}','example'))
        if cfg['ldap_auth_mode']=='search': parse_dn(cfg['ldap_bind_dn'])
        p = urlsplit(cfg['ldap_url'])
        if p.scheme != 'ldaps' or not p.hostname or p.username or p.password or p.path not in ('', '/') or p.query or p.fragment:
            raise ValueError()
        if not 1 <= (p.port or 636) <= 65535: raise ValueError()
    except Exception: raise ValueError('Use a valid LDAPS URL and LDAP distinguished names.') from None
    for key in ('ldap_username_attribute', 'ldap_email_attribute', 'ldap_name_attribute', 'ldap_identity_attribute', 'ldap_status_attribute'):
        if not isinstance(cfg[key], str) or not re.fullmatch(r'[A-Za-z][A-Za-z0-9-]{0,63}', cfg[key]):
            raise ValueError('Invalid LDAP attribute name.')


class Directory:
    def __init__(self, cfg, password):
        from ldap3 import Server, Tls, NONE
        if not password and cfg['ldap_auth_mode']=='search': raise LDAPUnavailable()
        p = urlsplit(cfg['ldap_url'])
        # System trust roots and hostname validation are mandatory; referrals are off.
        self.server = Server(p.hostname, port=p.port or 636, use_ssl=True,
                             tls=Tls(validate=ssl.CERT_REQUIRED, sni=p.hostname), get_info=NONE, connect_timeout=LDAP_CONNECT_TIMEOUT)
        self.cfg, self.password = cfg, password

    def connect(self, dn, password, user=False):
        from ldap3 import Connection, SIMPLE
        from ldap3.core.exceptions import LDAPInvalidCredentialsResult
        conn = Connection(self.server, user=dn, password=password, authentication=SIMPLE,
                          auto_referrals=False, receive_timeout=LDAP_READ_TIMEOUT, read_only=True,
                          check_names=False, raise_exceptions=True)
        try:
            if not conn.bind():
                if user: raise LDAPCredentialsError()
                raise LDAPUnavailable()
            return conn
        except LDAPInvalidCredentialsResult:
            conn.unbind()
            if user: raise LDAPCredentialsError() from None
            raise LDAPUnavailable() from None
        except Exception:
            conn.unbind()
            raise

    def test(self):
        from ldap3 import BASE
        conn = None
        if self.cfg['ldap_auth_mode']=='direct':
            try:
                import socket
                context=ssl.create_default_context()
                with socket.create_connection((self.server.host,self.server.port),timeout=LDAP_CONNECT_TIMEOUT) as raw:
                    with context.wrap_socket(raw,server_hostname=self.server.host): pass
                return
            except Exception: raise LDAPUnavailable() from None
        try:
            conn = self.connect(self.cfg['ldap_bind_dn'], self.password)
            conn.search(self.cfg['ldap_base'], '(objectClass=*)', search_scope=BASE,
                        attributes=['objectClass'], size_limit=1, time_limit=LDAP_SEARCH_TIMEOUT)
            if len([r for r in conn.response if r['type'] == 'searchResEntry']) != 1:
                raise LDAPUnavailable()
        except Exception: raise LDAPUnavailable() from None
        finally:
            if conn: conn.unbind()

    def check_status(self, attributes):
        if not self.cfg['ldap_status_check']: return
        values = {key.lower(): value for key, value in attributes.items()}.get(self.cfg['ldap_status_attribute'].lower(), [])
        if not isinstance(values, (list, tuple)): values = [values]
        if len(values) != 1 or values[0] is None: raise LDAPAccessDenied()
        value = values[0].decode('utf-8') if isinstance(values[0], bytes) else str(values[0])
        if value != self.cfg['ldap_status_allowed_value']: raise LDAPAccessDenied()

    def authenticate(self, identifier, password):
        from ldap3 import SUBTREE
        from ldap3.utils.conv import escape_filter_chars
        from ldap3.core.exceptions import LDAPSizeLimitExceededResult
        from local_auth import email_key
        if not identifier or not password or len(identifier) > 254 or len(password) > 1024:
            raise LDAPCredentialsError()
        cfg = self.cfg
        if cfg['ldap_auth_mode']=='direct':
            from ldap3.utils.dn import escape_rdn
            from local_auth import username_key
            try: username=username_key(identifier)
            except ValueError: raise LDAPCredentialsError() from None
            conn=None
            try:
                dn=cfg['ldap_user_dn'].replace('{username}',escape_rdn(identifier))
                conn=self.connect(dn,password,user=True)
                if cfg['ldap_status_check']:
                    from ldap3 import BASE
                    conn.search(dn, '(objectClass=*)', search_scope=BASE,
                                attributes=[cfg['ldap_status_attribute']], size_limit=1, time_limit=LDAP_SEARCH_TIMEOUT)
                    entries=[r for r in conn.response if r['type']=='searchResEntry']
                    if len(entries)!=1: raise LDAPAccessDenied()
                    self.check_status(entries[0].get('attributes', {}))
                return dict(subject='username:'+username,username=username,email='',name=identifier)
            except LDAPCredentialsError: raise
            except Exception: raise LDAPUnavailable() from None
            finally:
                if conn: conn.unbind()
        escaped = escape_filter_chars(identifier)
        condition = f"(&(objectClass=inetOrgPerson)(|({cfg['ldap_username_attribute']}={escaped})({cfg['ldap_email_attribute']}={escaped})))"
        conn = user = None
        try:
            conn = self.connect(cfg['ldap_bind_dn'], self.password)
            attributes={cfg[k] for k in ('ldap_username_attribute', 'ldap_email_attribute', 'ldap_name_attribute', 'ldap_identity_attribute')}
            if cfg['ldap_status_check']: attributes.add(cfg['ldap_status_attribute'])
            conn.search(cfg['ldap_base'], condition, search_scope=SUBTREE,
                        attributes=list(attributes),
                        size_limit=2, time_limit=LDAP_SEARCH_TIMEOUT)
            entries = [r for r in conn.response if r['type'] == 'searchResEntry']
            if len(entries) != 1: raise LDAPCredentialsError()
            entry = entries[0]
            attrs = {k.lower(): v for k, v in entry['attributes'].items()}
            def single(key):
                value = attrs.get(cfg[key].lower(), [])
                if not isinstance(value, (list, tuple)): value = [value]
                if len(value) != 1: return ''
                v = value[0]
                return v.decode('utf-8') if isinstance(v, bytes) else str(v)
            try: email = email_key(single('ldap_email_attribute'))
            except ValueError:
                if cfg['ldap_match_by']=='email': raise LDAPCredentialsError() from None
                email=''
            from local_auth import username_key
            username=single('ldap_username_attribute')
            if cfg['ldap_match_by']=='username':
                try: username=username_key(username)
                except ValueError: raise LDAPCredentialsError() from None
            subject = single('ldap_identity_attribute').strip()
            if not subject or len(subject) > 255 or any(ord(c) < 32 for c in subject):
                raise LDAPCredentialsError()
            # Never bind anonymously or fall back to the lookup/local password.
            if not entry.get('dn'): raise LDAPCredentialsError()
            user = self.connect(entry['dn'], password, user=True)
            self.check_status(entry.get('attributes', {}))
            return dict(subject=subject, username=username, email=email, name=(single('ldap_name_attribute') or single('ldap_username_attribute') or email)[:255])
        except LDAPAccessDenied: raise
        except (LDAPCredentialsError, LDAPSizeLimitExceededResult): raise LDAPCredentialsError() from None
        except Exception: raise LDAPUnavailable() from None
        finally:
            if user: user.unbind()
            if conn: conn.unbind()


def register_ldap(app, auth):
    @app.route('/auth/ldap', methods=['GET', 'POST'])
    def ldap_signin():
        cfg = auth.settings()
        if not cfg['ldap_enabled']: abort(403)
        if request.method == 'GET': return auth.page(ldap=True)
        auth.form_check()
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')
        if not identifier or len(identifier) > 254 or not password or len(password) > 1024:
            return auth.page(ldap=True, error='Username/email or password is incorrect.', status=401)
        key = 'ldap:' + identifier.lower(); ipkey = 'ldap-ip:' + (request.remote_addr or 'unknown')
        now = int(time.time())
        with auth.database() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('DELETE FROM auth_attempts WHERE until<?', (now,))
            for bucket in (key, ipkey):
                row = db.execute('SELECT failures FROM auth_attempts WHERE key=?', (bucket,)).fetchone()
                if row and row['failures'] >= (40 if bucket == ipkey else 10):
                    return auth.page(ldap=True, error='Too many attempts. Try again in 15 minutes.', status=429)
                db.execute('INSERT INTO auth_attempts VALUES(?,1,?) ON CONFLICT(key) DO UPDATE SET failures=failures+1', (bucket, now+900))
        try: account = Directory(cfg, auth.ldap_password()).authenticate(identifier, password)
        except LDAPAccessDenied:
            return auth.page(ldap=True, error='User access denied.', status=401)
        except LDAPCredentialsError:
            return auth.page(ldap=True, error='Username/email or password is incorrect.', status=401)
        except LDAPUnavailable:
            return auth.page(ldap=True, error='Organization sign-in is unavailable. Try again later or choose another sign-in method.', status=503)
        from local_auth import SUPER_EMAIL, audit
        token, csrf = secrets.token_urlsafe(48), secrets.token_urlsafe(32)
        with auth.database() as db:
            db.execute('BEGIN IMMEDIATE')
            if db.execute('SELECT revision FROM auth_settings WHERE id=1').fetchone()[0] != cfg['revision']: abort(409)
            # Directory login can never create or acquire the protected account.
            if account['email'] == SUPER_EMAIL: abort(403)
            authority = cfg['ldap_url'].rstrip('/').lower() + '|' + cfg['ldap_base'].lower()
            linked = db.execute('SELECT user_id FROM ldap_identities WHERE authority=? AND subject=?', (authority, account['subject'])).fetchone()
            username=account.get('username','').lower()
            if cfg['ldap_match_by']=='username':
                if username=='admin': abort(403)
                matched=db.execute('SELECT user_id AS id FROM platform_usernames WHERE username=?',(username,)).fetchone()
            else:
                matched = db.execute('SELECT id FROM users WHERE lower(trim(email))=?', (account['email'],)).fetchone()
            if linked:
                uid = linked['user_id']
                if matched and matched['id'] != uid: abort(409)
            else: uid = matched['id'] if matched else 'ldap:' + secrets.token_hex(16)
            if auth.is_super(uid, db): abort(403)
            if cfg['ldap_match_by']=='username':
                if not db.execute('SELECT 1 FROM users WHERE id=?',(uid,)).fetchone():
                    db.execute('INSERT INTO users VALUES(?,?,?)',(uid,account['name'],''))
                db.execute('INSERT OR IGNORE INTO platform_usernames VALUES(?,?)',(username,uid))
                owner=db.execute('SELECT user_id FROM platform_usernames WHERE username=?',(username,)).fetchone()
                if owner['user_id']!=uid: abort(409)
            else:
                db.execute('INSERT INTO users VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,email=excluded.email', (uid, account['name'], account['email']))
            if not linked:
                db.execute('INSERT INTO ldap_identities VALUES(?,?,?)', (authority, account['subject'], uid))
                audit(db, uid, uid, 'ldap-identity-linked')
            db.execute('DELETE FROM auth_attempts WHERE key=?', (key,))
            db.execute('DELETE FROM sessions WHERE token=?', (hashlib.sha256(request.cookies.get(auth.cookie, '').encode()).hexdigest(),))
            db.execute('INSERT INTO sessions VALUES(?,?,?,?)', (hashlib.sha256(token.encode()).hexdigest(), uid, csrf, now+auth.ttl))
        response = redirect('/blocks/', code=303)
        response.set_cookie(auth.cookie, token, secure=True, httponly=True, samesite='Lax', path='/', max_age=auth.ttl)
        return response

    @app.post('/api/superadmin/ldap/test')
    def ldap_test():
        auth.require_super(True)
        data = request.get_json()
        if not isinstance(data, dict): abort(400)
        data = dict(data); secret = data.pop('ldap_bind_password', '')
        clear_secret = data.pop('ldap_clear_bind_password', False)
        if type(clear_secret) is not bool: return jsonify(error='Invalid lookup password reset switch.'), 400
        try:
            auth.validate_ldap_password(secret)
            cfg = auth.validate_settings(data)
        except ValueError as exc: return jsonify(error=str(exc)), 400
        try: Directory(cfg, secret or ('' if clear_secret else auth.ldap_password())).test()
        except LDAPUnavailable: return jsonify(error='LDAP connection, certificate, lookup credentials or search base could not be verified.'), 502
        return jsonify(ok=True, message='TLS connection verified. Direct-bind credentials are checked when a user signs in.' if cfg['ldap_auth_mode']=='direct' else 'Encrypted LDAP connection, lookup account and search base verified.')
