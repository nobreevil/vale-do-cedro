from game import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
length=30
audio=np.resize(read('audio/morning.wav')[1],length*44100).astype(float)*.52
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]
def battle(level):
 progress=Growth()
 progress.switch()
 progress.total['squirtle']=sum(100+20*j for j in range(level))-40
 progress.refresh()
 g=Game(progress,legacy=True)
 g.hp=g.primary.power;g.wait=30;g.herd.depart=100;g.hour=14;g.weather=Weather(10)
 g.companion.facing=2;g.hero.facing=0;g.wild.facing=4
 g.audio=cue
 return g
frame=p.Surface((1000,800))
def label(t,x,y,sz,col='fff3d9'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1000x800 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 17 -pix_fmt yuv420p familia-raw.mp4'.split(),stdin=subprocess.PIPE)
keys=['squirtle','wartortle','blastoise']
actors=[Motion(RIGS[key],seed=15+j) for j,key in enumerate(keys)]
offset=V(293,255)
for i in range(30*length):
 frame.fill(C('0a1c27'))
 if i<540:
  j=i%270
  if not j:
   lvl=15 if i==0 else 35
   g=battle(lvl)
   old=g.progress.form;need=g.progress.need
  if j==51:g.action(p.K_1)
  g.step(1/30,V());g.draw(False)
  z=fade(j,73,115)
  center=V(755,265).lerp(g.pet-g.cam-V(0,70),z)
  w=round(628-234*z)
  rect=p.Rect(0,0,w,round(.60*w));rect.center=center
  rect.clamp_ip(ui.get_rect())
  frame.blit(p.transform.scale(ui.subsurface(rect),(1000,600)),(0,100))
  turned=g.companion.rig!=RIGS[old]
  label((g.progress.form if turned else old).capitalize(),134,49,31)
  label('Nv. '+str(lvl+turned),306,49,25,'ffd574')
  xp,total=(g.progress.xp,g.progress.need) if turned else (need-40+round(40*fade(j,71,99)),need)
  box(frame,'324c5a',403,41,352,15)
  box(frame,'60eac7',403,41,round(352*xp/total),15)
  label(f'{xp} / {total} XP',873,49,24,'b6f3eb')
  note=('Primeira evolução' if lvl==15 else 'Segunda evolução')+'    •    Faltam 40 XP'
  if j>=51:note=g.primary.name
  if g.hp==0:note='Vitória    •    +60 XP'
  if g.growing is not None and g.growing>=0:note=old.capitalize()+' está evoluindo…'
  if turned:note=old.capitalize()+' evoluiu para '+g.progress.form.capitalize()+'!'
  label(note,500,748,29,'80f8da' if turned else 'ffe5a7')
  if j==269:assert turned and g.progress.level==lvl+1
 else:
  j=i-540
  n=min(7,j//42);direction=(2-n)%8 if j<336 else 2
  walk=9<=j%42 and j<336
  if walk:offset+=V(2.8,0).rotate(direction*45)
  bg=terrain.subsurface((round(offset.x),round(offset.y),600,360)).copy()
  images=[]
  for k,actor in enumerate(actors):
   actor.facing=direction;actor.walking=walk
   if walk:actor.phase+=m.tau*2.8/actor.rig.stride
   actor.react(1/30)
   images.append((V(94+189*k,236),actor.pose(j/30)[0],actor))
   label(keys[k].capitalize(),round((94+189*k)*5/3),48,30)
  draw_group(bg,images)
  frame.blit(p.transform.scale(bg,(1000,600)),(0,100))
  title=['Frente','Diagonal inferior direita','Perfil direito','Diagonal superior direita','Costas','Diagonal superior esquerda','Perfil esquerdo','Diagonal inferior esquerda'][n]
  label(title if j<336 else 'Família do Squirtle',500,747,28,'81efd4')
  for b in range(8):box(frame,'ffcf71' if b==n else '324c5a',181+b*80,778,74,5)
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0
write('familia.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i familia-raw.mp4 -i familia.wav -c:v copy -c:a aac -b:a 144k -movflags +faststart evolucao.mp4'.split(),check=True)
