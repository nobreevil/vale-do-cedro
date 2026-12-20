from pathlib import Path
import subprocess, sys, tempfile
import numpy as np
from scipy.io.wavfile import read, write

_ROOT = Path(__file__).resolve().parents[2]
for _rel in ('src', 'tests'):
 _p = str(_ROOT / _rel)
 if _p not in sys.path:
  sys.path.insert(0, _p)

from test_clinic import *
from vale.paths import AUDIO_DIR, PREVIEWS_DIR

OUT_MP4 = Path(sys.argv[1]) if len(sys.argv) > 1 else PREVIEWS_DIR / 'etapa1-validacao.mp4'
OUT_MP4.parent.mkdir(parents=True, exist_ok=True)

script=[]
def shot(n,caption,key=None,d=V(),cursor=(0,0)):
 script.extend([(caption,d,key if i==0 else None,V(cursor)) for i in range(n)])
ok=p.K_RETURN
shot(65,'Etapa 1   •   Trilha do Cedro')
shot(77,'Pokédex (data/species.json)   •   Blastoise',p.K_TAB)
shot(19,'Pokédex   •   Girar com ↑ e ↓',p.K_UP)
shot(21,'Pokédex   •   Girar com ↑ e ↓',p.K_UP)
shot(22,'Pokédex   •   Girar com ↑ e ↓',p.K_UP)
shot(66,'Pokédex   •   Stantler',p.K_RIGHT)
shot(59,'Pokédex   •   Squirtle',p.K_RIGHT)
shot(67,'Pokédex   •   Wartortle',p.K_RIGHT)
shot(13,'Trilha do Cedro',p.K_ESCAPE)
shot(60,'Golpes de Blastoise (data/moves.json)',cursor=(607,610))
shot(91,'Blastoise   •   Hydro Pump','cast')
shot(52,'Mochila de Kaio (data/items.json)',p.K_i)
shot(40,'Centro Pokémon','hall')
shot(92,'Enfermeira Lia',ok)
shot(169,'Recuperação da equipe',ok)
shot(10,'Recuperação da equipe',ok)
shot(51,'PC do Centro Pokémon',d=V(1,0))
shot(35,'PC de Kaio',ok)
shot(24,'PC de Kaio',p.K_DOWN)
shot(52,'PC de Kaio   •   Guardar Squirtle',p.K_RIGHT)

audio=np.resize(read(str(AUDIO_DIR/'morning.wav'))[1],1470*len(script)).astype(float)*.36
def cue(key):
 rate,s=read(str(AUDIO_DIR/f'{key}.wav'))
 start=i*1470
 audio[start:start+len(s)]+=s[:len(audio)-start]

frame=p.Surface((1100,720))
def label(t,x,y,sz,col='fff4d8'):
 im=font(sz).render(t,True,C(col))
 frame.blit(im,im.get_rect(center=(x,y)))

with tempfile.TemporaryDirectory() as tmp:
 raw_mp4=Path(tmp)/'dex-raw.mp4'
 wav_path=Path(tmp)/'dex.wav'
 pipe=subprocess.Popen(
  ['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','1100x720','-r','30','-i','-',
   '-c:v','libx264','-threads','5','-preset','veryfast','-crf','19','-maxrate','3600k','-bufsize','4M','-pix_fmt','yuv420p',str(raw_mp4)],
  stdin=subprocess.PIPE,
 )
 g=setup();g.hour=14;g.weather=Weather(10);g.reserve={};g.life=120;g.audio=cue
 for i,(caption,d,key,cur) in enumerate(script):
  g.cursor=cur
  if key=='hall':
   assert g.hp<100 and g.bag
   g=setup();g.hour=14;g.weather=Weather(10);g.audio=lambda _:None;enter(g);g.audio=cue
  elif key=='cast':
   g.click(V(607,610),1);print('cast',g.hit,g.note,flush=True)
  elif key is not None:g.keydown(key)
  g.step(1/30,d);g.draw()
  frame.fill(C('11213c'));frame.blit(g.ui,(0,60))
  label(caption,550,29,24,'ffffff')
  pipe.stdin.write(p.image.tobytes(frame,'RGB'))
 pipe.stdin.close()
 assert pipe.wait()==0 and 'squirtle' in g.progress.stored
 write(str(wav_path),44100,np.clip(audio,-31000,31000).astype('int16'))
 subprocess.run(
  ['ffmpeg','-loglevel','error','-y','-i',str(raw_mp4),'-i',str(wav_path),'-c:v','copy','-c:a','aac','-b:a','144k','-movflags','+faststart',str(OUT_MP4)],
  check=True,
 )
print('Saved video:', OUT_MP4)
