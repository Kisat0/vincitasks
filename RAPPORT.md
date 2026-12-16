# Rapport de TP – CI/CD M1

Nom(s) : Ben Youcef GHANEM (@kisat0)
Dépôt : https://github.com/Kisat0/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

### Synthèse

| Objectif | Mise en œuvre | Preuve |
|---|---|---|
| Branche main protégée | Ruleset `protection-main` : PR obligatoire, 1 approbation, revue Code Owners, checks CI requis, push forcé et suppression interdits, aucun contournement | Captures étapes 3, 4 et 12 |
| Règles de contribution | `CODEOWNERS` et modèle de PR | Contenu ci-dessous |
| PR « priorite » | Conventional Commits, 3 tests, revue avec commentaire | Détail section 5 |
| Pipeline CI | 2 jobs (lint, test), `needs`, matrice 3.11/3.12, permissions minimales, artefact JUnit, cache pip, `concurrency` | Workflow complet ci-dessous, captures étapes 8 à 13 |

### 1. Vérification locale du code de départ

Après import du code, les tests et le lint passent en local.

![pytest : tests au vert](docs/captures/etape1-pytest-ok.png)

![ruff : All checks passed](docs/captures/etape1-ruff-ok.png)

### 2. Règles de contribution

`.github/CODEOWNERS` :

    * @Kisat0 @Etem-Source @SerunthiS
    /.github/workflows/ @Kisat0 @Etem-Source

L'auteur et les deux relecteurs sont propriétaires du code. Le dossier `.github/workflows/`
a deux propriétaires : avec la revue Code Owners obligatoire, un propriétaire unique, auteur
des modifications du pipeline, ne pourrait jamais les faire valider (GitHub interdit
d'approuver sa propre PR).

`.github/pull_request_template.md` : chaque PR est pré-remplie avec quatre sections
obligatoires (Pourquoi, Quoi, Comment tester, Impact sécurité), plus des cases à cocher sur
les tests, la CI, l'absence de secrets et la justification des nouvelles dépendances.
Le relecteur sait ainsi ce qui change, pourquoi, et comment le vérifier.

### 3. Protection de la branche main

![Configuration du ruleset](docs/captures/etape3-ruleset.png)

| Règle | Risque couvert |
|---|---|
| Restrict deletions | Empêche la suppression accidentelle ou malveillante de la branche principale et de son historique. |
| Block force pushes | Empêche de réécrire l'historique publié, et donc de faire disparaître des commits déjà validés. |
| Require a pull request before merging (1 approbation) | Plus aucun code n'arrive sur main sans passer par une PR visible, traçable et relue par une autre personne. |
| Dismiss stale pull request approvals | Une approbation ne couvre que le code relu : tout nouveau commit invalide l'accord donné. |
| Require review from Code Owners | Les responsables du code concerné doivent valider toute modification, notamment sur le pipeline CI. |
| Require conversation resolution | Une remarque de revue ne peut pas être ignorée : elle doit être traitée avant fusion. |
| Require status checks to pass (Lint (ruff), Test (Python 3.11), Test (Python 3.12)) | Une PR qui casse le lint ou les tests ne peut pas être fusionnée, même approuvée. |
| Require branches to be up to date before merging | Les checks sont rejoués sur la dernière version de main, ce qui évite qu'une fusion casse main alors que la PR était verte. |
| Bypass list vide | Personne, administrateur compris, ne peut contourner les règles. |

Organisation : travail réalisé seul. Deux relecteurs (@Etem-Source et @SerunthiS) ont été
ajoutés comme collaborateurs uniquement pour relire et approuver les PR, ce qui permet
d'exiger 1 approbation. Avant leur ajout, la règle était à 0 approbation, conformément à la
consigne pour un travail seul ; la PR « priorite » a été fusionnée pendant cette période,
avec une relecture en commentaire.

### 4. Preuve du refus de push direct

Un commit poussé directement sur main est refusé par le ruleset (erreur GH013). Le commit
local a ensuite été annulé avec `git reset --hard origin/main`.

![Push direct refusé](docs/captures/etape4-push-refuse.png)

### 5. Pull Request « priorite »

- Branche `feat/priorite-taches`.
- Modifications :
  - `app/db.py` : colonne `priority TEXT NOT NULL DEFAULT 'normale'` ;
  - `app/routes.py` : lecture du champ `priorite`, validation (`basse`, `normale`, `haute`,
    sinon réponse 400), ajout dans `_to_dict`.
- Tests ajoutés dans `tests/test_tasks.py` :
  - `test_priorite_par_defaut` : une tâche créée sans priorité vaut `normale` ;
  - `test_priorite_valide` : une priorité `haute` est bien enregistrée ;
  - `test_priorite_invalide_refusee` : une priorité `critique` est refusée avec un code 400.
- Commits au format Conventional Commits : `feat: ajout du champ priorite`,
  `test: ajout des tests du champ priorite`.
- PR ouverte avec le modèle rempli, relue en commentaire avant fusion.

### 6. Workflow CI final

`.github/workflows/ci.yml` :

    name: CI

    on:
      push:
        branches: [main]
      pull_request:
        branches: [main]

    permissions:
      contents: read

    concurrency:
      group: ci-${{ github.ref }}
      cancel-in-progress: true

    jobs:
      lint:
        name: Lint (ruff)
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-python@v5
            with:
              python-version: "3.12"
              cache: pip
              cache-dependency-path: requirements-dev.txt
          - run: pip install -r requirements-dev.txt
          - run: ruff check .

      test:
        name: Test (Python ${{ matrix.python-version }})
        needs: lint
        runs-on: ubuntu-latest
        strategy:
          fail-fast: false
          matrix:
            python-version: ["3.11", "3.12"]
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-python@v5
            with:
              python-version: ${{ matrix.python-version }}
              cache: pip
              cache-dependency-path: requirements-dev.txt
          - run: pip install -r requirements-dev.txt
          - run: pytest --junitxml=rapport-tests.xml
          - name: Archiver le rapport JUnit
            if: always()
            uses: actions/upload-artifact@v4
            with:
              name: rapport-tests-${{ matrix.python-version }}
              path: rapport-tests.xml

| Élément | Rôle |
|---|---|
| `on: push` et `pull_request` sur main | Le pipeline tourne sur chaque PR et après chaque fusion. |
| `permissions: contents: read` | Moindre privilège : le token du workflow ne peut que lire le code. |
| `concurrency` | Annule l'exécution en cours quand un nouveau commit arrive sur la même branche (étape 13). |
| Job `lint`, puis `test` avec `needs: lint` | Si le lint échoue, les tests ne tournent pas : pas de temps de runner gaspillé sur du code déjà refusé. |
| Matrice 3.11 / 3.12 | L'API est testée sur les deux versions supportées, en parallèle. |
| `fail-fast: false` | Chaque version va au bout : on sait si un problème touche une seule version ou les deux. |
| `cache: pip` | Les paquets téléchargés sont réutilisés d'une exécution à l'autre (étape 11). |
| `upload-artifact` avec `if: always()` | Le rapport JUnit est conservé même en cas d'échec, c'est-à-dire quand on en a besoin. Un artefact par version. |
| `name:` sur chaque job | Noms lisibles, utilisés comme checks obligatoires dans le ruleset. |

### 7. Premier pipeline (étape 8)

Première version : un seul job `test` (installation, ruff, pytest).

- Durée totale du workflow : 14 s (exécution CI #2, PR #6) ; durée du job `test` : 10 s.
- Durée de `pip install` : 3 s, soit environ 30 % du job. C'est l'étape la plus longue :
  toutes les dépendances sont téléchargées à chaque exécution, car le runner démarre vierge.

![Durée du workflow](docs/captures/etape8-duree-job.png)

![Durée de pip install](docs/captures/etape8-duree-pip-install.png)

![Étapes du job](docs/captures/etape8-vue-jobs.png)

### 8. Analyse de l'échec volontaire (étape 9)

- Modification : `test_health` attend `"status" == "ko"` au lieu de `"ok"` (PR #9).
- Délai entre le push et la détection de l'échec : environ 15 secondes. L'exécution CI #4 a
  duré 13 s au total, et le job `test` a signalé l'échec après 9 s.
- Ligne des logs indiquant la cause :
  `FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'`.
  Pytest indique le fichier, le test, la ligne fautive (`tests/test_tasks.py:4`) et l'écart
  entre la valeur reçue (`ok`) et la valeur attendue (`ko`).
- Retour au vert : `git revert HEAD` poussé, exécution CI #5 verte. Le revert ajoute un commit
  d'annulation au lieu de réécrire l'historique, sans push forcé.
- Pourquoi ce délai compte : le développeur apprend qu'il a cassé quelque chose en quelques
  secondes, tant qu'il a encore la modification en tête. Corriger coûte alors quelques
  minutes, contre des heures si le bug est découvert en recette ou en production, comme lors
  des deux incidents du mois dernier, causés par du code jamais testé. Une boucle de retour
  courte incite aussi l'équipe à pousser souvent, par petits incréments, plutôt que
  d'accumuler des changements risqués.

![Logs du test cassé](docs/captures/etape9-test-casse.png)

![PR avec check en échec](docs/captures/etape9-fail.png)

### 9. Pipeline industrialisé (étape 10)

Le workflow est découpé en un job de lint et deux jobs de test (matrice), qui ne démarrent
qu'après la réussite du lint. Chaque job de test publie son rapport JUnit comme artefact.

![Graphe des jobs : lint puis matrice de tests](docs/captures/etape10-jobs-matrice.png)

![Artefacts JUnit par version de Python](docs/captures/etape10-artefacts-junit.png)

### 10. Cache pip (étape 11)

Mesures sur le job `Test (Python 3.12)` :

| Mesure | Durée `pip install` |
|---|---|
| Sans cache | 3 s |
| Avec cache, 1er passage (cache vide, créé en fin de job) | 3 s |
| Avec cache, 2e passage (cache restauré) | 3 s |

Fonctionnement : en fin de job, `setup-python` sauvegarde le dossier des paquets téléchargés
(`~/.cache/pip`) sous une clé calculée à partir du contenu de `requirements-dev.txt`. À
l'exécution suivante, si ce fichier n'a pas changé, le cache est restauré et pip réutilise
les paquets au lieu de les télécharger. Si une dépendance change, la clé change : le cache
est reconstruit, sans risque d'utiliser une version périmée.

Analyse : le cache fonctionne. Au second passage, pip affiche `Using cached ...` au lieu de
`Downloading ...` pour chaque paquet. Le gain mesuré est pourtant nul, pour trois raisons :
- le projet n'a qu'une dizaine de dépendances légères (quelques Mo au total), que les runners
  GitHub, très bien connectés à PyPI, téléchargent en une fraction de seconde ;
- seuls les paquets téléchargés sont en cache, pas l'environnement installé : pip doit
  toujours résoudre les dépendances et installer chaque paquet, et c'est cette partie qui
  occupe l'essentiel des 3 s ;
- la restauration du cache a elle-même un coût, qui compense le téléchargement évité.

Le cache reste pertinent : sur un projet avec des centaines de dépendances ou des paquets
lourds (numpy, pandas, paquets à compiler), il évite des dizaines de secondes, voire des
minutes, à chaque exécution, et protège le pipeline d'une indisponibilité temporaire de PyPI.
Pour un gain réel ici, il faudrait mettre en cache l'environnement virtuel complet, avec
`actions/cache` sur `.venv`.

![Sans cache : téléchargement des paquets](docs/captures/etape11-sans-cache.png)

![Avec cache, 2e passage : paquets servis depuis le cache](docs/captures/etape11-cache-2e-passage.png)

### 11. Checks obligatoires (étape 12)

Les trois jobs (`Lint (ruff)`, `Test (Python 3.11)`, `Test (Python 3.12)`) sont déclarés
comme checks requis dans le ruleset, avec obligation d'être à jour par rapport à main.

Preuve : un test a été volontairement cassé sur une PR approuvée. Les jobs de test échouent
et la fusion est bloquée malgré l'approbation : la CI est désormais une condition de fusion,
au même titre que la revue. Le test a ensuite été rétabli par `git revert`.

![Merge bloqué par les checks obligatoires](docs/captures/etape12-merge-bloque.png)

### 12. Badge et annulation des exécutions obsolètes (étape 13)

- Badge CI en tête du README : l'état du pipeline sur main est visible d'un coup d'œil.
- Bloc `concurrency` (groupe `ci-${{ github.ref }}`, `cancel-in-progress: true`) : quand un
  nouveau commit arrive sur une branche, l'exécution en cours sur cette même branche est
  annulée. On ne gaspille pas de minutes de runner sur un commit déjà dépassé, et le
  résultat affiché correspond toujours au dernier commit.

![Badge CI dans le README](docs/captures/etape13-badge.png)

### 13. Difficultés rencontrées

- Renommage du dossier local après création du venv : les scripts de `.venv/bin` contiennent
  des chemins absolus, il a fallu recréer le venv. L'éditeur, resté ouvert sur l'ancien
  chemin, enregistrait les modifications au mauvais endroit.
- Confusion entre le nom de la colonne SQL (`priority`) et le champ JSON (`priorite`), ce qui a
  provoqué une `OperationalError: no such column` dans les tests.
- Commit créé par erreur sur une branche nommée `tests/test_tasks.py` ; récupéré sur
  `feat/priorite-taches` avec `git cherry-pick`, puis branche supprimée.
- Un défaut de lint (W292, saut de ligne final manquant) est arrivé sur main avec la PR
  « priorite », fusionnée avant la mise en place de la CI. Le premier pipeline l'a détecté
  en quelques secondes ; il a été corrigé par un commit `style:`. C'est exactement le risque
  que la CI obligatoire couvre.
- Revue Code Owners : avec un propriétaire unique sur `.github/workflows/`, l'auteur ne pouvait
  pas faire valider ses propres modifications du pipeline. Résolu en ajoutant un relecteur
  comme second propriétaire.
- Python 3.13 en local alors que le projet cible 3.11/3.12 ; la matrice CI couvre les deux
  versions cibles.
- `docker pull` de l'image échoue sur Mac Apple Silicon (`no matching manifest for
  linux/arm64`) : l'image n'est construite que pour `linux/amd64`. Le digest a été lu avec
  `docker buildx imagetools inspect`, sans télécharger l'image. Pour supporter ARM, il
  faudrait ajouter `platforms: linux/amd64,linux/arm64` au build.

## Jour 2 – Build, versionnement et déploiement continu

### Étapes 1 et 2 – Dockerfile et test local

Exigences couvertes par le `Dockerfile` :
- multi-stage : l'étape `build` installe les dépendances dans `/install`, l'image finale ne
  copie que ce dossier (ni pip ni cache de build dans l'image livrée) ;
- image de base `python:3.12-slim` ;
- ordre des couches : `requirements.txt` est copié et installé avant le code, donc une
  modification du code ne relance pas l'installation des dépendances ;
- utilisateur non root (UID 10001) ;
- serveur gunicorn sur le port 8000 ;
- argument de build `APP_VERSION` recopié dans la variable d'environnement du même nom ;
- base SQLite dans `/tmp` (`VINCITASKS_DB=/tmp/vincitasks.db`) ;
- `HEALTHCHECK` sur `/health`, écrit en Python car l'image slim ne contient pas `curl`.

Le `.dockerignore` exclut `.git`, `.venv`, `tests`, `*.db` et les fichiers de travail, pour
ne pas embarquer de code inutile ni de données locales dans l'image.

| Image | Taille sur disque | Taille compressée |
|---|---|---|
| `python:3.12-slim` (multi-stage) | 222 Mo | 47,6 Mo |
| `python:3.12` (image complète) | 1,64 Go | 411 Mo |

L'image slim est environ 7 fois plus légère : moins de temps de téléchargement à chaque
déploiement, moins d'espace sur le registre, et surtout une surface d'attaque réduite.
L'image complète embarque des compilateurs, des en-têtes et des centaines de paquets système
inutiles à l'exécution, autant de vulnérabilités potentielles.

Test local : l'API répond avec la version passée au build, et le processus tourne avec
l'utilisateur non root `vincitasks` (UID 10001).

![Test local : version et utilisateur](docs/captures/j2-etape2-test-local.png)

![Comparaison des tailles d'images](docs/captures/j2-etape2-tailles-images.png)

### Étape 3 – Publication de l'image depuis le pipeline

Workflow `.github/workflows/cd.yml`, déclenché sur push dans main et sur les tags `v*.*.*`.
Job `image` :
- permissions limitées à `contents: read` et `packages: write`, avec `permissions: {}` au
  niveau du workflow pour tout refuser par défaut ;
- connexion à `ghcr.io` avec `secrets.GITHUB_TOKEN`, un jeton temporaire fourni par GitHub
  pour chaque exécution : aucun secret en clair dans le dépôt ;
- tags calculés par `docker/metadata-action` : `sha-<commit>` (traçabilité vers le commit
  exact) et `<version>` semver sur les tags Git ;
- build et push avec `docker/build-push-action`, `APP_VERSION` passé en argument de build ;
- cache de build `type=gha` : les couches inchangées sont reprises du cache GitHub Actions
  au lieu d'être reconstruites.

![Workflow CD au vert](docs/captures/j2-etape3-cd-vert.png)

### Étape 4 – Première version

Tag annoté `v1.0.0` poussé sur main. L'image est publiée sur GHCR avec les tags `1.0.0` et
`sha-xxxxxxx`.

Digest de l'image 1.0.0 :
`sha256:34f7871287063b9faf165c430a7ffd6e733501c955735558e6829bdd792b8cd3`

Tag ou digest : un tag (`1.0.0`, `latest`) est une étiquette mobile, qu'on peut à tout moment
déplacer vers une autre image. Le digest est l'empreinte cryptographique du contenu de
l'image : il est immuable et garantit que l'on déploie exactement l'image testée, octet pour
octet.

L'image est publiée pour `linux/amd64` uniquement, l'architecture des runners GitHub. Elle
contient aussi une attestation de provenance générée par Buildx (manifeste
`unknown/unknown`), qui documente comment l'image a été construite.

![Package GHCR avec les tags 1.0.0 et sha](docs/captures/j2-etape4-package-tags.png)

### Étape 5 – Environnements

| Environnement | Règles de protection | Branches et tags autorisés |
|---|---|---|
| `recette` | Aucune : déploiement automatique | `main`, tags `v*` |
| `production` | Approbation obligatoire (@Etem-Source ou @SerunthiS), auto-approbation interdite, aucun contournement administrateur | `main`, tags `v*` |

- L'approbation obligatoire en production impose une validation humaine avant toute mise en
  production, même quand le pipeline est vert.
- « Prevent self-review » : la personne qui déclenche le déploiement ne peut pas l'approuver
  elle-même. Le contrôle repose sur quatre yeux.
- Le contournement administrateur est désactivé : même le propriétaire du dépôt ne peut pas
  forcer un déploiement en production sans approbation.
- La restriction aux branches et tags garantit que seul du code fusionné dans main, ou une
  version taguée, peut être déployé. Une branche de travail ne peut jamais atteindre un
  environnement.

![Configuration de l'environnement production](docs/captures/j2-etape5-env-production.png)

### Étape 6 – Jobs de déploiement

Scripts :
- `scripts/deploy.sh` : supprime l'ancien conteneur de l'environnement s'il existe, puis
  lance la nouvelle image sur le port 8000 ;
- `scripts/smoke-test.sh` : interroge `/health` jusqu'à 20 fois (40 s au maximum) et vérifie
  que la version renvoyée par l'application est exactement celle attendue. L'application
  doit donc répondre, et c'est la bonne version qui tourne ;
- `.gitattributes` (`*.sh text eol=lf`) : force les fins de ligne Unix sur les scripts, pour
  éviter un échec sur le runner Linux si un fichier est édité sous Windows. Les scripts sont
  appelés avec `bash scripts/...`, sans dépendre du droit d'exécution.

Workflow `cd.yml`, trois jobs enchaînés :

| Job | Dépend de | Environnement | Permissions |
|---|---|---|---|
| `image` | – | – | `contents: read`, `packages: write` |
| `deploy-recette` | `image` | `recette` | `contents: read`, `packages: read` |
| `deploy-production` | `image`, `deploy-recette` | `production` | `contents: read`, `packages: read` |

- Le job `image` expose deux sorties : la version (`steps.meta.outputs.version`) et la
  référence immuable `ghcr.io/kisat0/vincitasks@sha256:...`, construite à partir du digest
  renvoyé par `build-push-action`. Le nom du dépôt est passé en minuscules avec
  `${GITHUB_REPOSITORY,,}`.
- Les deux déploiements utilisent cette référence par digest : on déploie exactement l'image
  construite et testée en recette, même si un tag est déplacé entre-temps.
- Les jobs de déploiement n'ont que `packages: read`, plus `contents: read`, nécessaire au
  checkout des scripts. Ils ne peuvent ni modifier le code ni publier d'image.
- La production ne démarre qu'après la réussite de la recette (`needs`) et l'approbation
  d'un relecteur (environnement `production`).
- Le résumé de déploiement passe les valeurs par des variables `env:` au lieu de les injecter
  directement dans le script, pour se protéger d'une injection de commandes.

### Étape 7 – Déroulé complet

Fusion de la PR, puis exécution automatique du workflow CD sur main (commit `e40b5b8`) :

| Job | Résultat | Durée |
|---|---|---|
| Image | Construite et publiée sur GHCR | 29 s |
| Déploiement recette | Déployée par digest, test de fumée réussi | 14 s |
| Déploiement production | En attente d'approbation, puis approuvée par @Etem-Source | – |

Le pipeline s'arrête avant la production tant qu'un relecteur n'a pas validé. L'auteur
(@Kisat0) ne peut pas approuver son propre déploiement (« Prevent self-review »).

![Attente d'approbation avant la production](docs/captures/j2-etape7-attente-approbation.png)

Une fois l'approbation donnée, le job production déploie la même image, repasse le test de
fumée et publie un résumé traçable : image, version, commit et auteur.

| Élément | Valeur |
|---|---|
| Image | `ghcr.io/kisat0/vincitasks@sha256:e7c4ff9830b18234a3b8d813419ec86b634b02e9f31745f09b80bf1625c86e12` |
| Version | `sha-e40b5b8` |
| Commit | `e40b5b839f7a6c0922374de05351c5ed5492deca` |
| Auteur | Kisat0 |
| Approbation |

### Étape 8 – Release automatique

Job `release` ajouté au workflow CD :
- exécuté uniquement sur un tag de version (`if: startsWith(github.ref, 'refs/tags/v')`) ;
- placé après `deploy-production` : une release n'est publiée qu'une fois la version
  réellement en production ;
- seul job avec `contents: write`, nécessaire pour créer la release ; les autres jobs restent
  en lecture seule ;
- `gh release create --generate-notes --verify-tag` : notes générées à partir des PR
  fusionnées, et échec si le tag n'existe pas.

Version `v1.1.0` publiée : image `1.1.0` construite, déployée en recette puis en production
après approbation, et release GitHub créée automatiquement.

Justification semver : la version 1.1.0 apporte, par rapport au code de départ, le champ
`priorite`. C'est une fonctionnalité nouvelle et rétrocompatible : le champ est optionnel
(valeur par défaut `normale`), les clients existants qui ne l'envoient pas continuent de
fonctionner, et aucune route ni aucun champ existant n'est modifié ou supprimé. Une
fonctionnalité sans rupture de compatibilité correspond à un incrément mineur (1.0.0 vers
1.1.0). Un correctif seul aurait donné un incrément de patch (1.0.1), une rupture de
compatibilité un incrément majeur (2.0.0).

Remarque : dans ce dépôt, le tag v1.0.0 a été posé après la fusion de la PR « priorite ».
Les images 1.0.0 et 1.1.0 contiennent donc le même code applicatif ; elles ne diffèrent que
par leur numéro de version. Dans un flux normal, v1.0.0 aurait été posé sur le code de départ,
avant la fonctionnalité.

Les notes générées automatiquement le confirment : entre v1.0.0 et v1.1.0, seules les PR #12,
#13 et #14 (pipeline de déploiement et documentation) ont été fusionnées.

![Release v1.1.0](docs/captures/j2-etape8-release.png)

![Pipeline complet sur le tag v1.1.0](docs/captures/j2-etape8-pipeline-tag.png)

### Étape 9 – Workflow de retour arrière

Workflow `.github/workflows/rollback.yml`, déclenché manuellement (`workflow_dispatch`) avec une
entrée obligatoire `version` :
- exécuté dans l'environnement `production` : un retour arrière est une mise en production
  comme une autre, il exige donc la même approbation ;
- validation du format de la version (`X.Y.Z`) avant toute utilisation : on ne fait pas
  confiance à une saisie libre, ce qui bloque aussi toute tentative d'injection de commandes ;
- `docker pull` de `ghcr.io/kisat0/vincitasks:<version>`, avec un échec explicite et un message
  clair si l'image n'existe pas ;
- le tag est converti en digest après le pull, pour tracer l'image exacte redéployée ;
- déploiement avec le même script que le CD, puis test de fumée vérifiant que la version
  servie est bien celle demandée ;
- résumé publié : version restaurée, image par digest, auteur du déclenchement ;
- permissions limitées à `contents: read` et `packages: read`.

### Étape 10 – Exercice d'incident

Scénario : la version 1.1.0 est déclarée défectueuse par le support, il faut revenir à la 1.0.0.

| Moment | Heure (Europe/Paris) |
|---|---|
| Décision de retour arrière, lancement de Rollback production avec `1.0.0` | 15:15:00 |
| Approbation du déploiement par @Etem-Source | ~15:17 |
| Test de fumée réussi (version 1.0.0 servie) | 15:17:24 |

Temps de restauration mesuré : environ 2 min 24 s, de la décision au test de fumée réussi.
L'exécution du workflow elle-même a duré 1 min 13 s, approbation comprise.

Lecture des logs : la première requête du test de fumée a échoué (`Connection reset by peer`),
car gunicorn démarrait encore. Le script a réessayé deux secondes plus tard et l'application a
répondu avec la bonne version. La boucle de 20 tentatives évite ainsi un faux échec au démarrage.

Analyse : la partie technique (pull, déploiement, test) prend une vingtaine de secondes.
L'essentiel du temps est humain : lancer le workflow et obtenir l'approbation.

Pistes pour réduire ce temps :
- Pré-autoriser le retour arrière vers une version déjà validée en production : par exemple
  un environnement `production-rollback` avec une approbation allégée, ou une équipe d'astreinte
  notifiée automatiquement et habilitée à approuver. On garde le contrôle, sans attendre un
  relecteur indisponible.
- Garder l'ancienne version prête à servir (déploiement blue/green) : la version précédente
  reste démarrée à côté de la nouvelle, et le retour arrière consiste seulement à rebasculer
  le trafic, en quelques secondes et sans pull ni démarrage.
- Déclencher le retour arrière automatiquement quand le test de fumée ou la supervision
  détecte une anomalie après un déploiement, sans attendre le signalement du support.

![Retour arrière réussi](docs/captures/j2-etape10-rollback-resume.png)

![Test de fumée horodaté](docs/captures/j2-etape10-smoke-test.png)

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline