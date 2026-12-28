"""Audit strutturale Timeline-R 3.5. Uso: py AUDIT_EVENTI_35_STRUTTURALE.py archivio.txt
Solo libreria standard + timeline_r.py, eventi.py, integrazione.py del pacchetto.
Non modifica il motore operativo. Non certifica formule ASU.
"""
import csv, sys, itertools, hashlib
from functools import lru_cache
from datetime import date
from pathlib import Path
from bisect import bisect_left
from timeline_r import carica
S=(13,25,91)
TARGET={11:(8,23,53),63:(12,19,50),64:(9,20,46)}
T18={11:(4,12,60),63:(4,9,49),64:(7,12,50)}
CASES=[('BA',date(2026,12,22),(21,44,61),(2,7,13,21,27,42),(3,11,20,38,50,67),494),('FI',date(2026,9,5),(9,78,89),(4,7,11,18,27,43),(5,10,16,26,39,62),700),('NA',date(2026,12,19),(21,34,41),(2,5,12,19,26,40),(3,8,18,27,38,58),764)]
D=date(2026,6,18)
@lru_cache(maxsize=256)
def block_anchors(positions,span,phase,min_hits):
    pset=set(positions); end=max(positions)+1
    return tuple(p for p in range(phase,end-span+1,span) if sum(q in pset for q in range(p,p+span))>=min_hits)

def flags(pos, length, model, span=7, phase=0, lag=0, skip=0, min_hits=1):
    """pos decrescenti nel tempo: 0=estrazione riferimento. Esclude sempre il futuro oltre riferimento."""
    positions=[p for p in pos if p>=0]; pset=set(positions)
    if model=='ref_blocks':
        # Blocchi completi ancorati al riferimento; i parziali sono esclusi.
        anchors=block_anchors(tuple(positions),span,phase,min_hits)
    else: anchors=positions
    if len(anchors)<91+skip: return None
    result=[]
    for p in anchors[skip:skip+91]:
        if model=='future': idx=range(p-lag-length,p-lag)
        elif model=='past': idx=range(p+1+lag,p+1+lag+length)
        elif model=='origin_blocks': idx=range(p-lag-span*(phase+1),p-lag-span*phase)
        elif model=='ref_blocks': idx=range(p+span+lag,p+span+lag+length)
        elif model=='sliding': idx=range(p-lag-length,p-lag)
        else: raise ValueError(model)
        idx=list(idx); valid=all(q>=0 for q in idx)
        hits=sum(q in pset for q in idx) if valid else 0
        result.append((p,int(valid and hits>=min_hits),valid,hits))
    return result

def values(fs): return tuple(sum(x[1] for x in fs[:k]) for k in S)
def score(got):
    diffs=[a-b for n in TARGET for a,b in zip(got[n],TARGET[n])]
    return sum(map(abs,diffs)),sum(x==0 for x in diffs),max(map(abs,diffs))
def write(path,header,rows):
    with open(path,'w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f,delimiter=';');w.writerow(header);w.writerows(rows)
def dim06(data):
    out=[]
    for wheel,d,t,sp,tp,peso in CASES:
        rows=[nums for day,nums in reversed(data[wheel]) if day<=d]
        if len(rows)<432 or not data[wheel] or d not in {x[0] for x in data[wheel]}:
            out.append((wheel,d,t,'STORICO_INSUFFICIENTE',None,None,None,None));continue
        hits=[sum(n in t for n in a) for a in rows]
        a=[sum(any(hits[i:i+6]) for i in range(0,k*6,6)) for k in (5,12,24,36,48,72)]
        b=[sum(hits[:k*6]) for k in (5,12,24,36,48,72)]
        ps=[]
        for n in t:
            occurrences=[i for i,x in enumerate(rows,1) if n in x]
            ps.append(occurrences[9] if len(occurrences)>=10 else None)
        pp=sum(ps) if None not in ps else None
        exact=sum(x==y for x,y in zip(a+b,sp+tp))+int(pp==peso)
        out.append((wheel,d,'-'.join(map(str,t)),'OK' if exact==13 else 'DIFFERENTE',exact,','.join(map(str,a)),','.join(map(str,b)),pp))
    return out

def main(path,outdir='audit35_risultati'):
    data,sha=carica(path); rows=[r for r in data['RO'] if r[0]<=D]
    if not rows or rows[-1][0]!=D: raise ValueError('Riferimento Roma assente')
    rev=[set(nums) for _,nums in reversed(rows)]
    pos={n:[i for i,x in enumerate(rev) if n in x] for n in TARGET}
    # Modelli discreti espliciti. phase = blocco successivo per origin_blocks, allineamento per ref_blocks.
    configs=[]
    for length,lag,skip,mh in itertools.product(range(1,31),range(0,4),(0,1,2),(1,2,3)):
        for model in ('future','past','sliding'):
            configs.append((model,length,7,0,lag,skip,mh))
    for span,phase,lag,skip,mh in itertools.product((7,14),range(0,4),range(0,3),(0,1,2),(1,2,3)):
        configs.append(('origin_blocks',span,span,phase,lag,skip,mh))
    for span,phase,length,lag,skip,mh in itertools.product((7,14),range(0,7),range(1,22),range(0,3),(0,1,2),(1,2)):
        if phase>=span: continue
        configs.append(('ref_blocks',length,span,phase,lag,skip,mh))
    # Duplicati future/sliding deliberatamente NON testati: stesso predicato.
    configs=[c for c in configs if c[0]!='sliding']
    ranking=[]; seen={}; invalid=0
    for c in configs:
        model,length,span,phase,lag,skip,mh=c
        if mh>length: invalid+=1;continue
        ff={n:flags(pos[n],length,model,span,phase,lag,skip,mh) for n in TARGET}
        if any(v is None or any(not x[2] for x in v) for v in ff.values()): invalid+=1;continue
        got={n:values(v) for n,v in ff.items()}; err,exact,mx=score(got)
        # Separare firme osservate identiche per segnalare equivalenze sulla sola ancora.
        signature=tuple(tuple(x[1] for x in ff[n]) for n in TARGET)
        seen.setdefault(signature,0);seen[signature]+=1
        ranking.append((err,-exact,mx,c,got,signature))
    ranking.sort(key=lambda x:(x[0],x[1],x[2],x[3]));
    if not ranking: raise ValueError('Nessuna configurazione valida: storico insufficiente')
    out=Path(outdir);out.mkdir(exist_ok=True)
    write(out/'audit35_classifica.csv',['errore','esatti','errore_max','modello','lunghezza','blocco','fase','lag','skip','min_presenze','valori_11','valori_63','valori_64','equivalenti_sull_ancora'],[(e,-x,m,*c,*['-'.join(map(str,g[n])) for n in TARGET],seen[sig]) for e,x,m,c,g,sig in ranking])
    e,x,m,c,g,sig=ranking[0]; model,length,span,phase,lag,skip,mh=c
    write(out/'audit35_dettaglio.csv',['numero','soglia','ASU','candidato','differenza'],[(n,k,t,v,v-t) for n in TARGET for k,t,v in zip(S,TARGET[n],g[n])])
    trace=[]
    for n in TARGET:
        ff=flags(pos[n],length,model,span,phase,lag,skip,mh)
        for i,(p,f,v,h) in enumerate(ff,1): trace.append((n,i,rows[-1-p][0],f,sum(z[1] for z in ff[:i]),h,v))
    write(out/'audit35_traccia.csv',['numero','ordine','data_origine','successo','cumulato','presenze_finestra','finestra_completa'],trace)
    # Controllo riproduzione candidato DIM18 della 3.4, non formula originale.
    p18={n:[p for p in pos[n] if p>=0] for n in TARGET}
    got18={n:values(flags(p18[n],18,'future',lag=0,skip=0)) for n in TARGET}
    write(out/'audit35_dim18.csv',['numero','atteso','candidato','esatti'],[(n,'-'.join(map(str,T18[n])),'-'.join(map(str,got18[n])),sum(a==b for a,b in zip(T18[n],got18[n]))) for n in TARGET])
    write(out/'audit35_dim06.csv',['ruota','data','terna','stato','esatti','spaziali','temporali','peso'],dim06(data))
    (out/'audit35_meta.txt').write_text(f'SHA256={sha}\nRiferimento={D}\nEstrazioni_RO={len(rows)}\nConfigurazioni_proposte={len(configs)}\nValide={len(ranking)}\nScartate_incomplete_o_impossibili={invalid}\nMigliore={c}\nErrore={e}\nEsatti={-x}/9\nEquivalenti_sull_ancora={seen[sig]}\nNon usare i dati successivi al riferimento. Nessuna formula promossa.\n',encoding='utf-8')
    print('Migliore:',c,'errore:',e,'esatti:',-x,'/9',g)
    print('DIM18 candidato:',got18)
    print('DIM06:',dim06(data)); print('SHA256:',sha,'RO:',len(rows)); print('Output:',out)
if __name__=='__main__':
    if len(sys.argv) not in (2,3): raise SystemExit('Uso: py AUDIT_EVENTI_35_STRUTTURALE.py archivio.txt [cartella_output]')
    main(sys.argv[1],sys.argv[2] if len(sys.argv)==3 else 'audit35_risultati')
