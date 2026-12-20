from game import *
s=p.Surface((960,6*144));s.fill('#647338')
for j,key in enumerate(('squirtle','wartortle')):
 for i,k in enumerate((2,1,0,7,6,5,4,3)):
  for state in range(3):
   actor=Motion(RIGS[key],k,phase=i*1.2,walking=state==1)
   img,ports=actor.pose(i*.15,**(dict(brace=1,kick=1.3) if state==2 else {}))
   s.blit(img,(120*i-40,144*(3*j+state)-14))
p.image.save(s,'sheet.png')
