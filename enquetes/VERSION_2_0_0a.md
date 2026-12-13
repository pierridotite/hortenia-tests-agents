# Contrôle court Vernelia 2.0.0 (Android 169) : démarrage, accueil, Jardin, Apprendre, Vera, offre

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md. L'appli s'appelle maintenant **Vernelia** (même appli, nouveau nom).
Environ 60 gestes, 50 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction ni sondage. Tu ne touches jamais « Publier ».
**Aucun diagnostic lancé, aucune question posée à l'assistant (Vera / HortenIA).**
Le serveur de la 2.0.0 est EN LIGNE. Une étape, un succès, une série ou un niveau qui ne se garde pas après une relance, un message
d'erreur réseau, ou le nom « Hortenia » au lieu de « Vernelia » dans un texte venu du serveur (notifications, titres de tâches, e-mails affichés)
EST un défaut : note l'écran et le texte exact. Ce que l'on cherche aussi : plantages, écrans blancs, textes coupés, boutons qui ne font rien.

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le. À CHAQUE capture, garde le logcat ; note toute ligne « FATAL EXCEPTION », « AndroidRuntime » ou « ANR ».

## Codes
- DM1 Premier lancement : l'appli s'ouvre sans planter ; nom et icône « Vernelia » ; textes lisibles (aucune police manquante, aucun carré
  à la place des lettres, titres arrondis Fredoka). Note le temps jusqu'au premier écran.
- AC1 Accueil par niveau : note chaque écran dans l'ordre et la question du niveau (débutant / moyen / confirmé ou équivalent). Réponds selon
  ta ligne, finis l'accueil avec le lieu de ta ligne. Rien de coupé, chaque bouton répond.
- OF1 Offre de fin d'accueil : elle s'affiche (nouveau nom dans le titre et les textes), la croix arrive en environ 1,5 s, elle ferme
  l'offre ; le bouton retour d'Android aussi. Pas d'écran des 14 jours sur l'émulateur sans Google Play : normal.
- JA1 Jardin : nouvelle disposition ; la pastille ou la carte du parcours ou de la série s'affiche ; rien de coupé ; les onglets répondent.
- AP1 Onglet Apprendre : Parcours, Cours et Fiches s'ouvrent. Ouvre un cours et lis-le jusqu'au bout (sans rien publier) ; ouvre une
  étape du parcours. Si un succès ou un badge s'affiche, note-le.
- VE1 Vera (la hérissonne) : là où elle apparaît, elle s'affiche entière, son texte arrive mot par mot, rien ne clignote. Ne lui pose
  aucune question.
- SO1 Sons et vibrations : dans les Réglages, « Sons » et « Vibrations » existent ; coupe-les puis remets-les ; aucune erreur. Pendant le
  parcours, note si un son ou une vibration semble provoquer une erreur dans le logcat.
- WI1 Widget : sur l'écran d'accueil d'Android, appui long > Widgets > Vernelia. S'il existe, pose-le : il s'affiche sans erreur.
  Sinon (ou si l'émulateur ne le permet pas) : non testable.
- RE1 Ferme complètement l'appli et relance-la deux fois : elle rouvre sur le Jardin, sans planter, sans repasser l'accueil.

## Ta ligne
| Persona | Lieu | Niveau | À faire |
|---|---|---|---|
| sophie | Nantes | débutante | DM1 ; AC1 ; OF1 ; JA1 ; AP1 ; VE1 ; SO1 ; WI1 ; RE1 |
| lukas | Berlin | confirmé | allemand, texte x1,15 : DM1 ; AC1 ; OF1 ; JA1 ; AP1 ; VE1 ; RE1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes (dont : l'appli a-t-elle planté ?), puis `| code | verdict | capture(s) | ce que tu as vu |`, puis les lignes de logcat
d'erreur recopiées, puis autres bugs.
