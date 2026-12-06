import json,re,sys
D=sys.argv[1]
f=json.load(open(D+'/fighters.json'))
def n2(s): return [float(x) for x in re.findall(r'-?\d+(?:\.\d+)?',s or '')]
VN=lambda s:re.sub(r'\s+',' ',s.replace(':','')).strip()
out=[]
for x in f:
    a=x['added']
    if a.startswith('REMIX'): a='PMEX '+a
    if not a: a={'Project+ Fighters':'Project+','Project+ L-Loads':'Project+','REX 0 Fighters':'REX 0','REX 0 L-Loads':'REX 0','REX 0½ Fighters':'REX 0½','REX 0½ L-Loads':'REX 0½'}.get(x['era'],'')
    seen=set();mv=[]
    for m in x['mv']:
        k=(m['a'],m['n'])
        if k in seen: continue
        seen.add(k);mv.append([m['a'],m['n'],' / '.join(d for d in m['d'] if d not in('—','-','?'))])
    st=x['stats']
    def g(k,i=0):
        v=n2(st.get(k));return v[i] if len(v)>i else None
    S={'w':g('weight'),'id':g('dashspeed',0),'run':g('dashspeed',1),'walk':g('walkspeed'),'tr':g('traction'),'gr':g('gravity'),'fs':g('fallspeed',0),'ff':g('fallspeed',1),'js':g('jumpsquat'),'j':g('jumps')}
    S={k:(int(v) if v==int(v) else v) for k,v in S.items() if v is not None}
    rex=[{'v':VN(v['v']),'g':[[gg['h'],gg['i']] for gg in v['g'] if gg['i'] or gg['h']]} for v in x['hist'].get('rex',[])]
    rex=[v for v in rex if v['g']]
    rmx=[[VN(v['v']),sum(len(gg['i']) for gg in v['g'])] for v in x['hist'].get('remix',[])]
    out.append({'n':x['n'],'e':x['era'],'l':x['lload'],'p':x['parent'],'u':x['uni'],'gm':x['games'],'fs':x['final'] if x['final'] not in('N/A','None','') else '','a':a,'c':x['clone'],
      's':S,'mv':mv,'rex':rex,'rmx':[r for r in rmx if r[1]],'wj':x['wj'],'wc':x['wc'],'cr':x['cr']})
mus=json.load(open(D+'/music.json'))
imgs=sys.argv[2].split(',')
json.dump({'f':out,'mus':mus,'img':imgs},open(D+'/rexdata.json','w'),ensure_ascii=False,separators=(',',':'))
print(len(out),sorted({v['v'] for x in out for v in x['rex']}),len(json.dumps(out,ensure_ascii=False)))
print([x['n'] for x in out if x['p']][:30])
