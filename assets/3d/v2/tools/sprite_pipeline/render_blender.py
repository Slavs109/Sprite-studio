"""Headless Blender renderer for sprite_atlas.py; intentionally no third-party Python libs."""
import argparse
import json
import math
from pathlib import Path
import sys
import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

DIRECTIONS = (
    ("front", 0), ("front_right", 45), ("right", 90),
    ("rear_right", 135), ("rear", 180), ("rear_left", 225),
    ("left", 270), ("front_left", 315),
)

def parse():
    tail = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--model", required=True, type=Path)
    p.add_argument("--work", required=True, type=Path)
    p.add_argument("--clip", required=True)
    p.add_argument("--size", type=int, choices=(128, 256, 512), required=True)
    p.add_argument("--frames", type=int, choices=(8, 16, 24, 32), required=True)
    p.add_argument("--directions", choices=("4", "8", "iso4", "iso8"), required=True)
    p.add_argument("--engine", choices=("workbench", "eevee", "cycles"), default="eevee")
    p.add_argument("--samples", type=int, default=32)
    p.add_argument("--ortho-scale", type=float, required=True)
    p.add_argument("--target-height", type=float, required=True)
    p.add_argument("--elevation", type=float, default=None)
    p.add_argument("--pivot", nargs=3, type=float, default=(0.,0.,0.))
    p.add_argument("--rig", default="", help="Exact armature object name if there are several")
    p.add_argument("--loop", action="store_true")
    return p.parse_args(tail)

def activate_clip(scene, rig, clip):
    """Prefer exact imported NLA track names, then exact action names.
    Disable competing tracks, including tracks with similarly prefixed names."""
    ad = rig.animation_data
    if ad is None:
        raise ValueError(f"Armature {rig.name!r} has no animation data")
    tracks = list(ad.nla_tracks)
    selected = [track for track in tracks if track.name == clip]
    for track in tracks:
        track.is_solo = False
        track.mute = True
    if selected:
        if len(selected) != 1 or not selected[0].strips:
            raise ValueError(f"Ambiguous or empty NLA track {clip!r}")
        track = selected[0]
        ad.action = None
        ad.use_nla = True
        track.mute = False
        return (float(min(s.frame_start for s in track.strips)),
                float(max(s.frame_end for s in track.strips)), track.name)
    candidates = [a for a in bpy.data.actions if a.name == clip]
    if not candidates:
        # The glTF importer routinely suffixes an action with its target rig's name.
        candidates = [a for a in bpy.data.actions if a.name == f"{clip}_{rig.name}"]
    if len(candidates) != 1:
        names = sorted({t.name for t in tracks} | {a.name for a in bpy.data.actions})
        raise ValueError(f"Clip {clip!r} missing or ambiguous; available: {', '.join(names)}")
    action = candidates[0]
    ad.action = action
    # Blender 4.4+ may expose multiple slots. Assign the unique object slot.
    if hasattr(ad, "action_slot") and ad.action_slot is None and hasattr(action, "slots"):
        slots = [slot for slot in action.slots if slot.target_id_type == "OBJECT"]
        if len(slots) == 1:
            ad.action_slot = slots[0]
        elif len(slots) > 1:
            raise ValueError("Multiple action slots; export a single character/action or use NLA")
    ad.use_nla = False
    return (float(action.frame_range[0]), float(action.frame_range[1]), action.name)

def activate_related_tracks(scene, rig, clip, start, end):
    """Apply synchronized tracks on accessories and mesh shape keys when authored."""
    children = list(rig.children_recursive)
    children += [o for o in scene.objects if o not in children and o.type == "MESH" and
                 any(m.type == "ARMATURE" and m.object == rig for m in o.modifiers)]
    targets = []
    for obj in children:
        targets.append(obj)
        if obj.type == "MESH" and obj.data.shape_keys is not None:
            targets.append(obj.data.shape_keys)
    activated = []
    visited = set()
    for owner in targets:
        if owner.as_pointer() in visited: continue
        visited.add(owner.as_pointer())
        ad = owner.animation_data
        if ad is None: continue
        tracks = list(ad.nla_tracks)
        matches = [track for track in tracks if track.name == clip]
        for track in tracks:
            track.is_solo = False
            track.mute = True
        existing = ad.action
        if matches:
            if len(matches) != 1 or not matches[0].strips:
                raise ValueError(f"Ambiguous accessory or facial NLA clip {clip!r} on {owner.name}")
            selected = matches[0]
            ad.action = None
            ad.use_nla = True
            selected.mute = False
            activated.append({"owner":owner.name,"track":selected.name})
        elif existing and (existing.name == clip or existing.name == f"{clip}_{owner.name}"):
            ad.use_nla = False
            activated.append({"owner":owner.name,"action":existing.name})
        else:
            ad.action = None
    return activated

def choose_rig(scene, name):
    rigs = [o for o in scene.objects if o.type == "ARMATURE" and not o.hide_render]
    if name:
        rigs = [o for o in rigs if o.name == name]
    if len(rigs) != 1:
        raise ValueError(f"Expected one renderable armature, found {[o.name for o in rigs]}; use --rig")
    return rigs[0]

def configure_stage(scene, args):
    # Existing cameras/lights are disabled in this temporary scene to prevent source stage contamination.
    for obj in list(scene.objects):
        if obj.type in ("CAMERA", "LIGHT"):
            obj.hide_render = True
    camera_data = bpy.data.cameras.new("AtlasCamera")
    camera = bpy.data.objects.new("AtlasCamera", camera_data)
    scene.collection.objects.link(camera)
    camera.data.type = "ORTHO"
    camera.data.ortho_scale = args.ortho_scale
    camera.data.clip_start = .02
    camera.data.clip_end = 1000
    scene.camera = camera
    scene.render.engine = {
        "workbench": "BLENDER_WORKBENCH",
        "eevee": "BLENDER_EEVEE_NEXT",
        "cycles": "CYCLES",
    }[args.engine]
    scene.render.resolution_x = scene.render.resolution_y = args.size
    scene.render.resolution_percentage = 100
    scene.render.pixel_aspect_x = scene.render.pixel_aspect_y = 1
    scene.render.film_transparent = True
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.render.image_settings.color_depth = "8"
    scene.render.image_settings.compression = 6
    scene.view_settings.view_transform = "Standard"
    scene.view_settings.look = "None"
    scene.view_settings.exposure = 0
    scene.view_settings.gamma = 1
    if args.engine == "workbench":
        shading = scene.display.shading
        shading.light = "STUDIO"
        shading.color_type = "VERTEX"
        shading.show_shadows = True
        shading.show_cavity = True
        shading.cavity_type = "BOTH"
        shading.show_specular_highlight = True
        shading.show_object_outline = False
        shading.background_type = "WORLD"
    else:
        if args.engine == "eevee":
            scene.eevee.taa_render_samples = args.samples
        if args.engine == "cycles":
            scene.cycles.samples = args.samples
            # Some packaged Blender CPU builds omit OpenImageDenoise. Keep the
            # renderer portable rather than making an optional feature a hard dependency.
            scene.cycles.use_denoising = False
            scene.cycles.device = "CPU"
        world = bpy.data.worlds.new("AtlasWorld")
        world.use_nodes = True
        bg = world.node_tree.nodes.get("Background")
        bg.inputs["Color"].default_value = (.42, .48, .63, 1.)
        bg.inputs["Strength"].default_value = .35
        scene.world = world
        # Fixed world-axis studio light rig: warm key, soft fill and high rim.
        for name, location, energy, size, color in (
            ("AtlasKey", (-3.4,-4.8,6.5), 900, 5., (1.,.88,.73)),
            ("AtlasFill", (4.2,-2.1,3.0), 450, 4., (.74,.85,1.)),
            ("AtlasRim", (1.,4.5,5.5), 1000, 4., (1.,.90,.78)),
        ):
            light = bpy.data.lights.new(name, "AREA")
            light.energy = energy
            light.shape = "DISK"
            light.size = size
            light.color = color
            source = bpy.data.objects.new(name, light)
            source.location = location
            source.rotation_euler = (Vector((0,0,args.target_height)) - source.location).to_track_quat("-Z", "Y").to_euler()
            scene.collection.objects.link(source)
    return camera

def directions(mode):
    if mode in ("8","iso8"):
        return DIRECTIONS
    if mode == "4":
        return DIRECTIONS[::2]
    return DIRECTIONS[1::2]

def hide_unrelated(scene, rig):
    """Only export this character; never render stray stage props, planes or other rigs."""
    descendants = {rig}
    descendants.update(rig.children_recursive)
    for obj in scene.objects:
        if obj.type not in {"MESH", "CURVE", "SURFACE", "META", "FONT"}:
            continue
        skinned = any(mod.type == "ARMATURE" and mod.object == rig for mod in obj.modifiers)
        if obj not in descendants and not skinned:
            obj.hide_render = True
    if not any(o.type == "MESH" and not o.hide_render for o in scene.objects):
        raise ValueError("No renderable character meshes remain")

def main():
    args = parse()
    args.work.mkdir(parents=True, exist_ok=True)
    if args.model.suffix.lower() == ".glb":
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.ops.import_scene.gltf(filepath=str(args.model.resolve()))
    elif args.model.suffix.lower() != ".blend":
        raise ValueError("Use a .blend or .glb model")
    # .blend files are opened in the wrapper, prior to this script.
    scene = bpy.context.scene
    rig = choose_rig(scene, args.rig)
    hide_unrelated(scene, rig)
    start, end, source_clip = activate_clip(scene, rig, args.clip)
    related_tracks = activate_related_tracks(scene,rig,args.clip,start,end)
    if end <= start:
        raise ValueError(f"Clip {args.clip!r} has no positive-duration animation")
    fps = scene.render.fps / scene.render.fps_base
    duration = (end - start) / fps
    elevation = args.elevation if args.elevation is not None else (35.2643897 if args.directions.startswith("iso") else 10.)
    if not (0 <= elevation < 90):
        raise ValueError("Elevation must be in [0, 90)")
    camera = configure_stage(scene,args)
    target = Vector((args.pivot[0], args.pivot[1], args.pivot[2] + args.target_height))
    pivot = Vector(args.pivot)
    records = []
    for label, angle in directions(args.directions):
        az = math.radians(angle)
        el = math.radians(elevation)
        camera.location = target + Vector((math.sin(az)*math.cos(el), -math.cos(az)*math.cos(el), math.sin(el))) * 7.
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z","Y").to_euler()
        bpy.context.view_layer.update()
        proj = world_to_camera_view(scene, camera, pivot)
        xy = [round(proj.x*args.size, 4), round((1-proj.y)*args.size, 4)]
        for index in range(args.frames):
            divisor = args.frames if args.loop else args.frames - 1
            frame = start + (end-start)*index/divisor
            scene.frame_set(math.floor(frame), subframe=frame-math.floor(frame))
            filename = f"{label}_{index:02}.png"
            scene.render.filepath = str(args.work/filename)
            bpy.ops.render.render(write_still=True)
            records.append({
                "direction": label, "azimuth_degrees": angle, "index": index,
                "file": filename, "source_frame": round(frame, 6),
                "source_time_seconds": round((frame-start)/fps, 8),
                "pivot_px": xy,
            })
    data = {
        "schema": "tinykingdom-sprite-render-1",
        "model_name": args.model.stem, "clip": args.clip,
        "source_clip": source_clip, "related_tracks": related_tracks, "source_fps": fps,
        "source_start_frame": start, "source_end_frame": end,
        "source_duration_seconds": duration, "loop": args.loop,
        "frame_duration_seconds": duration / args.frames if args.loop else duration / (args.frames - 1),
        "size_px": args.size, "frame_count": args.frames, "directions": args.directions,
        "camera": {"ortho_scale_world":args.ortho_scale,"target_height_world":args.target_height,
                   "elevation_degrees":elevation,"pivot_world":list(args.pivot),"forward_axis":"-Y"},
        "renderer": args.engine, "render_samples": args.samples if args.engine != "workbench" else None,
        "blender_version": bpy.app.version_string,
        "frames": records,
    }
    (args.work/"render.json").write_text(json.dumps(data, indent=2)+"\n",encoding="utf-8")
    print("ATLAS_RENDER_COMPLETE", len(records), duration)

if __name__ == "__main__":
    main()
