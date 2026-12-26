"""Checks the exported 3D citizens without Blender: clips, skeleton, skins, budgets."""
import json, struct, unittest
from pathlib import Path

ROOT = Path(__file__).parent / "assets/3d"
MANIFEST = json.loads((ROOT / "rigs/manifest.json").read_text())

def gltf(path):
    data = path.read_bytes()
    size = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20:20 + size])

class Citizens(unittest.TestCase):
    def test_every_model(self):
        for name, info in MANIFEST["models"].items():
            with self.subTest(name):
                g = gltf(ROOT / info["file"])
                self.assertEqual({a["name"] for a in g["animations"]}, set(MANIFEST["clips"]))
                self.assertEqual(len(g["skins"]), 1)
                joints = {g["nodes"][i]["name"] for i in g["skins"][0]["joints"]}
                self.assertEqual(joints, set(MANIFEST["bones"]))
                meshes = [n for n in g["nodes"] if "mesh" in n]
                self.assertEqual({n["name"] for n in meshes}, set(info["parts"]))
                for node in meshes:
                    self.assertIn("skin", node)
                    for prim in g["meshes"][node["mesh"]]["primitives"]:
                        self.assertIn("WEIGHTS_0", prim["attributes"])
                if "triangles" in info:
                    self.assertLess(info["triangles"], 7000)

if __name__ == "__main__":
    unittest.main()
