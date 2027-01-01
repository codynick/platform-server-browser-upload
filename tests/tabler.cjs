const {chromium}=require('playwright'),fs=require('fs'),assert=require('assert');
(async()=>{
const browser=await chromium.launch({channel:process.env.BROWSER_CHANNEL || 'chromium',headless:true});
try{
const page=await browser.newPage({viewport:{width:1440,height:900}});
page.setDefaultTimeout(3500);
let theme="tabler";
const errors=[];
page.on('pageerror',e=>errors.push(e.message));
await page.route('**/*',async route=>{
const url=new URL(route.request().url()),path=url.pathname;
if(url.hostname!=='test.local')return route.abort();
if(path.startsWith('/api/'))return route.fulfill({json:path==='/api/platform/theme'?{theme,revision:1}:path==='/api/me'?{user:null,csrf:'demo',access:{role:'user'}}:{projects:[],total:0,items:[],results:[]}});
if(path==='/assets/theme.css' && process.env.OLD_THEME_CSS && url.search.includes('ai.93'))return route.fulfill({path:process.env.OLD_THEME_CSS});
const file='.'+path+(path.endsWith('/')?'index.html':'');
if(fs.existsSync(file)&&fs.statSync(file).isFile())return route.fulfill({path:file});
return route.fulfill({status:404,body:''});
});
for(const path of ['/blocks/','/','/admin/','/admin/superadmin.html','/sharing/gallery.html','/sharing/','/sharing/manage.html','/simulator/','/dashboard/','/blocks/stage.html']){
await page.goto('https://test.local'+path,{waitUntil:'domcontentloaded'});
await page.waitForSelector('#platformSidebar');
await page.evaluate(()=>document.fonts.ready);
await page.addStyleTag({content:"* { transition: none !important; animation: none !important; }"});
const styles=()=>page.evaluate(()=>[...document.querySelectorAll(
  'header,button,summary,.space-toolbar,.project-menu-panel,.space-tabs,.defaults-card,.card,.toolbar,input,select,.btn,.gallery-search,.design-dialog'
)].filter(e=>!e.closest('#platformSidebar,#platformDrawer,#platformMenu')).map(e=>{
  const css=getComputedStyle(e);
  return [e.id||e.tagName,css.backgroundColor,css.color,css.borderRadius,css.padding,css.font,css.boxShadow];
}));
const tablerStyles=await styles();
for(theme of ['default','codynick']){
  await page.evaluate(()=>window.CodyNickTheme.refresh());
  const current=await styles();
  assert.notDeepEqual(current,tablerStyles,path+' needs distinct Tabler controls');
  if(process.env.OLD_THEME_CSS){
    await page.evaluate(async()=>{
      const link=document.querySelector('link[href*="/assets/theme.css"]');
      document.documentElement.dataset.currentSheet=link.href;
      await new Promise((resolve,reject)=>{link.onload=resolve;link.onerror=reject;link.href='/assets/theme.css?v=3.21.1-ai.93'});
    });
    assert.deepStrictEqual(await styles(),current,path+' '+theme+' changed from ai.93');
    await page.evaluate(async()=>{
      const link=document.querySelector('link[href*="/assets/theme.css"]');
      await new Promise((resolve,reject)=>{link.onload=resolve;link.onerror=reject;link.href=document.documentElement.dataset.currentSheet});
    });
  }
}
theme='tabler';
await page.evaluate(()=>window.CodyNickTheme.refresh());
await page.waitForSelector('#platformSidebar');
assert.equal(await page.locator('#platformSidebar').count(),1);
assert(await page.locator('#platformSidebar').isVisible());
if(path==='/blocks/'){
for(const width of [1024,1280,1366,1920]){
await page.setViewportSize({width,height:800});
assert(await page.evaluate(()=>['.app','#connect','#blockRunBtn','#accountButton'].every(selector=>document.querySelector(selector).getBoundingClientRect().right<=innerWidth)));
}
await page.setViewportSize({width:1440,height:900});
const color=selector=>page.locator(selector).evaluate(el=>getComputedStyle(el).backgroundColor);
assert.notEqual(await color('#connect'),await color('#blockRunBtn'));
await page.evaluate(()=>document.querySelector('#blockRunBtn').classList.add('stop-btn'));
assert.equal(await color('#blockRunBtn'),'rgb(214, 57, 57)');
await page.evaluate(()=>document.querySelector('#blockRunBtn').classList.remove('stop-btn'));
assert.equal(await color('#blockRunBtn'),'rgb(25, 135, 84)');
await page.locator('#pythonEditorTab').click();
assert(await page.isVisible('#pythonPanel'));
await page.locator('#blocksEditorTab').click();
assert(await page.isVisible('#blocklyDiv'));
await page.locator('#show-dashboard').click();
assert(await page.isVisible('#dashboardFrame'));
await page.locator('#show-sprites').click();
assert(await page.isVisible('#spriteStagePanel'));
await page.click('#show-ai');
assert(await page.isVisible('#aiPanel'));
assert.equal(await page.locator('#show-ai').getAttribute('aria-pressed'),'true');
await page.click('#show-simulator');
await page.waitForSelector('#simulatorFrame');
const sim=page.frameLocator('#simulatorFrame');
await sim.locator('#addGadgets').waitFor();
assert.equal(await sim.locator('#platformSidebar').count(),0);
assert.equal(await sim.locator('#addAssets').evaluate(b=>getComputedStyle(b).borderRadius),'5px');
assert.equal(await sim.locator('#stage button').first().evaluate(b=>getComputedStyle(b).getPropertyValue('--control-hover')),'');
if(process.env.TABLER_PREVIEW)await page.screenshot({path:process.env.TABLER_PREVIEW});
await page.click('#projectMenu summary');
assert(await page.isVisible('#projectMenu[open]'));
await page.keyboard.press('Escape');
}
await page.click('#platformSidebar button');
assert.equal(await page.locator('#platformSidebar').evaluate(e=>e.offsetWidth),64);
await page.click('#platformSidebar button');
await page.setViewportSize({width:390,height:830});
await page.waitForSelector('#platformMenu');
assert(await page.locator('#platformMenu').isVisible());
await page.click('#platformMenu');
assert(await page.isVisible('dialog[open] #platformSidebar'));
await page.keyboard.press('Escape');
await page.waitForSelector('#platformDrawer',{state:'hidden'});
for(theme of ['codynick','default','tabler']){
await page.evaluate(()=>window.CodyNickTheme.refresh());
assert.equal(await page.evaluate(()=>document.documentElement.dataset.theme),theme);
assert.equal(await page.locator('#platformSidebar').count(),theme==='tabler'?1:0);
}
await page.setViewportSize({width:1440,height:900});
}
assert.deepEqual(errors,[]);
console.log('All ten theme pages passed desktop, drawer and live switching checks.');
}finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1})
