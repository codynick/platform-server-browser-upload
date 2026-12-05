const assert=require('node:assert/strict');
const HW=require('../hardware.js'),Router=require('../live-router.js');
(async()=>{
 const hw=new HW({connected:true}),router=new Router(hw,{});let raw='0',calls=[];
 hw.request=async (command,prefix)=>{assert.equal(command,'CN@@SOIL@@');assert.equal(prefix,command);calls.push(command);return raw;};
 for(const [input,expected] of [['0',0],['25.0',25],['100',100],['-1',0],['ERR',0],['',0],['255',0],['NaN',0]]){
  raw=input;assert.equal(await router.call('cn_soil_read',{}),expected);
 }
 // Missing -> wet -> missing -> dry continues on the same hardware object.
 for(const input of ['0','80','0','12']){raw=input;assert.equal(await router.call('cn_soil_read',{}),Number(input));}
 hw.request=async()=>{throw Error('CJP disconnected')};
 await assert.rejects(()=>router.call('cn_soil_read',{}),/CJP disconnected/);
 console.log('PASS soil zero/normal/boundary/invalid readings; repeated recovery; transport errors preserved');
})().catch(e=>{console.error(e);process.exit(1)});
