"""Read/write Dolphin (P+ flatpak) emulated memory via /proc/<pid>/mem.
MEM1 = 0x80000000.. (24MB), MEM2 = 0x90000000.. (64MB)."""
import os, struct, subprocess
# BBOT_TARGET=rex attaches to Super Smash REX's Dolphin (AppImage) instead of P+.
# Its /proc/<pid>/mem is refused (ptrace_scope=1, not our child), so REX RAM is read
# through Dolphin's own shared-memory file, reached via /proc/<pid>/fd (no ptrace needed).
TARGET = os.environ.get('BBOT_TARGET', 'pplus')
def rex_shm():
    out = subprocess.run(['pgrep','-f','REX_Dolphin-x86_64.AppImage'],capture_output=True,text=True).stdout.split()
    for p in out:
        try:
            for fd in os.listdir(f'/proc/{p}/fd'):
                if os.readlink(f'/proc/{p}/fd/{fd}').startswith('/dev/shm/dolphin-emu.'):
                    return int(p), f'/proc/{p}/fd/{fd}'
        except OSError: pass
    raise RuntimeError('REX Dolphin not running')
def find_pid():
    out = subprocess.run(['pgrep','-f','^project-plus-dolphin -u'],capture_output=True,text=True).stdout.split()
    for p in out:
        try:
            if 'dolphin-emu' in open(f'/proc/{p}/maps').read(): return int(p)
        except OSError: pass
    return int(out[0])
class Emu:
    def __init__(self, pid=None):
        if TARGET == 'rex':
            self.pid, path = rex_shm()
            self.f = open(path,'r+b',buffering=0)
            self.m1, self.m2 = 0, 0x2040000   # shm layout: MEM1 at 0, MEM2 at 0x2040000
            if self.read(0x80000000,6) != b'RSBE01': raise RuntimeError('REX: no Brawl game loaded')
            return
        self.pid = pid or find_pid()
        self.f = open(f'/proc/{self.pid}/mem','r+b',buffering=0)
        m1 = m2 = None
        for l in open(f'/proc/{self.pid}/maps'):
            p = l.split()
            if 'dolphin-emu' not in l: continue
            a,b = [int(x,16) for x in p[0].split('-')]
            off = int(p[2],16)
            if off == 0 and b-a == 0x1800000 and m1 is None: m1 = a
            if off == 0x2040000 and b-a == 0x4000000 and m2 is None: m2 = a
        self.m1, self.m2 = m1, m2
    def _off(self, addr):
        if 0x80000000 <= addr < 0x81800000: return self.m1 + (addr-0x80000000)
        if 0x90000000 <= addr < 0x94000000: return self.m2 + (addr-0x90000000)
        raise ValueError(hex(addr))
    def read(self, addr, n):
        self.f.seek(self._off(addr)); return self.f.read(n)
    def write(self, addr, data):
        self.f.seek(self._off(addr)); self.f.write(data)
    def u32(self, a): return struct.unpack('>I', self.read(a,4))[0]
    def f32(self, a): return struct.unpack('>f', self.read(a,4))[0]
    def u8(self, a): return self.read(a,1)[0]
    def dump(self):
        return self.read(0x80000000,0x1800000), self.read(0x90000000,0x4000000)
