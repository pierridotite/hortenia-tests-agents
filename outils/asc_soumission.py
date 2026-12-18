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
- captures-etat / captures : liste / remplace les captures iPhone et iPad fr, en, de, es.
- test-page-etat / -preparer / -soumettre / -lancer : test de page produit avec les captures v4
              (sans nouveau build), voir plus bas.
- testflight : lit l'état TestFlight du build et des derniers builds ; ne change rien.
- fiche-etat / fiche-voir / fiche : lit, compare puis écrit nom, sous-titre,
              description, mots clés, texte promotionnel, copyright de la version
              et noms des abonnements (fichier stores/fiches/<nom>.json donné
              dans « nouveautes »).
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
    # GET, PATCH et DELETE sont rejoués (5 essais, 30 s d'écart) sur une erreur 5xx ou un délai dépassé :
    # App Store Connect a des pannes qui vont et viennent. POST n'est jamais rejoué (doublon possible).
    # 17/12 : DELETE ajouté (HTTP 500 sur une capture copiée dans une variante de test juste créée).
    essais = 5 if methode in ("GET", "PATCH", "DELETE") else 1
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
    DOSSIERS = {"fr-FR": "fr", "en-GB": "en", "en-US": "en", "de-DE": "de", "es-ES": "es"}
    JEUX = {"APP_IPHONE_67": "ios", "APP_IPAD_PRO_3GEN_129": "ipad"}
    RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stores", "captures-ios")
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
        # 17/12 : vidéos d'aperçu (elles peuvent encore montrer l'ancien nom)
        for j in api("GET", f"/v1/appStoreVersionLocalizations/{l['id']}/appPreviewSets?limit=50")["data"]:
            n = len(api("GET", f"/v1/appPreviewSets/{j['id']}/appPreviews?limit=50")["data"])
            dire(f"{loc} : vidéo {j['attributes']['previewType']} = {n}")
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


# Test de page produit (17/12, choix de Pierre par carte : « Oui, par un test de page Apple ») :
# mettre la série v4 des captures sur la page de la version en vente sans nouveau build.
# - test-page-etat : liste les tests (état, part du trafic, dates), leurs variantes et les
#   captures de chaque langue ; ne change rien.
# - test-page-preparer : crée (ou reprend s'il est encore en préparation) le test NOM_TEST avec une
#   variante NOM_VARIANTE qui reçoit PART_TEST % du trafic, puis pose dans chaque langue les
#   captures iPhone 6,9 pouces et iPad 13 pouces de stores/captures-ios (mêmes fichiers que « captures »).
# - test-page-soumettre : envoie le test à l'examen d'Apple (seules les images sont relues).
# - test-page-lancer : démarre le test une fois accepté par Apple.
# - test-page-arreter : arrête l'ancien test T40 (oui de Pierre du 17/12).
# Appliquer la variante à toute la page se fait ensuite dans App Store Connect (aucune route connue).
# 17/12 : Apple refuse plus de 50 % pour une seule variante (« Control cannot receive less traffic
# than treatment ») et tout nouveau test tant qu'un autre tourne (T40, « Cannot create new experiment
# because another experiment is running ») : la variante est ensuite appliquée à toute la page.
# 18/12 : « Captures Vernelia v4 » est appliqué et arrêté (17/12 20:40 UTC) ; la série suivante
# (1re capture « Dessinez votre jardin en 3D », nouvel ordre voulu par Pierre) passe par un test neuf.
NOM_TEST, PART_TEST, NOM_VARIANTE = "Captures Vernelia v5 3D", 50, "Vernelia v5"
if action in ("test-page-etat", "test-page-preparer", "test-page-soumettre", "test-page-lancer", "test-page-arreter"):
    import hashlib, glob
    DOSSIERS = {"fr-FR": "fr", "en-GB": "en", "en-US": "en", "de-DE": "de", "es-ES": "es"}
    JEUX = {"APP_IPHONE_67": "ios", "APP_IPAD_PRO_3GEN_129": "ipad"}
    RACINE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "stores", "captures-ios")

    def tests():
        return api("GET", f"/v1/apps/{APP}/appStoreVersionExperimentsV2?limit=50")["data"]

    def variantes(t):
        return api("GET", f"/v2/appStoreVersionExperiments/{t['id']}/appStoreVersionExperimentTreatments?limit=50")["data"]

    def langues(var):
        return api("GET", f"/v1/appStoreVersionExperimentTreatments/{var['id']}/appStoreVersionExperimentTreatmentLocalizations?limit=50")["data"]

    def jeux_de(loc):
        return api("GET", f"/v1/appStoreVersionExperimentTreatmentLocalizations/{loc['id']}/appScreenshotSets?limit=50")["data"]

    def decrire():
        for t in tests():
            a = t["attributes"]
            dire(f"test « {a.get('name')} » : {a.get('state')}, {a.get('trafficProportion')} % du trafic, examen requis {a.get('reviewRequired')}, du {a.get('startDate')} au {a.get('endDate')} (id {t['id']})")
            for var in variantes(t):
                dire(f"  variante « {var['attributes'].get('name')} » (id {var['id']})")
                for loc in langues(var):
                    for j in jeux_de(loc):
                        cs = api("GET", f"/v1/appScreenshotSets/{j['id']}/appScreenshots?limit=50")["data"]
                        etats = [str((c["attributes"].get("assetDeliveryState") or {}).get("state")) for c in cs]
                        dire(f"    {loc['attributes']['locale']} {j['attributes']['screenshotDisplayType']} : {len(etats)} captures (" + ", ".join(f"{e} {etats.count(e)}" for e in sorted(set(etats))) + ")")
                        # 17/12 : adresse de la 1re image, pour la regarder hors du job.
                        img = (cs[0]["attributes"].get("imageAsset") or {}) if cs else {}
                        if img.get("templateUrl"):
                            print(f"      1re image : {img['templateUrl'].replace('{w}', str(img.get('width'))).replace('{h}', str(img.get('height'))).replace('{f}', 'jpg')}")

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

    t = next((x for x in tests() if x["attributes"].get("name") == NOM_TEST), None)
    if action == "test-page-preparer":
        if t and t["attributes"].get("state") != "PREPARE_FOR_SUBMISSION":
            sys.exit(f"le test « {NOM_TEST} » est déjà {t['attributes'].get('state')} : rien à préparer")
        if not t:
            t = api("POST", "/v2/appStoreVersionExperiments", {"data": {"type": "appStoreVersionExperiments",
                    "attributes": {"platform": "IOS", "name": NOM_TEST, "trafficProportion": PART_TEST},
                    "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"]
            dire(f"test « {NOM_TEST} » créé ({PART_TEST} % du trafic)")
        var = next((x for x in variantes(t) if x["attributes"].get("name") == NOM_VARIANTE), None)
        if not var:
            var = api("POST", "/v1/appStoreVersionExperimentTreatments", {"data": {"type": "appStoreVersionExperimentTreatments",
                      "attributes": {"name": NOM_VARIANTE},
                      "relationships": {"appStoreVersionExperimentV2": {"data": {"type": "appStoreVersionExperiments", "id": t["id"]}}}}})["data"]
            dire(f"variante « {NOM_VARIANTE} » créée")
        deja = {l["attributes"]["locale"]: l for l in langues(var)}
        for code, dossier in DOSSIERS.items():
            prevu = {jt: sorted(glob.glob(os.path.join(RACINE, dossier, f"{pre}-*.png")) + glob.glob(os.path.join(RACINE, dossier, f"{pre}-*.jpg"))) for jt, pre in JEUX.items()}
            if not all(prevu.values()):
                sys.exit(f"{code} : il manque des captures dans {dossier}")
            loc = deja.get(code) or api("POST", "/v1/appStoreVersionExperimentTreatmentLocalizations", {"data": {"type": "appStoreVersionExperimentTreatmentLocalizations",
                      "attributes": {"locale": code},
                      "relationships": {"appStoreVersionExperimentTreatment": {"data": {"type": "appStoreVersionExperimentTreatments", "id": var["id"]}}}}})["data"]
            jeux = jeux_de(loc)
            for jt, fichiers in prevu.items():
                jeu = next((j for j in jeux if j["attributes"]["screenshotDisplayType"] == jt), None) or api("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets",
                      "attributes": {"screenshotDisplayType": jt},
                      "relationships": {"appStoreVersionExperimentTreatmentLocalization": {"data": {"type": "appStoreVersionExperimentTreatmentLocalizations", "id": loc["id"]}}}}})["data"]
                # Une variante neuve reçoit une copie des captures de la page d'origine : on les retire.
                for c in api("GET", f"/v1/appScreenshotSets/{jeu['id']}/appScreenshots?limit=50")["data"]:
                    api("DELETE", f"/v1/appScreenshots/{c['id']}", ok404=True)
                for f in fichiers:
                    poser(jeu, f)
                dire(f"{code} : {jt} = {len(fichiers)} captures posées ({dossier})")
        time.sleep(20)
    elif action == "test-page-soumettre":
        if not t:
            sys.exit(f"pas de test « {NOM_TEST} » : lancer test-page-preparer d'abord")
        ouvertes = api("GET", f"/v1/reviewSubmissions?filter[app]={APP}&filter[platform]=IOS&filter[state]=READY_FOR_REVIEW&limit=5")["data"]
        if ouvertes:
            # Une soumission déjà ouverte partirait avec tout ce qu'elle contient (une version, par exemple) :
            # on n'envoie rien si elle n'est pas vide.
            items = api("GET", f"/v1/reviewSubmissions/{ouvertes[0]['id']}/items?limit=50")["data"]
            if items:
                sys.exit(f"soumission ouverte {ouvertes[0]['id']} déjà remplie ({len(items)} élément(s) : "
                         + ", ".join(k for i in items for k, v in (i.get("relationships") or {}).items() if (v or {}).get("data")) + ") : rien envoyé")
        sub = ouvertes[0] if ouvertes else api("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions", "attributes": {"platform": "IOS"},
              "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"]
        api("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems",
            "relationships": {"reviewSubmission": {"data": {"type": "reviewSubmissions", "id": sub["id"]}},
                              "appStoreVersionExperimentV2": {"data": {"type": "appStoreVersionExperiments", "id": t["id"]}}}}})
        api("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"], "attributes": {"submitted": True}}})
        dire(f"test « {NOM_TEST} » envoyé à l'examen d'Apple")
    elif action == "test-page-arreter":
        # 17/12 : arrêt de l'ancien test T40 (oui de Pierre, carte de 08:26 UTC), qui montrait encore
        # « 3D avec Hortenia Plus » à la moitié des visiteurs français et bloquait tout nouveau test.
        vieux = next((x for x in tests() if x["attributes"].get("name") == "T40 premiere capture 3D"), None)
        if not vieux:
            sys.exit("pas de test « T40 premiere capture 3D »")
        if vieux["attributes"].get("state") in ("STOPPED", "COMPLETED"):
            dire(f"T40 déjà {vieux['attributes'].get('state')}")
        else:
            api("PATCH", f"/v2/appStoreVersionExperiments/{vieux['id']}", {"data": {"type": "appStoreVersionExperiments", "id": vieux["id"], "attributes": {"started": False}}})
            dire("T40 : arrêt demandé (started = false)")
            time.sleep(10)
    elif action == "test-page-lancer":
        if not t:
            sys.exit(f"pas de test « {NOM_TEST} »")
        api("PATCH", f"/v2/appStoreVersionExperiments/{t['id']}", {"data": {"type": "appStoreVersionExperiments", "id": t["id"], "attributes": {"started": True}}})
        dire(f"test « {NOM_TEST} » démarré")
    decrire()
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
            "appInfos": [{"id": i["id"], "etat": i["etat"], "locales": {l["attributes"]["locale"]: a(l, ("name", "subtitle")) for l in i["locs"]}} for i in infos],
            "version": {"version": v["attributes"]["versionString"] if v else None, "etat": v["attributes"]["appStoreState"] if v else None,
                        "copyright": v["attributes"].get("copyright") if v else None,
                        "locales": {l["attributes"]["locale"]: a(l, ("description", "keywords", "promotionalText", "whatsNew", "marketingUrl", "supportUrl")) for l in vlocs}},
            "groupes": [{"id": g["id"], "nom": g["nom"], "locales": {l["attributes"]["locale"]: a(l, ("name", "customAppName", "state")) for l in g["locs"]}} for g in groupes],
            "abonnements": [{"id": s["id"], "productId": s["productId"], "etat": s["etat"], "locales": {l["attributes"]["locale"]: a(l, ("name", "description", "state")) for l in s["locs"]}} for s in abos_l],
        }
        for i in sortie["appInfos"]:
            dire(f"fiche {i['etat']} : {len(i['locales'])} langues ; " + ", ".join(f"{k} « {(x['name'] or '')} »" for k, x in sorted(i["locales"].items())[:6]))
        dire(f"version {sortie['version']['version']} ({sortie['version']['etat']}) : {len(vlocs)} langues : " + ", ".join(sorted(sortie["version"]["locales"])))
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
        appliquer(f"fiche {loc}", l["id"], "appInfoLocalizations", "/v1/appInfoLocalizations", l["attributes"], cible, ("name", "subtitle"), lambda d: True)
    v_modifiable = bool(v) and v["attributes"]["appStoreState"] in EDITABLES
    for loc, cible in (voulu.get("version") or {}).items():
        l = next((x for x in vlocs if x["attributes"]["locale"] == loc), None)
        if not l:
            dire(f"version {loc} : langue absente de la version {version}, ignorée"); continue
        appliquer(f"version {loc}", l["id"], "appStoreVersionLocalizations", "/v1/appStoreVersionLocalizations", l["attributes"], cible,
                  ("description", "keywords", "promotionalText"), lambda d: v_modifiable or set(d) == {"promotionalText"})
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
