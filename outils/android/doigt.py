#!/usr/bin/env python3
"""Le doigt du banc sur l'émulateur Android : mêmes demandes que outils/ios/doigt.py,
jouées en événements bruts de l'écran tactile (plusieurs doigts possibles). L'écran
est lu par le pilote de Maestro : `uiautomator dump` lui prendrait la main.

En plus : /dessin?…&pouce=oui (posé au bord avant le tour) ou &paume=oui (posée pendant),
/pince?ecart=2&nom=X (deux doigts au milieu du plan), /ecrire?texte=X (clavier du téléphone)."""
import json, os, re, socket, struct, subprocess, sys, tempfile, time
import xml.etree.ElementTree as ET
from http.server import HTTPServer
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "ios"))
os.environ.setdefault("UDID", "android")
import doigt as d  # noqa: E402


def adb(*a, delai=60, brut=False):
    r = subprocess.run(["adb", *map(str, a)], capture_output=True, timeout=delai)
    return r.stdout if brut else r.stdout.decode(errors="replace").replace("\r", "")


def ecran():
    global W, H, K, TACTILE, MAXI
    t = adb("shell", "wm size; wm density")
    W, H = map(int, re.findall(r"(\d+)x(\d+)", t)[-1])
    K = int(re.findall(r"density: (\d+)", t)[-1]) / 160
    TACTILE, MAXI = None, (32767, 32767)
    for bloc in re.split(r"add device \d+: ", adb("shell", "getevent -pl"))[1:]:
        if "ABS_MT_POSITION_X" not in bloc:
            continue
        ev = bloc.split()[0]
        m = [int(re.search(rf"ABS_MT_POSITION_{c}.*?max (\d+)", bloc).group(1)) for c in "XY"]
        if TACTILE is None or re.search(r"multi_touch_1\"", bloc):
            TACTILE, MAXI = ev, tuple(m)


W = H = 0
K, TACTILE, MAXI = 1, None, (32767, 32767)
canal = {}


def hierarchie():
    import grpc
    vus = set()
    for l in adb("shell", "cat /proc/net/tcp /proc/net/tcp6").splitlines():
        c = l.split()
        if len(c) > 3 and c[3] == "0A":
            vus.add(int(c[1].rsplit(":", 1)[1], 16))
    ports = [canal["port"]] if canal.get("port") in vus else sorted((p for p in vus if 7000 <= p <= 7200), key=lambda p: p != 7001) + sorted(p for p in vus if p > 7200)
    for p in ports:
        adb("forward", "tcp:17001", f"tcp:{p}")
        with grpc.insecure_channel("127.0.0.1:17001", options=[("grpc.max_receive_message_length", 64 << 20)]) as c:
            try:
                r = c.unary_unary("/maestro_android.MaestroDriver/viewHierarchy")(b"", timeout=25)
            except grpc.RpcError:
                continue
        canal["port"] = p
        i, n, s = 1, 0, 0  # champ 1, texte : longueur en varint
        while True:
            n |= (r[i] & 127) << s; s += 7; i += 1
            if not r[i - 1] & 128:
                break
        return r[i:i + n].decode(errors="replace")
    raise RuntimeError(f"pilote de Maestro muet, ports {ports}")


def noeuds():
    if not W:
        ecran()
    out = [{"label": "", "valeur": "", "x": 0, "y": 0, "l": W / K, "h": H / K}]
    for n in ET.fromstring(hierarchie()).iter():
        b = re.findall(r"-?\d+", n.get("bounds") or "")
        if len(b) == 4:
            x0, y0, x1, y1 = (int(v) / K for v in b)
            out.append({"label": n.get("content-desc") or n.get("text") or "", "valeur": n.get("text") or "",
                        "x": x0, "y": y0, "l": x1 - x0, "h": y1 - y0})
    return out


def photo(nom):
    f = f"{d.SORTIE}/{nom}.png"
    open(f, "wb").write(adb("exec-out", "screencap", "-p", brut=True))
    return f


def camera(f):
    """Un vrai film de l'écran (screenrecord, trois minutes au plus) ; rend de quoi l'arrêter."""
    if not W:
        ecran()
    t, l = "/data/local/tmp/film.mp4", 540
    p = subprocess.Popen(["adb", "shell", f"screenrecord --size {l}x{round(H * l / W / 16) * 16} --bit-rate 6000000 {t}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2)

    def arret():
        time.sleep(1)
        adb("shell", "pkill -2 screenrecord")
        try:
            p.wait(20)
        except subprocess.TimeoutExpired:
            p.kill()
        time.sleep(1)
        adb("pull", t, f)
        adb("shell", "rm", "-f", t)
    return arret


def brut(nom):
    try:
        open(f"{d.SORTIE}/{nom}-ecran.xml", "w").write(hierarchie())
    except Exception:
        pass


def jouer(doigts, duree, pas=0.03):
    """doigts : [(points, début, fin)], début et fin en part de la durée."""
    if not W:
        ecran()
    n = max(4, int(duree / pas))
    ev = lambda t, c, v: struct.pack("<qqHHi", 0, 0, t, c, v)
    images, poses = [], set()
    for k in range(n + 2):
        o = b""
        for i, (pts, t0, t1) in enumerate(doigts):
            u = (k / n - t0) / max(1e-6, t1 - t0)
            if -1e-9 <= u <= 1 + 1e-9:
                f = min(max(u, 0), 1) * (len(pts) - 1)
                a, b = pts[int(f)], pts[min(int(f) + 1, len(pts) - 1)]
                x, y = (a[c] + (b[c] - a[c]) * (f % 1) for c in (0, 1))
                o += ev(3, 47, i)
                if i not in poses:
                    o += ev(3, 57, 100 + i) + (b"" if poses else ev(1, 330, 1)); poses.add(i)
                o += ev(3, 53, round(x * K / W * MAXI[0])) + ev(3, 54, round(y * K / H * MAXI[1])) + ev(3, 58, 512)
            elif i in poses:
                poses.discard(i)
                o += ev(3, 47, i) + ev(3, 57, -1) + (b"" if poses else ev(1, 330, 0))
        images.append(o + ev(0, 0, 0))
    with tempfile.TemporaryDirectory() as t:
        os.mkdir(f"{t}/geste")
        for k, o in enumerate(images):
            open(f"{t}/geste/{k:04d}", "wb").write(o)
        adb("shell", "rm -rf /data/local/tmp/geste")
        adb("push", f"{t}/geste", "/data/local/tmp/")
    r = subprocess.run(["adb", "shell", f"for f in /data/local/tmp/geste/*; do cat $f > {TACTILE} || exit 9; sleep {pas * 0.7:.3f}; done"],
                       capture_output=True, text=True, timeout=duree * 8 + 60)
    if r.returncode or r.stderr.strip():
        raise RuntimeError(f"écran tactile {TACTILE} : {(r.stderr or r.stdout).strip()[:200]}")


def vif(pts, duree):
    """Un geste rapide, par la console de l'émulateur : un événement toutes les 8 ms, à l'heure.
    `jouer` lance un programme par événement ; quand la machine est chargée, plus de 40 ms passent avant
    que le doigt se lève, et Android lit alors une vitesse nulle : une page ne part plus au petit élan."""
    if not W:
        ecran()
    port = re.search(r"emulator-(\d+)", adb("devices"))
    jeton = os.path.expanduser("~/.emulator_console_auth_token")
    if not port or not os.path.exists(jeton):
        return tracer(pts, duree)
    with socket.create_connection(("127.0.0.1", int(port.group(1))), 5) as s:
        s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)

        def reponse(combien=1):
            b = b""
            while len(re.findall(rb"(?:^|\n)(?:OK|KO)[^\n]*(?=\r?\n)", b)) < combien:
                m = s.recv(4096)
                if not m:
                    raise RuntimeError(f"console fermée : {b[-120:]}")
                b += m
            return b
        reponse()
        s.sendall(b"auth " + open(jeton, "rb").read().strip() + b"\n")
        if b"KO" in reponse():
            raise RuntimeError("console de l'émulateur : jeton refusé")
        n = max(4, round(duree / 0.008))
        t0 = time.perf_counter()
        for k in range(n + 2):  # le dernier lève le doigt, sans attendre
            f = min(k / n, 1) * (len(pts) - 1)
            a, b = pts[int(f)], pts[min(int(f) + 1, len(pts) - 1)]
            x, y = (round((a[c] + (b[c] - a[c]) * (f % 1)) * K) for c in (0, 1))
            reste = t0 + min(k, n + .5) * duree / n - time.perf_counter()
            if reste > 0:
                time.sleep(reste)
            s.sendall(f"event mouse {x} {y} 0 {int(k <= n)}\n".encode())
        t = time.perf_counter() - t0
        if b"KO" in reponse(n + 2):
            raise RuntimeError("console de l'émulateur : événement refusé")
    return f"console {round(t * 1000)} ms"


en_plus = []


def tracer(pts, duree):
    jouer([(pts, 0.15 if en_plus else 0, 0.9 if en_plus else 1)] + en_plus, duree)
    return "draw"


def axe(verbe, *a, delai=60):
    if verbe != "tap":
        raise RuntimeError(f"pas sur Android : {verbe}")
    q = dict(zip(a[::2], a[1::2]))
    if not W:
        ecran()
    adb("shell", "input", "tap", round(q["-x"] * K), round(q["-y"] * K))


def retour():
    adb("shell", "input", "keyevent", "4")


d.retour = retour


def deux_touchers(x, y, ecart):
    """En événements bruts : `input tap` met trop de temps à partir pour un vrai double toucher.
    L'écart entre les deux appuis, relevé sur le téléphone à chaque envoi, en millisecondes."""
    if not W:
        ecran()
    ev = lambda *l: b"".join(struct.pack("<qqHHi", 0, 0, *e) for e in l + ((0, 0, 0),))
    bas = lambda k: ev((3, 47, 0), (3, 57, 100 + k), (1, 330, 1), (3, 53, round((x + k) * K / W * MAXI[0])), (3, 54, round((y + k) * K / H * MAXI[1])), (3, 58, 512))
    haut = ev((3, 47, 0), (3, 57, -1), (1, 330, 0))
    l = [(bas(0), .05), (haut, max(0, ecart - .09))] + ([(bas(1), .05), (haut, .1)] if ecart else [])
    G = "/data/local/tmp/geste"
    with tempfile.TemporaryDirectory() as t:
        os.mkdir(f"{t}/geste")
        for k, (o, _) in enumerate(l):
            open(f"{t}/geste/{k}", "wb").write(o)
        adb("shell", f"rm -rf {G}")
        adb("push", f"{t}/geste", "/data/local/tmp/")
    suite = "; ".join(("date +%s.%N; " if k in (0, 2) else "") + f"cat {G}/{k} > {TACTILE}; sleep {a:.3f}" for k, (_, a) in enumerate(l))
    h = [float(v) for v in re.findall(r"\d{9,}\.\d+", adb("shell", suite))]
    return [round((b - a) * 1000) for a, b in zip(h, h[1:])] or [0]


d.deux_touchers = deux_touchers


def dessin(q):
    e = noeuds()[0]
    l = [n for n in noeuds() if n["label"].startswith("Photo de votre jardin")]
    bas = l[0]["y"] + l[0]["h"] if l else e["h"] * .75
    en_plus.clear()
    if q.get("pouce") == "oui":  # le pouce qui tient le téléphone : au bord, avant et après le tour
        en_plus.append(([(5, bas - 90), (6, bas - 88), (5, bas - 91)], 0, 1))
    if q.get("paume") == "oui":  # la paume, posée en route
        en_plus.append(([(e["l"] * .86, bas - 26), (e["l"] * .86 + 2, bas - 25), (e["l"] * .86, bas - 27)], .4, .97))
    try:
        return {**d.dessin(q), "en_plus": len(en_plus)}
    finally:
        en_plus.clear()


def pince(q):
    haut, bas = d.zone_plan()
    x, y, f = noeuds()[0]["l"] / 2, (haut + bas) / 2, float(q.get("ecart", 2))
    r0, r1 = (35, 35 * f) if f > 1 else (35 / f, 35)
    photo(f"{q['nom']}-0-avant")
    if q.get("depuis"):  # un des deux doigts posé sur un bouton
        n = d.trouver(q["depuis"])
        bx, by = n["x"] + n["l"] / 2, n["y"] + n["h"] / 2
        jouer([([(bx, by), (bx, by - 45)], 0, 1), ([(x - 60, y), (x - 60, y + 110)], 0, 1)], 1.2)
    else:
        jouer([([(x - r0, y), (x - r1, y)], 0, 1), ([(x + r0, y), (x + r1, y)], 0, 1)], 1.2)
    time.sleep(1.5)
    photo(f"{q['nom']}-1-apres")
    z = (haut, bas)
    e, _ = d.ecart(f"{d.SORTIE}/{q['nom']}-0-avant.png", f"{d.SORTIE}/{q['nom']}-1-apres.png", z)
    n = sum(1 for v in e.getdata() if v)
    return {"pixels_changes": n, "ok": n > 2000}


def ecrire(q):
    photo(f"{q['nom']}-0-clavier")
    adb("shell", "input", "text", q["texte"].replace(" ", "%s").replace("*", "\\*"))
    time.sleep(1)
    photo(f"{q['nom']}-1-ecrit")
    return {"clavier": "mInputShown=true" in adb("shell", "dumpsys input_method")}


def installer(q):
    """La mise à jour, comme le fait le store : par-dessus, les données gardées. « -d » : le banc porte un versionCode plus bas."""
    def fiche():
        t = adb("shell", "dumpsys", "package", d.APPLI)
        lire = lambda c: (re.findall(rf"{c}=(.*)", t) or ["?"])[0].split(" ")[0].strip()
        return f"{lire('versionName')} ({lire('versionCode')})", (re.findall(r"firstInstallTime=(.*)", t) or ["?"])[0].strip()
    (avant, ne), r = fiche(), subprocess.run(["adb", "install", "-r", "-d", "dessus.apk"], capture_output=True, text=True, timeout=300)
    if "Success" not in r.stdout:
        raise RuntimeError(f"installation refusée : {(r.stdout + r.stderr).strip()[:250]}")
    apres, ne2 = fiche()
    return {"avant": avant, "apres": apres, "memes_donnees": ne == ne2}


def reseau(q):
    coupe = q["etat"] == "coupe"
    adb("shell", "cmd", "connectivity", "airplane-mode", "enable" if coupe else "disable")
    # pas de ping : l'émulateur ne le laisse pas sortir. Une connexion, puis l'avis d'Android.
    fin = time.time() + 60
    while True:
        time.sleep(2)
        joint = "OUVERT" in adb("shell", "echo | nc -w 4 1.1.1.1 443 >/dev/null 2>&1 && echo OUVERT")
        if joint != coupe or time.time() > fin:
            avion = adb("shell", "settings get global airplane_mode_on").strip()
            return {"joint": joint, "avion": avion, "ok": avion == ("1" if coupe else "0")}


def lendemain(q):
    """Avance l'horloge du téléphone d'un jour."""
    adb("shell", "settings put global auto_time 0")
    adb("shell", f"date @{int(adb('shell', 'date +%s').strip()) + 86400}")
    adb("shell", "am broadcast -a android.intent.action.TIME_SET")
    return {"ok": True, "jour": adb("shell", "date +%F").strip()}


def heure(q):
    """Avance l'horloge de quelques heures : il fait jour ailleurs. ?avance=15"""
    adb("shell", "settings put global auto_time 0")
    adb("shell", f"date @{int(adb('shell', 'date +%s').strip()) + 3600 * int(q['avance'])}")
    adb("shell", "am broadcast -a android.intent.action.TIME_SET")
    return {"ok": True, "heure": adb("shell", "date").strip()}


def animations(q):
    """Rend au téléphone ses animations (coupées par le banc) : le reste du parcours les voit. ?echelle=1"""
    for r in ("window_animation_scale", "transition_animation_scale", "animator_duration_scale"):
        adb("shell", f"settings put global {r} {q.get('echelle', '1')}")
    return {"ok": True, "echelle": adb("shell", "settings get global animator_duration_scale").strip()}


def aveugle(q):
    """Sans rien demander à Maestro, qui attend sans fin un écran qui bouge : ?pas=o;a15;t336,212;g864,1080,216,1080,500;pNOM
    o rouvre l'appli, a attend (s), t touche, g glisse (points de l'écran, durée en ms), p photographie."""
    faits = []
    for m in q["pas"].split(";"):
        v = m[1:]
        if m[0] == "o":
            adb("shell", "am", "force-stop", d.APPLI)
            adb("shell", "monkey", "-p", d.APPLI, "-c", "android.intent.category.LAUNCHER", "1")
        elif m[0] == "a":
            time.sleep(float(v))
        elif m[0] == "t":
            adb("shell", "input", "tap", *v.split(","))
        elif m[0] == "g":
            adb("shell", "input", "swipe", *v.split(","))
        elif m[0] == "p":
            photo(v)
        faits.append(m)
    return {"ok": True, "faits": faits}


def images(q):
    """Ce qu'Android compte des images dessinées par l'appli : ?remise=oui avant, sans rien ensuite."""
    if q.get("remise") == "oui":
        adb("shell", "dumpsys", "gfxinfo", d.APPLI, "reset")
        return {"ok": True}
    t = adb("shell", "dumpsys", "gfxinfo", d.APPLI)
    open(f"{d.SORTIE}/{q['nom']}-gfxinfo.txt", "w").write(t)
    return {"ok": True, "lignes": [l.strip() for l in t.splitlines() if re.match(r"\s*(Total frames|Janky frames|\d+th percentile)", l)][:6]}


def fichier(chemin, neuf=None):
    """Lit un fichier de l'appli, ou le réécrit sur place (propriétaire et droits gardés). Appli fermée d'abord."""
    f = f"/data/data/{d.APPLI}/{chemin}"
    if neuf is None:
        adb("shell", "am", "force-stop", d.APPLI)
        time.sleep(1)
        return adb("exec-out", f"cat {f} 2>/dev/null", brut=True)
    with tempfile.NamedTemporaryFile() as t:
        t.write(neuf); t.flush()
        adb("push", t.name, "/data/local/tmp/memoire")
    dossier = os.path.dirname(f)
    adb("shell", f"cat /data/local/tmp/memoire > {f}; chown $(stat -c %u:%g {dossier}) {f}; chmod 600 {f}; restorecon {f}")


def deposer(q):
    with tempfile.NamedTemporaryFile("w", suffix=".txt") as t:
        t.write(d.TEXTE); t.flush()
        adb("push", t.name, "/sdcard/Download/potager-2026.txt")
    return {"scan": adb("shell", "content call --uri content://media --method scan_volume --arg external_primary")[:120]}


def plus(q):
    import sqlite3
    base = "databases/RKStorage"
    o = fichier(base)
    if not o.startswith(b"SQLite"):
        raise RuntimeError(f"mémoire introuvable : {o[:60]}")
    with tempfile.TemporaryDirectory() as t:
        open(f"{t}/b", "wb").write(o)
        for x in ("-wal", "-journal"):
            v = fichier(base + x)
            if v:
                open(f"{t}/b{x}", "wb").write(v)
        c = sqlite3.connect(f"{t}/b")
        avant = c.execute("select value from catalystLocalStorage where key='hortenia_premium_cache'").fetchone()
        c.execute("insert or replace into catalystLocalStorage values ('hortenia_premium_cache', ?)", (q.get("valeur", "true"),))
        if q.get("compte"):  # le compte aussi, comme après un achat (marquerPlusLocal)
            u = c.execute("select value from catalystLocalStorage where key='user'").fetchone()
            if u:
                j = json.loads(u[0]); j["isPremium"] = True
                c.execute("insert or replace into catalystLocalStorage values ('user', ?)", (json.dumps(j, ensure_ascii=False),))
                c.execute("insert or replace into catalystLocalStorage values ('hortenia_plus_accorde', ?)", (q.get("accorde", ""),)) if q.get("accorde") else None
        c.commit()
        c.execute("pragma wal_checkpoint(truncate)"); c.execute("pragma journal_mode=delete"); c.close()
        adb("shell", f"cd /data/data/{d.APPLI}/databases && rm -f RKStorage-wal RKStorage-shm RKStorage-journal")
        fichier(base, open(f"{t}/b", "rb").read())
    return {"avant": avant and avant[0]}


def interrupteurs(q):
    t, vals = d.drapeaux(fichier("files/.posthog-rn.json").decode(errors="replace"), q)
    fichier("files/.posthog-rn.json", t.encode())
    return {"poses": vals}


def autoriser(q):
    """Les notifications permises, appli ouverte ou non."""
    adb("shell", "pm", "grant", d.APPLI, "android.permission.POST_NOTIFICATIONS")
    adb("shell", "cmd", "appops", "set", d.APPLI, "POST_NOTIFICATION", "allow")
    return {"ok": True}


def sonner(q):
    """L'horloge avance jusqu'à la première alarme de l'appli : la notification part. L'appli ne doit pas être arrêtée de force."""
    a = adb("shell", "dumpsys", "alarm")
    l = sorted(int(m) for b in re.split(r"\n(?=\s+(?:RTC|ELAPSED))", a) if d.APPLI in b[:400] and "NOTIFICATION_EVENT" in b
               for m in re.findall(r"origWhen (\d{13})", b[:400]))
    if not l:
        raise RuntimeError("aucune alarme de l'appli")
    adb("shell", "settings put global auto_time 0")
    adb("shell", f"date @{l[0] // 1000 + 3605}")
    adb("shell", "am broadcast -a android.intent.action.TIME_SET")
    time.sleep(20)
    n = adb("shell", "dumpsys", "notification", "--noredact")
    titres = re.findall(rf"pkg={re.escape(d.APPLI)}[\s\S]{{0,4000}}?android\.title=\S+ \((.*?)\)\n", n)
    titre["dernier"] = re.sub(r"[^\w ]", ".", titres[0]) if titres else "aucune notification"
    return {"ok": bool(titres), "alarmes": len(l), "quand": time.strftime("%F %T", time.gmtime(l[0] // 1000)), "titres": titres[:5]}


def volet(q):
    adb("shell", "cmd", "statusbar", "expand-notifications" if q.get("ferme") != "oui" else "collapse")
    time.sleep(2)
    if q.get("nom"):
        photo(q["nom"])
    return {"ok": True}


def fermer(q):
    """mode=tache : l'appli retirée des applis récentes (comme balayée) ; mode=tuee : Android la ferme pour faire de la place, sa carte reste."""
    adb("shell", "input", "keyevent", "KEYCODE_HOME")
    time.sleep(3)
    liste = lambda: re.findall(r"Recent #\d+: Task\{\S+ #(\d+)[^\n]*" + re.escape(d.APPLI), adb("shell", "dumpsys", "activity", "recents"))
    avant = liste()
    if q["mode"] == "tache":
        for t in avant:
            adb("shell", "am", "stack", "remove", t)
    else:
        adb("shell", "am", "kill", d.APPLI)
    time.sleep(3)
    vivante = bool(adb("shell", "pidof", d.APPLI).strip())
    return {"ok": not vivante, "taches": [avant, liste()], "vivante": vivante}


titre = {}


def toucher(q):
    """Le rappel ouvert du doigt, dans le volet : la première notification de l'appli."""
    n = d.trouver("^" + titre["dernier"], 0)
    axe("tap", "-x", n["x"] + n["l"] / 2, "-y", n["y"] + n["h"] / 2)
    return {"touche": n["label"]}


def icone(q):
    """L'appli ouverte par son icône, dans la liste des applis du téléphone, comme une personne."""
    if not W:
        ecran()
    adb("shell", "input", "keyevent", "KEYCODE_HOME")
    time.sleep(2)
    for _ in range(3):
        l = [n for n in noeuds() if re.fullmatch(r"(Vernelia|Hortenia)(\s.*)?", n["label"]) and n["l"] > 10]
        if l:
            break
        adb("shell", "input", "swipe", W // 2, int(H * .85), W // 2, int(H * .2), 300)
        time.sleep(3)
    photo(f"{q['nom']}-icone")
    axe("tap", "-x", l[0]["x"] + l[0]["l"] / 2, "-y", l[0]["y"] + l[0]["h"] / 2)
    return {"ok": True, "lancement": l[0]["label"]}


def rappels(q):
    """Ce qu'expo-notifications garde pour plus tard, et les alarmes du système."""
    x = adb("shell", f"cat /data/data/{d.APPLI}/shared_prefs/expo.modules.notifications.SharedPreferencesNotificationsStore.xml")
    a = adb("shell", "dumpsys", "alarm")
    open(f"{d.SORTIE}/{q['nom']}-rappels.xml", "w").write(x)
    open(f"{d.SORTIE}/{q['nom']}-alarmes.txt", "w").write("\n".join(b for b in re.split(r"\n(?=\s+(?:RTC|ELAPSED))", a) if d.APPLI in b[:400]))
    return {"programmees": len(re.findall(r'<string name="request-', x)) or len(re.findall("<string ", x))}


def processus():
    p = adb("shell", "pidof", d.APPLI).strip().split()
    if not p:
        return "", 0, 0
    v = adb("shell", f"cat /proc/{p[0]}/stat").rsplit(")", 1)[-1].split()
    return p[0], (int(v[11]) + int(v[12])) / 100 if len(v) > 12 else 0, 0


def ouvrir():
    adb("shell", "am", "force-stop", d.APPLI)
    time.sleep(2)
    t = time.time()
    adb("shell", "monkey", "-p", d.APPLI, "-c", "android.intent.category.LAUNCHER", "1")
    return t


def mesure(q):
    r = mesure_ios(q)
    t = adb("shell", "dumpsys", "meminfo", d.APPLI)
    open(f"{d.SORTIE}/{q['nom']}-memoire.txt", "w").write(t)
    for nom, motif in (("memoire_mo", r"TOTAL PSS:\s+(\d+)"), ("dessin_mo", r"Graphics:\s+(\d+)"), ("natif_mo", r"Native Heap:\s+(\d+)")):
        m = re.search(motif, t)
        r[nom] = int(m[1]) // 1024 if m else None
    return r


def calme(q):
    return animations({"echelle": "0" if q.get("oui", "1") == "1" else "1"})


def taille(q):
    """Un écran de moins de pixels, plus facile à peindre pour l'émulateur : ?taille=540x1200&densite=240"""
    adb("shell", f"wm size {q['taille']}; wm density {q['densite']}")
    time.sleep(4)
    ecran()
    return {"ok": True, "ecran": [W, H, K]}


def clavier(q):
    """Un clavier branché : Tab jusqu'au décor (ou n fois), puis la barre d'espace, comme une personne qui n'utilise pas ses doigts."""
    if not W:
        ecran()
    vus = []
    for _ in range(int(q.get("n", 30))):
        adb("shell", "input", "keyevent", "61")
        time.sleep(.6)
        m = next((n for n in re.findall(r'<node[^>]*focused="true"[^>]*>', hierarchie()) if "inputmethod" not in n), None)
        m = [m] if m else None
        if not m:  # le décor se cache des lecteurs d'écran : le clavier peut s'y arrêter sans qu'il se lise
            vus.append("rien")
            photo(f"{q['nom']}-rien-{len(vus)}")
            adb("shell", "input", "keyevent", "62")
            time.sleep(3)
            if not re.search(f'package="{d.APPLI}"[^>]*content-desc="[^"]', hierarchie()) and "Voir le plan" not in hierarchie():
                photo(f"{q['nom']}-vide")
                return {"ok": True, "vide": True, "vus": vus}
            continue
        b = [int(v) for v in re.search(r'bounds="\[(-?\d+),(-?\d+)\]\[(-?\d+),(-?\d+)\]"', m[0]).groups()]
        vus.append([re.search(r'content-desc="([^"]*)"', m[0])[1][:40], b])
        if b[3] - b[1] > 500 and b[2] - b[0] > 900:
            photo(f"{q['nom']}-decor")
            adb("shell", "input", "keyevent", "62")
            time.sleep(4)
            photo(f"{q['nom']}-espace")
            return {"ok": True, "decor": True, "vus": vus}
    photo(f"{q['nom']}-fin")
    return {"ok": True, "decor": False, "vus": vus}


def touches(q):
    """Un clavier manié au hasard (?n=120&graine=1) : Tab, flèches, Entrée, Espace. La page se vide-t-elle ?"""
    import random
    alea, vus = random.Random(int(q.get("graine", 1))), []
    noms = {61: "Tab", 19: "haut", 20: "bas", 21: "gauche", 22: "droite", 66: "Entrée", 62: "Espace"}
    for i in range(int(q.get("n", 120))):
        k = alea.choice([61, 61, 61, 19, 20, 20, 21, 22, 66, 62])
        adb("shell", "input", "keyevent", str(k))
        vus.append(noms[k])
        if k in (62, 66):
            time.sleep(1.5)
            x = hierarchie()
            app = [n for n in re.findall(r"<node[^>]*>", x) if re.search(r'(text|content-desc)="[^"]+"', n) and "systemui" not in n and "inputmethod" not in n]
            if len(app) < 2:
                time.sleep(4)
                if len(re.findall(r'(?:text|content-desc)="[^"]+"', hierarchie())) < 12:
                    photo(f"{q['nom']}-vide")
                    return {"ok": True, "vide": True, "vus": vus}
        if i % 20 == 19:
            photo(f"{q['nom']}-{i + 1}")
        if i % 40 == 39:
            ouvrir()
            time.sleep(12)
    return {"ok": True, "vide": False, "vus": vus}


def retours(q):
    """Le bouton retour, ?n=2 fois à ?ecart=1.2 s ; dit quelle appli est devant ensuite."""
    for i in range(int(q.get("n", 2))):
        if i:
            time.sleep(float(q.get("ecart", 1.2)))
        adb("shell", "input", "keyevent", "4")
    time.sleep(2)
    devant = re.search(r"mCurrentFocus=.*", adb("shell", "dumpsys", "window") or "")
    devant = devant[0] if devant else ""
    return {"ok": True, "dans_appli": d.APPLI in devant, "devant": devant[:160]}


d.photo, d.noeuds, d.brut, d.tracer, d.axe = photo, noeuds, brut, tracer, axe
d.camera, d.vif = camera, vif
mesure_ios, d.processus, d.ouvrir = d.mesure, processus, ouvrir
d.ROUTES.update({"/deposer": deposer, "/mesure": mesure, "/calme": calme, "/taille": taille, "/clavier": clavier, "/touches": touches, "/retours": retours})
d.ROUTES.update({"/plus": plus, "/interrupteurs": interrupteurs, "/autoriser": autoriser, "/sonner": sonner, "/volet": volet, "/fermer": fermer, "/toucher": toucher, "/icone": icone, "/dessin": dessin, "/pince": pince, "/ecrire": ecrire, "/installer": installer, "/reseau": reseau, "/rappels": rappels, "/lendemain": lendemain, "/heure": heure, "/animations": animations, "/aveugle": aveugle, "/images": images})

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), d.Doigt).serve_forever()
