"""Read the saved visitor collision at the Chenghuai stair and water pavilion from an Unreal commandlet.

Run on a fresh load after baking. Pass guards to recompute just the visitor
stops and save after checking them, then rerun without arguments to test the
saved map. All measurements are cm.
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
                                            queries.ECC_VISIBILITY, True, [], silent, False)
            height = trace_position(hit).z - at(x, y, 0.).z
            if abs(height - target) > .3:
                raise RuntimeError(f"Stair surface at {x}, {y} is {height} cm high")
            heights.append(round(height, 3))
        # The barrier ignores visibility. Sweep the visitor size above
        # the stair so that only the vertical stop is in the way.
        start = at(x, -5420., 140.)
        hit = library.capsule_trace_single(wing, start, at(x, -5180., 140.), 30., 90.,
                                           queries.ECC_CAMERA, True, [], silent, False)
        p = trace_position(hit)
        stop = -5420. + math.hypot(p.x - start.x, p.y - start.y)
        if abs(stop + 5315.) > .3:
            raise RuntimeError(f"Unexpected pond stop at {x}, {stop}")
        unreal.log(f"[WaterStair] lane {x:g} cm, levels {heights} cm, capsule stopped at {stop:.2f} cm")

    # Span the nose, the former high rock and both sides of the water pavilion.
    # Start just above the 35 cm kerb so the sweep tests vertical obstructions.
    for y in (-4700., -4835., -4970.):
        for x in (1540., 1490., 1440., 1390., 1340., 1315.):
            hit = library.line_trace_single(wing, at(x, y, 110.), at(x, y, -5.),
                                            queries.ECC_VISIBILITY, True, [], silent, False)
            height = trace_position(hit).z - at(x, y, 0.).z
            if not 34.5 <= height <= 35.3:
                raise RuntimeError(f"Pavilion floor at {x}, {y} is {height:.1f} cm high")
        start = at(1560., y, 128.)
        hit = library.capsule_trace_single(wing, start, at(1210., y, 128.), 30., 90.,
                                           queries.ECC_CAMERA, True, [], silent, False)
        p = trace_position(hit)
        stop = 1560. - math.hypot(p.x-start.x, p.y-start.y)
        if abs(stop-1305.) > .3:
            raise RuntimeError(f"Unexpected pavilion stop at {stop:.1f}, {y}")
        unreal.log(f"[WaterStair] pavilion lane {y:g} cm, capsule stopped at x {stop:.2f} cm")


def main():
    levels = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if not levels.load_level("/Game/Maps/Museum"):
        raise RuntimeError("Museum map unavailable")
    [wing] = [a for a in actors.get_all_level_actors() if a.get_class().get_name() == "ChenghuaiStructure"]
    import sys
    refresh = "guards" in sys.argv[1:]
    if refresh and not wing.refresh_visitor_guard():
        raise RuntimeError("Visitor stops require a fresh load of the baked wing")
    verify(wing)
    if refresh and not levels.save_current_level():
        raise RuntimeError("Could not save the visitor stops")


if __name__ == "__main__":
    main()
