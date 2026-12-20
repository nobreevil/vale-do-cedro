from game import *
s=p.Surface((560,252));s.fill('#76855b')
for j in range(2):
 for i,f in enumerate((2,1,0,7,6)):
  h=Motion(RIGS['trainer'],f,1.3,bool(j))
  im=h.pose(1,order=.95 if j and i==2 else 0)[0]
  s.blit(im,(56+i*112-im.get_width()//2,j*126))
p.image.save(p.transform.scale_by(s,2),'heroes.png')
