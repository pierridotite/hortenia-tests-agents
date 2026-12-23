#!/usr/bin/env python3
"""iPhone simulé : les deux widgets posés en écrivant la page d'accueil (IconState.plist) sur le modèle d'un widget
déjà là, puis la mise à jour par-dessus (dessus/), et l'écran d'accueil photographié avant et après la première
ouverture. Lancé après un parcours dont le nom contient « widgets » : relancer SpringBoard couperait Maestro.
Captures et journal : resultats/widgets/."""
import copy, glob, json, os, plistlib, subprocess, time, uuid

UDID, APPLI, D = os.environ["UDID"], "com.hortenia.app", "resultats/widgets"
os.makedirs(D, exist_ok=True)
ETAT = os.path.expanduser(f"~/Library/Developer/CoreSimulator/Devices/{UDID}/data/Library/SpringBoard/IconState.plist")
journal = open(f"{D}/journal.txt", "a")


def dire(*a):
    print(time.strftime("%H:%M:%S"), *a, file=journal, flush=True)


def sim(*a, delai=180):
    r = subprocess.run(["xcrun", "simctl", *a], capture_output=True, text=True, timeout=delai)
    dire(a[0], a[2:5], r.returncode, (r.stderr or r.stdout).strip()[:300])
    return r


def photo(nom):
    subprocess.run(["xcrun", "simctl", "io", UDID, "screenshot", f"{D}/{nom}.png"], capture_output=True, timeout=60)


def accueil():
    subprocess.run(["axe", "button", "home", "--udid", UDID], capture_output=True, timeout=60)
    time.sleep(4)


def relancer():
    """SpringBoard tué net : il relit la page d'accueil au lieu de réécrire la sienne."""
    sim("spawn", UDID, "launchctl", "kill", "SIGKILL", "system/com.apple.SpringBoard")
    subprocess.run(["pkill", "-9", "-f", "SpringBoard.app/SpringBoard"], capture_output=True)
    time.sleep(40)


def widgets(e):
    return isinstance(e, dict) and any(isinstance(x, dict) and x.get("elementType") == "widget" for x in e.get("elements", []))


def remplacer(o, change):
    if isinstance(o, dict):
        return {k: change[k](v) if k in change else remplacer(v, change) for k, v in o.items()}
    return [remplacer(x, change) for x in o] if isinstance(o, list) else o


accueil(); accueil(); photo("0-accueil")
etat = plistlib.load(open(ETAT, "rb"))
open(f"{D}/avant.json", "w").write(json.dumps(etat, default=str, indent=1, ensure_ascii=False))
pages = etat["iconLists"]
modele = next((e for p in pages for e in p if widgets(e)), None)
dire("modèle", json.dumps(modele, default=str))
if modele is None:
    raise SystemExit("aucun widget pour modèle")


def le_notre(kind, taille):
    m = copy.deepcopy(modele)
    w = next(x for x in m["elements"] if x.get("elementType") == "widget")
    m["elements"] = [w]
    m = remplacer(m, {"containerBundleIdentifier": lambda v: APPLI, "bundleIdentifier": lambda v: APPLI + ".widget",
                      "widgetIdentifier": lambda v: kind, "uniqueIdentifier": lambda v: str(uuid.uuid4()).upper(), "gridSize": lambda v: taille})
    m["gridSize"] = taille
    return m


# une page neuve, la première : rien d'autre à pousser
pages.insert(0, [le_notre("SemaineHortenia", "medium"), le_notre("CheminParcours", "small")])
if isinstance(etat.get("listUniqueIdentifiers"), list):
    etat["listUniqueIdentifiers"].insert(0, str(uuid.uuid4()).upper())
plistlib.dump(etat, open(ETAT, "wb"), fmt=plistlib.FMT_BINARY)
relancer()
open(f"{D}/apres.json", "w").write(json.dumps(plistlib.load(open(ETAT, "rb")), default=str, indent=1, ensure_ascii=False))
photo("1-relance"); accueil(); accueil(); photo("1-widgets")
sim("launch", UDID, APPLI); time.sleep(25); photo("2-appli-201"); accueil(); time.sleep(20); photo("3-widgets-201")
app = next(p for p in glob.glob("dessus/**/*.app", recursive=True) if "/PlugIns/" not in p)
sim("install", UDID, app, delai=300)
photo("4-maj-aussitot"); time.sleep(20); photo("4-maj-20s"); time.sleep(60); photo("4-maj-80s")
sim("launch", UDID, APPLI); time.sleep(40); photo("5-appli"); accueil(); time.sleep(15); photo("6-apres-ouverture")
dire("fini")
