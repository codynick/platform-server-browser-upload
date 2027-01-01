'use strict';
(() => {
  const app = document.querySelector('.app');
  const header = app.querySelector('.topbar');
  const design = app.querySelector('.design-bar');
  const key = 'codynick-compact-toolbar';
  let compact = false;
  let hideTimer;
  const group = document.createElement('div');
  group.id = 'compactTools';
  design.append(group);
  header.id = 'editorToolbar';

  function button(id, path) {
    const el = document.createElement('button');
    el.type = 'button';
    el.id = id;
    el.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+path+'"/></svg>';
    group.append(el);
    return el;
  }

  const usb = button('compactUsb','M12 21V3m-3 3 3-3 3 3M12 17l-6-5V9m6 5 6-5V7M5 9h2M17 7h2v2h-2zM11 20h2');
  const play = 'M7 4v16l13-8z';
  const run = button('compactRun',play);
  const toggle = button('toolbarToggle','M5 15l7-7 7 7');
  toggle.setAttribute('aria-controls',header.id);
  toggle.setAttribute('aria-keyshortcuts','Control+Shift+H');

  // Keep USB permission prompts, execution limits and Python routing on the original controls.
  function mirror(el, source, update) {
    const sync = () => {
      el.disabled = source.disabled;
      el.title = source.title || source.textContent;
      el.setAttribute('aria-label',source.getAttribute('aria-label') || source.textContent);
      update(source);
    };
    el.onclick = () => source.click();
    new MutationObserver(sync).observe(source,{attributes:true,childList:true,subtree:true,characterData:true});
    sync();
  }
  mirror(usb,document.getElementById('connect'),source => {
    usb.classList.toggle('connected',source.classList.contains('connected'));
  });
  mirror(run,document.getElementById('blockRunBtn'),source => {
    const stop = source.classList.contains('stop-btn');
    run.classList.toggle('stopping',stop);
    run.querySelector('path').setAttribute('d',stop ? 'M5 5h14v14H5z' : play);
  });

  function reveal(on) {
    clearTimeout(hideTimer);
    hideTimer = null;
    app.classList.toggle('toolbar-peek',compact && on);
    header.inert = compact && !on;
    toggle.setAttribute('aria-expanded',String(!header.inert));
  }
  function apply(value) {
    compact = value;
    if (compact && header.contains(document.activeElement)) toggle.focus();
    app.classList.toggle('toolbar-compact',compact);
    toggle.title = (compact ? 'Show' : 'Hide')+' top toolbar (Ctrl+Shift+H)';
    toggle.setAttribute('aria-label',toggle.title);
    reveal(false);
    requestAnimationFrame(() => window.dispatchEvent(new Event('resize')));
  }
  toggle.onclick = () => {
    apply(!compact);
    try { localStorage.setItem(key,String(compact)); } catch {}
  };
  document.addEventListener('keydown',event => {
    if (event.ctrlKey && event.shiftKey && !event.altKey && !event.metaKey && event.code==='KeyH') {
      event.preventDefault();
      if (!event.repeat) toggle.click();
    }
  });
  document.addEventListener('pointermove',event => {
    if (!compact || event.pointerType!=='mouse' || event.buttons) return;
    if (event.clientY<=4) reveal(true);
    else if (app.classList.contains('toolbar-peek') && !header.contains(event.target)) scheduleHide();
  });
  function scheduleHide() {
    if (!compact || hideTimer) return;
    hideTimer = setTimeout(() => {
      hideTimer = null;
      if (header.matches(':hover') || header.querySelector(':focus-visible')) return;
      for (const menu of header.querySelectorAll('details[open]')) menu.open = false;
      const account = header.querySelector('#accountMenu:not([hidden])');
      if (account) header.querySelector('#accountButton')?.click();
      reveal(false);
    },180);
  }
  header.addEventListener('pointerleave',scheduleHide);
  header.addEventListener('focusout',scheduleHide);
  header.addEventListener('pointerenter',() => {
    clearTimeout(hideTimer);
    hideTimer = null;
  });
  let saved = false;
  try { saved = localStorage.getItem(key)==='true'; } catch {}
  apply(saved);
})();
