"""Split the verified full library into independent smaller category bundles.
Run blender -b -t 1 --python-exit-code 1 --python split_library.py.
"""
from pathlib import Path
import bpy,json
HERE=Path(__file__).resolve().parent
source=HERE/'citizen_motion_library.blend'
checks={}
for category in ('locomotion','daily_life','farming','professions','combat','emotions'):
    bpy.ops.wm.open_mainfile(filepath=str(source))
    bpy.context.preferences.filepaths.save_version=0
    for action in list(bpy.data.actions):
        if action.get('source_category')!=category:bpy.data.actions.remove(action)
    a=list(bpy.data.actions)
    assert a and all(ac.get('source_category')==category for ac in a)
    for ac in a:ac.use_fake_user=True
    f=HERE/category/'motions.blend'
    bpy.ops.wm.save_as_mainfile(filepath=str(f),compress=True)
    checks[category]={'count':len(a),'bytes':f.stat().st_size,'names':sorted(ac.name for ac in a)}
(HERE/'category_library_validation.json').write_text(json.dumps(checks,indent=2)+'\n')
print('SPLIT_LIBRARY',json.dumps({k:{x:v for x,v in c.items() if x!='names'} for k,c in checks.items()}))
