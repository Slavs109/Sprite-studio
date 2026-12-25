"""Checks the medieval paper-craft pack against its original atlas. Uses Pillow only and none of the code that built it."""
import csv
import hashlib
import json
import unittest
from pathlib import Path
from PIL import Image, ImageChops

PACK = Path(__file__).parent / "assets" / "medieval-paper-craft"
DRAFT = 42
EQUIPMENT = {"crossed_swords", "shield", "helmet", "armor", "boots", "pickaxe", "axe", "potion_red", "potion_blue",
             "potion_green", "money_bag", "crystals", "logs", "gold_bars"}
EFFECTS = {"fire_slash", "water_slash", "magic_orb", "holy_cross", "explosion", "ice_burst", "lightning", "leaves", "hearts",
           "sparkles", "smoke", "portal"}


def load(path):
    with Image.open(path) as image:
        image.load()
        return image


def count(mask):
    """Pixels that are not zero in an L image."""
    return sum(mask.histogram()[1:])


def at_least(channel, low):
    return channel.point([255 if v >= low else 0 for v in range(256)])


class PaperCraftPack(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.manifest = json.loads((PACK / "manifest.json").read_text(encoding="utf-8"))
        cls.assets = {a["name"]: a for a in cls.manifest["assets"]}
        cls.atlas = load(PACK / "source" / "atlas.png").convert("RGB")
        cls.images = {n: load(PACK / a["file"]) for n, a in cls.assets.items()}

    def test_everything_is_there_once(self):
        draft = {a["name"] for a in json.loads((PACK / "source" / "manifest.json").read_text(encoding="utf-8"))}
        self.assertEqual(len(draft), DRAFT)
        self.assertEqual(set(self.assets), draft | EQUIPMENT | EFFECTS | {"hen", "chicks"})
        self.assertEqual(len({a["id"] for a in self.manifest["assets"]}), len(self.manifest["assets"]))
        listed = {a["file"] for a in self.assets.values()} | {a["animation"]["file"] for a in self.assets.values() if "animation" in a}
        found = {p.relative_to(PACK).as_posix() for p in PACK.rglob("*.png")}      # exact case, on every system
        self.assertEqual(listed - found, set())
        table = (PACK.parent / "SPRITE_CATEGORIES.md").read_text(encoding="utf-8")
        for name, a in self.assets.items():
            self.assertIn("| %s |" % a["category"], table)
            self.assertEqual(a["file"], "%s/%s/%s.png" % (a["category"], name, name))

    def test_checksums(self):
        for item in self.manifest["source"] + [self.manifest["atlas"]] + self.manifest["assets"] + [
                a["animation"] for a in self.manifest["assets"] if "animation" in a]:
            self.assertEqual(hashlib.sha256((PACK / item["file"]).read_bytes()).hexdigest(), item["sha256"], item["file"])

    def test_edges_are_empty_and_formats_right(self):
        for name, image in self.images.items():
            with self.subTest(name):
                self.assertEqual(image.mode, "RGBA")
                self.assertEqual(list(image.size), self.assets[name]["size"])
                box = image.getchannel("A").getbbox()
                self.assertGreaterEqual(min(box[0], box[1], image.width - box[2], image.height - box[3]), 7)

    def test_colors_match_the_original(self):
        """Solid pixels must be the atlas's own pixels: nothing repainted, shifted or resized."""
        for name, image in self.images.items():
            with self.subTest(name):
                x, y, w, h = self.assets[name]["source_box"]
                pad = (image.width - w) // 2
                inside = image.crop((pad, pad, pad + w, pad + h))
                solid = at_least(inside.getchannel("A"), 255)
                off = ImageChops.difference(inside.convert("RGB"), self.atlas.crop((x, y, x + w, y + h)))
                worst = ImageChops.lighter(ImageChops.lighter(*off.split()[:2]), off.split()[2])
                wrong = count(ImageChops.multiply(at_least(worst, 9), solid))
                self.assertLess(wrong / count(solid), 0.004)

    def test_nothing_was_left_behind(self):
        """Every clearly painted pixel of the atlas belongs to a drawing, and to only one."""
        seen = Image.new("L", self.atlas.size)
        for name, a in self.assets.items():
            if name in ("hen", "chicks"):      # also part of "chickens"
                continue
            x, y, w, h = a["source_box"]
            pad = (a["size"][0] - w) // 2
            mask = at_least(self.images[name].getchannel("A").crop((pad, pad, pad + w, pad + h)), 100)
            self.assertEqual(count(ImageChops.multiply(mask, seen.crop((x, y, x + w, y + h)))), 0, name + " overlaps another drawing")
            seen.paste(255, (x, y), mask)
        r, g, b = self.atlas.split()
        dark = ImageChops.invert(at_least(ImageChops.lighter(ImageChops.lighter(r, g), b), 110))
        self.assertLess(count(ImageChops.subtract(dark, seen)) / count(dark), 0.0005)

    def test_no_white_rim(self):
        """Along the outside edge almost nothing may be solid and white, which is how a bad cut-out shows."""
        for name, image in self.images.items():
            with self.subTest(name):
                alpha = image.getchannel("A")
                empty = ImageChops.invert(at_least(alpha, 1))
                near = empty
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    near = ImageChops.lighter(near, ImageChops.offset(empty, dx, dy))
                rim = ImageChops.multiply(near, at_least(alpha, 200))
                r, g, b = image.convert("RGB").split()
                white = at_least(ImageChops.darker(ImageChops.darker(r, g), b), 232)
                self.assertLess(count(ImageChops.multiply(rim, white)) / count(rim), 0.03)

    def test_atlas_regions(self):
        page = load(PACK / self.manifest["atlas"]["file"])
        self.assertEqual(list(page.size), self.manifest["atlas"]["size"])
        gap = self.manifest["atlas"]["gap"]
        boxes = [(n, a["atlas_region"]) for n, a in self.assets.items()]
        for i, (name, (x, y, w, h)) in enumerate(boxes):
            self.assertTrue(x >= gap and y >= gap and x + w + gap <= page.width and y + h + gap <= page.height, name)
            self.assertIsNone(ImageChops.difference(page.crop((x, y, x + w, y + h)).convert("RGBa"), self.images[name].convert("RGBa")).getbbox(), name)
            for other, (x2, y2, w2, h2) in boxes[i + 1:]:
                self.assertTrue(x + w + gap <= x2 or x2 + w2 + gap <= x or y + h + gap <= y2 or y2 + h2 + gap <= y, name + "/" + other)

    def test_pivots_and_boxes(self):
        for name, a in self.assets.items():
            with self.subTest(name):
                w, h = a["size"]
                alpha = at_least(self.images[name].getchannel("A"), 129)
                left, top, right, bottom = alpha.getbbox()
                self.assertEqual(a["hitbox"], [left, top, right - left, bottom - top])
                if a["footprint"]:
                    self.assertEqual(a["pivot_px"][1], bottom)
                    fx, fy, fw, fh = a["footprint"]
                    self.assertTrue(left <= fx and fx + fw <= right and fy + fh == bottom)
                self.assertTrue(left <= a["pivot_px"][0] <= right)

    def test_animation_sheets(self):
        animated = {n for n, a in self.assets.items() if "animation" in a}
        self.assertEqual(animated, {n for n, a in self.assets.items() if a["kind"] in ("character", "animal")} - {"chickens"})
        for name in sorted(animated):
            info = self.assets[name]["animation"]
            sheet = load(PACK / info["file"])
            cw, ch = info["cell"]
            foot = info["pivot_px"]
            self.assertEqual(sheet.size, (cw * 8, ch * 3))
            still = None
            for clip, c in info["clips"].items():
                shapes, grounds = [], []
                for i in range(8):
                    cell = sheet.crop((i * cw, c["row"] * ch, (i + 1) * cw, (c["row"] + 1) * ch))
                    box = cell.getchannel("A").getbbox()
                    if i >= c["frames"]:
                        self.assertIsNone(box, "%s %s has a stray frame" % (name, clip))
                        continue
                    with self.subTest("%s %s %d" % (name, clip, i)):
                        self.assertTrue(box[0] > 0 and box[1] > 0 and box[2] < cw and box[3] < ch, "cut off at the cell")
                    shapes.append(cell.tobytes())
                    solid = at_least(cell.getchannel("A"), 129)
                    grounds.append(solid.getbbox()[3])
                    area = count(solid)
                    still = still or area
                    self.assertTrue(0.8 < area / still < 1.2, "%s %s %d changes size" % (name, clip, i))
                self.assertEqual(len(c["marks"]), c["frames"])
                self.assertGreaterEqual(len(set(shapes)), c["frames"] - 3, "%s %s repeats frames" % (name, clip))
                if clip == "idle":
                    self.assertTrue(all(abs(g - foot[1]) <= 1 for g in grounds), "%s slides while idle %s" % (name, grounds))
                if clip == "walk" and name not in ("cat", "chicks"):
                    self.assertTrue(all(-7 <= g - foot[1] <= 5 for g in grounds), "%s leaves the ground %s" % (name, grounds))

    def test_godot_files_match_the_manifest(self):
        for name, a in self.assets.items():
            tile = (PACK / a["godot"]).read_text(encoding="utf-8")
            self.assertIn("region = Rect2(%d, %d, %d, %d)" % tuple(a["atlas_region"]), tile)
            self.assertIn('path="../../atlas/medieval-paper-craft.png"', tile)
            if "animation" in a:
                frames = (PACK / a["animation"]["godot"]).read_text(encoding="utf-8")
                self.assertEqual(frames.count("[sub_resource"), sum(c["frames"] for c in a["animation"]["clips"].values()))
                for clip in a["animation"]["clips"]:
                    self.assertIn('"name": &"%s"' % clip, frames)

    def test_every_file_has_an_origin(self):
        with open(PACK / "GAME_ASSETS.csv", encoding="utf-8", newline="") as f:
            rows = list(csv.DictReader(f))
        root = PACK.parents[1]
        self.assertTrue(all((root / r["asset_path"]).is_file() and r["license"] and r["author"] for r in rows))
        self.assertEqual(len(rows), len(self.assets) + sum("animation" in a for a in self.assets.values()))


if __name__ == "__main__":
    unittest.main()
