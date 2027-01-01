'use strict';
(() => {
const $ = (q, scope=document)=> scope.querySelector(q);
const $$ = (q, scope=document)=> Array.from(scope.querySelectorAll(q));
const book = JSON.parse($('#data').textContent);
const {chapters:C,volumes:V} = book;
const root = document.documentElement, body=document.body;
const icon = id => '<svg aria-hidden="true" class="icon"><use href="#i-'+id+'"/></svg>';
const el = (tag,cls='',content='')=>{const node=document.createElement(tag); if(cls)node.className=cls; if(content)node.textContent=content; return node};
const clamp = (v,lo,hi) => Math.max(lo,Math.min(hi,v));
const nlabel = n => '第 '+n+' 章';
const cname = n => nlabel(n)+'　'+C[n-1].name;
const vname = v => v.label+'　'+v.name;
const safeText = t => t.replace(/[<>&"']/g,s=>({'<':'&lt;','>':'&gt;','&':'&amp;','"':'&quot;',"'":'&#39;'}[s]));
const short = (s,n) => s.slice(0,n)+(s.length>n?'…':'');
const ns = 'mz-bus.v1.';
let storage=true;
function load(key, fallback) {try {return JSON.parse(localStorage.getItem(ns+key))??fallback} catch {return fallback}}
function keep(key,value){try{localStorage.setItem(ns+key,JSON.stringify(value));storage=true}catch{storage=false}}
const defaults = {palette:'paper',day:'paper',font:matchMedia('(max-width:640px)').matches?18:20,line:1.95,face:'serif',width:684,layout:'scroll'};
const prefs = Object.assign({},defaults,load('prefs',{}));
if(prefs.layout!=='pages')prefs.layout='scroll';
const chaptersReady = n => Number.isInteger(n)&&n>=1&&n<=C.length;
const validPos = a => a && chaptersReady(a.n) && Number.isInteger(a.p);
let last=load('last',null),notes=load('notes',[]);
if(!validPos(last)) last=null;
if(!Array.isArray(notes))notes=[];
notes=notes.filter(validPos);
let current=0,pars=[],frame=0,saveTimer=0,msgTimer=0,quiet=false,locked=false,lastParagraph=-1;
const F=$('#front'),R=$('#reading'),D=$('#drawer'),P=$('#prefs'),Z=$('#zoom');
const pages=new ChapterPages($('#stage'),$('#flow'),{
 onResize:()=>{if(current&&!locked&&pages.active)reflow(position())},
 onTurn:delta=>turnPage(delta),
 onMenu:()=>zen(!quiet)
});
history.scrollRestoration='manual';
function toast(t){
 const a=$('#toast');
 clearTimeout(msgTimer);a.hidden=false;a.textContent=t;
 msgTimer=setTimeout(()=>a.hidden=true,2200);
}
function highlighting(s,q){
 if(!q) return safeText(s);
 return s.split(q).map(safeText).join('<mark>'+safeText(q)+'</mark>');
}
function fixPara(a) {
 const arr=C[a.n-1].text;
 const i=clamp(a.p,0,arr.length-1);
 if(!a.snippet||arr[i].startsWith(a.snippet))return i;
 const located=arr.findIndex(t=>t.startsWith(a.snippet));
 return located<0?i:located;
}
function position(y,exact=false) {
 if(!current||!pars.length)return null;
 if(pages.active){
   const {p,ch}=pages.anchor();
   return {n:current,p,ch,snippet:C[current-1].text[p].slice(0,36),start:!pages.index&&!pages.saved};
 }
 const line=y??Math.max(96,innerHeight*.23);
 let lo=0,hi=pars.length-1;
 while(lo<hi){const m=(lo+hi)>>1;if(pars[m].getBoundingClientRect().bottom<line)lo=m+1;else hi=m}
 if(pars[lo].tagName!=='P')lo=Math.min(lo+1,pars.length-1);
 const rect=pars[lo].getBoundingClientRect();
 const ch=exact?pages.offsetAtLine(pars[lo],line):undefined;
 return {n:current,p:lo,ch,snippet:C[current-1].text[lo].slice(0,36),start:scrollY<=8,ratio:(line-rect.top)/Math.max(1,rect.height),line:line/innerHeight};
}
function goToPos(pos,instant=false) {
 if(!pos||!current||pos.n!==current)return;
 const i=fixPara(pos);
 if(pages.active){
   const len=pars[i].textContent.length;
   const ch=clamp(pos.ch??Math.floor((pos.ratio||0)*len),0,Math.max(0,len-1));
   pages.restore(i,ch,pos.start,pos.end);
   return;
 }
 if(pos.start){scrollTo(0,0);return}
 const a=(pos.ch!==undefined&&pages.charRange(pars[i],pos.ch)||pars[i]).getBoundingClientRect();
 const y=scrollY+a.top + (instant? a.height*(pos.ratio||0)-(pos.line||.2)*innerHeight :
   pos.ch!==undefined?a.height*.5-Math.max(96,innerHeight*.23):-Math.max(94,innerHeight*.19));
 scrollTo(0,Math.max(0,y));
}
function saveNow() {
 clearTimeout(saveTimer);
 if(current && !locked){last=position();if(last)keep('last',last)}
}
function updates(force=false) {
 if(!current)return;
 const pc=pages.active?(pages.count<=1?1:pages.index/(pages.count-1)):clamp(scrollY/Math.max(1,root.scrollHeight-innerHeight),0,1);
 const total=((C[current-1].before+pc*C[current-1].count)/book.count*100).toFixed(1)+'%';
 $('#fill').style.transform='scaleX('+pc+')';
 if(pages.active){
   const num=(pages.index+1)+' / '+pages.count;
   $('#leafTitle').textContent=pages.index?cname(current):'人齐了就走';
   $('#leafNumber').textContent='本章 '+num;
   const end=pages.last?$('#ending').textContent:'';
   $('#leafEnd').textContent=end;
   $('#leafCenter').classList.toggle('final',!!end);
   $('#leafProgress').textContent='全书 '+total;
   $('#seek').max=pages.count;$('#seek').value=pages.index+1;
   $('#seek').style.setProperty('--seek-fill',pc*100+'%');
   $('#seek').setAttribute('aria-valuetext','本章第 '+(pages.index+1)+' 页，共 '+pages.count+' 页');
   $('#pageLabel').textContent=nlabel(current)+' · '+num+' 页';
   $('#chapterBack').textContent=current===1?'扉页':'上一章';
   $('#chapterAhead').textContent=current===C.length?'回扉页':'下一章';
   $('#leafBack').disabled=current===1&&!pages.index;
   $('#leafAhead').disabled=current===C.length&&pages.last;
 }else $('#where').textContent=nlabel(current)+'　·　本章 '+Math.round(pc*100)+'%　·　全书 '+total;
 const pos=position();
 if(!pos)return;
 if(force||pos.p!==lastParagraph) {
  lastParagraph=pos.p;
  const marked=pages.active?bookmarkHere(pos.p)>=0:pars[pos.p].classList.contains('bookmarked');
  for(const b of [$('#pin'),$('#mark'),$('#leafMark'),$('#leafBookmark')]) {
   const l=marked?'移除此处书签':'在此处加书签';b.title=l;b.setAttribute('aria-label',l);
   b.setAttribute('aria-pressed',String(marked));b.classList.toggle('pinned',marked);
  }
  $('#add').innerHTML=icon('star')+(marked?'移除此处书签':'在此处加书签');
  $('#leafBookmark span').textContent=marked?'移除书签':'加书签';
 }
}
function refresh(){
 if(frame)return;
 frame=requestAnimationFrame(()=>{frame=0;updates();if(current&&!locked){clearTimeout(saveTimer);saveTimer=setTimeout(saveNow,140)}});
}
addEventListener('scroll',refresh,{passive:true});
addEventListener('resize',refresh);
addEventListener('pagehide',saveNow);
document.addEventListener('visibilitychange',()=>{if(document.hidden)saveNow()});
function decorate(silent=false){
 for(const p of pars)p.classList.remove('bookmarked');
 if(current)for(const n of notes)if(n.n===current)pars[fixPara(n)].classList.add('bookmarked');
 if(!silent)updates(true);
}
function entry(n,p=0,asNote=false,q='') {
 selectChapter(n,{n,p,start:!asNote&&!q},q);
}
function toc(node,drawer=false) {
 node.replaceChildren();
 const active=current||last?.n||0;
 const part=document.createDocumentFragment();
 for(const v of V) {
  const details=el('details');
  details.open=!drawer||(active>=v.from&&active<=v.to)||(!active&&v.from===1);
  const title=el('summary');
  title.innerHTML='<span>'+v.label+'</span><strong>'+safeText(v.name)+'</strong><small>'+(v.to-v.from+1)+' 章</small>'+icon('down');
  details.append(title);
  const list=el('div','list');
  for(let i=v.from;i<=v.to;i++) {
   const b=el('button','line');b.dataset.n=i;
   if(i===active){b.classList.add('active');b.setAttribute('aria-current','true')}
   b.innerHTML='<b>'+String(i).padStart(2,'0')+'</b><span>'+safeText(C[i-1].name)+'</span>'+(notes.some(note=>note.n===i)?icon('star'):'');
   b.onclick=()=>{if(drawer&&current===i)D.close();else entry(i)};
   list.append(b);
  }
  details.append(list);part.append(details);
 }
 node.append(part);
 if(!drawer)syncFold();
}
function syncFold(){$('#fold').textContent=$$('#catalog details').some(d=>d.open)?'全部收起':'全部展开'}
$('#fold').onclick=()=>{const ds=$$('#catalog details'),open=!ds.some(d=>d.open);ds.forEach(d=>d.open=open);syncFold()};
$('#catalog').addEventListener('toggle',syncFold,true);
function front() {
 document.title='人齐了就走';
 $('#brand').textContent='棉州客运';$('#topTitle').textContent='';
 $('#fill').style.transform='scaleX(0)';
 const status=book.complete?'已完结':'连载中';
 $('#status').textContent=status;
 $('#num').textContent=C.length+' 章';
 $('#length').textContent=(book.count/10000).toFixed(1)+' 万字';
 $('#pitch').replaceChildren(...book.description.map(t=>el('p','',t)));
 $('#start span').textContent=last?'继续阅读':'开始阅读';
 $('#look').hidden=!!last;$('#resume').hidden=!last;
 if(last)$('#resume').textContent='上次读到 '+cname(last.n);
 $('#summary').textContent='共 '+V.length+' 卷 · '+C.length+' 章';
 $('#closing').textContent=book.complete?'全书完':'连载稿 · 更新至'+nlabel(C.length);
 toc($('#catalog'));
}
function zen(enable) {
 quiet=!!(enable&&current);
 body.classList.toggle('zen',quiet);
 $('#restore').hidden=!quiet;
 $('.top').inert=quiet;$('#rail').inert=quiet;
 $('#deck').inert=quiet;
}
let showGuide=false;
function hintPages(){
 if(!current||!pages.active||!showGuide||$('dialog[open]'))return;
 showGuide=false;
 toast('轻点两侧或滑动翻页，点中央打开菜单');
}
P.addEventListener('close',hintPages);
function setPageMode(on) {
 const changed=pages.active!==on;
 body.classList.toggle('paged',on);
 root.classList.toggle('paging',on);
 if(changed){
  showGuide=on&&!load('pagedHint',false);
  if(on)keep('pagedHint',true);
  zen(on);
 }
 if(!on)pages.reset();
}
function reflow(pos){
 if(!current)return;
 locked=true;
 setPageMode(prefs.layout==='pages');
 if(pages.active){
  scrollTo(0,0);
  pages.layout(pars);
 }
 goToPos(pos||{n:current,p:0,start:true},pos?.ch===undefined&&pos?.ratio!==undefined);
 locked=false;
 updates(true);
 saveNow();
 hintPages();
}
function jumpPage(index,animate=false){
 if(!current||!pages.active)return;
 pages.jump(index,animate);
 updates(true);
 saveNow();
}
function turnPage(delta,fromMenu=false){
 if(!current||!pages.active)return;
 showGuide=false;
 $('#toast').hidden=true;
 if(!fromMenu)zen(true);
 const index=pages.index+delta;
 if(index>=0&&index<pages.count){
  jumpPage(index,true);
  return;
 }
 const n=current+delta;
 if(!chaptersReady(n)){
  pages.paint(0,true);
  if(delta>0)zen(false);
  toast(delta<0?'已经是第一页':book.complete?'全书完，谢谢阅读！':'已读到最新一章');
  return;
 }
 selectChapter(n,{n,p:0,start:delta>0,end:delta<0});
}
function render(n,pos=null,q='') {
 clearTimeout(saveTimer);locked=true;
 const previous=current;
 current=n;lastParagraph=-1;
 F.hidden=!!n;R.hidden=!n;
 body.classList.toggle('read',!!n);
 if(!n){
  setPageMode(false);zen(false);pars=[];front();scrollTo(0,0);locked=false;return;
 }
 const c=C[n-1];
 document.title=cname(n)+'｜人齐了就走';
 $('#brand').textContent='人齐了就走';$('#topTitle').textContent=cname(n);
 $('#title').innerHTML=highlighting(c.name,q);
 $('#volume').textContent=vname(V[c.vol]);
 $('#chapN').textContent=nlabel(n);
 $('#size').textContent=c.count.toLocaleString('zh-CN')+' 字';
 $('#prev span').textContent=n===1?'扉页':'上一章';
 $('#next span').textContent=n===C.length?'回到扉页':'下一章';
 $('#ending').textContent=n===C.length?(book.complete?'全文完':'连载至此'):V[c.vol].to===n?vname(V[c.vol])+'　完':'';
 $('#ending').hidden=!$('#ending').textContent;
 pars=c.text.map((s,i)=>{
   const sep=s==='* * *',node=el(sep?'div':'p',sep?'divide':s.startsWith('【')?'flat':'');
   node.id='p'+i;node.dataset.i=i;
   if(sep){node.innerHTML=icon('wave');node.setAttribute('role','separator')}
   else if(q)node.innerHTML=highlighting(s,q);
   else node.textContent=s;
   return node;
 });
 $('article').replaceChildren(...pars);decorate(true);
 if(pos&&!pos.start&&!pos.end&&pos.ratio===undefined&&(!pos.snippet||q))pars[fixPara(pos)].classList.add('found');
 reflow(pos);
 if(pages.active)zen(true);
 if(previous!==n)$('#title').focus({preventScroll:true});
}
function selectChapter(n,pos=null,q='') {
 if(!chaptersReady(n)&&n!==0)return;
 for(const dialog of $$('dialog[open]'))dialog.close();
 saveNow();
 history.replaceState({n:current,pos:current?position():null,y:scrollY},'');
 history.pushState({n,pos},'',location.href.split('#')[0]+(n?'#c'+n:''));
 render(n,pos,q);
}
window.addEventListener('popstate',e=>{
 const st=e.state;
 if(!st){init();return}
 saveNow();
 const n=chaptersReady(st.n)?st.n:0;
 render(n,st.pos);
 if(!n)scrollTo(0,st.y||0);
});
$('#start').onclick=$('#resume').onclick=()=>last?selectChapter(last.n,last):entry(1);
$('#home').onclick=()=>current?selectChapter(0):scrollTo(0,0);
$('#look').onclick=()=>$('#contents').scrollIntoView({block:'start'});
$('#download').hidden=!/^https?:$/.test(location.protocol);
$('#edition-note').textContent=book.complete?'三种格式都包含全书。':'本次下载为连载版，收录第 1 至 '+C.length+' 章。';
$('#download').onclick=()=>$('#files').showModal();
$('#prev').onclick=()=>selectChapter(current-1);
$('#next').onclick=()=>selectChapter(current<C.length?current+1:0);
$('#chapterBack').onclick=$('#prev').onclick;
$('#chapterAhead').onclick=$('#next').onclick;
$('#leafBack').onclick=()=>turnPage(-1,true);
$('#leafAhead').onclick=()=>turnPage(1,true);
$('#leafHide').onclick=()=>zen(true);
$('#seek').oninput=e=>jumpPage(Number(e.target.value)-1);
$$('.goTop').forEach(b=>b.onclick=()=>scrollTo(0,0));
$('#enlarge').onclick=()=>{
 if(!$('#zoomClose img'))$('#zoomClose').append($('#enlarge img').cloneNode());
 Z.showModal()
};
$('#zoomClose').onclick=()=>Z.close();
$('#zen').onclick=()=>zen(true);
$('#restore').onclick=()=>zen(false);
let touchTime=0,lastY=0,pointer='';
$('article').addEventListener('pointerdown',e=>{pointer=e.pointerType;lastY=e.clientY;touchTime=Date.now()},{passive:true});
$('article').onclick=e=>{
 if(pages.active)return;
 if(Math.abs(e.clientY-lastY)<12&&Date.now()-touchTime<420&&!window.getSelection()?.toString())zen(!quiet)
};
$('article').ondblclick=e=>{
 if(pages.active||pointer==="touch")return;
 const p=e.target.closest('p');
 if(p){window.getSelection()?.removeAllRanges();pin(Number(p.dataset.i));zen(false)}
};
function bookmarkHere(p){
 return notes.findIndex(note=>note.n===current&&
   (pages.active?pages.pageOf(fixPara(note),note.ch||0)===pages.index:fixPara(note)===p));
}
function pin(i) {
 if(!current)return;
 const at=position();
 const p=typeof i==='number'?i:at.p;
 const old=bookmarkHere(p);
 if(old>=0)notes.splice(old,1);
 else notes.unshift({n:current,p,ch:pages.active?at.ch:0,snippet:C[current-1].text[p].slice(0,42)});
 keep('notes',notes);decorate();
 return storage?(old<0?'已添加书签':'已移除书签'):'书签仅在本次阅读中有效';
}
$('#leafMark').onclick=$('#leafBookmark').onclick=$('#pin').onclick=$('#mark').onclick=()=>toast(pin());
$('#add').onclick=()=>{pin();listNotes()};
function listNotes(){
 const box=$('#notesList');box.replaceChildren();
 $('#notes .tabhead span').textContent=notes.length+' 枚书签';
 $('#add').hidden=!current;
 if(!notes.length){box.append(el('p','empty','阅读时可点书签图标收藏当前段落。书签和进度保存在本机的浏览器中。'));return}
 notes.forEach((a,j)=>{
  let p=fixPara(a);
  const row=el('div','noteRow'),b=el('button','note'),d=el('button','trash');
  const t=C[a.n-1].text[p];
  b.append(el('b','',cname(a.n)),el('span','',short(a.ch>0&&a.ch<t.length?'…'+t.slice(a.ch):t,58)));
  b.onclick=()=>selectChapter(a.n,{...a,p,start:false});
  d.setAttribute('aria-label','移除书签');d.title='移除书签';d.innerHTML=icon('bin');
  d.onclick=()=>{notes.splice(j,1);keep('notes',notes);decorate();listNotes();if(!current)toc($('#catalog'))};
  row.append(b,d);box.append(row);
 });
}
let queryDelay;
function search(){
 const q=$('#query').value.trim(),box=$('#hits');box.replaceChildren();box.scrollTop=0;
 if(!q){box.append(el('p','empty','输入人名、地点或一句话，查找书里的段落。'));return}
 const found=[];
 C.forEach((c,i)=>{
   if(c.name.includes(q))found.push({n:i+1,p:0,s:c.name,title:true});
   c.text.forEach((s,j)=>{if(s.includes(q))found.push({n:i+1,p:j,s})});
 });
 box.append(el('p',found.length?'':'empty',found.length?'共找到 '+found.length+' 条结果':'没有匹配的章节或段落'));
 let from=0;
 function more(){
  $('#showmore')?.remove();
  for(const hit of found.slice(from,from+45)){
   const j=hit.s.indexOf(q),l=Math.max(0,j-27),r=Math.min(hit.s.length,j+q.length+42);
   const b=el('button','hit');
   const snippet=el('span');
   snippet.innerHTML=(l?'…':'')+highlighting(hit.s.slice(l,r),q)+(r<hit.s.length?'…':'');
   b.append(el('b','',cname(hit.n)),snippet);
   b.onclick=()=>selectChapter(hit.n,{n:hit.n,p:hit.p,ch:j,start:!!hit.title},q);
   box.append(b);
  }
  from+=45;
  if(from<found.length){const b=el('button','','显示更多');b.id='showmore';b.onclick=more;box.append(b)}
 }
 more();
}
$('#query').oninput=()=>{clearTimeout(queryDelay);queryDelay=setTimeout(search,135)};
function locate(){
 const b=$('#navtree .active')||$('#navtree .line');
 b.closest('details').open=true;
 const parent=$('#navtree');
 parent.scrollTop+=b.getBoundingClientRect().top-parent.getBoundingClientRect().top-parent.clientHeight*.33;
}
$('#locate').onclick=locate;
function drawer(tab){
 $$('#drawer section').forEach(s=>s.hidden=s.id!==tab);
 $$('#drawer [data-tab]').forEach(b=>b.setAttribute('aria-selected',String(tab===b.dataset.tab)));
 if(!D.open)D.showModal();
 if(tab==='toc'){
  $('#toc .tabhead span').textContent='全书 '+C.length+' 章';
  $('#locate').disabled=!current&&!last;
  toc($('#navtree'),true);
  if(current||last)requestAnimationFrame(locate);
 }
 if(tab==='find'){$('#query').focus();search()}
 if(tab==='notes')listNotes();
}
$$('[data-tab]').forEach(b=>b.onclick=()=>drawer(b.dataset.tab));
$$('.close').forEach(b=>b.onclick=()=>b.closest('dialog').close());
for(const d of $$('dialog')){
 d.onclick=e=>{if(e.target!==d)return;const r=d.getBoundingClientRect();if(e.clientX<r.left||e.clientX>r.right||e.clientY<r.top||e.clientY>r.bottom)d.close()};
}
const limits={font:[15,32],line:[1.45,2.65]};
function style(){
 root.dataset.palette=prefs.palette;
 root.style.setProperty('--rf','var(--'+prefs.face+')');
 root.style.setProperty('--fs',prefs.font+'px');
 root.style.setProperty('--lh',prefs.line);
 root.style.setProperty('--mw',prefs.width+'px');
 if(prefs.palette!=='dark')prefs.day=prefs.palette;
 const night=prefs.palette==='dark';
 $('#mode').title=night?'切换日间模式':'切换夜间模式';
 $('#mode').setAttribute('aria-label',$('#mode').title);
 $('#mode').innerHTML=icon(night?'sun':'moon');
 $('meta[name=theme-color]').content=getComputedStyle(root).getPropertyValue('--paper').trim();
 $('#fontVal').textContent=prefs.font;
 $('#lineVal').textContent=prefs.line.toFixed(2);
 $$('[data-layout]').forEach(b=>b.setAttribute('aria-pressed',String(b.dataset.layout===prefs.layout)));
 $('#turnTip').hidden=prefs.layout!=='pages';
 $$('.step button').forEach(b=>{
  const key=b.dataset.p,d=+b.dataset.d;
  b.disabled=prefs[key]===limits[key][+(d>0)];
 });
 for(const [scope,key] of Object.entries({palettes:'palette',fonts:'face',widths:'width'})){
  $$('#'+scope+' button').forEach(b=>{
    b.setAttribute('aria-pressed',String(b.dataset.v===String(prefs[key])));
    b.onclick=()=>adjust({[key]:key==='width'?Number(b.dataset.v):b.dataset.v});
  });
 }
}
function adjust(update){
 const p=position(undefined,update.layout==='pages');
 Object.assign(prefs,update);style();keep('prefs',prefs);
 if(current)reflow(p);
}
$$('[data-layout]').forEach(b=>b.onclick=()=>{
 if(b.dataset.layout!==prefs.layout)adjust({layout:b.dataset.layout});
});
$('#mode').onclick=()=>adjust({palette:prefs.palette==='dark'?prefs.day:'dark'});
$('#font').onclick=()=>{$('#justread').hidden=!current;P.showModal()};
$('#justread').onclick=()=>{P.close();zen(true)};
$('#reset').onclick=()=>adjust(defaults);
$$('.step button').forEach(b=>b.onclick=()=>{
 const key=b.dataset.p,value=parseFloat((prefs[key]+Number(b.dataset.d)).toFixed(2));
 adjust({[key]:clamp(value,...limits[key])})
});
document.addEventListener('keydown',e=>{
 if($('dialog[open]')||e.altKey||e.metaKey||e.ctrlKey||e.target.matches('input, textarea'))return;
 if(e.key==='/'){e.preventDefault();drawer('find');return}
 if(!current)return;
 if(e.key==='Escape')zen(false);
 if(pages.active) {
  const key=e.key;
  if(['ArrowLeft','PageUp','ArrowRight','PageDown','Home','End'].includes(key)||
     (key===' '&&!e.target.closest('button'))){
   e.preventDefault();
   if(key==='Home'||key==='End')jumpPage(key==='Home'?0:pages.count-1);
   else turnPage(['ArrowLeft','PageUp'].includes(key)||e.shiftKey?-1:1);
   return;
  }
 }
 if(e.key==='ArrowLeft'&&current>1)selectChapter(current-1);
 if(e.key==='ArrowRight'&&current<C.length)selectChapter(current+1);
 if(e.key==='b')toast(pin());
 if(e.key==='m')drawer('toc');
 if(e.key==='f')zen(!quiet);
});
function init(){
 style();
 const anchor=location.hash.match(/^#c(\d+)$/),a=anchor?Number(anchor[1]):0,n=chaptersReady(a)?a:0;
 render(n,n&&last?.n===n?last:null);
 history.replaceState({n,pos:position()},'');
}
init();
})();
