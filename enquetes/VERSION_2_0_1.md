# Contrôle de sortie Vernelia 2.0.1 (iPhone 139, Android 170)

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 60 gestes, 50 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, commentaire, réaction, sondage ni « J'aime ». Tu ne touches jamais « Publier ».
**Aucun message envoyé à un membre.** **Aucun diagnostic lancé, aucune question envoyée à Vera.**
Le serveur de production est en ligne : une erreur réseau, une étape ou un niveau qui ne se garde pas après relance, ou le nom « Hortenia »
au lieu de « Vernelia » dans un texte EST un défaut. On cherche avant tout ce qui bloquerait la sortie : plantage, écran blanc, parcours bloqué,
bouton qui ne fait rien. Note aussi les textes coupés.

## Démarrage
Reste en invité au début (accueil). Pour Messages (MS1), si l'appli demande un compte, crée-le avec `python3 outils/site_tests.py compte email`
(gratuit), UNE SEULE FOIS ; si l'outil est refusé ou si le mot de passe ne se saisit pas, note-le et passe. Android : à chaque capture, garde le
logcat et note toute ligne « FATAL EXCEPTION », « AndroidRuntime » ou « ANR ».

## Codes
- AC1 Accueil : choisis « Je débute », un lieu de ta ligne, ta ville. À l'écran des plantes, tape un nom de plante lettre par lettre
  (par exemple « tomate ») : le clavier doit RESTER ouvert à chaque lettre et le champ rester visible au-dessus du clavier. Note si ce n'est pas le cas.
  Ajoute 2 plantes et finis l'accueil.
- OF1 Offre de fin d'accueil : elle s'affiche. iPhone : sous le bouton d'essai, touche « Continuer gratuitement » : tu dois arriver au Jardin.
  Android : ferme par la croix (ou le retour Android) ; note si « Continuer gratuitement » existe aussi.
- JA1 Jardin et barre : le Jardin s'ouvre sans planter. Note l'ordre des tuiles : « Planning » doit venir avant « Mon carnet », et la 4e tuile
  doit être « Diagnostiquer » (ne lance aucun diagnostic : ouvre l'écran puis reviens). Dans la barre du bas, l'onglet Vera ouvre Vera.
- AP1 Apprendre : ouvre un cours et lis-le jusqu'au bout (toutes les leçons, la question, la fin). Dans une leçon, touche « Demander à Vera » :
  Vera doit s'ouvrir ; n'envoie AUCUNE question, reviens. Note si la progression du cours est gardée après une relance.
- CO1 Communauté : les icônes sont vertes et visibles ; il ne doit plus y avoir aucune invitation à inviter des amis. Ne touche rien qui publie.
- MS1 Messages : ouvre « Nouveau message » : le choix des destinataires doit être à choix multiple (plusieurs cochés à la fois). Coche-en deux
  puis REVIENS EN ARRIÈRE sans rien écrire ni envoyer.
- PR1 Profil : la bannière est en dessins plats (pas une photo) ; la bascule Plan / 3D marche ; les paramètres sont rangés par thème.
- PL1 Placer le jardin : depuis le Jardin, le geste « Placer mon jardin ici » (déplacer ou replacer le repère) ne doit plus ouvrir de feuille par-dessus :
  il place directement. Note ce que tu vois.
- RE1 Deux relances de l'appli : elle rouvre sur le Jardin, sans plantage, sans accueil rejoué.

## Rapport
Tableau code / verdict (OK, DÉFAUT, NON TESTÉ) / captures / ce que tu as vu. En tête, une ligne : « BLOQUANT : oui/non » avec la raison.
