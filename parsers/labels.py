from __future__ import annotations
import sys
import tomllib
from typing import Literal
from .directories import DIRECTORIES

CHAPTER_NAMES: dict[str, str] = {}


def parse_chapter_names(language: Literal["fr", "en"]) -> dict[str, str]:
    """Load chapter names for the given language into the global CHAPTER_NAMES dict."""

    filepath = DIRECTORIES.config / "labels.toml"

    if not filepath.is_file():
        sys.exit(f"[E] fichier de configuration manquant: {filepath}")

    try:
        with filepath.open("rb") as file:
            data = tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        sys.exit(
            f"[E] parse_chapter_names: "
            f"fichier de configuration erroné: {filepath}\n{exc}"
        )

    chapters = data.get("chapter_names")
    if not isinstance(chapters, dict):
        sys.exit(f"[E] section [chapter_names] manquante ou invalide: {filepath}")

    lang_chapters = chapters.get(language)
    if not isinstance(lang_chapters, dict):
        sys.exit(
            f"[E] section [chapter_names.{language}] manquante ou invalide: {filepath}"
        )

    parsed = {
        str(key): value
        for key, value in lang_chapters.items()
        if isinstance(value, str)
    }

    CHAPTER_NAMES.clear()
    CHAPTER_NAMES.update(parsed)
    return CHAPTER_NAMES
