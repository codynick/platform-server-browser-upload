/* Presentation settings only: AI runtime and direct links remain available. */
'use strict';
(()=>{
 const root=document.documentElement;
 const style=document.createElement('style');
 style.textContent='html[data-ai-visible="false"] #aiToolboxTab,html[data-ai-visible="false"] #show-ai,html[data-ai-visible="false"] #aiPanel,html[data-ai-visible="false"] #example option[value^="ai-"]{display:none!important}';
 document.head.append(style);
 root.dataset.aiVisible='false';
 const api={values:{ai_visible:true},visibleExample:entry=>api.values.ai_visible||!(entry.ai||entry.category==='AI'),filterExamples:catalog=>Object.fromEntries(Object.entries(catalog).filter(([,entry])=>api.visibleExample(entry)))};
 window.CodyFeatures=api;
 api.ready=fetch('/api/features',{cache:'no-store',credentials:'same-origin'})
  .then(r=>{if(!r.ok)throw Error('Features unavailable');return r.json();})
  .then(d=>{api.values.ai_visible=d.features?.ai_visible!==false;})
  .catch(()=>{/* Keep existing behavior if the settings service is unavailable. */})
   .then(()=>{
   if(!api.values.ai_visible){
    const select=document.getElementById('example');
    if(select){
     const trim=()=>{for(const option of [...select.options])if(option.value.startsWith('ai-'))option.remove();};
     trim();new MutationObserver(trim).observe(select,{childList:true,subtree:true});
    }
   }
   root.dataset.aiVisible=String(api.values.ai_visible);window.dispatchEvent(new Event('cody-features-ready'));return api.values;});
})();
