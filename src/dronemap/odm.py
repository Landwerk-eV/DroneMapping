"""OpenDroneMap (ODM) / ODX option presets and a Docker command builder.

Option names were checked against ODM's ``opendm/config.py`` (v3.6.x). WebODM's ODX engine is a
fork of ODM and accepts the same option names for everything used here; confirm with ``--help`` of
the version you run.
"""
from __future__ import annotations

import os
import shlex
import subprocess
from pathlib import Path

DEFAULT_IMAGE = "opendronemap/odm:3.6.2"

# Options shared by every preset.
#  --auto-boundary   trims reconstruction to the area around the camera positions
#  --cog             cloud-optimised GeoTIFFs: fast to open in QGIS
#  --rolling-shutter DJI lists no mechanical shutter for the Mini 5 Pro; ODM applies a correction only
#                    if the camera is in its readout-time database (otherwise pass --rolling-shutter-readout).
COMMON = ["--auto-boundary", "--cog", "--rolling-shutter"]

PRESETS: dict[str, dict] = {
    "preview": {
        "description": "Quick orthophoto from the sparse reconstruction (no DSM/DTM). Use in the office to test coverage, or on a laptop in the field.",
        "args": ["--fast-orthophoto", "--feature-quality", "medium", "--orthophoto-resolution", "8", "--skip-report"],
    },
    "standard": {
        "description": "Recommended for habitat mapping: orthophoto 3 cm/px, DSM and DTM at 10 cm/px.",
        "args": ["--dsm", "--dtm", "--feature-quality", "high", "--pc-quality", "medium",
                 "--orthophoto-resolution", "3", "--dem-resolution", "10"],
    },
    "high": {
        "description": "Ultra-quality features and dense cloud. Needs lots of RAM (32 GB+) and hours; only for small, important sites.",
        "args": ["--dsm", "--dtm", "--feature-quality", "ultra", "--pc-quality", "high",
                 "--orthophoto-resolution", "2", "--dem-resolution", "5"],
    },
}


def build_args(preset: str, extra: list[str] | None = None, rolling_shutter: bool = True) -> list[str]:
    if preset not in PRESETS:
        raise ValueError(f"Unknown preset {preset!r}. Available: {', '.join(PRESETS)}")
    common = [a for a in COMMON if rolling_shutter or a != "--rolling-shutter"]
    return common + list(PRESETS[preset]["args"]) + list(extra or [])


def docker_command(
    project_dir: str | Path,
    preset: str = "standard",
    image: str = DEFAULT_IMAGE,
    extra: list[str] | None = None,
    rolling_shutter: bool = True,
) -> list[str]:
    """``docker run`` command for a project folder that contains an ``images/`` sub-folder.

    A ``gcp_list.txt`` in the project folder is picked up automatically by ODM.
    """
    project = Path(project_dir).resolve()
    return [
        "docker", "run", "--rm",
        "-v", f"{project.parent}:/datasets",
        image,
        "--project-path", "/datasets", project.name,
        *build_args(preset, extra, rolling_shutter),
    ]


def render(cmd: list[str]) -> str:
    return subprocess.list2cmdline(cmd) if os.name == "nt" else shlex.join(cmd)


def webodm_options(preset: str, extra: list[str] | None = None, rolling_shutter: bool = True) -> list[tuple[str, str | bool]]:
    """The same preset as ``(option, value)`` pairs to enter in WebODM's task options dialog."""
    args = build_args(preset, extra, rolling_shutter)
    pairs: list[tuple[str, str | bool]] = []
    i = 0
    while i < len(args):
        name = args[i].lstrip("-")
        if i + 1 < len(args) and not args[i + 1].startswith("--"):
            pairs.append((name, args[i + 1]))
            i += 2
        else:
            pairs.append((name, True))
            i += 1
    return pairs
