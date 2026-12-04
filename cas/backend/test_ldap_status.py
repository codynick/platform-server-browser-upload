import unittest
from unittest.mock import patch
from ldap_auth import Directory
import test_ldap_auth as ldap_tests
entry = ldap_tests.entry
import test_local_auth
m = test_local_auth.m

class LDAPStatusTests(unittest.TestCase):
    setUp = ldap_tests.LDAPTests.setUp
    call = ldap_tests.LDAPTests.call
    configure = ldap_tests.LDAPTests.configure
    login = ldap_tests.LDAPTests.login
    directory = ldap_tests.LDAPTests.directory

    def test_defaults_and_validation(self):
        cfg=m.auth.settings()
        self.assertFalse(cfg['ldap_status_check'])
        self.assertEqual(cfg['ldap_status_attribute'],'kflag')
        self.assertEqual(cfg['ldap_status_allowed_value'],'0')
        for change in ({'ldap_status_check':'true'}, {'ldap_status_attribute':'kflag)(uid=*'},
                       {'ldap_status_allowed_value':''}, {'ldap_status_allowed_value':' 0'},
                       {'ldap_status_allowed_value':'0\x00'}):
            self.assertEqual(self.configure(**change).status_code,400)
        self.assertEqual(self.configure(ldap_status_check=True).status_code,200)
        self.assertTrue(m.auth.settings()['ldap_status_check'])

    def test_lookup_status_after_password_before_provisioning(self):
        self.configure(ldap_status_check=True)
        for flag in (['1'], [], ['0','1'], [None], ['00']):
            with self.subTest(flag=flag):
                row=entry();row['attributes']['kflag']=flag
                lookup,user=self.directory([row])
                with patch('ldap3.Connection',side_effect=[lookup,user]) as connect:
                    result=self.login()
                    self.assertEqual(result.status_code,401)
                    self.assertIn(b'User access denied.',result.data)
                    self.assertEqual(connect.call_count,2)
                with m.database() as db:
                    self.assertEqual(db.execute('SELECT count(*) FROM ldap_identities').fetchone()[0],0)
        row=entry();row['attributes']['KFLAG']=[0]
        lookup,user=self.directory([row])
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.assertEqual(self.login().status_code,303)
        self.assertIn('kflag',lookup.search.call_args.kwargs['attributes'])

    def test_direct_bind_reads_status_and_fails_closed(self):
        self.configure(ldap_status_check=True,ldap_auth_mode='direct',ldap_match_by='username')
        for rows in ([], [dict(type='searchResEntry',attributes={})],
                     [dict(type='searchResEntry',attributes={'kflag':['1']})]):
            lookup,user=self.directory();user.response=rows
            with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login().status_code,401)
        lookup,user=self.directory();user.response=[dict(type='searchResEntry',attributes={'kflag':[b'0']})]
        with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login().status_code,303)
        self.assertEqual(user.search.call_args.kwargs['attributes'],['kflag'])
        from ldap3 import BASE
        self.assertEqual(user.search.call_args.kwargs['search_scope'],BASE)

    def test_disabled_check_does_not_require_attribute(self):
        self.configure(ldap_status_check=False)
        lookup,user=self.directory()
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.assertEqual(self.login().status_code,303)
        self.assertNotIn('kflag',lookup.search.call_args.kwargs['attributes'])

    def test_custom_attribute_and_value(self):
        self.configure(ldap_status_check=True,ldap_status_attribute='accountState',ldap_status_allowed_value='active')
        row=entry();row['attributes']['accountState']=['active'];lookup,user=self.directory([row])
        with patch('ldap3.Connection',side_effect=[lookup,user]):self.assertEqual(self.login().status_code,303)

    def test_local_login_and_existing_session_unaffected(self):
        test_local_auth.LocalAuthTests.create(self)
        self.configure(ldap_status_check=True)
        with patch.object(Directory,'authenticate',side_effect=AssertionError('LDAP must not be called')):
            result=test_local_auth.LocalAuthTests.signin(self)
            self.assertEqual(result.status_code,303)
            self.assertIsNotNone(self.call(self.client,'get','/api/me').json['user'])
            self.assertEqual(self.call(self.client,'get','/auth/cas').status_code,302)

    def test_status_read_error_issues_no_session(self):
        self.configure(ldap_status_check=True,ldap_auth_mode='direct',ldap_match_by='username')
        lookup,user=self.directory();user.search.side_effect=RuntimeError('read denied')
        with patch('ldap3.Connection',return_value=user):self.assertEqual(self.login().status_code,503)
        self.assertIsNone(self.call(self.client,'get','/api/me').json['user'])

    def test_wrong_password_keeps_credentials_message(self):
        self.configure(ldap_status_check=True)
        row=entry();row['attributes']['kflag']=['1'];lookup,user=self.directory([row])
        from ldap3.core.exceptions import LDAPInvalidCredentialsResult
        user.bind.side_effect=LDAPInvalidCredentialsResult(result=49,description='invalidCredentials')
        with patch('ldap3.Connection',side_effect=[lookup,user]):result=self.login()
        self.assertEqual(result.status_code,401)
        self.assertIn(b'Username/email or password is incorrect.',result.data)
        self.assertNotIn(b'User access denied.',result.data)

    def test_defaults_preview_requires_super_and_does_not_save(self):
        self.configure(ldap_status_check=True,ldap_label='Custom school')
        path='/api/superadmin/authentication/defaults'
        self.assertEqual(self.call(self.admin,'get',path).status_code,403)
        before=m.auth.settings()
        result=self.call(self.super,'get',path)
        self.assertEqual(result.status_code,200)
        defaults=result.json['settings']
        self.assertFalse(defaults['ldap_status_check'])
        self.assertFalse(defaults['ldap_enabled'])
        self.assertEqual(defaults['ldap_label'],'Organization account')
        self.assertEqual(defaults['revision'],before['revision'])
        self.assertEqual(m.auth.settings(),before)
        self.assertTrue(m.auth.ldap_password())

    def test_save_defaults_clears_lookup_secret_preserves_users(self):
        self.configure(ldap_status_check=True)
        test_local_auth.LocalAuthTests.create(self)
        defaults=self.call(self.super,'get','/api/superadmin/authentication/defaults').json['settings']
        defaults.update(ldap_clear_bind_password=True,ldap_bind_password='')
        result=self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=defaults)
        self.assertEqual(result.status_code,200)
        self.assertEqual(m.auth.ldap_password(),'')
        self.assertFalse(result.json['settings']['ldap_status_check'])
        self.assertFalse(result.json['settings']['ldap_password_configured'])
        with m.database() as db:self.assertIsNotNone(db.execute("SELECT 1 FROM platform_usernames WHERE username='person'").fetchone())

    def test_clear_secret_validation_and_atomicity(self):
        self.configure()
        for change in ({'ldap_clear_bind_password':'true'}, {'ldap_clear_bind_password':True}):
            cfg=m.auth.settings();cfg.update(change)
            result=self.call(self.super,'put','/api/superadmin/authentication',headers=self.sh,json=cfg)
            self.assertEqual(result.status_code,400)
            self.assertTrue(m.auth.ldap_password())

    def test_directory_timeouts_allow_slow_tls(self):
        import ldap_auth, ssl
        cfg=m.auth.settings();cfg.update(ldap_auth_mode='direct')
        directory=Directory(cfg,'')
        self.assertEqual(directory.server.connect_timeout,15)
        self.assertEqual(directory.server.tls.sni,'portal.codynick.com')
        with patch('socket.create_connection') as connect, patch('ssl.create_default_context') as context:
            directory.test()
            self.assertEqual(connect.call_args.kwargs['timeout'],15)
            context.assert_called_once()
            context.return_value.wrap_socket.assert_called_once()
        with patch('ldap3.Connection') as connection:
            connection.return_value.bind.return_value=True
            directory.connect('uid=test,dc=example,dc=com','test-password',user=True)
            self.assertEqual(connection.call_args.kwargs['receive_timeout'],15)
            self.assertEqual(connection.call_args.args[0].tls.validate,ssl.CERT_REQUIRED)

if __name__=='__main__': unittest.main()
