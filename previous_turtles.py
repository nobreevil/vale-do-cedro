"""Five directional drawings plus mirrored poses for the two smaller partners."""
from forest import *
from paint import volume,sculpt
from behavior import Expression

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
 bounce=abs(stride)*3
 x=f*(brace*2-kick*3-hurt*4)
 y=-26-bounce-e.breath+brace*2+e.rest*4+hurt*3
 def limb(points,radii):
  nonlocal a
  patch=blank(200,168)
  for j in range(9):
   k=j/8
   center=V(points[0]).lerp(points[1],k)
   dot(patch,skin,*pos(*center),round(scale*(radii[0]*(1-k)+radii[1]*k)))
  sculpt(patch,skin,3)
  mask=p.mask.from_surface(patch)
  border=mask.to_surface(setcolor=C(ink),unsetcolor=(0,0,0,0))
  for off in [(0,2),(-1,0),(1,0),(0,-1)]:a.blit(border,off)
  a.blit(patch,(0,0))
 def tail():
  tx=x-30*f+7*min(0,d)+4*sin(3*t); ty=y+4-7*d+2*sin(3*t)
  limb([(x-9*f,y+11),(tx,ty)],[7,9])
  if adult:
   bulb(pale,tx-9,ty-5,12,12)
   bulb(pale,tx+4,ty-8,14,14)
   bulb(pale,tx+6,ty+2,12,10)
   el(pale,tx-2,ty-4,15,13,True)
   path('7795c7',[(tx-13,ty-5),(tx-10,ty-11),(tx-4,ty-12),(tx,ty-8),(tx-4,ty-5)])
  else:bulb(skin,tx,ty-3,12,13)
  path('3b6190',[(tx+9,ty-4),(tx+7,ty+2),(tx+1,ty+5),(tx-5,ty+3),(tx-6,ty-2),(tx-2,ty-5),(tx+2,ty-4),(tx+2,ty-1)])
 def foot(s):
  k=stride*s
  xx=x+s*14*d+f*(3+5*s+8*k)
  yy=-5+d*4*k-5*max(0,s*cos(phase))*walking+3*s*f
  limb([(x+s*12*d+6*f,y+12+s*f*3),(xx,yy)],[8,7])
  el(skin,xx+2*f,yy,9,6,True)
  if adult and d>=0:
   for h in (-1,1):
    u=xx+6*f+h*3*d
    poly('fff5dd',[(u-2,yy+2),(u+1+3*f,yy+6),(u+2,yy+1)])
 def arm(s):
  ax=x+s*d*16+3*f; ay=y-7+s*f*4
  bx=x+s*d*28+f*(10-12*stride*s+brace*9)
  by=y-1+s*f*5-7*brace+3*stride*s+e.rest*3
  limb([(ax,ay),(bx,by)],[7,6])
  for h in (-1,0,1):
   u=bx+4*(s*d+f)+h*3*f
   v=by+3+h*3*d
   el('eff5f7' if adult else skin,u,v,2,2)
 if d>=0:tail()
 foot(-1)
 if f>.5:arm(-1)
 if f<.5:foot(1)
 # Shell, rim and plastron
 bulb('faf1cd',x-3*f,y,21,21)
 if d<1:
  sx=x-6*f
  bulb('a45232',sx,y-1,18,19)
  pts=[(sx-3*f+10*cos(j*m.pi/3),y-1+10*sin(j*m.pi/3)) for j in range(6)]
  path('5b3031',pts+[pts[0]])
  for j,(u,v) in enumerate(pts):path('5b3031',[(u,v),(sx+18*cos(j*m.pi/3),y-1+18*sin(j*m.pi/3))])
  path('e79650',pts[3:6],1)
 if d>=0:
  bx=x+9*f
  w=round(18-6*f*f)
  bulb('ffe2a0',bx,y,w,18)
  for off in [-5,5]:
   path('ac7444',[(bx-w+2,y+off-2),(bx+f*5,y+off+1),(bx+w-2,y+off-2)],1.4)
  path('b68251',[(bx+f*6,y-12),(bx+f*7,y+4),(bx+f*4,y+15)],1.4)
 if f>.5:foot(1)
 if f<.5:arm(-1)
 arm(1)
 hx=x+f*(12+2*brace)+e.gaze*1.4
 hy=y-28+3*e.rest+2*e.tired-e.notice+hurt*2
 if adult:
  for s in [-1,1]:
   if f==1 and s==1:continue
   ex=hx+14*s*abs(d)-7*f
   slope=s*(1-f*.75)-f*.78
   def ear(u,v):return (ex+slope*v*.60+u,hy-8-v+sin(t*3)*v*.06)
   points=[ear(u,v) for u,v in [(-5,0),(-7,11),(-4,18),(0,24),(6,17),(8,8),(5,0)]]
   poly(pale,points);path(ink,points,2)
   poly('789aca',[ear(-4,2),ear(-2,14),ear(0,19),ear(4,6)])
   path('efffff',[ear(-5,10),ear(-3,17),ear(0,22)],1)
 bulb(skin,hx,hy,21,19)
 el(pale,hx-6,hy-13,6,1.6)
 mx=hx+14*f;my=hy+11
 if d>=0:
  el(skin,hx+6*f,hy+7,17,9,True)
  for s in [-1,1]:
   if f==1 and s==1:continue
   ex=hx+9*f+s*11*d;ey=hy+1
   if hurt>.6 or e.blink:
    path(ink,[(ex-4,ey),(ex,ey+2),(ex+4,ey)]);continue
   el(ink,ex,ey,5.5,8)
   el('fffdf4',ex,ey+1,4.7,6.6)
   ex+=f
   el('2e1827',ex,ey,3.8,6.5)
   el('91523a' if adult else 'b33e56',ex,ey+4,3,2)
   el('ffffff',ex-1,ey-3,1.8,2.4)
   if adult:
    poly(skin,[(ex-7*s,ey+1),(ex+6*s,ey-9),(ex-7*s,ey-10)])
    path(ink,[(ex-6*s,ey),(ex+5*s,ey-8)])
  if brace>.45 or kick>.2:
   el(ink,mx,my,6,4);el('df7177',mx,my+2,4,1.5)
  else:
   path(ink,[(mx-10,my-2),(mx-6,my),(mx+2,my+1),(mx+max(5,10*d),my-2)])
   if adult:
    for h in ([-1,1] if d else [-1]):
     u=mx+6*h
     poly('fffaf0',[(u-2,my),(u,my+4),(u+1,my)])
  for h in [-1,1]:el('345778',mx+3*h*d,my-4,1,1)
 else:
  tail()
  mx=hx+17*f;my=hy
 return a,[V(pos(mx,my))-V(100,144)]
