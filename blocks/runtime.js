'use strict';
class BlockRuntime {
 constructor(hardware,specs,report=()=>{}){this.defaultTarget='HARDWARE';this.hw=hardware;this.specs=new Map(specs.map(s=>[s.type,s]));this.report=report;this.vars=new Map();this.controller=null;this.sources=new Set();this.variableSources=new Map();}
 stop(reason='Stopped'){this.controller?.abort(new Error(reason));window.CodyAI?.stop();}
 async tick(){window.CodyAccess?.check();this.signal.throwIfAborted();await this.hw.wait(0,this.signal);}
 field(b,n){return b.getFieldValue(n);}
 async input(b,n,fallback=0){const v=b.getInputTargetBlock(n);return v?this.value(v):fallback;}
 onOff(value){
  const state=String(value).trim().toUpperCase().replace(/^'|'$/g,'');
  if(['ON','TRUE','1'].includes(state))return 'ON';
  if(['OFF','FALSE','0'].includes(state))return 'OFF';
  throw Error('Trim Bar state must be ON/OFF, true/false or 1/0.');
 }
 async args(b){const a={};for(const arg of this.specs.get(b.type).args||[]){if(arg.dropdown==='cn_relay_switch'){
   const child=b.getInputTargetBlock(arg.name);
   if(child&&!child.isEnabled())a[arg.name]=null;
   else if(!child&&!b.getInput(arg.name)&&b.id!=='python-block')a[arg.name]=this.field(b,arg.name)==="'ON'"?1:0;
   else a[arg.name]=await this.input(b,arg.name,null);
   continue;
  }
  if(arg.dropdown==='cn_on_off'){
   const legacy=this.field(b,arg.name)??arg.default;
   a[arg.name]=this.onOff(await this.input(b,arg.name,legacy));
   continue;
  }
  let v=arg.kind==='value'?await this.input(b,arg.name):this.field(b,arg.name);if(arg.kind==='number')v=Number(v);if(arg.kind==='dropdown'&&typeof v==='string'&&/^'.*'$/.test(v))v=v.slice(1,-1);a[arg.name]=v;}return a;}
 targetFor(b,defaultTarget=this.defaultTarget){
  const selected=this.field(b,'TARGET')||'HARDWARE';
  return selected==='DEFAULT'?defaultTarget:selected;
 }
 setDefaultTarget(target){
  if(!['HARDWARE','SIMULATION'].includes(target))throw Error('Invalid default target');
  this.defaultTarget=target;
  this.activeNeedsHardware=this.explicitHardware || (this.hasDefault && target==='HARDWARE');
 }
 async gadget(b){
  const target=this.targetFor(b);
  if(target==='SIMULATION'&&this.pendingScene?.length&&this.hw.prepareScene){
   this.hw.prepareScene(this.pendingScene);
   this.pendingScene=[];
  }
  if(this.field(b,'TARGET')==='DEFAULT')this.hw.check?.(b.type,{device:this.field(b,'device')},target);
  const v=await this.hw.call(b.type,await this.args(b),this.signal,target);if(this.specs.get(b.type).output)this.sources.add(target==='SIMULATION'?'Simulation':'Hardware');return v;}
 executable(workspace){if(!window.CodyMyBlocks){const result=[];const visit=b=>{for(;b;b=b.getNextBlock()){if(!b.isEnabled())continue;result.push(b);for(const input of b.inputList||[]){const child=input.connection?.targetBlock();if(child)visit(child);}}};for(const root of workspace.getTopBlocks(true))if(root.isEnabled()&&['cn_event_start','cn_event_loop'].includes(root.type)){result.push(root);visit(root.getInputTargetBlock('DO'));}return result;}const prepared=window.CodyMyBlocks.executable(workspace);this.procDefs=prepared.defs;return prepared.blocks;}
 async callProcedure(block){
  const d=this.procDefs?.get(block.cnProc_.id);if(!d)throw Error('Custom block is missing or disabled: '+block.cnProc_.name);
  const frames=this.procFrames||=[];if(frames.length>=32)throw Error('Custom block call depth exceeds 32. Check recursive calls.');
  const parentSources=this.sources,values=new Map();
  try{for(const arg of d.cnProc_.args){this.sources=new Set();const fallback=arg.type==='Number'?0:arg.type==='String'?'':false,value=await this.input(block,window.CodyMyBlocks.name(arg),fallback);if(arg.type==='Number'&&(typeof value!=='number'||!Number.isFinite(value))||arg.type==='String'&&typeof value!=='string'||arg.type==='Boolean'&&typeof value!=='boolean')throw Error(d.cnProc_.name+': input '+arg.name+' expects '+(arg.type==='String'?'Text':arg.type));values.set(arg.id,{value,sources:new Set(this.sources)});}}
  finally{this.sources=parentSources;}
  frames.push({id:d.cnProc_.id,values});
  try{await this.chain(d.getInputTargetBlock('DO'));}catch(error){if(error==='break'||error==='continue')throw Error('Use break/continue inside a loop in this custom block.');throw error;}
  finally{frames.pop();this.sources=parentSources;}
 }
 preflight(workspace){
  const blocks=this.executable(workspace);
  // Only an unconditional first setter can be resolved before execution.
  const setters=blocks.filter(b=>b.type==='cn_set_default_target');
  const start=workspace.getTopBlocks(true).find(b=>b.isEnabled()&&b.type==='cn_event_start');
  const fixed=setters.length===1 && start?.getInputTargetBlock('DO')===setters[0];
  const dynamic=setters.length>0 && !fixed;
  const startupTarget=fixed?this.field(setters[0],'DESTINATION'):'HARDWARE';
  const operations=[];
  const potential=[];
  this.explicitHardware=false;
  this.hasDefault=false;
  for(const b of blocks){
   if(!this.specs.has(b.type)||b.type==='cn_log')continue;
   const target=this.targetFor(b,'DEFAULT');
   if(target==='DEFAULT'){
    this.hasDefault=true;
    if(dynamic){
     // Conditional target changes are resolved when the first simulated call runs.
     if(setters.some(s=>this.field(s,'DESTINATION')==='SIMULATION'))potential.push({type:b.type,args:{device:this.field(b,'device')}});
     continue;
    }
   }else if(target==='HARDWARE')this.explicitHardware=true;
   const initial=this.targetFor(b,startupTarget);
   const device=this.field(b,'device');
   try{if(initial!=='SIMULATION'||!this.hw.prepareScene)this.hw.check?.(b.type,{device},initial);}
   catch(e){throw Error(b.type+' ['+b.id+']: '+e.message);}
   operations.push({type:b.type,target:initial,args:{device:String(device||'STANDALONE').replace(/^'|'$/g,'')}});
  }
  this.pendingScene=potential;
  const simulated=operations.filter(op=>op.target==='SIMULATION');
  if(simulated.length&&this.hw.prepareScene){
   this.hw.prepareScene([...simulated,...potential]);
   this.pendingScene=[];
  }
  return operations;
 }
 variable(b){return this.field(b,'VAR');}
 async value(b){await this.tick();if(!b||!b.isEnabled())return 0;const f=n=>this.field(b,n),v=(n,d)=>this.input(b,n,d);if(b.type.startsWith('ai_')){this.sources.add('AI');return window.CodyAIBlocks.execute(b,this);}if(b.type.startsWith('stage_')){this.sources.add('Sprites');return window.CodySpriteBlocks.execute(b,this);}if(this.specs.has(b.type))return this.gadget(b);if(b.type==='dash_browse_selected'){this.sources.add('Dashboard');return !!window.CodyAIWorkbench?.browseSelected?.(f('NAME'));}if(['dash_text_value','dash_select_value'].includes(b.type)){this.sources.add('Dashboard');return this.hw.store.dashboard('dash_read',{NAME:f('NAME')});}if(['dash_button_pressed','dash_button_clicked','dash_toggle_value','dash_slider_value'].includes(b.type)){this.sources.add('Dashboard');return this.hw.store.dashboard(b.type,{NAME:f('NAME')});}switch(b.type){
 case 'cn_proc_param':{const p=b.cnParam_,frame=this.procFrames?.at(-1),entry=frame?.id===p.proc?frame.values.get(p.arg):null;if(!entry)throw Error('Parameter '+p.name+' is outside its custom block call.');for(const source of entry.sources)this.sources.add(source);return entry.value;}
 case 'cn_relay_switch':return f('VALUE')==='ON'?1:0;
 case 'cn_on_off':return f('VALUE');
 case 'cn_scalar_value':return window.CodyEditorInputs.parseScalar(f('VALUE'));
 case 'math_number':return Number(f('NUM'));
 case 'text':return f('TEXT');
 case 'logic_boolean':return f('BOOL')==='TRUE';
 case 'logic_null':return null;
 case 'logic_negate':return !await v('BOOL',false);
 case 'logic_operation':return f('OP')==='AND'?(await v('A',false)&&await v('B',false)):(await v('A',false)||await v('B',false));
 case 'logic_compare':{const a=await v('A'),c=await v('B');switch(f('OP')){case 'EQ':return a===c;case 'NEQ':return a!==c;case 'LT':return a<c;case 'LTE':return a<=c;case 'GT':return a>c;case 'GTE':return a>=c;}break;}
 case 'math_arithmetic':{const a=Number(await v('A')),c=Number(await v('B'));return {ADD:()=>a+c,MINUS:()=>a-c,MULTIPLY:()=>a*c,DIVIDE:()=>a/c,POWER:()=>a**c}[f('OP')]();}
 case 'math_single':{const n=Number(await v('NUM'));const fn={NEG:x=>-x,ABS:Math.abs,ROOT:Math.sqrt,LN:Math.log,LOG10:Math.log10,EXP:Math.exp,POW10:x=>10**x}[f('OP')];if(!fn)throw Error('Unsupported math operation');return fn(n);}
 case 'math_round':return {ROUND:Math.round,ROUNDUP:Math.ceil,ROUNDDOWN:Math.floor}[f('OP')](Number(await v('NUM')));
 case 'math_random_int':{const a=Math.ceil(Number(await v('FROM',1))),c=Math.floor(Number(await v('TO',10)));return Math.floor(Math.random()*(Math.max(a,c)-Math.min(a,c)+1))+Math.min(a,c);}
 case 'variables_get':for(const source of this.variableSources.get(this.variable(b))||[])this.sources.add(source);return this.vars.get(this.variable(b))??0;
 case 'text_join':{const parts=[];for(let i=0;i<(b.itemCount_??2);i++)parts.push(String(await v('ADD'+i,'')));return parts.join('');}
 case 'cn_timer_value':return (performance.now()-this.timer)/1000;
 default:throw Error('Unsupported value block: '+b.type);
 }throw Error('Invalid block '+b.type);}
 async chain(b){for(;b;b=b.getNextBlock()){await this.tick();if(!b.isEnabled())continue;this.report('block',b.id);if(b.type.startsWith('ai_')){await window.CodyAIBlocks.execute(b,this);continue;}if(b.type.startsWith('stage_')){await window.CodySpriteBlocks.execute(b,this);continue;}if(this.specs.has(b.type)){await this.gadget(b);continue;}if(b.type.startsWith('dash_')){this.sources.clear();const a={};for(const f of ['NAME','TYPE','TITLE','COUNT','MIN','MAX','STEP','INITIAL','COLOR','WIDTH','HEIGHT','FONT','SIZE','HORIZONTAL','VERTICAL'])a[f]=this.field(b,f);if(b.getInput('VALUE'))a.VALUE=await this.input(b,'VALUE');if(b.type==='dash_options')a.OPTIONS=String(this.field(b,'OPTIONS')||'').split('|').map(v=>v.trim()).filter(Boolean).map(v=>({label:v,value:v}));a.SOURCE=[...this.sources].join(' + ')||'Program';this.hw.store.dashboard(b.type,a);continue;}const v=(n,d)=>this.input(b,n,d),body=n=>this.chain(b.getInputTargetBlock(n));switch(b.type){
 case 'cn_proc_call':await this.callProcedure(b);break;
 case 'cn_event_start':case 'cn_event_loop':await body('DO');break;
 case 'cn_set_default_target':this.setDefaultTarget(this.field(b,'DESTINATION'));break;
 case 'cn_wait':{const seconds=Number(await v('SECONDS',1));if(!Number.isFinite(seconds)||seconds<0||seconds>86400)throw Error('Wait must be between 0 and 86400 seconds');await this.hw.wait(seconds*1000,this.signal);break;}
 case 'cn_timer_reset':this.timer=performance.now();break;
 case 'text_print':this.hw.t.log('PROGRAM '+await v('TEXT',''));break;
 case 'math_change':this.sources=new Set(this.variableSources.get(this.variable(b))||[]);this.vars.set(this.variable(b),Number(this.vars.get(this.variable(b))??0)+Number(await v('DELTA',1)));this.variableSources.set(this.variable(b),new Set(this.sources));break;
 case 'variables_set':this.sources.clear();this.vars.set(this.variable(b),await v('VALUE'));this.variableSources.set(this.variable(b),new Set(this.sources));break;
 case 'controls_if':{let found=false;for(let i=0;i<1+(b.elseifCount_||0);i++){if(await v('IF'+i,false)){await body('DO'+i);found=true;break;}}if(!found&&b.elseCount_)await body('ELSE');break;}
 case 'controls_repeat_ext':{const count=Math.floor(Number(await v('TIMES',10)));if(!Number.isFinite(count)||count<0)throw Error('Repeat count must be a nonnegative number');for(let i=0;i<count;i++){await this.tick();try{await body('DO');}catch(e){if(e==='break')break;if(e!=='continue')throw e;}}break;}
 case 'cn_forever':case 'controls_whileUntil':while(b.type==='cn_forever'||(Boolean(await v('BOOL',false))!==(this.field(b,'MODE')==='UNTIL'))){await this.tick();try{await body('DO');}catch(e){if(e==='break')break;if(e!=='continue')throw e;}await this.hw.wait(10,this.signal);}break;
 case 'controls_flow_statements':throw this.field(b,'FLOW')==='BREAK'?'break':'continue';
 default:throw Error('Unsupported statement block: '+b.type);
 }}}
 async run(workspace){if(this.controller)throw Error('Program already running');this.controller=new AbortController();this.signal=this.controller.signal;this.vars.clear();this.variableSources.clear();this.procFrames=[];this.sources.clear();this.timer=performance.now();try{const operations=this.preflight(workspace);
 this.setDefaultTarget('HARDWARE');
 await this.hw.startupCheck?.(operations,this.signal);
 const roots=workspace.getTopBlocks(true).filter(b=>b.isEnabled());const starts=roots.filter(b=>b.type==='cn_event_start'),loops=roots.filter(b=>b.type==='cn_event_loop');if(!starts.length&&!loops.length)throw Error('Place your blocks inside a start or loop block.');for(const b of this.executable(workspace)){const supported=this.specs.has(b.type)||BlockRuntime.types.includes(b.type);if(!supported)throw Error('Unsupported block: '+b.type);}for(const b of starts)await this.chain(b.getInputTargetBlock('DO'));while(loops.length){for(const b of loops)await this.chain(b.getInputTargetBlock('DO'));await this.hw.wait(50,this.signal);}}finally{this.controller.abort();this.controller=null;this.report('block',null);}}
}
BlockRuntime.types=['cn_relay_switch','cn_set_default_target','cn_on_off','cn_event_start','cn_event_loop','cn_wait','cn_forever','cn_timer_value','cn_timer_reset','math_number','text','logic_boolean','logic_null','logic_negate','logic_operation','logic_compare','math_arithmetic','math_single','math_round','math_random_int','variables_get','math_change','text_join','variables_set','text_print','controls_if','controls_repeat_ext','controls_whileUntil','controls_flow_statements','dash_clear','dash_create','dash_create_info','dash_create_gauge','dash_create_graph','dash_set','dash_info_set','dash_gauge_set','dash_append','dash_history','dash_range','dash_appearance','dash_font'];
if(typeof module!=='undefined')module.exports=BlockRuntime;else window.BlockRuntime=BlockRuntime;

BlockRuntime.types.push('dash_create_button','dash_create_switch','dash_create_slider','dash_create_led','dash_button_pressed','dash_button_clicked','dash_toggle_value','dash_slider_value','dash_toggle_set','dash_slider_set','dash_led_set');
