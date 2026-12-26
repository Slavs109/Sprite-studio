"""python -m unittest discover -s 3D/tests     (needs bpy and numpy)"""
import json, math, struct, sys, unittest
from pathlib import Path
import numpy as np
LIB = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(LIB/"tools"))
import bpy
import anim, characters as C, motion, rig as R

def read_glb(path):
    data = path.read_bytes(); size = struct.unpack_from("<I", data, 12)[0]
    g = json.loads(data[20:20+size]); binary = data[28+size:]
    def arr(i):
        a = g["accessors"][i]; view = g["bufferViews"][a["bufferView"]]
        dtype = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}[a["componentType"]]
        width = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
        assert "byteStride" not in view or view["byteStride"] == dtype().nbytes*width
        out = np.frombuffer(binary, dtype, a["count"]*width, view.get("byteOffset", 0)+a.get("byteOffset", 0))
        return out.reshape(a["count"], width)
    return g, arr

MANIFEST = json.loads((LIB/"manifest.json").read_text())
CLIPS = json.loads((LIB/"exports/godot/clips.json").read_text())

class Library(unittest.TestCase):
    def test_counts(self):
        self.assertGreaterEqual(len(CLIPS), 150)
        self.assertEqual(set(CLIPS), set(anim.CLIPS))
        for name in list(C.PROFESSIONS) + list(C.BASE):
            self.assertTrue((LIB/f"exports/glb/professions/{name}.glb").exists(), name)

    def test_skin_weights(self):
        for path in sorted((LIB/"exports/glb/professions").glob("*.glb")):
            g, arr = read_glb(path)
            self.assertEqual(len(g["skins"]), 1, path.name)
            joints = len(g["skins"][0]["joints"])
            self.assertEqual(joints, len(R.BONES), path.name)
            for mesh in g["meshes"]:
                for prim in mesh["primitives"]:
                    a = prim["attributes"]
                    for key in ("POSITION", "NORMAL", "TEXCOORD_0", "COLOR_0", "JOINTS_0", "WEIGHTS_0"):
                        self.assertIn(key, a, f"{path.name} {mesh['name']}")
                    w = arr(a["WEIGHTS_0"]).astype(np.float64)
                    if w.max() > 1.5: w /= 255 if w.max() < 256 else 65535
                    np.testing.assert_allclose(w.sum(1), 1, atol=.02, err_msg=f"{path.name} {mesh['name']}")
                    self.assertLess(arr(a["JOINTS_0"]).max(), joints)

    def test_only_the_body_shape_is_on_by_default(self):
        for name, d in {**C.PROFESSIONS, **C.BASE}.items():
            g, _ = read_glb(LIB/f"exports/glb/professions/{name}.glb")
            for mesh in g["meshes"]:
                names = mesh.get("extras", {}).get("targetNames", [])
                for key, value in zip(names, mesh.get("weights", [])):
                    self.assertEqual(value, C.body_weights(d).get(key, 0), f"{name} {mesh['name']} {key}")

    def test_clips_loop_and_do_not_pop(self):
        motion.set_rest(self.rig())
        for name, c in anim.CLIPS.items():
            quats, loc = motion.bone_keys(name)
            for bone, q in quats.items():
                self.assertTrue(np.isfinite(q).all(), f"{name} {bone}")
                if c["loop"]:
                    self.assertGreater(abs(float(q[0] @ q[-1])), .9999, f"{name} {bone} does not loop")
            if not name.startswith(("sprint", "dance_spin")):
                for bone in ("pelvis", "spine_01", "head"):
                    step = np.abs((quats[bone][1:]*quats[bone][:-1]).sum(1)).clip(0, 1)
                    self.assertLess(math.degrees(2*math.acos(step.min())), 30, f"{name} {bone} pops")

    def test_planted_foot_matches_ground_speed(self):
        for name in ("walk_fwd", "walk_back", "walk_left"):
            c = anim.CLIPS[name]; n = c["frames"]
            feet = [anim.solve(c["fn"](f/n))[1]["foot.L"] for f in range(n//2)]
            speeds = [(b-a).xy.length*anim.FPS for a, b in zip(feet, feet[1:])]
            for s in speeds[1:-1]:
                self.assertAlmostEqual(s, c["speed"], delta=c["speed"]*.08, msg=name)

    def test_sprite_metadata(self):
        from PIL import Image
        files = list((LIB.parent/"2D/metadata").glob("*.json"))
        self.assertGreaterEqual(len(files), 8)
        for f in files:
            m = json.loads(f.read_text())
            path = LIB.parent/"2D/sprite_atlases"/m["character"]/m["image"]
            im = Image.open(path)
            self.assertEqual(im.size, (m["cell"][0]*m["frames"], m["cell"][1]*len(m["directions"])))
            self.assertEqual(im.mode, "RGBA")
            alpha = np.array(im.getchannel("A"))
            self.assertEqual(int(alpha[0].max()), 0, f"{f.name} touches the top edge")

    def rig(self):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        return R.make_rig()

if __name__ == "__main__":
    unittest.main()
