"""Off-stage recovery pilot for Level 9 CPUs (driven from reflex.py, REX only).

Watched live, the native AI loses stocks off-stage in three ways: it air dodges
into helpless fall, it up-Bs from too low or too far, and it recovers the same
way every time (hit -> double jump at once -> up-B), so opponents read it.

While a Level 9 CPU is airborne off-stage, this takes its controls:
  * never air dodges and never pushes down (no fast-fall, no shield press)
  * steers toward the ledge it is going to (learned from real ledge grabs each
    match; stage edges learned from where fighters stand)
  * double jump when it is needed, up-B when the learned reach says it must,
    with a per-trip random offset so the timing is not the same every time
  * aerial only when it is safe: jump still left, enough height budget after it,
    opponent right next to it, not more often than every 25 frames
  * if an opponent is waiting at the ledge, sometimes goes high to the stage
    instead
It hands control back the moment it is over the stage, on the ledge or landed.

Per CPU kind it learns double-jump rise, up-B rise/drift, the up-B status id and
the number of mid-air jumps, saved in rex_recovery.json.
"""
import json, math, os, random, time

ATK, SPC, JMP = 1, 2, 4
JUMP_AIR, DEAD = 0xc, 0xbd
FREE = {0xb, 0xc, 0xd, 0xe, 0xf}
TUMBLE = 0x49
DAMAGE = set(range(0x42, 0x4b))
LEDGE = set(range(0x73, 0x7f))
CATCH = {0x73, 0x74}
SPECIAL = 0x112
HERE = os.path.dirname(os.path.abspath(__file__))
RECF = os.path.join(HERE, 'rex_recovery.json')
TRACE = os.path.join(HERE, 'rex_pilot_trace.log')
# AI stick x at ai+0x10: absolute or facing-relative? Never proven (the one P+ test
# held right while facing right). Fox Fire-Foxing to x=246 says absolute; Pilot.track
# votes on it from real drift and flips it if the fighter keeps accelerating the other way.
STICK = {'rel': False, 'ok': 0, 'wrong': 0}
AERIAL = 0x33
DEF = dict(aer_dy=25.0, jump_dy=25.0, upb_dy=45.0, upb_dx=30.0, jumps=1, upb=None)

def load_rec():
    try: r = json.load(open(RECF))
    except Exception: r = {}
    STICK['rel'] = bool(r.get('_stick_rel', False)); return r
def save_rec(r):
    r['_stick_rel'] = STICK['rel']
    try: json.dump(r, open(RECF, 'w'), indent=1, sort_keys=True)
    except Exception: pass

def grounded(e, mods): return e.u8(mods['situation'] + 0x2f) == 0
def airborne(e, mods): return e.u8(mods['situation'] + 0x2f) == 2

class Stage:
    """Edges, floor height at each edge and ledge-hang points, learned per match."""
    def __init__(self): self.reset()
    def reset(self):
        self.lo = self.hi = None; self.flo = {}; self.hang = {}
    def known(self): return self.lo is not None and self.hi - self.lo > 40
    def centre(self): return (self.lo + self.hi) / 2
    def observe(self, e, fs):
        for g in fs:
            m = g.get('mods')
            if not m: continue
            s = e.u32(m['status'] + 0x34); p = m['posture']
            x, y = e.f32(p + 0xc), e.f32(p + 0x10)
            if not (abs(x) < 170 and abs(y) < 200): continue
            if s in CATCH and self.known():
                self.hang[1 if x > self.centre() else -1] = (x, y); continue
            if s in LEDGE or s == DEAD or not grounded(e, m): continue
            if self.lo is None or x < self.lo: self.lo = x; self.flo[-1] = y
            if self.hi is None or x > self.hi: self.hi = x; self.flo[1] = y
    def edge(self, side):
        v = self.hi if side > 0 else self.lo
        if side in self.hang: v = max(v, self.hang[side][0] - side * 3, key=lambda a: a * side)
        return v
    def floor(self, side):
        if side in self.flo: return self.flo[side]
        return self.hang[side][1] + 10 if side in self.hang else 0.0
    def ledge(self, side):
        return self.hang.get(side) or (self.edge(side) + side * 3, self.floor(side) - 10)

class Pilot:
    def __init__(self, kind, stage, rec, stats):
        self.r = rec.setdefault(f'{kind:#x}', dict(DEF))
        for k, v in DEF.items(): self.r.setdefault(k, v)
        self.stage = stage; self.stats = stats
        self.prev = None; self.py = None; self.vy = 0.0; self.air = False
        self.jumps = 0; self.upb_used = False; self.fails = 0
        self.pend = None            # ('jump'|'upb', frames left) after our press
        self.mj = None              # jump measurement [start y, peak y, frames]
        self.mu = None              # up-B measurement [x0, y0, peak y, x at peak]
        self.trip = False; self.last_aer = 99; self.ma = None
        self.tgt = (0.0, 0.0); self.kind = kind; self.px = None; self.pvx = 0.0; self.cmd_ax = 0.0; self.calm = 0

    def learned(self): self.stats['recovery learned'] += 1

    def toward_stage(self, mx, my):
        """None while comfortably over the stage; else the stick x (absolute) that points back at it.
        Used to veto air dodges anywhere near or beyond the edge, not just on a full recovery trip."""
        st = self.stage
        if not (self.air and st.known()): return None
        side = 1 if mx > st.centre() else -1
        out_by = (mx - st.edge(side)) * side
        if out_by > -30 or my < st.floor(side) - 6: return -float(side)
        return None

    # ---- every frame, whoever is in control ----
    def track(self, ms, mx, my, air, hurt):
        r = self.r; prev = self.prev; self.prev = ms
        self.vy = 0.0 if self.py is None else my - self.py; self.py = my
        self.air = air; self.last_aer += 1
        vx = 0.0 if self.px is None else mx - self.px; self.px = mx
        self.calm = 0 if (hurt or ms in DAMAGE) else self.calm + 1
        # stick convention vote: free fall, no knockback left, we held the stick last frame
        if self.cmd_ax and ms in (0xd, 0xe, 0xf) and prev == ms and self.calm > 40:
            acc = vx - self.pvx
            if abs(acc) > 0.03:
                STICK['ok' if (acc > 0) == (self.cmd_ax > 0) else 'wrong'] += 1
                if STICK['wrong'] >= 12 and STICK['wrong'] > 3 * STICK['ok']:
                    STICK['rel'] = not STICK['rel']; STICK['ok'] = STICK['wrong'] = 0
                    self.stats['stick convention flipped'] += 1; self.learned()
        self.pvx = vx; self.cmd_ax = 0.0
        # death log: the last 60 frames of (status, x, y), written when this fighter dies mid-trip, so
        # savable deaths (helpless after a bad up-B, air dodge) can be told from knockback KOs
        h = self.hist = getattr(self, 'hist', []); h.append((ms, round(mx), round(my)))
        if len(h) > 60: del h[0]
        if ms == DEAD and prev != DEAD:
            path = []
            for q in h:
                if not path or path[-1][0] != q[0]: path.append(q)
            try:
                with open(TRACE, 'a') as t:
                    t.write(f"{time.strftime('%H:%M:%S')} {self.kind:#x} DEATH trip={int(self.trip)} path " +
                            ' '.join(f"{a:#x}@{b},{c}" for a, b, c in path[-14:]) + "\n")
            except OSError: pass
        if hurt: self.upb_used = False; self.mu = None
        # aerial commitment: how far this kind drops through a whole aerial (some dive or stall)
        if ms == AERIAL and prev != AERIAL: self.ma = [my, my]
        if self.ma:
            if ms in DAMAGE or hurt: self.ma = None
            elif ms == AERIAL and air: self.ma[1] = min(self.ma[1], my)
            else:
                d = self.ma[0] - self.ma[1]; self.ma = None
                if not air and d < r['aer_dy']: d = r['aer_dy']        # landed mid-aerial: lower bound only
                if d > r['aer_dy']: r['aer_dy'] = round(d, 2); self.learned()
                elif d > 0: r['aer_dy'] = round(0.9 * r['aer_dy'] + 0.1 * d, 2)
        if ms == DEAD:
            if self.trip: self.trip = False; self.stats['recovery died'] += 1
            self.mj = self.mu = self.pend = None; return
        if not air or ms in LEDGE:
            if self.mu: self.end_upb(mx, ok=True)
            if self.trip: self.trip = False; self.stats['recovery made it'] += 1
            self.jumps = 0; self.upb_used = False; self.fails = 0; self.pend = None; self.mj = None
            return
        # double jump: count it, measure its rise
        if ms == JUMP_AIR and prev != JUMP_AIR:
            self.jumps += 1
            if self.jumps > r['jumps']: r['jumps'] = self.jumps; self.learned()
            self.mj = [my, my, 0]
            if self.pend and self.pend[0] == 'jump': self.pend = None
        if self.mj:
            self.mj[1] = max(self.mj[1], my); self.mj[2] += 1
            if ms in DAMAGE: self.mj = None
            elif self.vy < 0 and self.mj[2] > 2:
                dy = self.mj[1] - self.mj[0]; self.mj = None
                if dy > 3: r['jump_dy'] = round(0.7 * r['jump_dy'] + 0.3 * dy, 2); self.learned()
        # up-B: learn its status from our own press, then catch the AI's too
        if ms >= SPECIAL and prev != ms and not self.mu:
            mine = self.pend and self.pend[0] == 'upb'
            if mine and r['upb'] != ms: r['upb'] = ms; self.learned()
            if mine or ms == r['upb']:
                self.pend = None; self.upb_used = True; self.mu = [mx, my, my, mx]
        if self.mu:
            if my > self.mu[2]: self.mu[2] = my; self.mu[3] = mx
            if ms in DAMAGE: self.mu = None
            elif ms == 0x10 or (ms < SPECIAL and ms not in FREE): self.end_upb(mx, ok=False)
        if self.pend:
            k, n = self.pend
            if n <= 1:
                self.pend = None; self.fails += 1
                if self.fails >= 2:
                    if k == 'jump': self.jumps = 99
                    else: self.upb_used = True
            else: self.pend = (k, n - 1)

    def end_upb(self, mx, ok):
        """ok = reached ledge/ground (lower bound on reach); else it ran to helpless (full reach)."""
        x0, y0, peak, px = self.mu; self.mu = None; r = self.r
        dy, dx = peak - y0, abs(px - x0)
        if dy < 5: return
        for key, v in (('upb_dy', dy), ('upb_dx', dx)):
            if v > r[key]: r[key] = round(v, 2)
            elif not ok: r[key] = round(0.85 * r[key] + 0.15 * v, 2)
        self.learned()

    # ---- decide; None = leave the CPU to the native AI ----
    def drive(self, ms, mx, my, opp):
        cmd = self._drive(ms, mx, my, opp)
        if cmd:
            if ms in (0xd, 0xe, 0xf): self.cmd_ax = cmd[1]
            try:
                if os.path.getsize(TRACE) > 8 << 20: os.replace(TRACE, TRACE + '.1')
            except OSError: pass
            with open(TRACE, 'a') as t:
                t.write(f"{time.strftime('%H:%M:%S')} {self.kind:#x} st {ms:#x} x {mx:.1f} y {my:.1f} vy {self.vy:.2f} "
                        f"tgt {self.tgt[0]:.1f},{self.tgt[1]:.1f} j {self.jumps}/{self.r['jumps']} upb {int(self.upb_used)} "
                        f"pend {self.pend} rel {int(STICK['rel'])} -> btn {cmd[0]} stick {cmd[1]:.2f},{cmd[2]:.2f}\n")
        elif self.trip and self.air:
            with open(TRACE, 'a') as t: t.write(f"{time.strftime('%H:%M:%S')} {self.kind:#x} st {ms:#x} x {mx:.1f} y {my:.1f} -> native AI\n")
        return cmd

    def _drive(self, ms, mx, my, opp):
        st, r = self.stage, self.r
        if not (self.air and st.known()) or ms in LEDGE or ms == DEAD: return None
        side = 1 if mx > st.centre() else -1
        edge, floor = st.edge(side), st.floor(side)
        out_by = (mx - edge) * side
        if not (out_by > -6 or (my < floor - 6 and out_by > -15)): return None   # -6: the lip itself, so nothing air dodges off the edge
        lx, ly = st.ledge(side)
        if not self.trip:
            self.trip = True; self.stats['recovery trips'] += 1
            self.k = random.uniform(0.35, 0.7); self.jo = random.uniform(-6, 6)
            self.high = random.random() < 0.3
        ox, oy, og = opp if opp else (None, None, False)
        if self.high and og and abs(ox - edge) < 25:          # someone is guarding the ledge
            lx, ly = edge - side * 20, floor + 5
        self.tgt = (lx, ly)
        dx, dy = (mx - lx) * side, ly - my                   # dx>0: still outside; dy>0: below target
        # Never hand back while still outside: the native AI air dodges into helpless from up here.
        # Steer toward the stage, not the hang point (that sits ~6 inside the lip): only when
        # tucked under the lip go outward to clear it. Facing follows this, and up-Bs like
        # Marth's travel the way they face.
        under = out_by < -3 and my < floor - 8
        ax = float(side) if under else -float(side)
        if ms >= SPECIAL:                    # up-B / Fire Fox etc.: aim just onto the stage, never down
            tx = edge + side * 4 if under else edge - side * 8
            ux, uy = tx - mx, max(floor + 12 - my, 0.35 * abs(tx - mx))
            n = math.hypot(ux, uy) or 1.0
            return (0, ux / n, uy / n)
        if ms not in FREE and ms != TUMBLE: return (0, ax, 0.0)   # hitstun, helpless, aerial: steer only
        if self.pend or dy < -15: return (0, ax, 0.0)
        jl = self.jumps < r['jumps']; ub = not self.upb_used
        budget = (r['jump_dy'] if jl else 0) + (r['upb_dy'] if ub else 0)
        if (opp and jl and self.last_aer > 25 and budget >= dy + max(20.0, r['aer_dy'] + 10) + r['jump_dy']
                and r['aer_dy'] < 45
                and dx < r['upb_dx'] + 20 and abs(ox - mx) < 22 and abs(oy - my) < 18):
            self.last_aer = 0; self.pend = None; self.stats['recovery aerial'] += 1
            return (ATK, 1.0 if ox > mx else -1.0, 0.6 if oy > my + 6 else 0.0)
        if jl and self.vy <= 0.5 and (dy > -5 + self.jo or dx > r['upb_dx'] + 10 or dy > 0.5 * r['upb_dy']):
            self.pend = ('jump', 5); self.stats['recovery jump'] += 1
            return (JMP, ax, 0.0)
        if ub and not jl:
            last = dy >= 0.85 * r['upb_dy'] + min(self.vy, 0.0) * 3
            if last or (dy >= self.k * r['upb_dy'] and dx <= r['upb_dx'] + 5):
                self.pend = ('upb', 5); self.stats['recovery up-b'] += 1
                return (SPC, 0.5 * ax, 0.87)
        return (0, ax, 0.0)
