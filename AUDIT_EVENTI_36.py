"""Ricerca esplorativa DIM07 e verifica separata. Non certifica ASU.
Uso: py AUDIT_EVENTI_36.py archivio.txt [output]
"""
import argparse,csv,json,itertools
from pathlib import Path
from datetime import date
from timeline_r import carica
from AUDIT_EVENTI_35_STRUTTURALE import flags,values,score,TARGET,T18,dim06,S,D

def write(path,header,rows):
 with path.open('w',encoding='utf-8-sig',newline='') as f:
  w=csv.writer(f,delimiter=';');w.writerow(header);w.writerows(rows)

def independent(rev,n,length,lag,skip,k):
 # Implementazione separata del predicato future; nessuna chiamata a flags.
 origins=[i for i,row in enumerate(rev) if n in row][skip:skip+k]
 if len(origins)!=k:return None
 return sum(i>=length+lag and any(n in rev[j] for j in range(i-lag-length,i-lag)) for i in origins)

def main(path,outdir):
 data,sha=carica(path); rows=[r for r in data['RO'] if r[0]<=D]
 if not rows or rows[-1][0]!=D:raise ValueError('Data Roma assente')
 rev=[set(nums) for _,nums in reversed(rows)]
 pos={n:[i for i,r in enumerate(rev) if n in r] for n in TARGET}
 out=Path(outdir);out.mkdir(parents=True,exist_ok=True)
 results=[];checks=[]
 # Ricerca esaustiva nel perimetro dichiarato, non su formule arbitrarie.
 for length,lag,skip in itertools.product(range(1,61),range(0,8),range(0,5)):
  for mh in (1,):
   got={n:values(flags(pos[n],length,'future',lag=lag,skip=skip,min_hits=mh)) for n in TARGET}
   err,exact,mx=score(got)
   results.append((err,-exact,mx,length,lag,skip,got))
   for n in TARGET:
    for k,v in zip(S,got[n]):
     iv=independent(rev,n,length,lag,skip,k)
     checks.append((length,lag,skip,n,k,v,iv,int(v==iv)))
 results.sort(key=lambda x:x[:6])
 write(out/'dim07_ricerca.csv',['errore','esatti','errore_max','lunghezza','lag','skip','valori_11','valori_63','valori_64'],[(e,-x,m,l,g,s,*['-'.join(map(str,v[n])) for n in TARGET]) for e,x,m,l,g,s,v in results])
 write(out/'verifica_indipendente.csv',['lunghezza','lag','skip','numero','soglia','audit35','indipendente','coincide'],checks)
 write(out/'dim06.csv',['ruota','data','terna','stato','esatti','spaziali','temporali','peso'],dim06(data))
 p18={n:[i for i,r in enumerate(rev) if n in r] for n in TARGET}
 g18={n:values(flags(p18[n],18,'future')) for n in TARGET}
 write(out/'dim18.csv',['numero','atteso','candidato','esatti'],[(n,'-'.join(map(str,T18[n])),'-'.join(map(str,g18[n])),sum(a==b for a,b in zip(T18[n],g18[n]))) for n in TARGET])
 report={'sha256_archivio':sha,'riferimento':str(D),'configurazioni':len(results),'migliore':results[0][:6],'verifica_indipendente_coincidenze':sum(r[-1] for r in checks),'verifica_indipendente_totale':len(checks),'dim06_esatti':sum(r[4] or 0 for r in dim06(data)),'dim18_esatti':sum(sum(a==b for a,b in zip(T18[n],g18[n])) for n in TARGET),'avvertenza':'Ricerca explorativa su una sola ancora DIM07. Nessuna formula ASU promossa.'}
 (out/'report.json').write_text(json.dumps(report,indent=2,ensure_ascii=False),encoding='utf-8')
 print(json.dumps(report,indent=2,ensure_ascii=False))
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('archivio');p.add_argument('output',nargs='?',default='risultati36');a=p.parse_args();main(a.archivio,a.output)
