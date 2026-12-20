from game import *
import subprocess
video=subprocess.Popen('ffmpeg -loglevel error -y -f rawvideo -pix_fmt rgb24 -s 1080x864 -r 30 -i - -c:v libx264 -threads 5 -preset veryfast -crf 16 -pix_fmt yuv420p -movflags +faststart trilha-dupla.mp4'.split(),stdin=subprocess.PIPE)
duo=[Motion(RIGS[k],7,seed=i) for i,k in enumerate(('blastoise','stantler'))]
positions=[V(532,663),V(735,663)]
for n in range(300):
 t=n/30
 direction=V()
 for start,dx in [(18,1),(81,-1),(144,1),(207,-1)]:
  if start<=n<start+46:direction=V(dx,-1)
 images=[]
 for actor,q in zip(duo,positions):
  actor.move(q,direction,1/30,walkable,2.55)
  actor.react(1/30)
 cam=(positions[0]+positions[1])/2-V(270,276)
 ui.blit(terrain,-cam)
 woodland(ui,cam,t)
 for actor,q in zip(duo,positions):
  images.append((q-cam,actor.pose(t)[0],actor))
 draw_group(ui,images)
 for (q,_,actor),name in zip(images,['Blastoise','Stantler']):tag(q,actor.rig.tag,name,1)
 frame=p.transform.scale_by(ui.subsurface((0,0,540,432)),2)
 video.stdin.write(p.image.tobytes(frame,'RGB'))
video.stdin.close()
assert video.wait()==0
