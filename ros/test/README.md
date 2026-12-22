---
titre: Action ros/test
---

# Action ros/test

Teste le workspace `ws` compilé par `ros/build`, résume les résultats et la couverture, et garde les rapports dans un artefact.

Fichier : `ros/test/action.yml` · Type : action composite

## Utilisation

Après `ros/build`, dans le même job à conteneur ROS 2 :

```yaml
    steps:
      - uses: catie-aq/workflows/ros/test@main
        with:
          artifact-name: ros-test-reports-jazzy
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `distribution` | string | Distribution ROS ; vide pour celle de l'image (`ROS_DISTRO`) | non | vide |
| `report-title` | string | Titre du résumé ; vide pour `Tests ROS 2 (<distribution>)` | non | vide |
| `artifact-name` | string | Nom de l'artefact des rapports JUnit et de couverture | oui | |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. `test.sh` lance `colcon test` avec pytest et la couverture Python, puis gcovr sur les paquets CMake, écrit le résumé et les annotations des tests en échec (`report.py`), et rassemble les fichiers dans `ws/test-reports`.
2. `actions/upload-artifact@v4` envoie `ws/test-reports`, même après un échec, en remplaçant un artefact du même nom. GitHub le supprime après 7 jours.

La couverture est affichée, sans seuil.

Paquets apt installés à l'exécution : `python3-pytest-cov`, `gcovr`.

Messages d'erreur (annotation `::error title=ros-test::`, sauf les tests en échec, annotés un par un) :

| Message | Cause |
| ---------------------------------------- | ------------------------------ |
| `colcon test exited with` | colcon en échec |
| `colcon test-result reports failed tests` | au moins un test en échec |
| `install/setup.bash not found` | `ros/build` non lancé |
| `Cannot install python3-pytest-cov and gcovr` | miroirs apt |
| `Cannot summarise the test results` | résumé impossible |
| `No ROS distribution` | ni entrée ni `ROS_DISTRO` |
| `is missing: run in a ros:` | image sans cette distribution |

## Dépendances

- `actions/upload-artifact@v4`.

## Points d'attention

- Les paquets Python sont toujours testés avec pytest, qui lance aussi les tests écrits pour unittest. Sans cela, colcon lance unittest sur un paquet dont le `setup.py` ne déclare pas pytest, et aucun test pytest ne tourne : le run est vert sur Humble, en erreur sur Jazzy (constaté le 22/12/2026).
- Un paquet Python sans test ne fait pas échouer l'action. Il n'apparaît pas dans le tableau des tests, seulement dans celui de la couverture, à 0 %.
- Un échec de gcovr sur un paquet donne un avertissement, sans faire échouer l'action.
- Deux jobs d'un même run ne doivent pas donner le même `artifact-name` : le second remplacerait le premier.
