"""
One Chenghuai round in one editor session, touching this wing only (the other rooms' actors and bakes are left alone):

    UnrealEditor-Cmd.exe MuseeVision.uproject -run=pythonscript -script="<repo>/windows/Scripts/chenghuai_round.py [materials] [works]"

    materials  chenghuai.py's materials step (MI_Ch_*, the pond, the paper)
    works      the works, their mounts and the plants again (chenghuai_works.py)
    (always)   the wing's baked actors unbaked, so their C++ geometry rebuilds, and baked again; the map saved once

Faster than apply_all's native + bake, which rebuild and rebake every room.
"""
import os
import sys
import time

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import musee_paths as P  # noqa: E402

TAG = "musee.wing:Chenghuai"


def log(msg):
    unreal.log(f"[chenghuai_round] {msg}")


def wing_actors(eas):
    return [a for a in eas.get_all_level_actors() if TAG in [str(t) for t in a.tags]]


def main(argv):
    t0 = time.time()
    steps = [a for a in argv if not a.startswith("-")]
    import chenghuai
    if "materials" in steps:
        chenghuai.make_materials(rebuild_masters="masters" in steps)   # ("masters": the four Ch graphs rebuilt too)
        log(f"materials in {time.time() - t0:.0f} s")
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    les.load_level(P.MAP_PATH)
    lib = unreal.MuseeBakeLibrary
    n = sum(1 for a in wing_actors(eas) if lib.is_baked(a) and lib.unbake_actor(a))
    log(f"unbaked {n} of the wing's actors")
    if "works" in steps:
        import chenghuai_works
        chenghuai_works.main(eas)
        log(f"works and plants at {time.time() - t0:.0f} s")
    todo = [a for a in wing_actors(eas) if not lib.why_not_bakeable(a)]
    made = lib.bake_actors(todo, P.MUSEUM_CONTENT + "/Baked")
    log(f"baked {len(todo)} actors ({made} mesh components) at {time.time() - t0:.0f} s")
    les.save_current_level()
    log(f"done in {time.time() - t0:.0f} s")


main(sys.argv[1:])
