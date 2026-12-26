#!/usr/bin/env python3
"""Blender CLI visual comparison of real GLB LOD tiers at identical camera scale.

blender -b --python-exit-code 1 --python this.py -- OUT.png LOD0.glb LOD1.glb LOD2.glb
Workbench uses imported vertex colors + identical lighting; it does not simulate
mobile shaders or evaluate every occupation/animation. Optional --cycles uses
actual material nodes and CPU ray tracing for an authored-material proof.
"""
import argparse
import math
import pathlib
import sys
import bpy
from mathutils import Vector

def box(objs):
    points=[o.matrix_world@Vector(p) for o in objs if o.type=="MESH" for p in o.bound_box]
    return [min(p[i] for p in points) for i in range(3)],[max(p[i] for p in points) for i in range(3)]

def point_at(obj, xyz):
    obj.rotation_euler=(Vector(xyz)-obj.location).to_track_quat('-Z','Y').to_euler()

def light(name,loc,energy,size):
    data=bpy.data.lights.new(name,"AREA")
    ob=bpy.data.objects.new(name,data);bpy.context.scene.collection.objects.link(ob)
    ob.location=loc;data.energy=energy;data.shape="DISK";data.size=size;point_at(ob,(0,0,1))
    return ob

def main(argv):
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("output",type=pathlib.Path)
    p.add_argument("lods",nargs="+",type=pathlib.Path)
    p.add_argument("--cycles",action="store_true")
    p.add_argument("--camera-angle",type=float,default=18.0,help="Character yaw, degrees from frontal camera")
    p.add_argument("--resolution",type=int,default=1200)
    p.add_argument("--morph",action="append",default=[],help="Set named morph value across all matching meshes, e.g. Body_Stocky=0.6")
    args=p.parse_args(argv)
    morph_values={k:float(v) for k,v in (x.split("=",1) for x in args.morph)}
    bpy.ops.wm.read_factory_settings(use_empty=True)
    width=height=0.
    ranges=[]
    for f in args.lods:
        before=set(bpy.data.objects)
        bpy.ops.import_scene.gltf(filepath=str(f.resolve()))
        obs=[o for o in bpy.data.objects if o not in before]
        for ob in obs:
            if ob.type=="ARMATURE":
                ob.animation_data_clear()
                ob.data.pose_position="REST"
                for bone in ob.pose.bones:
                    bone.matrix_basis.identity()
            if ob.type=="MESH" and ob.data.shape_keys:
                ob.data.shape_keys.animation_data_clear()
                for key in ob.data.shape_keys.key_blocks:
                    key.value=morph_values.get(key.name,0.)
                    if key.name in morph_values:
                        print("MORPH_APPLIED",f.name,ob.name,key.name,key.value)
        bpy.context.view_layer.update()
        lo,hi=box(obs)
        width=max(width,hi[0]-lo[0],hi[1]-lo[1]);height=max(height,hi[2]-lo[2])
        ranges.append((obs,lo,hi))
    gap=max(width*1.4,height*.7)
    for j,(obs,lo,hi) in enumerate(ranges):
        pivot=bpy.data.objects.new("LOD_"+str(j),None);bpy.context.scene.collection.objects.link(pivot)
        # Parent only hierarchy roots; preserve world transforms. Rotate around
        # character origin and center using its actual world bounds.
        for o in obs:
            if o.parent not in obs:
                world=o.matrix_world.copy();o.parent=pivot;o.matrix_world=world
        pivot.rotation_euler[2]=math.radians(args.camera_angle)
        bpy.context.view_layer.update()
        lo2,hi2=box(obs)
        pivot.location=Vector(((j-(len(ranges)-1)/2)*gap-(lo2[0]+hi2[0])/2,
                               -(lo2[1]+hi2[1])/2,-lo2[2]))
    scene=bpy.context.scene
    c=bpy.data.cameras.new("Review_Camera");camera=bpy.data.objects.new("Review_Camera",c)
    scene.collection.objects.link(camera)
    camera.location=(0,-6,1.1+height*.55);point_at(camera,(0,0,height*.53));scene.camera=camera
    c.type="ORTHO";c.ortho_scale=max(len(ranges)*gap+.2,height*2.1)
    scene.render.resolution_x=args.resolution
    scene.render.resolution_y=int(args.resolution*.62)
    scene.render.resolution_percentage=100
    scene.render.image_settings.file_format="PNG"
    scene.render.film_transparent=False
    if args.cycles:
        scene.render.engine="CYCLES";scene.cycles.samples=24;scene.cycles.use_denoising=True
        scene.world=bpy.data.worlds.new("review_world");scene.world.use_nodes=True
        scene.world.node_tree.nodes.get("Background").inputs[0].default_value=(.18,.19,.24,1)
        scene.world.node_tree.nodes.get("Background").inputs[1].default_value=.5
        light("key",(-3,-4,6),500,5);light("fill",(4,-2,4),320,5);light("rim",(1,3,5),600,4)
        # Warm matte world; no added geometry occludes silhouette.
        scene.view_settings.view_transform="AgX"
    else:
        scene.render.engine="BLENDER_WORKBENCH"
        shade=scene.display.shading
        shade.light="STUDIO";shade.color_type="VERTEX"
        shade.show_shadows=True;shade.show_cavity=True;shade.cavity_type="BOTH"
        shade.curvature_ridge_factor=1.15;shade.curvature_valley_factor=1.1
        shade.background_type="WORLD"
        scene.world=bpy.data.worlds.new("review_world");scene.world.color=(.07,.075,.09)
    args.output.parent.mkdir(parents=True,exist_ok=True)
    scene.render.filepath=str(args.output.resolve())
    bpy.ops.render.render(write_still=True)
    print("LOD_COMPARISON_RENDERED",args.output)
if __name__=="__main__":
    main(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else sys.argv[1:])
