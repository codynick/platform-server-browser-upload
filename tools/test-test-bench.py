"""Execute the shipped Python bench with its real codynick API and a fake browser bridge."""
import asyncio,ast,importlib.util,json,sys,types
from pathlib import Path
r=Path(__file__).resolve().parents[1]
async def scenario(missing=False,continuous=False):
 widgets={};calls=[];cycle=0;iteration=0;primed=False;clock=0;window_start=0;notification_count=0;rgb_timeline=[]
 readings={'cn_temperature_read':24.5,'cn_ultrasonic_read':37.5,'cn_air_temperature':23.1,'cn_air_humidity':55,'cn_motion_detect':True,'cn_light_read':65,'cn_soil_read':42,'cn_joystick_states':'up, click'}
 def notify(op,raw):
  nonlocal window_start,notification_count
  if clock-window_start>1:window_start=clock;notification_count=0
  notification_count+=1
  assert notification_count<=200,'Python worker dashboard notification limit exceeded'
  a=json.loads(raw);v=a.get('args',{});name=v.get('name');action=a['action']
  if action=='clear':widgets.clear()
  elif action in ['gauge','graph','button','slider','toggle','led']:
   widgets[name]={'type':action,'value':v.get('initial',False if action in ['led','button'] else 0),'history':[]}
  elif action in ['show','set_led','set_slider','set_toggle']:widgets.setdefault(name,{'type':'info'})['value']=v['value']
  elif action=='select':widgets[name]={'type':'select','value':'English'}
  elif action=='options':
   widgets[name]['options']=v['options'];widgets[name]['value']=v['options'][0]['value']
  elif action=='font':widgets[name]['font_size']=v['size']
  elif action=='append':widgets[name]['history'].append(v['value'])
  else:raise AssertionError(a)
 async def request(op,raw):
  nonlocal iteration,primed,clock,cycle
  a=json.loads(raw)
  if not primed:
   primed=True
   for name in ([] if continuous else ['Apply 7seg Display','7seg Display digit test','Clear 7seg Display','Show 7SEG','Test RGB LEDs','CJP buzzer test','Apply matrix','Matrix HELLO','Clear matrix','Play Hello','Pause sound','Resume sound','Stop sound']):widgets[name]['clicked']=True
  if op=='gadget':
   block=a['block'];calls.append(a)
   if not continuous and block=='cn_joystick_states':
    cycle+=1
    if cycle<=6:
     widgets['Volume (%)']['value']=[0,1,25,50,75,100][cycle-1]
     widgets['Audio recording']['value']=next(o['value'] for o in widgets['Audio recording']['options'] if o['value'].startswith('03/001'))
     widgets['Play selected audio']['clicked']=True
   if continuous and block=='cn_joystick_states':
    cycle+=1;widgets['Matrix continuous test']['value']=cycle<=66
    if cycle==2:
     for name in ['Apply matrix','Matrix HELLO','Clear matrix']:widgets[name]['clicked']=True
    if cycle==69:widgets['Apply matrix']['clicked']=True
   if block=='cn_rgb_matrix_clear':rgb_timeline.append(('off',None))
   if block=='cn_rgb_matrix_set':rgb_timeline.append((a['args']['led'],a['args']['color']))
   if block=='cn_hardware_status':return json.dumps('Unavailable' if missing else 'Reading received; presence unverified')
   if block in readings:return json.dumps(False if missing and block in ['cn_motion_detect'] else '' if missing and block=='cn_joystick_states' else 0 if missing else readings[block])
   return 'null'
  if op=='dashboard':
   w=widgets[a['name']]
   if a['action']=='clicked':return json.dumps(w.pop('clicked',False))
   return json.dumps(w['value'])
  if op=='wait':
   clock+=a['seconds']
   if a['seconds']==1:return 'null'
   if a['seconds']==2:rgb_timeline.append(('wait',2));return 'null'
   iteration+=1
   return 'null'
  raise AssertionError(op)
 sys.modules['_codynick_bridge']=types.SimpleNamespace(request=request,notify=notify)
 spec=importlib.util.spec_from_file_location('codynick',r/'blocks/codynick.py');module=importlib.util.module_from_spec(spec);sys.modules['codynick']=module;spec.loader.exec_module(module)
 source=(r/'blocks/examples/test-bench-cjp.py').read_text(encoding='utf-8').replace('while True:',f'for _ in range({69 if continuous else 10}):')
 await eval(compile(source,'test-bench-cjp.py','exec',flags=ast.PyCF_ALLOW_TOP_LEVEL_AWAIT),{})
 if continuous:
  events=[('clear',) if c['block']=='cn_led_matrix_clear' else (c['args']['x'],c['args']['y']) for c in calls if c['block'] in ['cn_led_matrix_clear','cn_led_matrix_set_pixel']]
  expected=[('clear',)]+[(i%8,i//8) for i in range(64)]+[('clear',),(0,0),('clear',),('clear',),(0,0),(7,0),(0,7),(7,7)]
  assert events==expected,events
  assert not any(c['block']=='cn_led_matrix_display_text' for c in calls)
  assert len(widgets['Probe temperature (C) history']['history'])==69
  assert len(widgets['Soil moisture (%) history']['history'])==69
  print('PASS: Python continuous matrix full cycle/restart, sensor polling, ignored clicks, disable and manual recovery')
  return
 assert len(widgets['Audio recording']['options'])==99
 assert [c['args']['volume'] for c in calls if c['block']=='cn_df_volume']==[0,40.6,55,70,85,100]
 tracks=[c['args'] for c in calls if c['block']=='cn_df_track'];assert len(tracks)==6 and all(t=={'folder':3,'track':1,'mode':'standard'} for t in tracks),tracks
 assert not any(word in name for name in widgets for word in ['notes','result','Record PASS','Record FAIL','Next test','Reset results','Test instruction'])
 assert widgets['Soil moisture (%)']['value']==(0 if missing else 42)
 assert len(widgets['Motion history']['history'])==10
 assert widgets['Motion events']['value']==(0 if missing else 1)
 for block in ['cn_led_matrix_set_pixel','cn_led_matrix_display_text','cn_seven_segment_display','cn_seven_segment_display_value','cn_df_phrase_wait','cn_df_volume','cn_df_control','cn_rgb_matrix_set','cn_sound_play_until_done','cn_joystick_states']:assert any(c['block']==block for c in calls),block
 assert [c['args']['value'] for c in calls if c['block']=='cn_seven_segment_display' and c['args']['value'] in [888.8,88.88,8.888]]==[888.8,88.88,8.888]
 assert any(c['block']=='cn_seven_segment_display_value' and c['args']['value']=='7SEG' for c in calls)
 assert not any(name.endswith(' status') or name=='CJP link' for name in widgets)
 assert [name for name in widgets if 'joystick' in name.lower()]==['CJP joystick']
 assert widgets['CJP joystick']['value']==('' if missing else 'up, click')
 rgb=[c['args'] for c in calls if c['block']=='cn_rgb_matrix_set']
 assert {c['led'] for c in rgb}==set(range(16))
 expected=[]
 for color in ['#FF0000','#00FF00','#0000FF']:expected.extend([(i,color) for i in range(16)]+[('wait',2)])
 expected.append(('off',None))
 assert rgb_timeline==expected
 assert [name for name in widgets if 'RGB' in name or name.startswith(('CJP LED','CJP color','cjp_rgb'))]==['Test RGB LEDs']
 assert any(c['block']=='cn_sound_play_until_done' and c['args']['note']=='C4' and c['args']['duration_ms']==250 for c in calls)
 print('PASS: shipped Python bench and actual codynick API, all output controls, compact dashboard with notes/checklist removed, '+('zero fallback' if missing else 'live readings'))
asyncio.run(scenario());asyncio.run(scenario(True))

asyncio.run(scenario(continuous=True))
