"""Common game interface. Coordinates are in the 1100x660 design space."""
from combat import *
from skills import BOOKS
from village_art import scenery
from nurse import portrait
import party,clinic
from capture import shell
GOLD='9aeaff';PAPER='ffffff';JADE='76e7be';MUTED='cfdef4';RED='ff9283'
ITEMS=('Pokébola','Poção','Éter','Fruta','Moeda')
ICONS=(3,6,7,9,8)
@lru_cache(None)
def face(size,title=False):
 return p.font.SysFont('liberationsans,arial',size,bold=True)
def label(s,x,y,txt,size=16,c=PAPER,anchor='center',title=False):
 f=face(size,title);im=f.render(str(txt),True,C(c));rect=im.get_rect(**{anchor:(round(x),round(y))})
 s.blit(f.render(str(txt),True,C('080c10')),rect.move(1,1));s.blit(im,rect)
def gem(s,x,y,r,c):
 p.draw.polygon(s,C(c),[(x-r,y),(x,y-r),(x+r,y),(x,y+r)])
def badge(s,x,y,r=11):
 dot(s,'101d32',x,y,r+1);dot(s,'ffffff',x,y,r-1)
 p.draw.circle(s,C('ff384e'),(x,y),r-1,draw_top_left=True,draw_top_right=True)
 line(s,'112039',x-r,y,x+r,y,max(2,r//4))
 dot(s,'112039',x,y,r//2);dot(s,'ffffff',x,y,r//3)
def filigree(s,x,y,w):
 line(s,'467492',x-w//2,y,x+w//2,y,2);badge(s,x,y)
@lru_cache(150)
def panel_img(w,h,style):
 im=blank(w+6,h+7)
 big=h>150
 r=24 if big else min(15,h//2)
 def rect(c,n,dy=0):p.draw.rect(im,c,(n,n+dy,w-2*n,h-2*n),border_radius=r-n)
 rect((3,10,29,138),0,4);rect(C('0b1630'),0)
 rect(C('ff4356' if big else {'green':'3ae6cf','red':'ff495f','on':'ffef89'}.get(style,'638bad')),2 if big else 1)
 rect(C('f9fcff' if big else '10223d'),7 if big else 2)
 rect({'green':(11,88,106,255),'red':(118,34,61,255),'on':(34,81,124,255)}.get(style,(15,34,61,249 if big else 233)),10 if big else 3)
 if big:
  for i,c in enumerate(['60e4ff','ffda59','51ebaa']):dot(im,c,w-127+14*i,24,4)
  for i in range(3):line(im,'7394aa',27+i*8,h-20,32+i*8,h-28,3)
  if w>450 and h>230:
   badge(im,38,35,15)
 return im
def panel(s,x,y,w,h,style='base'):s.blit(panel_img(w,h,style),(x,y))
def shade(s,amount=158):
 layer=blank(*s.get_size());layer.fill((3,10,15,amount));s.blit(layer,(0,0))
def button(s,g,x,y,w,h,txt,on=False):
 panel(s,x,y,w,h,'on' if p.Rect(x,y,w,h).collidepoint(g.cursor) else 'green' if on else 'base')
 label(s,x+w/2,y+h/2,txt,16,PAPER if on else GOLD)
def meter(s,x,y,w,h,k,col):
 box(s,'080e14',x-1,y-1,w+2,h+2);box(s,'384042',x,y,w,h)
 n=round(w*unit(k))
 if n:
  box(s,col,x,y,n,h);box(s,'e5ffdb',x,y,n,1)
def chip(s,x,y,txt,c=GOLD):
 w=face(13).size(txt)[0]+12
 p.draw.rect(s,C('090f14'),(x-w//2,y-9,w,18),border_radius=4)
 label(s,x,y,txt,13,c)
def toast(s,txt,y=547):
 w=face(17).size(txt)[0]+50
 panel(s,550-w//2,y-21,w,42);label(s,550,y,txt,17,GOLD)
def tag(s,q,ht,name,pct):
 x,y=map(round,q);y-=ht+12
 col=JADE if pct>.5 else GOLD if pct>.3 else RED
 chip(s,x,y-11,name,PAPER if name!='Kaio' else GOLD)
 if name!='Kaio':meter(s,x-26,y,52,4,pct,col)
TYPES={'water':('Água','167bd6'),'psychic':('Psíquico','d63588'),'normal':('Normal','807c90'),'dark':('Sombrio','624969'),'bug':('Inseto','78a01b')}
@lru_cache(None)
def move_icon(name,element):
 s=blank(96,96)
 c=TYPES.get(element,TYPES['normal'])[1]
 dot(s,c,48,48,46);p.draw.circle(s,C('c1e9ff'),(48,48),44,3)
 def poly(points,col='ffffff'):p.draw.polygon(s,C(col),points)
 w='ffffff'
 if name=='Bite':
  for i in (-1,1):
   for x in (26,41,56):poly([(x,48+21*i),(x+14,48+21*i),(x+6,48+2*i)])
 elif name in ('Confusion','Psychic','Hypnose','Rapid Spin','Pulso d’Água'):
  pts=[(48+.22*j*cos(j*.115),48+.22*j*sin(j*.115)) for j in range(142)]
  p.draw.lines(s,C(w),False,pts,6)
  if name in ('Confusion','Hypnose'):dot(s,w,48,48,9)
 elif name in ('Aqua Tail','Megahorn'):
  poly([(17,70),(39,50),(51,16),(57,43),(78,40),(52,65)])
 elif name in ('Raio de Bolhas','Dança da Chuva'):
  for x,y in [(30,56),(56,33),(63,66)]:
   p.draw.circle(s,C(w),(x,y),12,4);dot(s,w,x-3,y-4,3)
 elif name=='Surf':
  poly([(14,64),(28,49),(38,30),(56,22),(71,29),(55,34),(52,47),(62,58),(79,63),(64,70),(47,65),(30,70)])
 elif element in ('water','psychic'):
  for j in range({'Hydro Pump':2,'Hydro Cannon':3}.get(name,1)):
   v=18*j-9*({'Hydro Pump':2,'Hydro Cannon':3}.get(name,1)-1)
   poly([(18+v//2,61+v//2),(61+v//2,18+v//2),(69+v//2,26+v//2),(26+v//2,69+v//2)])
  dot(s,w,24,72,5)
 else:
  k={'Skull Bash':6,'Stomp':5,'Take Down':9}.get(name,8)
  poly([(48+(34 if i%2 else 16)*cos(i*m.pi/k),48+(34 if i%2 else 16)*sin(i*m.pi/k)) for i in range(2*k)])
  dot(s,c,48,48,9)
 return p.transform.smoothscale(s,(48,48))
def partybar(g,s):
 for i,key in enumerate(party.roster(g)):
  pr,hp,ready=party.stats(g,key);y=17+69*i
  active=key==g.progress.key
  hover=p.Rect(16,y,224,65).collidepoint(g.cursor)
  panel(s,16,y,224,65,'on' if hover else 'green' if active else 'base')
  badge(s,48,y+32,28)
  im=party.portrait(pr.form);s.blit(im,im.get_rect(center=(49,y+32)))
  chip(s,33,y+51,'F'+str(i+1))
  label(s,82,y+18,pr.form.capitalize(),17,PAPER,'midleft',True)
  label(s,224,y+18,'Nv. '+str(pr.level),13,GOLD,'midright')
  meter(s,82,y+32,141,6,hp/pr.max_hp,JADE if hp*3>pr.max_hp else RED)
  label(s,82,y+49,f'{hp} / {pr.max_hp}' if hp else 'Esgotado',13,MUTED,'midleft')
  cds=[g.cooldowns.get((key,k.move),0) for k in BOOKS[pr.form]]+[ready]
  wait=max(cds)-g.t
  label(s,224,y+49,('%.1f s'%wait if wait>0 else 'Ativo' if active else 'Reserva'),13,GOLD if wait>0 else JADE if active else MUTED,'midright')
  if hover:
   panel(s,246,y,235,67)
   label(s,362,y+21,f'{pr.xp} / {pr.need} XP',15,JADE)
   cds=[f'M{j+1}' if j<len(cds)-1 else 'G' for j,v in enumerate(cds) if v>g.t]
   label(s,362,y+44,'Recarga  '+' '.join(cds) if cds else 'Clique para escolher',14)
 pr=g.progress;y=20+69*len(party.roster(g))
 panel(s,16,y,224,32)
 label(s,31,y+16,'XP',13,GOLD,'midleft');meter(s,56,y+14,93,5,pr.xp/pr.need,'62a7ed')
 label(s,226,y+16,f'{pr.xp}/{pr.need}',13,PAPER,'midright')
 if g.swap_ready>g.t:chip(s,125,y+46,f'Troca em {g.swap_ready-g.t:.1f} s')
@lru_cache(1)
def chart():
 src=p.image.load(Path(__file__).with_name('cedro.png')).convert()
 a=p.Surface((1536,1947));a.fill(C('152f33'))
 a.blit(src,(0,923));a.blit(scenery(False),(-75,0))
 return p.transform.smoothscale(a,(307,389))
def compass(g,s):
 q=V(1009,91);dot(s,'100d0c',*q,72);dot(s,GOLD,*q,70);dot(s,'ed3249',*q,69)
 im=blank(130,130);im.fill(C('122127'));im.blit(chart(),V(65,65)-(g.pos+V(0,923))*.2)
 mask=blank(130,130);dot(mask,'ffffff',65,65,65);im.blit(mask,(0,0),special_flags=p.BLEND_RGBA_MULT);s.blit(im,q-V(65,65))
 for pos,c in [(clinic.DOOR,JADE),(g.foe,RED)]:
  if pos==g.foe and (g.caught or not g.hp):continue
  d=(pos-g.pos)*.2
  if d.length()>58:
   if c==RED:continue
   d.scale_to_length(58)
  x,y=map(round,q+d);badge(s,x,y,8) if c==JADE else gem(s,x,y,6,c)
 dot(s,'0e141a',*q,6);dot(s,PAPER,*q,4)
 chip(s,1009,21,'N')
 minute=int(g.hour*60)
 chip(s,1009,163,f'{minute//60:02d}h{minute%60:02d}   •   {g.weather.name}',PAPER)
 if g.weather.rain>=.32:chip(s,1009,184,'Água +25%',JADE)
def hotbar(g,s,icon):
 panel(s,86,575,928,78)
 p.draw.rect(s,C('ec344a'),(88,577,924,74),3,14)
 wait=g.support_ready-g.t
 panel(s,96,584,55,59,'green' if wait<=0 else 'base')
 s.blit(move_icon('Hypnose','psychic') if g.progress.form=='stantler' else move_icon('Dança da Chuva','water'),(100,589));chip(s,110,636,'G')
 if wait>0:chip(s,124,610,f'{wait:.0f}s')
 tip=None
 if p.Rect(96,584,55,59).collidepoint(g.cursor):
  tip=('Hipnose','Sono por 3,5 s   •   Intimidate reduz o dano recebido em 20%') if g.progress.form=='stantler' else ('Dança da Chuva','Água +25%   •   Torrent dá +50% com até 1/3 de vida')
 for i in range(10):
  x=160+i*60
  if i>=len(g.book):
   box(s,'0e1518',x,589,48,48);gem(s,x+24,613,5,'524735');continue
  skill=g.book[i];locked=g.progress.level<skill.level
  cd=g.ready_in(skill);hover=p.Rect(x,582,59,64).collidepoint(g.cursor)
  panel(s,x,584,55,59,'on' if hover or g.move==skill.move and g.t-g.hit<skill.move.duration else 'base')
  tile=move_icon(skill.name,skill.move.element).copy()
  if locked:tile.fill((56,57,65),special_flags=p.BLEND_RGB_MULT)
  elif cd>0:
   h=round(48*cd/skill.cooldown)
   tile.fill((60,62,75),(0,48-h,48,h),special_flags=p.BLEND_RGB_MULT)
  s.blit(tile,(x+4,589))
  if locked:label(s,x+27,609,f'Nv.{skill.level}',14,GOLD)
  elif cd>0:label(s,x+28,609,f'{cd:.1f}',18)
  chip(s,x+14,636,str((i+1)%10))
  if hover:tip=(skill.name+'   •   '+TYPES.get(skill.move.element,TYPES['normal'])[0],f'Nv. {skill.level}     Dano {skill.move.power}     Alcance {skill.reach}     Recarga {skill.cooldown:g} s')
 for i,key in enumerate('EFI'):
  x=760+i*60
  panel(s,x,584,55,59,'on' if i==0 and g.hp<=30 or i==2 and g.bag else 'base')
  badge(s,x+27,610,18) if i==0 else icon(x+27,610,i+3);chip(s,x+14,636,key)
  if i==0:label(s,x+41,631,g.balls,14)
  if p.Rect(x,582,58,64).collidepoint(g.cursor):tip=[('Capturar','Reduza a vida do alvo para 30% ou menos'),('Seguir','O parceiro volta a seguir Kaio'),('Mochila','Confira os itens e as quantidades disponíveis')][i]
 button(s,g,945,590,57,46,'Esc')
 if g.bag or g.paused:return None
 if tip:
  panel(s,313,493,474,75)
  label(s,550,516,tip[0],21,GOLD,title=True);label(s,550,545,tip[1],15)
 return tip
def pause(g,s):
 shade(s);panel(s,305,86,490,486)
 label(s,550,138,'Menu do treinador',34,GOLD,title=True);filigree(s,550,172,334)
 for i,(k,desc) in enumerate([('WASD','Mover Kaio'),('Enter','Conversar ou entrar'),('Tab','Alternar abas do depósito'),('Esc','Voltar')] if g.area else [('WASD','Mover Kaio'),('F1 – F3','Escolher parceiro'),('1 – 0   /   G','Golpes e suporte'),('E   /   I','Capturar e abrir mochila'),('Clique direito','Enviar parceiro'),('H','Mostrar ou ocultar interface')]):
  label(s,350,204+i*33,k,16,GOLD,'midleft');label(s,750,204+i*33,desc,16,PAPER,'midright')
 button(s,g,346,412,408,48,'F8    Efeitos de luz e câmera   •   '+('Ligados' if g.effects else 'Desligados'))
 button(s,g,346,484,408,54,'Esc    Continuar',True)
def world(g,s,icon):
 if g.hidden:
  if g.paused:pause(g,s)
  return
 partybar(g,s);compass(g,s)
 button(s,g,920,200,164,40,'Tab   Pokédex',True);badge(s,939,220,10)
 engaged=g.active and g.hp and not g.caught
 if engaged:
  panel(s,409,13,282,66,'red')
  label(s,428,34,'Stantler selvagem',20,PAPER,'midleft',True);label(s,675,35,f'{g.hp} / 100',15,PAPER,'midright')
  meter(s,427,55,246,7,g.hp/100,'de6754')
 else:
  panel(s,427,12,246,43);badge(s,451,33)
  label(s,563,33,'Praça do Cedro' if g.pos.y<0 else 'Trilha do Cedro',20,GOLD,title=True)
 tip=hotbar(g,s,icon)
 if not tip:
  msg=''
  if g.attempt:
   a=g.attempt
   msg='Captura em andamento' if a.age<a.result else 'Captura confirmada!' if a.success else 'Escapou!'
  elif not g.life and any(party.stats(g,k)[1] for k in party.roster(g)):msg='P    Escolher outro parceiro'
  elif g.caught or not g.hp or not g.life:msg=('Stantler capturado' if g.caught else 'Fim do combate')+'     •     R   Reiniciar'
  elif g.expire>g.t:msg=g.note
  elif clinic.near(g):msg='Enter    Entrar no Centro Pokémon'
  elif g.hp<=30:msg='E    Capturar Stantler'
  if msg:toast(s,msg)
 if g.bag:
  panel(s,786,198,300,362)
  label(s,814,234,'Mochila',24,GOLD,'midleft',True)
  button(s,g,1029,213,42,38,'×')
  for i,item in enumerate(ITEMS):
   y=283+i*48;icon(820,y,ICONS[i]);label(s,850,y,item,16,PAPER,'midleft');label(s,1050,y,g.progress.pack[i],17,GOLD,'midright')
   line(s,'47514b',815,y+22,1055,y+22)
  label(s,936,526,'Depósito no Centro Pokémon',14,JADE)
 if g.paused:pause(g,s)
def depot(s,g,icon):
 shade(s);panel(s,169,37,762,586)
 label(s,550,81,'PC de Kaio',31,GOLD,title=True)
 button(s,g,862,60,42,38,'×')
 for j,name in enumerate(('Pokémon','Itens')):button(s,g,204+j*349,118,342,47,name,g.tab==j)
 for x,txt in [(349,'Item' if g.tab else 'Parceiro'),(617,'Mochila' if g.tab else 'Equipe'),(799,'Depósito')]:label(s,x,192,txt,16,GOLD)
 for i,key in enumerate(ITEMS if g.tab else party.owned(g)):
  y=238+i*57
  hover=p.Rect(203,y-26,693,53).collidepoint(g.cursor)
  panel(s,203,y-26,693,53,'green' if i==g.row else 'on' if hover else 'base')
  if g.tab:
   icon(241,y,ICONS[i]);a,b=g.progress.pack[i],g.progress.vault[i];name=key
  else:
   pr,hp,_=party.stats(g,key)
   im=party.portrait(pr.form);s.blit(im,im.get_rect(center=(244,y)))
   name=pr.form.capitalize()+f'    Nv. {pr.level}'
   a,b=('Retirar','Guardado') if key in g.progress.stored else ('Em campo' if key==g.progress.key else 'Na equipe','Guardar')
  label(s,285,y,name,17,PAPER,'midleft')
  for x,v in [(617,a),(799,b)]:
   if v in ('Retirar','Guardar'):button(s,g,x-67,y-19,134,38,v)
   else:label(s,x,y,v,17,JADE if g.tab else MUTED)
 if not g.tab:
  portraits=party.roster(g)
  label(s,550,423,'Equipe atual',17,GOLD,title=True)
  for i,key in enumerate(portraits):
   im=party.portrait(party.stats(g,key)[0].form)
   s.blit(im,im.get_rect(center=(550+(i-(len(portraits)-1)*.5)*74,466)))
 label(s,550,513,g.message if g.until>g.clock else 'Selecione uma linha ou clique na coluna de destino',15,JADE)
 for x,w,t in [(233,195,'←   Retirar'),(452,169,'Guardar   →'),(648,218,'Tab   Trocar aba')]:button(s,g,x,535,w,39,t)
 label(s,550,594,'Esc   Fechar',15,MUTED)
def hall(g,s,here,icon):
 if g.menu=='depot':depot(s,g,icon)
 elif g.menu=='guide':
  shade(s);panel(s,227,114,646,432)
  label(s,550,169,'Guia da Praça do Cedro',30,GOLD,title=True);filigree(s,550,206,425)
  for j,(a,b) in enumerate([('Balcão','Recupere sua equipe com Lia.'),('Terminal direito','Guarde Pokémon e itens.'),('Ponte ao sul','Volte à trilha dos Stantler.'),('F1 a F3','Troque de parceiro na trilha.')]):
   label(s,271,245+j*52,a,17,JADE,'midleft');label(s,821,245+j*52,b,17,PAPER,'midright')
  button(s,g,410,452,280,52,'Enter   Fechar',True)
 elif g.menu or g.care is not None:
  panel(s,71,429,958,215)
  im=portrait(292);s.blit(im,im.get_rect(midbottom=(231,639)))
  badge(s,403,465,15);label(s,433,465,'Enfermeira Lia',28,GOLD,'midleft',True)
  line(s,'57dfff',388,490,983,490)
  if g.care is not None:
   msg='Prontinho! Todos recuperados.' if g.care>=3.25 else 'Só um momento, Kaio. Vou cuidar deles.'
   for i,key in enumerate(party.roster(g)):
    pr,hp,_=party.stats(g,key);x=388+200*i
    label(s,x,574,pr.form.capitalize(),15,PAPER,'midleft')
    label(s,x+173,574,f'{hp}/{pr.max_hp}',14,JADE,'midright')
    meter(s,x,593,174,6,hp/pr.max_hp,JADE if hp else RED)
  else:
   msg={'talk':'Olá, Kaio! Quer que eu cuide dos seus Pokémon?','done':'Toda a equipe está com a vida cheia. Boa viagem!','healthy':'Seus Pokémon já estão com a vida cheia!'}[g.menu]
   button(s,g,388,559,288,54,'Enter    Curar equipe' if g.menu=='talk' else 'Enter    Obrigado!',True)
   if g.menu=='talk':button(s,g,702,559,271,54,'Esc    Agora não')
  label(s,387,521,msg,20,PAPER,'midleft')
 else:
  panel(s,17,16,237,46,'red');badge(s,40,39);label(s,149,39,'Centro Pokémon',20,GOLD,title=True)
  hints={'exit':'Sair para a praça','guide':'Ler o guia','talk':'Falar com Lia','depot':'Abrir depósito'}
  toast(s,g.message if g.until>g.clock else 'Enter    '+hints[here] if here else 'WASD    Aproxime-se do balcão ou dos terminais',616)
 if g.paused:pause(g,s)
def pause_click(g,q):
 if p.Rect(346,412,408,48).collidepoint(q):g.action(p.K_F8)
 elif p.Rect(346,484,408,54).collidepoint(q):g.action(p.K_ESCAPE)

DEX={
 'squirtle':(7,'water','0,5 m','9,0 kg','Recolhe-se no casco para se proteger.','Evolui para Wartortle no nível 16.'),
 'wartortle':(8,'water','1,0 m','22,5 kg','Usa as orelhas e a cauda para se equilibrar na água.','Evolui para Blastoise no nível 36.'),
 'blastoise':(9,'water','1,6 m','85,5 kg','Os canhões do casco disparam jatos de alta pressão.','Evolução de Wartortle.'),
 'stantler':(234,'normal','1,4 m','71,2 kg','As curvas dos chifres confundem os sentidos.','Sem evolução disponível no Vale.')}
def dex_select(g,index):
 g.dex=index%len(DEX)
 g.specimen=party.Motion(party.RIGS[tuple(DEX)[g.dex]],1,seed=23)
 g.dex_time=0
 g.audio('clinic'+str(g.dex%3))
def dex_key(g,k):
 if k in (p.K_TAB,p.K_ESCAPE):g.dex=None;g.specimen=None
 elif k in (p.K_LEFT,p.K_RIGHT):dex_select(g,g.dex+(1 if k==p.K_RIGHT else -1))
 elif k in (p.K_UP,p.K_DOWN):g.specimen.facing=(g.specimen.facing+(1 if k==p.K_UP else -1))%8
def dex_click(g,q):
 if p.Rect(880,78,65,42).collidepoint(q):dex_key(g,p.K_ESCAPE)
 for i in range(len(DEX)):
  if p.Rect(163+195*i,502,186,70).collidepoint(q):dex_select(g,i)
 if p.Rect(173,144,283,266).collidepoint(q):dex_key(g,p.K_UP)
def pokedex(g,s):
 shade(s,175)
 p.draw.rect(s,C('730e36'),(129,54,842,563),border_radius=38)
 p.draw.rect(s,C('ff4554'),(129,46,842,562),border_radius=38)
 p.draw.rect(s,C('d92142'),(143,58,814,538),border_radius=28)
 for r,c in [(33,'6e1c38'),(30,'ffffff'),(26,'064881'),(22,'019dec'),(16,'52ddff')]:dot(s,c,183,96,r)
 dot(s,'ffffff',176,88,7)
 for i,c in enumerate(['ff8290','ffe577','69fcac']):dot(s,c,231+19*i,77,6)
 label(s,231,106,'POKÉDEX',26,PAPER,'midleft')
 label(s,855,98,'←   →    Escolher Pokémon',16,PAPER,'midright')
 button(s,g,880,78,65,42,'Esc')
 panel(s,152,137,796,349)
 form=tuple(DEX)[g.dex];num,element,height,mass,bio,evo=DEX[form]
 p.draw.rect(s,C('9ae6f5'),(173,157,280,239),border_radius=15)
 for r,c in [(107,'c1f4ff'),(99,'9ae6f5')]:dot(s,c,313,276,r)
 box(s,'c1f4ff',173,270,280,12);dot(s,'c1f4ff',313,276,40);dot(s,'9ae6f5',313,276,29)
 im=g.specimen.pose(g.dex_time)[0]
 im=im.subsurface(im.get_bounding_rect())
 im=p.transform.scale_by(im,min(2.15,211/im.get_height(),256/im.get_width()))
 oval(s,'65b8d4',313,364,im.get_width()*.41,11)
 s.blit(im,im.get_rect(midbottom=(313,368)))
 label(s,313,423,height+'     •     '+mass,20)
 label(s,313,452,'↑  ↓    Girar Pokémon',16,GOLD)
 label(s,476,189,f'#{num:03}   {form.capitalize()}',28,PAPER,'midleft')
 name,c=TYPES[element]
 p.draw.rect(s,C(c),(798,171,119,36),border_radius=18);label(s,857,189,name,17)
 label(s,476,234,bio,17,PAPER,'midleft');label(s,476,263,evo,17,GOLD,'midleft')
 line(s,'446587',476,287,916,287)
 for i,skill in enumerate(BOOKS[form]):
  x=476+225*(i//5);y=311+32*(i%5)
  s.blit(p.transform.smoothscale(move_icon(skill.name,skill.move.element),(25,25)),(x,y-12))
  label(s,x+32,y,skill.name,16,PAPER,'midleft');label(s,x+204,y,'Nv. '+str(skill.level),14,GOLD,'midright')
 for i,k in enumerate(DEX):
  x=163+195*i
  panel(s,x,502,186,70,'on' if i==g.dex else 'base')
  im=party.portrait(k);s.blit(im,im.get_rect(center=(x+34,537)))
  label(s,x+68,524,f'#{DEX[k][0]:03}',14,GOLD,'midleft')
  label(s,x+68,547,k.capitalize(),17,PAPER,'midleft')
