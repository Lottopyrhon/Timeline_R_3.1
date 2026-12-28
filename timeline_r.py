"""TIMELINE-R 3.2 — emulatore sperimentale, NON software ASU.
Python 3.10+, nessuna dipendenza esterna.
"""
from __future__ import annotations
import argparse, csv, hashlib, itertools, json, statistics, sys
from collections import Counter
from eventi import misura_eventi_ruota
from datetime import datetime
from pathlib import Path
from urllib.request import urlopen, Request

URL = "https://raw.githubusercontent.com/Lottopyrhon/Estrazioni_Unificate/refs/heads/main/Estrazionales%20lotto.txt"
RUOTE = ("BA","CA","FI","GE","MI","NA","PA","RO","TO","VE","NZ")
NOMI = dict(zip(("BARI","CAGLIARI","FIRENZE","GENOVA","MILANO","NAPOLI","PALERMO","ROMA","TORINO","VENEZIA","NAZIONALE"),RUOTE))
FINESTRE = {6:(5,12,24,36,48,72), 7:(12,24,36,48,60,232)}

def data_iso(s):
    for fmt in ("%Y-%m-%d","%d/%m/%Y","%d-%m-%Y"):
        try: return datetime.strptime(s,fmt).date()
        except ValueError: pass
    raise ValueError(f"Data non valida: {s}")

def ruota(s):
    w=NOMI.get(s.upper(),s.upper())
    if w not in RUOTE: raise ValueError(f"Ruota non valida: {s}")
    return w

def terna(s):
    if isinstance(s,str):
        import re
        t=tuple(sorted(map(int,re.split(r"[-.,; /]+",s.strip()))))
    else: t=tuple(sorted(map(int,s)))
    if len(t)!=3 or len(set(t))!=3 or not all(1<=n<=90 for n in t):
        raise ValueError("Terna: tre numeri distinti fra 1 e 90")
    return t

def carica(path, url=URL):
    raw=Path(path).read_bytes() if path else urlopen(Request(url,headers={"User-Agent":"Timeline-R/1.0"}),timeout=45).read()
    dati={w:[] for w in RUOTE}
    viste=set()
    for i,line in enumerate(raw.decode("utf-8-sig").splitlines(),1):
        if not line.strip(): continue
        a=line.split()
        if len(a)!=7: raise ValueError(f"Riga archivio {i}: attesi 7 campi")
        d=data_iso(a[0]); w=ruota(a[1]); nums=tuple(map(int,a[2:]))
        if (d,w) in viste: raise ValueError(f"Duplicato {d} {w}")
        viste.add((d,w))
        if not any(nums): continue
        if len(set(nums))!=5 or not all(1<=n<=90 for n in nums):
            raise ValueError(f"Riga attiva non valida {i}")
        dati[w].append((d,nums))
    for rows in dati.values(): rows.sort()
    return dati,hashlib.sha256(raw).hexdigest()

def candidati(cinquina):
    # Ipotesi documentata, non regola ASU dimostrata.
    return sorted(set(itertools.combinations(sorted(cinquina),3)) |
                  {tuple(sorted((*a,n))) for a in itertools.combinations(cinquina,2)
                   for n in range(1,91) if n not in cinquina})

def profili(rows, dim):
    # Riferimenti in estrazioni attive; spaziale = estrazioni coperte;
    # temporale = presenze cumulate.
    rev=[set(nums) for _,nums in reversed(rows)]
    out={}
    for n in range(1,91):
        hits=[int(n in r) for r in rev]
        pos=[i+1 for i,v in enumerate(hits) if v]
        prefix=[0]
        mask=0
        for i,v in enumerate(hits):
            prefix.append(prefix[-1]+v)
            if v: mask |= 1<<i
        out[n]=(prefix,mask,pos[9] if len(pos)>=10 else None)
    return rev,out

def misura_dim07(t,rev,prof,fin,dim=6):
    s=[]; tt=[]
    mask=0
    for n in t: mask |= prof[n][1]
    for f in fin:
        if dim == 6:
            covered=mask & ((1 << (f*6))-1)
            s.append(sum(bool((covered >> (j*6)) & 63) for j in range(f)))
            tt.append(sum(prof[n][0][f*6] for n in t))
        else:
            s.append((mask & ((1<<f)-1)).bit_count())
            tt.append(sum(prof[n][0][f] for n in t))
    pesi=[prof[n][2] for n in t]
    return s,tt,pesi


def misura(t,rev,prof,fin,dim=6):
    if dim == 7:
        return misura_dim07(t,rev,prof,fin,7)
    if dim != 6: raise ValueError("Dimensione non supportata")
    from integrazione import misura as dim06
    return dim06(t,rev,prof,fin,6)

def ranghi(vals,verso="asc"):
    c=Counter(vals); ordine=sorted(c,reverse=verso=="desc")
    rank={}; posto=1
    for v in ordine:
        rank[v]=posto
        posto+=c[v]
    return [rank[v] for v in vals]

def calcola(rows,dim,modo="860",terne=None,versi=None):
    fin=FINESTRE[dim]
    needed=max(fin)*(6 if dim==6 else 1)
    if len(rows)<needed: raise ValueError(f"Servono almeno {needed} estrazioni attive; disponibili {len(rows)}")
    rev,prof=profili(rows,dim)
    if dim==6:
        from dim06_verificata import prepara
        prof=prepara(prof)
    pop=candidati(rows[-1][1]) if modo=="860" else list(itertools.combinations(range(1,91),3))
    if modo=="860" and len(pop)!=860: raise AssertionError("Popolazione diversa da 860")
    # Per efficienza, misure per terna calcolate con somme di indicatori.
    matr=[]
    for t in pop:
        s,tt,p=misura(t,rev,prof,fin,dim)
        matr.append((t,s,tt,p))
    versi=versi or ["asc"]*12+["desc"]
    if len(versi)!=13: raise ValueError("Specificare 13 versi: S1..S6,T1..T6,P")
    if any(v not in ("asc","desc") for v in versi): raise ValueError("Versi: asc o desc")
    cols=[[m[1][j] for m in matr] for j in range(6)]+[[m[2][j] for m in matr] for j in range(6)]
    # Peso mancante: rango non disponibile per l'intera colonna.
    pesi=[sum(m[3]) if all(x is not None for x in m[3]) else None for m in matr]
    cols.append(pesi)
    ranks=[ranghi(c,v) if all(x is not None for x in c) else [None]*len(c) for c,v in zip(cols,versi)]
    wanted=set(terne) if terne else None
    risultati=[]
    for i,(t,s,tt,p) in enumerate(matr):
        if wanted is not None and t not in wanted: continue
        rs=[r[i] for r in ranks]
        risultati.append({"terna":"-".join(f"{n:02}" for n in t),
            "spaziali":s,"temporali":tt,"pesi_individuali":p,"peso":pesi[i],
            "ranghi_sperimentali":rs,"ordine_stimato":sum(rs) if all(x is not None for x in rs) else None,
            "eventi":misura_eventi_ruota(rows,t),
            "VS_AUTORE":None,"VS_STIMATO":None})
    if wanted is not None:
        trovate={tuple(map(int,r["terna"].split("-"))) for r in risultati}
        if wanted-trovate: raise ValueError(f"Terne fuori dalla popolazione {modo}: {sorted(wanted-trovate)}")
    risultati.sort(key=lambda r:(r["ordine_stimato"] is None,r["ordine_stimato"] or 0,r["terna"]))
    return risultati,len(pop)

def scrivi_csv(path,ris):
    fields=["terna"]+[f"S{i}" for i in range(1,7)]+[f"T{i}" for i in range(1,7)]+["P1","P2","P3","PESO"]+[f"R_{i}" for i in [*(f"S{j}" for j in range(1,7)),*(f"T{j}" for j in range(1,7)),"P"]]+["ORDINE_STIMATO",*([f"E{d}_{fam}_{j}" for d in (18,7) for fam in ("N1","N2","N3","ANY","SELF") for j in (1,2,3)]),"VS_AUTORE","VS_STIMATO"]
    with Path(path).open("w",encoding="utf-8-sig",newline="") as f:
        wr=csv.writer(f,delimiter=";");wr.writerow(fields)
        for r in ris:
            wr.writerow([r["terna"],*r["spaziali"],*r["temporali"],*r["pesi_individuali"],r["peso"],*r["ranghi_sperimentali"],r["ordine_stimato"],*[r["eventi"][f"E{d}_{fam}_{j}"] for d in (18,7) for fam in ("N1","N2","N3","ANY","SELF") for j in (1,2,3)],r["VS_AUTORE"],r["VS_STIMATO"]])

def confronto(ris,path):
    refs={}
    with open(path,encoding="utf-8-sig",newline="") as f:
        for r in csv.DictReader(f,delimiter=";"):
            key="-".join(f"{n:02}" for n in terna(r["terna"]))
            if key in refs: raise ValueError(f"Duplicato riferimento {key}")
            refs[key]=int(r["VS_AUTORE"])
    pred={r["terna"]:r for r in ris}
    common=[(pred[k],v) for k,v in refs.items() if k in pred]
    if not common: raise ValueError("Nessuna terna in comune")
    a=[r["ordine_stimato"] for r,v in common]; b=[v for r,v in common]
    rho=None
    if all(x is not None for x in a) and len(a)>1 and len(set(a))>1 and len(set(b))>1:
        ra=ranghi(a);rb=ranghi(b)
        # Pearson sui ranghi medi, corretti per pari merito.
        def medi(v):
            order=sorted(range(len(v)),key=v.__getitem__); out=[0.0]*len(v); i=0
            while i<len(v):
                j=i+1
                while j<len(v) and v[order[j]]==v[order[i]]: j+=1
                for k in order[i:j]: out[k]=(i+1+j)/2
                i=j
            return out
        x,y=medi(a),medi(b);mx,my=statistics.mean(x),statistics.mean(y)
        rho=sum((u-mx)*(v-my) for u,v in zip(x,y))/(sum((u-mx)**2 for u in x)*sum((v-my)**2 for v in y))**.5
    return {"confrontate":len(common),"riferimenti_non_trovati":sorted(refs.keys()-pred.keys()),"spearman_ordine":rho,"nota":"Confronto ordinale, non calibrazione numerica V.S."}

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--archivio",help="File locale; se omesso usa il repository GitHub")
    ap.add_argument("--data",required=True);ap.add_argument("--ruota",required=True)
    ap.add_argument("--dim",type=int,choices=(6,7),default=6,help="Dimensione Timeline: 6 (predefinita) oppure 7")
    ap.add_argument("--popolazione",choices=("860","completa"),default="860")
    ap.add_argument("--terna",action="append",help="Ripetibile, es. --terna 11-63-64")
    ap.add_argument("--versi",help="13 valori asc/desc separati da virgola, S1..S6,T1..T6,P")
    ap.add_argument("--escludi-data",action="store_true",help="Non usare l'estrazione del giorno")
    ap.add_argument("--output",default="timeline_r.csv")
    ap.add_argument("--confronta",help="CSV separato da ; con colonne terna;VS_AUTORE")
    a=ap.parse_args()
    dati,sha=carica(a.archivio); w=ruota(a.ruota); d=data_iso(a.data)
    rows=[r for r in dati[w] if r[0]<d or (r[0]==d and not a.escludi_data)]
    if not rows or (not a.escludi_data and rows[-1][0]!=d): raise ValueError("Data richiesta assente o inattiva sulla ruota")
    if a.escludi_data and not any(r[0]==d for r in dati[w]): raise ValueError("Data richiesta assente o inattiva sulla ruota")
    if a.popolazione=="completa":
        print("ATTENZIONE: 117480 terne; calcolo puro Python potenzialmente lento.",file=sys.stderr)
    versi=a.versi.split(",") if a.versi else None
    res,n=calcola(rows,a.dim,a.popolazione,[terna(t) for t in a.terna] if a.terna else None,versi)
    scrivi_csv(a.output,res)
    from integrazione import top10, metadati
    top_path=top10(a.output,res)
    meta={"versione":"3.2","ruota":w,"data_richiesta":str(d),"ultima_estrazione_usata":str(rows[-1][0]),
          "include_data":not a.escludi_data,"dimensione":a.dim,"finestre_estrazioni_attive":FINESTRE[a.dim],
          "popolazione":a.popolazione,"corpi":n,"righe_output":len(res),"sha256_archivio":sha,
          "versi":versi or ["asc"]*12+["desc"],
          "limiti":["Popolazione 860 ipotetica","Spaziali DIM06: blocchi coperti; DIM07: estrazioni coperte; non certificato ASU",
                     "Temporali: presenze cumulative","Peso: posizione della decima uscita recente",
                     "Ordine: somma sperimentale dei ranghi, non V.S.","Eventi DIM18 e DIM07 per ruota implementati secondo la procedura descritta nel forum; variante tutte le ruote non implementata","VS_AUTORE e VS_STIMATO lasciati vuoti"]}
    meta.update(metadati(a.dim)); meta["top10_csv"]=top_path
    if a.confronta: meta["confronto"]=confronto(res,a.confronta)
    Path(a.output+".json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf-8")
    print(json.dumps(meta,indent=2,ensure_ascii=False))

if __name__=="__main__":
    try: main()
    except (ValueError,OSError) as e: sys.exit(f"ERRORE: {e}")
