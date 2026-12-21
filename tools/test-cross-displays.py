"""Mocked test for the shipped opposite-displays Python archive."""
import asyncio, ast, importlib.util, json, sys, types, zipfile
from pathlib import Path
r=Path(__file__).resolve().parents[1]
async def test():
    clock=0; calls=[]; count=0
    async def request(op,raw):
        nonlocal clock,count
        a=json.loads(raw)
        if op=='wait': clock+=a['seconds'];count+=1;return 'null'
        assert op=='gadget';calls.append((a['target'],a['block'],a['args']))
        if a['block']=='cn_temperature_read':return '27.4'
        if a['block']=='cn_ultrasonic_read':return '50' if count==0 else '123.4'
        return 'null'
    sys.modules['_codynick_bridge']=types.SimpleNamespace(request=request,notify=lambda *_:None)
    s=importlib.util.spec_from_file_location('codynick',r/'blocks/codynick.py');mod=importlib.util.module_from_spec(s);sys.modules['codynick']=mod;s.loader.exec_module(mod)
    with zipfile.ZipFile(r/'blocks/examples/Real-temperature-Sim-distance.codynick') as z: source=z.read('programs/main.py').decode()
    compile(source,'main.py','exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT)
    source=source.replace('while True:','for _ in range(12):').replace('time.monotonic()', 'mock_time()')
    await eval(compile(source,'main.py','exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),{'mock_time':lambda:clock})
    matrices=[a['text'] for t,b,a in calls if t=='HARDWARE' and b=='cn_led_matrix_display_text']
    assert matrices==['50 cm','123.4 cm'] or matrices==['50.0 cm','123.4 cm'],matrices
    assert any(t=='HARDWARE' and b=='cn_seven_segment_display' and a['value']==123.4 for t,b,a in calls)
    assert all(a['value']==27.4 for t,b,a in calls if t=='SIMULATION' and b=='cn_seven_segment_display')
    print('PASS: Python opposite displays, paced matrix updates, same distance to both displays')
asyncio.run(test())
