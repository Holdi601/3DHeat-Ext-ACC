# Third-party licences

This tool is MIT licensed ([`LICENSE`](LICENSE)). What it uses, and under which
licence; each package's own source is what counts, not this file.

| Software | Licence | How it is used |
|---|---|---|
| 3DHeat Assetto Corsa (`heat3d-ext-ac`) | MIT | a dependency, installed by pip: the model reader and car file writer for the cars' shapes, the glTF writer |
| numpy | BSD-3-Clause | a dependency, installed by pip: lines and meshes |
| pytest | MIT | development only: the tests |
| PyInstaller | GPL-2.0 with the bootloader exception | the release builds only: packs the standalone program; its exception allows any licence for the program it packs |

The cars' and tracks' names, numbers, classes, years and lengths are public
facts about the game's content (also listed, for example, by the MIT-licensed
pyACCSharedMemory project).

## The games' files

Assetto Corsa Competizione and Assetto Corsa belong to their makers and
publishers. This repository holds no file of the games and nothing made from
one; the tool reads the copies the user installed, on the user's machine, and
what it writes stays there. The racing-line reader was written for this tool
from the file's own structure; no other project's code was used.
