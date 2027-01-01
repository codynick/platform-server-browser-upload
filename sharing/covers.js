'use strict';
(()=> {
 const width=640,height=360;
 const modes={auto:'Automatic',simulation:'Simulation',dashboard:'Dashboard',sprites:'Sprites',blocks:'Blocks',python:'Python',upload:'Upload image'};
 const files={cjp:'gadget.svg',seven:'seven-segment.svg',temperature:'sensor.png',matrix:'matrix.svg',air:'air-th-probe.png',light:'light-sensor-photo.png',ultrasonic:'ultrasonic.png',soil:'soil.png',trimbar:'trimbar-cutout.png',dfplayer:'dfplayer/player.png',relay:'relay-id81.png',flow:'flow-meter-box.png'};
 const cells={ultraseg:[0,60],motion:[627,60],rfid:[0,445],joystick:[627,445],wifi:[0,835]};
 const cache=new Map();
 function image(src){
  if(!cache.has(src))cache.set(src,new Promise(resolve=>{
   const im=new Image(),timer=setTimeout(()=>resolve(null),4500);
   im.onload=()=>{clearTimeout(timer);resolve(im)};im.onerror=()=>{clearTimeout(timer);resolve(null)};im.src=src;
  }));
  return cache.get(src);
 }
 const clamp=(x,a,b)=>Math.max(a,Math.min(b,Number(x)||0));
 function model(p){
  const live=p.state.live,scene=live.scene,blocks=[];
  function visit(b,depth=0){
   while(b&&blocks.length<2000&&depth<150){
    blocks.push({b,depth});
    for(const input of Object.values(b.inputs||{}))visit(input?.block,depth+1);
    b=b.next?.block;
   }
  }
  for(const b of p.workspace.blocks.blocks)visit(b);
  const types=blocks.map(({b})=>b.type).join(' '),py=String(p.python||'').trim();
  const sprite={...p.state.sprite.settings,...p.state.sprite.state};
  const widgets=Object.entries(live.widgets).sort(([a],[b])=>(p.state.layout[a]?.y||0)-(p.state.layout[b]?.y||0)||(p.state.layout[a]?.x||0)-(p.state.layout[b]?.x||0));
  const gadgets=Object.keys(scene.gadgets).filter(k=>Object.hasOwn(files,k)||Object.hasOwn(cells,k));
  const useSprites=/sprite_|stage_|\.sprite\b/.test(types+' '+py)||sprite.backdrop&&sprite.backdrop!=='white'||sprite.appearance&&sprite.appearance!=='rocket'||sprite.x||sprite.y||sprite.speech;
  const active=gadgets.length>1||live.leds?.some(c=>c!=='#000000')||/cn_(rgb|joystick|sound|relay|flow|trim|ultrasonic|temperature|motion|rfid|air|soil|light|seven|led|df)_|\bsimulation\./.test(types+' '+py);
  const scores={simulation:active?4+Math.min(5,gadgets.length-1)+Number(!!scene.world?.assets?.length):0,
   dashboard:widgets.length?4+Math.min(5,widgets.length):0,
   sprites:useSprites&&sprite.visible!==false?5+Number(sprite.backdrop!=='white')+Math.min(3,(types.match(/sprite_/g)||[]).length):0};
  const views=Object.keys(scores).filter(k=>scores[k]).sort((a,b)=>scores[b]-scores[a]);
  if(!views.length)views.push(py&&(p.editor.language==='python'||!blocks.length)?'python':blocks.length?'blocks':py?'python':'simulation');
  return {live,scene,blocks,sprite,widgets,gadgets,views,py};
 }
 function box(c,x,y,w,h,color,r=9){c.fillStyle=color;c.beginPath();c.roundRect(x,y,w,h,r);c.fill()}
 function label(c,text,x,y,size,color,max,font='system-ui'){
  c.fillStyle=color;c.font='650 '+size+'px '+font;c.fillText(String(text).slice(0,85),x,y,max);
 }
 function fit(c,im,x,y,w,h,src){
  if(!im)return;
  const [a,b,sw,sh]=src||[0,0,im.naturalWidth,im.naturalHeight],s=Math.min(w/sw,h/sh);
  if(!src)return c.drawImage(im,x+(w-sw*s)/2,y+(h-sh*s)/2,sw*s,sh*s);
  c.drawImage(im,a,b,sw,sh,x+(w-sw*s)/2,y+(h-sh*s)/2,sw*s,sh*s);
 }
 async function panel(c,m,view,x,y,w,h){
  c.save();c.translate(x,y);c.beginPath();c.rect(0,0,w,h);c.clip();
  const colors={simulation:['#f3fcfa','#bce5dd'],sprites:['#e4f2ff','#a9cff5'],dashboard:['#24234f','#44378a'],python:['#172542','#27204d'],blocks:['#f6f2ff','#ddd2ff']};
  const g=c.createLinearGradient(0,0,w,h);colors[view].forEach((v,i)=>g.addColorStop(i,v));box(c,0,0,w,h,g,0);
  const small=w<300,pad=small?10:20;
  if(view==='simulation'){
   const list=m.gadgets.slice(0,small?4:9);
   const imgs=await Promise.all(list.map(k=>image('/simulator/'+(cells[k]?'gadgets84.png':files[k]))));
   const positions=list.map(k=>m.scene.gadgets[k]||{}),xs=positions.map(p=>clamp(p.x,0,1500)),ys=positions.map(p=>clamp(p.y,0,1500));
   const left=Math.min(...xs),top=Math.min(...ys),dx=Math.max(...xs)-left+280,dy=Math.max(...ys)-top+300;
   const factor=Math.min((w-pad)/dx,(h-pad)/dy);
   for(let i=0;i<list.length;i++){
    const k=list[i],a=(w-dx*factor)/2+(xs[i]-left)*factor,b=(h-dy*factor)/2+(ys[i]-top)*factor;
    const cell=cells[k];fit(c,imgs[i],a,b,280*factor,300*factor,cell?[...cell,627,360]:null);
    if(k==='cjp'&&imgs[i]){
     const sw=imgs[i].naturalWidth,sh=imgs[i].naturalHeight,sc=Math.min(280/sw,300/sh)*factor;
     const l=a+(280*factor-sw*sc)/2,t=b+(300*factor-sh*sc)/2;
     for(let j=0;j<16;j++){
      const row=3-Math.floor(j/4),col=row%2?j%4:3-j%4;
      box(c,l+sw*sc*(.175+col*.17),t+sh*sc*(.091+row*.106),sw*sc*.14,sh*sc*.088,/^#[a-f0-9]{6}$/i.test(m.live.leds?.[j])?m.live.leds[j]:'#172326',3);
     }
    }
   }
  }else if(view==='sprites'){
   const s=m.sprite,look=window.CodySpriteLooks?.find(v=>v.id===s.appearance)||window.CodySpriteLooks?.[0];
   if(s.backdrop==='field'){box(c,0,0,w,h,'#d9f3cf',0);box(c,0,h*.76,w,h*.24,'#97ca77',0)}
   if(s.backdrop==='sky'){for(const [u,v] of [[.22,.18],[.73,.28]])box(c,u*w-40,v*h,80,16,'#ffffffc9',9)}
   if(look&&s.visible!==false){
    const im=await image('/blocks/'+look.file),size=Math.min(w,h)*clamp((s.size||100)/220,.16,.74);
    c.save();c.translate(clamp(w*(.5+(+s.x||0)/480),size/2,w-size/2),clamp(h*(.5-(+s.y||0)/360),size/2,h-size/2));c.rotate(((s.direction??90)-look.heading)*Math.PI/180);fit(c,im,-size/2,-size/2,size,size);c.restore();
    if(s.speech){box(c,12,12,w-24,35,'white');label(c,s.speech,22,36,17,'#263356',w-44)}
   }else label(c,'Sprites',pad,h/2,22,'#23315b',w-2*pad);
  }else if(view==='dashboard'){
   const items=m.widgets.slice(0,small?2:4),cols=items.length>1&&w>310?2:1,rows=Math.ceil(items.length/cols)||1;
   const gap=small?7:14,W=(w-gap*(cols+1))/cols,H=(h-gap*(rows+1))/rows;
   if(!items.length)label(c,'Dashboard',pad,h/2,22,'white',w-2*pad);
   items.forEach(([name,v],i)=>{
    const l=gap+i%cols*(W+gap),t=gap+Math.floor(i/cols)*(H+gap);
    box(c,l,t,W,H,'#ffffff');label(c,v.title||name,l+10,t+Math.min(27,H*.31),small?13:19,'#24274a',W-20);
    const n=clamp((v.value-(v.min_value||0))/((v.max_value??100)-(v.min_value||0)||1),0,1);
    if(v.type==='graph'){
     const series=(Array.isArray(v.history)?v.history:[]).slice(-64).map(q=>Number(q?.y??q?.value??q)).filter(Number.isFinite);
     const lo=Math.min(...series),range=Math.max(...series)-lo||1;
     for(let j=1;j<=4;j++)box(c,l+10,t+H*(.32+j*.135),W-20,1,'#dbe2f5',0);
     c.beginPath();series.forEach((a,j)=>c.lineTo(l+10+j*(W-20)/Math.max(1,series.length-1),t+H*(.86-.47*(a-lo)/range)));c.strokeStyle='#6740cb';c.lineWidth=3;c.stroke();
     if(series.length<2)label(c,'Graph',l+12,t+H*.72,small?13:19,'#6973a0',W-24);
    }else{
     if(v.type==='gauge'&&H>100){
      const r=Math.min(W*.38,H*.31),cx=l+W/2,cy=t+H*.67;
      c.save();c.lineWidth=r*.20;c.lineCap='round';
      for(const [f,color] of [[1,'#dce5f6'],[n,'#05867d']]){
       c.beginPath();c.arc(cx,cy,r,Math.PI,Math.PI*(1+f));c.strokeStyle=color;c.stroke();
      }
      c.beginPath();c.moveTo(cx,cy);c.lineTo(cx-r*.8*Math.cos(Math.PI*n),cy-r*.8*Math.sin(Math.PI*n));c.strokeStyle='#44378a';c.lineWidth=4;c.stroke();
      c.textAlign='center';label(c,v.value??0,cx,cy+H*.17,H*.125,'#453588',W-22);c.restore();return;
     }
     if(v.type==='gauge'){box(c,l+10,t+H*.81,W-20,7,'#dae4f6');box(c,l+10,t+H*.81,Math.max(3,(W-20)*n),7,'#008875')}
     label(c,v.value??v.type,l+10,t+H*.69,Math.min(44,H*.32),'#5234ac',W-20);
    }
   });
  }else if(view==='blocks'){
   m.blocks.slice(0,8).forEach(({b,depth},i)=>{
    const text=b.type.replace(/^cn_/,'').replaceAll('_',' ')+'  '+Object.values(b.fields||{}).filter(v=>['number','string'].includes(typeof v)).join(' ');
    const l=24+Math.min(depth,6)*21,t=19+i*40,W=Math.min(w-l-25,Math.max(195,text.length*11+35));
    const color=/event|control/.test(b.type)?'#b85d00':/dash|sprite/.test(b.type)?'#7244bb':/variable/.test(b.type)?'#a33f75':'#146f70';
    box(c,l,t,W,38,color,6);box(c,l+18,t+33,28,11,color,4);label(c,text,l+14,t+26,18,'white',W-26);
   });
   if(!m.blocks.length)label(c,'Blocks',28,180,30,'#482779',500);
  }else{
   (m.py||'# Python').split('\n').slice(0,11).forEach((line,i)=>{
    label(c,i+1,18,35+i*30,15,'#889ac2',28);let left=56;
    for(const word of line.slice(0,70).split(/(\b(?:from|import|as|async|await|def|if|else|while|for|in|return|True|False)\b|#.*$|\b\d+\b)/g)){
     label(c,word,left,35+i*30,19,word.startsWith('#')?'#94e4bf':/^\d+$/.test(word)?'#ffd585':/^[a-zA-Z]+$/.test(word)?'#d4a3ff':'#e4efff',1000,'monospace');left+=c.measureText(word).width;
    }
   });
  }
  c.restore();
 }
 async function paint(canvas,p,mode){
  canvas.width=width;canvas.height=height;
  const c=canvas.getContext('2d'),m=model(p),views=mode==='auto'?m.views:[mode];
  c.fillStyle='white';c.fillRect(0,0,width,height);
  const main=views.length===1?640:414;
  await panel(c,m,views[0],0,0,main,360);
  if(views[1])await panel(c,m,views[1],418,0,222,views[2]?178:360);
  if(views[2])await panel(c,m,views[2],418,182,222,178);
  return views.map(k=>modes[k]).join(' + ');
 }
 function encode(canvas){
  for(const q of [.87,.74,.57,.4]){
   const uri=canvas.toDataURL('image/webp',q);
   if(uri.startsWith('data:image/webp;base64,')&&uri.length<150000)return uri.split(',')[1];
  }
  throw Error('Could not compress this cover. Try another image in Chrome.');
 }
 async function upload(canvas,file){
  if(!file||!['image/png','image/jpeg','image/webp'].includes(file.type)||file.size>5*1024*1024)throw Error('Choose a PNG, JPEG or WebP up to 5 MB.');
  const bitmap=await createImageBitmap(file).catch(()=>null);
  if(!bitmap)throw Error('That image could not be opened.');
  try{
   const c=canvas.getContext('2d'),scale=Math.max(width/bitmap.width,height/bitmap.height);
   canvas.width=width;canvas.height=height;c.fillStyle='#f2f4fc';c.fillRect(0,0,width,height);
   c.drawImage(bitmap,(width-bitmap.width*scale)/2,(height-bitmap.height*scale)/2,bitmap.width*scale,bitmap.height*scale);
  }finally{bitmap.close()}
 }
 window.CodyCovers={modes,paint,encode,upload};
})();
