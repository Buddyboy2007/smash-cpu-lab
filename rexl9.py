"""Super Smash REX: Level 9 CPUs only, live memory, nothing on disk.

REX runs on the same Brawl main DOL (RSBE01) and ships the same PM Turbo code as
P+ (hooks at 0x807803A0 / 0x8084B6EC / 0x8077F184, gated on LA-Bit 10), with the
same fighter/AI-object layout. So this reuses l9turbo's Turbo + no-lag pieces and
adds the l9buff data writes, all on Level 9 CPUs only:

  turbo     LA-Bit 10 held on (+ its LA-Basic 25 timer): a move that hits or is
            shielded cancels into any attack, grab or mid-air jump = no cooldown
            between moves.
  no-lag    landing lag and shield-drop open at once; attacks open the frame after
            their last hitbox (learned per move into rex_lastframes.json).
  react     reaction groups [base,range,extra,prob] at AI +0xd4..0xe3 set to the
            frame-1 values (base 0/1, no random extra delay).
  overlevel AI level byte +0x98 raised from 100 to N (default 127, the max: it is
            read as a signed byte). Every level-scaled roll in the CPU code is
            extrapolated past Level 9: more spot-dodges, grabs, air-dodges, better
            choices. This is the "smarter" knob.

Who counts as Level 9: an AI object that is active (+0x3c bit 0x8000), not a
human-controlled slot (+0x113 != 0x19), with level byte 100, or the overlevel
value this script wrote (no stock level ever reaches 101+). Every other fighter,
any human and any CPU level 1-8, is never written. Stopping restores level 100
and the original reaction bytes on live fighters, and clears the Turbo bit.

  reflex    reflex.py: frame-perfect defence on top of the native AI (hitstun SDI/DI,
            shieldstun hold, out-of-shield grab, spot-dodge grabs, shield timed to the
            opponent's learned first active frame). Takes the AI off only on the
            frames a reflex fires and hands it straight back.

Run with BBOT_TARGET=rex (the systemd unit sets it). Flags: --no-turbo,
--no-nolag, --no-react, --no-reflex, --overlevel N (0 = leave the level alone), --dry.

If REX reboots the game, Dolphin recreates its shm file; the old handle keeps
reading a frozen copy, so a frame clock that stalls for 3 s on a deleted file
forces a re-open (inode compare: the file is always unlinked).
"""
import argparse, collections, json, os, signal, struct, sys, time
os.environ.setdefault('BBOT_TARGET', 'rex')
from mem import Emu
from state import fighters, modules
from reflex import Reflex, load_hit, save_hit
from recovery import Stage, load_rec, save_rec
from l9turbo import (FRAME, TURBO, TIMER_HIGH, TIMER_FLOOR, NoLag, valid,
                     ra_bit_word, turbo_timer, air_special)

HERE = os.path.dirname(os.path.abspath(__file__))
LASTF = os.path.join(HERE, 'rex_lastframes.json')   # REX movesets differ from P+: own table
LEVEL = 0x98
REACT_AT = 0xd4
REACT = bytes.fromhex('00000000' '01000000' '01000000' '01000000')

def level9(e, over, held=(), fs=None):
    out = []
    for f in (fighters(e) if fs is None else fs):
        ai = e.u32(f['input'] + 0xc)
        if not valid(ai): continue
        lv = e.u8(ai + LEVEL)
        active = int.from_bytes(e.read(ai + 0x3c, 2), 'big') & 0x8000
        if not (active or ai in held) or e.u8(ai + 0x113) == 0x19: continue
        if lv != 100 and not (over and lv == over): continue
        f['ai'] = ai; f['lv'] = lv
        f['word'] = ra_bit_word(e, f['fighter'])
        f['status'] = modules(e, f['fighter'])[1]['status']
        f['timer'] = turbo_timer(e, f['fighter'])
        if f['word']: out.append(f)
    return out

def stale(e):
    """Dolphin unlinks its shm file at once, so nlink is always 0; compare inodes with
    the file the live REX Dolphin holds now (a game reboot or relaunch makes a new one)."""
    from mem import rex_shm
    try: return os.fstat(e.f.fileno()).st_ino != os.stat(rex_shm()[1]).st_ino
    except Exception: return True

def main():
    p = argparse.ArgumentParser()
    p.add_argument('--no-turbo', action='store_true')
    p.add_argument('--no-nolag', action='store_true')
    p.add_argument('--no-react', action='store_true')
    p.add_argument('--no-reflex', action='store_true')
    p.add_argument('--overlevel', type=int, default=127)
    p.add_argument('--dry', action='store_true')
    a = p.parse_args()
    if a.overlevel and not 101 <= a.overlevel <= 127: sys.exit('--overlevel must be 0 or 101..127')
    turbo, nolag, react, over = not a.no_turbo, not (a.no_nolag or a.no_turbo), not a.no_react, a.overlevel
    reflex = not a.no_reflex; hit = load_hit(); refl = {}
    stage = Stage(); rec = load_rec()
    try: learned = json.load(open(LASTF))
    except Exception: learned = {}
    stats = collections.Counter()
    on = {}       # (LA-bit word, ai) -> dict(orig word, ai, orig reaction bytes, timer)
    lag = {}
    e = None
    def save():
        try: json.dump(learned, open(LASTF, 'w'), indent=1, sort_keys=True)
        except Exception: pass
        if reflex: save_hit(hit); save_rec(rec)
    def restore(k, s):
        w = k[0]
        if k in refl: refl[k].give(e)
        if s['react'] is not None: e.write(s['ai'] + REACT_AT, s['react'])
        if over and e.u8(s['ai'] + LEVEL) == over: e.write(s['ai'] + LEVEL, b'\x64')
        if turbo:
            x = e.u32(w)
            if x & TURBO and not s['word'] & TURBO: e.write(w, struct.pack('>I', x & ~TURBO))
            if s['timer']: e.write(s['timer'], struct.pack('>i', 0))
    def stop(*_):
        save()
        try:
            for w, s in on.items(): restore(w, s)
        except Exception: pass
        sys.exit(0)
    signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
    layers = [n for n, v in (('turbo', turbo), ('no-lag', nolag), ('frame-1 react', react),
                             (f'level {over}', over), ('reflexes', reflex)) if v]
    print(f"rexl9: {' + '.join(layers)}{' (dry run)' if a.dry else ''}; waiting for a REX match with a Level 9 CPU", flush=True)
    last = None; saved_n = 0; saved_h = 0; moved = time.time()
    while True:
        try:
            if e is None: e = Emu(); last = None; moved = time.time()
            v = e.u32(FRAME)
            if v == last:
                if time.time() - moved > 3:
                    moved = time.time()
                    if stale(e): raise RuntimeError('shm file replaced (game rebooted)')
                time.sleep(0.0005); continue
            last = v; moved = time.time()
            fs = fighters(e)
            held = {r.ai for r in refl.values() if r.off}
            cur = {(f['word'], f['ai']): f for f in level9(e, over, held, fs)}
            for k, f in cur.items():
                if k in on: continue
                w, ai = k
                s = on[k] = dict(word=e.u32(w), ai=ai, react=None, timer=f['timer'])
                print(f"rexl9: L9 kind {f['kind']:#x} (ai {ai:#x}) reaction {e.read(ai + REACT_AT, 16).hex(' ')}"
                      f"{'  [dry]' if a.dry else ''}", flush=True)
                if a.dry: continue
                if react:
                    s['react'] = e.read(ai + REACT_AT, 16); e.write(ai + REACT_AT, REACT)
                if over: e.write(ai + LEVEL, bytes([over]))
                if nolag: lag[k] = NoLag(e, f, learned, stats)
                if reflex: refl[k] = Reflex(e, f, hit, stats, stage, rec)
            gone = [k for k in on if k not in cur]
            for k in gone: on.pop(k); lag.pop(k, None); refl.pop(k, None)
            if gone and not on:
                print(f'rexl9: match over; {dict(stats)}', flush=True); stats.clear(); save(); stage.reset()
            if a.dry: time.sleep(0.25); continue
            if refl:
                for g in fs: g['mods'] = modules(e, g['fighter'])[1]
                stage.observe(e, fs)
            for k, f in cur.items():
                w = k[0]
                if react and e.read(f['ai'] + REACT_AT, 16) != REACT:   # engine re-copied the AIPD
                    e.write(f['ai'] + REACT_AT, REACT); stats['react re-applied'] += 1
                if over and e.u8(f['ai'] + LEVEL) != over: e.write(f['ai'] + LEVEL, bytes([over]))
                if turbo:
                    t = f['timer']
                    if t and struct.unpack('>i', e.read(t, 4))[0] < TIMER_FLOOR:
                        e.write(t, struct.pack('>i', TIMER_HIGH))
                    x = e.u32(w)
                    if air_special(e, f):            # recovering: no Turbo cancel out of the up-B
                        if x & TURBO and not on[k]['word'] & TURBO: e.write(w, struct.pack('>I', x & ~TURBO))
                    elif not x & TURBO: e.write(w, struct.pack('>I', x | TURBO))
                if k in lag: lag[k].tick(e, v)
                if k in refl: refl[k].tick(e, [g for g in fs if g['fighter'] != f['fighter']])
            n = stats['moves learned'] + stats['hit frames learned'] + stats['recovery learned']
            if n != saved_n: saved_n = n; save()
            time.sleep(0.004)
        except Exception as x:
            if on: print(f'rexl9: reader reset ({type(x).__name__}: {x})', flush=True)
            on.clear(); lag.clear(); refl.clear(); stage.reset(); e = None; time.sleep(1)

if __name__ == '__main__':
    main()
