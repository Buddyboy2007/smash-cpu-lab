"""Build rexsite/index.html: the live Smash Bros Comp page plus the Super Smash REX view."""
import json, sys
base, out = sys.argv[1], sys.argv[2]
h = open(base).read()
css = open('rexsite/rex.css').read()
js = open('rexsite/rex.js').read()
data = json.dumps(json.load(open('rex/rexdata.json')), ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
def sub(old, new, count=1):
    global h
    assert h.count(old) == count, (old[:60], h.count(old))
    h = h.replace(old, new)
font = '<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Russo+One&family=Chakra+Petch:wght@400;600;700&display=swap">'
sub(font, font + '\n<style id="rex-css">\n' + css + '</style>')
sub('\n<script>\n', '\n<script id="rexdata" type="application/json">' + data + '</script>\n<script>\n')
sub('const LOCKED=', js + '\nconst LOCKED=')
sub("const n=e.alt||e.textContent.trim();\n  if(!byName(n))return;", "if(e.closest('.rex'))return;\n  const n=e.alt||e.textContent.trim();\n  if(!byName(n))return;")
sub("ready?(views[view]||", "ready||view==='Super Smash REX'?(views[view]||")
sub("Project M results arrive by themselves from the Project+ tracker.';", "Project M results arrive by themselves from the Project+ tracker. Plus a full reference for Super Smash REX.';")
sub("Project M and Brawl Minus are fan mods of Super Smash Bros. Brawl.", "Project M, Brawl Minus and Super Smash REX are fan mods of Super Smash Bros. Brawl. REX data comes from the PMEX REMIX Wiki on Miraheze.")
# REX sits in the Tier List league row as a fourth league and renders inline, rather than jumping to the REX view
sub("['all','Combined']].map(([k,t])=>btn(t,()=>tierLg=k,tierLg===k?'on':''))", "['all','Combined'],['rex','Super Smash REX']].map(([k,t])=>btn(t,()=>tierLg=k,tierLg===k?'on':''))", 2)
sub(" if(tierLg==='pm'||tierLg==='minus'){", " if(tierLg==='rex')return [el('h2',{},'Tier List'),lgBtns,el('div',{className:'rex'},...rxTierList())];\n if(tierLg==='pm'||tierLg==='minus'){")
# Combined board takes REX too: bg8Board learns rx rows (REX portrait, REX profile), and the Combined branch merges rxComboRows() by score
sub("onclick:()=>go(o.n)},PMNAMES.has(o.n)?pmPic(o.n):img(o.n))", "onclick:()=>o.rx?rxGo(o.n):go(o.n)},o.rx?rxPic(RXBY[o.n]):PMNAMES.has(o.n)?pmPic(o.n):img(o.n))")
sub("+', '+wl(o.f.name)+' record'}));", "+', '+wl(o.f.name)+' record',x:o.x}));\n  rows.push(...rxComboRows());rows.sort((a,b)=>(a.x??99)-(b.x??99)||a.n.localeCompare(b.n));")
sub("'Project M and Brawl Minus on one board ('+pool.length+' fighters). Both leagues use the same Brawl #8 style score (1 is the best, 40 the worst), so the board sorts them together. The two leagues still never fight each other.", "'Project M, Brawl Minus and Super Smash REX on one board ('+rows.length+' fighters). All three use the same Brawl #8 style score (1 is the best, 40 the worst), so the board sorts them together. REX scores come from its tier-list placement alone and do not move with results, since REX matches are not tracked. The leagues still never fight each other.")
open(out, 'w').write(h)
print(len(h))
