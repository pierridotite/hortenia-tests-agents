"""Ventes lues chez Google et Apple, en LECTURE SEULE : totaux par mois, produit et pays.
Aucun numéro de commande, aucune ville, aucune personne dans la sortie ; elle est chiffrée ensuite
(outils/chiffrer.sh). Le journal public ne dit que les codes HTTP et le nombre de lignes."""
import collections, csv, gzip, io, json, os, re, time, urllib.parse, zipfile
import jwt, requests
from google.auth.transport.requests import Request
from google.oauth2 import service_account

APPLI, APP = "com.hortenia.app", "6737479478"
DEV = "9142549139896000473"
sortie = {}


def mois(nom):
    return re.search(r"20\d{4}", nom).group()


def google():
    cred = service_account.Credentials.from_service_account_info(
        json.loads(os.environ["PLAY_SERVICE_ACCOUNT_JSON"]),
        scopes=["https://www.googleapis.com/auth/androidpublisher", "https://www.googleapis.com/auth/devstorage.read_only"])
    cred.refresh(Request())
    h = {"Authorization": f"Bearer {cred.token}"}
    gcs = "https://storage.googleapis.com/storage/v1/b/"
    commandes, gains, ventes = set(), collections.defaultdict(lambda: [0, 0.0, 0.0]), collections.defaultdict(lambda: [0, 0.0, 0.0])
    for seau in (f"pubsite_prod_{DEV}", f"pubsite_prod_rev_{DEV}"):
        for quoi in ("earnings/", "sales/"):
            r = requests.get(f"{gcs}{seau}/o", headers=h, params={"prefix": quoi, "maxResults": 1000}, timeout=60)
            objets = [o["name"] for o in r.json().get("items", [])] if r.ok else []
            print("google", quoi, "HTTP", r.status_code, len(objets), "fichiers")
            sortie.setdefault("noms", []).extend(objets)
            for nom in objets:
                if not any(m in nom for m in ("202609", "202610", "202611", "202612")):
                    continue
                z = requests.get(f"{gcs}{seau}/o/{urllib.parse.quote(nom, safe='')}?alt=media", headers=h, timeout=120)
                if not z.ok:
                    print("google fichier HTTP", z.status_code); continue
                arch = zipfile.ZipFile(io.BytesIO(z.content))
                for f in arch.namelist():
                    brut = arch.read(f)
                    texte = brut.decode("utf-16" if brut[:2] in (b"\xff\xfe", b"\xfe\xff") else "utf-8-sig")
                    lignes = list(csv.DictReader(io.StringIO(texte)))
                    sortie.setdefault("entetes", []).append([nom, len(lignes), list(lignes[0]) if lignes else texte[:0], sorted({str(x.get("Product ID") or x.get("Product id")) for x in lignes})])
                    for x in lignes:
                        n = lambda k: float((x.get(k) or "0").replace(",", "") or 0)
                        if quoi == "earnings/":
                            if APPLI not in (x.get("Product id") or x.get("Product ID") or ""):
                                continue
                            c = (mois(nom), x.get("Transaction Type"), x.get("Base Plan ID"), x.get("Offer ID"), x.get("Buyer Country"), x.get("Buyer Currency"),
                                 x.get("Amount (Buyer Currency)"), x.get("Merchant Currency"), x.get("Service Fee %"))
                            g = gains[c]; g[0] += 1; g[1] += n("Amount (Buyer Currency)"); g[2] += n("Amount (Merchant Currency)")
                        else:
                            if x.get("Product ID") != APPLI and APPLI not in str(x.get("Product ID")):
                                continue
                            commandes.add(x["Order Number"])
                            c = (mois(nom), x.get("Financial Status"), x.get("Base Plan ID"), x.get("Country of Buyer"), x.get("Currency of Sale"), x.get("Item Price"))
                            g = ventes[c]; g[0] += 1; g[1] += n("Taxes Collected"); g[2] += n("Charged Amount")
    sortie["google_gains"] = [[*k, *v] for k, v in gains.items()]
    sortie["google_ventes"] = [[*k, *v] for k, v in ventes.items()]
    detail = collections.Counter()
    ids = sorted(commandes)
    m = lambda d: round(int(d.get("units", 0)) + d.get("nanos", 0) / 1e9, 4) if d else None
    for i in range(0, len(ids), 100):
        r = requests.get(f"https://androidpublisher.googleapis.com/androidpublisher/v3/applications/{APPLI}/orders:batchGet",
                         headers=h, params=[("orderIds", c) for c in ids[i:i + 100]], timeout=60)
        print("google commandes HTTP", r.status_code)
        for o in r.json().get("orders", []) if r.ok else []:
            li = (o.get("lineItems") or [{}])[0]
            s = li.get("subscriptionDetails") or {}
            detail[(o.get("createTime", "")[:7], o.get("state"), s.get("basePlanId"), s.get("offerId"), s.get("offerPhase"), (o.get("buyerAddress") or {}).get("buyerCountry"),
                    (o.get("total") or {}).get("currencyCode"), m(o.get("total")), m(o.get("tax")), m(o.get("developerRevenueInBuyerCurrency")))] += 1
    sortie["google_commandes"] = [[*k, n] for k, n in detail.items()]
    print("google lignes", len(gains), len(ventes), len(detail))


def apple():
    def lire(chemin):
        t = int(time.time())
        j = jwt.encode({"iss": "b959d263-8901-4728-981d-4a1ae2458181", "iat": t, "exp": t + 900, "aud": "appstoreconnect-v1"},
                       os.environ["ASC_CLE"], algorithm="ES256", headers={"kid": "K78XTPTD68", "typ": "JWT"})
        r = requests.get("https://api.appstoreconnect.apple.com" + chemin if chemin.startswith("/") else chemin, headers={"Authorization": f"Bearer {j}"}, timeout=60)
        if not r.ok:
            print("apple HTTP", r.status_code)
        return r.json() if r.ok else {}
    rapports = lire("/v1/analyticsReportRequests/42b01d8c-c9fe-4b21-9fa9-4e3fede04282/reports?filter[category]=COMMERCE&limit=50").get("data", [])
    sortie["apple_rapports"] = [x["attributes"]["name"] for x in rapports]
    tot = collections.defaultdict(lambda: [0.0, 0.0, 0.0])
    for x in rapports:
        nom = x["attributes"]["name"]
        if "Purchases" not in nom or "Standard" not in nom:
            continue
        vus = set()
        suite = f"/v1/analyticsReports/{x['id']}/instances?filter[granularity]=DAILY&limit=200"
        while suite:
            d = lire(suite)
            for inst in d.get("data", []):
                for seg in lire(f"/v1/analyticsReportInstances/{inst['id']}/segments").get("data", []):
                    brut = requests.get(seg["attributes"]["url"], timeout=120).content
                    try:
                        texte = gzip.decompress(brut).decode()
                    except OSError:
                        texte = brut.decode()
                    for l in csv.DictReader(io.StringIO(texte), delimiter="\t"):
                        cle = tuple(l.values())
                        if cle in vus:
                            continue
                        vus.add(cle)
                        g = tot[(nom, l["Date"], l.get("Content Name"), l.get("Purchase Type"), l.get("Territory"))]
                        g[0] += float(l.get("Purchases") or 0); g[1] += float(l.get("Sales in USD") or 0); g[2] += float(l.get("Proceeds in USD") or 0)
            suite = d.get("links", {}).get("next")
    sortie["apple"] = [[*k, *v] for k, v in tot.items()]
    print("apple", len(rapports), "rapports", len(tot), "lignes")


for f in (google, apple):
    try:
        f()
    except Exception as e:  # le message peut contenir des données : on ne montre que le type
        print(f.__name__, "échec", type(e).__name__)
        sortie[f.__name__ + "_echec"] = repr(e)[:600]
os.makedirs("resultats", exist_ok=True)
json.dump(sortie, open("resultats/ventes.json", "w"), ensure_ascii=False)
