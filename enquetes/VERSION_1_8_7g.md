# Contrôle 1.8.7 (build 127/164) : le nouvel écran d'offre Plus partout dans l'appli

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 60 gestes, 50 minutes au plus. Aucun achat : la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic lancé, aucune question posée à HortenIA** : tu ouvres seulement les
écrans pour voir l'offre, sans photo ni question.

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport. Accueil avec le lieu de ta ligne ; à la fin de l'accueil, note l'écran d'offre (OF3) puis ferme-le.

## Le nouvel écran (référence)
En-tête fixe avec la croix et « Restaurer » ; rangée de tuiles photo qui défile ; frise de l'essai sur une ligne ; « Annuel » et
« Mensuel » au pied avec le bouton et le résumé du prix, visibles sans défiler ; tableau Gratuit / Plus plus bas ; pas de grand vide.
Pour chaque entrée ci-dessous : ATTENDS 10 s, capture sans défiler, note si c'est bien ce nouvel écran (ou l'ancien), les textes
coupés, la formule cochée et la PREMIÈRE tuile (elle doit montrer la fonction d'où tu viens), puis ferme par la croix et vérifie
que tu reviens là où tu étais. Normal : plus de lien « Continuer avec la version gratuite » sur ces écrans, seule la croix ferme.

## Codes
- OF3 Fin de l'accueil (rappel de 7f) : pas de vide, tuiles grandes sur grand écran, formules au pied.
- OF6 (kevin, carmen) Sur l'offre d'accueil, touche « Mensuel » puis « Annuel » (pas le bouton d'essai) : le pied et les tuiles ne
  bougent pas ; « Annulable à tout moment. » reste sur sa propre ligne. Capture après chaque choix.
- OF7 (tous) Note la formule cochée à la TOUTE PREMIÈRE ouverture de l'offre. Puis coche « Mensuel », ferme par la croix, rouvre une
  offre (E6 ou une autre entrée) et note la formule cochée à la réouverture.
- ST1 (sophie, kevin) Depuis UNE des entrées, touche le bouton d'essai : la fenêtre du store s'ouvre ; FERME-LA sans acheter. Note
  l'écran qui suit (écran calme « achat fermé » ou autre), puis la reprise. N'achète jamais.
- E1 Vue 3D du jardin (verrouillée en gratuit) : toucher « 3D » ou son cadenas ouvre l'offre.
- E3 HortenIA : ouvre HortenIA, ne pose AUCUNE question. Attends que la ligne au-dessus du champ de saisie, avec la marque HortenIA,
  affiche « N questions gratuites restantes ce mois-ci » (ou « Questions gratuites du mois épuisées · Passer à Hortenia Plus »). Touche
  cette ligne : l'offre s'ouvre.
- E4 Météo : une fonction réservée à Plus (alertes gel, carte des alertes) ouvre l'offre.
- E5 Calculer : une calculatrice réservée à Plus ouvre l'offre.
- E6 Profil > Hortenia Plus > « Essayer Hortenia Plus… » : l'offre.
- E7 (lukas) Offre au retour : après la croix de l'accueil, ferme l'appli, coupe l'heure automatique et avance l'horloge de 4 h, relance :
  l'écran des 14 jours, ou à défaut la feuille d'offre, une seule fois ; note lequel et s'il a le nouveau dessin. Sur l'écran des 14 jours :
  une seule formule, l'annuel, « 14 jours offerts au lieu de 7 » et « Essayer 14 jours gratuitement ». Remets l'heure.

## Ta ligne
| Persona | Lieu | À faire |
|---|---|---|
| kevin | Toulouse | OF3 (texte large) ; OF6 ; OF7 ; E1 ; E4 ; E6 ; ST1 |
| carmen | Valence (Espagne) | espagnol : OF3 (Pro Max) ; OF6 ; OF7 ; E3 ; E5 ; E6 |
| raymond | Caen | OF3 (très gros texte, iPhone SE : formules et bouton visibles sans défiler) ; OF7 ; E1 ; E6 |
| sophie | Nantes | OF3 ; OF7 ; E1 ; E3 ; E4 ; E5 ; ST1 |
| lukas | Berlin | allemand : OF3 ; OF7 ; E7 ; E6 ; E3 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |`, puis autres bugs.
