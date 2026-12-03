# Contrôle court 1.8.7 (build 129/166) : 14 jours juste après la croix de l'accueil, offre de 7 jours au premier retour

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 35 gestes, 35 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic lancé, aucune question posée à HortenIA.**

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport. Accueil avec le lieu de ta ligne. Pour chaque écran d'offre : ATTENDS 5 s, capture, recopie le titre.

## Codes
- DS1 Fin de l'accueil : l'offre de 7 jours (« Tout Plus pendant 7 jours. Rien à payer aujourd'hui. »), croix en fondu après ~1,5 s.
  ATTENDS que les prix soient affichés et 5 s de plus avant de toucher la croix (une croix touchée avant la réponse du store mène au
  jardin) ; note si les prix étaient là. Touche la croix : l'écran des 14 jours s'affiche AUSSITÔT, une seule formule (l'Annuel), « 14 jours offerts au lieu de 7 »,
  « Essayer 14 jours gratuitement » (ne le touche pas), croix immédiate. Touche sa croix : le jardin s'ouvre directement, sans autre offre ni feuille.
  Note l'ordre exact des écrans.
- CS1 Croix de fin d'accueil : elle apparaît UNE fois, sans clignoter, environ 1,5 s après l'affichage de l'offre (au plus 4,5 s après
  l'ouverture de l'écran). Note le délai approximatif. Avis attendus : ceux de la mission 128 (selon ta réponse à l'accueil).
- DS2 Ferme complètement l'appli et relance-la tout de suite (heure normale) : AUCUNE offre ne s'ouvre.
- RT1 (Android) Premier retour : ferme l'appli, coupe l'heure automatique (`adb shell settings put global auto_time 0`) et avance
  l'horloge de 4 h (`adb shell su 0 date …` ou les réglages). Relance À FROID (ferme l'appli depuis les applis récentes, pas seulement l'arrière-plan). Si une question (publicités « Messung von
  Werbung » / mesure des publicités, ou suivi) s'affiche, réponds-y, puis ferme encore l'appli depuis les applis récentes et rouvre-la :
  c'est voulu, l'offre attend l'ouverture suivante. Alors, environ 1,5 s après l'arrivée sur le jardin, l'offre de 7 jours
  en PLEIN ÉCRAN s'ouvre (pas l'écran des 14 jours, pas une feuille à mi-écran). Capture. Ferme par la croix : rien d'autre ne s'ouvre (ni écran des 14 jours, ni feuille).
  Relance encore une fois (même heure avancée) : aucune offre. Remets l'heure automatique à la fin. Si l'horloge ne se change pas :
  non testable.
- RG1 Rappel 128 : sur l'offre de fin d'accueil, avis et « Annulable à tout moment. » visibles ; pas de grand vide.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| kevin | Toulouse | DS1 ; CS1 ; DS2 ; RG1 |
| raymond | Caen | très gros texte, iPhone SE : DS1 (écran des 14 jours lisible, bouton et croix visibles sans défiler) ; DS2 |
| sophie | Nantes | CS1 ; DS1 (et le bouton retour d'Android sur l'écran des 14 jours : il ferme) ; DS2 ; RT1 |
| lukas | Berlin | allemand : DS1 ; RT1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |` (ordre des écrans et titres recopiés), puis autres bugs.
