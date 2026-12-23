"""World weather. Simulation time drives transitions, thunder and ground moisture."""
from functools import lru_cache
from random import Random
from vale.engine.forest import V,blank,p,cos,sin
from vale.gameplay.combat import fade,light
from vale.engine import stage
from vale.engine.sky import SKIES,NEXT

PONDS=[(677,327,51),(664,531,69),(871,535,68),(759,379,38),(946,540,40),(537,449,26),(658,645,29),(1163,460,56),(1084,412,26)]
rng=Random(72)
DROPS=[(rng.random()*1200,rng.random()*760,rng.uniform(510,950),rng.random()) for i in range(1100)]
SPLASH=[(rng.randrange(1536),rng.randrange(1024),rng.random()) for i in range(520)]

class Weather:
 def __init__(self,seed=None):
  self.rng=Random(seed)
  self.t=0
  self.led=False  # no mundo online quem decide o clima é o servidor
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
  if self.t>=self.next and not self.led:self.transition(self.rng.choice(NEXT[self.target]))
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

 def draw(self,s,cam,effects,night,dawn=0):
  t=self.t
  sw,sh=s.get_size()
  if self.fog>.01 or dawn>.01:
   # A neblina da manhã é mais rala e dourada do que a do clima fechado.
   gold=dawn*(1-self.fog)>self.fog
   haze=blank(sw//4+1,sh//4+1)
   for j in range(2):
    cloud=mist(j,gold)
    cloud.set_alpha(int(162*max(self.fog,.85*dawn)*(1-.46*night)))
    x=int((-cam.x*(.6+j*.2)+t*(19+j*13))/4)%cloud.get_width()
    y=int(-cam.y*.8/4)%cloud.get_height()
    for u in (x-cloud.get_width(),x):
     for v in (y-cloud.get_height(),y):haze.blit(cloud,(u,v))
   stage.wash(s,haze)
  if self.rain>.01:
   # Traços finos direto no quadro: riscos claros, mais fortes nas gotas da frente.
   real,n=stage.raw(s)
   line=p.draw.plain_line
   far,mid,close=[tuple(round(v*(1-.42*night)) for v in c) for c in ((132,160,182),(166,192,212),(205,226,242))]
   wind=98+180*self.storm+44*sin(t*1.8)
   cx,cy=cam.x,cam.y
   drift_x=cx-23*cos(t*1.8)
   for x,y,speed,z in DROPS[:int(750*self.rain)]:
    u=int((x-drift_x-t*(98+180*z))%1200-50)
    v=int((y-cy+t*speed)%760-50)
    if u<-20 or u>sw+20 or v<-30 or v>sh+20:continue
    size=.009+.010*z+.006*self.storm
    line(real,far if z<.45 else mid if z<.9 else close,(u*n,v*n),((u-wind*size)*n,(v+speed*size)*n),1+int(z>.94))
   for x,y,f in SPLASH[:int(420*self.rain)]:
    k=(t*2.7+f)%1
    if k>.42:continue
    sx=x-cx;sy=y-cy
    if sx<-12 or sx>sw+12 or sy<-8 or sy>sh+8:continue
    p.draw.ellipse(real,far if k>.2 else mid,((sx-9*k)*n,(sy-3*k)*n,18*k*n,max(2,6*k*n)),1)
    if k<.28:line(real,mid,(sx*n,sy*n),((sx-2)*n,(sy-3)*n))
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
   arcs.fill((255,255,255,int(glow*255)),special_flags=p.BLEND_RGBA_MULT)
   stage.wash(s,arcs)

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

@lru_cache(4)
def mist(seed,gold=False):
 """Véu de névoa em 1/4 do tamanho. Soma de ondas inteiras: macio e sem emenda ao repetir nos quatro lados."""
 import numpy as np
 w,h=400,275
 gen=np.random.default_rng(seed+5)
 x=np.arange(w)[:,None]/w;y=np.arange(h)[None]/h
 veil=np.zeros((w,h))
 for i in range(46):
  u,v=gen.integers(-4,5),gen.integers(0,7)
  if u or v:veil+=np.sin(2*np.pi*(u*x+v*y+gen.random()))/(1+.45*np.hypot(u,v*.7))
 veil=(veil-veil.min())/np.ptp(veil)
 k=np.clip((veil-.2)/.62,0,1);k=k*k*(3-2*k)
 layer=blank(w,h)
 layer.fill((255,240,216) if gold else (194,213,227))
 p.surfarray.pixels_alpha(layer)[:]=(150*k).astype('uint8')
 return layer
