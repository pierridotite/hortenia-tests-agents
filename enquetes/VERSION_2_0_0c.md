# Contrôle A/B de l'émulateur : la 2.0.0 sans sons (ou sans préchargement des sons) ouvre-t-elle le Jardin sur ce téléphone ?

Même téléphone, mêmes outils et mêmes règles que CONSIGNES_CLAUDE.md (Android). Environ 25 gestes, 25 minutes au plus.
**Ne publie JAMAIS rien dans la Communauté.** **Aucun diagnostic lancé, aucune question posée à HortenIA.** Aucun achat.

Pourquoi : sur ce même profil, l'émulateur de la 2.0.0 a disparu deux fois juste à l'ouverture du Jardin, en fin d'accueil.
La 1.8.7 tient sur ce profil. Ce build de la 2.0.0 est modifié pour le test (sons et vibrations coupés, ou sons gardés sans préchargement) : on veut savoir si le Jardin tient.

## Code AB1 : fin de l'accueil et Jardin
- Fais l'accueil en entier comme un jardinier confirmé de Berlin : niveau « Ich kenne mich gut aus », Garten, Berlin, place le repère sans tracer, ajoute 2 plantes, va jusqu'au bout.
- Accepte la demande de notifications si elle vient. Ferme l'offre par la croix ou le retour Android.
- Note à chaque geste, à partir de « Votre jardin est prêt », si `adb devices` voit encore l'émulateur. Capture l'écran du Jardin.
- Si le Jardin s'ouvre : touche Satellite, puis Plan, puis fais deux relances de l'appli. Capture chaque écran.
- Si l'émulateur disparaît : note le dernier geste exact et l'heure, et arrête-toi.

Dans le rapport : le verdict AB1 (« le Jardin s'ouvre et l'émulateur tient » ou « l'émulateur disparaît à tel geste »), les lignes logcat FATAL EXCEPTION, AndroidRuntime, ANR, et toute ligne d'erreur de rendu (OpenGL, EGL, ColorBuffer).
