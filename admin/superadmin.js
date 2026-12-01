'use strict';
(async()=>{
 const $=id=>document.getElementById(id),keys=['ldap_auth_mode','ldap_match_by','ldap_user_dn','ldap_enabled','ldap_label','ldap_url','ldap_base','ldap_bind_dn','ldap_username_attribute','ldap_email_attribute','ldap_name_attribute','ldap_identity_attribute','cas_label','direct_enabled','cas_enabled','cas_base_url','cas_validate_url','cas_logout_url','cas_id_attribute','cas_name_attribute','cas_email_attribute'];let csrf='',revision=0;
 const say=text=>{$('status').textContent=text;};
 async function api(method='GET',data,path='/api/superadmin/authentication'){const r=await fetch(path,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':csrf},body:data?JSON.stringify(data):undefined});const d=await r.json();if(!r.ok)throw Error(d.error||'Superadmin access required');return path.endsWith('/test')?d:d.settings;}
 function fill(s){revision=s.revision;for(const key of keys)if(typeof s[key]==='boolean')$(key).checked=s[key];else $(key).value=s[key];$('ldap_bind_password').value='';$('ldapPasswordStatus').textContent=s.ldap_password_configured?'A lookup password is saved. Leave blank to keep it.':'Enter the lookup-account password before enabling LDAP.';}
 function mode(){const direct=$('ldap_auth_mode').value==='direct';$('ldap_bind_dn').required=!direct;$('ldap_bind_dn').disabled=direct;$('ldap_bind_password').disabled=direct;if(direct)$('ldap_match_by').value='username';$('ldap_match_by').disabled=direct;}
 $('ldap_auth_mode').onchange=mode;
 function collect(){const data={revision};for(const key of keys)data[key]=$(key).type==='checkbox'?$(key).checked:$(key).value.trim();data.ldap_bind_password=$('ldap_bind_password').value;return data;}
 $('testLdap').onclick=async()=>{if(!$('authentication').reportValidity())return;$('testLdap').disabled=true;try{const d=await api('POST',collect(),'/api/superadmin/ldap/test');$('ldapTestStatus').textContent=d.message;}catch(e){$('ldapTestStatus').textContent=e.message;}finally{$('testLdap').disabled=false;}};
 try{const me=await(await fetch('/api/me',{cache:'no-store'})).json();if(!me.superadmin)throw Error('Superadmin access required');csrf=me.csrf;fill(await api());mode();document.querySelector('main').hidden=false;say('Ready');}catch(e){say(e.message);}
 $('authentication').onsubmit=async e=>{e.preventDefault();$('save').disabled=true;try{fill(await api('PUT',collect()));mode();say('Settings saved');}catch(e){say(e.message);}finally{$('save').disabled=false;}};
})();
