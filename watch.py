"""Record a live P+ match and summarise each fighter's behaviour.
usage: watch.py SECONDS [label]"""
import sys, time, collections
from state import Emu, fighters, modules

GROUPS = [((0x00, 0x02), 'idle/walk'), ((0x03, 0x09), 'dash/run/turn'), ((0x0a, 0x0f), 'jump/fall'),
          ((0x10, 0x19), 'crouch/land/misc'), ((0x1a, 0x1d), 'SHIELD'), ((0x1e, 0x1e), 'SPOTDODGE'),
          ((0x1f, 0x20), 'ROLL'), ((0x21, 0x21), 'AIRDODGE'), ((0x22, 0x23), 'misc'),
          ((0x24, 0x32), 'ground attack'), ((0x33, 0x33), 'aerial'), ((0x34, 0x3f), 'GRAB/throw'),
          ((0x40, 0x5f), 'hit/tumble/down'), ((0x60, 0xff), 'ledge/tech/other'), ((0x100, 0xfff), 'special')]
def group(s):
    for (lo, hi), n in GROUPS:
        if lo <= s <= hi: return n
    return 'other'

def main():
    dur = float(sys.argv[1]); label = sys.argv[2] if len(sys.argv) > 2 else ''
    e = Emu(); fs = fighters(e)
    for f in fs:
        f['mods'] = modules(e, f['fighter'])[1]
        ai = e.u32(f['input'] + 0xc)
        f['lv'] = e.u8(ai + 0x98) if 0x80000000 <= ai < 0x81800000 else None
        f['frames'] = collections.Counter(); f['entries'] = collections.Counter(); f['raw'] = collections.Counter()
        f['prev'] = None; f['dmg0'] = e.f32(f['owner'] + 0x34); f['hits'] = 0; f['dmgprev'] = f['dmg0']
        f['offstage'] = 0; f['stocks_lost'] = 0
    t0 = time.time(); n = 0
    while time.time() - t0 < dur:
        for f in fs:
            s = e.u32(f['mods']['status'] + 0x34); g = group(s)
            f['frames'][g] += 1
            if s != f['prev']:
                f['entries'][g] += 1; f['raw'][s] += 1
            f['prev'] = s
            d = e.f32(f['owner'] + 0x34)
            if d > f['dmgprev'] + 0.5: f['hits'] += 1
            if d < f['dmgprev'] - 5: f['stocks_lost'] += 1; f['dmg0'] -= f['dmgprev']  # reset on KO
            f['dmgprev'] = d
            x = e.f32(f['mods']['posture'] + 0xc)
            if abs(x) > 75: f['offstage'] += 1   # rough; stage half-width differs
        n += 1; time.sleep(1 / 60)
    print(f'== {label} {dur:.0f}s, {n} samples ==')
    for i, f in enumerate(fs):
        taken = f['dmgprev'] - f['dmg0']
        print(f"\nP{i+1} kind {f['kind']:#x} level byte {f['lv']}: damage taken {taken:.0f}% in {f['hits']} hits, KOs suffered {f['stocks_lost']}")
        tot = sum(f['frames'].values())
        for g, c in f['frames'].most_common():
            print(f"  {g:18s} {100*c/tot:5.1f}% of time, {f['entries'][g]:3d} times")
        print('  top raw statuses:', ', '.join(f'{s:#x}x{c}' for s, c in f['raw'].most_common(14)))

if __name__ == '__main__':
    main()
