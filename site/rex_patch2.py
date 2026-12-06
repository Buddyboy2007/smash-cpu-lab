"""rex_patch2: tracked REX results + True Tiers for every league. Apply on top of the live page (after rex_patch.py).
REX matches come from rex-tracker.service (127.0.0.1:8778/events) and are copied by Claude into the artifact db at
arena/state/rexq/<id>. The page aggregates them into RXREC (never into S.rec), readable by viewers.
Usage: python3 rex_patch2.py in.html out.html"""
import sys
s = open(sys.argv[1]).read()

def sub(old, new, n=1):
    global s
    c = s.count(old)
    assert c == n, (c, old[:80])
    s = s.replace(old, new)

assert 'rexqConnect' not in s, 'already patched'

JS = r"""/* tracked REX results: rex-tracker on the host PC reads finished REX matches out of Dolphin's memory, Claude copies them into arena/state/rexq. Aggregated here for everyone; never written into S.rec */
const RXREC={},rxq={n:0,last:0,ev:[]};
const rxRec=n=>RXREC[n]||{w:0,m:0};
const rxWL=n=>{const r=rxRec(n);return r.w+'–'+(r.m-r.w)};
function rexqConnect(ref){
 ref.collection('rexq').onSnapshot(snap=>{
  const ev=snap.docs.map(d=>d.data()).filter(e=>e&&typeof e.id==='string').sort((a,b)=>(a.t||0)-(b.t||0));
  for(const k in RXREC)delete RXREC[k];
  const ok=[];
  for(const e of ev){const W=(e.winners||[]).filter(n=>RXBY[n]),L=(e.losers||[]).filter(n=>RXBY[n]);if(!W.length||!L.length)continue;ok.push(e);
   for(const n of [...W,...L]){const r=RXREC[n]||(RXREC[n]={w:0,m:0});r.m++;if(W.includes(n))r.w++}}
  rxq.n=ok.length;rxq.last=ok.length?ok[ok.length-1].t||0:0;rxq.ev=ok;
  if(view==='Super Smash REX'||view==='Tier List')render();
 },()=>{});
}
/* True Tiers: results only. Win rate nudged toward 50% while games are few ((w+1)/(m+2)), cut with the Ranked bands; no results = F */
let tierTT=false;
const ttRate=(w,m)=>(w+1)/(m+2);
const ttBand=(w,m)=>{if(!m)return'F';const x=ttRate(w,m);for(const[t,L]of RT)if(x>=t)return L;return'D-'};
function ttRows(src,showLg){
 return src.map(o=>({...o,x:o.m?ttRate(o.w,o.m):-1})).sort((a,b)=>b.x-a.x||b.m-a.m||a.n.localeCompare(b.n))
  .map(o=>({n:o.n,rx:o.rx,t:ttBand(o.w,o.m),s:o.m?o.w+'–'+(o.m-o.w):'-',
   tip:(showLg?o.lg+', ':'')+(o.m?o.w+'–'+(o.m-o.w)+' record, '+Math.round(o.x*100)+'% adjusted win rate':'no results yet')}));
}
function trueTierRows(lg){
 const src=poolOf(lg).map(f=>{const r=rec(f.name);return {n:f.name,w:r.w,m:r.m,lg:PMNAMES.has(f.name)?'Project M':'Brawl Minus'}});
 if(lg==='all'){const seen=new Set(rxComboRows().map(o=>o.n));RXF.forEach(f=>{const r=rxRec(f.n);if(seen.has(f.n)||r.m)src.push({n:f.n,rx:1,w:r.w,m:r.m,lg:'Super Smash REX'})})}
 return ttRows(src,lg==='all');
}
const rxClock=t=>t?new Date(t).toLocaleString('en-US',{month:'short',day:'numeric',hour:'numeric',minute:'2-digit'}):'';
function rxResults(){
 const src=RXF.filter(f=>rxRec(f.n).m).map(f=>{const r=rxRec(f.n);return {n:f.n,rx:1,w:r.w,m:r.m}});
 const recent=rxq.ev.slice(-12).reverse();
 const sec=x=>{x=Math.round(x||0);return Math.floor(x/60)+':'+String(x%60).padStart(2,'0')};
 return [
  el('div',{className:'rx-prose'},el('p',{},rxq.n
   ?'Every REX match played on the Association\'s setup is recorded by itself and lands here ('+rxq.n+' so far). Fighters are ranked by win rate, nudged toward 50% while they have only a few games, and cut into the same S+ to D- bands as the Ranked tiers. Only fighters with at least one tracked match appear.'
   :'No tracked REX matches yet. Matches played on the Association\'s setup are recorded by themselves and show up here once they are copied in.')),
  src.length?bg8Board([el('i',{},'Super Smash REX'),' Results'],ttRows(src,false)):null,
  recent.length?[el('h3',{},'Latest matches'),el('ul',{className:'rx-notes'},recent.map(e=>el('li',{},
   (e.winners||[]).map((n,j)=>[j?', ':'',rxName(n)]),' beat ',(e.losers||[]).map((n,j)=>[j?', ':'',rxName(n)]),
   el('span',{className:'note'},'  '+[e.levels&&e.levels.length?e.levels.join(' vs '):'',e.secs?sec(e.secs):'',rxClock(e.t)].filter(Boolean).join(' · ')))))]:null];
}

"""

# 1. the helpers, ahead of LOCKED
sub("const LOCKED=/^(Add (win|loss)", JS + "const LOCKED=/^(Add (win|loss)")
# 2. everyone (viewers too) listens to rexq once the live records arrive
sub("live=true;if(_cw!==null){canWrite=_cw;_cw=null}tfConnect(ref);", "live=true;if(_cw!==null){canWrite=_cw;_cw=null}tfConnect(ref);rexqConnect(ref);")
# 3. REX tier list pages gain a Results board
sub("const RXTL={'Tier List':rxScreenList,'True Tiers':rxTrueTiers};", "const RXTL={'Tier List':rxScreenList,'True Tiers':rxTrueTiers,'Results':rxResults};")
# 4. REX profile shows the tracked record
sub("['Joined',f.a||'—'],", "['Joined',f.a||'—'],rxRec(f.n).m?['Record',rxWL(f.n)+' in tracked REX matches']:null,")
# 5. combined-board tooltip carries the record
sub("+', score '+x.toFixed(3)+' (tier-list placement)'}})};", "+', score '+x.toFixed(3)+' (tier-list placement)'+(rxRec(o.n).m?', '+rxWL(o.n)+' in tracked matches':'')}})};")
# 6. main Tier List: Tier List | True Tiers for PM, BM and Combined (REX has its own Tier List | True Tiers | Results row in the same spot)
OLD_REX = "if(tierLg==='rex')return [el('h2',{},'Tier List'),lgBtns,el('div',{className:'rex'},...rxTierList())];"
NEW_REX = OLD_REX + r"""
 const ttBtns=el('div',{className:'row',role:'group',ariaLabel:'Tier list type'},[['Tier List',false],['True Tiers',true]].map(([t,v])=>btn(t,()=>{tierTT=v},tierTT===v?'on':'')));
 if(tierTT){const lg={pm:'Project M',minus:'Brawl Minus',all:'Combined'}[tierLg];
  if(lg){const rows=trueTierRows(tierLg),played=rows.filter(o=>o.s!=='-').length;
   return [el('h2',{},'Tier List'),lgBtns,ttBtns,bg8Board([el('i',{},lg),' True Tiers'],rows),
    el('p',{className:'note'},'True Tiers rank by results alone ('+played+' of '+rows.length+' fighters have played). Each fighter\'s win rate is nudged toward 50% while they have only a few games, (wins + 1) ÷ (games + 2), then cut into the same S+ to D- bands as the Ranked tiers. Fighters with no results sit in F.'+(tierLg==='all'?' REX results come from tracked REX matches ('+rxq.n+' so far). The leagues still never fight each other.':'')+' Tap a fighter to open their profile.')];}}"""
sub(OLD_REX, NEW_REX)
sub("return [el('h2',{},'Tier List'),lgBtns,bg8Board([el('i',{},lg),' Tier List'],rows),", "return [el('h2',{},'Tier List'),lgBtns,ttBtns,bg8Board([el('i',{},lg),' Tier List'],rows),")
sub("return [el('h2',{},'Tier List'),lgBtns,bg8Board([el('i',{},'Combined'),' Tier List'],rows),", "return [el('h2',{},'Tier List'),lgBtns,ttBtns,bg8Board([el('i',{},'Combined'),' Tier List'],rows),")
sub("REX scores come from its tier-list placement alone and do not move with results, since REX matches are not tracked.",
    "REX scores come from its tier-list placement alone and do not move with results; tracked REX results show on True Tiers.")
# 7. REX Stats note no longer claims there are no results
sub("el('p',{className:'note'},'REX has no match results yet, so these boards rank the cast by the wiki\\'s attribute data. They show who is heaviest or fastest, not who is best.'),",
    "el('p',{className:'note'},'These boards rank the cast by the wiki\\'s attribute data. They show who is heaviest or fastest, not who is best'+(rxq.n?'; tracked results are on Tier List › Results.':'.')),")
open(sys.argv[2], 'w').write(s)
print('ok', len(s))
