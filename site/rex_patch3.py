"""rex_patch3: Super Smash REX as a Random Battle roster. Winners picked here are display-only:
nothing goes into S.rec (REX records come only from tracked matches via rexq). Button labels avoid LOCKED
so viewers can use it. Usage: python3 rex_patch3.py in.html out.html"""
import sys
s = open(sys.argv[1]).read()
def sub(old, new, n=1):
    global s
    c = s.count(old); assert c == n, (c, old[:80]); s = s.replace(old, new)
assert 'rxBattle' not in s, 'already patched'

# 1. roster option + pool (REX names as {name}) + auto draws plain pairs for REX
sub("RLG=[['pm','Project M'],['minus','Brawl Minus']];\nconst rndPool=()=>rnd.lg==='mii'",
    "RLG=[['pm','Project M'],['minus','Brawl Minus'],['rex','Super Smash REX']];\nconst rndPool=()=>rnd.lg==='rex'?RXF.map(f=>({name:f.n})):rnd.lg==='mii'")
sub("function autoRoll(){\n const pool=rndPool();\n",
    "function autoRoll(){\n const pool=rndPool();\n if(rnd.lg==='rex'){rnd.p=draw(2,pool);rnd.win=null;rnd.autoC=-1;rnd.autoType='rex';return}\n")

# 2. the REX battle block
JS = r"""/* Random Battle with the REX roster: a show-only winner, never saved (REX records come from tracked matches) */
const rxTierOf=n=>{for(const[t,L]of RXTIER)if(L.some(x=>x.replace(/\?$/,'')===n))return t;return null};
function rxBattle(state){
 const pick=w=>{state.win=w};
 const side=(n,i)=>{const f=RXBY[n],t=rxTierOf(n),r=rxRec(n),won=state.win===n;
  return el('div',{className:'vs-side '+(i?'r':'l')+(state.win?(won?' win':' dim'):'')},
   el('div',{className:'vs-pic',style:'cursor:pointer',onclick:()=>rxGo(n)},rxPic(f)),
   el('div',{className:'vs-head'},el('h3',{className:'vs-name'},rxName(n))),
   el('div',{className:'row',style:'justify-content:center'},rxEraChip(f),t?el('span',{className:'vs-chip',style:'--k:'+(TC[t]||'var(--c)')},t+' tier'):null),
   el('div',{className:'vs-stats'},el('div',{className:'vrow'},el('span',{},'Tracked record'),el('b',{},r.m?rxWL(n):'No tracked matches')),
    f.a?el('div',{className:'vrow'},el('span',{},'Joined'),el('b',{},f.a)):null),
   state.win?(won?el('p',{className:'vs-flag'},'WINNER'):null):el('div',{className:'vfoot'},btn('Winner: '+n,()=>pick(n),'go')))};
 const two=state.p.length===2;
 return [state.win?el('p',{className:'champ'},state.win+' wins!'):el('p',{className:'note'},'Play the match, then press "Winner" under whoever won. This is just for show: Super Smash REX results are recorded by the tracker on the Association\'s setup, not from this page.'),
  two?el('div',{className:'vsx'},side(state.p[0],0),el('div',{className:'vs-mid','aria-hidden':'true'},el('div',{className:'slash'}),el('div',{className:'vs-badge'},'VS')),side(state.p[1],1))
   :el('div',{className:'grid'},state.p.map(n=>{const f=RXBY[n],won=state.win===n;return el('div',{className:'tile'+(won?' win':''),style:'--h:'+rxHue(n)},
    el('div',{style:'cursor:pointer',onclick:()=>rxGo(n)},rxPic(f)),rxName(n),el('small',{},(rxTierOf(n)?rxTierOf(n)+' tier · ':'')+(rxRec(n).m?rxWL(n)+' tracked':'no tracked matches')),
    state.win?null:btn('Winner',()=>pick(n),'go'))})),
  el('div',{className:'row'},state.win?btn('Play it again',()=>{state.win=null}):btn('Pick a random winner',()=>pick(state.p[Math.random()*state.p.length|0])))];
}

"""
sub("function battle(state){", JS + "function battle(state){")

# 3. view: REX note, REX battle block, REX auto text
sub("rnd.lg==='minus'||rnd.lg==='pm'?el('p',{className:'note'},'The '+(rnd.lg==='pm'?'Project M':'Brawl Minus')+' league: these fighters only meet each other, and results count toward that league\\'s rankings and tier list.'):null,",
    "rnd.lg==='minus'||rnd.lg==='pm'?el('p',{className:'note'},'The '+(rnd.lg==='pm'?'Project M':'Brawl Minus')+' league: these fighters only meet each other, and results count toward that league\\'s rankings and tier list.'):rnd.lg==='rex'?el('p',{className:'note'},'Super Smash REX: all '+RXF.length+' fighters, L-Loads included. They only meet each other, and winners picked here are not saved. REX records come from tracked matches.'):null,")
sub("rnd.auto?el('p',{className:'note'},'Auto is on: '+",
    "rnd.auto&&rnd.lg==='rex'?el('p',{className:'note'},'Auto is on: a random Super Smash REX pairing every 10 seconds. Press Auto again to stop.'):rnd.auto?el('p',{className:'note'},'Auto is on: '+")
sub("picks,rnd.p?battle(rnd):null,", "picks,rnd.p?(rnd.lg==='rex'?rxBattle(rnd):battle(rnd)):null,")
open(sys.argv[2], 'w').write(s); print('ok', len(s))
