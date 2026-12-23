import unittest
from sprite_library import CATALOG, starter
class LibraryTests(unittest.TestCase):
    def test_starters(self):
        for name in CATALOG:
            im=starter(name)
            self.assertEqual(im.size,(128,32))
            self.assertEqual(im.mode,"RGBA")
            self.assertIsNotNone(im.getbbox())
    def test_invalid(self):
        with self.assertRaises(ValueError): starter("unknown")
