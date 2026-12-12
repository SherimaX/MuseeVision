"""
澄懷 Chenghuai (plan/proposals/chenghuai): the three-court Beijing house on the Rotunda's north door and its Suzhou
garden (Source/MuseeVision/Chenghuai). Run inside the editor:

    UnrealEditor-Cmd.exe MuseeVision.uproject -run=pythonscript -script="<repo>/windows/Scripts/chenghuai.py materials place"

Steps (any of them, in this order):
    textures   the painted atlases (chenghuai_textures.py; plain Python, run it by hand first when PIL is there)
    masters    (re)builds Chenghuai's masters M_Ch_Stone, M_Ch_StoneRelief, M_Ch_Plaster, M_Ch_Wood: materials.py's own graphs
               with weathering() (rain streaks, splash zone, moss) and nanmu's chatoyance; then the materials step
    materials  the wing's material instances in /Game/Museum/Materials/Chenghuai (MI_Ch_<part>, one per mesh section of
               AChenghuaiStructure, in the museum's material language: its masters and photographed sets, the museum's
               library and Chenghuai's own CC0 sets, SourceArt/PBR/CH_*, fetched by chenghuai_pbr.py), MI_Ch_Pond,
               M_Ch_Paper (mulberry paper in laminated glass: two-sided foliage, so the sun through it glows)
    place      AChenghuaiStructure at the origin; the Sculpture Hall retired (its native room removed, its imported pieces
               and lights hidden); the lawn kept off the site
    works      (chenghuai_works.py) the 33 works, their mounts, cases' contents, placards; the plants

native.py places the structure too (ROOMS), so a later `apply_all native` keeps it.
"""
import os
import sys

import unreal

sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import musee_paths as P  # noqa: E402
import materials as MAT  # noqa: E402
import pbr  # noqa: E402
import setup_project as S  # noqa: E402

MEL = unreal.MaterialEditingLibrary
EAL = unreal.EditorAssetLibrary
FOLDER = P.MATERIALS + "/Chenghuai"
lin = MAT.lin
TAG = "musee.wing:Chenghuai"
CLASS = "/Script/MuseeVision.ChenghuaiStructure"
SITE = (-20.7, -61.9, 16.9, -17.0)      # plan metres: the site (x0, y0, x1, y1)


def log(msg):
    unreal.log(f"[chenghuai] {msg}")


def warn(msg):
    unreal.log_warning(f"[chenghuai] {msg}")


# ---------------------------------------------------------------------------------------------- materials

NJ, UB = MAT.NO_JOINTS, MAT.UNBROKEN
CH_STATS = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "SourceArt", "PBR", "chenghuai_stats.json"))


def add_stats():
    """Chenghuai's photographed sets (chenghuai_pbr.py: SourceArt/PBR/CH_*) into pbr.py's table, in memory."""
    import json
    with open(CH_STATS, encoding="utf-8") as f:
        mine = json.load(f)
    pbr.stats().update(mine)
    return mine


def weathering(g, proj, c, rough, grime=None):
    """
    The weather on a surface, in the order it lays it down, for any master built on materials.py's Graph and projection
    (box_projection's proj: u, v, p, n). Reusable: every amount defaults to 0, so a room indoors is untouched.
    - the rooms' dirt first (materials.grime: FootDirt at the foot of a wall, DustUp on ledges);
    - RainStreaks: water running off copings, sills and eaves carries dust down vertical faces: dark runs 3-8 cm wide,
      0.5-3 m long, none in the splash zone at the foot;
    - SplashZone: the foot of an outdoor wall (0-35 cm), darker and greener where rain splashes back off the paving;
    - Moss (MossCover, MossColor): on faces turned to the sky (MossUp) and in the splash zone (MossFoot), in patches
      that grow from the damp: matt (roughness 0.95).
    Returns (colour, roughness).
    """
    if grime is not None:
        c, rough = grime(g, proj, c, rough)
    # Round 11b: per-piece tone from the mesh's vertex colour (VertexTone; 0 = off, and white is neutral): the roof's
    # tiles, each its own firing (ChenghuaiRoof's TileRow paints it).
    vc_r = g.mask(g.node(unreal.MaterialExpressionVertexColor), "R")
    c = g.mul(c, g.sub(1.0, g.mul(g.scalar("VertexTone", 0.0, "Weather", 0, 1), g.one_minus(vc_r))))
    p, n = proj["p"], proj["n"]
    nz = g.mask(n, "B")
    z = g.mask(p, "B")
    h = MAT.height_above_floor(g, z)
    vertical = g.one_minus(g.smoothstep(0.35, 0.7, g.abs(nz)))
    brk = g.noise(g.div(p, 0.17), levels=2, out_min=0.0, out_max=1.0)
    # Rain streaks: a noise stretched 25 times down the wall, in patches (where a coping drips, not everywhere), darkest
    # high on the wall where the water leaves the coping and fading as it runs down.
    runs = g.noise(g.append(g.append(g.div(proj["u"], 0.07), g.div(z, 1.6)), 7.3), levels=3, out_min=0.0, out_max=1.0)
    patch = g.noise(g.append(g.div(proj["u"], 1.3), g.append(g.div(z, 6.0), 3.9)), levels=2, out_min=0.0, out_max=1.0)
    streak = g.mul(g.mul(g.smoothstep(0.6, 0.85, runs), g.smoothstep(0.45, 0.75, patch)), vertical)
    streak = g.mul(streak, g.mul(g.scalar("RainStreaks", 0.0, "Weather", 0, 0.6), g.smoothstep(0.9, 2.6, h)))
    c = g.mul(c, g.one_minus(streak))
    # The splash zone.
    foot = g.mul(g.one_minus(g.smoothstep(0.0, 0.35, g.add(h, g.mul(brk, 0.1)))), vertical)
    splash = g.mul(foot, g.scalar("SplashZone", 0.0, "Weather", 0, 0.5))
    c = g.lerp(c, g.mul(c, pbr.vec3(g, 0.6, 0.65, 0.52)), splash)
    # Moss.
    patches = g.noise(g.div(p, 0.45), levels=4, out_min=0.0, out_max=1.0)
    cover = g.scalar("MossCover", 0.0, "Weather", 0, 1)
    where = g.max(g.mul(g.smoothstep(0.55, 0.95, nz), g.scalar("MossUp", 1.0, "Weather", 0, 1)),
                  g.mul(foot, g.scalar("MossFoot", 0.6, "Weather", 0, 1)))
    lo = g.one_minus(cover)
    moss = g.mul(g.smoothstep(lo, g.add(lo, 0.18), patches), where)
    fine = g.noise(g.div(p, 0.025), levels=1, out_min=0.0, out_max=1.0)
    mcol = g.mul(g.vector("MossColor", lin(0x3A4424), "Weather"), g.add(0.7, g.mul(fine, 0.6)))
    c = g.lerp(c, mcol, moss)
    rough = g.sat(g.add(g.add(rough, g.mul(streak, 0.08)), g.mul(splash, 0.1)))
    rough = g.lerp(rough, 0.95, moss)
    return c, rough


def chatoyant(layer):
    """
    Nanmu's silk (金丝): the fibres of its interlocked grain lean one way, then the other, in bands a centimetre or two
    wide, so the wax's anisotropic sheen jumps from band to band as you move. The photo layer's grain direction (its
    tangent) is turned in the surface's plane by a banded noise (Chatoyance: 0 off … 1 about ±40°).
    """
    def wrapped(g, proj, cells=None, relief=False):
        out = layer(g, proj, cells=cells, relief=relief)
        t, nrm = out["tangent"], out["normal"]
        b = g.pins(g.node(unreal.MaterialExpressionCrossProduct), [("A", nrm, None), ("B", t, None)])
        uv0 = g.node(unreal.MaterialExpressionTextureCoordinate)
        band = g.noise(g.append(g.append(g.div(g.mask(uv0, "R"), 0.35), g.div(g.mask(uv0, "G"), 0.014)), 2.7), levels=2)
        turn = g.mul(band, g.scalar("Chatoyance", 0.0, "Figure", 0, 1))
        out["tangent"] = g.unary(unreal.MaterialExpressionNormalize, g.add(t, g.mul(b, turn)))
        return out
    return wrapped


CH_MASTERS = ("M_Ch_Stone", "M_Ch_StoneRelief", "M_Ch_Plaster", "M_Ch_Wood")


def build_masters():
    """
    Chenghuai's masters: materials.py's own M_Stone (and its relief twin), M_Plaster and M_Wood graphs, built under
    Chenghuai's names with weathering() in place of the rooms' grime, and nanmu's chatoyance on the wood's grain. The
    museum's language stays one (the same graphs, the same photographed sets); only the weather is added.
    """
    orig_grime, orig_master, orig_layer = MAT.grime, MAT.master, pbr.layer
    tex = MAT.texture_asset("ch_suhua") or unreal.load_asset("/Engine/EngineResources/DefaultTexture")
    names = {"M_Plaster": "M_Ch_Plaster", "M_Wood": "M_Ch_Wood"}
    out = {}
    try:
        MAT.grime = lambda g, proj, c, rough, foot_default=0.0, dust_default=0.0: weathering(g, proj, c, rough, orig_grime)
        out["M_Ch_Stone"] = MAT.build_stone(tex, "M_Ch_Stone")
        out["M_Ch_StoneRelief"] = MAT.build_stone(tex, "M_Ch_StoneRelief", relief=True)
        MAT.master = lambda name, sm: orig_master(names.get(name, name), sm)
        out["M_Ch_Plaster"] = MAT.build_plaster()
        pbr.layer = chatoyant(orig_layer)
        out["M_Ch_Wood"] = MAT.build_wood()
    finally:
        MAT.grime, MAT.master, pbr.layer = orig_grime, orig_master, orig_layer
    log(f"masters: {', '.join(out)}")
    return out


# (Halved 2026-10-25: the same procedural streaks and moss on every wall read as a filter, not as weather.)
WEATHER_WALL = {"RainStreaks": 0.08, "SplashZone": 0.14, "MossCover": 0.15, "MossUp": 0.25, "MossFoot": 0.4}


def brick(key, rough, colour, weather=True):
    """Grey brick (青砖), reduction-fired, from the photographed set: each brick its own tone and face, the joints the set's
    (CH_BRICK: lime-pointed, 淌白; CH_BRICKRUB: rubbed and dry-laid, a hairline, 干摆 and 丝缝), the wall's slow waviness,
    the weather on the outside faces."""
    # (Round 3, from the painted references: the old walls' bricks vary much more, one to the next and across the wall;
    # the photograph's contrast 1.0 -> 1.4 and the slow drift 0.06 -> 0.15.)
    s = MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, VeinAmount=0.0, BlockTone=0.0, MacroScale=3.0, MacroVariation=0.15,
                   Roughness=rough, RoughnessVariation=0.05, ClearCoat=0.0, Specular=0.5, Waviness=0.15, WaveScale=0.6,
                   FootDirt=0.04, **(WEATHER_WALL if weather else {}))
    return MAT.spec("M_Ch_Stone", s, {"BaseColor": lin(colour)},
                    photo=(key, dict(contrast=1.4, normal=1.0, rough_influence=0.35)), switches=MAT.MACRO)


def floor_tile(size, colour, rough, coat, joint, coat_rough=0.3, normal=0.7, rough_influence=0.5, contrast=0.9):
    """Square floor bricks (方砖): ground smooth, laid on the square with fine joints; the hall's soaked in tung oil."""
    s = MAT.merged(MAT.QUIET_DRAWN, MAT.STONE_FLOOR, StrataAmount=0.0, PoreAmount=0.1, PoreSize=0.004, VeinAmount=0.0,
                   CourseHeight=size, BlockLength=size, FloorSlab=size, FloorAspect=1.0, FloorStagger=0.0, WallJoints=1.0,
                   FloorJoints=1.0, JointWidth=joint, JointDarkness=0.72, BlockTone=0.2, BlockHue=0.012, Roughness=rough,
                   RoughnessVariation=0.07, ClearCoat=coat, ClearCoatRoughness=coat_rough, SlabTilt=0.2, TrafficWear=0.9, RoughWear=0.12,
                   Specular=0.5)
    return MAT.spec("M_Ch_Stone", s, {"BaseColor": lin(colour)},
                    photo=("K1", dict(block_shift=1.0, contrast=contrast, normal=normal, rough_influence=rough_influence)), switches=MAT.MACRO)


def paint(colour, rough, coat, coat_rough=0.2, outdoor=True, wear=0.3, variation=0.05, tone=0.03, craze=None):
    """Paint on the lime-and-hemp ground (一麻五灰 地仗) under a coat of boiled tung oil (光油): no grain shows; the oil's
    gloss, a little orange peel, and the fine crazing of an old coat (断纹, CH_CRAZE: the cracks' dirt, each cell its
    own fade); worn thinner where hands and shoulders rub; dust and the foot's dirt outdoors. `wear` and `variation`
    drive M_Ch_Wood's 1.5 m drift (LacquerWear lightens its high side), `tone` the per-board tint, `craze` overrides the
    crazing's photo settings."""
    s = MAT.merged(MAT.OAK_BOARDS, GrainAmount=0.0, FigureAmount=0.0, BoardWidth=1.0, BoardLength=40.0, BoardTone=tone, BoardHue=0.01,
                   BoardJoint=0.0, Variation=variation, Roughness=rough, ClearCoat=coat, ClearCoatRoughness=coat_rough, LacquerWear=wear,
                   Anisotropy=0.0, Specular=0.5, PBRBlockShift=0.0,
                   **({"FootDirt": 0.06, "DustUp": 0.06, "SplashZone": 0.15} if outdoor else {}))
    return MAT.spec("M_Ch_Wood", s, {"BaseColor": lin(colour)},
                    photo=("CH_CRAZE", dict(dict(colour_amount=0.3, contrast=0.8, normal=0.7, rough_influence=0.6, use_uv0=False), **(craze or {}))))


def image(texture, rough, coat=0.0, spec=0.5, craze=0.0, tint=(1.0, 1.0, 1.0), craze_contrast=1.2, craze_normal=None, gold=False):
    """An atlas painted or lettered (UV0): the painted beams, the plaques; `craze` lays the old paint's crazing over it,
    `tint` (linear) darkens or cools the atlas as old paint under soot."""
    s = MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, VeinAmount=0.0, BlockTone=0.0, MacroVariation=0.03, Roughness=rough,
                   RoughnessVariation=0.05, ClearCoat=coat, ClearCoatRoughness=0.2, TexScale=1.0, TexAspect=1.0, Specular=spec)
    photo = ("CH_CRAZE", dict(colour_amount=craze, contrast=craze_contrast, normal=craze if craze_normal is None else craze_normal,
                              rough_influence=0.6)) if craze else None
    sw = {"UseTexture": True}
    if gold:
        # (Round 8: 沥粉贴金: the atlas's saturated gold lines become metal (M_Ch_Stone's Inlay: (r - b) / r over 0.45),
        # catching the sun as leaf gold does; the paint round them stays matt.)
        sw["Inlay"] = True
        s = MAT.merged(s, InlayBoost=1.25, InlayRoughness=0.32)
    return MAT.spec("M_Ch_Stone", s, {"BaseColor": tuple(tint)}, textures={"Texture": texture}, switches=sw, photo=photo)


def specs():
    SW = MAT.STONE_WALL
    out = {}
    # ---- Masonry (Materials board: 干摆, 丝缝, 淌白): the photographed grey brick, Beijing's #7A7C79 (Y ≈ 0.19).
    # (Round 11b, Andy: "i don't think we need much matte or not even any in this room": the ground brick (磨砖对缝) is
    # rubbed smooth and burnished, the lime plaster trowelled to a soft polish; every surface now carries a sheen.)
    out["BrickFine"] = brick("CH_BRICKRUB", 0.42, 0x7C7C78)
    out["BrickHairline"] = brick("CH_BRICKRUB", 0.43, 0x787874)
    out["BrickPointed"] = brick("CH_BRICK", 0.45, 0x767571)
    # ---- Plaster: the garden's and courts' white lime render (粉墙: its mottle photographed, streaked under the copings,
    #      green at the foot), the rooms' whitened hemp lime (大白: a warm neutral, a stone quieter than the lime outside).
    out["PlasterWhite"] = MAT.spec("M_Ch_Plaster", dict({"Roughness": 0.42, "Variation": 0.03, "GrainAmount": 0.02, "Waviness": 0.8, "WaveScale": 0.4,
                                                        "FootDirt": 0.06, "DustUp": 0.04}, **dict(WEATHER_WALL, RainStreaks=0.11, MossUp=0.0)),
                                   {"BaseColor": lin(0xE3DFD5)}, photo=("CH_LIME", dict(colour_amount=0.6, contrast=0.8, normal=0.6, rough_influence=0.3)),
                                   switches=MAT.MACRO)
    out["PlasterRoom"] = MAT.spec("M_Ch_Plaster", {"Roughness": 0.4, "Variation": 0.025, "GrainAmount": 0.015, "Waviness": 0.6, "WaveScale": 0.4,
                                                   "FootDirt": 0.05},
                                  {"BaseColor": lin(0xD4D0C6)}, photo=("CH_LIME", dict(colour_amount=0.3, contrast=0.5, normal=0.4, rough_influence=0.3)),
                                  switches=MAT.MACRO)
    # (Round 11b: S3 (polyhaven marble_01) is a photograph of ashlar: its own joints, 0.4 m blocks, printed a false
    # grid on every step, kerb and bridge slab. G1 (Granite002B, the library's Suzhou grey granite) has none: the
    # stone's own speckle only, the joints real geometry. Its colour at 0.6, the base colours setting each stone's tone.)
    # ---- Stone: 青白石 (Fangshan's grey-white marble) honed and weathered; bluestone (青石) darker, sawn.
    kerb = MAT.merged(NJ, SW, StrataAmount=0.0, VeinAmount=0.04, PoreAmount=0.05, CourseHeight=60.0, BlockLength=1.4, WallJoints=1.0, FloorJoints=1.0,
                      FloorSlab=1.2, JointWidth=0.002, JointDarkness=0.6, BlockTone=0.1, Roughness=0.45, ClearCoat=0.0, Specular=0.58,
                      RainStreaks=0.14, SplashZone=0.1, MossCover=0.08, MossUp=0.18, MossFoot=0.35, TrafficWear=0.5, FootDirt=0.14,
                      MacroVariation=0.12)
    # (Round 3: the steps and kerbs worn, stained and uneven as in the references: dirt at the foot, rain streaks, more
    # of the photograph's contrast.)
    out["StoneKerb"] = MAT.spec("M_Ch_Stone", kerb, {"BaseColor": lin(0x9FA09A), "VeinColor": lin(0x8C8E89)},
                                photo=("G1", dict(colour_amount=0.6, block_shift=1.0, contrast=1.6, normal=0.9, rough_influence=0.5)))
    blue = MAT.merged(MAT.QUIET_DRAWN, MAT.STONE_FLOOR, StrataAmount=0.03, PoreAmount=0.05, VeinAmount=0.0, FloorSlab=0.6, FloorAspect=1.5,
                      FloorStagger=0.5, CourseHeight=0.35, BlockLength=0.9, JointWidth=0.003, JointDarkness=0.6, BlockTone=0.14, Roughness=0.4,
                      ClearCoat=0.0, Specular=0.52, TrafficWear=0.5, SplashZone=0.1, MossCover=0.1, MossUp=0.15, MossFoot=0.4)
    out["BlueStone"] = MAT.spec("M_Ch_Stone", blue, {"BaseColor": lin(0x5D615E)},
                                photo=("G1", dict(colour_amount=0.6, block_shift=1.0, contrast=0.8, normal=0.8, rough_influence=0.5)), switches=MAT.MACRO)
    # (Round 11b, Andy: the steps "look like repetitive patterns": the halls' steps are their own stones now (StepStone,
    # long 条石 in the geometry, real joints): no drawn joint grid and no per-block tint; each stone's own shade from the
    # vertex colour (VertexTone); worn where feet go; no moss on the treads (the side stone's dark patch was moss).)
    step = MAT.merged(kerb, MAT.UNBROKEN, WallJoints=0.0, FloorJoints=0.0, BlockTone=0.0, VertexTone=1.0, MossCover=0.02, MossUp=0.0, MossFoot=0.3,
                      RainStreaks=0.06, TrafficWear=0.7, MacroVariation=0.08)
    out["StepStone"] = MAT.spec("M_Ch_Stone", step, {"BaseColor": lin(0xA6A7A1), "VeinColor": lin(0x92948F)},
                                photo=("G1", dict(colour_amount=0.6, block_shift=0.0, contrast=0.9, normal=0.7, rough_influence=0.35)))
    # (Round 11b: the zigzag bridge's granite (金山石, Suzhou's own): long slabs with no drawn joint grid (the bridge's
    # joints are geometry now), a pale speckled grey, the honed top worn by feet, algae and dark wet stone low on the piers.)
    granite = MAT.merged(kerb, MAT.UNBROKEN, WallJoints=0.0, FloorJoints=0.0, BlockTone=0.0, VeinAmount=0.0, PoreAmount=0.12, Roughness=0.4,
                         RainStreaks=0.05, SplashZone=0.25, MossCover=0.06, MossUp=0.05, MossFoot=0.45, TrafficWear=0.6, FootDirt=0.05,
                         MacroVariation=0.1)
    out["Granite"] = MAT.spec("M_Ch_Stone", granite, {"BaseColor": lin(0x6F716D), "VeinColor": lin(0x5E605B)},
                              photo=("G1", dict(colour_amount=0.6, block_shift=0.0, contrast=1.1, normal=0.7, rough_influence=0.4)))   # (no per-block shift: it drew a grid on the slabs)
    # ---- Floors: 尺七方砖 soaked in tung oil (the hall, the ear rooms); 尺四 ground-jointed (the rest); the courts' paving
    #      (photographed: moss and dirt in its joints); city bricks on edge for the paths.
    # (The hall's oiled 金砖 hold dark, near-mirror reflections in life: the Salon's polished floor's coat (0.85 at 0.08), the
    # bricks' relief halved under it. A coat of 0.6 at 0.12 over the full relief only smeared the reflections.)
    # (11s: the bricks a warm grey-black, not a blue-grey: by day they read blue with the sky in them.)
    out["FloorLarge"] = floor_tile(0.54, 0x3F3B37, 0.22, 1.0, 0.0015, coat_rough=0.05, normal=0.25, rough_influence=0.12, contrast=0.45)
    out["FloorSmall"] = floor_tile(0.45, 0x585B5C, 0.4, 0.3, 0.002, coat_rough=0.15)
    # (Round 3: the courts' paving worn and patchy as in the references: the drift 0.08 -> 0.2, the traffic's polish and
    # the photograph's contrast up, a little more moss.)
    court = MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, BlockTone=0.0, MacroScale=4.0, MacroVariation=0.2, Roughness=0.42,
                       RoughnessVariation=0.06, ClearCoat=0.0, TrafficWear=0.85, RoughWear=0.08, Specular=0.5, Waviness=0.12, WaveScale=0.7,
                       MossCover=0.14, MossUp=0.12, MossFoot=0.0)
    out["CourtPaving"] = MAT.spec("M_Ch_Stone", court, {"BaseColor": lin(0x6E6F6B)},
                                  photo=("CH_PAVING", dict(contrast=1.3, normal=1.0, rough_influence=0.7)), switches=MAT.MACRO)
    out["CourtPath"] = MAT.spec("M_Ch_Stone", MAT.merged(court, MossCover=0.05, Roughness=0.42), {"BaseColor": lin(0x6A6C69)},
                                photo=("CH_BRICKRUB", dict(contrast=1.0, normal=1.0, rough_influence=0.7)), switches=MAT.MACRO)
    # ---- The garden's ground: pebble mosaic (花街铺地), earth under moss, the rockery's Taihu limestone (photographed,
    #      displaced 3 cm by its own relief: the stone's holes and ridges in the light), the pond's dark bed.
    out["GardenPebble"] = MAT.spec("M_StoneRelief", MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, BlockTone=0.0, MacroVariation=0.06,
                                                              Roughness=0.72, ClearCoat=0.0, Specular=0.5),
                                   {"BaseColor": lin(0x8A877F)}, photo=("G2", dict(contrast=1.0, normal=1.0, rough_influence=0.6, relief_cm=0.6)))
    out["GardenGround"] = MAT.spec("M_Stone", MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, BlockTone=0.0, MacroScale=2.0, MacroVariation=0.14,
                                                        Roughness=0.93, ClearCoat=0.0, Specular=0.4),
                                   {"BaseColor": lin(0x49492F)}, photo=("CH_MOSSGROUND", dict(contrast=1.0, normal=1.0, rough_influence=0.5)))
    rock = MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, BlockTone=0.0, MacroScale=2.5, MacroVariation=0.14, Roughness=0.84, ClearCoat=0.0,
                      Specular=0.55, RainStreaks=0.35, SplashZone=0.25, MossCover=0.42, MossUp=1.0, MossFoot=0.8, DustUp=0.0)
    # (Tuned live 2026-10-25: rock_boulder_dry read flat and washed at 0.6 / 1.1 / 1.0; more of its colour, contrast and
    # relief bring out the water-worn pits. The standing rock below likewise.)
    # (Round 11: the photographed set's own ochre (colour 0.75) made the rockery a yellow-brown sandstone; Taihu stone is a
    # grey limestone, blue-grey where it is clean, darker in its hollows (the approved views 18, 19). Its colour down to a
    # trace, the base a cool grey; the relief, pits and moss as they were.)
    # (Round 11c: the pond's bank stones carry their own tone and a wet-dark band at the water in vertex colour; the
    # rockery's mass has none, white, so VertexTone leaves it as it was.)
    out["Rockery"] = MAT.spec("M_Ch_StoneRelief", MAT.merged(rock, VertexTone=1.0), {"BaseColor": lin(0x7A7D7E)},
                              photo=("CH_TAIHU", dict(colour_amount=0.12, contrast=1.35, normal=1.4, rough_influence=0.5, relief_cm=3.0)))
    out["PondBed"] = MAT.spec("M_Stone", MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, BlockTone=0.0, MacroVariation=0.1, Roughness=0.45,
                                                   ClearCoat=0.0, Specular=0.5),
                              {"BaseColor": lin(0x2A2A22)}, photo=("G5", dict(contrast=0.8, normal=0.7, rough_influence=0.4)))
    # ---- Timber: iron-oxide red (铁红) on the lime-and-hemp ground, green and black lacquer (all crazed, oiled), waxed nanmu,
    #      chestnut lacquer.
    # (Old tung oil is a satin, not a mirror: a coat of 0.6 at 0.10 turned the red pink and milky, plastic in the path tracer.)
    # (Tuned live 2026-10-25: 0x64251F read orange and saturated, one flat value on every member, the 1.5 m wear drift
    # as pale blotches and the crazing as a black web; now a deeper, greyer iron red under a little more oil, the drift
    # damped, the 断纹 smaller (0.18 m a repeat) and faint.)
    # (Round 3, from the painted references: an aged oxblood, darker and browner (0x582422 -> 0x3F1F1B), a little less
    # oil, the crazing a touch more visible, each member a breath of its own tone (BoardTone 0.08).)
    # (Round 6: the references' red is a deep oxblood (hue about 10-15 degrees), ours read orange (about 36) and cloudy at
    # a distance: bluer and deeper (0x3F1F1B -> 0x441A1C), the 1.5 m drift and its wear nearly gone (it showed as
    # blotches), the crazing's colour quieter.)
    # (Round 11, Andy: "the wood pillars pattern looks fake because they are repetitive, and the reflection is too dull".
    # The crazing photo's colour (a 0.18 m repeat) and the drift read as the same blotches stacked up every column; real
    # 油饰 on a column is one even, deep colour under a coat of oil whose sheen carries the sky and the court. The
    # crazing's colour nearly gone (0.18 -> 0.03, its relief a breath), the tung oil a real coat (0.35 at 0.18 -> 0.6 at
    # 0.09), the paint under it smoother (0.6 -> 0.5); tried live against round 10.)
    # (Round 11b: the packaged build still showed square blotches in the columns' sheen close up: the crazing photo's
    # cells were still driving the oil's roughness (rough_influence 0.6, the default) and its normal. On a 0.09 coat every
    # cell reflects the sky differently, so the pattern came back in the reflection: roughness no longer follows the photo,
    # its relief barely there.)
    # (Round 11b, Andy: "the red pillars are single pieces of wood". The per-board tint (tone 0.06) laid M_Ch_Wood's
    # board grid over every column in boxes, so a column read as patched panels; a column is one trunk under one ground
    # of lime and hemp and one coat: no board tint, no joints.)
    out["RedLacquer"] = paint(0x441A1C, 0.5, 0.6, 0.09, wear=0.04, variation=0.008, tone=0.0,
                              craze=dict(colour_amount=0.02, contrast=0.4, normal=0.06, rough_influence=0.0, scale=0.18))
    # (Round 11b, Andy: "with actual wood texture. study architectures on how it's done". A garden house's columns are
    # not a palace's: no thick 一麻五灰 ground, but a few coats of oil-and-iron-red (or 广漆) straight on the timber, so
    # the trunk's grain telegraphs through the coat: it ripples the gloss (the normal, the coat's roughness) and shades
    # the red faintly along the grain, the grain running unbroken the column's whole height (one trunk: the photograph
    # along UV0's U, no block shift, a 2.4 m tile so no repeat reads on a 3.5 m column). The crazing gives way to it.)
    s = MAT.merged(MAT.OAK_BOARDS, GrainAmount=0.0, FigureAmount=0.0, BoardWidth=1.0, BoardLength=40.0, BoardTone=0.0, BoardHue=0.0,
                   BoardJoint=0.0, Variation=0.0, Roughness=0.52, ClearCoat=0.15, ClearCoatRoughness=0.34, LacquerWear=0.0,
                   Anisotropy=0.0, Specular=0.35, FootDirt=0.08, DustUp=0.05, SplashZone=0.15)
    # (11p: the gallery's panels and the door frames carried ribbed stripes, fanning to the vanishing point: the coat
    # mirroring the rafters overhead, every rafter a stripe, sharp because the coat (0.24) and the wear's smoother
    # patches (down to 0.37) were under Lumen's 0.45 trace cutoff. An old oil is a satin: the coat thin and soft (0.15
    # at 0.34), the paint 0.52, so the sky and the eaves come back as a broad sheen, not a picture.)
    # (Round 11b, Andy: "everything in this room looks matte". A whole gloss pass: the oil coats full and smooth
    # (clear coat 1, 0.05), the hall's waxed floor one even mirror-sheen, the worn paving, bluestone and granite under
    # Lumen's 0.45 trace cutoff or near it, the roof's clay a dull sheen. Brick and plaster stay matt, as they are.)
    # (The drift and the wear were read in the world box projection, whose axis changes at 45° round a drum: two
    # different patches met in a hard vertical line on every column. Off: the coat's variety is the grain's, in UV0.)
    # (Round 11c, Andy on 11k: "they are too glossy now. real wood have the slight textures". Oil on timber is a satin:
    # the coat half as thick and softer (1.0 at 0.05 -> 0.45 at 0.2), the paint under it 0.4, so the sky no longer
    # mirrors whole in a column; the grain telegraphs through it again, in the relief (0.08 -> 0.35) and in the sheen,
    # which dulls a little along the grain's open lines (rough_influence 0.12 -> 0.45). Still under the 0.45 trace cutoff.)
    # (Round 11c, Andy on 11m: "color on wood still feels fake". Measured in the shots: the red sat at hue 356-358, a
    # crimson on the magenta side, and where the coat caught the sky it washed to a pink (saturation 0.28). Real iron-
    # oxide red (铁红) under old tung oil is on the other side of red, toward brown and orange (hue 5-12), and its oil
    # is too old to mirror the sky: the base turned to 0x4A1E16, the coat thinner and softer (0.45 at 0.2 -> 0.3 at
    # 0.24), the specular down, the dust and the foot's dirt a little more.)
    # (11o: no normal from the wear: its relief is a few hundredths of a millimetre, and in an 8-bit normal map that is
    # 15 levels, which the sun drew as ribs across every member. The wear is in the colour, the sheen and the occlusion.
    # And the red a little greyer: it measured 0.65 saturated in the sun, a new coat's; an old one's chalks toward 0.55.)
    # (11s, Andy: "wood pillars still looks faint". Measured in 11r: the red at saturation 0.18-0.38, lightness up to 0.5
    # in shade: a dusty pink-brown. Photographs of old courtyard columns hold 0.55-0.65 in shade: iron red is a deep,
    # strong colour even chalked. The base deeper and stronger (0x47221C -> 0x5C1C14), the sheen and the dust less.)
    out["RedLacquer"] = MAT.spec("M_Ch_Wood", s, {"BaseColor": lin(0x5C1C14)},
                                 photo=("CH_PAINTWEAR", dict(colour_amount=1.0, contrast=1.0, normal=0.0, rough_influence=0.5, use_uv0=True,
                                                             swap_uv=False, block_shift=0.0)))
    # Red shafts have a continuous polar wrap. Turn off the inherited oak board offsets
    # explicitly since a zero block_shift in pbr.instance_values omits the parameter.
    post = MAT.merged(s, BoardWidth=8.0, PBRBlockShift=0.0, Roughness=0.48, ClearCoat=0.22,
                      ClearCoatRoughness=0.32, Specular=0.38)
    out["RedPost"] = MAT.spec("M_Ch_Wood", post, {"BaseColor": (0.091, 0.0143, 0.0088)},
                              photo=("CH_POST", dict(contrast=0.65, normal=0.21, rough_influence=0.47, use_uv0=True)))
    # (Round 11c, Andy on a red post: "this feels way too uniform". One flat red under a sideways veneer smear. Now the
    # coat's own wear along each member (chenghuai_pbr.derive_paintwear, 2 m a tile, U up a post since Kit::Box turns
    # a tall box's grain upright): long faded and re-oiled patches, the grain faintly through, the timber's checks, the
    # oil's crazing, a few places worn to the ground; the sheen varies with them.)
    # (Round 6: the painted halls' rafters and the brackets (雀替) are this green too: the references' deep blue-green,
    # not a mint that read flat in the sun (0x284A3D -> 0x19292B), matt as distemper, no oil.)
    # (Round 11b, Andy on the festooned gate's screen door: "the green panels look fake": the crazing photo's colour and
    # relief at full strength printed one mottle on every leaf; now a breath of it, the green one even colour.)
    out["GreenLacquer"] = paint(0x19292B, 0.42, 0.4, 0.22, wear=0.02, variation=0.01,
                                craze=dict(colour_amount=0.05, contrast=0.5, normal=0.3, rough_influence=0.3))   # (11c: satin, as the red)
    out["BlackLacquer"] = paint(0x161310, 0.4, 0.45, 0.2, craze=dict(colour_amount=0.05, normal=0.3, rough_influence=0.3))   # (round 11b: as the red, an even sheen)
    # 楠木, waxed, never painted: golden brown, a fine straight grain (CH_NANMU along each member), the silk of its
    # interlocked grain in the wax's anisotropic sheen (Chatoyance), F0 0.036.
    # (Round 11c, Andy: "study zitan wood". The display furniture (the tables, cases, pedestals, the hall's carved
    # screens) is 紫檀 now, as the court's and a great collector's was: Pterocarpus santalinus, so dense it sinks; cut
    # orange, it darkens over years to a deep red-purple that reads near black in a dim hall, red where the light
    # rakes it. Its grain is very fine and tight, the pores too small to see ("泥料"), the figure faint: wavy hairlines
    # (牛毛纹) in an interlocked grain that shimmers as one walks past. It is never lacquered: wax rubbed in hot (烫蜡)
    # and a century of hands (包浆) give a soft, deep, even lustre, "like congealed fat" (凝脂), not a mirror. So: a dark
    # aubergine-red base, the grain photograph at a third of its relief and a tighter 0.6 m, a satin wax coat (0.35 at
    # 0.18), a little chatoyance, no board joints (each member is one piece), the members' arrises eased.)
    out["Nanmu"] = MAT.spec("M_Ch_Wood", MAT.merged(MAT.OAK_BOARDS, Roughness=0.34, BoardWidth=0.18, BoardTone=0.03, BoardHue=0.01, BoardJoint=0.0,
                                                    Specular=0.5, ClearCoat=0.35, ClearCoatRoughness=0.18, Anisotropy=-0.25, Chatoyance=0.45),
                            {"BaseColor": lin(0x2B1517)},
                            photo=("CH_NANMU", dict(colour_amount=0.25, contrast=0.7, normal=0.25, rough_influence=0.3, use_uv0=True, swap_uv=False,
                                                    block_shift=1.0, scale=0.6)))
    # The rafters and the boarding over them (椽, 望板): the same iron red, darkened by a century of lamp smoke and dust
    # (the renderings' dark ceilings; the bright red bounced pink onto every wall under it).
    # (Tuned live 2026-10-25: darker and greyer, with no drift, wear or board tint: those read as camouflage blotches. The
    # cloudy patches left in the shade under the eaves are Lumen's GI noise there, not this material.)
    out["RafterRed"] = paint(0x321916, 0.62, 0.15, outdoor=False, wear=0.0, variation=0.0, tone=0.0,
                             craze=dict(colour_amount=0.05, contrast=0.4, normal=0.3, scale=0.18))
    out["Chestnut"] = MAT.spec("M_Ch_Wood", MAT.merged(MAT.CHESTNUT_LACQUER, FootDirt=0.06, DustUp=0.06, SplashZone=0.15), {"BaseColor": lin(0x47301F)},
                               photo=("W2", MAT.OAK_PHOTO))
    # (Round 4: the atlas itself now carries the references' dark, muted 苏式 (brocade, fret, layered 箍头, a 包袱 on every
    # beam). The milky wash over it in rounds 2-3 was the sky's sheen in the crazing's normal and a 0.5 specular, not the
    # paint: matt distemper now (specular 0.2, no coat, the crazing's relief a breath), under a cool soot tint.)
    out["PaintedBeam"] = image("ch_suhua", 0.75, 0.0, spec=0.2, craze=0.12, tint=(0.5, 0.56, 0.64), craze_contrast=1.0, craze_normal=0.05, gold=True)
    # (Round 11: "Engraved" is M_Ch_Engraved now, with the cut strokes' normal map: make_engraved.)
    # (Round 11b: "Plaques" is M_Ch_Plaque now: carved gilt in relief, the gold metal: make_plaque.)
    out["Brass"] = MAT.spec("M_Metal", {"Roughness": 0.36, "Metallic": 1.0, "Variation": 0.14, "NoiseScale": 0.1, "PatinaAmount": 0.25},
                            {"BaseColor": lin(0xC9A266), "PatinaColor": lin(0x4A4636)},
                            photo=("M1", dict(colour_amount=0.4, normal=0.4, rough_influence=0.5, metal_amount=1.0)))
    # ---- The cases: silk over their backs and beds (a warm grey 绫, quiet behind ink and celadon).
    out["CaseSilk"] = MAT.spec("M_Fabric", {"Roughness": 0.66, "SheenAmount": 0.22, "SlubAmount": 0.05, "WeaveAmount": 0.1, "MottleAmount": 0.03,
                                            "Specular": 0.35},
                               {"BaseColor": lin(0x9C9685), "SheenTint": lin(0xD8D3C6)},
                               photo=("F1", dict(colour_amount=0.3, contrast=0.5, normal=0.5, rough_influence=0.4, scale=0.3)))
    # ---- The scrolls' mounts (装裱): pale silk damask for the fields, a darker blue-grey silk for the bands and
    #      borders, ivory-toned knobs (bone, as the museum's reproductions use), the sticks in dark lacquer.
    out["MountSilk"] = MAT.spec("M_Fabric", {"Roughness": 0.6, "SheenAmount": 0.28, "SlubAmount": 0.04, "WeaveAmount": 0.12, "MottleAmount": 0.05,
                                             "Specular": 0.35},
                                {"BaseColor": lin(0xC3BA9F), "SheenTint": lin(0xE6E0D0)},
                                photo=("F1", dict(colour_amount=0.25, contrast=0.5, normal=0.5, rough_influence=0.4, scale=0.25)))
    out["MountBand"] = MAT.spec("M_Fabric", {"Roughness": 0.58, "SheenAmount": 0.3, "SlubAmount": 0.03, "WeaveAmount": 0.14, "MottleAmount": 0.04,
                                             "Specular": 0.35},
                                {"BaseColor": lin(0x55606A), "SheenTint": lin(0x9AA3AA)},
                                photo=("F1", dict(colour_amount=0.25, contrast=0.5, normal=0.5, rough_influence=0.4, scale=0.25)))
    out["Knob"] = MAT.spec("M_Stone", MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.0, VeinAmount=0.0, BlockTone=0.0, MacroVariation=0.04,
                                                Roughness=0.36, ClearCoat=0.3, ClearCoatRoughness=0.2, Specular=0.5),
                           {"BaseColor": lin(0xE2D6BC)})
    # ---- Roofs: reduction-fired grey clay tiles (小青瓦, 筒瓦) weathered as old roofs are (CH_ROOFCLAY: a photographed
    #      grey clay roof's grain, soot and lichen with its own courses taken out, at its own 3 m; the modelled tiles
    #      give the layout), their lime bed, the ridges' darker brick.
    roof = MAT.merged(NJ, UB, StrataAmount=0.0, PoreAmount=0.06, PoreSize=0.003, BlockTone=0.0, MacroScale=3.0, MacroVariation=0.14, Roughness=0.82,
                      RoughnessVariation=0.08, ClearCoat=0.0, Specular=0.5, DustUp=0.0, MossCover=0.09, MossUp=0.4, MossFoot=0.0)
    # (Tuned live 2026-10-25: 0x4D4F4D read paler than the brick walls, near white where a roof is seen at a grazing
    # angle; now a darker blue-grey, rougher and drier (less specular, the photograph's polish damped), with the
    # photograph's contrast and relief lowered, which also hides the faint rows left in CH_ROOFCLAY.)
    # (Round 11b: each tile its own tone from the vertex colour (VertexTone 1): the base a touch lighter for the average
    # darkening.)
    # (Round 11c, Andy: "i still don't like the tiles on the roof. i don't feel any textures as in real life". The
    # roof photograph, its layout inpainted away, was box-projected at 3 m, its colour, contrast and relief damped: on
    # the curved tiles its axes met in bright stripes and the rest read as smooth grey plastic. Now CH_CLAYSKIN, quilted
    # from inside real tiles only (chenghuai_pbr.derive_clayskin), laid along each tile in UV0 (metres across and down
    # it, no projection seams), at full strength: the sandy grain, pits, chips and lichen, the sheen broken up by it.
    # 11m: at 0.5 / 0.4 the sky's sheen silvered the whole roof and hid the clay; fired clay is rough, 0.66 / 0.28.)
    out["Tiles"] = MAT.spec("M_Ch_Stone", MAT.merged(roof, Roughness=0.66, Specular=0.28, VertexTone=1.0, ClearCoat=0.0, MossCover=0.05,
                                                     PoreAmount=0.0), {"BaseColor": lin(0x45484A)},   # (11i: a clear coat glazed the clay like porcelain)
                            photo=("CH_CLAYSKIN", dict(colour_amount=0.85, contrast=1.0, normal=1.0, rough_influence=0.6, use_uv0=True,
                                                       block_shift=0.0)))
    out["RoofMortar"] = MAT.spec("M_Ch_Plaster", {"Roughness": 0.45, "Variation": 0.06, "GrainAmount": 0.04, "RainStreaks": 0.2},
                                 {"BaseColor": lin(0x8A877F)}, photo=("CH_LIME", dict(colour_amount=0.5, normal=0.6, rough_influence=0.3)))
    # (Tuned live 2026-10-25: darker than the tiles now, the ridge a crisp dark line along the top; as dry as they are.)
    out["Ridges"] = MAT.spec("M_Ch_Stone", MAT.merged(roof, MossCover=0.06, RainStreaks=0.1, Roughness=0.66, Specular=0.28, ClearCoat=0.0, PoreAmount=0.0), {"BaseColor": lin(0x313537)},
                             photo=("CH_BRICKRUB", dict(contrast=0.75, normal=0.6, rough_influence=0.5)))
    # ---- 石兄: the standing Taihu rock (AMuseeTaihuRock's mesh, its RockMaterial): the same photographed limestone, paler
    #      where the rain washes it, dark in its hollows and streaks, moss on its ledges.
    out["Taihu"] = MAT.spec("M_Ch_Stone", MAT.merged(rock, RainStreaks=0.4, MossCover=0.3), {"BaseColor": lin(0x828585)},   # (round 11: grey, as the rockery)
                            photo=("CH_TAIHU", dict(colour_amount=0.15, contrast=1.3, normal=1.3, rough_influence=0.5)))
    museum_finish(out)
    return out


# Round 11b audit (Andy: "make sure there's no omit of enabling some important features"): Lumen traces reflection
# rays only up to roughness 0.45 (setup_project.RAY_TRACING, kept for the Classical Hall's cost); anything rougher gets
# the radiance cache's blur and reads matt however low it was set. Every surface here meant to shine is at or under
# 0.45 now, or carries a clear coat under it (the stone, the brick, the roof's tiles).

# Round 11b (Andy: "all stones in this room looks much worse than other rooms"). The Rotunda's and the Salon's stone
# (materials.py: M_Marble_Wall, M_Travertine_Ashlar, M_Travertine_Polished) is dressed and kept: the photograph's
# contrast 0.7-0.85, a drift of 0.03-0.06, block tones 0.03-0.06, joints a soft line (darkness 0.8-0.9), a honed
# clear coat, and no weather. This wing's had all of those doubled or tripled (contrast to 1.6, block tones to 0.2,
# joints at 0.6) under moss, rain streaks and dirt: busy and grimy beside them. Every dressed stone and brick here is
# finished to the museum's standard; the garden's rocks keep their weather.
DRESSED = ("StoneKerb", "BlueStone", "StepStone", "Granite", "CourtPaving", "CourtPath", "FloorLarge", "FloorSmall",
           "BrickFine", "BrickHairline", "BrickPointed")
FINISH_MAX = {"PBRContrast": 0.85, "MacroVariation": 0.05, "BlockTone": 0.05, "RoughnessVariation": 0.06, "MossCover": 0.02,
              "RainStreaks": 0.03, "FootDirt": 0.04, "SplashZone": 0.05, "DustUp": 0.03, "BlockHue": 0.005}
FINISH_MIN = {"JointDarkness": 0.82, "ClearCoat": 0.3}


def museum_finish(out):
    for name in DRESSED:
        sc = out[name]["scalars"]
        for k, v in FINISH_MAX.items():
            if k in sc:
                sc[k] = min(sc[k], v)
        for k, v in FINISH_MIN.items():
            sc[k] = max(sc.get(k, 0.0), v)
        sc.setdefault("ClearCoatRoughness", 0.2)
        sc["ClearCoatRoughness"] = min(sc["ClearCoatRoughness"], 0.2)
    # Real relief (Unreal 5's Nanite tessellation, M_Ch_StoneRelief: the photograph's height displaces the surface, as
    # the scanned masonry sets do): a pore, a tooled face, a sunk joint stand in the light and cast their own shadows,
    # which a normal map only paints. A few millimetres on dressed stone, more on the coarser brick and paving.
    for name, cm in RELIEF_CM.items():
        sp = out[name]
        key = sp["textures"].get("PBRColor", "")
        if not key.startswith("PBR:"):
            continue
        sp["parent"] = "M_Ch_StoneRelief"
        sp["scalars"]["PBRReliefCm"] = cm
        sp["textures"]["PBRHeight"] = key.replace(":Color", ":Height")


RELIEF_CM = {"StepStone": 0.25, "Granite": 0.3, "StoneKerb": 0.2, "BlueStone": 0.25, "CourtPaving": 0.35, "CourtPath": 0.35,
             "BrickFine": 0.3, "BrickHairline": 0.3, "BrickPointed": 0.5}


def make_paper():
    """
    M_Ch_Paper: the windows' mulberry paper (桑皮纸 / 高丽纸). Two-sided foliage: the paper takes the sun on its outer face
    and glows on the inner (the lattice's shadow in it, as in a real paper window), a little emissive by day (MPC_Musee
    Daylight) for the sky's diffuse light through it, which Lumen doesn't carry.
    (Round 11c, Andy: "all the textures of the window papers needs to be really refined". It was one flat cream under a
    soft noise and a glassy 0.42 sheen: card, or plastic. Now the paper itself (chenghuai_textures.make_paper, 0.4 m a
    tile along each sheet in UV0): its formation's thick and thin flocs, its long bast fibres, a few specks of bark, the
    mould's laid and chain lines, its cockle. Seen by reflected light the fibres barely show; with the light through it
    they do, so the transmission and the day glow both follow the paper's thickness (T_ch_paper_t), thin places bright.
    Paper is not glazed: a dry 0.62, a low specular.)
    """
    col_t = MAT.texture_asset("ch_paper")
    trn_t = MAT.texture_asset("ch_paper_t")
    nrm_t = MAT.texture_asset("ch_paper_n")
    for t in (trn_t, nrm_t):
        if t is not None:
            t.set_editor_property("srgb", False)
    if nrm_t is not None:
        nrm_t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    if trn_t is not None:
        trn_t.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_GRAYSCALE)
    for t in (trn_t, nrm_t):
        if t is not None:
            EAL.save_loaded_asset(t)
    m = S.new_material(FOLDER, "M_Ch_Paper")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_TWO_SIDED_FOLIAGE)
    m.set_editor_property("two_sided", True)
    def node(cls, x, y, **props):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e
    uv = node(unreal.MaterialExpressionTextureCoordinate, -1500, 0, u_tiling=1.0 / 0.4, v_tiling=1.0 / 0.4)
    tc = node(unreal.MaterialExpressionTextureSampleParameter2D, -1200, -250, parameter_name="PaperColour", texture=col_t)
    tt = node(unreal.MaterialExpressionTextureSampleParameter2D, -1200, 100, parameter_name="PaperThrough", texture=trn_t,
              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_LINEAR_GRAYSCALE)
    tn = node(unreal.MaterialExpressionTextureSampleParameter2D, -1200, 450, parameter_name="PaperNormal", texture=nrm_t,
              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    for t in (tc, tt, tn):
        MEL.connect_material_expressions(uv, "", t, "UVs")
    tint_p = node(unreal.MaterialExpressionVectorParameter, -1000, -400, parameter_name="PaperTint", default_value=unreal.LinearColor(0.92, 0.9, 0.86, 1.0))
    col = S.multiply(m, tc, tint_p, -800, -250, a_out="RGB", b_out="RGB")
    MEL.connect_material_property(col, "", unreal.MaterialProperty.MP_BASE_COLOR)
    # the relief: the normal map toward flat by NormalStrength
    flat = node(unreal.MaterialExpressionConstant3Vector, -1000, 600, constant=unreal.LinearColor(0.0, 0.0, 1.0, 1.0))
    ns = S.scalar_param(m, "NormalStrength", 0.7, -1000, 700)
    ln = node(unreal.MaterialExpressionLinearInterpolate, -800, 500)
    MEL.connect_material_expressions(flat, "", ln, "A")
    MEL.connect_material_expressions(tn, "RGB", ln, "B")
    MEL.connect_material_expressions(ns, "", ln, "Alpha")
    MEL.connect_material_property(ln, "", unreal.MaterialProperty.MP_NORMAL)
    sss = S.multiply(m, S.multiply(m, S.constant3(m, lin(0xEFE7D6), -900, 250), S.scalar_param(m, "Transmission", 0.35, -900, 330), -700, 250),
                     tt, -500, 250, b_out="R")
    MEL.connect_material_property(sss, "", unreal.MaterialProperty.MP_SUBSURFACE_COLOR)
    rough = node(unreal.MaterialExpressionConstant, -500, 400, r=0.62)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    spec = node(unreal.MaterialExpressionConstant, -500, 450, r=0.35)
    MEL.connect_material_property(spec, "", unreal.MaterialProperty.MP_SPECULAR)
    mpc = unreal.load_asset(f"{P.MATERIALS}/MPC_Musee")
    base = S.constant3(m, lin(0xCBBFA5), -900, 700)
    glow = S.multiply(m, S.multiply(m, S.multiply(m, base, S.scalar_param(m, "Glow", 45.0, -900, 800), -700, 750), tt, -550, 750, b_out="R"),
                      S.daylight_factor(m, mpc, 0.0, -700, 850), -350, 750)
    MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def make_plaque():
    """
    M_Ch_Plaque: the plaques and couplet boards (round 11b): black lacquer with carved, gilded characters. The atlas's
    colour; its normal map (chenghuai_textures.plaques_normal) raises every gilt stroke with bevelled sides; the gilt
    (the atlas's saturated gold, (r - b) / r over 0.45) is metal, bright and fairly smooth, the lacquer a satin.
    """
    col = MAT.texture_asset("ch_plaques")
    nrm = MAT.texture_asset("ch_plaques_n")
    if col is None or nrm is None:
        warn("M_Ch_Plaque: atlas missing (run chenghuai_textures.py plaques)")
        return None
    nrm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    nrm.set_editor_property("srgb", False)
    EAL.save_loaded_asset(nrm)
    m = S.new_material(FOLDER, "M_Ch_Plaque")
    X = unreal.MaterialExpression
    def node(cls, x, y, **props):
        e = MEL.create_material_expression(m, cls, x, y)
        for k, v in props.items():
            e.set_editor_property(k, v)
        return e
    tc = node(unreal.MaterialExpressionTextureSampleParameter2D, -1200, -200, parameter_name="PlaqueTexture", texture=col)
    tn = node(unreal.MaterialExpressionTextureSampleParameter2D, -700, 400, parameter_name="PlaqueNormal", texture=nrm,
              sampler_type=unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    # The gold mask: (r - b) / max(r, 0.02), less 0.45, times 4, saturated.
    sub = node(unreal.MaterialExpressionSubtract, -950, 0)
    MEL.connect_material_expressions(tc, "R", sub, "A")
    MEL.connect_material_expressions(tc, "B", sub, "B")
    mx = node(unreal.MaterialExpressionMax, -950, 100, const_b=0.02)
    MEL.connect_material_expressions(tc, "R", mx, "A")
    div = node(unreal.MaterialExpressionDivide, -800, 50)
    MEL.connect_material_expressions(sub, "", div, "A")
    MEL.connect_material_expressions(mx, "", div, "B")
    off = node(unreal.MaterialExpressionSubtract, -650, 50, const_b=0.45)
    MEL.connect_material_expressions(div, "", off, "A")
    mul = node(unreal.MaterialExpressionMultiply, -500, 50, const_b=4.0)
    MEL.connect_material_expressions(off, "", mul, "A")
    mask = node(unreal.MaterialExpressionSaturate, -380, 50)
    MEL.connect_material_expressions(mul, "", mask, "")
    # Gold's base colour is its reflectance: the atlas's gilt brightened toward leaf gold.
    gold = node(unreal.MaterialExpressionConstant3Vector, -650, -350, constant=unreal.LinearColor(1.0, 0.76, 0.36, 1.0))
    lerp_c = node(unreal.MaterialExpressionLinearInterpolate, -250, -200)
    MEL.connect_material_expressions(tc, "RGB", lerp_c, "A")
    MEL.connect_material_expressions(gold, "", lerp_c, "B")
    MEL.connect_material_expressions(mask, "", lerp_c, "Alpha")
    MEL.connect_material_property(lerp_c, "", unreal.MaterialProperty.MP_BASE_COLOR)
    MEL.connect_material_property(mask, "", unreal.MaterialProperty.MP_METALLIC)
    lerp_r = node(unreal.MaterialExpressionLinearInterpolate, -250, 150, const_a=0.38, const_b=0.24)
    MEL.connect_material_expressions(mask, "", lerp_r, "Alpha")
    MEL.connect_material_property(lerp_r, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.connect_material_property(tn, "RGB", unreal.MaterialProperty.MP_NORMAL)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def make_engraved():
    """
    M_Ch_Engraved: the inscribed bluestones (书条石, 阴刻) from their atlas (chenghuai_textures.make_shutiao): its colour,
    and its normal map, which carries the V-cut strokes, so the light models each groove's walls (round 11: the
    M_Ch_Stone image it had has no relief, and the strokes read as print). Honed stone: roughness 0.55, the grooves'
    dust rougher.
    """
    col = MAT.texture_asset("ch_shutiao")
    nrm = MAT.texture_asset("ch_shutiao_n")
    if col is None or nrm is None:
        warn("M_Ch_Engraved: atlas missing (run chenghuai_textures.py shutiao)")
        return None
    nrm.set_editor_property("compression_settings", unreal.TextureCompressionSettings.TC_NORMALMAP)
    nrm.set_editor_property("srgb", False)
    EAL.save_loaded_asset(nrm)
    m = S.new_material(FOLDER, "M_Ch_Engraved")
    tc = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, -100)
    tc.set_editor_property("parameter_name", "Texture")
    tc.set_editor_property("texture", col)
    MEL.connect_material_property(tc, "RGB", unreal.MaterialProperty.MP_BASE_COLOR)
    tn = MEL.create_material_expression(m, unreal.MaterialExpressionTextureSampleParameter2D, -700, 250)
    tn.set_editor_property("parameter_name", "Normal")
    tn.set_editor_property("sampler_type", unreal.MaterialSamplerType.SAMPLERTYPE_NORMAL)
    tn.set_editor_property("texture", nrm)
    MEL.connect_material_property(tn, "RGB", unreal.MaterialProperty.MP_NORMAL)
    rough = S.scalar_param(m, "Roughness", 0.55, -400, 100)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def make_lamp():
    """M_Ch_Lamp: the cases' lamp strips seen through their baffles, warm (about 3000 K), a soft diffuser's luminance."""
    m = S.new_material(FOLDER, "M_Ch_Lamp")
    m.set_editor_property("shading_model", unreal.MaterialShadingModel.MSM_UNLIT)
    glow = S.multiply(m, S.constant3(m, unreal.LinearColor(1.0, 0.72, 0.46, 1), -600, 0), S.scalar_param(m, "Luminance", 900.0, -600, 200), -300, 0)
    MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def make_lantern():
    """M_Ch_Lantern: a paper lantern's mulberry paper (纱灯), lit from within after dusk (glow × (1 − Daylight)^6): the
    paper's own warm cream by day, its lamp's 2500 K through it at night, brighter at the panel's middle than at its
    frame (the lamp is a small source a hand's breadth away), never a flat white disc."""
    m = S.new_material(FOLDER, "M_Ch_Lantern")
    m.set_editor_property("two_sided", True)
    paper = S.constant3(m, lin(0xE6DCC4), -700, -200)
    MEL.connect_material_property(paper, "", unreal.MaterialProperty.MP_BASE_COLOR)
    rough = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, 100)
    rough.set_editor_property("r", 0.8)
    MEL.connect_material_property(rough, "", unreal.MaterialProperty.MP_ROUGHNESS)
    mpc = unreal.load_asset(f"{P.MATERIALS}/MPC_Musee")
    d = MEL.create_material_expression(m, unreal.MaterialExpressionCollectionParameter, -900, 400)
    d.set_editor_property("collection", mpc)
    d.set_editor_property("parameter_name", "Daylight")
    inv = MEL.create_material_expression(m, unreal.MaterialExpressionOneMinus, -700, 400)
    MEL.connect_material_expressions(d, "", inv, "")
    sat = MEL.create_material_expression(m, unreal.MaterialExpressionSaturate, -550, 400)
    MEL.connect_material_expressions(inv, "", sat, "")
    pw = MEL.create_material_expression(m, unreal.MaterialExpressionPower, -420, 400)
    MEL.connect_material_expressions(sat, "", pw, "Base")
    e = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -560, 520)
    e.set_editor_property("r", 6.0)
    MEL.connect_material_expressions(e, "", pw, "Exp")
    # (11s: a lantern that burns by day too, inside the hall: its paper's vertex red 0; the glow is max(night, 1 − red).)
    vc = MEL.create_material_expression(m, unreal.MaterialExpressionVertexColor, -700, 560)
    day = MEL.create_material_expression(m, unreal.MaterialExpressionOneMinus, -560, 600)
    MEL.connect_material_expressions(vc, "R", day, "")
    lit = MEL.create_material_expression(m, unreal.MaterialExpressionMax, -320, 480)
    MEL.connect_material_expressions(pw, "", lit, "A")
    MEL.connect_material_expressions(day, "", lit, "B")
    pw = lit
    # The panel's falloff from its middle: 1 - |2·frac(z / H) - 1|^2 along the world height would need the lantern's
    # size; a soft noise in the paper's fibres (5 mm) and its warm 2500 K colour do most of it.
    fib = MEL.create_material_expression(m, unreal.MaterialExpressionNoise, -900, 650)
    try:
        fib.set_editor_property("scale", 2.0)
        fib.set_editor_property("levels", 2)
        fib.set_editor_property("output_min", 0.8)
        fib.set_editor_property("output_max", 1.0)
    except Exception:  # noqa: BLE001
        pass
    wp = MEL.create_material_expression(m, unreal.MaterialExpressionWorldPosition, -1100, 650)
    MEL.connect_material_expressions(wp, "", fib, "Position")
    glow = S.multiply(m, S.multiply(m, S.constant3(m, unreal.LinearColor(1.0, 0.56, 0.27, 1), -700, 200),
                                    S.scalar_param(m, "Luminance", 260.0, -700, 280), -450, 200), pw, -250, 300)
    glow = S.multiply(m, glow, fib, -150, 400)
    MEL.connect_material_property(glow, "", unreal.MaterialProperty.MP_EMISSIVE_COLOR)
    MEL.recompile_material(m)
    EAL.save_loaded_asset(m)
    return m


def make_pond():
    """MI_Ch_Pond: a Suzhou garden pond (the museum's M_Water, Single Layer Water): still (the faintest ripple under the
    leaves), jade to olive-brown with the algae and silt of an old pond, its bed gone by 30 cm, so it reads as a body
    of green water that holds the reflections of the walls and trees rather than a blue mirror of the sky."""
    parent = unreal.load_asset(f"{P.MATERIALS}/M_Water")
    if parent is None:
        warn("M_Water missing: the pond keeps the museum's garden water")
        return None
    path = f"{FOLDER}/MI_Ch_Pond"
    mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
        "MI_Ch_Pond", FOLDER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
    MEL.set_material_instance_parent(mi, parent)
    # (Round 11: it read black and flat; more of the red and blue taken out and ten times the green silt in suspension,
    # so the water itself has a jade body under the reflections.)
    MEL.set_material_instance_vector_parameter_value(mi, "Absorption", unreal.LinearColor(0.25, 0.08, 0.15, 1))
    MEL.set_material_instance_vector_parameter_value(mi, "Scattering", unreal.LinearColor(0.06, 0.1, 0.07, 1))
    MEL.set_material_instance_scalar_parameter_value(mi, "Ripple", 0.025)
    MEL.set_material_instance_scalar_parameter_value(mi, "Roughness", 0.045)
    MEL.set_material_instance_scalar_parameter_value(mi, "ColorScaleBehindWater", 0.7)
    MEL.update_material_instance(mi)
    EAL.save_loaded_asset(mi)
    return mi


def make_case_glass():
    """
    M_Ch_CaseGlass: the cases' anti-reflective low-iron laminated glass (Hang board). The museum's M_Glass (Thin
    Translucent, translucent velocity) showed a milky haze and a bright smear in these small lit cases (a diagnostic run
    with translucency off cleared both), so the cases get plain surface-lit translucency: a clear pane with an AR
    coating's faint reflection (F0 about 0.005), a trace of the laminate's green in what passes, and no velocity.
    """
    m = S.new_material(FOLDER, "M_Ch_CaseGlass")
    m.set_editor_property("blend_mode", unreal.BlendMode.BLEND_TRANSLUCENT)
    m.set_editor_property("two_sided", True)
    for prop, value in (("translucency_lighting_mode", unreal.TranslucencyLightingMode.TLM_SURFACE_PER_PIXEL_LIGHTING),
                        ("output_translucent_velocity", False)):
        try:
            m.set_editor_property(prop, value)
        except Exception as e:  # noqa: BLE001
            warn(f"M_Ch_CaseGlass: {prop} not set ({e})")
    MEL.connect_material_property(S.constant3(m, unreal.LinearColor(0.01, 0.012, 0.011, 1), -500, -100), "", unreal.MaterialProperty.MP_BASE_COLOR)
    for prop, value, y in ((unreal.MaterialProperty.MP_OPACITY, 0.035, 0), (unreal.MaterialProperty.MP_ROUGHNESS, 0.03, 100),
                           (unreal.MaterialProperty.MP_SPECULAR, 0.04, 200), (unreal.MaterialProperty.MP_METALLIC, 0.0, 300)):
        c = MEL.create_material_expression(m, unreal.MaterialExpressionConstant, -400, y)
        c.set_editor_property("r", value)
        MEL.connect_material_property(c, "", prop)
    errs = list(MEL.recompile_material(m) or [])
    if errs:
        warn(f"M_Ch_CaseGlass: {errs}")
    EAL.save_loaded_asset(m)
    return m


def make_materials(rebuild_masters=False):
    if not EAL.does_directory_exist(FOLDER):
        EAL.make_directory(FOLDER)
    add_stats()
    if rebuild_masters or not all(EAL.does_asset_exist(f"{P.MATERIALS}/{m}") for m in CH_MASTERS):
        build_masters()
    for name in ("M_Stone", "M_StoneRelief", "M_Metal", "M_Fabric", "M_Wood", "M_Plaster") + CH_MASTERS:
        m = unreal.load_asset(f"{P.MATERIALS}/{name}")
        if m:
            MAT.PARAMS[name] = MAT.parameter_names(m)
    textures = {t: MAT.texture_asset(t) for t in ("ch_suhua", "ch_plaques")}
    for t in textures.values():
        if t:
            t.set_editor_property("srgb", True)
            EAL.save_loaded_asset(t)
    made = []
    for part, s in specs().items():
        parent = unreal.load_asset(f"{P.MATERIALS}/{s['parent']}")
        if parent is None:
            warn(f"{part}: parent {s['parent']} missing")
            continue
        if MAT.material_instance(f"MI_Ch_{part}", FOLDER, parent, s, textures):
            made.append(part)
    if make_pond():
        made.append("MI_Ch_Pond")
    # The paper, the glass (the museum's clear low-iron glass), the cases' lamps, the guard (never drawn).
    paper = make_paper()
    for name, parent in (("MI_Ch_Paper", paper), ("MI_Ch_Glass", make_case_glass()),
                         ("MI_Ch_CaseLamp", make_lamp()), ("MI_Ch_LanternSilk", make_lantern()),
                         ("MI_Ch_Engraved", make_engraved()), ("MI_Ch_Plaques", make_plaque()),
                         ("MI_Ch_Guard", unreal.load_asset(f"{P.MATERIALS}/M_Plaster"))):
        path = f"{FOLDER}/{name}"
        mi = unreal.load_asset(path) if EAL.does_asset_exist(path) else unreal.AssetToolsHelpers.get_asset_tools().create_asset(
            name, FOLDER, unreal.MaterialInstanceConstant, unreal.MaterialInstanceConstantFactoryNew())
        MEL.set_material_instance_parent(mi, parent)
        if name == "MI_Ch_Plaques":
            MEL.clear_all_material_instance_parameters(mi)   # (it was an M_Ch_Stone instance: its overrides don't apply)
        MEL.update_material_instance(mi)
        EAL.save_loaded_asset(mi)
        made.append(name)
    EAL.save_directory(FOLDER, only_if_is_dirty=True, recursive=True)
    log(f"materials: {len(made)} ({', '.join(made)})" + (f"; {len(MAT.WARNINGS)} warnings" if MAT.WARNINGS else ""))


# ---------------------------------------------------------------------------------------------- the wing in the map

def tag_value(actor, prefix):
    for t in actor.tags:
        s = str(t)
        if s.startswith(prefix):
            return s[len(prefix):]
    return None


def retire(actor):
    actor.set_actor_hidden_in_game(True)
    actor.set_actor_enable_collision(False)
    actor.set_is_temporarily_hidden_in_editor(True)
    tags = [t for t in actor.tags if str(t) != "musee.building"]
    if "musee.retired" not in [str(t) for t in tags]:
        tags.append(unreal.Name("musee.retired"))
    actor.tags = tags


def retire_sculpture_hall(eas):
    """The Sculpture Hall (empty since its scans were withdrawn) gives the north door to Chenghuai: its native room goes
    from the map (its code stays), its imported pieces and its laylight's area light are hidden for good."""
    removed, hidden = 0, 0
    cls = unreal.load_class(None, "/Script/MuseeVision.SculptureHallStructure")
    for a in eas.get_all_level_actors():
        if cls and a.get_class() == cls:
            eas.destroy_actor(a)
            removed += 1
            continue
        wing = tag_value(a, "musee.wing:")
        prim = tag_value(a, "prim:") or ""
        if wing == "SculptureHall" or prim.startswith("/Museum/SculptureHall"):
            if a.get_components_by_class(unreal.LightComponent):
                eas.destroy_actor(a)   # its laylight's area light and accents
                removed += 1
            elif "musee.retired" not in [str(t) for t in a.tags] or not a.is_hidden_ed():
                retire(a)
                hidden += 1
    log(f"Sculpture Hall: {removed} actors removed, {hidden} imported pieces retired")


def place_structure(eas):
    cls = unreal.load_class(None, CLASS)
    if not cls:
        warn("no AChenghuaiStructure: build the editor module first")
        return None
    for a in eas.get_all_level_actors():
        if a.get_class() == cls:
            eas.destroy_actor(a)
    actor = eas.spawn_actor_from_class(cls, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0))
    actor.set_actor_label("Chenghuai (native)")
    actor.tags = [unreal.Name("musee.building"), unreal.Name(TAG), unreal.Name("musee.native"), unreal.Name("musee.bakeable")]
    log("placed AChenghuaiStructure")
    return actor


def keep_lawn_off(eas):
    """The grounds' grass blades stay off the site (the courts are paved, the garden has its own ground)."""
    for a in eas.get_all_level_actors():
        if a.get_class().get_name() == "MuseeLawn":
            ex = list(a.get_editor_property("exclusions"))
            box = unreal.Vector4(SITE[0] - 0.1, SITE[1] - 0.1, SITE[2] + 0.1, SITE[3] + 0.1)
            if not any(abs(e.x - box.x) < 0.01 and abs(e.y - box.y) < 0.01 for e in ex):
                ex.append(box)
                a.set_editor_property("exclusions", ex)
                log("lawn: the site excluded")


def place(eas):
    retire_sculpture_hall(eas)
    place_structure(eas)
    keep_lawn_off(eas)


def native_place(eas):
    """native.py's hook (after its ROOMS have placed AChenghuaiStructure): the Sculpture Hall's native room and lights out
    of the map (its code stays), then the works, their mounts and the plants (a run replaces the last run's)."""
    retire_sculpture_hall(eas)
    import chenghuai_works
    chenghuai_works.main(eas)


TEST_MAP = "/Game/Maps/ChenghuaiTest"


def main(argv):
    """Steps as above; `testmap` first copies the museum's map to /Game/Maps/ChenghuaiTest and the later steps act on
    that copy (for trying the wing without touching the real map; never cooked: DefaultGame.ini cooks Museum only)."""
    steps = [a for a in argv if not a.startswith("-")] or ["materials", "place"]
    les = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    eas = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    if "materials" in steps or "masters" in steps:
        make_materials(rebuild_masters="masters" in steps)
    target = P.MAP_PATH
    if "testmap" in steps:
        if EAL.does_asset_exist(TEST_MAP):
            EAL.delete_asset(TEST_MAP)
        if not EAL.duplicate_asset(P.MAP_PATH, TEST_MAP):
            warn("could not copy the map")
            return
        target = TEST_MAP
        log(f"working on {TEST_MAP}")
    elif "ontest" in steps:
        target = TEST_MAP
    if any(s in steps for s in ("place", "works")):
        les.load_level(target)
        if "place" in steps:
            place(eas)
        if "works" in steps:
            import chenghuai_works
            chenghuai_works.main(eas)
        les.save_current_level()
    log("done")


if __name__ == "__main__":
    main(sys.argv[1:])
