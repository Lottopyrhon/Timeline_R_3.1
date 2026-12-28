"""Conteggio degli eventi Timeline, ricostruito dalla spiegazione ASU #2.244.

Per ogni occorrenza storica (esclusa quella di riferimento) si verifica se il
medesimo numero ricompare entro N estrazioni più recenti. Si contano i successi
fra le prime 13, 25 e 91 occorrenze storiche. Per i gruppi si distinguono:
- qualsiasi elemento del gruppo seguito da qualsiasi elemento del gruppo;
- qualsiasi elemento del gruppo seguito dalla ripetizione dello stesso elemento.

Il conteggio per ruota è implementato. La variante "tutte le ruote" richiede
una definizione certa dell'ordine temporale/aggregazione delle estrazioni e
non viene simulata qui.
"""
from __future__ import annotations

SOGLIE = (13, 25, 91)


def _presenze(rows, n):
    """Indici, in ordine dal più recente al più vecchio, delle presenze di n."""
    return [i for i, (_, nums) in enumerate(reversed(rows)) if n in nums]


def _successi(posizioni, finestra, soglie=SOGLIE):
    """Conteggi cumulativi sui primi 13/25/91 eventi storici.

    Per una presenza alla posizione p (più vecchia), una ripetizione nei
    successivi colpi cronologici è una presenza nelle posizioni [p-finestra,p).
    La presenza corrente (posizione 0) è il riferimento, non un evento storico.
    """
    storiche = [p for p in posizioni if p > 0]
    esiti = []
    for p in storiche:
        esiti.append(any((p - finestra) <= q < p for q in posizioni))
    return [sum(esiti[:k]) for k in soglie]


def eventi_individuali(rows, numero, finestra, soglie=SOGLIE):
    return _successi(_presenze(rows, numero), finestra, soglie)


def eventi_gruppo(rows, terna, finestra, soglie=SOGLIE):
    """Ritorna (any_any, any_same), ognuno come tripla 13/25/91.

    Ogni precedente estrazione contenente almeno un elemento della terna è
    un evento. Si controllano le estrazioni più recenti entro la finestra.
    """
    rev = [set(nums) for _, nums in reversed(rows)]
    gruppo = set(terna)
    pos = [i for i, nums in enumerate(rev) if nums & gruppo]
    any_any, any_same = [], []
    for p in pos:
        if p == 0:
            continue
        recenti = rev[max(0, p - finestra):p]
        origine = rev[p] & gruppo
        any_any.append(any(bool(x & gruppo) for x in recenti))
        any_same.append(any(any(n in x for x in recenti) for n in origine))
    return ([sum(any_any[:k]) for k in soglie],
            [sum(any_same[:k]) for k in soglie])


def misura_eventi_ruota(rows, terna):
    """Dizionario con 30 misure: 2 dimensioni x 5 famiglie x 3 soglie."""
    out = {}
    for dim, finestra in ((18, 18), (7, 7)):
        for idx, n in enumerate(terna, 1):
            for j, v in enumerate(eventi_individuali(rows, n, finestra), 1):
                out[f"E{dim}_N{idx}_{j}"] = v
        aa, ass = eventi_gruppo(rows, terna, finestra)
        for j, v in enumerate(aa, 1):
            out[f"E{dim}_ANY_{j}"] = v
        for j, v in enumerate(ass, 1):
            out[f"E{dim}_SELF_{j}"] = v
    return out
