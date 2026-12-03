# Contrôle court 1.8.7 (build 128/165) : avis selon l'entrée, titres, croix retardée, « Annulable à tout moment », tuiles

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android) ou CONSIGNES_CLAUDE_IOS.md (iPhone).
Environ 45 gestes, 40 minutes au plus. Aucun achat : si la fenêtre du store s'ouvre, tu la fermes.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic lancé, aucune question posée à HortenIA.**

## Démarrage
`python3 outils/site_tests.py compte email` (gratuit), UNE SEULE FOIS. Si cet outil t'est refusé, utilise le compte de secours des
consignes et note-le dans le rapport. Accueil avec le lieu de ta ligne. À « Qu'est-ce qui vous fait perdre des récoltes ? », fais ce que
dit ta ligne (une seule réponse cochée, ou la question passée).
Pour chaque offre : ATTENDS 10 s, capture sans défiler, recopie le titre et l'avis, puis ferme par la croix.

## Codes
- CR1 Offre de fin d'accueil : la croix n'est PAS là tout de suite ; elle apparaît en fondu après environ 1,5 s (capture immédiate, puis
  à 3 s). Ailleurs (Profil, 3D…), la croix est là tout de suite. Android : le bouton retour ferme toujours l'offre.
- AV1 Fin d'accueil : recopie mot pour mot l'avis (citation et signature). Attendu, en français :
  - « Le gel » ou « J'oublie des gestes » : « Pouvoir dessiner ses parcelles sur vue satellite et recevoir des alertes météo précises
    change la vie. » ;
  - « Maladies et ravageurs » ou « Je ne sais pas quand semer » : « L'assistant IA par photo est aussi super utile pour les maladies. » ;
  - question passée : « Une pépite absolue pour le potager ! ».
  Signature : iPhone « Ariane, octobre 2026 » ; Android « Ariane, avis Google Play, octobre 2026 ». En allemand : AUCUN avis (normal).
  Sur iPhone SE en très gros texte, l'avis peut être sous le pli : normal, défile une fois pour le recopier.
- AV2 Avis selon l'entrée (français) : HortenIA (touche la ligne de quota au-dessus du champ, sans poser de question) « L'assistant IA
  par photo… » ; Météo (fonction Plus) l'avis météo ; Vue 3D « Super application de jardinage ! je peux diagnostiquer et voir mon jardin
  en 3d rapidement », Antonin, novembre 2026 ; Calculer et Profil > Hortenia Plus « Une pépite absolue pour le potager ! ».
- TI1 Titre de l'offre, suivi de « 7 jours offerts. » : HortenIA « Posez toutes vos questions. » ; Météo « Vos alertes gel et météo. » ;
  3D « Votre jardin en 3D. » ; résultat d'une calculatrice « Votre résultat est prêt. ». Profil et fin d'accueil : « Tout Plus pendant
  7 jours. Rien à payer aujourd'hui. ».
- BA1 Badge « -50 % » sur l'Annuel ; tuile des calculatrices « Engrais, eau, pH » (fais défiler les tuiles).
- AN1 Sous le bouton principal, « Annulable à tout moment. » est visible sur sa propre ligne, formules et bouton visibles sans défiler.
- TU1 Tuiles photo, surtout « Vue du jardin » : le bas sombre ne coupe plus brusquement l'image claire ; le texte reste lisible.
- OF3 Rappel : pas de grand vide, formules au pied.

## Ta ligne
| Persona | Lieu | Réponse à l'accueil | À faire |
|---|---|---|---|
| raymond | Caen | « Maladies et ravageurs » | très gros texte, iPhone SE : AN1 (prioritaire) ; CR1 ; AV1 ; TU1 ; Profil (AV2, TI1) |
| kevin | Toulouse | passe la question | CR1 ; AV1 ; AV2 + TI1 depuis 3D, Météo et Profil ; BA1 ; TU1 ; AN1 |
| sophie | Nantes | « Le gel » | CR1 (avec le retour d'Android) ; AV1 ; AV2 + TI1 depuis HortenIA et une calculatrice ; BA1 ; TU1 |
| lukas | Berlin | une réponse au choix | allemand : CR1 (avec le retour) ; AV1 (aucun avis attendu) ; 3D et HortenIA (titres) ; AN1 ; TU1 |

## Rapport (`resultats/rapport.md`, en français)
Résumé en 3 lignes, puis `| code | verdict | capture(s) | ce que tu as vu |` (titres et avis recopiés), puis autres bugs.
