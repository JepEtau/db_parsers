from __future__ import annotations

import logging
from pathlib import Path
from typing import TYPE_CHECKING, Literal
from hytils import lightcyan
from .directories import DIRECTORIES

from .logger import parsers_logger as log
if TYPE_CHECKING:
    from .audio import AudioSettings



def set_language_(
    audio_settings: AudioSettings,
    language: Literal["fr", "en", "jp"] = ""
) -> None:
    database_path = DIRECTORIES.config

    # Middle priority: "en" file stored in database folder
    if (database_path / "en").resolve().exists():
        audio_settings.language = "en"

    if (database_path / "jp").resolve().exists():
        audio_settings.language = "jp"

    # Highest priority: argument
    if language:
        audio_settings.language = language

    if log.isEnabledFor(logging.DEBUG):
        log.debug(lightcyan("Language:\n    ") + f"{audio_settings.language}")
