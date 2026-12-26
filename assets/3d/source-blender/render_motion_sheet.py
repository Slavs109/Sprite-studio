"""Render the actual retargeted source poses, no flat sprite substitutions."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import build_citizens as b
import retarget_citizen_rig as r
import bpy
from mathutils import Vector
def main():
    out=Path(__file__).resolve().parents[1]
    b.clear();scene=bpy.context.scene
    specs=b.variants()
    rows=[('farmer','harvest'),('miner','mine'),('knight','attack')]
    for row,(role,clip) in enumerate(rows):
        for col,t in enumerate((0,.24,.48,.78)):
            collection=bpy.data.collections.new(f'{role}_{col}');scene.collection.children.link(collection)
            rig,_=b.make_character(role,specs[role],collection)
            r.pose(rig,r.SOURCE[clip]['ch'],t,role,clip)
            rig.rotation_euler.z=-.67
            rig.location=((col-1.5)*2.05,0,(2-row)*2.48)
    ca=bpy.data.cameras.new('MotionCamera');cam=bpy.data.objects.new('MotionCamera',ca);scene.collection.objects.link(cam)
    cam.location=(.15,-21,6.7);cam.rotation_euler=(Vector((0,0,3.45))-cam.location).to_track_quat('-Z','Y').to_euler();ca.type='ORTHO';ca.ortho_scale=9.15;scene.camera=cam
    scene.render.engine='BLENDER_WORKBENCH';scene.display.shading.light='STUDIO';scene.display.shading.color_type='VERTEX';scene.display.shading.show_shadows=True;scene.display.shading.background_type='WORLD'
    scene.world.color=(.055,.075,.105);scene.view_settings.view_transform='Standard';scene.view_settings.look='None';scene.view_settings.exposure=.65
    scene.render.resolution_x=1400;scene.render.resolution_y=1200;scene.render.resolution_percentage=100;scene.render.image_settings.file_format='PNG';scene.render.filepath=str(out/'references'/'citizen_motion_sheet.png');bpy.ops.render.render(write_still=True)
if __name__=='__main__':main()
