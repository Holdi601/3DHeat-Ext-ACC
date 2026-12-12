# 3DHeat ACC: Assetto Corsa Competizione tracks and cars for 3DHeat

**What is it?** This tool reads Assetto Corsa Competizione from your own
install and gives the [3DHeat](https://github.com/Holdi601/3DHeat) viewer what
it needs to show your driving on the real track:

- every **track** as a 3D course: the road between the track's edges, banked
  as the ground is, the **racing line** and the **start line**, from the
  racing line the game keeps for each track;
- a **car file** with every car's shape at true size for the Race tab - the
  same car from Assetto Corsa (the first game) where it has it, else the
  nearest counterpart (needs Assetto Corsa installed);
- the **catalogue**: every car's class and year, every track's length and
  country.

Your laps come from [3DHeat GameCapture](https://github.com/Holdi601/3DHeat-GameCapture)
(`python -m heat3d_capture telemetry --game acc -o laps`).

**Why would I use it?** To analyse your ACC laps on the real track - braking
points, lines and corners in 3D, your car against the others.

**Example:** `heat3d-acc-maps course my_session.json` -> `spa.glb` and
`spa.course.json`, in the game's own coordinates: they drop into the viewer
under the laps.

**Documentation:** [holdi601.github.io/3DHeat-Ext-ACC](https://holdi601.github.io/3DHeat-Ext-ACC/)
(English), with the [command reference](https://holdi601.github.io/3DHeat-Ext-ACC/cli-reference.html).

Each game reader of 3DHeat is its own small project with its own licence file,
releases and issue tracker, so it can be installed, updated, maintained - or
withdrawn on a rights holder's request - on its own.

Everything it writes stays on your machine.

## In 3DHeat

Install it from the Games page of 3DHeat: 3DHeat installs it and runs it for you. The manifest
[`plugin.json`](plugin.json) in this repository, also beside the program in every release, tells 3DHeat
what the tool does, which games it is for and how to call it.

## The standalone program

Release builds (Windows, Linux) need no Python. Without arguments `heat3d-acc`
opens a window in the 3DHeat look that walks through four steps (find the
game, choose, work, done). `heat3d-acc status --json` lists every track as
`new`, `changed`, `outdated` or `current` against what was exported before,
and `extract --new` exports those; `extract content:cars` and
`extract content:catalog` write the car file and the catalogue. On Windows the
program opens only its window, with no console window; `heat3d-acc-cli.cmd`
in the same folder makes a terminal wait for it.

## Quick start with Python

You need: Windows (or Linux with Steam), [Python](https://www.python.org/downloads/)
3.10 or later, Assetto Corsa Competizione installed, and for the car file
Assetto Corsa too.

```bash
python -m pip install https://github.com/Holdi601/3DHeat-Ext-ACC/archive/refs/tags/v0.2.0.zip
heat3d-acc-maps games                       # where the games are
heat3d-acc-maps tracks                      # the tracks
heat3d-acc-maps course laps\<date>_acc_session.json
heat3d-acc-maps cars -o assetto-corsa-competizione.h3dcars
```

In the [3DHeat viewer](https://github.com/Holdi601/3DHeat#quick-start):
**Map and background -> 3D model...** and pick the `.glb`; the **Race
analysis** tab, **Load lap files...** and pick the session file (and the
`.h3dcars` file once, for the cars' shapes).

## Commands

| Command | Does |
|---|---|
| `games [--json]` | where ACC is installed, where Assetto Corsa is (for the cars), the replay folders |
| `tracks [--json]` | every track with its racing line in the install, with name and length |
| `course <lap or session file \| track>` | one track as a course: `<track>.glb` and `.course.json` |
| `cars [-o file.h3dcars] [--only KEY...]` | every car's shape in one car file |
| `catalogue [--json] [-o file]` | the cars and the tracks |
| `paks [--json]` | what the game's Unreal archives allow |

`course` writes to `-o FOLDER` (default `$HEAT3D_LEVELS/assetto-corsa-competizione/courses`).
Every command takes `--install FOLDER` (the ACC folder); `games` and `cars`
also `--ac-install FOLDER` (Assetto Corsa's).

Exit status: 0 done; 1 reading or writing failed; 2 nothing found (no install,
no such track; the message says which).

## What comes out

**The course** (`.glb`, metres, Y up, the game's own world coordinates - the
frame of the shared memory's positions, so a lap lies on it without a
transform): `ground:road`, the road between the track's edges along the
racing line, banked by the ground's normal; `line:racing`, the racing line;
`marker:start-finish`, across the road where the game's line starts.

It comes from the one plain file the install keeps per track,
`AC2/Content/Cache/<track>/fastlane.ai`: the racing line every 5 m with the
room to the left and right of it, the ground's normal and the forward
direction. The track's 3D models (kerbs, walls, buildings) are in the game's
Unreal archive, whose index is encrypted; the tool reads that archive's
closing record (`paks`) and nothing more, so they are not part of the course.

**The course's card** (`.course.json`, `heat3d-ac-track`, as the Assetto
Corsa tool writes it): track, name, official length and the line's own,
country, the racing line with the room either side of it, the curve radius,
camber and grade, and the start line.

**The car file** (`.h3dcars`): one entry per ACC car, keyed by the name the
shared memory gives it (`carModel`, e.g. `porsche_991ii_gt3_r`) with the
broadcasting interface's car number as its ordinal, its make, model, year and
class. The shape is an Assetto Corsa car's: the same car where Assetto Corsa
has it (`"shape": {"match": "same"}`), else the nearest counterpart (`"near"`:
same make and body where there is one, else the same kind of car of about the
same size). A counterpart Assetto Corsa does not have installed (a DLC car not
owned) is skipped for the next one in the list. With heat3d-ext-ac 0.6.0 or
later installed, each stand-in is drawn in its own default Assetto Corsa skin
(car file version 3: base colour, normal and roughness maps, glass and decals,
as that tool writes them; `--no-textures` for flat colours, version 2).

**The catalogue** (`catalogue.json`, `heat3d-acc-catalogue`): every car with
its number, class and year and which shape stands in for it; every track with
its official length, country, the year it came to the game and whether it is
installed.

## Terms

3DHeat ACC is not affiliated with or endorsed by the makers or publishers of
Assetto Corsa Competizione. Assetto Corsa Competizione and related names and
trademarks belong to their owners. Nothing of the games is in this repository
or downloaded by it; what the tool makes comes out of your own installs and
stays on your machine.

Rights holders: open an issue at
[github.com/Holdi601/3DHeat-Ext-ACC/issues](https://github.com/Holdi601/3DHeat-Ext-ACC/issues)
- we respond quickly and remove anything on request.

## Tests

```bash
python -m pip install -e .[test]
python -m pytest
```

On made-up data only: racing lines, archive records and car models built the
way the games lay them out.

## Licence

MIT ([`LICENSE`](LICENSE)). Third-party software it uses: [`LICENSES.md`](LICENSES.md).
