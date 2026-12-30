from __future__ import annotations
from dataclasses import dataclass, field, fields, is_dataclass
import logging
from pathlib import Path
from pprint import pprint
import re
import sys
import tomllib
from typing import Self

from hytils import lightcyan, red
from .types.episode import ep_key

from .logger import parsers_logger as log
from ._proxy import Slot
from .directories import DIRECTORIES

EDITIONS: Editions = Slot("EDITIONS")

VIDEO_EXTENSIONS = (".mkv", ".mpg")
AUDIO_EXTENSIONS = (".wav",)

# <edition>_epNN  ou  <edition>_epNN-MM
EPISODE_PATTERN = re.compile(r"^([a-z0-9_]+)_ep([0-9]{2})(?:-([0-9]{2}))?")



@dataclass
class Edition:
    audio_files: dict[str, Path] = field(default_factory=dict)
    video_files: dict[str, Path] = field(default_factory=dict)
    name: str = ""

    def get_audio_file(self, ep: int | str) -> Path:
        return self.audio_files[ep_key(ep)]

    def get_video_file(self, ep: int | str) -> Path:
        k_ep = ep_key(ep)
        if k_ep not in self.video_files:
            log.debug(f"[{self.name}:{k_ep}] Missing video file")
            return None
        return self.video_files[k_ep]

    def set_audio_file(self, ep: int | str, filepath: Path) -> None:
        self.audio_files[ep_key(ep)] = filepath

    def set_video_file(self, ep: int | str, filepath: Path) -> None:
        self.video_files[ep_key(ep)] = filepath



def _format(obj: object, indent: int, width: int = 22) -> list[str]:
    pad = " " * indent
    lines = []

    if isinstance(obj, dict):
        items = obj.items()
    else:
        items = ((f.name, getattr(obj, f.name)) for f in fields(obj))

    for name, value in items:
        if isinstance(value, dict) or is_dataclass(value):
            lines.append(f"{pad}{name:<{width}}:")
            lines.extend(_format(value, indent + 4, max(width - 4, 0)))
        else:
            lines.append(f"{pad}{name:<{width}}: {value}")

    return lines



def _load_ignored_editions() -> list[str]:
    """Read the editions to be ignored from the configuration file"""
    filepath = DIRECTORIES.config / "common.toml"
    try:
        common_config = tomllib.loads(filepath.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError) as e:
        log.warning(f"File not found or not valid: {filepath} ({e})")
        return []
    return common_config.get("editions", {}).get("discard", [])



def _parse_edition(folder: Path) -> Edition:
    """List episodes and their input files for one edition"""
    edition = Edition(name=str(folder.stem))

    # Sorted to get the same result on every run
    for filepath in sorted(folder.iterdir()):
        if not filepath.is_file():
            continue

        match = EPISODE_PATTERN.match(filepath.name)
        if match is None:
            continue

        prefix, first, last = match.groups()
        if prefix != folder.name:
            log.error(red(f"Error: prefix differs from edition: {prefix} vs {folder.name}"))
            continue

        # A file may contain a single episode or a range of episodes
        first_no = int(first)
        last_no = int(last) if last is not None else first_no

        for ep_no in range(first_no, last_no + 1):
            if filepath.suffix in VIDEO_EXTENSIONS:
                edition.set_video_file(ep_no, filepath)
                # Use the video as the audio source by default
                edition.audio_files.setdefault(ep_key(ep_no), filepath)

            elif filepath.suffix in AUDIO_EXTENSIONS:
                # A dedicated audio file always takes precedence
                edition.set_audio_file(ep_no, filepath)

    return edition



@dataclass
class Editions:
    editions: dict[str, Edition] = field(default_factory=dict)

    def __getitem__(self, edition: str) -> Edition:
        return self.editions[edition]

    def available(self) -> list[str]:
        return list(self.editions)

    def register_audio_file(self, edition: str, ep: int | str, filepath: Path) -> None:
        """Set the input audio file"""
        self.editions[edition].set_audio_file(ep, filepath)

    @classmethod
    def load(cls) -> Self:
        database_path = DIRECTORIES.config
        log.debug(lightcyan("parse edition folders:"))

        inputs_dir: Path = DIRECTORIES.inputs
        if not inputs_dir.is_dir():
            raise ValueError(red(f"Input folder {inputs_dir} is not a valid folder"))

        if not database_path.is_dir():
            sys.exit(red(f"Error: parse_editions: {database_path} is not a valid directory"))

        ignored = _load_ignored_editions()
        log.debug(f"Ignore editions: {', '.join(ignored)}")

        editions: dict[str, Edition] = {}
        for folder in sorted(inputs_dir.iterdir()):
            if folder.name in ignored or not folder.is_dir():
                continue

            log.debug(f"Parse {folder}")
            edition = _parse_edition(folder)
            if edition.audio_files or edition.video_files:
                editions[folder.name] = edition

        log.debug(f"Available editions: {', '.join(editions)}")
        return cls(editions)

    def __str__(self) -> str:
        return "\n".join(_format(self, indent=4, width=22))



def parse_editions() -> None:
    EDITIONS._set(Editions.load())
    if log.isEnabledFor(logging.DEBUG):
        log.debug(lightcyan("Editions:\n") + str(EDITIONS))
