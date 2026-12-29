"""Structural regression for the premium modular witch."""
import importlib.util, pathlib, unittest
P = pathlib.Path(__file__).resolve().parent / 'assets/3d/premium-witch/source/validate.py'
S = importlib.util.spec_from_file_location('validate_premium_witch', P); M = importlib.util.module_from_spec(S); S.loader.exec_module(M)
class PremiumWitchTests(unittest.TestCase):
    def test_glbs_rig_modules_and_clips(self): self.assertGreaterEqual(len(M.validate()), 30)
if __name__ == '__main__': unittest.main()
