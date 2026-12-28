"""Timeline-R 3.4: audit separato DIM18/DIM07, nessuna modifica al motore.
Uso: py AUDIT_EVENTI_34.py "Estrazionales lotto.txt"
Richiede timeline_r.py e eventi.py nella stessa cartella.
"""
import csv, sys, itertools
from datetime import date
from timeline_r import carica
from eventi import misura_eventi_ruota
TARGET={18:{11:(4,12,60),63:(4,9,49),64:(7,12,50)},7:{11:(8,23,53),63:(12,19,50),64:(9,20,46)}}
S=(13,25,91)
def flags_for(rev,n,w,inc,skip):
    pos=[i for i,x in enumerate(rev) if n in x and (i>0 or inc)]
    if len(pos)<91+skip: raise ValueError(f'Storico insufficiente per {n}: {len(pos)}')
    return [(i,int(any(n in rev[j] for j in range(max(0,i-w),i)))) for i in pos[skip:skip+91]]
def scores(rows,dim):
    rev=[set(x) for _,x in reversed(rows)]
    out=[]
    for w,inc,skip in itertools.product(range(1,31),(False,True),(0,1)):
        got={n:tuple(sum(v for _,v in flags_for(rev,n,w,inc,skip)[:k]) for k in S) for n in TARGET[dim]}
        err=sum(abs(a-b) for n in got for a,b in zip(got[n],TARGET[dim][n]))
        exact=sum(a==b for n in got for a,b in zip(got[n],TARGET[dim][n]))
        out.append((err,-exact,w,inc,skip,got))
    return sorted(out,key=lambda r:r[:5])
def writer(name,header,rows):
    with open(name,'w',encoding='utf-8-sig',newline='') as f:
        wr=csv.writer(f,delimiter=';');wr.writerow(header);wr.writerows(rows)
def main(path):
    data,sha=carica(path)
    rows=[r for r in data['RO'] if r[0]<=date(2026,6,18)]
    if not rows or rows[-1][0]!=date(2026,6,18): raise ValueError('Data Roma assente')
    rev=[set(x) for _,x in reversed(rows)]
    rankings={d:scores(rows,d) for d in (18,7)}
    writer('audit34_classifica.csv',['dimensione','errore_assoluto','coincidenze','finestra','include_riferimento','skip'],[(d,r[0],-r[1],r[2],r[3],r[4]) for d,rs in rankings.items() for r in rs])
    writer('audit34_dettaglio.csv',['dimensione','numero','soglia','ASU','baseline','candidato','differenza'],[(d,n,k,t,misura_eventi_ruota(rows,(11,63,64))[f'E{d}_N{list(TARGET[d]).index(n)+1}_{j}'],rankings[d][0][5][n][j-1],rankings[d][0][5][n][j-1]-t) for d in (18,7) for n,ts in TARGET[d].items() for j,(k,t) in enumerate(zip(S,ts),1)])
    traces=[]
    for d,rs in rankings.items():
        err,neg,w,inc,skip,got=rs[0]
        print(f'DIM{d}: errore={err}, esatti={-neg}/9, finestra={w}, riferimento={inc}, skip={skip}, valori={got}')
        for n in TARGET[d]:
            for order,(i,flag) in enumerate(flags_for(rev,n,w,inc,skip),1):
                traces.append((d,n,order,rows[-1-i][0].isoformat(),flag,sum(v for _,v in flags_for(rev,n,w,inc,skip)[:order])))
    writer('audit34_traccia.csv',['dimensione','numero','occorrenza','data_origine','successo','cumulato'],traces)
    print('SHA256',sha,'estrazioni Roma',len(rows))
    print('Solo audit su una singola ancora; nessuna formula promossa.')
if __name__=='__main__':
    if len(sys.argv)!=2: raise SystemExit('Uso: py AUDIT_EVENTI_34.py archivio.txt')
    main(sys.argv[1])
