# Hortenia : tests par agents IA

Des agents IA, chacun avec un profil de jardinier, utilisent l'app Hortenia sur
un téléphone virtuel comme le ferait un vrai utilisateur, et notent les bugs,
plantages et blocages qu'ils rencontrent.

- `personas.json` : les profils et leurs buts.
- `CONSIGNES_CLAUDE.md` : la mission donnée à Claude Code (outils, règles, rapport attendu).
- `outils/ecran.py`, `outils/ecrire.py` : voir l'écran et écrire, pour Claude.
- `.github/workflows/android-claude.yml` : un émulateur Android par persona, en parallèle, piloté par Claude Code (abonnement Claude de Pierre).
- `.github/workflows/ios-claude.yml` : un simulateur iPhone ou iPad par persona (5 Mac à la fois), consignes `CONSIGNES_CLAUDE_IOS.md`, outils `outils/ios/` (AXe).
- `.github/workflows/android-build.yml` : build Android de l'app sur les machines Linux gratuites de ce dépôt (aab déposé chez Expo pour les tests, envoi en test interne Google Play).
- `.github/workflows/ios-build.yml` : build iOS de l'app sur les Mac gratuits de ce dépôt (simulateur pour les tests, ipa pour TestFlight). Le code de l'app est lu avec un jeton en lecture seule (secret `APP_REPO_TOKEN`) et n'est jamais affiché ; les journaux de build sont chiffrés.

Chaque version de l'app passe par ces testeurs avant sa sortie, et tous les builds iOS et Android de l'app se font ici (décisions de Pierre, 29/10/2026).

Le dépôt ne contient pas le code de l'app : il télécharge le dernier build chez
Expo. Les résultats sont chiffrés avec `cle_publique.pem` avant d'être publiés
comme artefact ; seul le détenteur de la clé privée peut les lire.

Les agents ne paient rien, ne publient rien dans la communauté et s'inscrivent
avec des adresses du simulateur d'e-mails d'Amazon SES (aucun e-mail réel).

## Relevé des écrans des apps concurrentes

Workflow `concurrents.yml` (lancement manuel) : un émulateur Android par app de
`concurrents.json`, en parallèle. L'APK public est récupéré sur le miroir
APKPure avec [apkeep](https://github.com/EFForg/apkeep) (sans compte Google),
puis Claude Code parcourt l'app comme une nouvelle utilisatrice, **sans achat**
(compte e-mail jetable mail.tm seulement si l'app l'exige, accord de Pierre du 31/10), et capture chaque écran (onboarding, paywall, essai, écrans clés)
selon `CONSIGNES_CONCURRENTS.md`. Hortenia est relevée dans les mêmes
conditions comme référence. Les résultats sont chiffrés comme ceux des tests.

## Parcours Maestro rejoués à chaque build (sans modèle, gratuit)

Cinq parcours dans `maestro/` : création du jardin (avec tracé de 4 coins), inscription
par e-mail, paywall sans achat, réactions de la Communauté, écran Calculer. Chacun repart
d'un téléphone neuf (`maestro/sous/arrivee.yaml`, onboarding jusqu'à l'accueil).

- Lancer : workflow « Maestro - parcours rejoués » avec `build_android=gh:<run>` et/ou
  `build_ios=gh:<run>` (builds du banc), `parcours` vide pour les cinq ou p. ex. `04-reactions`.
- Durée : environ 13 min par plateforme. Verdict de chaque parcours dans le résumé du run ;
  captures, journal et hiérarchies d'écran chiffrés (artefact `resultats-chiffres-maestro-*`).
- Le post des réactions est créé par un compte de test au début (`outils/maestro_post.py`) et
  supprimé à la fin ; l'adresse d'inscription est `success+maestro-<plateforme>-<run>@simulator.amazonses.com`
  et le mot de passe est tiré au hasard à chaque passage.
- Écrire un sélecteur : `"(.*[,.] )?(Texte)([,.] .*)?"`. L'iPhone fusionne les libellés
  (« Jardin, icône », « Mon sol. Trois tests… ») ; l'appli met une espace insécable avant
  « ? », « : » et « ! » : mettre `.` à la place de cette espace.

## agent-device (option des testeurs IA)

Entrée `appareil=agent-device` de android-claude et ios-claude : le testeur pilote l'appareil
par l'arbre d'accessibilité (CONSIGNES_AGENT_DEVICE.md) au lieu des captures et coordonnées.
Essai du 17/11 sur la mission 1.8.1b : mêmes constats qu'en classique ; Android 200 tours et
2,9 $ (classique : 108 tours, 1,4 $), iPhone 145 tours et 1,3 $ en 12 min (classique : 108 tours,
1,4 $, 19 min). L'appli n'a ni testID ni libellés sur la plupart des boutons : l'outil retombe
souvent sur les coordonnées. Valeur par défaut : classique.

## Contrôle des articles du site (dépôt privé Hortenia-site)

Le contrôle complet des articles du site et de leurs sources tourne sur les machines
gratuites de ce dépôt : il prenait à lui seul 382 des 527 minutes Actions du dépôt privé
du site du 1er au 16 décembre 2026.

- Workflow « Site - contrôle des articles » (`site-controle-articles.yml`,
  `outils/site_controle.sh`) : une fois par jour sur `main`, et à la main pour une branche
  (entrée `ref`).
- Secret `SITE_REPO_TOKEN` : jeton en lecture seule, limité au dépôt Hortenia-site
  (« Contents : read-only »). Sans lui, le workflow s'arrête sans rien faire et sans échec.
  Un jeton qui expire fait échouer la lecture du code : en créer un nouveau (mêmes droits)
  et remplacer le secret.
- Rien du dépôt privé n'est affiché : le journal public ne donne que des nombres (articles
  examinés, bloqués, avertissements), le détail est dans l'artefact chiffré
  `journaux-chiffres-site-controle`.
- Lancer le contrôle d'une branche :
  `gh api -X POST repos/pierridotite/hortenia-tests-agents/actions/workflows/site-controle-articles.yml/dispatches -f ref=main -f 'inputs[ref]=<branche>'`
  L'entrée `ref` est un nom de branche, pas un commit ni une étiquette : git afficherait
  alors le titre du commit dans le journal public. Le workflow ne lit que `refs/heads/<ref>`
  et échoue sans rien montrer dans les autres cas.
- Lire un journal chiffré, avec la clé privée du dépôt, dans le dossier de l'artefact :
  `CLE=$(openssl pkeyutl -decrypt -inkey <clé privée> -pkeyopt rsa_padding_mode:oaep -in cle.bin)`
  puis `openssl enc -d -aes-256-cbc -pbkdf2 -in resultats.tgz.enc -pass "pass:$CLE" | tar xz`.

La publication programmée, l'intégration de la routine, le relevé Search Console et la
sonde d'état restent dans le dépôt privé (environ 9 minutes par jour).

## Mise en ligne du site (projet Netlify du site)

Les constructions Netlify de l'équipe sont limitées à 300 minutes par mois (offre gratuite) :
épuisées le 18 décembre 2026, elles sont en pause jusqu'au 1er janvier, et le site reste en
ligne sans recevoir les nouveaux commits. Ce workflow construit le site sur les machines
gratuites de ce dépôt et l'envoie à Netlify avec sa CLI : un envoi construit ailleurs ne compte
pas dans ces minutes, ni dans les minutes Actions du dépôt privé.

- Workflow « Site - mise en ligne » (`site-mise-en-ligne.yml`, `outils/site_mise_en_ligne.sh`).
- Secrets : `SITE_REPO_TOKEN` (le même que pour le contrôle des articles) et
  `NETLIFY_AUTH_TOKEN`, jeton personnel Netlify créé par Pierre (Netlify, User settings,
  Applications, Personal access tokens). Sans l'un des deux, le workflow s'arrête sans rien
  faire et sans échec. Le jeton Netlify ouvre tout le compte Netlify : il ne sert qu'ici, ne
  s'affiche jamais, et se remplace sous le même nom de secret quand il expire.
- Déroulé : construction du dernier commit de la branche avec les variables du projet Netlify
  (contexte production), envoi en brouillon (adresse à part, non indexée), vérifications du
  brouillon (accueil, articles, calendrier, accueils en, de et es, plan du site, liste des
  articles, page absente en 404 ; aucun article daté dans le futur ; au plus cinq articles de la
  production absents), puis nouvelle construction et envoi en production, contrôle que le
  déploiement publié est celui envoyé, et IndexNow pour les articles qui viennent de sortir. Un
  brouillon en défaut ne touche pas la production. Deux constructions parce que l'extension
  Next.js de Netlify range le dossier publié pendant la construction : un envoi lancé après coup
  partirait avec le mauvais dossier.
- Fonctions, fonctions programmées (`netlify/functions/`) et Netlify Blobs partent avec chaque
  envoi, comme avec une construction Netlify.
- Lancer après un changement de main (fusion, passage de la routine) :
  `gh api -X POST repos/pierridotite/hortenia-tests-agents/actions/workflows/site-mise-en-ligne.yml/dispatches -f ref=main`
  Rien n'est envoyé quand la production porte déjà le dernier commit de main, ni quand main n'a
  changé que `docs/` ou `.github/`.
- Variable d'environnement changée dans Netlify, même commit : ajouter `-f 'inputs[forcer]=true'`.
- Brouillon seul, sans production : `-f 'inputs[brouillon]=true'`. Brouillon d'une branche du
  site : `-f 'inputs[ref]=<branche>'` (une autre branche que main ne va jamais en production).
  L'adresse du brouillon est dans le journal chiffré.
- En secours, un passage automatique toutes les 30 minutes, souvent en retard (le cron de GitHub
  part ici avec des heures de décalage). Il ne réessaie pas un commit dont l'envoi a échoué, et
  une lecture en défaut (jeton expiré) ne le fait pas échouer : lancer à la main pour voir
  l'erreur.
- Un passage à la fois. Un passage lancé pendant qu'un autre attend prend sa place : attendre la
  fin d'un passage avant d'en lancer un autre avec d'autres entrées.
- Le journal public ne donne que OK ou ÉCHEC, l'étape, des nombres et le commit en 7 signes. Le
  détail (construction, réponses de la CLI, adresses) est dans l'artefact chiffré
  `journaux-chiffres-site-mise-en-ligne`, à lire comme celui du contrôle des articles.
- Quand les constructions Netlify reprendront, chaque commit de main serait construit deux fois
  (par Netlify et ici). Arrêter les constructions automatiques de Netlify (Build & deploy,
  Continuous deployment, « Stop builds ») garderait les minutes, mais coupe aussi les aperçus
  des demandes de fusion : choix à faire par Pierre.
