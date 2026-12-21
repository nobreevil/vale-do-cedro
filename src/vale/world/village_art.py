"""Shared outdoor coordinates. The bridge joins the two banks at world Y zero."""
from vale.gameplay.combat import *
from vale.catalog import get_catalog
from vale.paths import map_path
_MAPS = get_catalog().maps
OFFSET=V(*_MAPS['praca_cedro']['offset'])
def world(x,y):return V(x,y)+OFFSET
@lru_cache(None)
def scenery(hall):
 img_name=_MAPS['centro_pokemon' if hall else 'praca_cedro']['image']
 img=p.image.load(map_path(img_name)).convert()
 if hall:return p.transform.smoothscale(img,(1100,733))
 # The two riverbanks overlap. Vary the edge at the waterline and
 # keep the lower bridge's timber caps in the foreground.
 bank=img.convert_alpha()
 for x in range(1536):
  u=x-75
  edge=1005+int(7*sin(x*.047)+3*sin(x*.17))
  if 558<u<810:edge=1011
  if abs(u-586)<15 or abs(u-782)<15:edge=1007
  for y in range(edge-6,1024):
   bank.set_at((x,y),(*img.get_at((x,y))[:3],max(0,min(255,int((edge+6-y)*21)))))
 return bank
def plaza(q):
 x,y=q-OFFSET
 if 696<=x<=826 and 418<=y<1024:return True
 if 1130<=q.x<=1240 and -449<=q.y<=-370:return True
 if y<476 or y>846:return False
 if not 188<x<1330:return False
 if y<500 and (x<284 or x>1178 or 508<x<941):return False
 if y>801 and (x<287 or x>1220):return False
 if ((x-377)/139)**2+((y-688)/105)**2<1:return False
 if x>1160 and y<756 and y>577:return False
 return True
def bank(s,cam,t):
 if cam.y>=101:return
 # Ripples on the basin and droplets falling from the spouts.
 for x,y in [(337,665),(354,677),(377,684),(399,672),(416,664)]:
  q=world(x,y)-cam
  for i in range(6):
   v=(t*1.85+i/6)%1
   dot(s,'ccfffe',q.x+sin(i*51+t*3)*2,q.y-47*(1-v*v),1)
   dot(s,'b6f7ff',q.x+8*sin(i*42)*v,q.y-21*v*(1-v),1)
  ripple(s,q,4+6*((t*2+x)%1),'b4ffff',.45)
 for j in range(52):
  x=110+(j*73)%1250
  y=460+(j*49)%360
  u=(j*.37+.32*t)%1
  if u>.52:continue
  q=world(x+21*sin(t+j),y+106*u)-cam
  line(s,'532e22',*q,q.x+4,q.y+2,2)
  line(s,'e6ab35' if j%2 else 'bbbc35',q.x,q.y-1,q.x+3,q.y,2)
