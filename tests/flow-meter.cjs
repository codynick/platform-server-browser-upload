// Flow Meter: water model, blocks, routing and the six simulated examples with real Blockly and runtime.
const vm=require('vm'),fs=require('fs'),path=require('path'),zlib=require('zlib'),assert=require('assert/strict');
const root=path.join(__dirname,'../blocks');let now=1.9e12;
class Clock extends Date{constructor(...a){super(...(a.length?a:[now]));}static now(){return now;}}
const events=new EventTarget(),els={},element=()=>({children:[],style:{},textContent:'',hidden:false,value:'',files:[],append(b){this.children.push(b)},close(){},setAttribute(){},classList:{add(){},remove(){}}});
const persist=new Map(),sent=[];
const ctx={console,setTimeout,clearTimeout,setInterval:()=>0,clearInterval,structuredClone,performance:{now:()=>now},AbortController,Event,CustomEvent,TextEncoder,TextDecoder,Blob,URL,Date:Clock,confirm:()=>true,alert(){},requestAnimationFrame:f=>f(),localStorage:{getItem:k=>persist.get(k)||null,setItem:(k,v)=>persist.set(k,v)},document:{getElementById:id=>els[id]??=element(),createElement:element,addEventListener(){},removeEventListener(){}}};
ctx.window=ctx;ctx.addEventListener=events.addEventListener.bind(events);ctx.removeEventListener=events.removeEventListener.bind(events);ctx.dispatchEvent=events.dispatchEvent.bind(events);vm.createContext(ctx);
ctx.document.createElementNS=(ns,name)=>({nodeType:1,nodeName:name,children:[],attrs:{},setAttribute(k,v){this.attrs[k]=String(v)},getAttribute(k){return this.attrs[k]},appendChild(c){this.children.push(c);return c},cloneNode(){return this},hasChildNodes(){return !!this.children.length},hasAttributes(){return !!Object.keys(this.attrs).length}});
ctx.document.createTextNode=text=>({nodeType:3,textContent:text});
const load=f=>vm.runInContext(fs.readFileSync(path.join(root,f),'utf8'),ctx,{filename:f});
load('vendor/blockly/blockly.min.js');ctx.Blockly.inject=()=>new ctx.Blockly.Workspace();ctx.Blockly.svgResize=()=>{};
ctx.CJP={connected:true,controls(){},notice(){},preview(){},log(){},send:async s=>sent.push(s),raw:async s=>sent.push(s),fault(){}};
for(const f of ['hardware.js','runtime.js','block-specs.js','live-store.js','live-router.js','dashboard-blocks.js','blocks.js'])load(f);ctx.codyWorkspace.highlightBlock=()=>{};
const S=ctx.CodyLiveStore,M=ctx.CodyWaterWorld,near=(a,b,d=.01)=>assert(Math.abs(a-b)<=d,a+' is not '+b);
function unzip(file){const b=fs.readFileSync(file),out={};let p=b.readUInt32LE(b.length-6),n=b.readUInt16LE(b.length-12);while(n--){const m=b.readUInt16LE(p+10),size=b.readUInt32LE(p+20),name=b.readUInt16LE(p+28),extra=b.readUInt16LE(p+30),note=b.readUInt16LE(p+32),local=b.readUInt32LE(p+42),key=b.toString('utf8',p+46,p+46+name),start=local+30+b.readUInt16LE(local+26)+b.readUInt16LE(local+28),raw=b.subarray(start,start+size);out[key]=(m?zlib.inflateRawSync(raw):raw).toString('utf8');p+=46+name+extra+note;}return out;}
const water=()=>S.read().scene.water,tank=()=>water().assets.find(a=>a.kind==='tank'),pipe=f=>S.update(s=>f(s.scene.water.assets.find(a=>a.kind==='pipe')));
const controller=new AbortController(),router=new ctx.LiveRouter(new ctx.CjpHardware(ctx.CJP),S),sim=(type,args={})=>router.call(type,args,controller.signal,'SIMULATION');
function scene({relay=false,...p}={}){const s=structuredClone(S.read().scene);s.gadgets={cjp:{x:40,y:40},flow:{x:440,y:40},...(relay?{relay:{x:970,y:60}}:{})};s.relay=0;
 S.update(d=>{d.scene=S.scene(s);d.scene.water={...M.defaults(),enabled:true,at:now,sensor:{x:273,y:640},assets:[{id:'p',kind:'pipe',x:40,y:560,on:true,flow:12,leak:false,...p},{id:'v',kind:'valve',x:480,y:640,port:1},{id:'t',kind:'tank',x:665,y:734,level:0}]};});}
(async()=>{
 // Volume follows the flow however often the page reads it.
 scene();for(let i=0;i<100;i++){now+=100;S.read();if(i%7===0)S.update(()=>{});}near(water().volume,2);near(tank().level,2);assert.equal(await sim('cn_flow_rate'),12);near(await sim('cn_flow_total'),2);
 await sim('cn_flow_reset');assert.equal(await sim('cn_flow_total'),0);near(tank().level,2);
 // Tap off, leak and overflow.
 pipe(p=>{p.on=false;});now+=5000;assert.equal(await sim('cn_flow_total'),0);pipe(p=>{p.leak=true;});now+=10000;near(await sim('cn_flow_rate'),1.2);near(await sim('cn_flow_total'),.2);near(tank().level,2);
 pipe(p=>{p.leak=false;p.on=true;p.flow=30;});now+=40000;near(water().volume,20.2);assert.equal(tank().level,10);assert.equal(water().rate,30);
 // A sleeping page adds at most two minutes.
 pipe(p=>{p.flow=12;});const before=water().volume;now+=3600000;near(water().volume-before,24);
 // The relay controls the valve; a closed valve stops water past it, including a leak.
 scene({relay:true,leak:true});assert.equal(await sim('cn_flow_rate'),0);now+=3000;assert.equal(await sim('cn_flow_total'),0);await sim('cn_relay_set',{state:true,port:'1'});near(await sim('cn_flow_rate'),13.2);now+=3000;await sim('cn_relay_set',{state:false,port:'1'});now+=3000;near(await sim('cn_flow_total'),.66);
 // Sensor out of the pipe reads zero; slider works without World sensing; removal clears the count.
 scene();S.update(s=>{s.scene.water.sensor=null;});assert.equal(await sim('cn_flow_rate'),0);S.update(s=>{s.scene.water.enabled=false;s.scene.water.manual=6.5;});now+=6000;assert.equal(await sim('cn_flow_rate'),6.5);near(await sim('cn_flow_total'),.65);
 const gone=structuredClone(S.read().scene);delete gone.gadgets.flow;S.simCommand({action:'scene',scene:gone});assert.equal(water().volume,0);assert.throws(()=>router.check('cn_flow_rate',{},'SIMULATION'),/Flow Meter/);
 for(const bad of [{manual:31},{volume:-1},{sensor:{x:NaN,y:1}},{assets:[{id:'a',kind:'boat',x:1,y:1}]}])assert.throws(()=>M.clean({...M.defaults(),...bad}));
 // Scenes saved by ai.114 had a longer pipe; their sensor, valve and tank stay fitted.
 {const {layout,...w}=M.defaults(),m=M.clean({...w,enabled:true,sensor:{x:470,y:640},assets:[{id:'p',kind:'pipe',x:40,y:560,on:true,flow:12,leak:false,speed:10},{id:'v',kind:'valve',x:900,y:640,port:2},{id:'t',kind:'tank',x:1180,y:734,level:3}]}),p=m.assets[0];
  assert.equal(m.layout,2);assert.equal(M.pipeAt(m,m.sensor,'sensor'),p);assert.equal(M.pipeAt(m,m.assets[1],'valve'),p);assert(m.assets[1].x-m.sensor.x>=132);assert.equal(M.tankFor(m,p),m.assets[2]);assert.equal(M.clean(m).sensor.x,m.sensor.x);}
 // Older saved scenes have no water.
 const old=structuredClone(S.defaults().scene);delete old.water;assert.equal(S.scene(old).water.assets.length,0);
 // Real hardware stops with a clear message and sends nothing.
 for(const type of ['cn_flow_rate','cn_flow_total','cn_flow_reset'])await assert.rejects(async()=>router.call(type,{},controller.signal,'HARDWARE'),/next CodyPi update/);ctx.CJP.connected=false;await assert.rejects(async()=>router.call('cn_flow_rate',{},controller.signal,'HARDWARE'),/next CodyPi update/);assert.throws(()=>router.check('cn_flow_rate',{},'HARDWARE'),/next CodyPi update/);ctx.CJP.connected=true;assert.equal(sent.length,0);

 const catalog=JSON.parse(fs.readFileSync(path.join(root,'python-examples.json'),'utf8')),ids=Object.keys(catalog).filter(id=>id.startsWith('demo-flow-'));assert.equal(ids.length,6);for(const id of ids)assert(catalog[id].alsoIn.includes('Sensors'),id);
 const B=ctx.Blockly;
 async function play(id,seconds,each=()=>{}){
  const files=unzip(path.join(root,catalog[id].archive)),programs=JSON.parse(files['programs/blocks.json']);assert(fs.statSync(path.join(root,'example-previews',id+'.webp')).size<600000);
  assert.deepEqual(Object.keys(JSON.parse(files['state/dashboard-layout.json'])).sort(),Object.keys(JSON.parse(files['state/live.json']).widgets).sort());
  S.restoreProject(JSON.parse(files['state/live.json']));const ws=new B.Workspace();B.serialization.workspaces.load(programs,ws);
  const target=new ctx.LiveRouter(new ctx.CjpHardware(ctx.CJP),S),end=now+seconds*1000;let last=now;
  const runtime=new ctx.BlockRuntime({check:(...a)=>target.check(...a),call:(...a)=>target.call(...a),store:S,async wait(ms,signal){signal.throwIfAborted();now+=ms;if(now-last>=100){last=now;each((seconds*1000-(end-now))/1000);}if(now>=end)runtime.stop();}},ctx.HARDWARE_SPECS);
  try{await runtime.run(ws);}catch(e){if(e.message!=='Stopped')throw Error(id+': '+e.stack);}ws.dispose();return w=>S.read().widgets[w].value;
 }
 const press=name=>{S.dashboardInput(name,true);S.dashboardInput(name,false);},once=f=>{let done=false;return (...a)=>{if(!done){done=true;f(...a);}};};
 let v=await play('demo-flow-test',5,once(()=>pipe(p=>{p.on=true;})));assert.equal(v('Flow (L/min)'),12);near(Number(v('Volume (L)')),1,.12);
 v=await play('demo-flow-bottle',12,once(()=>pipe(p=>{p.on=true;})));assert.equal(v('Full'),true);assert.equal(v('Progress (%)'),100);
 v=await play('demo-flow-bill',10,once(()=>pipe(p=>{p.on=true;})));near(Number(v('Cost')),.4,.02);near(Number(v('Litres used')),2,.1);
 v=await play('demo-flow-filler',30,once(()=>press('Start')));near(Number(v('Filled (L)')),5,.1);near(tank().level,5,.1);assert.equal(v('Valve open'),false);
 v=await play('demo-flow-budget',30,once(()=>pipe(p=>{p.on=true;})));near(Number(v('Used (L)')),3,.05);assert.equal(v('Water allowed'),false);assert.equal(Number(v('Litres left')),0);
 v=await play('demo-flow-leak',12);assert.equal(v('Status'),'Leak! Valve closed');assert.equal(v('Leak found'),true);assert.equal(water().rate,0);
 v=await play('demo-flow-leak',12,once(()=>pipe(p=>{p.leak=false;p.on=true;})));assert.equal(v('Leak found'),false);assert.equal(v('Status'),'Water is being used');
 console.log('PASS: water volume, leak, valve, tank, limits, old scenes, hardware message and all six water examples');process.exit(0);
})().catch(e=>{console.error(e);process.exit(1);});
