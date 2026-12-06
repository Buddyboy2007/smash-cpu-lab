"""L9 Ganon puppet, test 1: flame-choke (side B) chain.
Parks the L9 Ganon's AI script on a do-nothing routine and writes its output
fields directly every frame. Only the AI object whose kind is 0x14 and level
byte is 100 is touched; everything is restored on exit.
usage: flamechoke.py SECONDS [range]"""
import struct, sys, time, collections
from state import Emu, fighters, modules

BLK = 0x93ffe000
PARK = (struct.pack('>IIIHH', 0x7f00, 0x10, 0x20, 0, 0) + struct.pack('>BBHI', 3, 1, 8, 0) +
        struct.pack('>BBHI', 5, 1, 8, 0) + struct.pack('>BBH', 4, 0, 4) + struct.pack('>BBH', 4, 0, 4))
A, SHIELD, JUMP, B = 1, 2, 4, 8
ACTIONABLE = {0x00, 0x01, 0x02, 0x03, 0x04, 0x05, 0x06, 0x07, 0x08, 0x09, 0x16}

def main():
    dur = float(sys.argv[1]) if len(sys.argv) > 1 else 20
    RANGE = float(sys.argv[2]) if len(sys.argv) > 2 else 20
    e = Emu(); fs = fighters(e)
    me = opp = None
    for f in fs:
        f['mods'] = modules(e, f['fighter'])[1]
        ai = e.u32(f['input'] + 0xc)
        if f['kind'] == 0x14 and 0x80000000 <= ai < 0x94000000 and e.u8(ai + 0x98) == 100:
            me = f; me['ai'] = ai
        else:
            opp = f
    if not me or not opp: sys.exit('need an L9 Ganon and one opponent')
    ai = me['ai']
    e.write(BLK, PARK)
    orig = e.read(ai - 0xdc, 0xc)
    def out(btn, x=0.0, y=0.0):
        e.write(ai + 0xc, struct.pack('>Iff', 0x8000 | btn, x, y))
    stat = lambda f: e.u32(f['mods']['status'] + 0x34)
    pos = lambda f: (e.f32(f['mods']['posture'] + 0xc), e.f32(f['mods']['posture'] + 0x10))
    lr = lambda f: e.f32(f['mods']['posture'] + 0x40)
    dmg = lambda f: e.f32(f['owner'] + 0x34)
    log = []; seen = collections.Counter(); fires = 0; rehooks = 0
    d0 = dmg(opp); mydmg0 = dmg(me)
    tick_prev = None; frame = 0; hold = 0; prev_ms = prev_os = None
    t0 = time.time()
    try:
        while time.time() - t0 < dur:
            tick = e.read(ai - 0xac, 4)
            if tick == tick_prev:
                time.sleep(0.0005); continue
            tick_prev = tick; frame += 1
            if e.u32(ai - 0xdc) != BLK:
                e.write(ai - 0xdc, struct.pack('>III', BLK, BLK + 0x10, BLK + 0x10)); rehooks += 1
            ms, os_ = stat(me), stat(opp)
            (mx, my), (ox, oy) = pos(me), pos(opp)
            rel = (ox - mx) * lr(me)
            if ms != prev_ms or os_ != prev_os:
                log.append(f'f{frame:5d} me {ms:#05x} opp {os_:#05x} rel {rel:6.1f} dy {oy-my:5.1f} oppdmg {dmg(opp):5.1f}')
                seen[ms] += 1
            prev_ms, prev_os = ms, os_
            if hold:                       # keep the side-B input for 2 frames, then release
                hold -= 1
                if hold == 0: out(0)
                continue
            if ms in ACTIONABLE:
                if 0 < rel < RANGE and abs(oy - my) < 12:
                    out(B, 1.0, 0.0); hold = 2; fires += 1
                elif rel <= 0:
                    out(0, -1.0, 0.0)      # turn / move toward them
                else:
                    out(0, 1.0, 0.0)       # dash in
            else:
                out(0)
    finally:
        e.write(ai - 0xdc, orig); out(0)
    print(f'frames {frame}, side-B fires {fires}, re-hooks {rehooks}')
    print(f'opponent damage +{dmg(opp)-d0:.0f}%, Ganon damage +{dmg(me)-mydmg0:.0f}%')
    print('Ganon statuses:', ', '.join(f'{s:#x}x{c}' for s, c in seen.most_common(20)))
    print('\n'.join(log[-80:]))

if __name__ == '__main__':
    main()
