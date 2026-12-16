# Rapport de TP – CI/CD M1

Nom(s) : Ben Youcef GHANEM (@kisat0), Etem S (@Etem-Source), Serunthi SUPPIAH (@SerunthiS)
Dépôt : https://github.com/Kisat0/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

- Vérification locale (lint et tests) :

  ![pytest : 9 tests passent](docs/captures/etape1-pytest-ok.png)

  ![ruff : All checks passed](docs/captures/etape1-ruff-ok.png)

- Règles de protection choisies et justification :

  | Règle | Risque couvert |
  |---|---|
  | Restrict deletions | Empêche la suppression accidentelle ou malveillante de la branche principale et de son historique. |
  | Block force pushes | Empêche de réécrire l'historique publié, et donc de faire disparaître des commits déjà validés. |
  | Require a pull request before merging (1 approbation) | Plus aucun code n'arrive sur main sans passer par une PR visible, traçable et relue par un autre membre. |
  | Dismiss stale pull request approvals | Une approbation ne couvre que le code relu : tout nouveau commit invalide l'accord donné. |
  | Require review from Code Owners | Les responsables du code concerné doivent valider toute modification, notamment sur le pipeline CI. |
  | Require conversation resolution | Une remarque de revue ne peut pas être ignorée : elle doit être traitée avant fusion. |
  | Require status checks to pass (étape 12) | Une PR qui casse le lint ou les tests ne peut pas être fusionnée. |
  | Require branches to be up to date (étape 12) | Les checks sont rejoués sur la dernière version de main, ce qui évite qu'une fusion casse main alors que la PR était verte. |
  | Bypass list vide | Personne, administrateur compris, ne peut contourner les règles. |

  Organisation : démarré en solo (0 approbation, Code Owners désactivé, car GitHub interdit à
  l'auteur d'une PR de l'approuver), puis passage en trinôme avec 1 approbation obligatoire et
  revue Code Owners activée. La PR « priorite » a été fusionnée avant ce changement ; elle a
  été relue en commentaire.

  CODEOWNERS : toute l'équipe est propriétaire du code. Le dossier `.github/workflows/` a deux
  propriétaires (@kisat0 et @Etem-Source) : avec la revue Code Owners obligatoire, un
  propriétaire unique ne pourrait pas faire valider ses propres modifications du pipeline.
  Le modèle de PR impose une description structurée (pourquoi, quoi, comment tester, impact
  sécurité).

- Preuve du refus de push direct (capture) :

  ![Push direct refusé](docs/captures/etape4-push-refuse.png)

- PR « priorite » : branche `feat/priorite-taches`, commits Conventional Commits (`feat:`,
  `test:`), champ `priorite` (basse / normale / haute, défaut normale) validé côté API
  (400 si invalide), 3 tests ajoutés (défaut, valeur valide, valeur invalide refusée).

- Premier pipeline (étape 8) :
  - Durée totale du workflow : 14 s (exécution CI #2, PR #6) ; durée du job `test` : 10 s.

    ![Durée du workflow](docs/captures/etape8-duree-job.png)

  - Durée de `pip install` : 3 s, soit environ 30 % du job. C'est l'étape la plus longue :
    toutes les dépendances (Flask, Werkzeug, PyYAML, pytest, ruff…) sont téléchargées à
    chaque exécution, car le runner démarre vierge.

    ![Durée de pip install](docs/captures/etape8-duree-pip-install.png)

  - Détail des étapes du job (checkout 1 s, setup-python 0 s, ruff 0 s, pytest 1 s) :

    ![Étapes du job](docs/captures/etape8-vue-jobs.png)

- Analyse de l'échec volontaire (étape 9) :
  - Modification : `test_health` attend `"status" == "ko"` au lieu de `"ok"` (PR #9).
  - Délai entre le push et la détection de l'échec : environ 15 secondes. L'exécution CI #4
    a duré 13 s au total, et le job `test` a signalé l'échec après 9 s.
  - Ligne des logs indiquant la cause :
    `FAILED tests/test_tasks.py::test_health - AssertionError: assert 'ok' == 'ko'`.
    Pytest indique le fichier, le test, la ligne fautive (`tests/test_tasks.py:4`) et l'écart
    entre la valeur reçue et la valeur attendue.
  - Retour au vert : `git revert HEAD` poussé, exécution CI #5 verte (19 s). Le revert ajoute
    un commit d'annulation au lieu de réécrire l'historique, sans push forcé.
  - Pourquoi ce délai compte : le développeur apprend qu'il a cassé quelque chose en quelques
    secondes, tant qu'il a encore la modification en tête. Corriger coûte alors quelques
    minutes, contre des heures si le bug est découvert en recette ou en production, comme lors
    des deux incidents du mois dernier. Une boucle de retour courte incite aussi l'équipe à
    pousser souvent, par petits incréments, plutôt que d'accumuler des changements risqués.

    ![Logs du test cassé](docs/captures/etape9-test-casse.png)

    ![PR bloquée : check en échec et revue Code Owners manquante](docs/captures/etape9-fail.png)

- Durée du pipeline avant / après cache :

  | Mesure | Durée `pip install` |
  |---|---|
  | Sans cache | 3 s |
  | Avec cache, 1er passage | … |
  | Avec cache, 2e passage | … |

  Analyse : …

- Preuve du blocage d'une PR en échec (étape 12) :

  ![Merge bloqué](docs/captures/etape12-merge-bloque.png)

- Difficultés rencontrées :
  - Renommage du dossier local après création du venv : les scripts de `.venv/bin` contiennent
    des chemins absolus, il a fallu recréer le venv. L'éditeur, resté ouvert sur l'ancien
    chemin, enregistrait les modifications au mauvais endroit.
  - Confusion entre le nom de la colonne SQL (`priority`) et le champ JSON (`priorite`), ce qui
    a provoqué une `OperationalError: no such column` dans les tests.
  - Commit créé par erreur sur une branche nommée `tests/test_tasks.py` ; récupéré sur
    `feat/priorite-taches` avec `git cherry-pick`, puis branche supprimée.
  - Un défaut de lint (W292, saut de ligne final manquant) est arrivé sur main avec la PR
    « priorite », fusionnée avant la mise en place de la CI. Le premier pipeline l'a détecté
    en quelques secondes ; il a été corrigé par un commit `style:`. C'est exactement le risque
    que la CI obligatoire couvre.
  - Python 3.13 en local alors que le projet cible 3.11/3.12 ; la matrice CI couvre les deux
    versions cibles.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline