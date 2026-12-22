---
titre: Action ros/lint
---

# Action ros/lint

Contrôle les paquets ROS 2 d'un arbre de sources sans les compiler : `package.xml` contre son schéma (`ament_xmllint`) et style des `CMakeLists.txt` (`ament_lint_cmake`).

Fichier : `ros/lint/action.yml` · Type : action composite

## Utilisation

Après `ros/setup`, dans le même job à conteneur ROS 2 :

```yaml
    steps:
      - uses: catie-aq/workflows/ros/lint@main
        with:
          path: ws/src/project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `path` | string | Arbre de sources à contrôler, relatif à la racine du dépôt | non | `ws/src` |
| `distribution` | string | Distribution ROS ; vide pour celle de l'image (`ROS_DISTRO`) | non | vide |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Une étape, `lint.sh` : elle cherche les dossiers qui contiennent un `package.xml`, hors des arbres marqués `COLCON_IGNORE` ou `AMENT_IGNORE`, lance les deux outils et écrit un tableau dans le résumé du run. Les deux outils tournent même si le premier échoue.

Paquets apt installés à l'exécution : aucun, les outils sont dans l'image `ros-base`.

Messages d'erreur (annotation `::error title=ros-lint::`) :

| Message | Cause |
| ---------------------------------------- | ------------------------------ |
| `ament_xmllint reported errors` | `package.xml` mal formé ou hors schéma |
| `ament_lint_cmake reported errors` | style d'un `CMakeLists.txt` |
| `LINT_PATH ... is not a directory` | `ros/setup` non lancé ou mauvais chemin |
| `No ROS distribution` | ni entrée ni `ROS_DISTRO` |
| `is missing: run in a ros:` | image sans cette distribution |

## Dépendances

Aucune.

## Points d'attention

- Le schéma n'est vérifié que si le `package.xml` le déclare (ligne `<?xml-model ...?>`) ; sans elle, seul le XML bien formé est contrôlé.
- Le schéma déclaré est téléchargé depuis `download.ros.org`.
- Avec le chemin par défaut `ws/src`, les dépôts importés par `ros/setup` sont contrôlés aussi.
