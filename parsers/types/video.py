from __future__ import annotations
from dataclasses import dataclass, field
from typing import Literal


from .chapter import Chapter
from .effects import Effects
from .filter import Filter
from .geometry import ChapterGeometry
from .inputs import Inputs
from .scene import Scene
from .task import ProcessingTask, TaskName



@dataclass(slots=True)
class ColorSettings:
    colorspace: str = "bt709"
    color_primaries: str = "bt709"
    color_trc: str = "bt709"
    color_range: str = "limited"



@dataclass
class OutputSettings:
    audio_format: str = 'wav'
    lang: Literal['fr', 'en'] = 'en'
    verbose: str ='-hide_banner -loglevel warning'
    color_range: str = 'tv'
    color_space: str ='bt709'
    film_tune: str ='-tune grain'
    pixel_format: str ='yuv420p'
    quality: str ='-c:v libx264 -preset slow -crf 15'
    tune: str ='-tune stillimage'



@dataclass
class VideoSrc:
    k_ed: str = ""
    k_ep: str = ""


@dataclass
class ChapterVideo:
    start: int = 0
    end: int = 0 # Attention, this is the end+1 frame no.
    count: int = 0

    scenes: list[Scene] = field(default_factory=list)
    effects: Effects = None

    # default geometry for scenes that have not geometry defined
    geometry: ChapterGeometry = None

    # used to sync audio and video: nb of frames to add before this chapter
    avsync: int = 0

    # Add black frames after this chapter
    silence: int = 0

    task: ProcessingTask = None
    inputs: Inputs = None

    # Default source when consolidating scenes
    default_src: VideoSrc = field(default_factory=VideoSrc)

    # # Episode, chapter: used to avoid too many arguments
    # k_ep: str
    # k_ch: Chapter

    overwritten_scenes: dict[int, Scene] = field(default_factory=dict)

    filters: dict[str, dict[TaskName, Filter]] = field(default_factory=dict)

    label: str = ""


@dataclass
class VideoTrack:
    target: dict[Chapter, ChapterVideo] = field(default_factory=dict)

