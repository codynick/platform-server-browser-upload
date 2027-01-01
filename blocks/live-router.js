'use strict';
// Simulation only until the matching CodyPi firmware is released.
const FLOW_HARDWARE='The Flow Meter works in Simulation for now. Real hardware needs the next CodyPi update. Set the target to Simulation.';
class LiveRouter {
 constructor(hardware,store){this.hardware=hardware;this.t=hardware.t;this.store=store;this.token=null;this.runs=new WeakMap();this.fallbackRun={warned:new Set(),states:new Map()};}
 wait(ms,signal){return this.hardware.wait(ms,signal);}
 device(v,kind){if(typeof v==='string')v=v.replace(/^'|'$/g,'');return this.hardware.device(v,kind);}
 required(type,a,strict=true){if(type==='cn_log')return null;if(type.startsWith('cn_trim_'))return 'trimbar';if(type.startsWith('cn_relay_'))return 'relay';if(type.startsWith('cn_flow_'))return 'flow';if(type.startsWith('cn_df_'))return 'dfplayer';if(type.startsWith('cn_rgb_')||type.startsWith('cn_sound_'))return 'cjp';if(type.startsWith('cn_led_'))return 'matrix';if(type.startsWith('cn_joystick_')){const id=this.device(a.device,'joy');if(strict&&![0,5].includes(id))throw Error('Simulation supports joystick 0 (Standalone) or 5 (CJP).');return id===5?'cjp':'joystick';}if(type.startsWith('cn_seven_'))return this.device(a.device,'seven')===2?'ultraseg':'seven';return {cn_air_temperature:'air',cn_air_humidity:'air',cn_light_read:'light',cn_temperature_read:'temperature',cn_soil_read:'soil',cn_motion_detect:'motion',cn_rfid_readuid:'rfid',cn_ultrasonic_read:this.device(a.device,'ultra')===1?'ultraseg':'ultrasonic'}[type];}
 prepareScene(operations){
  if(!operations.some(op=>op.type!=='cn_log'&&op.type!=='cn_hardware_status'))return;
  const needed=new Set(['cjp']);
  for(const {type,args} of operations){
   if(type==='cn_log'||type==='cn_hardware_status')continue;
   const kind=this.required(type,args||{});
   if(!kind)throw Error('No simulator implementation for '+type);
   needed.add(kind);
  }
  const existing=this.store.read().scene.gadgets;
  if(needed.size===Object.keys(existing).length&&[...needed].every(k=>existing[k]))return;
  this.store.update(s=>{
   const scene=s.scene,previous=scene.gadgets;
   const gadgets={};
   for(const kind of needed)if(previous[kind])gadgets[kind]=previous[kind];
   // Place new boards beside the retained ones, without moving their controls.
   const size=kind=>kind==='cjp'?[390,480]:kind==='relay'?[280,400]:kind==='flow'?[520,440]:[350,440];
   for(const kind of needed){
    if(gadgets[kind])continue;
    let position;
    const [width,height]=size(kind);
    let best=Infinity;
    for(let y=40;y+height<=1500&&best>0;y+=80){
     for(let x=40;x+width<=1400;x+=80){
      let overlap=0;
      for(const [other,pos] of Object.entries(gadgets)){
       const [w,h]=size(other);
       overlap+=Math.max(0,Math.min(x+width,pos.x+w)-Math.max(x,pos.x))*Math.max(0,Math.min(y+height,pos.y+h)-Math.max(y,pos.y));
      }
      if(overlap<best){best=overlap;position={x,y};}
      if(!best)break;
     }
    }
    gadgets[kind]=position;
   }
   if(!gadgets.relay||!previous.relay)scene.relay=0;
   if(!gadgets.flow||!previous.flow)scene.water.volume=0;
   scene.gadgets=gadgets;
  });
 }
 check(type,a,target){if(type==='cn_log'||type==='cn_hardware_status')return;if(target==='HARDWARE'){if(type.startsWith('cn_flow_'))throw Error(FLOW_HARDWARE);if(!this.t.connected)throw Error('CJP disconnected. Connect CJP before running hardware code.');return;}if(target!=='SIMULATION')throw Error('Unknown block target: '+target);const gadget=this.required(type,a);if(!gadget)throw Error('No simulator implementation for '+type);if(!this.store.read().scene.gadgets[gadget])throw Error('Add '+(gadget==='flow'?'Flow Meter':gadget)+' to the simulation space before Run.');}
 runState(signal){if(!signal)return this.fallbackRun;let state=this.runs.get(signal);if(!state){state={warned:new Set(),states:new Map()};this.runs.set(signal,state);}return state;}
 status(device,signal){if(!this.t.connected)return 'CJP disconnected';if(device==='cjp')return 'Connected';return this.runState(signal).states.get(device)?.message||'Not tested';}
 fallback(type){return /motion|position|click|busy|df_wait/.test(type)?false:/rfid|states/.test(type)?'':0;}
 async startupCheck(operations,signal){
 const state=this.runState(signal);if(state.startupDone)return;signal?.throwIfAborted();
 const ops=operations.filter(o=>o.target==='HARDWARE'&&o.type!=='cn_log');
 if(ops.some(o=>o.type.startsWith('cn_flow_')))throw Error(FLOW_HARDWARE);
 if(ops.length&&!this.t.connected)throw Error('CJP disconnected. Connect CJP before running hardware code.');
 const seen=new Set(),missing=[];
 for(const op of ops){
  const key=this.required(op.type,op.args||{},false);if(!key||key==='cjp'||seen.has(key))continue;seen.add(key);
  const probe={trimbar:'cn_trim_raw',relay:'cn_relay_state',temperature:'cn_temperature_read',ultrasonic:'cn_ultrasonic_read',ultraseg:'cn_ultrasonic_read',air:'cn_air_temperature',motion:'cn_motion_detect',light:'cn_light_read',soil:'cn_soil_read',joystick:'cn_joystick_states',dfplayer:'cn_df_busy'}[key];
  if(!probe)continue; // Existing display/matrix writes have no presence acknowledgement.
  await this.call(probe,op.args||{},signal,'HARDWARE');
  if(key!=='trimbar'&&state.states.get(key)?.message.startsWith('Unavailable:'))missing.push(key);
 }
 signal?.throwIfAborted();state.startupDone=true;
 if(missing.length){const labels={temperature:'Temperature sensor',ultrasonic:'Ultrasonic',ultraseg:'UltraSeg',air:'Air Temp/Hum',motion:'Motion sensor',light:'Light sensor',soil:'Soil moisture',joystick:'Joystick',dfplayer:'Sound Player'};
  window.alert('Unavailable gadgets at program start:\n'+missing.map(k=>'• '+(labels[k]||k)).join('\n')+'\n\nThe program will continue with default readings. Some gadgets cannot report their presence.');}
 }
 async call(type,a,signal,target='HARDWARE'){
 signal?.throwIfAborted();
 if(target==='HARDWARE'&&type.startsWith('cn_flow_'))throw Error(FLOW_HARDWARE);
 if(target==='HARDWARE'&&type!=='cn_log'&&!this.t.connected)throw Error('CJP disconnected. Connect CJP before running hardware code.');
 if(type==='cn_hardware_status')return target==='SIMULATION'?'Simulation':this.status(a.device,signal);
 if(target!=='HARDWARE'||type==='cn_log')return this.callInner(type,a,signal,target);
 const key=this.required(type,a,false)||type,state=this.runState(signal);

 try{
  const value=await this.callInner(type,a,signal,target);
  const acknowledged=key==='trimbar'||key==='relay'||key==='air'||key==='light'||key==='dfplayer';
  state.states.set(key,{message:acknowledged?'Reply received':value===undefined?'Command sent; verify output':'Reading received; presence unverified'});return value;
 }catch(e){
  signal?.throwIfAborted();if(!this.t.connected)throw Error('CJP disconnected. Connect CJP before running hardware code.');if(e.code!=='GADGET_UNAVAILABLE'||key==='relay')throw e;
  state.states.set(key,{message:'Unavailable: '+e.message});
  if(key==='trimbar'){
   if(!state.warned.has(key)){
    state.warned.add(key);
    this.t.log?.('WARNING Trim Bar ID101 unavailable: '+e.message);
   }
   return type==='cn_trim_raw'||type==='cn_trim_percent'?-1:undefined;
  }
  if(!state.warned.has(key)){state.warned.add(key);this.t.log?.('WARNING '+key+': '+e.message+'; using default, continuing.');}
  return this.fallback(type);
 }
 }
 async callInner(type,a,signal,target='HARDWARE'){
 signal?.throwIfAborted();this.check(type,a,target);if(type.startsWith('cn_df_'))return window.CodyDFPlayer.call(type,a,signal,target,this);
 if(type==='cn_log'||target==='HARDWARE')return this.hardware.call(type,a,signal);
 // Reuse the firmware-frame validation path, but decode commands into simulation
 // state instead of touching serial. Sensor reads return the simulator's values.
 if(type.startsWith('cn_relay_')){
  const led=type==='cn_relay_led';
  const port=Number(a.port??1);
  const color=['red','yellow','green'].indexOf(a.color);
  if(led&&color<0)throw Error('Choose red, yellow or green');
  if(!led&&port!==1&&port!==2)throw Error('Choose relay Port 1 or 2');
  const bit=1<<(led?2+color:port-1);
  if(type==='cn_relay_state')return Boolean(this.store.read().scene.relay&bit);
  if(![0,1,true,false].includes(a.state))return;
  this.store.update(s=>{
   if(!s.scene.gadgets.relay)throw Error('Add Relay to the simulation space before Run.');
   s.scene.relay=a.state?s.scene.relay|bit:s.scene.relay&~bit;
  });
  return;
 }
 if(type.startsWith('cn_flow_')){
  if(type==='cn_flow_reset'){this.store.update(s=>{s.scene.water.volume=0;});return;}
  const water=this.store.read().scene.water;
  // The gadget reports whole millilitres and millilitres per minute.
  return Math.floor((type==='cn_flow_rate'?water.rate:water.volume)*1000+1e-6)/1000;
 }
 if(type.startsWith('cn_trim_')){
 const state=this.store.read().scene.trimbar;
 if(type==='cn_trim_raw')return state.raw;
 if(type==='cn_trim_percent'){
  const scale=this.hardware.integer(a.full_scale,1,65535,'Full scale');
  if(![1023,4095].includes(scale))throw Error('Invalid ADC scale');
  return Math.round(state.raw*10000/scale)/100;
 }
 const on=()=>{if(!['ON','OFF'].includes(a.state))throw Error('Invalid Trim Bar state');return a.state==='ON';};
 if(type==='cn_trim_level'){
  const level=this.hardware.integer(a.level,0,10,'Bar level');
  this.store.update(s=>{s.scene.trimbar.mask=(1<<level)-1;});
 }else if(type==='cn_trim_segment'){
  const bit=1<<(this.hardware.integer(a.segment,1,10,'Segment')-1),enabled=on();
  this.store.update(s=>{const t=s.scene.trimbar;t.mask=enabled?t.mask|bit:t.mask&~bit;});
 }else if(type==='cn_trim_buzzer'){
  const enabled=on();this.store.update(s=>{s.scene.trimbar.buzzer=enabled;});
 }
 return;
 }
 const state=this.store.simState();
 if(type.startsWith('cn_joystick_')){const states=this.device(a.device,'joy')===5?state.states:state.joystick_states;if(type.endsWith('_click'))return states.includes('CLICK');if(type.endsWith('_position'))return states.includes(String(a.pos).toUpperCase());return states.length?states.map(s=>s.toLowerCase()).join(', '):'neutral';}
 const readings={cn_air_temperature:Math.round(state.scene.airTemperature*10)/10,cn_air_humidity:Math.round(state.scene.airHumidity*10)/10,cn_light_read:state.scene.light,cn_temperature_read:state.scene.temperature,cn_soil_read:state.scene.soil,cn_motion_detect:state.scene.motion,cn_rfid_readuid:state.scene.rfid,cn_ultrasonic_read:this.device(a.device,'ultra')===1?state.scene.ultraDistance:state.scene.distance};
 if(Object.hasOwn(readings,type))return readings[type];
 const transport={log:()=>{},preview:()=>{},send:async frame=>this.command(frame),raw:async frame=>this.command(frame)};
 const virtual=new CjpHardware(transport);await virtual.call(type,a,signal);
 }
 command(frame){this.store.update(s=>{
 if(frame.startsWith('CN@@RGB@@'))s.leds[Number(frame.slice(9,11))]=frame.slice(11,18);
 else if(frame.startsWith('CN@@RGBCLR@@'))s.leds.fill('#000000');
 else if(frame.startsWith('CN@@7TXT@@')){const key=Number(frame.slice(10,12))===2?'ultra_segment':'seven_segment';s[key]=frame.slice(12,16);s[key+'_text']=true;}
 else if(frame.startsWith('CN@@7SEG@@')){const key=Number(frame.slice(10,12))===2?'ultra_segment':'seven_segment';s[key]=frame.slice(12,18).trim();s[key+'_text']=false;}
 else if(frame.startsWith('CN@@LCLR@@')){s.matrix={mode:'pixels',pixels:Array(64).fill(0),text:'',speed:1,revision:s.matrix.revision+1};}
 else if(frame.startsWith('CN@@LPX@@')){if(s.matrix.mode!=='pixels')s.matrix.pixels=Array(64).fill(0);s.matrix.pixels[Number(frame[10])*8+Number(frame[9])]=Number(frame[11]);s.matrix.mode='pixels';s.matrix.revision++;}
 else if(frame.startsWith('CN@@LTXT@@')){s.matrix.mode='text';s.matrix.speed=Number(frame[10]);s.matrix.text=frame.slice(13,13+Number(frame.slice(11,13)));s.matrix.revision++;}
 else if(frame.startsWith('CN@@BUZ@@')){s.notes.push({id:++s.sequence,frequency:Number(frame.slice(9,13)),duration:Number(frame.slice(13,18)),at:Date.now()/1000});s.notes=s.notes.slice(-16);}
 else throw Error('Unsupported simulator command');
 });}
}
if(typeof module!=='undefined')module.exports=LiveRouter;else window.LiveRouter=LiveRouter;
