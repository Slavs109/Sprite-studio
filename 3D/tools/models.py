"""Every modular mesh: heads, faces, hair, beards, hats, clothing, armour, accessories and tools."""
import math, random
import bpy  # provides mathutils
from mathutils import Vector, Quaternion
from core import Part

def Q(x=0, y=0, z=0):
    return Quaternion((0,0,1), math.radians(z)) @ Quaternion((0,1,0), math.radians(y)) @ Quaternion((1,0,0), math.radians(x))
def sm(a, b, x):
    t = min(1, max(0, (x-a)/(b-a))); return t*t*(3-2*t)
def mix(a, b, z0, z1):
    def f(p):
        t = sm(z0, z1, p.z); return {k: v for k, v in ((a, 1-t), (b, t)) if v > 0}
    return f

SPINE = [("pelvis", .56), ("spine_01", .665), ("spine_02", .755), ("chest", .845), ("upper_chest", .945)]
def torso_w(p):
    if p.z <= SPINE[0][1]: return {"pelvis": 1}
    for (a, za), (b, zb) in zip(SPINE, SPINE[1:]):
        if p.z <= zb:
            t = sm(za, zb, p.z); return {a: 1-t, b: t}
    return {"upper_chest": 1}
def arm_w(s):
    def f(p):
        chain = [(f"hand.{s}", .585), (f"forearm_twist.{s}", .66), (f"forearm.{s}", .725),
                 (f"upper_arm_twist.{s}", .815), (f"upper_arm.{s}", .885)]
        if p.z <= chain[0][1]: return {chain[0][0]: 1}
        for (a, za), (b, zb) in zip(chain, chain[1:]):
            if p.z <= zb:
                t = sm(za, zb, p.z); return {a: 1-t, b: t}
        return {f"upper_arm.{s}": 1}
    return f
def leg_w(s):
    def f(p):
        chain = [(f"foot.{s}", .10), (f"shin_twist.{s}", .20), (f"shin.{s}", .28), (f"thigh.{s}", .35),
                 (f"thigh_twist.{s}", .41), (f"thigh.{s}", .48), ("pelvis", .55)]
        if p.z <= chain[0][1]: return {chain[0][0]: 1}
        for (a, za), (b, zb) in zip(chain, chain[1:]):
            if p.z <= zb:
                t = sm(za, zb, p.z)
                return {a: 1-t, b: t} if a != b else {a: 1}
        return {"pelvis": 1}
    return f
def skirt_w(p):
    t = sm(.60, .20, p.z) if False else 1 - sm(.20, .60, p.z)
    side = "skirt_front" if p.y < 0 else "skirt_back"
    k = t * min(1, abs(p.y)/.16)
    return {"pelvis": 1-k, side: k} if k > .001 else {"pelvis": 1}

# ------------------------------------------------------------------ head and face
HEAD_C = Vector((0, 0, 1.45))
def head_shape(p):
    k = 1.0
    if p.z < 0: k = 1 + .07*math.sin(min(1, -p.z/.40)*math.pi)     # full cheeks
    return Vector((p.x*k, p.y*(1 + (.02 if p.z < 0 else 0)), p.z))
def face_y(x, z):
    """Front surface of the head at (x, z)."""
    u, w = x/.445, (z-HEAD_C.z)/.40
    y = -.40*math.sqrt(max(.02, 1-u*u-w*w))
    if z < HEAD_C.z: y *= 1.02
    return y

def head(skin="skin"):
    p = Part(f"Head_{skin}", "head")
    p.ball(HEAD_C, (.445, .40, .40), skin, "head", 30, 20, squash=head_shape)
    p.tube([((0,0,.97), .105, .095), ((0,0,1.14), .11, .10)], skin, mix("upper_chest", "head", .97, 1.12), 12)
    for x in (-1, 1):
        p.ball((.432*x, .01, 1.41), (.052, .062, .088), skin, "head", 10, 7)
        p.ball((.462*x, -.02, 1.41), (.020, .030, .046), "cheek", "head", 8, 5)
    p.ball((0, face_y(0, 1.352)-.004, 1.352), (.036, .034, .030), skin, "head", 10, 7)
    return p

def face(skin="skin", brow="dbrown", lashes=False):
    p = Part(f"Face_{skin}_{brow}" + ("_f" if lashes else ""), "face")
    for side, x in (("L", 1), ("R", -1)):
        cx, cz = .158*x, 1.435
        y = face_y(cx, cz)
        rot = Q(z=math.degrees(math.atan2(cx, .40))*.8)
        p.ball((cx, y+.004, cz), (.064, .032, .096), "eye", f"eye.{side}", 18, 14, rot, tag=("eye", side))
        p.ball((cx-.020, y-.028, cz+.036), (.022, .007, .028), "white", f"eye.{side}", 8, 6, tag=("eye", side))
        p.ball((cx+.020, y-.030, cz-.040), (.010, .004, .011), "white", f"eye.{side}", 6, 4, tag=("eye", side))
        if lashes:
            p.lock((cx+.02*x, y-.022, cz+.072), (cx+.06*x, y-.018, cz+.078), (cx+.085*x, y-.002, cz+.052),
                   .012, "eye", "head", normal=(cx, 0, cz), seg=5, steps=4, tag=("eye", side))
        pts = [(cx + dx*x, face_y(cx+dx*x, 1.56+dz)-.006, 1.562+dz) for dx, dz in ((-.070,-.004), (.004,.018), (.072,-.002))]
        p.lock(pts[0], pts[1], pts[2], .019, brow, "head", normal=(cx, 0, 1.45), seg=6, steps=6, tag=("brow", side, x))
        p.ball((.262*x, face_y(.262*x, 1.325)+.006, 1.325), (.062, .014, .034), "cheek", "head", 10, 6,
               Q(z=36*x), tag=("cheek", side))
    for i in range(-6, 7):   # mouth: a soft curved line
        x = .0115*i; z = 1.255 + .00095*i*i
        p.ball((x, face_y(x, z)-.002, z), (.011, .008, .0095 - .0004*abs(i)), "mouth", "jaw", 6, 4, tag=("mouth", x))
    # the inside of the mouth stays hidden under the skin until the "open" shape pushes it out
    p.ball((0, face_y(0, 1.245)+.045, 1.245), (.052, .012, .030), "mouth", "jaw", 12, 8, tag=("cavity",))
    p.ball((0, face_y(0, 1.232)+.050, 1.232), (.030, .010, .014), "tongue", "jaw", 10, 6, tag=("cavity",))
    return p

# face shape keys: fn(position, weights, tag) -> offset
def _v(): return Vector((0,0,0))
def _blink(side):
    def f(p, w, t):
        if t and t[0] == "eye" and t[1] == side:
            return Vector((0, .006 if p.z > 1.45 else 0, (1.425 - p.z)*.88))
        return _v()
    return f
def _squint(p, w, t):
    if t and t[0] == "eye":
        cx = .158 if p.x > 0 else -.158
        arch = .030 - 9*(p.x-cx)**2
        return Vector((0, 0, (1.435 + arch + (p.z-1.435)*.16) - p.z))
    return _v()
def _wide(p, w, t):
    if t and t[0] == "eye":
        cx = .158 if p.x > 0 else -.158
        return Vector(((p.x-cx)*.16, -.006, (p.z-1.435)*.18))
    return _v()
def _mouth(curve):
    def f(p, w, t):
        if t and t[0] == "mouth":
            x = t[1]; return Vector((0, -.004, curve*(x*x/.0058 - .35)))
        return _v()
    return f
def _open(p, w, t):
    if t and t[0] == "cavity":
        return Vector(((p.x)*.25, -.058, (p.z-1.245)*.55 - .008))
    if t and t[0] == "mouth":
        return Vector((0, -.003, .012 - .02*(1-(t[1]/.07)**2)*0))
    return _v()
def _brow(raise_, inner):
    def f(p, w, t):
        if t and t[0] == "brow":
            u = (p.x*t[2] - .158)/.072     # -1 inner end, +1 outer end
            return Vector((0, -.004, raise_ + inner*(-u)))
        return _v()
    return f
FACE_SHAPES = {"blink_L": _blink("L"), "blink_R": _blink("R"), "squint_happy": _squint, "wide": _wide,
               "smile": _mouth(.030), "frown": _mouth(-.036), "open": _open, "brow_up": _brow(.038, 0),
               "brow_angry": _brow(-.008, -.034), "brow_sad": _brow(.004, .030)}
EXPRESSIONS = {
    "neutral": {}, "happy": {"smile": 1, "open": .45}, "excited": {"smile": 1, "open": 1, "wide": .5, "brow_up": .6},
    "sad": {"frown": 1, "brow_sad": 1}, "angry": {"frown": .7, "brow_angry": 1},
    "afraid": {"wide": 1, "brow_sad": 1, "open": .5}, "surprised": {"wide": 1, "brow_up": 1, "open": .9},
    "confused": {"brow_sad": .5, "brow_up": .3, "frown": .3}, "thinking": {"brow_up": .5, "frown": .2},
    "embarrassed": {"squint_happy": .4, "brow_sad": .7, "smile": .3}, "tired": {"blink_L": .6, "blink_R": .6, "frown": .25},
    "laughing": {"squint_happy": 1, "smile": 1, "open": 1}, "crying": {"blink_L": 1, "blink_R": 1, "frown": 1, "brow_sad": 1, "open": .6},
    "winking": {"blink_L": 1, "smile": 1}, "waving": {"smile": 1, "open": .3}, "sleeping": {"blink_L": 1, "blink_R": 1},
}

def skull():
    p = Part("Head_skull", "head")
    p.ball(HEAD_C, (.40, .37, .38), "bone", "head", 24, 16)
    p.tube([((0,0,.97), .07, .065), ((0,0,1.14), .075, .07)], "bone", mix("upper_chest", "head", .97, 1.12), 10)
    for x in (-1, 1):
        p.ball((.14*x, -.342, 1.43), (.085, .04, .095), "eye", "head", 12, 8)
        p.ball((.14*x, -.385, 1.43), (.022, .008, .022), "glass", f"eye.{'L' if x>0 else 'R'}", 8, 5)
    p.ball((0, -.385, 1.32), (.028, .015, .035), "eye", "head", 8, 5)
    for i in range(-3, 4):
        p.box((.037*i, -.33, 1.215), (.028, .02, .055), "linen", "jaw")
    return p

# ------------------------------------------------------------------ hair and beards
def _cap(p, color, keep_z=-.24, front=.19, grow=1.0):
    keep = lambda v: not (v.y < -.14 and v.z < front) and v.z > keep_z - .06*(v.y > .1)
    p.ball((0, .018, 1.47), (.472*grow, .432*grow, .415*grow), color, "head", 30, 20, keep=keep)

def _fringe(p, color, locks):
    for (ax, az), (bx, bz), (cx, cz), w in locks:
        p.lock((ax, face_y(ax, az)*.75, az), (bx, face_y(bx, bz)-.085, bz), (cx, face_y(cx, cz)-.028, cz), w, color, "head")

def hair(style, color, covered=False):
    p = _hair(style, color)
    if covered:                       # tuck everything on top of the head inside the hat
        p.name += "_hat"
        c, r = Vector((0, .018, 1.47)), (.462, .422, .405)
        for i, v in enumerate(p.v):
            if v.z > 1.55:
                d = v - c
                k = math.sqrt((d.x/r[0])**2 + (d.y/r[1])**2 + (d.z/r[2])**2)
                if k > 1: p.v[i] = c + d/k
    return p

def _hair(style, color):
    p = Part(f"Hair_{style}_{color}", "hair")
    r = random.Random(style)
    back = "hair_back"
    if style in ("messy", "short", "spiky", "under"):
        _cap(p, color)
        _fringe(p, color, [((.14,1.88), (-.14,1.86), (-.39,1.60), .125), ((.18,1.88), (-.02,1.83), (-.23,1.65), .115),
                           ((.23,1.85), (.10,1.81), (-.05,1.67), .095), ((.14,1.89), (.34,1.82), (.39,1.60), .110),
                           ((.05,1.87), (.20,1.86), (.27,1.70), .065)])
        lift, width, count = {"messy": (.12, .165, 13), "short": (.035, .13, 11), "spiky": (.21, .15, 15), "under": (-.04, .06, 9)}[style]
        def on_head(az, el, out=0.0):
            d = Vector((math.cos(el)*math.cos(az), math.cos(el)*math.sin(az), math.sin(el)))
            return Vector((d.x*(.455+out), .018+d.y*(.415+out), 1.47+d.z*(.40+out)))
        rows = ((.20, -.20, count),) if style == "under" else ((1.45, .50, count*2//3), (1.05, .06, count))
        for ring, (el0, el1, n) in enumerate(rows):
            for i in range(n):
                az = 2*math.pi*(i + .5*ring)/n + r.uniform(-.12, .12)
                front = math.sin(az) < -.45
                end = el1 + (.55 if front else 0) + r.uniform(-.08, .10)
                p.lock(on_head(az-.35, min(1.5, el0+.1), -.01), on_head(az, (el0+end)/2+.1, lift+.04),
                       on_head(az+.30, end, lift*r.uniform(.5, 1.2)), width*r.uniform(.85, 1.15), color, "head",
                       thick=.5, seg=8, steps=8)
    elif style in ("long", "braids", "ponytail", "bun"):
        _cap(p, color, front=.20)
        _fringe(p, color, [((.04,1.87), (-.24,1.84), (-.41,1.52), .115), ((.06,1.87), (-.10,1.83), (-.24,1.66), .085),
                           ((.02,1.87), (.24,1.84), (.41,1.52), .115), ((.05,1.87), (.12,1.83), (.24,1.67), .085)])
        if style == "long":
            for i in range(11):
                a = math.radians(-12 + i*20.4)
                x, y = math.cos(a)*.40, math.sin(a)*.34
                p.lock((x*.85, y*.85, 1.55), (x*1.28, y*1.25+.02, 1.14), (x*.98, y*1.02+.03, .86 + .05*(i % 2)),
                       .115, color, lambda v: {back: sm(1.45, 1.0, v.z) if False else 1-sm(1.0, 1.45, v.z), "head": sm(1.0, 1.45, v.z)},
                       thick=.55, seg=8, steps=8)
        if style == "braids":
            for x in (-1, 1):
                for i in range(6):
                    p.ball((x*(.39+.008*i), -.07-.006*i, 1.33-.085*i), (.075-.005*i, .07-.005*i, .062), color,
                           back if i > 1 else "head", 10, 7, Q(y=x*(18 if i % 2 else -18)))
                p.ball((x*.44, -.11, .82), .034, "red", back, 8, 5)
        if style == "ponytail":
            p.ball((0, .40, 1.64), (.08, .08, .08), "red", "head", 10, 6)
            for dx in (-.07, 0, .07):
                p.lock((dx*.4, .40, 1.66), (dx*2, .72, 1.55), (dx*1.4, .52, 1.02+abs(dx)), .10, color, back, seg=8)
        if style == "bun":
            p.ball((0, .30, 1.80), (.17, .16, .15), color, "head", 16, 10)
            for i in range(5):
                a = i*1.256
                p.lock((.14*math.cos(a), .30+.13*math.sin(a), 1.80), (.11*math.cos(a+1), .30+.11*math.sin(a+1), 1.97),
                       (.04*math.cos(a+2), .31, 1.93), .05, color, "head", normal=(0, .3, 1.8))
            for x in (-1, 1):
                p.lock((x*.38, -.14, 1.66), (x*.47, -.20, 1.40), (x*.40, -.22, 1.18), .045, color, "head")
    elif style == "curly":
        _cap(p, color, front=.20)
        for i in range(70):
            z = 1 - (i+.5)/70*1.25; a = i*2.399; h = math.sqrt(max(0, 1-z*z))
            d = Vector((h*math.cos(a), h*math.sin(a), z))
            if d.y < -.25 and d.z < .55: continue
            p.ball(HEAD_C + Vector((d.x*.47, d.y*.43+.015, d.z*.42+.02)), .085+.018*(i % 3 == 0), color, "head", 9, 6)
    elif style == "fringe_only":      # bald on top
        p.ball((0, .025, 1.45), (.465, .425, .39), color, "head", 30, 20,
               keep=lambda v: v.y > -.06 and -.20 < v.z < .12)
    return p

def beard(style, color):
    p = Part(f"Beard_{style}_{color}", "beard")
    if style in ("full", "elder", "short"):
        length = {"short": .0, "full": .06, "elder": .20}[style]
        jaw = mix("jaw", "head", 1.25, 1.38)
        p.ball((0, -.245, 1.19), (.27, .17, .14+length*.3), color, jaw, 18, 12,
               keep=lambda v: v.z < .055 + abs(v.x)*.3)
        for i in range(-4, 5):
            x = i*.073; z = 1.21 + .013*i*i
            p.lock((x*1.05, face_y(x, z)*.9, z+.02), (x*1.05, -.47+.012*i*i, z-.09),
                   (x*.66, -.39+.010*i*i, z-.14-length*(1-abs(i)/6)), .072, color, jaw, normal=(0, 0, z), seg=7)
        for x in (-1, 1):
            p.lock((.33*x, -.24, 1.42), (.41*x, -.25, 1.26), (.24*x, -.33, 1.15), .07, color, "head")
    if style in ("full", "elder", "mustache", "goatee"):
        for x in (-1, 1):
            p.lock((.005*x, -.425, 1.315), (.09*x, -.455, 1.31), (.175*x, -.385, 1.262 if style != "mustache" else 1.33),
                   .045, color, "jaw", normal=(0, 0, 1.3))
    if style == "goatee":
        p.lock((0, -.385, 1.20), (0, -.45, 1.12), (0, -.38, 1.05), .07, color, "jaw")
    return p

# ------------------------------------------------------------------ clothing
def _torso(p, color, g=1.0, lo=.555):
    g *= 1.09
    p.tube([((0,0,lo), .205*g, .158*g), ((0,0,.64), .200, .152), ((0,0,.72), .208, .158), ((0,0,.80), .222, .164),
            ((0,0,.88), .236, .164), ((0,0,.945), .222, .148), ((0,0,.99), .165, .118), ((0,0,1.035), .10, .09)],
           color, torso_w, 26)
def _arms(p, sleeve, cuff=None, bare=False, glove=None, puff=False):
    for s, x in (("L", 1), ("R", -1)):
        pts = [Vector((.215*x, 0, .945)), Vector((.275*x, 0, .85)), Vector((.33*x, 0, .76)),
               Vector((.37*x, -.005, .685)), Vector((.405*x, -.009, .625))]
        radii = [.096, .097 if not puff else .112, .086, .080, .075]
        end = 3 if bare else 5
        p.ball((.222*x, 0, .932), (radii[0]*1.02, radii[0]*1.02, radii[0]*.90), sleeve, arm_w(s), 14, 10)
        p.tube([(c, r, r) for c, r in zip(pts[:end], radii[:end])], sleeve, arm_w(s), 14)
        if bare:
            p.tube([(pts[2], .074, .074), (pts[3], .072, .072), (pts[4], .062, .062)], "skin", arm_w(s), 12)
            p.tube([(pts[2]+Vector((0,0,.008)), .100, .100), (pts[2].lerp(pts[3], .35), .097, .097)], cuff or sleeve, arm_w(s), 14)
        elif cuff:
            p.tube([(pts[3].lerp(pts[4], .3), .095, .095), (pts[4], .086, .086)], cuff, arm_w(s), 14)
        hand_color = glove or "skin"
        p.ball((.418*x, -.012, .575), (.084, .080, .080), hand_color, f"hand.{s}", 14, 10)
        for k, (dy, dz) in enumerate(((-.036, 0), (0, -.006), (.034, .002))):
            p.ball((.432*x, -.012+dy, .532+dz), (.047, .029, .046), hand_color,
                   mix(f"fingers_02.{s}", f"fingers_01.{s}", .50, .545), 8, 6)
        p.ball((.383*x, -.060, .570), (.030, .030, .040), hand_color, f"thumb_01.{s}", 9, 6, Q(y=30*x))
        p.ball((.376*x, -.078, .545), (.023, .023, .028), hand_color, f"thumb_02.{s}", 8, 6)
def _belt(p, color="dleather", buckle="gold", z=.648, g=1.0):
    p.tube([((0,0,z-.035), .234*g, .186*g), ((0,0,z+.032), .236*g, .188*g)], color, "pelvis", 24)
    p.box((0, -.188*g, z), (.105, .034, .080), buckle, "pelvis", bevel=.1)
    p.box((0, -.205*g, z), (.052, .020, .040), color, "pelvis", bevel=.1)
def _placket(p, color, lace="dleather"):
    p.plate([(-.075, .99), (.075, .99), (0, .83)], .02, color, torso_w, (0, -.172, 0))
    for i in range(3):
        for x in (-1, 1):
            p.lock((-.04*x, -.178, .955-.04*i), (0, -.19, .935-.04*i), (.04*x, -.178, .915-.04*i), .006, lace, "upper_chest",
                   normal=(0, 0, .9), seg=5, steps=4)
def _collar(p, color):
    for x in (-1, 1):
        p.lock((0, -.135, 1.02), (.09*x, -.17, 1.035), (.17*x, -.135, .965), .045, color, "upper_chest", normal=(0,0,.98), thick=.35)

def top(style, main="cream", sleeve=None, trim="dleather", vest=None):
    sleeve = sleeve or main
    p = Part(f"Top_{style}_{main}_{vest or ''}", "top")
    armor = style in ("armor", "guard")
    _torso(p, main)
    _arms(p, "dsteel" if armor else sleeve, cuff={"armor": "steel", "guard": "dleather", "royal": "linen", "robe": trim,
          "dress": "linen"}.get(style, sleeve), bare=style in ("smith", "lumber", "sailor"),
          glove="dsteel" if armor else None, puff=style in ("dress", "royal", "bard"))
    if style in ("tunic", "smith", "sailor"):
        _placket(p, "skin" if style == "smith" else "linen"); _collar(p, main); _belt(p)
    if vest:
        for x in (-1, 1):
            p.plate([(.045*x, .985), (.175*x, .965), (.205*x, .80), (.20*x, .60), (.075*x, .60), (.062*x, .84)][::x],
                    .034, vest, torso_w, (0, -.158, 0))
            p.lock((.175*x, -.02, .965), (.14*x, .12, .99), (.04*x, .155, .93), .07, vest, torso_w, thick=.3, normal=(0,0,.85))
        p.tube([((0,.02,.60), .205, .15), ((0,.02,.93), .225, .155)], vest, torso_w, 22, cap=False)
        _belt(p)
    if style == "lumber":
        for z in (.72, .82, .92):
            p.tube([((0,0,z-.012), .230, .170 if z < .9 else .158), ((0,0,z+.012), .230, .170 if z < .9 else .158)], "plaid", torso_w, 22, cap=False)
        for x in (-.12, 0, .12): p.box((x, -.166, .82), (.022, .012, .30), "plaid", torso_w)
        _belt(p)
    if style == "robe":
        p.box((0, -.172, .83), (.05, .02, .34), trim, torso_w)
        for x in (-1, 1): p.lock((0, -.165, .97), (.13*x, -.14, 1.02), (.20*x, -.02, .97), .045, trim, "upper_chest", normal=(0,0,.9), thick=.35)
        _belt(p, trim, "gold", .66)
    if style == "dress":
        p.tube([((0,0,.945), .229, .156), ((0,0,.985), .178, .130)], "linen", torso_w, 24, cap=False)
        p.plate([(-.09, .95), (.09, .95), (.05, .66), (-.05, .66)], .02, trim, torso_w, (0, -.165, 0))
        _belt(p, trim, "gold", .655)
        p.ball((0, -.19, .93), .030, "crystal", "upper_chest", 8, 6)
    if style == "royal":
        p.box((0, -.172, .80), (.065, .024, .24), trim, torso_w)
        p.box((0, -.174, .855), (.17, .024, .062), trim, torso_w)
        p.tube([((0,0,.92), .26, .19), ((0,0,.985), .20, .15), ((0,0,1.03), .12, .11)], "linen", "upper_chest", 26, cap=False, folds=.03)
        for i in range(10):
            a = i*.628+.3
            p.ball((.235*math.cos(a), .172*math.sin(a), .945), (.012,.012,.022), "black", "upper_chest", 6, 4)
        _belt(p, "gold", "red")
    if style == "bard":
        _collar(p, "linen"); _belt(p, "gold", "dleather")
        for z in (.74, .82, .90): p.ball((0, -.172, z), .018, "gold", torso_w, 8, 5)
    if armor:
        p.tube([((0,0,.70), .222, .172), ((0,0,.80), .248, .188), ((0,0,.90), .256, .182), ((0,0,.975), .19, .14)],
               "steel", torso_w, 26)
        p.tube([((0,0,.99), .135, .115), ((0,0,1.045), .12, .105)], "steel", "upper_chest", 18)
        for s, x in (("L", 1), ("R", -1)):
            p.ball((.255*x, 0, .955), (.125, .122, .095), "steel", mix(f"upper_arm.{s}", f"clavicle.{s}", .93, 1.0), 16, 10)
            p.ball((.275*x, 0, .905), (.105, .108, .04), "dsteel", f"upper_arm.{s}", 16, 6)
            p.ball((.33*x, .004, .76), .083, "steel", f"forearm.{s}", 12, 8)
        _belt(p, "leather", "gold", .66, 1.04)
        if style == "guard":
            p.plate([(-.11, .96), (.11, .96), (.10, .66), (0, .60), (-.10, .66)], .02, "faction", torso_w, (0, -.196, 0))
            p.ball((0, -.215, .83), (.045, .012, .045), "faction2", "chest", 10, 6)
    return p

def apron(color="leather", bib=True):
    p = Part(f"Apron_{color}_{int(bib)}", "apron")
    def w(v): return torso_w(v) if v.z >= .58 else skirt_w(v)
    if bib:
        p.plate([(-.095, .91), (.095, .91), (.13, .66), (-.13, .66)], .022, color, w, (0, -.188, 0))
        for x in (-1, 1):
            p.lock((.08*x, -.19, .905), (.13*x, -.17, 1.02), (.10*x, .02, .995), .022, color, torso_w, thick=.35, normal=(0,0,.9))
        p.plate([(-.075, .76), (.075, .76), (.07, .69), (-.07, .69)], .02, "dleather" if color != "linen" else "cream", w, (0, -.205, 0))
    rows = [(.645, .15, -.19), (.52, .17, -.215), (.40, .19, -.25), (.30, .20, -.27)]
    n = 9
    vs = [(hw*(i/(n-1)*2-1), y + .06*(i/(n-1)*2-1)**2, z) for z, hw, y in rows for i in range(n)]
    fs = [[j*n+i, (j+1)*n+i, (j+1)*n+i+1, j*n+i+1] for j in range(len(rows)-1) for i in range(n-1)]
    p.add(vs, fs, color, w)
    _belt(p, "dleather", "gold", .648, 1.03)
    return p

def legs(style="trousers", color="navy"):
    p = Part(f"Legs_{style}_{color}", "legs")
    p.tube([((0,0,.46), .175, .128), ((0,0,.54), .200, .150), ((0,0,.61), .197, .150)], color, torso_w, 22)
    for s, x in (("L", 1), ("R", -1)):
        rows = [(.52, .106), (.48, .100), (.41, .092), (.35, .086), (.31, .085), (.28, .083), (.20, .078), (.15, .073)]
        p.tube([((x*(.115 + (.52-z)*.07), -.006 if .25 < z < .40 else 0, z), r, r) for z, r in rows],
               "dsteel" if style == "greaves" else color, leg_w(s), 14)
        if style == "greaves":
            p.ball((.13*x, -.07, .31), (.075, .05, .075), "steel", f"shin.{s}", 12, 8)
            p.tube([((.135*x, -.005, .17), .088, .090), ((.132*x, -.006, .28), .095, .096)], "steel", leg_w(s), 14)
        if style == "patched":
            p.box((.135*x, -.088, .36 if x > 0 else .26), (.08, .02, .07), "leather", leg_w(s))
    return p

def skirt(style="long", color="leather", trim=None):
    p = Part(f"Skirt_{style}_{color}_{trim or ''}", "skirt")
    lo, flare = {"long": (.16, .36), "gown": (.10, .42), "short": (.34, .28), "tabard": (.36, .262), "coat": (.24, .30)}[style]
    rings = [((0,0,lo), flare, flare*.84), ((0,0,lo+(.55-lo)*.33), flare*.90, flare*.73),
             ((0,0,lo+(.55-lo)*.66), flare*.75, flare*.60), ((0,0,.57), .222, .174), ((0,0,.645), .206, .160)]
    p.tube(rings, color, skirt_w, 48, cap=False, folds=.025 if style in ("long", "gown", "coat") else 0)
    if trim:
        p.tube([((0,0,lo-.006), flare*1.02, flare*.86), ((0,0,lo+.045), flare*.985, flare*.825)], trim, skirt_w, 48, cap=False,
               folds=.025 if style in ("long", "gown", "coat") else 0)
    if style == "gown":
        p.plate([(-.075, .63), (.075, .63), (.20, lo+.05), (-.20, lo+.05)], .016, "lpink", skirt_w, (0, -.31, 0))
    return p

def boots(style="boots", color="leather"):
    p = Part(f"Boots_{style}_{color}", "boots")
    cuff = "dleather" if style == "boots" else "dsteel" if style == "sabatons" else color
    for s, x in (("L", 1), ("R", -1)):
        X = .150*x
        p.tube([((X,0,.055), .097, .100), ((X,0,.13), .092, .095), ((X-.003*x,0,.215), .096, .098)], color,
               mix(f"foot.{s}", f"shin_twist.{s}", .10, .19), 16)
        p.tube([((X-.003*x,0,.198), .112, .114), ((X-.004*x,0,.240), .108, .110)], cuff, f"shin_twist.{s}", 16)
        def w(v, s=s):
            t = sm(-.075, -.125, v.y) if False else 1 - sm(-.125, -.075, v.y)
            return {f"foot.{s}": 1-t, f"toe.{s}": t}
        p.ball((X, -.048, .070), (.122, .182, .080), color, w, 18, 12)
        p.ball((X, -.050, .026), (.127, .190, .028), "dleather" if style != "sabatons" else "dsteel", w, 18, 6)
    return p

def cape(color="red", trim=None, style="cape"):
    p = Part(f"Cape_{style}_{color}_{trim or ''}", "cape")
    cols = 17
    rows = [(1.02,.17,.085), (.96,.25,.175), (.82,.31,.215), (.66,.36,.255), (.46,.40,.285), (.22,.45,.305)]
    def pt(i, z, hw, y):
        u = i/(cols-1)*2-1
        return (hw*u, y - .10*abs(u)**2 + .018*math.cos(u*11)*sm(.9, .4, z) * 0 + .016*math.cos(u*11)*(1-sm(.4, .9, z)), z)
    vs = [pt(i, *row) for row in rows for i in range(cols)]
    fs = [[j*cols+i, j*cols+i+1, (j+1)*cols+i+1, (j+1)*cols+i] for j in range(len(rows)-1) for i in range(cols-1)]
    def w(v):
        if v.z > .96: return {"upper_chest": 1}
        if v.z > .66:
            t = 1 - sm(.66, .96, v.z); return {"upper_chest": 1-t, "cape_01": t}
        t = 1 - sm(.30, .66, v.z); return {"cape_01": 1-t, "cape_02": t}
    p.add(vs, fs, color, w)
    p.add([(x*.96, y-.012, z) for x, y, z in vs], [f[::-1] for f in fs], color, w)
    for x in (-1, 1):
        p.ball((.16*x, -.115, .985), .038, "gold", "upper_chest", 10, 7)
    if trim:
        for i in range(33):
            x, y, z = pt(i/2, *rows[-1])
            p.ball((x, y, z), .042, trim, "cape_02", 8, 6)
    return p

# ------------------------------------------------------------------ hats and head accessories
def hat(kind):
    p = Part("Hat_" + kind, "hat"); H = "hat"
    def brim(z, r, color, thick=.035, tilt=0):
        p.tube([((0,.02,z), r, r*.93), ((0,.02,z+thick), r*.97, r*.90)], color, H, 36)
    def dome(z, color, rx=.485, ry=.45, rz=.33, low=.0):
        p.ball((0,.022,z), (rx, ry, rz), color, H, 30, 18, keep=lambda v: v.z > low - .12*v.y)
    if kind in ("straw", "cowboy"):
        c = "straw" if kind == "straw" else "leather"
        brim(1.73, .66 if kind == "straw" else .63, c)
        p.tube([((0,.02,1.74), .42, .39), ((0,.02,1.93), .36, .34), ((0,.02,1.99), .24, .22), ((0,.02,2.0), .05, .05)], c, H, 30)
        p.tube([((0,.02,1.765), .428, .398), ((0,.02,1.83), .408, .382)], "dleather" if kind == "straw" else "gold", H, 30, cap=False)
    elif kind == "cap":
        dome(1.56, "blue", low=.10); p.ball((0,-.43,1.70), (.27,.16,.035), "blue", H, 18, 8, Q(x=14))
        p.ball((0,.02,1.90), .045, "navy", H, 8, 6)
    elif kind in ("miner", "hardhat"):
        c = "straw" if kind == "miner" else "yellow"
        dome(1.56, c, low=.11); brim(1.66, .515, c, .03)
        p.lock((0,-.42,1.70), (0,.02,2.02), (0,.45,1.66), .055, c, H, thick=.6)
        if kind == "miner":
            p.ball((0,-.455,1.77), (.105,.06,.105), "dsteel", H, 16, 10)
            p.ball((0,-.51,1.77), (.075,.022,.075), "yellow", H, 14, 8)
    elif kind == "beanie":
        dome(1.55, "red", .49, .455, .40, .09)
        p.tube([((0,.02,1.625), .495, .458), ((0,.02,1.72), .465, .430)], "plaid", H, 36, cap=False)
        for i in range(12):
            a = i*.524
            p.lock((.47*math.cos(a), .02+.435*math.sin(a), 1.72), (.39*math.cos(a), .02+.36*math.sin(a), 1.92),
                   (.08*math.cos(a), .02+.08*math.sin(a), 1.955), .022, "plaid", H, thick=.3)
    elif kind == "chef":
        p.tube([((0,.02,1.70), .40, .37), ((0,.02,1.93), .37, .345)], "linen", H, 30, folds=.03)
        for i in range(7):
            a = i*.898
            p.ball((.25*math.cos(a), .02+.23*math.sin(a), 2.05), (.21,.20,.17), "white", H, 14, 10)
        p.ball((0,.02,2.12), (.24,.22,.15), "white", H, 16, 10)
    elif kind == "nurse":
        dome(1.55, "linen", low=.12)
        p.box((0,-.385,1.79), (.21,.035,.075), "red", H, Q(x=-28)); p.box((0,-.387,1.79), (.075,.035,.21), "red", H, Q(x=-28))
    elif kind == "kerchief":
        p.ball((0,.035,1.50), (.515,.48,.44), "linen", H, 36, 24, keep=lambda v: v.z > .17 - .55*v.y)
        p.ball((0,.20,1.83), (.33,.31,.19), "white", H, 24, 16, Q(x=-22))
        for x in (-1, 1):
            p.lock((0,-.235,1.90), (.36*x,-.22,1.83), (.47*x,.06,1.55), .075, "white", H, thick=.45)
        p.lock((0,.40,1.70), (.04,.68,1.52), (.02,.56,1.22), .15, "linen", H, thick=.35)
    elif kind == "goggles":
        p.tube([((0,.015,1.74), .452,.418), ((0,.015,1.81), .425,.392)], "dleather", H, 36, cap=False)
        for x in (-1, 1):
            r = Q(x=58)
            p.ball((.145*x,-.392,1.795), (.125,.125,.06), "gold", H, 20, 10, r)
            p.ball((.145*x,-.438,1.815), (.085,.085,.034), "lblue", H, 16, 8, r)
            p.ball((.115*x,-.467,1.845), (.022,.022,.01), "white", H, 8, 5, r)
    elif kind in ("wizard", "alchemist"):
        c = "purple" if kind == "wizard" else "dgreen"
        brim(1.73, .65, c)
        p.tube([((0,.02,1.75), .43,.40), ((0,.03,1.93), .30,.28), ((0,.08,2.10), .19,.18), ((0,.17,2.22), .11,.10),
                ((.02,.30,2.27), .05,.05), ((.05,.39,2.22), .006,.006)], c, H, 30)
        p.tube([((0,.022,1.77), .428,.398), ((0,.028,1.845), .372,.346)], "gold" if kind == "wizard" else "leather", H, 30, cap=False)
        if kind == "wizard":
            star = [(math.sin(i*math.pi/5)*(.095 if i % 2 == 0 else .042), math.cos(i*math.pi/5)*(.095 if i % 2 == 0 else .042)) for i in range(10)]
            p.plate(star[::-1], .03, "gold", H, (0,-.39,1.84))
        else:
            for x in (-1, 0, 1): p.lock((.20+.04*x,-.33,1.80), (.27+.09*x,-.42,1.95), (.30+.14*x,-.30,2.03), .05, "glass", H)
    elif kind in ("guard", "knight"):
        p.ball((0,.018,1.47), (.50,.46,.45), "steel", H, 36, 24,
               keep=lambda v: not (v.y < -.20 and -.30 < v.z < .17) and v.z > -.24)
        p.tube([((0,.018,1.63), .489,.45), ((0,.018,1.69), .465,.43)], "dsteel", H, 36, cap=False)
        if kind == "knight":
            for x in (-1, 1): p.ball((.455*x,-.10,1.60), .055, "gold", H, 10, 8)
            p.ball((0,.018,1.47), (.525,.488,.475), "steel", H, 44, 40,
                   keep=lambda v: v.y < -.16 and .17 < v.z < .36)
            for h, w in ((.18, .022), (.355, .018)):
                k = math.sqrt(1-(h/.475)**2)
                p.tube([((.525*k*math.sin(a), .018-.488*k*math.cos(a), 1.47+h), w, w) for a in (i*math.pi/20-1.2 for i in range(21))][::1], "dsteel", H, 8)
            for i in range(-3, 4):
                k = math.sqrt(1-(.265/.475)**2); a = i*.2
                p.box((.531*k*math.sin(a), .018-.494*k*math.cos(a), 1.735), (.016,.012,.085), "black", H)
            p.tube([((0,.02,1.89), .07,.07), ((0,.02,1.97), .055,.055)], "gold", H, 14)
            for i, (dx, lift) in enumerate(((0,.0), (-.09,-.02), (.09,-.02), (-.04,.05), (.04,.05))):
                p.lock((dx*.3,-.02,1.95), (dx*1.2,.02,2.44+lift), (dx*2.4,.66,1.82+lift), .15, "red", H, thick=.7, normal=(0,.2,1.8), seg=9, steps=10)
        else:
            p.lock((0,-.44,1.69), (0,.02,2.05), (0,.48,1.62), .045, "dsteel", H, thick=.7)
            brim(1.64, .545, "steel", .025)
    elif kind == "hood":
        p.ball((0,.04,1.47), (.53,.50,.50), "green", H, 36, 24,
               keep=lambda v: not (v.y < -.17 and v.z < .26) and v.z > -.33)
        for x in (-1, 1):
            p.lock((-.02*x,-.37,1.85), (.55*x,-.43,1.83), (.40*x,-.25,1.17), .085, "green", H, thick=.8, seg=9, steps=12)
        p.lock((0,.05,1.90), (0,.45,2.12), (0,.70,1.86), .20, "green", H, thick=.45)
        p.lock((0,.40,1.72), (0,.74,1.62), (0,.62,1.26), .19, "green", H, thick=.45)
        p.tube([((0,.01,.90), .30,.23), ((0,.01,.98), .235,.19), ((0,0,1.07), .17,.15)], "dgreen", "upper_chest", 30, folds=.03)
    elif kind == "darkhood":
        p.ball((0,.04,1.47), (.53,.50,.50), "shadow", H, 36, 24,
               keep=lambda v: not (v.y < -.17 and v.z < .26) and v.z > -.33)
        for x in (-1, 1):
            p.lock((-.02*x,-.37,1.85), (.55*x,-.43,1.83), (.40*x,-.25,1.17), .085, "shadow", H, thick=.8, seg=9, steps=12)
        p.lock((0,.05,1.90), (0,.45,2.12), (0,.70,1.86), .20, "shadow", H, thick=.45)
        p.lock((0,.40,1.72), (0,.74,1.62), (0,.62,1.26), .19, "shadow", H, thick=.45)
        p.tube([((0,.01,.90), .30,.23), ((0,.01,.98), .235,.19), ((0,0,1.07), .17,.15)], "black", "upper_chest", 30, folds=.03)
    elif kind in ("crown", "tiara"):
        s, z, y = (1.18, 1.84, .02) if kind == "crown" else (.72, 1.87, -.12)
        p.tube([((0,y,z), .285*s,.265*s), ((0,y,z+.10*s), .305*s,.285*s)], "gold", H, 32, cap=False)
        p.tube([((0,y,z-.005), .296*s,.276*s), ((0,y,z+.022), .296*s,.276*s)], "gold", H, 32, cap=False)
        for i in range(7 if kind == "tiara" else 6):
            a = i*2*math.pi/(7 if kind == "tiara" else 6) - math.pi/2
            cx, cy = .298*s*math.cos(a), y+.278*s*math.sin(a)
            hi = .20 if i % 2 == 0 or kind == "crown" else .12
            p.tube([((cx,cy,z+.085*s), .068*s,.035*s), ((cx*1.06,cy*1.06,z+hi*s+.07*s), .008,.008)], "gold", H, 8)
            p.ball((cx*1.065,cy*1.065,z+(hi+.085)*s), .032*s, "gold", H, 8, 6)
            p.ball((cx*1.04,(cy-y)*1.04+y,z+.05*s), .030*s, "red" if i % 2 == 0 else "blue", H, 8, 6)
    elif kind == "bard":
        brim(1.75, .55, "plaid"); dome(1.62, "red", .44,.41,.33, .12)
        p.lock((.30,-.10,1.80), (.62,.10,2.25), (.40,.60,2.02), .09, "linen", H, thick=.3, normal=(0,0,1.8))
    elif kind == "circlet":
        p.tube([((0,.018,1.70), .482,.447), ((0,.018,1.745), .473,.438)], "gold", H, 36, cap=False)
        p.ball((0,-.437,1.72), (.04,.02,.05), "crystal", H, 10, 8)
    elif kind == "glasses":
        for x in (-1, 1):
            for i in range(20):
                a, b = i*math.pi/10, (i+1)*math.pi/10
                pa = Vector((.158*x+.098*math.cos(a), -.452, 1.43+.098*math.sin(a)))
                pb = Vector((.158*x+.098*math.cos(b), -.452, 1.43+.098*math.sin(b)))
                p.tube([(pa,.010,.010), (pb,.010,.010)], "black", "head", 6, cap=False)
        p.box((0,-.455,1.45), (.07,.016,.016), "black", "head")
        for x in (-1, 1): p.lock((.256*x,-.45,1.45), (.44*x,-.34,1.46), (.47*x,0,1.45), .009, "black", "head", thick=1)
    return p

# ------------------------------------------------------------------ worn accessories
def accessory(kind):
    p = Part("Acc_" + kind, "back" if kind in ("backpack", "quiver", "basket") else "accessory")
    if kind == "backpack":
        p.box((0,.27,.83), (.36,.20,.34), "leather", "upper_chest"); p.box((0,.30,.95), (.38,.20,.11), "dleather", "upper_chest")
        p.tube([((-.22,.27,1.05), .075,.075), ((.22,.27,1.05), .075,.075)], "green", "upper_chest", 14)
        for x in (-1, 1): p.lock((.13*x,.19,.99), (.19*x,-.21,.98), (.15*x,-.155,.70), .025, "dleather", torso_w, thick=.4, normal=(0,0,.85))
    elif kind == "quiver":
        p.tube([((-.10,.25,.64), .075,.065), ((.18,.27,1.08), .095,.08)], "leather", "upper_chest", 16)
        for dx in (-.045, .0, .048):
            p.tube([((.17+dx,.27,1.06), .010,.010), ((.27+dx*1.4,.29,1.25), .010,.010)], "wood", "upper_chest", 6)
            p.lock((.245+dx*1.3,.29,1.20), (.29+dx*1.4,.29,1.25), (.29+dx*1.5,.29,1.32), .035, "linen", "upper_chest", thick=.2)
        p.lock((.16,.19,1.0), (.03,-.22,.92), (-.17,-.14,.66), .026, "dleather", torso_w, thick=.4, normal=(0,0,.85))
    elif kind == "basket":
        p.tube([((0,.30,.62), .15,.11), ((0,.31,.90), .21,.15)], "straw", "upper_chest", 20, cap=False)
        for i in range(8): p.ball((-.12+.035*i, .30+.03*(i % 3), .91), .055, "orange" if i % 2 else "red", "upper_chest", 8, 6)
    elif kind == "satchel":
        p.box((.26,-.03,.55), (.13,.20,.17), "leather", "pelvis"); p.box((.29,-.03,.60), (.11,.21,.07), "dleather", "pelvis")
        p.lock((.25,-.03,.63), (.03,-.27,.82), (-.18,-.05,.99), .022, "dleather", torso_w, thick=.4, normal=(0,0,.8))
    elif kind == "necklace":
        for i in range(11):
            a = math.pi*(1.12 + .076*i)
            p.ball((.14*math.cos(a), .12*math.sin(a)-.05, .99 + .075*math.sin(a)), .016, "gold", torso_w, 8, 5)
        p.ball((0,-.185,.905), (.034,.018,.04), "crystal", "upper_chest", 10, 8)
    elif kind == "pouches":
        for x in (-1, 1): p.box((.17*x,-.15,.585), (.085,.065,.095), "leather", "pelvis")
    elif kind == "scarf":
        p.tube([((0,0,.965), .175,.14), ((0,0,1.04), .135,.12)], "red", "upper_chest", 24, cap=False, folds=.04)
        p.lock((.05,-.15,.99), (.09,-.21,.88), (.07,-.19,.74), .055, "red", torso_w, thick=.3)
    elif kind == "shoulder_fur":
        for i in range(22):
            a = i*.2856
            p.ball((.225*math.cos(a), .165*math.sin(a), .975), .060, "dwood", "upper_chest", 8, 6)
    return p

# ------------------------------------------------------------------ hand-held items: grip at the origin, +Z is "up" at rest
def item(kind):
    p = Part("Item_" + kind, "item"); B = "root"
    def pole(lo, hi, r=.024, c="wood"):
        p.tube([((0,0,lo), r,r), ((0,0,hi), r,r)], c, B, 10)
    if kind == "hammer":
        pole(-.12, .34); p.box((0,0,.37), (.11,.27,.12), "dsteel", B, bevel=.1)
    elif kind == "sledge":
        pole(-.14, .52); p.box((0,0,.56), (.17,.32,.17), "dsteel", B, bevel=.1)
    elif kind == "axe":
        pole(-.14, .48)
        p.plate([(0,.36), (.0,.52), (.17,.57), (.20,.44), (.17,.31)][::-1], .045, "steel", B, (0,0,0))
        p.box((-.03,0,.44), (.07,.07,.11), "dsteel", B, bevel=.1)
    elif kind == "pickaxe":
        pole(-.14, .48)
        for x in (-1, 1): p.lock((0,0,.47), (.17*x,0,.52), (.30*x,0,.36), .045, "dsteel", B, thick=.8, normal=(0,.2,.3))
    elif kind == "pitchfork":
        pole(-.45, .60); p.box((0,0,.62), (.25,.04,.045), "dsteel", B)
        for x in (-.11, 0, .11): p.lock((x,0,.62), (x,-.02,.75), (x,-.05,.87), .018, "steel", B, thick=1)
    elif kind == "hoe":
        pole(-.45, .60); p.box((0,-.08,.60), (.17,.17,.035), "dsteel", B, bevel=.1)
    elif kind == "shovel":
        pole(-.25, .45); p.box((0,0,-.36), (.19,.035,.24), "dsteel", B); p.box((0,0,.46), (.14,.05,.05), "wood", B)
    elif kind == "scythe":
        pole(-.45, .58); p.lock((0,0,.57), (.26,0,.66), (.44,0,.38), .055, "steel", B, thick=.2, normal=(0,.3,.4))
    elif kind == "broom":
        pole(-.35, .55)
        for i in range(9): p.lock((0,0,-.33), ((i-4)*.02,0,-.44), ((i-4)*.038,(i % 3-1)*.04,-.55), .022, "straw", B, thick=1)
    elif kind == "saw":
        p.box((0,0,0), (.05,.07,.12), "dwood", B)
        p.plate([(-.015,.05), (.02,.05), (.045,.46), (-.075,.42)][::-1], .014, "steel", B)
    elif kind == "sword":
        pole(-.085, .05, .028, "dleather"); p.ball((0,0,-.10), .036, "gold", B, 10, 8)
        p.box((0,0,.065), (.21,.06,.045), "gold", B, bevel=.1)
        p.plate([(-.050,.08), (.050,.08), (.046,.54), (0,.64), (-.046,.54)], .028, "steel", B)
    elif kind == "spear":
        pole(-.48, .78); p.plate([(-.055,.82), (0,.77), (.055,.82), (0,1.02)], .03, "steel", B)
    elif kind == "shield":
        outline = [(-.20,.22), (0,.245), (.20,.22), (.19,-.02), (.11,-.17), (0,-.25), (-.11,-.17), (-.19,-.02)]
        p.plate([(x*1.14, z*1.12) for x, z in outline], .045, "steel", B, (0,-.06,.02))
        p.plate(outline, .035, "red", B, (0,-.092,.02))
        p.box((0,-.115,.03), (.062,.02,.30), "linen", B, bevel=.1); p.box((0,-.116,.075), (.23,.02,.062), "linen", B, bevel=.1)
    elif kind == "staff":
        pole(-.48, .66, .028)
        p.ball((0,0,.76), .085, "crystal", B, 14, 10)
        for x in (-1, 1): p.lock((0,0,.64), (.15*x,0,.72), (.07*x,0,.86), .03, "gold", B, thick=1, normal=(0,.2,.75))
    elif kind == "wand":
        pole(-.06, .30, .016); p.ball((0,0,.33), .038, "crystal", B, 10, 8)
    elif kind == "scepter":
        pole(-.10, .40, .022, "gold"); p.ball((0,0,.45), .065, "red", B, 14, 10); p.ball((0,0,.52), .025, "gold", B, 8, 6)
    elif kind == "bow":
        for z in (-1, 1): p.lock((0,0,0), (0,-.17,.28*z), (0,.02,.50*z), .032, "dwood", B, thick=1, normal=(0,.5,0))
        p.tube([((0,.02,-.49), .005,.005), ((0,.02,.49), .005,.005)], "linen", B, 5)
    elif kind == "arrow":
        pole(-.20, .30, .009); p.plate([(-.03,.29), (.03,.29), (0,.37)], .012, "steel", B)
    elif kind == "fishing_rod":
        pole(-.10, .10, .028, "dleather")
        p.lock((0,0,.09), (0,-.06,.60), (0,-.42,.93), .022, "wood", B, thick=1, normal=(0,.5,.5))
        p.tube([((0,-.42,.93), .004,.004), ((0,-.45,.30), .004,.004)], "linen", B, 4)
        p.ball((0,-.45,.24), (.035,.065,.11), "fish", B, 10, 8); p.lock((0,-.45,.34), (.03,-.45,.39), (.07,-.45,.40), .03, "fish", B, thick=.2)
    elif kind == "pan":
        p.tube([((0,0,0), .022,.022), ((0,-.20,.02), .022,.022)], "black", B, 8)
        p.tube([((0,-.33,.0), .12,.12), ((0,-.33,.055), .15,.15)], "black", B, 20)
        for dx, dy, c in ((-.04,-.30,"yellow"), (.05,-.35,"orange"), (.0,-.38,"red")): p.ball((dx,dy,.062), (.045,.045,.02), c, B, 10, 6)
    elif kind == "ladle":
        pole(-.06, .28, .016, "wood"); p.ball((0,0,-.09), (.065,.065,.045), "dsteel", B, 12, 8)
    elif kind == "mug":
        p.tube([((0,-.04,-.07), .075,.075), ((0,-.04,.10), .082,.082)], "wood", B, 18)
        p.tube([((0,-.04,-.04), .082,.082), ((0,-.04,-.015), .083,.083)], "dsteel", B, 18, cap=False)
        for dx, dy in ((0,0), (.035,.02), (-.035,.01), (0,-.035)): p.ball((dx,-.04+dy,.11), .045, "linen", B, 8, 6)
    elif kind == "flask":
        p.ball((0,-.03,0), .11, "glass", B, 18, 12); p.tube([((0,-.03,.09), .036,.036), ((0,-.03,.19), .034,.034)], "lblue", B, 12)
        p.ball((0,-.03,.21), .038, "leather", B, 8, 6)
    elif kind == "book":
        p.box((0,-.05,.02), (.24,.06,.19), "plaid", B, bevel=.1); p.box((0,-.052,.035), (.21,.052,.17), "paper", B, bevel=.1)
        p.box((0,-.085,.02), (.05,.012,.05), "gold", B)
    elif kind == "scroll":
        p.tube([((-.14,-.03,0), .035,.035), ((.14,-.03,0), .035,.035)], "paper", B, 12); p.box((0,-.06,0), (.05,.02,.075), "red", B)
    elif kind == "quill":
        p.lock((0,0,-.04), (.02,0,.12), (.07,0,.24), .045, "linen", B, thick=.15, normal=(0,.3,.1))
    elif kind == "lute":
        p.ball((0,-.05,.02), (.155,.075,.185), "wood", B, 20, 14); p.ball((0,-.118,.05), (.048,.014,.048), "dwood", B, 12, 8)
        p.tube([((0,-.08,.17), .028,.022), ((.02,-.08,.47), .022,.018)], "dwood", B, 10)
        p.box((.035,-.06,.50), (.07,.05,.08), "dwood", B, Q(y=20))
        for dx in (-.018, .0, .018): p.tube([((dx,-.13,-.06), .003,.003), ((dx+.02,-.105,.46), .003,.003)], "linen", B, 4)
    elif kind == "scissors":
        for x in (-1, 1):
            p.lock((0,0,.04), (.04*x,0,.18), (.085*x,0,.30), .024, "steel", B, thick=.35, normal=(0,.3,.2))
            for i in range(10):
                a, b = i*.628, (i+1)*.628
                p.tube([((-.045*x+.035*math.cos(a),0,-.04+.035*math.sin(a)), .011,.011),
                        ((-.045*x+.035*math.cos(b),0,-.04+.035*math.sin(b)), .011,.011)], "dsteel", B, 6, cap=False)
    elif kind == "needle":
        pole(-.03, .16, .007, "steel")
    elif kind == "plank":
        p.box((0,-.03,.12), (.16,.055,.64), "wood", B, bevel=.05)
    elif kind == "rope":
        for k, r in enumerate((.15, .135, .12)):
            for i in range(18):
                a, b = i*.349, (i+1)*.349
                p.tube([((r*math.cos(a),-.02*k,-.12+r*math.sin(a)), .020,.020), ((r*math.cos(b),-.02*k,-.12+r*math.sin(b)), .020,.020)], "straw", B, 8, cap=False)
    elif kind in ("basket_hand", "bucket"):
        c = "straw" if kind == "basket_hand" else "wood"
        p.tube([((0,0,-.32), .11,.11), ((0,0,-.14), .14,.14)], c, B, 20)
        for x in (-1, 1): p.lock((0,0,.0), (.10*x,0,-.02), (.135*x,0,-.14), .014, "dwood", B, thick=1, normal=(0,.2,-.2))
        if kind == "basket_hand":
            for i in range(6): p.ball((.07*math.cos(i*1.05), .07*math.sin(i*1.05), -.13), .055, "bread" if i % 2 else "linen", B, 8, 6)
        else:
            p.tube([((0,0,-.145), .12,.12), ((0,0,-.135), .12,.12)], "lblue", B, 20)
    elif kind == "watering_can":
        p.tube([((0,0,-.27), .10,.10), ((0,0,-.10), .095,.095)], "dsteel", B, 18)
        p.tube([((0,-.07,-.22), .03,.03), ((0,-.26,-.06), .018,.018)], "dsteel", B, 8)
        p.lock((0,.08,-.11), (0,.02,.07), (0,-.07,-.10), .018, "steel", B, thick=1, normal=(0,0,-.1))
    elif kind == "torch":
        pole(-.10, .28, .026, "dwood")
        for dx, c, h in ((0,"orange",.20), (.035,"yellow",.14), (-.035,"red",.13)):
            p.lock((dx*.4,0,.29), (dx*2,0,.29+h*.6), (dx*.6,0,.30+h), .055, c, B, thick=1, normal=(0,.3,.35))
    elif kind == "herbs":
        for i in range(7): p.lock((0,0,-.03), ((i-3)*.02,0,.10), ((i-3)*.05,(i % 3-1)*.04,.17), .025, "glass" if i % 2 else "green", B)
    elif kind == "bread":
        p.ball((0,-.02,0), (.11,.075,.065), "bread", B, 14, 10)
    elif kind == "coin_pouch":
        p.ball((0,0,-.05), (.075,.07,.075), "leather", B, 12, 9); p.ball((0,0,.02), (.035,.035,.03), "gold", B, 8, 6)
    elif kind == "bandage":
        p.tube([((-.05,0,0), .05,.05), ((.05,0,0), .05,.05)], "linen", B, 14)
    return p
