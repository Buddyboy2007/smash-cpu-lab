import struct, time, sys, collections
from mem import Emu
from state import fighters, modules
FRAME = 0x805b5014
e = Emu(); me = None
for f in fighters(e):
    f['m'] = modules(e, f['fighter'])[1]; ai = e.u32(f['input'] + 0xc)
    if f['kind'] == 0x14 and e.u8(ai + 0x98) == 100: me = f; me['ai'] = ai
ai = me['ai']; c = me['m']['controller']; st = me['m']['status']
cache = {}
def yield_in(start):
    if start in cache: return cache[start]
    h = e.read(start, 0x10); fp = struct.unpack('>I', h[8:12])[0]
    body = e.read(start, min(fp, 0x4000)); p = 0x10; y = None
    while p < fp:
        op, argc, sz = struct.unpack('>BBH', body[p:p+4])
        if sz == 0: break
        if op == 0x04: y = start + p; break
        p += sz
    cache[start] = y; return y
def wait():
    v = e.u32(FRAME)
    while e.u32(FRAME) == v: time.sleep(0.0002)
N = int(sys.argv[1]) if len(sys.argv) > 1 else 120
X = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0
leaks = 0; lk = collections.Counter(); sk = collections.Counter(); reselect = 0; acts = collections.Counter(); noy = 0; prevstart = None
for i in range(N):
    wait()
    cx = e.f32(c + 0x38); pre = e.read(ai + 0xc, 12)
    start = e.u32(ai - 0xdc); act = e.u32(ai - 0xc8) >> 16; acts[act] += 1
    if start != prevstart: reselect += 1
    prevstart = start
    y = yield_in(start) if start else None
    if y is None: noy += 1
    elif e.u32(ai - 0xd4) != y: e.write(ai - 0xd8, struct.pack('>II', y, y))
    e.write(ai - 0xac, struct.pack('>I', 0xa4))
    s_ = e.u32(st + 0x34)
    if pre != struct.pack('>Iff', 0x8000, X, 0.0): leaks += 1; lk[(hex(act), pre.hex())] += 1; sk[hex(s_)] += 1
    e.write(ai + 0xc, struct.pack('>Iff', 0x8000, X, 0.0))
    if i < 0: print(i, 'act', hex(act), 'pre', pre.hex(), 'ctrl x %.2f' % cx, 'st', hex(e.u32(st + 0x34)))
print('frames', N, 'reselects', reselect, 'frames where AI changed outputs', leaks, 'routines w/o 04', noy)
print('leaks by act/value', lk.most_common(15)); print('leaks by status', sk.most_common(12)); print('acts', {hex(k): v for k, v in acts.items()})
