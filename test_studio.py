import unittest
import tempfile
import json
from pathlib import Path
from PIL import Image
from studio import split_sheet, export_frames
class Tests(unittest.TestCase):
    def test_split(self):
        frames=split_sheet(Image.new("RGBA",(64,32)),4,2)
        self.assertEqual(len(frames),8)
        self.assertEqual(frames[0].size,(16,16))
    def test_invalid_grid(self):
        with self.assertRaises(ValueError): split_sheet(Image.new("RGBA",(10,10)),3,2)
    def test_export(self):
        with tempfile.TemporaryDirectory() as d:
            export_frames([Image.new("RGBA",(8,8))],d,12)
            self.assertTrue((Path(d)/"frame_0000.png").exists())
            self.assertEqual(json.loads((Path(d)/"animation.json").read_text())["fps"],12)
