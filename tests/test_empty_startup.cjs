const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(require.resolve('../blocks/project-files.js'),'utf8');
const handler=source.match(/window.addEventListener\('codynick-account-ready',async event=>\{([\s\S]*?)\n \}\);/)[1];
async function scenario(search,{sharedReady=true,running=false,restored=false}={}){
 const calls=[];let pending;
 const window={CodySharingImport:sharedReady?async()=>calls.push('shared'):null,addEventListener:(event,fn)=>pending=fn};
 const live={scene:{gadgets:{cjp:{x:40,y:40},soil:{x:200,y:200}},world:{assets:[{}]}},leds:['#00FFFF'],widgets:{keep:{value:1}},run:running?{at:Date.now()}:null};
 const store={read:()=>live,defaults:()=>({scene:{gadgets:{cjp:{x:40,y:40}}},leds:Array(16).fill('#000000')}),update:fn=>fn(live)};
 const context={CodyLiveStore:store,clone:structuredClone,$:()=>({contentWindow:{CodySimulatorView:{reset:()=>calls.push('reset-view')}}}),URLSearchParams,location:{search},window,fetch:async()=>{calls.push('catalog');return {ok:true,json:async()=>({chosen:{}})};},loadExample:async id=>calls.push(id),say:text=>calls.push(text)};
 const load=vm.runInNewContext('(()=>{let initialLoaded=false;return async event=>{'+handler+'};})()',context);
 await load({detail:{restored}});await load({detail:{}});return {calls,window,pending,live};
}
(async()=>{
 const fresh=await scenario('');assert.deepEqual(fresh.calls,['reset-view']);assert.deepEqual(Object.keys(fresh.live.scene.gadgets),['cjp']);assert.equal(fresh.live.scene.world,undefined);assert(fresh.live.leds.every(c=>c==='#000000'));assert.equal(fresh.live.widgets.keep.value,1);
 const resumed=await scenario('',{restored:true});
 assert.deepEqual(resumed.calls,[]);assert(resumed.live.scene.gadgets.soil);
 const active=await scenario('',{running:true});assert.deepEqual(active.calls,[]);assert(active.live.scene.gadgets.soil);
 assert.deepEqual((await scenario('?example=chosen')).calls,['catalog','chosen']);
 assert.deepEqual((await scenario('?shared=abc&example=chosen')).calls,['shared']);
 const delayed=await scenario('?shared=abc',{sharedReady:false});assert.deepEqual(delayed.calls,[]);delayed.window.CodySharingImport=async()=>delayed.calls.push('shared');await delayed.pending();assert.deepEqual(delayed.calls,['shared']);
 assert(!fs.readFileSync(require.resolve('../blocks/blocks.js'),'utf8').includes("load(example('blink'));"));
 const html=fs.readFileSync(require.resolve('../blocks/index.html'),'utf8');assert.match(html,/<textarea[^>]*id="pythonSource"[^>]*><\/textarea>/);
 console.log('PASS: empty startup, explicit examples, shared imports and one-time startup handling');
})().catch(e=>{console.error(e);process.exitCode=1;});
