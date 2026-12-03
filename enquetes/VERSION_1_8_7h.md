# Contrôle court 1.8.7 (build 128/165) : avis selon l'entrée, « Annulable à tout moment » sur petit écran, dégradé des tuiles

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 40 gestes, 35 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic lancé, aucune question posée à HortenIA.**

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport. Accueil avec le lieu de ta ligne. NOTE ta réponse à la question de l'accueil sur ce qui t'intéresse.
Pour chaque offre : ATTENDS 10 s, capture sans défiler, puis ferme par la croix.

## Codes
- AV1 Offre de fin d'accueil : recopie mot pour mot l'avis client affiché (citation et signature). Il doit parler de ce que tu as choisi
  à l'accueil, et ne plus être « Une pépite absolue pour le potager ! » pour tout le monde.
- AV2 Ouvre l'offre depuis les entrées de ta ligne : recopie l'avis à chaque fois. Il doit changer selon l'entrée (3D, HortenIA, Météo,
  Calculer, Profil). Note s'il est coupé.
- AN1 Sous le bouton principal, « Annulable à tout moment. » est visible sur sa propre ligne, sans défiler, formules et bouton visibles.
- TU1 Tuiles photo, surtout « Vue du jardin » : le bas sombre ne coupe plus brusquement l'image claire ; le texte de la tuile reste lisible.
  Capture rapprochée si possible.
- OF3 Rappel : pas de grand vide, formules au pied, avis jamais coupé.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| raymond | Caen | très gros texte, iPhone SE : AN1 (prioritaire) ; AV1 ; TU1 ; AV2 (Profil) |
| kevin | Toulouse | AV1 ; AV2 (3D, Météo, Profil) ; TU1 ; AN1 |
| sophie | Nantes | réponse d'accueil différente de kevin : AV1 ; AV2 (HortenIA par la ligne de quota, Calculer) ; TU1 |
| lukas | Berlin | allemand : AV1 ; AV2 (3D, HortenIA) ; AN1 ; TU1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |` (avec les avis recopiés), puis autres bugs.
