const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const root=path.join(__dirname,'..'),ctx={window:{}};vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(root,'blocks/journey-routes.js'),'utf8'),ctx);
const src=fs.readFileSync(path.join(root,'blocks/journey.js'),'utf8');
vm.runInContext(src.slice(src.indexOf(' const grades='),src.indexOf(' let state=null'))+'\nthis.route=route;this.legacyRoute=legacyRoute;',ctx);
const catalog=JSON.parse(fs.readFileSync(path.join(root,'blocks/python-examples.json')));
for(let role=0;role<4;role++)for(let choice=0;choice<4;choice++)for(let level=0;level<4;level++){
 const a=[role,choice,level];assert.deepEqual(ctx.route(a).slice(0,3).flat(),ctx.legacyRoute(a).flat());
 for(const version of [105,106]){
  const seasons=ctx.route(a,version);
  assert.equal(seasons.length,4);
  for(const season of seasons)assert.equal(season.length,5);
  assert.equal(new Set(seasons.flat()).size,20);
  for(const id of seasons.flat())assert(catalog[id]&&!catalog[id].mergedInto,id);
 }
}
assert(src.includes('route(view.answers,view.routeVersion)'));assert(src.includes('route(answers,s.state.routeVersion)'));
console.log('PASS: all 64 answer combinations retain legacy order; expanded paths have 20 distinct valid stops; reporting uses saved route version.');

ctx.window.CodyFeatures={values:{ai_visible:false}};
ctx.catalog=Object.fromEntries(Object.entries(catalog).filter(([,entry])=>!entry.mergedInto&&!entry.ai&&entry.category!=='AI'));
assert.equal(Object.keys(ctx.catalog).length,92);
for(const version of [105,106])for(let role=0;role<4;role++)for(let choice=0;choice<4;choice++)for(let level=0;level<4;level++){
 const path=ctx.route([role,choice,level],version).flat();
 assert.equal(new Set(path).size,20);
 for(const id of path)assert(ctx.catalog[id],id);
}
console.log('PASS: all Kherad paths have 20 visible stops with AI disabled.');
