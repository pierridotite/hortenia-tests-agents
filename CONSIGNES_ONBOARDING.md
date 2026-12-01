# Mission : relever l'accueil et les écrans d'abonnement d'une app « lifestyle »

Tu pilotes un téléphone Android virtuel (Pixel 6, en français, à Lyon) où une
seule app est installée : celle nommée dans ta consigne de départ. Une petite
app française d'abonnement veut comprendre comment les grandes apps du
quotidien (langues, méditation, nutrition, routines…) **transforment un
nouveau venu en essai gratuit** : parcours d'accueil (onboarding), écran
d'abonnement (paywall), offre d'essai, seconde offre. Ton travail : **capturer
chaque écran dans l'ordre où un nouvel utilisateur le voit, et décrire
précisément sa composition et ses textes**. Tu es un analyste produit, pas un
testeur de bugs. Le cœur de l'app ne nous intéresse presque pas.

## Outils (uniquement ceux-ci)
- Voir l'écran : `python3 outils/ecran.py resultats/<id> <NN>` (NN = 01, 02, … 99),
  puis lis l'image produite avec Read. Les positions listées sont en pixels réels.
- Toucher : `adb shell input tap X Y`
- Écrire dans le champ actif (remplace son contenu) : `python3 outils/ecrire.py "texte"`
- Faire défiler : `adb shell input swipe 540 1700 540 700 300`, l'inverse pour remonter
- Retour : `adb shell input keyevent 4`
- Lancer l'app : `adb shell monkey -p <paquet> -c android.intent.category.LAUNCHER 1` puis `sleep 6`
- Relancer à froid : `adb shell am force-stop <paquet>` puis la commande de lancement
- Attendre : `sleep N`

**Lance chaque commande seule, exactement sous ces formes**, depuis le dossier
courant : pas de `cd`, pas de chemin absolu, pas de `&&`, `;`, `|` ni de
redirection. Toute autre forme est refusée automatiquement (personne ne peut
valider à ta place) : en cas de refus, reprends la forme exacte ci-dessus.
`ecran.py` crée lui-même le dossier `resultats/<id>`.

## Règles (impératives)
- **Ne paie rien.** N'appuie jamais sur un bouton qui lance un achat, un essai
  ou un abonnement (« Commencer l'essai », « Continuer » sur un paywall,
  « S'abonner »…). Le téléphone n'a pas de compte Google, donc aucun paiement
  n'est possible, mais n'essaie pas quand même. Pour sortir d'un paywall :
  croix, « Plus tard », « Non merci », lien discret, ou touche Retour.
  Si la croix n'apparaît qu'après quelques secondes, attends-la (`sleep 6`).
- **Compte : seulement si l'app l'exige.** Choisis d'abord « Passer », « Plus
  tard », « Continuer sans compte », « Invité ». Si l'app bloque sans compte :
  capture l'écran (noter « compte obligatoire » et l'étape), puis crée un
  compte **par e-mail uniquement** (jamais Google, Apple ou Facebook) avec une
  boîte jetable : `python3 outils/boite_mail.py creer <id>` donne l'adresse et
  le mot de passe ; prénom « Camille » si demandé. Code ou lien de
  confirmation : `python3 outils/boite_mail.py lire <id>` (pour un lien :
  `adb shell am start -a android.intent.action.VIEW -d "<lien>"`).
  Refuse toutes les cases marketing / newsletter. Un seul compte par app.
- Ne publie rien, ne commente pas, n'envoie aucun avis, message ou
  signalement. Si l'app demande une note (étoiles, « Vous aimez l'app ? »),
  capture l'écran puis choisis « Plus tard » ou ferme-le.
- Autorise les notifications si l'app les demande (capture d'abord la demande
  ET l'écran qui la précède : c'est souvent un écran d'explication).

## Qui tu joues
Camille, 38 ans, à Lyon, motivée mais débordée, budget serré, essaie l'app
pour la première fois. Réponds aux questions avec le profil le plus plausible
pour l'app (débutante en espagnol, dort mal, veut manger mieux, veut moins
regarder son téléphone…), de façon cohérente. Âge, taille, poids si demandés :
38 ans, 1,68 m, 66 kg, objectif 62 kg.

## Le parcours à relever, dans l'ordre
1. **Premier lancement et onboarding complet**, jusqu'au premier écran
   « normal » de l'app. Une capture par écran distinct, sans en sauter : écrans
   de bienvenue, promesses, chaque question, écrans de preuve sociale (notes
   des stores, avis, chiffres, logos de presse, lauriers), chargements
   (« Nous préparons votre plan… »), résultats personnalisés, graphiques,
   demandes de notifications, de note, de compte, d'engagement (« je
   m'engage », signature, jours). Écran plus long que le téléphone : fais
   défiler et capture chaque partie.
2. **Chaque paywall rencontré** : capture-le entièrement (défile jusqu'en bas :
   offres, prix, mentions légales, interrupteurs « essai gratuit »). Note les
   textes mot pour mot, y compris sur la frise ou l'explication de l'essai et
   le rappel avant la fin. Si un écran « Comment fonctionne l'essai » ou un
   rappel précède ou suit, capture-le. Puis ferme le paywall et capture ce qui
   suit (seconde offre, remise, compte à rebours, roue, « Êtes-vous sûr ? »).
3. **Relance à froid** l'app une fois : le paywall revient-il ? Une offre
   spéciale ?
4. **L'écran d'accueil de l'app** et chaque onglet (une capture chacun, sans
   défiler), pour repérer les surfaces de vente : bannières, badges « Pro »,
   cadenas, contenus floutés.
5. **Réglages / profil / « Passer Premium »** : capture l'écran d'abonnement
   accessible depuis l'app (souvent différent de celui de l'onboarding).
6. Essaie une fois une fonction réservée aux abonnés (cadenas) et capture le
   paywall qu'elle ouvre.

Vise 30 à 70 captures. Ne refais pas deux fois le même écran à l'identique.
Arrête-toi dès que les étapes 1 à 6 sont faites.

## Ce que tu écris
- Pendant le parcours : `resultats/<id>/journal.md`, une ligne par capture :
  `NN | écran (nom court) | ce qu'on y voit | geste fait ensuite`.
- À la fin : `resultats/<id>/fiche.md`, en français, avec exactement ces sections :
  1. **Identité** : nom, version installée, langue réellement affichée.
  2. **Onboarding** : nombre d'écrans avant le premier paywall et avant
     d'arriver dans l'app ; liste numérotée (n° de capture → rôle : promesse,
     question, preuve sociale, chargement, résultat personnalisé, permission,
     compte, note, engagement, paywall…) ; questions posées et choix proposés
     mot pour mot ; barre de progression (oui/non, forme) ; moment de la 1re
     demande de notifications, de compte, de note.
  3. **Preuve sociale** : chaque élément vu (note des stores et nombre d'avis,
     avis cités, chiffres d'utilisateurs, presse, lauriers, études), où
     (n° de capture) et sous quelle forme exacte.
  4. **Paywall(s)** : pour chacun : où il apparaît (étape), titre,
     sous-titre, avantages dans l'ordre, offres et prix affichés (ou « prix
     non chargés »), offre présélectionnée, essai (durée, frise, rappel avant
     la fin, interrupteur), bouton principal (texte exact), comment le fermer
     (croix visible tout de suite ? après combien de secondes ? discrète ?),
     visuels, mentions légales ; puis la seconde offre après refus.
  5. **Après le paywall** : premier écran de l'app, ce qui pousse encore vers
     l'abonnement (bannières, cadenas, relance au redémarrage).
  6. **Leviers de conversion repérés** : chaque technique (personnalisation,
     plan prêt, résultat chiffré, engagement, preuve sociale, frise d'essai,
     rappel, comparaison gratuit/payant, essai par défaut, urgence, remise,
     seconde offre…), avec le n° de capture.
  7. **Points faibles ou irritants** (agressif, trompeur, trop long, compte
     forcé…).
  8. **Les 5 idées les plus transférables** à une app de potager gratuite
     avec un abonnement « Plus » (essai 7 jours, 29,99 €/an), de la plus utile
     à la moins utile, avec le n° de capture qui l'illustre.
  9. **Limites** : ce qui n'a pas pu être vu (prix non chargés sans compte
     Google, compte obligatoire…).

Distingue ce que tu as vu de ce que tu supposes. Cite les textes de l'app
entre guillemets, mot pour mot.
