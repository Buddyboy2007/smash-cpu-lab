"""Puppet routine for one CPU: a private AI-script block the brain rewrites live.
Lives in the unused tail of MEM2; only the chosen AI object's script context points at it."""
import struct
from state import fighters
BLK = 0x93ffe000
FP = 0x34
def block(rid=0x7f00):
    ev = b''.join([
        struct.pack('>BBH', 0x03, 0, 4),                          # +0x10 Label
        struct.pack('>BBHII', 0x1f, 2, 12, 0x2000, 0x2001),       # +0x14 AbsStick f0 f1
        struct.pack('>BBHI', 0x0b, 1, 8, 0),                      # +0x20 Button (imm @ +0x24)
        struct.pack('>BBH', 0x05, 0, 4),                          # +0x28 Seek
        struct.pack('>BBH', 0x04, 0, 4),                          # +0x2c Return
        struct.pack('>BBH', 0x04, 0, 4),                          # +0x30 Return
    ])
    hdr = struct.pack('>IIIHH', rid, 0x10, FP, 0, 0)
    return hdr + ev + struct.pack('>ff', 0.0, 0.0)
BTN = BLK + 0x24; SX = BLK + FP; SY = BLK + FP + 4
class Puppet:
    def __init__(self, e, ai, blk=BLK):
        self.e, self.ai = e, ai
        e.write(blk, block())
        self.saved = e.read(ai - 0xe0, 0x10)
    def hooked(self):
        return self.e.u32(self.ai - 0xdc) == BLK
    def hook(self):
        e, ai = self.e, self.ai
        if e.u32(ai - 0xdc) != BLK:
            e.write(ai - 0xdc, struct.pack('>III', BLK, BLK + 0x10, BLK + 0x10)); return True
        return False
    def set(self, x, y, buttons=0):
        self.e.write(SX, struct.pack('>ff', x, y)); self.e.write(BTN, struct.pack('>I', buttons))
