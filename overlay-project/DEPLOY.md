# Metterlo online (abbandonare "localhost")

Questa guida spiega come pubblicare Telemetry Deck su internet, così i
giocatori si collegano da un vero indirizzo web invece che dover essere
sulla stessa rete WiFi del tuo PC.

## Cosa cambia rispetto a oggi

| | Oggi (locale) | Online |
|---|---|---|
| Chi può collegarsi | Solo chi è sulla tua stessa WiFi | Chiunque abbia il link, da qualunque rete |
| Serve il tuo PC acceso | Sì, sempre | No: gira su un server remoto, sempre acceso |
| Indirizzo | `192.168.x.x` (locale) | Un vero indirizzo web con HTTPS |
| Costo | Gratis | Gratis con alcuni compromessi (sotto), o pochi €/mese senza compromessi |

## Il servizio consigliato: Render.com

Ho aggiornato il codice (`server.py`) perché si comporti correttamente sia
in locale sia online: riconosce da solo l'ambiente e smette di cercare un
IP di rete locale o aprire un browser quando gira su un server remoto.

**Render.com** è oggi (metà 2026) l'unico tra i grandi servizi con un
piano **gratuito senza carta di credito**. Due compromessi da conoscere:

1. **Si "addormenta"**: se nessuno lo usa per 15 minuti, va in pausa. Alla
   richiesta successiva si risveglia in 30-60 secondi. **Soluzione
   pratica**: apri la pagina della regia 2-3 minuti prima di iniziare la
   diretta, così è già sveglio quando serve.
2. **I dati si azzerano ad ogni aggiornamento del codice**: il file dove
   sono salvati gli overlay non è permanente sul piano gratuito. Va bene
   se create un overlay nuovo per ogni diretta (il caso più comune); se
   invece vi serve che i dati restino per sempre anche dopo un
   aggiornamento, si passa al piano a pagamento (~7$/mese, vedi in fondo).

## Come pubblicarlo su Render (passo per passo)

### 1. Serve un account GitHub (gratis)
Se non ne hai già uno: [github.com](https://github.com) → Sign up.

### 2. Carica la cartella del progetto su GitHub
- Vai su [github.com/new](https://github.com/new), crea un repository
  (es. "telemetry-deck"), può essere privato o pubblico.
- Il modo più semplice se non conosci Git: sulla pagina del repository
  clicca **"uploading an existing file"** e carica tutti i file di questa
  cartella (`server.py`, `theme.css`, `sync.js`, tutti gli `.html`...).
  **Non serve** caricare `wh40k_overlays.json` se presente, né i file
  `.bat`/`.command` (servivano solo per l'uso in locale).

### 3. Crea l'account su Render
Vai su [render.com](https://render.com) → Sign up (puoi accedere anche con
l'account GitHub appena creato, è più comodo: autorizza Render a leggere i
tuoi repository).

### 4. Crea il "Web Service"
- Dalla dashboard di Render: **New +** → **Web Service**.
- Seleziona il repository GitHub che hai appena creato.
- Configurazione:
  - **Name**: quello che vuoi (es. "telemetry-deck") — diventerà parte
    del tuo indirizzo, tipo `telemetry-deck.onrender.com`.
  - **Language/Runtime**: Python 3.
  - **Build Command**: lascia vuoto (non servono librerie esterne).
  - **Start Command**: `python3 server.py`
  - **Instance Type**: **Free**.
- Clicca **Create Web Service**.

### 5. Aspetta il primo deploy (1-2 minuti)
Render mostra i log in diretta. Quando vedi qualcosa come
"TELEMETRY DECK - server avviato in ambiente cloud", è pronto.

### 6. Il tuo indirizzo pubblico
In alto nella pagina del servizio, Render mostra l'URL, tipo:
```
https://telemetry-deck.onrender.com
```
Apri `https://telemetry-deck.onrender.com/index.html` — è la stessa
pagina iniziale di sempre, ma ora raggiungibile da chiunque, ovunque.

Tutti i pulsanti "Copia link" e i QR code nelle regie useranno da soli
questo indirizzo pubblico al posto dell'IP locale — non devi cambiare
niente nell'uso quotidiano.

## Se aggiornate spesso il codice e volete che i dati non si perdano

Passa dal piano **Free** al piano **Starter** (~7$/mese) nelle impostazioni
del servizio su Render, poi aggiungi un **Persistent Disk** (Dashboard →
il tuo servizio → Disks → Add Disk), con mount path `/opt/render/project/src`
oppure più semplicemente sposta la cartella dati: dimmi se vuoi che
prepari questa variante e adatto `server.py` a scrivere in quel percoro
specifico — è una modifica di pochi minuti quando serve.

## Domande frequenti

**Chiunque col link può modificare i miei overlay?**
Sì, non c'è una password: chi conosce l'indirizzo di un overlay (nome +
codice casuale, es. `tavolo-1-a3f2`) può vederlo e modificarlo, esattamente
come un link di Google Docs "chiunque abbia il link". Per un uso tra amici
o con i giocatori della partita va benissimo. Se in futuro vuoi una vera
protezione con password, fammelo sapere: è un'aggiunta possibile ma
richiede un po' di lavoro in più (gestione di account/login).

**Posso usare un mio dominio (es. www.miosito.it) invece di
onrender.com?**
Sì, Render lo permette anche sul piano gratuito (Settings → Custom
Domain), basta possedere il dominio.

**Devo tenere il PC acceso?**
No, è proprio questo il punto: il server gira sui computer di Render, il
tuo PC serve solo per aggiornare il codice quando vuoi cambiare qualcosa.
