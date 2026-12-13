"""Build three matching Blocks/Python Temperature Monitor Demo examples."""
from pathlib import Path
import importlib.util,json,zipfile,hashlib,ast
REPO=Path(__file__).resolve().parents[1]
OUT=REPO
spec=importlib.util.spec_from_file_location('B',REPO/'tools/build-zone-examples.py');B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
B.ROOT=OUT;(OUT/'blocks/examples').mkdir(parents=True,exist_ok=True)

def rounded(name):
    v=B.op(B.var(name),'*',10)
    # Math.round in Blocks is floor(x+0.5), including negative half values.
    rounded=B.Expr('math.floor('+v.py+' + 0.5)',B.block('math_round',{'OP':'ROUND'},NUM=v.node))
    return B.op(rounded,'/',10)

variants=[
 ('simulation','Simulation','Simulated temperature sensor to simulated seven-segment display. Change temperature using the sensor controls or the hot/cold cups. No physical board is needed.', '',['temperature','seven'], [('simulation','simulation','temperature')]),
 ('hardware','Hardware','Real temperature sensor to real standalone seven-segment display. Connect both gadgets to CJP. Simulation shows only CJP; the value appears on your physical display.', 'CJP, temperature sensor and standalone seven-segment display',[], [('hardware','hardware','temperature')]),
 ('mixed','Mixed','Real temperature appears on the simulated seven-segment display. No physical display is needed.', 'CJP and temperature sensor',['seven'], [('hardware','simulation','real_temperature')])]
catalog_path=REPO/'blocks/python-examples.json'
catalog=json.loads(catalog_path.read_text(encoding='utf-8'))
for order,(key,label,description,required,sim,routes) in enumerate(variants):
    project=B.Project(0,'HW' if key=='hardware' else 'Sim','Temperature Monitor',description+' Readings are rounded to one decimal place. Dashboard has one Temperature history graph with the latest 200 samples in degrees C. Refresh pause: 0.2 seconds.',required=required,simulation=sim)
    project.id='demo-temperature-monitor-'+{'simulation':'sim','hardware':'hw','mixed':'mixed'}[key];project.title='Temperature Monitor ('+label+')'
    graph='Temperature history (°C)'
    project.widget(graph,'graph');project.widgets[graph]['limit']=200
    project.setup[-1].lines=[f'dashboard.graph({graph!r}, history=200)']
    project.setup[-1].nodes.append(B.block('dash_history',{'NAME':graph,'COUNT':200}))
    project.loop=[]
    for sensor,target,name in routes:
        project.loop.extend([B.assign(name,B.sensor(sensor,'temperature')),B.display(target,rounded(name)),B.output(graph,rounded(name),'graph')])
    project.loop.append(B.wait(.2));entry=project.write()
    archive=OUT/'blocks'/entry['archive']
    with zipfile.ZipFile(archive) as z:payload={n:z.read(n) for n in z.namelist()}
    source=payload['programs/main.py'].decode().replace('from codynick import','import math\nfrom codynick import',1)
    compile(source,str(archive),'exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT);payload['programs/main.py']=source.encode()
    live=json.loads(payload['state/live.json'])
    live['scene']['temperature']=24.5
    live['scene']['gadgets']={'cjp':{'x':30,'y':35}}
    if sim:
        if key=='mixed':live['scene']['gadgets']['seven']={'x':395,'y':35}
        else:live['scene']['gadgets'].update(temperature={'x':395,'y':35},seven={'x':705,'y':35})
    payload['state/live.json']=B.json_bytes(live)
    payload['state/dashboard-layout.json']=B.json_bytes({graph:dict(x=0,y=0,w=12,h=3)})
    editor=json.loads(payload['state/editor.json']);editor['space']='simulator';payload['state/editor.json']=B.json_bytes(editor)
    sprite=json.loads(payload['state/sprite.json']);sprite['state']['visible']=False;payload['state/sprite.json']=B.json_bytes(sprite)
    payload['state/simulator-view.json']=B.json_bytes({'camera':{'scale':.47 if sim else .7,'x':12,'y':18},'selected':'seven' if key=='mixed' else 'temperature' if sim else 'cjp'})
    manifest=json.loads(payload['manifest.json']);manifest['files']={n:hashlib.sha256(payload[n]).hexdigest() for n in manifest['files']};payload['manifest.json']=B.json_bytes(manifest)
    target=archive
    with zipfile.ZipFile(target,'w',zipfile.ZIP_DEFLATED) as z:
        for n,data in payload.items():z.writestr(n,data)
    entry.update(demo=True,demoOrder=-3+order,category='Sensors')
    catalog[project.id]=entry
    print(target)
catalog_path.write_bytes(B.json_bytes(catalog))
