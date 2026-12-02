# Contrôle 1.8.7 (build 123/160) : plantes de saison nommées, recherche tolérante, Diagnostic sur l'appareil photo, et retouches de Pierre

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 60 gestes, 50 minutes au plus. Aucun achat.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction ni sondage. Tu ne touches jamais « Publier ».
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
- PR1 (sans lieu) Après l'étape des plantes, « Nous préparons votre saison » montre au moins trois lignes, puis « Votre saison ». Avec
  « Continuer sans plante » : les plantes de saison, leur calendrier, ce qui se met en terre en décembre. Note les lignes.
- T1 Carte de la création du jardin : « Tracer mon jardin » est le bouton principal, « Placer seulement le repère » est en second. Zoome
  au plus près : l'image ne devient pas floue au-delà de la photo satellite.
- PL1 Jardin neuf, vue Plan : rien n'est posé d'office ; une carte « Rien n'est encore placé » avec le bouton Aménager juste dessous.
- H1 Accueil : les pastilles (Planifier, cloche, Communauté) sont rouge vif, chiffre blanc. Note celles qui s'affichent.
- P1 Onglet Diagnostic (bouton du milieu), première fois : un écran avec « Ouvrir l'appareil photo » et « Choisir dans la galerie ».
  Touche « Ouvrir l'appareil photo » ; à la demande d'accès, fais ce que dit ta ligne.
  - Accès accepté : la vue de l'appareil (noire ou « Appareil photo indisponible » sur simulateur, c'est normal), la bascule Identifier /
    Plante malade juste au-dessus du déclencheur, la galerie à sa gauche. Bascule une fois sur Identifier puis reviens à Plante malade.
  - Accès refusé : « Ouvrir les réglages » et « Choisir dans la galerie » s'affichent. Ne change pas les réglages.
  - Puis, en Plante malade, « Choisir dans la galerie » (ou l'icône galerie) : prends la photo de feuille déjà dans la galerie. Elle
    s'affiche avec « Lancer le diagnostic ». **Ne touche PAS « Lancer le diagnostic »** : reviens en arrière. Rouvre l'onglet : il
    s'ouvre directement sur la vue de l'appareil (ou l'écran d'accès refusé), plus sur le premier écran.
- A1 (Plus) Météo, carte des alertes : un interrupteur et quatre tuiles à cocher. Décoche les tuiles une à une : décocher la dernière
  coupe tout (l'interrupteur passe à l'arrêt). Remets tout comme au départ.
- V1 Communauté : ouvre la photo d'une publication (s'il y en a une). Fond noir, glisser d'une photo à l'autre (« 2 / 5 »), pincer ou
  toucher deux fois pour zoomer, glisser vers le bas pour fermer. Aucune publication avec photo : non testable.
- SO1 Communauté, fenêtre d'écriture : bouton « Sondage », deux choix ; « Ajouter un choix » jusqu'à quatre ; croix sur les choix 3 et 4 ;
  deux choix identiques donnent « Deux choix sont identiques. » ; « Retirer le sondage ». Puis ferme la fenêtre et réponds « ne pas
  enregistrer » / « quitter » si on te le demande. **Ne touche JAMAIS « Publier ».**
- CO1 Communauté : le champ « Quoi de neuf au jardin » n'a pas de photo de profil devant.
- C1 Mets l'appli en arrière-plan 1 minute puis reviens : aucune pastille « Pas de connexion ».

## Ta ligne
| Persona | Compte | Lieu | Accès à l'appareil photo | À faire |
|---|---|---|---|---|
| kevin | Plus | Toulouse | accepter | T1 ; D1 ; S1 ; P1 ; A1 ; H1 ; SO1 ; C1 |
| sophie | Plus | Nantes | refuser | D1 ; R1 ; PL1 ; P1 ; A1 ; V1 ; CO1 |
| lukas | gratuit | Berlin | accepter | allemand : T1 ; D1 ; S1 ; R1 ; P1 ; H1 |
| raymond | gratuit | sans lieu (refuse la position, ne tape aucune ville si l'appli le permet) | accepter | PR1 avec « Continuer sans plante » ; PL1 ; H1 ; V1 ; CO1 ; C1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
