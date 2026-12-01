# Contrôle court 1.8.7 (build 122/159) : grand jardin, « Taille et forme », retour dans l'appli, date de plantation

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 50 gestes, 45 minutes au plus. Aucun achat. **Ne publie JAMAIS rien dans la Communauté** (aucun post, commentaire, réaction).

## Démarrage
`python3 outils/site_tests.py compte plus` (Plus) ou `compte email` (gratuit), UNE SEULE FOIS ; accueil au plus court (lieu de ta ligne,
plantes proposées) ; connexion avec le compte de test.

## Codes
- G2 Aménager > « Taille et forme » : tape 120 en longueur : un message « 50 m au plus par côté » s'affiche (pas de changement silencieux).
  Sur Android, le clavier ne cache ni Longueur ni Largeur.
- G3 (kevin) Trace sur la carte un plan d'environ 4 000 m² (côtés 60 à 100 m, en déplaçant la carte entre deux coins), ajoute 15 plantes ou
  arbres, enregistre, puis vue 3D : glisse, « Recentrer », tourne. Attendu : fluide, l'outil de capture répond, aucun écran figé.
- C1 Retour dans l'appli : mets l'appli en arrière-plan 1 minute (écran d'accueil du téléphone), puis reviens : aucune pastille « Pas de
  connexion » ne s'affiche (le réseau est là).
- N1 Pastille des messages (icône avion en haut à droite de la Communauté) : si elle s'affiche (messages non lus), elle est collée au coin bas droit de l'avion, chiffre centré. Sinon : non testable (un compte de test ne reçoit pas de message).
- D1 À la fin de l'accueil, « Pas encore planté » / la date de plantation d'une plante n'est pas datée d'aujourd'hui par erreur ; note ce qui s'affiche.

## Ta ligne
| Persona | Compte | Lieu | À faire |
|---|---|---|---|
| kevin | Plus | Toulouse | G3 ; G2 ; C1 ; N1 |
| lukas | gratuit | Berlin | allemand : G2 ; C1 ; D1 ; N1 |
| sophie | Plus | Nantes | G2 ; C1 ; D1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
