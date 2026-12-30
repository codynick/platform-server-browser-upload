/* Shared, server-controlled appearance. Default leaves existing styles intact. */
'use strict';
(()=>{
 const root=document.documentElement;
 const css=document.createElement('link');css.rel='stylesheet';css.href='/assets/theme.css?v=3.21.1-ai.94';
 function resizeWorkspace(){window.dispatchEvent(new Event('resize'));}
 css.onload=()=>{if(root.dataset.theme==='tabler')resizeWorkspace();};
 document.head.append(css);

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
 // Adapted from tabler-dev.zip, core/js/src/sidebar.ts. See tabler-LICENSE.txt.
 // Keep the original editor controls mounted, including their event listeners.
 function mountSidebar(){
  const mobile=window.matchMedia('(max-width: 991px)');
  const sidebar=document.createElement('nav');
  sidebar.id='platformSidebar';
  sidebar.className='navbar-vertical';
  sidebar.setAttribute('aria-label','Platform');
  const drawer=document.createElement('dialog');
  drawer.id='platformDrawer';
  drawer.setAttribute('aria-label','Platform navigation');
  const launch=document.createElement('button');
  const toggle=document.createElement('button');
  launch.id='platformMenu';
  launch.setAttribute('aria-controls',drawer.id);
  launch.setAttribute('aria-haspopup','dialog');
  toggle.setAttribute('aria-controls',sidebar.id);
  const links=document.createElement('div');
  links.className='navbar-nav';
  sidebar.append(toggle,links);
  const paths={
   menu:'M3 6h18M3 12h18M3 18h18', close:'M6 6l12 12M18 6L6 18',
   home:'M3 10l9-7 9 7v11h-7v-7h-4v7H3z',
   editor:'M8 6l-6 6 6 6m8-12 6 6-6 6M14 4l-4 16',
   community:'M3 3h7v7H3zM14 3h7v7h-7zM3 14h7v7H3zM14 14h7v7h-7z',
   projects:'M3 5h7l2 3h9v12H3zM3 11h18',
   accounts:'M5 20v-2a7 5 0 0 1 14 0v2M16 7a4 4 0 1 1-8 0 4 4 0 1 1 8 0'
  };
  function label(control,title,icon){
   control.title=title;
   control.setAttribute('aria-label',title);
   control.innerHTML='<svg aria-hidden="true" viewBox="0 0 24 24"><path d="'+paths[icon]+'"/></svg><span class="nav-link-title"></span>';
   control.lastChild.textContent=title;
  }
  launch.type=toggle.type='button';
  label(launch,'Open navigation','menu');
  function link(url,title,icon){
   const item=document.createElement('a');
   item.href=url;
   item.className='nav-link';
   label(item,title,icon);
   if(location.pathname.replace(/index\.html$/,'')===url)item.setAttribute('aria-current','page');
   if(document.querySelector('.app')){item.target='_blank';item.rel='noopener';}
   if(item.hasAttribute('aria-current') && document.querySelector('.app'))item.onclick=e=>e.preventDefault();
   links.append(item);
   return item;
  }
  link('/','Home','home');
  link('/blocks/','Editor','editor');
  link('/sharing/gallery.html','Community','community');
  link('/sharing/manage.html','My published projects','projects');
  const admin=link('/admin/','Accounts','accounts');
  function permissions(){
   admin.hidden=!location.pathname.startsWith('/admin/') && document.getElementById('adminLink')?.hidden!==false;
  }
  permissions();
  window.addEventListener('codynick-account-ready',permissions);
  let folded=false;
  try{folded=localStorage.getItem('tabler-folded')==='1';}catch(_){}
  function layout(){
   drawer.close();
   const rail=!mobile.matches && folded;
   root.classList.toggle('navbar-folded',rail);
   const action=mobile.matches?'Close navigation':rail?'Expand sidebar':'Collapse sidebar';
   label(toggle,action,mobile.matches?'close':'menu');
   toggle.lastChild.textContent='CodyNick';
   toggle.setAttribute('aria-expanded',String(!rail));
   if(mobile.matches){
    drawer.append(sidebar);
    document.body.append(drawer);
    document.querySelector('.app .design-bar, body > header')?.prepend(launch);
   }else{
    launch.remove();
    drawer.remove();
    document.body.prepend(sidebar);
   }
   resizeWorkspace();
  }
  toggle.onclick=()=>{
   if(mobile.matches)return drawer.close();
   folded=!folded;
   try{localStorage.setItem('tabler-folded',folded?'1':'0');}catch(_){}
   layout();
   toggle.focus();
  };
  launch.onclick=()=>drawer.showModal();
  drawer.onclick=e=>{if(e.target===drawer || e.target.closest('a'))drawer.close();};
  mobile.addEventListener('change',layout);
  layout();
  return ()=>{
   mobile.removeEventListener('change',layout);
   window.removeEventListener('codynick-account-ready',permissions);
   drawer.close();
   drawer.remove();
   sidebar.remove();
   launch.remove();
   root.classList.remove('navbar-folded');
   resizeWorkspace();
  };
 }
 let unmount;
 function apply(theme){
  if(root.dataset.theme===theme)return;
  root.dataset.theme=theme;
  if(theme==='tabler' && window.top===window.self)unmount=mountSidebar();
  else if(unmount){unmount();unmount=null;}
  decorateAccount();
 }
 let pending=false;
 async function refresh(){
  if(pending)return;pending=true;
  try{
   const r=await fetch('/api/platform/theme',{credentials:'same-origin',cache:'no-store'});
   if(!r.ok)return;
   const d=await r.json();
   if(['default','codynick','tabler'].includes(d.theme))apply(d.theme);
  }catch(_){}finally{pending=false;}
 }
 window.CodyNickTheme={refresh};
 window.addEventListener('focus',refresh);
 window.addEventListener('storage',e=>{if(e.key==='codynick-theme-refresh')refresh();});
 document.addEventListener('visibilitychange',()=>{if(!document.hidden)refresh();});
 setInterval(()=>{if(!document.hidden)refresh();},30000);
 refresh();
})();
