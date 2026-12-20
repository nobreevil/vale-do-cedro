from vale.engine.forest import *

def woodland(s,cam,t):
 # Ripples along either side of the bridge.
 for i in range(40):
  x=(463 if i%2 else 803)+i*37%91
  y=103+(i*53%48)
  phase=t*2.1+i*127
  if sin(phase)>.55:
   q=V(x+7*cos(phase),y+sin(phase))-cam
   line(s,'70c4ed' if i%4 else 'e0faff',*q,q.x+2+4*sin(phase),q.y)
 for i in range(27):
  pos=V((i*421+19*t+sin(i+t*1.4)*13)%1536,(i*257+26*t+sin(t+i)*7)%1024)-cam
  if not s.get_rect().collidepoint(pos):continue
  q=pos+V(6,13)
  line(s,'36431e',*q,q.x+4,q.y-1,2)
  d=V(4,0).rotate(38*sin(t*3+i))
  p.draw.line(s,C('799b26'),pos-d,pos+d,3)
  p.draw.line(s,C('eac146' if i%3 else 'cff568'),pos-d,pos+V(0,-2),2)

def shade(s,q,img,anchor):
 # Project the current pose to the ground, lit from upper left.
 w,h=img.get_size()
 mask=p.mask.from_surface(img)
 black=mask.to_surface(setcolor=(14,18,9,52),unsetcolor=(0,0,0,0))
 flat=p.transform.scale(black,(w,round(h*.28)))
 projected=blank(w+flat.get_height()+4,flat.get_height()+4)
 for y in range(flat.get_height()):
  projected.blit(flat,(y+2,y+2),(0,flat.get_height()-1-y,w,1))
 projected=p.transform.box_blur(projected,2)
 s.blit(projected,(q.x-w//2-2,q.y-(h-anchor)*.28-2))

def glimmer(s,pt,r,c):
 surf=blank(2*r,2*r)
 for j in range(1,10):
  p.draw.circle(surf,(*c,j*j),(r,r),max(1,int(r*(1-j*.095))))
 s.blit(surf,pt-V(r,r),special_flags=p.BLEND_ALPHA_SDL2)

def draw_butterfly(s,pt,t):
 x,y=map(round,pt)
 span=round(3+10*abs(sin(17*t)))
 shadow(s,x+16,y+74,span,3)
 for sign in (-1,1):
  for dy,size in [(-1,1),(4,.65)]:
   u=round(sign*span*size)
   wing=[(x,y+dy),(x+u//2,y+dy-6),(x+u,y+dy-8),(x+u,y+dy-2),(x+u//2,y+dy+4)]
   p.draw.polygon(s,C('ff9929' if dy<0 else 'ff5725'),wing)
   p.draw.lines(s,C('25142a'),True,wing,2)
   dot(s,'fff8bc',x+round(u*.77),y+dy-4,1)
 line(s,'271327',x,y-5,x,y+6,2)
