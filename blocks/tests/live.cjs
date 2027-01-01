const vm=require('vm'),fs=require('fs'),path=require('path'),assert=require('assert/strict');
const root=path.resolve(__dirname,'..'),events=new EventTarget();const els={},persist=new Map(),sent=[],alerts=[];
const element=()=>({children:[],style:{},textContent:'',hidden:false,value:'',files:[],append(b){this.children.push(b)},close(){this.open=false;},setAttribute(){},classList:{add(){},remove(){}}});
const ctx={console,setTimeout,clearTimeout,setInterval,clearInterval,structuredClone,performance,AbortController,Event,CustomEvent,TextEncoder,TextDecoder,Blob,URL,confirm:()=>true,alert:message=>alerts.push(message),requestAnimationFrame:f=>f(),localStorage:{getItem:k=>persist.get(k)||null,setItem:(k,v)=>persist.set(k,v)},document:{getElementById:id=>els[id]??=element(),createElement:element}};ctx.window=ctx;ctx.addEventListener=events.addEventListener.bind(events);ctx.removeEventListener=events.removeEventListener.bind(events);ctx.dispatchEvent=events.dispatchEvent.bind(events);vm.createContext(ctx);
ctx.document.createElementNS=(ns,name)=>({nodeType:1,nodeName:name,children:[],attrs:{},setAttribute(k,v){this.attrs[k]=String(v)},getAttribute(k){return this.attrs[k]},appendChild(c){this.children.push(c);return c},cloneNode(){return this},hasChildNodes(){return !!this.children.length},hasAttributes(){return !!Object.keys(this.attrs).length}});
ctx.document.createTextNode=text=>({nodeType:3,textContent:text});
vm.runInContext(fs.readFileSync(path.join(root,'vendor/blockly/blockly.min.js'),'utf8'),ctx);ctx.Blockly.inject=()=>new ctx.Blockly.Workspace();ctx.Blockly.svgResize=()=>{};
ctx.CJP={connected:false,controls(){},notice(){},preview(){},log(){},send:async text=>{sent.push(text);if(text.startsWith('CN@@TEMP@@'))setTimeout(()=>events.dispatchEvent(new CustomEvent('cjp-line',{detail:'CN@@TEMP@@27.4______'})),1);},raw:async text=>{sent.push(text)},fault(){}};
for(const file of ['hardware.js','runtime.js','block-specs.js','live-store.js','live-router.js','dashboard-blocks.js','blocks.js'])vm.runInContext(fs.readFileSync(path.join(root,file),'utf8'),ctx,{filename:file});
ctx.codyWorkspace.highlightBlock=()=>{};
(async()=>{
const B=ctx.Blockly,ws=ctx.codyWorkspace;ctx.document.getElementById('example');
const b=ws.newBlock('cn_rgb_matrix_set');assert.equal(b.getFieldValue('TARGET'),'DEFAULT');b.setFieldValue('SIMULATION','TARGET');const save=B.serialization.workspaces.save(ws);assert(JSON.stringify(save).includes('SIMULATION'));
// Existing imports omit TARGET and retain Hardware. Program/logic/log/dashboard have no target.
for(const type of ['cn_wait','cn_log','dash_clear','math_number'])assert.equal(ws.newBlock(type).getField('TARGET'),null);
let router=new ctx.LiveRouter(new ctx.CjpHardware(ctx.CJP),ctx.CodyLiveStore);const controller=new AbortController();
// Switch in a loop, exercise overrides and reset on the next run.
{
 const project=new B.Workspace(),calls=[];
 const runtime=new ctx.BlockRuntime({
  wait:async()=>{},call:async(type,args,signal,target)=>calls.push(target),
  check(type,args,target){if(target==='HARDWARE'&&!ctx.CJP.connected)throw Error('Disconnected');}
 },ctx.HARDWARE_SPECS);
 const set=destination=>({type:'cn_set_default_target',fields:{DESTINATION:destination}});
 const clear=(target='DEFAULT')=>({type:'cn_rgb_matrix_clear',fields:{TARGET:target}});
 function load(...steps){
  for(let i=1;i<steps.length;i++)steps[i-1].next={block:steps[i]};
  B.serialization.workspaces.load({blocks:{languageVersion:0,blocks:[
   {type:'cn_event_start',inputs:{DO:{block:steps[0]}}}
  ]}},project);
 }
 load(set('SIMULATION'),clear());
 await runtime.run(project);
 assert.deepEqual(calls.splice(0),['SIMULATION']);
 load(clear());
 await assert.rejects(runtime.run(project),/Disconnected/);
 load(set('SIMULATION'),clear(),set('HARDWARE'),clear());
 await assert.rejects(runtime.run(project),/Disconnected/);
 assert.deepEqual(calls.splice(0),['SIMULATION']);
 ctx.CJP.connected=true;
 const loop={type:'controls_repeat_ext',inputs:{TIMES:{shadow:{type:'math_number',fields:{NUM:2}}},
  DO:{block:{...set('SIMULATION'),next:{block:{...clear(),next:{block:{...set('HARDWARE'),next:{block:clear()}}}}}}}}};
 load(clear(),loop,clear('SIMULATION'),set('SIMULATION'),clear('HARDWARE'));
 await runtime.run(project);
 assert.deepEqual(calls.splice(0),['HARDWARE','SIMULATION','HARDWARE','SIMULATION','HARDWARE','SIMULATION','HARDWARE']);
 ctx.CJP.connected=false;
 project.dispose();
}
// A legacy field becomes the fallback shadow even after saving with a reporter.
{
 const workspace=new B.Workspace();
 const trim=B.serialization.blocks.append({
  type:'cn_trim_segment',fields:{state:"'ON'",TARGET:'SIMULATION'},
  inputs:{segment:{shadow:{type:'math_number',fields:{NUM:1}}}}
 },workspace);
 const runtime=new ctx.BlockRuntime(router,ctx.HARDWARE_SPECS);
 runtime.signal=controller.signal;
 runtime.sources=new Set();
 const state=()=>trim.getInputTargetBlock('state');
 assert.ok(state().isShadow());
 assert.equal((await runtime.args(trim)).state,'ON');
 state().setFieldValue('OFF','VALUE');
 assert.equal((await runtime.args(trim)).state,'OFF');
 const socket=trim.getInput('state').connection;
 const reporter=workspace.newBlock('logic_boolean');
 const shapes=new B.zelos.ConstantProvider();
 shapes.init();
 socket.connect(reporter.outputConnection);
 assert.equal(shapes.shapeFor(reporter.outputConnection),shapes.HEXAGONAL);
 assert.equal((await runtime.args(trim)).state,'ON');
 const live=ctx.CodyLiveStore;
 live.update(s=>{s.scene.gadgets.trimbar={x:10,y:10};});
 await runtime.gadget(trim);
 assert.equal(live.read().scene.trimbar.mask&1,1);
 reporter.setFieldValue('FALSE','BOOL');
 await runtime.gadget(trim);
 assert.equal(live.read().scene.trimbar.mask&1,0);
 live.update(s=>{delete s.scene.gadgets.trimbar;});
 const frames=[];
 const board=new ctx.CjpHardware({connected:true,send(frame){
  frames.push(frame);
  events.dispatchEvent(new CustomEvent('cjp-line',{detail:'CN@@TRIM@@OK'}));
 }});
 for(const value of ['FALSE','TRUE']){
  reporter.setFieldValue(value,'BOOL');
  await board.call(trim.type,await runtime.args(trim),controller.signal);
 }
 assert.deepEqual(frames,['CN@@TRIM@@S010H','CN@@TRIM@@S011H']);
 reporter.unplug();
 assert.equal(state().getFieldValue('VALUE'),'OFF');
 const variable=workspace.newBlock('variables_get');
 variable.setFieldValue(workspace.getVariableMap().createVariable('power').getId(),'VAR');
 socket.connect(variable.outputConnection);
 assert.equal(shapes.shapeFor(variable.outputConnection),shapes.ROUNDED);
 for(const [input,expected] of [[1,'ON'],[0,'OFF'],['on','ON'],[false,'OFF']]){
  runtime.vars.set(runtime.variable(variable),input);
  assert.equal((await runtime.args(trim)).state,expected);
 }
 runtime.vars.set(runtime.variable(variable),2);
 await assert.rejects(runtime.args(trim),/Trim Bar state/);
 const saved=B.serialization.workspaces.save(workspace);
 B.serialization.workspaces.load(saved,workspace);
 const loaded=workspace.getBlockById(trim.id);
 assert.equal(loaded.getInputTargetBlock('state').type,'variables_get');
 loaded.getInputTargetBlock('state').unplug();
 assert.equal(loaded.getInputTargetBlock('state').getFieldValue('VALUE'),'OFF');
 workspace.dispose();
}
await assert.rejects(()=>router.call('cn_rgb_matrix_set',{led:0,color:'#FF0000'},controller.signal,'HARDWARE'),/CJP disconnected/);
await router.call('cn_rgb_matrix_set',{led:0,color:'#FF0000'},controller.signal,'SIMULATION');assert.equal(ctx.CodyLiveStore.read().leds[0],'#FF0000');assert.equal(sent.length,0);
assert.throws(()=>router.check('cn_temperature_read',{},'SIMULATION'),/Add temperature/);
// Load integrated simulation example and run it while CJP is disconnected.
els.example.value='sim-dashboard';els.loadExample.onclick();assert(ws.getAllBlocks(false).some(b=>b.type==='dash_gauge_set'));
const running=els.blockRunBtn.onclick();setTimeout(()=>{const scene=ctx.CodyLiveStore.read().scene;scene.temperature=32.7;ctx.CodyLiveStore.simCommand({action:'scene',scene});},650);setTimeout(()=>els.blockRunBtn.onclick(),1900);await running;
let state=ctx.CodyLiveStore.read();assert.equal(els.workspaceStatus.textContent,'Program stopped.');assert.equal(state.widgets.temperature.value,32.7);assert.equal(state.widgets.temperature.description,'Source: Simulation');assert(state.widgets.history.history.length>0);assert.equal(state.leds[0],'#00FF00');assert.equal(sent.length,0);
// A hardware-targeted block prevents all execution if CJP absent.
els.example.value='mixed';els.loadExample.onclick();let count=state.widgets.history.history.length;await els.blockRunBtn.onclick();assert(els.workspaceStatus.textContent.includes('CJP disconnected'));assert(alerts.at(-1).includes('CJP disconnected'));assert.equal(ctx.CodyLiveStore.read().widgets.history.history.length,count);
// Mixed example uses actual serial sensor replies and simulation outputs together.
ctx.CJP.connected=true;const mixed=els.blockRunBtn.onclick();setTimeout(()=>els.blockRunBtn.onclick(),350);await mixed;state=ctx.CodyLiveStore.read();assert.equal(state.widgets.temperature.value,27.4);assert.equal(state.widgets.temperature.description,'Source: Hardware');assert(sent.some(s=>s.startsWith('CN@@TEMP@@')));assert(!sent.some(s=>s.startsWith('CN@@RGB@@')));
// Shipped cross-display project: real temp -> sim display, sim distance -> real display.
const project=await require('../project-archive.js').decode(fs.readFileSync(path.join(root,'examples/Real-temperature-Sim-distance.codynick')));
B.serialization.workspaces.load(project.workspace,ws);ctx.CodyLiveStore.restoreProject(project.state.live);
sent.length=0;
const cross=els.blockRunBtn.onclick();
setTimeout(()=>{const scene=ctx.CodyLiveStore.read().scene;scene.distance=123.4;ctx.CodyLiveStore.simCommand({action:'scene',scene});},650);
// Wait for a complete updated sample instead of stopping midway through a loop
// on slower hosts (which previously left the dashboard at its preceding value).
try {
 const deadline=Date.now()+15000;
 while(true){
  const current=ctx.CodyLiveStore.read();
  if(sent.some(frame=>frame.startsWith('CN@@LTXT@@')&&frame.endsWith('123.4 cm')) && Number(current.widgets.distance?.value)===123.4 && current.widgets.distance_history?.history.length>=2 && Number(current.widgets.distance_history.history.at(-1)?.y)===123.4 && current.widgets.temperature_history?.history.length>=2)break;
  assert(Date.now()<deadline,'Timed out waiting for the cross-display dashboard sample '+JSON.stringify(sent));
  await new Promise(resolve=>setTimeout(resolve,20));
 }
} finally { els.blockRunBtn.onclick(); await cross; }
state=ctx.CodyLiveStore.read();
assert.equal(els.workspaceStatus.textContent,'Program stopped.');
assert.equal(state.seven_segment,'27.4');
assert(sent.some(frame=>frame.startsWith('CN@@7SEG@@00123.4')));
assert(!sent.some(frame=>frame.startsWith('CN@@ULTRA')));
assert(sent.some(frame=>frame.startsWith('CN@@LTXT@@')&&frame.endsWith('123.4 cm')));
assert.equal(sent.filter(frame=>frame.startsWith('CN@@LTXT@@')).length,2);
assert.equal(Number(state.widgets.temperature.value),27.4);
assert.equal(state.widgets.temperature.description,'Source: Hardware');
assert.equal(Number(state.widgets.distance.value),123.4);
assert.equal(state.widgets.distance.description,'Source: Simulation');
assert(state.widgets.temperature_history.history.length>=2);
assert(state.widgets.distance_history.history.length>=2);
assert.equal(Object.keys(state.widgets).length,4);
// Additional supported simulated gadgets and runtime type validation.
ctx.CodyLiveStore.simCommand({action:'scene',scene:{...state.scene,gadgets:{...state.scene.gadgets,motion:{x:0,y:0},rfid:{x:0,y:0},ultraseg:{x:0,y:0}},motion:true,rfid:'ABCDEF12',ultraDistance:123}});
assert.equal(await router.call('cn_motion_detect',{},controller.signal,'SIMULATION'),true);assert.equal(await router.call('cn_rfid_readuid',{},controller.signal,'SIMULATION'),'ABCDEF12');assert.equal(await router.call('cn_ultrasonic_read',{device:'ULTRASEG'},controller.signal,'SIMULATION'),123);
assert.throws(()=>router.check('cn_joystick_click',{device:3},'SIMULATION'),/joystick 0/);
// The raw router rejects a missing device. Blocks preflight now prepares it automatically.
const s=ctx.CodyLiveStore.read().scene;delete s.gadgets.temperature;s.gadgets.seven={x:0,y:0};ctx.CodyLiveStore.simCommand({action:'scene',scene:s});els.example.value='temperature';els.loadExample.onclick();for(const block of ws.getAllBlocks(false))if(block.getField('TARGET'))block.setFieldValue('SIMULATION','TARGET');assert.throws(()=>router.check('cn_temperature_read',{},'SIMULATION'),/Add temperature/);
const prepared=els.blockRunBtn.onclick();
setTimeout(()=>{if(ctx.blockProgramRunning)els.blockRunBtn.onclick();},350);
await prepared;
assert(ctx.CodyLiveStore.read().scene.gadgets.temperature);
assert.equal(els.workspaceStatus.textContent,'Program stopped.');
// Prototype-named dashboard widgets stay safe and validation rolls back invalid writes.
ctx.CodyLiveStore.dashboard('dash_create_info',{NAME:'__proto__',TITLE:'safe'});assert(ctx.CodyLiveStore.cards().some(c=>c.id==='__proto__'));assert.throws(()=>ctx.CodyLiveStore.dashboard('dash_range',{NAME:'__proto__',MIN:10,MAX:0}),/Maximum/);
ws.dispose();console.log('PASS: target defaults/serialization, runtime default switching, disconnected simulation, mixed real/sim routing, dashboard provenance, missing-device preflight and extra gadgets');
})().catch(e=>{console.error(e);process.exitCode=1});
