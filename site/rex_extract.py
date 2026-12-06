import json,re,sys
D=sys.argv[1]
p=json.load(open(D+'/pages.json'));groups=json.load(open(D+'/roster.json'))
def clean(s):
    s=re.sub(r'<ref[^>]*>.*?</ref>|<ref[^>]*/>','',s,flags=re.S)
    s=re.sub(r'\{\{(?:Buff|Nerf|Change|Bugfix|GameIcon|REXGameIcon|Clrl)\}\}','',s)
    s=re.sub(r'\[\[(?:File|Image):[^\]]*\]\]','',s)
    s=re.sub(r'\[\[(?:wikipedia:)?[^\]|]*\|([^\]]*)\]\]',r'\1',s)
    s=re.sub(r'\[\[:?(?:Category:)?([^\]]*)\]\]',r'\1',s)
    s=re.sub(r'\[https?://\S+ ([^\]]*)\]',r'\1',s);s=re.sub(r'\[https?://\S+\]','',s)
    s=re.sub(r"'{2,}",'',s);s=re.sub(r'<br\s*/?>',' / ',s);s=re.sub(r'<[^>]+>','',s)
    s=re.sub(r'\{\{[^{}]*\}\}','',s)
    return re.sub(r'\s+',' ',s).strip()
def tabs(v):
    parts=re.split(r'^\|-\|([^=\n|]+?)=\s*$',v,flags=re.M)
    if len(parts)<3: return {None:v}
    return {parts[i].strip():parts[i+1] for i in range(1,len(parts),2)}
def tmpl(v,name):
    m=re.search(r'\{\{'+name+r'\s*\n',v)
    if not m: return {}
    i=m.end();depth=1;j=i
    while j<len(v) and depth:
        if v.startswith('{{',j): depth+=1;j+=2
        elif v.startswith('}}',j): depth-=1;j+=2
        else: j+=1
    body=v[i:j-2];out={};key=None
    for line in body.split('\n'):
        mm=re.match(r'^\|\s*(\w+)\s*=(.*)$',line)
        if mm: key=mm.group(1);out[key]=mm.group(2)
        elif key: out[key]+='\n'+line
    return out
def history(v):
    res={}
    for era,pat in [('remix',r"===\s*''PMEX REMIX''\s*==="),('rex',r"===\s*''REX''\s*===")]:
        m=re.search(pat,v)
        if not m: continue
        rest=v[m.end():]
        e=re.search(r'^==[^=]|^===\s*\'\'(?:PMEX|REX)|^\|-\|',rest,re.M)
        body=rest[:e.start()] if e else rest
        vers=[];cur=None;grp=None
        for line in body.split('\n'):
            vh=re.match(r"^\s*(?:'''\s*)?\{\{(?:REX)?GameIcon\}\}\s*'*(.*?)'*\s*$",line)
            if vh:
                cur={'v':clean(vh.group(1)),'g':[]};vers.append(cur);grp=None;continue
            b=re.match(r'^(\*+)\s*(.*)$',line)
            if not b or cur is None: continue
            d=len(b.group(1));txt=b.group(2)
            tag=next((t for t in ['Buff','Nerf','Change','Bugfix'] if '{{'+t+'}}' in txt),None)
            t=clean(txt)
            if not t: continue
            if d==1 and not tag:
                grp={'h':t,'i':[]};cur['g'].append(grp)
            else:
                if d==1 or grp is None: grp={'h':'','i':[]};cur['g'].append(grp)
                grp['i'].append([{'Buff':'b','Nerf':'n','Change':'c','Bugfix':'x'}.get(tag,'o'),t])
                if d==1: grp=None
        res[era]=vers
    return res
ALIAS={"Sword Ganondorf":"Ganondorf (Sword)"}
def merge_pre(h,v,seg):
    """Some multi-fighter pages (the Fighting Alloys) keep a shared Update History above the tabs; give it to every tab."""
    if seg is v: return h
    T=tabs(v);names={f['n'] for g in groups for f in g['f']}|set(ALIAS.values())
    pre=next((T[k] for k in T if k and k not in names and 'Update History' in T[k]),'')
    if not pre: return h
    ph=history(pre)
    for era,vers in ph.items():
        mine=h.setdefault(era,[])
        for pv in vers:
            m=next((x for x in mine if x['v']==pv['v']),None)
            if m is None: mine.append(pv)
            else: m['g']=pv['g']+m['g']
    order=lambda x:(0 if x['v'].startswith('REX 0') and '½' not in x['v'] else 1, 'Hotfix' in x['v'])
    if 'rex' in h: h['rex'].sort(key=order)
    return h
LBL=['Neutral attack','Forward tilt','Up tilt','Down tilt','Dash attack','Forward smash','Up smash','Down smash','Neutral aerial','Forward aerial','Back aerial','Up aerial','Down aerial','Grab','Pummel','Forward throw','Back throw','Up throw','Down throw','Floor attack','Edge attack','Neutral special','Side special','Up special','Down special','Final Smash']
def moves(v):
    i=v.find('== Moveset')
    if i<0: return []
    t=v[i:];j=t.find('|}');t=t[:j] if j>0 else t
    hdr=re.findall(r'^!(.*)$',t,re.M);dircol=len(hdr)>=5
    out=[];cur=None
    for row in t.split('\n|-')[1:]:
        cells=[re.sub(r'^\s*(?:(?:colspan|rowspan|style|class)="[^"]*"\s*)+\|','',c) for c in re.findall(r'^\|(?!-|\})(.*)$',row,re.M)]
        if not cells: continue
        lab=clean(cells[0])
        if lab in LBL:
            rest=cells[1:]
            if dircol and not re.search(r'colspan="2"',row.split('\n')[1] if len(row.split('\n'))>1 else ''): rest=rest[1:]
            name=clean(rest[0]) if rest else ''
            dmg=clean(rest[1]) if len(rest)>1 else ''
            cur={'a':lab,'n':name,'d':[dmg] if dmg else []};out.append(cur)
        elif cur is not None:
            for c in cells:
                c=clean(c)
                if re.search(r'\d',c) and len(c)<60 and c not in cur['d']: cur['d'].append(c)
    return [m for m in out if m['n'] or m['d']]
SP=['Neutral special','Side special','Up special','Down special','Final Smash']
def specials(v):
    out={}
    for s in SP:
        m=re.search(r'\|colspan="2"\|'+s+r'[^\n]*\n\|([^\n]*)',v)
        if m and clean(m.group(1)) not in ('','???','—'): out[s.split()[0].lower()]=clean(m.group(1))
    return out
def num(s):
    m=re.search(r'-?\d+(?:\.\d+)?',s or '');return float(m.group()) if m else None
fighters=[]
for g in groups:
    era=g['h'];lload='L-Load' in era
    for f in g['f']:
        n=f['n'];v=p.get(n,'')
        T=tabs(v);seg=T.get(n) or T.get(ALIAS.get(n,'')) or next((T[k] for k in T if k and (k.replace('-','')==n.replace('-','') or n.startswith(k))),None) or v
        if seg is v and len(T)>1:
            # e.g. Wario-Man page keyed by Wario: pick tab containing name= n
            seg=next((s for s in T.values() if re.search(r'\|\s*name\s*=\s*'+re.escape(n)+r'\s*\n',s)),v)
        ch=tmpl(seg,'Character');at=tmpl(seg,'Attributes')
        intro=re.search(r"'''"+re.escape(n.split(' (')[0])+r"'''[^\n]*",seg) or re.search(r"is a playable character[^\n]*",seg)
        it=clean(intro.group()) if intro else ''
        added=re.search(r'(?:added|introduced) in (?:the initial release of PMEX REMIX, )?(PMEX REMIX|REMIX|REX|Project M)?\s*([0-9][0-9.½a-z]*(?: Hotfix \d)?)',it)
        clone=re.search(r'(?:is a|semi-)?clone of ([A-Z][\w.&\' -]+?)(?:[.,]| and| with|$)',it)
        stats={}
        for k in ['weight','dashspeed','walkspeed','traction','gravity','fallspeed','jumpsquat','jumps','airspeed','airaccel']:
            if k in at and clean(at[k]): stats[k]=clean(at[k])
        games=[clean(x) for x in re.split(r'<br\s*/?>',ch.get('game','')) if clean(x)]
        fighters.append({'n':n,'era':era.split(' (')[0],'lload':lload,'parent':f['parent'],
          'uni':clean(ch.get('universe','')),'games':games,'final':clean(ch.get('final','')),
          'alts':[clean(x) for x in re.split(r'<br\s*/?>',ch.get('altcostume','')) if clean(x)],
          'added':((added.group(1) or '')+' '+added.group(2)).strip().rstrip('.') if added else '', 'clone':clone.group(1).strip() if clone else '',
          'plays':'Project+' if 'Project+' in it else '',
          'stats':stats,'sp':specials(seg),'mv':moves(seg),'hist':merge_pre(history(seg),v,seg),'wj':bool(re.search(r'can wall jump',seg)),
          'wc':bool(re.search(r'can wall cling',seg)),'cr':bool(re.search(r'can crawl',seg))})
json.dump(fighters,open(D+'/fighters.json','w'),ensure_ascii=False)
import collections
print(len(fighters),'uni empty',[f['n'] for f in fighters if not f['uni']])
print('no stats',sum(1 for f in fighters if not f['stats']),'no sp',sum(1 for f in fighters if not f['sp']))
print('rex notes',sum(len(i['i']) for f in fighters for v in f['hist'].get('rex',[]) for i in v['g']),'remix notes',sum(len(i['i']) for f in fighters for v in f['hist'].get('remix',[]) for i in v['g']))
print(collections.Counter(f['uni'] for f in fighters).most_common())
for n in ['Mario','Wario-Man','Red Alloy','Primid','Metal Mario','Chrom','Sandbag','Giga Bowser']:
    f=next(x for x in fighters if x['n']==n);print(n,f['uni'],f['final'],f['added'],f['clone'],f['stats'],f['sp'],[ (v['v'],sum(len(g['i']) for g in v['g'])) for v in f['hist'].get('rex',[])])
print(json.dumps(len(json.dumps(fighters,ensure_ascii=False))))
