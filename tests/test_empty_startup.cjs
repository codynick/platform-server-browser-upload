const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(require.resolve('../blocks/project-files.js'),'utf8');
const handler=source.match(/window.addEventListener\('codynick-account-ready',async\(\)=>\{([\s\S]*?)\n \}\);/)[1];
async function scenario(search,{sharedReady=true}={}){
 const calls=[];let pending;
 const window={CodySharingImport:sharedReady?async()=>calls.push('shared'):null,addEventListener:(event,fn)=>pending=fn};
 const context={URLSearchParams,location:{search},window,fetch:async()=>{calls.push('catalog');return {ok:true,json:async()=>({chosen:{}})};},loadExample:async id=>calls.push(id),say:text=>calls.push(text)};
 const load=vm.runInNewContext('(()=>{let initialLoaded=false;return async()=>{'+handler+'};})()',context);
 await load();await load();return {calls,window,pending};
}
(async()=>{
 assert.deepEqual((await scenario('')).calls,[]);
 assert.deepEqual((await scenario('?example=chosen')).calls,['catalog','chosen']);
 assert.deepEqual((await scenario('?shared=abc&example=chosen')).calls,['shared']);
 const delayed=await scenario('?shared=abc',{sharedReady:false});assert.deepEqual(delayed.calls,[]);delayed.window.CodySharingImport=async()=>delayed.calls.push('shared');await delayed.pending();assert.deepEqual(delayed.calls,['shared']);
 assert(!fs.readFileSync(require.resolve('../blocks/blocks.js'),'utf8').includes("load(example('blink'));"));
 const html=fs.readFileSync(require.resolve('../blocks/index.html'),'utf8');assert.match(html,/<textarea[^>]*id="pythonSource"[^>]*><\/textarea>/);
 console.log('PASS: empty startup, explicit examples, shared imports and one-time startup handling');
})().catch(e=>{console.error(e);process.exitCode=1;});
