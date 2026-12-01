# Mission 1.8.7 (build iOS 121, Android 158) : fiches enregistrées, grands jardins, mentions, recherche, barre du bas, bouton Plus, planning, aides à l'achat

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Ta persona est dans `personas.json`. Environ 90 gestes, jusqu'à 75 minutes. Une vérification bloquée ne t'arrête pas : note-la et passe.
Aucun achat, même d'essai : la fenêtre du store s'ouvre, tu la fermes. Aucune question à HortenIA, aucun diagnostic photo, aucun code de parrainage.
**Ne publie JAMAIS rien dans la Communauté** : aucun post, aucun commentaire, aucune réaction, aucun « J'aime » (règle de Pierre).
Une mention se vérifie dans la fenêtre d'écriture, puis tu ANNULES sans envoyer. Messagerie : seulement des comptes de test ; jamais « Signaler ».

## Démarrage
1. Lance l'app. Tout de suite, UNE SEULE FOIS : `python3 outils/site_tests.py compte plus` (Plus) ou `python3 outils/site_tests.py compte email`
   (gratuit) ; mot de passe tapé par `ecrire.py @mdp-compte`, jamais affiché. Si ta ligne dit « imposer », fais-le juste après, puis relance l'app.
2. Accueil au plus court (lieu de ta ligne, plantes proposées) jusqu'au jardin ; paywall fermé sans rien acheter. Note dès le 1er lancement
   si une question sur la publicité ou le suivi (iPhone) apparaît (point A2).
3. Connecte-toi avec le compte de test (Profil > « J'ai déjà un compte » ou « Sauvegarder mon jardin » > e-mail).

## Codes
- F1 Fiches enregistrées : sur une fiche plante, le signet l'enregistre (et le retire) ; dans Fiches, le filtre « Enregistrées » la montre.
- F2 Hors ligne (mode avion) : une fiche enregistrée s'ouvre et se lit en entier ; une autre dit proprement qu'il faut du réseau. Réseau rétabli.
- G1 Grand jardin : dans Aménager, trace un plan de plus de 100 m de côté (l'appli refuse au-delà de 150 m), mets-y au moins 15 plantes ou arbres,
  enregistre, quitte et reviens : le plan est bien là. Puis vue 3D : glisse, « Recentrer », tourne : fluide, sans saut ni écran blanc.
- M1 Mentions : sous un post existant, ouvre « Répondre », tape « @ » puis 2 lettres : des noms sont proposés ; choisis-en un : il s'écrit en vert.
  ANNULE sans envoyer (vérifie que rien n'est parti).
- R1 Recherche « pucerons » (« aphids », « Blattläuse », « pulgones » selon ta langue) : une section « Dans le texte des fiches » apparaît, et une
  fiche s'ouvre depuis elle.
- B1 Barre du bas : ta photo de profil sert d'icône à l'onglet Profil (compte avec photo : mets-en une depuis « Modifier mon profil » si besoin) ;
  pastilles rouge vif ; point rouge sur Communauté quand il y a du nouveau (note si tu ne peux pas le provoquer).
- P1 Profil d'un compte GRATUIT : bouton « Passer à Hortenia Plus » ; il ouvre l'offre, que tu fermes. Compte Plus : pas de bouton.
- S1 Planning et « Votre saison » : une date de mise en terre est proposée pour une plante, le prochain geste est montré ; en texte agrandi, rien de coupé.
- A1 Aide après une fenêtre du store fermée : depuis une offre (paywall de l'accueil, puis une offre dans l'appli), touche l'essai : la fenêtre du
  store s'ouvre ; ferme-la sans acheter : un écran d'aide « Réessayer » apparaît, propre, qu'on peut fermer.
- A2 Questions pub (et suivi Apple sur iPhone) : aucune au 1er lancement ; elles arrivent au 2e lancement (ferme l'app et relance-la). Refuse-les.
- A3 Android 13+ : refuse les notifications à la première demande, puis ouvre le planning : une seconde demande s'affiche, une fois. Accepte-la.
- T1 (oliver) Offre en un écran : `python3 outils/site_tests.py imposer T44=B` avant l'accueil ; décris l'offre vue en fin d'accueil (une seule page ?
  prix, essai, alerte gel offerte ?), puis l'offre au retour si elle apparaît.
Non testable ici (Pierre sur TestFlight) : « J'aime » sur une réponse et sa notification, la notification « … vous a mentionné ».

## Ta ligne
| Persona | Compte | Lieu | À faire |
|---|---|---|---|
| sophie | Plus | Nantes | Android 15 : A2, A3 ; F1, F2 ; B1 ; S1 |
| yves | gratuit | Lyon | Android 10, texte x1,3 : P1 ; S1 ; R1 ; A1 ; B1 |
| lukas | gratuit | Berlin | allemand : G1 ; M1 ; R1 ; P1 ; A2 |
| baptiste | Plus | Annecy | G1 (grand jardin, 3D) ; F1 ; A3 |
| raymond | gratuit | Le Mans | iPhone SE, très gros texte : S1 ; P1 ; B1 ; A1 ; A2 |
| hanna | Plus | Köln | iPhone SE, allemand, très gros texte : F1, F2 ; M1 ; B1 |
| oliver | gratuit | London | anglais : T1 ; R1 ; P1 ; A1 ; A2 |
| kevin | Plus | Toulouse | G1 (grand jardin, 3D) ; M1 ; S1 |

## Rapport (`resultats/rapport.md`, en français)
1. Résumé en 3 lignes : un plantage ou un écran bloqué vu ou non ; le plus gênant ; ce que tu as créé (et confirme : rien publié).
2. Tableau : `| code | verdict (bon / défaut / bloquant / non testable) | capture(s) | ce que tu as vu |` pour chaque code de ta ligne.
3. Autres bugs vus, du plus grave au moins grave.
