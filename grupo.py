from game import *
import subprocess

fps=40
size=(1320,792)
v=subprocess.Popen(f'ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1320x792 -r {fps} -i - -c:v libx264 -threads 6 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart conjunto.mp4'.split(),stdin=subprocess.PIPE)
g=Game()
g.pos=V(432,414);g.pet=V(528,455)
# Intro, approach, command, counter, bubbles and final blast.
for i in range(520):
 if i==36:g.click(V(757,455)-g.cam,3)
 if i==151:g.action(p.K_1)
 if i==288:g.action(p.K_2)
 if i==361:g.action(p.K_1)
 if i==454:g.action(p.K_e)
 g.step(1/fps,V(39<=i<90,0))
 g.draw()
 if i==125:assert not g.running and g.pet.x>752
 if i==480:assert g.caught
 if i<417:
  # Close-up, tracking the party. Slow down just the first shot.
  k=min(1,max(0,(i-23)/92))
  x=206+round(188*k*k*(3-2*k))
  view=screen.subsurface((x,96,660,396))
  frame=p.transform.scale(view,size)
  if i==135:p.image.save(frame,'conjunto.png')
  if i==169:p.image.save(frame,'ataque-grupo.png')
 else:frame=p.transform.smoothscale(screen,size)
 v.stdin.write(p.image.tobytes(frame,'RGB')*(2 if 150<=i<184 else 1))
v.stdin.close();assert v.wait()==0
