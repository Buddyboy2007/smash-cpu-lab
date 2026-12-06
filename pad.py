"""Send controller commands to Dolphin's Pipe/0/bot2 (GC port 2)."""
import os
class Pad:
    def __init__(self, path=os.path.expanduser('~/.var/app/org.projectplusgame.project-plus-dolphin/data/project-plus-dolphin/user/Pipes/bot2')):
        self.fd = os.open(path, os.O_WRONLY|os.O_NONBLOCK)
    def send(self, s): os.write(self.fd, (s+'\n').encode())
    def press(self,b): self.send('PRESS '+b)
    def release(self,b): self.send('RELEASE '+b)
    def stick(self,x,y): self.send('SET MAIN %.3f %.3f'%(x,y))
    def cstick(self,x,y): self.send('SET C %.3f %.3f'%(x,y))
    def shoulder(self,v): self.send('SET R %.3f'%v)
    def neutral(self):
        self.stick(.5,.5); self.cstick(.5,.5); self.shoulder(0)
        for b in 'A B X Y Z L R START'.split(): self.release(b)
