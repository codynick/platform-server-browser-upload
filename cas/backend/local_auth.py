"""Local credentials and per-installation authentication policy.

Existing CAS user IDs remain stable. Email joins login methods, never privileges.
"""
import json
import re
import secrets
import sqlite3
import time
from urllib.parse import urlsplit
from flask import request, jsonify, abort, redirect, render_template_string
from werkzeug.security import generate_password_hash, check_password_hash

SUPER_EMAIL = 'info@codynick.com'
FORM_COOKIE = '__Host-codynick_form'
from ldap_auth import LDAP_DEFAULTS, validate_ldap, register_ldap


def email_key(value):
    if not isinstance(value, str): raise ValueError('Email is required.')
    value = value.strip().lower()
    if len(value) > 254 or not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', value):
        raise ValueError('Enter a valid email address.')
    return value


def username_key(value):
    if not isinstance(value, str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{2,63}', value):
        raise ValueError('Username must be 3–64 letters, numbers, dots, underscores or hyphens.')
    return value.lower()


def password_hash(value):
    if not isinstance(value, str) or not 12 <= len(value) <= 256:
        raise ValueError('Use a password of 12–256 characters.')
    return generate_password_hash(value, method='scrypt')


def initialize(db, defaults):
    # Serialize checks and migration across workers. No ambiguous accounts are merged.
    db.execute('BEGIN IMMEDIATE')
    duplicates = db.execute("SELECT lower(trim(email)) FROM users WHERE trim(coalesce(email,''))<>'' GROUP BY lower(trim(email)) HAVING count(*)>1").fetchall()
    if duplicates:
        raise ValueError('Duplicate existing account emails. Resolve them before installing authentication: ' + ', '.join(r[0] for r in duplicates))
    statements = [
        'CREATE TABLE IF NOT EXISTS auth_settings(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,revision INTEGER NOT NULL)',
        'CREATE TABLE IF NOT EXISTS local_credentials(user_id TEXT PRIMARY KEY,username TEXT UNIQUE NOT NULL,password_hash TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS auth_meta(key TEXT PRIMARY KEY,value TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS cas_identities(authority TEXT NOT NULL,subject TEXT NOT NULL,user_id TEXT NOT NULL,PRIMARY KEY(authority,subject))',
        'CREATE TABLE IF NOT EXISTS platform_usernames(username TEXT PRIMARY KEY,user_id TEXT UNIQUE NOT NULL)',
        'CREATE TABLE IF NOT EXISTS ldap_identities(authority TEXT NOT NULL,subject TEXT NOT NULL,user_id TEXT NOT NULL,PRIMARY KEY(authority,subject))',
        'CREATE TABLE IF NOT EXISTS auth_secrets(name TEXT PRIMARY KEY,value TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS cas_pending(browser TEXT PRIMARY KEY,body TEXT NOT NULL)',
        'CREATE TABLE IF NOT EXISTS auth_attempts(key TEXT PRIMARY KEY,failures INTEGER NOT NULL,until INTEGER NOT NULL)',
        'CREATE TABLE IF NOT EXISTS account_bypass(user_id TEXT PRIMARY KEY,bypass INTEGER NOT NULL DEFAULT 0)',
        "CREATE UNIQUE INDEX IF NOT EXISTS users_unique_email ON users(lower(trim(email))) WHERE trim(coalesce(email,''))<>''",
    ]
    for statement in statements: db.execute(statement)
    db.execute('INSERT OR IGNORE INTO platform_usernames SELECT username,user_id FROM local_credentials')
    db.execute('INSERT OR IGNORE INTO auth_settings VALUES(1,?,1)', (json.dumps(defaults),))
    if not db.execute("SELECT 1 FROM auth_meta WHERE key='cas_seeded'").fetchone():
        db.execute('INSERT OR IGNORE INTO cas_identities SELECT ?,id,id FROM users', (defaults['cas_base_url'],))
        db.execute("INSERT INTO auth_meta VALUES('cas_seeded','1')")


def move_user(db, old, new):
    """Rename internal identity, including every owned resource and access reservation."""
    refs = {'users': ['id'], 'sessions': ['user_id'], 'login_confirmations': ['user_id'],
            'projects': ['owner'], 'account_access': ['user_id'], 'account_overrides': ['user_id'],
            'account_cooldowns': ['user_id'], 'run_limits': ['user_id'], 'run_cooldowns': ['user_id'],
            'published_shares': ['owner'], 'example_package_revisions': ['actor'],
            'access_audit': ['actor', 'target'], 'cas_identities': ['user_id'],
            'platform_usernames': ['user_id'], 'ldap_identities': ['user_id'], 'local_credentials': ['user_id'], 'account_bypass': ['user_id']}
    for table, columns in refs.items():
        if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name=?", (table,)).fetchone(): continue
        for column in columns:
            db.execute(f'UPDATE "{table}" SET "{column}"=? WHERE "{column}"=?', (new, old))


def provision_superadmin(db, password):
    hashed = password_hash(password)
    db.execute('BEGIN IMMEDIATE')
    existing = db.execute("SELECT value FROM auth_meta WHERE key='superadmin'").fetchone()
    if not existing:
        matched = db.execute('SELECT id FROM users WHERE lower(trim(email))=?', (SUPER_EMAIL,)).fetchone()
        old = matched['id'] if matched else None
        # Preserve an unrelated legacy principal "1", including reserved roles.
        if old != '1':
            occupied = any(db.execute(f'SELECT 1 FROM {table} WHERE {column}=?', ('1',)).fetchone()
                           for table, column in [('users', 'id'), ('account_access', 'user_id')])
            if occupied: move_user(db, '1', 'legacy:' + secrets.token_hex(16))
            if old: move_user(db, old, '1')
            else: db.execute('INSERT INTO users VALUES(?,?,?)', ('1', 'Superadmin', SUPER_EMAIL))
        conflict = db.execute("SELECT user_id FROM local_credentials WHERE username='admin'").fetchone()
        if conflict and conflict['user_id'] != '1': raise ValueError('Username admin is already assigned to another account.')
        db.execute("INSERT INTO auth_meta VALUES('superadmin','1')")
    db.execute("INSERT INTO local_credentials VALUES('1','admin',?) ON CONFLICT(user_id) DO UPDATE SET username='admin',password_hash=excluded.password_hash", (hashed,))
    db.execute("INSERT INTO account_access(user_id,role) VALUES('1','admin') ON CONFLICT(user_id) DO UPDATE SET role='admin'")
    db.execute("DELETE FROM sessions WHERE user_id='1'")
    db.execute("DELETE FROM login_confirmations WHERE user_id='1'")
    audit(db, 'server-console', '1', 'superadmin-password-reset')


def audit(db, actor, target, action):
    db.execute('INSERT INTO access_audit(actor,target,at,before_json,after_json) VALUES(?,?,?,?,?)',
               (actor, target, int(time.time()), '{}', json.dumps({'action': action})))


class Authentication:
    def __init__(self, app, database, authenticated, identity, admin_user, origin, cookie, ttl, defaults):
        self.database, self.authenticated, self.identity = database, authenticated, identity
        self.defaults = {**LDAP_DEFAULTS, **defaults}
        self.origin, self.cookie, self.ttl = origin, cookie, ttl
        with database() as db: initialize(db, defaults)
        with database() as db:
            db.execute('CREATE TABLE IF NOT EXISTS feature_settings(id INTEGER PRIMARY KEY CHECK(id=1),body TEXT NOT NULL,revision INTEGER NOT NULL)')
            db.execute("INSERT OR IGNORE INTO feature_settings VALUES(1,?,1)", (json.dumps({'ai_visible': True}),))

        def feature_settings():
            with database() as db:
                row = db.execute('SELECT body,revision FROM feature_settings WHERE id=1').fetchone()
            return dict(features={'ai_visible': True, **json.loads(row['body'])}, revision=row['revision'])

        @app.get('/api/features')
        def public_features():
            response = jsonify(feature_settings())
            response.headers['Cache-Control'] = 'no-store'
            return response

        @app.get('/api/superadmin/features')
        def read_features():
            self.require_super()
            return jsonify(feature_settings())

        @app.put('/api/superadmin/features')
        def write_features():
            actor = self.require_super(True)
            data = request.get_json()
            if (not isinstance(data, dict) or set(data) != {'features', 'revision'}
                    or not isinstance(data['features'], dict) or set(data['features']) != {'ai_visible'}
                    or type(data['features']['ai_visible']) is not bool or type(data['revision']) is not int):
                return jsonify(error='Invalid feature settings.'), 400
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                updated = db.execute('UPDATE feature_settings SET body=?,revision=revision+1 WHERE id=1 AND revision=?',
                                     (json.dumps(data['features']), data['revision']))
                if not updated.rowcount: abort(409)
                audit(db, actor['user_id'], '_features', 'feature-settings-change')
            return jsonify(feature_settings())

        register_ldap(app, self)
        self.dummy = generate_password_hash(secrets.token_urlsafe(32))

        @app.get('/auth/login')
        def login_page(): return self.page()

        @app.route('/superadmin/sign-in', methods=['GET', 'POST'])
        def recovery():
            return self.signin(True) if request.method == 'POST' else self.page(True)

        @app.post('/auth/direct')
        def direct(): return self.signin(False)

        @app.get('/auth/password')
        def password_page():
            authenticated()
            return self.page(password=True)

        @app.post('/auth/password')
        def change_password():
            user = authenticated()
            self.form_check()
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                row = db.execute('SELECT * FROM local_credentials WHERE user_id=?', (user['user_id'],)).fetchone()
                if not row or not check_password_hash(row['password_hash'], request.form.get('current', '')[:256]):
                    return self.page(password=True, error='Current password is incorrect.', status=400)
                if request.form.get('password') != request.form.get('confirm'):
                    return self.page(password=True, error='New passwords do not match.', status=400)
                try: hashed = password_hash(request.form.get('password'))
                except ValueError as exc: return self.page(password=True, error=str(exc), status=400)
                db.execute('UPDATE local_credentials SET password_hash=? WHERE user_id=?', (hashed, user['user_id']))
                self.revoke(db, user['user_id'])
                audit(db, user['user_id'], user['user_id'], 'own-password-change')
            return redirect('/superadmin/sign-in' if self.is_super(user['user_id']) else '/auth/login', code=303)

        @app.get('/api/superadmin/authentication')
        def read_settings():
            self.require_super()
            return jsonify(settings=self.settings())

        @app.get('/api/superadmin/authentication/defaults')
        def read_defaults():
            self.require_super()
            return jsonify(settings={**self.defaults, 'revision': self.settings()['revision'],
                                     'ldap_password_configured': False})

        @app.put('/api/superadmin/authentication')
        def write_settings():
            actor = self.require_super(True); data = request.get_json()
            if not isinstance(data, dict): abort(400)
            data = dict(data); secret = data.pop('ldap_bind_password', '')
            clear_secret = data.pop('ldap_clear_bind_password', False)
            if type(clear_secret) is not bool: return jsonify(error='Invalid lookup password reset switch.'), 400
            try:
                self.validate_ldap_password(secret)
                validated = self.validate_settings(data)
            except ValueError as exc: return jsonify(error=str(exc)), 400
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                row = db.execute('SELECT revision FROM auth_settings WHERE id=1').fetchone()
                if type(data.get('revision')) is not int or data['revision'] != row['revision']: abort(409)
                if validated['ldap_enabled'] and validated['ldap_auth_mode']=='search' and not (secret or (not clear_secret and self.ldap_password(db))):
                    return jsonify(error='Enter the LDAP lookup-account password before enabling LDAP.'), 400
                if clear_secret: db.execute("DELETE FROM auth_secrets WHERE name='ldap_bind_password'")
                if secret: db.execute("INSERT INTO auth_secrets VALUES('ldap_bind_password',?) ON CONFLICT(name) DO UPDATE SET value=excluded.value", (secret,))
                db.execute('UPDATE auth_settings SET body=?,revision=revision+1 WHERE id=1', (json.dumps(validated),))
                # Invalidate in-flight CAS attempts when trust or enablement changes.
                db.execute('DELETE FROM logins'); db.execute('DELETE FROM cas_pending')
                db.execute('DELETE FROM login_confirmations')
                audit(db, actor['user_id'], '_authentication', 'authentication-settings-change')
            return jsonify(settings=self.settings())

        @app.post('/api/admin/local-users')
        def create_local():
            actor = admin_user(True); data = request.get_json()
            if not isinstance(data, dict): abort(400)
            try:
                email = email_key(data.get('email')); username = username_key(data.get('username'))
                hashed = password_hash(data.get('password'))
                name = data.get('name', '').strip()
                if not name or len(name) > 255: raise ValueError('Enter a name of up to 255 characters.')
            except (ValueError, AttributeError) as exc: return jsonify(error=str(exc)), 400
            if username == 'admin' or email == SUPER_EMAIL: abort(403)
            try:
                with database() as db:
                    db.execute('BEGIN IMMEDIATE')
                    row = db.execute('SELECT id FROM users WHERE lower(trim(email))=?', (email,)).fetchone()
                    named=db.execute('SELECT user_id FROM platform_usernames WHERE username=?',(username,)).fetchone()
                    if named:
                        if row and named['user_id']!=row['id']: return jsonify(error='Username and email belong to different accounts.'),409
                        if not row:
                            row=db.execute('SELECT id,email FROM users WHERE id=?',(named['user_id'],)).fetchone()
                            if row['email']: return jsonify(error='Use the existing account email.'),409
                            db.execute('UPDATE users SET email=? WHERE id=?',(email,row['id']))
                    uid = row['id'] if row else 'local:' + secrets.token_hex(16)
                    if self.is_super(uid, db): abort(403)
                    if db.execute('SELECT 1 FROM local_credentials WHERE user_id=?', (uid,)).fetchone():
                        return jsonify(error='Local access already exists. Select the account and reset its password.'), 409
                    if not row: db.execute('INSERT INTO users VALUES(?,?,?)', (uid, name, email))
                    db.execute('INSERT INTO local_credentials VALUES(?,?,?)', (uid, username, hashed))
                    db.execute('INSERT OR IGNORE INTO platform_usernames VALUES(?,?)',(username,uid))
                    audit(db, actor['user_id'], uid, 'local-access-created')
            except sqlite3.IntegrityError: return jsonify(error='Username or email already exists.'), 409
            return jsonify(id=uid, linked_existing=bool(row)), 201

        @app.post('/api/admin/users/<path:uid>/password')
        def reset_password(uid):
            actor = admin_user(True)
            if self.is_super(uid): abort(403)
            data = request.get_json()
            if not isinstance(data, dict): abort(400)
            try: hashed = password_hash(data.get('password'))
            except ValueError as exc: return jsonify(error=str(exc)), 400
            with database() as db:
                db.execute('BEGIN IMMEDIATE')
                if not db.execute('UPDATE local_credentials SET password_hash=? WHERE user_id=?', (hashed, uid)).rowcount:
                    return jsonify(error='This account has no local credentials. Create local access using its email first.'), 404
                self.revoke(db, uid)
                audit(db, actor['user_id'], uid, 'admin-password-reset')
            return jsonify(ok=True)

    def settings(self):
        with self.database() as db: row = db.execute('SELECT * FROM auth_settings WHERE id=1').fetchone()
        return {**LDAP_DEFAULTS, **{'cas_label': 'CodyNick ID'}, **json.loads(row['body']), 'revision': row['revision'], 'ldap_password_configured': bool(self.ldap_password())}

    @staticmethod
    def validate_ldap_password(value):
        if not isinstance(value, str) or len(value) > 4096 or '\x00' in value:
            raise ValueError('Invalid LDAP lookup password.')

    def ldap_password(self, db=None):
        if db is None:
            with self.database() as con: return self.ldap_password(con)
        row = db.execute("SELECT value FROM auth_secrets WHERE name='ldap_bind_password'").fetchone()
        return row['value'] if row else ''

    def validate_settings(self, data):
        data = dict(data)
        data.pop('ldap_password_configured', None)
        keys = {'cas_label', 'direct_enabled', 'cas_enabled', 'cas_base_url', 'cas_validate_url', 'cas_logout_url', 'cas_id_attribute', 'cas_name_attribute', 'cas_email_attribute'}
        keys |= set(LDAP_DEFAULTS)
        if set(data) != keys | {'revision'}: raise ValueError('Unexpected authentication fields.')
        if not isinstance(data['cas_label'], str) or not 1 <= len(data['cas_label'].strip()) <= 80 or any(ord(c) < 32 for c in data['cas_label']):
            raise ValueError('CAS display label must be 1–80 characters.')
        data = dict(data, cas_label=data['cas_label'].strip())
        for key in ('direct_enabled', 'cas_enabled'):
            if type(data[key]) is not bool: raise ValueError('Login switches must be true or false.')
        for key in ('cas_base_url', 'cas_validate_url', 'cas_logout_url'):
            if not isinstance(data[key], str) or len(data[key]) > 2048: raise ValueError('Invalid CAS URL.')
            p = urlsplit(data[key])
            if p.scheme != 'https' or not p.hostname or p.username or p.password or p.fragment or (p.query and key != 'cas_logout_url'):
                raise ValueError('CAS URLs must use HTTPS without credentials or fragments.')
        for key in ('cas_id_attribute', 'cas_name_attribute', 'cas_email_attribute'):
            if not isinstance(data[key], str) or not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.-]{0,127}', data[key]):
                raise ValueError('Invalid CAS attribute name.')
        validate_ldap(data)
        return {key: data[key].rstrip('/') if key.endswith('_url') else data[key] for key in keys}

    def is_super(self, uid, db=None):
        if uid != '1': return False
        if db is None:
            with self.database() as con: return self.is_super(uid, con)
        return bool(db.execute("SELECT 1 FROM auth_meta WHERE key='superadmin' AND value='1'").fetchone())

    def require_super(self, write=False):
        user = self.authenticated(write)
        if not self.is_super(user['user_id']): abort(403)
        return user

    def form_check(self):
        token = request.cookies.get(FORM_COOKIE, '')
        if request.headers.get('Origin') != self.origin or not token or not secrets.compare_digest(token, request.form.get('csrf', '')):
            abort(403)

    def page(self, recovery=False, password=False, error='', status=200, ldap=False):
        token = secrets.token_urlsafe(32)
        from flask import make_response
        response = make_response(render_template_string(LOGIN, settings=self.settings(), recovery=recovery,
                                 password=password, ldap=ldap, csrf=token, error=error), status)
        response.set_cookie(FORM_COOKIE, token, secure=True, httponly=True, samesite='Strict', path='/', max_age=900)
        response.headers['Content-Security-Policy'] = "default-src 'none'; img-src 'self'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"
        return response

    def revoke(self, db, uid):
        db.execute('DELETE FROM sessions WHERE user_id=?', (uid,))
        db.execute('DELETE FROM login_confirmations WHERE user_id=?', (uid,))

    def signin(self, recovery):
        self.form_check()
        if not recovery and not self.settings()['direct_enabled']: abort(403)
        identifier = request.form.get('identifier', '').strip().lower()[:254]
        password = request.form.get('password', '')
        # Persistent throttling shared by all workers; distinct recovery bucket.
        key = ('recovery:' if recovery else 'direct:') + identifier
        now = int(time.time())
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            db.execute('DELETE FROM auth_attempts WHERE until<?', (now,))
            ipkey = 'ip:' + request.remote_addr
            for bucket in (key, ipkey):
                row = db.execute('SELECT * FROM auth_attempts WHERE key=?', (bucket,)).fetchone()
                if row and row['failures'] >= (40 if bucket == ipkey else 10):
                    return self.page(recovery, error='Too many attempts. Try again in 15 minutes.', status=429)
            # Count before expensive verification to bound concurrent attempts.
            for bucket in (key, ipkey):
                db.execute('INSERT INTO auth_attempts VALUES(?,1,?) ON CONFLICT(key) DO UPDATE SET failures=failures+1', (bucket, now + 900))
            row = db.execute('SELECT c.* FROM local_credentials c JOIN users u ON u.id=c.user_id WHERE c.username=? OR lower(trim(u.email))=?', (identifier, identifier)).fetchone()
        hashed = row['password_hash'] if row else self.dummy
        ok = len(password) <= 256 and check_password_hash(hashed, password)
        if not ok or not row or (recovery and not self.is_super(row['user_id'])):
            return self.page(recovery, error='Username/email or password is incorrect.', status=401)
        token, csrf = secrets.token_urlsafe(48), secrets.token_urlsafe(32)
        with self.database() as db:
            db.execute('BEGIN IMMEDIATE')
            current = db.execute('SELECT password_hash FROM local_credentials WHERE user_id=?', (row['user_id'],)).fetchone()
            if not current or current['password_hash'] != hashed: abort(409)
            db.execute('DELETE FROM auth_attempts WHERE key=?', (key,))
            db.execute('DELETE FROM sessions WHERE token=?', (__import__('hashlib').sha256(request.cookies.get(self.cookie, '').encode()).hexdigest(),))
            db.execute('INSERT INTO sessions VALUES(?,?,?,?)', (__import__('hashlib').sha256(token.encode()).hexdigest(), row['user_id'], csrf, now + self.ttl))
        response = redirect('/admin/superadmin.html' if recovery else '/blocks/', code=303)
        response.set_cookie(self.cookie, token, secure=True, httponly=True, samesite='Lax', path='/', max_age=self.ttl)
        return response

    def cas_account(self, db, cfg, subject, name, email):
        try: email = email_key(email)
        except ValueError: abort(502, description='CAS must supply a unique email address.')
        authority = cfg['cas_base_url']
        linked = db.execute('SELECT user_id FROM cas_identities WHERE authority=? AND subject=?', (authority, subject)).fetchone()
        matched = db.execute('SELECT id FROM users WHERE lower(trim(email))=?', (email,)).fetchone()
        if linked:
            uid = linked['user_id']
            # Changed directory email must never transfer another user's projects.
            if matched and matched['id'] != uid: abort(409)
            if self.is_super(uid, db) and email != SUPER_EMAIL: abort(403)
        elif matched:
            uid = matched['id']
            if self.is_super(uid, db): abort(403)
        else:
            uid = subject
            if uid == '1' or db.execute('SELECT 1 FROM users WHERE id=?', (uid,)).fetchone():
                uid = 'cas:' + secrets.token_hex(16)
        db.execute('INSERT INTO users VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET name=excluded.name,email=excluded.email', (uid, name, email))
        db.execute('INSERT OR IGNORE INTO cas_identities VALUES(?,?,?)', (authority, subject, uid))
        return uid


LOGIN = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="referrer" content="same-origin"><title>CodyNick sign in</title>
<style>
*{box-sizing:border-box}body{font:16px/1.5 system-ui,-apple-system,"Segoe UI",sans-serif;background:radial-gradient(ellipse at 15% 0%,#e5f7ff,transparent 55%),radial-gradient(ellipse at 100% 100%,#f2eaff,transparent 55%),#f5f7fc;color:#192d42;margin:0;min-height:100vh;padding:48px 20px}main{max-width:460px;margin:2vh auto;padding:36px;background:white;border:1px solid #dce5ef;border-radius:22px;box-shadow:0 18px 60px #253b5a12}.brand{display:block;text-align:center;margin:0 auto 28px}.brand img{display:block;width:100%;max-width:330px;height:auto;margin:auto}h1{font-size:25px;line-height:1.25;letter-spacing:-.5px;margin:0 0 24px;text-align:center}label{display:grid;gap:8px;margin:18px 0;font-size:14px;font-weight:650}input,button,a.button{font:inherit;padding:13px 15px;border:1px solid #b2c2d2;border-radius:10px}input{width:100%;min-width:0;color:#192d42;background:#fbfcff}input:focus-visible,button:focus-visible,a:focus-visible{outline:3px solid #9bdcff;outline-offset:3px}button,a.button{display:block;background:#126681;color:white;text-align:center;font-weight:650;text-decoration:none;cursor:pointer;transition:background .15s}button:hover,a.button:hover{background:#0b536a}a.button{background:#f4f9fc;color:#135c79;border-color:#b4d5e4}a.button:hover{background:#e7f4fb}button{width:100%;margin-top:24px}.error{color:#a12620;background:#fff1ee;border-radius:10px;padding:12px}a{color:#175da6}hr{border:0;border-top:1px solid #e2e9f1;margin:28px 0}main>p:last-child{text-align:center;font-size:14px;margin:26px 0 0}@media(max-width:480px){body{padding:24px 14px}main{padding:28px 22px;border-radius:18px}.brand{margin-bottom:24px}h1{font-size:23px}}
</style>
<main><a class="brand" href="/" aria-label="CodyNick home"><img src="/assets/codynick-logo.png" alt="CodyNick — Bridging Ideation to Creation" width="474" height="150"></a><h1>{{ 'Change password' if password else 'Superadmin sign in' if recovery else settings.ldap_label if ldap else 'Sign in to CodyNick' }}</h1>
{% if error %}<p class="error" role="alert">{{ error }}</p>{% endif %}
{% if password or recovery or ldap or settings.direct_enabled %}<form method="post" action="{{ '/auth/password' if password else '/superadmin/sign-in' if recovery else '/auth/ldap' if ldap else '/auth/direct' }}">
<input type="hidden" name="csrf" value="{{ csrf }}">
{% if password %}<label>Current password<input type="password" name="current" autocomplete="current-password" required></label>{% else %}<label>{{ 'Username' if ldap and settings.ldap_auth_mode=='direct' else 'Username or email' }}<input name="identifier" autocomplete="username" maxlength="254" required></label>{% endif %}
<label>{{ 'New password' if password else 'Password' }}<input type="password" name="password" autocomplete="{{ 'new-password' if password else 'current-password' }}" maxlength="{{ 1024 if ldap else 256 }}" {% if password %}minlength="12"{% endif %} required></label>
{% if password %}<label>Confirm new password<input type="password" name="confirm" autocomplete="new-password" minlength="12" maxlength="256" required></label>{% endif %}
<button>{{ 'Change password' if password else 'Sign in' }}</button></form>{% endif %}
{% if not password and not recovery and not ldap and settings.cas_enabled %}<hr><a class="button" href="/auth/cas">Sign in with {{ settings.cas_label }}</a>{% endif %}
{% if not password and not recovery and not ldap and settings.ldap_enabled %}<hr><a class="button" href="/auth/ldap">Sign in with {{ settings.ldap_label }}</a>{% endif %}
{% if ldap %}<p><a href="/auth/login">Other sign-in methods</a></p>{% endif %}
{% if not password and not recovery and not ldap and not settings.ldap_enabled and not settings.cas_enabled and not settings.direct_enabled %}<p>Sign-in is currently disabled. Contact your administrator.</p>{% endif %}
<p><a href="/blocks/">Return to editor</a></p></main></html>'''
