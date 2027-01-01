"""CodyNick CAS account API. Run behind Apache on loopback only."""
import re, hashlib, json, os, secrets, sqlite3, time
from contextlib import contextmanager
from urllib.parse import urlencode, urlsplit
import requests
from defusedxml import ElementTree as ET
from flask import Flask, request, jsonify, redirect, render_template_string, abort, g

app = Flask(__name__)
app.logger.setLevel('INFO')
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024
ORIGIN = os.environ.get('PUBLIC_ORIGIN', 'https://code.codynick.com').rstrip('/')
CAS = os.environ.get('CAS_BASE_URL', 'https://id.codynick.com/cas').rstrip('/')
CAS_LOGOUT = os.environ.get('CAS_LOGOUT_URL', CAS + '/logout')
VALIDATE = os.environ.get('CAS_VALIDATE_URL', CAS + '/p3/serviceValidate')
ID_ATTR = os.environ.get('CAS_ID_ATTRIBUTE', '__principal__')
NAME_ATTR = os.environ.get('CAS_NAME_ATTRIBUTE', 'name')
EMAIL_ATTR = os.environ.get('CAS_EMAIL_ATTRIBUTE', 'email')
DB = os.environ.get('DATABASE', '/var/lib/codynick-cas/projects.sqlite3')
DEFAULT_RUN_SECONDS=int(os.environ.get('DEFAULT_RUN_SECONDS','60'))
DEFAULT_COOLDOWN_SECONDS=int(os.environ.get('DEFAULT_COOLDOWN_SECONDS','10'))
if not 1<=DEFAULT_RUN_SECONDS<=86400 or not 0<=DEFAULT_COOLDOWN_SECONDS<=86400:
    raise RuntimeError('Invalid default run/cooldown duration')
COOKIE = '__Host-codynick_session'
TTL = 8 * 3600
SERVICE_URL = ORIGIN + '/auth/callback'
CONFIRM_COOKIE = '__Host-codynick_confirm'
NS = {'cas': 'http://www.yale.edu/tp/cas'}
for url in (ORIGIN, CAS, VALIDATE, CAS_LOGOUT):
    if urlsplit(url).scheme != 'https' or not urlsplit(url).netloc:
        raise RuntimeError('Public and CAS URLs must use HTTPS')

def digest(token):
    return hashlib.sha256(token.encode()).hexdigest()

@contextmanager
def database():
    con = sqlite3.connect(DB, timeout=15)
    con.row_factory = sqlite3.Row
    try:
        yield con
        con.commit()
    finally:
        con.close()

def init_db():
    with database() as db:
        db.executescript('''
        PRAGMA journal_mode=WAL;
        CREATE TABLE IF NOT EXISTS journeys(uid TEXT PRIMARY KEY,body TEXT,revision INTEGER,updated INTEGER);
        CREATE TABLE IF NOT EXISTS journey_teachers(uid TEXT PRIMARY KEY);
        CREATE TABLE IF NOT EXISTS journey_roster(teacher TEXT,student TEXT,PRIMARY KEY(teacher,student));
        CREATE TABLE IF NOT EXISTS users(id TEXT PRIMARY KEY, name TEXT, email TEXT);
        CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id TEXT,csrf TEXT,expires INTEGER);
        CREATE TABLE IF NOT EXISTS logins(state TEXT PRIMARY KEY,browser TEXT,expires INTEGER);
        CREATE TABLE IF NOT EXISTS login_confirmations(token TEXT PRIMARY KEY,user_id TEXT,csrf TEXT,expires INTEGER);
        CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY,owner TEXT,title TEXT,body TEXT,revision INTEGER,created INTEGER,updated INTEGER);
        CREATE INDEX IF NOT EXISTS projects_owner ON projects(owner);
        ''')

@app.before_request
def request_clock():
    g.started=time.monotonic()

@app.after_request
def headers(response):
    elapsed=(time.monotonic()-g.started)*1000
    response.headers['Server-Timing']='app;dur=%.1f'%elapsed
    if request.path.startswith('/auth/') or elapsed>1000:
        app.logger.info('request path=%s status=%s elapsed_ms=%.1f',request.path,response.status_code,elapsed)

    response.headers['Cache-Control'] = 'no-store'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    # Preserve Origin on same-origin form posts; CAS ticket URLs stay private.
    response.headers['Referrer-Policy'] = 'same-origin' if request.path in {'/auth/login','/auth/direct','/auth/ldap','/auth/password','/auth/confirm','/superadmin/sign-in'} else 'no-referrer'
    return response

@app.errorhandler(Exception)
def error(exc):
    from werkzeug.exceptions import HTTPException
    code = exc.code if isinstance(exc, HTTPException) else 500
    # Never log tickets, request URLs, CAS bodies, or private project data.
    if request.path in ('/auth/confirm','/auth/complete'):
        return make_confirmation_page(error_message='Your sign-in could not be completed. The confirmation may have expired. Restart sign-in and continue with your verified account.', status=code)
    return jsonify(error={400:'Invalid request',401:'Sign in required',403:'Request rejected',404:'Project not found',409:'Project changed in another tab. Reload before saving.',413:'Project exceeds 2 MB',502:'CAS validation failed. Check server configuration or retry.'}.get(code, 'Server error')), code

def identity():
    token = request.cookies.get(COOKIE, '')
    with database() as db:
        row = db.execute('SELECT sessions.*,users.name,users.email FROM sessions JOIN users ON users.id=sessions.user_id WHERE token=? AND expires>?', (digest(token), time.time())).fetchone()
    return dict(row) if row else None

def authenticated(write=False):
    user = identity()
    if not user: abort(401)
    if write and (request.headers.get('Origin') != ORIGIN or not secrets.compare_digest(request.headers.get('X-CSRF-Token',''), user['csrf'])):
        abort(403)
    return user

@app.get('/api/me')
def me():
    user = identity()
    return jsonify(user={k:user[k] for k in ('user_id','name','email')} if user else None, csrf=user['csrf'] if user else None, access=access_for(user['user_id']) if user else None, superadmin=auth.is_super(user['user_id']) if user else False)

@app.get('/auth/cas')
def login():
    cfg=auth.settings()
    if not cfg['cas_enabled']: abort(403)
    state, browser = secrets.token_urlsafe(32), secrets.token_urlsafe(32)
    with database() as db:
        db.execute('DELETE FROM logins WHERE expires<? OR browser=?', (time.time(),digest(request.cookies.get('__Host-codynick_login',''))))
        db.execute('DELETE FROM login_confirmations WHERE expires<? OR token=?', (time.time(),digest(request.cookies.get(CONFIRM_COOKIE,''))))
        db.execute('DELETE FROM sessions WHERE expires<?', (time.time(),))
        db.execute('DELETE FROM cas_pending WHERE browser NOT IN (SELECT browser FROM logins)')
        db.execute('INSERT OR REPLACE INTO cas_pending VALUES(?,?)',(digest(browser),json.dumps(cfg)))
        db.execute('INSERT INTO logins VALUES(?,?,?)', (digest(state),digest(browser),int(time.time())+300))
    service = SERVICE_URL
    response = redirect(cfg['cas_base_url'] + '/login?' + urlencode({'service':service,'renew':'true'}))
    response.delete_cookie(CONFIRM_COOKIE,secure=True,httponly=True,samesite='Lax',path='/')
    response.set_cookie('__Host-codynick_login', browser, secure=True, httponly=True, samesite='Lax', max_age=300, path='/')
    return response

@app.get('/auth/callback')
def callback():
    if not auth.settings()['cas_enabled']: abort(403)
    tickets = request.args.getlist('ticket')
    ticket = tickets[0] if len(tickets)==1 else ''
    if set(request.args)-{'ticket'}: abort(400)
    browser = request.cookies.get('__Host-codynick_login','')
    if not browser or not ticket or len(ticket)>2048: abort(400)
    with database() as db:
        # DELETE RETURNING consumes login attempts atomically (SQLite >=3.35).
        pending = db.execute('DELETE FROM logins WHERE browser=? AND expires>? RETURNING state',(digest(browser),time.time())).fetchone()
        config_row=db.execute('DELETE FROM cas_pending WHERE browser=? RETURNING body',(digest(browser),)).fetchone()
    if not pending or not config_row: abort(403)
    cfg=json.loads(config_row['body'])
    service = SERVICE_URL
    try:
        r = requests.get(cfg['cas_validate_url'], params={'service':service,'ticket':ticket,'renew':'true'},timeout=(5,10),allow_redirects=False,stream=True)
        try:
            r.raise_for_status()
            if r.status_code != 200: raise ValueError('Unexpected CAS status')
            body = bytearray()
            for chunk in r.iter_content(8192):
                body.extend(chunk)
                if len(body)>262144: raise ValueError('CAS response too large')
        finally:
            r.close()
        success = ET.fromstring(body).find('cas:authenticationSuccess',NS)
        if success is None: raise ValueError('CAS rejected ticket')
        principal = success.findtext('cas:user',default='',namespaces=NS).strip()
        attrs = success.find('cas:attributes',NS)
        def attr(name):
            values = [node.text or '' for node in (attrs if attrs is not None else []) if node.tag.split('}')[-1]==name]
            return values[0].strip() if len(values)==1 else ''
        uid = principal if cfg['cas_id_attribute']=='__principal__' else attr(cfg['cas_id_attribute'])
        if not uid or len(uid)>255: raise ValueError('Missing stable ID')
        name, email = attr(cfg['cas_name_attribute'])[:255] or principal, attr(cfg['cas_email_attribute'])[:320]
    except Exception:
        abort(502)
    # With an exact CAS service URL, the callback cannot carry a unique state.
    # A pending browser cookie gates validation; explicit identity confirmation
    # prevents a substituted ticket from silently signing into another account.
    candidate, csrf = secrets.token_urlsafe(48), secrets.token_urlsafe(32)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if db.execute('SELECT revision FROM auth_settings WHERE id=1').fetchone()[0]!=cfg['revision']:abort(403)
        uid=auth.cas_account(db,cfg,uid,name,email)
        db.execute('DELETE FROM login_confirmations WHERE token=?',(digest(request.cookies.get(CONFIRM_COOKIE,'')),))
        db.execute('INSERT INTO login_confirmations VALUES(?,?,?,?)',(digest(candidate),uid,csrf,int(time.time())+120))
    response = redirect('/auth/confirm',code=303)
    response.delete_cookie('__Host-codynick_login',secure=True,httponly=True,samesite='Lax',path='/')
    response.set_cookie(CONFIRM_COOKIE,candidate,secure=True,httponly=True,samesite='Lax',max_age=120,path='/')
    return response

def confirmation():
    with database() as db:
        row=db.execute('SELECT login_confirmations.*,users.name,users.email FROM login_confirmations JOIN users ON users.id=login_confirmations.user_id WHERE token=? AND expires>?',(digest(request.cookies.get(CONFIRM_COOKIE,'')),time.time())).fetchone()
    if not row: abort(403)
    return dict(row)

@app.get('/auth/confirm')
def confirm():
    candidate=confirmation()
    response=make_confirmation_page(candidate)
    return response

def make_confirmation_page(candidate=None, error_message=None, status=200):
    nonce=secrets.token_urlsafe(24)
    response=app.make_response((render_template_string(CONFIRM_TEMPLATE,
        **(candidate or {}), error_message=error_message, nonce=nonce),status))
    response.headers['Content-Security-Policy']=("default-src 'none'; style-src 'nonce-"+nonce+"'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'")
    return response

CONFIRM_TEMPLATE = """<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Continue to CodyNick</title>
<style nonce="{{ nonce }}">
*{box-sizing:border-box}body{margin:0;min-height:100vh;background:#f3f6fb;color:#17233b;font-family:system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",sans-serif;line-height:1.5}header{background:white;border-bottom:1px solid #e1e7f0;padding:20px 6vw}.brand{font-size:24px;font-weight:800;letter-spacing:-1px}.brand span{color:#2364df}.tag{color:#66758d;font-size:13px;margin-top:2px}main{max-width:510px;margin:64px auto;padding:0 20px}.card{background:white;border:1px solid #e1e7f0;border-radius:20px;padding:32px;box-shadow:0 16px 48px #20345a0d}.badge{display:inline-block;color:#206748;background:#e9f7ef;border-radius:30px;font-size:12px;font-weight:700;padding:6px 12px}h1{font-size:28px;line-height:1.2;letter-spacing:-.7px;margin:20px 0 12px}p{color:#63718a;margin:0 0 24px}dl{margin:0 0 26px;border:1px solid #e4eaf2;border-radius:12px;padding:4px 18px}dl div{padding:12px 0;border-bottom:1px solid #e9edf4}dl div:last-child{border:0}dt{font-size:12px;color:#66758d}dd{margin:3px 0 0;font-weight:600;overflow-wrap:anywhere}button,.primary{display:block;width:100%;padding:13px 18px;border:0;border-radius:10px;background:#2364df;color:white;font:600 15px system-ui;cursor:pointer;text-align:center;text-decoration:none}button:hover,.primary:hover{background:#184fc0}a:focus-visible,button:focus-visible{outline:3px solid #90b9ff;outline-offset:3px}.cancel{display:block;text-align:center;margin-top:18px;color:#50617c;font-size:14px}.foot{text-align:center;font-size:12px;color:#79869b;margin-top:22px}@media(max-width:540px){main{margin:32px auto}.card{padding:24px}h1{font-size:25px}}
</style></head><body><header><div class="brand">Cody<span>Nick</span></div><div class="tag">Create. Connect. Explore.</div></header><main><section class="card">
{% if error_message %}<span class="badge">Sign-in needs attention</span><h1>Let's try that again</h1><p>{{ error_message }}</p><a class="primary" href="/auth/login">Restart sign-in</a><a class="cancel" href="/blocks/">Return to editor</a>
{% else %}<span class="badge">Account verified</span><h1>Continue to CodyNick</h1><p>Check that this is your account before opening your private projects.</p>
<dl><div><dt>Name</dt><dd>{{ name }}</dd></div><div><dt>CodyNick ID</dt><dd>{{ user_id }}</dd></div><div><dt>Email</dt><dd>{{ email or 'Not provided' }}</dd></div></dl>
<form method="post" action="/auth/complete"><input type="hidden" name="csrf" value="{{ csrf }}"><button type="submit">Continue as {{ name }}</button></form><a class="cancel" href="/blocks/">Cancel and return to editor</a>{% endif %}</section><p class="foot">CodyNick account sign-in</p></main></body></html>"""

@app.post('/auth/complete')
def complete():
    candidate=confirmation()
    if request.headers.get('Origin')!=ORIGIN or not secrets.compare_digest(request.form.get('csrf',''),candidate['csrf']): abort(403)
    token,csrf=secrets.token_urlsafe(48),secrets.token_urlsafe(32)
    with database() as db:
        used=db.execute('DELETE FROM login_confirmations WHERE token=? AND expires>? RETURNING user_id',(digest(request.cookies.get(CONFIRM_COOKIE,'')),time.time())).fetchone()
        if not used: abort(403)
        db.execute('DELETE FROM sessions WHERE token=?',(digest(request.cookies.get(COOKIE,'')),))
        db.execute('INSERT INTO sessions VALUES(?,?,?,?)',(digest(token),used['user_id'],csrf,int(time.time())+TTL))
    response=redirect('/blocks/',code=303)
    response.delete_cookie(CONFIRM_COOKIE,secure=True,httponly=True,samesite='Lax',path='/')
    response.set_cookie(COOKIE,token,secure=True,httponly=True,samesite='Lax',max_age=TTL,path='/')
    return response

@app.post('/auth/logout')
def logout():
    authenticated(True)
    with database() as db:
        db.execute('DELETE FROM sessions WHERE token=?',(digest(request.cookies.get(COOKIE,'')),))
        db.execute('DELETE FROM login_confirmations WHERE token=?',(digest(request.cookies.get(CONFIRM_COOKIE,'')),))
        db.execute('DELETE FROM logins WHERE browser=?',(digest(request.cookies.get('__Host-codynick_login','')),))
    response = jsonify(ok=True, logout_url=auth.settings()['cas_logout_url'] if auth.settings()['cas_enabled'] else '/blocks/')
    response.delete_cookie(COOKIE,secure=True,httponly=True,samesite='Lax',path='/')
    response.delete_cookie(CONFIRM_COOKIE,secure=True,httponly=True,samesite='Lax',path='/')
    response.delete_cookie('__Host-codynick_login',secure=True,httponly=True,samesite='Lax',path='/')
    return response

@app.get('/api/projects')
def projects():
    user=authenticated()
    with database() as db:
        rows=db.execute('SELECT id,title,revision,updated FROM projects WHERE owner=? ORDER BY updated DESC',(user['user_id'],)).fetchall()
    return jsonify(projects=[dict(row) for row in rows])

@app.get('/api/projects/<project_id>')
def project(project_id):
    user=authenticated()
    with database() as db: row=db.execute('SELECT * FROM projects WHERE id=? AND owner=?',(project_id,user['user_id'])).fetchone()
    if not row: abort(404)
    return jsonify(id=row['id'],title=row['title'],revision=row['revision'],project=json.loads(row['body']))

def payload():
    data=request.get_json()
    if not isinstance(data,dict): abort(400)
    title=data.get('title','')
    project=data.get('project')
    if not isinstance(title,str) or not 1<=len(title.strip())<=120: abort(400)
    if not isinstance(project,dict) or project.get('format')!='codynick-webserial' or not isinstance(project.get('workspace'),dict): abort(400)
    blocks=project['workspace'].get('blocks')
    if not isinstance(blocks,dict) or not isinstance(blocks.get('blocks'),list): abort(400)
    return data,title.strip(),json.dumps(project,allow_nan=False)

@app.post('/api/projects')
def create():
    user=authenticated(True)
    data,title,body=payload()
    pid=secrets.token_urlsafe(24); now=int(time.time())
    with database() as db:
        # Transaction serializes the account quota check and insert.
        db.execute('BEGIN IMMEDIATE')
        db.execute('INSERT INTO projects VALUES(?,?,?,?,?,?,?)',(pid,user['user_id'],title,body,1,now,now))
    return jsonify(id=pid,title=title,revision=1),201

@app.put('/api/projects/<pid>')
def update(pid):
    user=authenticated(True)
    data,title,body=payload()
    revision=data.get('revision')
    if type(revision) is not int: abort(400)
    with database() as db:
        row=db.execute('UPDATE projects SET title=?,body=?,revision=revision+1,updated=? WHERE id=? AND owner=? AND revision=? RETURNING revision',(title,body,int(time.time()),pid,user['user_id'],revision)).fetchone()
        if not row:
            if not db.execute('SELECT id FROM projects WHERE id=? AND owner=?',(pid,user['user_id'])).fetchone(): abort(404)
            abort(409)
    return jsonify(id=pid,title=title,revision=row['revision'])

@app.delete('/api/projects/<pid>')
def delete(pid):
    user=authenticated(True)
    with database() as db:
        result=db.execute('DELETE FROM projects WHERE id=? AND owner=?',(pid,user['user_id']))
        if not result.rowcount: abort(404)
    return jsonify(ok=True)

init_db()

# Access policy tables are additive; the original CAS tables stay unchanged.
def init_access():
    with database() as db:
        db.executescript('''
        CREATE TABLE IF NOT EXISTS account_access(user_id TEXT PRIMARY KEY,role TEXT NOT NULL DEFAULT 'user',seconds INTEGER NOT NULL DEFAULT 60,plan TEXT NOT NULL DEFAULT '',starts INTEGER,ends INTEGER);
        CREATE TABLE IF NOT EXISTS run_limits(user_id TEXT PRIMARY KEY,token TEXT NOT NULL,deadline REAL NOT NULL,ready REAL NOT NULL,seconds INTEGER NOT NULL,finished INTEGER NOT NULL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS access_audit(id INTEGER PRIMARY KEY,actor TEXT NOT NULL,target TEXT NOT NULL,at INTEGER NOT NULL,before_json TEXT NOT NULL,after_json TEXT NOT NULL);
        ''')

    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        db.execute('CREATE TABLE IF NOT EXISTS platform_defaults(id INTEGER PRIMARY KEY CHECK(id=1),seconds INTEGER NOT NULL,cooldown INTEGER NOT NULL,revision INTEGER NOT NULL)')
        db.execute('INSERT OR IGNORE INTO platform_defaults VALUES(1,?,?,1)',(DEFAULT_RUN_SECONDS,DEFAULT_COOLDOWN_SECONDS))
        db.execute("CREATE TABLE IF NOT EXISTS platform_appearance(id INTEGER PRIMARY KEY CHECK(id=1),theme TEXT NOT NULL,revision INTEGER NOT NULL)")
        db.execute("INSERT OR IGNORE INTO platform_appearance VALUES(1,'default',1)")
        db.execute('CREATE TABLE IF NOT EXISTS account_cooldowns(user_id TEXT PRIMARY KEY,cooldown INTEGER NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS run_cooldowns(user_id TEXT PRIMARY KEY,token TEXT NOT NULL,cooldown INTEGER NOT NULL)')
        db.execute('CREATE TABLE IF NOT EXISTS account_overrides(user_id TEXT PRIMARY KEY,unlimited_override INTEGER NOT NULL DEFAULT 0)')
        db.execute('CREATE TABLE IF NOT EXISTS account_bypass(user_id TEXT PRIMARY KEY,bypass INTEGER NOT NULL DEFAULT 0)')
        db.execute("INSERT OR IGNORE INTO account_overrides SELECT user_id,1 FROM account_access WHERE plan='Unlimited'")


def runtime_defaults():
    with database() as db:
        return dict(db.execute('SELECT seconds,cooldown,revision FROM platform_defaults WHERE id=1').fetchone())


def access_for(uid):
    defaults=runtime_defaults()
    with database() as db:
        row=db.execute('SELECT a.*,coalesce(o.unlimited_override,0) AS unlimited_override FROM account_access a LEFT JOIN account_overrides o ON o.user_id=a.user_id WHERE a.user_id=?',(uid,)).fetchone()
        cooldown=db.execute('SELECT cooldown FROM account_cooldowns WHERE user_id=?',(uid,)).fetchone()
        run=db.execute('SELECT ready FROM run_limits WHERE user_id=?',(uid,)).fetchone()
    data=dict(row) if row else dict(user_id=uid,role='user',seconds=defaults['seconds'],plan='',starts=None,ends=None,unlimited_override=0)
    data['cooldown']=cooldown['cooldown'] if cooldown else defaults['cooldown']
    data['uses_default_seconds']=row is None
    data['uses_default_cooldown']=cooldown is None
    now=time.time()
    data['unlimited']=data['role']=='admin' or bool(data.get('unlimited_override',0))
    data['subscribed']=data['unlimited'] or bool(data['plan'] and data['starts'] is not None and data['starts']<=now and (data['ends'] is None or now<data['ends']))
    data['ready']=run['ready'] if run and not data['subscribed'] else 0
    with database() as db:
        bypass=db.execute('SELECT bypass FROM account_bypass WHERE user_id=?',(uid,)).fetchone()
    data['bypass_cooldown']=bool(bypass and bypass['bypass'])
    if data['bypass_cooldown']: data['ready']=0
    data['server_time']=now
    return data

def admin_user(write=False):
    u=authenticated(write)
    if access_for(u['user_id'])['role']!='admin':abort(403)
    return u

@app.get('/api/platform/theme')
def platform_theme():
    with database() as db:
        appearance=dict(db.execute('SELECT theme,revision FROM platform_appearance WHERE id=1').fetchone())
    return jsonify(**appearance)

@app.put('/api/superadmin/theme')
def save_platform_theme():
    actor=auth.require_super(True)
    data=request.get_json()
    if not isinstance(data,dict) or set(data)!={'theme','revision'}:abort(400)
    if data['theme'] not in ('default','codynick','tabler') or type(data['revision']) is not int:abort(400)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        before=dict(db.execute('SELECT theme,revision FROM platform_appearance WHERE id=1').fetchone())
        if data['revision']!=before['revision']:
            return jsonify(error='Theme changed in another tab. Reload before saving.'),409
        db.execute('UPDATE platform_appearance SET theme=?,revision=revision+1 WHERE id=1',(data['theme'],))
        after=dict(db.execute('SELECT theme,revision FROM platform_appearance WHERE id=1').fetchone())
        db.execute('INSERT INTO access_audit(actor,target,at,before_json,after_json) VALUES(?,?,?,?,?)',(actor['user_id'],'_platform_theme',int(time.time()),json.dumps(before),json.dumps(after)))
    return jsonify(**after)

@app.get('/api/admin/defaults')
def admin_defaults():
    admin_user()
    return jsonify(defaults=runtime_defaults())

@app.put('/api/admin/defaults')
def update_admin_defaults():
    actor=auth.require_super(True);data=request.get_json()
    if not isinstance(data,dict) or set(data)!={'seconds','cooldown','revision'}:abort(400)
    if type(data['seconds']) is not int or not 1<=data['seconds']<=86400:abort(400)
    if type(data['cooldown']) is not int or not 0<=data['cooldown']<=86400:abort(400)
    if type(data['revision']) is not int:abort(400)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        before=dict(db.execute('SELECT seconds,cooldown,revision FROM platform_defaults WHERE id=1').fetchone())
        if before['revision']!=data['revision']:return jsonify(error='Defaults changed in another tab. Reload before saving.'),409
        db.execute('UPDATE platform_defaults SET seconds=?,cooldown=?,revision=revision+1 WHERE id=1',(data['seconds'],data['cooldown']))
        after=dict(db.execute('SELECT seconds,cooldown,revision FROM platform_defaults WHERE id=1').fetchone())
        db.execute('INSERT INTO access_audit(actor,target,at,before_json,after_json) VALUES(?,?,?,?,?)',(actor['user_id'],'_platform_defaults',int(time.time()),json.dumps(before),json.dumps(after)))
    return jsonify(defaults=after)

@app.get('/api/admin/users')
def admin_users():
    admin_user()
    q=request.args.get('q','')[:255]
    with database() as db:
        rows=db.execute('SELECT * FROM users WHERE instr(lower(id),lower(?))>0 OR instr(lower(name),lower(?))>0 OR instr(lower(email),lower(?))>0 ORDER BY name,id LIMIT 100',(q,q,q)).fetchall()
    with database() as db:
        locals_={r['user_id']:r['username'] for r in db.execute('SELECT user_id,username FROM platform_usernames')}
    with database() as db: local_ids={r[0] for r in db.execute('SELECT user_id FROM local_credentials')}
    return jsonify(users=[dict(row,local_access=row['id'] in local_ids,username=locals_.get(row['id']),superadmin=auth.is_super(row['id']),access=access_for(row['id'])) for row in rows])

@app.put('/api/admin/users/<path:uid>')
def admin_update(uid):
    actor=admin_user(True);d=request.get_json()
    if not isinstance(d,dict) or set(d)-{'role','seconds','cooldown','plan','starts','ends','unlimited','bypass_cooldown'} or not {'role','seconds','plan','starts','ends'}<=set(d):abort(400)
    if 'cooldown' in d and (type(d['cooldown']) is not int or not 0<=d['cooldown']<=86400):abort(400)
    if 'unlimited' in d and type(d['unlimited']) is not bool:abort(400)
    if 'bypass_cooldown' in d and type(d['bypass_cooldown']) is not bool:abort(400)
    if d['role'] not in ['admin','user'] or type(d['seconds']) is not int or not 1<=d['seconds']<=86400:abort(400)
    if not isinstance(d['plan'],str) or len(d['plan'])>80:abort(400)
    for k in ['starts','ends']:
        if d[k] is not None and (type(d[k]) is not int or not 0<=d[k]<=253402300799):abort(400)
    if d['plan'] and d['starts'] is None:abort(400)
    if d['ends'] is not None and (d['starts'] is None or d['ends']<=d['starts']):abort(400)
    is_super=auth.is_super(actor['user_id'])
    current=access_for(uid)
    if auth.is_super(uid) and (not is_super or d['role']!='admin'):abort(403)
    if not is_super and (d['role']!=current['role'] or d['seconds']!=current['seconds'] or ('cooldown' in d and d['cooldown']!=current['cooldown'])):abort(403)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        if not db.execute('SELECT 1 FROM users WHERE id=?',(uid,)).fetchone():abort(404)
        current=access_for(uid)
        if not is_super and (d['role']!=current['role'] or d['seconds']!=current['seconds'] or ('cooldown' in d and d['cooldown']!=current['cooldown'])):abort(403)
        before=db.execute('SELECT * FROM account_access WHERE user_id=?',(uid,)).fetchone()
        if before and before['role']=='admin' and d['role']!='admin' and db.execute("SELECT count(*) FROM account_access WHERE role='admin'").fetchone()[0]<=1:abort(409)
        db.execute('INSERT INTO account_access(user_id,role,seconds,plan,starts,ends) VALUES(?,?,?,?,?,?) ON CONFLICT(user_id) DO UPDATE SET role=excluded.role,seconds=excluded.seconds,plan=excluded.plan,starts=excluded.starts,ends=excluded.ends',(uid,d['role'],d['seconds'],d['plan'].strip(),d['starts'],d['ends']))
        db.execute('INSERT INTO account_overrides VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET unlimited_override=excluded.unlimited_override',(uid,int(d.get('unlimited',d['plan'].strip()=='Unlimited'))))
        if 'bypass_cooldown' in d:db.execute('INSERT INTO account_bypass VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET bypass=excluded.bypass',(uid,int(d['bypass_cooldown'])))
        if 'cooldown' in d and is_super:db.execute('INSERT INTO account_cooldowns VALUES(?,?) ON CONFLICT(user_id) DO UPDATE SET cooldown=excluded.cooldown',(uid,d['cooldown']))
        db.execute('INSERT INTO access_audit(actor,target,at,before_json,after_json) VALUES(?,?,?,?,?)',(actor['user_id'],uid,int(time.time()),json.dumps(dict(before) if before else {}),json.dumps(d)))
    return jsonify(access=access_for(uid))

def re_guest(value):
    return bool(__import__('re').fullmatch(r'[A-Za-z0-9_-]{43}',value))

@app.post('/api/run/start')
def run_start():
    d=request.get_json()
    if not isinstance(d,dict):abort(400)
    user=identity()
    # Guest requests are same-origin; authenticated writes also require CSRF.
    if request.headers.get('Origin')!=ORIGIN:abort(403)
    if user:authenticated(True)
    guest_cookie=request.cookies.get('__Host-codynick_guest','')
    if not re_guest(guest_cookie):guest_cookie=secrets.token_urlsafe(32)
    uid=user['user_id'] if user else 'guest:'+digest(guest_cookie)
    access=access_for(uid) if user else dict(runtime_defaults(),subscribed=False)
    now=time.time()
    if access['subscribed']:return jsonify(token=None,deadline=None,ready=0,server_time=now)
    seconds=access['seconds'];cooldown=0 if access.get('bypass_cooldown') else access['cooldown'];token=secrets.token_urlsafe(32)
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        previous=db.execute('SELECT ready FROM run_limits WHERE user_id=?',(uid,)).fetchone()
        if previous and previous['ready']>now and not access.get('bypass_cooldown'):return jsonify(error='Wait',ready=previous['ready'],server_time=now),429
        db.execute('INSERT INTO run_limits VALUES(?,?,?,?,?,0) ON CONFLICT(user_id) DO UPDATE SET token=excluded.token,deadline=excluded.deadline,ready=excluded.ready,seconds=excluded.seconds,finished=0',(uid,digest(token),now+seconds,now+seconds+cooldown,seconds))
        db.execute('INSERT INTO run_cooldowns VALUES(?,?,?) ON CONFLICT(user_id) DO UPDATE SET token=excluded.token,cooldown=excluded.cooldown',(uid,digest(token),cooldown))
    response=jsonify(token=token,deadline=now+seconds,ready=now+seconds+cooldown,server_time=now)
    if not user:response.set_cookie('__Host-codynick_guest',guest_cookie,secure=True,httponly=True,samesite='Strict',path='/',max_age=86400*30)
    return response

@app.post('/api/run/finish')
def run_finish():
    if request.headers.get('Origin')!=ORIGIN:abort(403)
    user=identity()
    if user:authenticated(True)
    cookie=request.cookies.get('__Host-codynick_guest','')
    if not user and not re_guest(cookie):abort(401)
    uid=user['user_id'] if user else 'guest:'+digest(cookie)
    d=request.get_json()
    if not isinstance(d,dict) or not isinstance(d.get('token'),str):abort(400)
    now=time.time()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        row=db.execute('SELECT r.*,coalesce(c.cooldown,r.seconds) AS cooldown FROM run_limits r LEFT JOIN run_cooldowns c ON c.user_id=r.user_id AND c.token=r.token WHERE r.user_id=? AND r.token=?',(uid,digest(d['token']))).fetchone()
        if not row:abort(409)
        bypass=access_for(uid).get('bypass_cooldown',False) if user else False
        ready=now if bypass else row['ready']
        if not row['finished']:
            ready=now if bypass else min(now,row['deadline'])+row['cooldown']
            db.execute('UPDATE run_limits SET ready=?,finished=1 WHERE user_id=?',(ready,uid))
    return jsonify(ready=ready,server_time=now)

init_access()

# Unlisted publication snapshots (additive schema).
from sharing import register_sharing
register_sharing(app, database, authenticated, access_for, ORIGIN)

# Versioned overrides for complete built-in example packages.
from example_packages import register_example_packages
register_example_packages(app, database, admin_user, ORIGIN)

# Persistent login settings are initialized from deployment defaults only once.
from local_auth import Authentication
auth=Authentication(app,database,authenticated,identity,admin_user,ORIGIN,COOKIE,TTL,dict(
    direct_enabled=True,cas_enabled=True,cas_label="CodyNick ID",cas_base_url=CAS,cas_validate_url=VALIDATE,
    cas_logout_url=CAS_LOGOUT,cas_id_attribute=ID_ATTR,cas_name_attribute=NAME_ATTR,cas_email_attribute=EMAIL_ATTR))


# Shared hardware timing settings.
def hardware_timing_values():
    with database() as db:
        db.execute('CREATE TABLE IF NOT EXISTS hardware_timing(id INTEGER PRIMARY KEY CHECK(id=1),command_ms INTEGER NOT NULL,read_ms INTEGER NOT NULL,revision INTEGER NOT NULL)')
        db.execute('INSERT OR IGNORE INTO hardware_timing VALUES(1,5,5,1)')
        # Every admin save increments revision, including an explicit save of 60/60.
        db.execute('UPDATE hardware_timing SET command_ms=5,read_ms=5,revision=2 '
                   'WHERE id=1 AND revision=1 AND command_ms=60 AND read_ms=60')
        return dict(db.execute('SELECT command_ms,read_ms,revision FROM hardware_timing WHERE id=1').fetchone())

@app.get('/api/platform/hardware-timing')
def get_hardware_timing():
    return jsonify(**hardware_timing_values())

@app.put('/api/superadmin/hardware-timing')
def save_hardware_timing():
    actor=auth.require_super(True)
    data=request.get_json()
    if not isinstance(data,dict) or set(data)!={'command_ms','read_ms','revision'}:abort(400)
    if any(type(data[k]) is not int for k in data):abort(400)
    if any(not 0<=data[k]<=200 for k in ('command_ms','read_ms')):abort(400)
    hardware_timing_values()
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        before=dict(db.execute('SELECT command_ms,read_ms,revision FROM hardware_timing WHERE id=1').fetchone())
        if data['revision']!=before['revision']:return jsonify(error='Settings changed. Reload before saving.'),409
        db.execute('UPDATE hardware_timing SET command_ms=?,read_ms=?,revision=revision+1 WHERE id=1',(data['command_ms'],data['read_ms']))
        after=dict(db.execute('SELECT command_ms,read_ms,revision FROM hardware_timing WHERE id=1').fetchone())
        db.execute('INSERT INTO access_audit(actor,target,at,before_json,after_json) VALUES(?,?,?,?,?)',(actor['user_id'],'_hardware_timing',int(time.time()),json.dumps(before),json.dumps(after)))
    return jsonify(**after)

# Journey records belong to the authenticated learner. Teacher is a reporting
# permission only, independent of account administration and run limits.
@app.route('/api/journey', methods=['GET','PUT'])
def journey():
    actor = authenticated(request.method == 'PUT')
    uid = actor['user_id']
    with database() as db:
        if request.method == 'PUT':
            if not request.content_length or request.content_length > 16384:
                abort(413)
            data = request.get_json()
            if not isinstance(data, dict):
                abort(400)
            state = data.get('state')
            revision = data.get('revision')
            if type(revision) is not int or not isinstance(state, dict):
                abort(400)
            required = {'answers','current','scores','expanded'}
            if not required <= set(state) <= required | {'pending','returnTo','routeVersion'}:
                abort(400)
            if type(state.get('routeVersion',105)) is not int or state.get('routeVersion',105) not in (105,106):
                abort(400)
            pending = state.get('pending', [])
            if not isinstance(pending,list) or len(pending)>200:
                abort(400)
            ids = pending + ([state['returnTo']] if state.get('returnTo') is not None else [])
            if any(not isinstance(k,str) or not re.fullmatch('[a-z0-9-]{1,90}',k) for k in ids):
                abort(400)
            answers = state['answers']
            scores = state['scores']
            if not isinstance(answers,list) or len(answers)!=3 or any(type(n) is not int or n not in range(4) for n in answers):
                abort(400)
            if not isinstance(scores,dict) or len(scores)>200 or type(state['expanded']) is not bool:
                abort(400)
            if any(not isinstance(k,str) or not re.fullmatch('[a-z0-9-]{1,90}',k) for k in [state['current'],*scores]):
                abort(400)
            if any(type(v) is not int or v not in range(1,5) for v in scores.values()):
                abort(400)
            db.execute('BEGIN IMMEDIATE')
            current = db.execute('SELECT revision,body FROM journeys WHERE uid=?',(uid,)).fetchone()
            if current and json.loads(current['body']).get('routeVersion',105)==106 and 'routeVersion' not in state:
                abort(409)
            if revision != (current[0] if current else 0):
                abort(409)
            db.execute('INSERT OR REPLACE INTO journeys VALUES(?,?,?,?)',
                       (uid,json.dumps(state),revision+1,int(time.time())))
            return jsonify(revision=revision+1)
        row = db.execute('SELECT body,revision FROM journeys WHERE uid=?',(uid,)).fetchone()
        teacher = db.execute('SELECT 1 FROM journey_teachers WHERE uid=?',(uid,)).fetchone()
        return jsonify(state=json.loads(row[0]) if row else None, revision=row[1] if row else 0,
                       teacher=bool(teacher), admin=access_for(uid)['role']=='admin')


@app.get('/api/journey/class')
def journey_class():
    uid = authenticated()['user_id']
    admin = access_for(uid)['role']=='admin'
    with database() as db:
        if admin:
            term = request.args.get('q','')[:150]
            rows = db.execute('''SELECT u.id,u.name,j.body,j.updated FROM users u
                LEFT JOIN journeys j ON j.uid=u.id
                WHERE instr(lower(u.id),lower(?)) OR instr(lower(u.name),lower(?))
                ORDER BY u.name,u.id LIMIT 100''',(term,term)).fetchall()
            teachers = [r[0] for r in db.execute('SELECT uid FROM journey_teachers')]
            assignments = [list(r) for r in db.execute('SELECT teacher,student FROM journey_roster')]
        else:
            if not db.execute('SELECT 1 FROM journey_teachers WHERE uid=?',(uid,)).fetchone():
                abort(403)
            rows = db.execute('''SELECT u.id,u.name,j.body,j.updated FROM journey_roster r
                JOIN users u ON u.id=r.student LEFT JOIN journeys j ON j.uid=u.id
                WHERE r.teacher=? ORDER BY u.name,u.id''',(uid,)).fetchall()
            teachers, assignments = [], []
        return jsonify(teachers=teachers, assignments=assignments,
                       students=[dict(id=r[0],name=r[1],state=json.loads(r[2]) if r[2] else None,
                                      updated=r[3]) for r in rows])


@app.put('/api/journey/assignment')
def journey_assignment():
    admin_user(True)
    data = request.get_json()
    if not isinstance(data,dict) or type(data.get('enabled')) is not bool:
        abort(400)
    teacher = data.get('teacher')
    student = data.get('student')
    with database() as db:
        db.execute('BEGIN IMMEDIATE')
        for uid in [teacher] + ([student] if 'student' in data else []):
            if not isinstance(uid,str) or not db.execute('SELECT 1 FROM users WHERE id=?',(uid,)).fetchone():
                abort(400)
        if 'student' in data:
            if student==teacher or not db.execute('SELECT 1 FROM journey_teachers WHERE uid=?',(teacher,)).fetchone():
                abort(400)
            if data['enabled']:
                db.execute('INSERT OR IGNORE INTO journey_roster VALUES(?,?)',(teacher,student))
            else:
                db.execute('DELETE FROM journey_roster WHERE teacher=? AND student=?',(teacher,student))
        elif data['enabled']:
            db.execute('INSERT OR IGNORE INTO journey_teachers VALUES(?)',(teacher,))
        else:
            db.execute('DELETE FROM journey_teachers WHERE uid=?',(teacher,))
            db.execute('DELETE FROM journey_roster WHERE teacher=?',(teacher,))
    return jsonify(ok=True)
