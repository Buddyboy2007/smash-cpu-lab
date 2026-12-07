"""Reflex layer for Level 9 CPUs (used by rexl9.py). The native AI keeps control;
on the frames a reflex fires, this switches that CPU's AI off (AI +0x3c bit 0x8000,
same switch ganon9.py uses), writes the inputs itself, then hands control back.

Reflexes, in priority order:
  hitstun    SDI every other frame toward stage centre, then survival DI (in, up)
  shieldstun keep holding shield (the AI often drops it and eats the follow-up)
  oos grab   shieldstun just ended and the attacker is in grab range: shield-grab
  anti-grab  an opponent's grab is starting next to us: spot-dodge
  recovery   recovery.py: off-stage, flies the CPU back (no air dodge, learned
             jump/up-B reach, randomised timing, aerials only when safe)
  no air dodge  a Level 9 within 30 units of the edge (or below it, or beyond it) has any shield press
             stripped, because in the air that is an air dodge and it kills them off stage
  shield     an opponent's attack will reach us: shield ~2 frames before its first
             active hitbox (learned per opponent move from our own shield/hit
             events into rex_hitframes.json; unknown moves shield at once)
"""
import json, os, struct, collections
from state import modules
from recovery import Pilot, airborne, grounded, STICK

ATK, SPC, JMP, SHD = 1, 2, 4, 8
TAP = 0x8000
GROUND_ACT = {0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x11, 0x16}
SHIELDING = {0x1a, 0x1b}
SHIELDSTUN = 0x1d
DAMAGE = set(range(0x42, 0x4b))
SDI_FRAMES = 14     # hitlag + the DI frame; after that the AI must be free to recover/tech
GRAB = 0x34
LEDGE_S = set(range(0x73, 0x7f))
def is_attack(s): return 0x24 <= s <= 0x33 or 0x112 <= s <= 0x1ff
THREAT_X, THREAT_Y = 34.0, 26.0
GRAB_X, GRAB_Y = 16.0, 10.0
PS_LEAD = 2
HERE = os.path.dirname(os.path.abspath(__file__))
HITF = os.path.join(HERE, 'rex_hitframes.json')

def load_hit():
    try: return json.load(open(HITF))
    except Exception: return {}
def save_hit(h):
    try: json.dump(h, open(HITF, 'w'), indent=1, sort_keys=True)
    except Exception: pass

class Reflex:
    def __init__(self, e, f, hit, stats, stage=None, rec=None):
        self.ai = f['ai']; self.fighter = f['fighter']; self.owner = f['owner']
        self.mods = modules(e, f['fighter'])[1]
        self.hit = hit; self.stats = stats
        self.off = False; self.flag = None; self.hold = 0; self.hold_out = None
        self.prev_ms = None; self.sdi = 0; self.dmg_age = 0
        self.os = {}                 # opponent fighter -> (status, age)
        self.dmg = e.f32(self.owner + 0x34)
        self.pilot = Pilot(f['kind'], stage, rec, stats) if stage is not None else None

    # ---- AI switch ----
    def take(self, e):
        if not self.off:
            self.flag = int.from_bytes(e.read(self.ai + 0x3c, 2), 'big')
            e.write(self.ai + 0x3c, (self.flag & 0x7fff).to_bytes(2, 'big'))
            self.off = True
    def give(self, e):
        if self.off:
            e.write(self.ai + 0xc, struct.pack('>Iff', TAP, 0.0, 0.0))
            cur = int.from_bytes(e.read(self.ai + 0x3c, 2), 'big')
            e.write(self.ai + 0x3c, (cur | 0x8000).to_bytes(2, 'big'))
            self.off = False
    def out(self, e, btn, ax=0.0, y=0.0, lr=1.0):
        self.take(e)
        e.write(self.ai + 0xc, struct.pack('>Iff', TAP | btn, ax * lr if STICK['rel'] else ax, y))

    def tick(self, e, opps):
        p = self.mods['posture']
        ms = e.u32(self.mods['status'] + 0x34)
        mx, my, lr = e.f32(p + 0xc), e.f32(p + 0x10), e.f32(p + 0x40)
        d = e.f32(self.owner + 0x34); hurt = d > self.dmg + 0.5; self.dmg = d
        if self.pilot: self.pilot.track(ms, mx, my, airborne(e, self.mods), hurt)
        # nearest opponent and its status age
        best = None
        for o in opps:
            om = o['mods']; s = e.u32(om['status'] + 0x34)
            st, age = self.os.get(o['fighter'], (None, 0))
            age = age + 1 if s == st else 1
            self.os[o['fighter']] = (s, age)
            ox, oy = e.f32(om['posture'] + 0xc), e.f32(om['posture'] + 0x10)
            dist = abs(ox - mx) + abs(oy - my)
            if best is None or dist < best[0]: best = (dist, o, s, age, ox, oy)
        if best is None: self.give(e); return
        _, o, os_, age, ox, oy = best
        # learn: first frame an opponent move connected with us (hit or shield)
        if is_attack(os_) and (hurt or (ms == SHIELDSTUN and self.prev_ms != SHIELDSTUN)):
            k = f"{o['kind']:#x}/{os_:#x}"; old = self.hit.get(k)
            if old is None or age < old: self.hit[k] = age; self.stats['hit frames learned'] += 1
        prev = self.prev_ms; self.prev_ms = ms
        rx, dy = ox - mx, oy - my
        center = -1.0 if mx > 0 else 1.0
        if self.hold:
            self.hold -= 1; self.out(e, *self.hold_out); return
        self.dmg_age = self.dmg_age + 1 if (ms in DAMAGE and (prev in DAMAGE and not hurt)) else (1 if ms in DAMAGE else 0)
        if ms in DAMAGE and self.dmg_age <= SDI_FRAMES:
            self.sdi ^= 1
            self.out(e, 0, center if self.sdi else center * 0.7, 1.0 if self.sdi else 0.7, lr)
            if prev not in DAMAGE: self.stats['sdi/di'] += 1
            return
        if self.pilot:                       # off-stage: the recovery pilot flies it
            cmd = self.pilot.drive(ms, mx, my, (ox, oy, grounded(e, o['mods'])))
            if cmd: self.out(e, cmd[0], cmd[1], cmd[2], lr); return
        if self.pilot and not self.off and ms not in LEDGE_S:      # RULE: a Level 9 never air dodges off stage
            tw = self.pilot.toward_stage(mx, my)                   # (the shield button is the air dodge)
            if tw is not None and e.u32(self.ai + 0xc) & SHD:
                self.out(e, 0, tw, 0.0, lr); self.stats['air dodge blocked'] += 1; return
        if ms in DAMAGE: self.give(e); return
        if ms == SHIELDSTUN:
            self.out(e, SHD); return
        near = abs(rx) < THREAT_X and abs(dy) < THREAT_Y
        grab_range = abs(rx) < GRAB_X and abs(dy) < GRAB_Y
        if ms in SHIELDING and prev == SHIELDSTUN and grab_range and not os_ in DAMAGE:
            self.hold_out = (ATK | SHD,); self.hold = 2; self.out(e, ATK | SHD)
            self.stats['oos grab'] += 1; return
        if ms in GROUND_ACT or ms in SHIELDING:
            if os_ == GRAB and age <= 6 and grab_range:
                self.hold_out = (SHD, 0.0, -1.0); self.hold = 2; self.out(e, SHD, 0.0, -1.0)
                self.stats['anti-grab spotdodge'] += 1; return
            if near and is_attack(os_):
                hf = self.hit.get(f"{o['kind']:#x}/{os_:#x}")
                if hf is None or age >= hf - PS_LEAD:
                    if ms not in SHIELDING: self.stats['shield (learned)' if hf else 'shield'] += 1
                    self.out(e, SHD); return
        self.give(e)
