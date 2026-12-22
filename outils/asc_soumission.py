"""App Store Connect : préparer puis soumettre une version iOS, par l'API
(clé du secret ASC_API_KEY_P8). Usage :
  python3 outils/asc_soumission.py etat|preparer|soumettre|retirer VERSION BUILD [fichier nouveautés] [produits séparés par des virgules]
- etat      : lit la version, le build, les produits ; ne change rien.
- retirer   : retire de l'examen la version VERSION (soumission en attente ou
              en cours d'examen) ; elle redevient modifiable.
- preparer  : renomme la version modifiable s'il y en a une (ex. 1.7.2 retirée
              de l'examen devient 1.8.0), sinon crée la version si elle manque, attache le build (attend qu'il soit
              traité), écrit les nouveautés fr-FR.
- age / age-messagerie : lit / coche « Messaging and Chat » du classement par âge.
- abonnements : lit le nom des abonnements et le délai de grâce ; ne change rien.
- grace / grace-couper : règle le délai de grâce (16 jours, essais compris) / l'éteint.
- abonnements-textes : lit, version par version, le nom et la description des
              abonnements et du groupe dans chaque langue ; ne change rien.
- abonnements-langues : prépare ces textes en anglais, allemand et espagnol dans
              une nouvelle version de chaque abonnement ; rien ne part en revue.
- abonnements-envoyer : envoie ces versions préparées en revue.
- captures-etat / captures : liste / remplace les captures iPhone en, de, es.
- soumettre : ajoute les produits (abonnements) non encore approuvés et la
              version à une soumission, puis l'envoie en revue.
"""
import json, os, sys, time, urllib.error, urllib.request
import jwt

APP = "6737479478"
KID, ISS = "K78XTPTD68", "b959d263-8901-4728-981d-4a1ae2458181"
CLE = os.environ["ASC_CLE"]
action, version, build = sys.argv[1:4]
notes = open(sys.argv[4]).read().strip() if len(sys.argv) > 4 and sys.argv[4] else ""
produits = [p for p in (sys.argv[5].split(",") if len(sys.argv) > 5 else []) if p]
resume = []


def jeton():
    t = int(time.time())
    return jwt.encode({"iss": ISS, "iat": t, "exp": t + 900, "aud": "appstoreconnect-v1"}, CLE,
                      algorithm="ES256", headers={"kid": KID, "typ": "JWT"})


def api(methode, chemin, corps=None, ok404=False):
    # GET et PATCH sont rejoués (5 essais, 30 s d'écart) sur une erreur 5xx ou un délai dépassé :
    # App Store Connect a des pannes qui vont et viennent. POST n'est jamais rejoué (doublon possible).
    essais = 5 if methode in ("GET", "PATCH") else 1
    for n in range(1, essais + 1):
        req = urllib.request.Request("https://api.appstoreconnect.apple.com" + chemin, method=methode,
                                     data=json.dumps(corps).encode() if corps is not None else None,
                                     headers={"Authorization": f"Bearer {jeton()}", "Content-Type": "application/json"})
        try:
            r = urllib.request.urlopen(req, timeout=60).read()
            return json.loads(r) if r else {}
        except urllib.error.HTTPError as e:
            texte = e.read().decode()[:1500]
            if ok404 and e.code == 404:
                return None
            if e.code >= 500 and n < essais:
                print(f"{methode} {chemin} : HTTP {e.code}, nouvel essai dans 30 s ({n}/{essais})")
                time.sleep(30)
                continue
            sys.exit(f"{methode} {chemin} : HTTP {e.code}\n{texte}")
        except (urllib.error.URLError, TimeoutError, OSError) as e:
            if n < essais:
                print(f"{methode} {chemin} : {e}, nouvel essai dans 30 s ({n}/{essais})")
                time.sleep(30)
                continue
            sys.exit(f"{methode} {chemin} : {e}")


def dire(m):
    print(m); resume.append(m)


def version_ios():
    d = api("GET", f"/v1/apps/{APP}/appStoreVersions?filter[platform]=IOS&limit=10")["data"]
    return next((v for v in d if v["attributes"]["versionString"] == version), None), d


def le_build():
    d = api("GET", f"/v1/builds?filter[app]={APP}&filter[version]={build}&filter[preReleaseVersion.version]={version}&limit=5")["data"]
    return d[0] if d else None


def abonnements():
    trouves = {}
    for g in api("GET", f"/v1/apps/{APP}/subscriptionGroups?limit=50")["data"]:
        for s in api("GET", f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")["data"]:
            trouves[s["attributes"]["productId"]] = s
    return trouves


# Classement par âge (fiche de l'app en préparation) : « age » lit la
# déclaration ; « age-messagerie » coche « Messaging and Chat » et « User-Generated
# Content » (messagerie de la 1.8.5, /mnt/project-files/messagerie/stores-messagerie.md).
if action in ("age", "age-messagerie"):
    infos = api("GET", f"/v1/apps/{APP}/appInfos?limit=10")["data"]
    for i in infos:
        etat = i["attributes"].get("appStoreState") or i["attributes"].get("state")
        decl = api("GET", f"/v1/appInfos/{i['id']}/ageRatingDeclaration", ok404=True)
        if not decl:
            dire(f"fiche {i['id']} ({etat}) : pas de déclaration"); continue
        d = decl["data"]; a = d["attributes"]
        dire(f"fiche {i['id']} ({etat}) : " + ", ".join(f"{k}={a[k]}" for k in sorted(a) if k in ("messagingAndChat", "userGeneratedContent", "unrestrictedWebAccess", "advertising")))
        if action == "age-messagerie" and etat in ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED"):
            champs = {k: True for k in ("messagingAndChat", "userGeneratedContent") if k in a and a[k] is not True}
            if champs:
                api("PATCH", f"/v1/ageRatingDeclarations/{d['id']}", {"data": {"type": "ageRatingDeclarations", "id": d["id"], "attributes": champs}})
                dire(f"coché : {', '.join(champs)}")
            else:
                dire("déjà coché")
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# Captures iPhone par langue (stores/captures-ios/<en|de|es>/ios-NN.png, 1320 x 2868) :
# « captures-etat » liste les jeux de captures de la version ; « captures » remplace
# le jeu APP_IPHONE_67 des fiches en-GB, en-US, de-DE, es-ES (pas fr-FR).
if action in ("captures", "captures-etat"):
    import hashlib, glob
    DOSSIERS = {"en-GB": "en", "en-US": "en", "de-DE": "de", "es-ES": "es"}
    RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stores", "captures-ios")
    v, _ = version_ios()
    if not v:
        sys.exit(f"version {version} introuvable")
    dire(f"version {version} : {v['attributes']['appStoreState']}")
    for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]:
        loc = l["attributes"]["locale"]
        jeux = api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")["data"]
        for j in jeux:
            n = len(api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"])
            dire(f"{loc} : {j['attributes']['screenshotDisplayType']} = {n} captures")
        dossier = DOSSIERS.get(loc)
        if action != "captures" or not dossier:
            continue
        fichiers = sorted(glob.glob(os.path.join(RACINE, dossier, "ios-*.png")))
        if not fichiers:
            sys.exit(f"{loc} : aucune capture dans {dossier}")
        jeu = next((j for j in jeux if j["attributes"]["screenshotDisplayType"] == "APP_IPHONE_67"), None)
        if not jeu:
            jeu = api("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets", "attributes": {"screenshotDisplayType": "APP_IPHONE_67"},
                      "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": l["id"]}}}}})["data"]
        for c in api("GET", f"/v1/appScreenshotSets/{jeu['id']}/appScreenshots?limit=50")["data"]:
            api("DELETE", f"/v1/appScreenshots/{c['id']}")
        for f in fichiers:
            donnees = open(f, "rb").read()
            c = api("POST", "/v1/appScreenshots", {"data": {"type": "appScreenshots", "attributes": {"fileName": os.path.basename(f), "fileSize": len(donnees)},
                    "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": jeu["id"]}}}}})["data"]
            for op in c["attributes"]["uploadOperations"]:
                morceau = donnees[op["offset"]:op["offset"] + op["length"]]
                req = urllib.request.Request(op["url"], data=morceau, method=op["method"],
                                             headers={h["name"]: h["value"] for h in op.get("requestHeaders", [])})
                urllib.request.urlopen(req, timeout=120).read()
            api("PATCH", f"/v1/appScreenshots/{c['id']}", {"data": {"type": "appScreenshots", "id": c["id"],
                "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(donnees).hexdigest()}}})
        dire(f"{loc} : {len(fichiers)} captures posées ({dossier})")
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# « abonnements » (lecture seule) : le nom de chaque abonnement, langue par
# langue, tel qu'Apple le montre au moment de payer, et le délai de grâce
# (un paiement refusé laisse-t-il l'accès ouvert le temps de le régler ?).
if action == "abonnements":
    for p, s in sorted(abonnements().items()):
        locs = api("GET", f"/v1/subscriptions/{s['id']}/subscriptionLocalizations?limit=50")["data"]
        dire(f"abonnement {p} ({s['attributes']['state']}) : " + ", ".join(
            f"{l['attributes']['locale']} « {l['attributes']['name']} » ({l['attributes'].get('state')})" for l in locs))
    g = api("GET", f"/v1/apps/{APP}/subscriptionGracePeriod", ok404=True)
    dire("délai de grâce : " + (json.dumps((g.get("data") or {}).get("attributes")) if g else "jamais réglé"))
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# Depuis l'API 4.4.1, les textes d'un abonnement (et de son groupe) vivent dans
# une « version » : la version approuvée reste en vente pendant que la suivante
# passe en revue (Apple : « The existing text displays on the store until the
# new text is approved »).
def textes_de(genre, v):
    return api("GET", f"/v1/{genre}/{v['id']}/localizations?limit=50")["data"]


def dire_version(genre, v):
    dire(f"    version {v['id']} ({v['attributes'].get('state')})")
    for l in sorted(textes_de(genre, v), key=lambda x: x["attributes"]["locale"]):
        t = l["attributes"]
        dire(f"      {t['locale']} : « {t.get('name')} » / « {t.get('description') or t.get('customAppName') or '-'} »")


if action == "abonnements-textes":
    for g in api("GET", f"/v1/apps/{APP}/subscriptionGroups?limit=50")["data"]:
        dire(f"groupe {g['id']}")
        for x in api("GET", f"/v1/subscriptionGroups/{g['id']}/versions?limit=20")["data"]:
            dire_version("subscriptionGroupVersions", x)
    for p, s in sorted(abonnements().items()):
        dire(f"abonnement {p} ({s['attributes']['state']})")
        for x in api("GET", f"/v1/subscriptions/{s['id']}/versions?limit=20")["data"]:
            dire_version("subscriptionVersions", x)
            n = api("GET", f"/v1/subscriptionVersions/{x['id']}/images?limit=10")["data"]
            dire(f"      images : {len(n)}")
    for r in api("GET", f"/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS&limit=10")["data"]:
        dire(f"envoi en revue {r['id']} : {r['attributes'].get('state')} ({r['attributes'].get('submittedDate')})")
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# « abonnements-langues » : le nom de l'abonnement au moment de payer, dans la
# langue de la personne (oui de Pierre du 22/12/2026). Apple reprend le français
# approuvé dans la nouvelle version ; il est vérifié mot pour mot, et remis s'il
# manque. Rejouable : ce qui est déjà juste n'est pas réécrit.
MOTS = {
    "en": {"annuel": "Vernelia Plus Yearly", "mensuel": "Vernelia Plus Monthly",
           "illimite": "Unlimited photo diagnosis, Vera and alerts", "acces": "Access to every Plus feature"},
    "de": {"annuel": "Vernelia Plus jährlich", "mensuel": "Vernelia Plus monatlich",
           "illimite": "Foto-Diagnose, Vera und Warnungen unbegrenzt", "acces": "Zugriff auf alle Plus-Funktionen"},
    "es": {"annuel": "Vernelia Plus anual", "mensuel": "Vernelia Plus mensual",
           "illimite": "Vera, diagnósticos y avisos sin límite", "acces": "Acceso a todas las funciones Plus"},
}
REGIONS = {"en-US": "en", "en-GB": "en", "en-AU": "en", "en-CA": "en", "de-DE": "de", "es-ES": "es", "es-MX": "es"}
PRODUITS = {"premium_monthly": ("mensuel", "acces"), "premium_yearly": ("annuel", "acces"),
            "hortenia_plus_annuel_14j": ("annuel", "illimite"), "hortenia_plus_annuel_sans_essai": ("annuel", "illimite")}
VERSIONS = {"abonnement": ("subscriptions", "subscription", "subscriptionVersions", "subscriptionVersion", "subscriptionLocalizations"),
            "groupe": ("subscriptionGroups", "subscriptionGroup", "subscriptionGroupVersions", "subscriptionGroupVersion", "subscriptionGroupLocalizations")}


def preparer_textes(genre, ident, voulus):
    parents, parent, versions, _, langues = VERSIONS[genre]
    toutes = api("GET", f"/v1/{parents}/{ident}/versions?limit=20")["data"]
    en_ligne = next(x for x in toutes if x["attributes"]["state"] == "APPROVED")
    fr = next(l["attributes"] for l in textes_de(versions, en_ligne) if l["attributes"]["locale"] == "fr-FR")
    voulus = {"fr-FR": {k: fr.get(k) for k in ("name", "description") if fr.get(k)}, **voulus}
    v = next((x for x in toutes if x["attributes"]["state"] == "PREPARE_FOR_SUBMISSION"), None)
    if not v:
        v = api("POST", f"/v1/{versions}", {"data": {"type": versions,
                "relationships": {parent: {"data": {"type": parents, "id": ident}}}}})["data"]
    la = {l["attributes"]["locale"]: l for l in textes_de(versions, v)}
    for locale, attributs in voulus.items():
        l = la.get(locale)
        if l and all(l["attributes"].get(k) == x for k, x in attributs.items()):
            continue
        if l:
            api("PATCH", f"/v2/{langues}/{l['id']}", {"data": {"type": langues, "id": l["id"], "attributes": attributs}})
        else:
            api("POST", f"/v2/{langues}", {"data": {"type": langues, "attributes": {"locale": locale, **attributs},
                "relationships": {"version": {"data": {"type": versions, "id": v["id"]}}}}})
    relu = {l["attributes"]["locale"]: l["attributes"] for l in textes_de(versions, v)}
    faux = [c for c, t in voulus.items() if any((relu.get(c) or {}).get(k) != x for k, x in t.items())]
    dire_version(versions, v)
    if faux:
        sys.exit(f"textes relus différents de ceux demandés : {', '.join(faux)}")


if action == "abonnements-langues":
    for l in MOTS.values():
        assert all(len(l[k]) <= 30 for k in ("annuel", "mensuel")) and all(len(l[k]) <= 45 for k in ("illimite", "acces"))
    connus = abonnements()
    if set(connus) != set(PRODUITS):
        sys.exit(f"abonnements inattendus : {sorted(set(connus) ^ set(PRODUITS))}")
    for p, (nom, texte) in PRODUITS.items():
        dire(f"abonnement {p}")
        preparer_textes("abonnement", connus[p]["id"], {r: {"name": MOTS[l][nom], "description": MOTS[l][texte]} for r, l in REGIONS.items()})
    for g in api("GET", f"/v1/apps/{APP}/subscriptionGroups?limit=50")["data"]:
        dire(f"groupe {g['id']}")
        preparer_textes("groupe", g["id"], {r: {"name": "Vernelia Plus"} for r in REGIONS})
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# « abonnements-envoyer » : les versions préparées par « abonnements-langues »
# partent en revue, toutes dans un même envoi, sans version de l'appli. Rien ne
# part si une langue manque, si un autre envoi est ouvert, ou si Apple refuse
# une seule d'entre elles (l'envoi reste alors ouvert, vide ou incomplet, et le
# journal le dit).
OUVERTS = "READY_FOR_REVIEW,WAITING_FOR_REVIEW,IN_REVIEW,UNRESOLVED_ISSUES"
if action == "abonnements-envoyer":
    connus = abonnements()
    if set(connus) != set(PRODUITS):
        sys.exit(f"abonnements inattendus : {sorted(set(connus) ^ set(PRODUITS))}")
    a_envoyer = []
    parents_ids = [("abonnement", p, s["id"]) for p, s in sorted(connus.items())]
    parents_ids += [("groupe", g["id"], g["id"]) for g in api("GET", f"/v1/apps/{APP}/subscriptionGroups?limit=50")["data"]]
    for genre, nom, ident in parents_ids:
        parents, _, versions, un, _ = VERSIONS[genre]
        prete = [x for x in api("GET", f"/v1/{parents}/{ident}/versions?limit=20")["data"]
                 if x["attributes"]["state"] == "PREPARE_FOR_SUBMISSION"]
        dire(f"{genre} {nom} : " + (f"version {prete[0]['id']} prête" if prete else "rien à envoyer"))
        if not prete:
            continue
        langues = {l["attributes"]["locale"] for l in textes_de(versions, prete[0])}
        if langues != {"fr-FR", *REGIONS}:
            sys.exit(f"langues inattendues : {sorted(langues)}")
        a_envoyer.append((versions, un, prete[0]["id"]))
    if not a_envoyer:
        sys.exit("rien à envoyer : lancer « abonnements-langues » d'abord")
    ouverts = api("GET", f"/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS&filter[state]={OUVERTS}")["data"]
    if ouverts:
        sys.exit("un envoi est déjà ouvert : " + ", ".join(f"{r['id']} ({r['attributes']['state']})" for r in ouverts))
    sub = api("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"]
    dire(f"envoi en revue {sub['id']} ouvert")
    for versions, un, ident in a_envoyer:
        api("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
            "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                              un: {"data": {"type": versions, "id": ident}}}}})
    api("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"submitted": True}}})
    dire(f"envoi en revue {sub['id']} : " + str(api("GET", f"/v1/reviewSubmissions/{sub['id']}")["data"]["attributes"].get("state")))
    for versions, _, ident in a_envoyer:
        dire(f"    {versions} {ident} : " + str(api("GET", f"/v1/{versions}/{ident}")["data"]["attributes"].get("state")))
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# « grace » : un paiement refusé laisse Plus ouvert 16 jours, le temps de changer
# de carte, fins d'essai comprises (oui de Pierre du 22/12/2026 ; déjà actif chez
# Google). « grace-couper » l'éteint. Apple l'applique aux renouvellements à venir,
# sous 24 h, et laisse finir les délais déjà ouverts. Le réglage est relu après.
if action in ("grace", "grace-couper"):
    chemin = f"/v1/apps/{APP}/subscriptionGracePeriod"
    g = api("GET", chemin)["data"]
    dire("avant : " + json.dumps(g["attributes"]))
    voulu = ({"optIn": True, "sandboxOptIn": True, "duration": "SIXTEEN_DAYS", "renewalType": "ALL_RENEWALS"}
             if action == "grace" else {"optIn": False, "sandboxOptIn": False})
    if any(g["attributes"].get(k) != x for k, x in voulu.items()):
        api("PATCH", f"/v1/subscriptionGracePeriods/{g['id']}",
            {"data": {"type": "subscriptionGracePeriods", "id": g["id"], "attributes": voulu}})
    relu = api("GET", chemin)["data"]["attributes"]
    dire("après : " + json.dumps(relu))
    if any(relu.get(k) != x for k, x in voulu.items()):
        sys.exit("le réglage relu n'est pas celui demandé")
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


v, toutes = version_ios()
dire("versions iOS : " + ", ".join(f"{x['attributes']['versionString']} ({x['attributes']['appStoreState']})" for x in toutes))
b = le_build()
dire(f"build {version} ({build}) : " + (b["attributes"]["processingState"] if b else "absent"))
abos = abonnements()
for p in produits:
    s = abos.get(p)
    dire(f"produit {p} : " + (s["attributes"]["state"] if s else "introuvable"))

if action == "etat" and v:
    # Nouveautés en ligne, langue par langue ; comparées au JSON fourni s'il y en a un.
    attendu = json.loads(notes) if notes.lstrip().startswith("{") else {}
    for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]:
        loc, wn = l["attributes"]["locale"], (l["attributes"].get("whatsNew") or "").strip()
        verdict = "" if not attendu else (" : identique au texte fourni" if wn == (attendu.get(loc) or "").strip() else " : DIFFÉRENT du texte fourni")
        dire(f"nouveautés {loc} ({len(wn)} car.) « {wn[:60]}… »{verdict}")

MODIFIABLES = ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED")

if action == "retirer":
    if not v:
        sys.exit(f"version {version} introuvable")
    subs = api("GET", f"/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS"
                      "&filter[state]=WAITING_FOR_REVIEW,IN_REVIEW,UNRESOLVED_ISSUES&include=items&limit=10")
    retiree = False
    for sub in subs.get("data", []):
        items = api("GET", f"/v1/reviewSubmissions/{sub['id']}/items?include=appStoreVersion&limit=20")["data"]
        if any((i["relationships"].get("appStoreVersion", {}).get("data") or {}).get("id") == v["id"] for i in items):
            api("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"canceled": True}}})
            dire(f"version {version} retirée de l'examen (soumission {sub['id']}, état {sub['attributes']['state']})")
            retiree = True
    if not retiree:
        sys.exit(f"aucune soumission en cours pour la version {version}")
    for _ in range(20):
        time.sleep(15)
        etat = api("GET", f"/v1/appStoreVersions/{v['id']}")["data"]["attributes"]["appStoreState"]
        if etat in MODIFIABLES:
            break
    dire(f"état de la version {version} : {etat}")

if action == "preparer":
    if not v:
        m = next((x for x in toutes if x["attributes"]["appStoreState"] in MODIFIABLES), None)
        if m:
            ancienne = m["attributes"]["versionString"]
            v = api("PATCH", f"/v1/appStoreVersions/{m['id']}", {"data": {"type": "appStoreVersions", "id": m["id"],
                  "attributes": {"versionString": version}}})["data"]
            dire(f"version {ancienne} renommée en {version}")
    if not v:
        v = api("POST", "/v1/appStoreVersions", {"data": {"type": "appStoreVersions",
              "attributes": {"platform": "IOS", "versionString": version, "releaseType": "AFTER_APPROVAL"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"]
        dire(f"version {version} créée")
    for _ in range(60):
        b = le_build()
        if b and b["attributes"]["processingState"] == "VALID":
            break
        time.sleep(60)
    else:
        sys.exit("build pas encore traité par Apple après 60 min")
    api("PATCH", f"/v1/appStoreVersions/{v['id']}/relationships/build", {"data": {"type": "builds", "id": b["id"]}})
    dire(f"build {build} attaché à la version {version}")
    if notes:
        # Nouveautés : texte (fr-FR) ou JSON {"fr-FR": "...", "en-GB": "...", ...}
        try:
            parlangue = json.loads(notes) if notes.lstrip().startswith("{") else {"fr-FR": notes}
        except ValueError:
            sys.exit("nouveautés : JSON illisible")
        locs = api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]
        for l in locs:
            loc = l["attributes"]["locale"]
            texte = parlangue.get(loc) or parlangue.get(loc.split("-")[0])
            if texte:
                api("PATCH", f"/v1/appStoreVersionLocalizations/{l['id']}", {"data": {"type": "appStoreVersionLocalizations", "id": l["id"], "attributes": {"whatsNew": texte[:4000]}}})
                dire(f"nouveautés {loc} écrites")
            else:
                dire(f"nouveautés {loc} : aucun texte fourni, inchangées")

if action == "soumettre":
    if not v:
        sys.exit("version absente : lancer preparer d'abord")
    sub = api("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"]
    for p in produits:
        s = abos.get(p)
        if s and s["attributes"]["state"] in ("READY_TO_SUBMIT", "DEVELOPER_ACTION_NEEDED", "REJECTED"):
            api("POST", "/v1/subscriptionSubmissions", {"data": {"type": "subscriptionSubmissions",
                "relationships": {"subscription": {"data": {"type": "subscriptions", "id": s["id"]}}}}})
            dire(f"produit {p} joint à la prochaine version")
    api("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
        "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                          "appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
    api("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"submitted": True}}})
    dire(f"version {version} envoyée en revue")

with open(os.environ.get("GITHUB_STEP_SUMMARY", "/dev/null"), "a") as f:
    f.write("\n".join(resume) + "\n")
