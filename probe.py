import struct, time, sys
from mem import Emu
from state import fighters, modules
FRAME = 0x805b5014; BLK = 0x93ffe100
PARK = struct.pack(">IIIHH", 0x7f00, 0x10, 0x14, 0, 0) + struct.pack(">BBH", 4, 0, 4)
e = Emu(); fs = fighters(e); me = None
for f in fs:
    f['m'] = modules(e, f['fighter'])[1]; ai = e.u32(f['input'] + 0xc)
    if f['kind'] == 0x14 and e.u8(ai + 0x98) == 100: me = f; me['ai'] = ai
if not me: sys.exit('no L9 Ganon')
ai = me['ai']; c = me['m']['controller']; st = me['m']['status']
orig = e.read(ai - 0xdc, 0xc); e.write(BLK, PARK)
def wait():
    v = e.u32(FRAME)
    while e.u32(FRAME) == v: time.sleep(0.0002)
def hook():
    if e.u32(ai - 0xdc) != BLK: e.write(ai - 0xdc, struct.pack('>III', BLK, BLK + 0x10, BLK + 0x10)); return True
    return False
mode = sys.argv[1]
try:
    if mode == 'watch':
        for i in range(24):
            wait()
            pre = e.read(ai + 0xc, 12); rh = hook()
            e.write(ai + 0xc, struct.pack('>Iff', 0x8000, 0.0, 0.0))
            print(i, 'pre', pre.hex(), 'rehook', rh, 'act', hex(e.u32(ai - 0xc8) >> 16), 'gate', e.u32(ai - 0x94),
                  'ctrl x %.2f btn %#x' % (e.f32(c + 0x38), e.u32(c + 0x74)), 'st', hex(e.u32(st + 0x34)))
    elif mode == 'bits':
        for bit in [int(x, 0) for x in sys.argv[2:]]:
            for i in range(30):
                wait(); hook()
                b = bit if i < 3 else 0
                e.write(ai + 0xc, struct.pack('>Iff', 0x8000 | b, 0.0, 0.0))
                if i < 8 or i % 6 == 0: print(hex(bit), i, 'ctrl btn %#x' % e.u32(c + 0x74), 'st', hex(e.u32(st + 0x34)))
finally:
    e.write(ai - 0xdc, orig)
