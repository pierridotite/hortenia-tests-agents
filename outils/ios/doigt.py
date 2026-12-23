#!/usr/bin/env python3
"""Le doigt du banc : gestes que Maestro ne sait pas faire (un tour dessiné
sans lever le doigt, un coin tiré avec une capture en plein geste), joués par
AXe sur le simulateur. Petit serveur local ; un parcours Maestro l'appelle par
`runScript` (maestro/js/doigt.js).

  /dessin?forme=tour|petit|cinq|equerre|ouvert|court&nom=X   sur la photo « Photo de votre jardin… »
  /tirer?label=REGEX&i=0&dx=40&dy=-30&nom=X            un élément nommé, tiré de dx, dy points
  /poser?label=REGEX&nom=X                             touche un bouton, repère ce qui a changé sur le plan
  /glisser?dx=40&dy=30&nom=X                           tire ce que /poser a repéré
  /memes?a=X&b=Y                                       deux captures : part de pixels différents sur le plan
  /etat?nom=X                                          les textes de l'écran, écrits dans X.json
  /widget?nom=X&taille=petite                          l'icône de l'appli changée en widget, le doigt gardé dessus (iOS 18 et après)
  /ou?label=REGEX&nom=X&haut=0.5                       où est un élément visible, « x,y » en points, sans le toucher
  /cases?nom=X                                         où sont les « Fait » du widget posé, et son titre, « x,y » en points
  /toucher?label=REGEX&nom=X&dx=0&dy=0&temps=0.3,1,4   touche un élément visible, puis une capture à chacun de ces temps
  /depot?nom=X                                         ce que l'appli et ses widgets se sont laissé (groupe d'applis)

Captures : resultats/doigt/X-*.png. Réponse JSON, « ok » vrai ou faux."""
import json, math, os, plistlib, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlparse

UDID = os.environ["UDID"]
SORTIE = "resultats/doigt"
os.makedirs(SORTIE, exist_ok=True)
repere = {}


def lever_quarantaine(texte):
    """Après un geste refusé, AXe met parfois le simulateur à part, sans rien envoyer
    de plus, jusqu'à ce qu'on efface le fichier qu'il nomme."""
    m = re.search(r"delete (/\S*/axe-hid-\d+/[\w.-]*\w)", texte)
    if not m or not os.path.isfile(m[1]):
        return False
    os.remove(m[1])
    return True


def axe(*a, delai=60):
    # Machine chargée : AXe refuse parfois un geste sans rien envoyer, on le rejoue
    for essai in range(6):
        if essai == 3 and a[0] == "tap":  # trois refus : le même appui, demandé autrement
            a = ("touch", *a[1:], "--down", "--up", "--delay", .08)
        r = subprocess.run(["axe", *map(str, a), "--udid", UDID], capture_output=True, text=True, timeout=delai)
        dit = r.stderr + r.stdout
        if r.returncode == 0 or not ("No input was sent" in dit or ("nothing was sent" in dit and lever_quarantaine(dit))):
            break
        with open(f"{SORTIE}/refus.txt", "a") as f:
            f.write(f"{time.strftime('%H:%M:%S')} {a[0]} essai {essai + 1} : {dit.strip()}\n")
        time.sleep(2 + essai)
    if r.returncode:
        if "No input was sent" in r.stderr + r.stdout:  # refusé à chaque fois : ce qu'AXe en dit
            d = subprocess.run(["axe", "doctor", "--udid", UDID], capture_output=True, text=True, timeout=60)
            with open(f"{SORTIE}/refus.txt", "a") as f:
                f.write(f"axe doctor :\n{(d.stdout + d.stderr).strip()}\n")
        raise RuntimeError(f"axe {a[0]} : {(r.stderr or r.stdout).strip()[:160]} | {' '.join(map(str, a))[:120]}")
    return r.stdout


def une_fois(*a):
    """Un geste qu'il ne faut pas rejouer. Sur iOS 27, AXe se dit parfois coupé
    alors que le geste est passé : c'est l'écran qui dira ce qu'il en est."""
    try:
        axe(*a)
    except RuntimeError as e:
        if "may have been sent" not in str(e):
            raise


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
        if any(re.match("Votre.jardin.fait", n["label"]) for n in noeuds()) or (refuse and m == "draw"):
            return {"moyen": m, "points": len(pts), "essais": essai + 1, "zone": z}
        time.sleep(3)
    raise RuntimeError(f"tour raté cinq fois : {m}")


def tirer(q):
    n = trouver(q["label"], int(q.get("i", 0)))
    brut(q["nom"])
    x, y = n["x"] + n["l"] / 2, n["y"] + n["h"] / 2
    if y < 60 or x < 0:
        raise RuntimeError(f"cadre hors de l'écran : {n}")
    dx, dy = float(q["dx"]), float(q["dy"])
    pts = [(x + dx * k / 14, y + dy * k / 14) for k in range(15)]
    r = {"depuis": [x, y], "de": f"{round(x)},{round(y)}", "vers": f"{round(x + dx)},{round(y + dy)}"}
    try:
        return {**r, "moyen": pendant(pts, 4, q["nom"])}
    except RuntimeError as e:  # le parcours le fera avec le doigt de Maestro
        return {**r, "ok": False, "erreur": str(e)[:300]}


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


def a_lecran(motif):
    """Ce que l'on voit sous ce nom : l'écran d'accueil garde aussi ses autres pages, à côté.
    Le premier nœud est l'écran entier, au nom de l'appli ouverte : il ne compte pas."""
    l = noeuds()
    largeur, hauteur = l[0]["l"], l[0]["h"]
    return [n for n in l[1:] if re.search(motif, n["label"], re.I) and n["l"] > 0
            and 0 < n["x"] + n["l"] / 2 < largeur and 0 < n["y"] + n["h"] / 2 < hauteur]


def rentrer():
    """L'écran d'accueil au premier plan. AXe se voit refuser le bouton d'accueil
    pendant un parcours Maestro : relancer SpringBoard fait la même chose. Sur un
    Mac chargé, simctl peut ne jamais répondre, alors que l'écran est déjà là."""
    try:
        rate = subprocess.run(["xcrun", "simctl", "launch", UDID, "com.apple.springboard"], capture_output=True, text=True, timeout=30).returncode
    except subprocess.TimeoutExpired:
        rate = 0
    if rate:
        axe("button", "home")
    time.sleep(1.5)


def aller_a_l_icone(nom):
    ecran = noeuds()[0]
    for _ in range(5):
        l = a_lecran(rf"^{nom}")
        if l:
            return l[0]
        axe("swipe", "--start-x", round(ecran["l"] * .85), "--start-y", round(ecran["h"] * .6),
            "--end-x", round(ecran["l"] * .15), "--end-y", round(ecran["h"] * .6), "--duration", .25)
        time.sleep(1.5)
    raise RuntimeError(f"icône introuvable : {nom}")


def widget(q):
    """Comme l'appli le montre : le doigt gardé sur son icône, puis une taille.
    Juste après l'installation, iOS n'a pas toujours encore lu les widgets : les
    tailles manquent au menu, on le rouvre un peu plus tard."""
    taille = {"petite": "petite taille|small", "moyenne": "taille moyenne|moyenne taille|medium"}[q.get("taille", "petite")]
    icone = q.get("icone", "Vernelia")
    rentrer()
    for essai in range(6):
        if re.search(rf"^{icone}", noeuds()[0]["label"]):  # l'appui coupé a ouvert l'appli
            rentrer()
        n = aller_a_l_icone(icone)
        x, y = round(n["x"] + n["l"] / 2), round(n["y"] + n["h"] * .4)
        une_fois("touch", "-x", x, "-y", y, "--down", "--up", "--delay", 1)  # plus long, iOS passe au rangement des icônes
        time.sleep(1.5)
        photo(f"{q['nom']}-{essai + 1}-menu")
        l = a_lecran(taille)
        if l:
            try:
                une_fois("tap", "-x", round(l[0]["x"] + l[0]["l"] / 2), "-y", round(l[0]["y"] + l[0]["h"] / 2))
            except RuntimeError as e:  # rien n'est parti : le menu se referme, on reprend depuis l'icône
                if "No input was sent" not in str(e) or essai == 5:
                    raise
                rentrer()
                time.sleep(4)
                continue
            time.sleep(3)
            photo(f"{q['nom']}-{essai + 1}-pose")
            return {"menus": essai + 1, "taille": l[0]["label"]}
        brut(f"{q['nom']}-{essai + 1}")
        une_fois("tap", "-x", 8, "-y", 8)  # à côté du menu : il se ferme
        time.sleep(6)
    raise RuntimeError("aucune taille de widget au menu de l'icône")


def ronds(image, cadre, k):
    """Les « Fait » d'un widget vus sur sa capture, de haut en bas : la pastille
    blanche du petit, ou les cercles vides du moyen."""
    from PIL import Image, ImageChops, ImageDraw
    x, y, l, h = (round(v * k) for v in cadre)
    r, v, b = Image.open(image).convert("RGB").crop((x, y, x + round(min(l, h) * .62), y + h)).split()
    clair = ImageChops.darker(ImageChops.darker(r, v), b).point(lambda c: 255 if c > 222 else 0)
    vus = []
    for j in range(0, clair.height, 3):
        for i in range(0, clair.width, 3):
            if clair.getpixel((i, j)) != 255:
                continue
            ImageDraw.floodfill(clair, (i, j), 128)
            tache = clair.point(lambda c: 255 if c == 128 else 0)
            ImageDraw.floodfill(clair, (i, j), 64)
            g, t, d, bas = tache.getbbox()
            mx, my, larg, haut = (g + d) // 2, (t + bas) // 2, (d - g) / k, (bas - t) / k
            cercle = 15 < larg < 24 and abs(larg - haut) < 3 and not tache.getpixel((mx, my))
            bords = [(mx, t + 2), (mx, bas - 3), (g + 2, my), (d - 3, my)]  # un « À » n'a rien en bas au milieu
            if (cercle and all(tache.getpixel(c) for c in bords)) or (38 < larg < 110 and 20 < haut < 42):
                vus.append(f"{round((x + mx) / k)},{round((y + my) / k)}")
    return vus


def cases(q):
    """Maestro et AXe ne donnent la place d'une case que dans son widget, pas sur
    l'écran : on la cherche sur la capture, là où iOS dit que le widget est posé."""
    n = max(a_lecran(rf"^{q.get('icone', 'Vernelia')}$"), key=lambda n: n["l"] * n["h"])
    f = photo(q["nom"])
    from PIL import Image
    return {"cases": ronds(f, (n["x"], n["y"], n["l"], n["h"]), Image.open(f).width / noeuds()[0]["l"]),
            "titre": f"{round(n['x'] + n['l'] * 0.3)},{round(n['y'] + n['h'] * 0.24)}"}  # hors des cases : ouvre l'appli


def ou(q):
    """Le simulateur refuse parfois tous les gestes d'AXe, qui lit encore l'écran :
    il dit où toucher, et c'est Maestro qui touche."""
    l = a_lecran(q["label"])
    photo(q["nom"])
    if not l:
        raise RuntimeError(f"introuvable à l'écran : {q['label']}")
    n, e = l[0], noeuds()[0]
    x, y = n["x"] + n["l"] / 2, n["y"] + n["h"] * float(q.get("haut", .5))
    return {"point": f"{round(x)},{round(y)}", "cent": [round(100 * x / e["l"]), round(100 * y / e["h"])], "label": n["label"]}


def toucher(q):
    """Un seul toucher, sans rejouer : on regarde ce qu'il fait, seconde par seconde."""
    l = a_lecran(q["label"])
    if len(l) <= int(q.get("i", 0)):
        photo(f"{q['nom']}-introuvable")
        raise RuntimeError(f"introuvable à l'écran : {q['label']}")
    n = l[int(q.get("i", 0))]
    x, y = n["x"] + n["l"] / 2 + float(q.get("dx", 0)), n["y"] + n["h"] / 2 + float(q.get("dy", 0))
    photo(f"{q['nom']}-0")
    une_fois("tap", "-x", round(x), "-y", round(y))
    debut, prises = time.time(), []
    for t in [float(v) for v in q.get("temps", "1").split(",")]:
        time.sleep(max(0, t - (time.time() - debut)))
        prises.append(round(time.time() - debut, 1))
        photo(f"{q['nom']}-{len(prises)}")
    return {"touche": n["label"], "cadre": [n["x"], n["y"], n["l"], n["h"]], "prises": prises,
            "ensuite": [m["label"] for m in a_lecran(q["label"])]}


def simctl(*a, delai=60, essais=3):
    """Sur un Mac chargé, simctl ne répond parfois jamais : on redemande."""
    for i in range(essais):
        try:
            return subprocess.run(["xcrun", "simctl", *a], capture_output=True, timeout=delai).stdout
        except subprocess.TimeoutExpired:
            if i == essais - 1:
                raise
            time.sleep(3)


def depot(q):
    """Les gestes cochés dans un widget, et s'ils sont partis au serveur. La
    session que l'appli confie à ses widgets n'est pas recopiée."""
    groupes = simctl("get_app_container", UDID, "com.hortenia.app", "groups").decode()
    dossier = next((l.split("\t", 1)[1].strip() for l in groupes.splitlines() if l.startswith("group.com.hortenia.app\t")), None)
    if not dossier:
        raise RuntimeError(f"groupe d'applis introuvable : {groupes[:200]}")
    fichier = f"{dossier}/Library/Preferences/group.com.hortenia.app"
    p = plistlib.loads(simctl("spawn", UDID, "defaults", "export", fichier, "-"))
    lu = {c: json.loads(p[c]) for c in ("widget_faits", "widget_poses", "widget_semaine", "widget_humeurs", "widget_rappels") if c in p}
    json.dump(lu, open(f"{SORTIE}/{q['nom']}.json", "w"), ensure_ascii=False, indent=1)
    return {"cles": sorted(p), "faits": lu.get("widget_faits"), "poses": lu.get("widget_poses")}


ROUTES = {"/dessin": dessin, "/tirer": tirer, "/poser": poser, "/glisser": glisser, "/memes": memes, "/etat": etat,
          "/widget": widget, "/ou": ou, "/cases": cases, "/toucher": toucher, "/depot": depot}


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
