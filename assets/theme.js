/* Shared, server-controlled appearance. Default leaves existing styles intact. */
'use strict';
(()=>{
 const root=document.documentElement;
 const css=document.createElement('link');css.rel='stylesheet';css.href='/assets/theme.css?v=3.21.1-ai.52';document.head.append(css);
 let pending=false;
 async function refresh(){
  if(pending)return;pending=true;
  try{const r=await fetch('/api/platform/theme',{credentials:'same-origin',cache:'no-store'});if(!r.ok)return;const d=await r.json();if(['default','codynick'].includes(d.theme))root.dataset.theme=d.theme;}catch(_){}finally{pending=false;}
 }
 window.CodyNickTheme={refresh};
 window.addEventListener('focus',refresh);
 window.addEventListener('storage',e=>{if(e.key==='codynick-theme-refresh')refresh();});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
 setInterval(()=>{if(!document.hidden)refresh();},30000);
 refresh();
})();
