"""Render a lineup of exported human GLBs mid-animation to verify pose, facing and props."""
import os
import sys
import math
import bpy

ROOT = r"C:\Users\user\.gemini\antigravity\scratch\henry-street-dash"
HUM = os.path.join(ROOT, "assets", "humans")
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
out_png = argv[0] if argv else os.path.join(ROOT, "_vendor", "lineup.png")
frame_frac = float(argv[1]) if len(argv) > 1 else 0.25
names = argv[2:] if len(argv) > 2 else sorted(f[:-4] for f in os.listdir(HUM) if f.endswith(".glb"))
view = os.environ.get("LINEUP_VIEW", "front")

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
spacing = 1.25
for i, n in enumerate(names):
    before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=os.path.join(HUM, n + ".glb"))
    new = [o for o in bpy.data.objects if o not in before]
    roots = [o for o in new if o.parent is None]
    x = (i - (len(names) - 1) / 2) * spacing
    for r in roots:
        r.location.x += x
    for o in new:
        if o.type == "ARMATURE" and o.animation_data:
            ad = o.animation_data
            act = None
            if ad.nla_tracks:
                strips = [s for t in ad.nla_tracks for s in t.strips]
                if strips:
                    act = strips[0].action
                for t in list(ad.nla_tracks):
                    ad.nla_tracks.remove(t)
            if act is None and bpy.data.actions:
                act = ad.action
            want = os.environ.get("LINEUP_ACTION")
            if want:
                act = next((a for a in bpy.data.actions if a.name.startswith(want) and a in [s.action for s in []] or a.name == want), act)
                for a in bpy.data.actions:
                    if a.name.split("_")[0] == want or a.name == want:
                        if a.users == 0 or True:
                            pass
            if act is not None:
                ad.action = act
                if hasattr(ad, "action_slot") and len(getattr(act, "slots", [])) > 0:
                    ad.action_slot = act.slots[0]
                fr = act.frame_range
                o["lineup_frame"] = fr[0] + (fr[1] - fr[0]) * frame_frac

frames = [o.get("lineup_frame") for o in bpy.data.objects if o.get("lineup_frame") is not None]
scene.frame_set(int(frames[0]) if frames else 1)

width = max(4.0, len(names) * spacing)
cam_data = bpy.data.cameras.new("Cam")
cam = bpy.data.objects.new("Cam", cam_data)
scene.collection.objects.link(cam)
cam_data.type = "ORTHO"
cam_data.ortho_scale = width + 0.6
if view == "side":
    cam.location = (12, 0, 1.0)
    cam.rotation_euler = (math.radians(90), 0, math.radians(90))
else:
    cam.location = (0, -12, 1.0)
    cam.rotation_euler = (math.radians(90), 0, 0)
scene.camera = cam

for rot, en in (((50, 0, 30), 3.0), ((60, 0, -140), 1.2)):
    l = bpy.data.lights.new("L", "SUN")
    l.energy = en
    lo = bpy.data.objects.new("L", l)
    lo.rotation_euler = tuple(math.radians(a) for a in rot)
    scene.collection.objects.link(lo)
scene.world = bpy.data.worlds.new("W")
scene.world.use_nodes = True
scene.world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.25, 0.27, 0.3, 1)
scene.world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.9
try:
    scene.render.engine = "BLENDER_EEVEE"
except Exception:
    scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = int(260 * len(names)) if view != "side" else 900
scene.render.resolution_y = 560
scene.render.filepath = out_png
bpy.ops.render.render(write_still=True)
print("LINEUP", out_png)
