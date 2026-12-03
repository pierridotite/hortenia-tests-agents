# Contrôle court 1.8.7 (build 131/168) : offre sans barre d'onglets depuis Profil, offre au retour, feuille 3D, en-tête HortenIA

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 40 gestes, 40 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic lancé, aucune question posée à HortenIA.**

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport. Accueil avec le lieu de ta ligne ; à la fin, ferme l'offre puis l'écran des 14 jours par leur croix.
Pour chaque écran d'offre : ATTENDS 5 s, capture, recopie le titre et la 1re tuile.

## Codes
- E6 Profil > Hortenia Plus > Mon abonnement > « Essayer… » : l'offre en PLEIN ÉCRAN, SANS barre d'onglets en bas. Croix : retour à
  l'écran d'avant, la barre d'onglets est revenue. Même chose avec la vitrine 3D du Profil (si elle existe). Android : rien caché sous la
  barre du téléphone.
- RT2 (Android) Offre au retour SANS fermer l'appli : mets l'appli en arrière-plan (bouton accueil), coupe l'heure automatique
  (`adb shell settings put global auto_time 0`) et avance l'horloge de 4 h (`adb shell su 0 date …` ou les réglages). Reviens par les
  applis récentes, sans fermer l'appli. Si une question (mesure des publicités) s'affiche, réponds-y, remets en arrière-plan puis reviens
  encore. Attendu : environ 1,5 s après le jardin, l'offre de 7 jours en plein écran, une fois. Ferme par la croix ; un nouveau retour le
  même jour : rien.
- FE1 (Android, après RT2) Avance l'horloge d'un jour de plus, relance : la feuille « Votre jardin en 3D » (allemand : « Dein Garten in 3D »),
  puis « Voir l'offre » : 1re tuile « Vue du jardin », titre « Votre jardin en 3D. 7 jours offerts. ». Ferme. Remets l'heure automatique
  à la fin. Si l'horloge ne se change pas : non testable.
- HO1 HortenIA (sans poser de question) : le sous-titre de l'en-tête est entier (deux lignes possibles), aucun bouton ne le chevauche.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| kevin | Toulouse | E6 (Profil et vitrine 3D) ; HO1 |
| raymond | Caen | très gros texte, iPhone SE : E6 ; HO1 |
| lukas | Berlin | allemand, texte x1,15 : HO1 (prioritaire) ; E6 ; RT2 ; FE1 |
| sophie | Nantes | E6 ; RT2 ; FE1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |` (titres et 1res tuiles recopiés), puis autres bugs.
