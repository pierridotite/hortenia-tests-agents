# Contrôle Vernelia 2.1.0, build iPhone 146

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
- AC1 Accueil d'une personne neuve : le premier écran pose une question avec trois tuiles, une touche suffit. Prends « Jardin, potager », ta ville au clavier, « Plus tard » au contour, deux plantes, puis le Jardin.
- TR1 Un second jardin : ouvre le menu du jardin (son nom, en haut), « Ajouter un jardin », « Position précise » (autorise la position), puis « Dessiner mon jardin » et fais-en le tour.
  Les côtés se redressent, la surface et les longueurs s'affichent. Tire un coin (une loupe apparaît pendant le geste). Touche une longueur et tape une mesure. « Redessiner », puis la flèche de retour : l'ancien contour revient. Termine par « C'est bon » et va jusqu'au bout de la création.
- PL1 « Plan », en haut du Jardin, sur ce jardin tracé : la photo derrière, « Plan » et « 3D », « Contour ». Pose une plante, déplace-la, reviens en arrière avec la flèche. Déplace-la encore, quitte la page et rouvre-la : tout doit être gardé. Il n'y a pas de bouton « Enregistrer », c'est voulu.
- PL2 Reviens au premier jardin, jamais tracé : « Plan » doit ouvrir sa photo pour le dessiner.
- JA1 Le Jardin : une seule carte en bas, la météo et « Plan » en haut. Le menu du jardin contient « Partager mon jardin » : ouvre, regarde, ferme sans envoyer.
- PX1 Ouvre l'offre Plus (« jours offerts » ou Profil), regarde, ferme.
- RE1 Une relance : l'appli rouvre sur le Jardin, sans plantage, sans accueil rejoué, avec les deux jardins et le tracé.

## Rapport
Tableau code / verdict (OK, DÉFAUT, NON TESTÉ) / captures / ce que tu as vu. En tête, une ligne : « BLOQUANT : oui/non » avec la raison.
