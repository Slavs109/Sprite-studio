"""Pure Python catalog regression tests (no Blender dependency)."""
import hashlib,json,math,unittest
from collections import Counter
from pathlib import Path
import catalog
class MotionCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):cls.clips=catalog.clips()
    def test_canonical_preserved(self):
        source=json.loads(catalog.SOURCE.read_text())['humans']['clips']
        self.assertEqual(len(source),38)
        self.assertEqual({k:self.clips[k] for k in source},source)
    def test_counts_and_categories(self):
        self.assertGreaterEqual(len(self.clips),150)
        cats=Counter(c['category'] for c in catalog.metadata().values())
        self.assertGreaterEqual(len(cats),6)
        self.assertEqual(sum(cats.values()),len(self.clips))
    def test_distinct_curves_not_name_or_duration(self):
        seen={}
        for n,c in self.clips.items():
            ch=json.dumps(c['ch'],sort_keys=True)
            h=hashlib.sha256(ch.encode()).hexdigest()
            self.assertNotIn(h,seen,(n,seen.get(h)))
            seen[h]=n
    def test_normalized_frames_finite(self):
        for n,c in self.clips.items():
            self.assertGreater(c['dur'],0,n)
            self.assertIsInstance(c['loop'],bool,n)
            self.assertTrue(c['ch'],n)
            for k,ch in c['ch'].items():
                self.assertTrue(ch,n);prev=-1
                for t,v in ch:
                    self.assertLess(prev,t,(n,k));self.assertGreaterEqual(t,0,(n,k));self.assertLessEqual(t,1,(n,k));self.assertTrue(math.isfinite(v),(n,k));prev=t
                self.assertEqual(ch[0][0],0,(n,k));self.assertEqual(ch[-1][0],1,(n,k))
            for event,t in c.get('events',[]):self.assertTrue(0<=t<=1,(n,event))
    def test_loop_source_endpoints_and_stance_displacement(self):
        for n,c in self.clips.items():
            if c['loop']:
                for channel,values in c['ch'].items():
                    diff=values[-1][1]-values[0][1]
                    if channel=='root_yaw':diff=(diff+180)%360-180
                    self.assertLess(abs(diff),1e-3,(n,channel))
            if c.get('foot_lock'):
                lock=c['foot_lock'];s=lock['stance']
                # Ideal authored planar stance contact: root translation cancels planted-foot offset.
                for i in range(11):
                    t=s*i/11;f=.5-t/s
                    expected=(c['stride']*.007*.5*lock['forward'],c['stride']*.007*.5*lock['lateral'])
                    measured=(c['trajectory'][0]*t+c['stride']*.007*f*lock['forward'],c['trajectory'][1]*t+c['stride']*.007*f*lock['lateral'])
                    self.assertLess(math.dist(measured,expected),1e-6,n)
    def test_masks_and_deterministic_export(self):
        self.assertTrue(all(catalog.MASKS.values()))
        self.assertEqual(json.loads((Path(__file__).parent/'motion_catalog.json').read_text())['clips'],self.clips)
        self.assertEqual(json.loads((Path(__file__).parent/'motion_manifest.json').read_text()),catalog.manifest())
    def test_semantic_coverage(self):
        keys='walk_backward run_start sprint sneak crawl turn_left_90 turn_right_180 landing_soft falling climb swim_front stand_up walk_uphill walk_downhill carry_heavy wake_up talk_explain listen read_page_turn write sweep shop_browse trade_offer open_door pickup_table putdown_ground pet_animal dance_spin till_soil_wide pull_weeds sow_seeds feed_animals milk_cow collect_eggs cut_grass carry_produce blacksmith_forge sew build_bricklay repair_low brew_potion play_lute heal_bandage guard_watch patrol punch_jab sword_thrust axe_swing hammer_slam spear_thrust bow_aimed magic_cast_aoe block_high dodge_left parry stagger knockdown get_up victory_pose face_surprised face_confused face_winking face_sleeping'
        for k in keys.split():self.assertIn(k,self.clips)
if __name__=='__main__':unittest.main()
