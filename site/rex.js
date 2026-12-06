/* ===== Super Smash REX. A read-only reference, built from the PMEX REMIX Wiki on Miraheze (Dec 2026).
   REX isn't tracked by the game link, so there are no match records here; the tier lists were placed by hand, the stat boards and portraits come from the wiki. ===== */
const RX=JSON.parse($('rexdata').textContent),RXF=RX.f,RXBY=Object.fromEntries(RXF.map(f=>[f.n,f])),RXIMG=new Set(RX.img);
const RXWIKI='https://pmexremix.miraheze.org/wiki/';
const rxWiki=n=>RXWIKI+encodeURIComponent(n.replace(/ /g,'_'));
const RXERA={'Project+':['e-pp','Project+'],'PMEX REMIX':['e-rmx','PMEX REMIX'],'REX 0':['e-r0','REX 0'],'REX 0½':['e-rh','REX 0½']};
const rxEra=f=>f.e.replace(/ (Fighters|L-Loads)$/,'');
const rxHue=n=>{let h=0;for(const c of n)h=(h*31+c.charCodeAt(0))%360;return h};
const RXKIDS={};RXF.forEach(f=>{if(f.p)(RXKIDS[f.p]=RXKIDS[f.p]||[]).push(f.n)});
const rxPic=f=>{const s=SLUG(f.n),src=RXIMG.has('rex-'+s)?'img/rex-'+s+'.webp':RXIMG.has('pm-'+s)?'img/pm-'+s+'.webp':RXIMG.has(s+'-minus')?'img/'+s+'-minus.webp':null;
 if(src){const im=el('img',{src,alt:'',loading:'lazy',decoding:'async'});im.onerror=()=>im.replaceWith(rxMono(f));return im}
 return rxMono(f)};
const rxMono=f=>{const ini=f.n.replace(/\(.*?\)/g,'').replace(/[.&]/g,'').split(/[\s-]+/).filter(Boolean).map(w=>w[0]).join('').slice(0,3).toUpperCase();
 return el('div',{className:'rx-mono',ariaHidden:'true'},ini)};
const rxNotes=f=>f.rex.flatMap(v=>v.g.flatMap(([h,it])=>it.map(([t,x])=>({f:f.n,v:v.v,h,t,x}))));
const RXALLN=RXF.flatMap(rxNotes);
const RXTAG={b:'Buff',n:'Nerf',c:'Change',x:'Bugfix',o:'Note'};
const rxTag=t=>el('span',{className:'rx-chip t-'+t},RXTAG[t]);
const RXVERS=['REX 0','REX 0 Hotfix 1','REX 0½','REX 0½ Hotfix 1'];
const rxN=(n,w)=>n.toLocaleString()+' '+w+(n===1?'':'s');
const RXS=[['w','Weight',1],['run','Run speed',1],['id','Initial dash',1],['walk','Walk speed',1],['tr','Traction',1],['gr','Gravity',1],['fs','Fall speed',1],['ff','Fast-fall speed',1],['js','Jumpsquat',-1],['j','Jumps',1]];
const rxRankList=(k,ll)=>{const d=RXS.find(s=>s[0]===k)[2];return RXF.filter(f=>f.s[k]!=null&&(ll||!f.l)).sort((a,b)=>d*(b.s[k]-a.s[k])||a.n.localeCompare(b.n))};
const rxRank=(k,f)=>{const L=rxRankList(k,true),v=f.s[k];if(v==null)return null;const d=RXS.find(s=>s[0]===k)[2];return{r:1+L.filter(g=>d*(g.s[k]-v)>0).length,of:L.length}};
const rxMax=k=>Math.max(...RXF.map(f=>f.s[k]).filter(v=>v!=null));
const rxMin=k=>Math.min(...RXF.map(f=>f.s[k]).filter(v=>v!=null));
const rxFmt=v=>v==null?'—':String(+v.toFixed(4));
const rx={tab:'Overview',f:null,back:'Roster',era:'all',uni:'',q:'',stat:'w',ll:false,tl:'Tier List',tt:'Competitive',from:null,ver:'',tag:'',pf:'',pq:'',page:0};
/* rxGo also works from outside the REX view (the inline REX board on the main Tier List); rx.from remembers where to return to */
const rxGo=n=>{if(!RXBY[n])return;if(view!=='Super Smash REX'){rx.from=view;rx.back='Tier List';view='Super Smash REX'}else if(rx.tab!=='Fighter'){rx.from=null;rx.back=rx.tab}
 rx.f=n;rx.tab='Fighter';render();window.scrollTo(0,0)};
const rxName=n=>el('button',{type:'button',className:'rx-link',onclick:()=>rxGo(n)},n);
const rxEraChip=f=>{const [c,t]=RXERA[rxEra(f)]||['','?'];return el('span',{className:'rx-chip '+c},t+(f.l?' L-Load':''))};
const rxTile=f=>{const [c]=RXERA[rxEra(f)]||[''];return el('button',{type:'button',className:'rx-tile '+c,style:'--h:'+rxHue(f.n),onclick:()=>rxGo(f.n),ariaLabel:'Open '+f.n},
 el('i',{className:'rx-dot',ariaHidden:'true'}),f.l?el('span',{className:'rx-l',title:'L-Load'},'L'):null,rxPic(f),el('b',{},f.n),el('small',{},f.u||'—'))};

function rxOverview(){
 const main=RXF.filter(f=>!f.l),ll=RXF.filter(f=>f.l),byV=v=>RXALLN.filter(n=>n.v===v).length;
 const eraN=e=>main.filter(f=>rxEra(f)===e).length,news=v=>RXF.filter(f=>f.e===v+' Fighters').map(f=>f.n),newL=v=>RXF.filter(f=>f.e===v+' L-Loads').map(f=>f.n);
 const list=a=>a.map((n,i)=>[i?', ':'',rxName(n)]);
 const origin=[['Brawl and earlier',44,'var(--cyan)'],['Smash 4 (3DS / Wii U)',15,'var(--violet)'],['Ultimate',19,'var(--pink)'],['Never playable in Smash',55,'var(--lime)']];
 const eras=[['Project+','var(--cyan)'],['PMEX REMIX','var(--pink)'],['REX 0','var(--lime)'],['REX 0½','var(--gold)']];
 return [
  el('div',{className:'rx-kpis'},[[main.length,'fighters, not counting L-Loads'],[ll.length,'L-Loads (alternate versions on the L button)'],[RXALLN.length.toLocaleString(),'balance notes logged across REX patches'],['155k+','downloads, as of June 26, 2026']].map(([b,s])=>el('div',{className:'rx-kpi'},el('b',{},String(b)),el('span',{},s)))),
  el('div',{className:'rx-prose'},
   el('p',{},'Super Smash REX (just "REX") is a Brawl mod for the Wii by the REX Development Team. It is the spiritual successor to PMEX REMIX: it keeps every fighter from REMIX\'s last build, rebuilds or rebalances many of them, and adds newcomers on top. Under the hood it runs on Project+ 3.0.5 mechanics with the newer P+ Dolphin.'),
   el('p',{},'Every fighter page on this site is built from the PMEX REMIX Wiki: attributes, specials, damage values and each REX patch note. There are no match results for REX yet, because the game link only tracks Project+ and Brawl Minus. The Stats tab ranks the cast by measurable attributes instead.')),
  el('div',{className:'rx-cols'},
   el('div',{className:'rx-card'},el('h3',{},'Where the cast comes from'),
    el('div',{className:'rx-stack',role:'img',ariaLabel:origin.map(o=>o[0]+' '+o[1]).join(', ')},origin.map(([,n,c])=>el('i',{style:'--c:'+c+';--n:'+n}))),
    el('div',{className:'rx-legend'},origin.map(([t,n,c])=>el('span',{style:'--c:'+c},t+' · '+n))),
    el('p',{className:'rx-src'},'The wiki\'s count by first playable appearance. Its buckets add up to 133, not 130.')),
   el('div',{className:'rx-card'},el('h3',{},'Which build each fighter came from'),
    el('div',{className:'rx-stack',role:'img',ariaLabel:eras.map(e=>e[0]+' '+eraN(e[0])).join(', ')},eras.map(([e,c])=>el('i',{style:'--c:'+c+';--n:'+eraN(e)}))),
    el('div',{className:'rx-legend'},eras.map(([e,c])=>el('span',{style:'--c:'+c},e+' · '+eraN(e)))),
    el('p',{className:'rx-src'},'Project+ = the 42 base P+ fighters. PMEX REMIX = everyone carried over from REMIX. REX 0 and REX 0½ = new in REX.'))),
  el('h3',{},'Release history'),
  el('ol',{className:'rx-time'},
   el('li',{style:'--c:var(--pink)'},el('time',{},'February 18, 2024'),el('h4',{},'"The End Approaches..."'),el('p',{},'A teaser video closes the book on PMEX REMIX and announces REX as a fresh start.')),
   el('li',{style:'--c:var(--lime)'},el('time',{},'October 7, 2025'),el('h4',{},'REX 0'),el('p',{},'First release. New fighters: ',list(news('REX 0')),'. New L-Load: ',list(newL('REX 0')),'. ',rxN(byV('REX 0'),'balance note'),' across the cast.')),
   el('li',{style:'--c:var(--lime)'},el('time',{},'November 2, 2025'),el('h4',{},'REX 0 Hotfix 1'),el('p',{},rxN(byV('REX 0 Hotfix 1'),'balance note'),', mostly follow-ups to REX 0 reworks.')),
   el('li',{style:'--c:var(--gold)'},el('time',{},'April 30, 2026'),el('h4',{},'REX 0½'),el('p',{},'New fighters: ',list(news('REX 0½')),'. New L-Load: ',list(newL('REX 0½')),'. L-Loads now load with a single press of L while hovering, and you can fight against them too. The Fighting Alloys moved from costumes to L-Loads. ',rxN(byV('REX 0½'),'balance note'),'.')),
   el('li',{style:'--c:var(--gold)'},el('time',{},'June 6, 2026'),el('h4',{},'REX 0½ Hotfix 1'),el('p',{},rxN(byV('REX 0½ Hotfix 1'),'balance note'),'. This is the current build.'))),
  el('div',{className:'rx-card'},el('h3',{},'How L-Loads work'),
   el('p',{style:'margin:0;line-height:1.5'},'Some fighters have a second version on the same slot. Hover them on the character select screen and press L: the version you get may be a power-up (Mario becomes Metal Mario, Sonic becomes Super Sonic), a different moveset (Roy with his Ultimate kit), or a boss (Giga Bowser). Boss L-Loads have yellow or purple portrait borders. The L-Loads tab lists all ',String(ll.length),'.')),
 ];
}

const RXCHG=[
 ['General',['ItemEX from P+Ex: characters and stages can ship custom items.','New items: Double Cherry, plus Melee\'s Screw Attack and Flipper. Item Mayhem is now an item setting instead of a mode.','A bigger items menu: more Assist Trophies, Pokémon, containers and drop speeds.','Random Stage Select you can edit by hand, with preferred stages for random picks.','Change your port colour with L, R or Z on the name tag of your portrait.','Costumes: up to 50 per fighter (REMIX allowed 15), using the 50cc system.','SDXC cards are supported.','The Training-mode Final Smash ball breaks on the first hit.','Runs on the new P+ Dolphin build.']],
 ['Gameplay',['Finishing Zoom: a coloured close-up on game-ending blows.','Team battles always use the modern team glow. Brawl\'s team-colour costumes are gone.','Mechanics and behaviour match Project+ 3.0.5.']],
 ['Modes',['Final Smash Meter replaces Item Mayhem in Special Versus. You fill it by dealing and taking damage and lose it when KO\'d. A full meter gives you a Final Smash, which drains away if you don\'t use it.','Only one meter Final Smash can exist at a time: everyone else\'s meter freezes while one is held or active. Damage dealt during a meter Final Smash is halved.','Classic Mode draws random fighters from the whole cast and random stages. Horde battles are back: several light opponents instead of one with 10 stocks.','Subspace Emissary EX: works with EX fighters, has an expanded character select with some L-Loads, and lets you swap characters through the Code Menu. Custom hit sounds no longer play menu sounds against Subspace enemies.']],
 ['Menus & UI',['Damage shows one decimal place (for example 12.4%).','New menu and portrait fonts.','The CSS cursor wraps from one screen edge to the other.','Hold X or Y while changing costumes to scroll through the whole list.','Less lag on the character select: broken off-screen slots were removed.','New REX tracks for Results, Trophy Gallery, All-Star rest area and the menu. Music now changes when you go back to the character select.','An extra animated row on the character select for installing outside characters. Ports follow the P+ layout, so tags are easier to edit.','Recoloured Subspace character slots, and more trophy categories for the new trophies.']],
 ['Behind the scenes',['The costume swapper now runs when a character is requested, not only on the character select. Random picks no longer give gender-swapped characters the wrong voice.','Character portraits load from the SD card\'s result-screen portrait path instead of a separate copy.','New trophies in the Trophy Gallery.','A Code Menu toggle turns off the screen flash on hits.','Many codes updated to match the P+ 3.0 release.']],
];
function rxChanges(){
 return [el('p',{className:'note'},'What REX does differently from PMEX REMIX, condensed from the wiki\'s changelog.'),
  el('div',{className:'rx-cols'},RXCHG.map(([h,items])=>el('div',{className:'rx-card'},el('h3',{},h),el('ul',{},items.map(t=>el('li',{},t))))))];
}

function rxRoster(){
 const unis=[...new Set(RXF.map(f=>f.u))].sort((a,b)=>a.localeCompare(b));
 const out=el('div',{className:'rex',ariaLive:'polite'});
 const groups=[['Project+ Fighters','e-pp'],['Project+ L-Loads','e-pp'],['PMEX REMIX Fighters','e-rmx'],['PMEX REMIX L-Loads','e-rmx'],['REX 0 Fighters','e-r0'],['REX 0 L-Loads','e-r0'],['REX 0½ Fighters','e-rh'],['REX 0½ L-Loads','e-rh']];
 const paint=()=>{const q=rx.q.trim().toLowerCase();let shown=0;
  out.replaceChildren(...groups.map(([g,c])=>{
   const fs=RXF.filter(f=>f.e===g&&(rx.era==='all'||(rx.era==='L'?f.l:rx.era==='main'?!f.l:rxEra(f)===rx.era))&&(!rx.uni||f.u===rx.uni)&&(!q||(f.n+' '+f.u+' '+f.fs+' '+(f.p||'')+' '+f.mv.map(m=>m[1]).join(' ')).toLowerCase().includes(q)));
   shown+=fs.length;
   return fs.length?el('div',{className:'rx-group '+c},el('h3',{style:'--c:var(--c)'},g,el('small',{},fs.length+(fs.length===RXF.filter(f=>f.e===g).length?'':' of '+RXF.filter(f=>f.e===g).length))),el('div',{className:'rx-grid'},fs.map(rxTile))):null}).filter(Boolean),
   shown?null:el('p',{className:'note'},'No fighter matches that search. Try a universe, a special move name or a Final Smash.'))};
 const search=el('input',{type:'search',value:rx.q,placeholder:'Search fighters, moves, Final Smashes',ariaLabel:'Search the REX roster',oninput:e=>{rx.q=e.target.value;paint()}});
 const uni=el('select',{ariaLabel:'Universe',onchange:e=>{rx.uni=e.target.value;paint()}},el('option',{value:''},'Every universe'),unis.map(u=>el('option',{value:u,selected:u===rx.uni},u+' ('+RXF.filter(f=>f.u===u).length+')')));
 const eras=[['all','Everyone'],['main','Main roster'],['L','L-Loads'],['Project+','Project+'],['PMEX REMIX','REMIX'],['REX 0','REX 0'],['REX 0½','REX 0½']];
 const eb=el('div',{className:'row'},eras.map(([k,t])=>el('button',{type:'button',className:rx.era===k?'on':'',onclick:e=>{rx.era=k;eb.querySelectorAll('button').forEach(b=>b.classList.toggle('on',b===e.currentTarget));paint()}},t)));
 paint();
 return [el('div',{className:'rx-filters'},search,uni),eb,out];
}

function rxFighter(){
 const f=RXBY[rx.f]||RXF[0],i=RXF.indexOf(f),[ec]=RXERA[rxEra(f)]||[''],h=rxHue(f.n),kids=RXKIDS[f.n]||[];
 const pick=el('input',{type:'search',placeholder:'Jump to a fighter',ariaLabel:'Jump to a fighter',onchange:e=>{const v=RXF.find(g=>g.n.toLowerCase()===e.target.value.trim().toLowerCase());if(v)rxGo(v.n)}});
 const nav=el('div',{className:'rx-pager'},el('button',{type:'button',className:'go',onclick:()=>{rx.tab=rx.back||'Roster';if(rx.from){view=rx.from;rx.from=null}render()}},'← '+(rx.back||'Roster')),
  el('button',{type:'button',onclick:()=>rxGo(RXF[(i-1+RXF.length)%RXF.length].n)},'‹ '+RXF[(i-1+RXF.length)%RXF.length].n),
  el('button',{type:'button',onclick:()=>rxGo(RXF[(i+1)%RXF.length].n)},RXF[(i+1)%RXF.length].n+' ›'),(pick.setAttribute('list','rx-list'),pick),el('datalist',{id:'rx-list'},RXF.map(g=>el('option',{value:g.n}))));
 const notes=rxNotes(f),tc=t=>notes.filter(n=>n.t===t).length;
 const kv=[['Universe',f.u||'—'],['Debut',f.gm.length?f.gm.join(' · '):'—'],['Final Smash',f.fs||'—'],['Joined',f.a||'—'],f.c?['Built from',f.c]:null,
  f.p?['L-Load of',rxName(f.p)]:null,kids.length?['L-Loads',kids.map((n,j)=>[j?', ':'',rxName(n)])]:null].filter(Boolean);
 const traits=[f.wj&&'Wall jump',f.wc&&'Wall cling',f.cr&&'Crawl'].filter(Boolean);
 const bars=RXS.map(([k,t,d])=>{const v=f.s[k];if(v==null)return null;const r=rxRank(k,f),lo=rxMin(k),hi=rxMax(k),w=d>0?(v-lo*.9)/(hi-lo*.9):(hi-v+1)/(hi-lo+1);
  return el('div',{className:'rx-bar'},el('span',{},t),el('i',{style:'--w:'+Math.max(4,Math.round(w*100))+'%;--c:hsl('+h+' 100% 62%)'}),el('b',{},rxFmt(v),el('small',{},'  #'+r.r+'/'+r.of)))}).filter(Boolean);
 return [nav,
  el('div',{className:'rx-hero'},el('div',{className:'rx-pic',style:'--h:'+h},rxPic(f)),
   el('div',{className:'rx-who',style:'--h:'+h},el('h2',{},f.n),
    el('div',{className:'row'},el('span',{className:ec},rxEraChip(f)),traits.map(t=>el('span',{className:'rx-chip'},t)),notes.length?el('span',{className:'rx-chip t-o'},notes.length+' REX notes'):null),
    el('table',{className:'rx-kv'},el('tbody',{},kv.map(([k,v])=>el('tr',{},el('th',{},k),el('td',{},v))))),
    el('p',{},el('a',{href:rxWiki(f.n),target:'_blank',rel:'noopener'},'Full page on the PMEX REMIX Wiki ↗')))),
  el('div',{className:'rx-cols'},
   el('div',{className:'rx-card'},el('h3',{},'Attributes'),bars.length?el('div',{className:'rx-bars'},bars):el('p',{className:'note'},'The wiki hasn\'t filled in this fighter\'s attributes yet.'),
    bars.length?el('p',{className:'rx-src'},'#rank out of every REX fighter and L-Load with that stat. For jumpsquat, fewer frames ranks higher.'):null),
   el('div',{className:'rx-card'},el('h3',{},'REX balance changes'),notes.length?[
     el('div',{className:'rx-stack',role:'img',ariaLabel:'b n c x o'.split(' ').map(t=>RXTAG[t]+' '+tc(t)).join(', ')},'bncxo'.split('').map(t=>tc(t)?el('i',{className:'t-'+t,style:'--n:'+tc(t)}):null)),
     el('div',{className:'rx-legend'},'bncxo'.split('').map(t=>tc(t)?el('span',{className:'t-'+t},RXTAG[t]+' · '+tc(t)):null))]:el('p',{className:'note'},'No REX patch notes. This fighter plays as it did before REX.'),
    f.rmx.length?el('p',{className:'rx-src'},'Before REX: '+f.rmx.reduce((a,r)=>a+r[1],0)+' notes across '+f.rmx.length+' PMEX REMIX builds ('+f.rmx.map(r=>r[0]).join(', ')+').'):null)),
  f.mv.length?(()=>{const nm=f.mv.some(m=>m[1]);return [el('h3',{},'Moveset'),el('div',{className:'scroll'},el('table',{className:'rx-t'},el('thead',{},el('tr',{},el('th',{},'Input'),nm?el('th',{},'Name'):null,el('th',{},'Damage'))),
   el('tbody',{},f.mv.map(([a,n,d])=>el('tr',{},el('td',{},a),nm?el('td',{},n||el('span',{className:'note'},'—')):null,el('td',{},d||el('span',{className:'note'},'—')))))))]})():null,
  f.rex.length?[el('h3',{},'REX patch notes'),f.rex.map(v=>{const c=t=>v.g.reduce((a,g)=>a+g[1].filter(x=>x[0]===t).length,0);
   return el('div',{className:'rx-ver'},el('h4',{},v.v,'bncx'.split('').map(t=>c(t)?el('span',{className:'rx-chip t-'+t},c(t)+' '+RXTAG[t]+(c(t)>1&&t!=='x'?'s':t==='x'&&c(t)>1?'es':'')):null)),
    el('ul',{className:'rx-notes'},v.g.map(([hd,it])=>[hd?el('h5',{},hd):null,it.map(([t,x])=>el('li',{},rxTag(t),el('span',{},x)))])))})]:null,
  el('p',{className:'rx-src'},'Source: the ',el('a',{href:rxWiki(f.n),target:'_blank',rel:'noopener'},f.n),' page on the PMEX REMIX Wiki.')];
}

function rxLLoads(){
 const L=RXF.filter(f=>f.l);
 return [el('p',{className:'note'},L.length+' L-Loads. Each one lives on its parent\'s slot: hover the parent on the character select and press L.'),
  el('div',{className:'scroll'},el('table',{className:'rx-t'},el('thead',{},el('tr',{},['L-Load','Parent','Added','Universe','Final Smash','Weight','REX notes'].map((t,i)=>el('th',{className:i>4?'num':''},t)))),
   el('tbody',{},L.map(f=>el('tr',{},el('td',{},rxName(f.n)),el('td',{},f.p?rxName(f.p):'—'),el('td',{},rxEraChip(f)),el('td',{},f.u),el('td',{},f.fs||'—'),el('td',{className:'num'},rxFmt(f.s.w)),el('td',{className:'num'},String(rxNotes(f).length))))))),
  el('h3',{},'Fighters with L-Loads'),
  el('div',{className:'rx-grid'},Object.keys(RXKIDS).filter(n=>RXBY[n]).map(n=>el('div',{className:'rx-card'},el('b',{},rxName(n)),el('small',{className:'note'},RXKIDS[n].map((k,j)=>[j?', ':'',rxName(k)])))))];
}

function rxStats(){
 const [k,t,d]=RXS.find(s=>s[0]===rx.stat),L=rxRankList(k,rx.ll),lo=rxMin(k),hi=rxMax(k),miss=RXF.filter(f=>f.s[k]==null&&(rx.ll||!f.l)).length;
 const top=(key,dir,label)=>{const R=RXF.filter(f=>!f.l&&f.s[key]!=null).sort((a,b)=>dir*(b.s[key]-a.s[key])).slice(0,5);
  return el('div',{className:'rx-card'},el('h3',{},label),el('ol',{style:'margin:0;padding-left:20px;display:flex;flex-direction:column;gap:3px'},R.map(f=>el('li',{},rxName(f.n),el('span',{className:'note'},'  '+rxFmt(f.s[key]))))))};
 return [
  el('p',{className:'note'},'REX has no match results yet, so these boards rank the cast by the wiki\'s attribute data. They show who is heaviest or fastest, not who is best.'),
  el('div',{className:'rx-cols'},top('w',1,'Heaviest'),top('w',-1,'Lightest'),top('run',1,'Fastest run'),top('fs',1,'Fastest fallers'),top('fs',-1,'Floatiest'),top('js',-1,'Quickest jumpsquat')),
  el('h3',{},'Full board'),
  el('div',{className:'row'},RXS.map(([kk,tt])=>btn(tt,()=>{rx.stat=kk},rx.stat===kk?'on':'')),btn(rx.ll?'Hide L-Loads':'Include L-Loads',()=>{rx.ll=!rx.ll})),
  el('div',{className:'rx-bars'},L.map((f,i)=>{const v=f.s[k],w=d>0?(v-lo*.9)/(hi-lo*.9):(hi-v+1)/(hi-lo+1);
   return el('div',{className:'rx-bar'},el('span',{},el('b',{className:'note'},'#'+(1+L.filter(g=>d*(g.s[k]-v)>0).length)+' '),el('button',{type:'button',onclick:()=>rxGo(f.n)},f.n)),el('i',{style:'--w:'+Math.max(3,Math.round(w*100))+'%;--c:hsl('+rxHue(f.n)+' 100% 62%)'}),el('b',{},rxFmt(v)))})),
  miss?el('p',{className:'rx-src'},miss+' fighter'+(miss>1?'s have':' has')+' no '+t.toLowerCase()+' on the wiki yet.'):null];
}

function rxUniverses(){
 const unis=[...new Set(RXF.map(f=>f.u))].map(u=>[u,RXF.filter(f=>f.u===u)]).sort((a,b)=>b[1].length-a[1].length||a[0].localeCompare(b[0]));
 return [el('p',{className:'note'},unis.length+' universes. L-Loads count toward their own universe, which is usually the parent\'s.'),
  el('div',{className:'rx-uni'},unis.map(([u,fs])=>el('div',{className:'rx-card'},el('h3',{},u,el('b',{},String(fs.length))),
   el('div',{className:'rx-names'},fs.map(f=>el('span',{},rxName(f.n),f.l?el('small',{className:'note'},' (L)'):null))))))];
}

function rxPatches(){
 const cnt=(arr,t)=>arr.filter(n=>n.t===t).length;
 const rows=RXVERS.map(v=>{const a=RXALLN.filter(n=>n.v===v);return [v,a,new Set(a.map(n=>n.f)).size]});
 const most=RXF.map(f=>[f,rxNotes(f)]).filter(x=>x[1].length).sort((a,b)=>b[1].length-a[1].length).slice(0,15),mx=most.length?most[0][1].length:1;
 const box=el('div',{className:'rx-notesbox',style:'display:flex;flex-direction:column;gap:8px'});
 const PER=60;
 const paint=()=>{const q=rx.pq.trim().toLowerCase(),pf=rx.pf.trim().toLowerCase();
  const hit=RXALLN.filter(n=>(!rx.ver||n.v===rx.ver)&&(!rx.tag||n.t===rx.tag)&&(!pf||n.f.toLowerCase().includes(pf))&&(!q||(n.x+' '+n.h).toLowerCase().includes(q)));
  const pages=Math.max(1,Math.ceil(hit.length/PER));if(rx.page>=pages)rx.page=pages-1;const sl=hit.slice(rx.page*PER,rx.page*PER+PER);
  const pager=()=>el('div',{className:'rx-pager'},el('button',{type:'button',disabled:rx.page===0,onclick:()=>{rx.page--;paint()}},'‹ Previous'),el('span',{className:'note'},hit.length.toLocaleString()+' notes · page '+(rx.page+1)+' of '+pages),el('button',{type:'button',disabled:rx.page>=pages-1,onclick:()=>{rx.page++;paint()}},'Next ›'));
  box.replaceChildren(pager(),...sl.map(n=>el('div',{className:'rx-pnote t-'+n.t},el('div',{className:'row',style:'gap:6px'},rxTag(n.t),rxName(n.f),el('small',{},n.v+(n.h?' · '+n.h:''))),el('span',{},n.x))),hit.length>PER?pager():null)};
 const sel=(val,opts,set,label)=>el('select',{ariaLabel:label,onchange:e=>{set(e.target.value);rx.page=0;paint()}},opts.map(([v,t])=>el('option',{value:v,selected:v===val},t)));
 paint();
 return [
  el('div',{className:'scroll'},el('table',{className:'rx-t'},el('thead',{},el('tr',{},['Build','Buffs','Nerfs','Changes','Bugfixes','Other','Total','Fighters touched'].map((t,i)=>el('th',{className:i?'num':''},t)))),
   el('tbody',{},rows.map(([v,a,nf])=>el('tr',{},el('td',{},v),...'bncxo'.split('').map(t=>el('td',{className:'num'},String(cnt(a,t)))),el('td',{className:'num'},el('b',{},String(a.length))),el('td',{className:'num'},String(nf))))),
   el('tfoot',{},el('tr',{},el('td',{},el('b',{},'All REX')),...'bncxo'.split('').map(t=>el('td',{className:'num'},el('b',{},String(cnt(RXALLN,t))))),el('td',{className:'num'},el('b',{},String(RXALLN.length))),el('td',{className:'num'},el('b',{},String(new Set(RXALLN.map(n=>n.f)).size))))))),
  el('h3',{},'Most-changed fighters in REX'),
  el('div',{className:'rx-bars'},most.map(([f,a])=>el('div',{className:'rx-bar'},el('span',{},el('button',{type:'button',onclick:()=>rxGo(f.n)},f.n)),
   el('div',{className:'rx-stack',style:'height:12px;width:'+Math.max(4,Math.round(a.length/mx*100))+'%'},'bncxo'.split('').map(t=>cnt(a,t)?el('i',{className:'t-'+t,style:'--n:'+cnt(a,t)}):null)),el('b',{},String(a.length))))),
  el('div',{className:'rx-legend'},'bncxo'.split('').map(t=>el('span',{className:'t-'+t},RXTAG[t]))),
  el('h3',{},'Browse every note'),
  el('div',{className:'rx-filters'},
   sel(rx.ver,[['','Every build'],...RXVERS.map(v=>[v,v])],v=>rx.ver=v,'Build'),
   sel(rx.tag,[['','Every kind'],...'bncxo'.split('').map(t=>[t,RXTAG[t]+'s'])],v=>rx.tag=v,'Kind of change'),
   el('input',{type:'search',value:rx.pf,placeholder:'Fighter',ariaLabel:'Filter by fighter',style:'flex:0 1 160px',oninput:e=>{rx.pf=e.target.value;rx.page=0;paint()}}),
   el('input',{type:'search',value:rx.pq,placeholder:'Search note text, e.g. "down air"',ariaLabel:'Search note text',oninput:e=>{rx.pq=e.target.value;rx.page=0;paint()}})),
  box];
}

function rxMusic(){
 const links=[['Official site','https://www.rexbuild.site/'],['Downloads','https://www.rexbuild.site/downloads'],['X / Twitter','https://x.com/smash_rex'],['YouTube','https://www.youtube.com/@REXDevelopmentTeam'],['Discord server','https://www.discord.com/invite/vegZup9xVc'],['PMEX REMIX Wiki: Super Smash REX','https://pmexremix.miraheze.org/wiki/Super_Smash_REX'],['PMEX REMIX Wiki: L-Loads','https://pmexremix.miraheze.org/wiki/L-Load']];
 return [el('h3',{},'Main menu music'),el('p',{className:'note'},RX.mus.length+' tracks can play on the main menu.'),
  el('div',{className:'scroll'},el('table',{className:'rx-t'},el('thead',{},el('tr',{},el('th',{},'Track'),el('th',{},'Source and credits'),el('th',{},'Listen'))),
   el('tbody',{},RX.mus.map(([n,s,u])=>el('tr',{},el('td',{},el('b',{},n)),el('td',{},s),el('td',{},u?el('a',{href:u,target:'_blank',rel:'noopener'},'YouTube ↗'):el('span',{className:'note'},'—'))))))),
  el('h3',{},'Links'),el('ul',{style:'margin:0;padding-left:20px;display:flex;flex-direction:column;gap:4px'},links.map(([t,u])=>el('li',{},el('a',{href:u,target:'_blank',rel:'noopener'},t+' ↗')))),
  el('p',{className:'rx-src'},'This section was built from the PMEX REMIX Wiki in December 2026. Text is condensed in my own words; stats, move names, damage values and patch notes are as the wiki lists them. Check the wiki for its license and for anything added since.')];
}

/* Tier list, copied from the user's screenshot (Dec 2026), left to right, top to bottom. "?" marks the six S-tier
   portraits hidden under the browser's full-screen banner; those were inferred from the visible edges plus the
   only roster names missing from the picture, so check them against the source list. */
const RXTIER=[
 ['S',['Marth','Bomberman','Palutena','Mario?','Kumatora?','King K. Rool?','Geno?','Sephiroth?','Pyra?','Waluigi','Corrin','Link','Captain Falcon']],
 ['A',['Squirtle','Donkey Kong','Cloud','Wario','Pikachu','Banjo & Kazooie','Ganondorf','Diddy Kong','Toon Link','Dry Bowser','Bowser','Dark Samus',
  'Sora','Lucina','Roy (Ultimate)','Sans','Mewtwo','Falco (Ultimate)','Luigi','Zero Suit Samus','Joker','Falco','Elizabeth','Kirby',
  'Fierce Deity','Deathborn','Roy','Knuckles','Blood Falcon','Samus','Ridley','Lyn','Mr. Game & Watch','Blue Alloy','Yellow Alloy','Ness',
  'Fox','Nu-13','Bandana Dee','Young Link','Isabelle','Phantom Ganon','Jigglypuff','Lucina (Ultimate)','Metal Sonic','Zero Suit Samus (Ultimate)','Mythra','Squall',
  'Zero','Yu','King Dedede','Pichu','Ike','Dark Pit','Primid','Lucario','Vectorman','Lucas (Ultimate)','Blaziken','Big Boss',
  'Zack','Zelda','Daisy']],
 ['B',['Dragon King','Shulk','Master Chief','Knuckle Joe','Isaac','Terry','Incineroar','Black Shadow','Dr. Mario','Wolf','Chrom','Ivysaur',
  'Wolf (Ultimate)','Simon','Pac-Man','Dark Samus (Ultimate)','Dr. Luigi','Snake','Richter','Alucard','Shadow','Hero','Zeraora','Sceptile',
  'Shovel Knight','Sheik','Peach','Robin','Meta Knight','Red Alloy','Ryu','Kazuya','Mega Man X','Sol Badguy','R.O.B.','Sonic',
  'Rock','Ken','Silver','Little Mac','Toon Zelda','Charizard','Masked Man','Ninten','Yoshi','Ice Climbers','Louie','Olimar',
  'Sub-Zero','Sword Ganondorf']],
 ['C',['Black Knight','Pit','Tails','Green Alloy','Navarre','Lucas','Bayonetta','Toad','Chrom (Ultimate)','Sandbag','Suitless Samus','Metal Face',
  'Wii Fit Trainer','Sukapon','Alph']],
 ['D',[]],
 ['E',['Super Shadow','Super Sonic','Mega Charizard X','Wario-Man','Meta Knight (Brawl)','Giga Dry Bowser','Giga Bowser','Mega Lucario']],
 ['F',['Giant Donkey Kong','Mega Mewtwo Y','Big Jigglypuff']]];
const RXTC={S:['#4a2e22','#8a5a40'],A:['#463a20','#806a38'],B:['#34401a','#62782c'],C:['#1a3c3a','#2e7470'],D:['#1a1c48','#3a40a0'],E:['#3c2244','#6e4280'],F:['#36202e','#683c58']};
const RXERAS={'Project+':'P+','PMEX REMIX':'REMIX','REX 0':'REX 0','REX 0½':'REX ½'};
function rxBoard(title,blocks,cell,score){let rank=0;
 return el('div',{className:'bg8-wrap'},el('div',{className:'bg8-board'},el('div',{className:'bg8-title'},el('i',{},'Super Smash REX'),' '+title),
  el('div',{className:'bg8-grid'},blocks.map(({t,L,c})=>el('div',{className:'bg8',style:'--n:'+L.length+';--tc:'+c[0]+';--tb:'+c[1]},el('div',{className:'bg8-h'},t),
   ...L.map(()=>el('div',{className:'bg8-c bg8-r'},String(++rank))),...L.map(cell),...L.map(o=>el('div',{className:'bg8-c bg8-s'},score(o))))))));
}
const rxBlocks=(T,col)=>{const out=[];T.forEach(([t,L])=>{const rows=L.map(n=>({n:n.replace(/\?$/,''),g:n.endsWith('?')})).filter(o=>RXBY[o.n]);
 for(let i=0;i<rows.length;i+=12)out.push({t,c:col(t),L:rows.slice(i,i+12)})});return out};
const rxCell=tip=>o=>{const f=RXBY[o.n],b=el('button',{type:'button',className:'bg8-c bg8-p'+(o.g?' rx-guess':''),style:'--h:'+rxHue(f.n),title:tip(o,f),onclick:()=>rxGo(f.n)},rxPic(f));b.setAttribute('aria-label',f.n);return b};
function rxScreenList(){
 const blocks=rxBlocks(RXTIER,t=>RXTC[t]),rows=blocks.flatMap(b=>b.L),N=rows.length,placed=new Set(rows.map(o=>o.n));
 const sc=new Map(rows.map((o,i)=>[o.n,1+i*39/(N-1)]));
 const missing=RXF.filter(f=>!placed.has(f.n)),guess=rows.filter(o=>o.g).map(o=>o.n);
 const board=rxBoard('Tier List',blocks,rxCell((o,f)=>f.n+(f.l?' (L-Load)':'')+', score '+sc.get(f.n).toFixed(3)+', first in '+rxEra(f)+(o.g?'. Hidden in the screenshot, placed by elimination':'')),o=>sc.get(o.n).toFixed(3));
 const count=t=>(RXTIER.find(x=>x[0]===t)[1]).length;
 return [
  el('div',{className:'rx-prose'},el('p',{},'The REX tier list, laid out in the Brawl tier list #8 style used by the Project M and Brawl Minus boards. Rank runs left to right, top to bottom. Tap a fighter to open their profile.'),
   el('p',{},'The number under each fighter is a score on the same 1 to 40 scale as the Project M boards, where lower is better. The source picture gives an order but no numbers, so the score comes from placement alone: first place is 1.000, last is 40.000, and everyone between is spaced evenly. Two fighters a few places apart are close calls; it says nothing more than the order does.')),
  el('div',{className:'rx-legend'},['S','A','B','C','D','E','F'].map(t=>el('span',{style:'--c:'+RXTC[t][1]},t+' · '+count(t)))),
  board,
  el('div',{className:'rx-cols'},
   el('div',{className:'rx-card'},el('h3',{},'Reading the board'),el('ul',{},
    el('li',{},'D is empty on this list: nobody sits between C and the L-Load tiers.'),
    el('li',{},'E and F hold only L-Loads, the Mega, Super and Giga forms.'),
    el('li',{},'Hover or long-press a portrait for the exact score and the build the fighter first appeared in.'),
    el('li',{},'Fighters with a dashed frame ('+guess.join(', ')+') were hidden under a full-screen banner in the source picture. They were placed by elimination: they are the only roster names missing from the rest of the list.'))),
   el('div',{className:'rx-card'},el('h3',{},'Not on the list'),missing.length?el('div',{className:'rx-names'},missing.map(f=>rxName(f.n))):el('p',{},'Everyone is placed.'),
    el('p',{className:'note'},'Greninja and Mega Man joined in REX 0½, after this list was made.')))];
}
/* True Tiers: a second opinion pasted in by the user, one list for human play and one for Level 9 CPUs. Estimates, not measurements. */
const RXTT={
 'Competitive':[
  ['S+',['Lucario','Meta Knight','Fox','Wolf','Sheik','Marth']],
  ['S',['Captain Falcon','Diddy Kong','Wario','Sonic','Ike','Joker','Mythra','Zero Suit Samus','Donkey Kong','Falco']],
  ['A+',['Knuckles','Mewtwo','Snake','Mario','Lucas','Yoshi','Shadow','Zero','Cloud','Sephiroth','Pikachu','R.O.B.','Mr. Game & Watch']],
  ['A',['Kirby','Link','Shulk','Lucina','Roy','Chrom','Tails','Sceptile','Zeraora','Kazuya','Ryu','Ken','Terry','Sol Badguy','Bayonetta','Sora','Alucard','Charizard']],
  ['B+',['Ganondorf','Black Shadow','Blood Falcon','Ridley','Pyra','Ness','Squirtle','Ivysaur','Olimar','Masked Man','Geno','Dark Samus','Pichu','Metal Sonic','Blaziken']],
  ['B',['Dr. Mario','Dr. Luigi','Samus','Bowser','Dry Bowser','King K. Rool','Ice Climbers','Pit','Dark Pit','Palutena','Toon Link','Young Link','Peach','Daisy','Simon','Richter','Banjo & Kazooie','Pac-Man','Corrin','Robin','Incineroar','Phantom Ganon']],
  ['C',['Little Mac','Jigglypuff','King Dedede','Zelda','Luigi','Wii Fit Trainer','Isabelle']]],
 'Level 9 CPU':[
  ['S+',['Zelda','Samus','Squirtle','Luigi','Fox','Geno']],
  ['S',['Roy','Mario','Peach','Olimar','Mr. Game & Watch','King Dedede','Ganondorf','Dr. Mario','Metal Sonic']],
  ['A+',['Ivysaur','Link','Lucario','Wolf','Ike','Meta Knight','Marth','Black Shadow','Zero','Sephiroth','Dark Samus','Bowser','Ridley']],
  ['A',['Captain Falcon','Falco','Snake','Charizard','Mewtwo','R.O.B.','Phantom Ganon','Blood Falcon','King K. Rool','Cloud','Shadow','Knuckles','Kazuya','Dry Bowser','Simon','Richter']],
  ['B',['Donkey Kong','Wario','Diddy Kong','Kirby','Ness','Lucas','Sonic','Pikachu','Pit','Dark Pit','Shulk','Little Mac','Terry','Ryu','Ken','Joker','Lucina','Chrom','Pyra','Mythra','Sceptile','Incineroar']],
  ['C',['Jigglypuff','Pichu','Ice Climbers','Bayonetta','Isabelle','Wii Fit Trainer','Robin']]]};
const RXTTC={'S+':BG8.SS,S:BG8.S,'A+':BG8['A+'],A:BG8['A-'],'B+':BG8.B,B:BG8['C+'],C:BG8.C};
const RXTOP={Lucario:99,'Meta Knight':98,Fox:97,Wolf:96,Sheik:95,Marth:94,'Captain Falcon':93,'Diddy Kong':92,Wario:91,Sonic:90};
const RXPMCPU=['Zelda','Samus','Squirtle','Luigi','Fox','Geno','Roy','Mario','Peach','Olimar','Mr. Game & Watch','King Dedede','Ganondorf','Dr. Mario','Ivysaur','Metal Sonic','Link','Lucario'];
const RXGANON=[['Kill power',10],['Punish',9],['Combo',8],['Edgeguarding',8],['Neutral',6],['Mobility',5],['Recovery',5]];
function rxTrueTiers(){
 const k=rx.tt,cpu=k==='Level 9 CPU',T=RXTT[k],blocks=rxBlocks(T,t=>RXTTC[t]),on=new Set(blocks.flatMap(b=>b.L.map(o=>o.n)));
 const tierOf=n=>(T.find(([,L])=>L.includes(n))||['—'])[0];
 const score=cpu?o=>{const i=RXPMCPU.indexOf(o.n);return i<0?'—':'PM #'+(i+1)}:o=>RXTOP[o.n]!=null?String(RXTOP[o.n]):'—';
 const tip=(o,f)=>f.n+', '+tierOf(f.n)+(cpu?(RXPMCPU.includes(f.n)?', #'+(RXPMCPU.indexOf(f.n)+1)+' on the Project M CPU baseline':''):(RXTOP[f.n]!=null?', score '+RXTOP[f.n]+' of 100':''));
 const out=RXF.filter(f=>!f.l&&!on.has(f.n));
 const cnt=t=>(T.find(x=>x[0]===t)[1]).length;
 return [
  el('div',{className:'rx-prose'},el('p',{},cpu
   ?'How each fighter does when a Level 9 CPU is playing it, not a person. CPU strength follows different rules: characters whose AI spaces and punishes cleanly rise, and technical characters a human would carry fall. The number under a fighter is their place on the older Project M CPU baseline, where they have one.'
   :'A second, independent opinion on REX for human play, in seven tiers from S+ down to C. The top ten carry a score out of 100. Those scores rank how strong each fighter is judged to be; they are not win rates.')),
  el('div',{className:'rx-filters',role:'group',ariaLabel:'True Tiers list'},Object.keys(RXTT).map(t=>btn(t==='Competitive'?'Human play':'Level 9 CPUs',()=>{rx.tt=t},rx.tt===t?'on':''))),
  el('div',{className:'rx-legend'},T.map(([t])=>el('span',{style:'--c:'+RXTTC[t][1]},t+' · '+cnt(t)))),
  rxBoard(cpu?'True Tiers · Level 9 CPU':'True Tiers · Competitive',blocks,rxCell(tip),score),
  el('div',{className:'rx-cols'},cpu?[
   el('div',{className:'rx-card'},el('h3',{},'Where the CPU list comes from'),
    el('p',{},'It starts from a Project M CPU ranking built with TrueSkill on matches between CPUs (SmashCPU, on ',el('a',{href:'https://braacket.com',target:'_blank',rel:'noopener'},'braacket.com'),'). REX fighters with no Project M history were slotted in by how their AI is expected to behave. Nothing here has been checked with simulated matches yet, so treat it as a starting point.'),
    el('p',{className:'note'},'Project M CPU baseline, best first (a Level 8 Zelda and a Mage Ganondorf entry are left out):'),
    el('ol',{className:'rx-ol'},RXPMCPU.map(n=>el('li',{},rxName(n))))),
   el('div',{className:'rx-card'},el('h3',{},'Best heavyweight CPUs'),
    el('ul',{},[['Ganondorf','S'],['King Dedede','S'],['Black Shadow','A+'],['Bowser','A+'],['Ridley','A+']].map(([n,t])=>el('li',{},rxName(n),' · '+t)))),
   el('div',{className:'rx-card'},el('h3',{},'Suggested CPU match settings'),
    el('ul',{},['Level 9 CPUs, turbo off','4 stocks, 8 minutes','Items off','Competitive legal stages','Best of 5 sets','Elo starting at 1500'].map(s=>el('li',{},s))))]
  :[
   el('div',{className:'rx-card'},el('h3',{},'Ganondorf, up close'),el('p',{},'Placed in B+, which is an estimate. Ratings out of 10:'),
    el('div',{className:'rx-bars'},RXGANON.map(([a,v])=>el('div',{className:'rx-bar',style:'--w:'+v*10+'%;--c:var(--pink)'},el('span',{},a),el('i',{}),el('b',{},String(v),el('small',{},' / 10'))))),
    el('p',{},'Project M movement, wavedashing above all, gives him the approach options his slow run lacks. His recovery is the weak point.'),
    el('p',{className:'note'},'The source also cites a Ganondorf player reaching Winners Finals at SocaSmash 163. That result has not been checked here.')),
   el('div',{className:'rx-card'},el('h3',{},'How this list was made'),el('ul',{},
    el('li',{},'Drawn from REX community tier lists, the official roster, the Project+ tier list and REX match footage.'),
    el('li',{},'Nobody is in D, E or F: the weakest fighters still land in C.'),
    el('li',{},'REX exclusives such as Deathborn, Nu-13, Vectorman, Black Knight and Master Chief are left unranked until they have been played more.')))],
   el('div',{className:'rx-card'},el('h3',{},'Not ranked here'),el('p',{className:'note'},rxN(out.length,'fighter')+' on the roster, L-Loads not counted.'),el('div',{className:'rx-names'},out.map(f=>rxName(f.n)))))];
}
const RXTL={'Tier List':rxScreenList,'True Tiers':rxTrueTiers};
function rxTierList(){
 return [el('div',{className:'rx-filters rx-sub',role:'group',ariaLabel:'Tier list pages'},Object.keys(RXTL).map(t=>btn(t,()=>{rx.tl=t},rx.tl===t?'on':''))),...(RXTL[rx.tl]||rxScreenList)()];
}

const RXTABS={'Overview':rxOverview,'Changes from REMIX':rxChanges,'Roster':rxRoster,'Tier List':rxTierList,'L-Loads':rxLLoads,'Stats':rxStats,'Universes':rxUniverses,'Patch Notes':rxPatches,'Music & Links':rxMusic};
views['Super Smash REX']=function(){
 const body=rx.tab==='Fighter'?rxFighter():(RXTABS[rx.tab]||rxOverview)();
 return el('div',{className:'rex'},
  el('div',{className:'rx-head'},el('h2',{},'Super Smash ',el('em',{},'REX')),el('span',{className:'note'},'Build REX 0½ Hotfix 1 · '+RXF.filter(f=>!f.l).length+' fighters · '+RXF.filter(f=>f.l).length+' L-Loads')),
  el('div',{className:'rx-tabs',role:'group',ariaLabel:'REX sections'},Object.keys(RXTABS).map(t=>btn(t,()=>{rx.tab=t},rx.tab===t||(rx.tab==='Fighter'&&rx.back===t)?'on':''))),
  body);
};
/* put REX right after Brawl Minus in the mode tabs */
(()=>{const ks=Object.keys(views),at=ks.indexOf('Brawl Minus');if(at<0)return;for(const k of ks.slice(at+1))if(k!=='Super Smash REX'){const v=views[k];delete views[k];views[k]=v}})();
/* REX rows for the main Combined tier board: tier-list placement score on the shared 1-40 scale, banded with pmBand like PM/BM.
   rx:1 tells bg8Board to use the REX portrait and open the REX profile, so names shared with PM/BM (Mario) never collide. */
const rxComboRows=()=>{const rows=rxBlocks(RXTIER,t=>RXTC[t]).flatMap(b=>b.L),N=rows.length;
 return rows.map((o,i)=>{const x=1+i*39/(N-1),f=RXBY[o.n];return {n:o.n,rx:1,x,t:pmBand(x),s:x.toFixed(3),tip:'Super Smash REX'+(f.l?' L-Load':'')+', score '+x.toFixed(3)+' (tier-list placement)'}})};
