---
titre: Action ros/setup
---

# Action ros/setup

Prépare le workspace colcon `ws` d'un projet ROS 2 : copie des sources, import des dépôts d'un fichier `.repos`, installation des dépendances système avec rosdep.

Fichier : `ros/setup/action.yml` · Type : action composite

## Utilisation

Dans un job à conteneur ROS 2, après le checkout :

```yaml
jobs:
  ros:
    runs-on: ubuntu-latest
    container:
      image: ros:jazzy-ros-base
    steps:
      - uses: actions/checkout@v4
      - uses: catie-aq/workflows/ros/setup@main
        with:
          source-directory: .
          repos-file: deps.repos
          token: ${{ secrets.CI_ROS_RO }}
```

## Entrées

| Nom | Type | Description | Requis | Défaut |
| ------------ | ------- | ---------------------------------------- | ----- | ------------ |
| `source-directory` | string | Dossier des paquets ROS, relatif à la racine du dépôt ; copié dans `ws/src/project` | oui | |
| `repos-file` | string | Fichier `.repos` à importer dans `ws/src` avec vcs, relatif à la racine du dépôt | non | vide |
| `distribution` | string | Distribution ROS ; vide pour celle de l'image (`ROS_DISTRO`) | non | vide |
| `token` | string | Jeton pour importer des dépôts privés `https://github.com/` ; vide pour des dépôts publics | non | vide |

## Sorties

| Nom | Description |
| ------------ | ---------------------------------------- |

Aucune.

## Fonctionnement

Une étape, `setup.sh`, dont les entrées passent par `env:` :

1. refuse un chemin qui sort du dépôt, un dossier ou un fichier absent et un dossier sans paquet ROS ;
2. copie les sources dans `ws/src/project`, fichiers cachés compris ; quand la source est la racine du dépôt (`.`), les dossiers `ws` et `.ccache` de la racine sont laissés de côté ;
3. importe le fichier `.repos` dans `ws/src` avec `vcs import --recursive --shallow`, après avoir refusé un dépôt qui porte le nom d'un dossier déjà présent. Le jeton n'est passé qu'à cette commande, en en-tête HTTP par les variables `GIT_CONFIG_*`, et masqué dans le journal. L'action ajoute `safe.directory '*'` à la configuration git globale du conteneur ;
4. lance `rosdep update`, `rosdep install` puis `rosdep check` sur les seuls paquets que colcon découvre (les arbres marqués `COLCON_IGNORE` ou `AMENT_IGNORE` sont laissés de côté).

Paquets apt installés à l'exécution : les dépendances déclarées par les `package.xml` des paquets (aucun paquet fixe).

Messages d'erreur (annotation `::error title=ros-setup::`) :

| Message | Cause |
| ---------------------------------------- | ------------------------------ |
| `SOURCE_DIRECTORY is required` | entrée vide |
| `must be a relative path inside the repository` | chemin absolu ou avec `..` |
| `is inside the workspace ws` | source égale à `ws` ou placée dessous |
| `is not a directory` | dossier des sources absent |
| `REPOS_FILE '...' does not exist` | fichier `.repos` absent |
| `is not a valid .repos file` | YAML sans mapping `repositories` |
| `lists folders already in ws/src` | dépôt importé sur un dossier existant |
| `No ROS package in` | aucun `package.xml` dans les sources |
| `No ROS distribution` | ni entrée ni `ROS_DISTRO` |
| `is missing: run in a ros:` | image sans cette distribution |
| `Cannot copy` | sources illisibles |
| `vcs import` | import en échec ; sans jeton, le message cite `CI_ROS_RO` |
| `No ROS package found under` | aucun paquet après l'import |
| `rosdep init failed`, `rosdep update failed` | réseau ou droits |
| `apt-get update failed` | miroirs apt |
| `rosdep install failed` | dépendance sans clé rosdep ou non installable |
| `rosdep check failed` | dépendances encore absentes |

## Dépendances

Aucune.

## Points d'attention

- Le conteneur doit contenir colcon, vcs, rosdep et git, et tourner en root (ou avec `sudo` sans mot de passe).
- Le workspace est créé dans le dossier de travail : une exécution précédente dans le même dossier gêne l'import.
