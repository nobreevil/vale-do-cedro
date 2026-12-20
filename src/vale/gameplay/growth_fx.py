from vale.gameplay.combat import *

def growth_fx(s,b,age,evolve,fx):
 if not 0<age<4.3:return
 u=age/4.3
 power=sin(m.pi*u)
 focus=b-V(0,52)
 if age<2.55:
  for j in range(3):
   k=(age*.87+j/3)%1
   ripple(s,b,(30+92*k)*power,('67fadb','ffe379','b0fcff')[j],.31)
 if fx:
  light(s,focus,178,(12,110,154),power*.55)
  light(s,focus,195,(232,225,158),pulse(age-1.71,1.05))
 for i in range(36):
  k=(i*.618+age*.53)%1
  theta=i*137+age*158
  point=b+V(40+54*k,0).rotate(theta)
  point.y=b.y+(point.y-b.y)*.27-164*k
  star(s,point,8*power*sin(k*m.pi),['fff9be','76fff9','ffcd52'][i%3])
 if 2.2<age<3.55:
  k=(age-2.2)/1.35
  for i in range(14):
   pt=focus+V(43+94*k,0).rotate(i*360/14+30*k)
   star(s,pt,11*sin(k*m.pi),'ffdc70')
   star(s,pt,6*sin(k*m.pi),'ffffef')

def pulse_attack(s,ports,end,age,fx):
 if not 0<=age<SURGE.duration:return
 q=sum(ports,V())/len(ports)
 if age<SURGE.release:
  charge(s,q,age/SURGE.release,age)
 for j in range(10):
  k=(age-SURGE.release-.016*j)/(SURGE.impact-SURGE.release)
  if not 0<k<1:continue
  v=q.lerp(end,k)-V(0,42*sin(m.pi*k))
  if fx:light(s,v,65,(8,70,110),.56)
  for c,r in [('1951ae',23),('2bc7ee',19),('adfff2',13),('ffffff',8)]:
   dot(s,c,*v,max(1,r-j*2))
  if j==0:
   ripple(s,v,30,'fff6b4',.94)
   for i in range(7):star(s,v+V(25,0).rotate(i*360/7+age*570),6,'dcffff')
 impact(s,end,age-SURGE.impact)
