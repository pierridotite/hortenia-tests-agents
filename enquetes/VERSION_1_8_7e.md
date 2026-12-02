# Contrôle court 1.8.7 (build 125/162) : nouvel écran d'offre Plus, carte du plan et Diagnostic en très gros texte

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 40 gestes, 40 minutes au plus. Aucun achat : la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic ni identification lancé** : en Diagnostic, tu ne prends ni ne choisis aucune photo.

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport, mais fais quand même tous tes codes. Accueil avec le lieu de ta ligne.

## Codes
- OF1 Fin de l'accueil, écran d'offre (un seul) : DÈS L'OUVERTURE, sans défiler, « Annuel » et « Mensuel » sont côte à côte au pied de
  l'écran, avec le bouton et le résumé du prix. L'avis d'un jardinier (en français seulement) n'est jamais coupé par ce pied. Capture
  l'écran tel qu'il s'ouvre. Ne touche aucun bouton d'achat. Note les prix.
- OF2 Même écran : en-tête fixe avec la croix et « Restaurer » ; plus de jardin d'exemple en haut ; une rangée de 5 tuiles photo qui défile
  (glisse-la), avec un dégradé sombre au bas des tuiles ; la frise de l'essai sur une seule ligne ; le tableau Gratuit / Plus plus bas
  (défile pour le voir). Deux formules seulement : « Annuel, sans essai » n'apparaît nulle part. Note les textes coupés ou une photo floue
  (le ciel d'orage un peu doux est connu). Puis ferme par la croix.
- PL1 (raymond) Jardin sans contour, vue Plan, en très gros texte : la carte (« Votre jardin n'a pas encore de contour » ou sa version
  courte) ne passe ni sous la ligne de l'essai de Plus ni sous la cloche ; « Avec ses mesures » n'est pas coupé.
- DG1 (raymond) Onglet Diagnostic, premier écran, en très gros texte : aucun texte coupé dans les cartes (« Ce qu'elle a et quoi faire »
  entier), titre lisible, bouton « Ouvrir l'appareil photo » entièrement au-dessus de la barre d'onglets. Ne touche pas l'appareil photo
  ni la galerie.
- S1 Étape des plantes : ni cognassier du Japon ni aubépine, que des plantes qui se mangent. Note les plantes proposées.
- RE1 (sophie) Compte d'avant : dans l'appli neuve, « J'ai déjà un compte » sans faire l'accueil, connecte-toi. Ferme complètement
  l'appli, relance-la, deux fois : ni écran « 14 jours » ni feuille d'offre.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| kevin | Toulouse | OF1 (texte large) ; OF2 ; S1 |
| raymond | Caen, sans tracé (« Placer seulement le repère ») | OF1 (très gros texte) ; OF2 ; PL1 ; DG1 |
| lukas | Berlin | allemand : OF1 (x1,15) ; OF2 ; S1 |
| sophie | Nantes | RE1 (pas d'accueil) |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
