(() => {
 'use strict';
 const quote=v=>JSON.stringify(v),safe=v=>String(v).replace(/[^A-Za-z0-9_]/g,'_').replace(/^[0-9]/,'v_$&')||'value';
 function generate(ws){
  const api=window.CodyMyBlocks,{defs}=api.executable(ws),specs=new Set(window.HARDWARE_SPECS.map(s=>s.type));
  const reserved=new Set(['__cn_target','math','random','time','json','wait','__cn_request','__cn_block','__cn_depth','__cn_timer','__cn_check','__cn_count','__cn_equal','False','True','None','and','or','not','if','else','for','while','in','def','async','await','global','return','class','try','finally','except','raise','import','from','pass','break','continue','lambda','with','as','is','del','yield','assert']);
  for(const name of ['elif','nonlocal','print','range','str','float','int','bool','len','abs','min','max','isinstance','type','ValueError','RuntimeError','__cn_repeat'])reserved.add(name);
  const allocate=(base,used=reserved)=>{let name=base,n=2;while(used.has(name))name=base+'_'+n++;used.add(name);return name;};
  const vars=new Map();for(const v of ws.getVariableMap().getAllVariables())vars.set(v.getId(),allocate(safe(v.name)));
  const functions=new Map(),params=new Map();for(const [id,d]of defs)functions.set(id,allocate('my_'+safe(d.cnProc_.name)));
  for(const [id,d]of defs){const used=new Set(reserved),p=new Map();for(const a of d.cnProc_.args)p.set(a.id,allocate('p_'+safe(a.name),used));params.set(id,p);}
  const variable=b=>vars.get(b.getFieldValue('VAR'))||(()=>{throw Error('Unknown variable in Python generation');})();
  const defaultValue=a=>a.type==='Number'?'0':a.type==='String'?'""':'False';
  const input=(b,n,owner,fallback='0')=>b.getInputTargetBlock(n)?value(b.getInputTargetBlock(n),owner):fallback;
  function value(b,owner=null){
   if(!b||!b.isEnabled())return '0';const f=n=>b.getFieldValue(n),v=(n,d)=>input(b,n,owner,d);
   switch(b.type){
    case 'cn_proc_param':{const p=b.cnParam_;if(p.proc!==owner||!params.get(owner)?.has(p.arg))throw Error('Use parameter '+p.name+' inside its own definition.');return params.get(owner).get(p.arg);}
    case 'cn_relay_switch':return f('VALUE')==='ON'?'1':'0';
    case 'cn_on_off':return quote(f('VALUE'));
    case 'cn_scalar_value':return quote(window.CodyEditorInputs.parseScalar(f('VALUE')));
    case 'math_number':return String(Number(f('NUM')));
    case 'text':return quote(String(f('TEXT')||''));
    case 'logic_boolean':return f('BOOL')==='TRUE'?'True':'False';
    case 'logic_null':return 'None';
    case 'variables_get':return variable(b);
    case 'logic_negate':return '(not '+v('BOOL','False')+')';
    case 'logic_operation':return '('+v('A','False')+(f('OP')==='AND'?' and ':' or ')+v('B','False')+')';
    case 'logic_compare':{const op={EQ:'==',NEQ:'!=',LT:'<',LTE:'<=',GT:'>',GTE:'>='}[f('OP')];return '('+v('A')+' '+op+' '+v('B')+')';}
    case 'math_arithmetic':return '('+v('A')+' '+{ADD:'+',MINUS:'-',MULTIPLY:'*',DIVIDE:'/',POWER:'**'}[f('OP')]+' '+v('B')+')';
    case 'math_single':{const n=v('NUM'),fn={NEG:'-',ABS:'abs',ROOT:'math.sqrt',LN:'math.log',LOG10:'math.log10',EXP:'math.exp',POW10:'10 **'}[f('OP')];if(!fn)throw Error('Unsupported math operation');return fn==='-'?'(-'+n+')':fn==='10 **'?'(10 ** '+n+')':fn+'('+n+')';}
    case 'math_round':{const n=v('NUM');return f('OP')==='ROUND'?'math.floor('+n+' + 0.5)':(f('OP')==='ROUNDUP'?'math.ceil':'math.floor')+'('+n+')';}
    case 'math_random_int':return 'random.randint(min(math.ceil('+v('FROM','1')+'), math.floor('+v('TO','10')+')), max(math.ceil('+v('FROM','1')+'), math.floor('+v('TO','10')+')))';
    case 'text_join':if((b.itemCount_??2)===0)return '""';return '('+Array.from({length:b.itemCount_??2},(_,i)=>'str('+v('ADD'+i,'""')+')').join(' + ')+')';
    case 'cn_timer_value':return '(time.monotonic() - __cn_timer)';
    default:return atomic(b,owner,true);
   }
  }
  function atomic(b,owner,output){
   if(!specs.has(b.type)&&!(/^(dash_|stage_|ai_)/.test(b.type)&&window.BlockRuntime.types.includes(b.type)))throw Error('Python generation does not support '+b.type);
   const fields={},values=[];for(const i of b.inputList||[]){for(const f of i.fieldRow||[])if(f.name&&!f.name.startsWith('__'))fields[f.name]=b.getFieldValue(f.name);if(i.connection){if(i.type===B.inputTypes?.STATEMENT||i.type===3)throw Error('Unsupported statement input in '+b.type);values.push(quote(i.name)+': '+input(b,i.name,owner,'None'));}}
   return '(await __cn_block('+quote(b.type)+', json.loads('+quote(JSON.stringify(fields))+'), {'+values.join(', ')+'}, '+(output?'True':'False')+'))';
  }
  const B=window.Blockly,pad=(lines,n)=>lines.map(l=>'    '.repeat(n)+l);
  function chain(first,owner=null,loopDepth=0){const lines=[];for(let b=first;b;b=b.getNextBlock()){
   if(!b.isEnabled())continue;const f=n=>b.getFieldValue(n),v=(n,d)=>input(b,n,owner,d),body=(n,depth=loopDepth)=>chain(b.getInputTargetBlock(n),owner,depth),suite=(n,depth)=>{const a=body(n,depth);return a.length?a:['pass'];};
   switch(b.type){
    case 'cn_proc_call':{const d=defs.get(b.cnProc_.id);if(!d)throw Error('Custom block missing: '+b.cnProc_.name);lines.push('await '+functions.get(d.cnProc_.id)+'('+d.cnProc_.args.map(a=>v(api.name(a),defaultValue(a))).join(', ')+')');break;}
    case 'cn_set_default_target':lines.push('__cn_target = '+quote(f('DESTINATION')));break;
    case 'variables_set':lines.push(variable(b)+' = '+v('VALUE'));break;
    case 'math_change':lines.push(variable(b)+' += '+v('DELTA','1'));break;
    case 'text_print':lines.push('print('+v('TEXT','""')+')');break;
    case 'cn_wait':lines.push('await wait('+v('SECONDS','1')+')');break;
    case 'cn_timer_reset':lines.push('__cn_timer = time.monotonic()');break;
    case 'controls_if':{for(let i=0;i<1+(b.elseifCount_||0);i++){lines.push((i?'elif ':'if ')+v('IF'+i,'False')+':',...pad(suite('DO'+i,loopDepth),1));}if(b.elseCount_)lines.push('else:',...pad(suite('ELSE',loopDepth),1));break;}
    case 'controls_repeat_ext':lines.push('for __cn_repeat in range(__cn_count('+v('TIMES','10')+')):',...pad(['await wait(0)',...suite('DO',loopDepth+1)],1));break;
    case 'cn_forever':case 'controls_whileUntil':{const condition=b.type==='cn_forever'?'True':b.getFieldValue('MODE')==='UNTIL'?'not ('+v('BOOL','False')+')':v('BOOL','False');lines.push('while '+condition+':',...pad(['await wait(0.01)',...suite('DO',loopDepth+1)],1));break;}
    case 'controls_flow_statements':if(!loopDepth)throw Error('Break/continue must be inside a loop in this custom block.');lines.push(f('FLOW')==='BREAK'?'break':'continue');break;
    default:lines.push(atomic(b,owner,false));
   }
  }return lines;}
  const lines=['# Browser Python generated from CodyNick Blocks.','from codynick import wait','from _codynick_bridge import request as __cn_request','import json, math, random, time','','__cn_target = "HARDWARE"','__cn_depth = 0','__cn_timer = time.monotonic()','','async def __cn_block(kind, fields, inputs, output=False):','    if fields.get("TARGET") == "DEFAULT":','        fields["TARGET"] = __cn_target','    return json.loads(await __cn_request("block", json.dumps(dict(type=kind, fields=fields, inputs=inputs, output=output))))','','def __cn_check(value, kind, name):','    valid = (type(value) in (int, float) and math.isfinite(value)) if kind == "Number" else isinstance(value, str) if kind == "String" else type(value) is bool','    if not valid:','        raise ValueError("Input " + name + " expects " + kind)','    return value','','def __cn_count(value):','    value = float(value)','    if not math.isfinite(value) or value < 0:','        raise ValueError("Repeat count must be a nonnegative number")','    return math.floor(value)',''];
  for(const alias of vars.values())lines.push(alias+' = 0');lines.push('');
  for(const [id,d]of defs){const m=d.cnProc_,p=params.get(id);lines.push('# '+m.name,'async def '+functions.get(id)+'('+m.args.map(a=>p.get(a.id)).join(', ')+'):',...pad(['global '+['__cn_target','__cn_depth','__cn_timer',...vars.values()].join(', '),...m.args.map(a=>p.get(a.id)+' = __cn_check('+p.get(a.id)+', '+quote(a.type)+', '+quote(a.name)+')'),'if __cn_depth >= 32:','    raise RuntimeError("Custom block call depth exceeds 32")','__cn_depth += 1','try:'],1),...pad(['await wait(0)',...chain(d.getInputTargetBlock('DO'),id)],2),'    finally:','        __cn_depth -= 1','');}
  const roots=ws.getTopBlocks(true).filter(b=>b.isEnabled()),starts=roots.filter(b=>b.type==='cn_event_start'),loops=roots.filter(b=>b.type==='cn_event_loop');
  lines.push('# When CodyNick starts');for(const b of starts)lines.push(...chain(b.getInputTargetBlock('DO')));
  if(loops.length){lines.push('while True:');for(const b of loops)lines.push(...pad(chain(b.getInputTargetBlock('DO')),1));lines.push('    await wait(0.05)');}
  return lines.join('\n')+'\n';
 }
 function previewButton(code){let button=document.getElementById('myBlocksUsePython');if(!button){button=document.createElement('button');button.id='myBlocksUsePython';button.type='button';button.textContent='Use in Python editor';document.querySelector('#pythonModal .modal').append(button);}button.hidden=false;button.onclick=async()=>{const api=window.CodyPythonPilot;if(!api)return;const state=api.exportProjectState();if(state.source.trim()&&state.source!==code&&!window.confirm('Replace the Python program with code generated from Blocks? Download your current Python code first to keep it.'))return;await api.restoreProjectState({...state,source:code,names:{...state.names,python:state.names.blocks||'My Blocks program'},language:'python',console:'',help:'Generated from Blocks. Custom blocks are async functions. Edit or Run this browser Python program.',cursorStart:0,cursorEnd:0,scrollTop:0,scrollLeft:0});document.getElementById('pythonModal').classList.remove('open');};}
 function openPreview(ws){try{const code=generate(ws);document.getElementById('pythonPreview').textContent=code;document.getElementById('pythonModal').classList.add('open');previewButton(code);}catch(error){window.alert(error.message);}}
 window.CodyMyBlocksPython={generate,previewButton,openPreview};
})();
