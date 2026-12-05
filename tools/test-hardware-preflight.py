"""Check Python startup source analysis with real codynick library and fake RPC."""
import ast,asyncio,importlib.util,json,sys,types
from pathlib import Path
r=Path(__file__).resolve().parents[1];received=[]
async def request(op,data):
 assert op=='preflight';received.append(json.loads(data));return 'null'
sys.modules['_codynick_bridge']=types.SimpleNamespace(request=request,notify=lambda *a:None)
spec=importlib.util.spec_from_file_location('codynick',r/'blocks/codynick.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
async def test():
 await module._preflight('from codynick import hardware as h\nawait h.soil.read()\nawait h.ultrasonic.read(device="ULTRASEG")\nraise RuntimeError("must not execute during preflight")')
 ops=received[-1]['operations'];assert {o['type'] for o in ops}=={'cn_soil_read','cn_ultrasonic_read'};assert next(o for o in ops if o['type']=='cn_ultrasonic_read')['args']['device']=='ULTRASEG'
 await module._preflight('import codynick as c\nawait c.hardware.dfplayer.say_phrase("Hello", language="English")')
 assert received[-1]['operations'][0]['type']=='cn_df_busy'
 await module._preflight('from codynick import simulation\nawait simulation.soil.read()')
 assert received[-1]['operations']==[]
 await module._preflight((r/'blocks/examples/test-bench-cjp.py').read_text(encoding='utf-8'))
 assert {'cn_soil_read','cn_df_busy','cn_seven_segment_display','cn_air_temperature'}<={o['type'] for o in received[-1]['operations']}
 print('PASS: pre-execution Python analysis, aliases, module imports, device choice, simulation-only source, full bench inventory')
asyncio.run(test())
