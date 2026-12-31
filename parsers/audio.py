from __future__ import annotations
from configparser import ConfigParser
from decimal import Decimal
from fractions import Fraction
import logging
from pathlib import Path
from pprint import pprint
import re
import sys
import tomllib
from typing import Literal

from hytils.p_print import lightgreen


from denc import frame_to_ms
from hytils import lightcyan, lightgrey, purple, red, yellow
from .language import set_language_

from .logger import parsers_logger as log

from .db import DB
from ._proxy import Slot

from .directories import DIRECTORIES
from .helpers import(
    get_frame_rate,
)

from .types.audio import (
    AudioSegment,
    AudioSettings,
    ChapterAudio,
    AudioSrc,
)
from .types.chapter import (
    Chapter,
    OP_ED_CHAPTERS,
    EPISODE_CHAPTERS,
)
from .types.episode import ep_key
from .types.scene import Scene


AUDIO_SETTINGS: AudioSettings = Slot("AUDIO_SETTINGS")



def get_target_audio(scene: Scene):
    k_ep = scene['dst']['k_ep']
    k_ch = scene['dst']['k_ch']
    if k_ch in OP_ED_CHAPTERS:
        return DB[k_ch]['audio']
    else:
        return DB[k_ep]['audio'][k_ch]



def get_chapter_audio(k_ep: str, k_ch: Chapter) -> ChapterAudio | None:
    """Returns the target audio object"""
    ch_audio: ChapterAudio
    if k_ch in OP_ED_CHAPTERS:
        ch_audio = DB[k_ch]['audio']

    elif k_ep == 'ep00':
        sys.exit(red("Missing episode no."))

    else:
        ch_audio = DB[k_ep]['audio'][k_ch]

    # Do not generate clip for unused chapters
    if not ch_audio.count:
        print(yellow(f"warning: no \'count\' in {k_ep}:{k_ch} -> no audio segment"))
        return None

    if ch_audio.count <= 0:
        return None

    return ch_audio



def parse_audio_settings(language: Literal["fr", "en"]) -> AudioSettings:
    """Load audio settings from audio_settings.toml."""

    filepath = DIRECTORIES.config / "audio_settings.toml"

    if not filepath.is_file():
        sys.exit(f"[E] fichier de configuration manquant: {filepath}")

    try:
        with filepath.open("rb") as file:
            data = tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        sys.exit(
            f"[E] parse_audio_settings: "
            f"fichier de configuration erroné: {filepath}\n{exc}"
        )

    settings = data.get("common", {})
    if not isinstance(settings, dict):
        sys.exit(f"[E] parse_audio_settings: section [common] invalide: {filepath}")

    ref: dict[str, str] = {
        lang: cfg["ref_edition"]
        for lang, cfg in settings.items()
        if isinstance(cfg, dict) and isinstance(cfg.get("ref_edition"), str)
    }

    loaded = AudioSettings(
        format=settings.get("format", "wav"),
        language=language,
        ref=ref,
    )
    AUDIO_SETTINGS._set(loaded)
    if log.isEnabledFor(logging.DEBUG):
        log.debug(lightcyan("Audio settings:\n") + str(AUDIO_SETTINGS))

    set_language_(
        audio_settings=AUDIO_SETTINGS,
        language=language
    )



def parse_audio_section(
    key: str | int,
    config: ConfigParser,
    k_section: str,
) -> None:
    """Met à jour la partie audio d'un épisode ou d'un générique.

    key : numéro/clé d'épisode, ou 'g_debut' / 'g_fin'.
      - épisode   : remplit db[k_ep]['audio'][k_ch] pour chaque chapitre
      - générique : remplace db[key]['audio'] par un ChapterAudio
    """
    is_generique = key in OP_ED_CHAPTERS
    if is_generique:
        db_key = key
        chapters = (key,)
    else:
        db_key = ep_key(key)
        chapters = EPISODE_CHAPTERS

    fps: Fraction = get_frame_rate()

    # Source: édition et épisode de la piste audio.
    # Lue en premier : son emplacement dans la section n'a pas d'importance.
    value_str = config.get(k_section, 'source', fallback='').replace(' ', '')
    tmp = re.fullmatch(r"([a-z_0-9]+?)(?::(ep[0-9]{2}))?", value_str)
    if tmp is None:
        sys.exit(red(f"Error: missing or wrong value for {k_section}:source [{value_str}]"))
    audio_src = AudioSrc(k_ed=tmp.group(1))
    if tmp.group(2):
        audio_src.k_ep = tmp.group(2)

    found = False
    for k_option in config.options(k_section):
        # Ne traiter que les chapitres concernés
        if k_option not in chapters:
            continue
        found = True

        duration = 0
        avsync = 0
        silence = 0
        fadein = 0
        fadeout = 0
        fade_alg = ''
        segments: list[AudioSegment] = []

        # Retire les espaces autour des séparateurs, puis découpe en segments
        value_str = re.sub(r" *([,:=]) *", r"\1", config.get(k_section, k_option))
        for segment_str in value_str.split():
            times, *properties = segment_str.split(',')

            # Début et fin : secondes si '.', sinon numéro de trame
            start, end = (
                int(Decimal(t) * 1000) if '.' in t else frame_to_ms(t, fps)
                for t in times.split(':')
            )
            segment = AudioSegment(start=start, end=end, duration=end - start)
            segments.append(segment)
            duration += end - start

            for prop in filter(None, properties):
                name, _, value = prop.partition('=')

                # Propriétés du segment
                if name == 'gain':
                    segment.gain = float(value)
                elif name == 'src':
                    segment.k_ep = f"ep{int(value):02}"

                # Propriétés du chapitre entier
                elif name == 'avsync':
                    avsync = int(Decimal(value) * 1000)
                elif name == 'silence':
                    silence = int(Decimal(value) * 1000)
                elif name == 'fadein':
                    fadein = int(Decimal(value) * 1000)
                elif name == 'fadeout':
                    value, _, fade_alg = value.partition(':')
                    fadeout = int(Decimal(value) * 1000)
                else:
                    sys.exit(red(f"Error: unknown property in {k_section}:{k_option} [{prop}]"))

        if not segments:
            sys.exit(red(f"Error: no segment in {k_section}:{k_option}"))

        # La durée n'est pas encore ajustée à un multiple de trames (silence
        # compris) : la fréquence d'échantillonnage n'est pas connue ici.
        chapter_audio = ChapterAudio(
            start=segments[0].start,
            end=segments[0].start + segments[-1].duration,
            duration=duration,
            avsync=avsync,
            silence=silence,
            fadein=fadein,
            fadeout=fadeout,
            fade_alg=fade_alg,
            src=audio_src,
            segments=segments,
        )

        if is_generique:
            DB[db_key]['audio'] = chapter_audio
        else:
            DB[db_key]['audio'][k_option] = chapter_audio

    if is_generique and not found:
        sys.exit(red(f"Error: missing option {key} in section {k_section}"))



def get_output_audio_path(
    episode: str | int | None = None,
    chapter: str | None = None,
) -> tuple[str, Path]:
    """ Returns episode or chapter key, output filepath
    """
    k_ep_or_ch: str = ''
    if chapter in OP_ED_CHAPTERS or episode is None:
        k_ep_or_ch = chapter
        log.debug(lightgreen(f"{__name__}: {k_ep_or_ch}"))
    else:
        k_ep_or_ch = ep_key(episode)
        log.debug(lightgreen(f"{__name__}: {k_ep_or_ch}:{chapter}"))

    # Working dir, maybe customized
    out_directory: Path = DIRECTORIES.cache.audio
    out_directory.mkdir(parents=True, exist_ok=True)

    # Output filepath
    language = f"_{AUDIO_SETTINGS.language}" if AUDIO_SETTINGS.language != 'fr' else ""
    out_filename = f"{k_ep_or_ch}_audio{language}.{AUDIO_SETTINGS.format}"
    out_filepath = out_directory / out_filename

    log.debug(f"  {k_ep_or_ch}, {out_filepath}")
    return k_ep_or_ch, out_filepath


