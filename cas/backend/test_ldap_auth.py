import json
import re
import ssl
import unittest
from unittest.mock import MagicMock, patch
import ldap3
import test_local_auth
from ldap_auth import Directory, LDAPCredentialsError, LDAPUnavailable

m = test_local_auth.m
LOOKUP_PASSWORD = 'Test-only directory lookup password!'
USER_PASSWORD = 'Test-only directory user password!'


def entry(email='person@example.test', subject='a0c06427-8fc4-4fbf-8747-c2d86afe989a'):
    return dict(type='searchResEntry', dn='cn=Person,ou=people,dc=codynick,dc=com',
                attributes=dict(uid=['person'], mail=[email], cn=['Person'], entryUUID=[subject]))


class LDAPTests(unittest.TestCase):
    call = test_local_auth.LocalAuthTests.call

    def setUp(self):
        test_local_auth.LocalAuthTests.setUp(self)

    def configure(self, **changes):
        data = m.auth.settings(); data.update(ldap_enabled=True, ldap_bind_password=LOOKUP_PASSWORD); data.update(changes)
        return self.call(self.super, 'put', '/api/superadmin/authentication', headers=self.sh, json=data)

    def login(self, password=USER_PASSWORD, identifier='person'):
        page = self.call(self.client, 'get', '/auth/ldap')
        csrf = re.search(rb'name="csrf" value="([^"]+)"', page.data)[1].decode()
        return self.call(self.client, 'post', '/auth/ldap', headers={'Origin':m.ORIGIN},
                         data=dict(identifier=identifier, password=password, csrf=csrf))

    def directory(self, entries=None):
        lookup = MagicMock(); lookup.bind.return_value = True; lookup.response = entries if entries is not None else [entry()]
        user = MagicMock(); user.bind.return_value = True
        return lookup, user

    def test_portal_defaults_disabled_and_branded_page(self):
        cfg=m.auth.settings()
        self.assertFalse(cfg['ldap_enabled']); self.assertEqual(cfg['ldap_url'],'ldaps://portal.codynick.com:636')
        self.assertEqual(cfg['ldap_username_attribute'],'uid'); self.assertEqual(cfg['ldap_identity_attribute'],'entryUUID')
        self.assertEqual(self.call(self.client,'get','/auth/ldap').status_code,403)
        self.assertEqual(self.configure(ldap_label='School account').status_code,200)
        page=self.call(self.client,'get','/auth/ldap')
        self.assertEqual(page.headers['Referrer-Policy'],'same-origin')
        for content in (b'/assets/codynick-logo.png',b'School account',b'Username or email',b'Other sign-in methods',b'action="/auth/ldap"'):
            self.assertIn(content,page.data)
        self.assertIn(b'Sign in with School account',self.call(self.client,'get','/auth/login').data)

    def test_settings_authorization_validation_and_secret_redaction(self):
        cfg=m.auth.settings(); cfg.update(ldap_enabled=True)
        self.assertEqual(self.call(self.admin,'put','/api/superadmin/authentication',headers=self.ah,json=cfg).status_code,403)
        self.assertEqual(self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg).status_code,400)
        result=self.configure(); self.assertEqual(result.status_code,200)
        self.assertNotIn(LOOKUP_PASSWORD.encode(),result.data)
        self.assertTrue(result.json['settings']['ldap_password_configured'])
        self.assertEqual(self.configure(ldap_bind_password='').status_code,200)
        self.assertEqual(m.auth.ldap_password(),LOOKUP_PASSWORD)
        for changes in ({'ldap_url':'ldap://portal.codynick.com'},{'ldap_username_attribute':'uid)(mail=*'},{'ldap_base':'not-a-dn'},{'ldap_url':'ldaps://user:password@portal.codynick.com'}):
            self.assertEqual(self.configure(**changes).status_code,400)
        with m.database() as db:
            text=db.execute('SELECT body FROM auth_settings').fetchone()[0]
            audit=''.join(r[0] for r in db.execute('SELECT after_json FROM access_audit'))
        self.assertNotIn(LOOKUP_PASSWORD,text+audit)

    def test_success_links_existing_email_and_preserves_projects(self):
        uid=test_local_auth.LocalAuthTests.create(self).json['id']
        with m.database() as db:db.execute("INSERT INTO projects VALUES('existing',?,'Private','{}',1,0,0)",(uid,))
        self.configure()
        lookup,user=self.directory()
        with patch('ldap3.Connection',side_effect=[lookup,user]) as connect:
            result=self.login(identifier='person@example.test')
        self.assertEqual(result.status_code,303)
        me=self.call(self.client,'get','/api/me').json
        self.assertEqual(me['user']['user_id'],uid);self.assertFalse(me['superadmin'])
        self.assertEqual(self.call(self.client,'get','/api/projects').json['projects'][0]['id'],'existing')
        self.assertEqual(connect.call_args_list[1].kwargs['password'],USER_PASSWORD)
        self.assertEqual(connect.call_args_list[0].kwargs['password'],LOOKUP_PASSWORD)
        self.assertFalse(connect.call_args.kwargs['auto_referrals'])
        self.assertEqual(connect.call_args.args[0].tls.validate,ssl.CERT_REQUIRED)
        self.assertTrue(connect.call_args.args[0].ssl)
        lookup.unbind.assert_called_once();user.unbind.assert_called_once()
        with m.database() as db:
            self.assertEqual(db.execute('SELECT count(*) FROM ldap_identities').fetchone()[0],1)
            self.assertEqual(db.execute('SELECT password_hash FROM local_credentials WHERE user_id=?',(uid,)).fetchone()[0].split(':')[0],'scrypt')

    def test_new_directory_user_is_ordinary_and_has_no_local_password(self):
        self.configure();lookup,user=self.directory()
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.assertEqual(self.login().status_code,303)
        me=self.call(self.client,'get','/api/me').json
        self.assertEqual(me['access']['role'],'user')
        with m.database() as db:self.assertIsNone(db.execute('SELECT 1 FROM local_credentials WHERE user_id=?',(me['user']['user_id'],)).fetchone())

    def test_no_password_fallback_and_no_user_creation_on_failure(self):
        test_local_auth.LocalAuthTests.create(self)
        self.configure()
        with patch.object(Directory,'authenticate',side_effect=LDAPCredentialsError()):
            self.assertEqual(self.login(password=test_local_auth.PASSWORD).status_code,401)
        self.assertIsNone(self.call(self.client,'get','/api/me').json['user'])
        with m.database() as db:self.assertEqual(db.execute('SELECT count(*) FROM ldap_identities').fetchone()[0],0)

    def test_invalid_bind_and_ambiguous_missing_identity_rejected(self):
        self.configure()
        for rows in ([],[entry(),entry('other@example.test')],[entry(email='')],[entry(subject='')]):
            lookup,user=self.directory(rows)
            with patch('ldap3.Connection',side_effect=[lookup,user]) as connect:
                self.assertEqual(self.login().status_code,401)
                self.assertEqual(connect.call_count,1)
        lookup,user=self.directory()
        from ldap3.core.exceptions import LDAPInvalidCredentialsResult
        user.bind.side_effect=LDAPInvalidCredentialsResult(result=49,description='invalidCredentials')
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.assertEqual(self.login().status_code,401)

    def test_unavailable_and_certificate_failure_are_sanitized(self):
        self.configure();lookup,user=self.directory()
        lookup.bind.side_effect=ssl.SSLCertVerificationError('secret diagnostic '+LOOKUP_PASSWORD)
        with patch('ldap3.Connection',side_effect=[lookup,user]):response=self.login()
        self.assertEqual(response.status_code,503)
        self.assertNotIn(LOOKUP_PASSWORD.encode(),response.data)
        self.assertIn(b'Other sign-in methods',response.data)

    def test_filter_escaping_and_empty_password(self):
        self.configure();lookup,user=self.directory()
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.login(identifier='*)(uid=*)')
        query=lookup.search.call_args.args[1]
        self.assertIn(r'\2a\29\28uid=\2a\29',query)
        with patch('ldap3.Connection') as connect:
            self.assertEqual(self.login(password='').status_code,401);connect.assert_not_called()

    def test_superadmin_cannot_be_acquired_from_directory(self):
        self.configure()
        with patch.object(Directory,'authenticate',return_value=dict(email='info@codynick.com',subject='uuid-root',name='Root')):
            self.assertEqual(self.login().status_code,403)

    def test_stable_identity_cannot_steal_other_email_account(self):
        self.configure()
        identity=dict(email='person@example.test',subject='uuid-1',name='Person')
        with patch.object(Directory,'authenticate',return_value=identity):self.assertEqual(self.login().status_code,303)
        with m.database() as db:db.execute("INSERT INTO users VALUES('other','Other','other@example.test')")
        identity['email']='other@example.test'
        with patch.object(Directory,'authenticate',return_value=identity):self.assertEqual(self.login().status_code,409)

    def test_connection_test_uses_unsaved_password_without_persisting(self):
        cfg=m.auth.settings();cfg['ldap_bind_password']=LOOKUP_PASSWORD
        lookup,user=self.directory([dict(type='searchResEntry',dn=cfg['ldap_base'],attributes={'objectClass':['organizationalUnit']})])
        self.assertEqual(self.call(self.admin,'post','/api/superadmin/ldap/test',headers=self.ah,json=cfg).status_code,403)
        with patch('ldap3.Connection',return_value=lookup):
            result=self.call(self.super,'post','/api/superadmin/ldap/test',headers=self.sh,json=cfg)
        self.assertEqual(result.status_code,200);self.assertEqual(m.auth.ldap_password(),'')
        self.assertFalse(m.auth.settings()['ldap_enabled'])
        with patch.object(Directory,'test',side_effect=LDAPUnavailable()):
            result=self.call(self.super,'post','/api/superadmin/ldap/test',headers=self.sh,json=cfg)
        self.assertEqual(result.status_code,502)

    def test_csrf_throttling_and_disabled_methods_independence(self):
        self.configure()
        self.assertEqual(self.call(self.client,'post','/auth/ldap',data=dict(identifier='person',password=USER_PASSWORD)).status_code,403)
        with patch.object(Directory,'authenticate',side_effect=LDAPCredentialsError()) as authenticate:
            for _ in range(10):self.assertEqual(self.login().status_code,401)
            self.assertEqual(self.login().status_code,429)
            self.assertEqual(authenticate.call_count,10)
        cfg=m.auth.settings();cfg['ldap_enabled']=False
        self.assertEqual(self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg).status_code,200)
        self.assertEqual(self.call(self.client,'get','/auth/ldap').status_code,403)
        self.assertEqual(self.call(self.client,'get','/superadmin/sign-in').status_code,200)
        self.assertEqual(self.call(self.client,'get','/auth/cas').status_code,302)

    def test_direct_bind_auto_creation_and_repeat_login(self):
        self.assertEqual(self.configure(ldap_auth_mode='direct',ldap_match_by='username',ldap_bind_password='').status_code,200)
        user=MagicMock();user.bind.return_value=True
        with patch('ldap3.Connection',return_value=user) as connection:
            self.assertEqual(self.login().status_code,303)
            self.assertEqual(connection.call_args.kwargs['user'],'uid=person,ou=people,dc=codynick,dc=com')
        me=self.call(self.client,'get','/api/me').json
        self.assertEqual(me['access']['role'],'user');self.assertEqual(me['user']['email'],'')
        uid=me['user']['user_id']
        with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login().status_code,303)
        self.assertEqual(self.call(self.client,'get','/api/me').json['user']['user_id'],uid)
        with m.database() as db:
            self.assertEqual(db.execute('SELECT user_id FROM platform_usernames WHERE username=?',('person',)).fetchone()[0],uid)
            self.assertIsNone(db.execute('SELECT 1 FROM local_credentials WHERE user_id=?',(uid,)).fetchone())

    def test_direct_matches_existing_local_username_and_blocks_admin(self):
        uid=test_local_auth.LocalAuthTests.create(self).json['id']
        self.configure(ldap_auth_mode='direct',ldap_match_by='username',ldap_bind_password='')
        user=MagicMock();user.bind.return_value=True
        with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login().status_code,303)
        me=self.call(self.client,'get','/api/me').json
        self.assertEqual(me['user']['user_id'],uid);self.assertEqual(me['user']['email'],'person@example.test')
        with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login(identifier='admin').status_code,403)

    def test_direct_wrong_password_creates_nothing_and_template_validation(self):
        self.configure(ldap_auth_mode='direct',ldap_match_by='username',ldap_bind_password='')
        user=MagicMock();user.bind.return_value=False
        with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login(identifier='newuser').status_code,401)
        with m.database() as db:self.assertIsNone(db.execute("SELECT 1 FROM platform_usernames WHERE username='newuser'").fetchone())
        for template in ('uid=no-placeholder,dc=example,dc=com','uid={username}{username},dc=example,dc=com','{bad}'):
            self.assertEqual(self.configure(ldap_user_dn=template).status_code,400)
        self.assertEqual(self.configure(ldap_auth_mode='direct',ldap_match_by='email').status_code,400)

    def test_search_username_match_allows_missing_email(self):
        self.configure(ldap_match_by='username')
        lookup,user=self.directory([entry(email='')])
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.assertEqual(self.login().status_code,303)
        self.assertEqual(self.call(self.client,'get','/api/me').json['user']['email'],'')


if __name__=='__main__':unittest.main()
