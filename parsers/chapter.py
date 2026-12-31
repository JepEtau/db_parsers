from __future__ import annotations
import re
import sys

from .helpers import get_frame_rate
from .labels import CHAPTER_NAMES

from .types.effects import Effect, Effects
from .types.episode import ep_key
from .types.video import ChapterVideo


def parse_chapter_sections(
    db: dict[str, dict],
    episode: int | str,
    edition: str,
    config,
):
    k_section = 'chapters'
    db_video = db[ep_key(episode)]['video'][edition]
    fps: float = get_frame_rate()

    for k_ch in config.options(k_section):
        value_str = config.get(k_section, k_ch)
        value_str = value_str.replace(' ','')
        # print("%s, %s => [%s]" % (k_section, k_chapter, value_str))

        chapter_fadein = 0
        chapter_fadeout = 0
        start = None
        end = -1

        # Walk through values
        properties = value_str.split(',')
        # print("\t%s:%s, properties:," % (k_ep, k_chapter), properties)
        for property in properties:

            if (search_start_end := re.search(re.compile(r"(\d+):(\d+)"), property)):
                start = int(search_start_end.group(1))
                end = int(search_start_end.group(2))

            elif (search_fadein := re.search(re.compile(r"fadein=([\d.]+)"), property)):
                chapter_fadein = int(float(search_fadein.group(1)) * fps)

            elif (search_fadeout := re.search(re.compile(r"fadeout=([\d.]+)"), property)):
                chapter_fadeout = int(float(search_fadeout.group(1)) * fps)

        if start is None:
            sys.exit("Error: parse_chapter_sections: start and end values are required for %s in episode file" % (k_ch))

        if k_ch not in db_video:
            db_video[k_ch] = ChapterVideo(label=CHAPTER_NAMES.get(k_ch))
        ch_video: ChapterVideo = db_video[k_ch]

        ch_video.start = start
        ch_video.end = end
        ch_video.count = (end - start) if end > 0 else -1

        ch_video.effects = Effects()
        if chapter_fadein:
            ch_video.effects.append(Effect(name='fadein', fade=chapter_fadein))

        if chapter_fadeout:
            ch_video.effects.append(Effect(name='fadein', fade=chapter_fadeout))

