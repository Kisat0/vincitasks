# Rapport de TP – CI/CD M1

Nom(s) : Ben Youcef GHANEM (@kisat0), Etem S (@Etem-Source), Serunthi SUPPIAH (@SerunthiS)
Dépôt : https://github.com/Kisat0/vincitasks

## Jour 1 – Contrôle des changements et premier pipeline

- Règles de protection choisies et justification :

  | Règle | Risque couvert |
  |---|---|
  | Restrict deletions | Empêche la suppression accidentelle ou malveillante de la branche principale et de son historique. |
  | Block force pushes | Empêche de réécrire l'historique publié, et donc de faire disparaître des commits déjà validés. |
  | Require a pull request before merging (1 approbation) | Plus aucun code n'arrive sur main sans passer par une PR visible, traçable et relue par un autre membre. |
  | Dismiss stale pull request approvals | Une approbation ne couvre que le code relu : tout nouveau commit invalide l'accord donné. |
  | Require review from Code Owners | Les responsables du code concerné doivent valider toute modification, notamment sur le pipeline CI. |
  | Require conversation resolution | Une remarque de revue ne peut pas être ignorée : elle doit être traitée avant fusion. |
  | Require status checks to pass (Lint + Test 3.11 + Test 3.12) | Une PR qui casse le lint ou les tests ne peut pas être fusionnée. |
  | Require branches to be up to date | Les checks sont rejoués sur la dernière version de main, ce qui évite qu'une fusion casse main alors que la PR était verte. |
  | Bypass list vide | Personne, administrateur compris, ne peut contourner les règles. |

  Organisation : démarré en solo (0 approbation, Code Owners désactivé, car GitHub interdit à
  l'auteur d'une PR de l'approuver), puis passage en trinôme avec 1 approbation obligatoire et
  revue Code Owners activée. La PR « priorite » a été fusionnée avant ce changement ; elle a
  été relue en commentaire.

  CODEOWNERS : toute l'équipe est propriétaire du code ; seul @kisat0 est propriétaire de
  `.github/workflows/`, pour que toute modification du pipeline soit validée par le
  responsable CI. Le modèle de PR impose une description structurée (pourquoi, quoi, comment
  tester, impact sécurité).

- Preuve du refus de push direct (capture) :

  ![Push direct refusé](docs/captures/etape4-push-refuse.png)

- Durée du pipeline avant / après cache :

  | Mesure | Durée |
  |---|---|
  | Job complet, premier pipeline | … |
  | `pip install` sans cache | … |
  | `pip install` avec cache, 1er passage | … |
  | `pip install` avec cache, 2e passage | … |

  Analyse : …

- Analyse de l'échec volontaire (étape 9) :
  - Délai entre le push et la détection de l'échec : …
  - Ligne des logs indiquant la cause : …
  - Pourquoi ce délai compte : …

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
  - Python 3.13 en local alors que le projet cible 3.11/3.12 ; la matrice CI couvre les deux
    versions cibles.

## Jour 2 – Build, versionnement et déploiement continu

## Jour 3 – Sécurité dans le pipeline (secrets, SAST, SCA)

## Jour 4 – DAST, non-régression, performance du pipeline