'use strict';
(() => {
 const dialog = document.getElementById('examplesDialog');
 const style = document.createElement('style');
 style.textContent = `
 #examplesDialog .example-tile {position:relative;display:grid;min-width:0}
 #examplesDialog .example-tile .example-card {width:100%;height:100%;box-sizing:border-box}
 #examplesDialog button.example-share {display:inline-grid;place-items:center;vertical-align:middle;margin:0 0 0 12px;padding:0;width:36px;height:36px;min-width:36px;border:0;border-radius:50%;background:white;color:#410ba5;box-shadow:0 1px 5px #28105740;cursor:pointer}
 #examplesDialog .example-tile button.example-share {position:absolute;top:18px;right:18px;z-index:1}
 #examplesDialog button.example-share:is(:hover,:focus-visible) {outline:2px solid #7041cc}
 #examplesDialog button.example-share.copied {color:#087643}
 #examplesDialog .example-toast {position:absolute;bottom:16px;left:50%;transform:translateX(-50%);background:#341078;color:white;border-radius:16px;padding:10px 18px;font-weight:bold;z-index:10;pointer-events:none}
 #examplesDialog .example-toast:empty {display:none}`;
 document.head.append(style);
 const toast = document.createElement('div');
 toast.className = 'example-toast';
 toast.setAttribute('role','status');

 let timer;
 const icon = '<path d="M8 10.5L16 6M8 13.5L16 18"/><circle cx="6" cy="12" r="2.8"/><circle cx="18" cy="5" r="2.8"/><circle cx="18" cy="19" r="2.8"/>';
 window.createExampleShareButton = (id, title) => {
  const button = document.createElement('button');
  button.type = 'button';
  button.className = 'example-share';
  button.title = 'Copy example link';
  button.setAttribute('aria-label', 'Copy example link for ' + title);
  button.innerHTML = '<svg aria-hidden="true" width="21" height="21" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.2">' + icon + '</svg>';
  const svg = button.firstChild;
  let reset;
  button.onclick = async () => {
   const url = new URL('/blocks/', location.origin);
   url.searchParams.set('example', id);
   try {
    await navigator.clipboard.writeText(url.href);
   } catch {
    window.prompt('Copy this example link', url.href);
    return;
   }
   (button.closest('#journey') || dialog).append(toast);
   clearTimeout(reset);
   clearTimeout(timer);
   svg.innerHTML = '<path d="M4 12l5 5L20 6"/>';
   button.classList.add('copied');
   toast.textContent = 'Example link copied!';
   reset = setTimeout(() => { button.classList.remove('copied'); svg.innerHTML = icon; }, 2000);
   timer = setTimeout(() => { toast.textContent = ''; }, 2000);
  };
  return button;
 };
})();
