from test_books import *
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=24
clips=[(form,i,s) for form in levels for i,s in enumerate(BOOKS[form])]
frames=[max(54,round((s.move.duration+.86)*fps)) for _,_,s in clips]
audio=np.resize(read('audio/morning.wav')[1],round(sum(frames)*44100/fps)).astype(float)*.38
def cue(key):
 rate,s=read('audio/'+key+'.wav')
 start=round(n*44100/fps)
 audio[start:start+len(s)]+=s[:len(audio)-start]
frame=p.Surface((880,752))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 880x752 -r 24 -i - -c:v libx264 -threads 5 -preset veryfast -crf 21 -maxrate 2800k -bufsize 4M -pix_fmt yuv420p book-raw.mp4'.split(),stdin=subprocess.PIPE)
n=0
for (form,i,skill),length in zip(clips,frames):
 g=setup(form,levels[form])
 g.weather=Weather(10);g.hour=14;g.audio=cue;g.hero.facing=0;g.companion.facing=0;g.wild.facing=4
 g.foe=V(950,474) if skill.reach<240 else V(994,473)
 color=COLORS[skill.move.element]
 for j in range(length):
  if j==13:g.keydown(KEYS[i])
  g.step(1/fps,V());g.draw(False)
  frame.fill(C('091b29'))
  rect=p.Rect(486,119,535,321)
  frame.blit(p.transform.scale(ui.subsurface(rect),(880,528)),(0,102))
  label(form.capitalize(),143,45,32)
  label('M'+str(i+1),339,46,29,color)
  label(skill.name,624,45,34,color)
  size=800/len(g.book)
  for b in range(len(g.book)):box(frame,color if b==i else '304d59',40+b*size,84,size-5,6)
  for col,(key,value) in enumerate([('NÍVEL',str(skill.level)),('DANO',str(skill.move.power)),('ALCANCE',str(skill.reach)),('RECARGA',f'{skill.cooldown:g} s'.replace('.',','))]):
   label(key,110+col*220,664,17,'a6c1c9')
   label(value,110+col*220,705,30)
  if j==length//2:p.image.save(frame,'skill-'+form+str(i)+'.png')
  pipe.stdin.write(p.image.tobytes(frame,'RGB'));n+=1
 assert g.hp==100-skill.move.power,(form,i,g.hp)
pipe.stdin.close()
assert pipe.wait()==0
write('book.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i book-raw.mp4 -i book.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart habilidades.mp4'.split(),check=True)
