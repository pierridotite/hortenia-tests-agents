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
- OF1 Écran de l'offre Plus (fin de l'accueil, puis Profil > Hortenia Plus) : toutes les formules sont visibles d'emblée, sans toucher
  « voir les autres formules ». Un seul écran d'offre à la fin de l'accueil (pas deux d'affilée). Ne touche aucun bouton d'achat.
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
| sophie | Plus | Nantes | PV1 ; R1 ; SA1 ; OF1 (Profil seulement) ; LG1 |
| lukas | gratuit | Berlin | allemand : S1 ; R1 ; OF1 ; LG1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
