"""Scheda "V.S. dell'autore": i valori si inseriscono a mano e ordinano terne e ruote.

Il programma NON calcola il V.S.: aggiunge intervalli, peso, scarto e un "Ordine stimato".
La stima è una somma pesata delle voci, ricavata dalle 88 terne con coppia 11-64 (Roma, 18/06/2026)
pubblicate con il loro V.S. a pagina 120 della discussione LottoCED. Vale per l'ordine, non per il valore.
"""
import re

import gradio as gr
import numpy as np
import pandas as pd

import timeline

RIGA = re.compile(r"^\s*([A-Za-z]{2})\s+(\d{1,2})[\s\-.]+(\d{1,2})[\s\-.]+(\d{1,2})(?:(?:\s*[=:]\s*|\s+)(-?\d+))?\s*$")

PRIME = 5
SOGLIA_VALIDA = 2650  # regola dell'autore: il pronostico vale solo con V.S. <= 2650
LEGGERO = "background-color:rgba(255,193,7,0.22)"
FORTE = "background-color:rgba(255,193,7,0.45);font-weight:bold"

PESI = {
    "sp0": 229.388,
    "tp0": 142.213,
    "sp1": -106.866,
    "tp1": 245.955,
    "sp2": 162.466,
    "tp2": 83.9443,
    "sp3": -149.867,
    "tp3": 28.0514,
    "sp4": 153.768,
    "tp4": 128.672,
    "sp5": 29.5918,
    "tp5": 16.206,
    "peso_r": 1.89825,
    "peso_t": -46.5713,
    "ev_num0": 185.28,
    "ev_num1": 139.692,
    "ev_num2": 8.1584,
    "ev_any0": -137.221,
    "ev_any1": 108.981,
    "ev_any2": -60.8294,
    "ev_rip0": 87.8784,
    "ev_rip1": -50.2802,
    "ev_rip2": -27.6736,
    "amb_min": -0.0010068,
    "amb_med": 0.0571047,
    "amb_max": -0.333083,
    "amb_somma": -0.186533,
    "scarto": -3.11845,
}


def voci(M, pe, terna):
    """Le voci usate dalla stima (sempre in dimensione 7)."""
    t = np.array(terna)
    spaz, temp = timeline.misure(M, t[None], 7)

    def eventi(col):
        g = np.diff(np.flatnonzero(col))
        return [int((g[-k:] <= 18).sum()) for k in (13, 25, 91)]

    def ritardo(col):
        p = np.flatnonzero(col)
        return len(col) - p[-1] if len(p) else len(col) + 1

    f = {}
    for k in range(6):
        f[f"sp{k}"], f[f"tp{k}"] = spaz[0, k], temp[0, k]
    f["peso_r"] = sum(pe[v][0] for v in terna)
    f["peso_t"] = sum(pe[v][1] for v in terna)
    gruppi = {"ev_num": np.sum([pe[v][2] for v in terna], axis=0),
              "ev_any": eventi(M[:, t - 1].any(1)), "ev_rip": eventi(M[:, t - 1].sum(1) >= 2)}
    for nome, valori in gruppi.items():
        for k in range(3):
            f[f"{nome}{k}"] = valori[k]
    a, b, c = terna
    ambi = sorted(ritardo(M[:, x - 1] & M[:, z - 1]) for x, z in ((a, b), (a, c), (b, c)))
    f["amb_min"], f["amb_med"], f["amb_max"], f["amb_somma"] = *ambi, sum(ambi)
    f["scarto"] = timeline.scarto(spaz, temp, 7)[0]
    return f


def stima(M, pe, terna):
    """Punteggio della stima: più basso = prima. Non è il V.S."""
    f = voci(M, pe, terna)
    return float(sum(peso * f[nome] for nome, peso in PESI.items()))



def leggi(testo, ruote):
    """Righe tipo 'BA 21-44-61 2266'. Restituisce (terne valide, righe scartate)."""
    buone, scartate = {}, []
    for riga in str(testo or "").splitlines():
        if not riga.strip():
            continue
        m = RIGA.match(riga)
        ruota = m.group(1).upper() if m else ""
        ruota = "RM" if ruota == "RO" and "RM" in ruote else ruota
        numeri = sorted(int(m.group(k)) for k in (2, 3, 4)) if m else []
        if ruota not in ruote or len(set(numeri)) != 3 or not all(1 <= x <= 90 for x in numeri):
            scartate.append(riga.strip())
            continue
        buone[(ruota, tuple(numeri))] = int(m.group(5)) if m.group(5) else None
    return buone, scartate


def calcola(testo, quando="", dim=7):
    import ambo
    import engine as E

    buone, scartate = leggi(testo, list(E.RUOTE))
    if not buone:
        raise ValueError("Nessuna riga valida. Scrivi per esempio: BA 21-44-61 2266")
    dim = int(dim)
    id_e = ambo._id(quando, E.get_liv(0)[1])
    righe, punti, cache = [], [], {}
    for (ruota, terna), valore in buone.items():
        if ruota not in cache:
            M, fino, date = timeline.matrice(ruota, id_e)
            cache[ruota] = (M, fino[-1], date, timeline.pesi_eventi(ruota, fino[-1]))
        M, ultimo, date, pe = cache[ruota]
        spaz, temp = timeline.misure(M, np.array([terna]), dim)
        punti.append(stima(M, pe, terna))
        righe.append({"Ruota": ruota, "Terna": "-".join(f"{x:02d}" for x in terna), "V.S. autore": valore,
                      "Int. spaziali": " ".join(str(int(v)) for v in spaz[0]),
                      "Int. temporali": " ".join(str(int(v)) for v in temp[0]),
                      "Peso": sum(pe[x][0] for x in terna) + 3,
                      "Scarto": int(timeline.scarto(spaz, temp, dim)[0])})
    df = pd.DataFrame(righe)
    # la stima è provata solo in dimensione 7: in dimensione 6 non viene mostrata
    df["Ordine stimato"] = pd.Series(punti).rank(method="min") if dim == 7 else np.nan
    df = df.sort_values(["V.S. autore", "Ordine stimato"], na_position="last", kind="stable").reset_index(drop=True)
    df = df[["Ruota", "Terna", "V.S. autore", "Ordine stimato", "Int. spaziali", "Int. temporali", "Peso", "Scarto"]]
    df.insert(0, "Posto", range(1, len(df) + 1))

    df.insert(4, "Valida (≤2650)", ["-" if pd.isna(v) else "✅ sì" if v <= SOGLIA_VALIDA else "no"
                                    for v in df["V.S. autore"]])
    n_autore = int(df["V.S. autore"].notna().sum())
    forti_a = set(df.index[:min(PRIME, n_autore)])
    forti_s = set(df.index[df["Ordine stimato"] <= PRIME])

    def colora(r):
        a, b = r.name in forti_a, r.name in forti_s
        stile = FORTE if a and b else LEGGERO if a or b else ""
        return [stile] * len(r)

    md = f"Dati al {date[ultimo]} · dimensione {dim} · {len(df)} terne. "
    if n_autore:
        p = df.iloc[0]
        md += f"**Prima per V.S. dell'autore: {p['Ruota']} {p['Terna']} ({int(p['V.S. autore'])})**. "
    if n_autore:
        valide = df[df["V.S. autore"] <= SOGLIA_VALIDA]
        md += (f"**{len(valide)} terne con V.S. ≤ {SOGLIA_VALIDA}.** " if len(valide) else
               f"**Nessun pronostico valido: nessuna terna inserita ha V.S. ≤ {SOGLIA_VALIDA}.** ")
    if dim == 7:
        p = df.loc[df["Ordine stimato"].idxmin()]
        md += f"Prima per ordine stimato: {p['Ruota']} {p['Terna']}."
    else:
        md += "In dimensione 6 l'ordine stimato non è mostrato: nelle prove non seguiva i tuoi V.S."
    md += (f"\n\n🟨 Evidenziate le prime {PRIME} per V.S. dell'autore o per ordine stimato; più intense se in entrambi. "
           "L'ordine vale solo fra le terne inserite. La stima non è il V.S.")
    if scartate:
        md += "\n\n⚠️ Righe non lette: " + "; ".join(scartate)
    stile = df.style.apply(colora, axis=1).format(precision=0, na_rep="-")
    return md, stile


def indice_contrazione(M, pe, terne, dim):
    """Somma dei posti, voce per voce, fra le terne del gruppo: più basso = più contratta.

    Ipotesi di lavoro, senza pesi. Non è il V.S. e cambia se cambia il gruppo.
    """
    spaz, temp = timeline.misure(M, np.array(terne), dim)
    f = [voci(M, pe, t) for t in terne]
    colonne = [spaz[:, k] for k in range(spaz.shape[1])] + [temp[:, k] for k in range(temp.shape[1])]
    colonne += [[-x["peso_r"] for x in f], [-x["peso_t"] for x in f]]  # peso alto = meglio
    if dim == 6:  # ripetizioni con i parametri della dimensione 6
        import verifica_assiomi as A
        numeri = {n: A.per_numero(M, n, 6) for n in {x for t in terne for x in t}}
        qual = [A.qualsiasi(M, t, 6) for t in terne]
        stessa = [A.se_stessa(M, t, 6) for t in terne]
        for k in range(3):
            colonne += [[sum(numeri[n][k] for n in t) for t in terne], [q[k] for q in qual], [x[k] for x in stessa]]
    else:
        for nome in ("ev_num", "ev_any", "ev_rip"):
            colonne += [[x[f"{nome}{k}"] for x in f] for k in range(3)]
    return sum(pd.Series(np.asarray(c, float)).rank().to_numpy() for c in colonne)


def per_ambo_sorgente(quando="", dim=6, prime=3):
    """Per ogni ruota: le terne dell'ambo sorgente con l'indice di contrazione più basso."""
    import ambo
    import engine as E

    dim = int(dim)
    id_e = ambo._id(quando, E.get_liv(0)[1])
    righe = []
    for ruota in timeline.RUOTE[:10]:
        coppia = [int(x) for x in ambo.suggerisci(ruota, id_e, dim, None)[0].split()]
        M, fino, date = timeline.matrice(ruota, id_e)
        terne = [sorted(coppia + [x]) for x in range(1, 91) if x not in coppia]
        indice = indice_contrazione(M, timeline.pesi_eventi(ruota, fino[-1]), terne, dim)
        for posto, k in enumerate(np.argsort(indice, kind="stable")[:prime], 1):
            righe.append({"Ruota": ruota, "Posto": posto, "Ambo sorgente": "-".join(f"{x:02d}" for x in coppia),
                          "Terna": "-".join(f"{x:02d}" for x in terne[k]), "Indice di contrazione": int(indice[k])})
    df = pd.DataFrame(righe)
    stile = df.style.apply(lambda r: [LEGGERO if r["Posto"] == 1 else ""] * len(r), axis=1)
    md = (f"Dati al {date[fino[-1]]} · dimensione {dim} · prime {prime} per ruota fra le 88 terne dell'ambo sorgente. "
          "🟨 la prima di ogni ruota.\n\nÈ un'ipotesi di lavoro: **non è il V.S.**, la soglia 2650 non si applica "
          "e le ruote non si confrontano fra loro con questo numero.")
    return md, stile


def testo_voci(ruota, terna, data, dim=6):
    """Intervalli, peso e ripetizioni di una terna alla data scelta."""
    import verifica_assiomi as A

    numeri = sorted(int(x) for x in re.findall(r"\d+", str(terna)))
    if len(set(numeri)) != 3 or not all(1 <= x <= 90 for x in numeri):
        raise ValueError("Scrivi tre numeri diversi da 1 a 90, per esempio 21-44-61")
    pezzi = re.findall(r"\d+", str(data))
    if len(pezzi) != 3 or len(pezzi[2]) != 4:
        raise ValueError("Scrivi la data come gg/mm/aaaa, per esempio 22/12/2026")
    g, m, a = (int(x) for x in pezzi)
    c = A.calcola(ruota, numeri, f"{g:02d}/{m:02d}/{a}", int(dim))
    righe = [f"{ruota} {'-'.join(f'{x:02d}' for x in numeri)} al {g:02d}/{m:02d}/{a} · dimensione {int(dim)}", "",
             "Intervalli spaziali:  " + "  ".join(map(str, c["spaziali"])),
             "Intervalli temporali: " + "  ".join(map(str, c["temporali"])),
             f"Peso: {c['peso']}", "", "Ripetizioni per numero:"]
    righe += [f"  {n:02d}: " + " - ".join(map(str, r)) for n, r in zip(numeri, c["per_numero"])]
    righe += ["Uno qualsiasi e ripetizione:          " + " - ".join(map(str, c["qualsiasi"])),
              "Uno qualsiasi e ripetizione di se stesso: " + " - ".join(map(str, c["se_stessa"]))]
    return "\n".join(righe)


def vs_ricostruito(testo, quando="", dim=6):
    """V.S. ricostruito (approssimato): somma dei posti, voce per voce, nel gruppo inserito.

    Messo a punto su gruppi di 10-25 terne pubblicati dall'autore. Nessun valore è esatto
    e non è provato sulle 860 terne per ruota.
    """
    import ambo
    import engine as E
    import verifica_assiomi as A

    buone, scartate = leggi(testo, list(E.RUOTE))
    if len(buone) < 2:
        raise ValueError("Scrivi almeno due terne (ruota e terna per riga), meglio dieci.")
    dim = int(dim)
    id_e = ambo._id(quando, E.get_liv(0)[1])
    voci, cache, giorno = [], {}, ""
    for ruota, terna in buone:
        if ruota not in cache:
            _, fino, date = timeline.matrice(ruota, id_e)
            giorno = date[fino[-1]]
            cache[ruota] = (f"{giorno[8:]}/{giorno[5:7]}/{giorno[:4]}", timeline.pesi_eventi(ruota, fino[-1]))
        data, pe = cache[ruota]
        c = A.calcola(ruota, list(terna), data, dim)
        fis = [pe[x][0] + 1 for x in terna]
        tut = [pe[x][1] + 1 for x in terna]
        o = sorted(range(3), key=lambda k: -fis[k])[:2]  # i due "numeri gioco"
        # (valori, peso): peso positivo = il valore basso va in testa
        voci.append([([sum(fis)], 2), ([sum(tut)], -1), ([fis[k] for k in o], -1), ([tut[k] for k in o], -2),
                     (c["spaziali"], 1), (c["temporali"], 1), ([x for r in c["per_numero"] for x in r], 2),
                     (list(c["qualsiasi"]), 1), (list(c["se_stessa"]), 1)])
    totale = np.zeros(len(voci))
    for k, (_, peso) in enumerate(voci[0]):
        valori = np.array([t[k][0] for t in voci], float) * np.sign(peso)
        for j in range(valori.shape[1]):
            totale += abs(peso) * pd.Series(valori[:, j]).rank(method="min").to_numpy()
    righe = [{"Ruota": r, "Terna": "-".join(f"{x:02d}" for x in t), "V.S. ricostruito (appross.)": int(totale[i]),
              "V.S. autore": autore, "Differenza": None if autore is None else int(totale[i]) - autore}
             for i, ((r, t), autore) in enumerate(buone.items())]
    df = pd.DataFrame(righe).sort_values("V.S. ricostruito (appross.)", kind="stable").reset_index(drop=True)
    df.insert(0, "Posto", range(1, len(df) + 1))
    stile = df.style.apply(lambda r: [LEGGERO if r["Posto"] <= 3 else ""] * len(r), axis=1).format(precision=0, na_rep="-")
    md = (f"Dati al {giorno[8:]}/{giorno[5:7]}/{giorno[:4]} · dimensione {dim} · gruppo di {len(df)} terne. "
          "🟨 le prime tre.\n\n**È un'approssimazione, non il V.S. del programma:** cambia se cambia il gruppo "
          "e la soglia 2650 non si applica.")
    if scartate:
        md += "\n\n⚠️ Righe non lette: " + "; ".join(scartate)
    return md, stile


def crea_tab(usa_reale):
    def esegui(*a):
        try:
            return calcola(*a)
        except Exception as ex:
            return f"⚠️ {ex}", pd.DataFrame()

    with gr.Tab("✍️ V.S. dell'autore"):
        gr.Markdown("## ✍️ V.S. dell'autore\nUna terna per riga: **ruota terna valore**, per esempio `BA 21-44-61 2266`. "
                    "Il valore è facoltativo: senza, hai solo l'ordine stimato. Usa una sola data per calcolo.")
        testo = gr.Textbox(label="Terne e V.S.", lines=10, placeholder="BA 21-44-61 2266\nBA 05-21-61 2648")
        with gr.Row():
            quando = gr.Textbox(label="Data (gg/mm/aaaa) o ID, vuoto = ultima")
            dim = gr.Dropdown([6, 7], value=6, label="Dimensione (ordine stimato: solo 7)")
        bottone = gr.Button("ORDINA LE TERNE", variant="primary")
        md = gr.Markdown()
        df = gr.Dataframe()
        bottone.click(usa_reale(esegui), [testo, quando, dim], [md, df])

        gr.Markdown("### 🧮 V.S. ricostruito (approssimato)\nUsa le terne scritte sopra come **gruppo** (meglio dieci), "
                    "con la stessa data e dimensione.")
        bottone5 = gr.Button("CALCOLA V.S. RICOSTRUITO", variant="primary")
        md5 = gr.Markdown()
        df5 = gr.Dataframe()

        def esegui_ricostruito(*a):
            try:
                return vs_ricostruito(*a)
            except Exception as ex:
                return f"⚠️ {ex}", pd.DataFrame()

        bottone5.click(usa_reale(esegui_ricostruito), [testo, quando, dim], [md5, df5])

        gr.Markdown("### 🔬 L4 — Features e ripetizioni\nUsa le terne, la data e la dimensione inserite sopra. Non calcola il V.S. originale.")
        bottone_l4 = gr.Button("CALCOLA FEATURES L4", variant="primary")
        md_l4 = gr.Markdown()
        df_l4 = gr.Dataframe(label="Features L4")

        def esegui_l4(testo, quando, dim):
            try:
                from generafeaturesvsL4 import calcola_features_l4
                return calcola_features_l4(testo, quando, dim)
            except Exception as ex:
                return f"⚠️ L4: {ex}", pd.DataFrame()

        bottone_l4.click(usa_reale(esegui_l4), [testo, quando, dim], [md_l4, df_l4])

        gr.Markdown("### 🧲 Indice di contrazione (ipotesi)\nUsa la data e la dimensione scritte sopra.")
        bottone2 = gr.Button("CALCOLA PER AMBO SORGENTE")
        md2 = gr.Markdown()
        df2 = gr.Dataframe()

        def esegui_indice(q, d):
            try:
                return per_ambo_sorgente(q, d)
            except Exception as ex:
                return f"⚠️ {ex}", pd.DataFrame()

        bottone2.click(usa_reale(esegui_indice), [quando, dim], [md2, df2])

        gr.Markdown("### 📐 Verifica assiomi\nRicalcola intervalli, pesi e ripetizioni e li confronta con i dati dell'autore.")
        bottone3 = gr.Button("VERIFICA ASSIOMI", variant="primary")
        esito = gr.Code(label="Esito della verifica", language=None)

        def esegui_verifica():
            try:
                import verifica_assiomi
                return verifica_assiomi.testo_verifica()
            except Exception as ex:
                return f"⚠️ {ex}"

        bottone3.click(usa_reale(esegui_verifica), [], [esito])

        gr.Markdown("### 🔎 Voci di una terna a una data\nDimensione 6 o 7. La data va scritta come gg/mm/aaaa.")
        with gr.Row():
            ruota4 = gr.Dropdown(list(timeline.RUOTE[:10]), value="BA", label="Ruota")
            terna4 = gr.Textbox(label="Terna", value="21-44-61")
            data4 = gr.Textbox(label="Data (gg/mm/aaaa)", value="22/12/2026")
            dim4 = gr.Dropdown([6, 7], value=6, label="Dimensione")
        bottone4 = gr.Button("CALCOLA LE VOCI", variant="primary")
        voci4 = gr.Code(label="Voci della terna", language=None)

        def esegui_voci(ruota, terna, data, dim):
            try:
                return testo_voci(ruota, terna, data, dim)
            except Exception as ex:
                return f"⚠️ {ex}"

        bottone4.click(usa_reale(esegui_voci), [ruota4, terna4, data4, dim4], [voci4])
