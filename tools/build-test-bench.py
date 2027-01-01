"""Build the complete hardware test bench from a shared Blocks/Python description."""
from pathlib import Path
import importlib.util,json,zipfile,hashlib
r=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('B',r/'tools/build-zone-examples.py');B=importlib.util.module_from_spec(spec);spec.loader.exec_module(B)
V=B.var;eq=lambda a,b:B.op(a,'==',b);seq=B.sequence;cond=B.condition
p=B.Project(0,'HW + Dash','CJP Production Test Bench',
 'Open Dashboard. Monitor sensors and test the outputs. Matrix continuous test lights one new pixel per loop, clears after all 64 and repeats; switch off to return to manual matrix controls. Test RGB LEDs briefly pauses polling for the red, green and blue sequence. Zero is the missing-sensor fallback and can also be a valid reading. Legacy sensor presence and unacknowledged outputs must be verified physically. Stop leaves display outputs in their last state.',
 required='CJP, temperature, ultrasonic, Air Temp/Hum, motion, light, Soil Moisture ID104, standalone seven-segment, LED matrix and Sound Player with matching SD card')
p.id='test-bench-cjp';p.title='CJP Production Test Bench'
p.help += ' Select Audio recording and Play selected audio for additional recordings without interrupting polling. Volume 0 is silent; positive slider values map to 40-100 percent.'
# The dashboard accepts at most 100 choices. Include every catalogued recording in folders 01/03/04 and all English phrases other than Hello (already available).
catalog=json.loads((r/'simulator/dfplayer/catalog.json').read_text(encoding='utf-8'))
recordings=[]
for item in catalog['tracks']:
 folder,track=item['folder'],item['track']
 if folder not in (1,3,4) and not (folder==10 and track!=1):continue
 label=item['label']
 if label.startswith('Folder '):
  stem=Path(item['source']).stem
  label=stem.split('-',1)[1] if '-' in stem else 'Recording'
 recordings.append((f'{folder:02d}/{track:03d} - {label}',folder,track))
assert len(recordings)<=100 and len({label for label,_,_ in recordings})==len(recordings)

def hardware(kind,py,fields=None,**inputs):return B.stmt('await hardware.'+py,B.block(kind,{'TARGET':'HARDWARE',**(fields or {})},**{k:B.val(v).node for k,v in inputs.items()}))
def info(name,text):return B.output(name,text)
def df(kind,wait=False,**kw):
 fields={'TARGET':'HARDWARE'};inputs={};args=[]
 for k,v in kw.items():
  if k in ['volume','folder','track']:
   e=B.val(v);inputs[k]=e.node;args.append(k+'='+e.py)
  else:fields[k]=v;args.append(k+'='+repr(v))
 method={'track':'play_track','volume':'set_volume','control':'control','phrase':'say_phrase','persian':'say_persian'}[kind]
 args=[a.replace("mode='standard'",'large=False') for a in args]
 if wait:args.append('wait=True')
 return B.stmt('await hardware.dfplayer.'+method+'('+', '.join(args)+')',B.block('cn_df_'+kind+('_wait' if wait else ''),fields,**inputs))
def tapped(name,body):return cond(B.dash_read(name,'tap'),body)
readings=[('Probe temperature (C)','temperature',-55,125,B.sensor('hardware','temperature')),
 ('Distance (cm)','ultrasonic',0,400,B.sensor('hardware','ultrasonic')),
 ('Air temperature (C)','air',-55,125,B.Expr('await hardware.air.temperature.read()',B.block('cn_air_temperature',{'TARGET':'HARDWARE'}))),
 ('Air humidity (%)','air',0,100,B.Expr('await hardware.air.humidity.read()',B.block('cn_air_humidity',{'TARGET':'HARDWARE'}))),
 ('Motion','motion',0,1,B.Expr('await hardware.motion.read()',B.block('cn_motion_detect',{'TARGET':'HARDWARE'}))),
 ('Light (%)','light',0,100,B.Expr('await hardware.light.read()',B.block('cn_light_read',{'TARGET':'HARDWARE'}))),
 ('Soil moisture (%)','soil',0,100,B.sensor('hardware','soil'))]
p.widget('Test RGB LEDs','button')
p.widget('CJP joystick','info',initial='Press Run, then move the joystick or press its center')
for name,key,lo,hi,expr in readings:
 p.widget(name,'led' if key=='motion' else 'gauge',minimum=lo,maximum=hi).widget(name+' history','graph')
for name,kind,args in [
 ('7seg Display number','slider',dict(minimum=-999,maximum=9999,initial=1234)),('Apply 7seg Display','button',{}),('7seg Display digit test','button',{}),('Clear 7seg Display','button',{}),('Show 7SEG','button',{}),
 ('Matrix continuous test','switch',dict(initial=False)),('Matrix pattern','slider',dict(minimum=0,maximum=2,initial=1)),('Apply matrix','button',{}),('Matrix HELLO','button',{}),('Clear matrix','button',{}),
 ('Volume (%)','slider',dict(minimum=0,maximum=100,initial=30)),('Play Hello','button',{}),('Play selected audio','button',{}),('Pause sound','button',{}),('Resume sound','button',{}),('Stop sound','button',{})]:
 if name=='Volume (%)':
  choices=['English','Arabic','German','French','Persian','All languages'];name_select='Sound language'
  p.widgets[name_select]={**p.widgets['CJP joystick'],'id':name_select,'title':name_select,'type':'select','value':'English','options':[dict(label=c,value=c) for c in choices]}
  p.setup.append(B.Statement([f'dashboard.select({name_select!r}, {choices!r})'],[B.block('dash_create_select',{'NAME':name_select,'TITLE':name_select}),B.block('dash_options',{'NAME':name_select,'OPTIONS':' | '.join(choices)})]))
 if name=='Play selected audio':
  choices=[label for label,_,_ in recordings];name_select='Audio recording'
  p.widgets[name_select]={**p.widgets['CJP joystick'],'id':name_select,'title':name_select,'type':'select','value':choices[0],'options':[dict(label=c,value=c) for c in choices]}
  p.setup.append(B.Statement([f'dashboard.select({name_select!r}, {choices!r})'],[B.block('dash_create_select',{'NAME':name_select,'TITLE':name_select}),B.block('dash_options',{'NAME':name_select,'OPTIONS':' | '.join(choices)})]))
 p.widget(name,kind,**args)
# The CJP's own devices have dashboard controls alongside the chain gadgets.
for name,kind,args in [
 ('CJP buzzer duration (ms)','slider',dict(minimum=50,maximum=1000,step=50,initial=250)),
 ('CJP buzzer test','button',{})]:p.widget(name,kind,**args)
p.widget('Motion events','info')
p.setup += [B.assign('motion_events',0),B.assign('last_motion',False),B.assign('last_volume',-1),B.assign('matrix_next',0),B.assign('matrix_active',False),info('CJP joystick','Waiting for joystick')]
p.loop=[]
for i,(name,key,lo,hi,expr) in enumerate(readings):
 var='reading_'+str(i);p.loop += [B.assign(var,expr),B.output(name,V(var),'led' if key=='motion' else 'gauge'),B.output(name+' history',V(var),'graph')]
 if key=='motion':p.loop += [cond(B.op(V(var),'and',B.Expr('(not last_motion)',B.block('logic_negate',BOOL=V('last_motion').node))),B.assign('motion_events',B.op(V('motion_events'),'+',1))),B.assign('last_motion',V(var)),info('Motion events',V('motion_events'))]
p.loop += [tapped('Show 7SEG',hardware('cn_seven_segment_display_value',"seven_segment.show_text('7SEG')",{'device':"'STANDALONE'"},value='7SEG')),tapped('Apply 7seg Display',B.display('hardware',B.dash_read('7seg Display number'))),tapped('7seg Display digit test',seq(*(step for value in [888.8,88.88,8.888] for step in [B.display('hardware',value),B.wait(1)]))),tapped('Clear 7seg Display',hardware('cn_seven_segment_display_value',"seven_segment.show_text('    ')",{'device':"'STANDALONE'"},value='    '))]
clear=hardware('cn_led_matrix_clear','matrix.clear()')
corners=seq(*(hardware('cn_led_matrix_set_pixel',f'matrix.pixel({x}, {y}, True)',{'state':'True'},x=x,y=y) for x,y in [(0,0),(7,0),(0,7),(7,7)]))
diagonal=seq(*(hardware('cn_led_matrix_set_pixel',f'matrix.pixel({i}, {i}, True)',{'state':'True'},x=i,y=i) for i in range(8)))
# Consume manual button clicks every iteration so ignored clicks never replay.
p.loop += [B.assign('matrix_apply',B.dash_read('Apply matrix','tap')),B.assign('matrix_hello',B.dash_read('Matrix HELLO','tap')),B.assign('matrix_clear',B.dash_read('Clear matrix','tap'))]
row=B.Expr('math.floor(matrix_next / 8)',B.block('math_round',{'OP':'ROUNDDOWN'},NUM=B.op(V('matrix_next'),'/',8).node))
next_pixel=seq(B.assign('matrix_y',row),B.assign('matrix_x',B.op(V('matrix_next'),'-',B.op(V('matrix_y'),'*',8))),hardware('cn_led_matrix_set_pixel','matrix.pixel(matrix_x, matrix_y, True)',{'state':'True'},x=V('matrix_x'),y=V('matrix_y')),B.assign('matrix_next',B.op(V('matrix_next'),'+',1)))
continuous=seq(cond(eq(V('matrix_active'),False),seq(clear,B.assign('matrix_next',0))),cond(B.op(V('matrix_next'),'<',64),next_pixel,seq(clear,B.assign('matrix_next',0))),B.assign('matrix_active',True))
manual=seq(cond(V('matrix_active'),clear),B.assign('matrix_active',False),B.assign('matrix_next',0),cond(V('matrix_apply'),seq(clear,B.assign('pattern',B.dash_read('Matrix pattern')),cond(eq(V('pattern'),1),corners),cond(eq(V('pattern'),2),diagonal))),cond(V('matrix_hello'),hardware('cn_led_matrix_display_text',"matrix.text('HELLO', speed='medium')",{'text':'HELLO','speed':"'medium'"})),cond(V('matrix_clear'),clear))
p.loop.append(cond(B.dash_read('Matrix continuous test','toggle'),continuous,manual))
p.loop += [B.assign('volume',B.dash_read('Volume (%)')),cond(B.Expr('(volume != last_volume)',B.block('logic_compare',{'OP':'NEQ'},A=V('volume').node,B=V('last_volume').node)),seq(cond(eq(V('volume'),0),B.assign('output_volume',0),B.assign('output_volume',B.op(40,'+',B.op(.6,'*',V('volume'))))),df('volume',volume=V('output_volume')),B.assign('last_volume',V('volume'))))]
language_read=B.Expr("await dashboard.value('Sound language')",B.block('dash_select_value',{'NAME':'Sound language'}))
hello_steps=[B.assign('hello_language',language_read)]
for language in ['English','Arabic','German','French','Persian']:
 play=df('persian',True,phrase='سلام') if language=='Persian' else df('phrase',True,phrase='Hello',language=language)
 hello_steps.append(cond(B.op(eq(V('hello_language'),language),'or',eq(V('hello_language'),'All languages')),play))
p.loop.append(tapped('Play Hello',seq(*hello_steps)))
selected=B.Expr("await dashboard.value('Audio recording')",B.block('dash_select_value',{'NAME':'Audio recording'}))
p.loop.append(tapped('Play selected audio',seq(B.assign('selected_audio',selected),*(cond(eq(V('selected_audio'),label),df('track',folder=folder,track=track,mode='standard')) for label,folder,track in recordings))))
for name,action in [('Pause sound','pause'),('Resume sound','resume'),('Stop sound','stop')]:p.loop.append(tapped(name,df('control',action=action)))
# One RGB control: fill all LEDs, then hold each primary color for two seconds.
def rgb_fill(color):
 body=seq(hardware('cn_rgb_matrix_set',f'led.set_color({color!r}, index=rgb_index)',{'color':color},led=V('rgb_index')),B.assign('rgb_index',B.op(V('rgb_index'),'+',1)))
 return seq(B.assign('rgb_index',0),B.Statement(['while rgb_index < 16:']+['    '+line for line in body.lines],[B.block('controls_whileUntil',{'MODE':'WHILE'},BOOL=B.op(V('rgb_index'),'<',16).node,DO=B.chain(body.nodes))]))
rgb_test=seq(*(statement for color in ['#FF0000','#00FF00','#0000FF'] for statement in [rgb_fill(color),B.wait(2)]),B.led('hardware','off'))
p.loop.insert(0,tapped('Test RGB LEDs',rgb_test))
p.loop.insert(1,info('CJP joystick',B.Expr('await hardware.joystick.states()',B.block('cn_joystick_states',{'TARGET':'HARDWARE','device':"'CJP'"}))))
p.loop += [
 tapped('CJP buzzer test',hardware('cn_sound_play_until_done',"sound.play('C4', duration_ms="+B.dash_read('CJP buzzer duration (ms)').py+")",{'note':'C4'},duration_ms=B.dash_read('CJP buzzer duration (ms)')))]
p.loop.append(B.wait(.5))
# Reduce value text on the compact cards; preserve graph formatting.
for name,w in p.widgets.items():
 if w['type']!='graph':
  w['font_size']=24
  p.setup.append(B.stmt(f'dashboard.font({name!r}, size=24)', B.block('dash_font',{'NAME':name,'FONT':'Arial','SIZE':24,'HORIZONTAL':'left','VERTICAL':'top'})))
p.setup += [B.stmt(f'dashboard.graph({name!r}, history=200)', B.block('dash_history', {'NAME':name,'COUNT':200})) for name,w in p.widgets.items() if w['type']=='graph']
entry=p.write();entry['category']='Test Benches'
cat=r/'blocks/python-examples.json';data=json.loads(cat.read_text(encoding='utf-8'));data[p.id]=entry;cat.write_bytes(B.json_bytes(data))
archive=r/'blocks'/entry['archive']
with zipfile.ZipFile(archive) as z:payload={n:z.read(n) for n in z.namelist()}
# Use numeric 0/1 on the motion graph in both runtimes (graph validation is numeric).
source=payload['programs/main.py'].decode().replace('from codynick import','import math\nfrom codynick import',1);source=source.replace("dashboard.append('Motion history', reading_4)","dashboard.append('Motion history', int(reading_4))")
ws=json.loads(payload['programs/blocks.json'])
def fix(n):
 if isinstance(n,dict):
  if n.get('type')=='dash_append' and n.get('fields',{}).get('NAME')=='Motion history':n['inputs']['VALUE']['block']=B.block('math_arithmetic',{'OP':'MULTIPLY'},A=V('reading_4').node,B=B.val(1).node)
  for v in n.values():fix(v)
 elif isinstance(n,list):
  for v in n:fix(v)
fix(ws);payload['programs/blocks.json']=B.json_bytes(ws);payload['programs/main.py']=source.encode()
# Longer graph retention and predictable saved rows; widgets are visible before Run.
live=json.loads(payload['state/live.json'])
for w in live['widgets'].values():
 if w['type']=='graph':w['limit']=200;w['value']='[]'
payload['state/live.json']=B.json_bytes(live)
layout={};x=0;y=0
for name,w in p.widgets.items():
 width=4 if w['type']=='graph' else 3
 if x+width>12:x=0;y+=2
 layout[name]=dict(x=x,y=y,w=width,h=2);x+=width
payload['state/dashboard-layout.json']=B.json_bytes(layout)
manifest=json.loads(payload['manifest.json']);manifest['files']={n:hashlib.sha256(payload[n]).hexdigest() for n in manifest['files']};payload['manifest.json']=B.json_bytes(manifest)
with zipfile.ZipFile(archive,'w',zipfile.ZIP_DEFLATED) as z:
 for n,b in payload.items():z.writestr(n,b)
(r/'blocks/examples/test-bench-cjp.py').write_bytes(payload['programs/main.py'])
print('Built',archive,'with',len(live['widgets']),'widgets')
