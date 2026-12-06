"""Project M (P+) live fight tracker. Reads Dolphin memory only; never writes to the game.

Every match played in the P+ flatpak Dolphin is followed frame by frame and, when it
ends, appended to matches/pm-matches.jsonl. A local server on 127.0.0.1:8777 serves:
  /          the live stats page (pmstats.html): current match, tier list, competitive stats
  /live      the match in progress (JSON)
  /matches   every recorded match (JSON)
  /events    finished matches in the shape the Cory Fighting Association site imports
             (game "pm"), so its Project M league records, ranks and tiers them.

Memory map (P+ 3.x, found live):
  fighter entry (state.fighters): kind +0x30, owner +0x28, input +0x2c
  owner +0x34 f32 damage %, +0x40 falls, +0x44 stocks left,
        +0x48 + 4*slot  KOs this fighter scored on the fighter in that slot
  AI object (input +0xc): level byte +0x98 (100 = Level 9, 75 = Level 8), cpuType +0x113 (0x19 = human)
  hitboxes: accessor +0x28 ->+0x2c, slot k state byte +0x6b + k*0x90 (2 = active)
Kind numbers come from Source/ProjectM/Modifier/Physics.asm.

Who KO'd whom: a fall (victim's +0x40 rises) is matched with the KO slot that rises on
another fighter within a few frames; no rise means a self-destruct. Damage dealt: in a
1v1 the other fighter dealt it; with more fighters it goes to whoever had a hitbox out
in the last 4 frames (split if several), otherwise it is counted as unattributed
(items, stage hazards, some projectiles).
A match with more than one fighter still holding stocks at the end (quit from pause,
time-out or team battle) is saved as unfinished and never sent to the site."""
import json, os, struct, sys, threading, time
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from mem import Emu
from state import fighters

FRAME = 0x805b5014
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'matches'); os.makedirs(DATA, exist_ok=True)
LOG = os.path.join(DATA, 'pm-matches.jsonl')
PAGE = os.path.join(HERE, 'pmstats.html')
PORT = 8777

KIND = {0x00: 'Mario', 0x01: 'Donkey Kong', 0x02: 'Link', 0x03: 'Samus', 0x04: 'Yoshi', 0x05: 'Kirby',
        0x06: 'Fox', 0x07: 'Pikachu', 0x08: 'Luigi', 0x09: 'Captain Falcon', 0x0A: 'Ness', 0x0B: 'Bowser',
        0x0C: 'Peach', 0x0D: 'Zelda', 0x0E: 'Sheik', 0x0F: 'Ice Climbers', 0x11: 'Marth',
        0x12: 'Mr. Game & Watch', 0x13: 'Falco', 0x14: 'Ganondorf', 0x15: 'Wario', 0x16: 'Meta Knight',
        0x17: 'Pit', 0x18: 'Zero Suit Samus', 0x19: 'Olimar', 0x1A: 'Lucas', 0x1B: 'Diddy Kong',
        0x1D: 'Charizard', 0x1E: 'Squirtle', 0x1F: 'Ivysaur', 0x20: 'King Dedede', 0x21: 'Lucario',
        0x22: 'Ike', 0x23: 'R.O.B.', 0x25: 'Jigglypuff', 0x26: 'Mewtwo', 0x27: 'Roy', 0x29: 'Toon Link',
        0x2C: 'Wolf', 0x2D: 'Knuckles', 0x2E: 'Snake', 0x2F: 'Sonic'}
SKIP_KINDS = {0x10}          # Nana rides with Popo's entry
KO_WINDOW = 6                # frames between a fall and the killer's KO count rising
HIT_MEMORY = 4               # frames a hitbox counts as "out" for damage credit

def valid(a): return 0x80000000 <= a < 0x81800000 or 0x90000000 <= a < 0x94000000

def level_of(e, inp):
    ai = e.u32(inp + 0xc)
    if not valid(ai): return 'Human'
    if e.u8(ai + 0x113) == 0x19: return 'Human'
    lv = e.u8(ai + 0x98)
    return {100: 'L9', 75: 'L8'}.get(lv, f'lv{lv}')

def hitbox_out(e, fighter):
    try:
        arr = e.u32(e.u32(e.u32(fighter + 0x60) + 0x28) + 0x2c)
        return valid(arr) and any(e.u8(arr + 0x6b + k * 0x90) == 2 for k in range(4))
    except Exception:
        return False

class Player:
    def __init__(self, e, f, n):
        o = f['owner']
        self.entry = f['entry']; self.owner = o; self.slot = n
        self.kind = f['kind']; self.kinds = {}               # kind -> frames out (Pokemon Trainer swaps)
        self.level = level_of(e, f['input'])
        self.stocks0 = e.u32(o + 0x44); self.stocks = self.stocks0
        self.falls = e.u32(o + 0x40); self.ko_slots = [e.u32(o + 0x48 + 4 * j) for j in range(4)]
        self.dmg = e.f32(o + 0x34); self.last_dmg = self.dmg
        self.dt = self.dd = 0.0; self.hits_taken = self.hits_landed = 0
        self.kos = 0; self.sds = 0; self.ko_pct = []; self.fall_pct = []; self.killed_by = {}
        self.out_at = None; self.hit_frame = -99; self.gone = False
        self.by_kind = {}                                     # kind -> per-Pokemon counters

    @property
    def name(self): return KIND.get(self.kind, f'kind {self.kind:#x}')

    def k(self):
        return self.by_kind.setdefault(self.kind, dict(dd=0.0, dt=0.0, kos=0, falls=0, sds=0, hl=0, ht=0))

class Match:
    def __init__(self, e, fs, frame):
        self.id = time.strftime('pm-%Y%m%d-%H%M%S'); self.t0 = time.time(); self.f0 = frame; self.frame = frame
        self.p = [Player(e, f, i) for i, f in enumerate(fs)]
        # Joined mid-match (tracker restarted): take what the game already counted.
        self.late = any(p.falls or any(p.ko_slots) for p in self.p)
        for p in self.p:
            p.stocks0 = p.stocks + p.falls
            p.kos = sum(p.ko_slots)
        if len(self.p) == 2:
            a, b = self.p
            a.sds = max(0, a.falls - b.kos); b.sds = max(0, b.falls - a.kos)
        self.pending = []                                     # [frame, victim, pct] falls awaiting a killer
        self.rises = []                                       # [frame, killer, slot] KO counts awaiting a fall
        self.slot_of = {}                                     # KO slot -> victim, learned as KOs pair up
        self.unattributed = 0.0

    def live(self):
        return dict(id=self.id, secs=round(time.time() - self.t0), players=[dict(
            name=p.name, level=p.level, stocks=p.stocks, stocks0=p.stocks0, pct=round(max(p.dmg, 0), 1),
            kos=p.kos, falls=p.falls, sds=p.sds, dd=round(p.dd, 1), dt=round(p.dt, 1), out=p.out_at is not None)
            for p in self.p])

    def tick(self, e, frame):
        self.frame = frame
        by_entry = {f['entry']: f for f in fighters(e)}
        for p in self.p:
            f = by_entry.get(p.entry)
            if f is None or f['owner'] != p.owner:
                p.gone = True; continue
            if f['kind'] != p.kind and f['kind'] in KIND: p.kind = f['kind']
            p.kinds[p.kind] = p.kinds.get(p.kind, 0) + 1
            o = p.owner
            stocks = e.u32(o + 0x44); falls = e.u32(o + 0x40); dmg = e.f32(o + 0x34)
            if stocks > 99 or falls > 99: continue          # entry torn down mid-read
            if stocks > p.stocks:                            # stocks never rise in a match: a new one reused the entry
                p.gone = True; continue
            if hitbox_out(e, f['fighter']): p.hit_frame = frame
            if dmg > p.dmg + 0.5:
                p.dt += dmg - p.dmg; p.hits_taken += 1; p.k()['dt'] += dmg - p.dmg; p.k()['ht'] += 1
                p.pending_hit = dmg - p.dmg
            else:
                p.pending_hit = 0
            fell = falls > p.falls
            if fell:
                for _ in range(falls - p.falls):
                    p.fall_pct.append(round(p.last_dmg, 1)); p.k()['falls'] += 1
                    self.pending.append([frame, p, round(p.last_dmg, 1)])
                p.falls = falls
            for j in range(4):
                v = e.u32(o + 0x48 + 4 * j)
                if v > p.ko_slots[j] and v - p.ko_slots[j] < 10:
                    self.rises += [[frame, p, j] for _ in range(v - p.ko_slots[j])]
                p.ko_slots[j] = v
            if stocks == 0 and p.stocks > 0 and p.out_at is None: p.out_at = frame
            p.stocks = stocks
            p.last_dmg = 0.0 if fell else max(dmg, 0.0)        # % on the frame before a fall = % at death
            p.dmg = dmg
        # damage dealt
        alive = [p for p in self.p if not p.gone]
        for p in alive:
            d = getattr(p, 'pending_hit', 0)
            if not d: continue
            others = [q for q in self.p if q is not p]
            if len(self.p) == 2: src = others
            else: src = [q for q in others if not q.gone and frame - q.hit_frame <= HIT_MEMORY]
            if not src: self.unattributed += d; continue
            for q in src:
                q.dd += d / len(src); q.hits_landed += 1; q.k()['dd'] += d / len(src); q.k()['hl'] += 1
        # KO credit: pair each pending fall with a KO rise
        for r in list(self.rises):
            _, killer, slot = r
            cand = [x for x in self.pending if x[1] is not killer]
            known = [x for x in cand if self.slot_of.get(slot) is x[1]]
            if not cand:
                if frame - r[0] > KO_WINDOW: self.rises.remove(r)
                continue
            x = (known or cand)[0]; self.pending.remove(x); self.rises.remove(r); victim, pct = x[1], x[2]
            self.slot_of[slot] = victim
            killer.kos += 1; killer.k()['kos'] += 1; killer.ko_pct.append(pct)
            victim.killed_by[killer.name] = victim.killed_by.get(killer.name, 0) + 1
        for x in list(self.pending):
            if frame - x[0] > KO_WINDOW:
                self.pending.remove(x); x[1].sds += 1; x[1].k()['sds'] += 1
        return bool(alive)

    def finish(self):
        for x in self.pending: x[1].sds += 1; x[1].k()['sds'] += 1
        self.pending = []
        frames = self.frame - self.f0
        alive = [p for p in self.p if p.stocks > 0 and p.out_at is None]
        result = 'win' if len(alive) == 1 and len(self.p) >= 2 else 'unfinished'
        order = sorted(self.p, key=lambda p: (p.out_at is None, p.out_at or 0, p.stocks), reverse=True)
        place = {id(p): i + 1 for i, p in enumerate(order)}
        levels = {p.level for p in self.p}
        def names(p):                                       # every Pokemon that was out for 10%+ of the match
            tot = sum(p.kinds.values()) or 1
            return [KIND[k] for k, n in sorted(p.kinds.items(), key=lambda kv: -kv[1]) if k in KIND and n / tot >= 0.1] or [p.name]
        players = []
        for p in self.p:
            players.append(dict(name=p.name, names=names(p), level=p.level, place=place[id(p)],
                stocks0=p.stocks0, stocks=p.stocks, kos=p.kos, falls=p.falls, sds=p.sds,
                dd=round(p.dd, 1), dt=round(p.dt, 1), hl=p.hits_landed, ht=p.hits_taken,
                ko_pct=p.ko_pct, fall_pct=p.fall_pct, killed_by=p.killed_by,
                by_kind={KIND.get(k, hex(k)): {a: round(b, 1) for a, b in v.items()} for k, v in p.by_kind.items()}))
        rec = dict(id=self.id, game='pm', t=int(self.t0 * 1000), secs=round(frames / 60, 1), frames=frames,
                   result=result, even=len(levels) == 1, late=self.late, levels=sorted(levels), unattributed=round(self.unattributed, 1),
                   players=players)
        if result == 'win':
            w = alive[0]
            rec['winners'] = names(w)
            rec['losers'] = [n for p in self.p if p is not w for n in names(p)]
        return rec

STATE = dict(live=None, matches=[], status='starting')
LOCK = threading.Lock()

def load():
    out = []
    try:
        for line in open(LOG):
            try: out.append(json.loads(line))
            except ValueError: pass
    except FileNotFoundError: pass
    return out

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def head(self, code, ctype):
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.end_headers()
    def do_OPTIONS(self): self.head(204, 'text/plain')
    def do_GET(self):
        path = self.path.split('?')[0]
        with LOCK:
            if path == '/live': body = dict(status=STATE['status'], live=STATE['live'])
            elif path == '/matches': body = dict(matches=STATE['matches'])
            elif path == '/events':
                body = dict(games=['pm'], events=[dict(id=m['id'], game='pm', winners=m['winners'], losers=m['losers'], t=m['t'],
                                         secs=m['secs'], even=m['even'], levels=m['levels'], players=m['players'])
                                    for m in STATE['matches'] if m.get('result') == 'win'][-300:])
            elif path in ('/', '/index.html'):
                try: html = open(PAGE, 'rb').read()
                except OSError: html = b'pmstats.html missing'
                self.head(200, 'text/html; charset=utf-8'); self.wfile.write(html); return
            else:
                self.head(404, 'text/plain'); self.wfile.write(b'not found'); return
        self.head(200, 'application/json'); self.wfile.write(json.dumps(body).encode())

def serve():
    srv = ThreadingHTTPServer(('127.0.0.1', PORT), Handler)
    srv.daemon_threads = True
    threading.Thread(target=srv.serve_forever, daemon=True).start()

def main():
    STATE['matches'] = load()
    serve()
    print(f'pmtracker: {len(STATE["matches"])} matches on file; serving http://127.0.0.1:{PORT}/', flush=True)
    e = None; m = None; last = None; empty = 0
    while True:
        try:
            if e is None: e = Emu(); last = None
            v = e.u32(FRAME)
            if v == last: time.sleep(0.002); continue
            last = v
            if m is None:
                fs = [f for f in fighters(e) if f['kind'] not in SKIP_KINDS]
                if len(fs) >= 2 and all(0 < e.u32(f['owner'] + 0x44) < 100 for f in fs):
                    m = Match(e, fs, v); empty = 0
                    print(f'pmtracker: match {m.id}: ' + ' vs '.join(f'{p.name} ({p.level})' for p in m.p), flush=True)
                    with LOCK: STATE['status'] = 'live'
                else:
                    with LOCK: STATE['status'] = 'waiting'; STATE['live'] = None
                    time.sleep(0.05); continue
            any_alive = m.tick(e, v)
            empty = 0 if any_alive else empty + 1
            with LOCK: STATE['live'] = m.live()
            if empty > 30:
                rec = m.finish(); m = None
                if rec['frames'] >= 300:                     # ignore <5 s blips (menus, training resets)
                    with open(LOG, 'a') as fh: fh.write(json.dumps(rec) + '\n')
                    with LOCK: STATE['matches'].append(rec)
                    print(f"pmtracker: {rec['id']} {rec['result']}: " + (f"{', '.join(rec['winners'])} beat {', '.join(rec['losers'])}"
                          if rec['result'] == 'win' else 'no single winner') + f" ({rec['secs']}s)", flush=True)
                with LOCK: STATE['live'] = None; STATE['status'] = 'waiting'
        except Exception as x:
            if m is not None: print(f'pmtracker: reader reset mid-match ({type(x).__name__}: {x})', flush=True)
            with LOCK: STATE['status'] = 'no game'; STATE['live'] = None
            e = None; m = None; time.sleep(2)

if __name__ == '__main__':
    main()
