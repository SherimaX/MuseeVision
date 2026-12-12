"""Native UE 5.8 Substrate graph for the Aevum mineral fields.

Imported by both the coupon scene and the fitted architectural assets.
No texture contains lighting. All inputs to the two slabs are material
properties. Exposed micas are opaque, with a separate cleavage response.
"""
import unreal

VERSION = "AevumSlab01"
WOOD_VERSION = "AevumOil01"
MEL = unreal.MaterialEditingLibrary
S = unreal.MaterialSamplerType


def build(mat, defaults, uv=None, normal=None, displacement=None, timber=False):
    def node(name, x, y, **attrs):
        expr = MEL.create_material_expression(mat, getattr(unreal, "MaterialExpression" + name), x, y)
        if not expr:
            raise RuntimeError("Could not create " + name)
        for k, v in attrs.items():
            expr.set_editor_property(k, v)
        return expr

    def wire(src, dst, pin):
        src, out = src if isinstance(src, tuple) else (src, "")
        if not MEL.connect_material_expressions(src, out, dst, pin):
            raise RuntimeError("Missing input " + dst.get_class().get_name() + "/" + pin)
        return dst

    def tex(key, sampler, y):
        t = node("TextureSampleParameter2D", -1850, y, parameter_name=key,
                 texture=defaults[key], sampler_type=sampler)
        if uv is not None:
            wire(uv, t, "UVs")
        return t

    def scale(src, value, x, y):
        m = node("Multiply", x, y)
        wire(src, m, "A")
        if isinstance(value, tuple):
            wire(node("Constant3Vector", x-230, y+130,
                      constant=unreal.LinearColor(*value, 1.)), m, "B")
        else:
            m.set_editor_property("const_b", value)
        return m

    albedo = tex("BaseColor", S.SAMPLERTYPE_COLOR, -760)
    relief = tex("Normal", S.SAMPLERTYPE_NORMAL, -400)
    optics = tex("Optics", S.SAMPLERTYPE_MASKS, 0)
    fractions = tex("Phases", S.SAMPLERTYPE_MASKS, 410)
    # R = roughness, G = 8 * Fresnel F0, B = diffuse MFP in cm.
    f0 = scale((optics, "G"), .125, -1360, -40)
    if timber:
        # Tissue and ground behind a separate clear drying-oil interface.
        # The same height field is measured after levelling and polishing.
        n = normal(relief, node, wire) if normal else (relief, "RGB")
        stem = node("SubstrateSlabBSDF", -550, -700,
                    sub_surface_type=unreal.MaterialSubSurfaceType.MSS_NONE)
        binder = node("SubstrateSlabBSDF", -550, 210,
                      sub_surface_type=unreal.MaterialSubSurfaceType.MSS_SIMPLE_VOLUME)
        wire((albedo, "RGB"), stem, "Diffuse Albedo")
        wire(node("Constant", -970, -590, r=.011), stem, "F0")
        wire(node("Constant", -970, -460, r=.55), stem, "Roughness")
        wire(scale((fractions, "R"), .27, -1270, 385), stem, "Anisotropy")
        wire(n, stem, "Normal")
        wire(n, binder, "Normal")
        wire(f0, binder, "F0")
        wire(node("Constant3Vector", -980, 390,
                  constant=unreal.LinearColor(0., 0., 0., 1.)), binder, "Diffuse Albedo")
        wire((optics, "R"), binder, "Roughness")
        wire(node("Constant3Vector", -990, 610,
                  constant=unreal.LinearColor(.111, .073, .053, 1.)), binder, "SSS MFP")
        mix = node("SubstrateVerticalLayering", -175, -85)
        wire(stem, mix, "Bottom")
        wire(binder, mix, "Top")
        # The clear, upper portion of the film is about one fifth of the
        # total load. Thickness is in cm, not mm.
        wire(scale((fractions, "B"), .0048, -1320, 675), mix, "Top Thickness")
    else:
        quartz, flake, potash = ((fractions, ch) for ch in ("R", "G", "B"))
        # Shorter transport at blue wavelengths. Quartz is less selective.
        white = scale((optics, "B"), (1.0, 1.0, .982), -1300, 430)
        warm = scale((optics, "B"), (1.26, 1.0, .77), -1300, 190)
        path = wire(warm, node("LinearInterpolate", -930, 210), "A")
        wire(white, path, "B")
        wire(quartz, path, "Alpha")
        # Feldspar cleavage and mica flakes have different microfacet distributions.
        axis = scale(potash, .12, -1010, 630)
        matrix = node("SubstrateSlabBSDF", -550, -700,
                      sub_surface_type=unreal.MaterialSubSurfaceType.MSS_DIFFUSION)
        plate = node("SubstrateSlabBSDF", -550, 300,
                     sub_surface_type=unreal.MaterialSubSurfaceType.MSS_NONE)
        n = normal(relief, node, wire) if normal else (relief, "RGB")
        for slab in (matrix, plate):
            wire((albedo, "RGB"), slab, "Diffuse Albedo")
            wire(n, slab, "Normal")
            wire(f0, slab, "F0")
        wire((optics, "R"), matrix, "Roughness")
        wire(axis, matrix, "Anisotropy")
        wire(path, matrix, "SSS MFP")
        wire(scale((optics, "R"), .81, -870, 890), plate, "Roughness")
        wire(node("Constant", -875, 1010, r=.34), plate, "Anisotropy")
        mix = node("SubstrateHorizontalMixing", -200, -150)
        wire(matrix, mix, "Background")
        wire(plate, mix, "Foreground")
        wire(flake, mix, "Mix")
    mat.set_editor_property("use_material_attributes", False)
    if not MEL.connect_material_property(mix, "", unreal.MaterialProperty.MP_FRONT_MATERIAL):
        raise RuntimeError("Could not connect Front Material. Check Substrate settings.")
    if displacement:
        displacement(tex("Height", S.SAMPLERTYPE_LINEAR_GRAYSCALE, 1170), node, wire)
    result = list(MEL.recompile_material(mat) or [])
    if result:
        raise RuntimeError("Substrate failed to compile " + str(result))
    return mat
