#!/usr/bin/env python3
"""
Telemetry Deck - server locale
Avvia un piccolo server sul computer che:
1) serve le pagine (overlay, regia, launcher) SENZA CACHE, così ogni
   modifica ai file si vede subito, senza dover pulire nulla a mano;
2) tiene lo stato della partita (nomi, punti, round...) in un unico posto
   sul server stesso, cosi' OBS e il browser normale - che sono due
   programmi diversi con memorie separate - vedono davvero la stessa cosa;
3) prima di partire, chiude in automatico eventuali server precedenti
   rimasti agganciati sulla stessa porta (es. chiusi con la X senza
   liberare la porta).

Uso:
    python3 server.py

Poi:
    http://localhost:8000/index.html          -> selezione partita / regia
    http://localhost:8000/overlay-wh40k.html  -> da mettere in OBS come Browser Source
"""
import http.server
import socketserver
import os
import re
import sys
import json
import time
import signal
import shutil
import socket
import secrets
import platform
import subprocess
import webbrowser
import threading
from urllib.parse import urlparse, parse_qs

PORT = int(os.environ.get("PORT", 8000))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE_DIR, "wh40k_overlays.json")

os.chdir(BASE_DIR)

# Rilevamento automatico di un hosting cloud (Render, Railway, Fly.io,
# Heroku-style): quando gira lì, niente ha senso cercare un IP di rete
# locale o aprire un browser sul server stesso.
IS_CLOUD = bool(
    os.environ.get("RENDER")
    or os.environ.get("RAILWAY_ENVIRONMENT")
    or os.environ.get("FLY_APP_NAME")
    or os.environ.get("DYNO")
)
PUBLIC_URL = os.environ.get("RENDER_EXTERNAL_URL", "")


def get_lan_ip():
    """Indirizzo IP del PC nella rete locale (quello che deve usare un
    tablet sulla stessa WiFi per raggiungere questo server; 'localhost'
    funziona solo sullo stesso PC)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))  # non invia davvero nulla, serve solo a
        return s.getsockname()[0]   # far scegliere al sistema l'interfaccia giusta
    except Exception:
        return "127.0.0.1"
    finally:
        s.close()


# ---------------------------------------------------------------------
# 0) Apertura automatica in incognito/InPrivate: cosi' parte sempre una
#    pagina pulita, senza rischio che il browser tenga in memoria una
#    versione vecchia da una sessione precedente.
# ---------------------------------------------------------------------
def find_browser_executable():
    system = platform.system()
    candidates = []
    program_files = os.environ.get("ProgramFiles", r"C:\Program Files")
    program_files_x86 = os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")
    local_appdata = os.environ.get("LOCALAPPDATA", "")

    if system == "Windows":
        candidates = [
            (os.path.join(program_files, "Google", "Chrome", "Application", "chrome.exe"), "--incognito"),
            (os.path.join(program_files_x86, "Google", "Chrome", "Application", "chrome.exe"), "--incognito"),
            (os.path.join(local_appdata, "Google", "Chrome", "Application", "chrome.exe"), "--incognito"),
            (os.path.join(program_files_x86, "Microsoft", "Edge", "Application", "msedge.exe"), "--inprivate"),
            (os.path.join(program_files, "Microsoft", "Edge", "Application", "msedge.exe"), "--inprivate"),
        ]
    elif system == "Darwin":
        candidates = [
            ("/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--incognito"),
            ("/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge", "--inprivate"),
        ]
    else:
        for name, flag in [("google-chrome", "--incognito"),
                            ("chromium-browser", "--incognito"),
                            ("chromium", "--incognito"),
                            ("microsoft-edge", "--inprivate")]:
            path = shutil.which(name)
            if path:
                candidates.append((path, flag))

    for path, flag in candidates:
        if path and os.path.exists(path):
            return path, flag

    # ultimo tentativo: cerca comunque nel PATH di sistema
    for name, flag in [("chrome", "--incognito"), ("google-chrome", "--incognito"),
                        ("msedge", "--inprivate"), ("chromium", "--incognito")]:
        path = shutil.which(name)
        if path:
            return path, flag
    return None, None


def open_incognito(url):
    path, flag = find_browser_executable()
    if path:
        try:
            subprocess.Popen([path, flag, "--new-window", url],
                              stdin=subprocess.DEVNULL,
                              stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL)
            print(f" - Aperto in incognito con: {os.path.basename(path)}")
            return
        except Exception as e:
            print(f" - (non sono riuscito ad aprire in incognito: {e})")

    # Nessun Chrome/Edge trovato: proviamo il browser predefinito del sistema,
    # ma solo se sembra ragionevolmente disponibile un ambiente grafico,
    # altrimenti webbrowser.open() può bloccarsi cercando un browser da
    # terminale (es. su un server senza interfaccia grafica).
    has_gui = (platform.system() in ("Windows", "Darwin")
               or os.environ.get("DISPLAY") or os.environ.get("WAYLAND_DISPLAY"))
    if has_gui:
        try:
            webbrowser.open(url)
            print(" - Chrome/Edge non trovati: aperto con il browser predefinito (senza incognito)")
            return
        except Exception:
            pass
    print(f" - Apri manualmente questo indirizzo nel browser: {url}")


# ---------------------------------------------------------------------
# 1) Chiudi eventuali processi già in ascolto sulla stessa porta
# ---------------------------------------------------------------------
def free_the_port(port):
    my_pid = os.getpid()
    try:
        if os.name == "nt":
            out = subprocess.check_output(
                f'netstat -ano | findstr :{port}', shell=True,
                stderr=subprocess.DEVNULL
            ).decode(errors="ignore")
            pids = set()
            for line in out.splitlines():
                parts = line.split()
                if len(parts) >= 5 and parts[-2].upper() == "LISTENING":
                    pids.add(parts[-1])
            for pid in pids:
                if pid.isdigit() and int(pid) != my_pid:
                    subprocess.call(f'taskkill /PID {pid} /F',
                                     shell=True, stdout=subprocess.DEVNULL,
                                     stderr=subprocess.DEVNULL)
                    print(f" - chiuso un vecchio server rimasto aperto (PID {pid})")
        else:
            out = subprocess.check_output(
                ['lsof', '-ti', f':{port}'], stderr=subprocess.DEVNULL
            ).decode(errors="ignore")
            for pid in out.split():
                if pid.isdigit() and int(pid) != my_pid:
                    os.kill(int(pid), signal.SIGKILL)
                    print(f" - chiuso un vecchio server rimasto aperto (PID {pid})")
        time.sleep(0.4)  # da' tempo al sistema operativo di liberare la porta
    except subprocess.CalledProcessError:
        pass  # nessun processo trovato sulla porta: va benissimo così
    except Exception as e:
        print(f" - (non sono riuscito a controllare porte occupate: {e})")


# ---------------------------------------------------------------------
# 2) Stato della partita, condiviso da tutte le pagine tramite /api/state
# ---------------------------------------------------------------------
DEFAULT_STATE = {
    "round": "01",
    "mission": "TERRAFORM",
    "liveLabel": "LIVE TELEMETRY SYSTEM",
    "logoImage": "",
    "caption1": "",
    "caption2": "",
    "showDiceCam": True,
    "activePlayer": None,
    "players": [
        {"accent": "imperial", "name": "GIOCATORE 1", "faction": "ASTRA MILITARUM",
         "role": "RECON ELEMENT", "vp": 0, "cp": 0, "firstPlayer": False,
         "flag": "", "primary": "", "secondaries": ["", ""]},
        {"accent": "xenos", "name": "GIOCATORE 2", "faction": "AELDARI",
         "role": "ASPECT HOST", "vp": 0, "cp": 0, "firstPlayer": False,
         "flag": "", "primary": "", "secondaries": ["", ""]},
    ],
}

BLOODBOWL_DEFAULT_STATE = {
    "half": 1,
    "players": [
        {"accent": "imperial", "name": "SQUADRA 1", "roster": "", "score": 0, "rerolls": 3,
         "reserves": 0, "ko": 0, "inj": 0, "turn": 0, "flag": "", "firstPlayer": False},
        {"accent": "xenos", "name": "SQUADRA 2", "roster": "", "score": 0, "rerolls": 3,
         "reserves": 0, "ko": 0, "inj": 0, "turn": 0, "flag": "", "firstPlayer": False},
    ],
}

DEFAULT_STATES_BY_GAME = {
    "wh40k": DEFAULT_STATE,
    "bloodbowl": BLOODBOWL_DEFAULT_STATE,
}

data_lock = threading.Lock()

def slugify(name):
    s = re.sub(r'[^a-z0-9]+', '-', (name or '').lower()).strip('-')
    return s or 'overlay'

def default_state_copy(game="wh40k"):
    template = DEFAULT_STATES_BY_GAME.get(game, DEFAULT_STATE)
    return json.loads(json.dumps(template))

def load_data():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                d = json.load(f)
                d.setdefault("overlays", {})
                d.setdefault("states", {})
                return d
        except Exception:
            pass
    return {"overlays": {}, "states": {}}

data = load_data()

def save_data():
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except Exception as e:
        print(f" - attenzione: non sono riuscito a salvare i dati su disco ({e})")

def ensure_overlay(overlay_id, game="wh40k", name=None):
    """USATA SOLO dalla creazione esplicita di un nuovo overlay (POST
    /api/overlays). Registra l'overlay e crea il suo stato di default,
    scegliendo il template giusto in base al gioco."""
    with data_lock:
        changed = False
        if overlay_id not in data["overlays"]:
            data["overlays"][overlay_id] = {
                "id": overlay_id,
                "name": name or overlay_id,
                "game": game,
                "createdAt": time.time(),
            }
            changed = True
        if overlay_id not in data["states"]:
            data["states"][overlay_id] = default_state_copy(game)
            changed = True
        if changed:
            save_data()

def overlay_exists(overlay_id):
    with data_lock:
        return overlay_id in data["overlays"]


# ---------------------------------------------------------------------
# 3) Handler: pagine senza cache + endpoint /api/state
# ---------------------------------------------------------------------
class TelemetryHandler(http.server.SimpleHTTPRequestHandler):

    def handle_one_request(self):
        try:
            super().handle_one_request()
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass  # OBS/browser ha chiuso la connessione a metà: innocuo

    def copyfile(self, source, outputfile):
        try:
            super().copyfile(source, outputfile)
        except (ConnectionAbortedError, ConnectionResetError, BrokenPipeError):
            pass

    def end_headers(self):
        # Nessuna cache: ogni richiesta prende sempre la versione più fresca.
        self.send_header("Cache-Control", "no-store, no-cache, must-revalidate, max-age=0")
        self.send_header("Pragma", "no-cache")
        self.send_header("Expires", "0")
        super().end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)

        if parsed.path == "/api/serverinfo":
            if IS_CLOUD:
                # Online non ha senso un IP di rete locale: il client userà
                # da solo l'indirizzo pubblico con cui ha caricato la pagina.
                self._send_json(200, {"lanIp": None, "port": PORT, "cloud": True})
            else:
                self._send_json(200, {"lanIp": get_lan_ip(), "port": PORT, "cloud": False})
            return

        if parsed.path == "/api/state":
            overlay_id = (qs.get("id", ["default"])[0]) or "default"
            with data_lock:
                if overlay_id in data["states"]:
                    body = json.dumps(data["states"][overlay_id]).encode("utf-8")
                else:
                    # id sconosciuto: mostriamo dati di default SENZA
                    # crearlo/registrarlo da nessuna parte (nessun effetto
                    # collaterale solo per aver "guardato").
                    body = json.dumps(default_state_copy()).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        if parsed.path == "/api/overlays":
            game_filter = qs.get("game", [None])[0]
            id_filter = qs.get("id", [None])[0]
            with data_lock:
                items = list(data["overlays"].values())
            if game_filter:
                items = [o for o in items if o.get("game") == game_filter]
            if id_filter:
                items = [o for o in items if o.get("id") == id_filter]
            items.sort(key=lambda o: o.get("createdAt", 0))
            body = json.dumps(items).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return

        super().do_GET()

    def do_POST(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        length = int(self.headers.get("Content-Length", 0))
        raw = self.rfile.read(length) if length else b"{}"

        if parsed.path == "/api/state":
            overlay_id = (qs.get("id", ["default"])[0]) or "default"
            if not overlay_exists(overlay_id):
                self._send_json(404, {"ok": False, "error": "overlay non trovato: crealo dalla lista overlay"})
                return
            try:
                new_state = json.loads(raw.decode("utf-8"))
                with data_lock:
                    data["states"][overlay_id] = new_state
                    save_data()
                self._send_json(200, {"ok": True})
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return

        if parsed.path == "/api/overlays":
            try:
                payload = json.loads(raw.decode("utf-8"))
                name = (payload.get("name") or "Overlay").strip()
                game = payload.get("game") or "wh40k"
                overlay_id = f"{slugify(name)}-{secrets.token_hex(2)}"
                ensure_overlay(overlay_id, game=game, name=name)
                self._send_json(200, {"id": overlay_id, "name": name, "game": game})
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return

        if parsed.path == "/api/player":
            # Aggiorna SOLO i campi passati per UN giocatore (0 o 1), lasciando
            # intatto tutto il resto dello stato. Serve alla pagina dedicata
            # ai giocatori, cosi' non rischiano di sovrascrivere quello che
            # sta facendo la regia (o l'altro giocatore) nello stesso istante.
            overlay_id = (qs.get("id", ["default"])[0]) or "default"
            player_raw = qs.get("player", [None])[0]
            if not overlay_exists(overlay_id):
                self._send_json(404, {"ok": False, "error": "overlay non trovato: chiedi un link aggiornato all'organizzatore"})
                return
            try:
                idx = int(player_raw)
                if idx not in (0, 1):
                    raise ValueError("indice giocatore non valido")
                patch = json.loads(raw.decode("utf-8"))
                with data_lock:
                    data["states"][overlay_id]["players"][idx].update(patch)
                    save_data()
                    merged = data["states"][overlay_id]["players"][idx]
                self._send_json(200, merged)
            except Exception as e:
                self._send_json(400, {"ok": False, "error": str(e)})
            return

        self.send_response(404)
        self.end_headers()

    def do_DELETE(self):
        parsed = urlparse(self.path)
        qs = parse_qs(parsed.query)
        if parsed.path == "/api/overlays":
            overlay_id = qs.get("id", [None])[0]
            if overlay_id:
                with data_lock:
                    data["overlays"].pop(overlay_id, None)
                    data["states"].pop(overlay_id, None)
                    save_data()
                self._send_json(200, {"ok": True})
            else:
                self._send_json(400, {"ok": False, "error": "id mancante"})
            return
        self.send_response(404)
        self.end_headers()

    def _send_json(self, code, obj):
        body = json.dumps(obj).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, format, *args):
        print(f"{self.address_string()} - {format % args}")


class ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True
    allow_reuse_address = True


if __name__ == "__main__":
    print("=" * 60)
    print(" TELEMETRY DECK - avvio in corso")

    if not IS_CLOUD:
        free_the_port(PORT)

    try:
        httpd = ThreadingHTTPServer(("", PORT), TelemetryHandler)
    except OSError as e:
        print(f" ERRORE: non riesco ad aprire la porta {PORT} ({e})")
        if not IS_CLOUD:
            print(" Chiudi manualmente ogni altra finestra del server e riprova.")
        sys.exit(1)

    if IS_CLOUD:
        print(" TELEMETRY DECK - server avviato in ambiente cloud")
        if PUBLIC_URL:
            print(f" Indirizzo pubblico: {PUBLIC_URL}/index.html")
        else:
            print(" L'indirizzo pubblico è quello fornito dal tuo servizio di hosting.")
        print(" (niente da aprire qui: e' il tuo servizio di hosting a tenerlo online)")
        print("=" * 60)
    else:
        url = f"http://localhost:{PORT}/index.html"
        lan_ip = get_lan_ip()
        print(" TELEMETRY DECK - server avviato")
        print(f" Su QUESTO pc, regia/selezione partita: {url}")
        print(f" Su QUESTO pc, overlay per OBS:         http://localhost:{PORT}/overlay-wh40k.html")
        print("")
        print(f" Da TABLET o altri dispositivi sulla STESSA WIFI, usa questo indirizzo")
        print(f" al posto di 'localhost' (i link Giocatore/Overlay lo usano già in automatico):")
        print(f"   http://{lan_ip}:{PORT}/index.html")
        print("")
        print(" Se un tablet non riesce a collegarsi, controlla il Firewall di Windows:")
        print(" alla prima esecuzione potrebbe chiedere il permesso per la rete privata.")
        print(" (lascia questa finestra aperta per tutta la diretta)")
        print(" Premi CTRL+C per fermare il server (o chiudi la finestra).")
        print("=" * 60)
        try:
            open_incognito(url)
        except Exception:
            pass

    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nServer fermato.")


