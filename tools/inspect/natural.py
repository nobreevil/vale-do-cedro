from game import *
import subprocess
g=Game()
video=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1260x720 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart vida.mp4'.split(),stdin=subprocess.PIPE)
for i in range(510):
 if i in [364,401,445]:g.action(p.K_1)
 g.step(1/30,V())
 g.draw()
 frame=p.transform.scale(ui.subsurface((404,90,630,360)),(1260,720))
 if i in [32,87,272,313,464]:p.image.save(frame,'vida%d.png'%i)
 video.stdin.write(p.image.tobytes(frame,'RGB'))
video.stdin.close()
assert video.wait()==0 and g.hp==16
