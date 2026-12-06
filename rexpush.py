"""Stage finished REX matches for the Smash Bros Comp artifact (arena/state/rexq/<id>).
Scripts have no claude.ai auth, so Claude does the actual write with ArtifactData.
  python3 rexpush.py          -> writes one JSON per unpushed match to matches/rexq-out/, prints a batch spec
  python3 rexpush.py --done   -> marks everything currently staged as pushed and clears the folder"""
import json, os, sys, urllib.request
HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, 'matches', 'rexq-out'); SEEN = os.path.join(HERE, 'matches', 'rexq-pushed.json')
seen = set(json.load(open(SEEN))) if os.path.exists(SEEN) else set()
os.makedirs(OUT, exist_ok=True)
if '--done' in sys.argv:
    for f in os.listdir(OUT):
        seen.add(f[:-5]); os.remove(os.path.join(OUT, f))
    json.dump(sorted(seen), open(SEEN, 'w')); print(f'{len(seen)} pushed'); sys.exit()
ev = json.load(urllib.request.urlopen('http://127.0.0.1:8778/events', timeout=5))['events']
writes = []
for e in ev:
    if e['id'] in seen: continue
    p = os.path.join(OUT, e['id'] + '.json'); json.dump(e, open(p, 'w'))
    writes.append(dict(op='set', collection='arena/state/rexq', doc_id=e['id'], file_path=p))
print(json.dumps(writes[:50]))
