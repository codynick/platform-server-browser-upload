'use strict';
(()=>{
 if(window.parent===window)return;
 let editor;
 try{editor=window.parent.document;if(editor.getElementById('simulatorFrame')?.contentWindow!==window)return;}catch{return;}
 const viewport=document.getElementById('stageViewport'),gadget=document.getElementById('addGadgets'),asset=document.getElementById('addAssets');
 if(!viewport||!gadget||!asset)return;
 const tools=document.createElement('div');tools.className='split-simulator-tools';tools.setAttribute('role','group');tools.setAttribute('aria-label','Simulation tools');tools.append(gadget,asset);
 const expand=document.createElement('button');expand.type='button';expand.className='split-simulator-expand';expand.title='Open simulator in new tab';expand.setAttribute('aria-label','Open simulator in new tab');
 expand.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><path d="M14 4h6v6M20 4l-9 9M10 4H5a1 1 0 0 0-1 1v14a1 1 0 0 0 1 1h14a1 1 0 0 0 1-1v-5"/></svg>';
 expand.onclick=()=>{
  // Use the editor link so the new tab has the editor as its opener and keeps
  // the current session token needed by standalone Run/Connect controls.
  const link=[...editor.querySelectorAll('a[data-full-page-view]')].find(a=>new URL(a.href,editor.baseURI).pathname==='/simulator/');
  if(link)link.click();
 };
 for(const el of [tools,expand])for(const event of ['pointerdown','dblclick','wheel'])el.addEventListener(event,e=>e.stopPropagation());
 viewport.append(tools,expand);document.documentElement.classList.add('cody-split-simulator');
})();
