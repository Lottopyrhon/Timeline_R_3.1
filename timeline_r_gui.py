"""TIMELINE-R 3.0 — interfaccia grafica DIM06 / DIM07."""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from threading import Thread
from pathlib import Path
import timeline_r as motore

def avvia():
    root=tk.Tk()
    root.title("TIMELINE-R 3.0 | Emulatore Python")
    root.geometry("800x730")
    root.minsize(720,650)
    dim=tk.IntVar(value=6)
    ruota=tk.StringVar(value="RO")
    data=tk.StringVar()
    archivio=tk.StringVar()
    popolazione=tk.StringVar(value="860")
    terne=tk.StringVar()
    output=tk.StringVar(value="timeline_r.csv")
    escludi=tk.BooleanVar(value=False)
    stato=tk.StringVar(value="Pronto — dimensione 6 selezionata")
    info=tk.StringVar()
    def aggiorna(*_):
        d=dim.get()
        info.set("DIMENSIONE %02d   |   Finestre: %s   |   Estrazioni attive richieste: %d" %
                 (d,"  •  ".join(map(str,motore.FINESTRE[d])),max(motore.FINESTRE[d])*(6 if d==6 else 1)))
    dim.trace_add("write",aggiorna); aggiorna()
    root.columnconfigure(0,weight=1); root.rowconfigure(5,weight=1)
    head=ttk.Frame(root,padding=16);head.grid(row=0,column=0,sticky="ew")
    ttk.Label(head,text="TIMELINE-R",font=("Segoe UI",24,"bold")).pack(anchor="w")
    ttk.Label(head,text="Emulatore sperimentale • DIM06 / DIM07",font=("Segoe UI",12)).pack(anchor="w")
    frm=ttk.LabelFrame(root,text="Parametri di elaborazione",padding=14)
    frm.grid(row=1,column=0,sticky="ew",padx=16,pady=5);frm.columnconfigure(1,weight=1)
    def field(row,label,var,values=None):
        ttk.Label(frm,text=label).grid(row=row,column=0,sticky="w",pady=6,padx=(0,12))
        if values:
            widget=ttk.Combobox(frm,textvariable=var,values=values,state="readonly",width=15)
        else:
            widget=ttk.Entry(frm,textvariable=var)
        widget.grid(row=row,column=1,sticky="ew",pady=6)
        return widget
    f=ttk.Frame(frm);f.grid(row=0,column=1,sticky="w")
    ttk.Label(frm,text="Dimensione").grid(row=0,column=0,sticky="w")
    ttk.Radiobutton(f,text="06",variable=dim,value=6).pack(side="left",padx=8)
    ttk.Radiobutton(f,text="07",variable=dim,value=7).pack(side="left",padx=8)
    field(1,"Data (GG/MM/AAAA)",data)
    field(2,"Ruota",ruota,motore.RUOTE)
    field(3,"Popolazione",popolazione,("860","completa"))
    field(4,"Terne (opzionali, separate da virgola)",terne)
    ttk.Checkbutton(frm,text="Escludi l'estrazione del giorno",variable=escludi).grid(row=5,column=1,sticky="w")
    paths=ttk.LabelFrame(root,text="Archivio e risultato",padding=14)
    paths.grid(row=2,column=0,sticky="ew",padx=16,pady=5);paths.columnconfigure(1,weight=1)
    def choose_open():
        p=filedialog.askopenfilename(filetypes=[("Archivio testo","*.txt"),("Tutti","*.*")])
        if p: archivio.set(p)
    def choose_save():
        p=filedialog.asksaveasfilename(defaultextension=".csv",filetypes=[("CSV","*.csv")])
        if p: output.set(p)
    ttk.Label(paths,text="Archivio locale (vuoto = GitHub)").grid(row=0,column=0,sticky="w")
    ttk.Entry(paths,textvariable=archivio).grid(row=0,column=1,sticky="ew",padx=8)
    ttk.Button(paths,text="Sfoglia",command=choose_open).grid(row=0,column=2)
    ttk.Label(paths,text="CSV risultato").grid(row=1,column=0,sticky="w",pady=8)
    ttk.Entry(paths,textvariable=output).grid(row=1,column=1,sticky="ew",padx=8)
    ttk.Button(paths,text="Salva come",command=choose_save).grid(row=1,column=2)
    ttk.Label(root,textvariable=info,font=("Segoe UI",11,"bold"),foreground="#16765e",padding=12).grid(row=3,column=0,sticky="w")
    bar=ttk.Frame(root,padding=(16,5));bar.grid(row=4,column=0,sticky="ew")
    btn=ttk.Button(bar,text="AVVIA ELABORAZIONE",command=lambda: run())
    btn.pack(side="left")
    ttk.Label(bar,textvariable=stato).pack(side="left",padx=16)
    log=tk.Text(root,height=12,wrap="word",state="disabled",font=("Consolas",10))
    log.grid(row=5,column=0,sticky="nsew",padx=16,pady=8)
    def mostra(msg):
        log.configure(state="normal");log.insert("end",msg+"\n");log.see("end");log.configure(state="disabled")
    def fine(ok,msg):
        btn.configure(state="normal")
        stato.set("Completato" if ok else "Errore")
        mostra(msg)
        if not ok: messagebox.showerror("TIMELINE-R",msg)
    def run():
        try:
            d=motore.data_iso(data.get()); w=motore.ruota(ruota.get()); dimensione=dim.get()
            ts=[motore.terna(x.strip()) for x in terne.get().split(",") if x.strip()] or None
            mode=popolazione.get(); file=archivio.get() or None; out=output.get()
            if not out: raise ValueError("Indicare il file CSV di destinazione")
            exclude=escludi.get()
        except ValueError as e:
            messagebox.showerror("Parametri",str(e));return
        btn.configure(state="disabled");stato.set("Elaborazione in corso…")
        mostra(f"DIM{dimensione:02d} | {w} | {d} | {mode} corpi")
        def lavoro():
            try:
                dati,sha=motore.carica(file)
                if not any(r[0]==d for r in dati[w]): raise ValueError("Data richiesta assente o inattiva sulla ruota")
                rows=[r for r in dati[w] if r[0]<d or (r[0]==d and not exclude)]
                result,n=motore.calcola(rows,dimensione,mode,ts)
                motore.scrivi_csv(out,result)
                from integrazione import top10, metadati
                top_path=top10(out,result)
                import json
                meta={"versione":"3.0","dimensione":dimensione,"ruota":w,"data":str(d),
                      "ultima_estrazione_usata":str(rows[-1][0]),"include_data":not exclude,
                      "finestre":motore.FINESTRE[dimensione],"popolazione":mode,"corpi":n,
                      "righe_output":len(result),"sha256_archivio":sha,
                      "nota":"Emulazione sperimentale; V.S. originale non recuperato"}
                meta.update(metadati(dimensione));meta["top10_csv"]=top_path
                Path(out+".json").write_text(json.dumps(meta,indent=2,ensure_ascii=False),encoding="utf-8")
                msg=f"Completato: {len(result)} righe su {n} corpi.\nFile: {out}\nTOP 10: {top_path}\nDimensione {dimensione}; finestre {motore.FINESTRE[dimensione]}\nV.S. originale non calcolato."
                root.after(0,fine,True,msg)
            except Exception as e:
                msg=str(e);root.after(0,fine,False,msg)
        Thread(target=lavoro,daemon=True).start()
    root.mainloop()
if __name__=="__main__": avvia()
