---
title: Command reference
nav_order: 2
---

# Command reference

Every command and option as `heat3d-acc-maps` prints them (`heat3d-acc-maps <command> --help`).

```text
usage: heat3d-acc-maps [-h] [--version]
                       {games,tracks,course,cars,catalogue,paks} ...

Assetto Corsa Competizione tracks, cars and catalogue from your own install,
for 3DHeat.

positional arguments:
  {games,tracks,course,cars,catalogue,paks}
    games               where ACC (and Assetto Corsa, for the cars) are
                        installed
    tracks              every track with a racing line in the install
    course              a track as a course: <track>.glb and
                        <track>.course.json
    cars                every car's shape in one car file (needs Assetto Corsa
                        installed)
    catalogue           the cars and the tracks
    paks                what the game's Unreal archives allow

options:
  -h, --help            show this help message and exit
  --version             show program's version number and exit

usage: heat3d-acc-maps games [-h] [--json] [--ac-install AC_INSTALL]
                             [--install INSTALL]

options:
  -h, --help            show this help message and exit
  --json
  --ac-install AC_INSTALL
                        the Assetto Corsa folder
  --install INSTALL     the ACC folder, when it is in no Steam library

usage: heat3d-acc-maps tracks [-h] [--json] [--install INSTALL]

options:
  -h, --help         show this help message and exit
  --json
  --install INSTALL  the ACC folder, when it is in no Steam library

usage: heat3d-acc-maps course [-h] [-o OUT] [--key KEY] [--no-scenery]
                              [--install INSTALL]
                              what

positional arguments:
  what               a track (spa, Paul_Ricard ...) or a lap or session file
                     that names one

options:
  -h, --help         show this help message and exit
  -o, --out OUT      the folder (default: $HEAT3D_LEVELS/assetto-corsa-
                     competizione/courses)
  --key KEY          the game archive's AES key (64 hex digits, or a file
                     holding it), if you hold one; else $HEAT3D_ACC_KEY or the
                     key file %LOCALAPPDATA%/3DHeat/keys/assetto-corsa-
                     competizione.key
  --no-scenery       the road and the racing line only
  --install INSTALL  the ACC folder, when it is in no Steam library

usage: heat3d-acc-maps cars [-h] [-o OUT] [--only [ONLY ...]]
                            [--ac-install AC_INSTALL] [--no-textures]
                            [--install INSTALL]

options:
  -h, --help            show this help message and exit
  -o, --out OUT         the .h3dcars file
  --only [ONLY ...]     just these cars (ACC carModel names)
  --ac-install AC_INSTALL
                        the Assetto Corsa folder
  --no-textures         flat colours only (version 2); textures need
                        heat3d-ext-ac 0.6.0 or later
  --install INSTALL     the ACC folder, when it is in no Steam library

usage: heat3d-acc-maps catalogue [-h] [--json] [-o OUT] [--install INSTALL]

options:
  -h, --help         show this help message and exit
  --json
  -o, --out OUT      write the catalogue to this JSON file
  --install INSTALL  the ACC folder, when it is in no Steam library

usage: heat3d-acc-maps paks [-h] [--json] [--install INSTALL]

options:
  -h, --help         show this help message and exit
  --json
  --install INSTALL  the ACC folder, when it is in no Steam library
```
