from vale.engine.forest import *
def attendant(t,phase,walking,view,mood=None):
 s=blank(72,102)
 def tile(x,y,w,h,c):
  box(s,c,x,y,w,h)
 ink='291b2c'
 dy=round(mood.breath) if mood else 0
 for i in [-1,1]:
  x=36+i*9
  y=83+round(4*i*sin(phase)*walking)
  tile(x-6,y-20,12,26,ink);tile(x-4,y-18,8,19,'275461')
  oval(s,ink,x,y,8,6);oval(s,'e3d8c6',x,y-2,6,3)
 tile(18,45+dy,36,26,ink);tile(20,46+dy,32,22,'358f90')
 tile(23,47+dy,26,19,'7de3ca')
 for i in [-1,1]:
  x=36+17*i
  oval(s,ink,x,56+dy,7,13);oval(s,'399c96',x,54+dy,5,10)
  oval(s,'f3ae7b',x,63+dy,5,4)
 if view not in ('up','back'):
  p.draw.polygon(s,C('fffae7'),[(26,44+dy),(46,44+dy),(36,59+dy)])
  tile(41,55+dy,7,6,'ffeedf');tile(42,57+dy,5,2,'d45339')
 x=36+int(view in ('side','down','up'))*4
 y=32+dy
 for u in [-1,1]:
  dot(s,ink,x+16*u,y+4,10);dot(s,'754036',x+16*u,y+4,8)
 dot(s,ink,x,y,22);dot(s,'653332',x,y,20)
 if view not in ('up','back'):
  f=6 if view=='side' else 3 if view=='down' else 0
  oval(s,'c97557',x+f,y+6,16,14);oval(s,'ffbd8e',x+f,y+5,15,13)
  for u in [-1,1]:
   if f==6 and u==1:continue
   z=x+f*2+u*7
   oval(s,ink,z,y+5,2,1 if mood and mood.blink else 4)
   tile(z-1,y+2,2,2,'ffffe8')
   tile(z-3,y+10,5,2,'ea8665')
  line(s,'8e3d42',x+f*2-3,y+12,x+f*2+3,y+12,2)
  oval(s,'703931',x-10,y-6,10,8);oval(s,'814133',x+7,y-8,12,8)
  line(s,'c57547',x-15,y-7,x-8,y-11,2)
 tile(x-15,y-21,30,11,ink);tile(x-13,y-19,26,9,'fff9e2')
 tile(x-2,y-20,4,10,'d74a43');tile(x-5,y-17,10,4,'d74a43')
 if view=='front':
  s.fill((0,0,0,0),(0,0,72,65))
  im=portrait(67)
  s.blit(im,im.get_rect(midtop=(36,5+dy)))
  if mood and mood.blink:
   for x in (31,38):line(s,'58271c',x,22+dy,x+3,22+dy,1)
 return s,[]

from functools import lru_cache
from vale.paths import portrait_path
@lru_cache(1)
def original():
 art=p.image.load(portrait_path('lia-centro.png'))
 if p.display.get_surface() is not None:
  art=art.convert_alpha()
 return art.subsurface(art.get_bounding_rect(60)).copy()
@lru_cache(8)
def portrait(h):
 art=original()
 from vale.engine.stage import shrink
 return shrink(art,(round(art.get_width()*h/art.get_height()),h))
