import os
import math
import bpy

OUT_DIR = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash\assets\models"
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, base_color, roughness=0.5, metallic=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and emission_strength > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = emission_strength
        elif "Emission" in bsdf.inputs:
            bsdf.inputs["Emission"].default_value = (*emission, 1.0)
    return mat


def add_box(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if bevel > 0:
        mod = obj.modifiers.new(name="Bevel", type="BEVEL")
        mod.width = bevel
        mod.segments = 2
        bpy.ops.object.modifier_apply(modifier=mod.name)
    obj.data.materials.append(mat)
    return obj


def add_cyl(name, loc, radius, depth, mat, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=radius, depth=depth, location=loc, rotation=rot)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def add_cone(name, loc, r1, r2, depth, mat, verts=20):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    obj.data.materials.append(mat)
    return obj


def export_glb(filename):
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_materials="EXPORT",
    )
    print(f"Exported: {path}")


# 1. ARNOTTS NEOCLASSICAL STONE BUILDING (Front faces +Y in Blender -> faces street in Three.js)
def build_arnotts():
    reset_scene()
    stone = make_mat("Limestone", (0.76, 0.72, 0.64), roughness=0.62)
    stone_trim = make_mat("LimestoneTrim", (0.86, 0.82, 0.74), roughness=0.52)
    green_fascia = make_mat("ArnottsGreen", (0.04, 0.24, 0.12), roughness=0.35, metallic=0.15)
    gold_trim = make_mat("BrassGold", (0.88, 0.68, 0.22), roughness=0.25, metallic=0.85, emission=(0.95, 0.75, 0.25), emission_strength=0.6)
    warm_window = make_mat("ShopWindowGlow", (0.98, 0.85, 0.55), roughness=0.1, metallic=0.1, emission=(1.0, 0.82, 0.45), emission_strength=2.2)
    dark_glass = make_mat("UpperGlass", (0.08, 0.12, 0.18), roughness=0.08, metallic=0.6)
    warm_upper = make_mat("WarmUpperGlass", (0.95, 0.76, 0.42), roughness=0.12, emission=(0.95, 0.72, 0.32), emission_strength=1.4)

    # Main 3-story body (width X=10, depth Y=6, height Z=11)
    add_box("MainBody", (0, 0, 5.5), (10.0, 6.0, 11.0), stone, bevel=0.06)
    # Classical cornice & parapet
    add_box("Cornice", (0, 0.25, 10.6), (10.3, 6.5, 0.65), stone_trim, bevel=0.05)
    add_box("MidLedge", (0, 0.2, 4.4), (10.2, 6.4, 0.35), stone_trim, bevel=0.04)

    # Neoclassical pilasters along front (+Y = 3.0)
    for x in (-4.4, -1.5, 1.5, 4.4):
        add_box(f"Pilaster_{x}", (x, 3.1, 7.2), (0.55, 0.35, 6.0), stone_trim, bevel=0.03)
        add_box(f"ColumnBase_{x}", (x, 3.12, 2.0), (0.65, 0.4, 4.0), stone_trim, bevel=0.03)

    # Glowing recessed ground-floor display bays
    for x in (-2.95, 0.0, 2.95):
        add_box(f"ShopWindow_{x}", (x, 2.96, 1.85), (2.25, 0.2, 3.1), warm_window)

    # Iconic Arnotts deep-green fascia + brass gold trim
    add_box("Fascia", (0, 3.22, 3.85), (9.8, 0.38, 0.92), green_fascia, bevel=0.03)
    add_box("GoldBarTop", (0, 3.43, 4.26), (9.6, 0.08, 0.09), gold_trim)
    add_box("GoldBarBot", (0, 3.43, 3.44), (9.6, 0.08, 0.09), gold_trim)

    # Upper Georgian sash windows (2 floors x 3 bays)
    for z_idx, z in enumerate((6.2, 8.8)):
        for x_idx, x in enumerate((-2.95, 0.0, 2.95)):
            wmat = warm_upper if (z_idx + x_idx) % 2 == 0 else dark_glass
            add_box(f"Win_{z_idx}_{x_idx}", (x, 3.02, z), (1.35, 0.14, 1.75), wmat)
            add_box(f"Sill_{z_idx}_{x_idx}", (x, 3.14, z - 0.92), (1.55, 0.28, 0.16), stone_trim, bevel=0.02)

    export_glb("arnotts_block.glb")


# 2. PENNEYS / GEORGIAN DUBLIN BRICK BUILDING
def build_penneys():
    reset_scene()
    brick = make_mat("DublinBrick", (0.42, 0.14, 0.10), roughness=0.72)
    limestone = make_mat("StoneTrim", (0.82, 0.80, 0.76), roughness=0.55)
    penneys_blue = make_mat("PenneysBlue", (0.01, 0.42, 0.76), roughness=0.25, metallic=0.1, emission=(0.04, 0.52, 0.92), emission_strength=0.95)
    neon_white = make_mat("NeonWhite", (0.95, 0.98, 1.0), roughness=0.1, emission=(0.9, 0.96, 1.0), emission_strength=2.5)
    shop_glow = make_mat("BrightRetailGlow", (0.95, 0.95, 1.0), roughness=0.1, emission=(0.88, 0.94, 1.0), emission_strength=2.1)
    dark_glass = make_mat("DarkGlass", (0.07, 0.10, 0.16), roughness=0.08, metallic=0.6)
    warm_glass = make_mat("WarmGlass", (0.96, 0.75, 0.40), roughness=0.12, emission=(0.95, 0.72, 0.35), emission_strength=1.2)

    add_box("BrickBody", (0, 0, 5.2), (10.0, 6.0, 10.4), brick, bevel=0.05)
    add_box("RoofCornice", (0, 0.2, 10.2), (10.2, 6.4, 0.55), limestone, bevel=0.04)

    # Modern glass storefront base
    add_box("GroundStone", (0, 0.05, 1.9), (10.05, 6.1, 3.8), limestone)
    for x in (-3.1, 0.0, 3.1):
        add_box(f"RetailWin_{x}", (x, 3.06, 1.7), (2.5, 0.16, 2.9), shop_glow)

    # Iconic Penneys glowing cobalt-blue fascia + crisp white light strip
    add_box("PenneysFascia", (0, 3.24, 3.72), (9.9, 0.42, 0.95), penneys_blue, bevel=0.03)
    add_box("PenneysLightStrip", (0, 3.47, 3.72), (7.2, 0.06, 0.22), neon_white)

    # Georgian brick upper windows with stone lintels & sills
    for z_idx, z in enumerate((5.9, 8.3)):
        for x_idx, x in enumerate((-3.2, -1.05, 1.05, 3.2)):
            wmat = warm_glass if (z_idx + x_idx) % 3 == 0 else dark_glass
            add_box(f"GWin_{z_idx}_{x_idx}", (x, 3.02, z), (1.15, 0.12, 1.65), wmat)
            add_box(f"GSill_{z_idx}_{x_idx}", (x, 3.12, z - 0.88), (1.32, 0.24, 0.15), limestone)
            add_box(f"GLintel_{z_idx}_{x_idx}", (x, 3.12, z + 0.88), (1.32, 0.22, 0.18), limestone)

    export_glb("penneys_block.glb")


# 3. DUBLIN VICTORIAN CAST-IRON STREETLAMP (sculpted ribs, finial, & fluted pedestal)
def build_lamp():
    reset_scene()
    iron = make_mat("CastIron", (0.05, 0.07, 0.08), roughness=0.32, metallic=0.88)
    gold = make_mat("LampGold", (0.86, 0.68, 0.22), roughness=0.28, metallic=0.90)
    lantern = make_mat("WarmLantern", (1.0, 0.84, 0.45), roughness=0.1, emission=(1.0, 0.82, 0.40), emission_strength=2.4)

    add_cyl("BasePlinth", (0, 0, 0.14), 0.26, 0.28, iron, verts=14)
    add_cyl("BasePedestal", (0, 0, 0.62), 0.19, 0.82, iron, verts=14)
    add_cyl("BaseRing", (0, 0, 1.06), 0.15, 0.10, gold, verts=14)
    add_cyl("Pole", (0, 0, 2.75), 0.082, 3.4, iron, verts=12)
    add_cyl("Collar", (0, 0, 4.50), 0.18, 0.16, iron, verts=12)
    add_box("CrossBar", (0, 0, 4.42), (0.68, 0.05, 0.05), iron)
    add_cone("LanternGlass", (0, 0, 4.92), 0.15, 0.25, 0.56, lantern, verts=6)
    for r_i in range(6):
        ang = r_i * math.tau / 6
        add_box(f"Rib_{r_i}", (math.cos(ang) * 0.21, math.sin(ang) * 0.21, 4.92), (0.024, 0.024, 0.58), iron, rot=(0, 0, ang))
    add_cone("LanternCap", (0, 0, 5.32), 0.29, 0.03, 0.24, iron, verts=6)
    add_cyl("FinialSpike", (0, 0, 5.52), 0.022, 0.22, gold, verts=8)

    export_glb("dublin_lamp.glb")


# 4. THE SPIRE OF DUBLIN
def build_spire():
    reset_scene()
    steel = make_mat("BrushedSteel", (0.84, 0.87, 0.90), roughness=0.16, metallic=0.96)
    beacon = make_mat("RedBeacon", (1.0, 0.08, 0.08), roughness=0.1, emission=(1.0, 0.08, 0.08), emission_strength=12.0)

    add_cone("SpireNeedle", (0, 0, 32.0), 1.4, 0.08, 64.0, steel, verts=24)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(0, 0, 64.1))
    tip = bpy.context.active_object
    tip.data.materials.append(beacon)

    export_glb("spire.glb")


# 5. DUBLIN SEAGULL (Sculpted 3D dive-bomber)
def build_seagull():
    reset_scene()
    white = make_mat("SeagullWhite", (0.95, 0.96, 0.98), roughness=0.45)
    grey = make_mat("WingGrey", (0.42, 0.46, 0.52), roughness=0.5)
    beak = make_mat("BeakOrange", (0.95, 0.55, 0.05), roughness=0.35)
    eye = make_mat("EyeDark", (0.04, 0.04, 0.05), roughness=0.1)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.32, location=(0, 0, 0))
    body = bpy.context.active_object
    body.scale = (0.8, 1.55, 0.72)
    bpy.ops.object.transform_apply(scale=True)
    body.data.materials.append(white)

    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.22, location=(0, 0.48, 0.14))
    head = bpy.context.active_object
    head.data.materials.append(white)

    add_cone("Beak", (0, 0.75, 0.11), 0.09, 0.01, 0.28, beak, verts=10)
    bpy.context.active_object.rotation_euler = (-math.pi / 2, 0, 0)

    # Spread wings
    add_box("LeftWing", (-0.82, 0.05, 0.14), (1.35, 0.42, 0.07), white, rot=(0.08, -0.18, 0.12), bevel=0.02)
    add_box("RightWing", (0.82, 0.05, 0.14), (1.35, 0.42, 0.07), white, rot=(0.08, 0.18, -0.12), bevel=0.02)
    add_box("LeftTip", (-1.52, -0.02, 0.22), (0.38, 0.30, 0.05), grey, rot=(0.08, -0.25, 0.22))
    add_box("RightTip", (1.52, -0.02, 0.22), (0.38, 0.30, 0.05), grey, rot=(0.08, 0.25, -0.22))
    add_box("Tail", (0, -0.58, 0.05), (0.42, 0.36, 0.05), white)

    for sx in (-0.11, 0.11):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=0.04, location=(sx, 0.64, 0.20))
        bpy.context.active_object.data.materials.append(eye)

    export_glb("seagull.glb")


# 6. BUSKER AMP + ACOUSTIC GUITAR + COIN CASE
def build_busker_gear():
    reset_scene()
    amp_black = make_mat("AmpTolex", (0.07, 0.07, 0.08), roughness=0.65)
    grille = make_mat("AmpGrille", (0.20, 0.20, 0.22), roughness=0.5, metallic=0.4)
    wood = make_mat("GuitarWood", (0.68, 0.38, 0.14), roughness=0.35)
    neck = make_mat("GuitarNeck", (0.24, 0.12, 0.06), roughness=0.45)
    velvet = make_mat("CaseVelvet", (0.45, 0.05, 0.08), roughness=0.8)
    gold = make_mat("Coins", (0.95, 0.78, 0.18), roughness=0.2, metallic=0.92, emission=(0.8, 0.6, 0.1), emission_strength=0.4)

    # Portable amp
    add_box("AmpBody", (-0.7, 0, 0.36), (0.58, 0.42, 0.72), amp_black, bevel=0.04)
    add_box("AmpFront", (-0.7, 0.21, 0.34), (0.48, 0.04, 0.56), grille)
    # Open guitar case with coins
    add_box("CaseBase", (0.72, 0.1, 0.09), (0.68, 0.46, 0.16), amp_black, bevel=0.03)
    add_box("CaseInside", (0.72, 0.1, 0.16), (0.58, 0.38, 0.04), velvet)
    for cx in (0.58, 0.72, 0.84):
        add_cyl(f"Coin_{cx}", (cx, 0.12, 0.19), 0.06, 0.02, gold, verts=10)
    # Acoustic guitar leaning on amp
    add_cyl("GuitarBody", (-0.28, 0.15, 0.48), 0.24, 0.12, wood, rot=(math.pi / 2, 0, 0.25), verts=16)
    add_box("GuitarNeck", (-0.12, 0.12, 0.96), (0.09, 0.06, 0.65), neck, rot=(0, 0.25, 0))

    export_glb("busker_gear.glb")


# 7. HENRY STREET MARKET STALL (€5 for 3 wrapping paper & flowers)
def build_stall():
    reset_scene()
    red_cloth = make_mat("StallRed", (0.75, 0.08, 0.10), roughness=0.72)
    wood = make_mat("WoodTable", (0.45, 0.28, 0.14), roughness=0.65)
    stripe = make_mat("AwningGold", (0.96, 0.78, 0.18), roughness=0.6)
    colors = [
        make_mat("RollPink", (0.92, 0.22, 0.55), roughness=0.35),
        make_mat("RollGreen", (0.12, 0.75, 0.35), roughness=0.35),
        make_mat("RollBlue", (0.14, 0.48, 0.92), roughness=0.35),
        make_mat("RollYellow", (0.96, 0.82, 0.15), roughness=0.35),
    ]

    add_box("StallBase", (0, 0, 0.48), (1.75, 0.88, 0.96), red_cloth, bevel=0.04)
    add_box("TableTop", (0, 0, 0.98), (1.85, 0.96, 0.08), wood, bevel=0.02)
    # Canopy poles + striped roof
    for sx in (-0.84, 0.84):
        add_cyl(f"Pole_{sx}", (sx, -0.36, 1.55), 0.035, 2.2, wood, verts=8)
    add_box("AwningRoof", (0, -0.05, 2.58), (1.96, 1.15, 0.12), stripe, rot=(0.18, 0, 0), bevel=0.02)
    # Wrapping paper rolls
    for i, cmat in enumerate(colors):
        add_cyl(f"Roll_{i}", (-0.54 + i * 0.36, 0.12, 1.32), 0.09, 0.62, cmat, rot=(0.12, 0, 0), verts=12)

    export_glb("market_stall.glb")


# 8. COLLECTIBLES: CHICKEN FILLET ROLL & SPICE BAG
def build_collectibles():
    # Chicken Fillet Roll
    reset_scene()
    crust = make_mat("RollCrust", (0.82, 0.50, 0.16), roughness=0.58)
    foil = make_mat("SilverFoil", (0.88, 0.90, 0.94), roughness=0.18, metallic=0.92)
    add_cyl("Baguette", (0, 0, 0), 0.16, 0.82, crust, rot=(0, math.pi / 2, 0), verts=16)
    add_cyl("FoilWrap", (0, 0, 0), 0.175, 0.44, foil, rot=(0, math.pi / 2, 0), verts=16)
    export_glb("chicken_roll.glb")

    # Fiery Spice Bag
    reset_scene()
    bag = make_mat("BrownPaper", (0.68, 0.42, 0.16), roughness=0.72)
    glow = make_mat("SpiceGlow", (1.0, 0.36, 0.05), roughness=0.2, emission=(1.0, 0.38, 0.06), emission_strength=3.5)
    add_box("BagBody", (0, 0, 0), (0.56, 0.34, 0.72), bag, bevel=0.04)
    add_box("SpicyLabel", (0, 0.18, 0.04), (0.38, 0.04, 0.28), glow, bevel=0.01)
    export_glb("spice_bag.glb")


build_arnotts()
build_penneys()
build_lamp()
build_spire()
build_seagull()
build_busker_gear()
build_stall()
build_collectibles()
print("ALL DUBLIN 3D GLB ASSETS EXPORTED SUCCESSFULLY!")
