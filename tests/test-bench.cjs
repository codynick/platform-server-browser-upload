const vm=require('vm'),fs=require('fs'),path=require('path'),assert=require('assert/strict');
const root=path.join(__dirname,'../blocks');const target=new EventTarget(),els={},sent=[],alerts=[];const element=()=>({children:[],style:{},textContent:'',hidden:false,value:'',files:[],append(b){this.children.push(b)},close(){this.open=false;},setAttribute(){},classList:{add(){},remove(){}}});
const ctx={console,setTimeout,clearTimeout,setInterval,clearInterval,structuredClone,performance,AbortController,Event,CustomEvent,TextEncoder,TextDecoder,Blob,URL,queueMicrotask,confirm:()=>true,alert:message=>alerts.push(message),requestAnimationFrame:f=>f(),localStorage:{data:new Map(),getItem(k){return this.data.get(k)||null},setItem(k,v){this.data.set(k,v)}},document:{getElementById:id=>els[id]??=element(),createElement:element}};ctx.window=ctx;ctx.addEventListener=target.addEventListener.bind(target);ctx.removeEventListener=target.removeEventListener.bind(target);ctx.dispatchEvent=target.dispatchEvent.bind(target);vm.createContext(ctx);

ctx.document.createElementNS=(ns,name)=>({nodeType:1,nodeName:name,children:[],attrs:{},setAttribute(k,v){this.attrs[k]=String(v)},getAttribute(k){return this.attrs[k]},appendChild(c){this.children.push(c);return c},cloneNode(){return this},hasChildNodes(){return !!this.children.length},hasAttributes(){return !!Object.keys(this.attrs).length}});
ctx.document.createTextNode=text=>({nodeType:3,textContent:text});
vm.runInContext(fs.readFileSync(path.join(root,'vendor/blockly/blockly.min.js'),'utf8'),ctx);ctx.Blockly.inject=()=>new ctx.Blockly.Workspace();ctx.Blockly.svgResize=()=>{};ctx.CJP={connected:true,controls(){},notice(){},preview(){},log(){},send:async s=>{assert(s.length<=20);sent.push(s);},raw:async()=>{},fault(){}};
ctx.document.addEventListener=target.addEventListener.bind(target);ctx.document.removeEventListener=target.removeEventListener.bind(target);
for(const f of ['hardware.js','runtime.js','block-specs.js','editor-interactions.js','live-store.js','live-router.js','dashboard-blocks.js','blocks.js'])vm.runInContext(fs.readFileSync(path.join(root,f),'utf8'),ctx,{filename:f});ctx.codyWorkspace.highlightBlock=()=>{};





ctx.setInterval=()=>0;vm.runInContext(fs.readFileSync(path.join(root,"dfplayer.js"),"utf8"),ctx);
(async()=>{
const archive=require('../blocks/project-archive.js');
const project=await archive.decode(fs.readFileSync(path.join(root,'examples/test-bench-cjp.codynick')));
ctx.CodyAccountEditor={};ctx.CodyProjectArchive=archive;ctx.CodySpriteModel=require('../blocks/sprite-model.js');
vm.runInContext(fs.readFileSync(path.join(root,'project-files.js'),'utf8'),ctx);ctx.CodyProjectFiles.validate(project);
const B=ctx.Blockly,S=ctx.CodyLiveStore,hw=new ctx.CjpHardware(ctx.CJP),router=new ctx.LiveRouter(hw,S);
const rgbTimeline=[];hw.wait=async(ms,signal)=>{signal?.throwIfAborted();if(ms===60&&sent.at(-1)?.startsWith('CN@@RGB@@'))throw Error('RGB writes must not have a per-LED delay');if(ms===2000)rgbTimeline.push('wait 2000');};
let loops=0,mode='valid',joyOverride=null,busyPolls=0;const warnings=[];ctx.CJP.log=s=>warnings.push(s);
ctx.CJP.send=async frame=>{
 sent.push(frame);if(frame.startsWith('CN@@RGB@@')||frame.startsWith('CN@@RGBCLR@@'))rgbTimeline.push(frame);let reply;
 const values={'CN@@TEMP@@':'24.5','CN@@SOIL@@':'42','CN@@PIR@@':loops%2?'1':'0','CN@@LIGHT@@':'65','CN@@AIRT@@':'23.1','CN@@AIRH@@':'55','CN@@ULTRA@@00':'37.5','CN@@JOY@@05':joyOverride??(loops%2?'UC':'N')};
 for(const [prefix,value]of Object.entries(values))if(frame===prefix)reply=prefix+(mode==='missing'?'ERR':value);
 if(frame.startsWith('CN@@DF@@'))reply=frame==='CN@@DF@@B'?(mode==='missing'?'CN@@DF@@BERR':'CN@@DF@@B'+(++busyPolls%2?'1':'0')):'CN@@DF@@'+(mode==='missing'?'ERR':'OK');
 if(reply)queueMicrotask(()=>ctx.dispatchEvent(new CustomEvent('cjp-line',{detail:reply})));
};
ctx.CJP.raw=async frame=>sent.push(frame);
async function run(limit,actions=()=>{}){
 S.restoreProject(project.state.live);const ws=new B.Workspace();B.serialization.workspaces.load(project.workspace,ws);
 const first=ws.getTopBlocks().find(b=>b.type==='cn_event_loop').getInputTargetBlock('DO').id;loops=0;
 const runtime=new ctx.BlockRuntime(router,ctx.HARDWARE_SPECS,(event,id)=>{if(event==='block'&&id===first){loops++;if(loops>limit)runtime.stop();else actions(loops);}});
 try{await runtime.run(ws);}catch(e){if(!/Stopped/.test(e.message))throw e;}finally{ws.dispose();}
 return S.read();
}
function taps(names){S.update(s=>{for(const name of names)s.widgets[name].clicks=(s.widgets[name].clicks||0)+1;});}
let state=await run(10,n=>{if(n===1)taps(['Apply 7seg Display','7seg Display digit test','Clear 7seg Display','Show 7SEG','Test RGB LEDs','CJP buzzer test','Apply matrix','Matrix HELLO','Clear matrix','Play Hello','Pause sound','Resume sound','Stop sound']);});
assert(!Object.keys(state.widgets).some(n=>/notes|result|Record PASS|Record FAIL|Next test|Reset results|Test instruction/i.test(n)));
assert.equal(state.widgets['Probe temperature (C)'].value,24.5);assert.equal(state.widgets['Soil moisture (%)'].value,42);
assert.equal(state.widgets['Distance (cm)'].value,37.5);assert.equal(state.widgets['Light (%)'].value,65);
assert.equal(state.widgets['Motion events'].value,'5');assert.equal(state.widgets['Motion history'].history.length,10);
for(const prefix of ['CN@@7SEG@@','CN@@7TXT@@','CN@@LTXT@@','CN@@LPX@@','CN@@LCLR@@','CN@@DF@@','CN@@RGB@@','CN@@JOY@@05','CN@@BUZ@@'])assert(sent.some(f=>f.startsWith(prefix)),prefix);
assert.deepEqual(Object.keys(state.widgets).filter(name=>/joystick/i.test(name)),['CJP joystick']);
assert.equal(Object.keys(project.state.live.widgets)[0],'Test RGB LEDs');
assert.equal(project.state.layout['Test RGB LEDs'].y,0);assert.equal(project.state.layout['Test RGB LEDs'].w,3);
const L=require('../dashboard/layout.js');for(const [name,w]of Object.entries(project.state.live.widgets)){assert.equal(project.state.layout[name].w,w.type==='graph'?4:3);assert.equal(project.state.layout[name].h,2);assert.equal(w.font_size,w.type==='graph'?32:24);}
for(const cols of [12,6,2]){const positions=Object.values(L.arrange(Object.values(project.state.live.widgets),project.state.layout,cols));for(let i=0;i<positions.length;i++){assert(positions[i].x+positions[i].w<=cols);for(let j=0;j<i;j++)assert(!L.overlap(positions[i],positions[j]));}}
assert.deepEqual(Object.keys(state.widgets).filter(name=>/RGB|CJP LED|CJP color|cjp_rgb/i.test(name)),['Test RGB LEDs']);
assert.equal(Object.keys(project.state.live.widgets)[1],'CJP joystick');assert.equal(project.state.layout['CJP joystick'].y,0);assert.equal(project.state.layout['CJP joystick'].x,3);
const expectedTimeline=[];for(const color of ['#FF0000','#00FF00','#0000FF']){for(let i=0;i<16;i++)expectedTimeline.push('CN@@RGB@@'+String(i).padStart(2,'0')+color);expectedTimeline.push('wait 2000');}
expectedTimeline.push('CN@@RGBCLR@@');assert.deepEqual(rgbTimeline,expectedTimeline);
// Continuous scan advances one row-major pixel per main loop; other reads continue.
assert.equal(project.state.live.widgets['Matrix continuous test'].value,false);
const matrixStart=sent.length;
const continuousState=await run(69,n=>{
 if(n===1)S.update(s=>s.widgets['Matrix continuous test'].value=true);
 if(n===2)taps(['Apply matrix','Matrix HELLO','Clear matrix']);
 if(n===67)S.update(s=>s.widgets['Matrix continuous test'].value=false);
 if(n===69)taps(['Apply matrix']);
});
const expectedMatrix=['CN@@LCLR@@',...Array.from({length:64},(_,i)=>`CN@@LPX@@${i%8}${Math.floor(i/8)}1`),'CN@@LCLR@@','CN@@LPX@@001','CN@@LCLR@@','CN@@LCLR@@','CN@@LPX@@001','CN@@LPX@@701','CN@@LPX@@071','CN@@LPX@@771'];
assert.deepEqual(sent.slice(matrixStart).filter(f=>/^CN@@(?:LCLR|LPX|LTXT)@@/.test(f)),expectedMatrix);
assert.equal(continuousState.widgets['Probe temperature (C) history'].history.length,69);
assert.equal(continuousState.widgets['Soil moisture (%) history'].history.length,69);
const stopStart=sent.length;await run(3,()=>S.update(s=>s.widgets['Matrix continuous test'].value=true));
assert.deepEqual(sent.slice(stopStart).filter(f=>/^CN@@(?:LCLR|LPX)@@/.test(f)),['CN@@LCLR@@','CN@@LPX@@001','CN@@LPX@@101','CN@@LPX@@201']);
const restartStart=sent.length;await run(1,()=>S.update(s=>s.widgets['Matrix continuous test'].value=true));
assert.deepEqual(sent.slice(restartStart).filter(f=>/^CN@@(?:LCLR|LPX)@@/.test(f)),['CN@@LCLR@@','CN@@LPX@@001']);
console.log('PASS: Blocks continuous matrix full cycle/restart, sensor polling, ignored clicks, disable, manual recovery and Stop');
assert(sent.includes('CN@@BUZ@@026200250'));
for(const value of ['888.8','88.88','8.888'])assert(sent.some(f=>f.startsWith('CN@@7SEG@@00'+value)));
assert(sent.includes('CN@@7TXT@@007SEG____'));
assert(!Object.keys(state.widgets).some(n=>n==='Display number'||n==='Sound folder'||n==='Sound track'));
for(const [language,packet]of [['English','0A01'],['Arabic','0901'],['German','0B01'],['French','1101'],['Persian','0201']]){const before=sent.length;await run(1,()=>{S.update(s=>s.widgets['Sound language'].value=language);taps(['Play Hello']);});assert(sent.slice(before).includes('CN@@DF@@W2'+packet),language);}
// Verify the new selector plays the exact folder/track without polling BUSY and that slider zero is volume step zero.
const choices=project.state.live.widgets['Audio recording'].options;
assert.equal(choices.length,99);
for(const [slider,level] of [[0,0],[1,12],[25,16],[50,21],[75,25],[100,30]]){
 const before=sent.length;const entry=choices.find(o=>o.value.startsWith('03/001'));
 assert(entry);
 await run(1,()=>{S.update(s=>{s.widgets['Volume (%)'].value=slider;s.widgets['Audio recording'].value=entry.value;});taps(['Play selected audio']);});
 const frames=sent.slice(before);assert(frames.includes('CN@@DF@@W1'+(0xA0+level).toString(16).toUpperCase()),slider);
 assert(frames.includes('CN@@DF@@W20301'));assert.equal(frames.filter(f=>f==='CN@@DF@@B').length,1,'only startup busy probe');
}
console.log('PASS: Blocks audio selection is non-blocking, exact folder/track, mute at zero and remapped positive volume');
const beforeAll=sent.length;await run(1,()=>{S.update(s=>s.widgets['Sound language'].value='All languages');taps(['Play Hello']);});assert.deepEqual(sent.slice(beforeAll).filter(f=>/^CN@@DF@@W2/.test(f)),['0A01','0901','0B01','1101','0201'].map(p=>'CN@@DF@@W2'+p));
state=await run(1,()=>{S.update(s=>{s.widgets['CJP buzzer duration (ms)'].value=1000;});taps(['CJP buzzer test']);});
assert(sent.includes('CN@@BUZ@@026201000'));
for(const [wire,text]of [['U','up'],['D','down'],['L','left'],['R','right'],['C','click'],['N','neutral']]){joyOverride=wire;state=await run(1);assert.equal(state.widgets['CJP joystick'].value,text);}
joyOverride=null;
mode='missing';state=await run(2);for(const name of ['Probe temperature (C)','Distance (cm)','Air temperature (C)','Air humidity (%)','Light (%)','Soil moisture (%)'])assert.equal(state.widgets[name].value,0);
assert(!Object.keys(state.widgets).some(name=>name.endsWith(' status')||name==='CJP link'));assert.equal(warnings.filter(w=>w.includes('WARNING air:')).length,1);
assert.equal(alerts.length,1);assert.match(alerts[0],/Air Temp.Hum/);assert.match(alerts[0],/Soil moisture/);assert.match(alerts[0],/Sound Player/);
mode='valid';ctx.CJP.connected=false;await assert.rejects(()=>run(2),/CJP disconnected/);
await assert.rejects(()=>router.call('cn_seven_segment_display',{device:0,value:1234567},new AbortController().signal),/CJP disconnected/);
await assert.rejects(()=>router.call('cn_df_volume',{volume:101},new AbortController().signal),/CJP disconnected/);
ctx.CJP.connected=true;const signal=new AbortController().signal;
mode='missing';assert.equal(await router.call('cn_light_read',{},signal),0);assert.match(await router.call('cn_hardware_status',{device:'light'},signal),/Unavailable/);
mode='valid';assert.equal(await router.call('cn_light_read',{},signal),65);assert.equal(await router.call('cn_hardware_status',{device:'light'},signal),'Reply received');
await assert.rejects(()=>router.call('cn_seven_segment_display',{device:0,value:1234567},signal),/Display/);
await assert.rejects(()=>router.call('cn_df_volume',{volume:101},signal),/Volume/);
await assert.rejects(()=>router.call('bad_operation',{},signal),/Unsupported/);
const respondingSend=ctx.CJP.send;
// Real timeout is recoverable and never faults the whole serial transport.
let faulted=false;ctx.CJP.fault=()=>faulted=true;ctx.CJP.send=async()=>{};
const timeoutSignal=new AbortController().signal;assert.equal(await router.call('cn_temperature_read',{},timeoutSignal),0);assert.equal(faulted,false);
const begin=Date.now();assert.equal(await router.call('cn_temperature_read',{},timeoutSignal),0);assert(Date.now()-begin<100,'backoff avoids another timeout');
const abort=new AbortController(),pending=router.call('cn_light_read',{},abort.signal);setTimeout(()=>abort.abort(Error('Stopped')),10);await assert.rejects(()=>pending,/Stopped/);
vm.runInContext(fs.readFileSync(path.join(root,'python-bridge.js'),'utf8'),ctx);ctx.CJP.connected=false;
const bridge=new ctx.CodyPythonBridge(router,S,new AbortController().signal);await assert.rejects(()=>bridge.request('gadget',JSON.stringify({block:'cn_soil_read',target:'HARDWARE',args:{}})),/CJP disconnected/);
await assert.rejects(()=>bridge.request('gadget',JSON.stringify({block:'cn_hardware_status',target:'HARDWARE',args:{device:'soil'}})),/CJP disconnected/);
await assert.rejects(()=>bridge.request('preflight',JSON.stringify({operations:[{type:'cn_temperature_read',target:'HARDWARE',args:{}}]})),/CJP disconnected/);assert(bridge.hardwareUsed);
const simulationBridge=new ctx.CodyPythonBridge(router,S,new AbortController().signal);await simulationBridge.request('preflight',JSON.stringify({operations:[]}));assert.equal(simulationBridge.hardwareUsed,false);
// Exercise the actual Blocks UI handler: disconnect aborts, alerts once and restores Run.
ctx.CodyScheduler={wait:async(ms,signal)=>signal?.throwIfAborted(),every:()=>()=>{}};
ctx.CJP.connected=true;mode='valid';let unplugged=false;
ctx.CJP.send=async frame=>{if(!unplugged){unplugged=true;queueMicrotask(()=>{ctx.CJP.connected=false;ctx.dispatchEvent(new Event('cjp-disconnected'));});}else await respondingSend(frame);};
B.serialization.workspaces.load(project.workspace,ctx.codyWorkspace);await els.blockRunBtn.onclick();
assert.equal(ctx.blockProgramRunning,false);assert.equal(els.blockRunBtn.textContent,'Run');assert.match(alerts.at(-1),/CJP disconnected/);
assert.equal(alerts.length,2);console.log('PASS: complete archive, actual Blockly bench, every sensor/control, simplified compact layout, missing-gadget continuation and CJP disconnect enforcement, warning deduplication, recovery, typed errors, timeout backoff, Stop and Python bridge');
})().catch(e=>{console.error(e);process.exitCode=1});
