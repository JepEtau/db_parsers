from configparser import ConfigParser
import logging
from pathlib import Path
from pprint import pformat, pprint
import sys
import tomllib

from hytils import blue, darkgrey, lightcyan, lightgreen, red, yellow

from .scene import get_scene_from_frame_no
from .helpers import nested_dict_set
from .db import DB
from .directories import DIRECTORIES
from .logger import parsers_logger as log
from .editions import EDITIONS

from .types.chapter import Chapter, OP_ED_CHAPTERS
from .types.episode import ep_no
from .types.scene import Scene



def replace_scene_bounds_(k_ep: str, k_ed: str) -> None:
    log.debug(f"[{k_ed}:{k_ep}] Replace scene bounds")

    debug: bool = log.isEnabledFor(logging.DEBUG)
    debug = False

    k_ch: Chapter = 'episode'
    if DB[k_ep]['video'][k_ed][k_ch] is None:
        log.warning(f"[{k_ed}:{k_ep}:{k_ch}] is None")
        return

    scenes: list[Scene] = DB[k_ep]['video'][k_ed][k_ch].scenes

    if not scenes:
        log.error(f"no scenes for {k_ed}:{k_ep}:{k_ch}")
        return


    for scene in scenes:
        sr = scene['replace']
        # first frame to be replaced by the following
        frame_no = scene['start']
        new_frame_no = frame_no + 1
        if frame_no in sr:
            log.warning(yellow(f"{k_ep}:{scene['no']} (start) already in replace list {frame_no} <- {sr[frame_no]}"))
            if sr[frame_no] != new_frame_no:
                log.error(f"  different: {sr[frame_no]} != {new_frame_no}")

        # Do not replace if already in src or used as the src
        if frame_no not in sr.keys() and frame_no not in sr.values():
            sr[frame_no] = new_frame_no

        elif new_frame_no in sr and sr[new_frame_no] == frame_no:
            print(darkgrey(f"[I] (start) {frame_no} is used as ref, ignore:"), sr)
            pass

        else:
            log.error("unknow error")
            log.debug(f"        frame_no: {frame_no} is in sr? {frame_no in sr.keys()}")
            log.debug(f"        new_frame_no: {new_frame_no} is in sr? {new_frame_no in sr.keys()}")
            # print(f"{scene['no']:03d} (first): won't replace {frame_no} because better than following")
            log.debug(pformat(sr))
            # raise

        # last frame to be replaced by the previous one
        frame_no = scene['start'] + scene['count'] - 1
        new_frame_no = frame_no - 1
        if frame_no in sr:
            log.warning(f"{k_ep}:{scene['no']} (end) already in replace list {frame_no} <- {sr[frame_no]}")
            if sr[frame_no] != new_frame_no:
                log.error(f"  different: {sr[frame_no]} != {new_frame_no}")
        # Do not replace if used as the src
        if frame_no not in sr.keys() and frame_no not in sr.values():
            sr[frame_no] = new_frame_no

        elif new_frame_no in sr and sr[new_frame_no] == frame_no:
            print(darkgrey(f"[I] (end) {frame_no} is used as ref, ignore:"), sr)
            pass

        else:
            # Should never happen
            log.error("unknow error")
            # print(f"{scene['no']:03d} (last): won't replace {frame_no} because better than previous")
            pprint(sr)
            raise

        # Detect circular reference:
        #   consolidate if a frame is pointing to a frame already replaced
        consolidate = True
        t = 0
        while consolidate:
            t += 1
            consolidate: bool = False
            replace_list = list(scene['replace'].keys())
            for k, v in scene['replace'].items():
                if v in replace_list:
                    # warn(yellow(f"replacing by a replaced frame. No. {frame_no} in {k_ed}:{k_ep}:{k_chapter}"))
                    scene['replace'][k] = scene['replace'][v]
                    consolidate = True
                    break
            if t > len(replace_list):
                raise(red(f" circular reference"))
        if debug:
            print(lightcyan(f"scene:"), scene['no'])
            print(scene['replace'])




def parse_replace_file(k_ep_or_g:str) -> None:
    """ Parse configuration file
    It will returns the replaced frame for each frame. This is mainly edited in video
    editor
    """
    debug: bool = log.isEnabledFor(logging.DEBUG)
    debug = False

    if debug:
        print(lightgreen(f"parse_replace_file: {k_ep_or_g}"))

    # Check if automatic replace bound is enabled
    filepath = DIRECTORIES.config / "common.toml"
    if not filepath.is_file():
        sys.exit(f"[E] fichier de configuration manquant: {filepath}")
    try:
        with filepath.open("rb") as file:
            data = tomllib.load(file)
    except (OSError, tomllib.TOMLDecodeError) as exc:
        sys.exit(
            f"[E] parse_replace_file: "
            f"fichier de configuration erroné: {filepath}\n{exc}"
        )
    auto_replace_bound_editions = data.get("replace", {}).get("auto_replace_bounds", [])

    # Open configuration file
    filepath: Path = DIRECTORIES.config / k_ep_or_g / f"{k_ep_or_g}_replace.ini"
    if not filepath.exists():
        # It doesn't exists, but do auto replace for the editions that need it
        for k_ed in EDITIONS.available():
            if (
                not k_ep_or_g.startswith("g_")
                and ep_no(k_ep_or_g) < 99
                and k_ed in auto_replace_bound_editions
            ):
                replace_scene_bounds_(k_ep=k_ep_or_g, k_ed=k_ed)
            return

    # Parse the file
    config = ConfigParser()
    config.read(filepath)
    for k_section in config.sections():
        if debug:
            print(blue(f"\tk_section:{k_section}"))
        if '.' not in k_section:
            raise ValueError("parse_replace_file: error, no edition,ep,chapter specified")
        k_ed, k_ep, k_chapter = k_section.split('.')

        for frame_no_str in config.options(k_section):
            frame_no = int(frame_no_str)
            new_frame_no = int(config.get(k_section, frame_no_str).strip())

            # Get scene from frame no.
            if debug:
                print(f"\tsearch {frame_no} in {k_ed}:{k_ep}:{k_chapter} -> scene no.", end="")

            scene: Scene = get_scene_from_frame_no(
                frame_no, k_ed=k_ed, k_ep=k_ep, k_ch=k_chapter
            )
            if scene is None:
                continue

            if 'replace' not in scene:
                scene['replace'] = {}
            scene['replace'][frame_no] = new_frame_no

            # Detect circular reference:
            #   consolidate if a frame is pointing to a frame already replaced
            consolidate = True
            t = 0
            while consolidate:
                t += 1
                consolidate: bool = False
                replace_list = list(scene['replace'].keys())
                for k, v in scene['replace'].items():
                    if v in replace_list:
                        # warn(yellow(f"replacing by a replaced frame. No. {frame_no} in {k_ed}:{k_ep}:{k_chapter}"))
                        scene['replace'][k] = scene['replace'][v]
                        consolidate = True
                        break
                if t > len(replace_list):
                    raise(red(f" circular reference"))

        if (
            not k_ep_or_g.startswith("g_")
            and ep_no(k_ep) < 99
            and k_ed in auto_replace_bound_editions
        ):
            print(yellow(f"replace bound:"), k_ep_or_g)
            replace_scene_bounds_(k_ep=k_ep_or_g, k_ed=k_ed)



def get_replaced_frames(db, k_ep, k_chapter) -> dict:
    """ Returns a dict of frames to replace
    """
    verbose = False
    if verbose:
        print(lightgreen(f"get_replaced_frames: {k_ep}:{k_chapter}"))
    replace = dict()

    # Get the list of editions and episode that are used by this ep/chapter
    if k_chapter in OP_ED_CHAPTERS:
        db_video = db[k_chapter]['video']
        if verbose:
            pprint(db_video)
    else:
        db_video = db[k_ep]['video']['target'][k_chapter]

    # For each scene in the target, get the src scene
    for scene in db_video['scenes']:
        # TODO clean because src is also the same as the root k_ed/k_ep/k_chapter
        src_scene = scene['src']

        k_ed_src = src_scene['k_ed']
        k_ep_src = src_scene['k_ep']
        k_chapter_src = src_scene['k_ch']
        scene_no_src = src_scene['no']
        scene_src = db[k_ep_src]['video'][k_ed_src][k_chapter_src]['scenes'][scene_no_src]

        if 'replace' in scene_src.keys() and len(scene_src['replace'].keys()) > 0:
            try:
                replace[k_ed_src][k_ep_src][k_chapter].update(scene_src['replace'])
            except:
                nested_dict_set(
                    replace, scene_src['replace'], k_ed_src, k_ep_src, k_chapter
                )

    if verbose:
        print("get_replaced_frames: %s:%s" % (k_ep, k_chapter))
        pprint(replace)
    return replace
