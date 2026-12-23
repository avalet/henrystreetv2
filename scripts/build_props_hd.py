"""Build upgraded, high-detail Blender 3D props for Henry Street Dash:
1. assets/cast/horse_carriage.glb  — Sculpted Dublin piebald cob horse + ornate jaunting car + jarvey driver
2. assets/cast/street_sleeper.glb  — Quilted baffled sleeping bag on cardboard + beanie sleeper + backpack & thermos
3. assets/cast/horse_poop.glb      — Organic clustered horse apples + straw wisps + wet sheen + hovering flies
4. assets/cast/seagull_eating.glb  — Sculpted Dublin Herring Gull pecking newspaper-wrapped Fish & Chips!

All models face -Y in Blender (= +Z toward the player in Three.js).
"""
import os
import math
import bpy
from mathutils import Vector

ROOT = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash"
OUT_DIR = os.path.join(ROOT, "assets", "cast")
os.makedirs(OUT_DIR, exist_ok=True)


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, rough=0.55, metal=0.0, coat=0.0, emit=None, emit_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes.get("Principled BSDF")
    b.inputs["Base Color"].default_value = (*color, 1.0)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Coat Weight" in b.inputs and coat > 0:
        b.inputs["Coat Weight"].default_value = coat
    if emit and emit_str > 0 and "Emission Color" in b.inputs:
        b.inputs["Emission Color"].default_value = (*emit, 1.0)
        b.inputs["Emission Strength"].default_value = emit_str
    return m


def smooth(obj):
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.shade_smooth()


def add_sphere(name, loc, r, mat, scale=(1, 1, 1), rot=(0, 0, 0), segs=20, rings=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(mat)
    smooth(o)
    return o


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
    if bevel > 0:
        smooth(o)
    return o


def add_cyl(name, loc, r, h, mat, rot=(0, 0, 0), verts=18):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_cone(name, loc, r1, r2, h, mat, rot=(0, 0, 0), verts=16):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_torus(name, loc, major_r, minor_r, mat, rot=(0, 0, 0), maj=24, min_s=10):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r, minor_radius=minor_r,
        major_segments=maj, minor_segments=min_s,
        location=loc, rotation=rot
    )
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_limb(name, p1, p2, r1, r2, mat, verts=14):
    v1, v2 = Vector(p1), Vector(p2)
    diff = v2 - v1
    length = diff.length
    if length < 1e-4:
        return None
    mid = (v1 + v2) * 0.5
    q = Vector((0, 0, 1)).rotation_difference(diff.normalized())
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=length, location=mid)
    o = bpy.context.active_object
    o.name = name
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = q
    o.data.materials.append(mat)
    smooth(o)
    return o


def export_glb(filename):
    path = os.path.join(OUT_DIR, filename)
    bpy.ops.export_scene.gltf(
        filepath=path,
        export_format="GLB",
        use_selection=False,
        export_apply=True,
        export_materials="EXPORT",
    )
    print(f"Exported {path}", flush=True)


# ============================================================================
# 1. DUBLIN PIEBALD COB HORSE & ORNATE JAUNTING CARRIAGE (horse_carriage.glb)
# ============================================================================
def build_horse_carriage():
    clear_scene()
    m_coat = make_mat("Horse_Chestnut", (0.28, 0.14, 0.07), rough=0.48, coat=0.25)
    m_piebald = make_mat("Horse_WhitePatch", (0.92, 0.90, 0.86), rough=0.55)
    m_mane = make_mat("Horse_Mane", (0.06, 0.04, 0.03), rough=0.78)
    m_hoof = make_mat("Horse_Hoof", (0.09, 0.08, 0.08), rough=0.35)
    m_leather = make_mat("Harness_Leather", (0.10, 0.06, 0.04), rough=0.38, coat=0.2)
    m_brass = make_mat("Carriage_Brass", (0.92, 0.74, 0.24), rough=0.22, metal=0.92)
    m_eye = make_mat("Horse_Eye", (0.02, 0.02, 0.02), rough=0.05, coat=0.9)
    m_green = make_mat("Carriage_BottleGreen", (0.04, 0.22, 0.12), rough=0.26, coat=0.6)
    m_burgundy = make_mat("Carriage_Burgundy", (0.34, 0.05, 0.07), rough=0.45)
    m_wood = make_mat("Carriage_Wood", (0.24, 0.13, 0.06), rough=0.42)
    m_iron = make_mat("Carriage_Iron", (0.07, 0.07, 0.08), rough=0.32, metal=0.88)
    m_lantern = make_mat("Carriage_Lantern", (1.0, 0.85, 0.45), rough=0.1, emit=(1.0, 0.82, 0.40), emit_str=8.0)
    m_tweed = make_mat("Driver_Tweed", (0.26, 0.24, 0.18), rough=0.85)
    m_skin = make_mat("Driver_Skin", (0.78, 0.58, 0.46), rough=0.65)

    # --- HORSE (centered around y = -1.25, facing -Y) ---
    hy = -1.25
    # Muscular torso: chest, barrel, croup/hindquarters + Dublin piebald white patches!
    add_sphere("Horse_Chest", (0, hy - 0.42, 1.24), 0.36, m_coat, scale=(0.88, 1.15, 1.02))
    add_sphere("Horse_Barrel", (0, hy + 0.02, 1.22), 0.37, m_coat, scale=(0.86, 1.38, 0.96))
    add_sphere("Horse_Croup", (0, hy + 0.46, 1.27), 0.36, m_coat, scale=(0.90, 1.12, 1.00))
    # Iconic Irish piebald cob white patches on flank & rump
    add_sphere("Horse_PatchL", (-0.20, hy + 0.12, 1.26), 0.26, m_piebald, scale=(0.65, 1.15, 0.95))
    add_sphere("Horse_PatchR", (0.20, hy - 0.05, 1.24), 0.25, m_piebald, scale=(0.65, 1.05, 0.92))

    # Arched muscular neck
    add_limb("Horse_NeckLow", (0, hy - 0.50, 1.32), (0, hy - 0.82, 1.72), 0.25, 0.18, m_coat)
    add_limb("Horse_NeckUp", (0, hy - 0.78, 1.66), (0, hy - 0.96, 1.96), 0.19, 0.14, m_coat)
    # Flowing dark mane tufts along crest of neck
    for i in range(7):
        t = i / 6.0
        my = (hy - 0.46) - t * 0.44
        mz = 1.48 + t * 0.54
        add_sphere(f"Horse_Mane_{i}", (0.04, my, mz), 0.075, m_mane, scale=(0.65, 1.1, 1.3))

    # Sculpted Horse Head (facing -Y, slightly bowed proudly)
    add_sphere("Horse_Cranium", (0, hy - 1.02, 1.98), 0.145, m_coat, scale=(0.82, 1.15, 0.95))
    add_limb("Horse_Snout", (0, hy - 1.04, 1.96), (0, hy - 1.34, 1.70), 0.115, 0.072, m_coat)
    add_sphere("Horse_Muzzle", (0, hy - 1.35, 1.68), 0.078, m_coat, scale=(0.95, 1.05, 0.90))
    # White forehead blaze
    add_box("Horse_Blaze", (0, hy - 1.19, 1.86), (0.048, 0.03, 0.26), m_piebald, rot=(0.68, 0, 0), bevel=0.01)
    # Alert pointed horse ears
    for ex in (-0.075, 0.075):
        add_cone(f"Horse_Ear_{ex}", (ex, hy - 0.98, 2.16), 0.036, 0.008, 0.15, m_coat, rot=(-0.15, ex * 2.5, 0), verts=12)
        add_sphere(f"Horse_Eye_{ex}", (ex * 1.45, hy - 1.08, 1.97), 0.022, m_eye)
        # Leather blinkers beside the eyes!
        add_box(f"Horse_Blinker_{ex}", (ex * 1.75, hy - 1.10, 1.95), (0.016, 0.11, 0.11), m_leather, rot=(0.2, 0, 0), bevel=0.004)
    # Leather bridle straps & brass bit rings
    add_torus("Horse_Noseband", (0, hy - 1.26, 1.76), 0.085, 0.012, m_leather, rot=(0.82, 0, 0), maj=16, min_s=8)
    for bx in (-0.09, 0.09):
        add_torus(f"Horse_BitRing_{bx}", (bx, hy - 1.32, 1.68), 0.028, 0.006, m_brass, rot=(0, math.pi / 2, 0), maj=14, min_s=6)

    # Heavy leather horse collar & saddle pad + brass hames
    add_torus("Horse_Collar", (0, hy - 0.58, 1.38), 0.28, 0.062, m_leather, rot=(0.62, 0, 0), maj=22, min_s=10)
    add_torus("Horse_BrassHames", (0, hy - 0.59, 1.40), 0.29, 0.016, m_brass, rot=(0.62, 0, 0), maj=22, min_s=8)
    add_torus("Horse_Girth", (0, hy - 0.12, 1.22), 0.35, 0.028, m_leather, rot=(math.pi / 2, 0, 0), maj=22, min_s=8)

    # 4 Articulated Muscular Legs in mid-trot + feathered white cob fetlocks + hooves!
    leg_specs = [
        ("FL", -0.21, hy - 0.44, -0.14, 0.06),   # front left forward
        ("FR",  0.21, hy - 0.44,  0.10, 0.00),   # front right back
        ("BL", -0.22, hy + 0.48,  0.12, 0.00),   # back left back
        ("BR",  0.22, hy + 0.48, -0.12, 0.05),   # back right forward
    ]
    for tag, lx, ly, stride, lift in leg_specs:
        hip = (lx, ly, 1.08)
        knee = (lx, ly + stride * 0.65, 0.58 + lift)
        fetlock = (lx, ly + stride, 0.16 + lift)
        hoof = (lx, ly + stride - 0.02, 0.05 + lift)
        add_limb(f"Horse_Upper_{tag}", hip, knee, 0.115, 0.068, m_coat)
        add_sphere(f"Horse_Knee_{tag}", knee, 0.064, m_coat)
        add_limb(f"Horse_Lower_{tag}", knee, fetlock, 0.058, 0.048, m_piebald)
        # Feathered cob white hair tuft at fetlock
        add_sphere(f"Horse_Feather_{tag}", (lx, ly + stride + 0.02, 0.14 + lift), 0.068, m_piebald, scale=(0.9, 1.15, 1.1))
        add_cyl(f"Horse_Hoof_{tag}", hoof, 0.058, 0.10, m_hoof, verts=14)

    # Lush flowing horse tail
    add_limb("Horse_Tail1", (0, hy + 0.72, 1.32), (0, hy + 0.90, 1.02), 0.075, 0.095, m_mane)
    add_limb("Horse_Tail2", (0, hy + 0.90, 1.02), (0, hy + 0.96, 0.55), 0.095, 0.045, m_mane)

    # --- ORNATE DUBLIN JAUNTING CARRIAGE (y = +0.55..+2.15) ---
    cy = 1.35
    # Twin curved wooden shafts linking carriage to horse collar
    for sx in (-0.42, 0.42):
        add_limb(f"Shaft_{sx}", (sx, hy - 0.52, 1.24), (sx, 0.52, 0.96), 0.028, 0.032, m_wood, verts=10)
        # Reins from bit back to driver hands
        add_limb(f"Rein_{sx}", (sx * 0.25, hy - 1.30, 1.68), (sx * 0.45, 0.72, 1.65), 0.008, 0.008, m_leather, verts=8)

    # Carriage chassis, bottle-green lacquered body, gold trim & burgundy upholstery
    add_box("Carriage_Chassis", (0, cy, 0.78), (1.46, 1.75, 0.16), m_iron, bevel=0.02)
    add_box("Carriage_Body", (0, cy + 0.08, 1.12), (1.44, 1.56, 0.56), m_green, bevel=0.04)
    add_box("Carriage_GoldTrim", (0, cy + 0.08, 1.28), (1.48, 1.60, 0.055), m_brass)
    add_box("Carriage_Dash", (0, cy - 0.72, 1.22), (1.38, 0.12, 0.58), m_green, rot=(-0.22, 0, 0), bevel=0.03)
    # Tufted burgundy seats (driver bench + rear passenger bench)
    add_box("Carriage_DriverSeat", (0, cy - 0.42, 1.44), (1.34, 0.42, 0.16), m_burgundy, bevel=0.04)
    add_box("Carriage_RearSeat", (0, cy + 0.48, 1.38), (1.34, 0.48, 0.18), m_burgundy, bevel=0.04)
    add_box("Carriage_RearBack", (0, cy + 0.76, 1.68), (1.34, 0.16, 0.52), m_burgundy, bevel=0.04)
    # Folded Victorian black leather canopy hood at back
    add_box("Carriage_HoodFold", (0, cy + 0.88, 1.98), (1.40, 0.36, 0.44), m_leather, rot=(0.35, 0, 0), bevel=0.08)

    # Glowing Brass Victorian Carriage Lanterns on both front corners!
    for lx in (-0.78, 0.78):
        add_cyl(f"LanternPost_{lx}", (lx, cy - 0.64, 1.58), 0.022, 0.34, m_brass, verts=10)
        add_box(f"LanternGlass_{lx}", (lx, cy - 0.64, 1.78), (0.14, 0.14, 0.22), m_lantern, bevel=0.015)
        add_cone(f"LanternCap_{lx}", (lx, cy - 0.64, 1.95), 0.11, 0.02, 0.12, m_brass, verts=10)

    # 4 Large Spoked Wooden Carriage Wheels with brass hubs & iron rims!
    wheel_specs = [
        ("FL", -0.84, cy - 0.52, 0.46),
        ("FR",  0.84, cy - 0.52, 0.46),
        ("BL", -0.86, cy + 0.54, 0.58),
        ("BR",  0.86, cy + 0.54, 0.58),
    ]
    for tag, wx, wy, wr in wheel_specs:
        add_torus(f"WheelRim_{tag}", (wx, wy, wr), wr, 0.036, m_iron, rot=(0, math.pi / 2, 0), maj=28, min_s=10)
        add_torus(f"WheelWood_{tag}", (wx, wy, wr), wr - 0.04, 0.026, m_wood, rot=(0, math.pi / 2, 0), maj=24, min_s=8)
        add_cyl(f"WheelHub_{tag}", (wx, wy, wr), 0.075, 0.16, m_brass, rot=(0, math.pi / 2, 0), verts=14)
        for sp in range(10):
            a = sp * math.tau / 10
            p_end = (wx, wy + math.cos(a) * (wr - 0.04), wr + math.sin(a) * (wr - 0.04))
            add_limb(f"Spoke_{tag}_{sp}", (wx, wy, wr), p_end, 0.016, 0.014, m_wood, verts=8)
    # Axles
    add_cyl("Axle_F", (0, cy - 0.52, 0.46), 0.035, 1.72, m_iron, rot=(0, math.pi / 2, 0), verts=10)
    add_cyl("Axle_B", (0, cy + 0.54, 0.58), 0.038, 1.76, m_iron, rot=(0, math.pi / 2, 0), verts=10)

    # Dublin Jarvey Driver seated on the front bench in tweed jacket & flat cap!
    dx, dy, dz = 0.0, cy - 0.42, 1.52
    add_sphere("Driver_Torso", (dx, dy, dz + 0.28), 0.22, m_tweed, scale=(1.05, 0.80, 1.25))
    add_sphere("Driver_Head", (dx, dy - 0.02, dz + 0.64), 0.125, m_skin, scale=(0.90, 0.96, 1.05))
    add_sphere("Driver_Cap", (dx, dy + 0.01, dz + 0.74), 0.135, m_tweed, scale=(1.05, 1.22, 0.48))
    add_box("Driver_CapPeak", (dx, dy - 0.14, dz + 0.72), (0.17, 0.11, 0.02), m_tweed, rot=(0.15, 0, 0), bevel=0.005)
    for side in (-1, 1):
        add_limb(f"Driver_Arm_{side}", (dx + side * 0.22, dy, dz + 0.44), (dx + side * 0.19, dy - 0.24, dz + 0.18), 0.055, 0.045, m_tweed)
        add_sphere(f"Driver_Hand_{side}", (dx + side * 0.19, dy - 0.26, dz + 0.16), 0.045, m_skin)

    export_glb("horse_carriage.glb")


# ============================================================================
# 2. STREET SLEEPER IN QUILTED SLEEPING BAG (street_sleeper.glb)
# ============================================================================
def build_street_sleeper():
    clear_scene()
    m_card = make_mat("Cardboard", (0.50, 0.36, 0.22), rough=0.92)
    m_bag = make_mat("SleepingBag_Navy", (0.10, 0.22, 0.38), rough=0.52, coat=0.15)
    m_bag_lt = make_mat("SleepingBag_Trim", (0.16, 0.34, 0.54), rough=0.48)
    m_fleece = make_mat("Bag_FleeceLining", (0.86, 0.82, 0.74), rough=0.92)
    m_beanie = make_mat("Beanie_Wool", (0.48, 0.14, 0.12), rough=0.88)
    m_skin = make_mat("Sleeper_Skin", (0.76, 0.58, 0.48), rough=0.68)
    m_pack = make_mat("Backpack_Olive", (0.20, 0.24, 0.16), rough=0.82)
    m_steel = make_mat("Thermos_Steel", (0.76, 0.78, 0.82), rough=0.22, metal=0.92)
    m_cup = make_mat("CoffeeCup_Paper", (0.92, 0.90, 0.86), rough=0.72)
    m_lid = make_mat("CoffeeCup_Lid", (0.10, 0.10, 0.12), rough=0.45)

    # Flattened corrugated cardboard mat underneath
    add_box("Cardboard_Mat", (0, 0.0, 0.018), (0.96, 1.92, 0.036), m_card, bevel=0.008)
    add_box("Cardboard_Flap", (-0.42, 0.15, 0.025), (0.22, 1.35, 0.022), m_card, rot=(0, 0.12, 0.05), bevel=0.006)

    # Quilted puffer sleeping bag built from 8 overlapping sculpted baffles (foot at +Y, head at -Y)
    baffle_specs = [
        (0.76, 0.17, 0.24, 0.18),
        (0.56, 0.20, 0.28, 0.21),
        (0.36, 0.23, 0.32, 0.24),
        (0.14, 0.26, 0.35, 0.27),
        (-0.08, 0.27, 0.37, 0.28),
        (-0.30, 0.26, 0.36, 0.26),
        (-0.50, 0.23, 0.33, 0.23),
    ]
    for i, (by, bz, rx, rz) in enumerate(baffle_specs):
        mat_use = m_bag if i % 2 == 0 else m_bag_lt
        add_sphere(f"BagBaffle_{i}", (0.0, by, bz), 1.0, mat_use, scale=(rx, 0.18, rz), segs=22, rings=14)

    # Soft cream fleece rolled collar around neck opening + hooded sleeping bag cowl
    add_torus("Bag_FleeceCollar", (0.0, -0.58, 0.23), 0.23, 0.055, m_fleece, rot=(1.35, 0, 0), maj=22, min_s=10)
    add_sphere("Bag_HoodCowl", (0.0, -0.74, 0.17), 0.23, m_bag, scale=(1.15, 0.95, 0.72))

    # Calm resting head tucked into the hood with ribbed wool beanie
    add_sphere("Sleeper_Head", (0.0, -0.72, 0.22), 0.13, m_skin, scale=(0.92, 1.02, 0.95))
    add_sphere("Sleeper_Beanie", (0.0, -0.78, 0.23), 0.138, m_beanie, scale=(0.98, 0.92, 1.02))
    add_torus("Sleeper_BeanieCuff", (0.0, -0.73, 0.23), 0.132, 0.028, m_beanie, rot=(1.45, 0, 0), maj=20, min_s=8)

    # Worn olive backpack tucked beside shoulders, stainless thermos, and paper coffee cup
    add_box("Backpack_Main", (0.44, -0.52, 0.20), (0.28, 0.38, 0.34), m_pack, rot=(0, 0.12, -0.25), bevel=0.06)
    add_box("Backpack_Pocket", (0.56, -0.54, 0.14), (0.08, 0.24, 0.18), m_pack, rot=(0, 0.12, -0.25), bevel=0.03)
    add_cyl("Thermos", (-0.42, -0.56, 0.14), 0.048, 0.26, m_steel, verts=16)
    add_cyl("ThermosCap", (-0.42, -0.56, 0.28), 0.046, 0.05, m_lid, verts=16)
    add_cone("CoffeeCup", (-0.36, -0.82, 0.075), 0.032, 0.044, 0.13, m_cup, verts=16)
    add_cyl("CoffeeLid", (-0.36, -0.82, 0.145), 0.046, 0.016, m_lid, verts=16)

    export_glb("street_sleeper.glb")


# ============================================================================
# 3. REALISTIC ORGANIC HORSE POOP + STRAW + BUZZING FLIES (horse_poop.glb)
# ============================================================================
def build_horse_poop():
    clear_scene()
    m_dung1 = make_mat("Dung_Dark", (0.16, 0.10, 0.045), rough=0.38, coat=0.45)
    m_dung2 = make_mat("Dung_Mid", (0.22, 0.14, 0.06), rough=0.48, coat=0.30)
    m_dung3 = make_mat("Dung_Olive", (0.19, 0.14, 0.05), rough=0.55, coat=0.22)
    m_puddle = make_mat("Dung_Sheen", (0.11, 0.08, 0.04), rough=0.14, coat=0.8)
    m_straw = make_mat("Straw_Hay", (0.76, 0.62, 0.26), rough=0.82)
    m_fly = make_mat("Fly_Body", (0.04, 0.05, 0.06), rough=0.25, metal=0.4)
    m_wing = make_mat("Fly_Wing", (0.85, 0.90, 0.95), rough=0.15)

    # Subtle damp ring on wet granite beneath pile
    add_cyl("Dung_DampBase", (0, 0, 0.008), 0.42, 0.012, m_puddle, verts=24)

    # 14 organic rounded "horse apples" clustered in a natural mound
    mats = [m_dung1, m_dung2, m_dung3]
    clumps = [
        # Bottom layer
        (0.00,  0.00, 0.08, 0.16, (1.25, 1.15, 0.72), (0.1, 0.1, 0.2)),
        (-0.18, -0.10, 0.07, 0.12, (1.20, 0.95, 0.75), (0.2, -0.1, 0.5)),
        (0.18, -0.09, 0.07, 0.12, (1.15, 1.00, 0.78), (-0.1, 0.2, 1.1)),
        (-0.14, 0.16, 0.07, 0.12, (1.05, 1.20, 0.72), (0.15, 0.1, -0.4)),
        (0.16,  0.15, 0.07, 0.11, (1.18, 0.92, 0.76), (-0.2, 0.1, 0.8)),
        (0.00, -0.22, 0.06, 0.10, (1.10, 0.90, 0.70), (0.1, 0.2, 0.3)),
        (0.02,  0.23, 0.06, 0.10, (1.15, 0.95, 0.70), (-0.1, -0.2, 0.7)),
        # Mid layer
        (-0.08, -0.04, 0.15, 0.11, (1.15, 1.05, 0.78), (0.2, 0.1, 0.9)),
        (0.10, -0.02, 0.15, 0.10, (1.10, 1.00, 0.80), (-0.15, 0.2, 0.2)),
        (0.00,  0.09, 0.14, 0.10, (1.20, 0.95, 0.75), (0.1, -0.15, 1.3)),
        # Top crown apples
        (0.01, -0.02, 0.22, 0.088, (1.12, 0.96, 0.82), (0.2, -0.1, 0.4)),
        (-0.04, 0.05, 0.21, 0.075, (1.05, 1.12, 0.78), (-0.1, 0.2, 1.0)),
        # Stray apples rolled slightly off to the side
        (0.32, -0.18, 0.055, 0.072, (1.15, 0.90, 0.78), (0.1, 0.3, 0.6)),
        (-0.30, 0.14, 0.052, 0.068, (1.10, 0.95, 0.75), (-0.2, 0.1, 1.2)),
    ]
    for i, (cx, cy, cz, r, sc, rot) in enumerate(clumps):
        add_sphere(f"DungApple_{i}", (cx, cy, cz), r, mats[i % 3], scale=sc, rot=rot, segs=18, rings=12)

    # Golden hay / straw wisps poking out naturally
    straws = [
        ((-0.10, -0.06, 0.14), (-0.24, -0.16, 0.20)),
        ((0.08, 0.04, 0.16), (0.22, 0.12, 0.24)),
        ((0.02, -0.10, 0.18), (0.08, -0.24, 0.22)),
        ((-0.06, 0.12, 0.12), (-0.18, 0.24, 0.16)),
        ((0.14, -0.12, 0.08), (0.28, -0.22, 0.11)),
        ((-0.20, 0.02, 0.09), (-0.34, -0.04, 0.13)),
    ]
    for i, (p1, p2) in enumerate(straws):
        add_limb(f"Straw_{i}", p1, p2, 0.007, 0.005, m_straw, verts=6)

    # 3 tiny buzzing flies hovering above!
    for i, (fx, fy, fz) in enumerate(((-0.12, -0.06, 0.38), (0.14, 0.05, 0.44), (0.02, -0.14, 0.48))):
        add_sphere(f"Fly_{i}", (fx, fy, fz), 0.018, m_fly, scale=(0.8, 1.35, 0.8), segs=10, rings=8)
        for wx in (-0.018, 0.018):
            add_sphere(f"FlyWing_{i}_{wx}", (fx + wx, fy + 0.005, fz + 0.012), 0.016, m_wing, scale=(1.2, 0.7, 0.15), segs=8, rings=6)

    export_glb("horse_poop.glb")


# ============================================================================
# 4. SCULPTED DUBLIN HERRING GULL EATING FISH & CHIPS (seagull_eating.glb)
# ============================================================================
def build_seagull_eating():
    clear_scene()
    m_white = make_mat("Gull_White", (0.95, 0.96, 0.97), rough=0.52)
    m_grey = make_mat("Gull_WingGrey", (0.56, 0.60, 0.65), rough=0.55)
    m_tip = make_mat("Gull_WingBlack", (0.06, 0.06, 0.08), rough=0.45)
    m_beak = make_mat("Gull_BeakYellow", (0.96, 0.76, 0.10), rough=0.35)
    m_red = make_mat("Gull_BeakSpotRed", (0.85, 0.12, 0.08), rough=0.35)
    m_foot = make_mat("Gull_FootOrange", (0.92, 0.56, 0.16), rough=0.45)
    m_eye = make_mat("Gull_Eye", (0.04, 0.04, 0.05), rough=0.05, coat=0.9)
    m_paper = make_mat("Chipper_Newspaper", (0.84, 0.82, 0.76), rough=0.88)
    m_print = make_mat("Chipper_Ink", (0.28, 0.28, 0.30), rough=0.90)
    m_fish = make_mat("Battered_Cod", (0.82, 0.54, 0.16), rough=0.62)
    m_chip = make_mat("Dublin_Chip", (0.94, 0.76, 0.24), rough=0.58)
    m_peas = make_mat("Mushy_Peas", (0.24, 0.52, 0.18), rough=0.65)
    m_tub = make_mat("Peas_Tub", (0.94, 0.94, 0.95), rough=0.4)

    # --- OPEN NEWSPAPER-WRAPPED DUBLIN FISH & CHIPS PARCEL (centered at y = -0.18) ---
    fy = -0.18
    # Crumpled folded newspaper sheet + raised folded corners
    add_box("News_Base", (0.0, fy, 0.014), (0.64, 0.54, 0.018), m_paper, rot=(0, 0, 0.12), bevel=0.006)
    add_box("News_FoldL", (-0.28, fy + 0.04, 0.065), (0.14, 0.44, 0.014), m_paper, rot=(0.08, -0.65, 0.12), bevel=0.005)
    add_box("News_FoldR", (0.28, fy - 0.02, 0.060), (0.14, 0.42, 0.014), m_paper, rot=(-0.06, 0.62, 0.12), bevel=0.005)
    add_box("News_FoldB", (0.02, fy + 0.24, 0.055), (0.50, 0.12, 0.014), m_paper, rot=(0.55, 0, 0.12), bevel=0.005)
    # Newspaper headline ink bars for unmistakable chipper-paper look!
    for hx, hy_off in ((-0.16, -0.16), (0.14, -0.18), (-0.18, 0.12)):
        add_box(f"NewsInk_{hx}", (hx, fy + hy_off, 0.025), (0.16, 0.035, 0.004), m_print, rot=(0, 0, 0.12))

    # Golden crispy battered Dublin Cod fillet (sculpted organic crispy fillet!)
    add_sphere("Fish_Main", (-0.08, fy - 0.02, 0.062), 0.10, m_fish, scale=(1.85, 0.85, 0.48), rot=(0, 0, 0.28))
    add_sphere("Fish_Tail", (-0.20, fy - 0.06, 0.052), 0.065, m_fish, scale=(1.25, 0.72, 0.38), rot=(0, 0, 0.28))
    add_sphere("Fish_Batter1", (0.02, fy + 0.01, 0.072), 0.065, m_fish, scale=(1.2, 0.8, 0.45), rot=(0, 0, 0.25))

    # Mound of 16 chunky golden chipper chips!
    chip_coords = [
        (0.08, fy + 0.02, 0.045, (0.1, 0.1, 0.3)),
        (0.12, fy - 0.04, 0.052, (0.2, -0.2, 1.1)),
        (0.05, fy - 0.08, 0.048, (-0.1, 0.3, 0.7)),
        (0.15, fy + 0.06, 0.045, (0.3, 0.1, 1.8)),
        (0.02, fy + 0.08, 0.055, (-0.2, 0.2, 0.4)),
        (0.10, fy + 0.00, 0.075, (0.15, 0.35, 0.9)),
        (0.14, fy - 0.02, 0.070, (-0.25, 0.1, 2.1)),
        (0.06, fy + 0.04, 0.082, (0.3, -0.2, 1.4)),
        (0.18, fy - 0.08, 0.040, (0.05, 0.1, 0.5)),
        (0.00, fy - 0.12, 0.040, (0.1, -0.1, 1.6)),
        (0.11, fy + 0.10, 0.048, (0.2, 0.2, 0.2)),
        (0.08, fy - 0.05, 0.092, (-0.1, 0.4, 1.2)),
        # Scattered stray chips on the pavement
        (0.38, fy - 0.18, 0.016, (0.0, 0.0, 0.6)),
        (-0.34, fy - 0.22, 0.016, (0.0, 0.0, 1.9)),
    ]
    for i, (cx, cy_p, cz, crot) in enumerate(chip_coords):
        add_box(f"Chip_{i}", (cx, cy_p, cz), (0.026, 0.115, 0.024), m_chip, rot=crot, bevel=0.005)

    # Little white tub of mushy peas beside the parcel!
    add_cone("PeasTub", (0.26, fy + 0.16, 0.045), 0.048, 0.062, 0.085, m_tub, verts=16)
    add_cyl("PeasFill", (0.26, fy + 0.16, 0.084), 0.056, 0.012, m_peas, verts=16)

    # --- SCULPTED DUBLIN HERRING GULL (perched behind parcel, lunging forward to steal a chip!) ---
    gy = 0.24
    # Aerodynamic white teardrop body angled downward toward the fish & chips
    add_sphere("Gull_Body", (0.0, gy, 0.30), 0.155, m_white, scale=(0.86, 1.55, 0.88), rot=(-0.38, 0, 0))
    add_sphere("Gull_Breast", (0.0, gy - 0.14, 0.25), 0.125, m_white, scale=(0.88, 1.05, 0.92))
    # Layered dove-grey folded wings with black-and-white primary tips
    for side in (-1, 1):
        add_sphere(f"Gull_Wing_{side}", (side * 0.105, gy + 0.04, 0.33), 0.135, m_grey,
                   scale=(0.45, 1.75, 0.72), rot=(-0.36, side * 0.18, side * -0.08))
        add_cone(f"Gull_WingTip_{side}", (side * 0.065, gy + 0.30, 0.42), 0.048, 0.010, 0.24, m_tip,
                 rot=(-1.22, 0, side * 0.12), verts=12)
    # White fanned tail feathers
    add_box("Gull_Tail", (0.0, gy + 0.34, 0.40), (0.14, 0.20, 0.018), m_white, rot=(0.35, 0, 0), bevel=0.005)

    # Graceful curved white neck & sculpted gull head lunging down toward the chips!
    add_limb("Gull_Neck", (0.0, gy - 0.16, 0.28), (0.0, gy - 0.31, 0.22), 0.068, 0.055, m_white)
    add_sphere("Gull_Head", (0.0, gy - 0.35, 0.21), 0.072, m_white, scale=(0.88, 1.15, 0.92))
    for ex in (-0.052, 0.052):
        add_sphere(f"Gull_Eye_{ex}", (ex, gy - 0.38, 0.225), 0.014, m_eye)

    # Iconic yellow hooked Herring Gull beak + red gonys spot + STOLEN CHIP clamped in beak!
    add_cone("Gull_Beak", (0.0, gy - 0.46, 0.185), 0.026, 0.006, 0.12, m_beak, rot=(1.88, 0, 0), verts=12)
    add_sphere("Gull_BeakRedSpot", (0.0, gy - 0.49, 0.172), 0.011, m_red)
    add_box("Gull_StolenChip", (0.0, gy - 0.50, 0.165), (0.13, 0.025, 0.022), m_chip, rot=(0.1, 0.2, 0.25), bevel=0.005)

    # Thin orange legs & webbed feet planted firmly on the granite pavement
    for side in (-1, 1):
        lx = side * 0.075
        add_limb(f"Gull_Leg_{side}", (lx, gy + 0.02, 0.18), (lx, gy - 0.02, 0.02), 0.015, 0.012, m_foot, verts=10)
        add_cone(f"Gull_WebFoot_{side}", (lx, gy - 0.06, 0.012), 0.052, 0.012, 0.09, m_foot, rot=(math.pi / 2, 0, 0), verts=6)

    export_glb("seagull_eating.glb")


if __name__ == "__main__":
    build_horse_carriage()
    build_street_sleeper()
    build_horse_poop()
    build_seagull_eating()
    print("ALL 4 HD PROPS BUILT OK", flush=True)
