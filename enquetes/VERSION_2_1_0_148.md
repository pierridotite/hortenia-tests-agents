# Contrôle Vernelia 2.1.0, build iPhone 148

Même téléphone, mêmes outils et mêmes règles que tes consignes habituelles.
Environ 55 gestes, 35 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction, sondage ni « J'aime ». Tu ne touches jamais « Publier » ni « Envoyer ».
**Aucun message à personne.** **Aucun diagnostic lancé, aucune question envoyée à Vera.** Tu ne notes pas l'appli.
On cherche avant tout un plantage, un écran blanc ou figé, un bouton qui ne fait rien, puis ce qui se voit : icône manquante (carré, point d'interrogation),
élément sous l'encoche ou sous la barre du bas, texte coupé ou posé sur un autre.
Si le même geste est refusé trois fois par ton outil, dis-le comme une panne d'outil, pas comme un défaut de l'appli, et passe à la suite.
N'utilise pas `keyboard enter` : il a déjà fait perdre la connexion.
Un plantage : écris-le tout de suite dans ton journal, avec l'heure et le geste.

## Dessiner avec le doigt
La page « Dessinez votre jardin » demande de faire le tour sans lever le doigt. Ton outil habituel ne le fait pas : utilise AXe, en points de l'écran
(la taille de la photo se lit avec `axe describe-ui --udid "$UDID"`, élément « Photo de votre jardin… ») :
`axe draw 90,300 200,292 310,300 314,420 308,540 200,548 92,540 86,420 --close --duration 4 --udid "$UDID"`
Un tremblement léger est bienvenu. Pour tirer un coin ou une plante : `axe draw x1,y1 xm,ym x2,y2 --duration 2 --udid "$UDID"`.
Fais une capture après chaque geste. Si `axe draw` n'existe pas, enchaîne des `axe touch -x X -y Y --down`, puis un seul `--up` au point de départ.

## Codes, dans cet ordre
- AC1 Accueil d'une personne neuve : « Jardin, potager » et « Balcon », ta ville au clavier, « Plus tard » au contour (la page suivante doit venir tout de suite), trois plantes, puis le Jardin.
- LI1 « Mon carnet », « Ajouter » : tape d'un coup « des tomates, 3 rosiers et un pommier ». Sans fermer le clavier : que lit l'appli, et vois-tu le bouton pour tout ajouter ? Ajoute-les et retrouve-les. Recommence avec une seule plante cherchée puis touchée : « Ajouter » doit rester visible au-dessus du clavier.
- VP1 Dans la feuille « Vos plantes » : les noms sont entiers (pas « Poir/eau »), les nouvelles plantes viennent d'abord. Dis-en une « Déjà en place ».
- TR1 « Plan » du premier jardin, « Je connais ses mesures », 3 et 2 mètres. « Redessiner », puis la flèche retour : les longueurs et la poignée sont encore là. « C'est bon ».
- D31 Plan encore vide, touche « 3D » : un jardin d'exemple doit s'afficher, avec un mot clair et un bouton « Poser mes plantes » qui ramène au plan. Note ce qu'une personne sans abonnement comprend.
- PL1 Le plan : ajoute un pommier dans ces 3 × 2 m. L'appli doit le réduire ou dire qu'il est trop grand, jamais « plus de place » sur un plan vide. Déplace-le, quitte, rouvre : il est gardé.
- PG1 Planning : ouvre une fiche, « Modifier » (la date se lit en entier), ferme. Aucun geste ne te paraît absurde pour une plante pas encore plantée ? (défaut connu, à noter seulement).
- NO1 Profil, réglages des notifications : les textes se lisent, chaque interrupteur répond. Remets tout comme avant.
- CO1 Profil, « Sauvegarder mon jardin », « Avec un e-mail » : regarde le formulaire et le clavier, remplis le prénom, puis ferme SANS créer le compte.
- RE1 Une relance : le Jardin s'ouvre, tout est là. Les petits textes gris se lisent-ils partout ?

## Rapport
Tableau code / verdict (OK, DÉFAUT, NON TESTÉ) / captures / ce que tu as vu. En tête, une ligne : « BLOQUANT : oui/non » avec la raison.
