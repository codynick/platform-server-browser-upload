'use strict';
(async()=>{
 const $=id=>document.getElementById(id),keys=['cas_label','direct_enabled','cas_enabled','cas_base_url','cas_validate_url','cas_logout_url','cas_id_attribute','cas_name_attribute','cas_email_attribute'];let csrf='',revision=0;
 const say=text=>{$('status').textContent=text;};
 async function api(method='GET',data){const r=await fetch('/api/superadmin/authentication',{method,headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:data?JSON.stringify(data):undefined});const d=await r.json();if(!r.ok)throw Error(d.error||'Superadmin access required');return d.settings;}
 function fill(s){revision=s.revision;for(const key of keys)if(typeof s[key]==='boolean')$(key).checked=s[key];else $(key).value=s[key];}
 try{const me=await(await fetch('/api/me',{cache:'no-store'})).json();if(!me.superadmin)throw Error('Superadmin access required');csrf=me.csrf;fill(await api());document.querySelector('main').hidden=false;say('Ready');}catch(e){say(e.message);}
 $('authentication').onsubmit=async e=>{e.preventDefault();$('save').disabled=true;try{const data={revision};for(const key of keys)data[key]=$(key).type==='checkbox'?$(key).checked:$(key).value.trim();fill(await api('PUT',data));say('Settings saved');}catch(e){say(e.message);}finally{$('save').disabled=false;}};
})();
