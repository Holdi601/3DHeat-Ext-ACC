"""
Where Assetto Corsa Competizione is on this machine (and Assetto Corsa, whose
cars stand in for ACC's shapes): the Steam libraries' folders, a folder the
user names, or `HEAT3D_ACC` / `HEAT3D_AC`.
"""

from __future__ import annotations

from pathlib import Path

from heat3d_ext_ac import install as _ac


def find(given: str | Path | None = None) -> Path | None:
    """The ACC install: the folder given (or one inside it), else `HEAT3D_ACC`, else a Steam library's."""
    return _ac.find("acc", given)


def find_ac(given: str | Path | None = None) -> Path | None:
    """The first Assetto Corsa's install, for the cars' shapes."""
    return _ac.find("ac", given)


def cache_folder(install: Path) -> Path:
    """Where the game keeps each track's racing line as a plain file."""
    return install / "AC2" / "Content" / "Cache"


def paks_folder(install: Path) -> Path:
    return install / "AC2" / "Content" / "Paks"


def replay_folders() -> list[Path]:
    """`Documents/Assetto Corsa Competizione/Replay` (its `Saved` folder holds the replays kept)."""
    return _ac.replay_folders("acc")
