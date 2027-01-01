const fs=require('fs'),vm=require('vm'),assert=require('assert/strict'),path=require('path');
const root=path.join(__dirname,'..'),ctx={window:{}};vm.createContext(ctx);vm.runInContext(fs.readFileSync(path.join(root,'blocks/journey-routes.js'),'utf8'),ctx);
const src=fs.readFileSync(path.join(root,'blocks/journey.js'),'utf8');
vm.runInContext(src.slice(src.indexOf(' const grades='),src.indexOf(' let state=null'))+'\nthis.route=route;this.legacyRoute=legacyRoute;',ctx);
const catalog=JSON.parse(fs.readFileSync(path.join(root,'blocks/python-examples.json')));
for(let role=0;role<4;role++)for(let choice=0;choice<4;choice++)for(let level=0;level<4;level++){
 const a=[role,choice,level];assert.deepEqual(ctx.route(a).flat(),ctx.legacyRoute(a).flat());
 const expanded=ctx.route(a,106).flat();assert.equal(expanded.length,15);assert.equal(new Set(expanded).size,15);for(const id of expanded)assert(catalog[id]&&!catalog[id].mergedInto,id);
}
assert(src.includes('route(view.answers,view.routeVersion)'));assert(src.includes('route(answers,s.state.routeVersion)'));
console.log('PASS: all 64 answer combinations retain legacy order; expanded paths have 15 distinct valid stops; reporting uses saved route version.');
