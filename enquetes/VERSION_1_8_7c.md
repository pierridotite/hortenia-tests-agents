# Contrôle court 1.8.7 (build 123/160) : plantes de saison nommées, recherche tolérante, Diagnostic qui s'ouvre sur l'appareil photo

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 50 gestes, 45 minutes au plus. Aucun achat. **Ne publie JAMAIS rien dans la Communauté** (aucun post, commentaire, réaction).
**Aucun diagnostic ni identification lancé** : tu t'arrêtes avant « Lancer le diagnostic », et tu ne prends ni ne choisis de photo en mode Identifier.

## Démarrage
`python3 outils/site_tests.py compte plus` (Plus) ou `compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte
de secours des consignes et note-le dans le rapport, mais fais quand même tous tes codes. Accueil avec le lieu de ta ligne.

## Codes
- D1 Création du jardin, étape des plantes, sans rien cocher : le bouton du bas nomme les plantes (« Ajouter Ail, Cresson alénois et
  Échalote grise », par exemple ; deux lignes possibles, rien de coupé). Note le texte exact. Touche-le, finis l'accueil. Sur la page du
  jardin (« Mon potager »), ces plantes ne disent PAS « Plantée le » avec la date du jour. Au planning, un semis ou une plantation de
  l'une d'elles est proposé.
- S1 Les plantes proposées à cette étape se mangent toutes (pas de fleur ni de plante d'ornement). Note leurs noms.
- R1 Recherche avec une faute, à la création du jardin : « aubergyne » (allemand : « Tomatte ») trouve la plante. Sous les résultats, une
  section « Dans le texte des fiches » ; son + coche la plante (vérifie qu'elle est cochée, puis décoche-la). Même faute dans l'onglet
  Fiches : la plante est trouvée.
- P1 Onglet Diagnostic (bouton du milieu), première fois : un écran avec « Ouvrir l'appareil photo » et « Choisir dans la galerie ».
  Touche « Ouvrir l'appareil photo » ; à la demande d'accès, fais ce que dit ta ligne.
  - Accès accepté : la vue de l'appareil (noire ou « Appareil photo indisponible » sur simulateur, c'est normal), la bascule Identifier /
    Plante malade juste au-dessus du déclencheur, la galerie à sa gauche. Bascule une fois sur Identifier puis reviens à Plante malade.
  - Accès refusé : « Ouvrir les réglages » et « Choisir dans la galerie » s'affichent. Ne change pas les réglages.
  - Puis, en Plante malade, « Choisir dans la galerie » (ou l'icône galerie) : prends la photo de feuille déjà dans la galerie. Elle
    s'affiche avec « Lancer le diagnostic ». **Ne touche PAS « Lancer le diagnostic »** : reviens en arrière. Rouvre l'onglet : il
    s'ouvre directement sur la vue de l'appareil (ou l'écran d'accès refusé), plus sur le premier écran.
- C1 Mets l'appli en arrière-plan 1 minute puis reviens : aucune pastille « Pas de connexion ».

## Ta ligne
| Persona | Compte | Lieu | Accès à l'appareil photo | À faire |
|---|---|---|---|---|
| kevin | Plus | Toulouse | accepter | D1 ; S1 ; R1 ; P1 ; C1 |
| sophie | Plus | Nantes | refuser | D1 ; S1 ; R1 ; P1 |
| lukas | gratuit | Berlin | accepter | allemand : D1 ; S1 ; R1 ; P1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
