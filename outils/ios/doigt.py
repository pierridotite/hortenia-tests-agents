#!/usr/bin/env python3
"""Le doigt du banc : gestes que Maestro ne sait pas faire (un tour dessiné
sans lever le doigt, un coin tiré avec une capture en plein geste), joués par
AXe sur le simulateur. Petit serveur local ; un parcours Maestro l'appelle par
`runScript` (maestro/js/doigt.js).

  /dessin?forme=tour|petit|cinq|equerre|ouvert|court&nom=X   sur la photo « Photo de votre jardin… »
  /tirer?label=REGEX&i=0&dx=40&dy=-30&nom=X            un élément nommé, tiré de dx, dy points
  /poser?label=REGEX&nom=X                             touche un bouton, repère ce qui a changé sur le plan
  /presser?label=REGEX&puis=REGEX&nom=X                touche un bouton, puis un autre aussitôt
  /glisser?dx=40&dy=30&nom=X                           tire ce que /poser a repéré
  /memes?a=X&b=Y                                       deux captures : part de pixels différents sur le plan
  /couper                                              le serveur de l'appli injoignable jusqu'à la fin
  /installer                                           la mise à jour par-dessus, sans désinstaller (dessus/ ou dessus.apk)
  /deposer                                             un petit fichier « potager-2026.txt » dans les fichiers du téléphone
  /reseau?etat=coupe|rendu                             le serveur de l'appli injoignable, puis rendu (Android : mode avion)
  /rappels?nom=X                                       les notifications programmées sur ce téléphone, rangées dans X-rappels
  /trembler?label=REGEX&i=0&dx=3&dy=-2&nom=X           un doigt qui appuie et bouge de quelques points, comme un vrai
  /auplan                                              revenir à la page du plan, vue du dessus
  /coin?dx=30&dy=20&nom=X                              le coin de l'élément posé par /poser
  /plus                                                appli fermée : ce téléphone croit avoir lu « Plus » (cache local, aucun achat ; le réseau doit rester coupé)
  /interrupteurs?ma_plante=true&…                      appli fermée : interrupteurs de l'appli posés dans la mémoire locale de PostHog (qui reste coupé)
  /etat?nom=X                                          les textes de l'écran, écrits dans X.json
  /filmer?pas=t:REGEX;g:.85,.44,.15,.44,300;a:2&nom=X  un vrai film (X.mp4) pendant des gestes à la suite

Captures : resultats/doigt/X-*.png. Réponse JSON, « ok » vrai ou faux."""
import glob, json, math, os, re, shutil, socket, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

UDID = os.environ["UDID"]
SORTIE = "resultats/doigt"
APPLI = "com.hortenia.app"
os.makedirs(SORTIE, exist_ok=True)
repere = {}


def axe(*a, delai=60):
    # Machine chargée : AXe refuse parfois un geste sans rien envoyer, on le rejoue
    for essai in range(6):
        r = subprocess.run(["axe", *map(str, a), "--udid", UDID], capture_output=True, text=True, timeout=delai)
        if r.returncode == 0 or "No input was sent" not in r.stderr + r.stdout:
            break
        with open(f"{SORTIE}/refus.txt", "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {a[0]} essai {essai + 1} : {(r.stderr + r.stdout).strip()}\n")
        time.sleep(2 + essai)
    if r.returncode:
        raise RuntimeError(f"axe {a[0]} : {(r.stderr or r.stdout).strip()[:160]} | {' '.join(map(str, a))[:120]}")
    return r.stdout


def photo(nom):
    f = f"{SORTIE}/{nom}.png"
    subprocess.run(["xcrun", "simctl", "io", UDID, "screenshot", f], capture_output=True, timeout=30)
    return f


def noeuds():
    out = []

    def lire(n):
        f = n.get("frame") or {}
        out.append({"label": n.get("AXLabel") or "", "valeur": n.get("AXValue") or "", "x": f.get("x", 0), "y": f.get("y", 0),
                    "l": f.get("width", 0), "h": f.get("height", 0)})
        for c in n.get("children") or []:
            lire(c)
    for n in json.loads(axe("describe-ui")):
        lire(n)
    return out


def trouver(motif, i=0, attendre=12):
    fin = time.time() + attendre
    while True:
        l = [n for n in noeuds() if re.search(motif, n["label"]) and n["l"] > 0]
        if len(l) > i:
            return l[i]
        if time.time() > fin:
            raise RuntimeError(f"introuvable : {motif}")
        time.sleep(1)


def brut(nom):
    """L'écran lu par AXe, tel quel, pour comprendre un geste raté."""
    try:
        open(f"{SORTIE}/{nom}-ecran.json", "w").write(axe("describe-ui"))
    except Exception:
        pass


def segments(coins, par_cote=9, tremble=0.006):  # en part de la photo
    """Des côtés à main levée : un léger tremblement, jamais une ligne parfaite."""
    pts, n = [], 0
    for a, b in zip(coins, coins[1:]):
        for k in range(par_cote):
            t = k / par_cote
            n += 1
            pts.append((a[0] + (b[0] - a[0]) * t + tremble * math.sin(n * 1.7), a[1] + (b[1] - a[1]) * t + tremble * math.cos(n * 2.3)))
    pts.append(coins[-1])
    return pts


FORMES = {
    "petit": [(.68, .76), (.92, .76), (.92, .92), (.68, .92), (.68, .775)],
    "petit2": [(.68, .08), (.92, .08), (.92, .24), (.68, .24), (.68, .095)],
    "tour": [(.24, .28), (.76, .25), (.78, .70), (.25, .72), (.245, .30)],
    "cinq": [(.22, .40), (.50, .20), (.80, .38), (.72, .75), (.28, .74), (.225, .42)],
    "equerre": [(.22, .24), (.78, .24), (.78, .48), (.52, .48), (.52, .76), (.22, .76), (.22, .26)],
    "ouvert": [(.24, .28), (.76, .25), (.78, .70)],
    "court": [(.45, .45), (.52, .47)],
}


def tracer(pts, duree):
    """`axe draw` si cette version l'a, sinon des appuis successifs."""
    # jamais hors de l'écran : « -1.4 » était lu comme une option
    p = [f"{round(max(x, 1), 1)},{round(max(y, 1), 1)}" for x, y in pts]
    if subprocess.run(["axe", "draw", "--help"], capture_output=True).returncode == 0:
        axe("draw", *p, "--duration", duree, "--verbose", delai=duree + 40)
        return "draw"
    for x, y in pts:
        axe("touch", "-x", round(x), "-y", round(y), "--down")
    axe("touch", "-x", round(pts[-1][0]), "-y", round(pts[-1][1]), "--up")
    return "touch"


def pendant(pts, duree, nom, vues=2):
    """Le geste, avec des captures avant, pendant et juste après. Peu pendant :
    elles ralentissent l'écran, et AXe lâche dès qu'il a plus d'une seconde de retard."""
    photo(f"{nom}-0-avant")
    erreur, moyen = [], []

    def jouer():
        try:
            moyen.append(tracer(pts, duree))
        except Exception as e:
            erreur.append(str(e))
    f = threading.Thread(target=jouer)
    f.start()
    n = 0
    while f.is_alive() and n < vues:
        time.sleep(2.2)
        if f.is_alive():
            n += 1
            photo(f"{nom}-1-pendant-{n}")
    f.join()
    photo(f"{nom}-2-lache")
    time.sleep(1.6)
    photo(f"{nom}-3-apres")
    if erreur:
        raise RuntimeError(erreur[0])
    return moyen[0]


# « Votre jardin fait 44 m² », et pour un morceau « Cette partie fait… », « Partie 2 : 44 m² », « Verger : 44 m² » (159)
DESSINE = re.compile(r"^(Votre.(jardin|serre).fait|Cette.partie.fait|\S.*\s:\s\d.*m²$)")


def dessin(q):
    trouver("^Photo de votre jardin", attendre=20)
    time.sleep(1.5)
    brut(q["nom"])
    # Le cadre donné par AXe pour la photo est parfois vide ou hors de l'écran :
    # on garde le plus grand, sinon la place relevée par Maestro.
    ecran = (noeuds()[0]["l"], noeuds()[0]["h"])
    l = [n for n in noeuds() if n["label"].startswith("Photo de votre jardin") and n["x"] >= 0 and n["y"] > 60 and n["h"] > 150]
    z = max(l, key=lambda n: n["l"] * n["h"]) if l else {"x": 0, "l": ecran[0], "secours": True,
        **({"y": 172, "h": 365} if ecran[1] < 700 else {"y": 211, "h": 511})}
    pts = [(z["x"] + x * z["l"], z["y"] + y * z["h"]) for x, y in segments(FORMES[q["forme"]])]
    refuse = q["forme"] in ("court", "ouvert")
    for essai in range(5):
        try:
            m = pendant(pts, 1 if q["forme"] == "court" else 3, q["nom"], vues=1 if essai < 2 else 0)
        except RuntimeError as e:  # coupé en route : l'appli refuse un bout de trait, on refait
            m = str(e)[:120]
        if any(DESSINE.search(n["label"]) for n in noeuds()) or (refuse and m == "draw"):
            return {"moyen": m, "points": len(pts), "essais": essai + 1, "zone": z}
        time.sleep(3)
    raise RuntimeError(f"tour raté cinq fois : {m}")


def elastique(q):
    """/elastique?dx=300&y=0.45&nom=X : un doigt parti du bord gauche (dx > 0) ou droit (dx < 0) tire et reste posé, photo pendant."""
    e = noeuds()[0]
    dx = float(q["dx"]); x = 30 if dx > 0 else e["l"] - 30; y = e["h"] * float(q.get("y", .45))
    if "dy" in q:
        x, y, dx, dy = e["l"] / 2, e["h"] * float(q["y"]), 0, float(q["dy"])
    else:
        dy = 0
    # un film, pas des captures : sur un Mac chargé elles passent avant ou après le geste
    pts = [(x + dx * k / 14, y + dy * k / 14) for k in range(15)] + [(x + dx + .6, y + dy + .6), (x + dx, y + dy)]  # AXe refuse deux points égaux de suite
    film = subprocess.Popen(["xcrun", "simctl", "io", UDID, "recordVideo", "--codec=h264", "--force", f"{SORTIE}/{q['nom']}.mp4"],
                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(4)
    try:
        for essai in range(3):
            try:
                return {"moyen": tracer(pts, 3), "essai": essai}
            except Exception as e:
                if essai == 2:
                    return {"ok": False, "erreur": str(e)[:300]}
                time.sleep(4)
    finally:
        time.sleep(2)
        film.send_signal(2)
        try:
            film.wait(20)
        except subprocess.TimeoutExpired:
            film.kill()


def camera(f):
    """Un vrai film de l'écran ; rend de quoi l'arrêter."""
    p = subprocess.Popen(["xcrun", "simctl", "io", UDID, "recordVideo", "--codec=h264", "--force", f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(4)

    def arret():
        time.sleep(1)
        p.send_signal(2)
        try:
            p.wait(30)
        except subprocess.TimeoutExpired:
            p.kill()
    return arret


vif = None  # sur Android : le même geste, à l'heure juste (android/doigt.py)


def filmer(q):
    """/filmer?nom=X&pas=t:REGEX;g:.85,.44,.15,.44,300;a:2 : un film pendant des gestes, pour voir un mouvement.
    t touche un nom (REGEX@1 : le deuxième), g glisse (parts de l'écran, durée en ms), p touche un point (parts de l'écran), a attend (s)."""
    e = noeuds()[0]
    fin, t0, faits = camera(f"{SORTIE}/{q['nom']}.mp4"), time.time(), []
    try:
        for m in q["pas"].split(";"):
            v, quand = m[2:], round(time.time() - t0, 2)
            try:
                if m[0] == "a":
                    time.sleep(float(v))
                elif m[0] == "p":
                    x, y = map(float, v.split(","))
                    axe("tap", "-x", round(x * e["l"]), "-y", round(y * e["h"]))
                elif m[0] == "g":
                    x0, y0, x1, y1, ms = map(float, v.split(","))
                    n = max(4, round(ms / 30))
                    m += " " + str((vif or tracer)([((x0 + (x1 - x0) * k / n) * e["l"], (y0 + (y1 - y0) * k / n) * e["h"]) for k in range(n + 1)], ms / 1000))
                elif m[0] == "t":
                    motif, _, i = v.partition("@")
                    n = trouver(motif, int(i or 0), 8)
                    quand = round(time.time() - t0, 2)
                    axe("tap", "-x", n["x"] + n["l"] / 2, "-y", n["y"] + n["h"] / 2)
                faits.append([quand, m])
            except Exception as x:
                faits.append([quand, m, f"{x}"[:160]])
    finally:
        fin()
    return {"faits": faits, "ok": all(len(l) == 2 for l in faits)}


def tirer(q):
    n = trouver(q["label"], int(q.get("i", 0)))
    brut(q["nom"])
    x, y = n["x"] + n["l"] / 2, n["y"] + n["h"] / 2
    if q.get("milieu") == "oui":  # la carte n'a pas de nom : on part du milieu de l'écran
        e = noeuds()[0]
        x, y = e["x"] + e["l"] / 2, e["y"] + e["h"] / 2
    if y < 60 or x < 0:
        raise RuntimeError(f"cadre hors de l'écran : {n}")
    dx, dy = float(q["dx"]), float(q["dy"])
    pts = [(x + dx * k / 14, y + dy * k / 14) for k in range(15)]
    r = {"depuis": [x, y], "de": f"{round(x)},{round(y)}", "vers": f"{round(x + dx)},{round(y + dy)}"}
    try:
        return {**r, "moyen": pendant(pts, 4, q["nom"])}
    except RuntimeError as e:  # le parcours le fera avec le doigt de Maestro
        return {**r, "ok": False, "erreur": str(e)[:300]}


def trembler(q):
    """Un appui de doigt : jamais tout à fait immobile, il part, revient à moitié et se lève."""
    n = trouver(q["label"], int(q.get("i", 0)))
    x, y, dx, dy = n["x"] + n["l"] / 2, n["y"] + n["h"] / 2, float(q["dx"]), float(q["dy"])
    pts = [(x + dx * f, y + dy * f) for f in (0, .35, .8, 1, .7)]
    for essai in range(5):  # AXe refuse parfois un geste quand le Mac est chargé, et ne trace pas un point immobile
        try:
            m = tracer(pts, float(q.get("duree", 0.16))) if dx or dy else (axe("tap", "-x", x, "-y", y), "tap")[1]
            break
        except RuntimeError as e:
            if "refused" not in str(e) or essai == 4:
                raise
            time.sleep(4)
    time.sleep(2.2)
    if q.get("nom"):
        photo(q["nom"])
    l = [v["label"] for v in noeuds() if v["label"]]
    r = {"bouton": n["label"], "de": [round(x), round(y)], "moyen": m, "textes": l[:30]}
    return {**r, "ok": any(re.search(q["attendu"], v) for v in l)} if q.get("attendu") else r


def deux_touchers(x, y, ecart):
    """Deux appuis au même endroit, comme un double clic ; écart en secondes, 0 : un seul.
    Une seule commande AXe pour les deux : deux AXe à la fois se refusent l'un l'autre."""
    a = f"tap -x {round(x)} -y {round(y)}"
    if not ecart:
        axe("tap", "-x", round(x), "-y", round(y))
        return ["un"]
    try:
        t = time.time()
        d = axe("batch", "--step", a, "--step", f"sleep {ecart:.2f}", "--step", a, "--verbose")
        return ["suite", round(time.time() - t, 2), d.strip()[-300:]]
    except RuntimeError as e:
        aide = subprocess.run(["axe", "batch", "--help"], capture_output=True, text=True)
        with open(f"{SORTIE}/axe-batch.txt", "w") as f:
            f.write(str(e) + "\n" + aide.stdout + aide.stderr)
        raise


def double(q):
    """/double?label=REGEX&i=0&ecart=170&nom=X : deux touchers, puis l'écran 0,5 s et 2,5 s après (ecart=0 : un toucher)."""
    n = trouver(q["label"], int(q.get("i", 0)))
    x, y = n["x"] + n["l"] * float(q.get("px", .5)), n["y"] + n["h"] * float(q.get("py", .5))
    codes = sys.modules[__name__].deux_touchers(x, y, float(q.get("ecart", 170)) / 1000)
    r = {"bouton": n["label"], "de": [round(x), round(y)], "codes": codes}
    for k, s in ((1, .3), (2, float(q.get("puis", 2)))):
        time.sleep(s)
        photo(f"{q['nom']}-{k}")
    l = [v["label"] for v in noeuds() if v["label"]]
    r["textes"] = l[:30]
    return {**r, "ok": any(re.search(q["attendu"], v) for v in l)} if q.get("attendu") else r


def film(q):
    """/film?n=8&pas=700&nom=X : des photos à la suite, pour voir ce qui passe."""
    t0 = time.time()
    for k in range(int(q.get("n", 8))):
        photo(f"{q['nom']}-{k}")
        time.sleep(max(0, (k + 1) * float(q.get("pas", 700)) / 1000 - (time.time() - t0)))
    return {"duree": round(time.time() - t0, 1)}


def auplan(q):
    """Revenir à la page du plan, vue du dessus, d'où qu'on soit : « Plan », « Fermer », puis retour."""
    pas = []
    for _ in range(8):
        l = [n for n in noeuds() if n["label"] and n["l"] > 4]
        noms = [n["label"] for n in l]
        if "Autres actions" in noms and "3D" in noms:
            return {"pas": pas}
        n = next((n for m in (r"^(Fermer|Continuer avec la version gratuite|Non merci|Plus tard)$", "^Plan$|^Voir le plan de mon jardin$", "^Annuler$", "^(Retour|Back)$") for n in l if re.search(m, n["label"])), None)
        if n:
            pas.append(n["label"]); axe("tap", "-x", n["x"] + n["l"] / 2, "-y", n["y"] + n["h"] / 2)
        else:
            pas.append("retour"); retour()
        time.sleep(2.5)
    raise RuntimeError(f"le plan ne revient pas : {pas} {noms[:15]}")


def retour():
    axe("swipe", "--start-x", 2, "--start-y", 400, "--end-x", 300, "--end-y", 400, "--duration", 0.3)


def coin(q):
    """Le coin de l'élément posé (rond blanc), tiré : l'élément grandit."""
    if not repere:
        raise RuntimeError("rien de repéré : /poser d'abord")
    x, y, dx, dy = repere["x"] + repere["l"] / 2 - 2, repere["y"] + repere["h"] / 2 - 2, float(q["dx"]), float(q["dy"])
    m = pendant([(x + dx * k / 14, y + dy * k / 14) for k in range(15)], 2.5, q["nom"])
    d, _ = ecart(f"{SORTIE}/{q['nom']}-0-avant.png", f"{SORTIE}/{q['nom']}-3-apres.png", zone_plan())
    n = sum(1 for v in d.getdata() if v)
    return {"moyen": m, "depuis": [x, y], "pixels_changes": n, "ok": n > 60}


def memoire():
    d = subprocess.run(["xcrun", "simctl", "get_app_container", UDID, APPLI, "data"], capture_output=True, text=True).stdout.strip()
    subprocess.run(["xcrun", "simctl", "terminate", UDID, APPLI], capture_output=True)
    time.sleep(1)
    return d


def plus(q):
    l = glob.glob(f"{memoire()}/Library/Application Support/{APPLI}/RCTAsyncLocalStorage_V1/manifest.json")
    m = json.load(open(l[0]))
    avant = m.get("hortenia_premium_cache")
    m["hortenia_premium_cache"] = q.get("valeur", "true")
    json.dump(m, open(l[0], "w"))
    return {"avant": avant}


def drapeaux(texte, q):
    """La mémoire locale de PostHog avec ces interrupteurs ; un PostHog injoignable garde ce qu'elle contient."""
    m = json.loads(texte) if texte.strip() else {"version": "v1", "content": {}}
    vals = {k: json.loads(v) if v in ("true", "false") or v.isdigit() else v for k, v in q.items() if k != "nom"}
    m["content"]["feature_flag_details"] = {"flags": {"app_interrupteurs": {"key": "app_interrupteurs", "enabled": True,
        "metadata": {"id": 1, "version": 1, "payload": json.dumps(vals)}}}}
    return json.dumps(m), vals


def interrupteurs(q):
    f = f"{memoire()}/Documents/.posthog-rn.json"
    t, vals = drapeaux(open(f).read() if os.path.exists(f) else "", q)
    open(f, "w").write(t)
    return {"poses": vals}


def zone_plan():
    """Entre les pastilles « Plan / 3D » et la palette du bas."""
    l = noeuds()
    haut = max([n["y"] + n["h"] for n in l if re.search(r"(Contour|3D|Taille)$", n["label"])] or [170])
    bas = min([n["y"] for n in l if re.search(r"^Plantes$|^Ajouter une plante", n["label"]) and n["y"] > haut + 100] or [560])
    return haut + 34, bas - 75  # sans la ligne qui nomme l'élément choisi ; sous « Annuler », qui paraît au premier geste


def ecart(a, b, zone=None):
    from PIL import Image, ImageChops
    A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    k = A.width / noeuds()[0]["l"]  # l'appli : la largeur de l'écran
    if zone:
        c = (0, int(zone[0] * k), A.width, int(zone[1] * k))
        A, B = A.crop(c), B.crop(c)
    d = ImageChops.difference(A, B).convert("L").point(lambda v: 255 if v > 40 else 0)
    return d, k


def centre(d, k, haut):
    """L'endroit où ce qui a changé est le plus dense : ce qu'on vient de poser,
    pas le milieu de tous les pixels qui ont bougé (il tombait à 100 points du bac)."""
    import numpy as np
    from PIL import ImageFilter
    M = np.asarray(d) > 0
    if M.sum() < 60:
        return None
    r = int(9 * k)
    f = np.asarray(d.filter(ImageFilter.BoxBlur(r))).astype(int)
    y, x = np.unravel_index(f.argmax(), f.shape)
    # Le cadre entier de l'élément, pas son coin : le rond blanc des mesures, plus
    # dense que le reste, attirait le doigt, qui agrandissait au lieu de déplacer.
    from PIL import ImageDraw
    g = d.filter(ImageFilter.MaxFilter(2 * max(1, int(1.5 * k)) + 1)).point(lambda v: 255 if v else 0)
    G = np.asarray(g) > 0
    if not G[y, x]:
        ys, xs = np.nonzero(G)
        i = ((ys - y) ** 2 + (xs - x) ** 2).argmin()
        y, x = ys[i], xs[i]
    ImageDraw.floodfill(g, (int(x), int(y)), 128)
    ys, xs = np.nonzero(np.asarray(g) == 128)
    return {"x": float((xs.min() + xs.max()) / 2 / k), "y": float((ys.min() + ys.max()) / 2 / k + haut),
            "l": float((xs.max() - xs.min()) / k), "h": float((ys.max() - ys.min()) / k)}


def poser(q):
    zone = zone_plan()
    n = trouver(q["label"], int(q.get("i", 0)))
    a = photo(f"{q['nom']}-0-avant")
    x, y = n["x"] + n["l"] / 2, n["y"] + n["h"] / 2
    for essai in range(4):  # AXe refuse parfois un appui quand le Mac est chargé
        try:
            axe("tap", "-x", x, "-y", y)
            break
        except RuntimeError as e:
            if "refused" not in str(e) or essai == 3:
                raise
            time.sleep(3)
    time.sleep(1.5)
    b = photo(f"{q['nom']}-1-pose")
    d, k = ecart(a, b, zone)
    c = centre(d, k, zone[0])
    if not c:
        raise RuntimeError("rien de neuf sur le plan")
    repere.clear(); repere.update(c)
    return {"pose": c, "bouton": n["label"], "zone": zone}


def glisser(q):
    if not repere:
        raise RuntimeError("rien de repéré : /poser d'abord")
    x, y, dx, dy = repere["x"], repere["y"], float(q["dx"]), float(q["dy"])
    m = pendant([(x + dx * k / 14, y + dy * k / 14) for k in range(15)], 2.5, q["nom"])
    d, _ = ecart(f"{SORTIE}/{q['nom']}-0-avant.png", f"{SORTIE}/{q['nom']}-3-apres.png", zone_plan())
    n = sum(1 for v in d.getdata() if v)
    repere.update(x=x + dx, y=y + dy)
    return {"moyen": m, "depuis": [x, y], "pixels_changes": n, "ok": n > 60}


def memes(q):
    zone = zone_plan()
    b = photo(q["b"]) if not os.path.exists(f"{SORTIE}/{q['b']}.png") else f"{SORTIE}/{q['b']}.png"
    d, _ = ecart(f"{SORTIE}/{q['a']}.png", b, zone)
    part = sum(1 for v in d.getdata() if v) / (d.width * d.height)
    return {"part": round(part, 4), "ok": part < 0.03}


def etat(q):
    l = [n for n in noeuds() if n["label"]]
    json.dump(l, open(f"{SORTIE}/{q['nom']}.json", "w"), ensure_ascii=False, indent=1)
    photo(q["nom"])
    return {"textes": [n["label"] for n in l][:80]}


def presser(q):
    """Touche un bouton puis un autre aussitôt : un bandeau ne reste que six secondes."""
    def toucher(motif):
        fin = time.time() + 12
        while True:
            l = [n for n in noeuds() if re.search(motif, n["label"]) and n["l"] > 0]
            if l:
                break
            if time.time() > fin:
                raise RuntimeError(f"introuvable : {motif}")
            time.sleep(0.1)
        n = l[-1]
        for essai in range(5):  # AXe refuse parfois un appui quand le Mac est chargé
            try:
                axe("tap", "-x", n["x"] + n["l"] / 2, "-y", n["y"] + n["h"] / 2)
                return time.time()
            except RuntimeError as e:
                if "refused" not in str(e) or essai == 4:
                    raise
                time.sleep(0.4)
    t0 = toucher(q["label"])
    if not q.get("puis"):
        return {"touche": q["label"]}
    t1 = toucher(q["puis"])
    photo(q["nom"])
    return {"apres": round(t1 - t0, 1)}


def suite(q):
    """Des pas séparés par « ; » : home, tenir:x,y, point:x,y, REGEX (toucher ce nom), attendre:s. Photo et noms à chaque pas."""
    dit = []
    for k, pas in enumerate(q["pas"].split(";")):
        try:
            if pas == "home":
                axe("button", "home")
            elif pas.startswith("attendre:"):
                time.sleep(float(pas[9:]))
            elif pas.startswith(("tenir:", "point:")):
                x, y = pas[6:].split(",")
                if pas[0] == "t":
                    axe("touch", "-x", x, "-y", y, "--down", "--up", "--delay", "1.6")
                else:
                    axe("tap", "-x", x, "-y", y)
            elif pas.startswith("ecrire:"):
                axe("type", pas[7:])
            else:
                n = trouver(pas, 0, 6)
                axe("tap", "-x", n["x"] + n["l"] / 2, "-y", n["y"] + n["h"] / 2)
            vu = "ok"
        except Exception as e:
            vu = str(e)[:160]
        time.sleep(1.5)
        photo(f"{q['nom']}-{k}")
        try:
            noms = [f"{n['label']}@{round(n['x'] + n['l'] / 2)},{round(n['y'] + n['h'] / 2)}" for n in noeuds() if n["label"]][:40]
        except Exception:
            noms = []
        dit.append({"pas": pas, "vu": vu, "noms": noms})
    return {"suite": dit}


def couper(q):
    """Le serveur de l'appli injoignable jusqu'à la fin du passage, jamais rétabli : un toucher sur le cœur de la
    Communauté ne part pas (aucun « J'aime » des tests). « ok » seulement si le serveur ne répond vraiment plus."""
    import socket
    h = "admin.hortenia.com"
    ips = sorted({a[4][0] for a in socket.getaddrinfo(h, 443)})
    joint = lambda: subprocess.run(["curl", "-s", "-o", "/dev/null", "--connect-timeout", "5", "-m", "8", "-w", "%{http_code}", f"https://{h}/"],
                                   capture_output=True, text=True).stdout
    avant = joint()
    if sys.platform == "darwin":
        r = f"block drop out quick proto {{ tcp udp }} to {{ {', '.join(ips)} }}\n"
        subprocess.run(["sudo", "pfctl", "-a", "com.apple/coupure", "-f", "-"], input=r, text=True, capture_output=True)
        subprocess.run(["sudo", "pfctl", "-E"], capture_output=True)
        for ip in ips:
            subprocess.run(["sudo", "pfctl", "-k", "0.0.0.0/0", "-k", ip], capture_output=True)
    else:
        for ip in ips:
            subprocess.run(["sudo", "ip6tables" if ":" in ip else "iptables", "-I", "OUTPUT", "1", "-d", ip, "-j", "DROP"], capture_output=True)
    apres = [joint(), joint()]
    return {"ips": len(ips), "avant": avant, "apres": apres, "ok": avant != "000" and apres == ["000", "000"]}


def installer(q):
    """La mise à jour, comme le fait un store : le nouveau build par-dessus l'ancien, les données gardées."""
    def version():
        d = subprocess.run(["xcrun", "simctl", "get_app_container", UDID, APPLI, "app"], capture_output=True, text=True).stdout.strip()
        lire = lambda c: subprocess.run(["/usr/libexec/PlistBuddy", "-c", f"Print :{c}", f"{d}/Info.plist"], capture_output=True, text=True).stdout.strip()
        return f"{lire('CFBundleShortVersionString')} ({lire('CFBundleVersion')})"
    donnees = lambda: subprocess.run(["xcrun", "simctl", "get_app_container", UDID, APPLI, "data"], capture_output=True, text=True).stdout.strip()[-36:]
    avant, chez = version(), donnees()
    subprocess.run(["xcrun", "simctl", "terminate", UDID, APPLI], capture_output=True)
    app = next(p for p in glob.glob("dessus/**/*.app", recursive=True) if "/PlugIns/" not in p)
    r = subprocess.run(["xcrun", "simctl", "install", UDID, app], capture_output=True, text=True, timeout=300)
    if r.returncode:
        raise RuntimeError(f"installation refusée : {r.stderr.strip()[:250]}")
    return {"avant": avant, "apres": version(), "memes_donnees": chez == donnees()}


def reseau(q):
    """Le serveur de l'appli injoignable (refus immédiat), puis rendu."""
    h, coupe = "admin.hortenia.com", q["etat"] == "coupe"
    ips = sorted({a[4][0] for a in socket.getaddrinfo(h, 443)})
    r = f"block return out quick proto {{ tcp udp }} to {{ {', '.join(ips)} }}\n" if coupe else ""
    subprocess.run(["sudo", "pfctl", "-a", "com.apple/reseau", "-f", "-"], input=r, text=True, capture_output=True)
    subprocess.run(["sudo", "pfctl", "-E"], capture_output=True)
    if coupe:
        for ip in ips:
            subprocess.run(["sudo", "pfctl", "-k", "0.0.0.0/0", "-k", ip], capture_output=True)
    code = subprocess.run(["curl", "-s", "-o", "/dev/null", "-m", "8", "-w", "%{http_code}", f"https://{h}/"], capture_output=True, text=True).stdout
    return {"repond": code, "ok": (code == "000") == coupe}


def rappels(q):
    """Les notifications programmées, telles qu'iOS les garde : relues hors ligne."""
    d = f"{SORTIE}/{q['nom']}-rappels"
    shutil.copytree(os.path.expanduser(f"~/Library/Developer/CoreSimulator/Devices/{UDID}/data/Library/UserNotifications"), d,
                    dirs_exist_ok=True, ignore_dangling_symlinks=True)
    return {"fichiers": [f"{os.path.relpath(p, d)} {os.path.getsize(p)}" for p in glob.glob(d + "/**/*", recursive=True) if os.path.isfile(p)][:40]}


def processus():
    """Le numéro de l'appli qui tourne (vide : fermée ou tombée) et son temps de processeur, en secondes."""
    t = subprocess.run(["xcrun", "simctl", "spawn", UDID, "launchctl", "list"], capture_output=True, text=True).stdout
    m = re.search(rf"^(\d+)\s+\S+\s+UIKitApplication:{re.escape(APPLI)}\[", t, re.M)
    if not m:
        return "", 0, 0
    v = subprocess.run(["ps", "-o", "rss=,time=", "-p", m[1]], capture_output=True, text=True).stdout.split()
    if len(v) < 2:
        return "", 0, 0
    s = 0
    for x in v[1].split(":"):
        s = s * 60 + float(x)
    return m[1], s, int(v[0]) // 1024


def ouvrir():
    subprocess.run(["xcrun", "simctl", "terminate", UDID, APPLI], capture_output=True)
    time.sleep(2)
    t = time.time()
    subprocess.run(["xcrun", "simctl", "launch", UDID, APPLI], capture_output=True, timeout=60)
    return t


def ouvertures(q):
    """/ouvertures?n=5&nom=X : appli fermée puis rouverte n fois ; le temps jusqu'à « attend », deux photos, et si elle tourne encore."""
    faits, but = [], q.get("attend", "^Voir le plan de mon jardin$")
    for k in range(int(q.get("n", 5))):
        t, vu = ouvrir(), None
        while time.time() - t < 40:
            try:
                if any(re.search(but, n["label"].replace("\u00a0", " ")) for n in noeuds()):
                    vu = round(time.time() - t, 1)
                    break
            except Exception:
                pass
            time.sleep(0.2)
        p1 = processus()[0]
        photo(f"{q['nom']}-{k}-a")
        time.sleep(float(q.get("reste", 12)))
        photo(f"{q['nom']}-{k}-b")
        p2 = processus()[0]
        faits.append({"jardin": vu, "tourne": bool(p1) and p1 == p2})
    return {"ok": all(f["tourne"] and f["jardin"] for f in faits), "faits": faits}


def mesure(q):
    """/mesure?duree=10&nom=X : part de processeur (100 = un cœur) et mémoire de l'appli, sans rien toucher."""
    a, t = processus(), time.time()
    time.sleep(float(q.get("duree", 10)))
    b = processus()
    return {"ok": bool(a[0]) and a[0] == b[0], "processeur": round(100 * (b[1] - a[1]) / (time.time() - t), 1), "memoire_mo": b[2]}


TEXTE = "Potager 2026\n\nTomates : 12 kg, taches brunes en septembre.\nCourgettes : 9 kg.\nCarottes : semées trop serré.\n"


def deposer(q):
    """Un petit fichier à joindre, posé dans les fichiers du téléphone."""
    racine = os.path.expanduser(f"~/Library/Developer/CoreSimulator/Devices/{UDID}/data/Containers/Shared/AppGroup")
    mis = []
    for d in glob.glob(f"{racine}/*"):
        try:
            genre = subprocess.run(["plutil", "-extract", "MCMMetadataIdentifier", "raw", f"{d}/.com.apple.mobile_container_manager.metadata.plist"], capture_output=True, text=True).stdout.strip()
        except OSError:
            continue
        if genre == "group.com.apple.FileProvider.LocalStorage":
            os.makedirs(f"{d}/File Provider Storage", exist_ok=True)
            open(f"{d}/File Provider Storage/potager-2026.txt", "w").write(TEXTE)
            mis.append(genre)
    if not mis:
        raise RuntimeError("dossier des fichiers introuvable")
    return {"mis": mis}


def calme(q):
    """« Réduire les animations » : ?oui=1, ou ?oui=0. À lire à l'ouverture suivante."""
    v = "true" if q.get("oui", "1") == "1" else "false"
    for c in ("ReduceMotionEnabled", "ReduceMotionEnabledDuplicate"):
        subprocess.run(["xcrun", "simctl", "spawn", UDID, "defaults", "write", "com.apple.Accessibility", c, "-bool", v], capture_output=True)
    subprocess.run(["xcrun", "simctl", "spawn", UDID, "notifyutil", "-p", "com.apple.accessibility.reduce.motion.status"], capture_output=True)
    return {"ok": True, "calme": v}


ROUTES = {"/deposer": deposer, "/ouvertures": ouvertures, "/mesure": mesure, "/calme": calme, "/double": double, "/film": film, "/filmer": filmer, "/trembler": trembler, "/auplan": auplan, "/coin": coin, "/plus": plus, "/interrupteurs": interrupteurs, "/installer": installer, "/reseau": reseau, "/rappels": rappels, "/couper": couper, "/suite": suite, "/presser": presser, "/dessin": dessin, "/tirer": tirer, "/elastique": elastique, "/poser": poser, "/glisser": glisser, "/memes": memes, "/etat": etat}


class Doigt(BaseHTTPRequestHandler):
    def do_GET(self):
        u = urlparse(self.path)
        q = {k: v[0] for k, v in parse_qs(u.query).items()}
        q.setdefault("nom", "geste")
        try:
            r = {"ok": True, **ROUTES[u.path](q)}
        except Exception as e:
            r = {"ok": False, "erreur": f"{type(e).__name__} : {e}"[:400]}
        with open(f"{SORTIE}/journal.txt", "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {u.path} {q} -> {json.dumps(r, ensure_ascii=False)}\n")
        corps = json.dumps(r, ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(corps)))
        self.end_headers()
        self.wfile.write(corps)

    def log_message(self, *a):
        pass


if __name__ == "__main__":
    HTTPServer(("127.0.0.1", int(sys.argv[1]) if len(sys.argv) > 1 else 8765), Doigt).serve_forever()
