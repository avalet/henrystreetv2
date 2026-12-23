"""Build Blender 3D environmental upgrades for Henry Street Dash:
1. Procedural overcast/cloudy Irish dusk equirectangular sky (assets/textures/dublin_cloudy_sky.jpg)
2. Iconic Dublin Luas Red Line 2-car tram (assets/models/luas_tram.glb)
3. 4 real 3D architectural Henry Street building modules with projecting pilasters,
   recessed shop bays, window sills/lintels, cornices, chimneys & Arnotts canopy
   (assets/models/facade_3d_*.glb)
"""
import os
import math
import bpy

ROOT = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash"
FACADES_DIR = os.path.join(ROOT, "assets", "facades")
MODELS_DIR = os.path.join(ROOT, "assets", "models")
TEX_DIR = os.path.join(ROOT, "assets", "textures")
os.makedirs(MODELS_DIR, exist_ok=True)
os.makedirs(TEX_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, rough=0.6, metal=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit and emit_str > 0 and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = emit_str
    return m


def add_box(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    o.data.materials.append(mat)
    return o


def add_cyl(name, loc, r, h, mat, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    bpy.ops.object.shade_smooth()
    return o


def export_glb(path):
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_materials="EXPORT",
    )
    print("Exported:", path, flush=True)


# ---------------------------------------------------------------------------
# 1. CLOUDY IRISH DUSK SKY (Blender Cycles Equirectangular Panoramic Render)
# ---------------------------------------------------------------------------
def render_cloudy_dublin_sky():
    reset_scene()
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 16
    scene.cycles.volume_step_rate = 2.0
    scene.render.resolution_x = 2048
    scene.render.resolution_y = 1024
    scene.render.image_settings.file_format = "JPEG"
    scene.render.image_settings.quality = 92

    world = bpy.data.worlds.new("DublinCloudySky")
    scene.world = world
    world.use_nodes = True
    nt = world.node_tree
    n = nt.nodes
    l = nt.links
    n.clear()

    out = n.new("ShaderNodeOutputWorld")
    bg = n.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = 1.0

    # In Cycles World shaders, TexCoord.Generated IS the ray direction (Z in [-1..+1], Z=0 at horizon!)
    tc = n.new("ShaderNodeTexCoord")
    sep = n.new("ShaderNodeSeparateXYZ")
    l.new(tc.outputs["Generated"], sep.inputs["Vector"])

    # Perspective projection onto real horizontal cloud plane at height h=1.0: uv = xy / max(0.055, Z)
    z_clamp = n.new("ShaderNodeMath")
    z_clamp.operation = "MAXIMUM"
    z_clamp.inputs[1].default_value = 0.055
    l.new(sep.outputs["Z"], z_clamp.inputs[0])

    div_x = n.new("ShaderNodeMath")
    div_x.operation = "DIVIDE"
    l.new(sep.outputs["X"], div_x.inputs[0])
    l.new(z_clamp.outputs["Value"], div_x.inputs[1])

    div_y = n.new("ShaderNodeMath")
    div_y.operation = "DIVIDE"
    l.new(sep.outputs["Y"], div_y.inputs[0])
    l.new(z_clamp.outputs["Value"], div_y.inputs[1])

    comb = n.new("ShaderNodeCombineXYZ")
    l.new(div_x.outputs["Value"], comb.inputs["X"])
    l.new(div_y.outputs["Value"], comb.inputs["Y"])
    comb.inputs["Z"].default_value = 1.0

    # Overcast moody Irish raincloud sky gradient (charcoal zenith -> cool slate -> pale misty overcast horizon)
    sky_ramp = n.new("ShaderNodeValToRGB")
    e0 = sky_ramp.color_ramp.elements[0]
    e0.position = 0.0
    e0.color = (0.14, 0.16, 0.19, 1.0)
    e1 = sky_ramp.color_ramp.elements[1]
    e1.position = 0.55
    e1.color = (0.17, 0.19, 0.23, 1.0)
    eh = sky_ramp.color_ramp.elements.new(0.03)
    eh.color = (0.34, 0.36, 0.40, 1.0)  # misty Dublin rain-haze at horizon
    el = sky_ramp.color_ramp.elements.new(0.18)
    el.color = (0.24, 0.27, 0.31, 1.0)
    l.new(sep.outputs["Z"], sky_ramp.inputs["Fac"])

    # Dense layered Irish raincloud banks (thick coverage + mid-level wisps!)
    cloud_noise = n.new("ShaderNodeTexNoise")
    cloud_noise.inputs["Scale"].default_value = 0.22
    cloud_noise.inputs["Detail"].default_value = 14.0
    cloud_noise.inputs["Roughness"].default_value = 0.68
    cloud_noise.inputs["Distortion"].default_value = 0.55
    l.new(comb.outputs["Vector"], cloud_noise.inputs["Vector"])

    # Second higher-frequency overcast deck for heavy turbulent cloud belly texture
    cloud_detail = n.new("ShaderNodeTexNoise")
    cloud_detail.inputs["Scale"].default_value = 0.55
    cloud_detail.inputs["Detail"].default_value = 10.0
    cloud_detail.inputs["Roughness"].default_value = 0.65
    l.new(comb.outputs["Vector"], cloud_detail.inputs["Vector"])

    blend_n = n.new("ShaderNodeMath")
    blend_n.operation = "MULTIPLY_ADD"
    blend_n.inputs[1].default_value = 0.35
    l.new(cloud_detail.outputs["Fac"], blend_n.inputs[0])
    l.new(cloud_noise.outputs["Fac"], blend_n.inputs[2])

    # Second displaced noise for overcast directional cloud shading
    add_off = n.new("ShaderNodeVectorMath")
    add_off.operation = "ADD"
    add_off.inputs[1].default_value = (0.16, 0.20, 0.0)
    l.new(comb.outputs["Vector"], add_off.inputs[0])

    cloud_sun = n.new("ShaderNodeTexNoise")
    cloud_sun.inputs["Scale"].default_value = 0.22
    cloud_sun.inputs["Detail"].default_value = 12.0
    cloud_sun.inputs["Roughness"].default_value = 0.65
    cloud_sun.inputs["Distortion"].default_value = 0.55
    l.new(add_off.outputs["Vector"], cloud_sun.inputs["Vector"])

    # Heavy overcast cloud coverage (~85-90% cloudy grey sky!)
    cov = n.new("ShaderNodeMapRange")
    cov.clamp = True
    cov.inputs["From Min"].default_value = 0.22
    cov.inputs["From Max"].default_value = 0.68
    l.new(blend_n.outputs["Value"], cov.inputs["Value"])

    # Self-shadow difference (cool dark raincloud bellies + pale overcast silver tops)
    diff = n.new("ShaderNodeMath")
    diff.operation = "SUBTRACT"
    l.new(cloud_noise.outputs["Fac"], diff.inputs[0])
    l.new(cloud_sun.outputs["Fac"], diff.inputs[1])

    lit_ramp = n.new("ShaderNodeValToRGB")
    lr0 = lit_ramp.color_ramp.elements[0]
    lr0.position = 0.28
    lr0.color = (0.13, 0.14, 0.17, 1.0)  # heavy dark storm raincloud belly
    lr1 = lit_ramp.color_ramp.elements[1]
    lr1.position = 0.68
    lr1.color = (0.50, 0.52, 0.56, 1.0)  # bright diffused grey overcast break
    light_map = n.new("ShaderNodeMapRange")
    light_map.clamp = True
    light_map.inputs["From Min"].default_value = -0.07
    light_map.inputs["From Max"].default_value = 0.07
    l.new(diff.outputs["Value"], light_map.inputs["Value"])
    l.new(light_map.outputs["Result"], lit_ramp.inputs["Fac"])

    # Atmospheric mist blending clouds cleanly into horizon haze (zero hard equator line!)
    z_fade = n.new("ShaderNodeMapRange")
    z_fade.clamp = True
    z_fade.inputs["From Min"].default_value = 0.015
    z_fade.inputs["From Max"].default_value = 0.14
    l.new(sep.outputs["Z"], z_fade.inputs["Value"])

    mul_cov = n.new("ShaderNodeMath")
    mul_cov.operation = "MULTIPLY"
    l.new(cov.outputs["Result"], mul_cov.inputs[0])
    l.new(z_fade.outputs["Result"], mul_cov.inputs[1])

    mix_sky = n.new("ShaderNodeMix")
    mix_sky.data_type = "RGBA"
    l.new(mul_cov.outputs["Value"], mix_sky.inputs["Factor"])
    l.new(sky_ramp.outputs["Color"], mix_sky.inputs[6])
    l.new(lit_ramp.outputs["Color"], mix_sky.inputs[7])

    l.new(mix_sky.outputs[2], bg.inputs["Color"])
    l.new(bg.outputs["Background"], out.inputs["Surface"])

    cam_d = bpy.data.cameras.new("PanoCam")
    cam_d.type = "PANO"
    cam_d.panorama_type = "EQUIRECTANGULAR"
    cam = bpy.data.objects.new("PanoCam", cam_d)
    cam.rotation_euler = (math.pi / 2, 0, 0)
    scene.collection.objects.link(cam)
    scene.camera = cam

    out_path = os.path.join(TEX_DIR, "dublin_cloudy_sky.jpg")
    scene.render.filepath = out_path
    bpy.ops.render.render(write_still=True)
    print("Rendered cloudy sky:", out_path, flush=True)


# ---------------------------------------------------------------------------
# 2. DUBLIN LUAS RED LINE TRAM (sleek silver/white + purple/lime livery!)
#    Oriented along X axis (front nose at -X so it drives from +X to -X!)
# ---------------------------------------------------------------------------
def build_luas_tram():
    reset_scene()
    m_silver = make_mat("LuasSilver", (0.76, 0.79, 0.84), rough=0.22, metal=0.65)
    m_purple = make_mat("LuasPurple", (0.28, 0.10, 0.44), rough=0.28, metal=0.20)
    m_lime = make_mat("LuasLime", (0.58, 0.82, 0.16), rough=0.35, emit=(0.35, 0.58, 0.10), emit_str=0.22)
    m_dark = make_mat("LuasBogie", (0.06, 0.07, 0.08), rough=0.58, metal=0.55)
    m_glass = make_mat("LuasWindow", (0.04, 0.06, 0.10), rough=0.05, metal=0.82)
    m_interior = make_mat("LuasWarmInside", (0.95, 0.82, 0.55), rough=0.2, emit=(0.95, 0.80, 0.50), emit_str=0.72)
    m_head = make_mat("LuasHeadlight", (1.0, 0.96, 0.86), rough=0.1, emit=(1.0, 0.95, 0.80), emit_str=3.5)
    m_tail = make_mat("LuasTaillight", (1.0, 0.08, 0.06), rough=0.1, emit=(1.0, 0.08, 0.05), emit_str=2.6)
    m_led = make_mat("LuasAmberBoard", (1.0, 0.62, 0.08), rough=0.1, emit=(1.0, 0.58, 0.06), emit_str=1.9)

    # 2 articulated Citadis carriages along X (total length ~21m, width 2.4m, height 3.35m)
    for car_i, cx in enumerate((-5.3, 5.3)):
        # Main sleek carriage shell
        add_box(f"CarBody_{car_i}", (cx, 0, 1.78), (9.8, 2.38, 2.85), m_silver, bevel=0.14)
        # Undercarriage / skirt
        add_box(f"Skirt_{car_i}", (cx, 0, 0.32), (9.6, 2.26, 0.42), m_dark, bevel=0.04)
        # Iconic Luas purple lower body band
        add_box(f"PurpleBand_{car_i}", (cx, 0, 0.88), (9.84, 2.41, 0.68), m_purple, bevel=0.02)
        # Crisp lime-green accent stripe
        add_box(f"LimeStripe_{car_i}", (cx, 0, 1.25), (9.86, 2.42, 0.09), m_lime)
        # Roof equipment shroud
        add_box(f"RoofPod_{car_i}", (cx, 0, 3.30), (8.6, 1.85, 0.28), m_silver, bevel=0.06)

        # Warm lit passenger windows & sliding doors along both sides (+Y and -Y) — cleanly offset to prevent z-fighting!
        for wx in (-3.6, -1.8, 0.0, 1.8, 3.6):
            for sy in (-1, 1):
                add_box(f"WinGlow_{car_i}_{wx}_{sy}", (cx + wx, sy * 1.18, 2.02), (1.42, 0.04, 1.18), m_interior)
                add_box(f"WinTopBar_{car_i}_{wx}_{sy}", (cx + wx, sy * 1.215, 2.63), (1.48, 0.03, 0.07), m_dark)
                add_box(f"WinBotBar_{car_i}_{wx}_{sy}", (cx + wx, sy * 1.215, 1.42), (1.48, 0.03, 0.07), m_dark)
                add_box(f"WinMullion_{car_i}_{wx}_{sy}", (cx + wx, sy * 1.215, 2.02), (0.06, 0.03, 1.18), m_dark)

        # Bogies / wheels
        for bx in (-2.8, 2.8):
            for sy in (-0.95, 0.95):
                add_cyl(f"Wheel_{car_i}_{bx}_{sy}", (cx + bx, sy, 0.30), 0.30, 0.14, m_dark, rot=(math.pi / 2, 0, 0), verts=16)

    # Articulated rubber bellows joint between carriages
    add_box("Bellows", (0.0, 0, 1.78), (1.1, 2.18, 2.70), m_dark, bevel=0.05)

    # Front nose cab at -X (leading direction!) & rear cab at +X
    for end_sign, tag in ((-1, "Front"), (1, "Rear")):
        nx = end_sign * 10.45
        add_box(f"CabNose_{tag}", (nx, 0, 1.65), (1.1, 2.28, 2.55), m_purple, rot=(0, end_sign * 0.14, 0), bevel=0.18)
        add_box(f"Windshield_{tag}", (nx + end_sign * 0.45, 0, 2.15), (0.18, 1.92, 1.18), m_glass, rot=(0, end_sign * 0.18, 0), bevel=0.03)
        add_box(f"DestBoard_{tag}", (nx + end_sign * 0.38, 0, 2.86), (0.12, 1.45, 0.24), m_led)
        light_mat = m_head if end_sign == -1 else m_tail
        for sy in (-0.76, 0.76):
            add_box(f"Light_{tag}_{sy}", (nx + end_sign * 0.56, sy, 0.92), (0.08, 0.32, 0.18), light_mat, bevel=0.02)

    # Roof pantograph arm
    add_box("PantoBase", (-3.2, 0, 3.50), (0.9, 0.9, 0.14), m_dark)
    add_box("PantoArm1", (-2.6, 0, 3.85), (1.5, 0.08, 0.08), m_dark, rot=(0, -0.45, 0))
    add_box("PantoArm2", (-2.6, 0, 4.28), (1.5, 0.08, 0.08), m_dark, rot=(0, 0.42, 0))
    add_box("PantoBar", (-3.2, 0, 4.55), (0.12, 1.65, 0.06), m_silver)

    export_glb(os.path.join(MODELS_DIR, "luas_tram.glb"))


# ---------------------------------------------------------------------------
# 3. REAL 3D ARCHITECTURAL HENRY STREET FACADE BLOCKS (22m wide x 12.6m tall)
#    Built in Blender with projecting pilasters, window sills/lintels, cornices,
#    chimneys & Arnotts overhanging canopy, mapped cleanly with our photoreal facades!
#    Front faces +Y in Blender -> -Z in glTF (rotated +/-90 deg Y in Three.js)
# ---------------------------------------------------------------------------
def build_3d_facade(key, img_file, trim_col, brick_col, has_canopy=False, roof_style="parapet"):
    reset_scene()
    W = 22.0
    H = 12.4 if roof_style == "parapet" else (12.8 if roof_style == "copper_dome" else 11.8)
    D = 8.0

    # Photoreal facade texture material (restrained emission so shop windows look crisp, never washed out!)
    m_fac = bpy.data.materials.new(f"FacMat_{key}")
    m_fac.use_nodes = True
    nt = m_fac.node_tree
    n = nt.nodes
    l = nt.links
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.74
    p = os.path.join(FACADES_DIR, img_file)
    if os.path.exists(p):
        tex = n.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(p)
        l.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
        # Gentle warm interior window emission mask (0.42 strength avoids HDR bloom whiteout)
        rgb2bw = n.new("ShaderNodeRGBToBW")
        l.new(tex.outputs["Color"], rgb2bw.inputs["Color"])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.66
        ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.94
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        l.new(rgb2bw.outputs["Val"], ramp.inputs["Fac"])
        mul = n.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        l.new(tex.outputs["Color"], mul.inputs[6])
        l.new(ramp.outputs["Color"], mul.inputs[7])
        if "Emission Color" in bsdf.inputs:
            l.new(mul.outputs[2], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = 0.42

    m_trim = make_mat(f"Trim_{key}", trim_col, rough=0.66)
    m_plinth = make_mat(f"Plinth_{key}", (0.14, 0.14, 0.16), rough=0.48, metal=0.12)
    m_mass = make_mat(f"Mass_{key}", brick_col, rough=0.84)
    m_slate = make_mat(f"Slate_{key}", (0.13, 0.15, 0.19), rough=0.62)
    m_copper = make_mat(f"Copper_{key}", (0.18, 0.36, 0.30), rough=0.38, metal=0.45)
    m_iron = make_mat(f"Iron_{key}", (0.04, 0.05, 0.06), rough=0.28, metal=0.90)
    m_glass = make_mat(f"CanopyGlass_{key}", (0.48, 0.62, 0.74), rough=0.08, metal=0.35)

    # Main photoreal facade plane facing +Y (slightly recessed so 3D reliefs cast crisp shadows)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0, 0, H / 2))
    f = bpy.context.active_object
    f.name = f"FacadePlane_{key}"
    f.scale = (W, H, 1.0)
    f.rotation_euler = (math.pi / 2, 0, 0)
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    f.data.materials.append(m_fac)

    # Solid 3D building mass behind facade (extends -Y)
    add_box(f"BuildingMass_{key}", (0, -D / 2 - 0.04, H / 2), (W, D, H), m_mass)

    # Projecting vertical pilasters (dark granite plinth at ground level prevents lamp glare!)
    pier_xs = (-10.6, -5.5, 0.0, 5.5, 10.6) if key != "georgian" else (-10.7, -0.1, 10.7)
    for px in pier_xs:
        add_box(f"PilasterUpper_{px}", (px, 0.16, 8.2), (0.48, 0.32, H - 4.3), m_trim, bevel=0.03)
        add_box(f"PilasterBase_{px}", (px, 0.18, 1.95), (0.58, 0.36, 3.9), m_plinth, bevel=0.03)

    # Ground-floor dark granite plinth kicker & horizontal architectural stringcourses
    add_box("GroundKicker", (0, 0.12, 0.32), (W, 0.24, 0.64), m_plinth, bevel=0.02)
    add_box("ShopFasciaLedge", (0, 0.26, 4.18), (W + 0.1, 0.52, 0.28), m_plinth, bevel=0.03)
    add_box("MidStringCourse", (0, 0.15, 7.45), (W, 0.30, 0.22), m_trim, bevel=0.02)
    add_box("RoofCornice", (0, 0.40, H - 0.18), (W + 0.2, 0.84, 0.46), m_trim, bevel=0.04)

    # Varied authentic Dublin rooflines for organic skyline silhouette!
    if roof_style == "mansard":
        add_box("SlateMansard", (0, -1.6, H + 0.95), (W - 0.2, 3.6, 2.1), m_slate, rot=(0.24, 0, 0), bevel=0.04)
        for dx in (-6.8, 0.0, 6.8):
            add_box(f"Dormer_{dx}", (dx, 0.05, H + 0.72), (1.3, 0.75, 1.25), m_trim, bevel=0.03)
            add_box(f"DormerCap_{dx}", (dx, 0.08, H + 1.42), (1.5, 0.9, 0.24), m_slate, bevel=0.02)
    elif roof_style == "copper_dome":
        add_box("RoofParapet", (0, 0.12, H + 0.42), (W, 0.42, 0.75), m_trim, bevel=0.03)
        add_box("ClockTurret", (0, -0.4, H + 1.45), (3.8, 2.2, 2.2), m_trim, bevel=0.05)
        add_cyl("CopperDome", (0, -0.4, H + 2.75), 1.65, 1.5, m_copper, verts=20)
        add_cyl("FinialSpire", (0, -0.4, H + 3.95), 0.06, 1.3, m_copper, verts=10)
    else:
        add_box("RoofParapet", (0, 0.12, H + 0.38), (W, 0.42, 0.68), m_trim, bevel=0.03)
        if roof_style == "pediment":
            add_box("CenterPedimentL", (-2.2, 0.25, H + 0.85), (4.6, 0.48, 0.32), m_trim, rot=(0, -0.22, 0), bevel=0.02)
            add_box("CenterPedimentR", (2.2, 0.25, H + 0.85), (4.6, 0.48, 0.32), m_trim, rot=(0, 0.22, 0), bevel=0.02)

    # Real 3D projecting upper-floor window sills, lintels & wrought-iron Dublin Juliet balconies!
    for fz in (5.05, 7.85, 10.15):
        for wx in (-8.2, -4.9, -1.7, 1.7, 4.9, 8.2):
            add_box(f"Sill_{fz}_{wx}", (wx, 0.14, fz - 0.55), (1.45, 0.28, 0.14), m_trim, bevel=0.02)
            add_box(f"Lintel_{fz}_{wx}", (wx, 0.12, fz + 0.85), (1.48, 0.24, 0.18), m_trim, bevel=0.02)
            if fz < 6.0 and key == "georgian":
                add_box(f"BalconyTop_{wx}", (wx, 0.24, fz - 0.10), (1.42, 0.05, 0.05), m_iron)
                for bx in (-0.52, -0.26, 0.0, 0.26, 0.52):
                    add_box(f"BalBar_{wx}_{bx}", (wx + bx, 0.24, fz - 0.32), (0.03, 0.03, 0.44), m_iron)

    # Rooftop Dublin brick chimneys + terracotta/stone pots
    for chx in (-7.2, 1.2, 8.0):
        add_box(f"Chimney_{chx}", (chx, -1.6, H + 1.45), (1.55, 0.88, 2.2), m_mass, bevel=0.04)
        add_box(f"ChimneyCap_{chx}", (chx, -1.6, H + 2.58), (1.72, 1.02, 0.16), m_trim, bevel=0.02)
        for pot in (-0.38, 0.0, 0.38):
            add_cyl(f"Pot_{chx}_{pot}", (chx + pot, -1.6, H + 2.86), 0.10, 0.44, m_trim, verts=10)

    # Iconic Arnotts overhanging Victorian glass-and-iron street canopy!
    if has_canopy:
        add_box("ArnottsCanopyGlass", (0, 1.15, 3.85), (W - 0.8, 2.2, 0.10), m_glass, rot=(0.06, 0, 0), bevel=0.02)
        add_box("ArnottsCanopyRail", (0, 2.25, 3.78), (W - 0.7, 0.12, 0.28), m_iron, bevel=0.02)
        for tx in (-8.5, -4.2, 0.0, 4.2, 8.5):
            add_cyl(f"TieRod_{tx}", (tx, 1.15, 4.45), 0.025, 2.5, m_iron, rot=(1.05, 0, 0), verts=8)

    export_glb(os.path.join(MODELS_DIR, f"facade_3d_{key}.glb"))


import sys
args = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
if args == ["sky"]:
    render_cloudy_dublin_sky()
elif args == ["sky_luas"]:
    render_cloudy_dublin_sky()
    build_luas_tram()
else:
    render_cloudy_dublin_sky()
    build_luas_tram()
    build_3d_facade("arnotts", "facade_arnotts.jpg", trim_col=(0.66, 0.61, 0.54), brick_col=(0.36, 0.14, 0.10), has_canopy=True, roof_style="copper_dome")
    build_3d_facade("penneys", "facade_penneys.jpg", trim_col=(0.64, 0.63, 0.61), brick_col=(0.38, 0.15, 0.12), has_canopy=False, roof_style="parapet")
    build_3d_facade("georgian", "facade_georgian.jpg", trim_col=(0.56, 0.54, 0.50), brick_col=(0.32, 0.16, 0.12), has_canopy=False, roof_style="mansard")
    build_3d_facade("stone", "facade_stone.jpg", trim_col=(0.64, 0.62, 0.58), brick_col=(0.48, 0.46, 0.42), has_canopy=False, roof_style="pediment")
print("ALL BLENDER ENV UPGRADES COMPLETE!", flush=True)
