"""Original procedural pixel-art starter assets and private local imports."""
from pathlib import Path
from uuid import uuid4
from PIL import Image, ImageDraw

CATALOG = ["Medieval / Knight", "Medieval / Villager", "Medieval / Archer", "Buildings / Castle", "Buildings / Cottage", "Terrain / Tree", "Terrain / Rock", "Effects / Fire", "Effects / Magic"]
PRIVATE = Path.home()/".sprite-studio"/"library"

def starter(name):
    if name not in CATALOG: raise ValueError("Unknown asset")
    sheet=Image.new("RGBA",(128,32))
    for i in range(4):
        im=Image.new("RGBA",(32,32))
        d=ImageDraw.Draw(im)
        b=i%2
        if name.startswith("Medieval"):
            color={"Medieval / Knight":"#7896ac","Medieval / Villager":"#9c693f","Medieval / Archer":"#53834c"}[name]
            d.rectangle((10,19,14,28-b),fill="#3b3040")
            d.rectangle((17,19,21,28+b),fill="#3b3040")
            d.rectangle((8,11,23,21),fill=color,outline="#302c39")
            d.rectangle((11,4+b,20,12+b),fill="#e6b78a",outline="#47343a")
            d.rectangle((10,3+b,21,6+b),fill=color)
            d.point((18,8+b),fill="#302c39")
            if name.endswith("Knight"): d.line((24,21,29,8),fill="#c5d6df",width=3)
            if name.endswith("Archer"): d.arc((21,7,30,24),-90,90,fill="#a77840",width=2)
        elif name.startswith("Buildings"):
            d.rectangle((5,13,26,28),fill="#b9a18a",outline="#50433e")
            if name.endswith("Castle"):
                for x in (3,22):
                    d.rectangle((x,7,x+7,28),fill="#8c9ba5",outline="#47535d")
                    for j in (0,5): d.rectangle((x+j,4,x+j+2,8),fill="#8c9ba5")
            else: d.polygon([(2,14),(16,3),(29,14)],fill="#a64c39",outline="#563b35")
            d.rectangle((13,20,18,28),fill="#563b35")
        elif name.endswith("Tree"):
            d.rectangle((13,17,18,29),fill="#79503b")
            d.ellipse((4+b,2,27+b,23),fill="#477c49",outline="#2b503b")
            d.ellipse((7,4,18,13),fill="#75a65b")
        elif name.endswith("Rock"):
            d.polygon([(3,24),(8,12),(20,9),(29,23),(23,28),(7,28)],fill="#87929d",outline="#46515c")
            d.polygon([(8,12),(20,9),(16,18),(5,23)],fill="#b4bdc4")
        else:
            c="#ef7435" if name.endswith("Fire") else "#9568e8"
            d.polygon([(16,2+b),(26,17),(23,27),(9,27),(5,18)],fill=c)
            d.polygon([(16,10-b),(21,20),(16,26),(11,20)],fill="#fff0a2")
        sheet.paste(im,(32*i,0))
    return sheet

def import_private(path, category):
    if category not in ("Marvel","Dragon Ball","Pokemon","Custom"): raise ValueError("Unknown category")
    folder=PRIVATE/category
    folder.mkdir(parents=True,exist_ok=True)
    dest=folder/(uuid4().hex+".png")
    with Image.open(path) as im: im.convert("RGBA").save(dest)
    return dest

def private_assets():
    return sorted(PRIVATE.glob("*/*.png"))
