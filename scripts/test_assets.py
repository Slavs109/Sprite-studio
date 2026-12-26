import base64,hashlib,json,re,struct,unittest,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
ASSETS=ROOT/'app/src/main/assets'
class AssetTests(unittest.TestCase):
    def setUp(self):
        self.glb=base64.b64decode(re.search(r'window.PEASANT_GLB="([A-Za-z0-9+/=]+)"',(ASSETS/'peasant-data.js').read_text()).group(1))
        magic,version,size=struct.unpack_from('<4sII',self.glb)
        self.assertEqual((magic,version,size),(b'glTF',2,len(self.glb)))
        n,kind=struct.unpack_from('<II',self.glb,12)
        self.assertEqual(kind,0x4e4f534a)
        self.data=json.loads(self.glb[20:20+n])
    def test_model_source_checksum(self):
        self.assertEqual(hashlib.sha256(self.glb).hexdigest(),'15a0ba0fe4cbbad9ab45d8f58d9032cee0abd10ad7cc237192b52144bd7cebce')
    def test_skin_clips(self):
        self.assertEqual(len(self.data['skins'][0]['joints']),95)
        self.assertEqual({a['name'] for a in self.data['animations']},set('idle walk run sleep sit talk work dig harvest attack'.split()))
        for a in self.data['animations']:
            self.assertTrue(any(c['target']['path']=='rotation' for c in a['channels']),a['name'])
    def test_model_triangle_count(self):
        mesh=next(m for m in self.data['meshes'] if any('TEXCOORD_0' in p['attributes'] for p in m['primitives']))
        p=mesh['primitives'][0]
        self.assertEqual(self.data['accessors'][p['indices']]['count']//3,30000)
    def test_real_pbr_maps_and_uvs(self):
        pbr=next(m for m in self.data['materials'] if 'Peasant UV PBR' in m['name'])
        slots=pbr['pbrMetallicRoughness']
        indices=[slots['baseColorTexture']['index'],slots['metallicRoughnessTexture']['index'],pbr['normalTexture']['index'],pbr['occlusionTexture']['index']]
        self.assertEqual(len(set(indices)),3)
        self.assertEqual(pbr['occlusionTexture']['index'],slots['metallicRoughnessTexture']['index'])
        for i in set(indices):
            image=self.data['images'][self.data['textures'][i]['source']]
            self.assertEqual(image['mimeType'],'image/png')
            self.assertIn('bufferView',image)
        body=next(m for m in self.data['meshes'] if any('TEXCOORD_0' in p['attributes'] for p in m['primitives']))
        self.assertIn('TEXCOORD_0',body['primitives'][0]['attributes'])
        self.assertNotIn('COLOR_0',body['primitives'][0]['attributes'])
    def test_facial_meshes_and_blink_tracks(self):
        names={m['name'] for m in self.data['meshes']}
        self.assertIn('Eye lens eye_l',names)
        self.assertIn('Eye lens eye_r',names)
        self.assertIn('Brass buckle frame',names)
        self.assertIn('Left brass vest pin',names)
        self.assertIn('Right brass vest pin',names)
        for animation in self.data['animations']:
            channels=[c for c in animation['channels'] if c['target']['path']=='scale' and self.data['nodes'][c['target']['node']]['name'] in ('eye_l','eye_r')]
            self.assertEqual(len(channels),2,animation['name'])
    def test_manifest_no_permissions(self):
        self.assertNotIn('uses-permission',(ROOT/'app/src/main/AndroidManifest.xml').read_text())
    def test_scripts_local(self):
        html=(ASSETS/'index.html').read_text()
        self.assertIn("connect-src blob: data:",html)
        self.assertIn("default-src 'none'",html)
        self.assertNotIn('http:',html)
        self.assertNotIn('https:',html)
        for path in re.findall(r'(?:src|href)="([^"]+)"',html):
            self.assertTrue((ASSETS/path).is_file())
if __name__=='__main__': unittest.main(verbosity=2)
