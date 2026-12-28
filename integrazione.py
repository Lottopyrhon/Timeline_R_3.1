"""Integrazione non invasiva: conserva API e separa DIM06 da DIM07."""
import csv, json
from pathlib import Path
import dim06_verificata as d6

def misura(t,rev,prof,fin,dim=6):
    if dim == 6:
        return d6.misura(t,prof)
    raise ValueError("Solo DIM06 nel ponte")

def top10(path,ris):
    import timeline_top10_confronto as top
    rows=top.read(path)
    if not rows: raise ValueError('Nessuna riga per TOP 10')
    out=sorted(rows,key=lambda r:(float(r['ORDINE_STIMATO']) if r.get('ORDINE_STIMATO') else float('inf'),top.key(r['terna'])))[:10]
    for i,r in enumerate(out,1): r['POSIZIONE']=i
    target=str(Path(path).with_suffix(''))+'_top10.csv'
    top.write(target,out,['POSIZIONE']+list(rows[0]))
    return target

def metadati(dim):
    return {'versione_integrata':'3.0','finestre_blocchi':list(d6.F) if dim==6 else None,'estrazioni_per_blocco':6 if dim==6 else None,'finestre_estrazioni_attive':None if dim==6 else [12,24,36,48,60,232], 'stato_dim06':'modulo integrato, benchmark da eseguire su archivio reale','stato_dim07':'algoritmo precedente conservato, non certificato ASU','VS_AUTORE':'solo riferimento fornito','VS_STIMATO':'non implementato'}
