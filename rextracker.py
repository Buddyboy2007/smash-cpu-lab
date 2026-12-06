"""Super Smash REX live fight tracker. Reads REX Dolphin memory only; never writes to the game.

Reuses pmtracker's Match/Player logic (REX runs the same Brawl main DOL, so the fighter
entries and owner struct are identical: +0x34 damage, +0x40 falls, +0x44 stocks left,
+0x48 + 4*slot KOs). Differences from P+:
  * memory comes through Dolphin's shm fd (mem.py with BBOT_TARGET=rex), and a game
    reboot replaces that file, so a frame clock stalled for 3 s on an old inode re-opens
  * kind ids are BrawlEx fighter ids, named from rex_kinds.json (built from the
    FighterConfig entries in sd.raw's rex_/pf/BrawlEx/ExConfigs.pac)
  * rex-l9.service lifts buffed Level 9 CPUs to level byte 127, which still counts as L9
Finished matches go to matches/rex-matches.jsonl; 127.0.0.1:8778 serves /live, /matches
and /events (game "rex") the same way pmtracker does on :8777.
"""
import json, os, sys, time
os.environ.setdefault('BBOT_TARGET', 'rex')
import pmtracker as pt
from mem import Emu
from state import fighters

HERE = os.path.dirname(os.path.abspath(__file__))
pt.KIND = {int(k, 16): v for k, v in json.load(open(os.path.join(HERE, 'rex_kinds.json'))).items()}
pt.LOG = os.path.join(pt.DATA, 'rex-matches.jsonl')
pt.PORT = 8778

def level_of(e, inp):
    ai = e.u32(inp + 0xc)
    if not pt.valid(ai) or e.u8(ai + 0x113) == 0x19: return 'Human'
    lv = e.u8(ai + 0x98)
    return 'L9' if lv == 100 or lv >= 101 else ('L8' if lv == 75 else f'lv{lv}')
pt.level_of = level_of

class RexMatch(pt.Match):
    def __init__(self, *a):
        super().__init__(*a); self.id = 'rex-' + self.id[3:]
    def finish(self):
        rec = super().finish(); rec['game'] = 'rex'; return rec
pt.Match = RexMatch

def stale(e):
    from mem import rex_shm
    try: return os.fstat(e.f.fileno()).st_ino != os.stat(rex_shm()[1]).st_ino
    except Exception: return True

def events():
    return [dict(id=m['id'], game='rex', winners=m['winners'], losers=m['losers'], t=m['t'], secs=m['secs'],
                 even=m['even'], levels=m['levels']) for m in pt.STATE['matches'] if m.get('result') == 'win']

class Handler(pt.Handler):
    def do_GET(self):
        if self.path.split('?')[0] == '/events':
            with pt.LOCK: body = dict(games=['rex'], events=events()[-300:])
            self.head(200, 'application/json'); self.wfile.write(json.dumps(body).encode()); return
        super().do_GET()
pt.Handler = Handler

def main():
    S, L = pt.STATE, pt.LOCK
    S['matches'] = pt.load(); pt.serve()
    print(f'rextracker: {len(S["matches"])} matches on file; serving http://127.0.0.1:{pt.PORT}/', flush=True)
    e = None; m = None; last = None; empty = 0; moved = time.time()
    while True:
        try:
            if e is None: e = Emu(); last = None; moved = time.time()
            v = e.u32(pt.FRAME)
            if v == last:
                if time.time() - moved > 3:
                    moved = time.time()
                    if stale(e): raise RuntimeError('shm file replaced (game rebooted)')
                time.sleep(0.002); continue
            last = v; moved = time.time()
            if m is None:
                fs = [f for f in fighters(e) if f['kind'] not in pt.SKIP_KINDS]
                if len(fs) >= 2 and all(0 < e.u32(f['owner'] + 0x44) < 100 for f in fs):
                    m = RexMatch(e, fs, v); empty = 0
                    print(f'rextracker: match {m.id}: ' + ' vs '.join(f'{p.name} ({p.level})' for p in m.p), flush=True)
                    with L: S['status'] = 'live'
                else:
                    with L: S['status'] = 'waiting'; S['live'] = None
                    time.sleep(0.05); continue
            alive = m.tick(e, v)
            empty = 0 if alive else empty + 1
            with L: S['live'] = m.live()
            if empty > 30:
                rec = m.finish(); m = None
                if rec['frames'] >= 300:
                    with open(pt.LOG, 'a') as fh: fh.write(json.dumps(rec) + '\n')
                    with L: S['matches'].append(rec)
                    print(f"rextracker: {rec['id']} {rec['result']}: " + (f"{', '.join(rec['winners'])} beat {', '.join(rec['losers'])}"
                          if rec['result'] == 'win' else 'no single winner') + f" ({rec['secs']}s)", flush=True)
                with L: S['live'] = None; S['status'] = 'waiting'
        except Exception as x:
            if m is not None: print(f'rextracker: reader reset mid-match ({type(x).__name__}: {x})', flush=True)
            with L: S['status'] = 'no game'; S['live'] = None
            e = None; m = None; time.sleep(2)

if __name__ == '__main__':
    main()
