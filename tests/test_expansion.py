import ast,asyncio,hashlib,importlib.util,json,sys,time,types,unittest,zipfile
from pathlib import Path
R=Path(__file__).resolve().parents[1]
class Done(Exception):pass
class Expansion(unittest.TestCase):
 def test_all_python_programs(self):
  catalog=json.loads((R/'blocks/python-examples.json').read_text(encoding='utf-8'))
  for key,e in catalog.items():
   if not key.startswith('learn-'):continue
   with self.subTest(project=key):
    with zipfile.ZipFile(R/'blocks'/e['archive']) as z:
     m=json.loads(z.read('manifest.json'))
     for n,h in m['files'].items():self.assertEqual(hashlib.sha256(z.read(n)).hexdigest(),h)
     code=z.read('programs/main.py').decode();widgets=json.loads(z.read('state/live.json'))['widgets']
    ticks=0;clock=0;stage={'x':0,'y':0,'size':100}
    async def request(op,payload):
     nonlocal ticks,clock
     a=json.loads(payload);args=a.get('args',{});action=a.get('action');result=None
     if op=='wait':
      clock+=a['seconds'];ticks+=1
      if ticks>12:raise Done()
     elif op=='gadget':
      self.assertIn(a['block'],['cn_temperature_read','cn_soil_read','cn_ultrasonic_read','cn_air_temperature','cn_air_humidity','cn_rgb_matrix_set','cn_rgb_matrix_clear'])
      result={'cn_temperature_read':22,'cn_soil_read':40,'cn_ultrasonic_read':50,'cn_air_temperature':22,'cn_air_humidity':55}.get(a['block'])
     elif op=='dashboard':result=ticks==1 if action in ['clicked','pressed'] else widgets[a['name']]['value']
     elif op=='sprite':
      if action in stage:result=stage[action]
      elif action in ['key_pressed','mouse_down','touching_edge']:result=False
      elif action=='go':stage.update(args)
      elif action=='set_size':stage['size']=args['size']
      elif action in ['change_x','change_y']:stage[action[-1]]+=args['amount']
     elif op=='ai':
      result='right' if action=='speech_next' else {'text':'CODY','confidence':90} if action=='read_text' else [{'label':'bottle','score':.9}] if action=='detect_objects' else None
     else:raise AssertionError(op)
     return json.dumps(result)
    def notify(op,payload):
     if op=='dashboard':
      a=json.loads(payload);args=a['args'];name=args.get('name')
      if a['action']=='slider':widgets[name]={'value':args['initial']}
    bridge=types.ModuleType('_codynick_bridge');bridge.request=request;bridge.notify=notify;sys.modules['_codynick_bridge']=bridge
    spec=importlib.util.spec_from_file_location('codynick',R/'blocks/codynick.py');api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api);sys.modules['codynick']=api
    old=time.monotonic;time.monotonic=lambda:clock
    try:
     with self.assertRaises(Done):asyncio.run(eval(compile(code,key,'exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),{}))
    finally:time.monotonic=old
if __name__=='__main__':unittest.main()
