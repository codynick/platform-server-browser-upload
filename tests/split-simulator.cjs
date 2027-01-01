const fs=require('fs'),vm=require('vm'),assert=require('node:assert/strict');
const source=fs.readFileSync(require.resolve('../simulator/split-view.js'),'utf8');
function fixture(mode='split'){
 const nodes=new Map(),all=[];let clicked=0;
 function element(id){const e={id,children:[],attrs:{},listeners:{},setAttribute(k,v){this.attrs[k]=v;},addEventListener(k,fn){this.listeners[k]=fn;},append(...items){for(const item of items){if(item.parent)item.parent.children=item.parent.children.filter(x=>x!==item);item.parent=this;this.children.push(item);}}};all.push(e);return e;}
 for(const id of ['stageViewport','addGadgets','addAssets'])nodes.set(id,element(id));
 const oldToolbar=element('oldToolbar');oldToolbar.append(nodes.get('addGadgets'),nodes.get('addAssets'));
 const gadgetHandler=()=>{};nodes.get('addGadgets').onclick=gadgetHandler;
 const classes=new Set(),doc={documentElement:{classList:{add:k=>classes.add(k)}},getElementById:id=>nodes.get(id),createElement:()=>element()};
 const window={};const link={href:'https://ide.codynick.com/simulator/?editor=current-session',click:()=>clicked++};
 const parentDoc={baseURI:'https://ide.codynick.com/blocks/',getElementById:()=>({contentWindow:mode==='other'?{}:window}),querySelectorAll:()=>[link]};
 window.parent=mode==='standalone'?window:{document:parentDoc};
 vm.runInNewContext(source,{window,document:doc,URL});
 return {nodes,classes,all,clicked:()=>clicked,oldToolbar,gadgetHandler};
}
for(const mode of ['standalone','other']){const f=fixture(mode);assert.equal(f.classes.size,0);assert.equal(f.oldToolbar.children.length,2);}
const f=fixture();assert(f.classes.has('cody-split-simulator'));
const tools=f.all.find(x=>x.className==='split-simulator-tools'),expand=f.all.find(x=>x.className==='split-simulator-expand');
assert.deepEqual(tools.children.map(x=>x.id),['addGadgets','addAssets']);assert.equal(f.nodes.get('addGadgets').onclick,f.gadgetHandler);assert.equal(f.oldToolbar.children.length,0);
assert.equal(tools.parent,f.nodes.get('stageViewport'));assert.equal(expand.parent,f.nodes.get('stageViewport'));
expand.onclick();assert.equal(f.clicked(),1);assert.equal(expand.attrs['aria-label'],'Open simulator in new tab');
for(const node of [tools,expand])for(const event of ['pointerdown','dblclick','wheel']){let stopped=false;node.listeners[event]({stopPropagation:()=>stopped=true});assert(stopped);}
const css=fs.readFileSync(require.resolve('../simulator/split-view.css'),'utf8');assert(css.includes('html.cody-split-simulator .tool-page-header'));assert(css.includes('.workspace>.toolbar{display:none!important}'));assert(css.includes('right:10px'));
console.log('PASS: split-only activation, original button handlers, corner placement, editor-link expansion, pan isolation and standalone no-op');
