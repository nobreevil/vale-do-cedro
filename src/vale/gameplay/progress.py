"""Per-companion growth. Save only long-term progression, never a running battle."""
from dataclasses import dataclass
from pathlib import Path
import json
from vale.catalog import get_catalog

@dataclass(frozen=True)
class Line:
    start:int
    forms:tuple
    lessons:tuple

_cat = get_catalog()
KANTO_WATER = tuple(tuple(pair) for pair in _cat.evolution_chains['kanto_water'])
LINES = {
    key: Line(
        cfg['start'],
        tuple(tuple(pair) for pair in (_cat.evolution_chains[cfg['chain']] if 'chain' in cfg else cfg['forms'])),
        tuple(tuple(pair) for pair in cfg['lessons']),
    )
    for key, cfg in _cat.partner_lines.items()
}

def stage_for(level,forms=KANTO_WATER):
 if level<1:raise ValueError('Nível inválido')
 return next(name for minimum,name in reversed(forms) if minimum<=level)

class Growth:
 def __init__(self,path=None):
  self.path=Path(path) if path else None
  self.key='blastoise'
  self.total=dict.fromkeys(LINES,0)
  self.stored=set()
  self.pack=get_catalog().starting_pack
  self.vault=[0]*len(self.pack)
  self.error=False;self.captured=False
  if self.path and self.path.exists():
   try:
    data=json.loads(self.path.read_text())
    if data['partner'] not in LINES:data['partner']='blastoise'
    if not isinstance(data['xp'],dict) or data['partner'] not in data['xp']:raise ValueError
    for key in LINES:
     n=data['xp'].get(key,0)
     if type(n)!=int or not 0<=n<=1000000:raise ValueError
    self.captured=data.get("captured",False) or data["partner"]=="stantler"
    self.key=data['partner']
    self.stored=set(data.get('stored',[])) & set(LINES)-{self.key}
    for field in ('pack','vault'):
     items=data.get(field,getattr(self,field))
     if len(items)!=5 or not all(type(v)==int and v>=0 for v in items):raise ValueError
     setattr(self,field,items)
    self.total.update({k:data['xp'].get(k,0) for k in LINES})
   except (OSError,ValueError,KeyError,TypeError):
    self.error=True
  self.refresh()

 def save(self):
  if not self.path or self.error:return
  try:
   tmp=self.path.with_suffix('.tmp')
   tmp.write_text(json.dumps(dict(partner=self.key,xp=self.total,captured=self.captured,stored=sorted(self.stored),pack=self.pack,vault=self.vault)))
   tmp.replace(self.path)
  except OSError:self.error=True

 def refresh(self):
  line=LINES[self.key]
  self.xp=self.total[self.key]
  self.level=line.start
  self.need=100
  while self.xp>=self.need:
   self.xp-=self.need
   self.level+=1
   self.need+=20
  self.form=stage_for(self.level,line.forms)
  self.skills={0,1,2,3}|{slot for level,slot in line.lessons if level<=self.level}
  self.max_hp=66+min(36,self.level)+6*(self.level>=16)+12*(self.level>=36)+min(180,6*max(0,self.level-36))

 def switch(self):
  order=['blastoise','squirtle']+(['stantler'] if self.captured else [])
  self.key=order[(order.index(self.key)+1)%len(order)]
  self.refresh()
  self.save()

 def gain(self,amount):
  before=self.form,self.level,self.skills,self.max_hp
  self.total[self.key]=min(1000000,self.total[self.key]+amount)
  self.refresh();self.save()
  return before
