# Contrôle Vernelia 2.1.0, build iPhone 147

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
- AC1 Accueil d'une personne neuve, vite fait : « Jardin, potager » et « Balcon », ta ville au clavier, « Plus tard » au contour, trois plantes dont une dite « Déjà en place » (l'étiquette sous la plante), puis le Jardin.
- PG1 Planning : une seule liste de gestes. Ouvre une fiche, puis « Modifier » (ferme sans rien changer), puis « Tout savoir sur… ». Balaye la bande des jours du doigt, dans les deux sens. Ouvre « Ajouter une tâche », pose une tâche et retrouve-la. La plante « Déjà en place » ne doit plus être proposée à planter.
- JA1 Change de jardin par le menu du haut, dans les deux sens : le petit repère sous le bac, le rouge-gorge et sa bulle « ? » doivent suivre. Relance l'appli, recommence.
- TR1 « Plan » du premier jardin, « Je connais ses mesures », 3 et 2 mètres : le rectangle a sa poignée dessous. Tire-la, tire un coin (la photo s'approche au lâcher), « Annuler » (elle recule). « Redessiner » et fais le tour du doigt. « C'est bon ».
- PL1 Le plan : ajoute trois arbres d'affilée, chacun doit avoir sa place. Déplace une plante, quitte, rouvre : tout est gardé.
- CA1 « Mon carnet » : une plante, une note « 3 * 4 rangs », enregistre, quitte, rouvre. La page ne doit jamais se figer. Corrige la note une fois.
- PA1 « Partager mon jardin » : ouvre, regarde les choix, ferme sans envoyer ni publier.
- RE1 Une relance : le Jardin s'ouvre, tout est là.

## Rapport
Tableau code / verdict (OK, DÉFAUT, NON TESTÉ) / captures / ce que tu as vu. En tête, une ligne : « BLOQUANT : oui/non » avec la raison.
