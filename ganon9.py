"""Level 9 Ganondorf frame-perfect script (P+ offline Dolphin).

Runs in the background. Whenever a match has a Level 9 Ganondorf CPU (kind 0x14,
level byte 100), the script switches off THAT CPU's built-in AI and plays him
itself, one input per emulated frame, synced to the game's frame counter.
Every other CPU, level and character is never touched. Nothing on disk changes.

The switch: AiInput+0x3C bit 0x8000. aiInput::update() returns at its very
first line when the bit is clear, so the game writes nothing to the CPU's
outputs (AiInput+0xC buttons, +0x10/+0x14 stick) and the values this script
writes reach his controller untouched, every frame (from the ProjectMCodes
decompile of aiInput::update, verified live). The bit is restored if the
script stops mid-match; at match end the object is freed and never written.

Buttons (Inputs.h): attack 1, special 2, jump 4, shield 8, c-stick 0x100;
0x8000 is the tap-jump bit the AI always sets.

Logs: logs/match-*.log. Learned opponent hit frames (powershield timing): hitframes.json.
"""
import json, os, signal, struct, sys, time, collections
from mem import Emu
from state import fighters, modules

FRAME = 0x805b5014            # +1 per emulated frame
ATK, SPC, JMP, SHD, CST = 1, 2, 4, 8, 0x100
TAP = 0x8000
HERE = os.path.dirname(os.path.abspath(__file__))
LOGS = os.path.join(HERE, 'logs'); os.makedirs(LOGS, exist_ok=True)
HITF = os.path.join(HERE, 'hitframes.json')

GROUND_ACT = {0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x11, 0x16}
AIR_ACT = {0x0b, 0x0c, 0x0d, 0x0e, 0x0f}
SHIELDING = {0x1a, 0x1b}
SHIELDSTUN = 0x1d
DAMAGE = set(range(0x42, 0x4b))
def is_attack(s): return 0x24 <= s <= 0x33 or 0x112 <= s <= 0x1ff
GRAB = 0x34
THREAT_X, THREAT_Y = 38.0, 30.0
CHOKE_X, CHOKE_Y = 20.0, 12.0
GRAB_X = 16.0
PS_LEAD = 2

def valid_ptr(a): return 0x80000000 <= a < 0x81800000 or 0x90000000 <= a < 0x94000000

def find_l9(e):
    fs = fighters(e)
    if len(fs) < 2: return None
    me = None; others = []
    for f in fs:
        ai = e.u32(f['input'] + 0xc)
        f['ai'] = ai if valid_ptr(ai) else None
        if me is None and f['kind'] == 0x14 and f['ai'] and e.u8(ai + 0x98) == 100:
            me = f
        else:
            others.append(f)
    if not me: return None
    for f in [me] + others: f['mods'] = modules(e, f['fighter'])[1]
    return me, others[0]

class Bot:
    def __init__(self, e, me, opp):
        self.e, self.me, self.opp, self.ai = e, me, opp, me['ai']
        self.flag = int.from_bytes(e.read(self.ai + 0x3c, 2), 'big')
        e.write(self.ai + 0x3c, (self.flag & 0x7fff).to_bytes(2, 'big'))     # AI off
        try: self.hit = json.load(open(HITF))
        except Exception: self.hit = {}
        self.key = f"{opp['kind']:#x}"; self.hit.setdefault(self.key, {})
        self.rel = True            # stick facing-relative? auto-checked below
        self.relvotes = collections.Counter()
        self.hold = 0; self.prev_ms = self.prev_os = None; self.os_age = 0
        self.last = (0, 0.0, 0.0); self.frames = 0; self.bad = 0
        self.stats = collections.Counter(); self.edge = 0.0; self.sdi = 0
        self.mydmg = self.dmg(me); self.prev_mx = None
        self.tot_opp = self.tot_me = 0.0; self.po = self.dmg(opp); self.pm = self.mydmg
        self.log = open(os.path.join(LOGS, time.strftime('match-%Y%m%d-%H%M%S.log')), 'w', buffering=1)
        self.log.write(f'L9 Ganon ai={self.ai:#x} vs kind {self.key}; AI flag {self.flag:#06x} -> off\n')

    def alive(self):
        return self.e.u32(self.me['input'] + 0xc) == self.ai and self.e.u8(self.ai + 0x98) == 100

    def dmg(self, f): return self.e.f32(f['owner'] + 0x34)
    def stat(self, f): return self.e.u32(f['mods']['status'] + 0x34)
    def pos(self, f):
        p = f['mods']['posture']
        return self.e.f32(p + 0xc), self.e.f32(p + 0x10), self.e.f32(p + 0x40)

    def out(self, btn, ax=0.0, y=0.0):
        """ax = ABSOLUTE stick x (+1 = right). Converted for the game's convention."""
        x = ax * self.lr if self.rel else ax
        self.e.write(self.ai + 0xc, struct.pack('>Iff', TAP | btn, x, y))
        self.last = (btn, ax, y)

    def release(self, why):
        if self.alive():
            try:
                self.e.write(self.ai + 0xc, struct.pack('>Iff', TAP, 0.0, 0.0))
                self.e.write(self.ai + 0x3c, self.flag.to_bytes(2, 'big'))
            except Exception: pass
        try: json.dump(self.hit, open(HITF, 'w'), indent=1)
        except Exception: pass
        s = (f'[{why}] frames {self.frames}, frames where my output was overwritten {self.bad}\n'
             f'opponent took {self.tot_opp:.0f}%, Ganon took {self.tot_me:.0f}%\n'
             f'stick convention relative={self.rel} votes={dict(self.relvotes)}\n'
             f'actions: {dict(self.stats)}\n')
        self.log.write(s); self.log.close(); print(s, flush=True)

    def tick(self):
        e = self.e; self.frames += 1
        cur = struct.unpack('>Iff', e.read(self.ai + 0xc, 12))
        exp = self.last[1] * self.lr if (self.rel and self.frames > 1) else self.last[1]
        if self.frames > 1 and (cur[0] != TAP | self.last[0] or abs(cur[1] - exp) > 1e-4): self.bad += 1
        ms, os_ = self.stat(self.me), self.stat(self.opp)
        if ms == 0xffffffff or os_ == 0xffffffff: raise EOFError
        mx, my, self.lr = self.pos(self.me); ox, oy, _ = self.pos(self.opp)
        # stick-convention check: while dashing/running, did we move the way we pushed?
        if self.prev_mx is not None and ms in (0x03, 0x04) and abs(self.last[1]) > 0.5:
            dx = mx - self.prev_mx
            if abs(dx) > 0.3:
                self.relvotes['ok' if (dx > 0) == (self.last[1] > 0) else 'wrong'] += 1
                if self.relvotes['wrong'] >= 6 and self.relvotes['wrong'] > 3 * self.relvotes['ok']:
                    self.rel = not self.rel; self.relvotes.clear()
                    self.log.write(f'stick convention flipped -> relative={self.rel}\n')
        self.prev_mx = mx
        if ms in GROUND_ACT: self.edge = max(self.edge, abs(mx))
        rel = (ox - mx) * self.lr; dy = oy - my
        self.os_age = self.os_age + 1 if os_ == self.prev_os else 1
        d = self.dmg(self.me)
        if is_attack(os_) and (d > self.mydmg + 0.5 or (ms == SHIELDSTUN and self.prev_ms != SHIELDSTUN)):
            k = f'{os_:#x}'; old = self.hit[self.key].get(k)
            self.hit[self.key][k] = min(old, self.os_age) if old else self.os_age
        self.mydmg = d
        no, nm = self.dmg(self.opp), d
        if no > self.po: self.tot_opp += no - self.po
        if nm > self.pm: self.tot_me += nm - self.pm
        self.po, self.pm = no, nm
        self.decide(ms, os_, mx, my, ox, oy, rel, dy)
        self.log.write(f'{self.frames} me {ms:#x} opp {os_:#x}/{self.os_age} rel {rel:.1f} dy {dy:.1f} '
                       f'out {self.last[0]:#x} x {self.last[1]:+.2f} y {self.last[2]:+.2f}\n')
        self.prev_ms, self.prev_os = ms, os_

    def decide(self, ms, os_, mx, my, ox, oy, rel, dy):
        toward = 1.0 if ox > mx else -1.0
        center = -1.0 if mx > 0 else 1.0
        near = abs(rel) < THREAT_X and abs(dy) < THREAT_Y
        if self.hold:
            self.hold -= 1
            if self.hold == 0: self.out(0)
            return
        # ---------------- DEFENCE ----------------
        if ms in DAMAGE:                       # hitlag/hitstun: SDI every other frame, then survival DI
            self.sdi ^= 1
            self.out(0, center if self.sdi else 0.0, 1.0 if self.sdi else 0.0)
            self.stats['sdi/di frames'] += 1; return
        if ms == SHIELDSTUN:
            self.out(SHD); return
        if ms in SHIELDING and self.prev_ms == SHIELDSTUN and abs(rel) < GRAB_X:
            self.out(ATK | SHD); self.hold = 2; self.stats['oos grab'] += 1; return
        if near and os_ == GRAB and (ms in GROUND_ACT or ms in SHIELDING):
            self.out(SHD, 0.0, -1.0); self.hold = 2; self.stats['spotdodge grab'] += 1; return
        if near and is_attack(os_) and (ms in GROUND_ACT or ms in SHIELDING):
            hf = self.hit[self.key].get(f'{os_:#x}')
            if hf is None or self.os_age >= hf - PS_LEAD:
                if ms not in SHIELDING: self.stats['shield' if hf is None else 'powershield'] += 1
                self.out(SHD); return
            self.out(0); return
        # ---------------- RECOVERY ----------------
        if self.edge and abs(mx) > self.edge + 3 and ms not in GROUND_ACT:
            if ms in AIR_ACT and my < -5 and ms != 0x0c:
                self.out(JMP, center, 0.0); self.hold = 1; self.stats['recovery jump'] += 1; return
            if my < -15:
                self.out(SPC, center, 1.0); self.hold = 2; self.stats['up-b'] += 1; return
            self.out(0, center, 0.0); return
        # ---------------- OFFENCE ----------------
        if ms in GROUND_ACT:
            if 0 < rel < CHOKE_X and abs(dy) < CHOKE_Y:
                self.out(SPC, toward, 0.0); self.hold = 2; self.stats['flame choke'] += 1
            else:
                self.out(0, toward, 0.0)
        elif ms in SHIELDING:
            self.out(0)
        else:
            self.out(0, toward if ms in AIR_ACT else 0.0, 0.0)

def main():
    bot = None
    def stop(*_):
        if bot: bot.release('stopped')
        sys.exit(0)
    signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
    print('ganon9: waiting for a match with a Level 9 Ganondorf', flush=True)
    e = None
    while True:
        try:
            if e is None: e = Emu()
            pair = find_l9(e)
        except Exception:
            pair = None; e = None
        if not pair:
            time.sleep(0.5); continue
        me, opp = pair
        print(f'ganon9: L9 Ganon found (ai {me["ai"]:#x}) vs kind {opp["kind"]:#x}; AI off, script driving', flush=True)
        bot = Bot(e, me, opp); bot.lr = bot.pos(me)[2]
        last = e.u32(FRAME); why = 'match over'
        try:
            while True:
                v = e.u32(FRAME)
                if v == last:
                    time.sleep(0.0002); continue
                last = v
                if not bot.alive(): raise EOFError
                bot.tick()
                time.sleep(0.010)
        except (EOFError, ValueError, OSError, IndexError, struct.error) as x:
            why = f'match over ({type(x).__name__})'
        bot.release(why); bot = None
        print('ganon9: waiting', flush=True)
        time.sleep(1)

if __name__ == '__main__':
    main()
