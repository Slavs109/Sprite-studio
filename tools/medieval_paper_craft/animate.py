"""Builds animation frames for each drawing by bending and turning pieces of that one drawing.

These are paper-puppet poses, not newly painted ones: legs swing from the hip, the body leans, squashes and breathes,
and a few pieces (weapon with its hand, tail, wing, basket) turn about a joint. Only the knight's attack has real
painted poses, see knight.py. Coordinates are pixels of the cut-out, which has cutout.PAD empty pixels around it.
"""
from collections import OrderedDict
from math import cos, pi, sin
import cv2
import numpy as np

FPS = OrderedDict([("idle", 6), ("walk", 10), ("action", 11)])
LOOP = {"idle": True, "walk": True, "action": False}
COUNT = {"idle": 6, "walk": 8, "action": 8}
ANCHOR_UP = 16          # empty pixels under the feet
HIT = 4                 # the frame of "action" in which a blow lands

# hip: y where the legs begin. legs: [middle x, half width, phase]. piece: contour, joint, in front of the body?
# swing: degrees of the piece at rest-to-back and rest-to-hit (negative turns it up and back).
RIGS = {
    "king": dict(hip=140, legs=[(108, 18, 0), (140, 18, 1)], soft=10, act="command"),
    "queen": dict(hip=150, legs=[(60, 30, 0), (110, 30, 1)], soft=14, act="greet"),
    "knight": dict(hip=140, legs=[(64, 21, 0), (112, 21, 1)], act="attack"),
    "archer": dict(hip=148, legs=[(66, 17, 0), (107, 17, 1)], act="shoot"),
    "wizard": dict(hip=155, legs=[(60, 34, 0), (112, 24, 1)], soft=14, act="cast", swing=(-10, 16), piece=dict(
        joint=(152, 108), front=True, shape=[(143, 30), (165, 8), (192, 30), (188, 62), (174, 72), (168, 92), (168, 114),
                                             (156, 122), (146, 182), (130, 182), (142, 120), (139, 98), (148, 92), (148, 70), (143, 56)])),
    "healer": dict(hip=145, legs=[(55, 30, 0), (105, 26, 1)], soft=14, act="cast", swing=(-9, 14), piece=dict(
        joint=(126, 112), front=True, shape=[(124, 72), (146, 60), (166, 72), (164, 98), (150, 102), (140, 172), (123, 172),
                                             (130, 126), (117, 124), (117, 104), (131, 100), (126, 90)])),
    "blacksmith": dict(hip=148, legs=[(60, 26, 0), (125, 26, 1)], act="work", swing=(-32, 44), piece=dict(
        joint=(144, 114), front=True, shape=[(137, 38), (160, 34), (196, 52), (190, 92), (174, 90), (174, 118), (158, 136),
                                             (138, 136), (142, 122), (137, 112), (140, 96), (150, 90), (150, 84), (136, 70)])),
    "merchant": dict(hip=148, legs=[(68, 20, 0), (112, 20, 1)], act="greet"),
    "villager": dict(hip=150, legs=[(50, 20, 0), (104, 21, 1)], act="greet"),
    "market_woman": dict(hip=160, legs=[(62, 18, 0), (112, 18, 1)], act="offer", swing=(5, -9), piece=dict(
        joint=(104, 116), front=True, shape=[(99, 108), (112, 94), (160, 92), (166, 110), (154, 154), (108, 154)])),
    "farmer": dict(hip=148, legs=[(68, 22, 0), (110, 20, 1)], act="work", swing=(-14, 15), piece=dict(
        joint=(142, 110), front=True, shape=[(141, 50), (158, 12), (196, 22), (192, 60), (180, 82), (170, 84), (172, 118),
                                             (160, 128), (152, 182), (128, 182), (138, 130), (137, 124), (139, 98), (146, 92),
                                             (148, 84), (138, 72)])),
    "adventurer": dict(hip=130, legs=[(62, 18, 0), (104, 19, 1)], act="attack", swing=(-46, 62), piece=dict(
        joint=(115, 114), front=True, shape=[(110, 90), (128, 86), (142, 64), (168, 58), (168, 90), (146, 112), (146, 124),
                                             (132, 130), (112, 132), (111, 122), (117, 112)])),
    "elder": dict(hip=135, legs=[(50, 26, 0), (100, 26, 1)], soft=14, act="greet"),
    "skeleton": dict(hip=142, legs=[(56, 22, 0), (112, 26, 1)], act="attack", swing=(18, -62), piece=dict(
        joint=(26, 116), front=True, shape=[(8, 116), (38, 115), (48, 112), (63, 118), (62, 126), (108, 146), (113, 158),
                                            (88, 166), (46, 152), (30, 153), (8, 142)], fill=[
                                                ([(42, 110), (112, 110), (120, 140), (98, 150), (84, 142), (66, 146), (66, 160), (44, 160)], (24, 22, 26)),
                                                ([(47, 134), (59, 132), (62, 161), (47, 161)], (206, 188, 168))])),
    "goblin": dict(hip=138, legs=[(47, 18, 0), (94, 20, 1)], act="attack", swing=(-40, 52), piece=dict(
        joint=(114, 118), front=True, shape=[(122, 96), (134, 92), (140, 78), (172, 56), (178, 62), (170, 106), (154, 118),
                                             (152, 128), (136, 142), (112, 144), (110, 134), (119, 124), (116, 114)])),
    "orc": dict(hip=158, legs=[(50, 28, 0), (134, 30, 1)], act="attack", swing=(9, -34), piece=dict(
        joint=(46, 138), front=True, shape=[(40, 134), (77, 130), (86, 134), (117, 131), (112, 106), (140, 102), (148, 118),
                                            (143, 128), (149, 148), (168, 162), (130, 184), (96, 178), (92, 160), (76, 166),
                                            (44, 165), (14, 165), (14, 146), (38, 146)], fill=[
                                                ([(34, 116), (78, 114), (78, 142), (34, 142)], (84, 68, 70)),
                                                ([(70, 104), (146, 104), (147, 140), (74, 140)], (72, 48, 34)),
                                                ([(64, 134), (148, 134), (164, 172), (160, 182), (108, 182), (98, 164), (78, 164), (30, 166), (36, 140)], (76, 78, 24)),
                                                ([(120, 142), (148, 138), (162, 172), (158, 180), (126, 180)], (98, 98, 32))])),
    "dragon": dict(hip=118, legs=[(96, 18, 0), (134, 18, 1), (184, 20, 0)], act="attack", hinge=(150, 90), swing=(-10, 8),
                   flap=6, piece=dict(joint=(126, 86), front=False, root=70, shape=[
                       (4, 38), (40, 10), (110, 10), (122, 28), (110, 62), (134, 82), (130, 94), (108, 108), (62, 112), (12, 98)])),
    "wolf": dict(hip=108, legs=[(53, 14, 0), (80, 11, 1), (108, 14, 1.15), (140, 14, .15)], act="attack"),
    "horse": dict(hip=106, legs=[(47, 11, 0), (66, 10, 1), (112, 12, 1.1), (131, 9, .1)], act="rear", flap=7, piece=dict(
        joint=(40, 66), front=False, shape=[(6, 102), (18, 62), (34, 57), (39, 62), (38, 100), (30, 130), (10, 130)])),
    "corgi": dict(hip=108, legs=[(40, 14, 0), (72, 10, 1), (98, 14, 1.1), (122, 10, .1)], act="play", flap=16, piece=dict(
        joint=(34, 92), front=False, shape=[(6, 84), (22, 54), (44, 54), (42, 78), (34, 100), (12, 98)])),
    "cat": dict(hip=108, legs=[(58, 14, 0), (88, 14, 1)], act="play", hop=True, flap=9, piece=dict(
        joint=(37, 112), front=False, shape=[(6, 90), (24, 52), (46, 52), (44, 76), (34, 96), (37, 120), (20, 116)])),
    "hen": dict(hip=110, legs=[(52, 12, 0), (75, 9, 1)], act="peck"),
    "chicks": dict(hip=40, legs=[(22, 6, 0), (32, 6, 1)], act="peck", hop=True),
    "cow": dict(hip=112, legs=[(50, 16, 0), (80, 12, 1), (111, 15, 1.1), (134, 9, .1)], act="graze", flap=9, piece=dict(
        joint=(32, 78), front=False, shape=[(6, 98), (22, 72), (35, 72), (35, 112), (20, 124), (8, 116)])),
    "sheep": dict(hip=110, legs=[(40, 14, 0), (69, 11, 1), (106, 14, 1.1), (130, 9, .1)], act="graze"),
}
CHASE = {"attack", "work", "cast", "shoot", "offer", "command"}


CELL = (320, 256)        # one size for everybody, wide enough for the longest reach


def cell_of(name):
    return CELL


def foot_of(image):
    """Middle of what touches the ground, and the ground itself."""
    solid = image[..., 3] > 128
    ground = int(np.nonzero(solid.any(1))[0].max()) + 1
    xs = np.nonzero(solid[ground - 14:ground].any(0))[0]
    return ((xs.min() + xs.max() + 1) / 2.0, float(ground))


def _premultiply(image):
    out = image.astype(np.float32)
    out[..., :3] *= out[..., 3:] / 255
    return out


def _split(image, piece):
    """The turning piece, and the body with the place behind it painted shut."""
    mask = np.zeros(image.shape[:2], np.uint8)
    cv2.fillPoly(mask, [np.array(piece["shape"], np.int32)], 1)
    part = image.copy()
    part[mask == 0, 3] = 0
    solid = image[..., 3] > 128
    gone = mask == 1
    if not piece["front"]:       # a tail or wing leaves its root behind, so no gap opens when it turns
        root = cv2.dilate((solid & (mask == 0)).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13)))
        near = np.zeros_like(mask)
        cv2.circle(near, piece["joint"], piece.get("root", 24), 1, -1)
        gone &= (root == 0) | (near == 0)
    body = image.copy()
    body[gone, 3] = 0
    # Scraps of the piece's outline that its contour left on the body.
    left = (body[..., 3] > 0).astype(np.uint8)
    opened = cv2.morphologyEx(left, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5)))
    beside = cv2.dilate(mask, np.ones((13, 13), np.uint8)) == 1
    body[beside & (opened == 0), 3] = 0
    count, labels, stats, _ = cv2.connectedComponentsWithStats((body[..., 3] > 0).astype(np.uint8), connectivity=4)
    for i in range(1, count):
        if stats[i, cv2.CC_STAT_AREA] < 150:
            body[labels == i, 3] = 0
    if piece["front"]:
        keep = (body[..., 3] > 128).astype(np.uint8)
        size = 23
        padded = cv2.copyMakeBorder(keep, size, size, size, size, cv2.BORDER_CONSTANT)
        shut = cv2.morphologyEx(padded, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (size, size)))[size:-size, size:-size]
        hole = (body[..., 3] < 250).astype(np.uint8)
        filled = cv2.inpaint(cv2.cvtColor(body[..., :3], cv2.COLOR_RGB2BGR), hole, 5, cv2.INPAINT_TELEA)
        filled = cv2.cvtColor(filled, cv2.COLOR_BGR2RGB)
        for shape, color in piece.get("fill", []):
            patch = np.zeros_like(mask)
            cv2.fillPoly(patch, [np.array(shape, np.int32)], 1)
            shut |= patch
            filled[(patch == 1) & (hole == 1)] = color
            line = np.zeros_like(mask)
            cv2.polylines(line, [np.array(shape, np.int32)], True, 1, 3, cv2.LINE_8)
            filled[(line == 1) & (hole == 1)] = 10          # drawn like the rest: every shape has an outline
        behind = (shut == 1) & (body[..., 3] < 250) & ((mask == 1) | beside) & (image[..., 3] > 0)
        whole = (keep | behind).astype(np.uint8)
        rim = behind & (cv2.erode(whole, np.ones((5, 5), np.uint8)) == 0)     # the outline closes the patch
        filled[rim] = 10
        body[behind, :3] = filled[behind]
        body[behind, 3] = 255
    return _premultiply(body), _premultiply(part)


def _over(top, under):
    return top + under * (1 - top[..., 3:] / 255)


def poses(name, clip, i):
    """Numbers for one frame: lean, squash, rise, stride, turn of the piece, push forward, whole tilt."""
    rig, n = RIGS[name], COUNT[clip]
    t = i / float(n)
    wave = sin(t * 2 * pi)
    p = dict(lean=0.0, squash=1.0, rise=0.0, stride=0.0, beat=0.0, turn=0.0, push=0.0, tilt=0.0)
    flap = rig.get("flap", 0)
    if clip == "idle":
        p.update(squash=1 + 0.013 * wave, lean=0.9 * sin(t * 2 * pi - 0.8), turn=(flap * 0.6 if flap else 1.6) * wave)
    elif clip == "walk":
        if rig.get("hop"):
            up = max(0.0, sin(t * 2 * pi - 0.5))
            p.update(rise=15 * up, squash=1 + 0.07 * up - 0.06 * (up == 0), tilt=-4 * cos(t * 2 * pi), turn=flap * wave)
        else:
            p.update(stride=1.0, beat=t * 2 * pi, rise=2.6 * abs(sin(t * 2 * pi)), lean=1.6 + 1.2 * sin(4 * pi * t),
                     turn=(flap if flap else 3.2) * wave)
    else:
        back = [0, .55, 1, 1.05, 0, 0, 0, 0][i]
        out = [0, 0, 0, 0, 1, .92, .5, .15][i]
        act = rig["act"]
        if act in CHASE:
            low, high = rig.get("swing", (0, 0))
            p.update(turn=low * back + high * out, lean=-6 * back + 8 * out, push=-5 * back + 13 * out,
                     squash=1 + 0.02 * back - 0.045 * out, stride=0.35 * out, beat=pi / 2)
            if act in ("cast", "command", "offer"):
                p.update(push=-1 * back + 3 * out, lean=-4 * back + 4 * out, squash=1 - 0.03 * back + 0.035 * out, stride=0)
            if act == "shoot":
                p.update(lean=-5 * back - 7 * [0, 0, 0, 0, 1, .6, .2, 0][i], push=-3 * back - 4 * out, stride=0)
            if rig.get("flap") is None and "piece" not in rig and act == "attack":
                p.update(push=-9 * back + 24 * out, tilt=-7 * back + 7 * out)
            if name == "dragon":
                p.update(push=-8 * back + 16 * out)
        elif act == "rear":
            p.update(tilt=-15 * sin(t * pi), turn=flap * wave)
        elif act in ("graze", "peck"):
            dip = sin(t * pi) ** 0.7 if 0 < t < 1 else 0.0
            p.update(tilt=(8 if act == "graze" else 17) * dip + (2 if i % 2 else 0) * dip, turn=flap * wave)
        else:            # a small jump of joy
            up = max(0.0, sin((t - 0.12) / 0.7 * pi)) if t > 0.12 else 0.0
            p.update(rise=(9 if act == "greet" else 16) * up, squash=1 - 0.05 * (i in (1, 6)) + 0.03 * up,
                     lean=2.5 * wave, turn=flap * sin(4 * pi * t))
    return p


def render(name, image, clip, i, layers=None):
    """One frame, and where the feet, the crown of the head and the working hand are in it."""
    rig = RIGS[name]
    cell, p = cell_of(name), poses(name, clip, i)
    foot = foot_of(image)
    anchor = (cell[0] / 2.0, float(cell[1] - ANCHOR_UP))
    height, width = image.shape[:2]
    big = 2                       # worked out at twice the size, then halved, which keeps outlines smooth
    if "piece" in rig:
        body, part = layers
        jx, jy = rig["piece"]["joint"]
        margin = 60               # a raised weapon may leave the box of the drawing
        turn = cv2.getRotationMatrix2D((jx + margin, jy + margin), -p["turn"], 1.0)
        lay = lambda a: cv2.copyMakeBorder(a, margin, margin, margin, margin, cv2.BORDER_CONSTANT)
        body, part = lay(body), lay(part)
        if abs(p["turn"]) > 0.01:
            wide = np.diag([big, big, 1]).astype(float)
            far = (wide @ np.vstack([turn, [0, 0, 1]]))[:2]
            part = cv2.warpAffine(part, far, (part.shape[1] * big, part.shape[0] * big), flags=cv2.INTER_CUBIC)
            part = cv2.resize(np.clip(part, 0, 255), (body.shape[1], body.shape[0]), interpolation=cv2.INTER_AREA)
        source = _over(part, body) if rig["piece"]["front"] else _over(body, part)
    else:
        margin = 0
        source = _premultiply(image)
    hip = rig["hip"]
    reach = max(8.0, foot[1] - hip)
    ys, xs = np.mgrid[0:cell[1] * big, 0:cell[0] * big].astype(np.float32)
    x = (xs + 0.5) / big - anchor[0] - p["push"]
    y = (ys + 0.5) / big - anchor[1] + p["rise"]
    a = np.deg2rad(p["tilt"])
    pivot = -40.0 if rig["act"] == "rear" else (30.0 if rig["act"] in ("graze", "peck") else 0.0)
    x, y = (x - pivot) * cos(a) + y * sin(a) + pivot, -(x - pivot) * sin(a) + y * cos(a)
    y = y / p["squash"]
    x = x * (0.5 + 0.5 * p["squash"])
    up = np.clip(-y / max(60.0, foot[1]), 0, 1.4)
    x = x - p["lean"] * up ** 1.5 * 1.6
    sx, sy = x + foot[0], y + foot[1]
    if p["stride"]:
        low = np.clip((sy - hip) / reach, 0, 1.15)
        soft = rig.get("soft", 3.0)
        long_ = 6.5 if len(rig["legs"]) == 2 else 7.5
        if soft > 8:
            long_ = 4.0
        dx, dy, total = np.zeros_like(sx), np.zeros_like(sx), np.full_like(sx, 1e-4)
        for middle, half, phase in rig["legs"]:
            beat = p["beat"] + phase * pi
            w = 1 / (1 + np.exp(-(half + 2 - np.abs(sx - middle - long_ * sin(beat) * low * p["stride"])) / soft * 1.6))
            dx += w * long_ * sin(beat) * p["stride"]
            dy += w * 6.0 * max(0.0, cos(beat)) * p["stride"]
            total += w
        total = np.maximum(total, 1.0)
        sx = sx - dx / total * low
        sy = sy + dy / total * low
    out = cv2.remap(source, (sx + margin - 0.5).astype(np.float32), (sy + margin - 0.5).astype(np.float32), cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
    out = cv2.resize(np.clip(out, 0, 255), cell, interpolation=cv2.INTER_AREA)
    alpha = out[..., 3:]
    color = np.where(alpha > 1, out[..., :3] * 255 / np.maximum(alpha, 1), 0)
    frame = np.dstack([np.clip(color, 0, 255), np.where(alpha < 8, 0, alpha)]).round().astype(np.uint8)

    def forward(px, py):
        """Where a point of the upper body ends up."""
        fx, fy = px - foot[0], py - foot[1]
        fx = (fx + p["lean"] * min(1.4, max(0.0, -fy / max(60.0, foot[1]))) ** 1.5 * 1.6) / (0.5 + 0.5 * p["squash"])
        fy *= p["squash"]
        fx, fy = (fx - pivot) * cos(a) - fy * sin(a) + pivot, (fx - pivot) * sin(a) + fy * cos(a)
        return [round(fx + anchor[0] + p["push"], 1), round(fy + anchor[1] - p["rise"], 1)]

    solid = image[..., 3] > 128
    top = int(np.nonzero(solid.any(1))[0].min())
    crown = np.nonzero(solid[top:top + 10].any(0))[0]
    marks = {"head": forward((crown.min() + crown.max()) / 2.0, top)}
    if "piece" in rig and rig["piece"]["front"]:
        marks["hand"] = forward(*rig["piece"]["joint"])
    return frame, marks


def bleed(frame):
    """Color under empty pixels, so texture filtering never mixes in black."""
    from scipy import ndimage as nd
    empty = frame[..., 3] == 0
    if empty.all():
        return frame
    near, index = nd.distance_transform_edt(empty, return_indices=True)
    take = empty & (near <= 4)
    out = frame.copy()
    out[take, :3] = frame[index[0][take], index[1][take], :3]
    return out


def sheet(name, image, special=None):
    """RGBA sheet with one row per clip, and the marks of every frame. special: clip -> ready frames."""
    cell = cell_of(name)
    layers = _split(image, RIGS[name]["piece"]) if "piece" in RIGS[name] else None
    page = np.zeros((cell[1] * len(COUNT), cell[0] * max(COUNT.values()), 4), np.uint8)
    marks = OrderedDict()
    for row, clip in enumerate(COUNT):
        marks[clip] = []
        for i in range(COUNT[clip]):
            if special and clip in special:
                frame = special[clip][i]
                ys, xs = np.nonzero(frame[..., 3] > 128)
                at = {"head": [float(round(xs[ys < ys.min() + 10].mean(), 1)), float(ys.min())]}
            else:
                frame, at = render(name, image, clip, i, layers)
            page[row * cell[1]:(row + 1) * cell[1], i * cell[0]:(i + 1) * cell[0]] = bleed(frame)
            marks[clip].append(at)
    return page, marks
