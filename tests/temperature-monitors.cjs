const vm=require('vm'),fs=require('fs'),path=require('path'),assert=require('assert/strict');
const root=path.join(__dirname,'../blocks');const target=new EventTarget(),els={},sent=[],alerts=[];const element=()=>({children:[],style:{},textContent:'',hidden:false,value:'',files:[],append(b){this.children.push(b)},close(){this.open=false;},setAttribute(){},classList:{add(){},remove(){}}});
const ctx={console,setTimeout,clearTimeout,setInterval,clearInterval,structuredClone,performance,AbortController,Event,CustomEvent,TextEncoder,TextDecoder,Blob,URL,queueMicrotask,confirm:()=>true,alert:message=>alerts.push(message),requestAnimationFrame:f=>f(),localStorage:{data:new Map(),getItem(k){return this.data.get(k)||null},setItem(k,v){this.data.set(k,v)}},document:{getElementById:id=>els[id]??=element(),createElement:element}};ctx.window=ctx;ctx.addEventListener=target.addEventListener.bind(target);ctx.removeEventListener=target.removeEventListener.bind(target);ctx.dispatchEvent=target.dispatchEvent.bind(target);vm.createContext(ctx);

ctx.document.createElementNS=(ns,name)=>({nodeType:1,nodeName:name,children:[],attrs:{},setAttribute(k,v){this.attrs[k]=String(v)},getAttribute(k){return this.attrs[k]},appendChild(c){this.children.push(c);return c},cloneNode(){return this},hasChildNodes(){return !!this.children.length},hasAttributes(){return !!Object.keys(this.attrs).length}});
ctx.document.createTextNode=text=>({nodeType:3,textContent:text});
vm.runInContext(fs.readFileSync(path.join(root,'vendor/blockly/blockly.min.js'),'utf8'),ctx);ctx.Blockly.inject=()=>new ctx.Blockly.Workspace();ctx.Blockly.svgResize=()=>{};ctx.CJP={connected:true,controls(){},notice(){},preview(){},log(){},send:async s=>{assert(s.length<=20);sent.push(s);},raw:async()=>{},fault(){}};
ctx.document.addEventListener=target.addEventListener.bind(target);ctx.document.removeEventListener=target.removeEventListener.bind(target);
for(const f of ['hardware.js','runtime.js','block-specs.js','editor-interactions.js','live-store.js','live-router.js','dashboard-blocks.js','blocks.js'])vm.runInContext(fs.readFileSync(path.join(root,f),'utf8'),ctx,{filename:f});ctx.codyWorkspace.highlightBlock=()=>{};





(async()=>{

 const catalog=JSON.parse(fs.readFileSync(path.join(root,'python-examples.json')));
 const ids=['demo-temperature-monitor-sim','demo-temperature-monitor-hw','demo-temperature-monitor-mixed'];
 const first=Object.entries(catalog).filter(([,e])=>e.demo).sort((a,b)=>(a[1].demoOrder??99)-(b[1].demoOrder??99)).slice(0,3).map(([id])=>id);
 assert.deepEqual(first,ids);
 const library=fs.readFileSync(path.join(root,'sensor-examples.js'),'utf8');
 const filters=library.match(/ const group=.*;\r?\n const matches=.*;/)[0];
 const matches=vm.runInNewContext('(()=>{'+filters+'return matches;})()');
 for(const [i,id] of ids.entries()){assert(matches('Demo',catalog[id]));assert(matches('Sensors',catalog[id]));assert.equal(matches('Hardware',catalog[id]),true);}
 assert.equal(catalog[ids[1]].mergedInto,ids[0]);
 assert.deepEqual(ids.filter(id=>!catalog[id].mergedInto),[ids[0],ids[2]]);
 assert.equal(catalog['demo-temperature-hw-sim'].title,'Temperature sensor: HW and SIM');

 const archive=require(path.join(root,'project-archive.js'));
 for(const [label,expected] of [['Simulation',[['SIMULATION',-3.3]]],['Hardware',[['HARDWARE',24.5]]],['Mixed',[['SIMULATION',24.5]]]]){
  const project=await archive.decode(fs.readFileSync(path.join(root,'examples','demo-temperature-monitor-'+{Simulation:'sim',Hardware:'hw',Mixed:'mixed'}[label]+'.codynick')));
  const ws=new ctx.Blockly.Workspace();ctx.Blockly.serialization.workspaces.load(project.workspace,ws);const calls=[];let runtime;
  const hw={store:ctx.CodyLiveStore,t:{log(){}},check(){},async wait(ms,signal){signal.throwIfAborted();if(ms===200)runtime.stop();},async call(type,args,signal,target){if(type==='cn_temperature_read')return target==='HARDWARE'?24.54:-3.26;assert.equal(type,'cn_seven_segment_display_value');calls.push([target,args.value]);}};
  runtime=new ctx.BlockRuntime(hw,ctx.HARDWARE_SPECS);
  try{await runtime.run(ws);}catch(e){if(e.message!=='Stopped')throw e;}finally{ws.dispose();}
  assert.deepEqual(calls,expected);const cards=ctx.CodyLiveStore.cards();assert.equal(cards.length,1);assert.equal(cards[0].type,'graph');assert.equal(cards[0].limit,200);assert.equal(cards[0].history.length,1);assert.equal(cards[0].history[0].y,expected[0][1]);assert.equal(Object.keys(project.state.layout).length,1);console.log('PASS Blocks '+label+': targets, rounding and 0.2s pause');
 }
})().catch(e=>{console.error(e);process.exitCode=1;});
