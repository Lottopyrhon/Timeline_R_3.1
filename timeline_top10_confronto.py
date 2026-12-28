import csv,itertools,argparse,json
from collections import Counter
from pathlib import Path

def key(s):
 t=tuple(sorted(map(int,s.strip().split('-'))))
 if len(t)!=3 or len(set(t))!=3 or not all(1<=n<=90 for n in t): raise ValueError(s)
 return t

def read(p):
 with open(p,encoding='utf-8-sig',newline='') as f: return list(csv.DictReader(f,delimiter=';'))

def write(p,rows,fields):
 with open(p,'w',encoding='utf-8-sig',newline='') as f:
  w=csv.DictWriter(f,fieldnames=fields,delimiter=';',extrasaction='ignore');w.writeheader();w.writerows(rows)

def main():
 ap=argparse.ArgumentParser();ap.add_argument('csv');ap.add_argument('--asu');ap.add_argument('--output',default='timeline_top10.csv');a=ap.parse_args()
 rows=read(a.csv); pred={key(r['terna']):r for r in rows}
 if len(pred)!=len(rows): raise ValueError('Terne duplicate')
 cnt=Counter(n for t in pred for n in t); pool={n for n,c in cnt.items() if c==346}
 expected={t for t in itertools.combinations(range(1,91),3) if len(set(t)&pool)>=2}
 exact=len(pool)==5 and set(pred)==expected
 refs={}
 if a.asu:
  for r in read(a.asu):
   t=key(r['terna']);v=r.get('VS_AUTORE','')
   if t in refs: raise ValueError('Duplicato ASU')
   refs[t]=v
 common=set(pred)&set(refs)
 out=[]
 for i,r in enumerate(sorted(rows,key=lambda r:(float(r['ORDINE_STIMATO']) if r.get('ORDINE_STIMATO') else float('inf'),key(r['terna'])))[:10],1):
  q=dict(r);q['POSIZIONE']=i;q['VS_AUTORE']=refs.get(key(r['terna']),r.get('VS_AUTORE',''));q['STATO']='NON VERIFICATO' if not q['VS_AUTORE'] else 'RIFERIMENTO PRESENTE';out.append(q)
 fields=['POSIZIONE']+list(rows[0])+['STATO'];write(a.output,out,fields)
 report={'corpi':len(pred),'cinquina_inferita':sorted(pool),'regola_esatta_sul_csv':exact,'ASU_fornito':bool(a.asu),'comuni':len(common),'solo_emulatore':len(set(pred)-set(refs)) if a.asu else None,'solo_ASU':len(set(refs)-set(pred)) if a.asu else None,'terna_solo_emulatore':['-'.join(map(str,t)) for t in sorted(set(pred)-set(refs))] if a.asu else None,'terna_solo_ASU':['-'.join(map(str,t)) for t in sorted(set(refs)-set(pred))] if a.asu else None}
 Path(a.output+'.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8');print(json.dumps(report,ensure_ascii=False))
if __name__=='__main__':main()
