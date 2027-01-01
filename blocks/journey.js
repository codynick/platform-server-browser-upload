'use strict';
window.createJourney = function(dialog, browse) {
 const root=document.createElement('section');
 root.id='journey';
 dialog.querySelector('h2').after(root);
 const grades=['Grades 1–3','Grades 4–6','Grades 7–9','Grades 10–12'];
 const roles=['I’m a student','I’m a teacher','I’m a parent or caregiver','I want to build something'];
 const hideAI=()=>window.CodyFeatures?.values.ai_visible===false;
 const interests=['Games and animation','Sensors and hardware','Dashboards','AI'];
 const experience=['I’m new','I’ve used blocks','I’ve used gadgets','I’ve written Python'];
 const labels=['To try','On my own','With help','Still practicing','Skipped'];
 const chapters=[
  ['zone-04','demo-mood-light-composer-sim','sensor-test-temperature','zone-09','demo-dfplayer-plant-sim'],
  ['stage-keyboard','sensor-test-soil-moisture','sensor-test-ultrasonic','zone-02','demo-temperature-monitor-sim'],
  ['zone-03','zone-10','zone-08','zone-14','demo-relay-fan-sim']
 ];
 const core=['hello','zone-04','sensor-test-temperature','zone-08','zone-14'];
 const routes=[
  ['stage-keyboard','zone-04','zone-10','zone-09','zone-12'],
  ['sensor-test-temperature','sensor-test-soil-moisture','sensor-test-ultrasonic','zone-02','demo-relay-fan-sim'],
  ['zone-03','zone-08','zone-10','zone-14','zone-15'],
  ['ai-image-workbench','ai-ocr-reader','ai-speech-transcription','ai-text-to-speech','ai-voice-question-answer']
 ];

 const aliases={
  'zone-04':['Move the Bee','Run, click the stage and use the arrow keys. Can you fly back to the start?'],
  'demo-mood-light-composer-sim':['Mood Lights','Run in Simulation. Can you spot three different light patterns?'],
  'sensor-test-temperature':['Hot or Cold?','Move the probe between the cups. Which cup is warmer?'],
  'zone-09':['Grow the Ball','Raise the temperature in Simulation. Can you make the ball bigger?'],
  'demo-dfplayer-plant-sim':['Thirsty Plant','Try dry soil, then water the plant. What does it say?']
 };
 function legacyRoute(answers){
  const [role,choice,level]=answers;
  const grade=role===0?choice:([1,2].includes(role)&&choice===1?level:-1);
  let first=core;
  if(role===3)first=routes[choice];
  else if(grade===0)first=chapters[0];
  else if(grade===1)first=['zone-04','stage-keyboard','sensor-test-soil-moisture','zone-09','demo-dfplayer-plant-sim'];
  else if(grade===2)first=['zone-04','zone-03','zone-08','zone-10','zone-14'];
  else if(grade===3)first=['hello','zone-03','zone-11','zone-14','zone-15'];
  const pool=[...new Set([...first,...chapters.flat(),...core,...routes.flat()])].slice(0,15);
  return [pool.slice(0,5),pool.slice(5,10),pool.slice(10)];
 }
 function route(answers,version=105){
  const [role,choice,level]=answers,r=window.CodyJourneyRoutes;
  let key=role===0?'student'+choice:role===3?'maker'+choice:role===1?(choice===1?'teacher':'student3'):(choice===1?'family':'maker1');
  // Younger classroom groups retain age-appropriate activities; teacher tools remain in the catalog.
  if(role===1&&choice===1&&level<2)key='student'+level;
  // Keep the first 15 IDs in place for both stored route formats.
  const steps=r[key];
  const first=version===106?[steps.slice(0,5),steps.slice(5,10),steps.slice(10,15)]:legacyRoute(answers);
  const path=[...first,steps.slice(15,20)];
  if(!hideAI())return path;
  // Fill hidden stops without shifting visible projects or overwriting saved scores.
  const visible=id=>Object.hasOwn(catalog,id);
  const used=new Set(path.flat().filter(visible));
  const pool=[...new Set([...r.maker2,...r.maker0,...r.student2,...Object.keys(catalog)])]
   .filter(id=>visible(id)&&!used.has(id));
  return path.map(group=>group.map(id=>visible(id)?id:pool.shift()));
 }
 let state=null, catalog={}, account, revision=0, staff={}, busy=false, generation=0;

 const node=(tag,content='',cls='')=>{
  const el=document.createElement(tag);
  el.textContent=content;el.className=cls;return el;
 };
 function button(label,fn,cls=''){
  const el=node('button',label,cls);
  el.type='button';
  el.onclick=async()=>{
   if(busy)return;
   try{await fn();}
   catch(error){window.alert(error.message);}
  };
  return el;
 }
 function head(){
  root.replaceChildren();
  const bar=node('div','','jrow');
  bar.append(button('← Back to Examples',()=>showChoices(true),'jnav'));
  if(state){
   bar.append(button('Change journey',settings));
   if(state.routeVersion!==106)bar.append(button('Try expanded journey',async()=>{
    if(!confirm('Start the expanded path? Your recorded project feedback will be kept.'))return;
    const first=route(state.answers,106).flat()[0];
    await save({...state,routeVersion:106,current:first,pending:[],returnTo:null});map();
   }));
  }
  bar.append(button('Browse all '+Object.keys(catalog).length+' examples →',browse));
  if(staff.admin||staff.teacher)bar.append(button('Student journeys',()=>report()));
  bar.append(button('×',()=>dialog.close(),'jx'));
  bar.lastChild.setAttribute('aria-label','Close');
  root.append(bar);
 }
 async function api(path='',body){
  const response=await fetch('/api/journey'+path,{cache:'no-store',method:body?'PUT':'GET',
   headers:{'Content-Type':'application/json','X-CSRF-Token':account.csrf},body:body?JSON.stringify(body):undefined});
  if(!response.ok)throw Error(response.status===409?'Progress changed elsewhere. Reopen Examples.':'Could not access journey. Reopen Examples to retry.');
  return response.json();
 }
 async function save(next){
  busy=true;
  try{
   revision=(await api('',{revision,state:next})).revision;
   state=next;
  }finally{busy=false;}
 }
 function showChoices(signedIn){
  const header=node('div','','jrow');
  const close=button('×',()=>dialog.close(),'jx');
  close.setAttribute('aria-label','Close');
  if(signedIn&&state)header.append(button('Change journey',settings,'jnav'));
  header.append(close);
  const choices=node('div','','guest-choices');
  function card(art,name,description,action,handler){
   const choice=button('',handler,'guest-card');
   const picture=node('img');
   picture.src='journey/'+art+'.webp';
   picture.alt='';
   choice.append(picture,node('strong',name),node('span',description),node('b',action+' →'));
   choices.append(choice);
  }
  const returning=state&&route(state.answers,state.routeVersion).flat().includes(state.current);
  const complete=returning&&route(state.answers,state.routeVersion).flat().every(k=>finished(state.scores[k]));
  let action='Sign in to start';
  if(signedIn)action=returning?'Resume · '+title(state.current):'Start journey';
  if(signedIn&&complete)action='Review journey';
  card('path','My CodyNick journey','Follow a path and save your progress.',action,()=>{
   if(signedIn&&complete)return review(state);
   if(signedIn)return returning?map():ask([]);
   dialog.close();
   document.getElementById('accountButton').click();
  });
  const count=Object.keys(catalog).length;
  card('explore','Explore examples',count?'Pick any of the '+(count >= 100 ? '100+' : count)+' examples.':'Pick an example to try.',
   signedIn?'Browse all examples':'Browse without signing in',()=>browse(!signedIn));
  root.replaceChildren(header,node('h2','How would you like to explore?'),choices);
  root.querySelector('h2').tabIndex=-1;
  root.querySelector('h2').focus();
 }
 function visibleState(saved){
  if(!saved||!hideAI())return saved;
  const ids=route(saved.answers,saved.routeVersion).flat();
  if(ids.includes(saved.current)&&(!saved.returnTo||ids.includes(saved.returnTo)))return saved;
  return {...saved,current:ids.includes(saved.current)?saved.current:ids.find(k=>!finished(saved.scores[k]))||ids[0],
   returnTo:ids.includes(saved.returnTo)?saved.returnTo:null};
 }
 async function open(entries,direct=false){
  catalog=entries;
  if(busy)return;
  const ticket=++generation;
  root.replaceChildren(node('p','Loading journey…'),button('Browse all examples',()=>{generation++;browse(!account?.user);}));
  try{
   const response=await fetch('/api/me',{cache:'no-store'});
   if(!response.ok)throw Error();
   const identity=await response.json();
   if(ticket!==generation)return;
   account=identity;
   if(!identity.user){
    state=null;staff={};active.hidden=true;
    showChoices(false);
    return;
   }
   const data=await api();
   if(ticket!==generation)return;
   staff=data;revision=data.revision||0;state=visibleState(data.state);
   if(!direct)return showChoices(true);
   if(state&&route(state.answers,state.routeVersion).flat().includes(state.current))map();
   else ask([]);
  }catch{
   if(ticket===generation)root.prepend(node('p','Could not load progress. Close and reopen Examples to retry.'));
  }
 }
 function illustrate(pic,art,i){
  pic.style.backgroundImage='url(journey/'+art+'.webp)';
  if(art==='options'){
   pic.style.backgroundSize='300% 300%';
   pic.style.backgroundPosition=(i%3)*50+'% '+Math.floor(i/3)*50+'%';
   return;
  }
  const pos=art==='experience'?[191+399*i,345]:[196+604*(i%2),343+282*Math.floor(i/2)];
  const width=art==='experience'?352:270;
  pic.style.backgroundSize=1536/width*100+'% auto';
  pic.style.backgroundPosition=(pos[0]/(1536-width)*100)+'% '+(pos[1]/(1024-width*.8)*100)+'%';
 }
 function ask(a){
  generation++;
  head();
  const [role,choice]=a;
  const classroom=(role===1||role===2)&&choice===1;
  let title='What brings you to CodyNick?',options=roles,art='roles';
  if(a.length===1){
   title=['What grade are you in?','What would you like to do?','Who are you learning with?','What would you like to make?'][role];
   options=[grades,['Learn CodyNick','Prepare a class activity'],['On my own','With a child'],interests][role];
   if(role===3&&hideAI())options=interests.slice(0,3);
   art='grades';
  }
  if(a.length===2){
   title=classroom?'What grade are they in?':'What have you tried before?';
   options=classroom?grades:experience.slice(0,role===0&&choice===0?3:4);
   art=classroom?'grades':'experience';
  }
  root.append(node('h2',title));
  const grid=node('div','','jchoices '+(options.length===3?'three':''));
  options.forEach((label,i)=>{
   const card=button(label+'  ›',async()=>{
    const answers=[...a,i];
    if(answers.length<3)return ask(answers);
    const same=state&&state.answers.join()===answers.join();
    const routeVersion=same?(state.routeVersion||105):106;
    const steps=route(answers,routeVersion).flat();
    let start=classroom?0:[0,1,2,3][i];
    if(!classroom&&i===2)start=2;
    if(!classroom&&i===3&&steps.includes('hello'))start=1;
    const current=same?state.current:steps[start];
    await save({answers,routeVersion,current,scores:state?.scores||{},expanded:!!(same&&state.expanded)||steps.indexOf(current)>=5,
     pending:state?.pending||[],returnTo:same?state.returnTo||null:null});
    map();
   });
   if(state&&state.answers[a.length]===i&&state.answers.slice(0,a.length).join()===a.join())card.setAttribute('aria-pressed','true');
   const pic=node('span');
   const extra=a.length===1&&role!==0;
   const sheet=extra||art==='experience'&&i===3?'options':art;
   illustrate(pic,sheet,extra?[0,0,2,4][role]+i:sheet==='options'?8:i);
   card.prepend(pic);
   grid.append(card);
  });
  root.append(grid);
  const foot=node('div','','jrow');
  if(a.length)foot.append(button('← Back',()=>ask(a.slice(0,-1))));
  if(state)foot.append(button('My journey',()=>map()));
  foot.append(node('small','Question '+(a.length+1)+' of 3'));
  root.append(foot);
 }
 function title(id){return aliases[id]?.[0]||catalog[id].title.split(' - ').pop();}
 const seasons=['Spring','Summer','Autumn','Winter'];
 const symbols=['🌸','☀️','🍁','❄️'];
 const finished=score=>score===1||score===2;
 function progressTrack(items,scores){
  const track=node('div','','jtrack');
  track.setAttribute('role','img');
  track.setAttribute('aria-label',items.map(k=>title(k)+': '+labels[scores[k]||0]).join(', '));
  for(const k of items){
   const score=scores[k]||0;
   const segment=node('span',finished(score)?'✓':score===4?'×':'','score'+score);
   segment.title=title(k)+' · '+labels[score];
   track.append(segment);
  }
  return track;
 }
 function progress(items,scores){
  const done=items.filter(k=>finished(scores[k])).length;
  const bar=node('div','','jprogress');
  bar.append(node('strong',done+'/'+items.length+' done'),progressTrack(items,scores));
  return bar;
 }
 function review(view){
  head();
  const steps=route(view.answers,view.routeVersion).flat();
  const complete=steps.every(k=>finished(view.scores[k]));
  root.append(node('h2',complete?'🏆 You completed all four seasons!':'Review journey'),progress(steps,view.scores));
  const list=node('div','','jreview');
  for(const id of steps){
   const status=view.scores[id]||0;
   list.append(button(title(id)+' · '+labels[status],()=>map(view,'',id),'score'+status));
  }
  root.append(list,button('← Back to map',()=>map(view)));
 }
 function map(view=state,student='',id=view.current){
  generation++;
  head();
  const paths=route(view.answers,view.routeVersion),steps=paths.flat();
  const index=steps.indexOf(id),season=Math.floor(index/5);
  if(index<0)return root.append(node('p','Journey unavailable.'));
  const items=paths[season];
  const select=k=>map(view,student,k);
  const pending=view.pending||[];
  const top=node('div','','jrow jseason-heading');
  const reviewButton=student?button('← Student journeys',()=>report()):button('Review',()=>review(view));
  top.append(node('h2',student||'My CodyNick journey'),reviewButton,node('strong'));
  root.append(top);
  if(student){
   const [role,choice,level]=view.answers;
   const group=role===0?grades[choice]:role===3?(choice===3&&hideAI()?'Projects':interests[choice]):choice===1?grades[level]:'';
   root.append(node('strong',[roles[role],group].filter(Boolean).join(' · ')));
  }
  const tabs=node('div','','jseasons');
  tabs.setAttribute('role','group');
  tabs.setAttribute('aria-label','Journey seasons');
  paths.forEach((path,i)=>{
   const done=path.filter(k=>finished(view.scores[k])).length;
   const tab=button('',()=>{
    if(i===season)return;
    select(path.includes(view.current)?view.current:path.find(k=>!finished(view.scores[k]))||path[0]);
    root.querySelector('.jseasons [aria-pressed=true]').focus({preventScroll:true});
   },'jseason');
   tab.dataset.season=seasons[i];
   tab.setAttribute('aria-pressed',String(i===season));
   tab.setAttribute('aria-label',seasons[i]+', '+done+' of 5 done'+(done===5?', badge earned':''));
   const icon=node('span',symbols[i],'jseason-icon');
   icon.setAttribute('aria-hidden','true');
   tab.append(icon,node('strong',seasons[i]),node('small',(done===5?'🏅 ':'')+done+'/5'),progressTrack(path,view.scores));
   tabs.append(tab);
  });
  root.append(tabs);
  const trail=node('div','','jmap');
  let openButton;
  trail.dataset.season=seasons[season];
  items.forEach((k,i)=>{
   const stop=button('',()=>preview(k));
   if(!student){
    stop.title='Double-click to open in the editor';
    stop.ondblclick=()=>openButton.click();
   }
   const image=node('span','','jicon');
   const position=chapters[0].indexOf(k);
   const extra=chapters.slice(1).flat().indexOf(k);
   if(extra>=0){
    image.style.backgroundImage='url(journey/more.webp)';
    image.style.backgroundPosition=extra%5*25+'% '+Math.floor(extra/5)*100+'%';
    image.style.backgroundSize='500% 200%';
   }else if(position>=0){
    image.style.backgroundImage='url(journey/stops.webp)';
    image.style.backgroundPosition=position*25+'% center';
    image.style.backgroundSize='500% auto';
   }else{
    image.style.backgroundSize='cover';
    image.style.backgroundImage='url('+(catalog[k].preview||'example-previews/'+k+'.webp')+')';
   }
   const status=view.scores[k]||0;
   stop.append(image,node('strong',title(k)),node('small',labels[status],'score'+status));
   trail.append(stop);
  });
  root.append(trail);
  // Keep the clicked icon mounted so the browser can deliver the double-click.
  const panel=node('div');
  root.append(panel);
  preview(id);
  function preview(id){
   const index=steps.indexOf(id);
   top.lastChild.textContent=seasons[season]+' · Step '+(index%5+1)+' of 5';
   items.forEach((key,i)=>{
    const stop=trail.children[i];
    stop.setAttribute('aria-pressed',String(key===id));
    if(key===id)stop.setAttribute('aria-current','step');
    else stop.removeAttribute('aria-current');
   });
   const started=pending.includes(id);
   const last=index===steps.length-1;
   const outcome=['I did it myself','I had help','Still practicing','Skip for now'];
   async function advance(score){
    const scores=score?{...view.scores,[id]:score}:view.scores;
    const next=steps[index+1];
    const changes={...view,scores};
    if(score)changes.pending=pending.filter(k=>k!==id);
    // Moving around the map is independent of the account's resume point.
    if(id===view.current&&score){
     const reviewTarget=steps.find(k=>scores[k]===3)||steps.find(k=>!scores[k]||scores[k]===4);
     changes.current=view.returnTo||next||reviewTarget||id;
     changes.returnTo=null;
    }
    if(score)await save(changes);
    if(score&&id===view.current)active.hidden=true;
    if(last||(score&&steps.every(k=>finished(scores[k]))))review(changes);
    else map(changes,'',score&&view.returnTo&&id===view.current?view.returnTo:next);
   }
   function prompt(){
    const box=node('div','','jprompt');
    box.append(node('h2','How did it go?'),node('p',title(id)));
    outcome.forEach((label,i)=>box.append(button(label,()=>advance(i+1),'score'+(i+1))));
    box.append(button('← Back',()=>select(id)));
    root.replaceChildren(box);
    box.querySelector('button').focus();
   }
   const row=node('div','','jpanel');
   const task=node('div');
   const challenge=aliases[id]?.[1]||catalog[id].help.split(/(?<=[.!?])\s/).slice(0,2).join(' ');
   const heading=node('h3',title(id));
   heading.append(window.createExampleShareButton(id,title(id)));
   task.append(heading,node('p',challenge));
   if(!student){
    const previous=button('← Previous',()=>select(steps[index-1]));
    previous.disabled=index===0;
    openButton=button('Open in editor →',async()=>{
     busy=true;
     try{
      if(!await window.CodyProjectFiles.loadExample(id))return;
      active.hidden=false;
      active.textContent='Journey · '+title(id)+' · How did it go?';
      const revisiting=view.scores[id]||index<steps.indexOf(view.current);
      let returnTo=view.returnTo||null;
      if(id===returnTo||(!revisiting&&id!==view.current))returnTo=null;
      else if(id!==view.current&&revisiting&&!returnTo)returnTo=view.current;
      await save({...view,current:id,returnTo,pending:[...new Set([...pending,id])]});
     }finally{busy=false;}
    },'primary');
    task.append(previous,openButton,button(last?'Review journey':'Next →',()=>started?prompt():advance()));
    if(!started&&!view.scores[id])task.append(button('Skip',()=>advance(4)));
   }
   row.append(task);
   const feedback=node('div','','jfeedback');
   if(student||!started){
    feedback.append(node('strong',student?'Self-assessment':'How did it go?'));
    feedback.append(node('span',labels[view.scores[id]||0]));
    if(!student&&view.scores[id])feedback.append(button('Change answer',prompt));
    else if(!student)feedback.append(node('small','Open the project to give feedback.'));
   }else{
    feedback.append(node('strong','How did it go?'));
    outcome.forEach((label,i)=>feedback.append(button(label,()=>advance(i+1))));
   }
   row.append(feedback);panel.replaceChildren(row);
  }
 }
 function settings(){
  head();
  const [r,c,e]=state.answers;
  root.append(node('h2','Change journey'));
  const group=(r===1||r===2)&&c===1;
  const choices=[grades,['Learn CodyNick','Prepare a class activity'],['On my own','With a child'],interests][r];
  const cards=node('div','','jchoices three');
  const saved=[roles[r],r===3&&c===3&&hideAI()?'Projects':choices[c],(group?grades:experience)[e]];
  saved.forEach((label,i)=>{
   const card=button(label,()=>ask(state.answers.slice(0,i)));
   const picture=node('span');
   const sheet=i===0?'roles':i===1&&r===0||i===2&&group?'grades':i===2&&e<3?'experience':'options';
   const n=i===0?r:i===1?c:e;
   const index=sheet==='options'?(i===2?8:[0,0,2,4][r]+c):n;
   illustrate(picture,sheet,index);
   card.prepend(picture);
   cards.append(card);
  });
  root.append(cards,button('← My journey',()=>map()));
 }
 async function report(q='',chosen=''){
  const ticket=++generation;
  const data=await api('/class?q='+encodeURIComponent(q));
  if(ticket!==generation)return;
  head();
  root.append(node('h2','Student journeys'),button('← My journey',()=>state?map():ask([])));
  if(staff.admin){
   const search=node('input');search.placeholder='Name or user ID';search.value=q;search.setAttribute('aria-label','Find a student or teacher');
   const teacher=node('select');
   teacher.setAttribute('aria-label','Choose a teacher');
   teacher.append(new Option('Choose a teacher',''));
   for(const uid of data.teachers)teacher.append(new Option(uid,uid));
   if(data.teachers.includes(chosen))teacher.value=chosen;
   root.append(search,button('Search',()=>report(search.value,teacher.value)),teacher);
   teacher.onchange=draw;
   async function update(body){
    await api('/assignment',body);
    await report(q,teacher.value);
   }
   function draw(){
    list.replaceChildren();
    for(const s of data.students){
     const line=summary(s);
     const isTeacher=data.teachers.includes(s.id);
     line.append(button(isTeacher?'Remove Teacher':'Make Teacher',()=>{
      if(!isTeacher||confirm('Remove Teacher access and all assignments for '+s.id+'?'))return update({teacher:s.id,enabled:!isTeacher});
     }));
     if(teacher.value&&teacher.value!==s.id){
      const assigned=data.assignments.some(([a,b])=>a===teacher.value&&b===s.id);
      line.append(button(assigned?'Unassign':'Assign',()=>update({teacher:teacher.value,student:s.id,enabled:!assigned})));
     }
     list.append(line);
    }
   }
   const list=node('div');root.append(list);draw();
  }else{
   if(!data.students.length)root.append(node('p','No students assigned.'));
   for(const s of data.students)root.append(summary(s));
  }
 }
 function summary(s){
  const line=node('div','','jrow');
  line.append(node('strong',(s.name||'')+' · '+s.id));
  if(s.state){
   const studentState=visibleState(s.state);
   const {answers,current,scores}=studentState;
   const step=route(answers,s.state.routeVersion).flat().indexOf(current);
   line.append(button(seasons[Math.floor(step/5)]+' · Step '+(step%5+1)+' · '+(title(current)) ,()=>map(studentState,s.name||s.id)),
    node('small',labels.slice(1).map((v,i)=>v+' '+Object.values(scores).filter(n=>n===i+1).length).join(' · ')+' · '+new Date(s.updated*1000).toLocaleString()));
  }else line.append(node('small','Not started'));
  return line;
 }
 dialog.addEventListener('close',()=>{generation++;});
 const active=node('button','','journey-return');
 active.type='button';active.hidden=true;
 document.body.append(active);
 active.onclick=()=>dialog.dispatchEvent(new Event('resume-journey'));
 window.addEventListener('codynick-account-ready',()=>{
  if(account&&localStorage.getItem('codynick-active-account')!==(account.user?.user_id||'__guest__')){
   active.hidden=true;
   if(dialog.open&&dialog.classList.contains('guided'))dialog.close();
   root.replaceChildren();
   state=null;staff={};account=null;
  }
 });
 return {root,open};
};
