"""Five directional drawings plus mirrored poses for the two smaller partners."""
from vale.engine.forest import *
from vale.engine.paint import volume,sculpt
from vale.engine.behavior import Expression

def turtle(t,phase,walking,view,kick=0,brace=0,hurt=0,mood=None,adult=False):
 e=mood or Expression()
 a=blank(200,168)
 # Local coordinates in a common skeleton, origin between the feet
 scale=1.24 if adult else 1
 def pos(x,y):return round(100+x*scale),round(144+y*scale)
 def el(c,x,y,w,h,lit=False):
  (volume if lit else oval)(a,c,*pos(x,y),max(1,round(w*scale)),max(1,round(h*scale)))
 def path(c,points,w=2):
  p.draw.lines(a,C(c),False,[pos(*q) for q in points],round(w*scale))
 def poly(c,points):p.draw.polygon(a,C(c),[pos(*q) for q in points])
 ink='202037';skin='749ddd' if adult else '61c3d8'
 pale='bfdeff' if adult else 'a2f2fa'
 def bulb(c,x,y,w,h):
  el(ink,x,y,w+1.5,h+1.5);el(c,x,y,w,h,True)
 f={'front':0,'down':.69,'side':1,'up':.69,'back':0}[view]
 d={'front':1,'down':.71,'side':0,'up':-.71,'back':-1}[view]
 stride=sin(phase)*walking
 bounce=(1-abs(stride))*2*walking
 x=f*(brace*2-kick*3-hurt*4)
 y=-29-bounce-e.breath+brace*2+e.rest*4+hurt*3
 def limb(points,radii,bend=(0,0)):
  nonlocal a
  patch=blank(200,168)
  for j in range(9):
   k=j/8
   center=V(points[0]).lerp(points[1],k)+V(bend)*(4*k*(1-k))
   dot(patch,skin,*pos(*center),round(scale*(radii[0]*(1-k)+radii[1]*k)))
  sculpt(patch,skin,3)
  mask=p.mask.from_surface(patch)
  border=mask.to_surface(setcolor=C(ink),unsetcolor=(0,0,0,0))
  for off in [(0,2),(-1,0),(1,0),(0,-1)]:a.blit(border,off)
  a.blit(patch,(0,0))
 def tail():
  tx=x-32*f+9*min(0,d)+2*sin(3*t); ty=y+6-2*d+2*sin(3*t)
  limb([(x-11*f,y+13),(tx,ty)],[5,7])
  if adult:
   bulb(pale,tx-8,ty-5,10,10)
   bulb(pale,tx+3,ty-7,12,12)
   bulb(pale,tx+5,ty+2,10,9)
   el(pale,tx-2,ty-4,13,11,True)
   path('7795c7',[(tx-13,ty-5),(tx-10,ty-11),(tx-4,ty-12),(tx,ty-8),(tx-4,ty-5)])
  else:bulb(skin,tx,ty-3,11,11)
  path('3b6190',[(tx+9,ty-4),(tx+7,ty+2),(tx+1,ty+5),(tx-5,ty+3),(tx-6,ty-2),(tx-2,ty-5),(tx+2,ty-4),(tx+2,ty-1)])
 dark='345183' if adult else '286386'
 mid='547cc2' if adult else '4295b3'
 def piece(origin,points,c,edge=None,width=2):
  pts=[(origin[0]+u,origin[1]+v) for u,v in points]
  poly(c,pts)
  if edge:path(edge,pts+[pts[0]],width)
 def foot(s):
  k=stride*s
  lift=max(0,cos(phase)*s)*walking
  xx=x-15*s*d+f*(1+3*s+10*k)
  yy=-5+d*3*k-5*lift+s*f
  hip=(x-12*s*d+4*f,y+14+s*f*2)
  limb([hip,(xx,yy)],[8,6],(2*f,-1))
  toe=xx+4*f-s*d*2
  el(dark,toe,yy,9,6);el(skin,toe,yy-1,8,5,True)
  if d>=0:
   for h in (-1,0,1):
    u=toe+5*f+h*(4-2*f)
    v=yy+3-abs(h)-f*h*2
    if adult:piece((u,v),[(-2,-1),(2,-2),(2*f,3)],'ffefce')
    else:el(pale,u,v,1.4,1.2)
 def arm(s):
  swing=-stride*s
  ax=x-s*d*18+f*8
  ay=y-10+s*f*3
  if view in ('front','back'):
   bx=x-s*d*(31+2*cos(phase)*walking)
   by=y+3+6*swing*d
  elif view=='down':
   bx=x+(-23 if s==1 else 34)+6*swing
   by=y+(6 if s==1 else -3)+5*swing
  elif view=='up':
   bx=x+(34 if s==1 else -9)+6*swing
   by=y+(1 if s==1 else -10)-4*swing
  else:
   bx=x+(25 if s==1 else 30)+9*swing
   by=y+(2 if s==1 else -6)-abs(swing)*3
  bx+=f*brace*5
  by+=e.rest*3-7*brace
  # Join the shoulder and tapered forearm before lighting the skin.
  bend=V(-s*d*3-f*3,-2+f*4)
  limb([(ax,ay),(bx,by)],[7,5.5],bend)
  el(skin,bx,by,6,5,True)
  unit=(V(bx,by)-V(ax,ay)).normalize()
  for h in (-1,0,1):
   tip=V(bx,by)+unit.rotate(36*h)*(7 if h else 8)
   root=V(bx,by)+unit.rotate(36*h)*3
   perp=unit.rotate(90+36*h)*2
   poly('fff6db' if adult else pale,[root-perp,root+perp,tip])
 def head():
  hx=x+f*(15+2*brace)+e.gaze
  hy=y-29+3*e.rest+2*e.tired-e.notice+hurt*2
  H=hx,hy
  if adult:
   for s in [-1,1]:
    if f==1 and s==1:continue
    ex=hx+12*s*abs(d)-7*f
    slope=s*(1-f*.65)-f*.72
    def ear(u,v):return (ex+slope*v*.56+u*s,hy-7-v+sin(t*3)*v*.045)
    pts=[ear(u,v) for u,v in [(-5,-2),(-8,8),(-7,14),(-3,20),(3,24),(6,24),(5,14),(9,16),(7,8),(4,3)]]
    poly(pale,pts);path(ink,pts+[pts[0]],2)
    poly('789aca',[ear(-4,0),ear(-4,10),ear(2,20),ear(3,7)])
    path('efffff',[ear(-6,10),ear(-4,16),ear(3,23)],1.5)
  # Flatten the crown and narrow the jaw into the neck.
  shape=[(-18,3),(-17,-5),(-13,-11),(-7,-14),(4,-15),(11,-13),(16,-8),(18,0)]
  if view=='side':shape+=[(22,4),(22,8),(16,13),(6,15),(-6,13),(-14,9)]
  elif view=='up':shape+=[(21,2),(19,7),(12,11),(3,13),(-7,12),(-15,9)]
  elif view=='back':shape+=[(17,6),(11,10),(7,14),(-7,14),(-11,10),(-16,7)]
  else:shape+=[(18+2*f,6),(13+2*f,12),(6,15),(-6,15),(-14,11),(-18,6)]
  piece(H,shape,dark,ink)
  piece(H,[(-16,4),(-15,-5),(-10,-11),(-6,-13),(5,-14),(12,-11),(16,-5),(16,4),(10,9),(0,11),(-10,9)],mid)
  piece(H,[(-16,1),(-14,-6),(-8,-12),(4,-13),(12,-10),(14,-5),(11,1),(4,5),(-7,6),(-14,4)],skin)
  path(pale,[(hx-12,hy-6),(hx-7,hy-10),(hx,hy-11)],1.6)
  if d<0:
   path(dark,[(hx-9,hy+8),(hx-3,hy+10),(hx+6,hy+9)],2)
   if f:
    piece(H,[(15,-4),(18,0),(20,3),(15,6)],skin)
    el(ink,hx+16,hy-1,2,4);el("ffffff",hx+16,hy-2,1,1)
   return hx+17*f,hy+4
  mx=hx+15*f;my=hy+9
  piece(H,[(-14+10*f,4),(8+9*f,1),(15+6*f,5),(13+5*f,9),(6+6*f,13),(-6+7*f,13),(-14+10*f,9)],skin)
  for s in [-1,1]:
   if f==1 and s==1:continue
   ex=hx+7*f+s*10*d;ey=hy
   w=4.6 if s==-1 or f==0 else 3.2
   if hurt>.6 or e.blink:
    path(ink,[(ex-w,ey),(ex,ey+2),(ex+w,ey)]);continue
   el(ink,ex,ey,w+1,6.8)
   el('fffdf4',ex,ey+1,w,6)
   ex+=f
   el('261827',ex,ey,w*.8,5.9)
   el('a75b37' if adult else 'b33e56',ex,ey+3,w*.7,2)
   el('ffffff',ex-1,ey-2,1.6,2)
   if adult:
    poly(skin,[(ex-6*s,ey),(ex+5*s,ey-8),(ex-6*s,ey-9)])
    path(ink,[(ex-5*s,ey),(ex+5*s,ey-7)])
  if brace>.45 or kick>.2:
   el(ink,mx,my,5,4);el('df7177',mx,my+1,3,1.5)
  else:
   path(ink,[(mx-9,my-2),(mx-6,my),(mx+1,my+1),(mx+max(4,9*d),my-2)],1.8)
   if adult:
    for h in ([-1,1] if d else [-1]):
     piece((mx+6*h,my),[(-2,0),(0,4),(1,0)],'fffaf0')
  for h in [-1,1]:el(dark,mx+3*h*d,my-4,1,1)
  return mx,my
 if d>=0:tail()
 foot(-1)
 if view not in ("front","up"):arm(-1)
 if not f or d<0:foot(1)
 if d<0:
  arm(1)
  mx,my=head()
 sx=x-4*f
 bulb('fff3d9',sx,y,23,21)
 if d<1:
  bulb('aa532c',sx,y,20,18)
  pts=[(sx-2*f+11*sin(j*m.pi/3),y-11*cos(j*m.pi/3)) for j in range(6)]
  path('592b2c',pts+[pts[0]])
  for j,(u,v) in enumerate(pts):path('592b2c',[(u,v),(sx+20*sin(j*m.pi/3),y-18*cos(j*m.pi/3))])
  path('f29a4e',[(u,v+2) for u,v in [pts[5],pts[0],pts[1]]],1.4)
 if d>=0:
  bx=x+12*f
  w=round(20-10*f*f)
  bulb('ffdb91',bx,y,w,18)
  for off in [-5,5]:
   path('aa7144',[(bx-w+2,y+off-2),(bx+f*5,y+off+1),(bx+w-2,y+off-2)],1.6)
  path('b68251',[(bx+f*6,y-12),(bx+f*7,y+4),(bx+f*4,y+15)],1.4)
 if f and d>=0:foot(1)
 if d>=0:
  if not f:arm(-1)
  arm(1)
  mx,my=head()
 else:tail()
 return a,[V(pos(mx,my))-V(100,144)]
