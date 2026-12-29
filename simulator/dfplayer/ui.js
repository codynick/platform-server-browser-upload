(() => {
 'use strict';
 const S=window.CodyLiveStore,$=id=>document.getElementById(id);
 const style=document.createElement('style');style.textContent=`
 #gadget-dfplayer,#gadget-dfplayer .gadget-header,#gadget-dfplayer .df-device{
   background:transparent;border:0;box-shadow:none;outline:none}
 #gadget-dfplayer .df-device{display:grid;grid-template-columns:minmax(0,1fr);gap:6px;
   width:300px;box-sizing:border-box;padding:4px 10px 8px;color:#262044;font-size:13px}
 .df-device>img{width:100%;height:auto;object-fit:contain;pointer-events:none}
 .df-device #dfTitle,.df-device p{margin:0;white-space:normal;overflow-wrap:anywhere}
 .df-device p{font-size:12px;color:#544e69}
 .df-device #dfError{color:#a31f31}
 .df-device #dfError:empty{display:none}
 .df-device progress{display:block;width:100%;min-width:0;height:7px;border:0;border-radius:8px;overflow:hidden;background:#ddd8ed;accent-color:#5522a6}
 .df-device progress::-webkit-progress-bar{background:#ddd8ed}
 .df-device progress::-webkit-progress-value{background:#5522a6;border-radius:8px}
 .df-device .df-controls,.df-device label{display:flex;align-items:center;gap:7px}
 .df-device .df-controls{justify-content:space-between;flex-wrap:wrap;margin-top:4px}
 .df-device #dfVolume{width:65px;padding:5px 6px;border:0;border-radius:7px;background:#ebe6fa;color:#36146e;font:inherit;text-align:center}
 .df-device #dfMuted{margin:0;width:16px;height:16px;appearance:none;border:0;background:#e4daf9;border-radius:5px;cursor:pointer;box-shadow:inset 0 0 0 1px #ac96d2}
 .df-device #dfMuted:checked{background:#5522a6;box-shadow:none}
 .df-device #dfMuted:checked::after{content:"";display:block;width:4px;height:8px;border:solid white;border-width:0 2px 2px 0;transform:translate(5px,2px) rotate(45deg)}
 @media(forced-colors:active){.df-device #dfMuted{appearance:auto}}
 .df-device input:focus-visible{outline:2px solid #6732bd;outline-offset:2px}
 `;document.head.append(style);
 function install(){
  if(!$('dfVolume')){setTimeout(install,50);return;}
  $('dfVolume').oninput=()=>{const input=$('dfVolume'),value=Number(input.value);if(input.value===''||!Number.isFinite(value)||value<0||value>100)return;S.update(s=>{s.scene.dfplayer={...(s.scene.dfplayer||{muted:false}),volume:value};});};
  $('dfMuted').onchange=()=>S.update(s=>{s.scene.dfplayer={...(s.scene.dfplayer||{volume:50}),muted:$('dfMuted').checked};});
  const previous=S.simCommand;S.simCommand=function(c){if(c.action==='scene'){c={...c,scene:{...c.scene,dfplayer:S.read().scene.dfplayer||{volume:50,muted:false}}};}return previous(c);};
  const refresh=()=>{const state=S.read(),c=state.scene.dfplayer||{volume:50,muted:false},raw=state.dfplayer||{status:'stopped',progress:0},p=['playing','paused'].includes(raw.status)&&raw.at&&Date.now()-raw.at>2000?{...raw,status:'stopped',busy:false,progress:0}:raw;if(document.activeElement!==$('dfVolume'))$('dfVolume').value=c.volume;$('dfMuted').checked=c.muted;$('dfTitle').textContent=p.title||'No recording selected';$('dfStatus').textContent=(p.status||'stopped').replace(/^./,s=>s.toUpperCase())+(p.busy?' · Busy':'');$('dfProgress').value=p.progress||0;$('dfError').textContent=p.error||'';};
  window.addEventListener('codynick-live-change',refresh);setInterval(refresh,100);refresh();
 }
 install();
})();
