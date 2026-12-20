from game import *
from hero import draw_trainer
from dataclasses import replace
import subprocess,numpy as np
from scipy.io.wavfile import read,write
length=21
g=Game()
g.hour=14
g.weather=Weather(8)
g.pos=V(628,442)
g.hero.facing=2
audio=np.resize(read('audio/morning.wav')[1],44100*length).astype(float)
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 pos=round(g.t*rate)
 audio[pos:pos+len(s)]+=s[:len(audio)-pos]
g.audio=cue
def previous(t,phase,walking,view,order=0,mood=None):
 return trainer(t,phase,walking,view in ('back','up'),order,view,mood),[]
old=Motion(g.hero.rig)
new=Motion(replace(g.hero.rig,draw=draw_trainer,anchor=102,pixel_step=1),seed=11)
out=p.Surface((864,1080))
def txt(label,x,y,color,size):
 im=font(size).render(label,True,C(color))
 out.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 864x1080 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 19 -pix_fmt yuv420p trainer-raw.mp4'.split(),stdin=subprocess.PIPE)
names=['De frente','Diagonal direita','De perfil','Diagonal superior direita','De costas','Diagonal superior esquerda','Perfil esquerdo','Diagonal esquerda','Comando de ataque','Em descanso']
for i in range(length*30):
 j=min(9,i//63)
 n=i%63
 d=(2-j)%8 if j<8 else (0 if j==8 else 1)
 if i in (507,570):g.action(p.K_1)
 move=V(1,0).rotate(45*d) if 24<=n<31 and j<8 else V()
 g.step(1/30,move)
 g.draw(show_hud=False)
 out.fill(C('0c1a22'))
 txt('04    /    TREINADOR',432,33,'ffce74',23)
 txt(names[j],432,84,'fff6df',38)
 for k in range(10):box(out,'ffce74' if k==j else '30444a',37+k*80,124,70,5)
 new.facing=d
 new.walking=j<8 and 18<=n<57
 if new.walking:new.phase+=2*m.pi/22
 else:new.phase=0
 new.react(1/30,j==8)
 new.behavior.face.rest=pulse(n/30,2.1) if j==9 else 0
 old.facing=d;old.phase=new.phase;old.walking=new.walking;old.behavior=new.behavior
 for h,x in ((old,216),(new,648)):
  img=h.pose(i/30,order=pulse((n-9)/30,1.5) if j==8 else 0)[0]
  p.draw.ellipse(out,C('071016'),(x-104,528,208,42))
  out.blit(p.transform.scale_by(img,4),(x-img.get_width()*2,550-4*h.rig.anchor))
  txt('ATUAL' if h is old else 'ESTUDO',x,609,'bdced1' if h is old else '72e6c2',26)
 box(out,'2a4047',431,169,2,446)
 frame=ui.subsurface((294,26,792,396))
 out.blit(p.transform.scale(frame,(864,432)),(0,648))
 pipe.stdin.write(p.image.tobytes(out,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
print(g.hp,g.pos,g.pet)
write('trainer-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i trainer-raw.mp4 -i trainer-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart treinador.mp4'.split(),check=True)
