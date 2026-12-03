# Contrôle court 1.8.7 (build 126/163) : écran d'offre Plus sur grand écran et sur petit écran

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 30 gestes, 30 minutes au plus. Aucun achat : la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** Aucun diagnostic.

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport. Accueil au plus court avec le lieu de ta ligne, jusqu'à l'écran d'offre de la fin.

## Codes
- OF3 Écran d'offre de la fin de l'accueil, ATTENDS 10 secondes que les prix s'affichent, puis capture sans défiler :
  - pas de grand vide (plus de la hauteur d'une tuile) entre la frise, l'avis et la suite ; la page est remplie ;
  - sur grand écran, les tuiles photo sont grandes (presque carrées, environ 164 de côté), pas de petites vignettes ;
  - « Annuel » et « Mensuel » visibles au pied avec le bouton et le résumé du prix, sans défiler (l'un sous l'autre accepté en très
    gros texte sur petit écran) ; l'avis (français seulement) jamais coupé.
  Défile ensuite jusqu'au tableau Gratuit / Plus : rien de coupé. Note les prix. Ferme par la croix.
- OF5 (carmen, très grand écran, langue sans avis) Même écran après 10 s : le tableau « Ce que Plus ajoute » (ou sa traduction) remonte
  au-dessus du pied, visible sans défiler ; pas de grand vide ; tuiles grandes. Capture sans défiler.
- OF6 (kevin, carmen) Sur l'écran d'offre, touche « Mensuel » puis « Annuel » (ne touche pas le bouton d'essai) : le pied et les tuiles
  ne bougent pas ; « Annulable à tout moment. » reste sur sa propre ligne sous le bouton. Capture après chaque choix.
- OF7 (tous) Note quelle formule est cochée à la TOUTE PREMIÈRE ouverture de l'offre (Annuel ou Mensuel). Puis coche « Mensuel »,
  ferme par la croix, rouvre l'offre (Profil > Hortenia Plus, ou autre accès) et note quelle formule est cochée à la réouverture.
- OF4 Ferme puis rouvre l'offre depuis Profil > Hortenia Plus si elle y mène au même écran : même rendu, pas de vide. Sinon : non applicable.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| kevin | Toulouse | OF3 (iPhone 17 Pro, texte large) ; OF6 ; OF4 |
| raymond | Caen | OF3 (iPhone SE, très gros texte) |
| lukas | Berlin | allemand : OF3 (Pixel 3a, x1,15) ; OF4 |
| sophie | Nantes | OF3 (Pixel 8, grand écran) |
| carmen | Valence (Espagne) | espagnol : OF3 ; OF5 (iPhone 17 Pro Max) ; OF6 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
