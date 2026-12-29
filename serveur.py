# Panneau tablette - serveur a lancer sur le PC (Windows)
import ctypes, json, os, secrets, socket, subprocess, time, urllib.parse, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import psutil

VILLE = "Paris"   # <- mets ta ville
PORT = 8765
# Tes boutons : "Nom": "ce que Windows doit ouvrir"
BOUTONS = {
    "Discord": "discord:", "Spotify": "spotify:", "Navigateur": "https://google.com",
    "Fichiers": "explorer", "Gestionnaire": "taskmgr", "VS Code": "code",
    "Terminal": "cmd", "Calculatrice": "calc", "Réglages": "ms-settings:", "YouTube": "https://youtube.com",
    "Capture": "ms-screenclip:", "Verrouiller": "rundll32.exe user32.dll,LockWorkStation",
}
MEDIA = {"play": 0xB3, "next": 0xB0, "prev": 0xB1, "plus": 0xAF, "moins": 0xAE, "muet": 0xAD}

ICI = os.path.dirname(os.path.abspath(__file__))
F_CLE = os.path.join(ICI, "cle.txt")
if not os.path.exists(F_CLE):
    open(F_CLE, "w").write(secrets.token_hex(4))
CLE = open(F_CLE).read().strip()
meteo_cache = [0, "", []]

def lire_json(url):
    return json.load(urllib.request.urlopen(url, timeout=5))

def meteo():
    if time.time() - meteo_cache[0] > 900:
        meteo_cache[0] = time.time()
        try:
            v = lire_json("https://geocoding-api.open-meteo.com/v1/search?count=1&language=fr&name=" + urllib.parse.quote(VILLE))["results"][0]
            m = lire_json("https://api.open-meteo.com/v1/forecast?latitude=%s&longitude=%s&current=temperature_2m&daily=temperature_2m_max,temperature_2m_min&timezone=auto&forecast_days=5" % (v["latitude"], v["longitude"]))
            meteo_cache[1] = "%d° à %s" % (round(m["current"]["temperature_2m"]), v["name"])
            j = m["daily"]
            meteo_cache[2] = [[d[8:] + "/" + d[5:7], round(a), round(b)] for d, a, b in zip(j["time"], j["temperature_2m_max"], j["temperature_2m_min"])]
        except Exception:
            meteo_cache[1] = "Météo indisponible"
    return meteo_cache[1]

def previsions():
    return meteo_cache[2]

reseau = [time.time(), 0, 0]
def debit():
    n, t = psutil.net_io_counters(), time.time()
    d = max(t - reseau[0], 0.1)
    r = [round((n.bytes_recv - reseau[1]) / d / 1024), round((n.bytes_sent - reseau[2]) / d / 1024)] if reseau[1] else [0, 0]
    reseau[:] = [t, n.bytes_recv, n.bytes_sent]
    return r

def top():
    total = {}
    for p in psutil.process_iter(["name", "memory_info"]):
        if p.info["memory_info"]:
            total[p.info["name"]] = total.get(p.info["name"], 0) + p.info["memory_info"].rss
    return [[n, round(v / 1048576)] for n, v in sorted(total.items(), key=lambda x: -x[1])[:5]]

def disques():
    r = []
    for d in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(d.mountpoint)
            r.append([d.mountpoint, round(u.percent), round(u.free / 1e9)])
        except OSError:
            pass
    return r

def gpu():
    try:
        s = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu,temperature.gpu", "--format=csv,noheader,nounits"], timeout=3, creationflags=0x08000000)
        u, t = s.decode().splitlines()[0].split(",")
        return int(u), int(t)
    except Exception:
        return None, None

def titre_spotify():
    pids = {p.pid for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "spotify.exe"}
    trouve = []
    u = ctypes.windll.user32
    def voir(h, _):
        pid = ctypes.c_ulong()
        u.GetWindowThreadProcessId(h, ctypes.byref(pid))
        if pid.value in pids and u.IsWindowVisible(h):
            b = ctypes.create_unicode_buffer(300)
            u.GetWindowTextW(h, b, 300)
            if " - " in b.value:
                trouve.append(b.value)
        return True
    u.EnumWindows(ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)(voir), 0)
    return trouve[0] if trouve else "Rien en lecture"

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass

    def envoyer(self, data, type_="application/json", code=200):
        self.send_response(code)
        self.send_header("Content-Type", type_ + "; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data if isinstance(data, bytes) else json.dumps(data).encode())

    def do_GET(self):
        url = urllib.parse.urlparse(self.path)
        q = dict(urllib.parse.parse_qsl(url.query))
        if url.path == "/":
            return self.envoyer(open(os.path.join(ICI, "index.html"), "rb").read(), "text/html")
        if q.get("cle") != CLE:
            return self.envoyer({"erreur": "cle"}, code=403)
        if url.path == "/etat":
            g, t = gpu()
            r = psutil.virtual_memory()
            return self.envoyer({"cpu": round(psutil.cpu_percent()), "ram": round(r.percent),
                "gpu": g, "temp": t, "disque": round(psutil.disk_usage("C:\\").percent),
                "musique": titre_spotify(), "meteo": meteo(), "boutons": list(BOUTONS), "previsions": previsions(), "net": debit(),
                "top": top(), "disques": disques(), "allume": int((time.time() - psutil.boot_time()) // 60)})
        if url.path == "/media" and q.get("a") in MEDIA:
            k = MEDIA[q["a"]]
            ctypes.windll.user32.keybd_event(k, 0, 0, 0)
            ctypes.windll.user32.keybd_event(k, 0, 2, 0)
            return self.envoyer({"ok": True})
        if url.path == "/eteindre-ecran":
            ctypes.windll.user32.PostMessageW(0xFFFF, 0x0112, 0xF170, 2)
            return self.envoyer({"ok": True})
        if url.path == "/lancer" and q.get("n") in BOUTONS:
            os.system('start "" ' + BOUTONS[q["n"]])
            return self.envoyer({"ok": True})
        self.envoyer({"erreur": "inconnu"}, code=404)

s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
try:
    s.connect(("8.8.8.8", 80)); ip = s.getsockname()[0]
except OSError:
    ip = "IP-DE-TON-PC"
print("\nSur la tablette, ouvre :  http://%s:%d/?cle=%s\nLaisse cette fenetre ouverte.\n" % (ip, PORT, CLE))
ThreadingHTTPServer(("0.0.0.0", PORT), H).serve_forever()
