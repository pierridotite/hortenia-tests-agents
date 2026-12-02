# Contrôle court 1.8.7 (build 124/161) : plan d'un jardin, plantes de saison, offre, bascule du Diagnostic

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 50 gestes, 45 minutes au plus. Aucun achat : la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction ni sondage. Tu ne touches jamais « Publier ».
**Aucun diagnostic ni identification lancé** : en Diagnostic, tu ne prends ni ne choisis aucune photo.

## Démarrage
`python3 outils/site_tests.py compte plus` (Plus) ou `compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte
de secours des consignes et note-le dans le rapport, mais fais quand même tous tes codes. Accueil avec le lieu de ta ligne.

## Codes
- S1 Création du jardin, étape des plantes : ni « Cognassier du Japon » ni « Aubépine » (allemand : « Japanische Zierquitte »,
  « Weißdorn »), ni autre arbuste d'ornement, dans les plantes proposées et dans « De saison ». Note toutes les plantes proposées.
- R1 Même étape : cherche « pucerons » (allemand : « Blattläuse »). Une section « Dans le texte des fiches » s'affiche sous les résultats ;
  son + coche une plante (vérifie qu'elle est cochée, puis décoche-la).
- SA1 « Votre saison » : le nombre de « plantes à mettre en terre maintenant » correspond aux plantes listées, une plante à semer toute
  l'année comprise.
- OF1 Fin de l'accueil : UN SEUL écran d'offre (pas deux d'affilée), titre « Tout Plus pendant 7 jours. Rien à payer aujourd'hui. »,
  section « Choisissez votre formule » avec « Annuel » et « Mensuel » visibles d'emblée, plus de lien « Voir toutes les formules »,
  bouton « Essayer 7 jours gratuitement » (ne le touche pas), le tableau derrière « Voir tout ce que Plus ajoute ». Ferme par la croix
  en haut. Note le prix affiché.
- RE1 (sophie) Compte d'avant : `site_tests.py compte email` crée ton compte ; dans l'appli neuve, passe par « J'ai déjà un compte »
  sans faire l'accueil et connecte-toi. Ferme complètement l'appli, relance-la, deux fois : ni écran « 14 jours » ni feuille d'offre.
- RE2 (lukas) Offre au retour : après OF1 (croix), ferme l'appli. Coupe l'heure automatique de l'émulateur et avance l'horloge de 4 h
  (`adb shell settings put global auto_time 0`, puis `adb shell su 0 date` ou les réglages), relance : l'écran « 14 jours » s'affiche
  une fois. Remets l'heure automatique à la fin. Si l'horloge ne se change pas : non testable.
- PV1 Vue Plan d'un jardin : plus de papier crème, la photo satellite se voit derrière le plan.
- PL1 Selon ta ligne :
  - jardin tracé (kevin) : rien n'est posé d'office ; carte « Rien n'est encore placé », bouton Aménager juste dessous ;
  - jardin sans contour, en très gros texte (raymond) : le plan estimé (rectangle brun) ne recouvre plus la carte « Votre jardin n'a pas
    encore de contour », et « Avec ses mesures » passe à la ligne sans être coupé.
- CO1 Communauté : ta photo de profil (ou ton initiale) est devant « Quoi de neuf au jardin ? ».
- LG1 Onglet Diagnostic, vue de l'appareil : la bascule Identifier / Plante malade est juste au-dessus du déclencheur. Sur iPhone en
  iOS 26, elle a l'effet de verre (« Liquid Glass ») ; sur Android et iOS plus ancien, la pastille d'avant. Bascule une fois aller-retour,
  sans photo.

## Ta ligne
| Persona | Compte | Lieu | À faire |
|---|---|---|---|
| kevin | gratuit | Toulouse, jardin tracé | PL1 (tracé) ; PV1 ; R1 ; OF1 ; LG1 ; CO1 |
| raymond | gratuit | Caen, sans tracé (« Placer seulement le repère ») | PL1 (sans contour, très gros texte) ; S1 ; SA1 ; LG1 ; CO1 |
| sophie | gratuit | Nantes | RE1 d'abord (pas d'accueil) ; puis crée un jardin depuis l'onglet Jardin : R1 ; PV1 ; LG1 |
| lukas | gratuit | Berlin | allemand : S1 ; R1 ; SA1 ; OF1 ; RE2 ; LG1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
