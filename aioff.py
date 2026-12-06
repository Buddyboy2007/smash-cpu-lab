import struct, time, sys, collections
from mem import Emu
from state import fighters, modules
FRAME = 0x805b5014
e = Emu(); me = None
for f in fighters(e):
    f['m'] = modules(e, f['fighter'])[1]; ai = e.u32(f['input'] + 0xc)
    if f['kind'] == 0x14 and e.u8(ai + 0x98) == 100: me = f; me['ai'] = ai
ai = me['ai']; c = me['m']['controller']; st = me['m']['status']; po = me['m']['posture']
def wait():
    v = e.u32(FRAME)
    while e.u32(FRAME) == v: time.sleep(0.0002)
flag = int.from_bytes(e.read(ai + 0x3c, 2), 'big')
e.write(ai + 0x3c, (flag & 0x7fff).to_bytes(2, 'big'))
bad = 0; n = 0; x0 = e.f32(po + 0xc); sts = collections.Counter()
try:
    for i in range(150):
        want = (0x8000, 1.0, 0.0) if i < 90 else (0x8000, 0.0, 0.0)
        e.write(ai + 0xc, struct.pack('>Iff', *want))
        wait(); wait()   # one full frame later the controller holds this frame's copy
        pre = struct.unpack('>Iff', e.read(ai + 0xc, 12))
        if pre != want: bad += 1
        sts[hex(e.u32(st + 0x34))] += 1; n += 1
finally:
    e.write(ai + 0x3c, flag.to_bytes(2, 'big'))
print('frames', n, 'frames AI overwrote my output', bad, 'moved x', round(e.f32(po + 0xc) - x0, 1), 'statuses', dict(sts))
