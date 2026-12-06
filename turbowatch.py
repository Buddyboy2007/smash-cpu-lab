"""Waits for the next match, records it to the end, writes logs/turbo-match-*.txt, exits.
Per fighter: level, damage taken, hits taken, KOs, and for turbo fighters the cancel
windows opened (P+ Turbo marks a hit-cancel window with LA-Bit word 1 bit 0x01000000)
and cancels actually used (attack -> new attack/jump/grab while the window was open)."""
import time, os, collections
from mem import Emu
from state import fighters, modules
from l9turbo import valid, TURBO

FRAME = 0x805b5014
HERE = os.path.dirname(os.path.abspath(__file__))
def is_attack(s): return 0x24 <= s <= 0x33 or 0x112 <= s <= 0x1ff
def is_cancel_target(s): return is_attack(s) or 0x34 <= s <= 0x35 or s in (0x0b, 0x0c)

def words(e, fighter):
    A = e.u32(fighter + 0x60); wm = e.u32(A + 0x70)
    return e.u32(e.u32(wm + 0x20) + 0x1c), e.u32(e.u32(wm + 0x24) + 0x1c)

def main():
    while True:
        try:
            e = Emu(); fs = fighters(e)
            if len(fs) >= 2 and all(e.u32(modules(e, f['fighter'])[1]['status'] + 0x34) != 0xffffffff for f in fs): break
        except Exception: pass
        time.sleep(0.5)
    for f in fs:
        f['st'] = modules(e, f['fighter'])[1]['status']
        ai = e.u32(f['input'] + 0xc)
        f['lv'] = e.u8(ai + 0x98) if valid(ai) else None
        f['ra'], f['la'] = words(e, f['fighter'])
        f['d'] = e.f32(f['owner'] + 0x34); f['taken'] = 0.0; f['hits'] = 0; f['kos'] = 0
        f['prev'] = None; f['win'] = False; f['opened'] = 0; f['used'] = 0
        f['turbo_frames'] = 0; f['chain'] = 0; f['best_chain'] = 0; f['moves'] = collections.Counter()
    t0 = time.time(); frames = 0; last = e.u32(FRAME)
    try:
        while True:
            v = e.u32(FRAME)
            if v == last: time.sleep(0.0005); continue
            last = v; frames += 1
            if frames > 60 * 60 * 15 or (frames % 30 == 0 and len(fighters(e)) != len(fs)): break
            for f in fs:
                s = e.u32(f['st'] + 0x34)
                if s == 0xffffffff: raise EOFError
                if e.u32(f['ra']) & TURBO: f['turbo_frames'] += 1
                win = bool(e.u32(f['la'] + 4) & 0x01000000)
                if win and not f['win']: f['opened'] += 1
                if f['prev'] is not None and s != f['prev'] and f['win'] and is_attack(f['prev']) and is_cancel_target(s):
                    f['used'] += 1; f['chain'] += 1; f['best_chain'] = max(f['best_chain'], f['chain'])
                    f['moves'][f'{f["prev"]:#x}->{s:#x}'] += 1
                elif s != f['prev'] and not is_cancel_target(s):
                    f['chain'] = 0
                f['win'] = win; f['prev'] = s
                d = e.f32(f['owner'] + 0x34)
                if d > f['d'] + 0.5: f['taken'] += d - f['d']; f['hits'] += 1
                elif d < f['d'] - 5: f['kos'] += 1
                f['d'] = d
    except Exception:
        pass
    secs = time.time() - t0
    lines = [f'match {time.strftime("%Y-%m-%d %H:%M:%S")}, {frames} frames ({secs:.0f}s)']
    for i, f in enumerate(fs):
        lines.append(f"P{i+1} kind {f['kind']:#x} level {'9' if f['lv']==100 else '8' if f['lv']==75 else f['lv']}: "
                     f"took {f['taken']:.0f}% in {f['hits']} hits, KO'd {f['kos']}x | turbo on {100*f['turbo_frames']/max(frames,1):.0f}% of frames, "
                     f"cancel windows {f['opened']}, cancels used {f['used']}, longest chain {f['best_chain']}")
        if f['moves']: lines.append('   top cancels: ' + ', '.join(f'{k} x{c}' for k, c in f['moves'].most_common(8)))
    out = os.path.join(HERE, 'logs', time.strftime('turbo-match-%Y%m%d-%H%M%S.txt'))
    open(out, 'w').write('\n'.join(lines) + '\n'); print('\n'.join(lines)); print(out)

if __name__ == '__main__':
    main()
