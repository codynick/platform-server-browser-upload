const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const code=fs.readFileSync(require.resolve('../assets/split-panels.js'),'utf8');
function fixture(mode){
 const nodes=new Map(),classes=new Set();let clicked=[];let win={};
 function el(id){return {id,attrs:{},children:[],listeners:{},setAttribute(k,v){this.attrs[k]=v;},addEventListener(k,v){this.listeners[k]=v;},append(child){this.children.push(child);}};}
 const sprite=el('spriteStagePanel'),body=el('body'),stageLink={href:'https://ide.codynick.com/blocks/stage.html#current-stage-session',click(){clicked.push(this.href);}},dashLink={href:'https://ide.codynick.com/dashboard/?editor=current-editor-session',click(){clicked.push(this.href);}};
 if(mode==='editor'){nodes.set('liveSpaces',el('liveSpaces'));nodes.set('simulatorFrame',el('simulatorFrame'));nodes.set('spriteStagePanel',sprite);nodes.set('openStage',stageLink);}
 if(mode==='stage')nodes.set('spriteStagePanel',sprite);
 const doc={baseURI:'https://ide.codynick.com/blocks/',documentElement:{classList:{add:k=>classes.add(k)}},body,getElementById:id=>nodes.get(id),createElement:()=>el(),querySelectorAll:()=>[stageLink,dashLink]};
 win.parent=['editor','standalone','stage'].includes(mode)?win:{document:{...doc,getElementById:()=>({contentWindow:mode==='dashboard'?win:{}})}};
 vm.runInNewContext(code,{window:win,document:doc,URL});return {sprite,body,classes,clicked,stageLink,dashLink};
}
for(const mode of ['standalone','stage','foreign']){const f=fixture(mode);assert.equal(f.classes.size,0);assert.equal(f.body.children.length,0);assert.equal(f.sprite.children.length,0);}
let f=fixture('editor');assert(f.classes.has('cody-split-panels'));assert.equal(f.sprite.children.length,1);let button=f.sprite.children[0];assert.equal(button.attrs['aria-label'],'Open sprite stage in new tab');f.stageLink.href='https://ide.codynick.com/blocks/stage.html#rotated';button.onclick();assert.equal(f.clicked[0],f.stageLink.href);
f=fixture('dashboard');assert(f.classes.has('cody-split-dashboard'));assert.equal(f.body.children.length,1);button=f.body.children[0];assert.equal(button.attrs['aria-label'],'Open dashboard in new tab');f.dashLink.href='https://ide.codynick.com/dashboard/?editor=rotated';button.onclick();assert.equal(f.clicked[0],f.dashLink.href);
for(const name of ['pointerdown','dblclick','wheel']){let stopped=false;button.listeners[name]({stopPropagation:()=>stopped=true});assert(stopped);}
const css=fs.readFileSync(require.resolve('../assets/split-panels.css'),'utf8');assert(css.includes('#liveSpaces>.space-toolbar>.space-links{display:none!important}'));assert(css.includes('#spriteStagePanel>.stage-heading{padding-right:48px}'));
console.log('PASS: dashboard/sprite icons, fresh session links, hidden legacy row, input isolation and unchanged standalone pages');
