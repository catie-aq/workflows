---
titre: Action ros/build
---

# Action ros/build

Compile le workspace `ws` préparé par `ros/setup`, en `RelWithDebInfo`, avec l'instrumentation de couverture et un cache ccache.

Fichier : `ros/build/action.yml` · Type : action composite

## Utilisation

Après `ros/setup`, dans le même job à conteneur ROS 2 :

```yaml
    steps:
      - uses: catie-aq/workflows/ros/build@main
        with:
          cache-scope: my-project
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `distribution` | string | Distribution ROS ; vide pour celle de l'image (`ROS_DISTRO`) | non | vide |
| `cache-scope` | string | Nom qui sépare les caches ccache de projets ou de jobs différents | non | vide |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

1. `actions/cache@v4` restaure et garde `.ccache` à la racine du dépôt, clé `ros-ccache-<distribution>-<cache-scope>-<commit>`, repli sur le préfixe sans commit.
2. `build.sh` lance `colcon build` avec `--coverage` pour C et C++ et ccache comme lanceur, puis affiche les statistiques de ccache (500 Mo au plus).

Paquets apt installés à l'exécution : `ccache`.

Messages d'erreur (annotation `::error title=ros-build::`) :

| Message | Cause |
| ---------------------------------------- | ------------------------------ |
| `Workspace ws not found` | `ros/setup` non lancé |
| `Cannot install ccache` | miroirs apt |
| `ccache failed to start` | dossier de cache inutilisable |
| `colcon build failed` | erreur de compilation |
| `No ROS distribution` | ni entrée ni `ROS_DISTRO` |
| `is missing: run in a ros:` | image sans cette distribution |

## Dépendances

- `actions/cache@v4`.

## Points d'attention

- La clé du cache reprend l'entrée `distribution`, pas la distribution de l'image : laissée vide, deux images différentes partagent la même clé. La renseigner si le dépôt compile pour plusieurs distributions.
