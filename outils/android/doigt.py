#!/usr/bin/env python3
"""Le doigt du banc sur l'émulateur Android : mêmes demandes que outils/ios/doigt.py,
jouées en événements bruts de l'écran tactile (plusieurs doigts possibles). L'écran
est lu par le pilote de Maestro : `uiautomator dump` lui prendrait la main.

En plus : /dessin?…&pouce=oui (posé au bord avant le tour) ou &paume=oui (posée pendant),
/pince?ecart=2&nom=X (deux doigts au milieu du plan), /ecrire?texte=X (clavier du téléphone).

Les vraies notifications (serveur, Google, téléphone) : /autoriser (la permission, sans la
fenêtre du système), /banc?args=imposer T10=B (outils/site_tests.py), /pousser?args=rappel_jour geste=un version=B,
/volet?nom=X&attendre=90 (celle qui vient d'arriver : son titre, ses boutons, qui l'a posée),
/tuer (l'appli fermée par le système, comme après une nuit), /ranger (le volet refermé),
/journal (ce que le téléphone a noté sur l'appli), /degeler (Android ne la fige plus).

Celles que l'appli a confiées au téléphone pour plus tard (les rappels de Vera) : /prevues
(leurs heures), /avancer (l'horloge passe juste après la prochaine, qui part aussitôt)."""
import json, os, re, struct, subprocess, sys, tempfile, time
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


APPLI = "com.hortenia.app"
connues = set()


def notifications():
    """Celles de l'appli, dans l'ordre du volet. `posee_par` : l'appli, ou Google
    (com.google.android.gms) quand il l'affiche à sa place sans la réveiller."""
    out = {}
    for bloc in re.split(r"\n(?= *NotificationRecord\()", adb("shell", "dumpsys", "notification", "--noredact"))[1:]:
        if f"pkg={APPLI} " not in bloc.split("\n", 1)[0]:
            continue
        lu = lambda motif: (re.search(motif, bloc) or [None, None])[1]
        n = {"cle": lu(r"\bkey=(\S+)"), "titre": lu(r"android\.title=\w+ \((.*)\)"), "texte": lu(r"android\.text=\w+ \((.*)\)"),
             "boutons": re.findall(r'\[\d+\] "(.*?)" ->', bloc), "canal": lu(r"channel=(\S+)"), "posee_par": lu(r"opPkg=(\S+)")}
        if n["cle"] and n["titre"]:
            out.setdefault(n["cle"], n)
    return list(out.values())


def autoriser(q):
    adb("shell", "pm", "grant", APPLI, "android.permission.POST_NOTIFICATIONS")
    t = adb("shell", "dumpsys", "package", APPLI)
    return {"ok": bool(re.search(r"POST_NOTIFICATIONS: granted=true", t))}


def banc(q):
    r = subprocess.run([sys.executable, "outils/site_tests.py", *q["args"].split()], capture_output=True, text=True, timeout=120,
                       env={k: v for k, v in os.environ.items() if k != "UDID"})  # UDID le ferait chercher un iPhone
    with open(f"{d.SORTIE}/{q['nom']}-banc.txt", "a") as f:
        f.write(f"$ {q['args']}\n{r.stdout}{r.stderr}\n")
    try:
        rep = json.loads(r.stdout)
    except ValueError:
        return {"ok": False, "erreur": (r.stderr or r.stdout).strip()[-300:]}
    return {"ok": r.returncode == 0 and rep.get("ok") is not False, "reponse": rep}


def pousser(q):
    connues.clear()
    connues.update(n["cle"] for n in notifications())
    return banc({**q, "args": f"envoyer {q['args']}"})


def volet(q):
    fin = time.time() + float(q.get("attendre", 0))
    while True:
        toutes = notifications()
        neuves = [n for n in toutes if n["cle"] not in connues]
        if neuves or time.time() > fin:
            break
        time.sleep(2)
    adb("shell", "cmd", "statusbar", "expand-notifications")
    time.sleep(2.5)
    photo(f"{q['nom']}-volet")
    return {"ok": bool(neuves) or not q.get("attendre"), "neuves": neuves, "en_tout": len(toutes), "appli_en_vie": bool(adb("shell", "pidof", APPLI).strip()), **(neuves[0] if neuves else {})}


def ranger(q):
    adb("shell", "cmd", "statusbar", "collapse")
    time.sleep(1)
    return {}


def tuer(q):
    """« am kill » ne ferme qu'une appli déjà en arrière-plan ; « force-stop » la
    couperait aussi des notifications, ce que le système ne fait jamais seul."""
    for _ in range(20):
        adb("shell", "am", "kill", APPLI)
        time.sleep(1.5)
        if not adb("shell", "pidof", APPLI).strip():
            return {"ok": True}
    return {"ok": False, "erreur": "l'appli reste en vie"}


debut_journal = "01-01 00:00:00.000"


def journal(q):
    """Ce que le téléphone a noté depuis « depuis=1 » sur l'appli : ses propres
    lignes, et ce que le système lui fait (lancée, figée, fermée). Sans jamais
    vider son journal : le banc y lit le numéro de l'appareil."""
    global debut_journal
    if q.get("depuis"):
        debut_journal = adb("shell", "date", "+'%m-%d %H:%M:%S.000'").strip()
        return {"depuis": debut_journal}
    brut_ = adb("logcat", "-b", "main,system,crash,events", "-d", "-v", "threadtime", "-t", debut_journal)  # adb protège lui-même les mots de logcat
    pids = set(re.findall(rf"Start proc (\d+):{re.escape(APPLI)}", brut_)) | set(adb("shell", "pidof", APPLI).split())
    lignes = [x for x in brut_.splitlines() if APPLI in x or (x.split() + [""] * 3)[2] in pids]
    with open(f"{d.SORTIE}/{q['nom']}-telephone.txt", "w") as f:
        f.write("\n".join(lignes) + "\n")
    return {"lignes": len(lignes), "figee": [x.strip()[:160] for x in lignes if re.search(r"freez|froze", x, re.I)][-6:]}


def degeler(q):
    """Dix secondes après son dernier travail, Android 14 et plus fige une appli
    en arrière-plan. Ici, plus jamais, pour savoir si c'est lui qui l'arrête."""
    return {"reponse": adb("shell", "am", "unfreeze", "--sticky", APPLI).strip()[-200:]}


def prevues(q=None):
    vues = {int(w) // 1000 for w, tag in re.findall(rf"Alarm\{{\w+ type \d origWhen (\d+) whenElapsed -?\d+ {re.escape(APPLI)}\}}\s+tag=(\S+)",
                                                   adb("shell", "dumpsys", "alarm")) if "expo.modules.notifications" in tag}
    return {"quand": sorted(vues), "prevues": [adb("shell", "date", "-d", f"@{s}", "+%d/%m_%H:%M").strip() for s in sorted(vues)]}


def avancer(q):
    p = prevues()
    if not p["quand"]:
        return {"ok": False, "erreur": "aucune notification prévue sur le téléphone"}
    connues.clear()
    connues.update(n["cle"] for n in notifications())
    adb("shell", "settings", "put", "global", "auto_time", "0")
    adb("shell", "date", f"@{p['quand'][0] + 60 * int(q.get('minutes', 30))}")
    return {"prevues": p["prevues"], "maintenant": adb("shell", "date", "+%d/%m_%H:%M").strip()}


d.photo, d.noeuds, d.brut, d.tracer, d.axe = photo, noeuds, brut, tracer, axe
d.ROUTES.update({"/dessin": dessin, "/pince": pince, "/ecrire": ecrire, "/autoriser": autoriser, "/banc": banc,
                 "/pousser": pousser, "/volet": volet, "/ranger": ranger, "/tuer": tuer, "/journal": journal, "/degeler": degeler,
                 "/prevues": prevues, "/avancer": avancer})

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), d.Doigt).serve_forever()
