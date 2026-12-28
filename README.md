# Timeline_R_3.1 — recupero e audit

## Provenienza e limiti
Questo pacchetto integra il motore originale 3.0 con i moduli recuperati dall'archivio 3.5 e vs_autore.py originale. I file 3.0 precedenti sono conservati in versione_precedente. La versione attiva timeline_r.py, eventi.py e integrazione.py proviene dal pacchetto 3.5, non dal repository 3.1. La verifica GitHub tramite git è fallita per indisponibilità DNS. Non è stato possibile recuperare engine.py, app.py, timeline.py, ambo.py e altri moduli eventualmente necessari alla dashboard originale. Non sono stati inventati né sostituiti con stub. La dashboard vs_autore.py non è pertanto eseguibile come applicazione completa con questo pacchetto; la GUI Tk timeline_r_gui.py è distinta. AUDIT_EVENTI_35_STRUTTURALE.py è il nome originale, non rinominato.

## Esecuzione
Python 3.10+:
```
py -m unittest -v test_timeline_r test_integrazione test_audit35 test_audit36
py timeline_r.py --archivio "Estrazionales lotto.txt" --data 22/12/2026 --ruota BA --dim 6 --terna 21-44-61
py AUDIT_EVENTI_34.py "Estrazionales lotto.txt"
py AUDIT_EVENTI_35_STRUTTURALE.py "Estrazionales lotto.txt"
py AUDIT_EVENTI_36.py "Estrazionales lotto.txt" risultati36
```
Il file storico non è incluso. Le dipendenze in requirements.txt riguardano il modulo dashboard recuperato, non il motore standard library. Le versioni non sono state determinate dal progetto originale.

## Risultati
- Test sintetici effettivamente eseguiti: 16/16, vedere TEST_ESEGUITI.txt.
- CSV audit35 recuperati, non ricalcolati: DIM06 39/39 (3 x 13), DIM18 9/9. SHA256 dichiarato e dettagli in audit35/audit35_meta.txt. Non è una verifica indipendente effettuata in questa sessione.
- DIM07: migliore candidato audit35 errore 32, 2/9; non dimostrato. Audit36 estende il perimetro del predicato future a lunghezza 1-60, lag 0-7, skip 0-4, soglia 1; verifica con implementazione separata tutte le 9 misure. Non include tutte le famiglie di audit35, né 28 ranghi o formula V.S.; non è stato eseguito sullo storico reale.
- Nessuna certificazione ASU o garanzia predittiva. I CSV originali sono conservati senza reinterpretazione. Per verificare assenza di regressioni rispetto alla dashboard originale servono i sorgenti mancanti e lo storico.
