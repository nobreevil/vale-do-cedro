from game import *
from lighting import forest_audio
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=30
length=21
audio=np.zeros(44100*length)
beds=[np.resize(read('audio/'+key+'.wav')[1],len(audio)) for key in ('morning','evening')]
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
g=Game();g.audio=cue;g.hour=5.55
g.pos=V(639,455);g.pet=V(766,476)
g.companion.facing=0;g.wild.facing=4
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 20 -pix_fmt yuv420p luz-video.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 if i in [360,511]:g.action(p.K_1)
 g.day_seconds=12 if i<141 else 20 if i<303 else 1440
 g.step(1/fps,V())
 g.draw()
 sl=slice(i*1470,(i+1)*1470)
 for bed,k in zip(beds,forest_audio(g.hour)):audio[sl]+=bed[sl]*k
 zoom=fade(g.t,10,11.85)*(1-fade(g.t,18,20))
 width=round(1100-476*zoom)
 region=p.Rect(round(406*zoom),round(108*zoom),width,round(width*.6))
 frame=p.transform.smoothscale(ui.subsurface(region),ui.get_size())
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.life==90 and g.hp==44
write('luz-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i luz-video.mp4 -i luz-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart vale-luz.mp4'.split(),check=True)
