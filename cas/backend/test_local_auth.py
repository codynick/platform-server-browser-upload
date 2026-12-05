import json
import re
import sqlite3
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
import test_app
from local_auth import initialize, provision_superadmin

m = test_app.m
PASSWORD = 'Test-only password 9264!'


class LocalAuthTests(unittest.TestCase):
    def setUp(self):
        test_app.Tests.setUp(self)
        self.client = m.app.test_client()
        self.super = m.app.test_client()
        self.sh = test_app.Tests.user(self, self.super, '1')
        self.admin = m.app.test_client()
        self.ah = test_app.Tests.user(self, self.admin, 'operator')
        with m.database() as db:
            db.execute("INSERT INTO account_access(user_id,role) VALUES('1','admin'),('operator','admin')")

    def call(self, client, method, path, **kwargs):
        return getattr(client, method)(path, base_url=m.ORIGIN, **kwargs)

    def create(self, email='person@example.test', username='person', client=None, headers=None):
        return self.call(client or self.admin, 'post', '/api/admin/local-users', headers=headers or self.ah,
                         json=dict(name='Person', email=email, username=username, password=PASSWORD))

    def signin(self, identifier='person', password=PASSWORD, recovery=False, client=None):
        client = client or self.client
        path = '/superadmin/sign-in' if recovery else '/auth/login'
        page = self.call(client, 'get', path)
        csrf = re.search(rb'name="csrf" value="([^"]+)"', page.data)[1].decode()
        return self.call(client, 'post', path if recovery else '/auth/direct', headers={'Origin':m.ORIGIN},
                         data=dict(identifier=identifier, password=password, csrf=csrf))

    def test_username_email_login_and_secure_hash(self):
        result = self.create(); self.assertEqual(result.status_code, 201)
        uid = result.json['id']
        for identifier in ('person', 'PERSON', 'PERSON@EXAMPLE.TEST'):
            self.assertEqual(self.signin(identifier).status_code, 303)
            self.assertEqual(self.call(self.client, 'get', '/api/me').json['user']['user_id'], uid)
        with m.database() as db:
            hashed = db.execute('SELECT password_hash FROM local_credentials WHERE user_id=?', (uid,)).fetchone()[0]
        self.assertTrue(hashed.startswith('scrypt:')); self.assertNotIn(PASSWORD, hashed)
        self.assertEqual(self.signin(password='wrong').status_code, 401)

    def test_login_csrf_and_throttle(self):
        self.create()
        self.assertEqual(self.call(self.client,'post','/auth/direct',data=dict(identifier='person',password=PASSWORD)).status_code,403)
        for _ in range(10): self.assertEqual(self.signin(password='wrong').status_code,401)
        self.assertEqual(self.signin().status_code,429)

    def test_cas_existing_projects_are_shared_with_local(self):
        h = test_app.Tests.user(self, m.app.test_client(), 'old-cas-id')
        with m.database() as db:
            db.execute("UPDATE users SET email='person@example.test' WHERE id='old-cas-id'")
            db.execute("INSERT INTO projects VALUES('private','old-cas-id','Existing','{}',1,0,0)")
        result = self.create(); self.assertTrue(result.json['linked_existing']); self.assertEqual(result.json['id'],'old-cas-id')
        self.signin()
        projects = self.call(self.client,'get','/api/projects').json['projects']
        self.assertEqual(projects[0]['id'],'private')

    def test_local_first_then_cas_uses_same_account(self):
        uid=self.create().json['id']; cfg=m.auth.settings()
        with m.database() as db:
            db.execute('BEGIN IMMEDIATE')
            result=m.auth.cas_account(db,cfg,'new-cas-principal','Person','PERSON@example.test')
        self.assertEqual(result,uid)
        with m.database() as db:
            self.assertEqual(db.execute("SELECT count(*) FROM users WHERE lower(email)='person@example.test'").fetchone()[0],1)

    def test_callback_links_existing_local_account_end_to_end(self):
        uid=self.create('test@example.test').json['id']
        self.assertEqual(self.call(self.client,'get','/auth/cas').status_code,302)
        with patch.object(m.requests,'get',return_value=test_app.Reply()):
            self.assertEqual(self.call(self.client,'get','/auth/callback?ticket=ST-local-link').status_code,303)
        page=self.call(self.client,'get','/auth/confirm')
        csrf=re.search(rb'name="csrf" value="([^"]+)"',page.data)[1].decode()
        self.assertEqual(self.call(self.client,'post','/auth/complete',data={'csrf':csrf},headers={'Origin':m.ORIGIN}).status_code,303)
        self.assertEqual(self.call(self.client,'get','/api/me').json['user']['user_id'],uid)

    def test_email_conflict_cannot_transfer_cas_identity(self):
        self.create()
        with m.database() as db:
            db.execute("INSERT INTO users VALUES('other','Other','other@example.test')")
            db.execute('INSERT INTO cas_identities VALUES(?,?,?)',(m.CAS,'subject','other'))
        with m.app.test_request_context(base_url=m.ORIGIN):
            from werkzeug.exceptions import Conflict
            with self.assertRaises(Conflict):
                with m.database() as db: m.auth.cas_account(db,m.auth.settings(),'subject','Other','person@example.test')

    def test_admin_can_reset_other_admin_but_not_superadmin(self):
        uid=self.create().json['id']
        with m.database() as db: db.execute("INSERT INTO account_access(user_id,role) VALUES(?,'admin')",(uid,))
        self.signin()
        result=self.call(self.admin,'post',f'/api/admin/users/{uid}/password',headers=self.ah,json={'password':PASSWORD+'new'})
        self.assertEqual(result.status_code,200)
        self.assertIsNone(self.call(self.client,'get','/api/me').json['user'])
        self.assertEqual(self.signin(password=PASSWORD+'new').status_code,303)
        self.assertEqual(self.call(self.admin,'post','/api/admin/users/1/password',headers=self.ah,json={'password':PASSWORD}).status_code,403)
        self.assertEqual(self.create(email='info@codynick.com').status_code,403)
        self.assertEqual(self.create(username='admin').status_code,403)

    def test_permission_matrix_and_independent_bypass(self):
        uid=self.create().json['id']
        data=dict(role='user',seconds=60,cooldown=10,plan='',starts=None,ends=None,unlimited=False,bypass_cooldown=True)
        def save(client,headers): return self.call(client,'put',f'/api/admin/users/{uid}',headers=headers,json=data)
        self.assertEqual(save(self.admin,self.ah).status_code,200)
        data['seconds']=120;self.assertEqual(save(self.admin,self.ah).status_code,403)
        self.assertEqual(save(self.super,self.sh).status_code,200)
        data['role']='admin';self.assertEqual(save(self.admin,self.ah).status_code,200)
        self.assertEqual(save(self.super,self.sh).status_code,200)
        self.assertEqual(self.call(self.admin,'put','/api/admin/defaults',headers=self.ah,json=dict(seconds=30,cooldown=0,revision=1)).status_code,403)
        data['role']='user';data['unlimited']=True
        self.assertEqual(save(self.super,self.sh).status_code,200)
        data['unlimited']=False
        self.assertEqual(save(self.admin,self.ah).status_code,200)
        self.signin()
        me=self.call(self.client,'get','/api/me').json
        headers={'Origin':m.ORIGIN,'X-CSRF-Token':me['csrf']}
        with patch.object(m.time,'time',return_value=time.time()):
            run=self.call(self.client,'post','/api/run/start',headers=headers,json={})
            self.assertEqual(run.json['deadline'],run.json['ready'])
            # Cooldown bypass must not remove runtime duration.
            self.assertEqual(round(run.json['deadline']-run.json['server_time']),120)

    def test_admin_role_toggle_and_protections(self):
        uid=self.create().json['id']
        data=dict(role='admin',seconds=60,cooldown=10,plan='',starts=None,ends=None)
        path=f'/api/admin/users/{uid}'
        save=lambda client,headers: self.call(client,'put',path,headers=headers,json=data)
        self.assertEqual(save(self.admin,{}).status_code,403)
        self.assertEqual(save(self.client,{}).status_code,401)
        self.assertEqual(save(self.admin,self.ah).status_code,200)
        promoted=m.app.test_client()
        ph=test_app.Tests.user(self,promoted,uid)
        self.assertEqual(self.call(promoted,'get','/api/admin/users').status_code,200)
        data['role']='user'
        self.assertEqual(save(self.admin,self.ah).status_code,200)
        self.assertEqual(self.call(promoted,'get','/api/admin/users').status_code,403)
        for role in ('user','admin'):
            data['role']=role
            self.assertEqual(self.call(self.admin,'put','/api/admin/users/1',headers=self.ah,json=data).status_code,403)
        # Protect the last admin even in a legacy database without a superadmin role row.
        with m.database() as db: db.execute("DELETE FROM account_access WHERE user_id='1'")
        data['role']='user'
        self.assertEqual(self.call(self.admin,'put','/api/admin/users/operator',headers=self.ah,json=data).status_code,409)

    def test_only_superadmin_can_change_settings_and_conflicts(self):
        cfg=m.auth.settings()
        self.assertEqual(self.call(self.admin,'get','/api/superadmin/authentication').status_code,403)
        self.assertEqual(self.call(self.admin,'put','/api/superadmin/authentication',headers=self.ah,json=cfg).status_code,403)
        cfg['cas_base_url']='https://sso.example.test/cas'
        result=self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg)
        self.assertEqual(result.status_code,200)
        self.assertEqual(self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg).status_code,409)
        cfg=result.json['settings'];cfg['cas_validate_url']='http://insecure.test'
        self.assertEqual(self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg).status_code,400)

    def test_disabled_methods_leave_recovery_available(self):
        self.create()
        with m.database() as db: provision_superadmin(db,PASSWORD)
        cfg=m.auth.settings();cfg.pop('revision');cfg.update(direct_enabled=False,cas_enabled=False)
        with m.database() as db:db.execute('UPDATE auth_settings SET body=?',(json.dumps(cfg),))
        self.assertEqual(self.call(self.client,'get','/auth/cas').status_code,403)
        page=self.call(self.client,'get','/auth/login');self.assertNotIn(b'name="identifier"',page.data)
        self.assertEqual(self.signin('admin',recovery=True).status_code,303)
        self.assertEqual(self.call(self.client,'get','/api/me').json['superadmin'],True)
        self.assertEqual(self.signin('person',recovery=True).status_code,401)

    def test_superadmin_password_change_revokes_sessions(self):
        with m.database() as db:provision_superadmin(db,PASSWORD)
        self.signin('admin',recovery=True)
        other=m.app.test_client();self.signin('admin',recovery=True,client=other)
        page=self.call(self.client,'get','/auth/password');csrf=re.search(rb'name="csrf" value="([^"]+)"',page.data)[1].decode()
        response=self.call(self.client,'post','/auth/password',headers={'Origin':m.ORIGIN},data=dict(csrf=csrf,current=PASSWORD,password=PASSWORD+'new',confirm=PASSWORD+'new'))
        self.assertEqual(response.status_code,303)
        self.assertIsNone(self.call(other,'get','/api/me').json['user'])
        self.assertEqual(self.signin('admin',password=PASSWORD+'new',recovery=True).status_code,303)

    def test_superadmin_migration_preserves_projects_and_legacy_one(self):
        with m.database() as db:
            db.execute("DELETE FROM auth_meta WHERE key='superadmin'")
            db.execute("UPDATE users SET email='unrelated@example.test' WHERE id='1'")
            db.execute("INSERT INTO users VALUES('cas-info','Owner','info@codynick.com')")
            db.execute("INSERT INTO projects VALUES('old-one','1','Old one','{}',1,0,0),('owner','cas-info','Owner','{}',1,0,0)")
            db.execute('INSERT INTO cas_identities VALUES(?,?,?)',(m.CAS,'cas-info','cas-info'))
        with m.database() as db:provision_superadmin(db,PASSWORD)
        with m.database() as db:
            self.assertEqual(db.execute("SELECT owner FROM projects WHERE id='owner'").fetchone()[0],'1')
            old=db.execute("SELECT owner FROM projects WHERE id='old-one'").fetchone()[0]
            self.assertTrue(old.startswith('legacy:'))
            self.assertEqual(db.execute('SELECT email FROM users WHERE id=?',(old,)).fetchone()[0],'unrelated@example.test')
            self.assertEqual(db.execute("SELECT user_id FROM cas_identities WHERE subject='cas-info'").fetchone()[0],'1')
        # Idempotent recovery does not remigrate or duplicate accounts.
        with m.database() as db:provision_superadmin(db,PASSWORD+'new')

    def test_duplicate_email_migration_fails_without_merging(self):
        with tempfile.TemporaryDirectory() as td:
            with sqlite3.connect(Path(td)/'duplicate.sqlite3') as db:
                db.execute('CREATE TABLE users(id TEXT PRIMARY KEY,name TEXT,email TEXT)')
                db.executemany('INSERT INTO users VALUES(?,?,?)',[('a','A','same@example.test'),('b','B','SAME@example.test')]);db.commit()
                with self.assertRaises(ValueError):initialize(db,m.auth.settings())
                self.assertEqual(db.execute('SELECT count(*) FROM users').fetchone()[0],2)
            db.close()

    def test_missing_email_cas_is_rejected(self):
        from werkzeug.exceptions import BadGateway
        with m.app.test_request_context(base_url=m.ORIGIN):
            with self.assertRaises(BadGateway):
                with m.database() as db:m.auth.cas_account(db,m.auth.settings(),'subject','Name','')

    def test_cas_display_label_defaults_persists_and_is_escaped(self):
        # test_app seeds the pre-label settings format, as an ai.33 upgrade would.
        page=self.call(self.client,'get','/auth/login')
        self.assertIn(b'Sign in with CodyNick ID',page.data)
        self.assertIn(b'/assets/codynick-logo.png',page.data)
        self.assertIn("img-src 'self'",page.headers['Content-Security-Policy'])
        cfg=m.auth.settings();cfg['cas_label']='School & Learning'
        result=self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg)
        self.assertEqual(result.status_code,200)
        self.assertEqual(m.auth.settings()['cas_label'],'School & Learning')
        page=self.call(self.client,'get','/auth/login')
        self.assertIn(b'Sign in with School &amp; Learning',page.data)
        cfg=result.json['settings'];cfg['cas_label']=' '
        self.assertEqual(self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg).status_code,400)

    def test_forms_preserve_origin_without_weakening_csrf(self):
        for client,path in ((self.client,'/auth/login'),(self.client,'/superadmin/sign-in'),(self.super,'/auth/password')):
            page=self.call(client,'get',path)
            self.assertEqual(page.status_code,200)
            self.assertEqual(page.headers['Referrer-Policy'],'same-origin')
            self.assertIn(b'<meta name="referrer" content="same-origin">',page.data)
        self.create()
        response=self.signin(password='incorrect')
        self.assertEqual(response.status_code,401)
        self.assertEqual(response.headers['Referrer-Policy'],'same-origin')
        for origin in ('null','https://attacker.example'):
            page=self.call(self.client,'get','/auth/login')
            csrf=re.search(rb'name="csrf" value="([^"]+)"',page.data)[1].decode()
            response=self.call(self.client,'post','/auth/direct',headers={'Origin':origin},data=dict(identifier='person',password=PASSWORD,csrf=csrf))
            self.assertEqual(response.status_code,403)
        response=self.call(self.client,'get','/auth/callback?ticket=ST-example')
        self.assertEqual(response.headers['Referrer-Policy'],'no-referrer')


if __name__=='__main__':unittest.main()
