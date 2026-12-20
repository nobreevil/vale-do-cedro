from game import *
s=p.Surface((660,345))
for i,k in enumerate([0,1,2,7]):
 for j,name in enumerate(['stantler','blastoise']):
  q=V(82+i*165,155+j*171)
  actor=Motion(RIGS[name],k)
  img,_=actor.pose(1)
  s.blit(terrain,(165*i,171*j),(573,367,165,171))
  draw_group(s,[(q,img,actor)])
p.image.save(p.transform.scale_by(s,2),'new.png')
