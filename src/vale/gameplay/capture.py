"""One simulation clock for the throw, rocking, feedback and release."""
from vale.gameplay.combat import *
from math import pi

RADIUS=9

class Attempt:
    def __init__(self,success):
        self.age=0.
        self.success=success
        self.rocks=[1.8,2.78,3.76][:3 if success else 2]
        self.result=self.rocks[-1]+.86
        self.end=self.result+(1.65 if success else 1.52)
        self.events=[(.55,'beam'),(1.46,'land')]+[(x,'rock') for x in self.rocks]
        self.events.append((self.result,'won' if success else 'lost'))
        if not success:self.events.append((self.result+.91,'release'))

    def advance(self,dt,play):
        for at,key in self.events:
            if self.age<at<=self.age+dt:play(key)
        self.age+=dt
        return self.age>=self.end

    def size(self):
        return 1-fade(self.age,.55,1.02)+(0 if self.success else fade(self.age,self.result+.93,self.result+1.38))

    def angle(self):
        for j,start in enumerate(self.rocks):
            k=(self.age-start)/.66
            if 0<k<1:return (-1)**j*39*sin(pi*k)**2
        return 0

    def absorb(self,img,anchor):
        k=self.size()
        if k<=0:return
        if k<1:
            img=p.transform.smoothscale_by(img,max(.025,k))
            img.fill((int(245*(1-k)),int(105*(1-k)),int(115*(1-k))),special_flags=p.BLEND_RGB_ADD)
        pos=round(anchor*k+((70 if self.age<1.2 else RADIUS)*(1-k)))
        return img,pos

    def draw(self,s,h,f,fx):
        t=self.age
        e=t-self.result
        k=unit(t/.55)
        dist=f-h
        start=h+V(26 if dist.x>0 else -26,-49)
        end=f-V(0,75)
        q=start.lerp(end,k)-V(0,300*k*(1-k))
        q.y+=(75-RADIUS)*unit((t-1.03)/.43)**2
        a=self.angle()
        q.x-=a*.155
        if t<.55:
            for j in range(11,0,-1):
                z=max(0,k-j*.016)
                v=start.lerp(end,z)-V(0,300*z*(1-z))
                dot(s,'ffb856' if j>5 else 'fff6d4',*v,max(1,4-j//2))
        if t>1.02:
            r=round(4+7*unit((t-1.03)/.43))
            shadow(s,f.x-a*.155,f.y,r,4)
        if t>=1.46 and t<1.8:
            ripple(s,f,26*fade(t,1.46,1.8),'ffe4a0')
        for j,at in enumerate(self.rocks):
            u=(t-at)/.66
            if 0<u<1:
                for z in range(5):
                    v=q+V((-1)**j*(11+z),-4+z*2)
                    dot(s,'fff2ab',*v,max(1,int(2*sin(pi*u))))
        opening=.54<t<1.09 or not self.success and .9<e<1.46
        if opening:
            burst=u=unit((t-.54)/.55 if t<1.1 else (e-.9)/.56)
            for j in range(22):
                v=q+V(0,(1-u if t<1.1 else u)*(38+13*(j%4))).rotate(137*j+u*55)
                star(s,v,5*sin(pi*u),'ffd5b4' if j%2 else 'fff8e4')
            if fx:light(s,q,120,(218,55,61),sin(pi*u))
        if not self.success and e>1.05:return
        color='16ff82' if self.success else 'ff2337'
        glow=(12,208,84) if self.success else (246,12,23)
        if e>=0:
            if fx:light(s,q,42,glow,.5+.3*cos(e*6))
            for j in range(3 if self.success else 8):
                u=unit(e/.94)
                if self.success:
                    v=q+V((j-1)*31*u**.5,-(50-14*abs(j-1))*sin(u*pi*.8))
                    star(s,v,9*sin(u*pi),'ffbe26')
                    star(s,v,6*sin(u*pi),'fffed2')
                else:
                    v=V(1,0).rotate(45*j+22)
                    if u<.6:p.draw.line(s,C('ff715c'),q+v*(11+30*u),q+v*(16+35*u),2)
        spin=a-360*k if k<1 else a
        img=shell(round(spin/5)*5)
        s.blit(img,img.get_rect(center=q))
        if e>=0:
            dot(s,color,*q,3)
            dot(s,'aaffc3' if self.success else 'ffa896',q.x-1,q.y-1,1)
        if fx and e>=0:light(s,q,15,glow,.55)
        if opening:star(s,q,22*sin(pi*burst),'fff4de')

@lru_cache(90)
def shell(angle=0):
    # Draw a miniature sprite on a 2x canvas. Rotate the seam beneath a fixed glint.
    img=blank(40,40)
    for r,c in [(19,'150f1b'),(17,'414154'),(15,'888494'),(13,'c6c3b9')]:
        dot(img,c,20,20,r)
    oval(img,'f6e9cf',16,22,10,10)
    for i,y in enumerate(range(5,24)):
        w=int((16**2-(20-y)**2)**.5)
        if not w:continue
        for x in range(20-w,21+w):
            if y>22-(x-20)**2//50:continue
            d=(x-14)**2+(y-13)**2
            c='ff7546' if d<27 else 'ed3b2b' if d<91 else 'bf1e26' if d<210 else '781728'
            img.set_at((x,y),C(c))
    p.draw.lines(img,C('1e1524'),False,[(4,18),(10,21),(20,22),(30,21),(36,18)],5)
    for r,c in [(8,'201727'),(5,'9b9ca7'),(4,'fff6d6')]:dot(img,c,20,21,r)
    rotated=p.transform.rotate(img,angle)
    img=blank(40,40)
    img.blit(rotated,rotated.get_rect(center=(20,20)))
    oval(img,'ffdcc2',12,11,4,2)
    dot(img,'ffffed',15,9,2)
    return p.transform.smoothscale(img,(20,20))
