# Rapport d'améliorations 1.8.6 (main 16cadf7) : un premier usage, puis ce qu'il faudrait changer

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Ta persona est dans `personas.json` (variable PERSONAS). Le téléphone est déjà réglé dans la langue de ta persona.
Environ 60 gestes, 50 minutes au plus.

Tu ne chasses pas d'abord les bugs : tu utilises l'appli UNE fois, comme ta persona le ferait, pour atteindre
son but (ta ligne ci-dessous), puis tu dis à l'équipe ce qui rendrait l'appli meilleure pour des gens comme toi.
Les bugs croisés en route vont quand même dans le rapport.

Aucun achat, même d'essai : si la fenêtre du store s'ouvre, tu la fermes. Aucun code de parrainage.
Au plus une question à HortenIA et un diagnostic photo (photo de feuille de tomate dans la galerie).
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction ni message, aucun groupe (règle de Pierre).
Jamais « Signaler ».

## Démarrage
1. Lance l'app et attends l'écran d'accueil. Tout de suite, avant toute capture, prends un compte de test :
   `python3 outils/site_tests.py compte email` (e-mail affiché ; mot de passe tapé par `ecrire.py @mdp-compte`,
   jamais affiché). Si l'outil répond « identifiant d'appareil introuvable », relance l'app et recommence aussitôt.
   C'est ce compte que tu utilises si ta persona décide de créer un compte ou de sauvegarder son jardin.
2. Ensuite, fais comme un vrai nouveau venu : aucun guide, aucune aide, sauf si ta persona en ouvrirait une.
   Note quelle version de l'accueil tu vois (si l'appli en laisse deviner une).

## Pendant l'usage
Note dans le journal, avec les numéros de capture, les moments qui comptent : où tu as hésité, ce que tu attendais
et n'as pas trouvé, ce que tu as mal compris, ce qui t'a donné envie de partir, ce qui t'a plu.
Trois moments à regarder de près, pour tout le monde :
- **Le paywall** (Hortenia Plus) : quand il arrive, si tu comprends ce que tu paierais et pourquoi, ce qui te
  ferait toucher « Essayer », et ce qui te retient. Tu peux toucher le bouton pour voir la fenêtre du store, puis
  la fermer sans rien valider. Dis ce que tu as ressenti à cet instant.
- **La fin de l'accueil** : est-ce que tu sais quoi faire maintenant, au jardin, cette semaine ?
- **Demain** : avant de partir, dis ce qui te ferait rouvrir l'appli demain, et si tu l'as trouvé.

## Ta ligne
| Persona | Lieu du jardin | But de la persona |
|---|---|---|
| camille | Lyon | Savoir quoi planter sur son balcon en décembre et ne rien rater |
| monique | Angers | Retrouver son potager dans l'appli et voir les travaux du mois, sans se perdre |
| emily | Bristol | Plan her allotment for next spring and see what to sow first |
| lukas | München | Seinen Schrebergarten anlegen und einen verlässlichen Aussaatkalender bekommen |
| lucia | Madrid | Saber qué plantar en su terraza en invierno y cuándo regar |
| chloe | Paris | Commencer un petit potager sur son balcon, sans rien y connaître |
| raymond | Caen | Voir le calendrier des semis de son potager, en très grand texte |
| oliver | Leeds | Find out if this app is better than the ones he already tried, before paying anything |
| hanna | Köln | Ihren Garten eintragen und wissen, was diese Woche zu tun ist |
| carmen | Valencia | Organizar su huerto de 80 m² y ver qué ofrece Plus antes de decidir |

## Quand tu as atteint le but, ou abandonné comme ta persona le ferait
Réponds en persona : but atteint (`oui`, `en partie`, `non`), combien de gestes il a fallu, garderais-tu l'appli,
reviendrais-tu demain, paierais-tu Plus et pourquoi, ta note sur 10.

Puis redeviens testeur et écris **au plus 7 améliorations**, la plus utile d'abord. Chacune dit : quoi changer,
pourquoi (ce qui t'est arrivé, avec les numéros de capture), sur quel écran, son domaine, et combien elle aiderait
un nouveau venu comme toi : `fort`, `moyen` ou `faible`. Chaque amélioration part de quelque chose que tu as vu sur ce
téléphone. Pas de liste de souhaits, rien que ta persona n'utiliserait jamais.
Domaines : accueil, navigation, textes, mise en page, retour visuel, confiance, lenteur, fonction, accessibilité, traduction, paywall.

## Rapport (`resultats/rapport.md`, en français)
1. Première ligne `But atteint : oui` (ou `en partie`, `non`), deuxième `Note : N/10`, troisième `Gestes : N`.
2. Résumé en 5 lignes, dont le moment du paywall et ce qui te ferait revenir demain.
3. Tableau des améliorations : `| n° | quoi changer | domaine | impact | écran | captures | pourquoi |`.
4. Bugs vus (gravité bloquant / gênant / mineur, captures, étapes), textes non traduits ou coupés compris.
5. Impressions de la persona, à la première personne et avec sa voix.
Distingue ce que tu as vu de ce que tu supposes ; les limites de l'émulateur ou du simulateur ne sont pas des bugs de l'appli.
