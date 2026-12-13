"""Import cut stock without changing shared museum materials or other wings."""
import hashlib
import json
from pathlib import Path

import sys

import unreal

sys.path.append(str(Path(__file__).resolve().parent))
import musee_paths as P
import aevum_physical

EAL = unreal.EditorAssetLibrary
MEL = unreal.MaterialEditingLibrary
ROOT = P.MATERIALS + "/Chenghuai"
SOURCE = Path(P.PROJECT_DIR) / "SourceArt" / "Aevum"
FAMILIES = {"StepStone", "StoneKerb", "BlueStone", "Granite", "BankStone", "FloorLarge", "FloorSmall", "GardenTile", "RedPost", "NanmuPost", "Huali"}


def active(name):
    return name in FAMILIES and (SOURCE / name / (name+".chuv")).is_file()


def load_tex(folder, path, family, kind, tools):
    name = "T_Ch_" + family + "_" + kind
    src = folder / (family + "_" + kind + ".png")
    ident = path + "/" + name
    existing = unreal.load_asset(ident) if EAL.does_asset_exist(ident) else None
    digest = hashlib.sha256(src.read_bytes()).hexdigest()
    if existing and EAL.get_metadata_tag(existing, "AevumHash") == digest:
        return existing
    task = unreal.AssetImportTask()
    task.filename = str(src)
    task.destination_path = path
    task.destination_name = name
    task.automated = True
    task.replace_existing = True
    task.save = False
    tools.import_asset_tasks([task])
    t = unreal.load_asset(ident)
    if not t:
        raise RuntimeError("Import failed " + ident)
    tc = unreal.TextureCompressionSettings
    normal = kind == "Normal"
    compression = {"BaseColor": tc.TC_DEFAULT, "Normal": tc.TC_NORMALMAP,
                   "Height": tc.TC_GRAYSCALE}.get(kind, tc.TC_MASKS)
    t.set_editor_property("srgb", kind == "BaseColor")
    t.set_editor_property("compression_settings", compression)
    if normal:
        t.set_editor_property("flip_green_channel", False)
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD_NORMAL_MAP)
    else:
        t.set_editor_property("lod_group", unreal.TextureGroup.TEXTUREGROUP_WORLD)
    t.set_editor_property("address_x", unreal.TextureAddress.TA_CLAMP)
    t.set_editor_property("address_y", unreal.TextureAddress.TA_CLAMP)
    t.set_editor_property("mip_gen_settings", unreal.TextureMipGenSettings.TMGS_FROM_TEXTURE_GROUP)
    EAL.set_metadata_tag(t, "AevumHash", digest)
    if not EAL.save_loaded_asset(t, False):
        raise RuntimeError("Failed to save " + ident)
    return t


def connect_relief(sample, node, wire):
    # The height zero is local to this batch. Use the measured range in
    # centimetres and keep the fitted contact plane immobile.
    scale = node("ScalarParameter", -1560, 1320, parameter_name="CutSpan", default_value=.1)
    zero = node("ScalarParameter", -1320, 1450, parameter_name="CutOrigin", default_value=.45)
    mul = wire((sample, "R"), node("Multiply", -1260, 1170), "A")
    wire(scale, mul, "B")
    offset = wire(mul, node("Add", -1010, 1170), "A")
    wire(zero, offset, "B")
    mat = offset.get_outer()
    mat.set_editor_property("enable_tessellation", True)
    mat.set_editor_property("displacement_scaling", unreal.DisplacementScaling(magnitude=1., center=.5))
    if not unreal.MuseeBakeLibrary.connect_cut_displacement(mat, offset):
        raise RuntimeError("Missing displacement pin")


def import_stock(family, rebuild=False):
    if not active(family):
        raise RuntimeError("Missing cut " + family)
    folder = SOURCE / family
    cut = json.loads((folder / (family+".json")).read_text(encoding="utf-8-sig"))
    survey = json.loads((folder / cut["layout"]).read_text(encoding="utf-8-sig"))
    uv = (folder / cut["uv"]).read_bytes()
    if uv[:4] != b"CH01" or hashlib.sha256(uv[4:]).hexdigest() != survey["sha256"]:
        raise ValueError("UV and saw list do not agree")
    if family == "BankStone":
        shape = folder / "BankStone.chbk"
        if not shape.is_file() or hashlib.sha256(shape.read_bytes()).hexdigest() != survey.get("geometry_sha256"):
            raise ValueError("The limestone maps belong to a different bank")
    if cut["channels"] != "Aevum1":
        raise ValueError("Unsupported channel layout")
    path = ROOT + "/Aevum/" + family
    tools = unreal.AssetToolsHelpers.get_asset_tools()
    EAL.make_directory(path)
    images = {k: load_tex(folder, path, family, k, tools)
              for k in ("BaseColor", "Normal", "Optics", "Phases", "Height")}
    if "fibre" in cut or family == "Huali":
        formats = {"NanmuPost": "turned-u1", "RedPost": "turned-u1", "Huali": "sawn-u1"}
        if family not in formats or cut.get("fibre") != formats[family]:
            raise ValueError("Unsupported wood fibre frame")
        images["Fibre"] = load_tex(folder, path, family, "Fibre", tools)
    # Only this family references the new master. Preserve the existing
    # instance identity so rebaking the level is unnecessary.
    master_name = "M_Ch_Cut_" + family
    ident = path + "/" + master_name
    mat = unreal.load_asset(ident) if EAL.does_asset_exist(ident) else None
    if not mat:
        mat = tools.create_asset(master_name, path, unreal.Material, unreal.MaterialFactoryNew())
        rebuild = True
    is_wood = family in ("RedPost", "NanmuPost", "Huali")
    is_brick = family in ("FloorLarge", "FloorSmall", "GardenTile")
    version = aevum_physical.WOOD_VERSION if is_wood else aevum_physical.VERSION
    if family == "Huali":
        version = aevum_physical.WAX_VERSION
    if is_brick:
        version = aevum_physical.CERAMIC_VERSION
    if family == "BankStone":
        version = aevum_physical.KARST_VERSION
    if "Fibre" in images:
        version += "-" + cut["fibre"]
    # A stand-alone import can reuse the baked mesh. In that case the
    # normal geometry bake never marks a fresh parent for Nanite.
    nanite = unreal.MaterialUsage.MATUSAGE_NANITE
    needs_usage = not MEL.has_material_usage(mat, nanite)
    if needs_usage:
        MEL.set_base_material_usage(mat, nanite, True)
    replace_graph = rebuild or EAL.get_metadata_tag(mat, "AevumGraph") != version
    if replace_graph:
        MEL.delete_all_material_expressions(mat)
        aevum_physical.build(mat, images, displacement=connect_relief, timber=is_wood, ceramic=is_brick,
                             karst=family == "BankStone", wax=family == "Huali")
        EAL.set_metadata_tag(mat, "AevumGraph", version)
    if not MEL.has_material_usage(mat, nanite):
        raise RuntimeError("Parent cannot shade Nanite geometry " + family)
    if replace_graph or needs_usage:
        if not EAL.save_loaded_asset(mat, False):
            raise RuntimeError("Could not save graph " + family)
    mi_name = "MI_Ch_" + family
    ident = ROOT + "/" + mi_name
    mi = unreal.load_asset(ident) if EAL.does_asset_exist(ident) else None
    if not mi:
        mi = tools.create_asset(mi_name, ROOT, unreal.MaterialInstanceConstant,
                                unreal.MaterialInstanceConstantFactoryNew())
    MEL.clear_all_material_instance_parameters(mi)
    MEL.set_material_instance_parent(mi, mat)
    # In 5.8 the setter always returns false, even after a successful update.
    # Check the final bindings including the two signed displacement terms.
    for k, t in images.items():
        MEL.set_material_instance_texture_parameter_value(mi, k, t)
    offsets = {"CutSpan": cut["height_range_mm"]*.1, "CutOrigin": .5+cut["height_min_mm"]*.1}
    for k, value in offsets.items():
        MEL.set_material_instance_scalar_parameter_value(mi, k, value)
    MEL.update_material_instance(mi)
    for k, t in images.items():
        if MEL.get_material_instance_texture_parameter_value(mi, k) != t:
            raise RuntimeError("Unbound input " + k)
    for k, value in offsets.items():
        if abs(MEL.get_material_instance_scalar_parameter_value(mi, k) - value) > 1.e-6:
            raise RuntimeError("Unbound height " + k)
    if not MEL.has_material_usage(mi, nanite):
        raise RuntimeError("Cut is missing Nanite support " + mi_name)
    if not EAL.save_loaded_asset(mi, False):
        raise RuntimeError("Cannot save " + mi_name)
    unreal.log(f"[ChenghuaiStock] {family} {len(survey['parts'])} solids, {cut['pixels']} px, "
               f"relief {cut['height_range_mm']:.4f} mm")
    return mi


if __name__ == "__main__":
    # Survey the compiled design even if an earlier cut no longer fits.
    # This stage doesn't load a level or write any game assets.
    if not unreal.ChenghuaiStructure.write_cut_survey():
        raise RuntimeError("Failed to write Saved/Chenghuai.stock")
