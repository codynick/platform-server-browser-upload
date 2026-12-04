import unittest
import test_local_auth as local
m = local.m

class FeatureTests(unittest.TestCase):
    call = local.LocalAuthTests.call

    def setUp(self):
        local.LocalAuthTests.setUp(self)
        with m.database() as db:
            db.execute("UPDATE feature_settings SET body=?,revision=1 WHERE id=1", ('{"ai_visible":true}',))

    def test_default_public_and_superadmin_only(self):
        r = self.call(self.client, 'get', '/api/features')
        self.assertEqual(r.json['features'], {'ai_visible': True})
        self.assertEqual(r.headers['Cache-Control'], 'no-store')
        self.assertEqual(self.call(self.client, 'get', '/api/superadmin/features').status_code, 401)
        self.assertEqual(self.call(self.admin, 'get', '/api/superadmin/features').status_code, 403)

    def test_save_persistence_csrf_validation_and_stale_revision(self):
        payload = {'features': {'ai_visible': False}, 'revision': 1}
        path = '/api/superadmin/features'
        self.assertEqual(self.call(self.super, 'put', path, json=payload).status_code, 403)
        self.assertEqual(self.call(self.admin, 'put', path, headers=self.ah, json=payload).status_code, 403)
        before = self.call(self.super, 'get', '/api/superadmin/authentication').json
        r = self.call(self.super, 'put', path, headers=self.sh, json=payload)
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json['revision'], 2)
        self.assertFalse(self.call(self.client, 'get', '/api/features').json['features']['ai_visible'])
        self.assertEqual(self.call(self.super, 'get', '/api/superadmin/authentication').json, before)
        self.assertEqual(self.call(self.super, 'put', path, headers=self.sh, json=payload).status_code, 409)
        payload['revision'] = 2
        payload['features']['ai_visible'] = 'false'
        self.assertEqual(self.call(self.super, 'put', path, headers=self.sh, json=payload).status_code, 400)
        payload['features']['ai_visible'] = True
        self.assertEqual(self.call(self.super, 'put', path, headers=self.sh, json=payload).status_code, 200)
        self.assertTrue(self.call(self.client, 'get', '/api/features').json['features']['ai_visible'])

if __name__ == '__main__':
    unittest.main()
