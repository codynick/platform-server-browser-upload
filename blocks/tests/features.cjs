const assert=require('node:assert/strict'),vm=require('node:vm'),fs=require('node:fs');
const source=fs.readFileSync('blocks/features.js','utf8');
async function run(value,fail=false){
 const root={dataset:{}},styles=[],select={options:[]};let observed;
 for(const value of ['ai-ocr-reader','hello','ai-voice-question-answer']){const option={value,remove(){select.options=select.options.filter(o=>o!==option);}};select.options.push(option);}
 const context={document:{documentElement:root,head:{append:s=>styles.push(s)},createElement:()=>({}),getElementById:()=>select},Event:class{},MutationObserver:class{constructor(cb){observed=cb;}observe(){}},fetch:async()=>{if(fail)throw Error('offline');return {ok:true,json:async()=>({features:{ai_visible:value}})};}};
 context.window=context;context.dispatchEvent=()=>{};
 vm.runInNewContext(source,context);await context.CodyFeatures.ready;
 return {api:context.CodyFeatures,root,styles,select,observed};
}
(async()=>{
 const catalog={normal:{title:'Normal'},ai:{title:'AI',ai:true},categoryOnly:{category:'AI'}};
 for(const shown of [true,false]){
  const {api,root,styles,select,observed}=await run(shown);
  assert.equal(root.dataset.aiVisible,String(shown));
  assert.equal(select.options.length,shown?3:1);
  if(!shown){const option={value:'ai-restored-option',remove(){select.options=select.options.filter(o=>o!==option);}};select.options.push(option);observed();assert.deepEqual(select.options.map(o=>o.value),['hello']);}
  assert.deepEqual(Object.keys(api.filterExamples(catalog)),shown?Object.keys(catalog):['normal']);
  for(const selector of ['#aiToolboxTab','#show-ai','#aiPanel'])assert.ok(styles[0].textContent.includes(selector));
  assert.equal(Object.keys(catalog).length,3,'filter must preserve the source catalogue for direct links');
 }
 assert.equal((await run(undefined)).root.dataset.aiVisible,'true');
 assert.equal((await run(false,true)).root.dataset.aiVisible,'true');
 console.log('PASS: AI visibility, mixed catalogue filtering, defaults, offline fallback, original catalogue preserved');
})().catch(e=>{console.error(e);process.exit(1)});
