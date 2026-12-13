"""Execute bundled monitor Python through the real API with a mocked bridge."""
from pathlib import Path
import zipfile,json,hashlib,sys,types,importlib.util,ast
ROOT=Path(__file__).resolve().parents[1]
class Done(Exception):pass
catalog=json.loads((ROOT/'blocks/python-examples.json').read_text(encoding='utf-8'))
for key,target,gadgets in [('sim','SIMULATION',{'cjp','temperature','seven'}),('hw','HARDWARE',{'cjp'}),('mixed','SIMULATION',{'cjp','seven'})]:
    eid='demo-temperature-monitor-'+key
    with zipfile.ZipFile(ROOT/'blocks'/catalog[eid]['archive']) as z:
        assert z.testzip() is None
        manifest=json.loads(z.read('manifest.json'))
        for n,h in manifest['files'].items():assert hashlib.sha256(z.read(n)).hexdigest()==h
        source=z.read('programs/main.py').decode()
        live=json.loads(z.read('state/live.json'))
        graph='Temperature history (°C)'
        assert set(live['widgets'])=={graph} and live['widgets'][graph]['type']=='graph'
        assert live['widgets'][graph]['limit']==200 and live['widgets'][graph]['history']==[]
        assert set(live['scene']['gadgets'])==gadgets
        assert set(json.loads(z.read('state/dashboard-layout.json')))=={graph}
        assert json.loads(z.read('state/sprite.json'))['state']['visible'] is False
    for reading,expected in [(24.54,24.5),(-3.26,-3.3),(-0.05,0)]:
        calls=[];reads=[];notifications=[]
        async def request(op,body):
            a=json.loads(body)
            if op=='wait':assert a['seconds']==.2;raise Done()
            assert op=='gadget'
            if a['block']=='cn_temperature_read':reads.append(a['target']);return json.dumps(reading)
            assert a['block']=='cn_seven_segment_display';calls.append((a['target'],a['args']['value']));return 'null'
        bridge=types.ModuleType('_codynick_bridge');bridge.request=request;bridge.notify=lambda op,body:notifications.append((op,json.loads(body)));sys.modules['_codynick_bridge']=bridge
        spec=importlib.util.spec_from_file_location('codynick',ROOT/'blocks/codynick.py');api=importlib.util.module_from_spec(spec);spec.loader.exec_module(api);sys.modules['codynick']=api
        program=eval(compile(source,eid,'exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),{})
        try:program.send(None)
        except Done:pass
        finally:program.close()
        assert reads==['SIMULATION' if key=='sim' else 'HARDWARE']
        assert calls==[(target,expected)],(key,calls)
        assert [d['action'] for _,d in notifications]==['clear','graph','append']
        assert notifications[1][1]['args']==dict(name=graph,history=200)
        assert notifications[2][1]['args']==dict(name=graph,value=expected)
    print('PASS Python '+key+': targets, rounding, scene, pause and archive integrity')
