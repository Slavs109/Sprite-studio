import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from PIL import Image, ImageDraw
from sprite_atlas import pack, validate_frame
from validate_atlas import validate

class AtlasTests(unittest.TestCase):
    def make_frames(self, path):
        data={"size_px":128,"frame_count":8,"directions":"4",
              "loop":True,"frame_duration_seconds":.125,"source_duration_seconds":1.0,"frames":[]}
        for direction in ("front","right","rear","left"):
            for i in range(8):
                fn=f"{direction}_{i:02}.png"
                im=Image.new("RGBA",(128,128))
                ImageDraw.Draw(im).ellipse((32+i,28,96+i,111),fill=(210,140,67,255))
                im.save(path/fn)
                data["frames"].append({"direction":direction,"index":i,"file":fn,
                                       "pivot_px":[64.,112.],"source_time_seconds":i*.125})
        return data

    def test_pack_split_and_exact_pixels(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            inp=root/"frames";inp.mkdir()
            data=self.make_frames(inp)
            atlas=pack(inp,root/"packed",data,512,2,gif=True)
            # 132px slots => 3x3 capacity, 32 frames => 4 pages.
            self.assertEqual(len(atlas["pages"]),4)
            self.assertEqual(len(atlas["frames"]),32)
            self.assertEqual(atlas["unique_pixel_frames_by_direction"]["front"],8)
            for page in atlas["pages"]:
                self.assertLessEqual(page["width"],512)
                self.assertLessEqual(page["height"],512)
                self.assertEqual(hashlib.sha256((root/"packed"/page["file"]).read_bytes()).hexdigest(),page["sha256"])
            for record, original in zip(atlas["frames"],data["frames"]):
                x,y,w,h=record["rect_px"]
                self.assertEqual((w,h),(128,128))
                with Image.open(root/"packed"/record["page"]) as page, Image.open(inp/original["file"]) as source:
                    self.assertEqual(page.crop((x,y,x+w,y+h)).tobytes(),source.tobytes())
                    self.assertEqual(page.getpixel((x-1,y)),(0,0,0,0))
                self.assertEqual(record["pivot_normalized"],[.5,.875])
            with Image.open(root/"packed"/"preview.gif") as gif:
                self.assertEqual(gif.n_frames,8)
            self.assertEqual(json.loads((root/"packed"/"atlas.json").read_text()),atlas)
            self.assertEqual(validate(root/"packed")["frames"],32)
            page_path=root/"packed"/"atlas_00.png"
            image=Image.open(page_path); image.load(); image.putpixel((0,0),(255,0,0,255));image.save(page_path)
            with self.assertRaisesRegex(ValueError,"digest mismatch"):
                validate(root/"packed")

    def test_binary_alpha_gif_preview(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/"frames";src.mkdir()
            data=self.make_frames(src)
            atlas=pack(src,root/"packed",data,512,2,gif=True,gif_transparent=True)
            with Image.open(root/"packed"/"preview.gif") as gif:
                self.assertEqual(gif.n_frames,8)
                for i in range(gif.n_frames):
                    gif.seek(i)
                    im=gif.convert("RGBA")
                    self.assertEqual(im.getpixel((0,0))[3],0)
                    self.assertEqual(im.getpixel((65,64))[3],255)
            self.assertEqual(atlas["gif_preview"]["transparency"],"binary_alpha_128")
    def test_reject_empty_or_clipped_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            path=Path(tmp)/"bad.png"
            im=Image.new("RGBA",(128,128))
            im.save(path)
            with self.assertRaisesRegex(ValueError,"Empty render"):
                validate_frame(path,128)
            ImageDraw.Draw(im).rectangle((0,5,82,78),fill=(255,0,0,255))
            im.save(path)
            with self.assertRaisesRegex(ValueError,"touches image border"):
                validate_frame(path,128)

    def test_reject_missing_frames(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); data=self.make_frames(root)
            data["frames"].pop()
            with self.assertRaisesRegex(ValueError,"Missing or duplicate"):
                pack(root,root/"packed",data,512,2)

    def test_reject_static_clip(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp); data=self.make_frames(root)
            source=(root/"front_00.png").read_bytes()
            for rec in data["frames"]:
                (root/rec["file"]).write_bytes(source)
            with self.assertRaisesRegex(ValueError,"static across every direction"):
                pack(root,root/"packed",data,512,2)
if __name__=="__main__": unittest.main()
