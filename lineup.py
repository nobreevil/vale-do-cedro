from game import *
s=p.Surface((980,438));s.fill('#688047')
for i,f in enumerate([2,1,0,7,6]):
 for rig,y in zip(RIGS,[92,254,425]):
  h=Motion(RIGS[rig],f)
  im=h.pose(1)[0]
  s.blit(im,(98+i*196-im.get_width()//2,y-h.rig.anchor))
p.image.save(s,'lineup.png')
