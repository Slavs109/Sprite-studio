"""Builds the Tiny Kingdom 3D citizens: one skeleton, modular skinned parts, shared clips.

    python tools/citizens3d/build.py            # writes GLB files and the .blend source
Needs the `bpy` package (Blender as a Python module). Front is -Y in Blender, +Z in glTF.
"""
import math, random
from pathlib import Path
import bpy, bmesh
from mathutils import Vector, Quaternion, Matrix

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "assets/3d"
FPS = 24

# ---------------------------------------------------------------- materials
COLORS = dict(
    skin="f2b98a", cheek="e9947a", eye="2a1a14", white="ffffff", mouth="8a3b32",
    brown="6b3a22", dbrown="452515", red="b7322c", grey="d9d5cc", gold="f2b830", blond="e8b23a",
    cream="ead9b8", linen="f4eee0", leather="7a4a2a", navy="34394f", black="23201f",
    green="4f7d32", dgreen="35571f", blue="2f5596", purple="4b358c", pink="e76a93", lpink="f6a6bd",
    steel="aeb6c0", dsteel="6f7783", wood="9a6534", straw="e3b958",
)
def mat(name):
    m = bpy.data.materials.get(name)
    if m: return m
    h = COLORS[name]
    lin = [((int(h[i:i+2], 16)/255 + .055)/1.055)**2.4 for i in (0, 2, 4)]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*lin, 1)
    metal = name in ("steel", "dsteel", "gold")
    b.inputs["Metallic"].default_value = .55 if metal else 0
    b.inputs["Roughness"].default_value = .38 if metal else .72
    m.diffuse_color = (*lin, 1)
    return m

# ---------------------------------------------------------------- skeleton
BONES = {  # name: (head, tail, parent)
    "root": ((0,0,0), (0,0,.15), None),
    "hips": ((0,0,.52), (0,0,.66), "root"),
    "spine": ((0,0,.66), (0,0,.82), "hips"),
    "chest": ((0,0,.82), (0,0,1.00), "spine"),
    "neck": ((0,0,1.00), (0,0,1.08), "chest"),
    "head": ((0,0,1.08), (0,0,1.80), "neck"),
}
for s, x in (("L", 1), ("R", -1)):
    BONES.update({
        f"upper_arm.{s}": ((.23*x,0,.94), (.34*x,0,.77), "chest"),
        f"lower_arm.{s}": ((.34*x,0,.77), (.41*x,-.01,.60), f"upper_arm.{s}"),
        f"hand.{s}": ((.41*x,-.01,.60), (.44*x,-.015,.50), f"lower_arm.{s}"),
        f"upper_leg.{s}": ((.12*x,0,.52), (.13*x,-.008,.31), "hips"),
        f"lower_leg.{s}": ((.13*x,-.008,.31), (.14*x,0,.11), f"upper_leg.{s}"),
        f"foot.{s}": ((.14*x,0,.11), (.14*x,-.16,.04), f"lower_leg.{s}"),
    })

def make_rig():
    arm = bpy.data.armatures.new("CitizenRig")
    ob = bpy.data.objects.new("CitizenRig", arm)
    bpy.context.collection.objects.link(ob)
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.mode_set(mode="EDIT")
    for n, (h, t, p) in BONES.items():
        b = arm.edit_bones.new(n); b.head, b.tail = h, t
        if p: b.parent = arm.edit_bones[p]
    bpy.ops.object.mode_set(mode="OBJECT")
    return ob

# ---------------------------------------------------------------- geometry
class Part:
    """One modular mesh. Every shape added carries its own skin weights."""
    def __init__(self, name):
        self.name, self.v, self.f, self.w, self.m, self.mats = name, [], [], [], [], []
    def add(self, verts, faces, color, weights):
        base = len(self.v)
        if color not in self.mats: self.mats.append(color)
        for p in verts:
            p = Vector(p); self.v.append(p)
            self.w.append(weights(p) if callable(weights) else {weights: 1})
        for f in faces:
            self.f.append([base+i for i in f]); self.m.append(self.mats.index(color))
    def ball(self, c, r, color, bone, seg=10, rings=7, rot=None, keep=None):
        r = (r,)*3 if isinstance(r, (int, float)) else r
        vs, fs = [], []
        for j in range(rings+1):
            a = math.pi*j/rings - math.pi/2
            for i in range(seg):
                b = 2*math.pi*i/seg
                p = Vector((r[0]*math.cos(a)*math.cos(b), r[1]*math.cos(a)*math.sin(b), r[2]*math.sin(a)))
                if rot: p = rot @ p
                vs.append(p + Vector(c))
        for j in range(rings):
            for i in range(seg):
                q = [j*seg+i, j*seg+(i+1)%seg, (j+1)*seg+(i+1)%seg, (j+1)*seg+i]
                if keep and not keep(sum((vs[k] for k in q), Vector())/4 - Vector(c)): continue
                fs.append(q)
        used = sorted({k for q in fs for k in q}); idx = {k: n for n, k in enumerate(used)}
        self.add([vs[k] for k in used], [[idx[k] for k in q] for q in fs], color, bone)
    def tube(self, rings, color, weights, seg=10, cap=True):
        """rings: list of (center, rx, ry), bottom to top or along a limb."""
        vs, fs = [], []
        cs = [Vector(r[0]) for r in rings]
        axis = (cs[-1]-cs[0]).normalized()
        q = Vector((0,0,1)).rotation_difference(axis if axis.z >= 0 else -axis)
        for c, rx, ry in rings:
            for i in range(seg):
                b = 2*math.pi*i/seg
                vs.append(Vector(c) + q @ Vector((rx*math.cos(b), ry*math.sin(b), 0)))
        for j in range(len(rings)-1):
            for i in range(seg):
                fs.append([j*seg+i, j*seg+(i+1)%seg, (j+1)*seg+(i+1)%seg, (j+1)*seg+i])
        if cap:
            fs.append(list(range(seg))[::-1]); n = (len(rings)-1)*seg; fs.append([n+i for i in range(seg)])
        if axis.z < 0: fs = [f[::-1] for f in fs]
        self.add(vs, fs, color, weights)
    def box(self, c, size, color, bone, rot=None):
        h = Vector(size)/2
        vs = [Vector((x*h.x, y*h.y, z*h.z)) for z in (-1,1) for y in (-1,1) for x in (-1,1)]
        if rot: vs = [rot @ v for v in vs]
        fs = [[0,2,3,1],[4,5,7,6],[0,1,5,4],[2,6,7,3],[0,4,6,2],[1,3,7,5]]
        self.add([v+Vector(c) for v in vs], fs, color, bone)
    def build(self, rig):
        me = bpy.data.meshes.new(self.name)
        me.from_pydata(self.v, [], self.f)
        for c in self.mats: me.materials.append(mat(c))
        for poly, mi in zip(me.polygons, self.m):
            poly.material_index = mi; poly.use_smooth = True
        me.set_sharp_from_angle(angle=math.radians(48))
        ob = bpy.data.objects.new(self.name, me)
        bpy.context.collection.objects.link(ob)
        groups = {}
        for i, w in enumerate(self.w):
            for bone, val in w.items():
                g = groups.get(bone) or groups.setdefault(bone, ob.vertex_groups.new(name=bone))
                g.add([i], val, "REPLACE")
        ob.parent = rig
        ob.modifiers.new("Armature", "ARMATURE").object = rig
        return ob

def blend(a, b, z0, z1):
    """Weights that move from bone a (at z0) to bone b (at z1)."""
    def f(p):
        t = min(1, max(0, (p.z-z0)/(z1-z0)))
        return {k: v for k, v in ((a, 1-t), (b, t)) if v > 0}
    return f
def torso_w(p):
    if p.z < .74: return blend("hips", "spine", .60, .74)(p)
    return blend("spine", "chest", .74, .90)(p)

# ---------------------------------------------------------------- body modules
def head_part():
    p = Part("Head")
    p.ball((0,0,1.43), (.40,.37,.37), "skin", "head", 18, 12)
    p.tube([((0,0,.98),.11,.10), ((0,0,1.14),.11,.10)], "skin", "neck", 8)
    for x in (-1, 1):
        p.ball((.395*x,.0,1.40), (.05,.06,.085), "skin", "head", 8, 5)
        p.ball((.145*x,-.347,1.42), (.05,.025,.068), "eye", "head", 10, 6)
        p.ball((.130*x,-.372,1.448), .016, "white", "head", 6, 4)
        p.ball((.235*x,-.305,1.325), (.052,.02,.03), "cheek", "head", 8, 4)
        p.box((.148*x,-.350,1.525), (.10,.025,.025), "dbrown", "head", Quaternion((0,1,0), -.10*x))
    p.ball((0,-.372,1.355), (.035,.03,.028), "skin", "head", 8, 5)
    for i in range(-3, 4):   # smile
        p.ball((.022*i, -.352+.0012*i*i, 1.272+.0030*i*i), (.016,.012,.012), "mouth", "head", 6, 4)
    return p

def hair_part(style, color):
    p = Part("Hair_" + style)
    front = lambda v: not (v.y < -.17 and v.z < .17) and v.z > -.20
    p.ball((0,.015,1.45), (.43,.405,.39), color, "head", 20, 14, keep=front)
    rnd = random.Random(style)
    if style in ("messy", "short"):
        big = 1.0 if style == "messy" else .7
        for x, z, roll, length in ((-.23,1.66,-.75,.17), (-.11,1.70,-1.0,.21), (.05,1.71,-1.05,.23), (.20,1.67,-.9,.18), (.30,1.60,.5,.13)):
            p.ball((x, -.315+.5*x*x, z), (length*big*.55, .065*big, length*big), color, "head", 9, 6,
                   Quaternion((0,1,0), roll))
        for i in range(9):   # crown tufts
            a = i*2*math.pi/9
            p.ball((.24*math.cos(a), .04+.22*math.sin(a), 1.76), (.11*big,.10*big,.085*big), color, "head", 7, 5,
                   Quaternion((-math.sin(a), math.cos(a), 0), .6))
        p.ball((.03,-.05,1.84), (.14*big,.12*big,.08*big), color, "head", 8, 5, Quaternion((0,1,0), .4))
    else:  # long
        for x in (-1, 1):
            p.tube([((.31*x,.05,.92),.07,.08), ((.37*x,.03,1.15),.12,.13), ((.36*x,.02,1.45),.10,.15)], color, "head", 9)
            p.ball((.15*x,-.30,1.70), (.19,.08,.10), color, "head", 10, 6, Quaternion((0,1,0), .45*x))
        p.tube([((0,.23,.90),.20,.08), ((0,.25,1.15),.34,.14), ((0,.12,1.50),.34,.24)], color, "head", 12)
    return p

def beard_part(color):
    p = Part("Beard_" + color)
    p.ball((0,-.27,1.21), (.24,.14,.17), color, "head", 12, 8)
    for x in (-1, 1):
        p.ball((.23*x,-.23,1.30), (.10,.11,.14), color, "head", 8, 6)
        p.ball((.075*x,-.385,1.305), (.095,.045,.045), color, "head", 8, 5, Quaternion((0,1,0), .3*x))
    p.ball((0,-.30,1.08), (.14,.10,.11), color, "head", 10, 6)
    return p

# girth: how wide the torso and limbs are for each build in the atlas
BUILDS = {"slim": .88, "average": 1.0, "stocky": 1.2, "heavy": 1.38}

def arm_w(s):
    def f(p):
        if p.z > .73: return blend(f"lower_arm.{s}", f"upper_arm.{s}", .73, .81)(p)
        return blend(f"hand.{s}", f"lower_arm.{s}", .585, .625)(p)
    return f
def leg_w(s):
    return blend(f"lower_leg.{s}", f"upper_leg.{s}", .27, .35)

def top_part(name, main, sleeve, trim, g=1.0, vest=None, armor=False, cross=None):
    p = Part("Top_" + name)
    p.tube([((0,0,.58),.20*g,.15*g), ((0,0,.66),.195*g,.145*g), ((0,0,.80),.215*g,.155*g),
            ((0,0,.91),.225*g,.150*g), ((0,0,.98),.19*g,.125*g), ((0,0,1.04),.10,.09)], main, torso_w, 14)
    if vest:
        for x in (-1, 1):
            p.tube([((.135*x*g,-.04,.62),.085*g,.13*g), ((.14*x*g,-.035,.82),.095*g,.138*g),
                    ((.13*x*g,-.01,.97),.075*g,.12*g)], vest, torso_w, 10)
    p.tube([((0,0,.62),.212*g,.166*g), ((0,0,.675),.210*g,.164*g)], trim, "hips", 14)
    p.box((0,-.168*g,.648), (.085,.02,.065), "gold", "hips")
    for s, x in (("L",1), ("R",-1)):
        a, b, c = Vector((.215*x*g,0,.945)), Vector((.34*x*g**.6,0,.77)), Vector((.41*x*g**.6,-.01,.615))
        r = .078*g**.5
        p.tube([(a,r,r), (a.lerp(b,.6),r*.95,r*.95), (b,r*.9,r*.9), (b.lerp(c,.45),r*.85,r*.85)],
               sleeve, arm_w(s), 9)
        p.tube([(b.lerp(c,.4),.062,.062), (c,.052,.052)], "steel" if armor else "skin", arm_w(s), 9)
        p.ball((.425*x*g**.6,-.012,.565), (.068,.065,.075), "dsteel" if armor else "skin", f"hand.{s}", 10, 7)
        if armor: p.ball((.245*x*g,0,.955), (.12*g,.12*g,.09), "steel", f"upper_arm.{s}", 10, 7)
    if cross:
        p.box((0,-.163*g,.84), (.055,.015,.17), cross, "chest")
        p.box((0,-.165*g,.86), (.13,.015,.050), cross, "chest")
    return p

def legs_part(name, color, g=1.0):
    p = Part("Legs_" + name)
    p.tube([((0,0,.47),.17*g,.125*g), ((0,0,.55),.195*g,.145*g), ((0,0,.61),.19*g,.14*g)], color, "hips", 14)
    for s, x in (("L",1), ("R",-1)):
        r = .093*g**.6
        p.tube([((.14*x*g**.5,0,.16),r*.8,r*.8), ((.135*x*g**.5,-.008,.27),r*.85,r*.85),
                ((.13*x*g**.5,-.008,.31),r*.88,r*.88), ((.128*x*g**.5,-.006,.36),r*.93,r*.93),
                ((.115*x*g**.5,0,.53),r,r)], color, leg_w(s), 10)
    return p

def boots_part(name, color, g=1.0):
    p = Part("Boots_" + name)
    for s, x in (("L",1), ("R",-1)):
        X = .14*x*g**.5
        p.tube([((X,0,.07),.098,.105), ((X,0,.21),.092,.095)], color, f"foot.{s}", 10)
        p.tube([((X,0,.195),.105,.108), ((X,0,.235),.103,.106)], "dbrown", f"lower_leg.{s}", 10)
        p.ball((X,-.055,.062), (.105,.16,.068), color, f"foot.{s}", 12, 7)
    return p

def skirt_part(name, color, apron=None, hem=None, length=.17):
    p = Part("Skirt_" + name)
    def w(v):
        t = min(.75, max(0, (.62-v.z)/.45))
        s = "L" if v.x > 0 else "R"
        t *= min(1, abs(v.x)/.14)
        return {"hips": 1-t, f"upper_leg.{s}": t}
    rings = [((0,0,length),.345,.29), ((0,0,.34),.29,.235), ((0,0,.50),.23,.18), ((0,0,.64),.20,.155)]
    p.tube(rings, color, w, 18, cap=False)
    if hem: p.tube([((0,0,length-.005),.352,.297), ((0,0,length+.045),.337,.282)], hem, w, 18, cap=False)
    if apron:
        p.add([(-.13,-.165,.64), (.13,-.165,.64), (.19,-.30,length+.07), (-.19,-.30,length+.07)],
              [[0,3,2,1]], apron, w)
    return p

def cape_part(name, color, trim=None):
    p = Part("Cape_" + name)
    cols, rows = 8, [(1.0,.20,.11), (.82,.29,.19), (.55,.34,.23), (.22,.40,.28)]
    vs = [(w*(i/(cols-1)*2-1), y - .07*abs(i/(cols-1)*2-1)**2, z) for z, w, y in rows for i in range(cols)]
    fs = [[j*cols+i, j*cols+i+1, (j+1)*cols+i+1, (j+1)*cols+i] for j in range(len(rows)-1) for i in range(cols-1)]
    def w(v):
        if v.z > .7: return blend("spine", "chest", .70, .95)(v)
        return blend("hips", "spine", .45, .70)(v)
    p.add(vs, fs, color, w)
    if trim:
        for i in range(cols):
            x = .40*(i/(cols-1)*2-1)
            p.ball((x, .28-.07*(x/.4)**2, .22), .045, trim, "hips", 8, 5)
    return p

# ---------------------------------------------------------------- hats
def hat_part(kind):
    p = Part("Hat_" + kind); H = "head"
    if kind == "kerchief":
        p.ball((0,.03,1.55), (.445,.425,.34), "linen", H, 20, 12, keep=lambda v: v.z > .03 - .25*v.y and not (v.y<-.25 and v.z<.12))
        p.ball((0,.40,1.50), (.10,.07,.14), "linen", H, 8, 6)
    elif kind == "goggles":
        p.tube([((0,.01,1.66),.395,.37), ((0,.01,1.72),.375,.35)], "leather", H, 20, cap=False)
        for x in (-1, 1):
            rot = Quaternion((1,0,0), math.radians(68))
            p.ball((.13*x,-.355,1.70), (.11,.11,.05), "gold", H, 12, 6, rot)
            p.ball((.13*x,-.385,1.705), (.075,.075,.032), "blue", H, 12, 6, rot)
    elif kind == "helmet":
        p.ball((0,.015,1.45), (.455,.43,.42), "steel", H, 22, 16, keep=lambda v: not (v.y < -.2 and -.22 < v.z < .13) and v.z > -.25)
        p.box((0,-.43,1.60), (.52,.04,.055), "dsteel", H)
        p.box((0,-.425,1.68), (.05,.06,.22), "dsteel", H)
        for i, (y, z, r) in enumerate([(-.05,1.93,.11), (.10,1.96,.14), (.26,1.89,.14), (.38,1.74,.12), (.43,1.57,.09)]):
            p.ball((0,y,z), (r*.7,r,r*.85), "red", H, 9, 7)
    elif kind == "wizard":
        p.tube([((0,.02,1.70),.56,.53), ((0,.02,1.735),.55,.52)], "purple", H, 22)
        p.tube([((0,.02,1.72),.36,.34), ((0,.05,1.95),.22,.21), ((0,.12,2.13),.10,.10), ((0,.24,2.22),.015,.015)], "purple", H, 16)
        p.tube([((0,.022,1.74),.362,.342), ((0,.03,1.80),.335,.315)], "gold", H, 16, cap=False)
        p.ball((0,-.31,1.79), (.055,.02,.055), "gold", H, 6, 3)
    elif kind == "hood":
        p.ball((0,.03,1.45), (.47,.45,.45), "green", H, 22, 16, keep=lambda v: not (v.y < -.16 and v.z < .24) and v.z > -.30)
        p.tube([((0,.30,1.50),.20,.14), ((0,.46,1.38),.09,.08), ((0,.55,1.25),.01,.01)], "green", H, 10)
        p.tube([((0,0,.93),.30,.22), ((0,0,1.07),.17,.15)], "dgreen", "chest", 14)
    elif kind in ("crown", "tiara"):
        s, z = (1.0, 1.80) if kind == "crown" else (.66, 1.82)
        y = 0 if kind == "crown" else -.06
        p.tube([((0,y,z),.25*s,.24*s), ((0,y,z+.09*s),.27*s,.26*s)], "gold", H, 16, cap=False)
        for i in range(6):
            a = i*math.pi/3 - math.pi/2
            c = (.265*s*math.cos(a), y+.255*s*math.sin(a))
            p.tube([((*c,z+.08*s),.055*s,.03*s), ((*c,z+.21*s),.006,.006)], "gold", H, 6)
            p.ball((*c,z+.22*s), .028*s, "gold", H, 6, 4)
        p.ball((0,y-.255*s,z+.05*s), .035*s, "red", H, 8, 5)
    elif kind == "straw":
        p.tube([((0,.02,1.70),.62,.58), ((0,.02,1.73),.60,.56)], "straw", H, 22)
        p.tube([((0,.02,1.72),.36,.34), ((0,.02,1.92),.31,.29), ((0,.02,1.97),.18,.17)], "straw", H, 18)
        p.tube([((0,.02,1.745),.362,.342), ((0,.02,1.81),.348,.328)], "leather", H, 18, cap=False)
    return p

# ---------------------------------------------------------------- held items (rigid on a hand bone)
def item_part(kind, g=1.0):
    p = Part("Item_" + kind)
    x, y, z = .425*g**.6, -.03, .56
    if kind in ("hammer", "pitchfork", "staff", "sword"):
        h = "hand.R"; X = -x
        length = {"hammer": .42, "pitchfork": 1.0, "staff": 1.1, "sword": .2}[kind]
        low = z-.10 if kind in ("hammer", "sword") else z-.45
        p.tube([((X,y-.05,low),.022,.022), ((X,y-.05,low+length),.022,.022)], "wood" if kind != "sword" else "leather", h, 8)
        top = low+length
        if kind == "hammer": p.box((X,y-.05,top), (.11,.24,.11), "dsteel", h)
        if kind == "pitchfork":
            p.box((X,y-.05,top), (.22,.03,.035), "dsteel", h)
            for dx in (-.095, 0, .095): p.tube([((X+dx,y-.05,top),.015,.015), ((X+dx,y-.05,top+.19),.004,.004)], "steel", h, 6)
        if kind == "staff":
            p.ball((X,y-.05,top+.06), .075, "pink", h, 10, 7); p.ball((X,y-.05,top+.06), (.11,.11,.02), "gold", h, 10, 4)
        if kind == "sword":
            p.box((X,y-.05,top), (.17,.05,.04), "gold", h)
            p.box((X,y-.05,top+.25), (.075,.025,.46), "steel", h)
    elif kind == "shield":
        outline = [(-.18,.20), (.18,.20), (.18,-.02), (0,-.23), (-.18,-.02)]
        for scale, dy, color in ((1.14,0,"steel"), (1.0,-.03,"red")):
            vs = [(x+.02+u*scale, -.12+dy+t, .66+v*scale) for t in (0, -.035) for u, v in outline]
            n = len(outline)
            fs = [list(range(n)), list(range(2*n-1, n-1, -1))] + [[i, i+n, (i+1)%n+n, (i+1)%n] for i in range(n)]
            p.add(vs, fs, color, "hand.L")
        p.box((x+.02,-.19,.66), (.055,.015,.26), "white", "hand.L")
        p.box((x+.02,-.192,.70), (.19,.015,.055), "white", "hand.L")
    elif kind == "quiver":
        p.tube([((-.08,.21,.66),.07,.06), ((.14,.23,1.05),.085,.07)], "leather", "chest", 10)
        for dx in (-.035, .02, .06):
            p.tube([((.13+dx,.23,1.04),.01,.01), ((.20+dx,.25,1.19),.01,.01)], "wood", "chest", 6)
            p.box((.20+dx,.25,1.19), (.05,.02,.08), "linen", "chest", Quaternion((0,1,0), .5))
    return p

# ---------------------------------------------------------------- the eight base citizens
def citizens():
    g = BUILDS["stocky"]
    return {
        "peasant": [head_part, lambda: hair_part("messy","brown"), lambda: top_part("peasant","cream","cream","dbrown",vest="leather"),
                    lambda: legs_part("navy","navy"), lambda: boots_part("brown","leather")],
        "villager": [head_part, lambda: hair_part("long","red"), lambda: hat_part("kerchief"),
                     lambda: top_part("villager","linen","linen","leather",vest="leather"),
                     lambda: skirt_part("villager","leather",apron="linen"), lambda: boots_part("dark","dbrown")],
        "smith": [head_part, lambda: hair_part("short","grey"), lambda: beard_part("grey"), lambda: hat_part("goggles"),
                  lambda: top_part("smith","blue","blue","dbrown",g,vest="leather"), lambda: legs_part("smith","navy",g),
                  lambda: skirt_part("smithapron","leather",length=.30), lambda: boots_part("smith","dbrown",g),
                  lambda: item_part("hammer",g)],
        "knight": [head_part, lambda: hat_part("helmet"), lambda: top_part("knight","steel","dsteel","leather",1.1,armor=True),
                   lambda: legs_part("knight","dsteel",1.1), lambda: boots_part("steel","steel",1.1),
                   lambda: cape_part("red","red"), lambda: item_part("shield",1.1), lambda: item_part("sword",1.1)],
        "mage": [head_part, lambda: hair_part("long","dbrown"), lambda: hat_part("wizard"),
                 lambda: top_part("mage","purple","purple","gold"), lambda: skirt_part("mage","purple",hem="gold"),
                 lambda: boots_part("mage","dbrown"), lambda: item_part("staff")],
        "archer": [head_part, lambda: hair_part("short","brown"), lambda: hat_part("hood"),
                   lambda: top_part("archer","green","dgreen","leather",vest="dgreen"), lambda: legs_part("archer","dbrown"),
                   lambda: boots_part("archer","leather"), lambda: item_part("quiver")],
        "king": [head_part, lambda: hair_part("short","dbrown"), lambda: beard_part("dbrown"), lambda: hat_part("crown"),
                 lambda: top_part("king","red","red","gold",g,cross="gold"), lambda: legs_part("king","dbrown",g),
                 lambda: skirt_part("king","red",hem="linen",length=.24), lambda: boots_part("king","dbrown",g),
                 lambda: cape_part("royal","red",trim="linen")],
        "princess": [head_part, lambda: hair_part("long","brown"), lambda: hat_part("tiara"),
                     lambda: top_part("princess","pink","lpink","gold"),
                     lambda: skirt_part("princess","pink",apron="lpink",hem="gold",length=.11), lambda: boots_part("pink","pink")],
    }
# extra modules that are only in the kit
def extras():
    out = [lambda: hat_part("straw"), lambda: item_part("pitchfork")]
    for n, g in BUILDS.items():
        out += [lambda n=n, g=g: top_part("build_"+n,"cream","cream","dbrown",g,vest="leather"),
                lambda n=n, g=g: legs_part("build_"+n,"navy",g), lambda n=n, g=g: boots_part("build_"+n,"leather",g)]
    return out

# ---------------------------------------------------------------- animation
def X(a): return Quaternion((1,0,0), math.radians(a))   # negative swings a limb forward
def Y(a): return Quaternion((0,1,0), math.radians(a))
def Z(a): return Quaternion((0,0,1), math.radians(a))
S, C, TAU = math.sin, math.cos, 2*math.pi

def idle(t):
    b = S(TAU*t)
    return {"chest": X(-1.5*b), "head": Z(4*S(TAU*t))@X(1.5*b), "upper_arm.L": Y(-2*b), "upper_arm.R": Y(2*b)}, b*.008, None

def gait(t, stride, knee, armswing, elbow, lean, bob):
    pose = {"spine": X(lean), "chest": Z(6*S(TAU*t)), "hips": Z(-6*S(TAU*t)), "head": X(-lean*.7)}
    for s, ph, side in (("L",0,1), ("R",.5,-1)):
        a = TAU*(t+ph)
        leg = -stride*S(a); bend = knee*max(0, C(a))**1.5 + 5
        pose[f"upper_leg.{s}"] = X(leg)
        pose[f"lower_leg.{s}"] = X(bend)
        pose[f"foot.{s}"] = X(-(leg+bend)*.6)
        pose[f"upper_arm.{s}"] = X(armswing*S(a))@Y(6*side)
        pose[f"lower_arm.{s}"] = X(-elbow - 12*max(0,-S(a)))
    return pose, bob*abs(C(TAU*t)), None
def walk(t): return gait(t, 30, 48, 30, 14, 4, .025)
def run(t):  return gait(t, 50, 95, 55, 75, 16, .09)

def keys(t, table):
    """Piecewise smooth interpolation of (time, value) pairs."""
    for (t0, v0), (t1, v1) in zip(table, table[1:]):
        if t <= t1:
            u = (t-t0)/(t1-t0); u = u*u*(3-2*u)
            return v0 + (v1-v0)*u
    return table[-1][1]

def jump(t):
    crouch = keys(t, [(0,0), (.2,1), (.32,0), (.68,0), (.8,.9), (1,0)])
    up = keys(t, [(0,0), (.28,0), (.5,1), (.72,0), (1,0)])
    arms = keys(t, [(0,0), (.2,35), (.45,-135), (.7,-60), (1,0)])
    pose = {"spine": X(14*crouch), "head": X(-9*crouch)}
    for s, side in (("L",1), ("R",-1)):
        pose[f"upper_leg.{s}"] = X(-48*crouch - 28*up)
        pose[f"lower_leg.{s}"] = X(85*crouch + 55*up)
        pose[f"foot.{s}"] = X(-37*crouch + 10*up)
        pose[f"upper_arm.{s}"] = X(arms)@Y(-25*up*side)
        pose[f"lower_arm.{s}"] = X(-20)
    return pose, 0, up*.34

def work(t):   # overhead strike with the right hand
    swing = keys(t, [(0,-35), (.42,-165), (.58,-38), (.68,-48), (1,-35)])
    lean = keys(t, [(0,6), (.42,-8), (.58,22), (.68,19), (1,6)])
    elbow = keys(t, [(0,-45), (.42,-75), (.58,-12), (.68,-22), (1,-45)])
    return {"spine": X(lean), "chest": Z(keys(t,[(0,0),(.42,-16),(.58,10),(1,0)])), "head": X(-lean*.4),
            "upper_arm.R": X(swing)@Y(keys(t,[(0,12),(.42,38),(.58,10),(1,12)])), "lower_arm.R": X(elbow),
            "hand.R": X(keys(t,[(0,100),(.42,90),(.58,130),(.68,128),(1,100)])),
            "upper_arm.L": X(-28)@Y(8), "lower_arm.L": X(-42),
            "upper_leg.L": X(-20), "lower_leg.L": X(24), "upper_leg.R": X(12), "lower_leg.R": X(10),
            "foot.L": X(-4), "foot.R": X(-22)}, 0, None

def interact(t):   # wave, then nod
    w = keys(t, [(0,0), (.2,1), (.8,1), (1,0)])
    return {"upper_arm.R": Y(82*w)@X(-18*w), "lower_arm.R": Y(w*(55+22*S(TAU*t*3))),
            "head": Y(-9*w)@X(7*w*max(0,S(TAU*t*2))), "chest": Y(-3*w), "upper_arm.L": Y(-3*w)}, 0, None

def emote(t):   # happy hops with both arms up
    w = keys(t, [(0,0), (.15,1), (.85,1), (1,0)])
    hop = abs(S(TAU*t*1.5))*w
    pose = {"head": X(-12*w)@Y(7*S(TAU*t*3)*w), "chest": X(-6*w)}
    for s, side in (("L",1), ("R",-1)):
        pose[f"upper_arm.{s}"] = Y(-98*w*side)@X(-18*w)
        pose[f"lower_arm.{s}"] = Y(side*w*(-40-14*S(TAU*t*3)))
        pose[f"upper_leg.{s}"] = X(-14*(1-hop)*w)
        pose[f"lower_leg.{s}"] = X(28*(1-hop)*w)
        pose[f"foot.{s}"] = X(-14*(1-hop)*w)
    return pose, 0, hop*.14

def sleep(t):   # sitting doze
    b = S(TAU*t)
    pose = {"spine": X(9+2*b), "chest": X(4+b), "head": X(17+3*b)@Y(12)}
    for s, side in (("L",1), ("R",-1)):
        pose[f"upper_leg.{s}"] = X(-88)@Y(-8*side)
        pose[f"lower_leg.{s}"] = X(14)
        pose[f"upper_arm.{s}"] = X(-32)@Y(3*side)
        pose[f"lower_arm.{s}"] = X(-38)
    return pose, 0, None

CLIPS = {"Idle": (idle,48), "Walk": (walk,24), "Run": (run,16), "Jump": (jump,30), "Work": (work,28),
         "Interact": (interact,40), "Emote": (emote,40), "Sleep": (sleep,64)}

SOLE = {s: [Vector((.14*x,-.19,0)), Vector((.14*x,.08,0))] for s, x in (("L",1), ("R",-1))}
def lowest(rig):
    """Lowest sole point of the posed skeleton, or the seat when sitting."""
    zs = []
    for s in "LR":
        pb = rig.pose.bones[f"foot.{s}"]
        m = pb.matrix @ pb.bone.matrix_local.inverted()
        zs += [(m @ v).z for v in SOLE[s]]
    hips = rig.pose.bones["hips"].head.z - .14
    return min(zs + [hips])

def animate(rig):
    rest = {b.name: b.matrix_local.to_quaternion() for b in rig.data.bones}
    for pb in rig.pose.bones: pb.rotation_mode = "QUATERNION"
    rig.animation_data_create()
    for name, (fn, frames) in CLIPS.items():
        act = bpy.data.actions.new(name); act.use_fake_user = True
        rig.animation_data.action = act
        prev = {}
        for f in range(frames+1):
            pose, bob, air = fn((f % frames)/frames)
            for pb in rig.pose.bones:
                q = rest[pb.name].conjugated() @ pose.get(pb.name, Quaternion()) @ rest[pb.name]
                if pb.name in prev: q.make_compatible(prev[pb.name])
                pb.rotation_quaternion = prev[pb.name] = q
                pb.location = (0,0,0)
            bpy.context.view_layer.update()
            # keep the soles on the ground, then add any airtime
            dz = -lowest(rig) + (air or 0) + (bob if name in ("Idle",) else 0)*0
            if name in ("Walk", "Run"): dz += bob
            hips = rig.pose.bones["hips"]
            hips.location = rest["hips"].conjugated() @ Vector((0,0,dz))
            for pb in rig.pose.bones:
                pb.keyframe_insert("rotation_quaternion", frame=f)
            hips.keyframe_insert("location", frame=f)
        tr = rig.animation_data.nla_tracks.new(); tr.name = name
        strip = tr.strips.new(name, 0, act); strip.name = name
        rig.animation_data.action = None
        tr.mute = True
    for pb in rig.pose.bones: pb.matrix_basis = Matrix()

# ---------------------------------------------------------------- build and export
def fresh():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = FPS

def assemble(makers):
    rig = make_rig()
    meshes = [m().build(rig) for m in makers]
    animate(rig)
    return rig, meshes

def export(path, rig):
    for t in rig.animation_data.nla_tracks: t.mute = False
    path.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(path), export_format="GLB", export_animation_mode="NLA_TRACKS",
                              export_yup=True, export_apply=False)

def tris(meshes):
    return sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)

def main():
    import json
    report = {}
    for name, makers in citizens().items():
        fresh(); rig, meshes = assemble(makers)
        report[name] = {"file": f"exports-glb/{name}.glb", "triangles": tris(meshes), "parts": [o.name for o in meshes]}
        export(OUT/f"exports-glb/{name}.glb", rig)
    fresh()
    seen, kit = set(), []
    for make in [m for l in citizens().values() for m in l] + extras():
        n = make().name
        if n not in seen: seen.add(n); kit.append(make)
    rig, meshes = assemble(kit)
    export(OUT/"exports-glb/citizen_kit.glb", rig)
    (OUT/"source-blender").mkdir(exist_ok=True)
    for t in rig.animation_data.nla_tracks: t.mute = True
    for o in meshes: o.hide_set(o.name not in report["peasant"]["parts"]); o.hide_render = o.hide_get()
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"source-blender/citizen_kit.blend"), compress=True)
    report["citizen_kit"] = {"file": "exports-glb/citizen_kit.glb", "parts": sorted(seen)}
    (OUT/"rigs/manifest.json").write_text(json.dumps({
        "bones": {n: p for n, (_, _, p) in BONES.items()},
        "clips": {n: {"frames": f, "fps": FPS, "loop": n not in ("Jump",)} for n, (_, f) in CLIPS.items()},
        "models": report}, indent=1) + "\n")
    for n, r in report.items(): print(n, r.get("triangles"), len(r["parts"]))

if __name__ == "__main__":
    (OUT/"rigs").mkdir(parents=True, exist_ok=True)
    main()
