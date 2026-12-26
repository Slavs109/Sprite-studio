#!/usr/bin/env python3
"""Blender Workbench actual 3D catalogue contact sheet for one completed LOD tier.
Uniform orthographic scale, source preset weights, shared light; review does not
cover occupational animations or device rendering.
"""
import argparse,math,pathlib,sys,json
import bpy
from mathutils import Vector
def bounds(objs):
    points=[ob.matrix_world@Vector(c) for ob in objs if ob.type=="MESH" for c in ob.bound_box]
    return [min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]
def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("batch_root",type=pathlib.Path);p.add_argument("output",type=pathlib.Path)
    p.add_argument("--tier",type=int,choices=[1,2],default=1);p.add_argument("--columns",type=int,default=8)
    p.add_argument("--resolution",type=int,default=1800)
    p.add_argument("--yaw",type=float,default=18)
    args=p.parse_args(argv)
    manifest=args.batch_root/"final_lod_manifest.json"
    merged=manifest.is_file()
    if not merged:manifest=args.batch_root/"batch_lod_manifest.json"
    batch=json.loads(manifest.read_text())
    roles=batch["roles"] if merged else [r for r in batch["roles"] if r["status"] in ("validated","verified_existing")]
    if not roles:raise RuntimeError("No validated role LODs to review")
    bpy.ops.wm.read_factory_settings(use_empty=True)
    imported=[];width=height=0.
    for row in roles:
        tier=next(t for t in row["tiers"] if t["level"]==args.tier)
        f=args.batch_root/tier["path"] if merged else args.batch_root/row["output"]/tier["file"]
        before=set(bpy.data.objects);bpy.ops.import_scene.gltf(filepath=str(f.resolve()))
        objs=[o for o in bpy.data.objects if o not in before]
        for ob in objs:
            if ob.type=="ARMATURE":
                ob.animation_data_clear();ob.data.pose_position="REST"
                for b in ob.pose.bones:b.matrix_basis.identity()
            if ob.type=="MESH" and ob.data.shape_keys:ob.data.shape_keys.animation_data_clear()
        pivot=bpy.data.objects.new(f.name,None);bpy.context.scene.collection.objects.link(pivot)
        for o in objs:
            if o.parent not in objs:
                m=o.matrix_world.copy();o.parent=pivot;o.matrix_world=m
        pivot.rotation_euler[2]=math.radians(args.yaw);bpy.context.view_layer.update()
        lo,hi=bounds(objs)
        width=max(width,hi[0]-lo[0]);height=max(height,hi[2]-lo[2])
        imported.append((pivot,lo,hi,row["role"].removesuffix("_sculpt").replace("_"," ")))
    gap_x=max(width+.25,height*.7);gap_z=height+.42
    cols=min(args.columns,len(imported));cols=max(1,cols)
    rows=math.ceil(len(imported)/cols)
    for j,(pivot,lo,hi,name) in enumerate(imported):
        c=j%cols;r=j//cols
        x=(c-(cols-1)/2)*gap_x;z=(rows-1-r)*gap_z
        pivot.location=(x-(lo[0]+hi[0])/2,-(lo[1]+hi[1])/2,z-lo[2])
        font=bpy.data.curves.new("label_"+str(j),"FONT")
        font.body=name;font.size=.16;font.align_x="CENTER";font.align_y="CENTER"
        font.extrude=0.
        label=bpy.data.objects.new("label_"+str(j),font);bpy.context.scene.collection.objects.link(label)
        label.location=(x,-.8,z-.16);label.rotation_euler=(math.pi/2,0,0)
    scene=bpy.context.scene
    cam=bpy.data.cameras.new("review_camera");camera=bpy.data.objects.new("review_camera",cam)
    scene.collection.objects.link(camera);scene.camera=camera
    center=(rows-1)*gap_z/2+height/2-.12
    camera.location=(0,-10,center)
    camera.rotation_euler=(math.pi/2,0,0)
    cam.type="ORTHO";cam.ortho_scale=cols*gap_x+.3
    scene.render.engine="BLENDER_WORKBENCH";shade=scene.display.shading
    shade.light="STUDIO";shade.color_type="VERTEX";shade.show_shadows=True
    shade.show_cavity=True;shade.cavity_type="BOTH";shade.background_type="WORLD"
    scene.world=bpy.data.worlds.new("review_world");scene.world.color=(.07,.075,.09)
    scene.render.resolution_x=args.resolution
    scene.render.resolution_y=math.ceil(args.resolution*(rows*gap_z+.3)/(cols*gap_x+.3))
    scene.render.resolution_percentage=100;scene.render.image_settings.file_format="PNG"
    args.output.parent.mkdir(parents=True,exist_ok=True);scene.render.filepath=str(args.output.resolve())
    bpy.ops.render.render(write_still=True)
    print("CATALOGUE_LOD_RENDER_PASS",len(imported),args.tier,args.output)
if __name__=="__main__":main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
