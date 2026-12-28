# DR2 Puglia 2026/27

Dashboard interattiva del campionato di Divisione Regionale 2 pugliese, con
classifiche, calendario, Rating Elo, analisi dei quarti e simulazioni post-season.

## v50 — Import strutturato CSV/Boxscore (Toritto)

In **Area Staff → DR2 Import Center**, scegli **CSV / Boxscore Basketball
Stats Assistant (completo)** per importare le statistiche complete di entrambe
le squadre nelle gare del Toritto, senza OCR.

1. Esporta il boxscore in CSV da Basketball Stats Assistant; carica i due
   file (oppure lo stesso CSV in entrambe le schede, selezionando i due blocchi).
2. Seleziona separatore, riga di intestazione, ultima riga e righe non giocatore
   da escludere. Controlla l'associazione tra colonne sorgente e campi DR2.
3. Correggi le celle in anteprima. I valori mancanti restano vuoti; SF richiede
   cinque titolari e MIN è mm:ss. I numeri 0 e 00 sono distinti.
4. Controlla il risultato indipendente e, quando noti, i quarti e i supplementari.
   Il salvataggio è bloccato se i dati obbligatori sono incompleti o incoerenti.
5. Conferma espressamente la partita e il boxscore. La pubblicazione su GitHub
   avviene con un unico commit dei soli file necessari, senza force e con
   rilettura dello stato remoto; date, altri match e dati non sostituiti restano
   invariati. In caso di conflitto, ricarica e ricontrolla.

**Limite attuale:** nessun export BSA CSV reale è stato disponibile per i test.
Le intestazioni sono proposte attraverso alias comuni, mai assunte come
certificazione dello schema. Le fixture sintetiche testano parsing, controlli
e salvataggio atomico simulato. Il percorso PDF e quello FIP Stats continuano
a essere disponibili; il CSV non richiede Tesseract.

## v49 — Scouting Intelligence: lettura della partita

Nel tab **🎯 Scouting Pre-Gara**, per ogni avversaria selezionata compare
ora una relazione **automatica e spiegabile**, senza interventi manuali.

- **📖 Lettura della sfida:** attacco/difesa medi, forma recente,
  casa/trasferta e quarti con parziali coerenti con il risultato.
- **⭐ Sorvegliati speciali:** fino a cinque giocatori individuati dai punti
  realmente registrati. I 'punti di forza' riguardano soltanto aspetti
  dimostrabili (punti, canestri da 2/3 realizzati, liberi tentati,
  minutaggio e quintetti ove disponibili), con campione esplicito.
- **🎯 Ipotesi di piano gara:** possibili controlli difensivi/offensivi,
  sempre da verificare su video, allenamenti o durante la partita.
- **ℹ️ Fonti e limiti:** numero di gare, quarti affidabili, carenze dati e
  differenze di copertura tra i gironi.
- **Esportazione:** briefing prepartita TXT consultabile con lo staff.

### Distinzione essenziale

I tabellini non permettono di conoscere difesa individuale, letture
tattiche, mano dominante, schemi utilizzati o causa di un calo per quarto:
queste caratteristiche **non vengono dichiarate come fatti**. La somma dei
canestri da tre realizzati non equivale alla percentuale senza i tentativi.
Per i gironi B e C, in assenza di marcatori importati, il sistema
non inventa nomi di giocatori da tenere d'occhio.

Il modulo legge soltanto dati già presenti nei tre gironi, senza
scrivere risultati o alterare le statistiche precedenti.
I quattro quarti vengono utilizzati solo se coerenti con il finale.

## v48 — Player Profile 2.0

Le schermate giocatore ora hanno una **pagina dedicata**, responsive e
raggiungibile dai collegamenti preesistenti
`?team=nome_squadra&player=nome_atleta`.

Quattro sezioni: **Overview** (KPI, composizione dei punti e Player Insights),
**Andamento** (grafici delle voci censite), **Game Log** (filtri per
campo e avversaria, collegamento al Match Center), **Confronto**
fra due giocatori con limitazioni statistiche esplicitate.

- **A.G.S.D. Toritto**: Full Stats, dove realmente presenti.
- **Altre squadre Girone A**: Basic Stats: minuti, quintetti,
  punti, 2/3 realizzati, TL realizzati/tentati, falli e +/-.
  I tentativi da 2 e 3 non vengono inferiti dalle realizzazioni.
- **Gironi B/C**: Scoring Only. Le medie punti stagionali e le presenze
  complessive non vengono inventate a partire dai soli marcatori.
- I confronti tra profili mostrano valori comuni e copertura effettiva,
  senza equiparare campioni di partite diversi.

Le fotografie dei giocatori sono **opzionali**. Il file
`foto_giocatori.json` supporta soltanto immagini HTTPS esplicitamente
registrate tramite la chiave:
`"NOME UFFICIALE SQUADRA|Nome Cognome": "https://..." `.
Quando una foto non è disponibile, appare un avatar neutro. Nessuna
fotografia è stata creata o abbinata automaticamente.

Le statistiche delle partite salvate nei JSON originali **non vengono
modificate** dall'aggiornamento. I vecchi collegamenti ai giocatori
continuano ad aprire i profili.

## Aggiornamento integrato v43–v47 (senza Social Graphics Studio v46)

| Modulo | Posizione nel sito | Funzionalità |
| --- | --- | --- |
| **v43 Race Center** | Post-season → Race Center | Limiti matematici conservativi sulla corsa al 1° e 2° posto, calendario residuo, scenari di una partita. |
| **v44 Home Dashboard** | Home → Home Dashboard | Stato delle 33 squadre, gare disputate/rimanenti, capoliste, ultimi risultati, prossime partite. |
| **v44 Matchday Hub** | Home → Matchday Hub | Tutte le gare per giornata e girone, risultati e scarti, confronto con Elo attuale. |
| **v45 Data Quality Center** | Area Staff → Data Quality Center | Ricerca anomalie di risultati e quarti, controllo marcatori, report CSV, backup ZIP, cronologia GitHub e ripristino controllato. |
| **v47 Post-season Forecast 2.0** | Post-season → Post-season Forecast 2.0 | Monte Carlo di regular season, playoff al meglio di 3 e playout andata/ritorno, probabilità DR1/DR3. |

L'interfaccia utilizza tab scorrevoli su smartphone; rimangono disponibili
tutte le funzionalità delle versioni precedenti.

### Principi sui dati

- Le simulazioni **non salvano risultati ipotetici**.
- Una qualificazione matematica è dichiarata solo quando dimostrabile
  tramite limiti stretti sui punti, senza attribuire arbitrariamente spareggi.
- Le simulazioni Elo sono **stime di modello**, non pronostici ufficiali.
- Dove mancano i criteri federali definitivi, seeding, vantaggio campo e
  tie-break delle simulazioni sono dichiarati come **ipotesi**.
- Le statistiche dettagliate del Toritto, essenziali del Girone A e i
  marcatori B/C sono archivi distinti e restano invariati.
- L'assenza di quarti o statistiche individuali non è considerata uno zero.

### Area Staff: backup e ripristino

Il Data Quality Center legge i quattro JSON
`modifiche_partita.json`, `dettagli_partite.json`,
`ordine_classifiche.json`, `marcatori_bc.json`.
Il backup ZIP contiene questi JSON e un manifest, **senza credenziali**.

Il ripristino riguarda **un archivio per volta** e richiede:
1. Accesso Staff.
2. Un token GitHub abilitato alla lettura e scrittura del repository.
3. Cronologia e confronto con la versione attuale.
4. Una chiave **indipendente** `DR2_RESTORE_KEY`, da configurare nei
   Secrets dell'app Streamlit (o in una variabile d'ambiente), e una conferma
   esplicita con la parola `RIPRISTINA`.

Senza `DR2_RESTORE_KEY`, il ripristino è disabilitato; i controlli dati e
l'esportazione di backup rimangono disponibili se gli archivi sono leggibili.

**Configurazione consigliata:** utilizzare anche una password Staff robusta e
non pubblica tramite `DR2_STAFF_PASSWORD`. Non inserire mai le credenziali
nel repository.

### Verifiche automatiche

GitHub Actions esegue test di compilazione e di Streamlit, oltre a controlli
deterministici per gli scenari matematici, la conservazione dei dati e
l'assegnazione coerente delle **quattro promozioni** e **tre retrocessioni**
in ogni simulazione completa. Le verifiche coprono il codice: non certificano
future decisioni ufficiali degli organi federali.
