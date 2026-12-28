from pathlib import Path
from datetime import datetime
F=(5,12,24,36,48,72)
RUOTE={'BARI':'BA','CAGLIARI':'CA','FIRENZE':'FI','GENOVA':'GE','MILANO':'MI','NAPOLI':'NA','PALERMO':'PA','ROMA':'RO','TORINO':'TO','VENEZIA':'VE'}
CASI=[('BA','22-12-2026',(21,44,61),(2,7,13,21,27,42),(3,11,20,38,50,67),494),('FI','05-09-2026',(9,78,89),(4,7,11,18,27,43),(5,10,16,26,39,62),700),('NA','19-12-2026',(21,34,41),(2,5,12,19,26,40),(3,8,18,27,38,58),764)]
def leggi(path):
 d={v:{} for v in RUOTE.values()}
 for l in Path(path).read_text(encoding='utf-8-sig').splitlines():
  a=l.split()
  if not a: continue
  if len(a)!=7: raise ValueError(l)
  ds,w,*v=a
  if w not in RUOTE: continue
  dt=datetime.strptime(ds,'%d-%m-%Y').date(); v=tuple(map(int,v))
  if v==(0,)*5: continue
  if len(set(v))!=5 or not all(1<=n<=90 for n in v): raise ValueError(l)
  if dt in d[RUOTE[w]]: raise ValueError('Duplicato')
  d[RUOTE[w]][dt]=v
 return d
def calcola(d,w,data,terna,inclusa=True):
 if len(set(terna))!=3 or not all(1<=v<=90 for v in terna): raise ValueError('Terna non valida')
 dt=datetime.strptime(data,'%d-%m-%Y').date()
 if dt not in d[w]: raise ValueError('Data attiva assente')
 righe=[a for giorno,a in sorted(d[w].items(),reverse=True) if giorno<dt or (inclusa and giorno==dt)]
 if len(righe)<432: raise ValueError('Storico insufficiente')
 return calcola_righe(righe,terna)
def calcola_righe(righe,terna):
 if len(righe)<432: raise ValueError('Storico insufficiente')
 hits=[sum(v in terna for v in a) for a in righe]
 s=[sum(any(hits[i:i+6]) for i in range(0,n*6,6)) for n in F]
 t=[sum(hits[:n*6]) for n in F]
 pesi=[]
 for v in terna:
  pos=[i for i,a in enumerate(righe,1) if v in a]
  pesi.append(pos[9] if len(pos)>=10 else None)
 return s,t,sum(pesi) if None not in pesi else None

def prepara(prof):
 out={}
 for n,(prefix,mask,peso) in prof.items():
  blocks=sum(bool((mask>>(i*6))&63)<<i for i in range(72))
  out[n]=(prefix,blocks,peso)
 return out

def misura(t,prof):
 blocks=0
 for n in t: blocks |= prof[n][1]
 s=[(blocks & ((1<<f)-1)).bit_count() for f in F]
 tt=[sum(prof[n][0][f*6] for n in t) for f in F]
 return s,tt,[prof[n][2] for n in t]

if __name__=='__main__':
 import sys
 d=leggi(sys.argv[1])
 for w,dt,tr,s,t,p in CASI:
  for inc in (True,False):
   x,y,z=calcola(d,w,dt,tr,inc)
   err=sum(abs(a-b) for a,b in zip(x+y,s+t))
   print(w,dt,'inclusa' if inc else 'esclusa',x,y,z,'errore',err,'peso OK',z==p)
