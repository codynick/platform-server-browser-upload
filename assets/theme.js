/* Shared, server-controlled appearance. Default leaves existing styles intact. */
'use strict';
(()=>{
 const root=document.documentElement;
 const css=document.createElement('link');css.rel='stylesheet';css.href='/assets/theme.css?v=3.21.1-ai.53';document.head.append(css);

 // Decorative account structure is hidden in Default. Text is assigned safely.
 function decorateAccount(){
  if(root.dataset.theme!=='codynick')return;
  const menu=document.getElementById?.('accountMenu'),trigger=document.getElementById?.('accountButton');
  if(!menu||!trigger)return;
  let heading=menu.querySelector('.cn-account-heading');
  if(!heading){
   heading=document.createElement('div');heading.className='cn-account-heading cn-only';heading.style.display='none';
   const avatar=document.createElement('span');avatar.className='cn-avatar';avatar.setAttribute('aria-hidden','true');
   const identity=document.createElement('div'),name=document.createElement('strong'),role=document.createElement('span');
   name.className='cn-account-name';role.className='cn-account-role';identity.append(name,role);heading.append(avatar,identity);menu.prepend(heading);
  }
  const name=trigger.textContent.trim();
  const initials=name.toLowerCase()==='superadmin'?'SA':name.split(/\s+/).map(word=>Array.from(word)[0]).slice(0,2).join('').toUpperCase();
  heading.querySelector('.cn-avatar').textContent=initials;
  heading.querySelector('.cn-account-name').textContent=name;
  const admin=document.getElementById('adminLink');
  heading.querySelector('.cn-account-role').textContent=admin&&!admin.hidden?'Administrator':'Member';
  trigger.setAttribute('data-initials',initials);
  for(const [selector,icon] of [['#accountSubscription','card'],['#adminLink','admin'],['a[href="/auth/password"]','lock'],['#accountSignOut','exit']]){
   const item=menu.querySelector(selector);if(!item||item.querySelector('.cn-menu-icon'))continue;
   const tile=document.createElement('span');tile.className='cn-menu-icon cn-only';tile.style.display='none';tile.setAttribute('aria-hidden','true');
   const graphic=document.createElementNS('http://www.w3.org/2000/svg','svg');graphic.setAttribute('viewBox','0 0 24 24');graphic.setAttribute('focusable','false');
   const use=document.createElementNS('http://www.w3.org/2000/svg','use');use.setAttribute('href','/assets/menu-icons.svg?v=3.21.1-ai.53#'+icon);graphic.append(use);tile.append(graphic);item.prepend(tile);
  }
 }
 window.addEventListener('codynick-account-ready',decorateAccount);
 let pending=false;
 async function refresh(){
  if(pending)return;pending=true;
  try{const r=await fetch('/api/platform/theme',{credentials:'same-origin',cache:'no-store'});if(!r.ok)return;const d=await r.json();if(['default','codynick'].includes(d.theme)){root.dataset.theme=d.theme;decorateAccount();}}catch(_){}finally{pending=false;}
 }
 window.CodyNickTheme={refresh};
 window.addEventListener('focus',refresh);
 window.addEventListener('storage',e=>{if(e.key==='codynick-theme-refresh')refresh();});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
 setInterval(()=>{if(!document.hidden)refresh();},30000);
 refresh();
})();
