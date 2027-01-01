const fs=require('fs'),path=require('path'),vm=require('vm'),assert=require('assert/strict');
const root=path.join(__dirname,'../blocks');
const prefix=fs.readFileSync(path.join(__dirname,'welcome-demos.cjs'),'utf8').split('const projects={},mapping=')[0];
// Reuse the repository's Blockly test harness, extending it with real sprite/AI definitions.
const tail=`
for(const f of ['sprite-looks.js','sprite-blocks.js','ai/classes.js','ai/blocks.js'])vm.runInContext(fs.readFileSync(path.join(root,f),'utf8'),ctx,{filename:f});
ctx.CodySpriteBlocks.definitions();ctx.CodyAIBlocks.definitions();
const SpriteModel=require(path.join(root,'sprite-model.js'));
(async()=>{
 const archive=require(path.join(root,'project-archive.js')),catalog=JSON.parse(fs.readFileSync(path.join(root,'python-examples.json')));let count=0;
 for(const [id,e]of Object.entries(catalog))if(id.startsWith('learn-')){
  const p=await archive.decode(fs.readFileSync(path.join(root,e.archive)));
  const ws=new ctx.Blockly.Workspace();ctx.Blockly.serialization.workspaces.load(p.workspace,ws);
  assert(ws.getAllBlocks(false).length>=JSON.stringify(p.workspace).match(/"type":/g).length,id+' lost blocks');
  const model=new SpriteModel();model.restore(p.state.sprite);ctx.CodySpriteStage=model;
  const widgets=structuredClone(p.state.live.widgets);let clock=0,cycles=0,r;
  ctx.performance={now:()=>clock};
  ctx.CodyAI={stop(){},async command(action){return action==='speech_next'?'right':action==='found'||action==='ocr_contains'?true:action==='ocr_text'?'CODY':null;}};
  const hw={t:{log(){}},store:{dashboard(type,a){
    const n=a.NAME;if(type==='dash_button_clicked')return cycles===1;
    if(type==='dash_toggle_value')return true;
    if(type==='dash_slider_value')return widgets[n]?.value??0;
    if(type==='dash_create_slider')widgets[n]={value:Number(a.INITIAL)};
    if(['dash_info_set','dash_gauge_set'].includes(type))widgets[n]={value:a.VALUE};
    return 0;
  }},check(type,a,target){assert.equal(target,'SIMULATION');},async call(type){return type==='cn_ultrasonic_read'?50:type==='cn_soil_read'?40:type==='cn_air_humidity'?55:22;},async wait(ms,signal){signal.throwIfAborted();clock+=ms;if(ms===200||ms===50){if(++cycles>=5)r.stop();}}};
  r=new ctx.BlockRuntime(hw,ctx.HARDWARE_SPECS);
  try{await r.run(ws);}catch(error){if(error.message!=='Stopped')throw Error(id+': '+error.stack);}finally{ws.dispose();}
  count++;
 }
 assert.equal(count,51);assert.equal(Object.values(catalog).filter(e=>!e.mergedInto).length,105);
 const c={window:{}};vm.createContext(c);vm.runInContext(fs.readFileSync(path.join(root,'journey-routes.js'),'utf8'),c);
 for(const [key,route]of Object.entries(c.window.CodyJourneyRoutes)){assert.equal(route.length,20,key);assert.equal(new Set(route).size,20,key);for(const id of route)assert(catalog[id]&&!catalog[id].mergedInto,id);}
 console.log('PASS 51 archives decoded, all Blocks retained and executed with real Blockly/runtime; 10 valid 20-stop routes; 105 visible entries. AI models and device transport mocked.');
})().catch(e=>{console.error(e);process.exitCode=1;});
`;
// Isolated module avoids duplicating the maintained harness.
const Module=require('module'),m=new Module(__filename,module);m.filename=__filename;m.paths=module.paths;m._compile(prefix+tail,__filename);
