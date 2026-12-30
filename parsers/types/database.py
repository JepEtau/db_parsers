from __future__ import annotations
from dataclasses import dataclass, field
from pathlib import Path
from typing import TYPE_CHECKING, Literal

# if TYPE_CHECKING:
from .audio import ChapterAudio
from .video import ChapterVideo
from .chapter import Chapter
from .audio import AudioTrack


@dataclass
class Credit:
    name: Literal['g_debut', 'g_fin']
    sources: dict[str, dict] = field(default_factory=dict)  # par édition
    video: ChapterVideo | None = None
    audio: ChapterAudio | None = None



@dataclass
class ChapterEntry:
    target: ChapterVideo
    sources: dict[str, ChapterVideo] = field(default_factory=dict)  # par édition
    default_ed: str = ""

    @property
    def source(self) -> ChapterVideo:
        return self.sources[self.default_ed]



@dataclass
class Ep:
    no: int
    sources: dict[str, dict[Chapter, ChapterVideo]] = field(default_factory=dict)
    target: dict[Chapter, ChapterVideo] = field(default_factory=dict)
    audio: AudioTrack = field(default_factory=AudioTrack)
    chapters: dict[str, ChapterEntry] = field(default_factory=dict)

    @property
    def key(self) -> str:
        return f"ep{self.no:02}"

    def chapter(self, name: str) -> ChapterVideo:
        return self.target[name]

    @property
    def g_doc(self) -> ChapterVideo:
        return self.chapter("g_doc")

    @property
    def episode(self) -> ChapterVideo:
        return self.chapter("episode")

    def chapter(self, name: str) -> ChapterEntry:
        return self.chapters[name]


_episodes: dict[int, Ep] = {}


def ep(no: int | str) -> Ep:
    if isinstance(no, str):
        no = int(no.removeprefix("ep"))
    return _episodes[no]



@dataclass
class Database:
    episodes: dict[int, Ep] = field(default_factory=dict)
    credits: dict[str, Credit] = field(default_factory=dict)

    def ep(self, no: int | str) -> Ep:
        if isinstance(no, str):
            no = int(no.removeprefix("ep"))
        return self.episodes[no]

    def credit(self, name: str) -> Credit:
        return self.credits[name]
