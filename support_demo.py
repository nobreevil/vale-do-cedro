from test_books import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
audio=np.resize(read('audio/morning.wav')[1],44100*12).astype(float)*.4
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=n*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((1000,800))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1000x800 -r 30 -i - -c:v libx264 -threads 4 -preset veryfast -crf 20 -maxrate 3400k -bufsize 4M -pix_fmt yuv420p util-raw.mp4'.split(),stdin=subprocess.PIPE)
for n in range(360):
 j=n%180;deer=n>=180
 if not j:
  g=setup('stantler',28) if deer else setup('blastoise',42)
  g.audio=cue;g.hero.facing=0;g.wild.facing=4;g.companion.facing=0
  g.foe=V(990,478)
  if not deer:g.life=50
 if j==27:g.keydown(p.K_g)
 if j==79:g.keydown(p.K_5 if deer else p.K_8)
 g.step(1/30,V());g.draw()
 frame.fill(C('0b1c28'))
 label('Stantler    •    Hipnose' if deer else 'Blastoise    •    Dança da Chuva',500,43,32)
 frame.blit(p.transform.scale(ui.subsurface((449,85,640,310)),(1000,484)),(0,86))
 frame.blit(p.transform.scale(ui.subsurface((0,584,1100,76)),(1000,70)),(0,601))
 label('G    •    O alvo dorme por 3,5 segundos' if deer else 'G    •    A chuva aumenta o dano de água em 25%',500,709,24,'9df9ee')
 label('Intimidate    •    20% menos dano recebido' if deer else 'Torrent    •    Com até 1/3 de vida, os golpes de água ganham 50%',500,753,22,'ffe7ad')
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
write('util.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i util-raw.mp4 -i util.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart suporte.mp4'.split(),check=True)
