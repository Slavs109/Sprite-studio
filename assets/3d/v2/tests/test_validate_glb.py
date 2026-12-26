#!/usr/bin/env python3
"""Small deterministic GLB fixture tests; production assets are validated separately."""
from __future__ import annotations
import json
import pathlib
import struct
import tempfile
import unittest
import sys
sys.path.insert(0,str(pathlib.Path(__file__).resolve().parent))
from validate_glb import validate, Policy

def fixture(path, *, uv=True, weight=.75, bounds=True, missing_material=False, anim_times=(0.,1.), bad_joint=False):
    buf=bytearray()
    views=[]
    accessors=[]
    def pack(fmt, rows, ctype, atype):
        while len(buf)%4:buf.append(0)
        offset=len(buf)
        for r in rows:buf.extend(struct.pack('<'+fmt,*r))
        views.append({"buffer":0,"byteOffset":offset,"byteLength":len(buf)-offset})
        accessors.append({"bufferView":len(views)-1,"componentType":ctype,"count":len(rows),"type":atype})
        return len(accessors)-1
    pos=pack('fff',[(0,0,0),(1,0,0),(0,1,0)],5126,'VEC3')
    normal=pack('fff',[(0,0,1)]*3,5126,'VEC3')
    ids=pack('H',[(0,),(1,),(2 if bounds else 8,)],5123,'SCALAR')
    tex=pack('ff',[(0,0),(1,0),(0,1)],5126,'VEC2')
    joints=pack('BBBB',[(1 if bad_joint else 0,0,0,0)]*3,5121,'VEC4')
    weights=pack('ffff',[(weight,0.25,0,0)]*3,5126,'VEC4')
    mat=pack('f'*16,[(1,0,0,0,0,1,0,0,0,0,1,0,0,0,0,1)],5126,'MAT4')
    ts=pack('f',[(t,) for t in anim_times],5126,'SCALAR')
    vals=pack('fff',[(0,0,0),(0,1,0)],5126,'VEC3')
    attrs={"POSITION":pos,"NORMAL":normal,"JOINTS_0":joints,"WEIGHTS_0":weights}
    if uv:attrs["TEXCOORD_0"]=tex
    prim={"attributes":attrs,"indices":ids}
    if not missing_material:prim["material"]=0
    doc={"asset":{"version":"2.0"},"scene":0,"scenes":[{"nodes":[0,1]}],
         "nodes":[{"name":"joint"},{"name":"skinned","mesh":0,"skin":0}],
         "skins":[{"joints":[0],"inverseBindMatrices":mat}],
         "meshes":[{"primitives":[prim]}],"materials":[{"pbrMetallicRoughness":{"roughnessFactor":.8,"metallicFactor":0}}],
         "animations":[{"name":"move","channels":[{"target":{"node":0,"path":"translation"},"sampler":0}],
                        "samplers":[{"input":ts,"output":vals}]}],
         "bufferViews":views,"accessors":accessors,"buffers":[{"byteLength":len(buf)}]}
    while len(buf)%4:buf.append(0)
    raw=json.dumps(doc,separators=(",",":")).encode()
    raw+=b' '*((-len(raw))%4)
    data=struct.pack('<4sII',b'glTF',2,12+8+len(raw)+8+len(buf))
    data+=struct.pack('<I4s',len(raw),b'JSON')+raw+struct.pack('<I4s',len(buf),b'BIN\x00')+buf
    path.write_bytes(data)

class TestValidation(unittest.TestCase):
    def check(self,**kwargs):
        with tempfile.TemporaryDirectory() as td:
            path=pathlib.Path(td)/"case.glb"
            fixture(path,**kwargs)
            return validate(path,Policy(min_joints=1,min_clips=1))
    def test_valid(self):
        r=self.check()
        self.assertTrue(r.ok,r.issues)
        self.assertEqual(r.metrics["triangles"],1)
        self.assertEqual(r.metrics["normalized_skinned_vertices"],3)
    def test_missing_uv(self):
        self.assertIn("no TEXCOORD_0",str(self.check(uv=False).issues))
    def test_bad_weights(self):
        self.assertIn("weights sum",str(self.check(weight=.3).issues))
    def test_bad_joint(self):
        self.assertIn("joint out of range",str(self.check(bad_joint=True).issues))
    def test_bad_index(self):
        self.assertIn("out-of-range",str(self.check(bounds=False).issues))
    def test_missing_material(self):
        self.assertIn("missing/invalid material",str(self.check(missing_material=True).issues))
    def test_bad_animation_time(self):
        self.assertIn("invalid key times",str(self.check(anim_times=(1.,0.)).issues))
    def test_bad_header(self):
        with tempfile.TemporaryDirectory() as td:
            p=pathlib.Path(td)/"bad.glb";p.write_bytes(b"garbage")
            self.assertFalse(validate(p).ok)

if __name__=="__main__":
    unittest.main()
