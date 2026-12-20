from actors import *
s=p.image.load('cedro.png').subsurface((570,350,420,160))
for x,img,h in [(48,trainer(1,0,False,False,0),76),(185,blastoise(1,0,False,0,0,0)[0],140),(340,stantler(1),109)]:
 s.blit(img,(x-img.get_width()//2,140-h))
p.image.save(p.transform.scale_by(s,3),'sample.png')
