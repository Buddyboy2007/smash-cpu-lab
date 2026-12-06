"""Turbo for Level 9 CPUs only (P+ offline Dolphin). Live memory, nothing on disk.

P+ ships PM's Turbo mode (Source/ProjectM/SpecialModes/Turbo.asm, hooks live at
0x807803A0 / 0x8084B6EC / 0x8077F184). Every hook is gated on ONE per-fighter bit:
RA-Bit word 0 bit 0x400 (workModule = accessor+0x70, ->+0x20 ->+0x1C, word 0).
The Turbo special brawl / Turbo item set it; this script sets it only on fighters
whose AI object level byte (+0x98) is 100 = Level 9. Every other fighter, human or
CPU of any other level, is never written.

Turbo (P+ v2.3 rules): on hit or shield, the attack can cancel into any attack,
grab or mid-air jump, and mid-air jumps are restored on hit.

Keeping it on: the bit is really LA-Bit 10 (Turbo.asm says so), owned by the
engine's timed-effect routine 0x80843314 (on: LA-Basic 25 = duration, set bit;
off: clear bit). LA-Basic 25 counts down one per frame and, once spent, the game
runs "off" every frame, wiping the bit before Turbo's hooks read it (81% of
frames). Holding LA-Basic 25 at 0x3fffffff stops that: 0/600 frames cleared.
Only the L9's own counter is written; the on-path graphic is never started.

No-lag layer (on by default, --turbo-only to skip it), Level 9 only: the game
decides what a fighter may do next with 20 transition-term groups per status
(status module +0x2C ->+4 table; group i = table+0xC+((start+i)%20)*0x14, byte 0
bit 0x80 = enabled; start = table+8 >> 26). Actionable states have ground groups
1-8 or air groups 9-18 enabled; lag states have only group 0. This script opens
them (ground or air, from situation module +0x2F: 0 ground, 2 air):
  * landing lag 0x16-0x19 and shield-drop 0x1C: at once;
  * attacks (0x24-0x33, character specials 0x112+): once the move's LAST hitbox
    has ended. Hitbox slots: collision-attack module (accessor+0x28) ->+0x2C,
    slot k state byte +0x6B+k*0x90, 2 = active. The last active frame of each
    move is learned from its first full run (lastframes.json), so multi-hit
    moves are never cut short and a move with no hitbox is never cancelled.
    Moves are keyed kind/status/animation (motion module +0x58), since every
    aerial shares status 0x33.
"""
import struct, sys, time, signal, collections, json, os
from mem import Emu
from state import fighters, modules

FRAME = 0x805b5014
TURBO = 0x400
HERE = os.path.dirname(os.path.abspath(__file__))
LASTF = os.path.join(HERE, 'lastframes.json')
LANDING = {0x16, 0x17, 0x18, 0x19, 0x1c}
DAMAGE = set(range(0x42, 0x4b))
GROUND_GROUPS = range(1, 9)
AIR_GROUPS = range(9, 19)
def is_attack(s): return 0x24 <= s <= 0x33 or 0x112 <= s <= 0x1ff
SPECIAL = 0x112     # character-specific statuses start here (specials, incl. every up-B)

def airborne(e, fighter):
    A = e.u32(fighter + 0x60)
    return e.u8(e.u32(A + 0xC + 4 * 5) + 0x2f) == 2

def air_special(e, f):
    """Airborne in a special move: the recovery window. Up-B's hitbox ends long before its climb
    does, so cutting its end lag (or letting Turbo cancel it on hit) hands the AI an early action
    that cancels the rise and drops it short of the ledge. Leave these moves alone."""
    return e.u32(f['status'] + 0x34) >= SPECIAL and airborne(e, f['fighter'])

def valid(a): return 0x80000000 <= a < 0x81800000 or 0x90000000 <= a < 0x94000000

TIMER_IDX = 25          # LA-Basic 25: the Turbo effect's countdown
TIMER_HIGH = 0x3fffffff
TIMER_FLOOR = 0x3f000000

def ra_bit_word(e, fighter):
    """LA-Bit word 0 (workModule +0x20 is the LA variable set; +0x1C its bit array).
    The name is historical: this is LA-Bit 10, the bit Turbo.asm calls LA-Bit[10]."""
    A = e.u32(fighter + 0x60)
    wm = e.u32(A + 0x70)
    c = e.u32(wm + 0x20)
    w = e.u32(c + 0x1c)
    return w if valid(w) else None

def turbo_timer(e, fighter):
    """Address of LA-Basic 25 (LA ints at LA-set +0xC). The engine's effect routine
    0x80843314 sets LA-Bit 10 together with this countdown; once it runs out the game
    calls the 'off' path every frame, which clears LA-Bit 10 (81% of frames wiped)."""
    A = e.u32(fighter + 0x60)
    ints = e.u32(e.u32(e.u32(A + 0x70) + 0x20) + 0xc)
    return ints + 4 * TIMER_IDX if valid(ints) else None

def level9(e):
    """Fighters with an AI object at level 100 whose AI is (or was) a CPU."""
    out = []
    for f in fighters(e):
        ai = e.u32(f['input'] + 0xc)
        if not valid(ai): continue
        lv = e.u8(ai + 0x98); cpu_type = e.u8(ai + 0x113)
        if lv == 100 and cpu_type != 0x19:
            f['ai'] = ai; f['word'] = ra_bit_word(e, f['fighter'])
            f['status'] = modules(e, f['fighter'])[1]['status']
            f['timer'] = turbo_timer(e, f['fighter'])
            if f['word']: out.append(f)
    return out

def probe(e):
    for f in fighters(e):
        ai = e.u32(f['input'] + 0xc)
        lv = e.u8(ai + 0x98) if valid(ai) else -1
        st = modules(e, f['fighter'])[1]['status']
        ent = e.u32(st + 0x2c); tab = e.u32(ent + 4)
        print(f"kind {f['kind']:#x} ai {ai:#x} lv {lv} cpuType {e.u8(ai+0x113) if valid(ai) else -1:#x} "
              f"flag {int.from_bytes(e.read(ai+0x3c,2),'big') if valid(ai) else 0:#06x} "
              f"RA-Bit w0 {e.u32(ra_bit_word(e, f['fighter'])):#010x} status {e.u32(st+0x34):#x}")
        print(f"  transition entity {ent:#x} vt {e.u32(ent):#x}  table {tab:#x} vt {e.u32(tab):#x} "
              f"getGroup fn {e.u32(e.u32(tab)+0xc):#x}")
        print('  entity +0..0x40:', e.read(ent, 0x40).hex())
        print('  table  +0..0x40:', e.read(tab, 0x40).hex())

class NoLag:
    """Per-fighter whiff/landing lag remover. All reads are re-resolved each frame."""
    def __init__(self, e, f, learned, stats):
        A = e.u32(f['fighter'] + 0x60)
        self.kind = f['kind']; self.st = f['status']
        self.sit = e.u32(A + 0xC + 4 * 5); self.ca = e.u32(A + 0x28); self.mo = e.u32(A + 0x14)
        self.learned = learned; self.stats = stats
        self.status = None; self.sub = None; self.key = None
        self.t0 = 0; self.armed = False; self.last_on = -1; self.opened = False

    def slots_active(self, e):
        arr = e.u32(self.ca + 0x2c)
        if not valid(arr): return False
        return any(e.u8(arr + 0x6b + k * 0x90) == 2 for k in range(4))

    def open_groups(self, e, groups):
        tab = e.u32(e.u32(self.st + 0x2c) + 4)
        if not valid(tab): return
        start = e.u32(tab + 8) >> 26
        for i in groups:
            g = tab + 0xc + ((start + i) % 20) * 0x14
            b = e.u8(g)
            if not b & 0x80: e.write(g, bytes([b | 0x80]))

    def tick(self, e, frame):
        s = e.u32(self.st + 0x34); sub = e.u32(self.mo + 0x58)   # status + animation (each aerial its own)
        if (s, sub) != (self.status, self.sub):
            self.finish(s); self.status, self.sub = s, sub; self.t0 = frame
            self.armed = False; self.last_on = -1; self.opened = False
            self.key = f'{self.kind:#x}/{s:#x}/{sub:#x}'
        t = frame - self.t0
        key = self.key
        air = e.u8(self.sit + 0x2f) == 2
        if is_attack(s) and s >= SPECIAL and air:
            if self.slots_active(e): self.armed = True; self.last_on = t   # still learn the move
            return                                                         # never cut an air special (recovery)
        if is_attack(s):
            if self.slots_active(e):
                self.armed = True; self.last_on = t
                return
            lf = self.learned.get(key)
            if not (self.armed and lf is not None and t > lf): return
        elif s not in LANDING:
            return
        self.open_groups(e, AIR_GROUPS if air else GROUND_GROUPS)
        if not self.opened:
            self.opened = True
            self.stats['landing lag cut' if s in LANDING else 'end lag cut'] += 1

    def finish(self, nxt):
        """Status ended: learn the move's last hitbox frame from a full, uncut run."""
        if self.status is None or not is_attack(self.status) or not self.armed or self.opened: return
        if nxt in DAMAGE: return                      # interrupted by a hit: not a full run
        key = self.key
        if self.last_on > self.learned.get(key, -1):
            self.learned[key] = self.last_on; self.stats['moves learned'] += 1

def main():
    if '--probe' in sys.argv:
        probe(Emu()); return
    nolag = '--turbo-only' not in sys.argv
    try: learned = json.load(open(LASTF))
    except Exception: learned = {}
    lag = {}           # word addr -> NoLag
    stats = collections.Counter()
    def save():
        try: json.dump(learned, open(LASTF, 'w'), indent=1, sort_keys=True)
        except Exception: pass
    on = {}            # word addr -> original value (restored on stop)
    timers = {}        # word addr -> LA-Basic 25 addr
    def stop(*_):
        save()
        try:
            for w, orig in on.items():
                if e.u32(w) & TURBO and not orig & TURBO:
                    e.write(w, struct.pack('>I', e.u32(w) & ~TURBO))
                if timers.get(w): e.write(timers[w], struct.pack('>i', 0))
        except Exception: pass
        sys.exit(0)
    signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
    print('l9turbo: waiting for a match with a Level 9 CPU', flush=True)
    e = None; last = None; resets = collections.Counter(); scan = 0; saved_n = 0
    while True:
        try:
            if e is None: e = Emu(); last = None
            v = e.u32(FRAME)
            if v == last: time.sleep(0.0005); continue
            last = v; scan += 1
            # re-walk every frame: only fighters that exist THIS frame are ever written
            cur = {f['word']: f for f in level9(e)}
            for w, f in cur.items():
                if w not in on:
                    on[w] = e.u32(w)
                    if nolag: lag[w] = NoLag(e, f, learned, stats)
                    print(f"l9turbo: TURBO{' + no-lag' if nolag else ''} on for L9 kind {f['kind']:#x} "
                          f"(ai {f['ai']:#x}, word {w:#x})", flush=True)
            gone = [w for w in on if w not in cur]
            for w in gone:
                on.pop(w); lag.pop(w, None); timers.pop(w, None)   # fighter gone (match over / entry freed)
            if gone and not on:
                print(f'l9turbo: match over; turbo bit re-set {sum(resets.values())}x by status '
                      f'{dict(resets.most_common(6))}; {dict(stats)}', flush=True)
                resets.clear(); stats.clear(); save(); saved_n = 0
            for w, f in cur.items():
                t = f.get('timer')
                if t:
                    timers[w] = t
                    if struct.unpack('>i', e.read(t, 4))[0] < TIMER_FLOOR:
                        e.write(t, struct.pack('>i', TIMER_HIGH))
                x = e.u32(w)
                if air_special(e, f):
                    if x & TURBO and not on[w] & TURBO: e.write(w, struct.pack('>I', x & ~TURBO))
                elif not x & TURBO:
                    e.write(w, struct.pack('>I', x | TURBO)); resets[f'{e.u32(f["status"]+0x34):#x}'] += 1
                if w in lag: lag[w].tick(e, v)
            if stats['moves learned'] != saved_n:
                saved_n = stats['moves learned']; save()
            time.sleep(0.004)
        except Exception as x:
            if on: print(f'l9turbo: reader reset ({type(x).__name__}: {x})', flush=True)
            on.clear(); lag.clear(); e = None; time.sleep(1)

if __name__ == '__main__':
    main()
