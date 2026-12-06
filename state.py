from mem import *
import struct
MGR=0x80B87C48
def modules(e,fighter):
    A=e.u32(fighter+0x60)
    return A,{n:e.u32(A+0xC+4*k) for n,k in dict(motion=2,posture=3,ground=4,situation=5,damage=14,status=28,kinetic=31,controller=23).items()}
def fighters(e):
    m=e.u32(MGR); ent=e.u32(m); out=[]
    for i in range(e.u32(m+4)):
        b=ent+i*0x244
        kind=e.u32(b+0x30); fp=e.u32(b+0x34)
        if fp and fp!=0xcccccccc and 0x81000000<=fp<0x81800000 and e.u32(b+4)!=0xffffffff:
            out.append(dict(entry=b,kind=kind,fighter=fp,owner=e.u32(b+0x28),input=e.u32(b+0x2c)))
    return out
if __name__=='__main__':
    import time
    e=Emu()
    fs=fighters(e)
    for f in fs:
        A,mods=modules(e,f['fighter']); f['mods']=mods
        print(hex(f['fighter']),f['kind'],hex(A),{k:hex(v) for k,v in mods.items()})
    for t in range(25):
        row=[]
        for f in fs:
            p=f['mods']['posture']; s=f['mods']['status']
            row.append('k%d dmg %.1f pos(%.1f,%.1f) lr %.0f st[34]=%x[38]=%x' % (f['kind'],e.f32(f['owner']+0x34),e.f32(p+0xc),e.f32(p+0x10),e.f32(p+0x40),e.u32(s+0x34),e.u32(s+0x38)))
        print(' | '.join(row)); time.sleep(0.15)
