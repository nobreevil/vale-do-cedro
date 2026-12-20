from game import *
from lighting import soundscape
import subprocess,numpy as np
from scipy.io.wavfile import read,write
fps=30
length=27
audio=np.zeros(44100*length)
beds=[np.resize(read('audio/'+key+'.wav')[1],len(audio)) for key in ('morning','evening','rain')]
def cue(key):
 rate,sample=read('audio/'+key+'.wav')
 a=round(g.t*rate)
 audio[a:a+len(sample)]+=sample[:len(audio)-a]
from encounter import setup,play_frame
g=setup();g.roll.seed(1);g.audio=cue
captions=[
 (0,'01','Patrulha','Stantler percorre o território.'),
 (118,'02','Alerta','Blastoise entrou na área.'),
 (154,'03','Perseguição','Stantler avança e usa Onda Psíquica.'),
 (206,'04','Retorno','O grupo se afasta. Stantler volta.'),
 (304,'05','Combate','O treinador volta e ordena o ataque.'),
 (495,'06','Fuga','Com 16% de vida, Stantler tenta escapar.'),
 (584,'07','Captura','O treinador alcança Stantler!')]
pipe=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1100x660 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 22 -pix_fmt yuv420p selvagem-video.mp4'.split(),stdin=subprocess.PIPE)
for i in range(length*fps):
 play_frame(g,i)
 g.draw(show_hud=False)
 sl=slice(i*1470,(i+1)*1470)
 for bed,k in zip(beds,soundscape(g.hour,g.weather.rain)):audio[sl]+=bed[sl]*k
 _,num,title,detail=next(c for c in reversed(captions) if i>=c[0])
 panel(304,454,722,54,16)
 text(338,467,num,'ffd17b',23)
 text(373,467,title,'8eedcc',22,False)
 text(546,468,detail,'fff6e4',21,False)
 frame=p.transform.smoothscale(ui.subsurface((230,0,870,522)),ui.get_size())
 pipe.stdin.write(p.image.tobytes(frame,'RGB'))
pipe.stdin.close()
assert pipe.wait()==0 and g.caught and g.hp==16
write('selvagem-mix.wav',44100,np.clip(audio,-31000,31000).astype('int16'))
subprocess.run('ffmpeg -loglevel error -y -i selvagem-video.mp4 -i selvagem-mix.wav -c:v copy -c:a aac -b:a 128k -movflags +faststart selvagem.mp4'.split(),check=True)
