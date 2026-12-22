# Contrôle de nuit Vernelia 2.1.0 (iPhone 141)

Même téléphone, mêmes outils et mêmes règles que tes consignes habituelles.
Environ 60 gestes, 45 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction, sondage ni « J'aime ». Tu ne touches jamais « Publier ».
**Aucun message envoyé à un membre.** **Aucun diagnostic lancé, aucune question envoyée à Vera.** Tu ne partages rien.
On cherche avant tout un plantage, un écran blanc ou figé, un bouton qui ne fait rien, puis ce qui se voit : image déformée ou coupée,
élément sous l'encoche ou l'heure, élément sous la barre du bas, texte coupé ou posé sur un autre.
Si le même geste est refusé trois fois par ton outil, dis-le comme une panne d'outil, pas comme un défaut de l'appli, et passe à la suite.

## Codes, dans cet ordre
- AC1 Accueil : une capture à CHAQUE écran, du premier (jardin dessiné, « Commencer ») à « Votre jardin est prêt ! ». Choisis « Je débute »,
  un seul lieu (Jardin, potager), ta ville. Sur la carte, « Oui, il est ici », puis glisse un coin du contour et « Valider le contour » ;
  si le coin ne se laisse pas glisser, touche « Plus tard ». Ajoute 3 plantes en tapant le nom de l'une d'elles.
- JA1 Jardin au repos : capture. Rien sous l'heure ou l'encoche, rien sous la barre du bas, aucune plante ni animal écrasé, étiré ou coupé.
- JA2 Jardin en mouvement : fais glisser la fiche vers le haut puis vers le bas, puis glisse le jardin vers la gauche et la droite. Capture après chaque geste.
  Juste après un glissement, lance `agent-device perf frames --json` et recopie les images perdues (un simulateur est plus lent qu'un vrai téléphone : note le chiffre sans conclure).
- JA3 Touche une plante du jardin dessiné : son nom apparaît. Touche ce nom : la page du jardin s'ouvre. Reviens.
- JA4 Bouton en haut à gauche (« 0/19 ») : l'album des visiteurs s'ouvre et se ferme. Si un animal porte un « ? », touche-le : sa carte s'ouvre, « Continuer » la ferme.
- JA5 Bouton « Plan » à droite : l'écran avec Plan, 3D et photo s'ouvre ; retourne au jardin dessiné.
- AP1 Apprendre : ouvre la première leçon et va jusqu'au bout, jeux compris.
- FP1 Une fiche plante (recherche « tomate » dans Apprendre, Fiches) : ouvre-la, lis le haut, reviens.
- PL1 Planning : ouvre-le, ouvre l'ajout d'une tâche, cherche la répétition, puis enregistre une tâche « Arroser » qui se répète.
- RE1 Deux relances de l'appli : elle rouvre sur le Jardin dessiné, sans plantage, sans accueil rejoué.

## Rapport
Tableau code / verdict (OK, DÉFAUT, NON TESTÉ) / captures / ce que tu as vu. En tête, une ligne : « BLOQUANT : oui/non » avec la raison.
