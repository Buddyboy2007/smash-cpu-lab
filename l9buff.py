"""Level-9-only CPU buff for Project+ (offline Dolphin), applied as live data writes.

Only AI objects whose level byte (+0x98) reads 100 (= CPU level 9) are touched;
levels 1-8 are never written. Data writes are safe from outside Dolphin (the JIT
caches code, not data). Nothing on disk changes: stop this script and the next
match loads stock values again.

  --dry        read only: list CPUs and what would change
  --react      frame-1 reactions (same values the ini patch forces with `li`)
  --overlevel N  raise the level byte from 100 to N (101..127; it is read as a
               signed byte). Experimental: extrapolates every level-scaled roll.
"""
import argparse, struct, sys, time
from state import Emu, fighters

LEVEL = 0x98
# reaction groups [base, range, extra, prob] at +0xd4/+0xd8/+0xdc/+0xe0; the ini
# patch loads base 0 for the 0xd4 group and base 1 for the rest, range/prob 0.
REACT = {0xd4: b'\x00\x00\x00\x00', 0xd8: b'\x01\x00\x00\x00',
         0xdc: b'\x01\x00\x00\x00', 0xe0: b'\x01\x00\x00\x00'}
NAMES = {0x14: 'Ganondorf', 0x15: 'Wario', 0x16: 'Meta Knight', 0x27: 'Roy'}

def ai_obj(e, f):
    a = e.u32(f['input'] + 0xc)
    return a if 0x80000000 <= a < 0x81800000 or 0x90000000 <= a < 0x94000000 else None

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--dry', action='store_true')
    p.add_argument('--react', action='store_true')
    p.add_argument('--overlevel', type=int, default=0)
    p.add_argument('--once', action='store_true')
    p.add_argument('--kind', type=lambda v:int(v,0), default=0x14, help='fighter kind to buff (default 0x14 Ganondorf)')
    a = p.parse_args()
    if a.overlevel and not 101 <= a.overlevel <= 127:
        sys.exit('--overlevel must be 101..127')
    e = Emu(); mine = {}          # ai obj addr -> original bytes we replaced
    while True:
        try:
            for f in fighters(e):
                ai = ai_obj(e, f)
                if not ai: continue
                lv = e.u8(ai + LEVEL)
                name = NAMES.get(f['kind'], f"kind {f['kind']:#x}")
                if f['kind'] != a.kind or ai in mine or lv != 100:
                    continue      # other character, already buffed, or not level 9
                orig = e.read(ai + 0xd4, 0x10)
                print(f'{name} @ {ai:#x} level 9, reaction bytes {orig.hex(" ")}', flush=True)
                if a.dry: mine[ai] = orig; continue
                if a.react:
                    for off, v in REACT.items(): e.write(ai + off, v)
                if a.overlevel: e.write(ai + LEVEL, bytes([a.overlevel]))
                mine[ai] = orig
                print(f'  -> buffed (react={a.react}, level={a.overlevel or 100})', flush=True)
            # forget objects from finished matches so a reused address is re-checked
            live = {ai_obj(e, f) for f in fighters(e)}
            for ai in list(mine):
                if ai not in live: del mine[ai]
        except (ValueError, OSError, IndexError, struct.error) as err:
            print('waiting for a match:', err, flush=True)
            time.sleep(2)
            try: e = Emu(); mine.clear()      # Dolphin may have been relaunched
            except Exception: pass
        if a.once: break
        time.sleep(0.25)

if __name__ == '__main__':
    main()
