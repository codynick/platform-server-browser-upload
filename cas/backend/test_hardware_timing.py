import unittest,json
import test_app
m=test_app.m

class HardwareTimingTests(unittest.TestCase):
    def setUp(self):
        test_app.Tests.setUp(self)
        self.headers=test_app.Tests.user(self,self.client,'1')
        m.hardware_timing_values()
        with m.database() as db:db.execute('UPDATE hardware_timing SET command_ms=5,read_ms=5,revision=1 WHERE id=1')

    def save(self,command=20,read=10,revision=1,headers=None,client=None):
        return (client or self.client).put('/api/superadmin/hardware-timing',base_url=m.ORIGIN,headers=self.headers if headers is None else headers,json=dict(command_ms=command,read_ms=read,revision=revision))

    def test_authorization_csrf_and_origin(self):
        self.assertEqual(self.save(headers={},client=m.app.test_client()).status_code,401)
        other=m.app.test_client();h=test_app.Tests.user(self,other,'ordinary-admin')
        with m.database() as db:db.execute("INSERT INTO account_access(user_id,role) VALUES('ordinary-admin','admin')")
        self.assertEqual(self.save(headers=h,client=other).status_code,403)
        self.assertEqual(self.save(headers={**self.headers,'X-CSRF-Token':'bad'}).status_code,403)
        self.assertEqual(self.save(headers={**self.headers,'Origin':'https://other.test'}).status_code,403)

    def test_defaults_validation_conflicts_and_reset(self):
        guest=m.app.test_client()
        self.assertEqual(guest.get('/api/platform/hardware-timing',base_url=m.ORIGIN).json,dict(command_ms=5,read_ms=5,revision=1))
        for invalid in [-1,201,True,1.5,'10',None]:
            self.assertEqual(self.save(command=invalid).status_code,400)
            self.assertEqual(self.save(read=invalid).status_code,400)
        self.assertEqual(self.save(command=0,read=200).status_code,200)
        self.assertEqual(self.save().status_code,409)
        self.assertEqual(self.save(command=5,read=5,revision=2).json,dict(command_ms=5,read_ms=5,revision=3))

    def test_factory_upgrade_and_explicit_settings(self):
        with m.database() as db:
            db.execute('DELETE FROM hardware_timing')
        self.assertEqual(m.hardware_timing_values(),dict(command_ms=5,read_ms=5,revision=1))
        with m.database() as db:
            db.execute('UPDATE hardware_timing SET command_ms=60,read_ms=60')
        self.assertEqual(m.hardware_timing_values(),dict(command_ms=5,read_ms=5,revision=2))
        self.save(command=60,read=60,revision=2)
        self.assertEqual(m.hardware_timing_values(),dict(command_ms=60,read_ms=60,revision=3))

    def test_saved_patch_values_survive_and_are_audited(self):
        self.save(command=12,read=7)
        m.init_access()
        self.assertEqual(m.hardware_timing_values(),dict(command_ms=12,read_ms=7,revision=2))
        with m.database() as db:row=db.execute("SELECT * FROM access_audit WHERE target='_hardware_timing'").fetchone()
        self.assertEqual(row['actor'],'1')
        self.assertEqual(json.loads(row['after_json'])['read_ms'],7)

if __name__=='__main__':unittest.main()
