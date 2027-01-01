// Flow Meter card, its movable sensor, and the water pipe, valve and tank assets.
(()=>{
'use strict';
const S=window.CodyLiveStore,M=window.CodyWaterWorld,$=id=>document.getElementById(id),stage=$('stage'),nodes=new Map(),ns='http://www.w3.org/2000/svg';
const gadget=$('gadget-flow'),photo=gadget.querySelector('.flow-photo');
const water=()=>S.read().scene.water,find=(w,id)=>w.assets.find(a=>a.id===id);
function change(fn){S.update(s=>{fn(s.scene.water,s.scene);M.advance(s.scene);});refresh();}
// Touch the page only when something changed; refresh runs ten times a second.
const set=(el,key,value)=>{value=String(value);if(el.getAttribute(key)!==value)el.setAttribute(key,value);};
const text=(el,value)=>{if(el.textContent!==value)el.textContent=value;};
const css=(el,key,value)=>{if(el.style.getPropertyValue(key)!==value)el.style.setProperty(key,value);};
const limit=(v,lo,hi)=>Math.max(lo,Math.min(hi,v)),scale=()=>window.CodySimulatorView.snapshot().camera.scale;
const number=v=>String(Math.round(v*100)/100);

function movable(node,handle,get,move,drop=()=>{}){
 let drag=null;
 node.addEventListener('pointerdown',e=>{
  e.stopPropagation();
  if(e.button!==0||drag||!e.target.closest(handle)||e.target.closest('button,input,select,[data-tap]'))return;
  const p=get();if(!p)return;
  e.preventDefault();node.focus({preventScroll:true});node.setPointerCapture(e.pointerId);
  drag={id:e.pointerId,cx:e.clientX,cy:e.clientY,x:p.x,y:p.y};
 });
 node.addEventListener('pointermove',e=>{if(drag?.id===e.pointerId)move(drag.x+(e.clientX-drag.cx)/scale(),drag.y+(e.clientY-drag.cy)/scale());});
 for(const type of ['pointerup','pointercancel','lostpointercapture'])node.addEventListener(type,e=>{if(drag?.id===e.pointerId){drag=null;drop();}});
 node.addEventListener('keydown',e=>{
  if(e.target!==node)return;
  const delta={ArrowLeft:[-8,0],ArrowRight:[8,0],ArrowUp:[0,-8],ArrowDown:[0,8]}[e.key],p=delta&&get();
  if(p){e.preventDefault();e.stopPropagation();move(p.x+delta[0],p.y+delta[1]);drop();}
 });
 node.addEventListener('dblclick',e=>e.stopPropagation());
}
// Pull a sensor or valve onto the centre line when it is close to a pipe.
function fitted(w,p,kind){const pipe=M.pipeAt(w,p,kind);return pipe?{x:p.x,y:pipe.y+M.CENTRE}:p;}
const caption=(name,extra)=>`<div class="water-tag"><div><strong>${name}</strong><span class="water-note"></span></div>${extra}<button class="gadget-remove" aria-label="Remove ${name.toLowerCase()}" title="Remove">×</button></div>`;

/* Artwork */
const chevrons=[130,230,330,430,530].map(x=>`<path d="M${x-6} 72l9 8-9 8"/>`).join('');
// The tap turns clockwise from closed (0 L/min) to fully open (30 L/min).
const TURN=270,MAX=30,WHEEL={x:640,y:-8};
const spot=(angle,radius)=>{const a=(angle-225)*Math.PI/180;return `${(Math.cos(a)*radius).toFixed(1)} ${(Math.sin(a)*radius).toFixed(1)}`;};
const arc=angle=>`M${spot(0,47)}A47 47 0 ${angle>180?1:0} 1 ${spot(angle,47)}`;
const art={
 pipe:`<svg width="790" height="170" aria-hidden="true"><g class="water-grab">
  <rect x="40" y="62" width="665" height="36" fill="#8fa0aa"/><path d="M700 62h15a46 46 0 0 1 46 46v46h-36v-42a14 14 0 0 0-14-14h-11z" fill="#8fa0aa"/>
  <rect x="40" y="67" width="665" height="26" fill="#dfe7ec"/><path d="M700 67h15a41 41 0 0 1 41 41v46h-26v-42a19 19 0 0 0-19-19h-11z" fill="#dfe7ec"/>
  <rect class="pipe-water" x="40" y="67" width="600" height="26" fill="#4fb0ea"/><path class="pipe-elbow" d="M635 67h80a41 41 0 0 1 41 41v46h-26v-42a19 19 0 0 0-19-19H635z" fill="#4fb0ea"/>
  <rect x="40" y="67" width="665" height="5" fill="#fff" opacity=".35"/>
  <rect x="2" y="30" width="86" height="100" rx="9" fill="#7c8d96" stroke="#5b6b74" stroke-width="2"/><path d="M45 56q24 31 0 44q-24-13 0-44z" fill="#bfe3f8"/></g>
  <g class="pipe-arrows" fill="none" stroke="#fff" stroke-width="4" stroke-linecap="round">${chevrons}</g>
  <g class="pipe-leak"><path d="M574 92l6 7-4 3 7 6" fill="none" stroke="#37474f" stroke-width="3"/><g class="leak-drops" fill="#3ba3e4"><path d="M580 108q8 11 0 15q-8-4 0-15z"/><path d="M580 108q8 11 0 15q-8-4 0-15z"/></g></g>
  <g class="water-grab"><rect x="615" y="51" width="50" height="58" rx="7" fill="#a9b6bd" stroke="#74838b" stroke-width="2"/><rect x="633" y="18" width="14" height="36" fill="#74838b"/></g>
  <g data-tap tabindex="0" role="slider" aria-label="Water tap, litres per minute" aria-valuemin="0" aria-valuemax="${MAX}" transform="translate(${WHEEL.x} ${WHEEL.y})"><title>Turn the tap clockwise for more water. Click to close or open it.</title>
   <circle class="tap-target" r="54" fill="transparent"/><path d="${arc(TURN)}" fill="none" stroke="#c5d0d6" stroke-width="6" stroke-linecap="round"/><path class="tap-arc" fill="none" stroke="#1c86d1" stroke-width="6" stroke-linecap="round"/>
   <g class="tap-wheel"><circle r="36" fill="#1c86d1" stroke="#0e629f" stroke-width="3"/>${[0,90,180,270].map(a=>`<path d="M0-31V-10" stroke="#0e629f" stroke-width="7" stroke-linecap="round" transform="rotate(${a+45})"/>`).join('')}<circle r="10" fill="#0e629f"/><circle class="tap-mark" cx="-19.1" cy="19.1" r="6" fill="#fff"/></g></g>
  <text class="tap-text" x="${WHEEL.x+62}" y="${WHEEL.y+2}" font-size="17" font-weight="700" fill="#14304d"></text></svg>`,
 valve:`<svg width="130" height="130" viewBox="-65 -85 130 130" aria-hidden="true"><g class="water-grab"><rect x="-52" y="-80" width="104" height="116" fill="transparent"/><path class="valve-body" d="M-48-32L0 0-48 32zM48-32L0 0 48 32z" stroke="#263238" stroke-width="2.5"/><path d="M0 0v-45" stroke="#263238" stroke-width="10"/><rect x="-36" y="-78" width="72" height="36" rx="5" fill="#37474f"/><text class="valve-text" y="-55" font-size="14" font-weight="700" fill="#fff" text-anchor="middle"></text></g></svg>`,
 tank:`<svg width="330" height="245" aria-hidden="true"><g class="water-grab"><rect x="3" y="18" width="264" height="220" fill="#fffc"/><rect class="tank-water" x="3" width="264" fill="#4fb0ea" opacity=".8"/><path d="M0 8V227q0 12 12 12h246q12 0 12-12V8" fill="none" stroke="#6b7c86" stroke-width="5"/></g>${[0,2,4,6,8,10].map(v=>`<path d="M270 ${238-v*22}h-20" stroke="#40525c" stroke-width="2"/><text x="282" y="${243-v*22}" font-size="14" fill="#40525c">${v} L</text>`).join('')}</svg>`
};
const ribs=x=>`<rect x="${x}" y="-27" width="44" height="54" rx="3" fill="#23282b"/>`+[6,14,22,30,38].map(i=>`<path d="M${x+i}-27v54" stroke="#4a5257" stroke-width="2"/>`).join('');

/* Flow sensor */
const sensor=document.createElement('div');sensor.className='water-asset flow-sensor';sensor.tabIndex=0;sensor.setAttribute('role','group');sensor.setAttribute('aria-label','Flow sensor. Drag it onto a water pipe; arrow keys also move it');sensor.title='Drag the sensor onto a water pipe';
sensor.innerHTML=`<svg width="180" height="150" viewBox="-90 -75 180 150" aria-hidden="true"><g class="water-grab">${ribs(-84)}${ribs(40)}<circle r="58" fill="#1d2224"/><circle r="49" fill="#30383c"/><g class="flow-wheel">${[18,78,138,198,258,318].map(a=>`<path d="M0 0V-40" stroke="#6b787f" stroke-width="7" transform="rotate(${a})"/>`).join('')}<circle r="12" fill="#7d8a91"/></g></g><path class="flow-turn" d="M0-70a70 70 0 0 1 60 35m2-13-2 14-13-3M0 70a70 70 0 0 1-60-35m-2 13 2-14 13 3" fill="none" stroke="#1c86d1" stroke-width="4" stroke-linecap="round"/></svg>`;
const overlay=z=>{const svg=document.createElementNS(ns,'svg');svg.classList.add('water-overlay');svg.style.zIndex=z;svg.setAttribute('aria-hidden','true');stage.append(svg);return svg;};
const behind=overlay(4),front=overlay(8);
behind.innerHTML='<path class="flow-cable" fill="none" stroke="#1d2224" stroke-width="10" stroke-linecap="round"/>';
stage.append(sensor);
const dock=p=>({x:p.x+404,y:p.y+245}),at=s=>s.scene.water.sensor||(s.scene.gadgets.flow&&dock(s.scene.gadgets.flow));
movable(sensor,'.water-grab',()=>at(S.read()),(x,y)=>change(w=>{
 w.sensor=fitted(w,{x:limit(x,90,2700),y:limit(y,70,1750)},'sensor');
 if(M.pipeAt(w,w.sensor,'sensor'))w.enabled=true;
}));
$('flowReturn').onclick=()=>change(w=>{w.sensor=null;w.enabled=false;});
$('flowReset').onclick=()=>change(w=>{w.volume=0;});
$('flowWorld').onchange=e=>{const on=e.target.checked;change(w=>{w.enabled=on;});};
$('flowValue').oninput=$('flowSlider').oninput=e=>{const v=Number(e.target.value);if(e.target.value===''||!Number.isFinite(v)||v<0||v>30)return;change(w=>{w.manual=Math.round(v*10)/10;});};

/* Settings */
function dialog(id,title,fields,apply){
 const d=document.createElement('dialog');d.className='cup-settings water-settings';d.setAttribute('aria-labelledby',id+'Title');
 d.innerHTML=`<div class="picker-heading"><h1 id="${id}Title">${title}</h1><button type="button" aria-label="Close settings">×</button></div><form>${fields}<div class="settings-actions"><button type="button" class="water-cancel">Cancel</button><button class="apply" type="submit">Apply settings</button></div></form>`;
 document.body.append(d);d.querySelector('.picker-heading button').onclick=d.querySelector('.water-cancel').onclick=()=>d.close();
 d.querySelector('form').onsubmit=e=>{e.preventDefault();if(!e.target.reportValidity())return;const target=editing;change(w=>{const a=find(w,target);if(a)apply(a);});d.close();};return d;
}
let editing=null;
const valveDialog=dialog('waterValve','Water valve settings','<label for="valvePort">Relay port</label><select id="valvePort"><option value="1">Port 1</option><option value="2">Port 2</option></select><p>The valve opens when this relay port is ON and closes when it is OFF. Without a Relay on the stage, the valve stays open.</p>',a=>{a.port=Number($('valvePort').value);});
function configure(a){editing=a.id;$('valvePort').value=a.port;valveDialog.showModal();}

/* Assets */
const names={pipe:'Water pipe and tap',valve:'Water valve',tank:'Water tank'};
const opening=a=>a.on?a.flow:0;
function turnable(tap,get,edit){
 let drag=null;
 const open=v=>edit(a=>{v=Math.round(limit(v,0,MAX)*2)/2;a.on=v>0;if(v>0)a.flow=v;});
 const toggle=()=>edit(a=>{a.on=!a.on;if(a.on&&!a.flow)a.flow=12;});
 const angle=e=>{const r=tap.querySelector('.tap-target').getBoundingClientRect();return Math.atan2(e.clientY-r.top-r.height/2,e.clientX-r.left-r.width/2)*180/Math.PI;};
 tap.addEventListener('pointerdown',e=>{const a=get();if(e.button!==0||drag||!a)return;e.preventDefault();tap.focus({preventScroll:true});tap.setPointerCapture(e.pointerId);drag={id:e.pointerId,flow:a.flow,last:angle(e),turn:opening(a)/MAX*TURN,x:e.clientX,y:e.clientY,moved:false};});
 tap.addEventListener('pointermove',e=>{
  if(drag?.id!==e.pointerId)return;
  if(!drag.moved&&Math.hypot(e.clientX-drag.x,e.clientY-drag.y)<4)return;drag.moved=true;
  const now=angle(e);let step=now-drag.last;step-=360*Math.round(step/360);drag.last=now;drag.turn=limit(drag.turn+step,0,TURN);open(drag.turn/TURN*MAX);
  // Closing by hand remembers the flow from before, so a click can reopen it.
  if(drag.turn===0)edit(v=>{v.flow=drag.flow;});
 });
 tap.addEventListener('pointerup',e=>{if(drag?.id===e.pointerId){const moved=drag.moved;drag=null;if(!moved)toggle();}});
 for(const type of ['pointercancel','lostpointercapture'])tap.addEventListener(type,e=>{if(drag?.id===e.pointerId)drag=null;});
 tap.addEventListener('wheel',e=>{const a=get();if(!a)return;e.preventDefault();e.stopPropagation();open(opening(a)+(e.deltaY<0?1:-1));},{passive:false});
 tap.addEventListener('keydown',e=>{
  const a=get(),step={ArrowUp:.5,ArrowRight:.5,ArrowDown:-.5,ArrowLeft:-.5,PageUp:5,PageDown:-5}[e.key];if(!a)return;
  if(step)open(opening(a)+step);else if(e.key==='Home')open(0);else if(e.key==='End')open(MAX);else if([' ','Enter'].includes(e.key)){if(!e.repeat)toggle();}else return;
  e.preventDefault();e.stopPropagation();
 });
}
function mount(a){
 const id=a.id,kind=a.kind,node=document.createElement('section');node.className='water-asset water-'+kind;node.tabIndex=0;node.setAttribute('role','group');node.setAttribute('aria-label',names[kind]);
 node.innerHTML=art[kind]+caption(names[kind],{pipe:'<label class="water-leak"><input type="checkbox"> Leak</label>',valve:'<button class="water-gear" aria-label="Water valve settings" title="Choose the relay port">⚙</button>',tank:'<button class="water-empty" title="Let the water out of the tank">Empty</button>'}[kind]);
 node.querySelector('.gadget-remove').onclick=()=>change(w=>{w.assets=w.assets.filter(v=>v.id!==id);});
 const edit=f=>change(w=>{const v=find(w,id);if(v)f(v);});
 if(kind==='valve')node.querySelector('.water-gear').onclick=()=>{const v=find(water(),id);if(v)configure(v);};
 if(kind==='tank')node.querySelector('.water-empty').onclick=()=>edit(v=>{v.level=0;});
 if(kind==='pipe'){node.querySelector('.water-leak input').onchange=e=>{const on=e.target.checked;edit(v=>{v.leak=on;});};turnable(node.querySelector('[data-tap]'),()=>find(water(),id),edit);}
 movable(node,'.water-grab,.water-tag',()=>find(water(),id),(x,y)=>change((w,scene)=>{
  const v=find(w,id);if(!v)return;
  if(kind==='valve'){Object.assign(v,fitted(w,{x:limit(x,60,2700),y:limit(y,80,1700)},'valve'));return;}
  const next={x:Math.round(limit(x,0,1400)),y:Math.round(limit(y,70,1500))},dx=next.x-v.x,dy=next.y-v.y;
  if(kind==='pipe'){
   // Keep everything fitted to this pipe together.
   const riders=w.assets.filter(o=>o.kind==='valve'&&M.pipeAt(w,o,'valve')===v),tank=M.tankFor(w,v);if(tank)riders.push(tank);
   if(scene.gadgets.flow&&M.pipeAt(w,w.sensor,'sensor')===v)riders.push(w.sensor);
   for(const r of riders){r.x=limit(r.x+dx,0,2800);r.y=limit(r.y+dy,0,1800);}
  }
  Object.assign(v,next);
 }));
 stage.append(node);nodes.set(id,node);return node;
}

function refresh(){
 const s=S.read(),scene=s.scene,w=scene.water,ids=new Set(w.assets.map(a=>a.id)),meter=scene.gadgets.flow;
 for(const [id,node] of nodes)if(!ids.has(id)){node.remove();nodes.delete(id);}
 const streams=[];
 for(const a of w.assets){
  const node=nodes.get(a.id)||mount(a),note=node.querySelector('.water-note');
  css(node,'left',(a.kind==='valve'?a.x-65:a.x)+'px');css(node,'top',(a.kind==='valve'?a.y-85:a.y)+'px');
  if(a.kind==='pipe'){
   const f=M.flow(scene,a),end=f.closed?f.closed.x-a.x:640,turn=opening(a)/MAX*TURN,tap=node.querySelector('[data-tap]');
   set(node.querySelector('.pipe-water'),'width',Math.max(0,end-40));css(node.querySelector('.pipe-elbow'),'display',f.tap>0?'':'none');
   node.classList.toggle('flowing',f.total>0);css(node,'--flow-time',(f.total>0?Math.round(limit(9/f.total,.35,3)*100)/100:1)+'s');
   css(node.querySelector('.pipe-leak'),'display',a.leak?'':'none');css(node.querySelector('.leak-drops'),'display',f.leak?'':'none');
   set(tap,'aria-valuenow',opening(a));set(tap,'aria-valuetext',a.on?number(a.flow)+' litres per minute':'Closed');set(tap.querySelector('.tap-wheel'),'transform',`rotate(${turn})`);set(tap.querySelector('.tap-arc'),'d',turn>0?arc(turn):'M0 0');
   text(node.querySelector('.tap-text'),a.on?number(a.flow)+' L/min':'Closed');node.querySelector('.water-leak input').checked=a.leak;
   text(note,f.closed?'Valve closed':a.on?'Tap open':'Turn the blue tap');
   if(f.tap>0){const tank=M.tankFor(w,a),x=a.x+M.OUTLET.x,y=a.y+M.OUTLET.y-2,bottom=tank?Math.max(y+4,tank.y+238-tank.level*22):y+150,half=Math.round(limit(4+f.tap*.5,5,13));
    streams.push(`<rect x="${x-half}" y="${y}" width="${half*2}" height="${Math.round(bottom-y)}" fill="#4fb0ea"/><ellipse cx="${x}" cy="${Math.round(bottom)}" rx="${half+14}" ry="6" fill="#d9f0fd"/>`);}
  }else if(a.kind==='valve'){
   const pipe=M.pipeAt(w,a,'valve'),open=M.valveOpen(scene,a);
   set(node.querySelector('.valve-body'),'fill',open?'#2a9d6c':'#c8433a');text(node.querySelector('.valve-text'),open?'OPEN':'CLOSED');
   text(note,!pipe?'Drag onto a pipe':scene.gadgets.relay?'Relay Port '+a.port+(open?' ON':' OFF'):'Add a Relay to control it');
   if(scene.gadgets.relay){const r=$('gadget-relay'),x=scene.gadgets.relay.x+r.offsetWidth/2,y=scene.gadgets.relay.y+r.offsetHeight-4,top=a.y-80;streams.push(`<path d="M${x} ${y}C${x} ${y+110} ${a.x} ${top-120} ${a.x} ${top}" fill="none" stroke="#d88a10" stroke-width="4" stroke-dasharray="9 7"/>`);}
  }else{
   const height=Math.round(a.level*220)/10,full=a.level>=M.CAPACITY;set(node.querySelector('.tank-water'),'y',238-height);set(node.querySelector('.tank-water'),'height',height);
   const filling=w.assets.some(p=>p.kind==='pipe'&&M.tankFor(w,p)===a&&M.flow(scene,p).tap>0);node.classList.toggle('overflowing',full&&filling);
   text(note,full&&filling?'Full · overflowing':number(Math.floor(a.level*100)/100)+' of 10 L');
  }
 }
 const markup=streams.join('');if(front.dataset.markup!==markup){front.dataset.markup=markup;front.innerHTML=markup;}
 sensor.hidden=!meter;css(behind,'display',meter?'':'none');
 if(!meter)return;
 const p=at(s),pipe=M.pipeAt(w,w.sensor,'sensor'),x=meter.x+photo.offsetLeft+photo.offsetWidth*.532,y=meter.y+photo.offsetTop+photo.offsetHeight*.55;
 css(sensor,'left',(p.x-90)+'px');css(sensor,'top',(p.y-75)+'px');
 // A used sensor's cable goes down the left side, clear of the USB plug and the readings.
 const side=meter.x-14,low=y+70,bottom=meter.y+gadget.offsetHeight;
 const path=w.sensor&&p.y>bottom?`M${x} ${y}C${x-4} ${low} ${side} ${low-30} ${side} ${low+40}V${bottom-30}C${side} ${bottom+50} ${p.x} ${Math.max(bottom-20,p.y-150)} ${p.x} ${p.y-56}`:`M${x} ${y}C${x} ${y+80} ${p.x>=x?x+90:x-90} ${y+66} ${(x+p.x)/2} ${y+70}S${p.x} ${p.y-130} ${p.x} ${p.y-56}`;
 set(behind.querySelector('.flow-cable'),'d',path);
 sensor.classList.toggle('turning',w.rate>0);css(sensor,'--flow-time',(w.rate>0?Math.round(limit(12/w.rate,.4,6)*100)/100:1)+'s');
 const value=$('flowValue'),slider=$('flowSlider');value.readOnly=w.enabled;slider.disabled=w.enabled;
 const shown=number(w.enabled?w.rate:w.manual);if(w.enabled||![value,slider].includes(document.activeElement)||document.activeElement===slider&&value.value!==shown){if(value.value!==shown)value.value=shown;}
 if(document.activeElement!==slider&&slider.value!==shown)slider.value=shown;
 text($('flowVolume'),(Math.floor(w.volume*100+1e-6)/100).toFixed(2)+' L');$('flowWorld').checked=w.enabled;$('flowReturn').hidden=!w.sensor;
 text($('flowState'),!w.enabled?(pipe?'Sensor in pipe · turn on World sensing':'Use the slider, or drag the sensor onto a pipe'):!pipe?'Sensor is not in a pipe · no water':w.rate>0?'Sensor in pipe · water flowing':'Sensor in pipe · no water flowing');
}

/* Add asset */
const picker=document.querySelector('.asset-picker'),list=picker.querySelector('.asset-list');
const icons={pipe:'<path d="M2 20h26a8 8 0 0 1 8 8v6h-9v-5H2z" fill="#4fb0ea" stroke="#5b6b74" stroke-width="2"/><path d="M15 20V11M7 9h17" stroke="#1c86d1" stroke-width="5" stroke-linecap="round"/>',valve:'<path d="M3 14l17 11L3 36zM37 14L20 25l17 11z" fill="#2a9d6c" stroke="#263238" stroke-width="2"/><path d="M20 25V9" stroke="#263238" stroke-width="3"/><rect x="11" y="3" width="18" height="9" rx="2" fill="#37474f"/>',tank:'<rect x="6" y="20" width="28" height="15" fill="#4fb0ea"/><path d="M5 5v28q0 3 3 3h24q3 0 3-3V5" fill="none" stroke="#5b6b74" stroke-width="3"/>'};
const about={pipe:'Turn the tap for more or less water · optional leak',valve:'Fits on the pipe · opened by a Relay port',tank:'Place under the pipe end · 10 litres'};
const choices=[];
for(const kind of ['pipe','valve','tank']){
 const b=document.createElement('button');b.className='asset-choice';b.dataset.water=kind;
 b.innerHTML=`<span class="cup-icon water-icon"><svg viewBox="0 0 40 40" aria-hidden="true">${icons[kind]}</svg></span><span><strong>${names[kind]}</strong><small>${about[kind]}</small></span><span class="plus">+</span>`;
 b.onclick=()=>{
  let floor=40;for(const item of document.querySelectorAll('#stage .stage-item:not([hidden])'))floor=Math.max(floor,item.offsetTop+item.offsetHeight);
  change(w=>{
   if(w.assets.length>=20)return;
   const pipe=w.assets.findLast(a=>a.kind==='pipe'),id=crypto.randomUUID();
   if(kind==='pipe')w.assets.push({id,kind,x:40,y:Math.min(1200,floor+10+w.assets.filter(a=>a.kind==='pipe').length*60),on:false,flow:12,leak:false});
   else if(kind==='tank')w.assets.push({id,kind,x:pipe?pipe.x+M.OUTLET.x-118:640,y:pipe?pipe.y+M.OUTLET.y+20:Math.min(1400,floor+60),level:0});
   else w.assets.push({id,kind,x:pipe?pipe.x+440:640,y:pipe?pipe.y+M.CENTRE:Math.min(1600,floor+140),port:1});
  });picker.close();fit();
 };
 list.append(b);choices.push(b);
}
const note=document.createElement('p');note.className='asset-note';note.textContent='For water projects, add a pipe, then drag the Flow Meter’s sensor onto it. Turn the blue tap to change the flow.';picker.append(note);

/* Saving gadget positions must not rewind the water. */
const command=S.simCommand;S.simCommand=c=>command(c.action==='scene'?{...c,scene:{...c.scene,water:S.read().scene.water}}:c);

const active=()=>{const s=S.read().scene;return !!s.gadgets.flow||s.water.assets.length>0;};
function fit(){
 const vp=$('stageViewport');if(vp.clientWidth<=0||vp.clientHeight<=0)return;refresh();
 let left=Infinity,top=Infinity,right=0,bottom=0;
 for(const el of stage.children){if(el.hidden||!el.offsetWidth)continue;left=Math.min(left,el.offsetLeft);top=Math.min(top,el.offsetTop);right=Math.max(right,el.offsetLeft+el.offsetWidth);bottom=Math.max(bottom,el.offsetTop+el.offsetHeight);}
 for(const a of water().assets)if(a.kind==='pipe'){top=Math.min(top,a.y-62);right=Math.max(right,a.x+M.OUTLET.x+60);}
 if(!Number.isFinite(left))return;renderView(V.fit({left,top,right,bottom},vp.clientWidth,vp.clientHeight));viewTouched=false;
}
const previousFit=fitStage;fitStage=()=>active()?fit():previousFit();
window.CodyWaterAssets={refresh,fit,active};
window.addEventListener('codynick-live-change',refresh);
setInterval(refresh,100);
// Keep the clock moving while water runs without a program.
setInterval(()=>{const s=S.read().scene;if(s.water.rate>0||s.water.assets.some(a=>a.kind==='pipe'&&M.flow(s,a).total>0))S.update(()=>{});},1000);
refresh();setTimeout(()=>{if(active())fit();},200);
})();
