from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal
from .chapter import Chapter

# unless specified, timestamps and duration are in ms

@dataclass(slots=True)
class AudioSrc:
    k_ed: str = ""
    k_ep: str = ""


@dataclass
class AudioSegment:
    start: int = 0
    end: int = 0
    duration: int = 0

    avsync: int = 0
    gain: int = 0
    silence: int = 0

    # To investigate why k_ep is sometimes needed
    k_ep: str = ""


@dataclass
class ChapterAudio:
    # unit: ms
    start: int
    end: int
    duration: int = 0

    avsync: int = 0
    silence: int = 0

    fadein: int = 0
    fadeout: int = 0
    fade_alg: Literal['sin', 'cos'] = 'sin'

    segments: list[AudioSegment] = field(default_factory=list)

    src: AudioSrc = field(default_factory=AudioSrc)
    lang: Literal['fr', 'en'] = "fr"

    # nb of frames
    count: int = 0



@dataclass
class AudioTrack:
    chapters: dict[Chapter, ChapterAudio] = field(default_factory=dict)
    edition_src: str | None = None
    episode_src: str | None = None

    def set_source(self, edition: str, episode: str | None) -> None:
        self.edition_src = edition
        self.episode_src = episode

    def edition(self) -> str | None:
        """Return the edition used to generate the audio track"""
        return self.edition_src

    def episode(self) -> str | None:
        """Return the episode used to generate the audio track"""
        return self.episode_src




@dataclass(slots=True)
class AudioSettings:
    format: str = "wav"
    language: Literal["fr", "en"] = "fr"
    ref: dict[str, str] = field(default_factory=dict)

    def __str__(self) -> str:
        return "\n        ".join(
            [
                f"        {'format':<16}: {self.format}",
                f"{'language':<16}: {self.language}",
                f"{'references':<16}: {self.ref}",
            ]
        )

