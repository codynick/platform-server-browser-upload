 'use strict';
(()=>{
 const defaults={command_ms:5,read_ms:5};let values={...defaults};
 window.CodyHardwareTiming={get:key=>values[key]};
 async function refresh(){try{const r=await fetch('/api/platform/hardware-timing',{cache:'no-store',credentials:'same-origin'});if(!r.ok)return;const d=await r.json();if(['command_ms','read_ms'].every(k=>Number.isInteger(d[k])&&d[k]>=0&&d[k]<=200))values=d;}catch{}}
 void refresh();setInterval(refresh,5000);window.addEventListener('focus',refresh);
 async function panel(){const container=document.getElementById('hardwareTimingPanel');if(!container)return;
  try{const me=await(await fetch('/api/me',{cache:'no-store'})).json();if(!me.superadmin)return;
   const r=await fetch('/api/platform/hardware-timing',{cache:'no-store'});if(!r.ok)throw Error('Timing settings unavailable');let data=await r.json();
   container.innerHTML='<form class="defaults-card"><h2>Hardware timing</h2><p>Platform-wide settings for Blocks and Python. Open editors refresh within 5 seconds. Initial values are 5 ms each.</p><label>Command delay (ms)<input name="command_ms" type="number" min="0" max="200" step="1" required></label><label>Read delay (ms)<input name="read_ms" type="number" min="0" max="200" step="1" required></label><button type="submit">Save timing</button> <button type="button">Reset to 5 ms</button><p role="status"></p><small>Lower delays need physical CJP testing. These settings do not remove separate joystick reads or the Blocks loop pause.</small></form>';
   const form=container.querySelector('form'),status=form.querySelector('[role=status]');const fill=()=>{for(const k of Object.keys(defaults))form.elements[k].value=data[k];};fill();
   async function save(reset){if(!reset&&!form.reportValidity())return;for(const b of form.querySelectorAll('button'))b.disabled=true;
    try{const body={revision:data.revision};for(const k of Object.keys(defaults))body[k]=reset?defaults[k]:Number(form.elements[k].value);
     const response=await fetch('/api/superadmin/hardware-timing',{method:'PUT',credentials:'same-origin',headers:{'Content-Type':'application/json','X-CSRF-Token':me.csrf},body:JSON.stringify(body)});const result=await response.json();if(!response.ok)throw Error(result.error||'Save failed');data=result;values=result;fill();status.textContent='Saved. Open editors apply values within 5 seconds.';
    }catch(e){status.textContent=e.message;}finally{for(const b of form.querySelectorAll('button'))b.disabled=false;}}
   form.onsubmit=e=>{e.preventDefault();void save(false);};form.querySelector('[type=button]').onclick=()=>save(true);container.hidden=false;
  }catch(e){container.textContent=e.message;container.hidden=false;}
 }
 void panel();
})();
