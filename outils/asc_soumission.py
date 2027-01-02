"""App Store Connect : préparer puis soumettre une version iOS, par l'API
(clé du secret ASC_API_KEY_P8). Usage :
  python3 outils/asc_soumission.py etat|preparer|soumettre|retirer VERSION BUILD [fichier nouveautés] [produits séparés par des virgules]
- etat      : lit la version, le build, les produits ; ne change rien.
- retirer   : retire de l'examen la version VERSION (soumission en attente ou
              en cours d'examen) ; elle redevient modifiable.
- preparer  : renomme la version modifiable s'il y en a une (ex. 1.7.2 retirée
              de l'examen devient 1.8.0), sinon crée la version si elle manque, attache le build (attend qu'il soit
              traité), écrit les nouveautés fr-FR.
- sortie   : dit quand la version partira une fois acceptée. Avec une date dans
              « nouveautes » (heure ronde, temps universel, 2027-01-02T09:00:00+00:00) :
              pas avant elle ; avec « accord » : dès qu'Apple l'accepte.
- age / age-messagerie : lit / coche « Messaging and Chat » du classement par âge.
- abonnements : lit le nom des abonnements et le délai de grâce ; ne change rien.
- grace / grace-couper : règle le délai de grâce (16 jours, essais compris) / l'éteint.
- abonnements-textes : lit, version par version, le nom et la description des
              abonnements et du groupe dans chaque langue ; ne change rien.
- abonnements-langues : prépare ces textes en anglais, allemand et espagnol dans
              une nouvelle version de chaque abonnement ; rien ne part en revue.
- abonnements-envoyer : envoie ces versions préparées en revue.
- captures-etat / captures : liste / remplace les captures iPhone et iPad fr, en, de, es.
- renvoyer-verifier / renvoyer-captures : la version qui attend dans la file d'Apple prend de
              nouvelles captures et repart, en une seule commande (voir plus bas) ;
              « renvoyer-verifier » contrôle les images et l'état, sans rien toucher.
- renvoyer-build-verifier / renvoyer-build : la version qui attend dans la file d'Apple
              prend un autre build (et son numéro de version) et repart, en une commande ;
              textes et captures restent. Le premier contrôle, sans rien toucher.
- testflight : lit l'état TestFlight du build et des derniers builds ; ne change rien.
- fiche-etat / fiche-voir / fiche : lit, compare puis écrit nom, sous-titre,
              description, mots clés, texte promotionnel, copyright de la version
              et noms des abonnements (fichier stores/fiches/<nom>.json donné
              dans « nouveautes »).
- note-etat / note / note-remplacer : la note à l'examinateur de la version, et le nombre
              de pièces jointes. « note » pose le texte de « nouveautes » en tête et garde ce
              qui y était ; « note-remplacer » le met à la place (l'ancien reste, chiffré, dans
              ce journal). Rien d'autre de cette fiche (contact, compte d'essai) n'est demandé
              à Apple ni écrit ici.
- soumettre : ajoute les produits (abonnements) non encore approuvés et la
              version à une soumission, puis l'envoie en revue.
"""
import datetime, json, os, sys, time, urllib.error, urllib.request
import jwt

APP = "6737479478"
APPLE = os.environ.get("ASC_REPETITION") or "https://api.appstoreconnect.apple.com"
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
    # GET, PATCH et DELETE sont rejoués (5 essais, 30 s d'écart) sur une erreur 5xx ou un délai dépassé :
    # App Store Connect a des pannes qui vont et viennent. POST n'est jamais rejoué (doublon possible).
    essais = 5 if methode in ("GET", "PATCH", "DELETE") else 1
    for n in range(1, essais + 1):
        req = urllib.request.Request(APPLE + chemin, method=methode,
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


# « testflight » (lecture seule) : où en est le build VERSION (BUILD) dans
# TestFlight, et comment les derniers builds ont été distribués. Le journal est
# public : groupes sans leur nom ni leurs testeurs (type, distribution
# automatique, nombre de testeurs, builds qu'ils reçoivent).
if action == "testflight":
    b = le_build()
    if not b:
        sys.exit(f"build {version} ({build}) absent")
    a = b["attributes"]
    dire(f"build {version} ({build}) : {a.get('processingState')}, envoyé le {a.get('uploadedDate')}, "
         f"chiffrement non exempté={a.get('usesNonExemptEncryption')}, expiré={a.get('expired')}, public={a.get('buildAudienceType')}")
    d = api("GET", f"/v1/builds/{b['id']}/buildBetaDetail")["data"]["attributes"]
    dire(f"TestFlight : interne={d.get('internalBuildState')}, externe={d.get('externalBuildState')}, prévenir les testeurs={d.get('autoNotifyEnabled')}")
    groupes = []
    for n, g in enumerate(api("GET", f"/v1/apps/{APP}/betaGroups?limit=50")["data"], 1):
        ga = g["attributes"]
        testeurs = len(api("GET", f"/v1/betaGroups/{g['id']}/relationships/betaTesters?limit=200")["data"])
        builds = {x["id"] for x in api("GET", f"/v1/betaGroups/{g['id']}/relationships/builds?limit=200")["data"]}
        nom = f"groupe {n} ({'interne' if ga.get('isInternalGroup') else 'externe'})"
        groupes.append((nom, builds))
        dire(f"{nom} : distribution automatique={ga.get('hasAccessToAllBuilds')}, lien public={ga.get('publicLinkEnabled')}, "
             f"{testeurs} testeur(s), {len(builds)} build(s), build {build} dedans={b['id'] in builds}")
    r = api("GET", f"/v1/builds?filter[app]={APP}&sort=-uploadedDate&limit=6&include=preReleaseVersion,buildBetaDetail")
    inclus = {(x["type"], x["id"]): x["attributes"] for x in r.get("included", [])}
    for x in r["data"]:
        rel = x["relationships"]
        pv = inclus.get(("preReleaseVersions", (rel["preReleaseVersion"]["data"] or {}).get("id")), {})
        bd = inclus.get(("buildBetaDetails", (rel["buildBetaDetail"]["data"] or {}).get("id")), {})
        dans = [nom for nom, ids in groupes if x["id"] in ids] or ["aucun groupe"]
        dire(f"récent : {pv.get('version')} ({x['attributes']['version']}) {x['attributes']['processingState']}, "
             f"interne={bd.get('internalBuildState')}, externe={bd.get('externalBuildState')}, dans : {', '.join(dans)}")
    try:
        ind = len(api("GET", f"/v1/builds/{b['id']}/relationships/individualTesters?limit=200")["data"])
        dire(f"testeurs ajoutés un par un au build {build} : {ind}")
    except SystemExit as e:
        dire(f"testeurs ajoutés un par un : illisible ({str(e)[:120]})")
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# Captures par langue (stores/captures-ios/<fr|en|de|es>/) : ios-NN.jpg (iPhone
# 6,9 pouces, 1320 x 2868) et ipad-NN.jpg (iPad 13 pouces, 2048 x 2732), ou .png.
# « captures-etat » liste les jeux de captures de la version ; « captures »
# remplace les jeux APP_IPHONE_67 et APP_IPAD_PRO_3GEN_129 des fiches fr-FR,
# en-GB, en-US, de-DE, es-ES, et vide les jeux des autres tailles d'iPhone et
# d'iPad de ces fiches (anciennes images au nom Hortenia : Apple réduit alors
# les nouvelles). Une langue sans dossier ne change pas.
if action in ("captures", "captures-etat"):
    import hashlib, glob
    JEUX = {"APP_IPHONE_67": "ios", "APP_IPAD_PRO_3GEN_129": "ipad"}
    RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stores", "captures-ios")
    DOSSIERS = {"fr-FR": "fr", "en-GB": "en", "en-US": "us" if os.path.isdir(os.path.join(RACINE, "us")) else "en", "de-DE": "de", "es-ES": "es"}
    v, _ = version_ios()
    if not v:
        sys.exit(f"version {version} introuvable")
    dire(f"version {version} : {v['attributes']['appStoreState']}")

    def poser(jeu, f):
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

    for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]:
        loc = l["attributes"]["locale"]
        jeux = api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")["data"]
        for j in jeux:
            n = len(api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"])
            dire(f"{loc} : {j['attributes']['screenshotDisplayType']} = {n} captures")
        dossier = DOSSIERS.get(loc)
        if action != "captures" or not dossier:
            continue
        prevu = {t: sorted(glob.glob(os.path.join(RACINE, dossier, f"{p}-*.png")) + glob.glob(os.path.join(RACINE, dossier, f"{p}-*.jpg"))) for t, p in JEUX.items()}
        if not all(prevu.values()):
            sys.exit(f"{loc} : il manque des captures dans {dossier} ({', '.join(t for t, f in prevu.items() if not f)})")
        for j in jeux:
            t = j["attributes"]["screenshotDisplayType"]
            if t not in JEUX and (t.startswith("APP_IPHONE") or t.startswith("APP_IPAD")):
                for c in api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"]:
                    api("DELETE", f"/v1/appScreenshots/{c['id']}")
                dire(f"{loc} : {t} vidé (Apple réduit les nouvelles captures)")
        for t, fichiers in prevu.items():
            jeu = next((j for j in jeux if j["attributes"]["screenshotDisplayType"] == t), None)
            if not jeu:
                jeu = api("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets", "attributes": {"screenshotDisplayType": t},
                          "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": l["id"]}}}}})["data"]
            for c in api("GET", f"/v1/appScreenshotSets/{jeu['id']}/appScreenshots?limit=50")["data"]:
                api("DELETE", f"/v1/appScreenshots/{c['id']}")
            for f in fichiers:
                poser(jeu, f)
            dire(f"{loc} : {t} = {len(fichiers)} captures posées ({dossier})")
    # Contrôle : Apple traite chaque image ; une image refusée reste en erreur.
    if action == "captures":
        time.sleep(20)
        for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]:
            if l["attributes"]["locale"] not in DOSSIERS:
                continue
            for j in api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")["data"]:
                etats = [str((c["attributes"].get("assetDeliveryState") or {}).get("state")) for c in api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"]]
                if etats:
                    dire(f"contrôle {l['attributes']['locale']} {j['attributes']['screenshotDisplayType']} : " + ", ".join(f"{e} {etats.count(e)}" for e in sorted(set(etats))))
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)


# Une version dans la file d'Apple : retrouver son envoi, l'en sortir, l'y remettre.
MODIFIABLES = ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED")
ATTENTE = float(os.environ.get("ASC_ATTENTE", "5"))
LANGUES_IOS = {"fr-FR", "en-GB", "en-US", "de-DE", "es-ES"}


def etat_de(v):
    return api("GET", f"/v1/appStoreVersions/{v['id']}")["data"]["attributes"]["appStoreState"]


def langues_de(v):
    """Les cinq langues de la fiche, toutes avec leurs nouveautés ; sinon rien n'est touché."""
    langues = {l["attributes"]["locale"]: l for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]}
    if set(langues) != LANGUES_IOS:
        sys.exit(f"langues inattendues : {sorted(langues)}. Rien n'a été touché.")
    vides = [c for c, l in langues.items() if not (l["attributes"].get("whatsNew") or "").strip()]
    if vides:
        sys.exit(f"nouveautés vides : {vides}. Rien n'a été touché.")
    return langues


def envoi_de(v):
    subs = api("GET", f"/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS"
                      "&filter[state]=READY_FOR_REVIEW,WAITING_FOR_REVIEW,IN_REVIEW,UNRESOLVED_ISSUES&limit=10")["data"]
    for sub in subs:
        items = api("GET", f"/v1/reviewSubmissions/{sub['id']}/items?include=appStoreVersion&limit=20")["data"]
        if any((i["relationships"].get("appStoreVersion", {}).get("data") or {}).get("id") == v["id"] for i in items):
            return sub, len(items)
    return None, 0


def envoi_attendu(v, etat):
    """L'envoi de cette version seule, encore en attente ; None si elle est déjà sortie de la file."""
    if etat not in (*MODIFIABLES, "WAITING_FOR_REVIEW"):
        sys.exit(f"version {v['attributes']['versionString']} : {etat}. Rien n'a été touché.")
    sub, nombre = envoi_de(v)
    dire(f"envoi en revue : {sub['id']} ({sub['attributes']['state']}, {nombre} élément(s))" if sub else "envoi en revue : aucun")
    if etat == "WAITING_FOR_REVIEW" and (not sub or sub["attributes"]["state"] != "WAITING_FOR_REVIEW" or nombre != 1):
        sys.exit("l'envoi en revue n'est pas celui attendu. Rien n'a été touché.")
    return sub


def sortir_de_la_file(v, sub, depart):
    api("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"canceled": True}}})
    for _ in range(120):
        etat = etat_de(v)
        if etat in MODIFIABLES:
            break
        time.sleep(ATTENTE)
    if etat not in MODIFIABLES:
        sys.exit(f"dix minutes après le retrait, la version est {etat}")
    dire(f"version {v['attributes']['versionString']} retirée de la file ({etat}), {time.time() - depart:.0f} s")


def remettre_dans_la_file(v, depart, fait):
    """La version repart ; Apple refuse parfois quelques secondes, le temps de finir le retrait."""
    def insister(quoi, faire):
        for n in range(1, 41):
            try:
                return faire()
            except SystemExit as e:
                print(f"{quoi} : {str(e)[:300]} (essai {n})")
                if n == 40:
                    sys.exit(f"{quoi} : refusé 40 fois. La version est retirée, {fait} : lancer « soumettre ». {str(e)[:600]}")
                time.sleep(ATTENTE)

    def ouvrir():
        ouverts = api("GET", f"/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS&filter[state]=READY_FOR_REVIEW&limit=10")["data"]
        for o in ouverts:
            if not api("GET", f"/v1/reviewSubmissions/{o['id']}/items?limit=20")["data"]:
                return o, False
        s, _ = envoi_de(v)
        if s:
            return s, True
        return api("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
                   "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"], False

    neuf, dedans = insister("envoi ouvert", ouvrir)
    if not dedans:
        insister("version jointe", lambda: api("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
            "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": neuf["id"]}},
                              "appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}}))
    insister("envoi", lambda: api("PATCH", f"/v1/reviewSubmissions/{neuf['id']}", {"data": {"type": "reviewSubmissions", "id": neuf["id"], "attributes": {"submitted": True}}}))
    for _ in range(24):
        etat = etat_de(v)
        if etat not in MODIFIABLES:
            break
        time.sleep(ATTENTE)
    dire(f"version {version} renvoyée ({etat}, envoi {neuf['id']}) : hors de la file pendant {time.time() - depart:.0f} s")
    noter_et_sortir(0 if etat not in MODIFIABLES else "la version n'est pas repartie")


def noter_et_sortir(code=0):
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(code)


# « renvoyer-build » (oui de Pierre du 25/12/2026, pour la 2.1.1) : la version qui
# attend dans la file d'Apple prend le build BUILD et le numéro VERSION, puis
# repart. Ses textes, ses nouveautés et ses captures restent les siens.
# - Rien n'est retiré tant qu'Apple n'a pas fini de traiter le nouveau build.
# - Une version qu'Apple examine déjà (IN_REVIEW), ou acceptée, n'est pas touchée.
# - Rejouable : arrêtée après le retrait, la commande reprend où elle en était.
# « renvoyer-build-verifier » contrôle tout cela sans rien toucher.
if action in ("renvoyer-build", "renvoyer-build-verifier"):
    b = le_build()
    if not b or b["attributes"]["processingState"] != "VALID" or b["attributes"].get("expired"):
        sys.exit(f"build {version} ({build}) : {b['attributes']['processingState'] if b else 'absent'}. Rien n'a été touché.")
    dire(f"build {version} ({build}) : prêt")
    FINIES = ("READY_FOR_SALE", "REPLACED_WITH_NEW_VERSION", "REMOVED_FROM_SALE", "DEVELOPER_REMOVED_FROM_SALE")
    ouvertes = [x for x in version_ios()[1] if x["attributes"]["appStoreState"] not in FINIES]
    if len(ouvertes) != 1:
        sys.exit(f"{len(ouvertes)} version(s) en cours au lieu d'une : passer par « preparer » puis « soumettre ». Rien n'a été touché.")
    v = ouvertes[0]
    etat = v["attributes"]["appStoreState"]
    dire(f"version {v['attributes']['versionString']} : {etat}, sortie {v['attributes'].get('releaseType')}")
    sub = envoi_attendu(v, etat)
    langues = langues_de(v)

    def compter_captures():
        nombre = {}
        for c, l in langues.items():
            for j in api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")["data"]:
                images = api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"]
                nombre[c, j["attributes"]["screenshotDisplayType"]] = sum((x["attributes"].get("assetDeliveryState") or {}).get("state") == "COMPLETE" for x in images)
        return nombre

    captures = compter_captures()
    maigres = [f"{c} {t}" for c in LANGUES_IOS for t in ("APP_IPHONE_67", "APP_IPAD_PRO_3GEN_129") if captures.get((c, t), 0) < 3]
    if maigres:
        sys.exit(f"captures manquantes : {sorted(maigres)}. Rien n'a été touché.")
    dire(f"captures : {sum(captures.values())} dans {len(captures)} jeux, elles restent")
    if action == "renvoyer-build-verifier":
        dire("tout est prêt, rien n'a été touché")
        noter_et_sortir()

    depart = time.time()
    if etat == "WAITING_FOR_REVIEW":
        sortir_de_la_file(v, sub, depart)
    if v["attributes"]["versionString"] != version:
        api("PATCH", f"/v1/appStoreVersions/{v['id']}", {"data": {"type": "appStoreVersions", "id": v["id"], "attributes": {"versionString": version}}})
    api("PATCH", f"/v1/appStoreVersions/{v['id']}/relationships/build", {"data": {"type": "builds", "id": b["id"]}})
    relue = api("GET", f"/v1/appStoreVersions/{v['id']}")["data"]["attributes"]["versionString"]
    attache = api("GET", f"/v1/appStoreVersions/{v['id']}/build")["data"]
    if relue != version or not attache or attache["id"] != b["id"]:
        sys.exit(f"relue {relue}, build {attache and attache['attributes']['version']} : la version est retirée, à reprendre à la main")
    dire(f"version {version}, build {build} attaché")
    if compter_captures() != captures:
        sys.exit("les captures ont bougé : la version est retirée, à reprendre à la main")
    remettre_dans_la_file(v, depart, f"le build {build} est attaché")


# « renvoyer-captures » (oui de Pierre du 25/12/2026) : la version VERSION attend
# dans la file d'Apple, ses captures sont fermées. Une seule commande la retire,
# pose les nouvelles et la renvoie, pour qu'elle reste dehors quelques minutes.
# - Rien n'est retiré tant que toutes les images ne sont pas bonnes sur place :
#   nombre, noms, format, dimensions, mêmes images dans chaque langue.
# - Une version qu'Apple examine déjà (IN_REVIEW), ou acceptée, n'est pas touchée.
# - Rejouable : arrêtée après le retrait, la commande reprend où elle en était.
# - Une sorte d'écran sans nouvelle image dans aucune langue garde les siennes.
if action in ("renvoyer-captures", "renvoyer-verifier"):
    import glob, hashlib, struct
    from concurrent.futures import ThreadPoolExecutor
    RACINE = os.environ.get("CAPTURES_IOS") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stores", "captures-ios")
    DOSSIERS = {"fr-FR": "fr", "en-GB": "en", "en-US": "us" if os.path.isdir(os.path.join(RACINE, "us")) else "en", "de-DE": "de", "es-ES": "es"}
    FORMATS = {"APP_IPHONE_67": ("ios", {(1320, 2868), (1290, 2796)}), "APP_IPAD_PRO_3GEN_129": ("ipad", {(2064, 2752), (2048, 2732)})}

    def dimensions(f):
        # largeur et hauteur d'un JPEG, lues dans son entête
        d = open(f, "rb").read()
        if d[:2] != b"\xff\xd8":
            sys.exit(f"{f} : pas un JPEG")
        i = 2
        while i < len(d) - 9:
            if d[i] != 0xFF:
                break
            m = d[i + 1]
            if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
                h, l, n = struct.unpack(">HHB", d[i + 5:i + 10])
                if n != 3:
                    sys.exit(f"{f} : {n} couleurs au lieu de 3")
                return l, h
            i += 2 + struct.unpack(">H", d[i + 2:i + 4])[0]
        sys.exit(f"{f} : dimensions illisibles")

    # 1. les images, avant tout le reste
    images = {}
    for sorte, (debut, tailles) in FORMATS.items():
        par_langue = {d: sorted(glob.glob(os.path.join(RACINE, d, f"{debut}-*.jpg"))) for d in dict.fromkeys(DOSSIERS.values())}
        if not any(par_langue.values()):
            dire(f"{sorte} : aucune nouvelle image, celles d'Apple restent")
            continue
        noms = {d: [os.path.basename(f) for f in l] for d, l in par_langue.items()}
        nombres = {len(l) for l in noms.values()}
        if len(nombres) != 1 or not 3 <= max(nombres) <= 10:
            sys.exit(f"{sorte} : pas le même nombre d'images partout, ou pas entre 3 et 10 : " + ", ".join(f"{d} {len(l)}" for d, l in noms.items()))
        suite = [f"{debut}-{n:02d}.jpg" for n in range(1, max(nombres) + 1)]
        for d, l in noms.items():
            if l != suite:
                sys.exit(f"{sorte} {d} : noms inattendus {l}")
        toutes_tailles = {dimensions(f) for l in par_langue.values() for f in l}
        if len(toutes_tailles) != 1 or not toutes_tailles <= tailles:
            sys.exit(f"{sorte} : dimensions refusées {sorted(toutes_tailles)}")
        lourdes = [f for l in par_langue.values() for f in l if os.path.getsize(f) > 8_000_000]
        if lourdes:
            sys.exit(f"{sorte} : images de plus de 8 Mo : {lourdes}")
        images[sorte] = par_langue
        dire(f"{sorte} : {max(nombres)} images dans {', '.join(par_langue)}, {toutes_tailles.pop()}")
    if not images:
        sys.exit("aucune nouvelle image")

    # 2. la version, chez Apple
    v, _ = version_ios()
    if not v:
        sys.exit(f"version {version} introuvable")
    etat = v["attributes"]["appStoreState"]
    dire(f"version {version} : {etat}, sortie {v['attributes'].get('releaseType')}")
    if etat not in (*MODIFIABLES, "WAITING_FOR_REVIEW"):
        sys.exit(f"version {version} : {etat}. Rien n'a été touché.")
    attache = api("GET", f"/v1/appStoreVersions/{v['id']}/build")["data"]
    if not attache or attache["attributes"]["version"] != build:
        sys.exit(f"le build attaché n'est pas le {build} : {attache and attache['attributes']['version']}. Rien n'a été touché.")
    langues = langues_de(v)
    sub = envoi_attendu(v, etat)
    if action == "renvoyer-verifier":
        dire("tout est prêt, rien n'a été touché")
        noter_et_sortir()

    # 3. la version sort de la file
    depart = time.time()
    if etat == "WAITING_FOR_REVIEW":
        sortir_de_la_file(v, sub, depart)

    # 4. les captures, chaque jeu à la suite, les jeux en même temps
    def poser(jeu, f):
        donnees = open(f, "rb").read()
        c = api("POST", "/v1/appScreenshots", {"data": {"type": "appScreenshots", "attributes": {"fileName": os.path.basename(f), "fileSize": len(donnees)},
                "relationships": {"appScreenshotSet": {"data": {"type": "appScreenshotSets", "id": jeu}}}}})["data"]
        for op in c["attributes"]["uploadOperations"]:
            morceau = donnees[op["offset"]:op["offset"] + op["length"]]
            req = urllib.request.Request(op["url"], data=morceau, method=op["method"],
                                         headers={h["name"]: h["value"] for h in op.get("requestHeaders", [])})
            urllib.request.urlopen(req, timeout=120).read()
        api("PATCH", f"/v1/appScreenshots/{c['id']}", {"data": {"type": "appScreenshots", "id": c["id"],
            "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(donnees).hexdigest()}}})

    def captures_de(jeu):
        return api("GET", f"/v1/appScreenshotSets/{jeu}/appScreenshots?limit=50")["data"]

    def refaire(tache):
        locale, sorte = tache
        fichiers = images[sorte][DOSSIERS[locale]]
        voulus = [(os.path.basename(f), hashlib.md5(open(f, "rb").read()).hexdigest()) for f in fichiers]
        dernier = None
        for _ in range(3):
            try:
                jeux = api("GET", f"/v1/appStoreVersionLocalizations/{langues[locale]['id']}/appScreenshotSets?limit=50")["data"]
                jeu = next((j["id"] for j in jeux if j["attributes"]["screenshotDisplayType"] == sorte), None)
                if not jeu:
                    jeu = api("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets", "attributes": {"screenshotDisplayType": sorte},
                              "relationships": {"appStoreVersionLocalization": {"data": {"type": "appStoreVersionLocalizations", "id": langues[locale]["id"]}}}}})["data"]["id"]
                la = captures_de(jeu)
                if [(c["attributes"]["fileName"], c["attributes"].get("sourceFileChecksum")) for c in la] != voulus:
                    for c in la:
                        api("DELETE", f"/v1/appScreenshots/{c['id']}", ok404=True)
                    for f in fichiers:
                        poser(jeu, f)
                # Apple traite chaque image : toutes finies, dans l'ordre
                for _ in range(120):
                    la = captures_de(jeu)
                    etats = [(c["attributes"].get("assetDeliveryState") or {}).get("state") for c in la]
                    if "FAILED" in etats or etats and all(e == "COMPLETE" for e in etats):
                        break
                    time.sleep(ATTENTE)
                noms = [c["attributes"]["fileName"] for c in la]
                if all(e == "COMPLETE" for e in etats) and noms == [n for n, _ in voulus]:
                    return f"{locale} : {sorte} = {len(noms)} captures, toutes traitées, dans l'ordre"
                dernier = f"{noms} {etats} " + str([(c["attributes"].get("assetDeliveryState") or {}).get("errors") for c in la])[:600]
                for c in la:
                    api("DELETE", f"/v1/appScreenshots/{c['id']}", ok404=True)
            except (SystemExit, urllib.error.URLError, TimeoutError, OSError) as e:
                dernier = str(e)[:600]
            print(f"{locale} {sorte} : à refaire ({dernier})")
            time.sleep(ATTENTE)
        raise RuntimeError(f"{locale} {sorte} : trois essais sans succès ({dernier})")

    taches = [(c, s) for s in images for c in DOSSIERS]
    with ThreadPoolExecutor(max_workers=5) as atelier:
        for fini in [atelier.submit(refaire, t) for t in taches]:
            dire(fini.result())
    dire(f"captures posées, {time.time() - depart:.0f} s")

    # les autres tailles d'iPhone et d'iPad, si une fiche en garde : vidées, Apple réduit les nouvelles
    for locale, l in langues.items():
        for j in api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appScreenshotSets?limit=50")["data"]:
            t = j["attributes"]["screenshotDisplayType"]
            if t in FORMATS or not any(t.startswith("APP_" + s.split("_")[1]) for s in images):
                continue
            vieilles = captures_de(j["id"])
            for c in vieilles:
                api("DELETE", f"/v1/appScreenshots/{c['id']}", ok404=True)
            if vieilles:
                dire(f"{locale} : {t} vidé")

    # 5. la version repart
    remettre_dans_la_file(v, depart, "ses captures sont posées")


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


# Fiche de l'app (sortie de la 2.0.0 au nom Vernelia, 13/12 : nom choisi par
# Pierre, « Vernelia : Jardin et Plantes »). Trois actions :
# - fiche-etat (lecture seule) : nom et sous-titre de chaque fiche (appInfos),
#   description, mots clés, texte promotionnel et nouveautés de la version
#   VERSION (sinon de la dernière en vente), noms des abonnements et de leur
#   groupe. Le tout en JSON compressé (gzip puis base64) sur une ligne FICHE64,
#   à relire hors du job.
# - fiche-voir : compare stores/fiches/<fichier>.json (nom donné dans
#   « nouveautes ») aux textes en ligne et dit ce qui changerait, avec les
#   longueurs ; ne change rien.
# - fiche : écrit ces changements. Nom, sous-titre, description et mots clés
#   seulement sur une fiche et une version modifiables ; le texte promotionnel
#   à tout moment.
if action in ("fiche-etat", "fiche-voir", "fiche"):
    import base64, gzip
    EDITABLES = ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED")
    LIMITES = {"name": 30, "subtitle": 30, "keywords": 100, "description": 4000, "promotionalText": 170,
               "customAppName": 30}
    infos = []
    for i in api("GET", f"/v1/apps/{APP}/appInfos?limit=10")["data"]:
        etat = i["attributes"].get("state") or i["attributes"].get("appStoreState")
        locs = api("GET", f"/v1/appInfos/{i['id']}/appInfoLocalizations?limit=50")["data"]
        infos.append({"id": i["id"], "etat": etat, "locs": locs})
    v, toutes = version_ios()
    if not v and action == "fiche-etat":
        v = next((x for x in toutes if x["attributes"]["appStoreState"] == "READY_FOR_SALE"), None)
    vlocs = api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"] if v else []
    groupes, abos_l = [], []
    for g in api("GET", f"/v1/apps/{APP}/subscriptionGroups?limit=50")["data"]:
        glocs = api("GET", f"/v1/subscriptionGroups/{g['id']}/subscriptionGroupLocalizations?limit=50")["data"]
        groupes.append({"id": g["id"], "nom": g["attributes"].get("referenceName"), "locs": glocs})
        for s in api("GET", f"/v1/subscriptionGroups/{g['id']}/subscriptions?limit=50")["data"]:
            slocs = api("GET", f"/v1/subscriptions/{s['id']}/subscriptionLocalizations?limit=50")["data"]
            abos_l.append({"id": s["id"], "productId": s["attributes"]["productId"], "etat": s["attributes"]["state"], "locs": slocs})

    if action == "fiche-etat":
        a = lambda l, champs: {k: l["attributes"].get(k) for k in champs}
        sortie = {
            "appInfos": [{"id": i["id"], "etat": i["etat"], "locales": {l["attributes"]["locale"]: a(l, ("name", "subtitle", "privacyPolicyUrl")) for l in i["locs"]}} for i in infos],
            "version": {"version": v["attributes"]["versionString"] if v else None, "etat": v["attributes"]["appStoreState"] if v else None,
                        "copyright": v["attributes"].get("copyright") if v else None,
                        "locales": {l["attributes"]["locale"]: a(l, ("description", "keywords", "promotionalText", "whatsNew", "marketingUrl", "supportUrl")) for l in vlocs}},
            "groupes": [{"id": g["id"], "nom": g["nom"], "locales": {l["attributes"]["locale"]: a(l, ("name", "customAppName", "state")) for l in g["locs"]}} for g in groupes],
            "abonnements": [{"id": s["id"], "productId": s["productId"], "etat": s["etat"], "locales": {l["attributes"]["locale"]: a(l, ("name", "description", "state")) for l in s["locs"]}} for s in abos_l],
        }
        for i in sortie["appInfos"]:
            dire(f"fiche {i['etat']} : {len(i['locales'])} langues ; " + ", ".join(f"{k} « {(x['name'] or '')} »" for k, x in sorted(i["locales"].items())[:6]))
        dire(f"version {sortie['version']['version']} ({sortie['version']['etat']}) : {len(vlocs)} langues : " + ", ".join(sorted(sortie["version"]["locales"])))
        for i in sortie["appInfos"]:
            for k, x in sorted(i["locales"].items()):
                dire(f"fiche {i['etat']} {k} : confidentialité {x['privacyPolicyUrl']}")
        for k, x in sorted(sortie["version"]["locales"].items()):
            dire(f"version {k} : site {x['marketingUrl']} ; assistance {x['supportUrl']}")
        dire(f"copyright de la version {sortie['version']['version']} : « {sortie['version']['copyright'] or ''} »")
        for s in sortie["abonnements"]:
            dire(f"abonnement {s['productId']} ({s['etat']}) : " + ", ".join(f"{k} « {x['name']} »" for k, x in sorted(s["locales"].items())[:4]))
        print("FICHE64 " + base64.b64encode(gzip.compress(json.dumps(sortie, ensure_ascii=False).encode())).decode())
        open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
        sys.exit(0)

    # fiche-voir et fiche : le fichier voulu, sous stores/fiches/ seulement
    nom = os.path.basename(notes.strip())
    if not nom.endswith(".json") or nom != notes.strip():
        sys.exit("nouveautes : donner seulement le nom d'un fichier .json de stores/fiches/")
    voulu = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stores", "fiches", nom)))
    ecrire = action == "fiche"
    erreurs, changes = [], 0

    def appliquer(quoi, ident, type_api, chemin, actuel, cible, champs, modifiable):
        global changes
        diff = {}
        for k in champs:
            if k not in cible:
                continue
            nouveau = cible[k]
            if (actuel.get(k) or "") == (nouveau or ""):
                continue
            if k in LIMITES and len(nouveau or "") > LIMITES[k]:
                erreurs.append(f"{quoi} {k} : {len(nouveau)} caractères, limite {LIMITES[k]}")
                continue
            diff[k] = nouveau
        if not diff:
            return
        for k, x in diff.items():
            avant = (actuel.get(k) or "").replace("\n", " ")
            dire(f"{quoi} {k} ({len(actuel.get(k) or '')} → {len(x or '')}) : « {avant[:70]} » → « {(x or '').replace(chr(10), ' ')[:70]} »")
        if ecrire:
            if not modifiable(diff):
                erreurs.append(f"{quoi} : pas modifiable maintenant ({', '.join(diff)})")
                return
            api("PATCH", f"{chemin}/{ident}", {"data": {"type": type_api, "id": ident, "attributes": diff}})
        changes += len(diff)

    info = next((i for i in infos if i["etat"] in EDITABLES), None)
    if voulu.get("appInfo") and not info:
        erreurs.append("aucune fiche modifiable (préparer la version d'abord)")
    for loc, cible in (voulu.get("appInfo") or {}).items():
        l = next((x for x in (info["locs"] if info else []) if x["attributes"]["locale"] == loc), None)
        if not l:
            dire(f"fiche {loc} : langue absente du store, ignorée"); continue
        appliquer(f"fiche {loc}", l["id"], "appInfoLocalizations", "/v1/appInfoLocalizations", l["attributes"], cible, ("name", "subtitle", "privacyPolicyUrl"), lambda d: True)
    v_modifiable = bool(v) and v["attributes"]["appStoreState"] in EDITABLES
    for loc, cible in (voulu.get("version") or {}).items():
        l = next((x for x in vlocs if x["attributes"]["locale"] == loc), None)
        if not l:
            dire(f"version {loc} : langue absente de la version {version}, ignorée"); continue
        appliquer(f"version {loc}", l["id"], "appStoreVersionLocalizations", "/v1/appStoreVersionLocalizations", l["attributes"], cible,
                  ("description", "keywords", "promotionalText", "marketingUrl", "supportUrl"), lambda d: v_modifiable or set(d) == {"promotionalText"})
    # Copyright (champ de la version, pas d'une langue) : « 2026 Vernelia »
    # demandé par Pierre le 16/12. Seulement sur une version modifiable : une
    # nouvelle version reprend celui de la précédente, d'où « fiche » après « preparer ».
    if "copyright" in voulu:
        if not v:
            erreurs.append(f"copyright : version {version} absente (lancer preparer d'abord)")
        else:
            appliquer(f"version {version}", v["id"], "appStoreVersions", "/v1/appStoreVersions", v["attributes"],
                      {"copyright": voulu["copyright"]}, ("copyright",), lambda d: v_modifiable)
    for g in groupes:
        for loc, cible in (voulu.get("groupes") or {}).items():
            l = next((x for x in g["locs"] if x["attributes"]["locale"] == loc), None)
            if l:
                appliquer(f"groupe {g['nom']} {loc}", l["id"], "subscriptionGroupLocalizations", "/v1/subscriptionGroupLocalizations", l["attributes"], cible, ("name", "customAppName"), lambda d: True)
    for s in abos_l:
        for loc, cible in ((voulu.get("abonnements") or {}).get(s["productId"]) or {}).items():
            l = next((x for x in s["locs"] if x["attributes"]["locale"] == loc), None)
            if l and l["attributes"].get("state") in ("APPROVED", "ACTIVE"):
                # Apple refuse (409) de modifier par l'API une langue d'abonnement déjà approuvée :
                # signalé sans échec, à changer dans App Store Connect (envoyé avec la version suivante).
                if any((l["attributes"].get(k) or "") != (cible.get(k) or "") for k in ("name", "description") if k in cible):
                    dire(f"abonnement {s['productId']} {loc} : approuvé, non modifiable par l'API ; « {l['attributes'].get('name')} » reste")
            elif l:
                appliquer(f"abonnement {s['productId']} {loc}", l["id"], "subscriptionLocalizations", "/v1/subscriptionLocalizations", l["attributes"], cible, ("name", "description"), lambda d: True)
    dire(f"{changes} champs {'écrits' if ecrire else 'à changer'} ; {len(erreurs)} erreurs")
    for e in erreurs:
        dire("ERREUR " + e)
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(1 if erreurs else 0)


v, toutes = version_ios()
dire("versions iOS : " + ", ".join(f"{x['attributes']['versionString']} ({x['attributes']['appStoreState']})" for x in toutes))
b = le_build()
dire(f"build {version} ({build}) : " + (b["attributes"]["processingState"] if b else "absent"))
abos = abonnements()
for p in produits:
    s = abos.get(p)
    dire(f"produit {p} : " + (s["attributes"]["state"] if s else "introuvable"))

# « pages-etat » (lecture seule) : ce que la page de l'App Store montre en plus des images de la version :
# films d'aperçu, tests de page, pages personnalisées, événements, achats mis en avant. Une image retirée
# de la version peut rester dans l'un d'eux.
if action == "pages-etat":
    def images(chemin):
        vus = []
        for j in api("GET", f"{chemin}/appScreenshotSets?limit=50")["data"]:
            noms = [x["attributes"].get("fileName") for x in api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"]]
            vus.append(f"{j['attributes'].get('screenshotDisplayType')} {len(noms)} ({', '.join(noms[:2])}…)" if noms else f"{j['attributes'].get('screenshotDisplayType')} 0")
        return " ; ".join(vus) or "aucune image propre"

    for x in toutes[:3]:
        films = 0
        for l in api("GET", f"/v1/appStoreVersions/{x['id']}/appStoreVersionLocalizations?limit=50")["data"]:
            for j in api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appPreviewSets?limit=50")["data"]:
                films += len(api("GET", f"/v1/appPreviewSets/{j['id']}/appPreviews?limit=50")["data"])
        dire(f"version {x['attributes']['versionString']} ({x['attributes']['appStoreState']}) : {films} film(s) d'aperçu")
    essais = api("GET", f"/v1/apps/{APP}/appStoreVersionExperimentsV2?limit=50")["data"]
    dire(f"tests de page : {len(essais)}")
    for t in essais:
        t = t["attributes"]
        dire(f"  « {t.get('name')} » : {t.get('state')}, du {t.get('startDate')} au {t.get('endDate')}")
    pages = api("GET", f"/v1/apps/{APP}/appCustomProductPages?limit=50")["data"]
    dire(f"pages personnalisées : {len(pages)}")
    for pg in pages:
        dire(f"  « {pg['attributes'].get('name')} » : {'visible' if pg['attributes'].get('visible') else 'cachée'}")
        for pv in api("GET", f"/v1/appCustomProductPages/{pg['id']}/appCustomProductPageVersions?limit=10")["data"]:
            locs = api("GET", f"/v1/appCustomProductPageVersions/{pv['id']}/appCustomProductPageLocalizations?limit=50")["data"]
            dire(f"    version {pv['attributes'].get('version')} ({pv['attributes'].get('state')}) : {len(locs)} langues")
            for l in locs[:6]:
                dire(f"      {l['attributes'].get('locale')} : {images('/v1/appCustomProductPageLocalizations/' + l['id'])} ; texte : {l['attributes'].get('promotionalText') or 'aucun'}")
    faits = api("GET", f"/v1/apps/{APP}/appEvents?limit=50")["data"]
    dire(f"événements : {len(faits)}")
    for f in faits:
        dire(f"  « {f['attributes'].get('referenceName')} » : {f['attributes'].get('eventState')}")
    mis = api("GET", f"/v1/apps/{APP}/promotedPurchases?limit=50")["data"]
    dire(f"achats mis en avant : {len(mis)}")
    open(os.environ.get("GITHUB_STEP_SUMMARY", os.devnull), "a").write("\n".join(resume) + "\n")
    sys.exit(0)

if action == "etat" and v:
    # Nouveautés en ligne, langue par langue ; comparées au JSON fourni s'il y en a un.
    attendu = json.loads(notes) if notes.lstrip().startswith("{") else {}
    for l in api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations?limit=50")["data"]:
        loc, wn = l["attributes"]["locale"], (l["attributes"].get("whatsNew") or "").strip()
        verdict = "" if not attendu else (" : identique au texte fourni" if wn == (attendu.get(loc) or "").strip() else " : DIFFÉRENT du texte fourni")
        dire(f"nouveautés {loc} ({len(wn)} car.) « {wn[:60]}… »{verdict}")

if action == "sortie":
    if not v:
        sys.exit(f"version {version} introuvable")
    if notes == "maintenant":
        # Acceptée, et l'heure prévue est passée sans qu'Apple la sorte : le bouton « Publier cette version ».
        if etat_de(v) != "PENDING_DEVELOPER_RELEASE":
            sys.exit(f"rien à sortir : {etat_de(v)}")
        api("POST", "/v1/appStoreVersionReleaseRequests", {"data": {"type": "appStoreVersionReleaseRequests", "relationships": {
            "appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
        dire(f"sortie de la {version} demandée")
    elif notes:
        if notes == "accord":
            voulu = {"releaseType": "AFTER_APPROVAL", "earliestReleaseDate": None}
        else:
            # Apple ne prend qu'une heure ronde ; une date passée partirait aussitôt.
            quand = datetime.datetime.strptime(notes, "%Y-%m-%dT%H:00:00+00:00")
            if quand.replace(tzinfo=datetime.timezone.utc) <= datetime.datetime.now(datetime.timezone.utc):
                sys.exit(f"{notes} est déjà passé")
            voulu = {"releaseType": "SCHEDULED", "earliestReleaseDate": notes}
        api("PATCH", f"/v1/appStoreVersions/{v['id']}", {"data": {"type": "appStoreVersions", "id": v["id"], "attributes": voulu}})
    a = api("GET", f"/v1/appStoreVersions/{v['id']}")["data"]["attributes"]
    dire(f"sortie de la {version} : {a.get('releaseType')}, pas avant {a.get('earliestReleaseDate')}, état {a.get('appStoreState')}")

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

if action in ("note", "note-etat", "note-remplacer"):
    if not v:
        sys.exit("version absente : lancer preparer d'abord")
    d = api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail?fields[appStoreReviewDetails]=notes", ok404=True)
    fiche = (d or {}).get("data")
    avant = ((fiche or {}).get("attributes", {}).get("notes") or "").strip()
    dire(f"note à l'examinateur : {len(avant)} caractères" + ("" if fiche else " (pas encore de fiche)"))
    if avant:
        # Elle peut nommer un compte d'essai : jamais en clair dans ce journal public. Même chiffrement
        # que outils/chiffrer.sh, lisible avec la clé privée du README.
        import base64, secrets, subprocess
        cle = secrets.token_hex(32)
        print(f"::add-mask::{cle}")
        publique = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cle_publique.pem")
        boite = subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", publique, "-pkeyopt", "rsa_padding_mode:oaep"],
                               input=cle.encode(), capture_output=True, check=True).stdout
        texte = subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-pass", f"pass:{cle}"],
                               input=avant.encode(), capture_output=True, check=True).stdout
        print("NOTE64 " + base64.b64encode(boite).decode() + " " + base64.b64encode(texte).decode())
    if fiche:
        jointes = api("GET", f"/v1/appStoreReviewDetails/{fiche['id']}/appStoreReviewAttachments?limit=10", ok404=True)
        dire(f"pièces jointes : {len((jointes or {}).get('data') or [])}")
    if action in ("note", "note-remplacer"):
        if not notes:
            sys.exit("note vide : rien n'est écrit")
        if etat_de(v) not in MODIFIABLES:
            sys.exit(f"la version {version} ne se modifie plus : {etat_de(v)}")
        if notes == avant or (action == "note" and notes in avant):
            dire("ce texte y est déjà, rien à écrire")
        else:
            voulu = notes + ("\n\n" + avant if avant and action == "note" else "")
            if len(voulu) > 4000:
                sys.exit(f"note trop longue : {len(voulu)} caractères, 4 000 au plus")
            if fiche:
                api("PATCH", f"/v1/appStoreReviewDetails/{fiche['id']}", {"data": {"type": "appStoreReviewDetails", "id": fiche["id"], "attributes": {"notes": voulu}}})
            else:
                api("POST", "/v1/appStoreReviewDetails", {"data": {"type": "appStoreReviewDetails", "attributes": {"notes": voulu},
                    "relationships": {"appStoreVersion": {"data": {"type": "appStoreVersions", "id": v["id"]}}}}})
            lu = api("GET", f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail?fields[appStoreReviewDetails]=notes")["data"]["attributes"].get("notes") or ""
            if lu.strip() != voulu.strip():
                sys.exit("la note relue n'est pas celle qui a été envoyée")
            dire(f"note écrite : {len(voulu)} caractères" + (f", dont {len(avant)} d'avant" if action == "note" else f", à la place de {len(avant)}"))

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
