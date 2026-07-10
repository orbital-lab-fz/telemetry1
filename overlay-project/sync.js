/* =========================================================
   TELEMETRY DECK — sync.js
   Canale di comunicazione tra pannello di controllo e overlay.
   Passa sempre dal server locale (chiamate fetch a /api/state),
   NON dalla memoria del browser: cosi' funziona anche tra due
   programmi diversi (es. Chrome per la regia e OBS per l'overlay),
   che hanno memorie locali separate anche se puntano allo stesso
   indirizzo.
   ========================================================= */

// Ogni pagina (overlay o regia) porta nell'URL ?id=... per sapere a quale
// overlay si riferisce. Se manca (es. vecchio segnalibro), si usa "default".
const OVERLAY_ID = new URLSearchParams(window.location.search).get('id') || 'default';

const WH40K_DEFAULT_STATE = {
  round: "01",
  mission: "TERRAFORM",
  liveLabel: "LIVE TELEMETRY SYSTEM",
  logoImage: "",               // data URL dell'immagine/logo caricata dalla regia
  caption1: "",
  caption2: "",
  showDiceCam: true,
  activePlayer: null,          // 0 | 1 | null — chi è "in turno" ora
  players: [
    {
      accent: "imperial",
      name: "GIOCATORE 1",
      faction: "ASTRA MILITARUM",
      role: "RECON ELEMENT",
      vp: 0,
      cp: 0,
      firstPlayer: false,
      flag: "",
      primary: "",
      secondaries: ["", ""]
    },
    {
      accent: "xenos",
      name: "GIOCATORE 2",
      faction: "AELDARI",
      role: "ASPECT HOST",
      vp: 0,
      cp: 0,
      firstPlayer: false,
      flag: "",
      primary: "",
      secondaries: ["", ""]
    }
  ]
};

const Wh40kSync = {
  overlayId: OVERLAY_ID,
  _cache: JSON.parse(JSON.stringify(WH40K_DEFAULT_STATE)),
  _lastRaw: null,
  _listeners: [],
  _pendingWrites: 0,
  ready: null,

  init(){
    this.ready = this._fetchOnce().then(data => {
      if (data){ this._cache = data; this._lastRaw = JSON.stringify(data); this._emit(data); }
    });
    setInterval(() => this._poll(), 700);
  },

  async _fetchOnce(){
    try{
      const res = await fetch(`/api/state?id=${encodeURIComponent(OVERLAY_ID)}`, { cache: 'no-store' });
      if (res.ok) return await res.json();
    }catch(e){ /* server non ancora pronto o pagina aperta come file locale */ }
    return null;
  },

  async _poll(){
    if (this._pendingWrites > 0) return; // non leggere mentre stiamo scrivendo: evita un "sorpasso" dei tuoi stessi dati
    const data = await this._fetchOnce();
    if (!data) return;
    const raw = JSON.stringify(data);
    if (raw !== this._lastRaw){
      this._lastRaw = raw;
      this._cache = data;
      this._emit(data);
    }
  },

  // Ritorna l'ultimo stato conosciuto in modo sincrono (utile per il primo
  // disegno della pagina, prima ancora che risponda il server).
  getState(){
    return this._cache;
  },

  // Salva subito in locale (cosi' la UI risponde all'istante) e lo invia
  // al server, che è la fonte di verità condivisa da tutte le pagine.
  setState(state){
    this._cache = state;
    this._pendingWrites++;
    const raw = JSON.stringify(state);
    return fetch(`/api/state?id=${encodeURIComponent(OVERLAY_ID)}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: raw
    }).then(() => { this._lastRaw = raw; })
      .catch(() => {
        console.warn('Telemetry Deck: impossibile contattare il server locale. È acceso?');
      })
      .finally(() => { this._pendingWrites--; });
  },

  // Aggiorna SOLO alcuni campi di un giocatore (es. {vp: 12}) senza toccare
  // il resto dello stato: la usa la pagina dedicata ai giocatori, cosi' non
  // rischia di sovrascrivere quello che sta facendo la regia nello stesso
  // momento.
  patchPlayer(playerIndex, partial){
    Object.assign(this._cache.players[playerIndex], partial);
    this._pendingWrites++;
    return fetch(`/api/player?id=${encodeURIComponent(OVERLAY_ID)}&player=${playerIndex}`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(partial)
    }).then(() => { this._lastRaw = JSON.stringify(this._cache); })
      .catch(() => {
        console.warn('Telemetry Deck: impossibile contattare il server locale. È acceso?');
      })
      .finally(() => { this._pendingWrites--; });
  },

  onUpdate(fn){
    this._listeners.push(fn);
  },

  _emit(state){
    this._listeners.forEach(fn => fn(state));
  }
};

Wh40kSync.init();

// Costruisce l'indirizzo giusto da usare nei link condivisibili (per
// giocatori su tablet, o per la fonte Browser di OBS): usa l'IP di rete
// locale del PC che fa da server, non "localhost" (che funzionerebbe solo
// sullo stesso PC). Se la richiesta fallisce, ripiega sull'indirizzo
// della pagina corrente.
let _lanOriginPromise = null;
function getLanOrigin(){
  if (!_lanOriginPromise){
    _lanOriginPromise = fetch('/api/serverinfo', { cache: 'no-store' })
      .then(r => r.ok ? r.json() : null)
      .then(info => (info && info.lanIp) ? `http://${info.lanIp}:${info.port}` : window.location.origin)
      .catch(() => window.location.origin);
  }
  return _lanOriginPromise;
}

/* =========================================================
   Tabella "Force Disposition": la missione primaria effettiva
   dipende dalla stance scelta da te e da quella dell'avversario.
   Chiavi e valori in maiuscolo, esattamente come nelle schede
   ufficiali.
   ========================================================= */
const WH40K_PRIMARY_MATRIX = {
  "TAKE AND HOLD": {
    "PURGE THE FOE": "IMMOVABLE OBJECT",
    "TAKE AND HOLD": "BATTLEFIELD DOMINANCE",
    "DISRUPTION": "DETERMINED ACQUISITION",
    "RECONNAISSANCE": "PURGE AND SECURE",
    "PRIORITY ASSETS": "INESCAPABLE DOMINION"
  },
  "PURGE THE FOE": {
    "TAKE AND HOLD": "UNSTOPPABLE FORCE",
    "PURGE THE FOE": "MEATGRINDER",
    "DISRUPTION": "PUNISHMENT",
    "RECONNAISSANCE": "CONSECRATE",
    "PRIORITY ASSETS": "DESTROYER'S WRATH"
  },
  "RECONNAISSANCE": {
    "TAKE AND HOLD": "RECONNAISSANCE SWEEP",
    "PURGE THE FOE": "TRIANGULATION",
    "DISRUPTION": "SURVEIL THE FOE",
    "RECONNAISSANCE": "GATHER INTEL",
    "PRIORITY ASSETS": "SEARCH AND SCOUR"
  },
  "PRIORITY ASSETS": {
    "TAKE AND HOLD": "SECURE ASSET",
    "PURGE THE FOE": "VITAL LINK",
    "DISRUPTION": "EXTRACT RELIC",
    "RECONNAISSANCE": "VANGUARD OPERATION",
    "PRIORITY ASSETS": "SABOTAGE"
  },
  "DISRUPTION": {
    "TAKE AND HOLD": "DEATH TRAP",
    "PURGE THE FOE": "DELAYING ACTION",
    "DISRUPTION": "OUTMANOEUVRE",
    "RECONNAISSANCE": "SMOKE AND MIRRORS",
    "PRIORITY ASSETS": "LOCATE AND DENY"
  }
};

// Ritorna il nome della missione primaria per chi ha scelto "myStance",
// sapendo che l'avversario ha scelto "oppStance". Ritorna null se una
// delle due stance manca o non è tra quelle ufficiali.
function resolvePrimaryMission(myStance, oppStance){
  if (!myStance || !oppStance) return null;
  const row = WH40K_PRIMARY_MATRIX[myStance.toUpperCase()];
  if (!row) return null;
  return row[oppStance.toUpperCase()] || null;
}

/* =========================================================
   Bandiere (per ora solo europee). "code" è il codice ISO a 2
   lettere usato per l'immagine della bandiera sull'overlay.
   ========================================================= */
const WH40K_EUROPEAN_FLAGS = [
  { code: "it", label: "🇮🇹 Italia" },
  { code: "fr", label: "🇫🇷 Francia" },
  { code: "de", label: "🇩🇪 Germania" },
  { code: "es", label: "🇪🇸 Spagna" },
  { code: "pt", label: "🇵🇹 Portogallo" },
  { code: "gb", label: "🇬🇧 Regno Unito" },
  { code: "nl", label: "🇳🇱 Paesi Bassi" },
  { code: "be", label: "🇧🇪 Belgio" },
  { code: "pl", label: "🇵🇱 Polonia" },
  { code: "se", label: "🇸🇪 Svezia" },
  { code: "no", label: "🇳🇴 Norvegia" },
  { code: "dk", label: "🇩🇰 Danimarca" },
  { code: "fi", label: "🇫🇮 Finlandia" },
  { code: "ch", label: "🇨🇭 Svizzera" },
  { code: "at", label: "🇦🇹 Austria" },
  { code: "ie", label: "🇮🇪 Irlanda" },
  { code: "gr", label: "🇬🇷 Grecia" },
  { code: "cz", label: "🇨🇿 Repubblica Ceca" },
  { code: "hu", label: "🇭🇺 Ungheria" },
  { code: "ro", label: "🇷🇴 Romania" },
  { code: "ua", label: "🇺🇦 Ucraina" },
  { code: "hr", label: "🇭🇷 Croazia" },
  { code: "si", label: "🇸🇮 Slovenia" },
  { code: "sk", label: "🇸🇰 Slovacchia" },
  { code: "bg", label: "🇧🇬 Bulgaria" },
  { code: "lu", label: "🇱🇺 Lussemburgo" },
  { code: "is", label: "🇮🇸 Islanda" }
];

function fillFlagSelect(selectEl){
  const empty = document.createElement('option');
  empty.value = '';
  empty.textContent = '— nessuna —';
  selectEl.appendChild(empty);
  WH40K_EUROPEAN_FLAGS.forEach(f => {
    const opt = document.createElement('option');
    opt.value = f.code;
    opt.textContent = f.label;
    selectEl.appendChild(opt);
  });
}

// URL dell'immagine bandiera (CDN pubblico flagcdn.com) per un dato codice.
function flagImageUrl(code){
  return code ? `https://flagcdn.com/w320/${code.toLowerCase()}.png` : '';
}

/* =========================================================
   Blood Bowl — roster (razze) ufficiali, come da elenco fornito.
   Campo libero con suggerimenti (come le secondarie di WH40k),
   non un menu rigido: si può sempre scrivere un nome diverso.
   ========================================================= */
const BB_ROSTERS = [
  "Amazons", "Black Orcs", "Bretonnia", "Chaos Chosen", "Chaos Dwarf",
  "Chaos Renegade", "Daemons of Khorne", "Dark Elf", "Dwarf", "Elven Union",
  "Gnomes", "Goblins", "Halflings", "High Elf", "Human", "Imperial Nobility",
  "Khorne", "Lizardmen", "Necromantic Horrors", "Norses", "Nurgle", "Ogres",
  "Old World Alliance", "Orc", "Shambling Undead", "Skavens", "Slaanesh",
  "Slann", "Snotlings", "Tomb Kings", "Underworld Denizens", "Vampires",
  "Wood Elf"
];

function fillDatalist(datalistEl, items){
  items.forEach(v => {
    const opt = document.createElement('option');
    opt.value = v;
    datalistEl.appendChild(opt);
  });
}

/* =========================================================
   Blood Bowl — chi è "in turno" adesso, e chi tocca al prossimo turno.
   Stessa logica usata dall'overlay: vince chi ha il turno più alto;
   in caso di parità, è in turno chi NON ha il tag "ha iniziato" (perché
   la parità si crea proprio quando il secondo raggiunge il primo).
   ========================================================= */
function getActiveTeamIndex(state){
  const t0 = state.players[0], t1 = state.players[1];
  const cur0 = t0.turn || 0, cur1 = t1.turn || 0;
  if (cur0 > cur1) return 0;
  if (cur1 > cur0) return 1;
  return t0.firstPlayer ? 1 : (t1.firstPlayer ? 0 : null);
}

// A chi tocca il PROSSIMO turno: è sempre l'altra squadra rispetto a
// quella attualmente in turno (chi ha appena giocato passa la mano).
// Se non è determinabile (inizio partita, nessuno ha ancora il tag
// "ha iniziato"), default alla squadra 0.
function getNextTurnTeamIndex(state){
  const active = getActiveTeamIndex(state);
  if (active === 0) return 1;
  if (active === 1) return 0;
  const t0 = state.players[0], t1 = state.players[1];
  return t0.firstPlayer ? 0 : (t1.firstPlayer ? 1 : 0);
}
