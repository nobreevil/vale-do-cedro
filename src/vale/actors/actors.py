from dataclasses import replace
from vale.engine.motion import Rig
from vale.engine.behavior import Temperament, Expression
from vale.engine.forest import *
from vale.catalog import rig_params, get_catalog
# Palettes, dark to light
edge='100f16'
def pal(s):return s.split()
blue=pal('102345 16447b 2068ad 4098d3 83d7f2')
steel=pal('232133 505065 82869a b3c3cc f9faf7')
cream=pal('663e2a a9703b d39f5b f5cf8a fff0be')
brown=pal('351d1b 633520 a05a2e c68348 f3bf75')
skin=pal('522d26 a15d3e d98954 f8b779 ffdca4')
cloth=pal('151420 232437 383e50 585b66 968878')
white='f9f8ed'
def el(c,x,y,w,h):
 oval(a,c,x,y,w,h)
def path(c,pts,w=1):
 p.draw.lines(a,C(c),False,pts,w)
def poly(c,*pts):
 p.draw.polygon(a,C(c),pts)
def bulb(pal,x,y,w,h):
 el(edge,x,y,w,h)
 for i,(dx,dy,radius) in enumerate([(0,0,1),(0,-.12,.94),(-.08,-.21,.82),(-.17,-.37,.55),(-.24,-.52,.27)]):
  el(pal[i],x+round(dx*w),y+round(dy*h),max(1,round((w-1)*radius)),max(1,round((h-1)*radius)))
def limb(pal,pts,w):
 for k,q in enumerate([edge,*pal[:4]]):
  n=w-k
  if n<1:return
  for x,y in pts:dot(a,q,x-k//3,y-k//2,n)
  path(q,[(x-k//3,y-k//2) for x,y in pts],n*2-1)
def start(w,h):
 global a
 a=blank(w,h)
from functools import lru_cache

def shape(color, points, border=0, outline=edge):
 poly(color,*points)
 if border:p.draw.lines(a,C(outline),True,points,border)

def stamp(part,x,y):
 a.blit(part,(round(x),round(y)))

def spike(x,y,dx,dy,r,shade=steel):
 d=V(dx,dy).normalize().rotate(90)*r
 root=V(x,y);tip=root+V(dx,dy)
 shape(shade[2],[root-d,root-d*.7+(tip-root)*.55,tip,root+d],1)
 poly(shade[4],root-d*.7,root+d*.15,tip*.85+root*.15)

sea=pal('111831 1a3457 295e8a 4087b2 89c6df')
shell=pal('361925 633027 934529 c06b37 ef9c4d')
bone=pal('624332 a67643 e1ae62 ffda89 fff1c1')

# Scutes with amber reflected light and a cool, raised shell rim.
@lru_cache(None)
def carapace():
 start(100,96)
 bulb(steel,49,47,48,46)
 el('c0bbad',48,44,46,43)
 el('fff5ce',48,42,45,42)
 el('38202a',45,41,42,40)
 cells=[
 ([(6,36),(11,23),(22,13),(26,33),(16,49),(6,45)],'843822','d67539'),
 ([(14,19),(24,8),(43,3),(39,14),(24,20)],'9d4824','e59152'),
 ([(24,21),(40,15),(56,24),(51,43),(35,48),(27,34)],'a14924','dd7834'),
 ([(43,4),(61,7),(71,17),(58,22),(41,14)],'a9572c','f29a4c'),
 ([(8,48),(15,52),(21,66),(16,64)],'622629','b6502a'),
 ([(18,51),(26,37),(33,50),(32,68),(23,64)],'753020','a94b27'),
 ([(36,51),(52,45),(67,56),(60,77),(35,78)],'592528','994127'),
 ([(59,25),(72,20),(85,41),(69,54),(54,43)],'803621','b4582b')]
 for pts,c,hi in cells:
  poly(c,*pts)
  path(hi,pts[:3],2)
  path('4b2021',pts[-3:],2)
 # Small facets soften the long polygon edges on the shell.
 for x,y in [(18,22),(33,21),(45,36),(64,28),(47,54),(68,50),(26,44)]:
  path('793724',[(x-4,y+4),(x,y+2),(x+4,y+2)],2)
  path('ce7038' if y<40 else 'aa5430',[(x-4,y+2),(x,y),(x+4,y)],2)
 path('e7984b',[(9,35),(13,25),(18,20)],2)
 path('ffbc70',[(12,29),(14,25),(16,23)])
 path('bf5d29',[(28,26),(32,37),(37,41),(44,39)],2)
 path('fffadd',[(5,53),(10,63),(19,73),(29,79)],3)
 path('716376',[(8,66),(16,77),(27,85),(39,89)],2)
 return a

@lru_cache(None)
def chest():
 start(70,76)
 bulb(bone,34,36,34,36)
 # Ventral plates, narrowing under the rib cage.
 for y,left,right,base in [(15,7,63,'b47b45'),(29,6,65,'ffda8c'),(42,9,63,'f4be6e'),(53,16,57,'cd8b47')]:
  mid=46-(y-29)**2//120
  pts=[(left,y-4),(mid-10,y),(mid,y+1),(right,y-3)]
  path('80462d',pts,2)
  path(base,[(u,v+2) for u,v in pts],2)
  path('ac6937',[(mid,y+2),(mid-1,y+9)])
  path('fff0ab',[(mid+1,y+2),(mid,y+8)])
 poly('91502e',(14,8),(58,12),(63,23),(47,31),(30,27))
 for u,v in ((19,36),(38,44),(27,55),(41,60)):
  path('e2a65f',[(u-4,v),(u,v+1),(u+4,v)],2)
  path('ffebaa',[(u-2,v-2),(u+3,v-2)],2)
 path('663427',[(19,18),(36,29),(52,31),(62,26)],2)
 path('ffe0a2',[(32,32),(47,35),(59,31)],2)
 return a

@lru_cache(None)
def barrel():
 start(52,38)
 bulb(steel,12,23,12,14)
 el(edge,13,23,9,11)
 pts=[(7,15),(37,3),(46,24),(15,35),(10,32),(6,24)]
 shape(steel[1],pts,2)
 poly(steel[2],(8,16),(38,4),(41,14),(10,26),(8,23))
 poly(steel[3],(8,17),(38,5),(40,10),(8,22))
 path(steel[4],[(9,18),(37,7)],3)
 path(steel[0],[(11,30),(39,20)],2)
 path(steel[3],[(13,32),(39,22)])
 for x,y in [(14,13),(30,7)]:
  path(steel[0],[(x,y),(x-1,y+6),(x+2,y+14),(x+6,y+19)],2)
  path(steel[4],[(x+2,y),(x+1,y+5),(x+3,y+10)])
 bulb(steel,40,14,11,13)
 el('dbe1db',40,14,9,11)
 el(edge,41,14,8,10)
 el('090d1b',41,14,6,8)
 path('354366',[(36,11),(39,7),(43,7)])
 path('88a4c5',[(36,17),(38,20),(42,21)])
 path('343352',[(32,17),(34,23),(39,26),(45,25)],2)
 path('a7c9d9',[(31,15),(33,20),(35,22)])
 path('8ba9bc',[(13,26),(28,20)],2)
 path('334464',[(13,27),(28,21)])
 path('52627c',[(18,19),(20,26),(23,29)])
 path('d9f4ff',[(20,18),(21,21)],2)
 path('fffbd9',[(24,11),(29,9)],2)
 path('535967',[(37,18),(41,21),(45,20)],2)
 path(white,[(33,8),(36,4),(41,3)],2)
 return a

@lru_cache(None)
def turtle_head(blink,roar):
 start(64,61)
 shape(sea[1],[(40,12),(48,2),(49,22),(43,26)],2)
 shape(sea[1],[(5,1),(20,10),(36,9),(47,14),(53,23),(53,29),(61,34),(60,41),(51,48),(25,50),(8,42),(3,32),(3,22),(7,16)],2)
 poly(sea[2],(7,5),(20,11),(33,10),(44,15),(50,27),(52,33),(12,38),(6,28),(12,18))
 poly(sea[3],(7,4),(22,12),(34,11),(42,16),(46,22),(36,26),(19,20),(12,24))
 path(sea[4],[(8,5),(19,13),(29,12),(34,13)],2)
 path(sea[1],[(11,16),(17,21),(14,14)])
 poly('2365a4',(8,8),(18,16),(13,25),(9,21),(13,17))
 path('5abcf3',[(11,20),(18,15),(28,14)],2)
 path('afeaff',[(17,14),(23,13),(29,13)])
 path('2a89cd',[(22,16),(29,15),(34,18)])
 path('0e366d',[(9,32),(13,29),(18,28),(14,33)],2)
 path('379ada',[(8,30),(12,26),(16,26)],2)
 path('175492',[(37,20),(41,24),(45,20)],2)
 path(sea[4],[(44,11),(47,6),(47,12)])
 # Brow, sclera and iris
 if blink:
  path(edge,[(21,25),(33,30),(37,29)],2)
  path(edge,[(45,29),(51,25)],2)
 else:
  shape('fff9e5',[(20,22),(37,29),(36,34),(27,33),(23,30)],2)
  el('361422',32,30,3,4);el('c03825',32,31,2,2)
  box(a,'f04621',32,31,2,2)
  box(a,white,31,28,2,2)
  path('bccddd',[(23,25),(28,28)])
  path('123f74',[(20,26),(22,31),(27,33)])
  shape(white,[(45,29),(51,22),(51,31),(47,32)],1)
  box(a,'511528',47,28,3,4)
 path(sea[0],[(18,20),(32,25),(38,29)],2)
 path(sea[4],[(20,18),(31,22),(36,25)])
 path(sea[2],[(38,24),(40,28),(44,24)],2)
 y=roar*3
 shape(bone[2],[(10,36),(25,36),(57,36),(58,43+y),(50,50+y),(32,51+y),(18,46+y)],2)
 poly(bone[3],(16,38),(56,40),(53,45+y),(43,48+y),(29,46+y))
 if roar:
  shape('50192a',[(20,37),(56,39),(52,46),(43,49),(31,47)],1)
  el('da6069',42,46,8,2)
 shape(sea[2],[(14,35),(31,34),(42,29),(54,29),(61,34),(59,39),(44,41),(32,40),(24,37),(19,37)],1,sea[0])
 poly(sea[3],(28,35),(43,30),(53,30),(59,34),(49,37),(35,36))
 path(sea[4],[(36,33),(43,31),(50,31)])
 path(edge,[(20,38),(25,38),(33,41),(48,42),(58,39)],2)
 spike(29,40,2,5,2);spike(54,40,-1,4,2)
 for x in [44,54]:path(sea[0],[(x,35),(x+2,34)],2)
 path('ffe58d',[(34,47+y),(43,48+y),(50,47+y)])
 path('99dcfa',[(48,31),(54,31),(56,33)])
 return p.transform.scale(a,(69,65))

def talon(x,y,w,h):
 shape('83879b',[(x-5,y-2),(x-2,y-5),(x+3,y-4),(x+5,y),(x+w,y+h),(x-2,y+5)],1)
 poly('fdf6d9',(x-4,y-1),(x-1,y-4),(x+2,y-3),(x+w-1,y+h-2),(x,y+2))
 path('ffffff',[(x-3,y-1),(x,y-3),(x+2,y-2)])

@lru_cache(None)
def fist():
 start(63,59)
 shape(sea[0],[(1,17),(5,7),(16,1),(26,2),(35,7),(40,16),(49,20),(55,31),(50,43),(39,50),(24,50),(10,43),(4,34)],2)
 poly(sea[1],(3,18),(7,8),(16,3),(26,4),(36,11),(38,20),(49,23),(53,32),(43,43),(26,46),(12,39),(5,31))
 poly(sea[2],(4,21),(7,9),(17,4),(27,5),(35,11),(34,20),(29,25),(19,29),(11,26))
 poly(sea[3],(7,19),(9,10),(16,5),(27,6),(32,11),(25,14),(18,22),(12,21))
 path(sea[4],[(8,16),(11,10),(18,6),(23,6)],2)
 path('d6ffff',[(13,10),(16,8),(19,8)])
 path(sea[0],[(10,30),(18,32),(27,27),(33,19)],2)
 path('224a74',[(11,24),(16,25),(23,23),(28,19)],2)
 path('518cb2',[(10,19),(15,21),(21,20)],2)
 path('337ace',[(9,34),(16,37),(19,36)])
 poly(sea[2],(17,37),(21,32),(37,19),(46,22),(51,30),(43,35),(33,43),(24,42))
 poly(sea[3],(21,35),(26,28),(37,21),(45,23),(37,26),(30,35))
 path(sea[4],[(24,32),(30,26),(38,23)])
 for x,y in [(11,20),(14,23),(9,24),(16,18),(29,31)]:
  path(sea[2],[(x-1,y),(x,y+1),(x+2,y)])
 for i,(x,y) in enumerate([(30,45),(41,42),(50,34)]):
  el(sea[0],x-1,y-2,7,7)
  el(sea[2],x-2,y-4,6,5)
  path(sea[3],[(x-6,y-5),(x-3,y-8),(x,y-8)],2)
  talon(x,y,5+3*i,9-3*i)
 return a

@lru_cache(None)
def foot():
 start(53,44)
 shape(sea[0],[(1,20),(7,6),(19,1),(33,4),(38,14),(48,23),(46,31),(30,38),(13,37),(3,32)],2)
 poly(sea[1],(3,22),(9,6),(25,3),(34,7),(39,18),(46,22),(40,29),(19,35),(5,30))
 poly(sea[2],(6,17),(11,8),(29,9),(36,20),(26,25),(10,25),(6,28))
 path(sea[3],[(7,19),(11,13),(16,10)],3)
 path(sea[0],[(6,28),(15,24),(24,24)])
 for i,(u,v) in enumerate([(16,32),(29,31),(41,26)]):
  el(sea[0],u-1,v-3,8,6)
  el(sea[2],u-2,v-5,7,6)
  path(sea[3],[(u-7,v-6),(u-4,v-9),(u,v-9)],2)
  talon(u,v,5+2*i,10-i)
 return a

@lru_cache(None)
def profile_jaw(blink,roar):
 start(64,60)
 ball3('18416c',26,28,24,22)
 shape('16426b',[(9,19),(5,2),(28,13)],2)
 poly('508bb3',(8,6),(11,15),(21,14))
 ball3('306fa2',29,24,21,17)
 path('6eb0cd',[(13,18),(21,11),(31,10),(38,13)],2)
 path('18436d',[(10,24),(14,27),(18,26)],3)
 path('4685a6',[(10,30),(15,32),(20,30)],2)
 ball3('d7b779',39,39+4*roar,21,10)
 if roar:
  el('2c101b',42,39,19,8)
  el('a74152',46,43,11,3)
 ball3('347db1',45,30,17,10)
 path('7db8d3',[(38,25),(47,23),(55,26)],2)
 path('192335',[(25,34),(39,39),(58,38)],2)
 spike(51,39,0,5,3)
 if not blink:
  shape('fffae3',[(22,17),(41,24),(36,29),(28,27)],2)
  el('712320',35,25,3,4);box(a,white,34,23,2,2)
 path('112538',[(21,16),(33,21),(41,24)],2)
 path('74b4d4',[(23,14),(31,17),(38,18)],2)
 el('132c43',55,30,2,2)
 return a

@lru_cache(None)
def profile_barrel():
 start(56,30)
 ball3('697588',13,16,13,14)
 for i,c in enumerate(['141623','42445b','686e80','9cacc0','e4f3ff','b5c6d1','949ca4','64687a','383945','1f202d']):
  line(a,c,10,6+2*i,49,3+2*i,3)
 for x in [15,42]:
  path('222232',[(x,4),(x-2,10),(x-1,19),(x+2,24)],2)
  path('d8ddec',[(x+2,5),(x,10),(x,16)])
 ball3('979aaa',49,12,6,12);el(edge,51,12,4,9)
 return a

@lru_cache(None)
def profile_arm():
 start(54,58)
 ball3('24609b',20,21,19,19)
 taper('2e74a9',(17,20),(27,38),14,15)
 ball3('256096',31,38,16,14)
 from paint import sculpt
 sculpt(a,'306ca0',5)
 path('173557',[(6,27),(14,30),(23,27),(31,21)],3)
 path('589ac0',[(8,28),(14,28),(22,25)],2)
 path('16365b',[(13,36),(24,31),(34,28),(42,30)],3)
 path('70b2cf',[(16,37),(24,33),(34,30)],2)
 path('89cde2',[(6,18),(11,10),(18,8)],2)
 for j in range(3):
  path('143352',[(19+8*j,43-4*j),(23+8*j,39-4*j),(27+8*j,40-4*j)],2)
 for i in range(3):
  talon(26+8*i,46-4*i,6+i*2,10-2*i)
 return a

def tank_arm(root,elbow,palm,angle,shade=False):
 # Join shoulder, forearm and knuckles before adding light. Keep the palm
 # orientation independent from the elbow when the forearm is foreshortened.
 global a
 dst=a
 start(128,128)
 u=V(64,64);v=u+V(elbow)-root;w=u+V(palm)-root
 def at(center,i,j):return center+V(i,j).rotate(angle)
 def band(col,n,center,*points):
  path(col,[at(center,*xy) for xy in points],n)
 for aa,bb,r in [(u,v,17),(v,w,16)]:
  p.draw.line(a,C(sea[2]),aa,bb,2*r)
  dot(a,sea[2],*aa,r)
 el(sea[2],64,64,19,18)
 dot(a,sea[2],*w,16)
 for i in (-1,0,1):dot(a,sea[2],*at(w,i*10,6-2*abs(i)),7)
 from vale.engine.paint import sculpt
 sculpt(a,'2b679a',5)
 # Leave the elbow open on its outer side, avoiding a ring around the joint.
 band('397cae',5,w,(-10,-6),(-6,-9),(1,-10),(7,-8))
 band('5d9dbf',2,w,(-10,-6),(-6,-9),(-2,-9))
 band('163962',2,w,(8,-7),(11,-4),(12,0))
 band('173962',3,v,(-12,-3),(-6,-6),(1,-6),(6,-4))
 band('4b91ba',2,v,(-12,0),(-6,-3),(1,-3),(6,-1))
 band('347bac',3,v,(-10,3),(-4,1),(3,1))
 path('498bc0',[(50,62),(54,55),(60,51),(68,51),(73,54)],4)
 path('83c8da',[(51,60),(56,54),(63,52)],2)
 path('397aa5',[(51,62),(55,60),(62,58),(67,59)],3)
 path('26527c',[(52,67),(57,70),(61,70)],2)
 for i in (-1,0,1):
  j=i*10;h=6-abs(i)*2
  band('17365a',2,w,(j-5,h),(j-3,h-4),(j+2,h-4),(j+4,h-1))
  band('5a9ac1',2,w,(j-4,h),(j-2,h-2),(j+1,h-2))
  pts=[at(w,j+du,h+dv) for du,dv in [(-5,3),(-3,0),(3,0),(5,4),(i*4,14-abs(i)*2),(-4,7)]]
  shape('9993a0',pts,2)
  poly('fff0ce',pts[0],pts[1],pts[2],at(w,j+i*3,h+11-abs(i)*2))
  band('fffff2',2,w,(j-3,h+3),(j,h+1),(j+2,h+1))
 if shade:a.fill((182,194,207),special_flags=p.BLEND_RGB_MULT)
 part=a;a=dst
 # Ink only the perimeter of the complete arm.
 outline=p.mask.from_surface(part).to_surface(setcolor=C(sea[0]),unsetcolor=(0,0,0,0))
 for d in [(-2,0),(0,-2),(2,0),(0,2)]:stamp(outline,root.x-64+d[0],root.y-64+d[1])
 stamp(part,root.x-64,root.y-64)

def pose_arm(x,y,i,view,s,brace,rest,kick,breath):
 # Arms counter the corresponding foot. Movement originates at a fixed shoulder.
 swing=i*s
 lift=round(rest*18+brace*5+kick*3-breath)
 spread=round(6*brace+5*rest)
 if view in ('front','back'):
  depth=1 if view=='front' else -1
  shoulder=(i*38,-6)
  elbow=(i*(53+spread//2),6-round(swing*depth*3)-lift//2)
  palm=(i*(64+spread),20-round(swing*depth*6)-lift)
  turn=-i*(26+spread*2)
 elif view=='down':
  if i<0:
   shoulder=(-25,-4);elbow=(-36,14-lift//2)
   palm=(-29+round(12*swing)-spread,19-lift-round(3*swing))
   turn=-15+spread*3
  else:
   shoulder=(36,-10);elbow=(52,5-lift//2)
   palm=(61+round(6*swing)+spread,19-lift-round(3*swing))
   turn=-36-spread
 elif view=='side':
  shoulder=(0,-4) if i<0 else (25,-9)
  ex=-5 if i<0 else 31
  elbow=(ex+round(5*swing),13-lift//2)
  palm=(ex+18+round(13*swing)+spread,18-lift+(3 if i<0 else -6))
  turn=-31-round(15*swing)-spread
 else:
  shoulder=(i*24+14,-8)
  elbow=(i*38+16,7+6*i-lift//2)
  palm=(i*45+18+round(swing*7)+i*spread,13+6*i-lift)
  turn=-i*35
 origin=V(x,y)
 tank_arm(origin+shoulder,origin+elbow,origin+palm,turn,view in ('side','down') and i>0)

def blastoise(t,phase,walking,recoil,brace,hit,back=False,side=False,mood=None):
 mood=mood or Expression()
 # Ground anchor (111,152); the two muzzle positions follow the same pose as the cannons.
 armor=carapace();belly=chest();gun=barrel();face=turtle_head((mood.blink or mood.rest>.55 or hit>.75) and not brace,brace>.45 or mood.rest>.48 or mood.tired>.55);paw=foot()
 if side:
  face=profile_jaw(mood.blink or mood.rest>.55 or hit>.75,brace>.45 or mood.rest>.45)
  gun=profile_barrel()
 start(222,184)
 stride=sin(phase) if walking else 0
 rise=abs(stride)*4 if walking else mood.breath*2.5+3*mood.rest-3*mood.tired
 x=round(111+stride*3-7*recoil-4*hit)
 y=round(92-rise+brace*6+2*hit)
 limb(sea,[(x-24,y+13),(x-49,y+31),(x-64,y+27+round(sin(t*3)*4))],8)
 tip=y+round(sin(t*3)*4-10*mood.notice)
 shape(sea[1],[(x-43,y+24),(x-61,tip+20),(x-77,tip+13),(x-72,tip+28),(x-62,tip+36),(x-47,y+39)],2)
 poly(sea[2],(x-44,y+26),(x-61,tip+22),(x-75,tip+16),(x-65,tip+30),(x-54,tip+34))
 path(sea[3],[(x-74,tip+16),(x-62,tip+23),(x-48,y+25)],2)
 for i in (1,-1):
  dx=round(i*stride*10)
  lift=round(10*max(0,i*cos(phase))) if walking else 0
  fx=111+i*(14 if side else 30)+dx;fy=141-4*i-lift+round(i*stride*6)
  limb(sea,[(x+19*i,y+16),(fx,fy-13)],17)
  stamp(paw,fx-22,fy-33)
 stretch=mood.rest
 view='side' if side else 'down'
 pose_arm(x,y,1,view,stride,brace,stretch,recoil,mood.breath)
 stamp(armor,x-60-5*side,y-55)
 if side:path(steel[3],[(x+7,y-44),(x+21,y-28),(x+26,y-8),(x+20,y+12)],5)
 if not back:stamp(belly,x-14+9*side,y-29)
 barrels=[]
 for ox,oy in ([(-8,-69),(-37,-50)] if side else [(0,-67),(-48,-54)]):
  gx=x+ox-round(7*recoil);gy=y+oy+round(3*recoil-5*brace)
  stamp(gun,gx,gy)
  barrels.append(V(gx+(51 if side else 41)-111,gy+(12 if side else 14)-152))
 if not back:
  tilt=round(18*stretch+11*mood.notice-8*mood.tired)
  jaw=p.transform.rotate(face,tilt)
  stamp(jaw,x+31+12*side+3*brace+5*mood.gaze*mood.notice-jaw.get_width()/2,
        y-19+3*hit-7*stretch-6*mood.notice+5*mood.tired-jaw.get_height()/2)
  pose_arm(x,y,-1,view,stride,brace,stretch,recoil,mood.breath)
 else:
  stamp(armor,x-43,y-46)
 return a,barrels

denim=pal('141930 203257 345383 48719c 7198ac')
red=pal('4c1524 8d1725 cd2934 f35941 ffc57d')
@lru_cache(None)
def boy_head(back,blink):
 start(44,36)
 bulb(brown,19,19,15,14)
 for x,y in [(3,19),(7,23),(10,25),(16,25),(22,24),(27,23)]:
  shape('552529',[(x+2,y-2),(x-2,y+5),(x+2,y+4),(x+3,y+8),(x+8,y+1)],1)
  path('a04726',[(x+2,y+1),(x+2,y+3),(x+4,y+2)])
 if not back:
  shape('e18850',[(13,12),(34,15),(34,26),(28,32),(17,29),(12,24)],2)
  poly('ffc580',(17,19),(33,19),(33,26),(28,30),(21,28))
  path('ffe4a1',[(24,26),(28,27),(32,25)])
  for x in (23,32):
   if blink:path(edge,[(x-1,23),(x+2,22)])
   else:
    box(a,white,x-2,20,5,5);box(a,'10162c',x,20,3,5)
    box(a,'2688b5',x,23,2,2);box(a,white,x,21,1,1)
    path('512326',[(x-2,18),(x+2,19)])
  path('a44627',[(27,28),(30,27)])
  shape('502124',[(8,15),(30,14),(25,20),(24,17),(18,24),(18,20),(13,25),(8,23)],1)
  path('aa502c',[(11,20),(18,17),(17,20)])
  bulb(skin,13,24,4,4)
 bulb(cloth,19,9,17,9)
 poly('284071',(4,13),(7,7),(13,4),(21,3),(27,6),(17,7),(12,14))
 path('6996bc',[(7,9),(12,5),(19,3)],2)
 path(edge,[(3,12),(13,15),(34,11)],4)
 path('329fe6',[(4,12),(13,14),(33,10)],2)
 if back:
  box(a,cloth[0],13,10,12,7);box(a,'e6bc66',13,15,12,2)
 else:
  shape('193960',[(12,15),(29,11),(42,14),(40,17),(22,17)],2)
  path('59ccff',[(16,15),(29,17),(40,16)])
  el(white,25,9,5,5);el('fa4039',25,9,4,4)
  path(edge,[(20,10),(29,8)],2);box(a,white,24,8,2,2)
 return a

@lru_cache(None)
def pack():
 start(23,27)
 bulb(brown,11,13,11,13)
 bulb('30212a 5e3022 994829 d27e35 ffb559'.split(),10,13,9,12)
 box(a,'622822',4,9,13,12)
 box(a,'bb592a',5,13,11,7)
 path('ffad52',[(4,10),(10,13),(16,10)],2)
 box(a,'362636',8,11,4,7);box(a,'ffe175',9,12,2,4)
 return a

def kaio_back(t,phase,walking,angled,order,mood):
 bag=pack()
 start(128,128)
 s=sin(phase) if walking else 0
 x=64+round(s)+2*angled
 y=62-round(2*cos(phase)**2 if walking else mood.breath*1.5)
 # Heels face the viewer. The far shoulder and foot go behind the coat.
 for i in (1,-1):
  lift=round(7*max(0,i*cos(phase))*walking)
  u=x+i*(8-2*angled)+round(i*s*9*angled)
  v=91-i*3*angled-round(i*s*(5-2*angled))-lift
  knee=(round((x+i*6+u)*.5+lift*.48*angled),v-12)
  limb(denim,[(x+6*i,y+4),knee,(u,v-4)],7)
  path('1a2942',[(u-5,v-12),(u,v-10),(u+4,v-11)],2)
  path('5879a2',[(u-4,v-10),(u-4,v-7)],2)
  bulb(cloth,u,v,8,6)
  path('e7e3cf',[(u-7,v+1),(u-4,v+3),(u+5,v+3),(u+7,v)],2)
  path(red[3],[(u-6,v-3),(u,v-1),(u+5,v-3)],2)
  if lift>3:el('24202a',u,v+2,5,2)
 def arm(i):
  sx=x+i*(13-3*angled)
  sy=y-7-i*angled*3
  sw=i*s
  ex=sx+3*i-round(sw*4*angled)
  ey=sy+9+round(sw*3)
  hand=(sx+4*i-round(sw*9*angled)+round(order*angled*10),ey+7+round(sw*4-order*14))
  limb(skin,[(ex,ey),hand],4);bulb(cloth,*hand,6,5)
  limb(blue,[(sx,sy),(ex,ey)],7)
  path('bde6f6',[(ex-5,ey-3),(ex,ey-1),(ex+5,ey-3)],2)
  if i<0:box(a,'60e3ea',hand[0]-3,hand[1]-3,5,2)
 arm(1)
 shape('15335c',[(x-14,y-10),(x,y-16),(x+13,y-10),(x+14,y+8),(x+7,y+12),(x-12,y+10)],2)
 path('3477ac',[(x-12,y-7),(x,y-9),(x+11,y-5),(x+10,y+6)],4)
 path('142239',[(x-12,y+8),(x,y+10),(x+11,y+8)],3)
 arm(-1)
 bx=x-5*angled
 stamp(bag,bx-11,y-12)
 flap=round(3*sin(t*6)+s*2)
 tip=x-21-14*angled
 shape('9d162b',[(x,y-13),(tip,y-8+flap),(tip+4,y-5+flap),(tip-2,y+flap),(x,y-8)],1)
 path('ff5335',[(tip+3,y-6+flap),(x-11,y-10),(x,y-10)],2)
 path('691b29',[(x-12,y-13),(bx,y-10),(x+12,y-13)],7)
 path('f13733',[(x-11,y-14),(bx,y-11),(x+11,y-14)],4)
 hx=x+4*angled;hy=y-25
 bulb(brown,hx,hy+2,16,11)
 for j in range(-12,13,6):
  px=hx+j
  poly('4d2222',(px-4,hy+1),(px+4,hy+2),(px+1,hy+12-abs(j)//4),(px-3,hy+8))
  path('964725',[(px-2,hy+3),(px,hy+7)],2)
 if angled:
  bulb(skin,hx+12,hy+4,4,5)
  shape('163760',[(hx+10,hy-10),(hx+24,hy-6),(hx+19,hy-3),(hx+11,hy-3)],2)
  path('69bcf4',[(hx+13,hy-6),(hx+22,hy-6)],2)
 bulb(cloth,hx,hy-7,17,11)
 poly('284071',(hx-16,hy-5),(hx-12,hy-12),(hx-4,hy-16),(hx+8,hy-14),(hx-1,hy-10),(hx-5,hy-3))
 path('6599c3',[(hx-13,hy-9),(hx-7,hy-14),(hx+1,hy-16)],2)
 path('327fc1',[(hx-16,hy-3),(hx-5,hy),(hx+7,hy),(hx+15,hy-3)],2)
 cx=hx-7*angled
 el('19151d',cx,hy,7,5)
 box(a,'985127',cx-6,hy,12,4);box(a,'ecb756',cx-6,hy,12,2)
 return a

def trainer(t,phase,walking,back,order,view="down",mood=None):
 mood=mood or Expression()
 if back:return kaio_back(t,phase,walking,view=='up',order,mood)
 head=boy_head(False,mood.blink);bag=pack()
 axial=view in ('front','back')
 if view=='front':head=front_cap(mood.blink)
 start(128,128)
 stride=sin(phase) if walking else 0
 # The shoulders, scarf and skull share one spine and heel-strike rhythm.
 lean={'side':3,'down':2,'up':2}.get(view,0)
 x=62+lean+round((1 if axial else .5)*stride+3*order)
 y=62-round(2*cos(phase)**2 if walking else mood.breath*1.5)
 for i in (1,-1):
  lift=round(8*max(0,i*cos(phase))) if walking else 0
  width=8 if axial else 3 if view=='side' else 6
  reach=0 if axial else 12 if view=='side' else 8
  depth=0 if view=='side' else -5 if back else 5
  u=62+i*width+round(i*stride*reach)
  v=91-(0 if axial else i*2)-lift+round(i*stride*depth)
  knee=(round((u+x+width*i)*.5+lift*lean*.27),v-12)
  limb(denim,[(x+6*i,y+3),knee,(u,v-3)],7)
  path('7798ad',[(knee[0]-4,v-14),(u-4,v-9),(u-2,v-6)])
  path('12223c',[(knee[0]-4,v-12),(knee[0]+2,v-10),(u-2,v-8)],2)
  bulb(cloth,u+2,v,9,6)
  path(white,[(u-5,v+1),(u+1,v+4),(u+9,v+2)],2)
  path(red[3],[(u-3,v-2),(u+3,v),(u+7,v-2)],2)
  box(a,steel[3],u+1,v-4,4,2)
 hand=(x+17+round(order*19-stride*8),y+7-round(order*21))
 elbow=(x+15+round(order*9),y-round(order*8))
 if back or mood.rest<=.01:
  limb(blue,[(x+7,y-9),elbow],7)
  limb(skin,[elbow,hand],4);bulb(cloth,*hand,6,5)
  if order>.45:limb(skin,[hand,(hand[0]+6,hand[1]-2)],2)
 shape('143764',[(x-13,y-11),(x-4,y-16),(x+10,y-12),(x+14,y+8),(x+3,y+12),(x-13,y+8)],2)
 path('328aca',[(x-10,y-8),(x-7,y+5),(x-1,y+7)],4)
 path('7ad8ff',[(x-6,y-10),(x,y-6),(x,y+6)],2)
 path('f3edd5',[(x+5,y-9),(x+6,y+6)],4)
 path('3b99e4',[(x+8,y-9),(x+11,y+6)],3)
 path(edge,[(x-10,y+6),(x+4,y+9),(x+13,y+7)],4)
 box(a,bone[4],x+3,y+7,5,4)
 if not back and not axial:stamp(bag,x-26,y-15)
 flap=round(4*sin(t*6)+stride*2)
 shape('af192f',[(x-5,y-14),(x-21,y-12),(x-39,y-19+flap),(x-34,y-11+flap),(x-40,y-8+flap),(x-24,y-5),(x-6,y-7)],1)
 path('ff5830',[(x-35,y-15+flap),(x-24,y-10),(x-13,y-10)],3)
 hand=(x-10+round(12*stride-6*order),y+10-round(6*abs(stride)))
 elbow=(x-15+round(5*stride),y)
 limb(blue,[(x-11,y-9),elbow],7)
 bulb(blue,x-12,y-7,7,8)
 path(white,[(x-18,y-7),(x-13,y-4),(x-8,y-5)],2)
 limb(skin,[elbow,hand],5)
 bulb(cloth,*hand,6,6)
 box(a,'ffbd39',hand[0]-4,hand[1]-3,5,3)
 box(a,'5df8f9',hand[0]-3,hand[1]-3,3,2)
 tilt=round(7*mood.notice-7*mood.rest)
 head=p.transform.rotate(head,tilt)
 hx=x+{"side":3,"up":2,"down":1}.get(view,0)+round(mood.notice*mood.gaze*2)
 stamp(head,hx-head.get_width()/2,y-24+round(mood.rest-mood.notice)-head.get_height()/2)
 path('6d1926',[(x-9,y-12),(x+3,y-8),(x+12,y-11)],7)
 path('ee3035',[(x-9,y-13),(x+3,y-9),(x+12,y-12)],4)
 path('ff9764',[(x-7,y-14),(x+3,y-11),(x+9,y-13)])
 if mood.rest>.01 and not back:
  k=min(1,mood.rest*1.5)
  wrist=(round(x+17+6*k),round(y+6-33*k))
  bend=(round(x+14+15*k),round(y-11*k))
  limb(blue,[(x+11,y-6),bend],5)
  limb(skin,[bend,wrist],4);bulb(cloth,*wrist,6,5)
  path(cream[3],[(wrist[0]-3,wrist[1]-3),wrist],2)
  if k>.9:limb(skin,[wrist,(wrist[0]-6,wrist[1]-3)],2)
 return a

@lru_cache(None)
def front_cap(blink):
 start(44,36)
 bulb(brown,22,18,17,15)
 bulb(skin,22,20,14,13)
 el(skin[3],22,23,12,8)
 for x in (15,29):
  if blink:line(a,edge,x-2,23,x+2,23)
  else:
   box(a,white,x-3,20,6,6);box(a,edge,x-2,20,4,6)
   box(a,'419ac6',x-2,24,3,2);box(a,white,x-1,21,1,1)
  path(brown[0],[(x-3,19),(x+3,19)])
 path('a44627',[(20,28),(24,28)])
 bulb(cloth,22,10,17,10)
 path('519acf',[(6,12),(20,11),(37,12)],2)
 shape('173b63',[(7,13),(36,13),(39,16),(31,18),(13,18),(5,16)],2)
 path('47ace9',[(8,16),(21,17),(35,16)])
 el(white,22,8,5,5);el(red[3],22,8,4,4)
 line(a,edge,17,8,26,8,2);box(a,white,21,7,2,2)
 return a

def walker(t,phase,walking,view,order=0,mood=None):
 return trainer(t,phase,walking,view in ('back','up'),order,view,mood),[]

@lru_cache(None)
def straight_head(blink,roar):
 start(68,58)
 for d in [-1,1]:
  shape(sea[2],[(34+24*d,22),(34+26*d,2),(34+9*d,12)],2)
 bulb(sea,34,28,29,22)
 bulb(bone,34,39,26,16)
 el(sea[2],34,27,26,17)
 el(sea[3],32,18,20,9)
 path(sea[4],[(14,18),(23,11),(36,10)],2)
 for d in (-1,1):
  x=34+13*d
  if not blink:
   shape(white,[(x+9*d,19),(x-7*d,27),(x-5*d,32),(x+5*d,29)],2)
   el('771c25',x-d,27,3,4);box(a,white,x-d,25,2,2)
  path(sea[0],[(x+10*d,18),(x-7*d,26)],2)
 el(sea[3],34,35,19,5)
 for x in [28,40]:el(sea[1],x,33,2,1)
 if roar:el('761f2b',34,42,16,6)
 path(edge,[(14,37),(25,41),(43,41),(54,37)],2)
 for x in (20,48):spike(x,39,0,6,2)
 return a

def rear_tank(t,phase,walking,angled,kick,brace,hurt,mood):
 global a
 start(224,188)
 stride=sin(phase) if walking else 0
 x=112+round(2*stride-5*kick)
 y=95+round(5*brace+3*hurt-3*abs(stride)-2*mood.breath)
 cx=x-15*angled
 # The projection of the shell covers the far shoulder and the bases of the legs.
 for i in (-1,1):
  fx=x+i*(30-6*angled)+round(i*stride*10*angled)
  fy=146-4*i*angled+round(i*stride*6-9*max(0,i*cos(phase))*walking)
  taper('266599',(x+19*i,y+11),(fx,fy-7),18,14)
  el(fur,fx+3*angled,fy-4,17,12)

 # Broad curved neck and ears, following the diagonal.
 hx=x+33*angled;hy=y-40-3*round(mood.notice)
 el(fur,x,y,48,41)
 taper(fur,(x+11*angled,y-13),(hx,hy),30,24)
 el(fur,hx,hy,28,25)
 for i in (-1,1):
  ex=hx+i*18
  poly(fur,(ex-10,hy-12),(ex+5*i-4*angled,hy-32),(ex+10,hy-13))
 from vale.engine.paint import sculpt
 sculpt(a,'2c6b9d',6)
 path('184363',[(hx-19,hy-12),(hx-12,hy-18),(hx+3,hy-20),(hx+13,hy-17)],3)
 path('74afcf',[(hx-15,hy-14),(hx-9,hy-17),(hx+1,hy-18)],2)
 if angled:
  path('14416e',[(hx+15,hy-11),(hx+23,hy-7),(hx+26,hy-7)],2)
  poly('f9eec5',(hx+21,hy-6),(hx+25,hy-5),(hx+23,hy-2))
  path('77bbe1',[(hx-14,hy-19),(hx-6,hy-22),(hx+5,hy-22)],2)
 for i in [-1,1]:
  fx=x+i*(30-6*angled)+round(i*stride*10*angled)
  fy=146-4*i*angled+round(i*stride*6-9*max(0,i*cos(phase))*walking)
  path('508db4',[(fx-9,fy-5),(fx-5,fy-8),(fx+5,fy-8)],3)
  path('13375c',[(fx-11,fy+3),(fx,fy+6),(fx+11,fy+3)],2)
  if angled:
   for j in range(2):spike(fx+13,fy-9+j*6,8,-2,4)
  pose_arm(x,y,i,'up' if angled else 'back',stride,brace,mood.rest,kick,mood.breath)
 # Tail tapers out of the lower back and is hidden under the shell rim.
 sway=round(6*sin(t*3))
 tx=cx-42*angled+sway
 ty=y+59-9*angled
 shape('154473',[(cx-21,y+24),(cx+12,y+27),(cx+6,y+46),(tx+7,ty),(tx-5,ty+2),(tx-6,ty-7)],2)
 poly('327dbc',(cx-18,y+33),(cx+2,y+34),(tx+4,ty-4),(tx-5,ty-1))
 path('64b4d9',[(cx-17,y+38),(tx-4,ty-4)],2)
 # Both guns point away. Only the external metal collars are visible.
 sockets=[]
 for i in (-1,1):
  base=V(cx+29*i,y-30+i*6*angled)
  end=base+V(34*angled-5*kick,-32+8*angled+6*kick)
  d=(end-base).normalize();n=d.rotate(90)
  sockets.append(end-V(112,152))
  limb(steel,[tuple(base),tuple(end)],11)
  for j,col in [(-7,'484662'),(-4,'7a8499'),(0,'a4b6c4'),(4,'eefaff'),(7,'70778d')]:
   p.draw.line(a,C(col),base+n*j,end+n*j,4)
  for k in (0,8):
   c=end-k*d
   p.draw.line(a,C('1a1c32'),c-10*n,c+10*n,4)
   p.draw.line(a,C('bfcbd5'),c-9*n-d,c+9*n-d,2)
  bulb(steel,round(base.x),round(base.y),16,15)
 # Dome with a displaced pole and curved plate boundaries.
 cy=y-8
 w=46-8*angled
 el(edge,cx,cy,w+5,51)
 ball3('e0d6bc',cx,cy,w+3,49)
 ball3('a05632',cx-3*angled,cy-2,w-2,43)
 def at(u,v):
  return (round(cx-3*angled+u*(w-2)-angled*10*(1-u*u-v*v)),round(cy-2+v*43))
 for points in [[(-.47,-.28),(0,-.53),(.48,-.33),(.52,.12),(.12,.47),(-.38,.28),(-.47,-.28)],[(0,-.53),(.05,-.96)],[(-.47,-.28),(-.82,-.42)],[(.48,-.33),(.83,-.46)],[(.52,.12),(.92,.31)],[(.12,.47),(.2,.94)],[(-.38,.28),(-.66,.69)]]:
  pts=[at(*pt) for pt in points]
  path('431e20',pts,4)
  path('ce7742',[(u,v+2) for u,v in pts],2)
 for u,v in [(-.32,-.23),(-.7,-.13),(-.42,-.68),(.2,-.73),(.56,-.13),(-.14,.55)]:
  path('d98446' if v<0 else 'a35a37',[at(u,v+.09),at(u+.05,v),at(u+.19,v-.08)],2)
  path('8e4228',[at(u+.07,v+.10),at(u+.15,v+.06)],2)
 path('fff2cd',[at(-.8,-.72),at(-.48,-.97),at(-.09,-1.07),at(.37,-1.01)],3)
 return a,sockets

def tank(t,phase,walking,view,kick=0,brace=0,hurt=0,mood=None):
 mood=mood or Expression()
 if view in ('side','down'):
  return blastoise(t,phase,walking,kick,brace,hurt,False,view=='side',mood)
 if view in ('up','back'):return rear_tank(t,phase,walking,view=='up',kick,brace,hurt,mood)
 shell_img=carapace();ch=chest();paw=foot()
 head=straight_head(mood.blink or mood.rest>.55,brace>.45 or mood.rest>.48 or mood.tired>.55)
 start(222,184)
 s=sin(phase) if walking else 0
 x=111+round(3*s);y=91+round(brace*6+kick*4+hurt*3-(4*abs(s) if walking else 2*mood.breath+4*mood.rest))
 for i in (-1,1):
  fx=111+i*30
  fy=137+round(10*i*s-9*max(0,i*cos(phase))*walking)
  limb(sea,[(x+i*20,y+15),(fx,fy-9)],17)
  stamp(p.transform.flip(paw,i<0,False),fx-26,fy-30)
 stamp(shell_img,x-49,y-52)
 stamp(ch,x-35,y-30)
 sockets=[]
 for i in (-1,1):
  pose_arm(x,y,i,'front',s,brace,mood.rest,kick,mood.breath)
  u=x+i*36;v=y-54+round(kick*4)
  bulb(steel,u,v+5,15,21);bulb(steel,u,v,14,15)
  el(edge,u,v,10,11);el('303249',u,v+4,7,5)
  sockets.append(V(u-111,v-152))
 stamp(head,x-34+4*mood.gaze*mood.notice,y-51-5*mood.notice-4*mood.rest+4*mood.tired)
 return a,sockets

from vale.engine.paint import volume, finish, tint
fur='c69766'
shadow_fur='805037'
ivory='ecd693'
def ball3(c,x,y,w,h):
 volume(a,c,x,y,w,h)

def taper(c,p1,p2,r1,r2):
 d=V(p2)-V(p1)
 if not d:return
 n=d.normalize().rotate(90)
 if n.x>0:n=-n
 for i in range(2*max(r1,r2)+1):
  k=i/max(r1,r2)-1
  light=.49+.58*m.sqrt(max(0,1-k*k))+.18*k
  p.draw.line(a,tint(c,round(light*12)/12),V(p1)+n*k*r1,V(p2)+n*k*r2,2)
 ball3(c,*p2,r2,r2)

def branch(origin,d,scale,charged):
 def pt(u,v):return (round(origin[0]+d*u*scale),origin[1]+v)
 paths=[
 [(0,2),(6,-8),(14,-11),(20,-17),(20,-26),(16,-35)],
 [(7,-9),(2,-18),(3,-27),(8,-32)],
 [(13,-11),(24,-9),(32,-14),(34,-21)],
 [(19,-22),(28,-25),(30,-31)]]
 for width,color in [(7,'53361d'),(5,'c6a04f'),(3,'ffe9a0')]:
  for path1 in paths:
   pts=[pt(u,v) for u,v in path1]
   path(color,pts,width)
   for q in pts:dot(a,color,*q,width//2)
 u,v=pt(11,-21)
 ball3('8e49d6' if charged else '191721',u,v,6,6)
 el('918199',u-2,v-2,2,1)
 return V(u,v)

@lru_cache(None)
def stag_head(view,blink,tilt,charge):
 start(128,94)
 profile=view=='side';reverse=view in ('back','up')
 straight=view in ('front','back')
 k=0 if straight else 1 if profile else .55
 if profile:
  # Far rack is partly occluded and offset upwards, like the far legs.
  orbs=[branch((61,43),-1,.65,charge)]
  orbs.append(branch((65,47),-1,.96,charge))
 else:
  orbs=[branch((72,45),1,1-k*.6,charge),branch((55,46),-1,1,charge)]
 if not profile:
  for i in (-1,1):
   taper(shadow_fur,(64+13*i,52),(64+23*i,57+tilt*i),6,4)
   path('724330',[(64+14*i,53),(64+22*i,56+tilt*i)],2)
 el(fur,64,57,16,16)
 path('e6b979',[(52,51),(58,44),(67,43)],3)
 if not reverse:
  snout=64+round(k*15)
  taper(fur,(65,57),(snout,69),13,10)
  el('734630',snout,71,12,10)
  el('f1d19a',snout,70,11,9)
  nose=snout+round(4*k)
  el('43202a',nose,67,9 if profile else 11,7)
  el('784132',nose,65,8 if profile else 10,6)
  el('bd7951',nose-2,62,5,2)
  path('462d24',[(snout-7,75),(snout,77),(snout+6,75)])
  for i in (-1,1):
   if profile and i==1:continue
   x=64+round(9*k)+i*(6 if profile else 9)
   if not blink:
    el('f9ebc2',x,57,5,4);el('201721',x+round(k),57,3,4);box(a,white,x-1,55,2,2)
   path('513122',[(x-4,54-i),(x+4,55+i)],2)
 if profile:
  ball3(shadow_fur,52,56,6,12)
  ball3(fur,52,54,5,10)
  path('946243',[(49,54),(50,61),(54,63)])
 return a,orbs

def stag(t,phase,walking,view,shock=0,ram=0,mood=None):
 global a
 mood=mood or Expression()
 axial=view in ('front','back')
 away=view in ('back','up')
 side=view=='side'
 graze=mood.rest if not away else 0
 face,orbs=stag_head(view,mood.blink or shock>.65 or graze>.85,round(sin(t*4)+3*mood.notice*sin(t*16)),ram>.2)
 start(238,200)
 x=112-round(5*shock) if not axial else 119
 y=124+round(1.5*mood.breath+3*ram+2*mood.tired-3*abs(sin(phase))*walking)
 r=16 if axial else 27 if side else 27
 feet=[]
 def leg(i,j):
  wave=phase+(i+j)*m.pi/2
  lift=round(12*max(0,cos(wave))) if walking else 0
  step=round(11*sin(wave)) if walking else 0
  u=x+(i*(10+j*2) if axial else j*(r-7)-i*(4 if side else 7))
  v=163+i*5+j*(6 if axial else 0 if side else 3)
  fx=u+(0 if axial else step)+j
  fy=v-lift+round(step*(.6 if axial else .23))
  if j>0 and i<0:fy-=round(12*ram)
  bend=(u+round((fx-u)*.42)-j*2,fy-15)
  color=fur if i>0 else shadow_fur
  taper(color,(u,y),bend,7,4)
  taper(color,bend,(fx,fy-3),4,3)
  if i>0:feet.append((fx,fy))
  ball3('29212a',fx+int(not axial),fy,5,4)
  path('14151b',[(fx-3,fy+2),(fx+5,fy+2)],2)
 for j in [-1,1]:leg(-1,j)
 tx=x if axial else x-r-6
 ty=y-4+round((2+3*mood.notice)*sin(t*4)-4*graze)
 hx=x if axial else x+r+4
 hy=y-101+round(1.3*sin(t*2.4)+6*ram-4*shock+6*mood.tired-5*mood.notice)
 hx+=round((10*graze if not axial else 0)+3*mood.notice)
 hy+=round(65*graze)
 angle=round(-40*graze+9*mood.notice-7*mood.tired) if not axial else 0
 turned=p.transform.rotate(face,angle)
 center=V(hx,hy+47)
 def crown():stamp(turned,*(center-V(turned.get_size())/2))
 # Fuse the neck, flank, near legs and shoulders before computing light.
 base=a
 start(238,200)
 el(fur,x,y,r+3,15)
 nx=x if axial else x+r-7
 hip=x if axial else x-r+9
 el(fur,hip,y,14,16)
 el(fur,nx,y-2,14,18)
 top=V(hx,hy+56)
 if not away and graze>.1:
  top=center+V(0,9).rotate(-angle)
 taper(fur,(nx,y-5),top,13,9)
 if away:el(fur,hx,hy+57,16,16)
 for j in [-1,1]:leg(1,j)
 from vale.engine.paint import sculpt
 sculpt(a,fur,5)
 if not axial:
  for u,v in [(-11,-9),(-3,-5),(4,-10)]:
   el('966944',x+u,y+v,3,2)
  path('875232',[(x-12,y+12),(x,y+14),(x+10,y+13)],3)
  path('ffdfa1',[(x-12,y+9),(x,y+11),(x+10,y+10)],4)
  path('f1c585',[(x-19,y-10),(x-12,y-13),(x-4,y-13)],2)
  if not away and not graze:
   path('8b5935',[(nx+9,y-5),(nx+10,y-15),(nx+12,y-23)],2)
 for fx,fy in feet:
  ball3('241f24',fx+int(not axial),fy,5,4)
  path('15131c',[(fx-3,fy+2),(fx+5,fy+2)],2)
 skin=a;a=base
 if not away and not axial:ball3('bf986c',tx-1,ty,10,11)
 stamp(skin,0,0)
 if away:
  # Keep the antlers and ears in front of the continuous nape.
  overlay=turned.copy()
  p.draw.ellipse(overlay,(0,0,0,0),(overlay.get_width()//2-15,overlay.get_height()//2-2,30,32))
  stamp(overlay,*(center-V(overlay.get_size())/2))
  tx=x if axial else hip-10
  path('744530',[(tx+5,ty-6),(tx+10,ty),(tx+7,ty+8)],2)
  el('82502e',tx,ty+2,11,11)
  el('c99460',tx,ty,10,10)
  el('efc184',tx-2,ty-4,7,4)
 else:crown()
 return a,[center-V(119,172)+(o-V(64,47)).rotate(-angle) for o in orbs]

def stantler(t,flinch=0,lunge=0):
 img,_=stag(t,0,False,'down',flinch,lunge)
 return img.subsurface(img.get_bounding_rect()).copy()

@lru_cache(1)
def get_deer():
 return stantler(1)

from functools import partial
from vale.actors.turtles import turtle
from vale.actors.nurse import attendant
from vale.engine.spritesheet import has_spritesheet, make_spritesheet_draw, _metadata

def _rig(name, fallback_draw):
 cfg = rig_params(name)
 t = cfg['temperament']
 if has_spritesheet(name):
  draw_fn, meta = make_spritesheet_draw(name)
  return Rig(
   draw_fn,
   cfg['speed'],
   cfg['stride'],
   meta['anchor'],
   tuple(cfg['shadow']),
   cfg['tag'],
   Temperament(t['breaths'], t['first_rest'], t['duration'], t['curiosity'], t['blink']),
   pixel_step=meta.get('pixel_step', cfg.get('pixel_step', 2)),
   pre_finished=True,
   hovering=meta.get("hovering", False),
   cardinal=meta.get("layout")=="cardinal",
   gait_frames=16 if name=="trainer" else 4,
  )
 if fallback_draw is None:raise FileNotFoundError(f"Sprites obrigatórios para {name}")
 return Rig(
  fallback_draw,
  cfg['speed'],
  cfg['stride'],
  cfg['anchor'],
  tuple(cfg['shadow']),
  cfg['tag'],
  Temperament(t['breaths'], t['first_rest'], t['duration'], t['curiosity'], t['blink']),
  pixel_step=cfg.get('pixel_step', 2),
 )

RIGS={
 'bulbasaur': _rig('bulbasaur',None),
 'geodude': _rig('geodude',None),
 'trainer': _rig('trainer', walker),
 'blastoise': _rig('blastoise', tank),
 'stantler': _rig('stantler', stag),
 'squirtle': _rig('squirtle', partial(turtle, adult=False)),
 'wartortle': _rig('wartortle', partial(turtle, adult=True)),
 'attendant': _rig('attendant', attendant),
}

for sid in get_catalog().species:
 if sid not in RIGS:RIGS[sid]=_rig(sid,None)
for sid in get_catalog().megas:
 RIGS[sid]=replace(_rig(sid,None),tag=_metadata(sid)['tall']-6)


# A younger trail guide uses the trainer gait with a green field uniform.
def route_guide(*args, **kwargs):
    import pygame as pg
    image, _ = RIGS["trainer"].draw(*args, **kwargs)
    image = pg.transform.scale_by(image, 0.875)
    pixels = pg.surfarray.pixels3d(image)
    red, green, _ = pixels.transpose(2, 0, 1)
    scarf = (red > green * 2.65) & (red > 60)
    red[scarf], green[scarf] = green[scarf], red[scarf] * 0.77
    return image, []


RIGS["route_guide"] = replace(
    RIGS["trainer"], draw=route_guide, anchor=68, tag=58,
    shadow=(17, 6), speed=85, stride=RIGS["trainer"].stride * 0.875,
)

from vale.actors.residents import resident_rigs
RIGS.update(resident_rigs())
