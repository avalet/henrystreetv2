import os
import math
import bpy

ROOT = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash"
FACADES_DIR = os.path.join(ROOT, "assets", "facades")
PAVING_DIR = os.path.join(ROOT, "assets", "textures", "paving")
HDRI_PATH = os.path.join(ROOT, "assets", "hdri", "evening_street_2k.hdr")
BLENDER_DIR = os.path.join(ROOT, "blender")
UNITY_DIR = os.path.join(ROOT, "unity_export")
os.makedirs(BLENDER_DIR, exist_ok=True)
os.makedirs(UNITY_DIR, exist_ok=True)

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene

# --- COLLECTIONS FOR CLEAN UNITY & BLENDER ORGANIZATION ---
def make_col(name):
    c = bpy.data.collections.new(name)
    scene.collection.children.link(c)
    return c

col_street = make_col("01_Street_Paving")
col_north = make_col("02_Buildings_North_Penneys_Ilac")
col_south = make_col("03_Buildings_South_Arnotts_GPO")
col_furn = make_col("04_Street_Furniture_Dublin")
col_spire = make_col("05_Landmarks_Spire")
col_cam = make_col("06_Cameras_Lighting")

def link_to(obj, col):
    for c in list(obj.users_collection):
        c.objects.unlink(obj)
    col.objects.link(obj)

# --- WORLD HDRI (BLUE-HOUR POST-RAIN DUBLIN) ---
world = bpy.data.worlds.new("Dublin_Dusk_World")
scene.world = world
world.use_nodes = True
wn = world.node_tree.nodes
wl = world.node_tree.links
wn.clear()
w_out = wn.new("ShaderNodeOutputWorld")
w_bg = wn.new("ShaderNodeBackground")
w_bg.inputs["Strength"].default_value = 0.75
if os.path.exists(HDRI_PATH):
    w_env = wn.new("ShaderNodeTexEnvironment")
    w_env.image = bpy.data.images.load(HDRI_PATH)
    wl.new(w_env.outputs["Color"], w_bg.inputs["Color"])
else:
    w_bg.inputs["Color"].default_value = (0.06, 0.09, 0.16, 1.0)
wl.new(w_bg.outputs["Background"], w_out.inputs["Surface"])

# --- PBR MATERIALS ---
def make_pbr_mat(name, color=(0.5, 0.5, 0.5), roughness=0.5, metallic=0.0, emission=None, em_str=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    bsdf = m.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission and em_str > 0:
        if "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
            bsdf.inputs["Emission Strength"].default_value = em_str
    return m

def make_wet_granite_mat():
    m = bpy.data.materials.new("Dublin_Wet_Granite_Paving")
    m.use_nodes = True
    n = m.node_tree.nodes
    l = m.node_tree.links
    bsdf = n.get("Principled BSDF")

    tex_coord = n.new("ShaderNodeTexCoord")
    mapping = n.new("ShaderNodeMapping")
    mapping.inputs["Scale"].default_value = (5.0, 42.0, 1.0)
    l.new(tex_coord.outputs["UV"], mapping.inputs["Vector"])

    diff_p = os.path.join(PAVING_DIR, "diff.jpg")
    nor_p = os.path.join(PAVING_DIR, "nor.jpg")
    rough_p = os.path.join(PAVING_DIR, "rough.jpg")

    if os.path.exists(diff_p):
        t_diff = n.new("ShaderNodeTexImage")
        t_diff.image = bpy.data.images.load(diff_p)
        l.new(mapping.outputs["Vector"], t_diff.inputs["Vector"])
        # Slightly darken for wet granite look
        hue = n.new("ShaderNodeHueSaturation")
        hue.inputs["Value"].default_value = 0.62
        l.new(t_diff.outputs["Color"], hue.inputs["Color"])
        l.new(hue.outputs["Color"], bsdf.inputs["Base Color"])

    if os.path.exists(rough_p):
        t_rough = n.new("ShaderNodeTexImage")
        t_rough.image = bpy.data.images.load(rough_p)
        t_rough.image.colorspace_settings.name = "Non-Color"
        l.new(mapping.outputs["Vector"], t_rough.inputs["Vector"])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.25
        ramp.color_ramp.elements[0].color = (0.04, 0.04, 0.04, 1.0)  # mirror-wet puddles
        ramp.color_ramp.elements[1].position = 0.85
        ramp.color_ramp.elements[1].color = (0.38, 0.38, 0.38, 1.0)  # damp granite
        l.new(t_rough.outputs["Color"], ramp.inputs["Fac"])
        l.new(ramp.outputs["Color"], bsdf.inputs["Roughness"])
    else:
        bsdf.inputs["Roughness"].default_value = 0.16

    if os.path.exists(nor_p):
        t_nor = n.new("ShaderNodeTexImage")
        t_nor.image = bpy.data.images.load(nor_p)
        t_nor.image.colorspace_settings.name = "Non-Color"
        l.new(mapping.outputs["Vector"], t_nor.inputs["Vector"])
        nmap = n.new("ShaderNodeNormalMap")
        nmap.inputs["Strength"].default_value = 0.9
        l.new(t_nor.outputs["Color"], nmap.inputs["Color"])
        l.new(nmap.outputs["Normal"], bsdf.inputs["Normal"])

    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.65
        bsdf.inputs["Coat Roughness"].default_value = 0.06
    return m

def make_facade_mat(name, img_filename, em_strength=1.35):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    n = m.node_tree.nodes
    l = m.node_tree.links
    bsdf = n.get("Principled BSDF")
    bsdf.inputs["Roughness"].default_value = 0.68

    p = os.path.join(FACADES_DIR, img_filename)
    if os.path.exists(p):
        t = n.new("ShaderNodeTexImage")
        t.image = bpy.data.images.load(p)
        l.new(t.outputs["Color"], bsdf.inputs["Base Color"])

        # Isolate bright lit shop windows for warm glow
        rgb2bw = n.new("ShaderNodeRGBToBW")
        l.new(t.outputs["Color"], rgb2bw.inputs["Color"])
        ramp = n.new("ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.56
        ramp.color_ramp.elements[0].color = (0.0, 0.0, 0.0, 1.0)
        ramp.color_ramp.elements[1].position = 0.88
        ramp.color_ramp.elements[1].color = (1.0, 1.0, 1.0, 1.0)
        l.new(rgb2bw.outputs["Val"], ramp.inputs["Fac"])

        mul = n.new("ShaderNodeMix")
        mul.data_type = "RGBA"
        mul.blend_type = "MULTIPLY"
        mul.inputs["Factor"].default_value = 1.0
        l.new(t.outputs["Color"], mul.inputs[6])
        l.new(ramp.outputs["Color"], mul.inputs[7])
        if "Emission Color" in bsdf.inputs:
            l.new(mul.outputs[2], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = em_strength
    return m

mat_granite = make_wet_granite_mat()
mat_kerb = make_pbr_mat("Dublin_Granite_Kerb", (0.48, 0.49, 0.50), roughness=0.32)
mat_iron = make_pbr_mat("Dublin_Cast_Iron", (0.04, 0.05, 0.06), roughness=0.28, metallic=0.92)
mat_brass = make_pbr_mat("Dublin_Brass", (0.85, 0.66, 0.22), roughness=0.22, metallic=0.9)
mat_lantern = make_pbr_mat("Lantern_Warm_Bulb", (1.0, 0.82, 0.45), roughness=0.1, emission=(1.0, 0.78, 0.36), em_str=14.0)
mat_glass_canopy = make_pbr_mat("Arnotts_Canopy_Glass", (0.72, 0.82, 0.88), roughness=0.08, metallic=0.15)
mat_mass = make_pbr_mat("Building_Back_Mass", (0.14, 0.13, 0.14), roughness=0.85)
mat_cornice = make_pbr_mat("Portland_Stone_Cornice", (0.68, 0.65, 0.60), roughness=0.62)
mat_steel = make_pbr_mat("Spire_Stainless_Steel", (0.86, 0.89, 0.92), roughness=0.14, metallic=0.98)
mat_beacon = make_pbr_mat("Spire_Red_Beacon", (1.0, 0.08, 0.05), roughness=0.1, emission=(1.0, 0.08, 0.05), em_str=25.0)
mat_stall_red = make_pbr_mat("Stall_Canopy_Red", (0.65, 0.08, 0.09), roughness=0.65)
mat_stall_wood = make_pbr_mat("Stall_Wood", (0.38, 0.24, 0.13), roughness=0.7)
mat_flower_1 = make_pbr_mat("Flowers_Yellow", (0.95, 0.78, 0.12), roughness=0.55)
mat_flower_2 = make_pbr_mat("Flowers_Pink", (0.88, 0.22, 0.46), roughness=0.55)

fac_arnotts = make_facade_mat("Facade_Arnotts", "facade_arnotts.jpg", 1.8)
fac_penneys = make_facade_mat("Facade_Penneys", "facade_penneys.jpg", 1.7)
fac_georgian = make_facade_mat("Facade_Georgian", "facade_georgian.jpg", 1.6)
fac_stone = make_facade_mat("Facade_Stone_Ilac_Jervis", "facade_stone.jpg", 1.5)

# --- 1. HENRY STREET PEDESTRIANIZED GRANITE CORRIDOR (Y runs East toward The Spire!) ---
STREET_W = 14.0
STREET_LEN = 160.0

bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 68.0, 0.0))
road = bpy.context.active_object
road.name = "HenryStreet_Granite_Paving"
road.scale = (STREET_W, STREET_LEN, 1.0)
bpy.ops.object.transform_apply(scale=True)
road.data.materials.append(mat_granite)
link_to(road, col_street)

# Raised granite kerbs along both shopfronts
for side, label in [(-1, "North"), (1, "South")]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(side * (STREET_W / 2 - 0.35), 68.0, 0.04))
    k = bpy.context.active_object
    k.name = f"Granite_Kerb_{label}"
    k.scale = (0.7, STREET_LEN, 0.08)
    bpy.ops.object.transform_apply(scale=True)
    k.data.materials.append(mat_kerb)
    link_to(k, col_street)

# --- 2. REAL HENRY STREET ARCHITECTURE (NORTH & SOUTH SIDES) ---
def add_building_block(name, side, y_center, width, height, facade_mat, col, has_canopy=False):
    # Facade plane facing into street (side=-1 -> faces +X; side=+1 -> faces -X)
    x_face = side * (STREET_W / 2)
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(x_face, y_center, height / 2))
    f = bpy.context.active_object
    f.name = f"{name}_Facade"
    f.scale = (width, height, 1.0)
    f.rotation_euler = (math.pi / 2, 0.0, math.pi / 2 if side == -1 else -math.pi / 2)
    bpy.ops.object.transform_apply(scale=True)
    f.data.materials.append(facade_mat)
    link_to(f, col)

    # Solid 3D building mass behind facade (depth 12m)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_face + side * 6.05, y_center, height / 2 + 0.15))
    b = bpy.context.active_object
    b.name = f"{name}_Mass"
    b.scale = (12.0, width, height + 0.3)
    bpy.ops.object.transform_apply(scale=True)
    b.data.materials.append(mat_mass)
    link_to(b, col)

    # Projecting Portland stone roofline cornice
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_face - side * 0.25, y_center, height + 0.12))
    c = bpy.context.active_object
    c.name = f"{name}_Cornice"
    c.scale = (0.65, width, 0.38)
    bpy.ops.object.transform_apply(scale=True)
    c.data.materials.append(mat_cornice)
    link_to(c, col)

    # Arnotts iconic Victorian glass-and-cast-iron overhanging street canopy!
    if has_canopy:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_face - side * 1.15, y_center, 3.65))
        can = bpy.context.active_object
        can.name = f"{name}_Entrance_Canopy"
        can.scale = (2.3, width * 0.88, 0.12)
        bpy.ops.object.transform_apply(scale=True)
        can.data.materials.append(mat_glass_canopy)
        link_to(can, col)
        # Canopy iron trim rail
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_face - side * 2.28, y_center, 3.65))
        trim = bpy.context.active_object
        trim.name = f"{name}_Canopy_Fascia"
        trim.scale = (0.12, width * 0.88, 0.26)
        bpy.ops.object.transform_apply(scale=True)
        trim.data.materials.append(mat_iron)
        link_to(trim, col)

SEG_LEN = 22.0
# North side (Left when looking East toward The Spire): Penneys, Ilac Centre, Georgian Shops, Stone Block
north_layout = [
    ("Penneys_MarySt", fac_penneys, False),
    ("Ilac_Centre_Entrance", fac_stone, False),
    ("HenrySt_Georgian_North1", fac_georgian, False),
    ("HenrySt_North_Retail", fac_stone, False),
    ("HenrySt_Georgian_North2", fac_georgian, False),
    ("OConnell_Corner_North", fac_arnotts, False),
]
# South side (Right when looking East toward The Spire): Arnotts (double block w/ canopy!), Georgian Shops, GPO flank
south_layout = [
    ("Arnotts_West_Wing", fac_arnotts, True),
    ("Arnotts_Main_HenrySt", fac_arnotts, True),
    ("HenrySt_Georgian_South1", fac_georgian, False),
    ("Jervis_South_Arcade", fac_stone, False),
    ("HenrySt_Georgian_South2", fac_georgian, False),
    ("GPO_HenrySt_Flank", fac_stone, False),
]

for i, (nm, mat, canopy) in enumerate(north_layout):
    add_building_block(nm, -1, 10.0 + i * SEG_LEN, SEG_LEN, 12.6, mat, col_north, has_canopy=canopy)

for i, (nm, mat, canopy) in enumerate(south_layout):
    add_building_block(nm, 1, 10.0 + i * SEG_LEN, SEG_LEN, 12.8, mat, col_south, has_canopy=canopy)

# --- 3. DUBLIN STREET FURNITURE: ORNATE LAMPPOSTS, BOLLARDS & HENRY ST FLOWER STALLS ---
def add_dublin_lamp(idx, x, y):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.18, depth=0.9, location=(x, y, 0.45))
    base = bpy.context.active_object
    base.name = f"DublinLamp_Base_{idx}"
    base.data.materials.append(mat_iron)
    link_to(base, col_furn)

    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.075, depth=4.2, location=(x, y, 2.7))
    pole = bpy.context.active_object
    pole.name = f"DublinLamp_Pole_{idx}"
    pole.data.materials.append(mat_iron)
    link_to(pole, col_furn)

    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.14, radius2=0.25, depth=0.55, location=(x, y, 5.05))
    bulb = bpy.context.active_object
    bulb.name = f"DublinLamp_Lantern_{idx}"
    bulb.data.materials.append(mat_lantern)
    link_to(bulb, col_furn)

    bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=0.28, radius2=0.03, depth=0.24, location=(x, y, 5.42))
    cap = bpy.context.active_object
    cap.name = f"DublinLamp_Cap_{idx}"
    cap.data.materials.append(mat_iron)
    link_to(cap, col_furn)

    # Warm practical point light for first 8 lamps
    if idx < 10:
        ldata = bpy.data.lights.new(f"LampLight_{idx}", type="POINT")
        ldata.energy = 320.0
        ldata.color = (1.0, 0.72, 0.38)
        ldata.shadow_soft_size = 0.35
        lobj = bpy.data.objects.new(f"LampLight_{idx}", ldata)
        lobj.location = (x, y, 4.9)
        col_cam.objects.link(lobj)

lamp_i = 0
for y in range(6, 132, 18):
    add_dublin_lamp(lamp_i, -5.55, y); lamp_i += 1
    add_dublin_lamp(lamp_i, 5.55, y); lamp_i += 1

# Black cast-iron Dublin bollards
for bi, y in enumerate(range(4, 128, 9)):
    for side in (-1, 1):
        bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=0.09, depth=0.92, location=(side * 5.2, y, 0.46))
        bol = bpy.context.active_object
        bol.name = f"Dublin_Bollard_{bi}_{side}"
        bol.data.materials.append(mat_iron)
        link_to(bol, col_furn)

# Iconic Henry Street Flower & Wrapping Paper Stalls
for si, (sx, sy) in enumerate([(-4.3, 24.0), (4.2, 48.0), (-4.3, 76.0)]):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 0.48))
    base = bpy.context.active_object
    base.name = f"HenrySt_Stall_Table_{si}"
    base.scale = (1.4, 2.8, 0.96)
    bpy.ops.object.transform_apply(scale=True)
    base.data.materials.append(mat_stall_wood)
    link_to(base, col_furn)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx, sy, 2.45))
    roof = bpy.context.active_object
    roof.name = f"HenrySt_Stall_Canopy_{si}"
    roof.scale = (1.75, 3.1, 0.14)
    bpy.ops.object.transform_apply(scale=True)
    roof.data.materials.append(mat_stall_red)
    link_to(roof, col_furn)

    for fi, fy in enumerate((-0.9, -0.3, 0.3, 0.9)):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.26, location=(sx, sy + fy, 1.15))
        fl = bpy.context.active_object
        fl.name = f"Stall_Flowers_{si}_{fi}"
        fl.data.materials.append(mat_flower_1 if fi % 2 == 0 else mat_flower_2)
        link_to(fl, col_furn)

# --- 4. THE SPIRE OF DUBLIN (O'CONNELL STREET VISTA) ---
bpy.ops.mesh.primitive_cone_add(vertices=32, radius1=1.5, radius2=0.075, depth=120.0, location=(0.0, 165.0, 60.0))
spire = bpy.context.active_object
spire.name = "The_Spire_of_Dublin"
spire.data.materials.append(mat_steel)
link_to(spire, col_spire)

bpy.ops.mesh.primitive_uv_sphere_add(radius=0.35, location=(0.0, 165.0, 120.2))
beacon = bpy.context.active_object
beacon.name = "Spire_Beacon"
beacon.data.materials.append(mat_beacon)
link_to(beacon, col_spire)

# --- 5. STREET-LEVEL PLAYER CAMERA (GTA CHASE POV) ---
cam_data = bpy.data.cameras.new("HenrySt_GTA_Cam")
cam_data.lens = 28.0
cam_obj = bpy.data.objects.new("HenrySt_GTA_Cam", cam_data)
cam_obj.location = (0.0, 2.5, 2.15)
cam_obj.rotation_euler = (math.radians(88.5), 0.0, 0.0)
col_cam.objects.link(cam_obj)
scene.camera = cam_obj

# Soft dusk sky key light
sun_data = bpy.data.lights.new("Dusk_Key_Light", type="SUN")
sun_data.energy = 1.4
sun_data.color = (0.75, 0.85, 1.0)
sun_obj = bpy.data.objects.new("Dusk_Key_Light", sun_data)
sun_obj.rotation_euler = (math.radians(52), math.radians(18), math.radians(-25))
col_cam.objects.link(sun_obj)

# --- 6. PACK ALL TEXTURES & SAVE .BLEND + EXPORT UNITY FBX & GLB ---
bpy.ops.file.pack_all()
blend_out = os.path.join(BLENDER_DIR, "henry_street_dublin.blend")
bpy.ops.wm.save_as_mainfile(filepath=blend_out)
print(f"Saved Blender scene: {blend_out}")

fbx_out = os.path.join(UNITY_DIR, "HenryStreet_Environment.fbx")
bpy.ops.export_scene.fbx(
    filepath=fbx_out,
    use_selection=False,
    apply_scale_options="FBX_SCALE_ALL",
    path_mode="COPY",
    embed_textures=True,
    object_types={"MESH", "LIGHT", "CAMERA"},
)
print(f"Exported Unity FBX: {fbx_out}")

glb_out = os.path.join(UNITY_DIR, "HenryStreet_Environment.glb")
bpy.ops.export_scene.gltf(
    filepath=glb_out,
    export_format="GLB",
    use_selection=False,
    export_apply=True,
    export_materials="EXPORT",
)
print(f"Exported Unity/Web GLB: {glb_out}")

# --- 7. RENDER FAST HIGH-QUALITY EEVEE STREET-LEVEL PREVIEW ---
try:
    scene.render.engine = "BLENDER_EEVEE"
except Exception:
    scene.render.engine = "BLENDER_EEVEE_NEXT"

scene.render.resolution_x = 1280
scene.render.resolution_y = 720
scene.render.resolution_percentage = 100
scene.view_settings.view_transform = "AgX"
scene.view_settings.exposure = 0.15
preview_out = os.path.join(BLENDER_DIR, "henry_street_preview.png")
scene.render.filepath = preview_out
bpy.ops.render.render(write_still=True)
print(f"Rendered preview: {preview_out}")
