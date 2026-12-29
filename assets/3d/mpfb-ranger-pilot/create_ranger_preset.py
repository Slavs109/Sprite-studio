"""Create the reviewed MPFB donor using only official CC0 system assets."""
import bpy, importlib, pathlib, os
m=importlib.import_module("bl_ext.user_default.mpfb.services")
H=m.HumanService; T=m.TargetService; A=m.AssetService
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
d=T.get_default_macro_info_dict(); d.update({'gender':0.15,'age':0.48,'muscle':0.65,'weight':0.48})
b=H.create_human(macro_detail_dict=d)
root=pathlib.Path(os.environ.get("MPFB_ASSETS","system-assets")).resolve()
H.set_character_skin(str(root/"skins/young_caucasian_male/young_caucasian_male.mhmat"), b, skin_type="GAMEENGINE")
rig=H.add_builtin_rig(b,'game_engine')
for file,kind in [
    ('eyes/low-poly/low-poly.mhclo','Eyes'),
    ('eyebrows/eyebrow001/eyebrow001.mhclo','Eyebrows'),
    ('eyelashes/eyelashes01/eyelashes01.mhclo','Eyelashes'),
    ('hair/short03/short03.mhclo','Hair'),
    ('clothes/male_casualsuit01/male_casualsuit01.mhclo','Clothes'),
    ('clothes/shoes01/shoes01.mhclo','Clothes')]:
    o=H.add_mhclo_asset(str(root/file),b,asset_type=kind,subdiv_levels=0,material_type="GAMEENGINE")
    print("ASSET",kind,o.name,len(o.data.vertices))
H.serialize_to_json_file(b,os.path.abspath('human.ranger.json'),save_clothes=True)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('ranger-mpfb-donor.blend'))
