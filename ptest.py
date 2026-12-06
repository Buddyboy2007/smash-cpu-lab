import time, collections, struct
from state import *
from puppet import *
e=Emu(); f=[x for x in fighters(e) if x['kind']==0x14][0]; m=modules(e,f['fighter'])[1]
ai=e.u32(f['input']+0xc); assert e.u8(ai+0x98)==100
ctrl=m.get('controller')
orig=e.read(ai-0xdc,0xc)
p=Puppet(e,ai)
plan=[(1.5,(1.0,0.0,0),'right'),(0.1,(0.0,0.0,4),'jump'),(0.6,(0.0,0.0,0),'idle'),(1.0,(0.0,0.0,2),'shield'),(0.5,(-1.0,0,0),'left')]
for dur,(x,y,b),name in plan:
    p.set(x,y,b); t0=time.time(); hooks=0; c=collections.Counter(); x0=e.f32(m['posture']+0xc)
    rids=collections.Counter()
    while time.time()-t0<dur:
        if p.hook(): hooks+=1
        rids[hex(e.u32(ai-0xc8)>>16)]+=1
        c[(hex(e.u32(m['status']+0x34)), round(e.f32(ai+0x10),2), hex(e.u32(ai+0xc)))]+=1
        time.sleep(0.001)
    print(f'{name}: hooks {hooks}, dx {e.f32(m["posture"]+0xc)-x0:+.1f}, rid {dict(rids)}')
    for k,n in c.most_common(6): print('   ',n,k)
e.write(ai-0xdc, orig)   # hand control back to the routine it was running
print('released')
