/* Film navigation, downloads and local search. No remote requests. */
(() => {
'use strict';
const $=id=>document.getElementById(id);
const select=$('filter'),search=$('search'),list=$('results'),take=$('take');
const wheel={id:'wheel',name:'Wheel in motion',category:4,detail:'Cascade wheel, 26 parts',origin:'Hub'};
const replayOnly=!$('film');
const parts=replayOnly?library.rows.filter(item=>library.wheel.ids.includes(item.id)):library.rows;
const all=[wheel,...parts];
let selected=wheel;
function choice(item){
 selected=item;
 $('transport').hidden=item!==wheel;
 $('heading').textContent=item.name;
 $('group').textContent=library.sets[item.category][0];
 if(item===wheel){
  $('measure').textContent='26 moving parts   /   13 seconds at 24 fps';
  take.textContent='Motion data ↓';take.href='Cascade/props/motion.json';
 }else{
  const size=item.size.map(s=>s<1?(s*1000).toFixed(1)+' mm':s.toFixed(2)+' m').join(' × ');
  $('measure').textContent=size+'    /    '+item.triangles.toLocaleString('en-US')+' triangles';
  take.textContent='GLB   '+Math.max(.01,item.bytes/1e6).toFixed(2)+' MB ↓';
  take.href=item.file;
 }
 for(const node of list.children)if(node.tagName==='BUTTON'){
  node.classList.toggle('active',node.dataset.id===item.id);
  node.setAttribute('aria-pressed',node.dataset.id===item.id);
 }
 YIELD.show(item.id);
}
function refresh(){
 list.replaceChildren();
 const seen=all.filter(o=>(select.value==='all'||Number(select.value)===o.category)&&search.value.trim().toLowerCase().split(/\s+/).every(k=>[o.id,o.detail,o.name,o.origin,library.sets[o.category][0]].join(' ').toLowerCase().includes(k)));
 if(!seen.length){list.textContent='No matches. Try “shaft” or reset the scene filter.';return}
 for(const row of seen){
  const item=document.createElement('button');
  const sub=document.createElement('span');
  sub.textContent=row===wheel?'Replay':library.sets[row.category][2];
  item.append(row.name,sub);item.dataset.id=row.id;
  item.classList.toggle('active',selected===row);item.setAttribute('aria-pressed',selected===row);
  item.onclick=()=>choice(row);list.append(item);
 }
 list.scrollTop=0;
}
if(!replayOnly) for(const [i,[name,slug,tag]] of library.sets.entries()){
 select.append(new Option(name,i));
 const art=document.createElement('article');
 const picture=document.createElement('img');
 picture.src=i===5?'Material Studies/preview/filament-138.jpg':name+'/preview/'+slug+'.png';
 picture.alt=name+' scene';picture.loading='lazy';
 const head=document.createElement('h3');head.textContent=name;
 const links=document.createElement('p');
 for(const [word,file] of [['Open kit','index.html'],['Build guide','README.md'],['Credits','CREDITS.md']]){
  const link=document.createElement('a');link.href=name+'/'+file;link.textContent=word;links.append(link);
 }
 art.append(picture,head,links);$('chaptershelf').append(art);
}
select.onchange=refresh;search.oninput=refresh;
search.onkeydown=e=>{if(e.key==='Enter')list.querySelector('button')?.click()};
refresh();choice(wheel);
if(replayOnly)return;
const film=$('film');
let base=0;
const spots=[];
for(const [n,record] of library.cut.entries()){
 const sec=base/24;
 const cue=document.createElement('button');
 const time=document.createElement('span');
 time.textContent=Math.floor(sec/60)+':'+String(Math.floor(sec%60)).padStart(2,'0')+'.'+String(Math.round(sec%1*100)).padStart(2,'0');
 cue.append(record.title,time);
 cue.onclick=()=>{YIELD.stop();film.currentTime=sec+.002;film.play().catch(()=>{})};
 $('chapters').append(cue);spots.push([sec,cue]);base+=record.end-record.start;
}
film.addEventListener('play',YIELD.stop);
film.addEventListener('timeupdate',()=>{
 const at=film.currentTime;
 for(const [n,[t,cue]] of spots.entries())cue.classList.toggle('active',t<=at&&at<(spots[n+1]?.[0]??Infinity))
});
})();
