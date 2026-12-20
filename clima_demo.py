from game import *
from lighting import soundscape
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=30
length=23
audio=np.zeros(44100*length)
beds=[np.resize(read('audio/'+key+'.wav')[1],len(audio)) for key in ('morning','evening','rain')]
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
g=Game(legacy=True);g.roll.seed(1);g.audio=cue;g.hour=14;g.weather=Weather(42)
g.pos=V(639,455);g.pet=V(766,476)
g.companion.facing=0;g.wild.facing=4
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 22 -pix_fmt yuv420p clima-video.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 if i in [24,159,330]:g.action(p.K_1)
 if i==73:g.weather.transition('Chuva',1.9)
 if i==208:g.weather.transition('Tempestade',1.6)
 if i==389:g.action(p.K_e)
 if i==401:g.weather.transition('Neblina',2.75)
 if i==554:g.weather.transition('Limpo',2.8)
 g.step(1/fps,V())
 g.draw()
 sl=slice(i*1470,(i+1)*1470)
 for bed,k in zip(beds,soundscape(g.hour,g.weather.rain)):audio[sl]+=bed[sl]*k
 if i<208 or 315<=i<401:
  frame=p.transform.smoothscale(ui.subsurface((355,82,720,432)),ui.get_size())
  frame.blit(ui,(15,15),(15,15,330,49))
 else:frame=ui
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.caught and g.hp==2
write('clima-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i clima-video.mp4 -i clima-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart clima.mp4'.split(),check=True)
