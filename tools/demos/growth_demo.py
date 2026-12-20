from game import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
length=21
audio=np.resize(read('audio/morning.wav')[1],length*44100).astype(float)*.58
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
g=Game(legacy=True);g.audio=lambda key:None
for _ in range(4):
 g.action(p.K_1)
 for j in range(47):g.step(1/30,V())
assert g.progress.xp==60 and g.hp==0
def restart():
 g.action(p.K_r);g.audio=cue;g.hour=14;g.weather=Weather(10)
 g.hero.facing=0;g.companion.facing=1;g.wild.facing=4
 g.herd.depart=100
restart()
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1000x800 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -pix_fmt yuv420p nivel-raw.mp4'.split(),stdin=subprocess.PIPE)
frame=p.Surface((1000,800))
def label(t,x,y,sz,col):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
for i in range(30*length):
 if i in (43,94,145,196):g.action(p.K_1)
 if i==417:restart()
 if i in (450,518):g.action(p.K_5)
 g.step(1/30,V())
 g.draw(False)
 z=fade(i,214,250)*(1-fade(i,364,413))
 center=V(772,291).lerp(g.pet-g.cam-V(0,75),z)
 w=round(628-175*z)
 rect=p.Rect(0,0,w,round(.60*w));rect.center=center
 rect.clamp_ip(ui.get_rect())
 frame.fill(C('0b1b26'))
 frame.blit(p.transform.scale(ui.subsurface(rect),(1000,600)),(0,100))
 title='Blastoise'
 label(title,134,49,31,'fff5db')
 label('Nv. '+str(36 if i<245 else g.progress.level),306,49,25,'ffd574')
 xp=g.progress.xp;need=g.progress.need
 if 216<=i<250:
  xp=round(60+40*fade(i,216,244));need=100
 box(frame,'324c5a',403,41,352,15)
 box(frame,'60eac7',403,41,round(352*xp/need),15)
 label(f'{xp} / {need} XP',873,49,24,'b6f3eb')
 note=next(s for j,s in reversed([(0,'Segunda batalha   •   Faltam 40 XP para subir de nível'),(216,'Vitória   •   +60 XP'),(246,'Blastoise chegou ao nível 37!'),(310,'Vida máxima   •   120 → 126'),(355,'Novo golpe   •   Pulso d’Água'),(417,'Próxima batalha   •   Blastoise'),(450,'Tecla 5   •   Pulso d’Água')]) if i>=j)
 label(note,500,748,29,'80f8da' if i>=310 else 'ffe5a7')
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
print(g.hp,g.progress.form)
assert pipe.wait()==0 and g.hp==28
write('nivel.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i nivel-raw.mp4 -i nivel.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart blastoise-nivel.mp4'.split(),check=True)
