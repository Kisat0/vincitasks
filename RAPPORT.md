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

## Jour 2 – Build, versionnement et déploiement continu

### Synthèse

| Objectif | Mise en œuvre | Preuve |
|---|---|---|
| Image Docker | Multi-stage, `python:3.12-slim`, non root (UID 10001), gunicorn, `APP_VERSION`, `HEALTHCHECK` | Dockerfile ci-dessous, captures étape 2 |
| Publication | GHCR, tags `sha-<commit>` et semver, cache de build `type=gha` | Captures étapes 3 et 4 |
| Permissions minimales | `permissions: {}` par défaut, droits accordés job par job, aucun secret en clair | Workflows complets ci-dessous |
| Environnements | Recette automatique, production avec approbation obligatoire et sans contournement | Captures étapes 5 et 7 |
| Déploiement | Par digest, test de fumée vérifiant la version, résumé traçable | Captures étape 7 |
| Release | `v1.1.0` publiée automatiquement après la production | Captures étape 8 |
| Retour arrière | Workflow manuel avec approbation, restauration de la 1.0.0 en 2 min 24 s | Captures étape 10 |

### Étapes 1 et 2 – Dockerfile et test local

`Dockerfile` :

    # Étape 1 : installation des dépendances
    FROM python:3.12-slim AS build
    WORKDIR /app
    COPY requirements.txt .
    RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

    # Étape 2 : image finale
    FROM python:3.12-slim
    ARG APP_VERSION=dev
    ENV APP_VERSION=${APP_VERSION} \
        VINCITASKS_DB=/tmp/vincitasks.db \
        PYTHONDONTWRITEBYTECODE=1 \
        PYTHONUNBUFFERED=1
    WORKDIR /app
    COPY --from=build /install /usr/local
    COPY app ./app
    COPY wsgi.py .
    RUN useradd --uid 10001 --no-create-home --shell /usr/sbin/nologin vincitasks
    USER 10001
    EXPOSE 8000
    HEALTHCHECK --interval=30s --timeout=3s --start-period=10s --retries=3 \
      CMD python -c "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://localhost:8000/health', timeout=2).status == 200 else 1)"
    CMD ["gunicorn", "-b", "0.0.0.0:8000", "wsgi:app"]

Exigences couvertes :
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

Le `.dockerignore` exclut `.git`, `.github`, `.venv`, `tests`, `*.db`, `docs` et les fichiers
de travail (`__pycache__`, `.pytest_cache`, `rapport-tests.xml`), pour ne pas embarquer de
code inutile ni de données locales dans l'image.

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

Workflow `.github/workflows/cd.yml`, déclenché sur push dans main et sur les tags `v*.*.*`
(version finale, après les étapes 6 et 8) :

    name: CD

    on:
      push:
        branches: [main]
        tags: ["v*.*.*"]

    permissions: {}

    jobs:
      image:
        name: Image
        runs-on: ubuntu-latest
        permissions:
          contents: read
          packages: write
        outputs:
          version: ${{ steps.meta.outputs.version }}
          image: ${{ steps.ref.outputs.image }}
        steps:
          - uses: actions/checkout@v4

          - uses: docker/setup-buildx-action@v3

          - uses: docker/login-action@v3
            with:
              registry: ghcr.io
              username: ${{ github.actor }}
              password: ${{ secrets.GITHUB_TOKEN }}

          - id: meta
            uses: docker/metadata-action@v5
            with:
              images: ghcr.io/${{ github.repository }}
              tags: |
                type=sha
                type=semver,pattern={{version}}

          - id: build
            uses: docker/build-push-action@v6
            with:
              context: .
              push: true
              tags: ${{ steps.meta.outputs.tags }}
              labels: ${{ steps.meta.outputs.labels }}
              build-args: |
                APP_VERSION=${{ steps.meta.outputs.version }}
              cache-from: type=gha
              cache-to: type=gha,mode=max

          - id: ref
            name: Référence immuable de l'image
            env:
              DIGEST: ${{ steps.build.outputs.digest }}
            run: echo "image=ghcr.io/${GITHUB_REPOSITORY,,}@${DIGEST}" >> "$GITHUB_OUTPUT"

      deploy-recette:
        name: Déploiement recette
        needs: image
        runs-on: ubuntu-latest
        environment: recette
        permissions:
          contents: read
          packages: read
        steps:
          - uses: actions/checkout@v4

          - uses: docker/login-action@v3
            with:
              registry: ghcr.io
              username: ${{ github.actor }}
              password: ${{ secrets.GITHUB_TOKEN }}

          - name: Déployer par digest
            run: bash scripts/deploy.sh recette "${{ needs.image.outputs.image }}"

          - name: Test de fumée
            run: bash scripts/smoke-test.sh "${{ needs.image.outputs.version }}"

      deploy-production:
        name: Déploiement production
        needs: [image, deploy-recette]
        runs-on: ubuntu-latest
        environment: production
        permissions:
          contents: read
          packages: read
        steps:
          - uses: actions/checkout@v4

          - uses: docker/login-action@v3
            with:
              registry: ghcr.io
              username: ${{ github.actor }}
              password: ${{ secrets.GITHUB_TOKEN }}

          - name: Déployer par digest
            run: bash scripts/deploy.sh production "${{ needs.image.outputs.image }}"

          - name: Test de fumée
            run: bash scripts/smoke-test.sh "${{ needs.image.outputs.version }}"

          - name: Résumé du déploiement
            env:
              IMAGE: ${{ needs.image.outputs.image }}
              VERSION: ${{ needs.image.outputs.version }}
            run: |
              {
                echo "## Déploiement en production"
                echo ""
                echo "| Élément | Valeur |"
                echo "|---|---|"
                echo "| Image | \`${IMAGE}\` |"
                echo "| Version | ${VERSION} |"
                echo "| Commit | \`${GITHUB_SHA}\` |"
                echo "| Auteur | ${GITHUB_ACTOR} |"
              } >> "$GITHUB_STEP_SUMMARY"

      release:
        name: Release
        needs: deploy-production
        if: startsWith(github.ref, 'refs/tags/v')
        runs-on: ubuntu-latest
        permissions:
          contents: write
        steps:
          - uses: actions/checkout@v4

          - name: Créer la release GitHub
            run: gh release create "$GITHUB_REF_NAME" --generate-notes --verify-tag
            env:
              GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}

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
`sha-7fd8f58`. `docker/metadata-action` ajoute aussi automatiquement le tag `latest` lors
d'une version semver ; il n'est pas utilisé pour les déploiements, qui se font par digest.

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

Jobs du workflow `cd.yml` :

| Job | Dépend de | Environnement | Permissions |
|---|---|---|---|
| `image` | – | – | `contents: read`, `packages: write` |
| `deploy-recette` | `image` | `recette` | `contents: read`, `packages: read` |
| `deploy-production` | `image`, `deploy-recette` | `production` | `contents: read`, `packages: read` |
| `release` (tags uniquement) | `deploy-production` | – | `contents: write` |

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
| Approbation | @Etem-Source |

![Résumé du déploiement en production](docs/captures/j2-etape7-resume-deploiement.png)

### Étape 8 – Release automatique

Job `release` ajouté au workflow CD :
- exécuté uniquement sur un tag de version (`if: startsWith(github.ref, 'refs/tags/v')`) ;
- placé après `deploy-production` : une release n'est publiée qu'une fois la version
  réellement en production ;
- seul job avec `contents: write`, nécessaire pour créer la release ; les autres jobs restent
  en lecture seule ;
- `gh release create --generate-notes --verify-tag` : notes générées à partir des PR
  fusionnées, et échec si le tag n'existe pas.

Version `v1.1.0` publiée : image `1.1.0` construite (25 s), déployée en recette (14 s) puis
en production après approbation (15 s), et release GitHub créée automatiquement (7 s).
La durée totale de 5 min 19 s inclut le temps d'attente de l'approbation.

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
avant la fonctionnalité. Les notes générées automatiquement le confirment : entre v1.0.0 et
v1.1.0, seules les PR #12, #13 et #14 (pipeline de déploiement et documentation) ont été
fusionnées.

![Release v1.1.0](docs/captures/j2-etape8-release.png)

![Pipeline complet sur le tag v1.1.0](docs/captures/j2-etape8-pipeline-tag.png)

### Étape 9 – Workflow de retour arrière

`.github/workflows/rollback.yml` :

    name: Rollback production

    on:
      workflow_dispatch:
        inputs:
          version:
            description: "Version à redéployer (ex. 1.0.0)"
            required: true
            type: string

    permissions: {}

    jobs:
      rollback:
        name: Rollback production
        runs-on: ubuntu-latest
        environment: production
        permissions:
          contents: read
          packages: read
        steps:
          - uses: actions/checkout@v4

          - name: Valider le format de la version
            env:
              VERSION: ${{ inputs.version }}
            run: |
              if ! [[ "$VERSION" =~ ^[0-9]+\.[0-9]+\.[0-9]+$ ]]; then
                echo "::error::Version invalide : '${VERSION}' (format attendu : X.Y.Z)"
                exit 1
              fi

          - uses: docker/login-action@v3
            with:
              registry: ghcr.io
              username: ${{ github.actor }}
              password: ${{ secrets.GITHUB_TOKEN }}

          - name: Tirer l'image demandée
            id: img
            env:
              VERSION: ${{ inputs.version }}
            run: |
              IMAGE="ghcr.io/${GITHUB_REPOSITORY,,}:${VERSION}"
              if ! docker pull "$IMAGE"; then
                echo "::error::L'image ${IMAGE} n'existe pas sur GHCR"
                exit 1
              fi
              DIGEST_REF=$(docker inspect --format '{{index .RepoDigests 0}}' "$IMAGE")
              echo "image=${DIGEST_REF}" >> "$GITHUB_OUTPUT"

          - name: Déployer
            env:
              IMAGE: ${{ steps.img.outputs.image }}
            run: bash scripts/deploy.sh production "$IMAGE"

          - name: Test de fumée
            env:
              VERSION: ${{ inputs.version }}
            run: bash scripts/smoke-test.sh "$VERSION"

          - name: Résumé du retour arrière
            env:
              IMAGE: ${{ steps.img.outputs.image }}
              VERSION: ${{ inputs.version }}
            run: |
              {
                echo "## Retour arrière en production"
                echo ""
                echo "| Élément | Valeur |"
                echo "|---|---|"
                echo "| Version restaurée | ${VERSION} |"
                echo "| Image | \`${IMAGE}\` |"
                echo "| Déclenché par | ${GITHUB_ACTOR} |"
              } >> "$GITHUB_STEP_SUMMARY"

- déclenché manuellement (`workflow_dispatch`) avec une entrée obligatoire `version` ;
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
L'exécution du workflow a duré 1 min 13 s, approbation comprise ; le job de retour arrière
lui-même a duré 15 s.

Le digest de l'image restaurée
(`sha256:34f7871287063b9faf165c430a7ffd6e733501c955735558e6829bdd792b8cd3`) est identique à
celui relevé pour la version 1.0.0 à l'étape 4 : c'est bien l'image d'origine, octet pour
octet, qui a été redéployée. C'est tout l'intérêt de tracer les déploiements par digest.

Lecture des logs : la première requête du test de fumée a échoué (`Connection reset by peer`),
car gunicorn démarrait encore. Le script a réessayé deux secondes plus tard et l'application a
répondu avec la bonne version. La boucle de 20 tentatives évite ainsi un faux échec au démarrage.

Analyse : la partie technique (pull, déploiement, test) prend 15 s. L'essentiel du temps est
humain : lancer le workflow et obtenir l'approbation.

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

### Difficultés rencontrées

- `docker pull` de l'image impossible sur Mac Apple Silicon (`no matching manifest for
  linux/arm64`) : l'image n'est construite que pour `linux/amd64`. Le digest a été lu avec
  `docker buildx imagetools inspect`, sans télécharger l'image. Pour supporter ARM, il
  faudrait ajouter `platforms: linux/amd64,linux/arm64` au build.
- Une première PR n'embarquait que le rapport : les scripts et le nouveau `cd.yml` n'avaient
  pas été créés, et le CD ne contenait que le job `image`.

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

### Étape 1 – Inventaire des secrets

`gitleaks git -v` : 30 commits analysés, 1 fuite détectée. `bandit -r app wsgi.py` :
2 alertes B105.

| Fichier et ligne | Valeur | Règle gitleaks | Alerte bandit | Vrai secret ou faux positif ? | Justification |
|---|---|---|---|---|---|
| `app/config.py:8` | `SECRET_KEY` | non détecté | B105 | Vrai secret | Clé de signature Flask : elle permet de forger des cookies de session. |
| `app/config.py:9` | `STORAGE_ACCESS_KEY_ID` | non détecté | non détecté | Vrai secret | Identifiant de clé d'accès au stockage ; associé à la clé secrète, il donne accès au compte. |
| `app/config.py:10` | `STORAGE_SECRET_ACCESS_KEY` | `generic-api-key` (commit `eee80d2`) | B105 | Vrai secret | Clé secrète d'accès au stockage, chaîne aléatoire à forte entropie (5,13). |

Aucun faux positif : les trois valeurs sont des secrets écrits en dur dans un dépôt public,
avec un commentaire « TODO : sortir ces valeurs du code ».

Les deux outils ne trouvent pas les mêmes choses, parce qu'ils ne cherchent pas de la même
façon :
- gitleaks reconnaît des **valeurs** : des formats connus (clés AWS, jetons GitHub…) ou des
  chaînes à forte entropie, et il parcourt **tout l'historique Git**. En local, il manque
  `SECRET_KEY`, dont l'entropie est trop faible parce qu'elle ressemble à des mots, ainsi que
  l'identifiant `AKIA…0001`. Les règles changent selon les versions : la version locale
  (8.xx) attend un format AWS strict qui exclut les chiffres 0 et 1, alors que la version
  utilisée en CI (8.24.3) les accepte et détecte cet identifiant. Un même outil peut donc
  donner des résultats différents selon sa version.
- bandit reconnaît des **noms** : une chaîne affectée à une variable dont le nom évoque un
  secret (`secret`, `password`, `token`…). Il ne regarde que le code actuel, pas
  l'historique, et ne détecte pas `STORAGE_ACCESS_KEY_ID`, dont le nom ne contient aucun de
  ces mots.

Conclusion : aucun outil ne détecte à lui seul les trois secrets, et l'identifiant de clé
échappe aux deux. Il faut combiner plusieurs outils, et ne pas considérer l'absence d'alerte
comme une preuve d'absence de secret.

bandit remonte aussi trois failles qui ne sont pas des secrets : B104 (`wsgi.py:6`, écoute sur
toutes les interfaces avec `debug=True`), B608 (`app/routes.py:71`, injection SQL) et B506
(`app/routes.py:79`, `yaml.load` non sûr). Elles sont traitées à l'étape 9.

![Résultat de gitleaks sur l'historique](docs/captures/j3-etape1-gitleaks.png)

![Résultat de bandit](docs/captures/j3-etape1-bandit.png)

### Étape 2 – Procédure de remédiation (si les secrets étaient réels)

Principe : un secret poussé dans un dépôt public doit être considéré comme compromis dès la
première seconde. Le retirer du code ne suffit pas ; seule la révocation le neutralise.

1. **Révoquer immédiatement, en premier** (délai PSSI R1 : 24 h maximum)
   - désactiver la clé d'accès au stockage (`STORAGE_ACCESS_KEY_ID` et la clé secrète
     associée) chez le fournisseur ;
   - générer une nouvelle `SECRET_KEY` : toutes les sessions existantes sont invalidées, ce qui
     est voulu, puisque l'ancienne clé permettait d'en forger.
   On révoque avant de nettoyer le code : tant que la clé est active, chaque minute compte.

2. **Remplacer** : créer les nouveaux secrets directement dans un gestionnaire de secrets
   (secrets d'environnement GitHub, coffre-fort), jamais dans le code, puis redéployer
   l'application avec ces nouvelles valeurs.

3. **Retirer les secrets du code** : lecture par variables d'environnement (étape 3), et
   publication d'une nouvelle image. Les images déjà publiées sur GHCR (1.0.0, 1.1.0, sha-*)
   contiennent `app/config.py` avec les anciens secrets : elles sont elles aussi
   compromises. La révocation les rend inoffensives, mais il faut les supprimer ou les
   rendre privées.

4. **Prévenir**
   - le RSSI, immédiatement (incident de sécurité) ;
   - le responsable du compte de stockage ou l'administrateur cloud, qui révoque et analyse ;
   - le responsable de l'équipe, et le DPO si des données personnelles ont pu être
     consultées (notification CNIL sous 72 h en cas de violation de données).

5. **Vérifier l'absence d'usage frauduleux**, sur la période allant du premier commit exposé
   (15/12/2026, 10:10 UTC) jusqu'à la révocation :
   - journaux d'accès du fournisseur de stockage (de type CloudTrail) : appels faits avec la
     clé, adresses IP inconnues, téléchargements massifs, ressources créées ;
   - facturation : consommation anormale ;
   - journaux applicatifs : sessions suspectes, qui auraient pu être forgées avec l'ancienne
     `SECRET_KEY` ;
   - GitHub : forks du dépôt, alertes de secret scanning.

6. **Empêcher la récidive** : gitleaks en pre-commit et en CI, push protection GitHub
   (étape 4), puis revue post-incident.

**Faut-il réécrire l'historique Git ?** (avec `git filter-repo` ou BFG)
- Avantages : le secret disparaît des futurs clones et de l'historique consultable ; les
  scanners repassent au vert sans liste d'exceptions.
- Risques : la réécriture change le SHA de tous les commits suivants. Cela casse les clones et
  les branches des autres développeurs, les références des PR, la traçabilité (les tags
  `v1.0.0`, `v1.1.0` et les images `sha-xxxxxxx` pointent vers des commits qui n'existeraient
  plus), et cela impose un push forcé sur main, que notre ruleset interdit.
- Ce que cela ne résout pas : le secret a déjà été copié (clones, forks, caches GitHub,
  archives, robots qui scannent GitHub en continu, images Docker publiées). Réécrire
  l'historique ne « dé-publie » rien.

Décision : on ne réécrit pas l'historique. La révocation suffit à neutraliser les secrets ;
les anciennes valeurs, devenues inutiles, restent dans l'historique et sont déclarées dans
`.gitleaksignore` (étape 4) avec leur date de révocation. Dans un dépôt privé et peu
partagé, la réécriture pourrait se discuter en complément de la révocation, jamais à sa place.

### Étape 3 – Externalisation des secrets

- `app/config.py` : chaque valeur en dur est remplacée par `os.environ.get("NOM", "")`. Le code
  ne contient plus aucun secret ; une variable absente donne une chaîne vide.
- Secret d'environnement `SECRET_KEY` créé dans l'environnement GitHub `production`, avec une
  nouvelle valeur aléatoire de 64 caractères hexadécimaux (`secrets.token_hex(32)`). Seuls les
  jobs qui déclarent `environment: production` peuvent la lire, et seulement après
  l'approbation du déploiement. Le job recette n'y a pas accès.
- `scripts/deploy.sh` : `docker run ... -e SECRET_KEY` transmet au conteneur la variable du même
  nom, sans que la valeur n'apparaisse dans la commande. GitHub masque en plus automatiquement
  les secrets dans les logs.
- `cd.yml` (job `deploy-production`) et `rollback.yml` : la variable est injectée par `env:`
  depuis `secrets.SECRET_KEY`, uniquement dans l'étape de déploiement.

Vérification : les 9 tests passent toujours, et bandit ne signale plus aucune alerte B105.

![bandit sans alerte B105](docs/captures/j3-etape3-bandit-sans-b105.png)

### Étape 4 – gitleaks en CI et en pre-commit

**En CI** : workflow `.github/workflows/security.yml`, job `Secrets (gitleaks)`. Le checkout
utilise `fetch-depth: 0` pour récupérer tout l'historique Git, et non le seul dernier commit :
gitleaks peut ainsi analyser chaque commit passé, conformément à la règle R1 (aucun secret
dans le code ni dans l'historique).

**Pourquoi le job échoue alors que les secrets ont été retirés** : le retrait du secret crée un
nouveau commit, mais l'ancien commit (`eee80d2`), qui l'a introduit, reste dans l'historique.
gitleaks analyse tout l'historique, donc il retrouve toujours le secret. C'est le
comportement attendu : un secret retiré du code n'est pas un secret effacé.

![gitleaks détecte toujours le secret dans l'historique](docs/captures/j3-etape4-gitleaks-historique.png)

Comme l'historique n'est pas réécrit (voir étape 2), le secret révoqué est déclaré dans
`.gitleaksignore` par son empreinte, avec un commentaire indiquant sa date de révocation :

    # STORAGE_SECRET_ACCESS_KEY (app/config.py:10) - révoqué le 2026-12-17
    eee80d28abda82b0ae74f6722903ac8ac179f1d7:app/config.py:generic-api-key:10

L'empreinte désigne un commit, un fichier, une règle et une ligne précis : seule cette
occurrence est ignorée. Le même secret, s'il réapparaissait ailleurs ou dans un nouveau
commit, serait à nouveau détecté. Ce fichier ne doit contenir que des secrets déjà révoqués.

![gitleaks après déclaration du secret révoqué](docs/captures/j3-etape4-gitleaks-ignore.png)

**En pre-commit** : `.pre-commit-config.yaml` avec le hook gitleaks, activé par
`pre-commit install`. Le scan se fait sur la machine du développeur, avant même la création
du commit : le secret ne quitte jamais le poste. C'est le contrôle le plus précoce (« shift
left »), la CI restant le filet de sécurité si le hook est contourné ou absent.

Test : un fichier contenant un faux jeton GitHub (`ghp_` suivi de 36 caractères) est refusé
au commit (règle `github-pat`, entropie 4,97). gitleaks masque d'ailleurs la valeur
(`REDACTED`) dans sa sortie.

![Commit refusé par le hook pre-commit](docs/captures/j3-etape4-precommit-refuse.png)

**Sur GitHub** : secret scanning et push protection activés. GitHub analyse le dépôt et bloque
au moment du `git push` les secrets de formats connus. C'est une troisième couche, côté
serveur, qui protège même un développeur sans hook pre-commit.

![Secret scanning et push protection activés](docs/captures/j3-etape4-secret-scanning.png)

### Étape 5 – Durcissement des workflows

Appliqué aux quatre workflows (`ci.yml`, `cd.yml`, `rollback.yml`, `security.yml`) :

| Mesure | Mise en œuvre | Risque couvert |
|---|---|---|
| Moindre privilège | `permissions: {}` au niveau du workflow, puis droits explicites job par job | Un job compromis ne dispose que des droits dont il a besoin (règle R7). |
| `persist-credentials: false` | Sur chaque `actions/checkout`, aucun job ne poussant de code | Par défaut, le jeton est conservé dans `.git/config` après le checkout ; une étape ou une dépendance malveillante pourrait le lire et l'utiliser. |
| Épinglage par SHA | `actions/checkout@11d5960a326750d5838078e36cf38b85af677262 # v4.4.0` et `actions/setup-python@a26af69be951a213d495a4c3e4e4022e16d87065 # v5.6.0` | Un tag (`v4`) peut être déplacé vers un autre code, par exemple si le dépôt de l'action est compromis ; un SHA de commit est immuable. La version en commentaire garde la lisibilité. |
| Pas d'expression dans `run:` | Aucun `${{ github.event... }}` dans une commande ; toutes les valeurs dynamiques (`needs.*`, `inputs.*`, `steps.*`) passent par `env:` | Injection de commandes : un titre de PR ou une saisie contenant du shell serait sinon exécuté tel quel par le runner. |

Droits par job :

| Workflow | Job | Permissions |
|---|---|---|
| `ci.yml` | `lint`, `test` | `contents: read` |
| `cd.yml` | `image` | `contents: read`, `packages: write` |
| `cd.yml` | `deploy-recette`, `deploy-production` | `contents: read`, `packages: read` |
| `cd.yml` | `release` | `contents: write` |
| `rollback.yml` | `rollback` | `contents: read`, `packages: read` |
| `security.yml` | `secrets` | `contents: read`, `pull-requests: read` |

Vérification : `grep` ne trouve plus aucune référence `@v4` ou `@v5` pour ces deux actions,
ni aucun `github.event` dans les workflows.

![Actions épinglées par SHA](docs/captures/j3-etape5-epinglage-sha.png)

Limite : les autres actions (`docker/*`, `gitleaks/gitleaks-action`,
`actions/upload-artifact`) restent référencées par tag. Le PDF n'exige que checkout et
setup-python ; l'épinglage complet serait la cible, maintenu à jour par Dependabot
(étape 6), qui sait mettre à jour les SHA.

### Étape 7 – Pipeline de sécurité (`security.yml`)

Déclencheurs : push sur main, PR vers main, chaque lundi à 6 h (`cron: "0 6 * * 1"`, pour
détecter les nouvelles CVE même sans modification du code) et déclenchement manuel.
Cinq jobs en parallèle, `permissions: {}` par défaut et droits accordés job par job :

| Job | Outil | Ce qu'il analyse | Bloquant | Permissions |
|---|---|---|---|---|
| `Secrets (gitleaks)` | gitleaks | Tout l'historique Git | Oui | `contents: read`, `pull-requests: read` |
| `SAST (Semgrep)` | Semgrep (`p/python`, `p/owasp-top-ten`) | Code source ; résultats SARIF envoyés dans Code scanning | Non (rapport) | `contents: read`, `security-events: write` |
| `Bandit` | Bandit (`--severity-level medium`) | Code Python | Oui | `contents: read` |
| `SCA (pip-audit, Trivy)` | pip-audit, Trivy `fs` (HIGH, CRITICAL, `ignore-unfixed`) | Dépendances déclarées | Oui | `contents: read` |
| `Image (Trivy, SBOM)` | Trivy `image` (mêmes seuils), SBOM CycloneDX | Image Docker construite : système et paquets | Oui | `contents: read` |

- Le SBOM est généré même si le scan échoue (`if: always()`) et conservé 90 jours comme
  artefact (règles R6 et R10).
- Dans le job SCA, Trivy s'exécute même si pip-audit a échoué (`if: always()`), pour avoir les
  deux résultats.
- Semgrep est non bloquant : sans `--error`, il termine toujours en succès. Ses résultats sont
  consultables dans Security › Code scanning.

### Étape 8 – Contrôles obligatoires et problèmes détectés

Les jobs `Secrets (gitleaks)`, `Bandit`, `SCA (pip-audit, Trivy)` et `Image (Trivy, SBOM)` sont
ajoutés aux status checks requis du ruleset de main, en plus des jobs de CI.

![Checks requis](docs/captures/j3-etape8-checks-requis.png)

Exécuté sur le code actuel, le pipeline échoue, comme attendu : la PR ne peut pas être fusionnée.

![PR bloquée par les contrôles de sécurité](docs/captures/j3-etape8-pr-bloquee.png)

**Problèmes détectés**

| Outil | Règle ou CVE | Fichier ou composant | Sévérité | Description |
|---|---|---|---|---|
| Bandit | B104 (CWE-605) | `wsgi.py:6` | Moyenne | Serveur de développement sur `0.0.0.0` avec `debug=True` : la console de débogage permet l'exécution de code à distance |
| Bandit | B608 (CWE-89) | `app/routes.py:71` | Moyenne | Injection SQL : paramètre `q` concaténé dans la requête |
| Bandit | B506 (CWE-20) | `app/routes.py:79` | Moyenne | `yaml.load` avec `yaml.Loader` : désérialisation non sûre, exécution de code possible |
| Semgrep | `tainted-sql-string` | `app/routes.py:71` | Error | Injection SQL : donnée de la requête HTTP utilisée dans une chaîne SQL (même faille que Bandit B608) |
| Semgrep | `avoid-pyyaml-load` | `app/routes.py:79` | Error | Désérialisation YAML non sûre (même faille que Bandit B506) |
| Semgrep | `avoid_app_run_with_bad_host` | `wsgi.py:6` | Warning | Serveur Flask exposé sur `0.0.0.0` (même faille que Bandit B104) |
| Semgrep | `github-actions-mutable-action-tag` (11 alertes) | `cd.yml` (6), `security.yml` (3), `ci.yml` (1), `rollback.yml` (1) | Warning | Actions référencées par un tag modifiable (`docker/*`, `upload-artifact`, `gitleaks-action`, `upload-sarif`) au lieu d'un SHA |
| Semgrep | `dependabot-missing-cooldown` (3 alertes) | `.github/dependabot.yml:3, 8, 13` | Medium | Aucun délai d'attente avant de proposer une nouvelle version |
| pip-audit | PYSEC-2026-2151 | flask 3.0.3 | non fournie | Corrigé en 3.1.3 |
| pip-audit | PYSEC-2026-1860, -2044, -2045, -2046, -2320, -3417, -4312 | werkzeug 3.0.3 | non fournie | Corrigé en 3.1.9 |
| pip-audit | PYSEC-2026-1471, -1472, -1475 | jinja2 3.1.4 | non fournie | Corrigé en 3.1.6 |
| pip-audit | PYSEC-2026-1872, -1873, -2275 | requests 2.31.0 | non fournie | Corrigé en 2.33.0 |
| Trivy image | CVE-2026-136270 | libc-bin, libc6 (Debian 13.8) | HIGH | glibc : élévation de privilèges ; corrigé en 2.41-12+deb13u6 |
| Trivy image | CVE-2026-107494, CVE-2026-124709 | libssl3t64, openssl, openssl-provider-legacy | HIGH | OpenSSL : déni de service (QUIC) ; corrigé en 3.5.10-1~deb13u1 |
| Trivy image | CVE-2026-124851 | libzstd1 | HIGH | zstd : divulgation d'informations ; corrigé en 1.5.7+dfsg-1+deb13u1 |
| Trivy image | CVE-2026-150246 | login.defs, passwd | HIGH | shadow-utils : élévation de privilèges locale ; corrigé en 1:4.17.5-0+deb13u1 |
| Trivy fs | – | `requirements.txt` | – | Aucune vulnérabilité HIGH ou CRITICAL |
| gitleaks | – | Historique Git | – | Aucun secret non déclaré : le secret révoqué est couvert par `.gitleaksignore` |

**Analyse**
- **Trois familles de problèmes, trois outils** : les failles du code (Bandit, Semgrep), les
  dépendances vulnérables (pip-audit) et le système de l'image (Trivy). Aucun outil ne voit
  tout.
- **Semgrep recoupe Bandit sur les trois failles du code**, avec une meilleure précision pour
  l'injection SQL : il suit la donnée depuis la requête HTTP jusqu'à la requête SQL (analyse
  « taint »), là où Bandit repère seulement une chaîne SQL construite par concaténation
  (confiance « Low »).
- **Semgrep analyse aussi la configuration du pipeline**, ce que Bandit ne fait pas :
  - 11 actions encore référencées par un tag modifiable. Cela confirme la limite relevée à
    l'étape 5 : seules `checkout` et `setup-python` ont été épinglées par SHA.
  - Dependabot sans délai d'attente (`cooldown`) : une version publiée à l'instant est proposée
    immédiatement. Or les attaques de la chaîne d'approvisionnement reposent souvent sur une
    version malveillante publiée puis retirée en quelques heures ou jours ; un délai de
    quelques jours laisse le temps à la communauté de la détecter.
- **pip-audit trouve 14 vulnérabilités** (25 lignes, dont plusieurs doublons) dans 4 paquets,
  **là où Trivy n'en trouve aucune** sur les mêmes paquets, que ce soit dans
  `requirements.txt` ou dans l'image. Trivy est configuré pour ne garder que HIGH et CRITICAL
  (règle R3), et les vulnérabilités Python relèvent de sévérités inférieures ; pip-audit
  n'applique aucun filtre de sévérité. Les deux outils utilisent aussi des bases différentes
  (base PyPI et OSV pour pip-audit, base Aqua pour Trivy). La combinaison est donc plus sûre
  que chacun pris seul.
- **Les 11 vulnérabilités de l'image viennent toutes de l'image de base** (Debian 13.8), et non
  du code de l'application. Toutes ont un correctif publié : elles ne relèvent donc pas d'une
  exception, mais d'une mise à jour de l'image (étape 10).
- **pyyaml n'est pas vulnérable en tant que bibliothèque** : le problème est l'usage qui en est
  fait (`yaml.Loader`). Seule l'analyse du code (Bandit, Semgrep) le détecte, pas l'analyse des
  dépendances.
- Les résultats Semgrep sont visibles dans Security › Code scanning (17 alertes ouvertes sur la
  PR #29), ce qui donne une trace consultable et suivie dans le temps, contrairement à un
  simple log.

![Alertes Semgrep dans Code scanning](docs/captures/j3-etape8-code-scanning.png)

![Résultats Semgrep détaillés](docs/captures/j3-etape8-semgrep.png)

### Étape 9 – Correction des failles et tests de non-régression

Méthode : chaque test de non-régression est écrit **avant** la correction (fichier
`tests/test_security.py`), exécuté sur l'ancien code pour constater qu'il échoue, puis la
faille est corrigée et le test repasse. Deux commits distincts (`test:` puis `fix:`)
tracent cet ordre dans l'historique.

| Faille | Test | Résultat sur l'ancien code |
|---|---|---|
| Injection SQL (`app/routes.py:71`) | `test_recherche_injection_sql_ne_renvoie_rien` : `?q=' OR '1'='1` ne doit renvoyer aucune tâche | **Échec** : la requête devient `LIKE '%' OR ...` et renvoie toutes les tâches, dont la « Tâche confidentielle » |
| Désérialisation YAML (`app/routes.py:79`) | `test_import_yaml_objet_python_refuse` : un document `!!python/object/apply:os.system` doit être refusé (400) | **Échec** : réponse 201, et la commande `os.system` a réellement été exécutée sur le serveur |
| Serveur de développement (`wsgi.py:6`) | `test_serveur_dev_sans_debug` : pas de `debug=True` | **Échec** |
| Serveur de développement (`wsgi.py:6`) | `test_serveur_dev_pas_sur_toutes_les_interfaces` : pas de `0.0.0.0` | **Échec** |

Deux tests vérifient en plus que l'usage normal n'est pas cassé par les corrections :
`test_recherche_normale_fonctionne_toujours` et `test_import_yaml_valide_accepte`. Ils passent
avant et après.

Résultat sur l'ancien code : **4 échecs, 2 succès**.

![Tests de sécurité en échec sur l'ancien code](docs/captures/j3-etape9-tests-echec.png)

**Corrections**

| Faille | Correction |
|---|---|
| Injection SQL | Requête paramétrée : `LIKE ?` avec la valeur `%{q}%` passée séparément. SQLite traite toujours `q` comme une donnée, jamais comme du SQL. |
| Désérialisation YAML | `yaml.safe_load` au lieu de `yaml.load(..., Loader=yaml.Loader)` : seuls les types simples (listes, chaînes, nombres) sont acceptés. Un document invalide ou contenant un objet Python renvoie 400, et le document doit être une liste. |
| Serveur de développement | `app.run(host="127.0.0.1", port=8000)` : écoute en local uniquement et sans `debug=True`, donc sans console de débogage exploitable à distance. En production, l'application est servie par gunicorn (Dockerfile), qui n'est pas concerné. |
| Dependabot sans délai (Semgrep) | `cooldown: default-days: 7` sur les trois écosystèmes : une nouvelle version n'est proposée qu'après 7 jours, ce qui laisse le temps de détecter une version malveillante. |

Résultat après correction : **15 tests passent** (9 existants et 6 de sécurité), et Bandit ne
remonte plus aucune anomalie (« No issues identified »).

![Tests de sécurité au vert après correction](docs/captures/j3-etape9-tests-succes.png)

![Bandit sans anomalie](docs/captures/j3-etape9-bandit-ok.png)

### Étape 10 – Mise à jour des dépendances et de l'image

| Paquet | Avant | Après | Raison |
|---|---|---|---|
| Flask | 3.0.3 | 3.1.3 | PYSEC-2026-2151 |
| Werkzeug | 3.0.3 | 3.1.9 | 7 vulnérabilités, dont la plus récente est corrigée en 3.1.9 |
| Jinja2 | 3.1.4 | 3.1.6 | 3 vulnérabilités |
| requests | 2.31.0 | 2.34.2 | 3 vulnérabilités (version proposée par Dependabot) |
| PyYAML | 6.0.2 | 6.0.4 | Mise à jour de correctif proposée par Dependabot |
| gunicorn | 22.0.0 | 22.0.0 | Aucune vulnérabilité connue ; pas de changement de version majeure sans nécessité |

La PR Dependabot de Flask échouait en CI parce qu'elle ne montait que Flask : Flask 3.1
exige Werkzeug 3.1 ou plus, alors que Werkzeug restait figé en 3.0.3. Les deux paquets ont
été montés ensemble. Une PR Dependabot ne se fusionne donc pas à l'aveugle : la CI est ce
qui révèle ce genre d'incompatibilité.

Image : les 11 vulnérabilités HIGH venaient du système Debian de l'image de base, et toutes
avaient un correctif publié. Ajout dans l'étape finale du Dockerfile de
`apt-get update && apt-get upgrade -y`, puis suppression du cache de paquets pour ne pas
alourdir l'image. Les correctifs de sécurité Debian sont ainsi appliqués à chaque construction.

Résultat : les 15 tests passent, pip-audit ne remonte plus aucune vulnérabilité, et tous les
contrôles de la PR sont au vert (CI, gitleaks, Bandit, SCA, Image).

![pip-audit sans vulnérabilité](docs/captures/j3-etape10-pip-audit-ok.png)

![Tous les contrôles au vert](docs/captures/j3-etape10-pr-verte.png)

### Étape 11 – Exception documentée (`.trivyignore`)

Après les mises à jour, aucune vulnérabilité HIGH ou CRITICAL ne reste sans correctif : aucune
exception réelle n'est nécessaire. Une exception fictive (`CVE-0000-00000`, identifiant
volontairement inexistant pour ne masquer aucune vraie vulnérabilité) montre le format exigé
par la règle R8 :
- identifiant et composant concernés ;
- justification : absence de correctif et analyse de l'exploitabilité ;
- validation : RSSI, avec la date ;
- expiration : 30 jours maximum, appliquée **techniquement** par l'option `exp:` de Trivy.
  À l'échéance, l'exception cesse d'être appliquée et le scan échoue de nouveau, ce qui
  oblige à la réexaminer.

  ### Étape 12 – Matrice de conformité PSSI

| Règle | Contrôle automatisé | Où dans le pipeline | Preuve produite | Limite ou risque résiduel |
|---|---|---|---|---|
| **R1** Aucun secret dans le code ni l'historique ; révocation sous 24 h | gitleaks sur tout l'historique ; hook pre-commit gitleaks ; secret scanning et push protection GitHub | `security.yml` (job `Secrets`, check requis) ; poste du développeur ; serveur GitHub | Logs et rapport SARIF de gitleaks ; `.gitleaksignore` daté ; commit refusé (capture) | La révocation sous 24 h est une procédure humaine (étape 2), pas un contrôle automatisé. gitleaks rate les secrets à faible entropie (`SECRET_KEY`) et ses règles varient selon les versions. Le pre-commit se contourne avec `--no-verify` (la CI reste le filet). |
| **R2** Revue par une personne distincte et approbation tracée avant déploiement | Ruleset de main : PR obligatoire, 1 approbation, revue Code Owners, bypass vide ; environnement `production` : approbation obligatoire, « Prevent self-review », sans contournement admin | Ruleset GitHub ; `cd.yml` et `rollback.yml` (`environment: production`) | Historique des approbations de PR ; journal des déploiements approuvés (nom de l'approbateur) | Qualité de la revue non vérifiable : une approbation peut être donnée sans lecture réelle. Avec seulement deux relecteurs, une indisponibilité bloque les mises en production. |
| **R3** Pas de vulnérabilité haute ou critique corrigeable en production | Trivy `fs` et `image` (HIGH, CRITICAL, `ignore-unfixed`, bloquant) ; pip-audit (bloquant) ; Dependabot | `security.yml` (jobs `SCA` et `Image`, checks requis) ; scan hebdomadaire (`schedule`) | Logs Trivy et pip-audit ; PR Dependabot | Une vulnérabilité publiée **après** le déploiement n'est détectée qu'au scan du lundi, sans blocage de ce qui tourne déjà. Les images déjà publiées sur GHCR ne sont pas rescannées. `ignore-unfixed` laisse passer les vulnérabilités sans correctif (conforme à R3, mais à surveiller). |
| **R4** Analyse de sécurité à chaque modification ; anomalies moyennes et plus bloquantes | Bandit `--severity-level medium` (bloquant) ; Semgrep (`p/python`, `p/owasp-top-ten`) | `security.yml` sur chaque PR et chaque push sur main | Logs Bandit ; alertes Semgrep dans Security › Code scanning | **Partiellement couverte** : Semgrep n'est pas bloquant alors qu'il détecte des anomalies « Error » ; seul Bandit applique le seuil, et uniquement sur Python. Proposition : `semgrep scan --error --severity ERROR` en job requis. |
| **R5** Image de base minimale maintenue, sans root, analysée avant publication | `python:3.12-slim`, multi-stage, UID 10001, `apt-get upgrade` ; scan Trivy de l'image | `Dockerfile` ; `security.yml` (job `Image`, check requis) | Logs Trivy ; test `id` (uid=10001) ; tailles comparées (jour 2) | **Partiellement couverte** : l'image scannée est construite dans `security.yml`, mais l'image **publiée** est reconstruite par `cd.yml` sans nouveau scan. Proposition : scanner avec Trivy dans le job `image` de `cd.yml`, entre la construction et le push. |
| **R6** SBOM produit et conservé pour chaque version livrée | SBOM CycloneDX généré par Trivy | `security.yml` (job `Image`), artefact conservé 90 jours | Artefact `sbom-cyclonedx` | **Partiellement couverte** : le SBOM est produit par exécution de `security.yml`, pas pour chaque version taguée, et il expire au bout de 90 jours. Proposition : le générer dans `cd.yml` sur les tags `v*` et l'attacher à la release GitHub (conservation permanente). |
| **R7** Moindre privilège ; secrets dans un gestionnaire dédié | `permissions: {}` puis droits par job ; `persist-credentials: false` ; actions épinglées par SHA ; secret `SECRET_KEY` dans l'environnement GitHub `production` | Tous les workflows ; Settings › Environments | Fichiers de workflow ; liste des droits par job (étape 5) | 11 actions encore référencées par tag (alertes Semgrep). Le secret d'environnement GitHub est un gestionnaire de secrets, mais pas un coffre dédié (rotation et audit limités) : un vrai coffre (Vault, Azure Key Vault) serait la cible. |
| **R8** Dérogation justifiée, validée RSSI, 30 jours maximum | `.trivyignore` avec expiration automatique (`exp:`) ; `.gitleaksignore` daté | Racine du dépôt, lu par Trivy et gitleaks | Fichiers d'exceptions commentés et versionnés | La validation par le RSSI n'est pas imposée techniquement : n'importe quel contributeur peut proposer une exception. `.gitleaksignore` n'a pas d'expiration. Proposition : déclarer le RSSI propriétaire de ces fichiers dans `CODEOWNERS`, pour rendre son approbation obligatoire. |
| **R9** Tests de sécurité dynamiques en recette avant production | **Non couverte** | – | – | Le test de fumée ne vérifie que la disponibilité et la version. Proposition : ajouter un scan DAST (OWASP ZAP baseline) après `deploy-recette`, bloquant pour `deploy-production`. C'est l'objet du jour 4. |
| **R10** Journaux et preuves conservés au moins 90 jours | Rétention GitHub Actions (logs et artefacts) ; historique Code scanning ; historique des PR et des déploiements | Settings › Actions (rétention) ; `retention-days: 90` sur le SBOM | Logs d'exécution, artefacts, alertes Code scanning | 90 jours est à la fois le minimum exigé et le maximum de GitHub pour un dépôt public : aucune marge, et tout disparaît après. Proposition : exporter régulièrement logs et preuves vers un stockage externe d'archivage. |

**Bilan** : 6 règles couvertes (R1, R2, R3, R7, R8, R10, avec les limites indiquées),
3 partiellement couvertes (R4, R5, R6) et 1 non couverte (R9). Les contrôles bloquants
empêchent la fusion de code non conforme, mais certaines exigences restent humaines
(révocation, validation RSSI) ou portent sur ce qui se passe après le déploiement
(nouvelles CVE, conservation à long terme).