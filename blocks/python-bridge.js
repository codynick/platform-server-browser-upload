'use strict';
(() => {
 const allowed=new Set(['cn_trim_raw','cn_trim_percent','cn_trim_level','cn_trim_segment','cn_trim_buzzer','cn_relay_set','cn_relay_led','cn_relay_state','cn_flow_rate','cn_flow_total','cn_flow_reset','cn_hardware_status','cn_df_whole','cn_df_whole_wait','cn_df_persian','cn_df_persian_wait','cn_df_number','cn_df_number_wait','cn_df_phrase','cn_df_phrase_wait','cn_df_emotion','cn_df_emotion_wait','cn_df_track','cn_df_track_wait','cn_df_busy','cn_df_volume','cn_df_control','cn_df_wait','cn_air_temperature','cn_air_humidity','cn_light_read','cn_temperature_read','cn_soil_read','cn_motion_detect','cn_rfid_readuid','cn_ultrasonic_read','cn_joystick_states','cn_joystick_position','cn_joystick_click','cn_rgb_matrix_set','cn_rgb_matrix_clear','cn_led_matrix_clear','cn_led_matrix_display_text','cn_led_matrix_set_pixel','cn_seven_segment_display','cn_seven_segment_display_value','cn_sound_play_until_done']);
 class PythonBridge {
  constructor(router,store,signal){this.router=router;this.store=store;this.signal=signal;this.hardwareUsed=false;}
  async request(op,json){
   this.signal.throwIfAborted();const a=this.parse(json,(op==='block'||op==='preflight')?240000:8192);
   if(op==='preflight'){const ops=a.operations;if(!Array.isArray(ops)||ops.length>2000)throw Error('Invalid startup hardware check');this.hardwareUsed=ops.some(o=>o.target==='HARDWARE'&&o.type!=='cn_log');await this.router.startupCheck(ops,this.signal);return 'null';}
   if(op==='block'){
    const spec=window.HARDWARE_SPECS.find(s=>s.type===a.type),extension=/^(dash_|stage_|ai_)/.test(a.type)&&window.BlockRuntime.types.includes(a.type);
    if(!spec&&!extension)throw Error('Unsupported generated Python block');
    const fields=a.fields||{},values=a.inputs||{};if(typeof fields!=='object'||Array.isArray(fields)||typeof values!=='object'||Array.isArray(values)||Object.keys(fields).length>64||Object.keys(values).length>64||typeof a.output!=='boolean')throw Error('Invalid generated Python block data');
    if(spec){if(!['HARDWARE','SIMULATION'].includes(fields.TARGET||'HARDWARE'))throw Error('Invalid block target');if((fields.TARGET||'HARDWARE')==='HARDWARE')this.hardwareUsed=true;}
    if(a.type.startsWith('stage_')&&!this.stageStarted){window.CodySpriteStage.beginRun();this.stageStarted=true;}
    const runtime=this.atomicRuntime||=(new window.BlockRuntime(this.router,window.HARDWARE_SPECS));runtime.signal=this.signal;runtime.sources=new Set(['Python']);
    runtime.input=async(b,name,fallback=0)=>{runtime.sources.add('Python');return Object.hasOwn(values,name)?values[name]:fallback;};
    const block={type:a.type,id:'python-block',inputList:[],isEnabled:()=>true,getFieldValue:name=>Object.hasOwn(fields,name)?fields[name]:null,getInput:name=>Object.hasOwn(values,name)?{}:null,getNextBlock:()=>null,getInputTargetBlock:()=>null};
    const value=a.output?await runtime.value(block):await runtime.chain(block);return JSON.stringify(value??null);
   }
   if(op==='ai')return JSON.stringify(await window.CodyAI.command(a.action,a.args||{},this.signal));
   if(op==='dashboard'){if(a.action==='image_selected')return JSON.stringify(!!window.CodyAIWorkbench?.browseSelected?.(a.name));return JSON.stringify(this.store.dashboard(a.action==='clicked'?'dash_button_clicked':a.action==='pressed'?'dash_button_pressed':'dash_read',{NAME:String(a.name||'Value')}));}
   if(op==='sprite'){
    if(!window.CodySpriteStage)throw Error('Sprite stage is unavailable. Reload the editor.');
    if(!this.stageStarted){window.CodySpriteStage.beginRun();this.stageStarted=true;}
    const result=await window.CodySpriteStage.command(a.action,a.args||{},this.signal);
    return JSON.stringify(result??null);
   }
   if(op==='wait'){
    if(typeof a.seconds!=='number'||!Number.isFinite(a.seconds)||a.seconds<0||a.seconds>86400)throw Error('Wait must be between 0 and 86400 seconds');
    await this.router.wait(a.seconds*1000,this.signal);return 'null';
   }
   if(op!=='gadget'||!allowed.has(a.block)||!['HARDWARE','SIMULATION'].includes(a.target))throw Error('Unsupported Python gadget operation');
   if(a.target==='HARDWARE')this.hardwareUsed=true;
   const value=await this.router.call(a.block,a.args||{},this.signal,a.target);
   return JSON.stringify(value??null);
  }
  parse(json,limit=8192){if(typeof json!=='string'||json.length>limit)throw Error('Python request is too large');const a=JSON.parse(json);if(!a||typeof a!=='object'||Array.isArray(a))throw Error('Invalid Python request');return a;}
  notify(op,json){
   this.signal.throwIfAborted();if(op!=='dashboard')throw Error('Unsupported Python notification');
   const a=this.parse(json,240000),v=a.args||{},name=String(v.name||'Value');if(json.length>8192&&(a.action!=='show'||typeof v.value!=='string'||v.value.length>200000))throw Error('Python notification is too large');
   const send=(action,args={})=>this.store.dashboard(action,{NAME:name,SOURCE:'Python',...args});
   if(['text_input','select','image','table','button','toggle','slider','led','browse'].includes(a.action)){send('dash_create_'+(a.action==='toggle'?'switch':a.action),{TITLE:v.title||name,MIN:v.minimum,MAX:v.maximum,STEP:v.step,INITIAL:v.initial});return;}
   if(['set_led','set_toggle','set_slider'].includes(a.action)){const type={set_led:'led',set_toggle:'switch',set_slider:'slider'}[a.action];if(this.store.read().widgets[name]?.type!==type)throw Error('Wrong widget type: '+name);send('dash_set',{VALUE:v.value});return;}
   if(a.action==='font'){send('dash_font',{FONT:'Arial',SIZE:v.size,HORIZONTAL:'left',VERTICAL:'top'});return;}if(a.action==='options'){send('dash_options',{OPTIONS:v.options});return;}if(a.action==='title'){send('dash_title',{VALUE:v.title});return;}
   if(a.action==='clear'){send('dash_clear');return;}
   if(a.action==='show'){
    if(!Object.hasOwn(this.store.read().widgets,name))send('dash_create_info',{TITLE:name});
    send('dash_set',{VALUE:v.value});return;
   }
   if(a.action==='gauge'){send('dash_create_gauge',{TITLE:name});send('dash_range',{MIN:v.minimum,MAX:v.maximum});return;}
   if(a.action==='graph'){send('dash_create_graph',{TITLE:name});send('dash_history',{COUNT:v.history});return;}
   if(a.action==='append'){send('dash_append',{VALUE:v.value});return;}
   throw Error('Unsupported dashboard action');
  }
 }
 if(typeof module!=='undefined')module.exports=PythonBridge;else window.CodyPythonBridge=PythonBridge;
})();
