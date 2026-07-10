# Telemetry Deck — Overlay OBS per Warhammer 40.000

Sistema di overlay per dirette su OBS, pensato per due giochi (si parte con
Warhammer 40.000; Blood Bowl è predisposto ma non ancora costruito).
Tutto lo stato della partita (nomi, punti, round...) è aggiornabile **in
diretta** da una pagina separata di regia, e si riflette subito sull'overlay.

## File nella cartella

| File                     | A cosa serve |
|---------------------------|--------------|
| `index.html`               | Pagina iniziale: scegli il gioco o carica una partita salvata |
| `overlays-wh40k.html`      | **Lista overlay**: crea, apri o elimina gli overlay Warhammer 40.000 |
| `control-wh40k.html`       | **Regia** di UN overlay specifico (richiede `?id=...` nell'URL) |
| `player-wh40k.html`        | **Pagina giocatore**: solo i propri dati, pulsanti +/− (richiede `?id=...&player=0` o `1`) |
| `players-wh40k.html`       | **Pagina entrambi i giocatori** insieme, stessa idea ma su un'unica schermata (richiede `?id=...`) |
| `overlay-wh40k.html`       | **Overlay** da mettere in OBS (richiede `?id=...` nell'URL) |
| `overlays-bb.html`         | **Lista overlay Blood Bowl**: crea, apri o elimina i tuoi overlay |
| `bb-control.html`          | **Regia** Blood Bowl di un overlay specifico |
| `bb-player.html`           | **Pagina squadra** Blood Bowl (singola) |
| `bb-players.html`          | **Pagina entrambe le squadre** Blood Bowl insieme |
| `bb-overlay.html`          | **Overlay Blood Bowl** da mettere in OBS: solo la barra superiore |
| `theme.css` / `sync.js`    | File di supporto condivisi tra i due giochi, non toccarli se non sai cosa fai |
| `server.py`                | Piccolo server locale, necessario per far comunicare regia e overlay |
| `avvia-server-windows.bat` | Avvio con un doppio click (Windows) |
| `avvia-server-mac.command` | Avvio con un doppio click (Mac) |

## Caselle turno più grandi e sempre visibili

Le 8 caselle del tracker turni sono ora più grandi (42px). Non spariscono
più del tutto a turno 0: restano visibili ma "spente", appena percettibili
sullo sfondo, e si accendono normalmente non appena il turno parte da 1.

## Chip e turni allineati verso il centro

I chip (RR/RVS/KO/INJ) e il tracker turni ora si appoggiano al bordo
interno di ciascun blocco, quello adiacente al punteggio centrale
(prima erano appoggiati al bordo esterno, vicino al nome). Il nome della
squadra resta invece dov'era. La simmetria a specchio tra le due squadre
resta invariata (RR sempre il più esterno del gruppo, INJ sempre il più
vicino al punteggio).

## Pulsante "PROSSIMO TURNO"

In regia, nella pagina doppia e in quella del singolo giocatore trovi un
pulsante **"▶ PROSSIMO TURNO"** che calcola da solo a quale squadra tocca
il prossimo turno e lo fa avanzare di 1, con questa regola:

- se le due squadre hanno lo stesso numero di turno (parità), avanza chi
  ha il tag **"Ha iniziato"**;
- altrimenti avanza chi ha il turno **più basso** (deve recuperare).

Sotto il pulsante c'è sempre scritto a chi tocca il prossimo click. Nella
pagina del singolo giocatore questo può essere anche il turno
dell'**altra** squadra (viene segnalato chiaramente): è normale, perché i
turni si alternano tra le due squadre durante la partita.

## Tempi (1°/2°) e turni per tempo

Blood Bowl si gioca in **2 tempi**, con **8 turni a testa per tempo**, e
chi comincia può cambiare da un tempo all'altro. Ora questo è gestito
correttamente:

- In regia e nella pagina doppia c'è un selettore **"1° Tempo" / "2°
  Tempo"**. Cambiare tempo chiede conferma e poi **azzera in automatico**
  il turno e il tag "Ha iniziato" di entrambe le squadre (così puoi
  segnare subito chi comincia nel nuovo tempo, che spesso è l'altra
  squadra rispetto al precedente).
- La pagina del singolo giocatore mostra il tempo attuale in sola
  lettura (non lo puoi cambiare da lì, per evitare di azzerare per
  sbaglio anche i dati dell'altra squadra).
- L'overlay mostra "1° TEMPO" o "2° TEMPO" sopra al punteggio.
- Corretto anche un bug per cui il turno "0" veniva mostrato come "1" in
  alcune pagine.

## Riserve (RVS) e grafica a specchio

- Nuovo chip **RVS** (riserve) per squadra, subito dopo RR: configurabile
  da regia, pagina singola squadra e pagina doppia, esattamente come RR/KO/INJ.
- La grafica della barra (chip RR/RVS/KO/INJ e tracker turni) è ora **a
  specchio** tra le due squadre: RR è sempre il più vicino al centro,
  INJ sempre il più esterno, su entrambi i lati — così la barra è
  simmetrica rispetto al punteggio centrale. Nome e roster restano invece
  normali (non specchiati).

## Blood Bowl

L'overlay di Blood Bowl è volutamente diverso da quello di Warhammer
40.000: è **solo una barra in alto** (non c'è sidebar né dice-cam), con lo
stesso stile grafico dell'app. Contiene, per ciascuna squadra:

- **Nome squadra** e **bandiera** (sfondo semi-trasparente dietro al nome,
  stessa lista di bandiere europee di Warhammer 40.000)
- **RR** (reroll), **KO**, **INJ** (infortuni): tre "chip" configurabili
- **Punteggio**, mostrato grande al centro come "2 – 1"
- **Turno (1-8)**: una fila di 8 caselle numerate; quella del turno
  attuale è evidenziata col colore della squadra, quelle già passate
  sfumano (più un turno è vecchio, più diventa trasparente), quelle future
  restano appena accennate

Tutto è configurabile sia dalla regia (`bb-control.html`) sia dalle
pagine dedicate alle squadre (`bb-player.html` per una singola squadra,
`bb-players.html` per entrambe insieme), con gli stessi pulsanti +/−
comodi da tablet visti in Warhammer 40.000, inclusi i link con l'IP di
rete locale da condividere.

Blood Bowl e Warhammer 40.000 convivono sullo stesso server senza
interferire tra loro: puoi tenere aperti overlay di entrambi i giochi
contemporaneamente.

## Il problema della cache del browser

Da questa versione, ogni volta che avvii il server si apre automaticamente
una finestra **in incognito/InPrivate** (Chrome o Edge, a seconda di quale
hai installato) per la pagina di selezione partita. Una finestra in
incognito parte sempre "pulita", senza nessuna pagina vecchia salvata in
memoria da sessioni precedenti — quindi il problema della cache non si
dovrebbe più presentare. Se vuoi aprire anche la pagina di regia su un
altro dispositivo (es. un tablet), apri anche lì una finestra in incognito
per lo stesso motivo.

Nota: questo riguarda le pagine che apri nel **browser normale** (regia,
selezione partita). La fonte **Browser di OBS** è un'altra cosa (un
"browser" interno separato, senza incognito) ma grazie agli header
"niente cache" impostati dal server e al fatto che ora regia e overlay si
scambiano i dati passando dal server e non dalla memoria del browser,
questo problema per OBS specificamente non dovrebbe più presentarsi.

## Se l'overlay in OBS appare vuoto o mostra dati vecchi

Dalla versione 4, regia e overlay si parlano attraverso il server locale
(non più attraverso la memoria del browser), quindi questo problema non
dovrebbe più presentarsi. Se succede comunque:

1. **Controlla che il server sia acceso** (la finestra nera dev'essere
   aperta) — è lui a tenere i dati della partita.
2. **Controlla l'URL carattere per carattere** nella fonte Browser di OBS:
   `http://localhost:8000/overlay-wh40k.html`
3. Se hai aperto più finestre del server per sbaglio, non è un problema:
   la nuova si chiude automaticamente quella vecchia all'avvio.
4. Se vedi nella finestra del server righe con scritto
   `ConnectionAbortedError` o `ConnectionResetError`, sono innocue: succedono
   quando OBS interrompe una richiesta a metà (cambio scena, ridimensionamento)
   e non impediscono all'overlay di funzionare.

## Round modificabile anche dai giocatori

Sia la pagina del singolo giocatore sia quella "entrambi i giocatori"
hanno ora un pulsante +/− per il **round di battaglia** (è un dato
condiviso da tutta la partita, quindi qualunque pagina lo cambi lo vedono
tutti, regia compresa).

## Link della pagina "entrambi i giocatori"

Anche per `players-wh40k.html` ora c'è un pulsante per copiare il link
con l'indirizzo di rete locale giusto (non "localhost"), sia in regia
("🧑‍🤝‍🧑 Copia link Entrambi i giocatori") sia nella lista overlay — cosi'
puoi mandarlo anche a un tablet diverso dal PC, non solo aprirlo in
locale.

## Bandiere e turno dalle pagine giocatore

- Ogni giocatore (in regia, nella pagina singola o in quella doppia) può
  scegliere una **bandiera** (per ora solo europee) dal menu apposito: sul
  overlay compare come sfondo semi-trasparente dietro al proprio nome.
  Le immagini arrivano da un servizio online (flagcdn.com), quindi serve
  connessione internet sul PC che fa da server e in OBS — se manca,
  semplicemente non si vede lo sfondo, il resto continua a funzionare.
- Anche la pagina del **singolo giocatore** ora ha i pulsanti **"In
  turno"** e **"Primo giocatore"**, non solo la regia e la pagina doppia:
  ogni giocatore può segnalare da solo quando tocca a lui.

## Pagina "entrambi i giocatori" insieme

Oltre alla pagina per-giocatore, c'è anche `players-wh40k.html`: mostra
Giocatore 1 e Giocatore 2 fianco a fianco sulla stessa schermata, con gli
stessi pulsanti +/− per VP e CP, la stance primaria e le secondarie —
comoda se una sola persona (es. un arbitro/organizzatore al tavolo) tiene
aggiornati entrambi i punteggi da un solo tablet, invece di dare un link a
testa ai giocatori.

- Include anche i pulsanti **"In turno"** e **"Primo giocatore"** per
  entrambi, dato che qui chi la usa gestisce la partita nel suo insieme.
- Non tocca round/missione/didascalie: quelli restano solo nella regia.
- Ci si arriva dalla regia (link "🧑‍🤝‍🧑 Editor entrambi i giocatori" in
  alto) o dalla lista overlay.

## Pagina dedicata ai giocatori (uno alla volta)

Oltre alla regia (che gestisci tu), c'è una pagina pensata per i giocatori
stessi, comoda da tablet: possono aggiornare **solo i propri dati**
(nome, fazione, ruolo, Total VP, Command Points, stance primaria,
obiettivi secondari) — non toccano round, missione, né i dati dell'altro
giocatore.

- Nella regia, sotto "Stato Partita", trovi due pulsanti **"👤 Copia link
  Giocatore 1"** e **"👤 Copia link Giocatore 2"**: copiano un indirizzo
  da mandare (whatsapp, chat, airdrop...) al giocatore corrispondente.
- Gli stessi link si trovano anche nella lista overlay
  (`overlays-wh40k.html`), sotto ogni tavolo.
- Punti Vittoria e Command Points hanno pulsanti **+ / −** grandi, pensati
  per essere premuti comodamente col dito su un tablet.
- Gli aggiornamenti dei giocatori arrivano in diretta sull'overlay esattamente
  come quelli fatti dalla regia, e non entrano in conflitto tra loro: ogni
  pagina scrive solo la sua parte.

## Missione primaria automatica (Force Disposition)

Nella regia, per ogni giocatore scegli solo la **stance** (Take and Hold,
Purge the Foe, Reconnaissance, Priority Assets o Disruption): il nome
della missione primaria effettiva viene calcolato in automatico in base
alla combinazione tra la tua stance e quella dell'avversario (proprio come
nelle schede ufficiali "Force Disposition"), e mostrato sull'overlay come
"NOME MISSIONE (stance)". Sotto ogni selettore, in regia, vedi
un'anteprima con il nome della missione risultante.

## Gestire più overlay (più tavoli/partite in contemporanea)

Da questa versione puoi creare quanti overlay Warhammer 40.000 vuoi, ognuno
con la propria regia e i propri dati, completamente indipendenti l'uno
dall'altro (utile se segui più tavoli nella stessa diretta, o se vuoi
tenere pronte più partite).

1. Nella pagina iniziale, scegli **Warhammer 40.000**: si apre la lista
   overlay invece di andare dritto in regia.
2. Scrivi un nome (es. "Tavolo 1", "Finale") e premi **"+ Crea nuovo
   overlay"**: si apre subito la sua regia dedicata.
3. Ogni overlay ha un URL diverso da mettere in OBS: nella lista, il
   pulsante **"📋 Copia URL overlay"** ti copia l'indirizzo esatto
   (tipo `http://localhost:8000/overlay-wh40k.html?id=tavolo-1-12a3`) da
   incollare nella fonte Browser — un overlay diverso per ogni scena/tavolo.
4. Per tornare alla lista e aprirne un altro, usa il link **"← Tutti gli
   overlay"** in alto nella regia.
5. **"🗑 Elimina"** rimuove definitivamente un overlay (dati compresi):
   usalo per fare pulizia delle partite finite.

Ogni overlay salva comunque il proprio file di configurazione con "Salva
configurazione" come prima, indipendentemente dagli altri.

## Usare i link da tablet o altri dispositivi (stessa WiFi)

`localhost` funziona **solo sul PC dove gira il server**: un tablet o
telefono, anche sulla stessa rete WiFi, deve usare l'indirizzo del PC
nella rete locale (tipo `192.168.1.23`), non "localhost".

Dalla versione 10.3, il server lo scopre da solo: appena lo avvii, nella
finestra nera vedi scritto qualcosa come:

```
Da TABLET o altri dispositivi sulla STESSA WIFI, usa questo indirizzo:
  http://192.168.1.23:8000/index.html
```

I pulsanti "Copia link Giocatore 1/2" e "Copia URL overlay" usano già in
automatico questo indirizzo di rete locale, quindi non devi correggere
nulla a mano: basta copiare e mandare il link.

**Se il tablet non si collega:**
- Assicurati che PC e tablet siano sulla **stessa rete WiFi** (non uno in
  WiFi e l'altro con i dati mobili).
- La prima volta che avvii il server, **Windows potrebbe mostrare un
  avviso del Firewall**: scegli di consentire l'accesso per le **reti
  private**. Se l'hai bloccato per sbaglio, vai in *Impostazioni → Rete e
  Internet → Firewall di Windows Defender → Consenti un'app tramite
  firewall* e assicurati che Python (o "server.py") sia consentito sia per
  reti private che pubbliche/domestiche.
- Alcuni router "isolano" i dispositivi WiFi tra loro (spesso chiamato
  "AP/Client isolation" o "guest network"): se sei su una rete ospiti,
  potrebbe non funzionare per motivi di sicurezza del router, non del
  programma.

## QR code per condividere i link più velocemente

In entrambe le regie (Warhammer 40.000 e Blood Bowl), sotto ai pulsanti
"Copia link", trovi anche tre **QR code** pronti (Giocatore/Squadra 1,
Giocatore/Squadra 2, Entrambi): il giocatore inquadra col telefono e apre
subito la pagina giusta, senza dover ricevere e cliccare un link a mano.
Usano lo stesso indirizzo di rete locale dei pulsanti di copia.

Nota: i QR vengono generati da una piccola libreria caricata da internet;
se il PC non ha connessione in quel momento, al posto del QR vedrai la
scritta "QR non disponibile" — i pulsanti "Copia link" continuano comunque
a funzionare normalmente.

## Metterlo online (niente più localhost)

Se vuoi che i giocatori si collegano da un vero indirizzo internet invece
che dover essere sulla tua stessa WiFi, guarda **`DEPLOY.md`** in questa
stessa cartella: guida passo-passo per pubblicarlo gratis su Render.com.

## Come si avvia (ogni volta, prima della diretta)

1. Serve **Python** installato sul computer (su Windows/Mac spesso c'è già;
   in caso contrario scaricalo da python.org, spuntando "Add to PATH").
2. Fai doppio click su `avvia-server-windows.bat` (Windows) oppure
   `avvia-server-mac.command` (Mac). Si apre una finestra nera: lasciala
   aperta per tutta la diretta, è quella che fa comunicare le pagine.
3. Si apre automaticamente nel browser la pagina di selezione partita.

## Impostare l'overlay in OBS

1. In OBS, nella scena della diretta, aggiungi una fonte **"Browser"** /
   **"Sorgente browser"**.
2. Come URL metti: `http://localhost:8000/overlay-wh40k.html`
3. Larghezza `1920`, altezza `1080`.
4. Lascia **spuntato** "Aggiorna browser quando la scena diventa attiva"
   se disponibile; il fondo è trasparente, quindi sotto vedrai la tua webcam
   del tavolo.
5. Posiziona sotto, nella scena, la webcam del tavolo di gioco e — se la usi —
   una seconda webcam per i dadi, allineata al riquadro tratteggiato
   "DICE CAM" in basso a destra dell'overlay (dategli le stesse dimensioni
   e posizione di quel riquadro).

## Come si aggiornano i punti in diretta

1. Apri (anche su un secondo monitor, o su un tablet nella stessa rete
   wifi) la pagina `http://localhost:8000/control-wh40k.html`.
2. Ogni campo che modifichi (VP, command point, round, nomi, didascalie...)
   si aggiorna sull'overlay **automaticamente**, senza bisogno di salvare.
3. Gli obiettivi secondari si aggiungono/tolgono con i pulsanti "+ Aggiungi
   obiettivo" e la "×" accanto a ciascuno.

### Usare la regia da un altro dispositivo (es. tablet mentre streami dal PC)

Il PC con OBS deve stampare, all'avvio del server, un indirizzo tipo
`http://192.168.1.XX:8000`. Sostituisci `localhost` con quell'indirizzo IP
sia nella fonte Browser di OBS (se vuoi, ma di solito conviene lasciare
`localhost` lì) sia nel browser del tablet per la pagina di regia. Tablet e
PC devono essere sulla stessa rete wifi.

## Salvare e ricaricare una partita

- Nella regia, il pulsante **"💾 Salva configurazione"** scarica un file
  `.json` con tutto lo stato attuale: nomi, fazioni, punti, round. Utile per
  archiviare le partite passate o per riprendere una diretta interrotta.
- Il pulsante **"📂 Carica configurazione"** (sia nella regia sia nella
  pagina iniziale) rimette in diretta un file salvato in precedenza.
- **"↺ Reimposta valori"** azzera tutto per iniziare una nuova partita
  mantenendo l'impostazione grafica.

## Personalizzare facilmente

- **Colori**: tutti i colori sono definiti in cima al file `theme.css`
  (variabili `--imperial`, `--xenos`, `--warn`...): cambiando un valore lì
  cambia ovunque, sia in regia sia in overlay.
- **Font**: anche i font sono variabili in `theme.css` (`--f-display`,
  `--f-body`, `--f-mono`), caricati da Google Fonts nell'intestazione di
  ogni pagina HTML.
- **Layout** (posizione/larghezza della sidebar, altezza della barra
  didascalie...): si modifica nel blocco `<style>` di `overlay-wh40k.html`.

## Prossimo passo: Blood Bowl

La struttura (pagina iniziale, regia separata, overlay, salvataggio) è
pronta per ospitare una seconda interfaccia dedicata a Blood Bowl con gli
stessi principi ma dati diversi (turni, touchdown, tifo, KO). Quando vuoi
possiamo costruirla nella stessa cartella, attivando la card "Blood Bowl"
nella pagina iniziale.
