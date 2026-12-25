"""Lifts the knight out of the scene in previews/knight_attack.gif.

A near-black outline goes all the way round him, so flooding the scene from its border stops there. Three repairs:
frame 2 is left out (it has no sword and a second shield), the second shield is removed from frame 3, and the blade
that melts into the painted flash in frames 4 and 5 is replaced by the clean blade of frame 6.
"""
import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as nd

FRAMES = [0, 1, 3, 4, 5, 6, 7, 8]
FOOT = (246.0, 299.0)       # where he stands in the scene
SCALE = 178 / 256.0         # his height in the atlas over his height in the scene
BLADE = [(290, 252), (300, 258), (352, 272), (378, 303), (372, 309), (345, 309), (284, 293)]
GUARD = (283.0, 274.0)      # middle of the crossguard in frame 6
# frame -> (crossguard middle, extra turn in degrees, painted blade and flash to take away)
MEND = {4: ((296.0, 240.0), -7.0, [(309, 214), (306, 240), (298, 266), (330, 300), (440, 300), (440, 60), (330, 160)]),
        5: ((291.0, 260.0), 1.0, [(306, 240), (300, 262), (293, 287), (330, 330), (470, 330), (470, 190), (340, 215)])}
# Where the scene leaks in through a gap in the outline, the piece is put back by its own contour.
KEEP = {1: [(279, 216), (289, 211), (298, 223), (344, 181), (367, 179), (366, 200), (357, 213), (311, 238), (320, 250), (313, 259), (302, 262), (283, 243)],
        5: [(293, 235), (305, 236), (308, 243), (300, 263), (291, 284), (281, 286), (273, 279), (283, 256)]}
SPARE_SHIELD = [(286, 160), (275, 176), (275, 190), (298, 237), (288, 244), (288, 262), (340, 270), (340, 160)]


def _poly(shape, points):
    out = np.zeros(shape, np.uint8)
    cv2.fillPoly(out, [np.array(points, np.int32)], 1)
    return out.astype(bool)


def lift(rgb):
    light = rgb.astype(np.int32).max(2)
    open_ = light >= 34
    labels, _ = nd.label(open_)
    rim = set(np.unique(np.concatenate([labels[0], labels[-1], labels[:, 0], labels[:, -1]]))) - {0}
    body = ~np.isin(labels, list(rim))
    body = cv2.morphologyEx(body.astype(np.uint8), cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7)))
    labels, count = nd.label(body)
    sizes = np.bincount(labels.ravel())
    sizes[0] = 0
    return labels == sizes.argmax()


def frames(path, cell, foot):
    gif = Image.open(path)
    seen = {}
    for i in FRAMES:
        gif.seek(i)
        rgb = np.array(gif.convert("RGB"))
        seen[i] = (rgb, lift(rgb))
    clean, solid = seen[6]
    blade = _poly(solid.shape, BLADE) & solid
    out = []
    for i in FRAMES:
        rgb, mask = seen[i][0].copy(), seen[i][1].copy()
        if i == 3:
            mask &= ~_poly(mask.shape, SPARE_SHIELD)
            mask = nd.binary_opening(mask, iterations=2)
        if i in MEND:
            at, turn, away = MEND[i]
            mask &= ~_poly(mask.shape, away)
        if i in KEEP:
            piece = _poly(mask.shape, KEEP[i])
            line = nd.binary_dilation(piece, iterations=2) & ~mask & ~piece
            rgb[line] = 8
            mask |= piece | line
        if i in MEND:
            move = cv2.getRotationMatrix2D(GUARD, -turn, 1.0)
            move[:, 2] += np.array(at) - np.array(GUARD)
            size = (mask.shape[1], mask.shape[0])
            new = cv2.warpAffine(blade.astype(np.uint8), move, size, flags=cv2.INTER_NEAREST).astype(bool) & ~mask
            rgb[new] = cv2.warpAffine(clean, move, size, flags=cv2.INTER_CUBIC)[new]
            mask |= new
        labels, _ = nd.label(mask)
        sizes = np.bincount(labels.ravel())
        sizes[0] = 0
        mask = nd.binary_fill_holes(labels == sizes.argmax())
        soft = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.7)[..., None]
        # The outline is black, so black is the right thing to find under a half-covered edge.
        painted = np.where(mask[..., None], rgb, 12).astype(np.float32) * soft
        size = (cell[0], cell[1])
        place = np.float32([[SCALE, 0, foot[0] - FOOT[0] * SCALE], [0, SCALE, foot[1] - FOOT[1] * SCALE]])
        wide = np.dstack([painted, soft * 255])
        wide = cv2.GaussianBlur(wide, (0, 0), 0.45)
        small = cv2.warpAffine(wide, place, size, flags=cv2.INTER_LINEAR)
        alpha = small[..., 3:] / 255
        color = np.where(alpha > 0.004, small[..., :3] / np.maximum(alpha, 0.004), 0)
        out.append(np.dstack([np.clip(color, 0, 255), np.where(alpha < 0.03, 0, alpha * 255)]).round().astype(np.uint8))
    return out
