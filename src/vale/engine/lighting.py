"""World-space lighting, shared by the terrain and the current animated poses."""
from vale.engine.forest import *
from vale.gameplay.combat import fade,unit,light,HYDRO,PSY,MOVES,HEAL
from vale.catalog import get_catalog
from vale.world import east
from vale.engine import stage
from functools import lru_cache

from vale.engine.sky import DAY_SECONDS
# hour, surface response, air tint
SKY=[
 (0,(78,101,150),(5,10,25)),(4.5,(78,100,150),(6,10,25)),
 (5.5,(116,91,139),(23,15,36)),(6.5,(224,156,138),(29,16,13)),
 (8,(250,221,190),(9,8,6)),(11,(255,255,255),(0,0,0)),
 (15,(255,251,238),(2,2,1)),(17,(254,202,148),(13,6,2)),
 (18.2,(240,156,117),(23,10,9)),(19,(132,90,138),(19,10,32)),
 (20.25,(82,103,154),(6,10,26)),(24,(78,101,150),(5,10,25))]
LAMPS=tuple(tuple(pt) for pt in get_catalog().maps['trilha_cedro']['lamps'])
PLAZA_LAMPS=tuple(tuple(pt) for pt in get_catalog().maps['praca_cedro']['lamps'])
def sky(hour):
 for a,b in zip(SKY,SKY[1:]):
  if a[0]<=hour<=b[0]:
   k=fade(hour,a[0],b[0])
   return [tuple(round(x+(y-x)*k) for x,y in zip(u,v)) for u,v in zip(a[1:],b[1:])]
 raise ValueError(hour)

@lru_cache(128)
def pool(radius,color):
 layer=p.Surface((2*radius,2*radius))
 for i in range(radius,0,-1):
  d=i/radius
  p.draw.circle(layer,tuple(round(c*(1-d*d)**3) for c in color),(radius,radius),i)
 return layer

def lantern():
 img=blank(46,100)
 def rect(c,x,y,w,h):box(img,c,x,y,w,h)
 rect('180f14',17,27,12,69);rect('743d20',19,28,8,64)
 rect('c58442',19,28,2,62);rect('412620',24,29,2,66)
 for y in (44,81,90):
  rect('1e1923',15,y,16,6);rect('84614a',16,y+1,13,2)
 for y in (10,36):
  rect('211b21',10,y,26,7);rect('926438',11,y+1,23,2)
 rect('1b1924',12,13,22,24);rect('97744c',14,16,18,18)
 rect('d2b278',16,17,12,14);rect('453228',28,14,2,22)
 p.draw.polygon(img,C('201923'),[(7,14),(20,3),(26,3),(39,14)])
 p.draw.polygon(img,C('86523b'),[(11,12),(21,5),(24,5),(18,12)])
 dot(img,'2c2227',23,4,4);dot(img,'cca459',22,3,2)
 return img
@lru_cache(1)
def post_sprite():
 return lantern()

_CAST_CACHE = {}
_CAST_CACHE_MAX = 512
_LIGHTMAP_CACHE = {}

def cast(s,q,img,anchor,vector,alpha):
 # Shear the pose around the feet with bounded projection cache for high FPS.
 if alpha<5:return
 ax,ay=vector
 aqx,aqy=round(ax*16),round(ay*16)
 key=(id(img),anchor,aqx,aqy)
 cached=_CAST_CACHE.get(key)
 if cached is None:
  w,h=img.get_size()
  black=p.mask.from_surface(img).to_surface(setcolor=(14,18,9,255),unsetcolor=(0,0,0,0))
  eax,eay=aqx/16,aqy/16
  span=round(abs(eax)*h)+8
  layer=blank(w+span,round(abs(eay)*h)+9)
  ox=round((h-anchor)*eax)+2 if eax>0 else round(-anchor*eax)+2
  oy=round((h-anchor)*eay)+2 if eay>0 else round(-anchor*eay)+2
  step=2
  for row in range(0,h,step):
   layer.blit(black,(ox+round((anchor-row)*eax),oy+round((anchor-row)*eay)),(0,row,w,step))
  layer=p.transform.box_blur(layer,2)
  cached=(layer,w//2+ox,oy)
  if len(_CAST_CACHE)>=_CAST_CACHE_MAX:
   _CAST_CACHE.clear()
  _CAST_CACHE[key]=cached
 layer,offx,offy=cached
 layer.set_alpha(round(alpha))
 s.blit(layer,(round(q.x-offx),round(q.y-offy)))

def underground(pos):
 """Gruta com luz própria em que o ponto está, ou None."""
 from vale.world import vale
 inner=vale.area(pos) if vale.here(pos) else None
 return inner if inner and inner.key and inner.cave else None

@lru_cache(4)
def _air(size):return p.Surface(size)

class Lighting:
 def __init__(self,g,s):
  self.g=g;self.cam=g.cam;self.hour=h=g.hour;self.t=g.t
  self.base,self.fog=sky(h)
  self.night=1-fade(h,5,7)+fade(h,17.8,19.6)
  self.sunset=fade(h,15,18.2)*(1-fade(h,18.2,19.6))
  weather=g.weather
  self.cover=min(1,weather.rain+.45*weather.fog)
  self.night=max(self.night,weather.storm*.68)
  self.sunset*=1-self.cover
  self.base=tuple(int(c*(1-self.cover*d)) for c,d in zip(self.base,(.61,.53,.23)))
  self.fog=tuple(int(c+self.cover*d) for c,d in zip(self.fog,(4,11,20)))
  self.sun=V(.72*cos((h-6)*m.pi/12),.18+.19*abs(cos((h-6)*m.pi/12)))
  shelter=fade(east.approach(g.pos),178,43)
  if shelter:
   self.base=tuple(round(c+(target-c)*shelter) for c,target in zip(self.base,(238,235,255)))
   self.night*=1-shelter
   self.sunset*=1-shelter
  # O Monte Lua e os andares fundos têm luz própria e não mudam com o céu.
  self.moon=underground(g.pos)
  if self.moon:
   from vale.world import depths
   floor=depths.ALL.get(self.moon.key)
   self.base,self.fog=depths.AIR[floor.mood] if floor else ((98,96,140),(5,4,12))
   self.night,self.sunset=1,0
  msize=(s.get_width()//4,s.get_height()//4)
  lmap=_LIGHTMAP_CACHE.get(msize)
  if lmap is None:
   lmap=p.Surface(msize)
   _LIGHTMAP_CACHE[msize]=lmap
  self.map=lmap
  self.map.fill(self.base)
  self.sources=[];self.early=None;self.lit=False
  self.lamps=[]
  self.fx=g.effects
  if self.fx and weather.flash and not shelter:
   self.add(weather.bolt_pos-self.cam,620,(115,152,192),weather.flash)
  from vale.world.sectors import nearby_lamps
  for zone,pt,x in nearby_lamps(s.get_rect(topleft=self.cam)):
   q=V(pt)-self.cam
   if zone in ('praca_cedro','pallet_west'):
    self.add(q,196,(246,147,51),self.night*(.91+.06*sin(self.t*5+x)),casts=False)
    continue
   if zone=='queda':
    self.add(q,176,(255,151,46),self.night*(.92+.06*sin(self.t*5+x)))
    continue
   y=pt[1]
   self.lamps.append(q)
   power=self.night*(.94+.03*sin(g.t*7+x)+.03*sin(g.t*11+y))
   self.add(q-V(0,26),214,(225,133,34),power)
  from vale.engine import nightlife
  nightlife.pools(self,g)

 def add(self,q,radius,color,strength=1,casts=True):
  if strength<.02:return
  if casts:self.sources.append((q,radius,strength))
  self.lit=True
  tint=tuple(round(c*round(strength*16)/16) for c in color)
  r=radius//4
  self.map.blit(pool(r,tint),q/4-V(r,r),special_flags=p.BLEND_RGB_ADD)

 def combat(self,g,b,f,muzzles,orbs,aim=None):
  if not g.active or g.caught:return
  from vale.engine.strikes import ink
  # A luz tem a cor do golpe: laranja no fogo, azul na água, violeta no psíquico.
  tint=lambda move:tuple(round(v*.72) for v in ink(move.element)[1])
  older=[(b,b_.wave_center-g.cam if b_.attack==3 else b_.impact_position-g.cam if b_.impact_position is not None else f,b_.cast_move,g.t-b_.hit,muzzles,tint(b_.cast_move)) for b_ in g.flow if b_.cast_move]
  older+=[(f,q['foe_aim']-g.cam,q['foe_move'],g.t-q['pulse']-q['foe_delay'],orbs,tint(q['foe_move'])) for q in g.foe_blows if q['foe_aim'] is not None]
  for source,target,move,age,ports,c in older+[
    (b,(g.wave_center-g.cam if g.attack==3 else aim if aim is not None else f),g.move,g.t-g.hit,muzzles,tint(g.move)),
    (f,b if g.foe_move is PSY else g.foe_aim-g.cam,g.foe_move,g.t-(g.herd.selected.cast if g.herd.selected else g.pulse)-g.foe_delay,orbs,tint(g.foe_move))]:
   if not 0<=age<move.duration or not ports:continue
   if move==HEAL:
    self.add(source,210,c,sin(m.pi*age/move.duration))
    continue
   src=source+sum(ports,V())/len(ports)
   dst=target-V(0,51)
   power=fade(age,0,move.release)*(1-fade(age,move.release+move.sustain,move.impact+move.sustain))
   self.add(src,230,c,power)
   front=fade(age,move.release,move.impact)
   if front:self.add(src.lerp(dst,front),195,c,power*.8)
   if age>=move.impact:self.add(dst,270,c,1-fade(age,move.impact,move.duration))

 def shadow(self,s,q,img,anchor):
  cast(s,q,img,anchor,self.sun,(58-34*self.night)*(1-.86*self.cover))
  for pt,r,k in self.sources:
   delta=q-pt;d=delta.length()
   if 4<d<r:
    direction=delta/d
    cast(s,q,img,anchor,V(direction.x*.6,direction.y*.36),72*k*(1-d/r))

 def ground(self,s):
  post=post_sprite()
  for q in self.lamps:
   self.shadow(s,q,post,96)
   shadow(s,*q,12,4)
   s.blit(post,q-V(23,96))

 def begin(self,s):
  """Estica o mapa de luz e o ar enquanto os personagens são desenhados. Depois daqui nenhuma luz entra no mapa."""
  from vale.world import pallet_life,vale
  air=_air(self.map.get_size());air.fill(self.fog)
  sunny=self.fx and vale.here(self.g.pos) and not vale.area(self.g.pos) and vale.region(self.g.pos)!='Floresta de Viridian' and pallet_life.sunlight(air,self.g)
  ahead=getattr(s,'early',lambda im,name:im)
  self.early=ahead(self.map,'luz') if self.lit else None,ahead(air,'ar') if sunny else None

 def apply(self,s):
  from vale.world import vale
  if self.early is None:self.begin(s)
  veil,air=self.early
  if veil:stage.wash(s,veil,p.BLEND_RGB_MULT)
  else:s.fill(self.base,special_flags=p.BLEND_RGB_MULT)
  if air:stage.wash(s,air,p.BLEND_RGB_ADD)
  elif any(self.fog):s.fill(self.fog,special_flags=p.BLEND_RGB_ADD)
  rise=self.g.flocks.mist*(1-self.cover) if vale.here(self.g.pos) else 0
  if self.fx and max(self.sunset,rise)>.01:
   # À tarde os raios vêm da direita. De manhã, da esquerda, mais claros.
   way,tone,force=(1,(255,164,63),self.sunset) if self.sunset>rise else (-1,(255,220,150),1.9*rise)
   rays=blank(s.get_width()//4,s.get_height()//4)
   for i in range(24):
    x=(i*119+sin(i+self.t*.33)*4-self.cam.x*.25)%450-60
    w=3+(i*17)%28
    far=rays.get_height()
    if way<0:x-=60
    p.draw.polygon(rays,(*tone,int((10+i%5*4)*force)),[(x,0),(x+w,0),(x-119*way+w*1.9,far),(x-119*way,far)])
   stage.wash(s,p.transform.box_blur(rays,5))
  for q in self.lamps:
   lamp=q-V(0,71)
   if self.night>.02:
    light(s,lamp,108,(225,99,16),self.night*.82)
    light(s,lamp,38,(255,168,48),self.night)
    flame=blank(16,19);flame.fill((255,210,81))
    box(flame,'fffbc2',2,2,9,15);box(flame,'b97427',11,0,2,19)
    flame.set_alpha(int(250*self.night))
    s.blit(flame,lamp-V(8,9))
  if self.night:
   for x in (590,781):
    for j in range(23):
     offset=sin(3*self.t+j*13)*6+sin(6*self.t+j*5)*3
     pt=V(x+offset,80+j*3)-self.cam
     k=self.night*(1-j/23)*(.6+.4*sin(j*27+self.t*5))
     if k>.08:
      w=round((6+11*k)*sin(j*312.1))
      p.draw.line(s,(int(65+190*k),int(69+129*k),int(91+40*k)),pt,pt+V(w,0),1)
  for i in range(round(90*(1-self.cover))):
   t=self.t
   point=V((i*367)%1536+23*cos(t*.8+i), (i*193)%1024+11*sin(t*1.3+i*73))-self.cam
   if not s.get_rect().collidepoint(point):continue
   k=(.5+.5*sin(i*3.91+t*(1.7+.38*(i%5))))**2
   if self.night>.1:
    k*=self.night
    light(s,point,24,(115,171,26),k)
    if k>.28:dot(s,'fcff99',*point,1+int(k>.7))
   elif k>.65 and self.sunset>.2:
    dot(s,'fff29a',*point,1)

def forest_audio(hour):
 night=1-fade(hour,5,7)+fade(hour,17.8,19.6)
 return (1-night,night)

def soundscape(hour,rain):
 return (*(v*(1-rain) for v in forest_audio(hour)),rain)

def mix_forest(hour,rain=0,water=0,underground=False,dt=0,indoors=False):
 if not p.mixer.get_init():return
 from vale.gameplay.combat import sound
 from vale.settings import VOLUME
 from vale.engine import music
 music.deck.play(dt)
 stream=p.mixer.Channel(4)
 if not stream.get_busy():stream.play(sound("cascata"),loops=-1)
 stream.set_volume((.055 if underground else water)*VOLUME["music"])
 for slot,(name,level) in enumerate(zip(('morning','evening','rain'),soundscape(hour,rain))):
  channel=p.mixer.Channel(slot)
  if not channel.get_busy():channel.play(sound(name),loops=-1)
  channel.set_volume(0 if underground else (.07 if indoors else .26)*level*VOLUME['music'])
