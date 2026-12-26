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
        self.assertEqual(hashlib.sha256(self.glb).hexdigest(),'c715aa513d6202654983d00b9c1d46afc7cb7fe9c091da8927b96fff21fb7a89')
    def test_skin_clips(self):
        self.assertEqual(len(self.data['skins'][0]['joints']),95)
        self.assertEqual({a['name'] for a in self.data['animations']},set('idle walk run sleep sit talk work dig harvest attack'.split()))
        for a in self.data['animations']:
            self.assertTrue(any(c['target']['path']=='rotation' for c in a['channels']),a['name'])
    def test_model_triangle_count(self):
        p=self.data['meshes'][0]['primitives'][0]
        self.assertEqual(self.data['accessors'][p['indices']]['count']//3,30000)
    def test_manifest_no_permissions(self):
        self.assertNotIn('uses-permission',(ROOT/'app/src/main/AndroidManifest.xml').read_text())
    def test_scripts_local(self):
        html=(ASSETS/'index.html').read_text()
        self.assertIn("connect-src 'none'",html)
        for path in re.findall(r'(?:src|href)="([^"]+)"',html):
            self.assertTrue((ASSETS/path).is_file())
if __name__=='__main__': unittest.main(verbosity=2)
