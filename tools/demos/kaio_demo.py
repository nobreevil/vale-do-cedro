from game import *
from lighting import soundscape
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=30
length=12
audio=np.zeros(44100*length)
beds=[np.resize(read('audio/'+key+'.wav')[1],len(audio)) for key in ('morning','evening','rain')]
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
g=Game();g.audio=cue;g.hour=14;g.weather=Weather(42)
g.pos=V(635,440);g.hero.facing=2;g.pet=V(766,476)
g.companion.facing=0;g.wild.facing=4
g.click(V(790,470)-g.cam,3)
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 22 -pix_fmt yuv420p kaio-video.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 if i==175:g.click(V(780,465)-g.cam,3)
 if i in (225,303):g.action(p.K_1)
 d=V()
 for frame_index,angle in enumerate([3,4,5,6,7,0,1,2]):
  if 40+frame_index*18<=i<47+frame_index*18:d=V(1,0).rotate(angle*45)
 g.step(1/fps,d)
 g.draw(show_hud=False)
 sl=slice(i*1470,(i+1)*1470)
 for bed,k in zip(beds,soundscape(g.hour,g.weather.rain)):audio[sl]+=bed[sl]*k
 k=fade(g.t,5.9,7.3)
 width=round(300+k*450)
 region=p.Rect(round(400-92*k),round(194-102*k),width,round(width*.6))
 frame=p.transform.scale(ui.subsurface(region),ui.get_size())
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.hp==44
write('kaio-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i kaio-video.mp4 -i kaio-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart kaio.mp4'.split(),check=True)
