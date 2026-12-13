"""Read the saved visitor collision at the Chenghuai water stair from an Unreal commandlet.

Run after the bake and level save, in a new process. All measurements are cm.
"""
import math
import unreal


def trace_position(hit):
    if hit is None:
        raise RuntimeError("No collision found")
    # UHitResult exposes Location first, then ImpactPoint. A sweep needs
    # the former to measure where the centre of the capsule stopped.
    return next(v for v in hit.to_tuple() if isinstance(v, unreal.Vector))


def verify(wing):
    if not unreal.MuseeBakeLibrary.is_baked(wing):
        raise RuntimeError("Load the baked architecture for the visitor check")
    [guard] = [p for p in wing.get_components_by_class(unreal.ProceduralMeshComponent)
               if p.get_name() == "Guard"]
    if guard.get_collision_enabled() != unreal.CollisionEnabled.QUERY_AND_PHYSICS:
        raise RuntimeError("The pond guard is disabled")
    # Loading a level can return while the static meshes are still compiling.
    # Ask for the actual LOD and check every solid section before tracing.
    sub = (unreal.get_editor_subsystem(unreal.StaticMeshEditorSubsystem)
           or unreal.get_default_object(unreal.StaticMeshEditorSubsystem))
    solid = {"Structure", "Paving", "GardenStone", "Frame"}
    for sm in wing.get_components_by_class(unreal.StaticMeshComponent):
        mesh = sm.get_editor_property("static_mesh")
        if not mesh or mesh.get_name() not in solid:
            continue
        count = sub.get_number_verts(mesh, 0)
        n = mesh.get_num_sections(0)
        if not count or not n or not all(sub.is_section_collision_enabled(mesh, 0, i) for i in range(n)):
            raise RuntimeError(f"Missing collision in {mesh.get_name()}")
        solid.remove(mesh.get_name())
    if solid:
        raise RuntimeError(f"Missing visitor surfaces {solid}")

    tr = wing.get_actor_transform()

    def at(x, y, z):
        point = unreal.Vector(x, y, z)
        if hasattr(tr, "transform_location"):
            return tr.transform_location(point)
        return unreal.MathLibrary.transform_location(tr, point)

    library = unreal.SystemLibrary
    queries = unreal.TraceTypeQuery
    silent = unreal.DrawDebugTrace.NONE
    for x in (1024., 1065., 1106.):
        heights = []
        for y, target in [(-5405., 30.), (-5354., 20.), (-5322., 10.)]:
            hit = library.line_trace_single(wing, at(x, y, 85.), at(x, y, -10.),
                                            queries.TRACE_TYPE_QUERY1, True, [], silent, False)
            height = trace_position(hit).z - at(x, y, 0.).z
            if abs(height - target) > .3:
                raise RuntimeError(f"Stair surface at {x}, {y} is {height} cm high")
            heights.append(round(height, 3))
        # The barrier ignores visibility. Sweep the visitor size above
        # the stair so that only the vertical stop is in the way.
        start = at(x, -5420., 140.)
        hit = library.capsule_trace_single(wing, start, at(x, -5180., 140.), 30., 90.,
                                           queries.TRACE_TYPE_QUERY2, True, [], silent, False)
        p = trace_position(hit)
        stop = -5420. + math.hypot(p.x - start.x, p.y - start.y)
        if abs(stop + 5315.) > .3:
            raise RuntimeError(f"Unexpected pond stop at {x}, {stop}")
        unreal.log(f"[WaterStair] lane {x:g} cm, levels {heights} cm, capsule stopped at {stop:.2f} cm")


def main():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not levels.load_level("/Game/Maps/Museum"):
        raise RuntimeError("Museum map unavailable")
    [wing] = [a for a in actors.get_all_level_actors() if a.get_class().get_name() == "ChenghuaiStructure"]
    verify(wing)


if __name__ == "__main__":
    main()
