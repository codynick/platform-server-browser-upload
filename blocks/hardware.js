'use strict';
class CjpHardware {
 constructor(transport){this.t=transport;this.tail=Promise.resolve();this.requestRetries=new WeakMap();this.defaultRetries=new Map();}
 timing(key){return typeof window!=="undefined"?(window.CodyHardwareTiming?.get(key)??5):5;}
 queue(fn){const p=this.tail.then(fn);this.tail=p.catch(()=>{});return p;}
 unavailable(message){return Object.assign(Error(message),{code:'GADGET_UNAVAILABLE'});}
 async io(fn,signal){signal?.throwIfAborted();if(this.t.connected===false)throw this.unavailable('CJP disconnected');try{return await fn();}catch(e){signal?.throwIfAborted();throw this.unavailable(e.message);}}
 async send(text,signal,settleMs=this.timing('command_ms')){return this.queue(async()=>{signal?.throwIfAborted();await this.io(()=>this.t.send(text),signal);signal?.throwIfAborted();if(settleMs)await this.wait(settleMs,signal);});}
 wait(ms,signal){if(typeof window!=='undefined'&&window.CodyScheduler)return window.CodyScheduler.wait(ms,signal);return new Promise((resolve,reject)=>{signal?.throwIfAborted();const finish=()=>{signal?.removeEventListener('abort',abort);resolve();};const timer=setTimeout(finish,ms);const abort=()=>{clearTimeout(timer);signal?.removeEventListener('abort',abort);reject(signal.reason||Error('Stopped'));};signal?.addEventListener('abort',abort,{once:true});});}
 async request(text,prefix,signal){return this.queue(async()=>{
  const onboardJoystick = prefix === 'CN@@JOY@@05';
  try {
   return await this.requestOnce(text,prefix,signal,onboardJoystick);
  } catch (error) {
   if (!onboardJoystick || !error.replyTimeout || !this.t.connected) throw error;
   // Keep the single retry in the queue so another command cannot interleave.
   return this.requestOnce(text,prefix,signal,true);
  }
 });}
 async requestOnce(text,prefix,signal,onboardJoystick){
  signal?.throwIfAborted();let retries=signal?this.requestRetries.get(signal):this.defaultRetries;if(!retries){retries=new Map();this.requestRetries.set(signal,retries);}if((retries.get(prefix)||0)>Date.now())throw this.unavailable('No gadget reply; retry pending');let finish,timer,settled=false;
  const reply=new Promise((resolve,reject)=>{
   const onLine=e=>{if(e.detail.startsWith(prefix))finish(null,e.detail);};
   const onDisconnect=()=>finish(this.unavailable('CJP disconnected'));
   const onAbort=()=>finish(signal.reason||Error('Stopped'));
   finish=(error,line)=>{if(settled)return;settled=true;clearTimeout(timer);window.removeEventListener('cjp-line',onLine);window.removeEventListener('cjp-disconnected',onDisconnect);signal?.removeEventListener('abort',onAbort);if(!onboardJoystick && error?.code==='GADGET_UNAVAILABLE')retries.set(prefix,Date.now()+5000);else if(!error)retries.delete(prefix);error?reject(error):resolve(line);};
   window.addEventListener('cjp-line',onLine);window.addEventListener('cjp-disconnected',onDisconnect);signal?.addEventListener('abort',onAbort,{once:true});
  });
  const startTimeout=()=>{
   if(settled)return;
   timer=setTimeout(()=>{
    const error=this.unavailable('No gadget reply');
    error.replyTimeout=true;
    finish(error);
   },onboardJoystick ? 100 : 2500);
  };
  // Start the short reply window after transmission, avoiding overlapping writes.
  if(!onboardJoystick)startTimeout();
  const sending=this.io(()=>this.t.send(text),signal).then(()=>{
   if(onboardJoystick)startTimeout();
  },error=>finish(error));
  const line=await reply;
  await sending;await this.wait(this.timing('read_ms'),signal);signal?.throwIfAborted();return line.slice(prefix.length).replace(/_+$/,'');
 }
 number(v,min,max,label){v=Number(v);if(!Number.isFinite(v)||v<min||v>max)throw Error(`${label} must be ${min}–${max}`);return v;}
 integer(v,min,max,label){v=this.number(v,min,max,label);if(!Number.isInteger(v))throw Error(label+' must be an integer');return v;}
 device(v,kind){const map={CJP:5,STANDALONE:0,ULTRASEG:kind==='seven'?2:1};return map[v]??Number(v);}
 async call(type,a,signal){const send=s=>this.send(s,signal),read=(s,p)=>this.request(s,p,signal);switch(type){
 case 'cn_log':this.t.log('PROGRAM '+a.message);return;
 case 'cn_rgb_led_code':case 'cn_rgb_led_xy_code':{
 const colors=['#FF0000','#00FFFF','#0000FF','#FFFF00','#FF00FF','#00FF00','#FF8000','#FFFFFF'];
 const color=colors[this.integer(a.code,0,7,'Color code')];
 return type==='cn_rgb_led_xy_code'?this.call('cn_rgb_matrix_set_xy',{x:a.x,y:a.y,color},signal):this.call('cn_rgb_matrix_set',{led:a.led,color},signal);}
 case 'cn_rgb_led_percent':{
 const channel=(value,name)=>Math.round(this.number(value,0,100,name+' percent')*255/100).toString(16).padStart(2,'0');
 const color=('#'+channel(a.red,'Red')+channel(a.green,'Green')+channel(a.blue,'Blue')).toUpperCase();
 return this.call('cn_rgb_matrix_set',{led:a.led,color},signal);}
 case 'cn_rgb_matrix_set':case 'cn_rgb_matrix_set_xy':{const i=type.endsWith('_xy')?[[0,1,2,3],[7,6,5,4],[8,9,10,11],[15,14,13,12]][this.integer(a.y,0,3,'Y')][this.integer(a.x,0,3,'X')]:this.integer(a.led,0,15,'LED');const color=String(a.color).toUpperCase();if(!/^#[0-9A-F]{6}$/.test(color))throw Error('Color must be #RRGGBB');await this.send('CN@@RGB@@'+String(i).padStart(2,'0')+color,signal);this.t.preview(i,color);return;}
 case 'cn_rgb_matrix_clear':await send('CN@@RGBCLR@@');for(let i=0;i<16;i++)this.t.preview(i,'#000000');return;
 case 'cn_led_matrix_clear':return send('CN@@LCLR@@');
 case 'cn_led_matrix_on':case 'cn_led_matrix_off':case 'cn_led_matrix_set_pixel':{const x=this.integer(a.x,0,7,'X'),y=this.integer(a.y,0,7,'Y'),s=type.endsWith('_on')?1:type.endsWith('_off')?0:this.integer(a.state==='True'?1:a.state==='False'?0:a.state,0,1,'Pixel state');return send(`CN@@LPX@@${x}${y}${s}`);}
 case 'cn_led_matrix_display_value':case 'cn_led_matrix_display_text':{const text=String(a.text),speed=this.integer(({slow:0,medium:1,fast:2})[a.speed]??a.speed,0,2,'Speed');if(!/^[\x20-\x7e]{0,49}$/.test(text))throw Error('Matrix text must be at most 49 printable ASCII characters');return this.queue(async()=>{signal?.throwIfAborted();await this.io(()=>this.t.raw(`CN@@LTXT@@${speed}${String(text.length).padStart(2,'0')}${text}`),signal);await this.wait(100,signal);});}
 case 'cn_seven_segment_display_value':{
 if(typeof a.value!=='string')return this.call('cn_seven_segment_display',a,signal);
 const i=this.device(a.device,'seven');if(![0,2].includes(i))throw Error('Display device must be 0 or 2');
 const text=a.value.slice(0,4);if(!/^[\x20-\x7e]*$/.test(text))throw Error('Display text must use printable ASCII characters');
 return send(`CN@@7TXT@@${String(i).padStart(2,'0')}${text.padEnd(4,' ')}____`);}
 case 'cn_seven_segment_display':{const i=this.device(a.device,'seven');if(![0,2].includes(i))throw Error('Display device must be 0 or 2');this.number(a.value,-99999,999999,'Display value');const n=String(a.value);if(n.length>6||!/^-?\d+(\.\d+)?$/.test(n))throw Error('Display number must fit six characters');return send(`CN@@7SEG@@${String(i).padStart(2,'0')}${n.padEnd(6,' ')}__`);}
 case 'cn_sound_play':case 'cn_sound_play_until_done':{const m=/^([A-G])([#bB]?)(-?\d)$/.exec(String(a.note).trim());if(!m)throw Error('Use a note such as C4 or F#4');const semitones={C:0,D:2,E:4,F:5,G:7,A:9,B:11};const midi=(Number(m[3])+1)*12+semitones[m[1]]+(m[2]==='#'?1:m[2]?-1:0);const f=Math.round(440*2**((midi-69)/12));this.integer(f,30,5000,'Note frequency');const duration=this.integer(a.duration_ms,1,32767,'Duration in ms');await send(`CN@@BUZ@@${String(f).padStart(4,'0')}${String(duration).padStart(5,'0')}`);if(type.endsWith('until_done'))await this.wait(duration,signal);return;}
 case 'cn_air_temperature':case 'cn_air_humidity':{
 const humidity=type==='cn_air_humidity',prefix=humidity?'CN@@AIRH@@':'CN@@AIRT@@',raw=await read(prefix,prefix);
 if(raw==='ERR')throw this.unavailable('Air Temp/Hum is unavailable. Check its connection.');
 const value=Number(raw);if(!/^-?(?:\d+(?:\.\d+)?|\.\d+)$/.test(raw)||!Number.isFinite(value)||value<(humidity?0:-55)||value>(humidity?100:125))throw this.unavailable('Invalid air '+(humidity?'humidity':'temperature')+' reading');return value;}
 case 'cn_light_read':{const prefix='CN@@LIGHT@@';const raw=await read(prefix,prefix);
 if(raw==='ERR'||raw==='-1'||raw==='-1.0')throw this.unavailable('Light sensor is unavailable. Check its connection.');
 const value=Number(raw);if(!/^(?:\d+(?:\.\d+)?|\.\d+)$/.test(raw)||!Number.isFinite(value)||value<0||value>100)throw this.unavailable('Invalid light intensity reading');return value;}
 case 'cn_relay_set':case 'cn_relay_state':case 'cn_relay_led':{
  const prefix='CN@@RELAY@@';
  const isLed=type==='cn_relay_led',isRead=type==='cn_relay_state';
  const port=Number(a.port??1);
  if(!isLed&&port!==1&&port!==2)throw Error('Choose relay Port 1 or 2');
  const color=['red','yellow','green'].indexOf(a.color);
  if(isLed&&color<0)throw Error('Choose red, yellow or green');
  if(!isRead&&![0,1,true,false].includes(a.state))return;
  const on=a.state===1||a.state===true;
  // The CJP frame reserves one ASCII character for the command.
  const command=isRead?'R':isLed?'89ABCD'[2*color+Number(on)]:String(2*(port-1)+Number(on));
  const raw=await read(prefix+command,prefix);
  if(!/^[0-3]$/.test(raw))throw this.unavailable('Check Relay ID81 v2.1.0 and CodyPi 1.19.15 or later.');
  if(isLed)return;
  const active=Boolean(Number(raw)&(1<<(port-1)));
  if(isRead)return active;
  if(active!==on)throw this.unavailable('Relay ID81 did not confirm Port '+port);
  return;
 }
 case 'cn_trim_raw':case 'cn_trim_percent':case 'cn_trim_level':case 'cn_trim_segment':case 'cn_trim_buzzer':{
 const prefix='CN@@TRIM@@';let command='R',scale;
 const polarity=()=> 'H';
 const state=()=>{if(!['ON','OFF'].includes(a.state))throw Error('Trim Bar state must be ON or OFF');return a.state==='ON'?'1':'0';};
 if(type==='cn_trim_percent'){scale=this.integer(a.full_scale,1,65535,'Full scale');if(![1023,4095].includes(scale))throw Error('Trim Bar full scale must be 1023 or 4095');}
 if(type==='cn_trim_level')command='L'+String(this.integer(a.level,0,10,'Bar level')).padStart(2,'0')+polarity();
 if(type==='cn_trim_segment')command='S'+String(this.integer(a.segment,1,10,'Segment')).padStart(2,'0')+state()+polarity();
 if(type==='cn_trim_buzzer')command='B'+state();
 const raw=await read(prefix+command,prefix);
 if(command!=='R'){if(raw!=='OK')throw this.unavailable('Trim Bar ID101 I2C command failed. Check gadget and CodyPi firmware.');return;}
 if(!/^\d{1,5}$/.test(raw)||Number(raw)>65535)throw this.unavailable('Trim Bar ID101 reading unavailable or invalid.');
 const value=Number(raw);
 if(type==='cn_trim_raw')return value;
 if(value>scale)throw Error('Trim Bar raw value exceeds selected full scale. Check the raw reading and ADC range.');
 return Math.round(value*10000/scale)/100;
 }
 case 'cn_soil_read':{const raw=await read('CN@@SOIL@@','CN@@SOIL@@');const n=Number(raw);if(!raw.trim()||!Number.isFinite(n)||n<0||n>100)throw this.unavailable('Invalid soil reading');return n;}
 case 'cn_temperature_read':case 'cn_motion_detect':case 'cn_rfid_readuid':{const key={cn_temperature_read:'TEMP',cn_soil_read:'SOIL',cn_motion_detect:'PIR',cn_rfid_readuid:'RFID'}[type],prefix=`CN@@${key}@@`;const value=await read(prefix,prefix);if(key==='PIR'){if(!['0','1'].includes(value))throw this.unavailable('Invalid motion reading');return value==='1';}if(key==='RFID')return value;const n=Number(value);if(!value||!Number.isFinite(n))throw this.unavailable('Invalid '+key+' reading');return n;}
 case 'cn_ultrasonic_read':{const i=this.integer(this.device(a.device,'ultra'),0,1,'Ultrasonic device');const prefix='CN@@ULTRA@@'+String(i).padStart(2,'0');const v=await read(prefix,prefix);const n=Number(v);if(!v||!Number.isFinite(n))throw this.unavailable('Invalid distance');return n;}
 case 'cn_joystick_position':case 'cn_joystick_states':case 'cn_joystick_click':{const i=this.integer(this.device(a.device,'joy'),0,5,'Joystick device'),prefix='CN@@JOY@@'+String(i).padStart(2,'0');const v=await read(prefix,prefix);if(type.endsWith('_click'))return v.includes('C');if(type.endsWith('_position'))return v.includes({up:'U',down:'D',left:'L',right:'R'}[a.pos]);return [...v].map(c=>({U:'up',D:'down',L:'left',R:'right',C:'click',N:'neutral'}[c]||c)).join(', ');}
 default:throw Error('Unsupported hardware block: '+type);
 }}
}
if(typeof module!=='undefined')module.exports=CjpHardware;
else window.CjpHardware=CjpHardware;
