"""Fast deterministic asset integrity gate for complete v2 role and motion exports."""
import hashlib,json,pathlib,struct,unittest
ROOT=pathlib.Path(__file__).resolve().parent/'assets'/'3d'/'v2'
def read_glb(p):
    b=p.read_bytes();magic,ver,n=struct.unpack_from('<4sII',b,0)
    assert magic==b'glTF' and ver==2 and n==len(b)
    size,kind=struct.unpack_from('<I4s',b,12);assert kind==b'JSON'
    return b,json.loads(b[20:20+size])
class V2AssetTests(unittest.TestCase):
    def test_catalogue_integrity(self):
        rows=json.loads((ROOT/'citizens/asset_manifest.json').read_text())
        self.assertEqual(len(rows),32)
        self.assertEqual(len(set(r['role'] for r in rows)),25)
        self.assertEqual({p.name for p in (ROOT/'exports/glb').glob('*_sculpt.glb')},{r['file'] for r in rows})
        for r in rows:
            with self.subTest(name=r['file']):
                b,g=read_glb(ROOT/'exports/glb'/r['file'])
                self.assertEqual(hashlib.sha256(b).hexdigest(),r['sha256'])
                self.assertEqual(len(b),r['size_bytes'])
                self.assertEqual(len(g['skins'][0]['joints']),95)
                self.assertGreaterEqual(len(g['animations']),5)
                self.assertEqual({a['name'] for a in g['animations']},set(r['clips']))
                self.assertTrue(g.get('images'))
                self.assertTrue(all('JOINTS_0' in q['attributes'] and 'WEIGHTS_0' in q['attributes'] and 'TEXCOORD_0' in q['attributes'] for mesh in g['meshes'] for q in mesh['primitives']))
    def test_shared_motion_libraries(self):
        by=json.loads((ROOT/'animations/glb/manifest.json').read_text());self.assertEqual(len(by),7)
        all_clips=set()
        for file,r in by.items():
            with self.subTest(file=file):
                b,g=read_glb(ROOT/'animations/glb'/file);self.assertEqual(hashlib.sha256(b).hexdigest(),r['sha256'])
                self.assertEqual(len(g['skins'][0]['joints']),95)
                clips={a['name'] for a in g['animations']};self.assertEqual(clips,set(r['clips']))
                self.assertFalse(clips&all_clips);all_clips.update(clips)
        self.assertEqual(len(all_clips),265)
        source=json.loads((ROOT/'animations/motion_manifest.json').read_text())['clips']
        self.assertEqual(all_clips,set(source)|{'work','interact','emote'}|{n+'_root' for n,r in source.items() if r.get('root_motion')})
    def test_lod_integrity(self):
        m=json.loads((ROOT/'lod/final_lod_manifest.json').read_text())
        self.assertTrue(m['complete'])
        self.assertEqual(len(m['roles']),32)
        self.assertEqual(sum(len(r['tiers']) for r in m['roles']),64)
        files=set()
        for r in m['roles']:
            self.assertEqual(hashlib.sha256((ROOT/'exports/glb'/r['reference_glb']).read_bytes()).hexdigest(),r['reference_sha256'])
            billboard=r['billboard'];self.assertTrue(billboard['available'])
            self.assertEqual(billboard['source_sha256'],r['reference_sha256'])
            self.assertEqual(hashlib.sha256((ROOT/'lod'/billboard['metadata']).read_bytes()).hexdigest(),billboard['metadata_sha256'])
            for page in billboard['pages']:
                self.assertEqual(hashlib.sha256((ROOT/'lod'/page['path']).read_bytes()).hexdigest(),page['sha256'])
            for t in r['tiers']:
                data,d=read_glb(ROOT/'lod'/t['path'])
                self.assertEqual(hashlib.sha256(data).hexdigest(),t['sha256'])
                self.assertEqual(len(d['skins'][0]['joints']),95)
                self.assertLessEqual(t['triangles'],7500 if t['level']==1 else 2200)
                files.add(t['path'])
        self.assertEqual(files,{p.name for p in (ROOT/'lod').glob('*_lod[12].glb')})
if __name__=='__main__':unittest.main()
