# Contrôle court 1.8.7 (build 125/162) : formules visibles d'emblée, carte du plan et Diagnostic en très gros texte

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 40 gestes, 40 minutes au plus. Aucun achat : la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic ni identification lancé** : en Diagnostic, tu ne prends ni ne choisis aucune photo.

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport, mais fais quand même tous tes codes. Accueil avec le lieu de ta ligne.

## Codes
- OF1 Fin de l'accueil, écran d'offre (un seul) : DÈS L'OUVERTURE, sans défiler, « Choisissez votre formule » avec « Annuel » et
  « Mensuel » est visible juste sous le titre, avant le jardin d'exemple et la frise, et rien n'est caché par la barre du bas. Capture
  l'écran tel qu'il s'ouvre. Ne touche aucun bouton d'achat ; ferme par la croix. Note les prix.
- PL1 (raymond) Jardin sans contour, vue Plan, en très gros texte : le titre de la carte (« Votre jardin n'a pas encore de contour » ou
  sa version courte) n'est caché ni par la pastille d'essai de Plus ni par la cloche ; « Avec ses mesures » n'est pas coupé.
- DG1 (raymond) Onglet Diagnostic, premier écran, en très gros texte : aucun texte coupé dans les cartes (« Ce qu'elle a et quoi faire »
  entier), titre lisible, bouton « Ouvrir l'appareil photo » entièrement au-dessus de la barre d'onglets. Ne touche pas l'appareil photo
  ni la galerie.
- S1 Étape des plantes : ni cognassier du Japon ni aubépine, que des plantes qui se mangent. Note les plantes proposées.
- RE1 (sophie) Compte d'avant : dans l'appli neuve, « J'ai déjà un compte » sans faire l'accueil, connecte-toi. Ferme complètement
  l'appli, relance-la, deux fois : ni écran « 14 jours » ni feuille d'offre.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| kevin | Toulouse | OF1 (texte large) ; S1 |
| raymond | Caen, sans tracé (« Placer seulement le repère ») | OF1 (très gros texte) ; PL1 ; DG1 |
| lukas | Berlin | allemand : OF1 (x1,15) ; S1 |
| sophie | Nantes | RE1 (pas d'accueil) |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
