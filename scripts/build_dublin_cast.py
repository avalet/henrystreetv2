import os
import math
import bpy

OUT_DIR = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash\assets\cast"
os.makedirs(OUT_DIR, exist_ok=True)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(name, color, roughness=0.65, metallic=0.0, emission=None, em_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission and em_str > 0 and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = em_str
    return m


def smooth(obj):
    if obj.type == "MESH":
        bpy.ops.object.select_all(action="DESELECT")
        obj.select_set(True)
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.shade_smooth()


def add_box(name, loc, scale, mat, rot=(0, 0, 0), bevel=0.015, segments=2):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    if bevel > 0:
        mod = o.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel
        mod.segments = segments
        bpy.ops.object.modifier_apply(modifier=mod.name)
    o.data.materials.append(mat)
    return o


def add_cyl(name, loc, r, h, mat, rot=(0, 0, 0), verts=18):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_cone(name, loc, r1, r2, h, mat, rot=(0, 0, 0), verts=18):
    bpy.ops.mesh.primitive_cone_add(vertices=verts, radius1=r1, radius2=r2, depth=h, location=loc, rotation=rot)
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_sphere(name, loc, r, mat, scale=(1, 1, 1), segs=20, rings=14):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segs, ring_count=rings, radius=r, location=loc)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_torus(name, loc, major_r, minor_r, mat, rot=(0, 0, 0), major_seg=24, minor_seg=10):
    bpy.ops.mesh.primitive_torus_add(
        major_radius=major_r,
        minor_radius=minor_r,
        major_segments=major_seg,
        minor_segments=minor_seg,
        location=loc,
        rotation=rot,
    )
    o = bpy.context.active_object
    o.name = name
    o.data.materials.append(mat)
    smooth(o)
    return o


def add_limb_segment(name, p1, p2, r1, r2, mat, verts=16):
    """Connect 3D points p1 -> p2 with a tapered cone/cylinder."""
    dx, dy, dz = p2[0] - p1[0], p2[1] - p1[1], p2[2] - p1[2]
    length = math.sqrt(dx * dx + dy * dy + dz * dz)
    if length < 1e-4:
        return None
    mx, my, mz = (p1[0] + p2[0]) * 0.5, (p1[1] + p2[1]) * 0.5, (p1[2] + p2[2]) * 0.5
    # Align +Z axis with vector (dx, dy, dz)
    from mathutils import Vector
    vec = Vector((dx, dy, dz)).normalized()
    quat = Vector((0, 0, 1)).rotation_difference(vec)
    o = add_cone(name, (mx, my, mz), r1, r2, length, mat, verts=verts)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = quat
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
    print("Exported:", path)


# Convention: Feet at Z=0, Head around Z=1.74, Facing -Y in Blender (= +Z toward camera in Three.js)
def build_realistic_person(
    offset=(0.0, 0.0, 0.0),
    skin_col=(0.88, 0.69, 0.55),
    hair_col=(0.16, 0.11, 0.07),
    top_col=(0.10, 0.34, 0.22),
    top_rough=0.78,
    pants_col=(0.12, 0.16, 0.26),
    pants_rough=0.84,
    shoe_col=(0.86, 0.86, 0.88),
    sole_col=(0.16, 0.16, 0.18),
    shoe_rough=0.38,
    height_scale=1.0,
    torso_width=1.0,
    hat_col=None,
    cap_brim=False,
    beanie_cuff=False,
    hood=False,
    collar_col=None,
    scarf_col=None,
    stripe_col=None,
    sleeve_stripe_col=None,
    zipper=False,
    puffer_ribs=False,
    glasses=False,
    pocket_pouch=False,
    arm_pose="walk",
    leg_pose="stand",
    prefix="P",
):
    ox, oy, oz = offset
    hs = height_scale
    tw = torso_width

    m_skin = make_mat(f"{prefix}_Skin", skin_col, roughness=0.52)
    m_hair = make_mat(f"{prefix}_Hair", hair_col, roughness=0.76)
    m_top = make_mat(f"{prefix}_Top", top_col, roughness=top_rough)
    m_pants = make_mat(f"{prefix}_Pants", pants_col, roughness=pants_rough)
    m_shoe = make_mat(f"{prefix}_Shoe", shoe_col, roughness=shoe_rough)
    m_sole = make_mat(f"{prefix}_Sole", sole_col, roughness=0.75)
    m_eye = make_mat(f"{prefix}_Eye", (0.04, 0.04, 0.05), roughness=0.08)
    m_eye_w = make_mat(f"{prefix}_EyeWhite", (0.94, 0.94, 0.96), roughness=0.2)
    m_brow = make_mat(f"{prefix}_Brow", tuple(max(0.02, c * 0.65) for c in hair_col), roughness=0.8)
    m_metal = make_mat(f"{prefix}_Metal", (0.78, 0.80, 0.82), roughness=0.22, metallic=0.92)
    m_lip = make_mat(f"{prefix}_Lip", tuple(max(0.05, c * 0.82) for c in skin_col), roughness=0.45)

    def P(x, y, z):
        return (ox + x, oy + y, oz + z * hs)

    # Legs (thigh -> knee -> calf -> ankle -> contoured shoe with sole)
    if leg_pose == "seated":
        hip_z = 0.72
        for sx in (-0.115 * tw, 0.115 * tw):
            hip = P(sx, 0.04, hip_z)
            knee = P(sx, -0.34, hip_z - 0.04)
            ankle = P(sx, -0.40, 0.30)
            add_limb_segment(f"{prefix}_Thigh_{sx}", hip, knee, 0.092 * tw, 0.072 * tw, m_pants)
            add_sphere(f"{prefix}_Knee_{sx}", knee, 0.070 * tw, m_pants)
            add_limb_segment(f"{prefix}_Calf_{sx}", knee, ankle, 0.068 * tw, 0.050 * tw, m_pants)
            # Shoe
            add_box(f"{prefix}_Sole_{sx}", P(sx, -0.46, 0.25), (0.115, 0.25, 0.032 * hs), m_sole, bevel=0.008)
            add_box(f"{prefix}_Shoe_{sx}", P(sx, -0.45, 0.295), (0.105, 0.23, 0.072 * hs), m_shoe, bevel=0.022)
        pelvis_z = hip_z + 0.05
    else:
        for side_i, sx in enumerate((-0.115 * tw, 0.115 * tw)):
            stride = 0.0 if leg_pose == "stand" else (0.09 if side_i == 0 else -0.09)
            hip = P(sx, stride * 0.15, 0.90)
            knee = P(sx, stride - 0.02, 0.50)
            ankle = P(sx, stride * 0.9 + 0.01, 0.11)
            add_limb_segment(f"{prefix}_Thigh_{sx}", hip, knee, 0.096 * tw, 0.072 * tw, m_pants)
            add_sphere(f"{prefix}_Knee_{sx}", knee, 0.070 * tw, m_pants)
            add_limb_segment(f"{prefix}_Calf_{sx}", knee, ankle, 0.069 * tw, 0.050 * tw, m_pants)
            # Ankle cuff + contoured trainer/boot with rubber sole
            add_cyl(f"{prefix}_Cuff_{sx}", P(sx, stride * 0.9 + 0.01, 0.115), 0.056 * tw, 0.035 * hs, m_pants)
            add_box(f"{prefix}_Sole_{sx}", P(sx, stride - 0.055, 0.018), (0.118, 0.26, 0.034 * hs), m_sole, bevel=0.009)
            add_box(f"{prefix}_ShoeUpper_{sx}", P(sx, stride - 0.048, 0.065), (0.108, 0.24, 0.072 * hs), m_shoe, bevel=0.024)
            add_sphere(f"{prefix}_ToeCap_{sx}", P(sx, stride - 0.145, 0.056), 0.052, m_shoe, scale=(1.02, 1.05, 0.65))
        pelvis_z = 0.92

    # Pelvis, Waist, Ribcage, Chest, Shoulders
    add_sphere(f"{prefix}_Pelvis", P(0, 0, pelvis_z), 0.155 * tw, m_pants, scale=(1.18, 0.84, 0.78))
    add_box(f"{prefix}_Belt", P(0, 0, pelvis_z + 0.055), (0.34 * tw, 0.24 * tw, 0.038 * hs), m_sole, bevel=0.008)
    add_cone(f"{prefix}_Waist", P(0, 0, pelvis_z + 0.18), 0.168 * tw, 0.195 * tw, 0.24 * hs, m_top)
    add_sphere(f"{prefix}_TorsoHem", P(0, 0, pelvis_z + 0.045), 0.178 * tw, m_top, scale=(1.16, 0.84, 0.45))
    add_cone(f"{prefix}_Chest", P(0, -0.01, pelvis_z + 0.38), 0.195 * tw, 0.215 * tw, 0.26 * hs, m_top)
    # Slightly squash chest front-to-back via cylinder overlay
    add_sphere(f"{prefix}_Ribcage", P(0, -0.01, pelvis_z + 0.36), 0.205 * tw, m_top, scale=(1.12, 0.78, 1.05))
    add_sphere(f"{prefix}_Shoulders", P(0, 0.0, pelvis_z + 0.49), 0.215 * tw, m_top, scale=(1.22, 0.72, 0.56))

    # Optional puffer jacket quilted horizontal ribs
    if puffer_ribs:
        for rz in (0.14, 0.27, 0.40):
            add_torus(f"{prefix}_Rib_{rz}", P(0, -0.005, pelvis_z + rz), 0.188 * tw, 0.022 * tw, m_top, major_seg=22, minor_seg=8)

    # Optional jacket zipper line & pull
    if zipper:
        add_box(f"{prefix}_Zip", P(0, -0.178 * tw, pelvis_z + 0.28), (0.014, 0.012, 0.44 * hs), m_metal, bevel=0.003)

    # Optional hoodie kangaroo pouch & drawstrings
    if pocket_pouch:
        add_box(f"{prefix}_Pouch", P(0, -0.165 * tw, pelvis_z + 0.16), (0.24 * tw, 0.04, 0.13 * hs), m_top, bevel=0.016)
        m_cord = make_mat(f"{prefix}_Cord", (0.85, 0.85, 0.88), roughness=0.7)
        for dx in (-0.045, 0.045):
            add_cyl(f"{prefix}_Cord_{dx}", P(dx, -0.175 * tw, pelvis_z + 0.41), 0.007, 0.16 * hs, m_cord, verts=8)

    # Optional GAA jersey chest stripe
    if stripe_col:
        m_str = make_mat(f"{prefix}_Stripe", stripe_col, roughness=0.58)
        add_sphere(f"{prefix}_ChestStripe", P(0, -0.012, pelvis_z + 0.31), 0.210 * tw, m_str, scale=(1.13, 0.79, 0.34))

    # Optional collar / lapels
    if collar_col:
        m_col = make_mat(f"{prefix}_Collar", collar_col, roughness=0.68)
        add_torus(f"{prefix}_CollarRing", P(0, 0, pelvis_z + 0.54), 0.105, 0.026, m_col, major_seg=18, minor_seg=8)
        for lx in (-0.058, 0.058):
            add_box(f"{prefix}_Lapel_{lx}", P(lx, -0.155 * tw, pelvis_z + 0.46), (0.055, 0.025, 0.14 * hs), m_col, rot=(0.15, 0.25 if lx > 0 else -0.25, 0), bevel=0.006)

    # Optional Scarf
    if scarf_col:
        m_sc = make_mat(f"{prefix}_Scarf", scarf_col, roughness=0.88)
        add_torus(f"{prefix}_ScarfLoop", P(0, 0.0, pelvis_z + 0.555), 0.115, 0.042, m_sc, major_seg=20, minor_seg=10)
        add_box(f"{prefix}_ScarfTail1", P(0.055, -0.175 * tw, pelvis_z + 0.39), (0.082, 0.032, 0.27 * hs), m_sc, rot=(0.08, 0.08, 0), bevel=0.012)
        add_box(f"{prefix}_ScarfTail2", P(-0.04, -0.172 * tw, pelvis_z + 0.41), (0.072, 0.028, 0.22 * hs), m_sc, rot=(0.08, -0.12, 0), bevel=0.010)

    # Neck & Sculpted Head (facing -Y)
    head_z = pelvis_z + 0.72
    add_cyl(f"{prefix}_Neck", P(0, 0, pelvis_z + 0.585), 0.056, 0.13 * hs, m_skin)
    add_sphere(f"{prefix}_Cranium", P(0, 0.008, head_z + 0.02), 0.128, m_skin, scale=(0.88, 0.98, 1.04))
    add_sphere(f"{prefix}_Jaw", P(0, -0.025, head_z - 0.045), 0.102, m_skin, scale=(0.88, 0.94, 0.85))
    add_sphere(f"{prefix}_Chin", P(0, -0.095, head_z - 0.085), 0.042, m_skin, scale=(1.05, 0.82, 0.72))

    # Ears
    for ex in (-0.112, 0.112):
        add_sphere(f"{prefix}_Ear_{ex}", P(ex, 0.005, head_z), 0.028, m_skin, scale=(0.45, 0.78, 1.18))

    # Nose, Brows, Eyes, Mouth on -Y face
    add_cone(f"{prefix}_Nose", P(0, -0.125, head_z - 0.008), 0.022, 0.010, 0.055, m_skin, rot=(math.radians(-78), 0, 0))
    for sx in (-0.044, 0.044):
        add_sphere(f"{prefix}_EyeW_{sx}", P(sx, -0.105, head_z + 0.022), 0.018, m_eye_w)
        add_sphere(f"{prefix}_EyeP_{sx}", P(sx, -0.120, head_z + 0.022), 0.010, m_eye)
        add_box(f"{prefix}_Brow_{sx}", P(sx, -0.114, head_z + 0.052), (0.042, 0.014, 0.011), m_brow, bevel=0.003)
    add_box(f"{prefix}_Mouth", P(0, -0.112, head_z - 0.052), (0.052, 0.012, 0.012), m_lip, bevel=0.004)

    # Optional glasses (e.g. elder)
    if glasses:
        for gx in (-0.044, 0.044):
            add_torus(f"{prefix}_Rim_{gx}", P(gx, -0.128, head_z + 0.022), 0.024, 0.004, m_metal, rot=(math.pi / 2, 0, 0), major_seg=16, minor_seg=6)
        add_box(f"{prefix}_Bridge", P(0, -0.128, head_z + 0.024), (0.028, 0.006, 0.005), m_metal, bevel=0.001)

    # Hair / Hat / Beanie / Hood
    if hat_col:
        m_hat = make_mat(f"{prefix}_Hat", hat_col, roughness=0.76)
        add_sphere(f"{prefix}_HatDome", P(0, 0.010, head_z + 0.088), 0.132, m_hat, scale=(0.94, 1.04, 0.68))
        if beanie_cuff:
            add_torus(f"{prefix}_BeanieCuff", P(0, 0.008, head_z + 0.068), 0.116, 0.024, m_hat, major_seg=20, minor_seg=8)
            add_sphere(f"{prefix}_PomPom", P(0, 0.02, head_z + 0.18), 0.036, m_hat)
        if cap_brim:
            add_box(f"{prefix}_CapBrim", P(0, -0.138, head_z + 0.072), (0.175, 0.14, 0.018), m_hat, rot=(0.12, 0, 0), bevel=0.006)
        # Hair peeking at temples/nape
        add_sphere(f"{prefix}_HairBack", P(0, 0.068, head_z + 0.015), 0.105, m_hair, scale=(0.95, 0.65, 0.8))
    else:
        add_sphere(f"{prefix}_HairCap", P(0, 0.016, head_z + 0.075), 0.132, m_hair, scale=(0.94, 1.04, 0.78))
        add_sphere(f"{prefix}_HairBack", P(0, 0.065, head_z + 0.008), 0.112, m_hair, scale=(0.94, 0.72, 0.90))

    if hood:
        add_sphere(f"{prefix}_HoodBack", P(0, 0.135, pelvis_z + 0.60), 0.145, m_top, scale=(1.02, 0.82, 0.78))

    # Articulated Arms (shoulder -> upper arm -> elbow -> forearm -> wrist -> hand)
    sh_z = pelvis_z + 0.47
    for side_i, side in enumerate((-1, 1)):
        sx = side * 0.255 * tw
        sh = P(sx, 0.0, sh_z)

        if arm_pose == "bike":
            elb = P(sx * 1.05, -0.18, sh_z - 0.18)
            hand = P(sx * 1.15, -0.45, sh_z - 0.22)
        elif arm_pose == "pint" and side == 1:
            elb = P(sx * 1.06, -0.12, sh_z - 0.22)
            hand = P(sx * 0.96, -0.34, sh_z - 0.10)
        elif arm_pose == "guitar":
            if side == -1:
                elb = P(sx * 1.05, -0.16, sh_z - 0.24)
                hand = P(-0.18, -0.32, sh_z - 0.14)
            else:
                elb = P(sx * 1.08, -0.12, sh_z - 0.22)
                hand = P(0.06, -0.28, sh_z - 0.22)
        elif arm_pose == "bag" and side == 1:
            elb = P(sx * 1.05, -0.02, sh_z - 0.25)
            hand = P(sx * 1.08, -0.06, sh_z - 0.49)
        elif arm_pose == "cane" and side == 1:
            elb = P(sx * 1.05, -0.08, sh_z - 0.24)
            hand = P(sx * 1.08, -0.20, sh_z - 0.42)
        elif arm_pose == "reins":
            elb = P(sx * 1.04, -0.16, sh_z - 0.20)
            hand = P(sx * 0.72, -0.38, sh_z - 0.18)
        else:
            sw = 0.08 if side_i == 0 else -0.08
            elb = P(sx * 1.04, sw, sh_z - 0.25)
            hand = P(sx * 1.02, sw - 0.08, sh_z - 0.48)

        add_sphere(f"{prefix}_ShoulderJoint_{side}", sh, 0.068, m_top)
        add_limb_segment(f"{prefix}_UpArm_{side}", sh, elb, 0.064, 0.054, m_top)
        if sleeve_stripe_col:
            m_ss = make_mat(f"{prefix}_SlvStripe_{side}", sleeve_stripe_col, roughness=0.58)
            mid_u = tuple((sh[k] + elb[k]) * 0.5 for k in range(3))
            add_sphere(f"{prefix}_SlvBand_{side}", mid_u, 0.060, m_ss)
        add_sphere(f"{prefix}_Elbow_{side}", elb, 0.052, m_top)
        add_limb_segment(f"{prefix}_ForeArm_{side}", elb, hand, 0.052, 0.040, m_top)
        # Sculpted hand + thumb
        add_sphere(f"{prefix}_Hand_{side}", hand, 0.046, m_skin, scale=(0.82, 0.96, 1.15))

    return {"pelvis_z": pelvis_z, "head_z": head_z, "sh_z": sh_z}


def add_spoked_wheel(prefix, center, radius, width, mat_rim, mat_metal, spokes=8):
    cx, cy, cz = center
    # Outer rubber/iron tyre + wood rim
    add_torus(f"{prefix}_Tire", (cx, cy, cz), radius, width * 0.55, mat_rim, rot=(0, math.pi / 2, 0), major_seg=28, minor_seg=10)
    add_cyl(f"{prefix}_Hub", (cx, cy, cz), radius * 0.14, width * 1.6, mat_metal, rot=(0, math.pi / 2, 0), verts=14)
    for i in range(spokes):
        ang = (i / spokes) * math.pi * 2
        sy = cy + math.cos(ang) * (radius * 0.95)
        sz = cz + math.sin(ang) * (radius * 0.95)
        add_limb_segment(f"{prefix}_Spk_{i}", (cx, cy, cz), (cx, sy, sz), 0.011, 0.010, mat_metal, verts=8)


# 1. PLAYER: Realistic Dublin runner (emerald quilted puffer, yellow cuffed beanie, backpack, jeans, trainers)
def build_player():
    reset_scene()
    build_realistic_person(
        skin_col=(0.90, 0.72, 0.58),
        hair_col=(0.24, 0.15, 0.09),
        top_col=(0.04, 0.42, 0.24),
        top_rough=0.42,
        pants_col=(0.11, 0.18, 0.34),
        pants_rough=0.82,
        shoe_col=(0.92, 0.92, 0.94),
        hat_col=(0.90, 0.66, 0.08),
        beanie_cuff=True,
        puffer_ribs=True,
        zipper=True,
        arm_pose="walk",
        leg_pose="walk",
    )
    m_pack = make_mat("Backpack", (0.08, 0.10, 0.14), roughness=0.72)
    m_strap = make_mat("Strap", (0.06, 0.06, 0.08), roughness=0.8)
    m_zip = make_mat("Zip", (0.78, 0.80, 0.82), roughness=0.25, metallic=0.9)
    add_box("BackpackMain", (0, 0.21, 1.21), (0.31, 0.14, 0.42), m_pack, bevel=0.04)
    add_box("BackpackPocket", (0, 0.29, 1.11), (0.24, 0.06, 0.20), m_pack, bevel=0.025)
    add_box("PackZip", (0, 0.322, 1.20), (0.22, 0.01, 0.012), m_zip, bevel=0.002)
    for sx in (-0.11, 0.11):
        add_box(f"PackStrap_{sx}", (sx, 0.12, 1.32), (0.04, 0.14, 0.24), m_strap, bevel=0.01)
    export_glb("player_dublin.glb")


# 2. IRISH ELDER (Tweed overcoat with lapels, flat cap, red wool scarf, glasses, walking cane)
def build_elder():
    reset_scene()
    build_realistic_person(
        skin_col=(0.89, 0.71, 0.60),
        hair_col=(0.78, 0.78, 0.80),
        top_col=(0.34, 0.28, 0.20),
        top_rough=0.90,
        pants_col=(0.20, 0.20, 0.22),
        shoe_col=(0.20, 0.12, 0.08),
        shoe_rough=0.32,
        height_scale=0.94,
        hat_col=(0.26, 0.23, 0.18),
        cap_brim=True,
        scarf_col=(0.62, 0.10, 0.12),
        collar_col=(0.28, 0.22, 0.16),
        glasses=True,
        arm_pose="cane",
        leg_pose="walk",
    )
    m_wood = make_mat("CaneWood", (0.28, 0.15, 0.08), roughness=0.35)
    add_cyl("WalkingCane", (0.28, -0.20, 0.44), 0.016, 0.88, m_wood)
    add_torus("CaneHandle", (0.28, -0.155, 0.88), 0.045, 0.016, m_wood, rot=(0, math.pi / 2, 0), major_seg=16, minor_seg=8)
    export_glb("pedestrian_elder.glb")


# 3. DIVERSE DUBLINER (Person of color, mustard tailored jacket, navy scarf, Penneys bag w/ handles)
def build_diverse():
    reset_scene()
    build_realistic_person(
        skin_col=(0.28, 0.17, 0.10),
        hair_col=(0.04, 0.03, 0.03),
        top_col=(0.72, 0.45, 0.09),
        top_rough=0.68,
        pants_col=(0.09, 0.12, 0.19),
        shoe_col=(0.92, 0.92, 0.94),
        scarf_col=(0.10, 0.20, 0.40),
        collar_col=(0.58, 0.36, 0.07),
        zipper=True,
        arm_pose="bag",
        leg_pose="walk",
    )
    m_bag = make_mat("PenneysBag", (0.62, 0.43, 0.21), roughness=0.86)
    m_handle = make_mat("BagHandle", (0.36, 0.24, 0.12), roughness=0.82)
    add_box("ShopBag", (0.34, -0.06, 0.56), (0.14, 0.34, 0.40), m_bag, bevel=0.015)
    add_torus("BagHandle", (0.34, -0.06, 0.78), 0.075, 0.012, m_handle, rot=(0, math.pi / 2, 0), major_seg=16, minor_seg=6)
    export_glb("pedestrian_diverse.glb")


# 4. ALL-GREY TRACKSUIT LAD / KID (Matching grey hoodie, kangaroo pocket, drawstrings, joggers, cap)
def build_tracksuit_lad():
    reset_scene()
    build_realistic_person(
        skin_col=(0.90, 0.74, 0.62),
        top_col=(0.54, 0.56, 0.59),
        top_rough=0.86,
        pants_col=(0.50, 0.52, 0.55),
        pants_rough=0.88,
        shoe_col=(0.94, 0.94, 0.96),
        height_scale=0.87,
        hat_col=(0.11, 0.11, 0.13),
        cap_brim=True,
        hood=True,
        pocket_pouch=True,
        arm_pose="walk",
        leg_pose="walk",
    )
    export_glb("tracksuit_lad.glb")


# 5. IRISH PUB GUY (Collared green/gold GAA jersey w/ sleeve stripes + tulip pint of Guinness!)
def build_gaa_fan():
    reset_scene()
    build_realistic_person(
        skin_col=(0.91, 0.72, 0.59),
        hair_col=(0.44, 0.21, 0.09),
        top_col=(0.04, 0.40, 0.17),
        top_rough=0.58,
        pants_col=(0.13, 0.17, 0.28),
        shoe_col=(0.20, 0.15, 0.11),
        torso_width=1.10,
        stripe_col=(0.92, 0.74, 0.12),
        sleeve_stripe_col=(0.92, 0.74, 0.12),
        collar_col=(0.94, 0.94, 0.96),
        arm_pose="pint",
        leg_pose="walk",
    )
    # Authentic tulip-shaped pint glass of Guinness
    m_stout = make_mat("GuinnessBlack", (0.025, 0.015, 0.015), roughness=0.08, metallic=0.1)
    m_foam = make_mat("GuinnessHead", (0.96, 0.93, 0.85), roughness=0.55)
    add_cone("PintLower", (0.28, -0.35, 1.29), 0.036, 0.046, 0.11, m_stout, verts=20)
    add_cone("PintUpper", (0.28, -0.35, 1.375), 0.046, 0.042, 0.06, m_stout, verts=20)
    add_cyl("PintHead", (0.28, -0.35, 1.418), 0.043, 0.032, m_foam, verts=20)
    add_sphere("PintDome", (0.28, -0.35, 1.434), 0.041, m_foam, scale=(1, 1, 0.28))
    export_glb("gaa_pub_fan.glb")


# 6. DUBLIN NIGHT-OUT PARTYGOER (Playful magenta evening blazer/outfit & gold metallic clutch)
def build_nightout():
    reset_scene()
    build_realistic_person(
        skin_col=(0.89, 0.69, 0.56),
        hair_col=(0.78, 0.62, 0.28),
        top_col=(0.82, 0.12, 0.46),
        top_rough=0.45,
        pants_col=(0.09, 0.08, 0.11),
        shoe_col=(0.82, 0.12, 0.46),
        shoe_rough=0.28,
        torso_width=1.06,
        collar_col=(0.14, 0.06, 0.10),
        arm_pose="bag",
        leg_pose="walk",
    )
    m_gold = make_mat("ClutchGold", (0.92, 0.76, 0.22), roughness=0.22, metallic=0.88)
    add_box("Clutch", (0.34, -0.06, 0.80), (0.08, 0.24, 0.15), m_gold, bevel=0.02)
    export_glb("nightout_crew.glb")


# 7. DELIVERY RIDER ON E-BIKE (Full diamond frame, spoked wheels, mudguards, helmet, reflective teal cube!)
def build_delivery_ebike():
    reset_scene()
    m_frame = make_mat("BikeFrame", (0.08, 0.09, 0.11), roughness=0.28, metallic=0.86)
    m_metal = make_mat("BikeMetal", (0.72, 0.74, 0.76), roughness=0.22, metallic=0.92)
    m_tire = make_mat("Tire", (0.05, 0.05, 0.06), roughness=0.88)
    m_teal = make_mat("DeliverooTeal", (0.0, 0.76, 0.70), roughness=0.38, emission=(0.0, 0.55, 0.50), em_str=0.28)
    m_silver = make_mat("ReflectiveStrip", (0.90, 0.94, 0.98), roughness=0.2, metallic=0.8, emission=(0.8, 0.9, 1.0), em_str=0.6)
    m_light = make_mat("Headlight", (1.0, 0.96, 0.82), roughness=0.1, emission=(1.0, 0.95, 0.75), em_str=7.5)
    m_tail = make_mat("TailLight", (1.0, 0.10, 0.08), roughness=0.1, emission=(1.0, 0.08, 0.05), em_str=4.5)

    # Spoked wheels
    add_spoked_wheel("FrontWheel", (0, -0.68, 0.34), 0.31, 0.07, m_tire, m_metal, spokes=10)
    add_spoked_wheel("RearWheel", (0, 0.68, 0.34), 0.31, 0.07, m_tire, m_metal, spokes=10)

    # Diamond e-bike frame + battery + mudguards
    bb = (0, 0.14, 0.36)
    seat_top = (0, 0.24, 0.76)
    head_top = (0, -0.44, 0.88)
    head_bot = (0, -0.50, 0.68)
    front_axle = (0, -0.68, 0.34)
    rear_axle = (0, 0.68, 0.34)

    add_limb_segment("DownTube", bb, head_bot, 0.036, 0.034, m_frame)
    add_limb_segment("TopTube", seat_top, head_top, 0.026, 0.026, m_frame)
    add_limb_segment("SeatTube", bb, seat_top, 0.028, 0.026, m_frame)
    add_limb_segment("ForkL", (-0.06, -0.50, 0.68), (-0.06, -0.68, 0.34), 0.020, 0.016, m_frame)
    add_limb_segment("ForkR", (0.06, -0.50, 0.68), (0.06, -0.68, 0.34), 0.020, 0.016, m_frame)
    add_limb_segment("ChainStayL", (-0.06, 0.14, 0.36), (-0.06, 0.68, 0.34), 0.018, 0.015, m_frame)
    add_limb_segment("ChainStayR", (0.06, 0.14, 0.36), (0.06, 0.68, 0.34), 0.018, 0.015, m_frame)
    add_limb_segment("SeatStayL", (-0.06, 0.24, 0.74), (-0.06, 0.68, 0.34), 0.015, 0.013, m_frame)
    add_limb_segment("SeatStayR", (0.06, 0.24, 0.74), (0.06, 0.68, 0.34), 0.015, 0.013, m_frame)
    add_box("BatteryPack", (0, -0.18, 0.56), (0.11, 0.38, 0.12), m_frame, rot=(0.45, 0, 0), bevel=0.02)
    add_box("Saddle", (0, 0.24, 0.80), (0.16, 0.28, 0.06), m_tire, bevel=0.02)
    add_cyl("Stem", (0, -0.44, 0.96), 0.022, 0.22, m_metal)
    add_cyl("Handlebar", (0, -0.44, 1.06), 0.018, 0.68, m_metal, rot=(0, math.pi / 2, 0))
    add_sphere("Headlight", (0, -0.58, 0.95), 0.055, m_light)
    add_box("TailLight", (0, 0.78, 0.72), (0.08, 0.04, 0.05), m_tail, bevel=0.01)

    # Seated rider wearing helmet
    build_realistic_person(
        offset=(0, 0.08, 0.06),
        skin_col=(0.66, 0.46, 0.32),
        hair_col=(0.06, 0.05, 0.04),
        top_col=(0.06, 0.15, 0.24),
        top_rough=0.45,
        pants_col=(0.10, 0.11, 0.14),
        hat_col=(0.12, 0.16, 0.20),
        arm_pose="bike",
        leg_pose="seated",
    )
    # Detailed teal square thermal delivery backpack w/ reflective safety strips
    add_box("DeliveryCube", (0, 0.42, 1.24), (0.48, 0.42, 0.52), m_teal, bevel=0.04)
    add_box("RefStripBack", (0, 0.635, 1.24), (0.42, 0.014, 0.05), m_silver, bevel=0.003)
    add_box("RefStripTop", (0, 0.42, 1.505), (0.42, 0.05, 0.014), m_silver, bevel=0.003)
    for sx in (-0.245, 0.245):
        add_box(f"RefStripSide_{sx}", (sx, 0.42, 1.24), (0.014, 0.36, 0.05), m_silver, bevel=0.003)
    export_glb("delivery_ebike.glb")


# 8. DUBLIN BUSKER MUSICIAN (Figure-8 acoustic guitar, strap, amp w/ grille, open coin case)
def build_busker():
    reset_scene()
    build_realistic_person(
        skin_col=(0.89, 0.72, 0.59),
        hair_col=(0.24, 0.15, 0.09),
        top_col=(0.14, 0.27, 0.52),
        top_rough=0.72,
        pants_col=(0.10, 0.12, 0.16),
        hat_col=(0.18, 0.12, 0.08),
        cap_brim=True,
        arm_pose="guitar",
        leg_pose="stand",
    )
    m_wood = make_mat("GuitarWood", (0.72, 0.42, 0.16), roughness=0.34)
    m_dark = make_mat("GuitarHole", (0.08, 0.04, 0.02), roughness=0.7)
    m_neck = make_mat("NeckWood", (0.22, 0.12, 0.06), roughness=0.45)
    m_amp = make_mat("AmpBox", (0.08, 0.08, 0.10), roughness=0.72)
    m_grille = make_mat("AmpGrille", (0.22, 0.22, 0.24), roughness=0.5, metallic=0.45)
    m_velvet = make_mat("CaseVelvet", (0.45, 0.05, 0.08), roughness=0.88)
    m_gold = make_mat("Coins", (0.94, 0.78, 0.20), roughness=0.2, metallic=0.92)

    # Proper figure-8 acoustic guitar body + soundhole + neck + headstock
    add_cyl("GuitarLowerBout", (0.08, -0.24, 1.07), 0.16, 0.085, m_wood, rot=(math.pi / 2, 0, 0), verts=20)
    add_cyl("GuitarUpperBout", (-0.06, -0.24, 1.15), 0.125, 0.085, m_wood, rot=(math.pi / 2, 0, 0), verts=20)
    add_cyl("SoundHole", (-0.01, -0.285, 1.11), 0.055, 0.01, m_dark, rot=(math.pi / 2, 0, 0), verts=16)
    add_box("Bridge", (0.09, -0.286, 1.06), (0.022, 0.012, 0.10), m_dark, rot=(0, -0.5, 0), bevel=0.002)
    add_limb_segment("GuitarNeck", (-0.12, -0.25, 1.19), (-0.42, -0.25, 1.38), 0.025, 0.022, m_neck, verts=10)
    add_box("Headstock", (-0.46, -0.25, 1.40), (0.10, 0.028, 0.062), m_neck, rot=(0, -0.55, 0), bevel=0.005)

    # Portable black amp w/ grille & speaker cone
    add_box("AmpCabinet", (-0.64, -0.14, 0.29), (0.44, 0.32, 0.58), m_amp, bevel=0.025)
    add_box("AmpGrilleFace", (-0.64, -0.305, 0.26), (0.36, 0.02, 0.42), m_grille, bevel=0.005)

    # Open velvet guitar case with coins on pavement
    add_box("CaseShell", (0.62, -0.22, 0.06), (0.58, 0.38, 0.11), m_amp, bevel=0.02)
    add_box("CaseVelvet", (0.62, -0.22, 0.115), (0.52, 0.32, 0.02), m_velvet, bevel=0.005)
    for cx in (0.48, 0.60, 0.72):
        add_cyl(f"Coin_{cx}", (cx, -0.22, 0.13), 0.032, 0.01, m_gold, verts=12)
    export_glb("busker_musician.glb")


# 9. DUBLIN STREET SLEEPER (Quilted sleeping bag on cardboard mat, pillow, rucksack, coffee cup)
def build_sleeper():
    reset_scene()
    m_card = make_mat("Cardboard", (0.54, 0.40, 0.24), roughness=0.92)
    m_bag = make_mat("SleepingBag", (0.12, 0.25, 0.38), roughness=0.82)
    m_lining = make_mat("Lining", (0.28, 0.34, 0.40), roughness=0.88)
    m_skin = make_mat("Skin", (0.86, 0.68, 0.56), roughness=0.58)
    m_beanie = make_mat("Beanie", (0.30, 0.18, 0.14), roughness=0.88)
    m_pack = make_mat("OldPack", (0.22, 0.22, 0.18), roughness=0.86)
    m_cup = make_mat("Cup", (0.90, 0.90, 0.92), roughness=0.38)

    add_box("CardboardMat", (0, 0, 0.018), (0.96, 1.90, 0.035), m_card, bevel=0.005)
    add_sphere("SleepingBagBody", (0, 0.14, 0.20), 0.28, m_bag, scale=(1.05, 2.55, 0.72))
    add_torus("BagCollar", (0, -0.46, 0.21), 0.22, 0.05, m_lining, rot=(math.pi / 2, 0, 0), major_seg=20, minor_seg=8)
    add_box("RucksackPillow", (0, -0.68, 0.10), (0.42, 0.30, 0.16), m_pack, bevel=0.04)
    add_sphere("Head", (0, -0.66, 0.24), 0.135, m_skin, scale=(0.94, 1.04, 0.98))
    add_sphere("Beanie", (0, -0.71, 0.27), 0.142, m_beanie, scale=(0.96, 1.02, 0.78))
    add_cyl("CoffeeCup", (0.38, -0.58, 0.08), 0.052, 0.125, m_cup, verts=16)
    export_glb("street_sleeper.glb")


# 10. DUBLIN HORSE & JAUNTING CARRIAGE (Anatomical horse, spoked wheels, warm brass lanterns, driver!)
def build_horse_carriage():
    reset_scene()
    m_horse = make_mat("HorseCoat", (0.28, 0.15, 0.08), roughness=0.58)
    m_hoof = make_mat("Hoof", (0.07, 0.06, 0.05), roughness=0.45)
    m_mane = make_mat("HorseMane", (0.06, 0.04, 0.03), roughness=0.82)
    m_wood = make_mat("CarriageWood", (0.34, 0.13, 0.07), roughness=0.38)
    m_brass = make_mat("CarriageBrass", (0.88, 0.68, 0.20), roughness=0.22, metallic=0.92)
    m_lantern = make_mat("CarriageGlow", (1.0, 0.84, 0.45), roughness=0.1, emission=(1.0, 0.82, 0.40), em_str=9.0)
    m_seat = make_mat("LeatherSeat", (0.14, 0.05, 0.04), roughness=0.38)
    m_wheel = make_mat("WheelRim", (0.10, 0.08, 0.07), roughness=0.48, metallic=0.45)

    # Sculpted anatomical horse facing -Y
    add_sphere("HorseBarrel", (0, -1.55, 1.28), 0.34, m_horse, scale=(0.95, 1.95, 1.05))
    add_sphere("HorseChest", (0, -2.02, 1.32), 0.30, m_horse, scale=(0.92, 1.05, 1.05))
    add_sphere("HorseRump", (0, -1.04, 1.32), 0.32, m_horse, scale=(0.98, 1.08, 1.05))
    add_limb_segment("HorseNeck", (0, -2.08, 1.42), (0, -2.42, 1.88), 0.22, 0.13, m_horse)
    add_limb_segment("HorseHead", (0, -2.42, 1.90), (0, -2.84, 1.72), 0.14, 0.095, m_horse)
    for ex in (-0.075, 0.075):
        add_cone(f"Ear_{ex}", (ex, -2.38, 2.04), 0.032, 0.008, 0.14, m_horse, rot=(0.2, 0, 0))
    add_box("HorseMane", (0, -2.20, 1.74), (0.07, 0.46, 0.28), m_mane, rot=(-0.62, 0, 0), bevel=0.02)
    add_limb_segment("HorseTail", (0, -0.78, 1.32), (0, -0.60, 0.72), 0.065, 0.035, m_mane)
    # Articulated legs + hooves
    for lx in (-0.21, 0.21):
        for ly, is_front in ((-2.02, True), (-1.04, False)):
            knee_y = ly + (0.04 if is_front else -0.05)
            add_limb_segment(f"HUpLeg_{lx}_{ly}", (lx, ly, 1.15), (lx, knee_y, 0.62), 0.10, 0.065, m_horse)
            add_limb_segment(f"HLowLeg_{lx}_{ly}", (lx, knee_y, 0.62), (lx, ly, 0.09), 0.060, 0.048, m_horse)
            add_cyl(f"Hoof_{lx}_{ly}", (lx, ly - 0.02, 0.05), 0.065, 0.10, m_hoof, verts=12)

    # Harness shafts + leather collar + reins
    add_torus("HorseCollar", (0, -2.14, 1.44), 0.24, 0.045, m_seat, rot=(math.radians(65), 0, 0), major_seg=20, minor_seg=8)
    for sx in (-0.42, 0.42):
        add_limb_segment(f"Shaft_{sx}", (sx * 0.7, -2.05, 1.32), (sx, 0.35, 0.92), 0.028, 0.028, m_wood, verts=10)
        add_limb_segment(f"Rein_{sx}", (sx * 0.35, -2.72, 1.72), (sx * 0.45, 0.45, 1.52), 0.011, 0.011, m_seat, verts=8)

    # Detailed wooden Dublin jaunting carriage
    add_box("CarriageFloor", (0, 1.15, 0.82), (1.42, 2.02, 0.16), m_wood, bevel=0.03)
    add_box("CarriageBack", (0, 2.08, 1.48), (1.42, 0.14, 1.22), m_wood, bevel=0.03)
    add_box("DriverBench", (0, 0.42, 1.16), (1.28, 0.46, 0.16), m_seat, bevel=0.04)
    add_box("RearBench", (0, 1.70, 1.18), (1.30, 0.52, 0.24), m_seat, bevel=0.04)
    add_box("CarriageCanopy", (0, 1.25, 2.34), (1.52, 2.12, 0.12), m_seat, bevel=0.045)
    add_box("CanopyTrim", (0, 1.25, 2.28), (1.55, 2.15, 0.04), m_brass, bevel=0.01)
    for px in (-0.68, 0.68):
        for py in (0.35, 2.02):
            add_cyl(f"BrassPost_{px}_{py}", (px, py, 1.58), 0.030, 1.46, m_brass, verts=12)
        # Glowing front brass carriage lanterns!
        add_box(f"LanternFrame_{px}", (px * 1.06, 0.20, 1.62), (0.14, 0.14, 0.24), m_brass, bevel=0.015)
        add_sphere(f"LanternBulb_{px}", (px * 1.06, 0.20, 1.62), 0.06, m_lantern)

    # 4 genuine spoked wheels!
    for wx in (-0.82, 0.82):
        add_spoked_wheel(f"FrontWheel_{wx}", (wx, 0.48, 0.52), 0.49, 0.08, m_wheel, m_wood, spokes=8)
        add_spoked_wheel(f"RearWheel_{wx}", (wx, 1.85, 0.62), 0.59, 0.08, m_wheel, m_wood, spokes=8)

    # Seated carriage driver in flat cap holding reins
    build_realistic_person(
        offset=(0, 0.48, 0.52),
        skin_col=(0.89, 0.72, 0.59),
        top_col=(0.20, 0.24, 0.18),
        pants_col=(0.14, 0.14, 0.16),
        hat_col=(0.24, 0.20, 0.15),
        cap_brim=True,
        scarf_col=(0.55, 0.12, 0.12),
        arm_pose="reins",
        leg_pose="seated",
        prefix="Drv",
    )
    export_glb("horse_carriage.glb")


# 11. HORSE POOP (Textured organic manure pile jump hazard)
def build_horse_poop():
    reset_scene()
    m_poop = make_mat("HorseManure", (0.24, 0.15, 0.07), roughness=0.80)
    m_poop2 = make_mat("HorseManureDark", (0.17, 0.10, 0.04), roughness=0.85)
    add_sphere("BaseMound", (0, 0, 0.09), 0.30, m_poop, scale=(1.22, 1.04, 0.42))
    add_sphere("MidMound", (0.04, -0.02, 0.20), 0.20, m_poop2, scale=(1.05, 1.0, 0.52))
    add_sphere("TopMound", (0.02, 0.0, 0.30), 0.11, m_poop, scale=(1.0, 1.0, 0.68))
    add_sphere("SideDrop1", (-0.28, 0.16, 0.06), 0.10, m_poop2, scale=(1.1, 0.9, 0.48))
    add_sphere("SideDrop2", (0.26, -0.18, 0.05), 0.085, m_poop, scale=(1.0, 1.2, 0.45))
    export_glb("horse_poop.glb")


# 12. SEAGULL EATING FOOD (Layered wings w/ black tips, tail feathers, webbed feet, open chip box)
def build_seagull_eating():
    reset_scene()
    m_white = make_mat("White", (0.95, 0.96, 0.98), roughness=0.52)
    m_grey = make_mat("Grey", (0.46, 0.51, 0.56), roughness=0.58)
    m_black = make_mat("BlackTip", (0.08, 0.08, 0.10), roughness=0.6)
    m_beak = make_mat("Orange", (0.94, 0.56, 0.06), roughness=0.36)
    m_eye = make_mat("Eye", (0.05, 0.05, 0.06), roughness=0.1)
    m_box = make_mat("ChipBox", (0.92, 0.90, 0.84), roughness=0.78)
    m_chip = make_mat("Chips", (0.90, 0.72, 0.20), roughness=0.65)

    # Open takeaway chip box filled with golden chips
    add_box("ChipBoxBase", (0, -0.38, 0.05), (0.34, 0.26, 0.09), m_box, bevel=0.012)
    add_box("ChipBoxLid", (0, -0.54, 0.14), (0.34, 0.22, 0.018), m_box, rot=(1.05, 0, 0), bevel=0.005)
    for i, (cx, cy, rot_z) in enumerate([(-0.08, -0.36, 0.2), (0.0, -0.39, -0.3), (0.08, -0.35, 0.5), (-0.04, -0.42, 0.9), (0.05, -0.41, -0.7)]):
        add_box(f"Chip_{i}", (cx, cy, 0.115), (0.035, 0.14, 0.028), m_chip, rot=(0.1, 0.1, rot_z), bevel=0.006)

    # Sculpted gull leaning down to peck
    add_sphere("Body", (0, 0.12, 0.34), 0.19, m_white, scale=(0.82, 1.50, 0.78))
    add_sphere("Tail", (0, 0.42, 0.38), 0.12, m_white, scale=(0.75, 1.15, 0.22))
    add_sphere("WingL", (-0.15, 0.15, 0.36), 0.15, m_grey, scale=(0.30, 1.45, 0.62))
    add_sphere("WingR", (0.15, 0.15, 0.36), 0.15, m_grey, scale=(0.30, 1.45, 0.62))
    add_sphere("WingTipL", (-0.14, 0.34, 0.38), 0.075, m_black, scale=(0.32, 1.15, 0.45))
    add_sphere("WingTipR", (0.14, 0.34, 0.38), 0.075, m_black, scale=(0.32, 1.15, 0.45))
    add_limb_segment("Neck", (0, -0.02, 0.36), (0, -0.15, 0.30), 0.09, 0.07, m_white)
    add_sphere("Head", (0, -0.16, 0.29), 0.105, m_white, scale=(0.90, 1.12, 0.92))
    for sx in (-0.068, 0.068):
        add_sphere(f"GullEye_{sx}", (sx, -0.20, 0.32), 0.014, m_eye)
    add_cone("Beak", (0, -0.30, 0.21), 0.032, 0.008, 0.17, m_beak, rot=(1.95, 0, 0), verts=12)
    for lx in (-0.065, 0.065):
        add_cyl(f"Leg_{lx}", (lx, 0.10, 0.12), 0.015, 0.24, m_beak, verts=10)
        add_box(f"Foot_{lx}", (lx, 0.06, 0.012), (0.065, 0.095, 0.022), m_beak, bevel=0.006)
    export_glb("seagull_eating.glb")


build_player()
build_elder()
build_diverse()
build_tracksuit_lad()
build_gaa_fan()
build_nightout()
build_delivery_ebike()
build_busker()
build_sleeper()
build_horse_carriage()
build_horse_poop()
build_seagull_eating()
print("ALL 12 UPGRADED REALISTIC DUBLIN CAST GLBS EXPORTED CLEANLY!")
