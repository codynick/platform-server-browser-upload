const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const Hardware=require('../blocks/hardware.js');
const listeners=new Map();let settings={command_ms:20,read_ms:10};
global.window={CodyHardwareTiming:{get:key=>settings[key]},addEventListener:(n,f)=>{if(!listeners.has(n))listeners.set(n,new Set());listeners.get(n).add(f);},removeEventListener:(n,f)=>listeners.get(n)?.delete(f)};
const transport={connected:true,preview(){},async send(text){if(text.startsWith('CN@@JOY@@'))for(const fn of [...(listeners.get('cjp-line')||[])])fn({detail:text+'R____'});}};
(async()=>{
 const hw=new Hardware(transport),waits=[];hw.wait=async ms=>waits.push(ms);
 await hw.call('cn_rgb_matrix_clear',{});assert.deepEqual(waits.splice(0),[20]);
 assert.equal(await hw.call('cn_joystick_position',{device:'CJP',pos:'right'}),true);assert.deepEqual(waits.splice(0),[10]);
 await hw.call('cn_rgb_matrix_set',{led:0,color:'#00FFFF'});assert.deepEqual(waits.splice(0),[]);
 settings={command_ms:0,read_ms:0};await hw.call('cn_rgb_matrix_clear',{});assert.deepEqual(waits.splice(0),[]);
 await hw.call('cn_joystick_states',{device:'CJP'});assert.deepEqual(waits.splice(0),[0]);
 delete window.CodyHardwareTiming;await hw.call('cn_rgb_matrix_clear',{});assert.deepEqual(waits.splice(0),[60]);
 // Settings polling validates the public response and retains defaults on failure.
 let refresh;let response={command_ms:12,read_ms:7};
 const context={window:{addEventListener(){}},document:{getElementById:()=>null},setInterval:fn=>refresh=fn,fetch:async()=>({ok:true,json:async()=>response})};
 vm.runInNewContext(fs.readFileSync(require.resolve('../assets/hardware-timing.js'),'utf8'),context);
 await new Promise(r=>setImmediate(r));assert.equal(context.window.CodyHardwareTiming.get('command_ms'),12);
 response={command_ms:-1,read_ms:8};await refresh();assert.equal(context.window.CodyHardwareTiming.get('read_ms'),7);
 response={command_ms:0,read_ms:0};await refresh();assert.equal(context.window.CodyHardwareTiming.get('read_ms'),0);
 console.log('PASS: hardware delays, explicit RGB zero, reset fallback and live settings refresh');
})().catch(e=>{console.error(e);process.exitCode=1;});
