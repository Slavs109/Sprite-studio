"""Regression coverage for the shared 3D atlas."""
import importlib.util
import pathlib
import unittest
path=pathlib.Path(__file__).resolve().parent/'assets'/'3d'/'source-blender'/'validate_citizens.py'
spec=importlib.util.spec_from_file_location('validate_citizens',path)
module=importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
class CitizenAssetTests(unittest.TestCase):
    def test_glb_skins_animations_geometry(self):
        self.assertEqual(len(module.validate()),45)
if __name__=='__main__':unittest.main()
