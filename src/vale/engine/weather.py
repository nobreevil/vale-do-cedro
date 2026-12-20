"""World weather. Simulation time drives transitions, thunder and ground moisture."""
from functools import lru_cache
from random import Random
from vale.engine.forest import V,blank,p,cos,sin
from vale.gameplay.combat import fade,light

SKIES={'Limpo':(0,0,0),'Chuva':(.58,0,.07),'Tempestade':(1,1,.14),'Neblina':(0,0,1)}
NEXT={'Limpo':('Chuva','Chuva','Neblina'),'Chuva':('Tempestade','Tempestade','Neblina','Limpo'),
      'Tempestade':('Chuva','Neblina'),'Neblina':('Limpo','Chuva')}
PONDS=[(677,327,51),(664,531,69),(871,535,68),(759,379,38),(946,540,40),(537,449,26),(658,645,29),(1163,460,56),(1084,412,26)]
rng=Random(72)
DROPS=[(rng.random()*1200,rng.random()*760,rng.uniform(510,950),rng.random()) for i in range(1100)]
SPLASH=[(rng.randrange(1536),rng.randrange(1024),rng.random()) for i in range(520)]

class Weather:
 def __init__(self,seed=None):
  self.rng=Random(seed)
  self.t=0
  self.target='Limpo'
  self.start=0
  self.duration=1
  self.next=self.rng.uniform(45,85)
  self.rain=self.storm=self.fog=self.wet=0
  self.origin=SKIES[self.target]
  self.strike=-10
  self.bolt_pos=V()
  self.bolt_seed=0
  self.thunder=self.bolt_due=float('inf')

 def transition(self,name,duration=8):
  self.origin=(self.rain,self.storm,self.fog)
  self.start=self.t
  self.target=name
  self.duration=duration
  self.next=self.t+duration+self.rng.uniform(40,90)
  self.bolt_due=self.t+duration+.35 if name=='Tempestade' else float('inf')

 @property
 def name(self):
  if self.storm>.5:return 'Tempestade'
  if self.rain>=.32:return 'Chuva'
  if self.fog>.3:return 'Neblina'
  return 'Limpo'

 @property
 def flash(self):
  age=self.t-self.strike
  return (1-fade(age,.025,.48))**2

 def damage(self,move):
  if move.element=='water' and self.rain>=.32:
   return round(move.power*1.25)
  return move.power

 def step(self,dt,audio,cam):
  self.t+=dt
  if self.t>=self.next:self.transition(self.rng.choice(NEXT[self.target]))
  k=fade(self.t,self.start,self.start+self.duration)
  self.rain,self.storm,self.fog=(a+(b-a)*k for a,b in zip(self.origin,SKIES[self.target]))
  self.wet=max(0,min(1,self.wet+dt*(self.rain*.35-(1-self.rain)*.032)))
  if self.t>=self.bolt_due:
   self.strike=self.t
   self.bolt_pos=cam+V(self.rng.choice([315,463,880]),self.rng.randint(216,299))
   self.bolt_seed=self.rng.randrange(100000)
   self.bolt_due=self.t+self.rng.uniform(6,13)
   self.thunder=self.t+self.rng.uniform(.38,.8)
  if self.t>=self.thunder:
   audio('thunder')
   self.thunder=float('inf')

 def ground(self,s,cam):
  if self.wet<.01:return
  wb=round(self.wet*12)
  alpha=round(255*self.wet)
  rect_vp=s.get_rect().inflate(200,100)
  for i,(x,y,r) in enumerate(PONDS):
   q=V(x,y)-cam
   if not rect_vp.collidepoint(q):continue
   pool=_pond_base(i,r,wb)
   pool.set_alpha(alpha)
   s.blit(pool,q-V(90,41))
   if self.rain>.09:
    w=max(1,int(r*(.35+.65*(wb/12))))
    for j in range(4):
     u=q.x+int(w*.58*cos(j*73+i))
     v=q.y+int(w*.18*sin(i+j*46))
     a=(self.t*1.8+j*.381)%1
     p.draw.ellipse(s,(210,237,255),(u-14*a,v-5*a,28*a,10*a),1)

 def _get_overlay(self,size):
  ov=getattr(self,'_overlay',None)
  if ov is None or ov.get_size()!=size:
   ov=blank(*size)
   self._overlay=ov
  ov.set_alpha(255)
  ov.fill((0,0,0,0))
  return ov

 def draw(self,s,cam,effects,night):
  t=self.t
  sw,sh=s.get_size()
  if self.fog>.01:
   for j in range(2):
    cloud=mist(j)
    cloud.set_alpha(int(162*self.fog*(1-.46*night)))
    x=int(-cam.x*(.6+j*.2)+t*(19+j*13))%cloud.get_width()
    y=-int(cam.y*.8)
    s.blit(cloud,(x,y));s.blit(cloud,(x-cloud.get_width(),y))
  if self.rain>.01:
   overlay=self._get_overlay((sw,sh))
   wind=98+180*self.storm+44*sin(t*1.8)
   cx,cy=cam.x,cam.y
   drift_x=cx-23*cos(t*1.8)
   for x,y,speed,z in DROPS[:int(750*self.rain)]:
    u=int((x-drift_x-t*(98+180*z))%1200-50)
    v=int((y-cy+t*speed)%760-50)
    if u<-20 or u>sw+20 or v<-30 or v>sh+20:continue
    size=.011+.012*z+.006*self.storm
    p.draw.line(overlay,(182,221,255,int(52+90*z)),(u,v),(u-wind*size,v+speed*size),1+int(z>.94))
   for x,y,f in SPLASH[:int(420*self.rain)]:
    k=(t*2.7+f)%1
    if k>.54:continue
    sx=x-cx;sy=y-cy
    if sx<-12 or sx>sw+12 or sy<-8 or sy>sh+8:continue
    p.draw.ellipse(overlay,(200,232,255,int(193*(1-k*1.8))),(sx-9*k,sy-3*k,18*k,6*k),1)
    if k<.28:p.draw.line(overlay,(208,228,255,178),(sx,sy),(sx-2,sy-3))
   s.blit(overlay,(0,0))
  if effects and self.flash:
   q=self.bolt_pos-cam
   glow=self.flash
   light(s,q,244,(117,154,220),glow)
   gen=Random(self.bolt_seed)
   arcs=self._get_overlay((sw,sh))
   pos=q
   for i in range(32):
    pt=pos+V(gen.randrange(-14,22),-12)
    for w,c in [(13,(94,118,250,48)),(6,(123,197,255,136)),(3,(241,253,255,250))]:
     p.draw.line(arcs,c,pos,pt,w)
    if i in (7,13,19):
     a=pos
     for j in range(8):
      b=a+V(gen.randrange(-10,1),gen.randrange(3,13))
      p.draw.line(arcs,(166,216,255,155),a,b,1)
      a=b
    pos=pt
   arcs.set_alpha(int(glow*255))
   s.blit(arcs,(0,0))

@lru_cache(128)
def _pond_base(i,r,wb):
 wet=wb/12
 pool=blank(180,82)
 w=max(1,int(r*(.35+.65*wet)))
 for j in range(12):
  rect=(90-w//2+int(w*.53*sin(j*17+i)),34+int(w*.21*cos(j*5+i)),w,max(2,w//4))
  p.draw.ellipse(pool,(37,62,83,180),rect)
  p.draw.ellipse(pool,(96,149,178,144),p.Rect(rect).move(0,2))
 for j in range(7):
  u=90+int(w*.58*cos(j*73+i))
  v=40+int(w*.18*sin(i+j*46))
  p.draw.line(pool,(186,223,236,167),(u,v),(u+10,v))
 return pool

@lru_cache(2)
def mist(seed):
 gen=Random(seed)
 layer=blank(1600,1100)
 for i in range(100):
  w=gen.randrange(60,240);h=gen.randrange(25,70)
  x=gen.randrange(1600);y=gen.randrange(1100)
  for x1 in [x-1600,x,x+1600]:
   p.draw.ellipse(layer,(194,213,227,gen.randrange(65,165)),(x1-w,y-h,w*2,h*2))
 return p.transform.box_blur(p.transform.box_blur(layer,30),25)
