'use strict';
(()=>{
 const svg='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M14 4h6v6M20 4l-9 9M10 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-5"/></svg>';
 function button(label,findLink){
  const el=document.createElement('button');el.type='button';el.className='cody-panel-open';el.title=label;el.setAttribute('aria-label',label);el.innerHTML=svg;
  el.onclick=()=>{const link=findLink();if(link)link.click();};
  for(const event of ['pointerdown','dblclick','wheel'])el.addEventListener(event,e=>e.stopPropagation());
  return el;
 }
 const find=(doc,path)=>[...doc.querySelectorAll('a[data-full-page-view]')].find(a=>new URL(a.href,doc.baseURI).pathname===path);
 if(window.parent===window){
  // Keep the original links in the DOM for session rotation and opener handling.
  const sprite=document.getElementById('spriteStagePanel');
  if(!document.getElementById('liveSpaces')||!document.getElementById('simulatorFrame')||!sprite)return;
  sprite.append(button('Open sprite stage in new tab',()=>document.getElementById('openStage')));
  document.documentElement.classList.add('cody-split-panels');
  return;
 }
 let editor;
 try{editor=window.parent.document;if(editor.getElementById('dashboardFrame')?.contentWindow!==window)return;}catch{return;}
 document.body.append(button('Open dashboard in new tab',()=>find(editor,'/dashboard/')));
 document.documentElement.classList.add('cody-split-dashboard');
})();
