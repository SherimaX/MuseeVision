"""
One Chenghuai round in one editor session, touching this wing only (the other rooms' actors and bakes are left alone):

    UnrealEditor-Cmd.exe MuseeVision.uproject -run=pythonscript -script="<repo>/windows/Scripts/chenghuai_round.py [materials] [works]"

    materials  chenghuai.py's materials step (MI_Ch_*, the pond, the paper)
    works      the works, their mounts and the plants again (chenghuai_works.py)
    part=NAME  update just that material instance (repeatable), without regenerating geometry
    structure  rebuild just the architecture (with optional part=NAME updates)
    (default)  the wing's baked actors unbaked, so their C++ geometry rebuilds, and baked again; the map saved once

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
    parts = [s.split("=", 1)[1] for s in steps if s.startswith("part=")]
    if parts:
        chenghuai.add_stats()
        specs = chenghuai.specs()
        for name in parts:
            spec = specs[name]
            parent = unreal.load_asset(f"{P.MATERIALS}/{spec['parent']}")
            if not parent or not chenghuai.MAT.material_instance("MI_Ch_" + name, chenghuai.FOLDER, parent, spec, {}):
                raise RuntimeError("Cannot update " + name)
        log(f"updated {parts} in {time.time() - t0:.2f} s")
        if "structure" not in steps and "works" not in steps and "materials" not in steps:
            return
    if "materials" in steps:
        chenghuai.make_materials(rebuild_masters="masters" in steps)   # ("masters": the four Ch graphs rebuilt too)
        log(f"materials in {time.time() - t0:.0f} s")
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(P.MAP_PATH):
        raise RuntimeError("Cannot load the museum map")
    lib = unreal.MuseeBakeLibrary

    def targets():
        actors = wing_actors(eas)
        if "structure" in steps and "works" not in steps:
            actors = [a for a in actors if a.get_class().get_path_name() == chenghuai.CLASS]
            if len(actors) != 1:
                raise RuntimeError(f"Expected one Chenghuai structure, found {len(actors)}")
        return actors

    # BakeActors already unbakes and refreshes each actor. Avoid rebuilding the
    # architecture twice. Only the works step needs the old geometry first.
    if "works" in steps:
        for actor in targets():
            if lib.is_baked(actor):
                lib.unbake_actor(actor)
        import chenghuai_works
        chenghuai_works.main(eas)
        log(f"works and plants at {time.time() - t0:.0f} s")
    todo = [a for a in targets() if not lib.why_not_bakeable(a)]
    made = lib.bake_actors(todo, P.MUSEUM_CONTENT + "/Baked")
    log(f"baked {len(todo)} actors ({made} mesh components) at {time.time() - t0:.0f} s")
    if "structure" in steps and not made:
        raise RuntimeError("Chenghuai structure bake failed")
    if not les.save_current_level():
        raise RuntimeError("Could not save the museum map")
    log(f"done in {time.time() - t0:.0f} s")


main(sys.argv[1:])
