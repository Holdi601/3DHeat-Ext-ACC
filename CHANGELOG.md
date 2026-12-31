# Changelog

## 0.3.2

- **A full course you already have is kept.** An extract no longer puts the plain road in its place.
- **A failed extract is noticed.** An empty or broken course is no longer taken for a finished one.
- **Looking for new courses no longer slows the PC down.** Big game files are read again only when the game was
  updated.
- **Coming from 0.2.0 or older:** updating inside the old program does not work on Windows. Close it, click the file
  that ends in `windows-x64.zip` under **Assets** on this page, unpack it into a new folder and start it from there.
  Your settings stay. You do this only once: after that, updates install themselves. If you use the 3DHeat app, it
  updates its tools for you.

### Details

- A full course (one that holds the track's own models) already in the levels folder is kept: an extract no
  longer writes the plain road over it, and says so.
- A check for new maps reads a game's item lists and hashes its big archives again only when the game or the tool changed,
  and no longer holds the PC up while it runs.
- Everything since 0.2.0 is in this version too; the changes of 0.3.0 to 0.3.1 are listed in `CHANGELOG.md`.

## 0.3.1

- The track map outline each track keeps floating 150-450 m above itself (for the television graphics) is
  left out of the scenery. Courses of 0.3.0 are outdated.

## 0.3.0

- Full courses: a course can hold every model the map places, in the material's base colour picture, grouped as
  road, kerbs, terrain, sand, barriers and objects, and the scattered trees, bushes, rocks, tyre walls, vehicles
  and crowds as instanced kinds with every level of detail the model has, switched at the game's own screen sizes
  (`extras.lodDistances`, `lodDistanceSource: "game"`). By default a course is the racing line's road, as before.
  Uses 3DHeat GameFiles 1.6.0 (now a dependency). Courses of older versions are outdated.

- An extract that writes an empty or broken .glb (or any other empty file) is no longer recorded as
  installed: the map fails with "<file>: empty or broken glTF, not installed", and the status shows such a
  file already in the levels folder as `changed`, so the program offers to extract it again.

## 0.2.0

- The car file draws each stand-in in its own default Assetto Corsa skin (car file version 3: base colour,
  normal and roughness maps, glass and decals, texture coordinates) when heat3d-ext-ac 0.6.0 or later is
  installed; with an older one, or `cars --no-textures`, flat colours (version 2) as before.
- The pinned heat3d-ext-ac is 0.6.0 (was 0.4.0).

## 0.1.0

- First version. Every Assetto Corsa Competizione track as a course from the racing line the install keeps
  per track (`AC2/Content/Cache/<track>/fastlane.ai`, version 8: float64 points, 20 values a point): the
  road between the track's edges, banked by the ground's normal, the racing line and the start line, in
  the game's own frame; a `.course.json` card with the line and the room either side of it.
- The car file: every ACC car under its shared-memory name and broadcasting number, its shape from
  Assetto Corsa (the same car where it has it, else the nearest counterpart; models found by size when a
  car has no `lods.ini`).
- The catalogue: cars (class, year, number) and tracks (official length, country, year, installed).
- `paks`: the Unreal archives' closing records (version, encrypted index).
- The standalone program with the 3DHeat window kit: tracks as maps (new, changed, outdated, current),
  the car file and the catalogue as content entries.
