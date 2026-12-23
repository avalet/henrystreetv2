"""Build the Henry Street Dash human cast with MPFB2 (MakeHuman for Blender).

Each character gets:
  * real MakeHuman body + skin/hair/eyebrow/eyelash/clothes textures (CC0 system assets)
  * "game_engine" rig (Unreal-style bone names) with baked, in-place animations
  * props attached to bones (pint, guitar, delivery bag, shopping bag ...)
  * web-sized textures (<=1024px) and moderate decimation

Usage (headless):
  blender -b --factory-startup --python build_mpfb_cast.py -- [name ...]
"""
import os
import sys
import json
import math
import struct
import shutil
import traceback

import bpy
import numpy as np
from mathutils import Matrix, Vector

ROOT = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash"
OUT_DIR = os.path.join(ROOT, "assets", "humans")
TEX_TMP = os.path.join(ROOT, "_vendor", "tex_tmp")
LOG_PATH = os.path.join(ROOT, "_vendor", "humans_build_log.json")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(TEX_TMP, exist_ok=True)

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
ONLY = set(argv)

bpy.ops.preferences.addon_enable(module="bl_ext.user_default.mpfb")
from bl_ext.user_default.mpfb.services.humanservice import HumanService  # noqa: E402
from bl_ext.user_default.mpfb.services.exportservice import ExportService  # noqa: E402

LOG = {}
if os.path.exists(LOG_PATH):
    try:
        with open(LOG_PATH) as f:
            LOG = json.load(f)
    except Exception:
        LOG = {}


# ---------------------------------------------------------------------------
# Character specs
# ---------------------------------------------------------------------------
def pheno(gender, age, muscle=0.5, weight=0.5, height=0.5, proportions=0.55, cup=0.5, race=(0.0, 1.0, 0.0)):
    return {
        "gender": gender, "age": age, "muscle": muscle, "weight": weight,
        "proportions": proportions, "height": height, "cupsize": cup, "firmness": 0.5,
        "race": {"asian": race[0], "caucasian": race[1], "african": race[2]},
    }


CAST = {
    "player_dublin": dict(
        pheno=pheno(1.0, 0.44, muscle=0.6, weight=0.48, height=0.58, proportions=0.62),
        skin="young_caucasian_male.mhmat", hair="short02.mhclo", brows="eyebrow001.mhclo", lashes="eyelashes02.mhclo",
        clothes=["male_casualsuit05.mhclo", "shoes05.mhclo"],
        anims=[("Run", "run", 20), ("Duck", "duck", 16), ("Jump", "jump", 10), ("Punch", "punch", 10),
               ("Walk", "walk", 32), ("Idle", "idle", 90)],
    ),
    "pedestrian_elder": dict(
        pheno=pheno(1.0, 0.86, muscle=0.35, weight=0.55, height=0.46),
        skin="old_caucasian_male.mhmat", hair="short03.mhclo", brows="eyebrow006.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_elegantsuit01.mhclo", "fedora01.mhclo", "shoes01.mhclo"],
        anims=[("Walk", "walk_elder", 40), ("Idle", "idle", 90)],
    ),
    "pedestrian_diverse": dict(
        pheno=pheno(0.0, 0.5, muscle=0.5, weight=0.5, height=0.52, cup=0.55, race=(0.0, 0.0, 1.0)),
        skin="young_african_female.mhmat", hair="afro01.mhclo", brows="eyebrow010.mhclo", lashes="eyelashes03.mhclo",
        clothes=["female_elegantsuit01.mhclo", "shoes04.mhclo"],
        anims=[("Walk", "walk_bag", 32), ("Idle", "idle_bag", 90)], props=["shopping_bag"],
    ),
    "tracksuit_lad": dict(
        pheno=pheno(1.0, 0.30, muscle=0.52, weight=0.40, height=0.50, proportions=0.52),
        skin="young_caucasian_male2.mhmat", hair="short01.mhclo", brows="eyebrow002.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_casualsuit02.mhclo", "shoes05.mhclo"], recolor={"male_casualsuit02": "nike_grey"},
        anims=[("Walk", "walk_swagger", 30), ("Idle", "idle", 90)], props=["yup_pouch", "hood_down", "yup_fade_top"],
    ),
    "yup_bro_mate": dict(
        pheno=pheno(1.0, 0.28, muscle=0.46, weight=0.38, height=0.47, proportions=0.50),
        skin="young_caucasian_male.mhmat", hair="short04.mhclo", brows="eyebrow001.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_casualsuit02.mhclo", "shoes05.mhclo"], recolor={"male_casualsuit02": "nike_charcoal"},
        anims=[("Walk", "walk_swagger", 28), ("Idle", "idle", 90)], props=["hood_down", "yup_fade_top"],
    ),
    "gaa_pub_fan": dict(
        pheno=pheno(1.0, 0.62, muscle=0.4, weight=0.85, height=0.52),
        skin="middleage_caucasian_male.mhmat", hair="short01.mhclo", brows="eyebrow003.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_casualsuit04.mhclo", "shoes02.mhclo"], recolor={"male_casualsuit04": "dubs"},
        anims=[("Walk", "walk_pint", 34), ("Idle", "idle_pint", 90)], props=["pint"],
    ),
    "nightout_crew": dict(
        pheno=pheno(0.0, 0.46, muscle=0.32, weight=0.96, height=0.46, cup=0.78),
        skin="young_caucasian_female2.mhmat", hair="long01.mhclo", brows="eyebrow011.mhclo", lashes="eyelashes04.mhclo",
        clothes=["female_sportsuit01.mhclo", "shoes03.mhclo"], recolor={"female_sportsuit01": "neon_glam"},
        anims=[("Walk", "walk_sway", 32), ("Idle", "idle", 90)], props=["clutch"],
    ),
    "delivery_ebike": dict(
        pheno=pheno(1.0, 0.47, muscle=0.55, weight=0.45, height=0.52, race=(0.1, 0.45, 0.45)),
        skin="young_african_male.mhmat", hair="short01.mhclo", brows="eyebrow004.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_casualsuit05.mhclo", "shoes03.mhclo"], recolor={"male_casualsuit05": "black"},
        anims=[("Ride", "ride", 24)], props=["ebike", "delivery_box", "black_hood_mask"],
    ),
    "busker_musician": dict(
        pheno=pheno(1.0, 0.58, muscle=0.45, weight=0.55, height=0.5),
        skin="middleage_caucasian_male.mhmat", hair="short03.mhclo", brows="eyebrow005.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_casualsuit03.mhclo", "shoes02.mhclo"],
        anims=[("Strum", "strum", 32)], props=["guitar", "amp_case"],
    ),
    "dublin_shopper": dict(
        pheno=pheno(0.0, 0.52, muscle=0.42, weight=0.54, height=0.50, cup=0.55),
        skin="young_caucasian_female.mhmat", hair="ponytail01.mhclo", brows="eyebrow009.mhclo", lashes="eyelashes03.mhclo",
        clothes=["female_casualsuit01.mhclo", "shoes05.mhclo"],
        anims=[("Walk", "walk_shopper", 34), ("Idle", "idle", 90)], props=["shopper_bags"],
    ),
    # Background crowd / extra shoppers
    "crowd_old_woman": dict(
        pheno=pheno(0.0, 0.84, muscle=0.35, weight=0.62, height=0.4),
        skin="old_caucasian_female.mhmat", hair="bob02.mhclo", brows="eyebrow007.mhclo", lashes="eyelashes02.mhclo",
        clothes=["female_elegantsuit01.mhclo", "shoes04.mhclo"],
        anims=[("Walk", "walk_elder", 40), ("Idle", "idle", 90)],
    ),
    "crowd_asian_man": dict(
        pheno=pheno(1.0, 0.45, muscle=0.5, weight=0.45, height=0.48, race=(1.0, 0.0, 0.0)),
        skin="young_asian_male.mhmat", hair="short01.mhclo", brows="eyebrow008.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_casualsuit06.mhclo", "shoes06.mhclo"],
        anims=[("Walk", "walk", 32), ("Idle", "idle", 90)],
    ),
    "crowd_builder": dict(
        pheno=pheno(1.0, 0.6, muscle=0.72, weight=0.62, height=0.56, race=(0.0, 0.0, 1.0)),
        skin="middleage_african_male.mhmat", hair="short04.mhclo", brows="eyebrow009.mhclo", lashes="eyelashes01.mhclo",
        clothes=["male_worksuit01.mhclo", "shoes03.mhclo"],
        anims=[("Walk", "walk", 34), ("Idle", "idle", 90)],
    ),
    "crowd_jogger": dict(
        pheno=pheno(0.0, 0.42, muscle=0.55, weight=0.4, height=0.55, cup=0.5),
        skin="young_caucasian_female.mhmat", hair="ponytail01.mhclo", brows="eyebrow012.mhclo", lashes="eyelashes03.mhclo",
        clothes=["female_sportsuit01.mhclo", "shoes05.mhclo"],
        anims=[("Walk", "walk", 30), ("Idle", "idle", 90)],
    ),
    "crowd_asian_woman": dict(
        pheno=pheno(0.0, 0.62, muscle=0.4, weight=0.55, height=0.42, race=(1.0, 0.0, 0.0)),
        skin="middleage_asian_female.mhmat", hair="long01.mhclo", brows="eyebrow010.mhclo", lashes="eyelashes02.mhclo",
        clothes=["female_casualsuit01.mhclo", "shoes06.mhclo"],
        anims=[("Walk", "walk", 32), ("Idle", "idle", 90)],
    ),
}


# ---------------------------------------------------------------------------
# Scene helpers
# ---------------------------------------------------------------------------
def wipe():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in (bpy.data.actions, bpy.data.meshes, bpy.data.armatures, bpy.data.materials,
                 bpy.data.images, bpy.data.textures, bpy.data.node_groups):
        for d in list(coll):
            try:
                coll.remove(d)
            except Exception:
                pass


def activate(o):
    for other in bpy.context.view_layer.objects:
        other.select_set(False)
    bpy.context.view_layer.objects.active = o
    o.select_set(True)


def mat(name, color, rough=0.6, metal=0.0, emit=None, emit_str=0.0):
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


def prim(kind, name, loc, mat_, rot=(0, 0, 0), scale=(1, 1, 1), **kw):
    if "rotation" in kw:
        rot = kw.pop("rotation")
    if kind == "cube" and "size" not in kw:
        kw["size"] = 1.0
    fn = {
        "cube": bpy.ops.mesh.primitive_cube_add,
        "cyl": bpy.ops.mesh.primitive_cylinder_add,
        "cone": bpy.ops.mesh.primitive_cone_add,
        "sphere": bpy.ops.mesh.primitive_uv_sphere_add,
        "torus": bpy.ops.mesh.primitive_torus_add,
    }[kind]
    fn(location=loc, rotation=rot, **kw)
    o = bpy.context.active_object
    o.name = name
    o.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    if kind != "cube":
        bpy.ops.object.shade_smooth()
    o.data.materials.append(mat_)
    return o


def segment(name, p1, p2, r1, r2, mat_, verts=12):
    p1, p2 = Vector(p1), Vector(p2)
    d = p2 - p1
    o = prim("cone", name, (p1 + p2) / 2, mat_, vertices=verts, radius1=r1, radius2=r2, depth=d.length)
    o.rotation_mode = "QUATERNION"
    o.rotation_quaternion = Vector((0, 0, 1)).rotation_difference(d.normalized())
    return o


def join(objs, name):
    objs = [o for o in objs if o is not None]
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    o = bpy.context.active_object
    o.name = name
    return o


# ---------------------------------------------------------------------------
# Texture processing (resize + optional recolor) -> saved JPG/PNG next to build
# ---------------------------------------------------------------------------
def recolor_pixels(arr, mode):
    rgb = arr[:, :3]
    lum = rgb @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    mx = rgb.max(axis=1)
    mn = rgb.min(axis=1)
    sat = np.where(mx > 1e-4, (mx - mn) / np.maximum(mx, 1e-4), 0.0)
    if mode == "grey":
        g = np.clip(lum * 0.85 + 0.14, 0, 1)
        rgb[:] = np.stack([g * 0.96, g * 0.97, g * 1.0], axis=1)
    elif mode in ("tech_fleece", "nike_grey", "nike_charcoal"):
        # Authentic Nike Tech Fleece grey/charcoal sportsuit: clean heather grey fabric, erase orange/blue chest logo
        base_hi = 0.56 if mode == "nike_grey" else 0.34
        base_lo = 0.30 if mode == "nike_grey" else 0.16
        g = np.clip(lum * 0.45 + base_lo, base_lo, base_hi)
        is_logo = (sat > 0.20) & ((rgb[:, 0] > rgb[:, 2] * 1.1) | (rgb[:, 2] > rgb[:, 0] * 1.18))
        g = np.where(is_logo, (base_hi + base_lo) * 0.52, g)
        rgb[:] = np.stack([g * 0.98, g * 0.99, g * 1.02], axis=1)
    elif mode == "black":
        g = np.clip(lum * 0.22 + 0.02, 0, 0.24)
        rgb[:] = np.stack([g, g, g * 1.04], axis=1)
    elif mode == "neon_glam":
        # Bright hot-pink cropped top, sleek dark leggings
        blue = (rgb[:, 2] > rgb[:, 0] * 1.1) & (sat > 0.35) & (mx > 0.24)
        tint = np.array([0.98, 0.14, 0.58], dtype=np.float32)
        k = np.clip(lum[blue] * 2.2 + 0.12, 0.2, 1.0)
        rgb[blue] = k[:, None] * tint[None, :]
    else:
        blue = (rgb[:, 2] > rgb[:, 0] * 1.15) & (sat > 0.42) & (mx > 0.28)
        if mode == "magenta":
            tint = np.array([0.95, 0.18, 0.62], dtype=np.float32)
            k = np.clip(lum[blue] * 2.1, 0.15, 1.0)
        elif mode == "dubs":  # Dublin GAA sky blue
            tint = np.array([0.42, 0.72, 0.98], dtype=np.float32)
            k = np.clip(lum[blue] * 2.0 + 0.1, 0.2, 1.0)
        else:
            return
        rgb[blue] = k[:, None] * tint[None, :]
    arr[:, :3] = rgb


ALPHA_KEYS = ("short0", "long0", "bob0", "afro", "braid", "ponytail", "eyebrow", "eyelash")


def is_alpha_object(name):
    n = name.lower()
    return any(k in n for k in ALPHA_KEYS)


def fix_materials(arm):
    """Make body/clothes/shoes/eyes opaque and hair/brows/lashes alpha-clip (MASK) so glTF never uses BLEND."""
    for o in arm.children_recursive:
        if o.type != "MESH":
            continue
        alpha_obj = is_alpha_object(o.name)
        for m in o.data.materials:
            if m is None or not m.use_nodes:
                continue
            nt = m.node_tree
            bsdf = next((n for n in nt.nodes if n.type == "BSDF_PRINCIPLED"), None)
            if bsdf is None:
                continue
            a_in = bsdf.inputs["Alpha"]
            if a_in.is_linked:
                link = a_in.links[0]
                src = link.from_socket
                nt.links.remove(link)
                if alpha_obj:
                    gt = nt.nodes.new("ShaderNodeMath")
                    gt.operation = "GREATER_THAN"
                    gt.inputs[1].default_value = 0.45
                    nt.links.new(src, gt.inputs[0])
                    nt.links.new(gt.outputs[0], a_in)
                else:
                    a_in.default_value = 1.0
            elif not alpha_obj:
                a_in.default_value = 1.0
            if hasattr(m, "blend_method"):
                m.blend_method = "CLIP" if alpha_obj else "OPAQUE"
            if hasattr(m, "alpha_threshold") and alpha_obj:
                m.alpha_threshold = 0.45
            try:
                m.surface_render_method = "DITHERED"
            except Exception:
                pass


def process_textures(arm, name, recolor):
    done = {}
    out_dir = os.path.join(TEX_TMP, name)
    os.makedirs(out_dir, exist_ok=True)
    for o in arm.children_recursive:
        if o.type != "MESH":
            continue
        for m in o.data.materials:
            if m is None or not m.use_nodes:
                continue
            for n in m.node_tree.nodes:
                if n.type != "TEX_IMAGE" or n.image is None:
                    continue
                img = n.image
                if img.name in done:
                    n.image = done[img.name]
                    continue
                lname = img.name.lower()
                is_normal = "normal" in lname or img.colorspace_settings.name == "Non-Color"
                alpha = is_alpha_object(o.name)
                if is_normal:
                    target = 512
                elif "body" in o.name.lower():
                    target = 1024
                elif alpha or "low-poly" in o.name.lower():
                    target = 512
                else:
                    target = 1024
                if "low-poly" in o.name.lower() or "eyebrow" in o.name.lower() or "eyelash" in o.name.lower():
                    target = 256
                w, h = img.size
                if w == 0:
                    done[img.name] = img
                    continue
                if max(w, h) > target:
                    img.scale(target, target)
                key = next((k for k in recolor if k in o.name), None)
                if key and not is_normal:
                    px = np.empty(img.size[0] * img.size[1] * 4, dtype=np.float32)
                    img.pixels.foreach_get(px)
                    px = px.reshape(-1, 4)
                    recolor_pixels(px, recolor[key])
                    img.pixels.foreach_set(px.ravel())
                ext = "png" if (alpha and not is_normal) else "jpg"
                path = os.path.join(out_dir, f"{bpy.path.clean_name(img.name)}.{ext}")
                img.filepath_raw = path
                img.file_format = "PNG" if ext == "png" else "JPEG"
                bpy.context.scene.render.image_settings.quality = 82
                img.save()
                img.source = "FILE"
                img.reload()
                done[img.name] = img


# ---------------------------------------------------------------------------
# Procedural animation authoring (armature-space deltas, axis-agnostic)
# ---------------------------------------------------------------------------
def Rx(a):
    return Matrix.Rotation(a, 3, "X")


def Ry(a):
    return Matrix.Rotation(a, 3, "Y")


def Rz(a):
    return Matrix.Rotation(a, 3, "Z")


ANIM_BONES = [
    "pelvis", "spine_01", "spine_02", "spine_03", "neck_01", "head",
    "upperarm_l", "lowerarm_l", "hand_l", "upperarm_r", "lowerarm_r", "hand_r",
    "thigh_l", "calf_l", "foot_l", "thigh_r", "calf_r", "foot_r",
]


def arm_lowering(arm):
    """Rotation (about armature Y) that brings each A-pose arm down to the sides."""
    out = {}
    for side, sign in (("l", 1.0), ("r", -1.0)):
        b = arm.data.bones.get(f"upperarm_{side}")
        d = b.tail_local - b.head_local
        elev = math.atan2(d.z, abs(d.x))
        out[side] = sign * (elev - (-1.36))
    return out


def ordered_bones(arm):
    res = []

    def rec(b):
        res.append(b)
        for c in b.children:
            rec(c)
    for b in arm.data.bones:
        if b.parent is None:
            rec(b)
    return res


def pose_library(low):
    LL, LR = low["l"], low["r"]

    def legs(d, s, c, leg, knee0, knee):
        th_l, th_r = -leg * s, leg * s
        ca_l, ca_r = knee0 + knee * max(0.0, c), knee0 + knee * max(0.0, -c)
        d["thigh_l"], d["thigh_r"] = Rx(th_l), Rx(th_r)
        d["calf_l"], d["calf_r"] = Rx(ca_l), Rx(ca_r)
        d["foot_l"], d["foot_r"] = Rx(-(th_l + ca_l) * 0.8), Rx(-(th_r + ca_r) * 0.8)

    def arms(d, s, arm_amp, elbow, elbow_sw, skip=()):
        if "l" not in skip:
            d["upperarm_l"] = Rx(arm_amp * s) @ Ry(LL)
            d["lowerarm_l"] = Rx(-elbow - elbow_sw * max(0.0, -s))
        if "r" not in skip:
            d["upperarm_r"] = Rx(-arm_amp * s) @ Ry(LR)
            d["lowerarm_r"] = Rx(-elbow - elbow_sw * max(0.0, s))

    def torso(d, s, twist, lean, sway=0.0):
        d["pelvis"] = Rz(-twist * s) @ Ry(sway * s)
        d["spine_01"] = Rx(lean * 0.4)
        d["spine_02"] = Rz(twist * 1.5 * s) @ Rx(lean * 0.6) @ Ry(-sway * 0.6 * s)
        d["head"] = Rz(-twist * 0.6 * s) @ Rx(-lean * 0.7)

    def walk_generic(phi, leg=0.42, knee0=0.06, knee=0.6, arm_amp=0.32, elbow=0.22, elbow_sw=0.25,
                     twist=0.06, lean=0.04, sway=0.0, skip_arms=()):
        s, c = math.sin(phi), math.cos(phi)
        d = {}
        legs(d, s, c, leg, knee0, knee)
        arms(d, s, arm_amp, elbow, elbow_sw, skip_arms)
        torso(d, s, twist, lean, sway)
        return d

    def idle(phi):
        b = math.sin(phi)
        d = {
            "upperarm_l": Rx(0.04) @ Ry(LL), "upperarm_r": Rx(0.04) @ Ry(LR),
            "lowerarm_l": Rx(-0.18), "lowerarm_r": Rx(-0.18),
            "spine_02": Rx(0.012 * b), "spine_03": Rx(0.015 * b),
            "head": Rz(0.06 * math.sin(phi * 0.5)), "pelvis": Ry(0.02 * b),
        }
        return d

    lib = {}
    lib["walk"] = lambda phi: walk_generic(phi)
    lib["run"] = lambda phi: walk_generic(phi, leg=0.82, knee0=0.28, knee=1.25, arm_amp=0.72, elbow=1.35,
                                          elbow_sw=0.15, twist=0.1, lean=0.24)
    lib["walk_elder"] = lambda phi: walk_generic(phi, leg=0.28, knee0=0.12, knee=0.42, arm_amp=0.16, elbow=0.3,
                                                 elbow_sw=0.1, twist=0.03, lean=0.2)
    lib["walk_swagger"] = lambda phi: walk_generic(phi, leg=0.4, knee=0.55, arm_amp=0.45, elbow=0.32,
                                                   twist=0.13, lean=-0.02, sway=0.05)
    lib["walk_sway"] = lambda phi: walk_generic(phi, leg=0.36, knee=0.5, arm_amp=0.24, twist=0.05, sway=0.13)

    def walk_bag(phi):
        d = walk_generic(phi, arm_amp=0.28, skip_arms=("r",))
        d["upperarm_r"] = Rx(0.03 * math.sin(phi)) @ Ry(LR * 0.92)
        d["lowerarm_r"] = Rx(-0.1)
        return d
    lib["walk_bag"] = walk_bag

    def walk_shopper(phi):
        d = walk_generic(phi, leg=0.34, knee=0.48, arm_amp=0.08, skip_arms=("l", "r"))
        d["upperarm_l"] = Rx(0.03 * math.sin(phi)) @ Ry(LL * 0.90)
        d["lowerarm_l"] = Rx(-0.15)
        d["upperarm_r"] = Rx(-0.03 * math.sin(phi)) @ Ry(LR * 0.90)
        d["lowerarm_r"] = Rx(-0.15)
        return d
    lib["walk_shopper"] = walk_shopper

    def idle_bag(phi):
        d = idle(phi)
        d["upperarm_r"] = Ry(LR * 0.92)
        d["lowerarm_r"] = Rx(-0.1)
        return d
    lib["idle_bag"] = idle_bag

    def pint_arm(d):
        d["upperarm_r"] = Rx(-0.32) @ Ry(LR * 0.95)
        d["lowerarm_r"] = Rx(-1.75)
        d["hand_r"] = Rx(0.25)

    def walk_pint(phi):
        d = walk_generic(phi, leg=0.36, knee=0.5, arm_amp=0.3, twist=0.08, sway=0.06, skip_arms=("r",))
        pint_arm(d)
        return d
    lib["walk_pint"] = walk_pint

    def idle_pint(phi):
        d = idle(phi)
        pint_arm(d)
        return d
    lib["idle_pint"] = idle_pint

    def strum(phi):
        d = idle(phi)
        d["upperarm_l"] = Rz(0.18) @ Rx(-0.22) @ Ry(LL * 0.85)
        d["lowerarm_l"] = Rx(-1.15)
        d["upperarm_r"] = Rx(-0.18) @ Ry(LR * 0.92)
        d["lowerarm_r"] = Rx(-1.05 - 0.14 * math.sin(phi * 4))
        d["head"] = Rx(0.10) @ Rz(0.06 * math.sin(phi))
        d["spine_03"] = Rx(0.03 * math.sin(phi * 2))
        return d
    lib["strum"] = strum

    def ride(phi):
        s, c = math.sin(phi), math.cos(phi)
        d = {}
        th_l, th_r = -1.32 - 0.22 * s, -1.32 + 0.22 * s
        ca_l, ca_r = 1.25 + 0.3 * c, 1.25 - 0.3 * c
        d["thigh_l"], d["thigh_r"] = Rx(th_l), Rx(th_r)
        d["calf_l"], d["calf_r"] = Rx(ca_l), Rx(ca_r)
        d["foot_l"], d["foot_r"] = Rx(-(th_l + ca_l)), Rx(-(th_r + ca_r))
        d["spine_01"] = Rx(0.18)
        d["spine_02"] = Rx(0.22)
        d["head"] = Rx(-0.32)
        d["upperarm_l"] = Rx(-1.0) @ Ry(LL * 0.9)
        d["upperarm_r"] = Rx(-1.0) @ Ry(LR * 0.9)
        d["lowerarm_l"] = Rx(-0.35)
        d["lowerarm_r"] = Rx(-0.35)
        return d
    lib["ride"] = ride
    lib["idle"] = idle

    def duck(phi):
        b = math.sin(phi)
        th, ca = -1.15, 1.95
        d = {
            "thigh_l": Rx(th), "thigh_r": Rx(th), "calf_l": Rx(ca), "calf_r": Rx(ca),
            "foot_l": Rx(-(th + ca)), "foot_r": Rx(-(th + ca)),
            "spine_01": Rx(0.3), "spine_02": Rx(0.35 + 0.02 * b), "head": Rx(-0.5),
            "upperarm_l": Rx(-0.7) @ Ry(LL * 0.85), "upperarm_r": Rx(-0.7) @ Ry(LR * 0.85),
            "lowerarm_l": Rx(-0.9), "lowerarm_r": Rx(-0.9),
            "_drop": 0.4,
        }
        return d
    lib["duck"] = duck

    def jump(phi):
        d = {
            "thigh_l": Rx(-1.0), "thigh_r": Rx(-0.55), "calf_l": Rx(1.45), "calf_r": Rx(1.1),
            "foot_l": Rx(-0.35), "foot_r": Rx(-0.4),
            "spine_02": Rx(0.12), "head": Rx(-0.1),
            "upperarm_l": Rx(-0.9) @ Ry(LL * 0.55), "upperarm_r": Rx(0.4) @ Ry(LR * 0.7),
            "lowerarm_l": Rx(-0.7), "lowerarm_r": Rx(-0.5),
        }
        return d
    lib["jump"] = jump

    def punch(phi):
        # phi 0..2pi -> wind-up, strike, recover
        t = phi / (2 * math.pi)
        k = math.sin(min(1.0, t * 2.2) * math.pi * 0.5) if t < 0.55 else max(0.0, 1.0 - (t - 0.55) / 0.45)
        d = walk_generic(0.6, leg=0.3, knee=0.4, arm_amp=0.2, skip_arms=("r",))
        d["upperarm_r"] = Rx(-1.5 * k) @ Rz(0.25 * k) @ Ry(LR * (1.0 - 0.75 * k))
        d["lowerarm_r"] = Rx(-1.6 * (1.0 - k) - 0.05)
        d["upperarm_l"] = Rx(-0.5) @ Ry(LL * 0.8)
        d["lowerarm_l"] = Rx(-1.5)
        d["spine_02"] = Rz(0.35 * k) @ Rx(0.12)
        d["pelvis"] = Rz(0.15 * k)
        return d
    lib["punch"] = punch
    return lib


def bake_action(arm, name, frames, pose_fn):
    act = bpy.data.actions.new(name)
    act.use_fake_user = True
    if arm.animation_data is None:
        arm.animation_data_create()
    arm.animation_data.action = act
    order = ordered_bones(arm)
    prev = {}
    for f in range(frames + 1):
        phi = 2.0 * math.pi * f / frames
        deltas = pose_fn(phi)
        drop = deltas.get("_drop", 0.0)
        M = {}
        for b in order:
            if b.parent:
                D = M[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local)
            else:
                D = b.matrix_local.copy()
            R = deltas.get(b.name)
            loc = D.to_translation()
            if b.name == "pelvis" and drop:
                loc = loc - Vector((0.0, 0.0, drop))
            if R is not None or (b.name == "pelvis" and drop):
                rot = (R @ D.to_3x3()) if R is not None else D.to_3x3()
                Des = Matrix.Translation(loc) @ rot.to_4x4()
            else:
                Des = D
            M[b.name] = Des
            if b.name in ANIM_BONES:
                basis = D.inverted() @ Des
                q = basis.to_quaternion()
                if b.name in prev and prev[b.name].dot(q) < 0:
                    q.negate()
                prev[b.name] = q.copy()
                pb = arm.pose.bones[b.name]
                pb.rotation_mode = "QUATERNION"
                pb.rotation_quaternion = q
                pb.keyframe_insert("rotation_quaternion", frame=f + 1)
                if b.name == "pelvis":
                    pb.location = basis.to_translation()
                    pb.keyframe_insert("location", frame=f + 1)
    track = arm.animation_data.nla_tracks.new()
    track.name = name
    track.strips.new(name, 1, act)
    arm.animation_data.action = None
    return act


def apply_pose_now(arm, pose_fn):
    """Set the armature to a pose (no keys) - used to attach props in posed space."""
    order = ordered_bones(arm)
    deltas = pose_fn(0.0)
    M = {}
    for b in order:
        D = (M[b.parent.name] @ (b.parent.matrix_local.inverted() @ b.matrix_local)) if b.parent else b.matrix_local.copy()
        R = deltas.get(b.name)
        Des = Matrix.Translation(D.to_translation()) @ (R @ D.to_3x3()).to_4x4() if R is not None else D
        M[b.name] = Des
        pb = arm.pose.bones[b.name]
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (D.inverted() @ Des).to_quaternion()
    bpy.context.view_layer.update()


def reset_pose(arm):
    for pb in arm.pose.bones:
        pb.rotation_mode = "QUATERNION"
        pb.rotation_quaternion = (1, 0, 0, 0)
        pb.location = (0, 0, 0)
    bpy.context.view_layer.update()


def bone_world(arm, bone, use_tail=True):
    pb = arm.pose.bones[bone]
    return arm.matrix_world @ (pb.tail if use_tail else pb.head)


def attach(obj, arm, bone, world_matrix):
    obj.parent = arm
    obj.parent_type = "BONE"
    obj.parent_bone = bone
    bpy.context.view_layer.update()
    obj.matrix_world = world_matrix
    bpy.context.view_layer.update()


# ---------------------------------------------------------------------------
# Props
# ---------------------------------------------------------------------------
def build_pint():
    stout = mat("Guinness", (0.02, 0.012, 0.01), rough=0.08)
    foam = mat("GuinnessHead", (0.95, 0.92, 0.84), rough=0.5)
    parts = [
        prim("cone", "PintLow", (0, 0, 0.055), stout, vertices=20, radius1=0.032, radius2=0.041, depth=0.11),
        prim("cone", "PintUp", (0, 0, 0.135), stout, vertices=20, radius1=0.041, radius2=0.038, depth=0.05),
        prim("cyl", "PintHead", (0, 0, 0.172), foam, vertices=20, radius=0.039, depth=0.026),
    ]
    return join(parts, "Pint")


def build_shopping_bag():
    paper = mat("PenneysPaper", (0.6, 0.42, 0.22), rough=0.88)
    handle = mat("BagHandle", (0.33, 0.22, 0.11), rough=0.8)
    parts = [
        prim("cube", "Bag", (0, 0, -0.2), paper, scale=(0.12, 0.34, 0.38)),
        prim("torus", "Handle", (0, 0, 0.0), handle, rotation=(0, math.pi / 2, 0), major_radius=0.07, minor_radius=0.008,
             major_segments=16, minor_segments=6),
    ]
    return join(parts, "ShoppingBag")


def build_clutch():
    gold = mat("ClutchGold", (0.92, 0.75, 0.25), rough=0.25, metal=0.85)
    return prim("cube", "Clutch", (0, 0, 0), gold, scale=(0.06, 0.22, 0.13))


def build_guitar():
    # Apply rotations on each piece BEFORE join so the figure-8 soundboard stays facing -Y!
    wood = mat("GuitarWood", (0.78, 0.48, 0.18), rough=0.30)
    side = mat("GuitarSide", (0.48, 0.24, 0.09), rough=0.38)
    dark = mat("GuitarDark", (0.04, 0.02, 0.015), rough=0.6)
    neck = mat("GuitarNeck", (0.20, 0.10, 0.05), rough=0.45)
    metal = mat("Strings", (0.88, 0.88, 0.90), rough=0.2, metal=0.95)
    parts = [
        prim("cyl", "Lower", (0.0, 0.0, -0.10), wood, rotation=(math.pi / 2, 0, 0), vertices=24, radius=0.19, depth=0.09),
        prim("cyl", "Upper", (0.0, 0.0, 0.12), wood, rotation=(math.pi / 2, 0, 0), vertices=24, radius=0.145, depth=0.09),
        prim("cyl", "Hole", (0.0, -0.048, 0.06), dark, rotation=(math.pi / 2, 0, 0), vertices=18, radius=0.058, depth=0.008),
        prim("cube", "Bridge", (0.0, -0.050, -0.12), dark, scale=(0.12, 0.014, 0.028)),
        prim("cube", "Neck", (0.0, -0.01, 0.50), neck, scale=(0.058, 0.032, 0.58)),
        prim("cube", "Head", (0.0, -0.01, 0.84), side, scale=(0.085, 0.030, 0.14)),
        prim("cube", "Strings", (0.0, -0.046, 0.36), metal, scale=(0.036, 0.004, 0.92)),
    ]
    for p in parts:
        activate(p)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    g = join(parts, "Guitar")
    # Now tilt diagonally across the busker's chest (neck pointing up-left, soundboard facing -Y!)
    g.rotation_euler = (0.0, -0.92, 0.0)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=False)
    return g


def build_yup_pouch():
    # Iconic Dublin "yup bro" black crossbody man-bag + strap
    blk = mat("PouchBlack", (0.05, 0.05, 0.06), rough=0.45)
    zip_m = mat("PouchZip", (0.78, 0.80, 0.82), rough=0.22, metal=0.92)
    parts = [
        prim("cube", "PouchBody", (0.0, 0.0, 0.0), blk, scale=(0.16, 0.06, 0.21)),
        prim("cube", "PouchZip", (0.0, -0.032, 0.04), zip_m, scale=(0.14, 0.008, 0.012)),
        prim("cube", "StrapFront", (-0.02, 0.01, 0.14), blk, rotation=(0.0, 0.68, 0.0), scale=(0.032, 0.014, 0.42)),
    ]
    for p in parts:
        activate(p)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return join(parts, "YupPouch")


def build_hood_shell(color=(0.04, 0.04, 0.05), with_mask=False):
    # Open-front hood framing the back/top/sides of head (eyes stay 100% visible!)
    m_hood = mat("HoodFabric", color, rough=0.78)
    parts = [
        prim("sphere", "HoodBack", (0.0, 0.065, 0.045), m_hood, segments=22, ring_count=14, radius=0.125, scale=(1.04, 0.88, 1.12)),
        prim("torus", "HoodRim", (0.0, -0.015, 0.035), m_hood, rotation=(math.pi / 2, 0, 0), major_radius=0.115, minor_radius=0.028, major_segments=22, minor_segments=10),
    ]
    if with_mask:
        m_mask = mat("BalaclavaMask", (0.03, 0.03, 0.04), rough=0.85)
        # Sleek lower-face mask covering nose, mouth & chin (eyes clearly visible above!)
        parts.append(prim("sphere", "FaceMask", (0.0, -0.072, -0.042), m_mask, segments=18, ring_count=12, radius=0.088, scale=(0.94, 0.72, 0.68)))
    for p in parts:
        activate(p)
        bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return join(parts, "HoodMask")


def build_amp_case():
    amp = mat("Amp", (0.07, 0.07, 0.08), rough=0.72)
    grille = mat("AmpGrille", (0.2, 0.2, 0.22), rough=0.5, metal=0.4)
    velvet = mat("CaseVelvet", (0.45, 0.05, 0.08), rough=0.9)
    gold = mat("Coins", (0.94, 0.78, 0.2), rough=0.2, metal=0.9)
    parts = [
        prim("cube", "AmpBox", (-0.62, 0.05, 0.29), amp, scale=(0.42, 0.32, 0.58)),
        prim("cube", "AmpGrille", (-0.62, -0.115, 0.27), grille, scale=(0.35, 0.01, 0.42)),
        prim("cube", "CaseShell", (0.6, -0.35, 0.05), amp, scale=(0.56, 0.36, 0.1)),
        prim("cube", "CaseVelvet", (0.6, -0.35, 0.1), velvet, scale=(0.5, 0.3, 0.02)),
    ]
    for i, cx in enumerate((0.48, 0.6, 0.72)):
        parts.append(prim("cyl", f"Coin{i}", (cx, -0.35, 0.115), gold, vertices=12, radius=0.03, depth=0.008))
    return join(parts, "AmpAndCase")


def build_ebike():
    frame = mat("BikeFrame", (0.07, 0.08, 0.1), rough=0.28, metal=0.85)
    metal = mat("BikeMetal", (0.72, 0.74, 0.76), rough=0.22, metal=0.92)
    tire = mat("Tire", (0.04, 0.04, 0.05), rough=0.88)
    light = mat("Headlight", (1.0, 0.96, 0.82), rough=0.1, emit=(1.0, 0.95, 0.75), emit_str=8.0)
    tail = mat("TailLight", (1.0, 0.1, 0.08), rough=0.1, emit=(1.0, 0.08, 0.05), emit_str=5.0)
    parts = []
    for tag, y in (("F", -0.68), ("R", 0.68)):
        parts.append(prim("torus", f"Tire{tag}", (0, y, 0.34), tire, rotation=(0, math.pi / 2, 0),
                          major_radius=0.31, minor_radius=0.035, major_segments=32, minor_segments=8))
        parts.append(prim("cyl", f"Hub{tag}", (0, y, 0.34), metal, rotation=(0, math.pi / 2, 0), vertices=12, radius=0.04, depth=0.1))
        for i in range(10):
            a = i / 10 * math.tau
            parts.append(segment(f"Spoke{tag}{i}", (0, y, 0.34), (0, y + math.cos(a) * 0.3, 0.34 + math.sin(a) * 0.3), 0.005, 0.005, metal, verts=6))
    bb, seat, htop, hbot = (0, 0.14, 0.36), (0, 0.24, 0.76), (0, -0.44, 0.88), (0, -0.5, 0.68)
    parts += [
        segment("Down", bb, hbot, 0.034, 0.032, frame), segment("Top", seat, htop, 0.025, 0.025, frame),
        segment("SeatT", bb, seat, 0.027, 0.025, frame),
        segment("ForkL", (-0.05, -0.5, 0.68), (-0.05, -0.68, 0.34), 0.018, 0.015, frame),
        segment("ForkR", (0.05, -0.5, 0.68), (0.05, -0.68, 0.34), 0.018, 0.015, frame),
        segment("StayL", (-0.05, 0.14, 0.36), (-0.05, 0.68, 0.34), 0.016, 0.014, frame),
        segment("StayR", (0.05, 0.14, 0.36), (0.05, 0.68, 0.34), 0.016, 0.014, frame),
        segment("SStayL", (-0.05, 0.24, 0.74), (-0.05, 0.68, 0.34), 0.014, 0.012, frame),
        segment("SStayR", (0.05, 0.24, 0.74), (0.05, 0.68, 0.34), 0.014, 0.012, frame),
        prim("cube", "Battery", (0, -0.18, 0.56), frame, rotation=(0.45, 0, 0), scale=(0.1, 0.36, 0.11)),
        prim("cube", "Saddle", (0, 0.26, 0.8), tire, scale=(0.15, 0.27, 0.055)),
        prim("cyl", "Stem", (0, -0.44, 0.96), metal, vertices=10, radius=0.02, depth=0.22),
        prim("cyl", "Bar", (0, -0.44, 1.06), metal, rotation=(0, math.pi / 2, 0), vertices=10, radius=0.016, depth=0.66),
        prim("sphere", "Lamp", (0, -0.58, 0.95), light, segments=16, ring_count=10, radius=0.05),
        prim("cube", "Tail", (0, 0.78, 0.72), tail, scale=(0.08, 0.04, 0.05)),
        prim("cyl", "Crank", (0, 0.14, 0.36), metal, rotation=(0, math.pi / 2, 0), vertices=16, radius=0.09, depth=0.02),
    ]
    return join(parts, "EBike")


def build_delivery_box():
    teal = mat("DeliverooTeal", (0.0, 0.76, 0.7), rough=0.38, emit=(0.0, 0.55, 0.5), emit_str=0.25)
    silver = mat("Reflective", (0.9, 0.94, 0.98), rough=0.2, metal=0.8, emit=(0.8, 0.9, 1.0), emit_str=0.5)
    parts = [
        prim("cube", "Box", (0, 0, 0), teal, scale=(0.46, 0.4, 0.5)),
        prim("cube", "StripBack", (0, 0.205, 0), silver, scale=(0.4, 0.01, 0.045)),
        prim("cube", "StripTop", (0, 0, 0.255), silver, scale=(0.4, 0.045, 0.01)),
    ]
    return join(parts, "DeliveryBox")


# ---------------------------------------------------------------------------
# Build one character
# ---------------------------------------------------------------------------
def build_character(name, spec):
    wipe()
    info = {
        "phenotype": spec["pheno"], "rig": "game_engine",
        "eyes": "low-poly.mhclo", "eyebrows": spec["brows"], "eyelashes": spec["lashes"],
        "tongue": "", "teeth": "", "hair": spec["hair"], "proxy": "", "targets": [],
        "clothes": spec["clothes"], "skin_mhmat": spec["skin"],
        "skin_material_type": "GAMEENGINE", "eyes_material_type": "GAMEENGINE", "clothes_material_type": "GAMEENGINE",
        "skin_material_settings": {}, "eyes_material_settings": {}, "expressions": [],
        "alternative_materials": {}, "name": name,
    }
    settings = HumanService.get_default_deserialization_settings()
    settings["subdiv_levels"] = 0
    basemesh = HumanService.deserialize_from_dict(info, settings)
    ExportService.bake_modifiers_remove_helpers(basemesh, bake_masks=True, bake_subdiv=False, remove_helpers=True, also_proxy=False)
    arm = basemesh.parent
    arm.name = name

    # Flatten shape keys, decimate heavy meshes (keeps skin weights)
    for o in list(arm.children):
        if o.type != "MESH":
            continue
        activate(o)
        if o.data.shape_keys:
            bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
        polys = len(o.data.polygons)
        # Keep body/face/hair topology clean; lightly reduce very dense clothes
        if polys > 6000 and o != basemesh and not is_alpha_object(o.name):
            dec = o.modifiers.new("Decimate", "DECIMATE")
            dec.ratio = 0.8
            dec.use_collapse_triangulate = False
            bpy.ops.object.modifier_move_to_index(modifier=dec.name, index=0)
            bpy.ops.object.modifier_apply(modifier=dec.name)

    fix_materials(arm)
    process_textures(arm, name, spec.get("recolor", {}))

    low = arm_lowering(arm)
    lib = pose_library(low)
    anims = spec["anims"]

    # Props attached in the pose of the first animation
    props = spec.get("props", [])
    if props:
        apply_pose_now(arm, lib[anims[0][1]])
        if "pint" in props:
            hp = bone_world(arm, "hand_r")
            p = build_pint()
            attach(p, arm, "hand_r", Matrix.Translation(hp + Vector((0.0, -0.035, -0.05))))
        if "shopping_bag" in props:
            hp = bone_world(arm, "hand_r")
            p = build_shopping_bag()
            attach(p, arm, "hand_r", Matrix.Translation(hp + Vector((0.03, 0.0, -0.02))))
        if "shopper_bags" in props:
            for bone_name, dx, dy in (("hand_r", 0.03, 0.0), ("hand_r", 0.07, -0.06), ("hand_l", -0.03, 0.0), ("hand_l", -0.07, 0.05)):
                hp = bone_world(arm, bone_name)
                p = build_shopping_bag()
                attach(p, arm, bone_name, Matrix.Translation(hp + Vector((dx, dy, -0.02))))
        if "yup_pouch" in props:
            chest = bone_world(arm, "spine_03", use_tail=False)
            p = build_yup_pouch()
            attach(p, arm, "spine_03", Matrix.Translation(chest + Vector((0.06, -0.17, -0.05))))
        if "yup_pouch" in props or "hood_down" in props:
            # Sleek black Tech Fleece V-chevron tape across upper chest + white sport tick!
            chest = bone_world(arm, "spine_03", use_tail=False)
            m_tape = mat("TechTape", (0.04, 0.04, 0.05), rough=0.4)
            m_tick = mat("SportTick", (0.96, 0.96, 0.98), rough=0.35)
            ch_l = prim("cube", "ChevronL", (-0.062, 0.0, 0.0), m_tape, rotation=(0, 0.30, 0), scale=(0.135, 0.012, 0.016))
            ch_r = prim("cube", "ChevronR", (0.062, 0.0, 0.0), m_tape, rotation=(0, -0.30, 0), scale=(0.135, 0.012, 0.016))
            tk = prim("cube", "Tick", (0.072, -0.008, 0.052), m_tick, rotation=(0, -0.22, 0), scale=(0.044, 0.008, 0.013))
            for part in (ch_l, ch_r, tk):
                activate(part)
                bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
            chev = join([ch_l, ch_r, tk], "TechFleeceChevron")
            bpy.context.scene.cursor.location = (0, 0, 0)
            bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
            attach(chev, arm, "spine_03", Matrix.Translation(chest + Vector((0.0, -0.140, 0.145))))
        if "yup_fade_top" in props:
            # Iconic Irish Yup Bro textured fluffy-top fade haircut (short faded sides, voluminous curly/textured top!)
            hd = bone_world(arm, "head", use_tail=False)
            m_fluff = mat("YupHairFluff", (0.08, 0.06, 0.045), rough=0.88)
            tufts = []
            for tx, ty, tz, r in (
                (0.0, -0.02, 0.125, 0.056),
                (-0.040, -0.01, 0.116, 0.048),
                (0.040, -0.01, 0.116, 0.048),
                (0.0, 0.032, 0.118, 0.052),
                (-0.030, -0.066, 0.102, 0.040),
                (0.030, -0.066, 0.102, 0.040),
                (0.0, -0.078, 0.098, 0.042),
            ):
                tufts.append(prim("sphere", f"Tuft_{tx}_{ty}", (tx, ty, tz), m_fluff, segments=14, ring_count=10, radius=r, scale=(1.08, 1.04, 0.74)))
            fluff = join(tufts, "YupBroFluffTop")
            bpy.context.scene.cursor.location = (0, 0, 0)
            bpy.ops.object.origin_set(type="ORIGIN_CURSOR")
            attach(fluff, arm, "head", Matrix.Translation(hd))
        if "hood_down" in props:
            neck = bone_world(arm, "neck_01", use_tail=False)
            m_tf = mat("TechFleeceHood", (0.42, 0.43, 0.45), rough=0.78)
            hd_down = prim("torus", "HoodDown", (0, 0, 0), m_tf, rotation=(0.45, 0, 0), major_radius=0.102, minor_radius=0.022, major_segments=20, minor_segments=10)
            attach(hd_down, arm, "neck_01", Matrix.Translation(neck + Vector((0.0, 0.058, -0.048))))
        if "grey_hood" in props:
            hd = bone_world(arm, "head", use_tail=False)
            h = build_hood_shell(color=(0.45, 0.46, 0.48), with_mask=False)
            attach(h, arm, "head", Matrix.Translation(hd + Vector((0.0, 0.02, 0.05))))
        if "black_hood_mask" in props:
            hd = bone_world(arm, "head", use_tail=False)
            h = build_hood_shell(color=(0.03, 0.03, 0.04), with_mask=True)
            attach(h, arm, "head", Matrix.Translation(hd + Vector((0.0, 0.01, 0.05))))
        if "clutch" in props:
            hp = bone_world(arm, "hand_l")
            p = build_clutch()
            attach(p, arm, "hand_l", Matrix.Translation(hp + Vector((-0.02, -0.02, 0.0))))
        if "guitar" in props:
            chest = bone_world(arm, "spine_03", use_tail=False)
            g = build_guitar()
            attach(g, arm, "spine_03", Matrix.Translation(chest + Vector((0.02, -0.22, -0.02))))
        if "amp_case" in props:
            ac = build_amp_case()
            ac.parent = arm
        if "delivery_box" in props:
            chest = bone_world(arm, "spine_03", use_tail=False)
            bx = build_delivery_box()
            attach(bx, arm, "spine_03", Matrix.Translation(chest + Vector((0.0, 0.33, 0.02))))
        if "ebike" in props:
            pelvis = bone_world(arm, "pelvis", use_tail=False)
            bike = build_ebike()
            # Move the bike so the saddle sits under the rider's pelvis
            bike.location = (0.0, pelvis.y - 0.24, pelvis.z - 0.86)
            bike.parent = arm
        reset_pose(arm)

    for action_name, style, frames in anims:
        bake_action(arm, action_name, frames, lib[style])

    # Export
    for o in bpy.context.view_layer.objects:
        o.select_set(False)
    arm.select_set(True)
    for c in arm.children_recursive:
        c.select_set(True)
    bpy.context.view_layer.objects.active = arm
    path = os.path.join(OUT_DIR, f"{name}.glb")
    kwargs = dict(
        filepath=path, export_format="GLB", use_selection=True, export_apply=False,
        export_skins=True, export_morph=False, export_animations=True,
        export_animation_mode="NLA_TRACKS", export_def_bones=False,
        export_cameras=False, export_lights=False, export_image_format="AUTO",
    )
    try:
        bpy.ops.export_scene.gltf(**kwargs)
    except TypeError:
        kwargs.pop("export_animation_mode", None)
        bpy.ops.export_scene.gltf(**kwargs)

    # Inspect GLB
    with open(path, "rb") as f:
        data = f.read()
    jlen = struct.unpack_from("<I", data, 12)[0]
    gj = json.loads(data[20:20 + jlen].decode("utf-8"))
    return {
        "size_kb": round(len(data) / 1024),
        "animations": [a.get("name") for a in gj.get("animations", [])],
        "meshes": len(gj.get("meshes", [])),
        "skins": len(gj.get("skins", [])),
        "joints": len(gj["skins"][0]["joints"]) if gj.get("skins") else 0,
        "images": len(gj.get("images", [])),
        "tris_est": sum(len(o.data.polygons) for o in arm.children_recursive if o.type == "MESH"),
    }


for cname, cspec in CAST.items():
    if ONLY and cname not in ONLY:
        continue
    try:
        LOG[cname] = build_character(cname, cspec)
        LOG[cname]["status"] = "ok"
    except Exception:
        LOG[cname] = {"status": "error", "trace": traceback.format_exc()}
    with open(LOG_PATH, "w") as f:
        json.dump(LOG, f, indent=1)
    print("BUILT", cname, LOG[cname].get("status"), flush=True)

print("ALL DONE", flush=True)

# Also export standalone collectible Pint of Guinness GLB when requested or full run
if not ONLY or "guinness_pint" in ONLY:
    wipe()
    stout = mat("GuinnessBlack", (0.02, 0.012, 0.01), rough=0.06, metal=0.1)
    foam = mat("GuinnessHead", (0.97, 0.94, 0.86), rough=0.42, emit=(0.95, 0.9, 0.78), emit_str=0.25)
    gold = mat("HarpGold", (0.94, 0.76, 0.20), rough=0.22, metal=0.92, emit=(0.9, 0.7, 0.18), emit_str=0.6)
    parts = [
        prim("cone", "GlassLow", (0, 0, 0.14), stout, vertices=24, radius1=0.08, radius2=0.115, depth=0.28),
        prim("cone", "GlassUp", (0, 0, 0.34), stout, vertices=24, radius1=0.115, radius2=0.105, depth=0.14),
        prim("cyl", "Foam", (0, 0, 0.44), foam, vertices=24, radius=0.106, depth=0.075),
        prim("sphere", "FoamTop", (0, 0, 0.478), foam, segments=20, ring_count=10, radius=0.102, scale=(1, 1, 0.25)),
        prim("cube", "GoldHarp", (0, -0.112, 0.26), gold, scale=(0.065, 0.012, 0.09)),
    ]
    join(parts, "GuinnessPint")
    out_pint = os.path.join(ROOT, "assets", "models", "guinness_pint.glb")
    bpy.ops.export_scene.gltf(filepath=out_pint, export_format="GLB", use_selection=False, export_apply=True)
    print("BUILT guinness_pint ok", flush=True)
