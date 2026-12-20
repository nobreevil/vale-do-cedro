from game import *
s=p.Surface((620,390))
for j,view in enumerate(['front','down','side','up','back','down']):
 q=V(100+205*(j%3),171+192*(j//3))
 img,pts=stag(1,0,False,view,mood=Expression(rest=int(j==5)))
 rect=p.Rect(q.x-100,q.y-171,205,192)
 s.blit(terrain,rect,(640,360,205,192))
 ground(s,q,56,15)
 s.blit(img,q-V(116,156))
p.image.save(p.transform.scale_by(s,2),'check-stag.png')
