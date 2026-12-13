"""Native UE 5.8 Substrate graph for the Aevum mineral fields.

Imported by both the coupon scene and the fitted architectural assets.
No texture contains lighting. All inputs to the two slabs are material
properties. Exposed micas are opaque, with a separate cleavage response.
"""
import unreal

VERSION = "AevumSlab01"
WOOD_VERSION = "AevumOil02"
WAX_VERSION = "AevumWax01"
CERAMIC_VERSION = "AevumJin02"
KARST_VERSION = "AevumTaihu01"
MEL = unreal.MaterialEditingLibrary
S = unreal.MaterialSamplerType


def build(mat, defaults, uv=None, normal=None, displacement=None, timber=False, ceramic=False, karst=False, wax=False):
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
    if ceramic:
        # The two interfaces are optically different. The body has
        # quartz, air voids and oil-filled pores. Its diffuse return
        # includes trapping at the oil boundary. Only the micrometre
        # film left after wiping is a separate dielectric.
        air, oil = (fractions, "G"), (fractions, "B")
        n = normal(relief, node, wire) if normal else (relief, "RGB")
        # Sub-texel transport is integrated in the cut. Applying a
        # second diffusion pass here washed out the shadowed rooms.
        body = node("SubstrateSlabBSDF", -510, -710,
                    sub_surface_type=unreal.MaterialSubSurfaceType.MSS_NONE)
        film = node("SubstrateSlabBSDF", -510, 280,
                    sub_surface_type=unreal.MaterialSubSurfaceType.MSS_SIMPLE_VOLUME)
        wire((albedo, "RGB"), body, "Diffuse Albedo")
        # Partial index matching by absorbed oil reduces the submerged
        # specular lobe. Air inclusions increase mismatch in a dry face.
        interior = wire(scale(air, .104, -1310, 366),
                        node("Add", -976, -430, const_b=.004), "A")
        wire(interior, body, "F0")
        wire(node("Constant", -906, -630, r=.54), body, "Roughness")
        wire(n, body, "Normal")
        wire(n, film, "Normal")
        wire(f0, film, "F0")
        wire((optics, "R"), film, "Roughness")
        wire(node("Constant3Vector", -940, 336,
                  constant=unreal.LinearColor(0., 0., 0., 1.)), film, "Diffuse Albedo")
        wire(node("Constant3Vector", -932, 530,
                  constant=unreal.LinearColor(.111, .073, .053, 1.)), film, "SSS MFP")
        mix = node("SubstrateVerticalLayering", -130, -120)
        wire(body, mix, "Bottom")
        wire(film, mix, "Top")
        wire(scale(oil, .0029, -1310, 690), mix, "Top Thickness")
    elif timber:
        # Tissue and ground behind a separate clear oil or wax interface.
        # The same height field is measured after levelling and polishing.
        n = normal(relief, node, wire) if normal else (relief, "RGB")
        stem = node("SubstrateSlabBSDF", -550, -700,
                    sub_surface_type=unreal.MaterialSubSurfaceType.MSS_NONE)
        binder = node("SubstrateSlabBSDF", -550, 210,
                      sub_surface_type=unreal.MaterialSubSurfaceType.MSS_SIMPLE_VOLUME)
        wire((albedo, "RGB"), stem, "Diffuse Albedo")
        # U descends the stem on both turned and sawn sides. A subsurface
        # fibre sends light across its axis. Tilt that lower frame under
        # the clear interface. A negative anisotropy makes the narrow
        # dimension of the slope distribution run along the axis.
        inner_n = n
        reflect = node("Constant", -1090, -590, r=.011)
        blur = node("Constant", -1090, -460, r=.55)
        stretch = scale((fractions, "R"), .27, -1310, 385)
        if "Fibre" in defaults:
            fibre = tex("Fibre", S.SAMPLERTYPE_MASKS, -1620)
            amount = (fibre, "B")

            def op(name, a, b, x, y):
                value = wire(a, node(name, x, y), "A")
                return wire(b, value, "B")

            def signed(channel, size, y):
                ratio = wire((fibre, channel), node("Subtract", -1530, y, const_b=128./255.), "A")
                return op("Multiply", scale(ratio, 255./size, -1340, y), amount, -1160, y)

            def varying(a, b, y):
                blend = op("LinearInterpolate", a, b, -725, y)
                return wire(amount, blend, "Alpha")

            def direction(v, x, y):
                return wire(v, node("Normalize", x, y), "")

            rise = signed("R", 508., -1650)
            twist = signed("G", 381., -1410)
            tilt = scale(rise, (1., 0., 0.), -940, -1250)
            inner_n = direction(op("Add", n, tilt, -752, -1230), -540, -1220)
            yz = op("AppendVector", twist, rise, -950, -1660)
            axis = op("AppendVector", node("Constant", -940, -1820, r=1.),
                      scale(yz, -1., -750, -1670), -520, -1740)
            wire(direction(axis, -326, -1720), stem, "Tangent")
            # These are parameters for an approximate second reflection,
            # not measured reflectances for a particular log.
            reflect = varying(reflect, node("Constant3Vector", -1100, -975,
                              constant=unreal.LinearColor(*((.040, .022, .014, 1.) if wax else (.072, .047, .022, 1.)))), -951)
            blur = varying(blur, node("Constant", -1100, -750, r=.425 if wax else .465), -795)
            stretch = varying(stretch, node("Constant", -1100, -305, r=-.755), -440)
        wire(reflect, stem, "F0")
        wire(blur, stem, "Roughness")
        wire(stretch, stem, "Anisotropy")
        wire(inner_n, stem, "Normal")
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
        # The raised wax sits on the surface. Wiped oil mostly penetrates.
        # Phases B encodes 0 to 0.24 mm. Layer thickness is in centimetres.
        wire(scale((fractions, "B"), .024 if wax else .0048, -1320, 675), mix, "Top Thickness")
    elif karst:
        # Pore filling and iron absorption have already changed the diffuse
        # spectrum. Only the translucent carbonate has a long internal path.
        silica, clay, spar = ((fractions, c) for c in ("R", "G", "B"))
        n = normal(relief, node, wire) if normal else (relief, "RGB")
        host = node("SubstrateSlabBSDF", -490, -700,
                    sub_surface_type=unreal.MaterialSubSurfaceType.MSS_DIFFUSION)
        seam = node("SubstrateSlabBSDF", -490, 280,
                    sub_surface_type=unreal.MaterialSubSurfaceType.MSS_NONE)
        for slab in (host, seam):
            wire((albedo, "RGB"), slab, "Diffuse Albedo")
            wire(f0, slab, "F0")
            wire(n, slab, "Normal")
        wire((optics, "R"), host, "Roughness")
        path = wire(scale((optics, "B"), (1.12, 1., .89), -1410, 125),
                    node("LinearInterpolate", -1010, 130), "A")
        wire(scale((optics, "B"), (1., 1., .995), -1410, 305), path, "B")
        wire(spar, path, "Alpha")
        wire(path, host, "SSS MFP")
        # Siliceous inclusions and clay-rich partings return less light
        # through the interior. Only clay contributes to bedding anisotropy.
        trace = wire(silica, node("Add", -1150, 590), "A")
        wire(clay, trace, "B")
        wire(scale(clay, .33, -980, 858), seam, "Anisotropy")
        wire(node("Constant", -951, 802, r=.73), seam, "Roughness")
        mix = node("SubstrateHorizontalMixing", -140, -110)
        wire(host, mix, "Background")
        wire(seam, mix, "Foreground")
        wire(trace, mix, "Mix")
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
