"""Plant materials for the Chenghuai court. Baked nature meshes look up these
instances in /Museum/Nature. Only this wing uses the Ch_ variants.
"""
import unreal

import nature as N

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
MP = unreal.MaterialProperty

# UV.x spans the actual width of the curved blade. UV.y runs from base to tip.
# Thin secondary veins branch off the centre rib and sweep towards the apex.
# Separate the face from the transmitted colour. Avoid a uniform green glow
# along the entire outline when the camera faces the sun.
PIGMENT = N.NOISE + r"""
float3 c = pow(max(VC.rgb, 0.0), 2.2) * Tint;
float x = abs(UV.x * 2.0 - 1.0);
float s = saturate((UV.y - Petiole) / max(1.0 - Petiole, 0.001));
float rib = 1.0 - smoothstep(0.012, 0.067 - 0.035 * s, x);
float branch = s * 8.2 - x * (1.0 + 0.82 * s) - x * x * 0.55 + 0.11 * sin(17.0 * s);
float veins = pow(abs(cos(branch * 3.14159)), 28.0) * (1.0 - smoothstep(0.15, 0.86, x));
float speck = Nz.Noise(UV * float2(33.0, 82.0));
float mottle = Nz.Noise(UV * float2(5.0, 16.0));
c *= 0.81 + 0.21 * mottle + 0.16 * speck;
c *= 0.82 + 0.22 * s - 0.16 * x;
c *= 1.0 + Vein * (1.55 * rib + 0.32 * veins) * float3(1.28, 1.0, 0.68);
return lerp(c * float3(1.85, 0.85, 0.68), c, smoothstep(Petiole * 0.5, Petiole + 0.03, UV.y));
"""

RELIEF = r"""
float x = UV.x * 2.0 - 1.0;
float s = UV.y;
float rib = x * exp2(-500.0 * x * x) * 7.0;
float crease = sin(x * 5.0) * 0.13 + 0.04 * sin(38.0 * s - abs(x) * 7.0);
return normalize(float3(rib + crease, 0.045 * sin(24.0 * s + x * 4.0), 1.0));
"""


def broadleaf():
    wind = unreal.load_asset(f"{N.NATURE}/MPC_Wind")
    if not wind:
        raise RuntimeError("Generate the museum's wind collection first")
    m = N.master("M_Ch_Broadleaf")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("two_sided", True)
    g = N.Graph(m)
    uv, vc = g.texcoord(0), g.simple(unreal.MaterialExpressionVertexColor)
    colour = g.custom(PIGMENT, 3, [
        ("UV", uv), ("VC", vc), ("Petiole", g.scalar("Petiole", 0.07)),
        ("Tint", g.vector("Tint", N.rgb(0.78, 0.88, 0.85))), ("Vein", g.scalar("Vein", 0.85))
    ], "Rib and secondary veins")
    g.out(MP.MP_BASE_COLOR, colour)
    g.out(MP.MP_NORMAL, g.custom(RELIEF, 3, [("UV", uv)], "Leaf relief"))
    g.out(MP.MP_SUBSURFACE_COLOR, g.multiply(colour, g.vector("SubsurfaceTint", N.rgb(0.79, 0.88, 0.59))))
    g.out(MP.MP_ROUGHNESS, g.scalar("Roughness", 0.49))
    g.out(MP.MP_SPECULAR, g.scalar("Specular", 0.31))
    g.out(MP.MP_AMBIENT_OCCLUSION, vc, "A")
    g.out(MP.MP_WORLD_POSITION_OFFSET, g.wind(wind, 0.45))
    MEL.recompile_material(m)
    if not EAL.save_loaded_asset(m):
        raise RuntimeError("Failed to save the Chenghuai leaf shader")
    return m


def make_leaves(rebuild=False):
    path = f"{N.NATURE}/M_Ch_Broadleaf"
    parent = broadleaf() if rebuild or not EAL.does_asset_exist(path) else unreal.load_asset(path)
    N.instance("MI_Ch_PomLeaf", parent,
               {"Vein": 0.78, "Roughness": 0.56, "Specular": 0.235},
               {"Tint": N.rgb(0.63, 0.69, 0.72), "SubsurfaceTint": N.rgb(0.79, 0.83, 0.68)})
