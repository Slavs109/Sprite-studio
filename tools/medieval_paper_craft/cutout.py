"""Cuts the 68 drawings of the medieval paper-craft atlas out of their baked checkerboard.

The atlas is an opaque RGB picture: what looks like transparency is a painted grey and white pattern. The outside
is found by flooding from the border, gaps the flood cannot reach are listed by hand in GAPS (each one was looked
at magnified, because many white highlights look the same to a threshold), and edge pixels are un-mixed from the
white behind them so no pale rim is left.
"""
from collections import OrderedDict
import numpy as np
from PIL import Image
from scipy import ndimage as nd

# Name -> a point inside the drawing's largest connected shape. Outlined drawings are one shape each.
SOLID = OrderedDict([
    # characters
    ("king", (90, 100)), ("queen", (260, 100)), ("knight", (455, 100)), ("archer", (630, 110)),
    ("wizard", (815, 110)), ("healer", (1000, 100)), ("blacksmith", (1185, 100)), ("merchant", (1385, 100)),
    ("villager", (95, 270)), ("market_woman", (260, 270)), ("farmer", (450, 280)), ("adventurer", (630, 290)),
    ("elder", (810, 290)), ("skeleton", (990, 270)), ("goblin", (1170, 280)), ("orc", (1360, 290)),
    # animals
    ("dragon", (130, 460)), ("wolf", (310, 450)), ("horse", (470, 440)), ("corgi", (640, 460)),
    ("cat", (800, 440)), ("cow", (1150, 440)), ("sheep", (1340, 440)),
    # buildings
    ("castle", (110, 640)), ("barracks", (290, 600)), ("house", (450, 620)), ("tavern", (630, 610)),
    ("clinic", (800, 610)), ("forge", (980, 620)), ("windmill", (1160, 620)), ("war_tent", (1350, 620)),
    # nature and props
    ("oak", (75, 750)), ("cherry_tree", (225, 750)), ("pine", (355, 770)), ("rocks", (490, 790)),
    ("mine", (620, 740)), ("bridge", (830, 750)), ("banner", (985, 790)), ("fountain", (1125, 800)),
    ("statue", (1262, 760)), ("runestone", (1385, 780)),
    # equipment
    ("crossed_swords", (70, 905)), ("shield", (204, 905)), ("helmet", (330, 900)), ("armor", (443, 905)),
    ("boots", (560, 910)), ("pickaxe", (672, 890)), ("axe", (752, 890)), ("potion_red", (840, 910)),
    ("potion_blue", (918, 910)), ("potion_green", (990, 910)), ("money_bag", (1070, 910)),
    ("crystals", (1165, 900)), ("logs", (1270, 900)), ("gold_bars", (1385, 910)),
])
# Drawings made of several outlined shapes.
GROUPS = {"chickens": [(920, 450), (978, 486), (1012, 478)], "hen": [(920, 450)], "chicks": [(1012, 478)]}
# Effects have loose sparks and pale outlines, so they are taken by the column they stand in: x from, x to.
FX_TOP, FX_BOTTOM = 961, 1084
EFFECTS = OrderedDict([
    ("fire_slash", (0, 146)), ("water_slash", (146, 271)), ("magic_orb", (271, 388)), ("holy_cross", (388, 505)),
    ("explosion", (505, 636)), ("ice_burst", (636, 766)), ("lightning", (766, 879)), ("leaves", (879, 1002)),
    ("hearts", (1002, 1107)), ("sparkles", (1107, 1213)), ("smoke", (1213, 1325)), ("portal", (1325, 1448)),
])
KINDS = OrderedDict([("character", ("king", "orc")), ("animal", ("dragon", "sheep")), ("building", ("castle", "war_tent")),
                     ("prop", ("oak", "runestone")), ("equipment", ("crossed_swords", "gold_bars"))])
# Real gaps inside a drawing: bow and string, staff and robe, under an arch, between branches.
GAPS = [(864, 76), (678, 85), (677, 137), (500, 259), (1194, 320), (326, 490), (67, 499), (52, 596), (1179, 621),
        (1009, 733), (223, 780), (1234, 787), (246, 790), (1420, 987), (1342, 1048), (313, 1059)]
# Gaps of a few pixels, too blurred for the strict test: hammer, robe, ribs, legs, feet.
SMALL_GAPS = [(1233, 85), (1230, 626), (1040, 139), (855, 146), (1020, 310), (271, 492), (293, 490), (915, 497)]
PAD = 8


def near_white(rgb, floor=238, tint=7):
    low, high = rgb.min(2), rgb.max(2)
    return (low >= floor) & (high - low <= tint)


def outside(rgb):
    """True where the checkerboard shows."""
    labels, _ = nd.label(near_white(rgb))
    rim = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    for x, y in GAPS:
        box = labels[y - 4:y + 5, x - 4:x + 5]
        found = box[box > 0]
        if not found.size:
            raise ValueError("No gap at %d,%d; the atlas has changed" % (x, y))
        rim.add(int(np.bincount(found).argmax()))
    empty = np.isin(labels, list(rim))
    loose, _ = nd.label(near_white(rgb, 190, 30) & ~empty)
    for x, y in SMALL_GAPS:
        box = loose[y - 3:y + 4, x - 3:x + 4]
        found = box[box > 0]
        if not found.size:
            raise ValueError("No small gap at %d,%d; the atlas has changed" % (x, y))
        empty |= loose == int(np.bincount(found).argmax())
    # Pale crumbs that hang on the outside of an outline. A white fill is behind its outline and out of reach.
    rows = np.arange(rgb.shape[0])[:, None] >= FX_TOP
    crumbs = np.where(rows, near_white(rgb, 222, 26), near_white(rgb, 200, 24))
    steps = np.where(rows, 6, 3)
    grown = empty
    for i in range(6):
        grown = grown | (nd.binary_dilation(grown) & crumbs & (i < steps))
    # What is left of the paper between sparks: small white patches that touch the outside.
    patches, count = nd.label(np.where(rows, near_white(rgb, 225, 34), near_white(rgb, 225, 16)) & ~grown)
    touching = set(np.unique(patches[nd.binary_dilation(grown, iterations=1)])) - {0}
    sizes = np.bincount(patches.ravel())
    tops = nd.minimum(np.arange(rgb.shape[0])[:, None] + np.zeros(rgb.shape[:2]), patches, range(count + 1))
    crumbs = [i for i in touching if sizes[i] <= (60 if tops[i] >= FX_TOP else 14)]
    return grown | np.isin(patches, crumbs)


def unmix(rgb, mask):
    """Alpha and clean color for one drawing. Only the outermost ring of pixels can be a mixture."""
    away = nd.distance_transform_edt(mask)
    ring = mask & (away < 2.3)
    white = np.array([250.0, 250.0, 250.0])
    alpha = mask.astype(np.float64)
    color = rgb.astype(np.float64).copy()
    strength = np.where(mask, np.sqrt(((white - color) ** 2).sum(2)), -1)
    height, width = mask.shape
    for y, x in zip(*np.nonzero(ring)):
        y0, y1, x0, x1 = max(0, y - 2), min(height, y + 3), max(0, x - 2), min(width, x + 3)
        patch = strength[y0:y1, x0:x1]
        j = int(patch.argmax())
        pure = rgb[y0 + j // (x1 - x0), x0 + j % (x1 - x0)].astype(np.float64)
        line = white - pure
        a = float(np.dot(white - rgb[y, x], line) / max(1.0, np.dot(line, line)))
        # The second ring is only softened when it is clearly washed out; a pale fill next to an outline is not.
        if away[y, x] >= 1.5 and a > 0.35:
            continue
        a = min(1.0, max(0.0, a))
        alpha[y, x] = a
        if a > 0.02:
            color[y, x] = np.clip((rgb[y, x] - (1 - a) * white) / a, 0, 255)
    alpha[alpha < 0.05] = 0
    color[alpha == 0] = 0
    return np.dstack([np.rint(color), np.rint(alpha * 255)]).astype(np.uint8)


def kind_of(name):
    names = list(SOLID)
    if name in GROUPS:
        return "animal"
    if name in EFFECTS:
        return "effect"
    for kind, (first, last) in KINDS.items():
        if names.index(first) <= names.index(name) <= names.index(last):
            return kind
    raise KeyError(name)


def cut_all(path):
    """name -> (RGBA array with PAD empty pixels around, box in the atlas)."""
    rgb = np.array(Image.open(path).convert("RGB")).astype(np.int16)
    empty = outside(rgb)
    labels, count = nd.label(~empty, np.ones((3, 3)))
    sizes = np.bincount(labels.ravel())
    found = OrderedDict()

    def take(name, mask):
        ys, xs = np.nonzero(mask)
        x0, y0, x1, y1 = int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1
        part = np.pad(mask[y0:y1, x0:x1], PAD)
        view = np.full(part.shape + (3,), 250, np.int16)
        view[PAD:-PAD, PAD:-PAD] = rgb[y0:y1, x0:x1]
        found[name] = (unmix(view, part), (x0, y0, x1 - x0, y1 - y0))

    used = {}
    for name, at in list(SOLID.items()) + [(k, v) for k, v in GROUPS.items()]:
        ids = {int(labels[y, x]) for x, y in (at if isinstance(at, list) else [at])}
        if 0 in ids or min(sizes[i] for i in ids) < 500:
            raise ValueError("Nothing drawn at the marker of " + name)
        if name in SOLID:
            for i in ids:
                if i in used:
                    raise ValueError("%s and %s are joined" % (name, used[i]))
                used[i] = name
        take(name, np.isin(labels, list(ids)))
    chroma = rgb.max(2) - rgb.min(2)
    vivid = nd.maximum(np.where(chroma > 60, 1, 0), labels, range(count + 1))
    centers = nd.center_of_mass(~empty, labels, range(1, count + 1))
    for name, (x0, x1) in EFFECTS.items():
        ids = [i for i in range(1, count + 1) if sizes[i] >= 14 and (vivid[i] or name == "smoke" and sizes[i] > 500)
               and x0 <= centers[i - 1][1] < x1 and FX_TOP <= centers[i - 1][0] < FX_BOTTOM and i not in used]
        take(name, np.isin(labels, ids))
    return found
