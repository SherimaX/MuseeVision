"""
One Chenghuai round in one editor session, touching this wing only (the other rooms' actors and bakes are left alone):

    UnrealEditor-Cmd.exe MuseeVision.uproject -run=pythonscript -script="<repo>/windows/Scripts/chenghuai_round.py [materials] [works]"

    materials  chenghuai.py's materials step (MI_Ch_*, the pond, the paper)
    works      the works, their mounts and the plants again (chenghuai_works.py)
    part=NAME  update just that material instance (repeatable), without regenerating geometry
    basin      assign the small basin water to the court bowl, without rebuilding other works
    plant=NAME rebake only these existing Chenghuai nature actors (repeatable, exact label).
               Use meshes for geometry-only changes. Omit it to persist revised planting settings.
    structure  rebuild just the architecture (with optional part=NAME updates)
    meshes     with structure, skip the level save when the same static meshes and material slots are reused.
               For geometry-only edits. Omit this option when changing the actor or its components.
    only=Roof  with structure meshes, replace just the named mesh packages. May be repeated,
               e.g. only=Frame only=Structure. This mode never saves the map.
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
    selected = {s.split("=", 1)[1] for s in steps if s.startswith("only=")}
    plants = {s.split("=", 1)[1] for s in steps if s.startswith("plant=")}
    if plants and ("structure" in steps or "works" in steps or "" in plants):
        raise RuntimeError("Specify the plants by name, separately from structure or works")
    if selected and ("structure" not in steps or "meshes" not in steps or "works" in steps):
        raise RuntimeError("only= requires the structure meshes commandlet")
    if parts:
        chenghuai.add_stats()
        specs = chenghuai.specs()
        master = chenghuai.BRICK_MASTER
        if (any(specs.get(name, {}).get("parent") == master for name in parts)
                and ("masters" in steps or not unreal.EditorAssetLibrary.does_asset_exist(f"{P.MATERIALS}/{master}"))):
            chenghuai.build_brick()
        import chenghuai_stock
        for name in parts:
            if chenghuai_stock.active(name):
                chenghuai_stock.import_stock(name, "masters" in steps)
                continue
            if name == "Foliage":
                import chenghuai_botany
                chenghuai_botany.make_leaves("masters" in steps)
                continue
            if name == "Rind":
                import chenghuai_botany
                chenghuai_botany.make_fruit("masters" in steps)
                continue
            if name == "Basin":
                chenghuai.make_basin()
                continue
            if name == "Pond":
                if not chenghuai.make_pond():
                    raise RuntimeError("Cannot update the pond")
                continue
            spec = specs[name]
            parent = unreal.load_asset(f"{P.MATERIALS}/{spec['parent']}")
            if not parent or not chenghuai.MAT.material_instance("MI_Ch_" + name, chenghuai.FOLDER, parent, spec, {}):
                raise RuntimeError("Cannot update " + name)
        log(f"updated {parts} in {time.time() - t0:.2f} s")
        if not plants and not {"structure", "works", "materials", "basin"}.intersection(steps):
            return
    if "materials" in steps:
        chenghuai.make_materials(rebuild_masters="masters" in steps)   # ("masters": the four Ch graphs rebuilt too)
        log(f"materials in {time.time() - t0:.0f} s")
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not les.load_level(P.MAP_PATH):
        raise RuntimeError("Cannot load the museum map")
    if "basin" in steps:
        if plants or {"structure", "works", "meshes"}.intersection(steps):
            raise RuntimeError("Run the basin step separately")
        import chenghuai_works
        bowls = [a for a in wing_actors(eas) if a.get_actor_label() == "Fish bowl water"]
        if len(bowls) != 1:
            raise RuntimeError(f"Expected one courtyard bowl surface, found {len(bowls)}")
        chenghuai_works.set_basin_water(bowls[0])
        if not les.save_current_level():
            raise RuntimeError("Cannot save bowl water")
        log(f"updated the courtyard bowl in {time.time() - t0:.2f} s")
        return
    lib = unreal.MuseeBakeLibrary

    def targets():
        actors = wing_actors(eas)
        if plants:
            found = [a for a in actors if a.get_actor_label() in plants and "musee.nature" in map(str, a.tags)]
            missing = plants - {a.get_actor_label() for a in found}
            if missing or len(found) != len(plants):
                raise RuntimeError(f"Missing or duplicate Chenghuai plants: {missing}, found {len(found)}")
            return found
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
    if plants:
        if len(todo) != len(plants):
            raise RuntimeError("At least one selected plant cannot be baked")
        if "meshes" not in steps:
            import chenghuai_works
            for actor in todo:
                chenghuai_works.configure_plant(actor)

    def bindings(actor):
        # Snapshot strings before BakeActors replaces the component objects in memory.
        items = []
        for comp in actor.get_components_by_class(unreal.StaticMeshComponent):
            mesh = comp.get_editor_property("static_mesh")
            if mesh:
                slots = tuple(comp.get_material(i).get_path_name() if comp.get_material(i) else ""
                              for i in range(comp.get_num_materials()))
                # A plant's material defaults live on the external mesh. Changing one
                # does not change the level unless there are component overrides.
                if plants and not comp.get_editor_property("override_materials"):
                    slots = (None,) * len(slots)
                items.append((mesh.get_path_name(), slots))
        return sorted(items)

    def mesh_bindings():
        return sorted(item for actor in todo for item in bindings(actor))

    only_meshes = "meshes" in steps and (plants or ("structure" in steps and "works" not in steps))
    before = mesh_bindings() if only_meshes else []
    if selected:
        # The editor bake library honours musee.nobake. These tags exist only in this
        # commandlet process. Never save this temporary actor or any partial level.
        if not before:
            raise RuntimeError("First run a complete structure bake")
        procs = {c.get_name(): c for c in todo[0].get_components_by_class(unreal.ProceduralMeshComponent)}
        available = {"Frame", "Structure", "Paving", "GardenStone", "Roof", "Glass"} & set(procs)
        if selected - available:
            raise RuntimeError(f"Unknown mesh selection {selected - available}, expected {available}")
        for key in available - selected:
            comp = procs[key]
            tags = list(comp.get_editor_property("component_tags"))
            comp.set_editor_property("component_tags", tags + [unreal.Name("musee.nobake")])
        before = [item for item in before if item[0].rsplit("/", 1)[1].split(".", 1)[0].split("_", 1)[0] in selected]
        if len(before) != len(selected):
            raise RuntimeError("Unexpected static mesh names. Use the full structure bake.")
    made = lib.bake_actors(todo, P.MUSEUM_CONTENT + "/Baked")
    log(f"baked {len(todo)} actors ({made} mesh components) at {time.time() - t0:.0f} s")
    if "structure" in steps and not made:
        raise RuntimeError("Chenghuai structure bake failed")
    if plants and (made < len(plants) or not all(lib.is_baked(a) for a in todo)):
        raise RuntimeError("Incomplete plant bake")
    if before and made == len(before) and mesh_bindings() == before:
        # BakeActors saved the external mesh packages. The level already points at them.
        log("same mesh and material bindings, skipped level save")
        return
    if selected:
        raise RuntimeError("The mesh bindings changed. Run a full structure bake before rendering.")
    if not les.save_current_level():
        raise RuntimeError("Could not save the museum map")
    log(f"done in {time.time() - t0:.0f} s")


main(sys.argv[1:])
