import json, unittest
import test_app
m=test_app.m
class ThemeTests(unittest.TestCase):
 def setUp(self):
  test_app.Tests.setUp(self)
  self.headers=test_app.Tests.user(self,self.client,'1')
  with m.database() as db:db.execute("UPDATE platform_appearance SET theme='default',revision=1")
 def save(self,client=None,headers=None,**data):
  return (client or self.client).put('/api/superadmin/theme',base_url=m.ORIGIN,headers=self.headers if headers is None else headers,json=data or dict(theme='codynick',revision=1))
 def test_public_default_and_authorization(self):
  guest=m.app.test_client()
  self.assertEqual(guest.get('/api/platform/theme',base_url=m.ORIGIN).json,dict(theme='default',revision=1))
  self.assertEqual(self.save(guest,{}).status_code,401)
  admin=m.app.test_client();headers=test_app.Tests.user(self,admin,'other')
  with m.database() as db:db.execute("INSERT INTO account_access(user_id,role) VALUES('other','admin')")
  self.assertEqual(self.save(admin,headers).status_code,403)
  self.assertEqual(self.save(headers={}).status_code,403)
 def test_validation_conflict_persistence_audit_and_restore(self):
  for data in [dict(theme='invalid',revision=1),dict(theme='codynick',revision=True),dict(theme='codynick',revision=1,extra=1)]:
   self.assertEqual(self.save(**data).status_code,400)
  self.assertEqual(self.save().status_code,200)
  self.assertEqual(self.save().status_code,409)
  m.init_access()
  self.assertEqual(self.client.get('/api/platform/theme',base_url=m.ORIGIN).json,dict(theme='codynick',revision=2))
  with m.database() as db:
   row=db.execute("SELECT * FROM access_audit WHERE target='_platform_theme'").fetchone()
   self.assertEqual(row['actor'],'1');self.assertEqual(json.loads(row['before_json'])['theme'],'default')
  self.assertEqual(self.save(theme='tabler',revision=2).json,dict(theme='tabler',revision=3))
  m.init_access()
  self.assertEqual(m.app.test_client().get('/api/platform/theme',base_url=m.ORIGIN).json,dict(theme='tabler',revision=3))
  self.assertEqual(self.save(theme='default',revision=3).json,dict(theme='default',revision=4))
if __name__=='__main__':unittest.main()
