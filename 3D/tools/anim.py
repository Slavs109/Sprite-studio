"""Pose authoring with analytic IK, and the animation library.

A pose names targets, not joint angles. Positions are (out, forward, up): "out" is away from the body's
middle on that limb's side. Hands are relative to the chest, feet to the ground.
  p     pelvis offset (side, forward, up)      pr    pelvis (lean forward, turn left, tilt left) degrees
  sp    spine (lean, turn, tilt)               hd    head (nod, turn, tilt)
  hL hR hand (wrist) target                    fL fR ankle target
  aL aR direction a held tool points           fpL fpR foot pitch (toe down +)
  root  travel (side, forward, up)             yaw   turn of the whole body
"""
import math
from mathutils import Vector, Quaternion
from rig import BONES

FPS = 30
def Q(pitch=0, yaw=0, roll=0):
    return Quaternion((0,0,1), math.radians(yaw)) @ Quaternion((0,1,0), math.radians(roll)) @ Quaternion((1,0,0), math.radians(pitch))
def V(out, fwd, up, side=1): return Vector((out*side, -fwd, up))
REST = {"p": (0,0,0), "pr": (0,0,0), "sp": (0,0,0), "hd": (0,0,0), "root": (0,0,0), "yaw": 0.0,
        "hL": (.41,.01,.60), "hR": (.41,.01,.60), "fL": (.14,0,.11), "fR": (.14,0,.11),
        "aL": (0,0,1), "aR": (0,0,1), "fpL": 0.0, "fpR": 0.0, "jaw": 0.0}
ORDER = list(BONES)
LEN = lambda a, b: (BONES[b][0]-BONES[a][0]).length

def _frame(u, pole):
    u = u.normalized(); v = pole - u*pole.dot(u)
    if v.length < 1e-5: v = Vector((0,0,1)) - u*u.z
    v.normalize(); w = u.cross(v)
    from mathutils import Matrix
    return Matrix((u, v, w)).transposed()
def _aim(rest_dir, rest_pole, new_dir, new_pole):
    return (_frame(new_dir, new_pole) @ _frame(rest_dir, rest_pole).transposed()).to_quaternion()

def solve(pose):
    """Returns ({bone: armature-space rotation from rest}, {bone: head position}, pelvis offset)."""
    g = lambda k: pose.get(k, REST[k])
    D, P = {}, {}
    yaw = Q(0, g("yaw"), 0)
    travel = V(*g("root"))
    off = V(*g("p"))
    pr, sp, hd = g("pr"), g("sp"), g("hd")
    D["root"] = yaw; P["root"] = travel
    D["pelvis"] = yaw @ Q(*pr)
    P["pelvis"] = travel + yaw @ (BONES["pelvis"][0] + off)
    # the hips come down far enough for every planted foot to reach its target
    drop = 0.0
    for s, x in (("L", 1), ("R", -1)):
        foot = g("f"+s)
        planted = max(0.0, min(1.0, (.19-foot[2])/.07))
        if not planted: continue
        hip = P["pelvis"] + D["pelvis"] @ (BONES[f"thigh.{s}"][0]-BONES["pelvis"][0])
        target = travel + yaw @ V(*foot, x)
        length = LEN(f"thigh.{s}", f"shin.{s}") + LEN(f"shin.{s}", f"foot.{s}") - .0012
        flat = (hip-target).xy.length
        if flat < length:
            drop = max(drop, (hip.z - target.z - math.sqrt(length*length-flat*flat))*planted)
    P["pelvis"] = P["pelvis"] - Vector((0, 0, max(0.0, min(.12, drop))))
    quarter = Q(sp[0]/4, sp[1]/4, sp[2]/4)
    def fk(name):
        _, parent, _ = BONES[name]
        if name not in D: D[name] = D[parent]
        if name not in P: P[name] = P[parent] + D[parent] @ (BONES[name][0]-BONES[parent][0])
    prev = D["pelvis"]
    for n in ("spine_01", "spine_02", "chest", "upper_chest"):
        D[n] = prev @ quarter; prev = D[n]; fk(n)
    D["neck"] = D["upper_chest"] @ Q(hd[0]*.4, hd[1]*.4, hd[2]*.4); fk("neck")
    D["head"] = D["upper_chest"] @ Q(*hd); fk("head")
    D["jaw"] = D["head"] @ Q(g("jaw"), 0, 0); fk("jaw")
    for s, x in (("L", 1), ("R", -1)):
        # arm
        cl = f"clavicle.{s}"
        chest = D["upper_chest"]
        rest_uc = BONES["upper_chest"][0]
        hand = g("h"+s)
        target = P["upper_chest"] + chest @ (V(*hand, x) - rest_uc)
        shrug = max(-.1, min(1, (hand[2]-.85)/.4))
        D[cl] = chest @ Q(0, 0, -16*shrug*x); fk(cl)
        up, fo, ha = f"upper_arm.{s}", f"forearm.{s}", f"hand.{s}"
        fk(up)
        S = P[up]
        a, b = LEN(up, fo), LEN(fo, ha)
        d = target - S
        dist = max(abs(a-b)+.004, min(a+b-.002, d.length))
        u = d.normalized()
        pole = chest @ Vector((x*.75, .55, -.35))
        perp = (pole - u*pole.dot(u)).normalized()
        ca = max(-1, min(1, (a*a+dist*dist-b*b)/(2*a*dist)))
        E = S + u*a*ca + perp*a*math.sqrt(1-ca*ca)
        W = S + u*dist
        rest_pole = Vector((x*.2, 1, 0))
        bend = E - (S + u*(E-S).dot(u))
        bend = bend if bend.length > 1e-4 else perp
        D[up] = _aim(BONES[fo][0]-BONES[up][0], rest_pole, E-S, bend)
        P[fo] = E
        D[fo] = _aim(BONES[ha][0]-BONES[fo][0], rest_pole, W-E, bend)
        P[ha] = W
        D[f"upper_arm_twist.{s}"] = D[up]; fk(f"upper_arm_twist.{s}")
        tool = chest @ V(*g("a"+s), x)
        if "a"+s in pose:
            D[ha] = Vector((0,0,1)).rotation_difference(tool.normalized())
        else:
            D[ha] = D[fo].copy()
        D[f"forearm_twist.{s}"] = D[fo].slerp(D[ha], .3); fk(f"forearm_twist.{s}")
        for n in ("thumb_01","thumb_02","fingers_01","fingers_02"):
            curl = pose.get("g"+s, .35)
            bone = f"{n}.{s}"
            par = BONES[bone][1]
            D[bone] = D[par] @ (Quaternion((0,1,0), math.radians(x*38*curl)) if "fingers" in n else Quaternion((1,0,0), math.radians(-18*curl)))
            fk(bone)
        fk(f"socket_hand.{s}")
        # leg
        th, sh, ft, toe = f"thigh.{s}", f"shin.{s}", f"foot.{s}", f"toe.{s}"
        fk(th)
        S = P[th]
        target = travel + yaw @ V(*g("f"+s), x)
        a, b = LEN(th, sh), LEN(sh, ft)
        d = target - S
        dist = max(abs(a-b)+.004, min(a+b-.001, d.length))
        u = d.normalized()
        pole = D["pelvis"] @ Vector((x*.12, -1, 0))
        perp = (pole - u*pole.dot(u)).normalized()
        ca = max(-1, min(1, (a*a+dist*dist-b*b)/(2*a*dist)))
        K = S + u*a*ca + perp*a*math.sqrt(1-ca*ca)
        A = S + u*dist
        bend = K - (S + u*(K-S).dot(u)); bend = bend if bend.length > 1e-4 else perp
        rest_pole = Vector((0, -1, 0))
        D[th] = _aim(BONES[sh][0]-BONES[th][0], rest_pole, K-S, bend); P[sh] = K
        D[sh] = _aim(BONES[ft][0]-BONES[sh][0], rest_pole, A-K, bend); P[ft] = A
        D[f"thigh_twist.{s}"] = D[th]; fk(f"thigh_twist.{s}")
        D[f"shin_twist.{s}"] = D[sh]; fk(f"shin_twist.{s}")
        D[ft] = yaw @ Q(g("fp"+s), x*4 - x*4, 0)
        fk(toe)
        D[toe] = D[ft] @ Q(-max(0, g("fp"+s))*.8, 0, 0)
    for n in ORDER:
        if n not in D or n not in P: fk(n)
    return D, P

# ------------------------------------------------------------------ interpolation
def _full(base, pose):
    out = dict(REST); out.update(base); out.update(pose); return out
def _cr(a, b, c, d, t):
    return .5*((2*b) + (c-a)*t + (2*a-5*b+4*c-d)*t*t + (3*b-a-3*c+d)*t*t*t)
def sample(keys, t, loop):
    """keys: [(time 0..1, pose)] fully resolved; Catmull-Rom through every channel."""
    n = len(keys)
    i = 0
    while i < n-1 and keys[i+1][0] <= t: i += 1
    t0 = keys[i][0]
    if i == n-1:
        if not loop: return keys[-1][1]
        t1, j = 1 + keys[0][0], 0
    else:
        t1, j = keys[i+1][0], i+1
    u = (t-t0)/max(1e-6, t1-t0)
    def at(k):
        if loop: return keys[k % n][1]
        return keys[max(0, min(n-1, k))][1]
    a, b, c, d = at(i-1), keys[i][1], keys[j][1], at((i+2) if i < n-1 else 1)
    out = {}
    for key in b:
        va, vb, vc, vd = (p.get(key, b[key]) for p in (a, b, c, d))
        if isinstance(vb, (tuple, list)):
            out[key] = tuple(vb[k] if abs(vb[k]-vc[k]) < 1e-9 else _cr(va[k], vb[k], vc[k], vd[k], u) for k in range(len(vb)))
        else:
            out[key] = vb if abs(vb-vc) < 1e-9 else _cr(va, vb, vc, vd, u)
    return out

# ------------------------------------------------------------------ the library
CLIPS = {}
def clip(name, category, frames, fn, loop=True, face="neutral", items=(), speed=0.0, upper=False, root=False):
    assert name not in CLIPS, name
    CLIPS[name] = dict(category=category, frames=frames, fn=fn, loop=loop, face=face, items=list(items),
                       speed=speed, upper=upper, root=root)

def keys(name, category, frames, poses, base=None, loop=True, **kw):
    """Keyframed clip. poses: [(t, pose)]; base applies to every key."""
    base = base or {}
    full = [(t, _full(base, p)) for t, p in poses]
    used = set(base)
    for _, p in poses: used |= set(p)
    def fn(t):
        s = sample(full, t, loop)
        return {k: v for k, v in s.items() if k in used}
    clip(name, category, frames, fn, loop, **kw)

TAU = 2*math.pi
def S(t, k=1, ph=0): return math.sin(TAU*(t*k+ph))

def gait(name, frames, category="locomotion", heading=0, stride=.22, lift=.09, bob=.022, lean=3, swing=.13,
         elbow=.0, width=.14, crouch=0.0, hands=None, sway=5, head=0, speed=None, face="neutral", limp=0.0,
         flight=0.0, extra=None, **kw):
    """Walk/run cycle. heading: degrees, 0 = forward, 90 = to the citizen's left, 180 = back."""
    dx, dy = math.sin(math.radians(heading)), math.cos(math.radians(heading))
    def fn(t):
        pose = {"p": (0, 0, -crouch + bob*(abs(S(t, 1, .25))*2-1) + flight*abs(S(t))),
                "pr": (lean*.35*dy, 0, -lean*.3*dx), "sp": (lean*.65*dy + .8*S(t, 2), sway*S(t), -lean*.5*dx),
                "hd": (head - lean*.6*dy, -sway*.8*S(t), 0)}
        for s, x, ph in (("L", 1, 0), ("R", -1, .5)):
            c = (t+ph) % 1
            amp = stride*(1-limp if s == "R" else 1)
            stance = .5 if flight == 0 else .38
            if c < stance:
                q = 1 - 2*c/stance; up = 0; pitch = 0 if q > -.6 else (-.6-q)*55
            else:
                u = (c-stance)/(1-stance)
                q = -1 + 2*(u*u*(3-2*u)); up = lift*math.sin(math.pi*u)*(1-limp if s == "R" else 1)
                pitch = 38*(1-u)**2 - 14*u*u
            ax, ay = q*amp*dx, q*amp*dy
            pose["f"+s] = (width + ax*x + (0.02 if dx*x < 0 else 0), ay, .11 + up + max(0, pitch)*.0009)
            pose["fp"+s] = pitch
            # arms swing against the legs
            sw = -q*swing
            pose["h"+s] = (.40 + abs(sw)*.06 + elbow*.1 + sway*.001, .02 + sw*dy + elbow*.55, .62 + elbow*.75 + abs(sw)*.20)
        if hands:
            for k, v in hands.items():
                pose[k] = (v[0], v[1] + .012*S(t, 2), v[2] + .012*S(t, 2, .25)) if k[0] == "h" else v
        if extra: pose.update(extra(t))
        return pose
    natural = (4*stride)/(frames/FPS) if speed is None else speed
    clip(name, category, frames, fn, True, face, speed=round(natural, 3), **kw)

def _locomotion():
    for n, h in (("walk_fwd",0),("walk_fwd_left",45),("walk_left",90),("walk_back_left",135),("walk_back",180),
                 ("walk_back_right",225),("walk_right",270),("walk_fwd_right",315)):
        gait(n, 28, heading=h, stride=.16 if h in (90,270) else .19)
    for n, h in (("jog_fwd",0),("jog_left",90),("jog_back",180),("jog_right",270)):
        gait(n, 22, heading=h, stride=.20, lift=.13, bob=.035, lean=8, swing=.17, elbow=.14, flight=.03)
    for n, h in (("run_fwd",0),("run_left",90),("run_back",180),("run_right",270)):
        gait(n, 18, heading=h, stride=.23, lift=.18, bob=.045, lean=15 if h == 0 else 8, swing=.21, elbow=.20, flight=.055, face="happy" if h == 0 else "neutral")
    gait("sprint", 14, stride=.29, lift=.23, bob=.05, lean=25, swing=.27, elbow=.22, flight=.08, sway=9)
    gait("sneak_walk", 40, stride=.16, lift=.13, bob=.015, lean=22, crouch=.09, width=.17,
         hands={"hL": (.34,.19,.74), "hR": (.34,.19,.74)}, head=-6)
    gait("crouch_walk", 32, stride=.13, lift=.06, lean=14, crouch=.16, width=.19, hands={"hL": (.30,.16,.66), "hR": (.30,.16,.66)})
    gait("walk_uphill", 30, stride=.17, lift=.15, lean=16, crouch=.03, swing=.18, elbow=.08)
    gait("walk_downhill", 30, stride=.16, lift=.06, lean=-9, crouch=.04, swing=.10, width=.16)
    gait("walk_tired", 42, stride=.13, lift=.04, lean=17, crouch=.03, swing=.05, head=16, face="tired")
    gait("walk_happy", 24, stride=.22, lift=.14, bob=.05, lean=1, swing=.24, sway=10, head=-6, face="happy")
    gait("walk_proud", 30, stride=.20, lift=.09, lean=-6, swing=.10, sway=8, head=-10, hands={"hR": (.30,-.14,.66)})
    gait("walk_sad", 44, stride=.11, lift=.03, lean=12, swing=.03, head=26, face="sad")
    gait("walk_elder", 40, stride=.11, lift=.04, lean=21, crouch=.035, swing=.04, head=-9, hands={"hR": (.30,.26,.66)})
    gait("walk_child_skip", 20, stride=.18, lift=.20, bob=.07, lean=2, swing=.24, flight=.09, face="excited")
    gait("walk_injured", 40, stride=.18, lift=.07, lean=14, limp=.6, sway=9, hands={"hR": (.20,.16,.66)}, face="sad")
    gait("patrol_walk", 34, "professions", stride=.18, lift=.11, lean=0, hands={"hR": (.36,.17,.72), "aR": (0,.05,1)}, items=("spear",))
    gait("carry_light_walk", 30, stride=.18, lean=3, hands={"hL": (.20,.29,.76), "hR": (.20,.29,.76)}, upper=False, items=("basket_hand",))
    gait("carry_heavy_walk", 38, stride=.12, lift=.04, lean=-7, crouch=.05, width=.19, hands={"hL": (.24,.28,.70), "hR": (.24,.28,.70)}, face="angry")
    gait("carry_shoulder_walk", 34, stride=.17, lean=5, hands={"hR": (.40,.02,1.06), "aR": (0,1,.3)}, items=("plank",))
    gait("carry_person_walk", 40, stride=.13, lift=.05, lean=12, crouch=.05, width=.18, hands={"hL": (.36,.22,.93), "hR": (.36,.22,.93)}, face="sad")
    gait("carry_basket_walk", 30, "farming", stride=.17, lean=4, hands={"hL": (.17,.30,.74), "hR": (.17,.30,.74)}, items=("basket_hand",))
    gait("torch_walk", 30, stride=.19, lean=3, hands={"hR": (.44,.20,.94), "aR": (0,.15,1)}, items=("torch",))
    gait("push_wheelbarrow", 36, "farming", stride=.16, lean=20, crouch=.04, hands={"hL": (.30,.31,.66), "hR": (.30,.31,.66)})

    def idle(name, frames, fn, **kw): clip(name, "locomotion", frames, fn, True, **kw)
    br = lambda t, k=1: {"p": (0,0,-.004+.004*S(t,k)), "sp": (-1.2*S(t,k),0,0), "hd": (1.0*S(t,k,-.1),0,0),
                         "hL": (.41+.004*S(t,k),.01,.60+.008*S(t,k)), "hR": (.41+.004*S(t,k),.01,.60+.008*S(t,k))}
    idle("idle", 90, lambda t: br(t, 2))
    idle("idle_look_around", 150, lambda t: {**br(t, 3), "hd": (3*S(t,2), 38*math.sin(TAU*t)**3, 4*S(t)), "sp": (0, 8*S(t), 0)})
    idle("idle_shift_weight", 120, lambda t: {**br(t, 2), "p": (.035*S(t), 0, -.012-.006*abs(S(t))), "pr": (0,0,-3.5*S(t)), "sp": (0,0,4.5*S(t)), "hd": (0,4*S(t),-3*S(t))})
    keys("idle_stretch", "locomotion", 120, [(0,{}), (.3,{"hL":(.56,-.02,1.20),"hR":(.56,-.02,1.20),"sp":(-12,0,0),"hd":(-16,0,0),"p":(0,0,.008)}),
         (.6,{"hL":(.60,-.04,1.14),"hR":(.60,-.04,1.14),"sp":(-14,0,6),"hd":(-14,0,0)}), (.85,{})], face="tired")
    keys("idle_scratch_head", "locomotion", 100, [(0,{}), (.22,{"hR":(.47,.08,1.15),"hd":(6,0,-12),"sp":(0,0,3)}), (.36,{"hR":(.45,.10,1.20),"hd":(8,3,-13)}),
         (.50,{"hR":(.48,.07,1.13),"hd":(6,0,-12)}), (.64,{"hR":(.45,.10,1.20),"hd":(8,-3,-13)}), (.85,{})], face="confused")
    idle("idle_arms_crossed", 110, lambda t: {**br(t, 2), "hL": (-.07,.25,.79+.008*S(t,2)), "hR": (-.02,.22,.74+.008*S(t,2)), "hd": (-3, 6*S(t), 0)})
    idle("idle_hands_hips", 110, lambda t: {**br(t, 2), "hL": (.25,.03,.68), "hR": (.25,.03,.68), "sp": (-4-1.2*S(t,2),0,0), "hd": (-4,10*S(t),0)}, face="happy")
    idle("idle_tap_foot", 90, lambda t: {**br(t, 2), "fR": (.17,.04,.11), "fpR": -16*max(0,S(t,6)), "hL": (.25,.03,.68), "hd": (4,0,6)})

    keys("turn_left_90", "locomotion", 24, [(0,{}),(.25,{"hd":(0,35,0),"sp":(0,16,0),"fL":(.16,.02,.17)}),(.6,{"yaw":68,"fL":(.14,0,.11),"fR":(.15,-.02,.17),"sp":(0,6,0)}),(1,{"yaw":90,"fR":(.14,0,.11)})], loop=False, root=True)
    keys("turn_right_90", "locomotion", 24, [(0,{}),(.25,{"hd":(0,-35,0),"sp":(0,-16,0),"fR":(.16,.02,.17)}),(.6,{"yaw":-68,"fR":(.14,0,.11),"fL":(.15,-.02,.17),"sp":(0,-6,0)}),(1,{"yaw":-90,"fL":(.14,0,.11)})], loop=False, root=True)
    keys("turn_180", "locomotion", 36, [(0,{}),(.2,{"hd":(0,50,0),"sp":(0,22,0),"p":(0,0,-.03)}),(.45,{"yaw":75,"fL":(.15,.04,.19),"p":(0,0,-.02)}),(.7,{"yaw":150,"fL":(.14,0,.11),"fR":(.16,-.03,.19)}),(1,{"yaw":180,"fR":(.14,0,.11)})], loop=False, root=True)
    keys("start_walk", "locomotion", 18, [(0,{}),(.3,{"sp":(9,0,0),"p":(0,.02,-.02),"hL":(.41,-.07,.63)}),(1,{"sp":(4,5,0),"fL":(.14,.21,.11),"fR":(.14,-.19,.11),"hR":(.41,.14,.64),"hL":(.41,-.10,.64),"p":(0,0,-.03)})], loop=False)
    keys("stop_walk", "locomotion", 20, [(0,{"sp":(4,5,0),"fL":(.14,.21,.11),"fR":(.14,-.19,.11),"p":(0,0,-.03)}),(.45,{"sp":(-6,0,0),"fL":(.14,.06,.11),"fR":(.14,-.03,.17),"hL":(.43,.10,.68),"hR":(.43,.10,.68)}),(1,{})], loop=False)

    crouch = {"p": (0,-.03,-.22), "pr": (16,0,0), "sp": (16,0,0), "hd": (-24,0,0), "hL": (.31,.24,.66), "hR": (.31,.24,.66), "fL": (.18,.03,.11), "fR": (.18,-.05,.11)}
    keys("crouch_idle", "locomotion", 70, [(0,crouch),(.5,{**crouch,"p":(0,-.03,-.21),"hd":(-22,14,0)})])
    keys("sneak_idle", "locomotion", 80, [(0,{**crouch,"p":(0,-.02,-.13),"hd":(-14,-32,0)}),(.5,{**crouch,"p":(0,-.02,-.135),"hd":(-14,32,0)})])
    crawl = {"p": (0,.02,-.27), "pr": (68,0,0), "sp": (14,0,0), "hd": (-62,0,0), "fL": (.17,-.36,.07), "fR": (.17,-.36,.07), "fpL": 70, "fpR": 70,
             "hL": (.27,.19,.66), "hR": (.27,.19,.66)}
    def crawl_fn(move):
        def fn(t):
            p = dict(crawl)
            if move:
                p["hL"] = (.27, .19+.07*S(t), .66+.0); p["hR"] = (.27, .19-.07*S(t), .66)
                p["fL"] = (.17,-.36-.07*S(t),.07+.05*max(0,-S(t,1,.25))); p["fR"] = (.17,-.36+.07*S(t),.07+.05*max(0,S(t,1,.25)))
                p["sp"] = (14, 5*S(t), 0)
            else:
                p["sp"] = (14+1.5*S(t),0,0); p["hd"] = (-62, 22*S(t), 0)
            return p
        return fn
    clip("crawl_fwd", "locomotion", 40, crawl_fn(True), speed=.25)
    clip("crawl_idle", "locomotion", 80, crawl_fn(False))

    air = {"fL": (.14,.05,.27), "fR": (.15,-.06,.21), "fpL": 20, "fpR": 30}
    low = {"p": (0,-.02,-.14), "sp": (18,0,0), "hL": (.42,-.17,.64), "hR": (.42,-.17,.64), "hd": (-8,0,0)}
    up = {"hL": (.55,.10,1.10), "hR": (.55,.10,1.10), "sp": (-7,0,0), "hd": (-9,0,0)}
    keys("jump_start", "locomotion", 12, [(0,{}),(.6,low),(1,{**up,"root":(0,0,.10),"fpL":35,"fpR":35,"fL":(.14,0,.20),"fR":(.14,0,.20)})], loop=False)
    keys("falling", "locomotion", 24, [(0,{**air,**up,"hL":(.62,.02,1.02),"hR":(.62,.02,.90)}),(.5,{**air,**up,"hL":(.62,.02,.90),"hR":(.62,.02,1.02)})], face="surprised")
    keys("jump_land", "locomotion", 18, [(0,{**up,"root":(0,0,.08),"fL":(.14,0,.18),"fR":(.14,0,.18)}),(.3,{**low,"p":(0,-.02,-.17),"hL":(.50,.12,.66),"hR":(.50,.12,.66)}),(1,{})], loop=False)
    keys("land_hard", "locomotion", 45, [(0,{**air,**up,"root":(0,0,.16)}),(.2,{"p":(0,-.02,-.24),"sp":(38,0,0),"hd":(-20,0,0),"hL":(.30,.28,.52),"hR":(.46,-.08,.72),"fL":(.19,.09,.11),"fR":(.19,-.09,.11)}),(.6,{"p":(0,0,-.20),"sp":(26,0,0)}),(1,{})], loop=False, face="angry")
    keys("jump_full", "locomotion", 36, [(0,{}),(.2,low),(.38,{**up,"root":(0,.0,.16),"fL":(.14,0,.27),"fR":(.14,0,.27),"fpL":35,"fpR":35}),
         (.52,{**up,**air,"root":(0,0,.36),"fL":(.14,.05,.63),"fR":(.15,-.06,.57)}),(.72,{**up,"root":(0,0,.07),"fL":(.14,0,.18),"fR":(.14,0,.18)}),(.83,low),(1,{})], loop=False, face="happy", root=True)
    keys("hop_forward", "locomotion", 30, [(0,{}),(.2,low),(.5,{**up,**air,"root":(0,.20,.22),"fL":(.14,.05,.45),"fR":(.15,-.06,.40)}),(.8,{**low,"root":(0,.42,0)}),(1,{"root":(0,.45,0)})], loop=False, root=True)

    climb = lambda a: {"hL": (.42,.22,1.10 if a else .84), "hR": (.42,.22,.84 if a else 1.10), "fL": (.16,.12,.14 if a else .32), "fR": (.16,.12,.32 if a else .14),
                       "sp": (4,6 if a else -6,0), "hd": (-22,0,0), "gL": 1.0, "gR": 1.0}
    keys("climb_up", "locomotion", 34, [(0,climb(True)),(.25,{**climb(True),"hR":(.45,.14,1.0),"fL":(.16,.10,.24),"p":(0,0,.03)}),(.5,climb(False)),(.75,{**climb(False),"hL":(.45,.14,1.0),"fR":(.16,.10,.24),"p":(0,0,.03)})])
    keys("climb_down", "locomotion", 40, [(0,{**climb(False),"hd":(26,20,0)}),(.5,{**climb(True),"hd":(26,-20,0)})])
    prone = {"p": (0,0,.02), "pr": (72,0,0), "hd": (-66,0,0), "fpL": 75, "fpR": 75}
    def swim(t):
        a = TAU*t
        return {**prone, "p": (0,0,.02+.015*S(t,2)), "sp": (2, 9*math.sin(a), 0),
                "hL": (.44+.08*math.sin(a), .06+.0, .93+.34*math.cos(a)), "hR": (.44-.08*math.sin(a), .06, .93-.34*math.cos(a)),
                "fL": (.14,-.36,.34+.09*S(t,3)), "fR": (.14,-.36,.34-.09*S(t,3))}
    clip("swim_fwd", "locomotion", 36, swim, speed=.4)
    clip("tread_water", "locomotion", 45, lambda t: {"p": (0,0,.03*S(t)), "sp": (6,0,0), "hd": (-6,0,0),
         "hL": (.48+.09*math.cos(TAU*t), .20+.09*math.sin(TAU*t), .80), "hR": (.48+.09*math.cos(TAU*t), .20+.09*math.sin(TAU*t), .80),
         "fL": (.16,.09*S(t),.19+.06*S(t,1,.25)), "fR": (.16,-.09*S(t),.19-.06*S(t,1,.25))})

SIT = {"p": (0,-.12,-.215), "fL": (.17,.22,.11), "fR": (.17,.22,.11), "sp": (-4,0,0), "hL": (.28,.20,.62), "hR": (.28,.20,.62)}
KNEEL = {"p": (0,0,-.20), "fL": (.17,.17,.11), "fR": (.15,-.20,.10), "fpR": 62, "sp": (10,0,0)}

def _daily():
    d = "daily_life"
    keys("sit_down", d, 30, [(0,{}),(.45,{"p":(0,-.08,-.10),"sp":(24,0,0),"hL":(.34,.20,.72),"hR":(.34,.20,.72),"fL":(.17,.18,.11),"fR":(.17,.18,.11)}),(1,SIT)], loop=False)
    keys("sit_idle", d, 90, [(0,SIT),(.5,{**SIT,"sp":(-2,0,0),"hd":(3,12,0),"fpR":-10})])
    keys("stand_up", d, 30, [(0,SIT),(.45,{"p":(0,-.04,-.11),"sp":(32,0,0),"hL":(.34,.20,.66),"hR":(.34,.20,.66),"fL":(.17,.14,.11),"fR":(.17,.14,.11)}),(1,{})], loop=False)
    lie = {"pr": (-86,0,0), "p": (0,0,-.29), "fL": (.15,.38,.19), "fR": (.17,.38,.19), "fpL": -70, "fpR": -70, "hd": (10,0,0), "hL": (.36,.06,.62), "hR": (.20,.20,.72)}
    keys("sleep", d, 150, [(0,lie),(.5,{**lie,"sp":(3,0,0),"hd":(13,7,0),"hR":(.20,.21,.73)})], face="sleeping")
    keys("wake_up", d, 90, [(0,lie),(.25,{**lie,"hd":(20,0,0),"hR":(.48,.18,.98)}),(.5,{"p":(0,-.10,-.27),"pr":(-20,0,0),"sp":(16,0,0),"fL":(.17,.32,.11),"fR":(.17,.32,.11),"hL":(.56,0,1.10),"hR":(.56,0,1.10),"hd":(-14,0,0)}),(.75,SIT),(1,{})], loop=False, face="tired")
    mouth_hand = {"hR": (.05,.37,1.02), "gR": .9}
    keys("eat", d, 60, [(0,{"hR":(.24,.28,.74),"hL":(.24,.28,.74)}),(.3,{**mouth_hand,"hd":(16,0,0),"sp":(5,0,0),"jaw":10}),(.45,{**mouth_hand,"hd":(20,0,0),"jaw":0}),(.6,{"hR":(.24,.28,.76),"hd":(3,0,0),"jaw":9}),(.75,{"jaw":0,"hR":(.24,.28,.75)}),(.88,{"jaw":8,"hR":(.24,.28,.74)})], base={"hL":(.24,.28,.74)}, items=("bread",), face="happy", upper=True)
    keys("drink", d, 75, [(0,{"hR":(.28,.25,.74),"aR":(0,0,1)}),(.3,{"hR":(.10,.37,1.03),"aR":(.1,-.3,1),"hd":(4,0,0)}),(.55,{"hR":(.09,.34,1.07),"aR":(.1,-1,.25),"hd":(-22,0,0),"sp":(-8,0,0)}),(.75,{"hR":(.24,.30,.80),"aR":(0,0,1),"hd":(0,0,0),"jaw":8}),(.9,{"hR":(.28,.25,.74),"aR":(0,0,1)})], items=("mug",), upper=True)
    keys("talk_calm", d, 90, [(0,{"hR":(.32,.22,.74)}),(.25,{"hR":(.36,.28,.83),"hd":(4,8,0),"jaw":9}),(.4,{"jaw":0,"hR":(.33,.25,.78)}),(.6,{"hR":(.40,.22,.82),"hd":(-3,-6,4),"jaw":8}),(.8,{"jaw":0,"hR":(.30,.20,.72),"hd":(5,0,0)})], face="happy", upper=True)
    keys("talk_excited", d, 60, [(0,{"hL":(.46,.20,.90),"hR":(.46,.20,.80),"sp":(5,6,0),"jaw":10}),(.2,{"hL":(.54,.14,1.06),"hR":(.50,.22,.96),"hd":(-6,6,0),"p":(0,0,-.012),"jaw":2}),(.45,{"hL":(.34,.32,.84),"hR":(.34,.32,.90),"sp":(8,-6,0),"jaw":12}),(.7,{"hL":(.50,.16,.86),"hR":(.56,.12,1.08),"hd":(-4,-8,0),"jaw":3})], face="excited", upper=True)
    keys("talk_explain", d, 96, [(0,{"hL":(.28,.30,.80),"hR":(.28,.30,.80)}),(.25,{"hL":(.46,.24,.82),"hR":(.46,.24,.82),"hd":(3,0,6),"jaw":8}),(.5,{"hR":(.14,.37,.92),"hL":(.28,.28,.76),"hd":(6,10,0),"jaw":0}),(.75,{"hR":(.42,.28,.90),"hL":(.30,.26,.76),"hd":(-3,-8,0),"jaw":9})], upper=True)
    keys("listen_nod", d, 100, [(0,{"hd":(0,0,9)}),(.2,{"hd":(12,0,9)}),(.3,{"hd":(-1,0,9)}),(.4,{"hd":(9,0,9)}),(.55,{"hd":(0,0,7),"sp":(4,0,0)}),(.8,{"hd":(2,6,10),"sp":(4,0,0)})], base={"hL":(.17,.23,.70),"hR":(.17,.23,.70)})
    read = {"hL": (.17,.34,.84), "hR": (.17,.34,.84), "aR": (.05,.35,1), "hd": (17,0,0), "sp": (4,0,0)}
    keys("read", d, 120, [(0,read),(.35,{**read,"hd":(19,7,0)}),(.6,{**read,"hd":(17,-7,0)}),(.8,{**read,"hR":(.06,.37,.90),"hd":(18,-3,0)}),(.9,read)], items=("book",), upper=True)
    write = {"hL": (.16,.33,.72), "hd": (22,0,0), "sp": (13,0,0), "aR": (.25,-.2,1)}
    keys("write", d, 45, [(t,{**write,"hR":h}) for t,h in ((0,(.12,.34,.75)),(.15,(.08,.35,.77)),(.3,(.06,.34,.74)),(.45,(.03,.36,.76)),(.65,(.0,.35,.73)),(.85,(.17,.33,.76)))], items=("quill","scroll"), upper=True)
    sweep = lambda x, turn: {"hR": (.30-x*1.0,.27,.66), "hL": (-.02+x*1.0,.30,.82), "aR": (-x*1.6,-.45,1), "sp": (19,turn,0), "hd": (8,-turn*.5,0), "p": (-x*.2,0,-.035), "fL": (.18,.07,.11), "fR": (.18,-.07,.11)}
    keys("sweep", d, 44, [(0,sweep(.14,-22)),(.25,sweep(.02,0)),(.5,sweep(-.12,22)),(.75,{**sweep(.0,0),"hR":(.30,.27,.70)})], items=("broom",))
    keys("scrub", d, 26, [(0,{**KNEEL,"sp":(34,8,0),"hR":(.16,.36,.60),"hL":(.30,.20,.56),"hd":(-6,0,0)}),(.5,{**KNEEL,"sp":(40,-8,0),"hR":(.32,.30,.58),"hL":(.30,.20,.56),"hd":(-6,0,0)})])
    keys("shop_browse", d, 120, [(0,{"hd":(16,22,0),"sp":(9,9,0),"hR":(.28,.27,.78)}),(.3,{"hd":(18,6,0),"sp":(12,0,0),"hR":(.12,.37,.78)}),(.55,{"hd":(16,-22,0),"sp":(9,-9,0),"hR":(.07,.34,1.0)}),(.8,{"hd":(6,0,8),"sp":(2,0,0),"hR":(.06,.34,1.02),"hL":(.20,.28,.72)})], face="thinking")
    keys("trade_offer", d, 60, [(0,{}),(.3,{"hL":(.20,.37,.82),"hR":(.30,.22,.72),"sp":(9,6,0),"hd":(-2,0,0)}),(.65,{"hL":(.22,.38,.85),"hR":(.44,.24,.86),"sp":(11,6,0),"hd":(6,0,7),"jaw":7}),(.85,{"hL":(.22,.36,.82),"sp":(8,0,0),"jaw":0})], loop=False, face="happy", items=("coin_pouch",), upper=True)
    keys("trade_receive", d, 54, [(0,{}),(.3,{"hL":(.14,.37,.80),"hR":(.14,.37,.80),"sp":(11,0,0),"hd":(10,0,0)}),(.55,{"hL":(.12,.28,.82),"hR":(.12,.28,.82),"hd":(16,0,0)}),(.75,{"hR":(.30,.14,.64),"hL":(.12,.28,.80),"hd":(-6,0,0),"sp":(-3,0,0)})], loop=False, face="happy", upper=True)
    keys("open_door", d, 48, [(0,{}),(.25,{"hR":(.22,.38,.82),"sp":(8,8,0)}),(.45,{"hR":(.30,.36,.82),"sp":(6,0,0),"gR":1}),(.75,{"hR":(.46,.06,.80),"sp":(-4,-18,0),"p":(0,-.05,0),"fR":(.16,-.13,.11),"gR":1}),(1,{})], loop=False, upper=False)
    keys("pick_up", d, 42, [(0,{}),(.4,{"p":(0,-.10,-.24),"pr":(30,0,0),"sp":(48,0,0),"hd":(-24,0,0),"hL":(.20,.34,.62),"hR":(.20,.34,.62),"fL":(.18,.06,.11),"fR":(.18,-.04,.11),"gL":0,"gR":0}),(.55,{"p":(0,-.10,-.24),"pr":(30,0,0),"sp":(48,0,0),"hd":(-24,0,0),"hL":(.16,.34,.62),"hR":(.16,.34,.62),"fL":(.18,.06,.11),"fR":(.18,-.04,.11),"gL":1,"gR":1}),(1,{"hL":(.18,.30,.76),"hR":(.18,.30,.76),"gL":1,"gR":1})], loop=False)
    keys("put_down", d, 42, [(0,{"hL":(.18,.30,.76),"hR":(.18,.30,.76)}),(.5,{"p":(0,-.10,-.24),"pr":(30,0,0),"sp":(48,0,0),"hd":(-22,0,0),"hL":(.18,.34,.62),"hR":(.18,.34,.62),"fL":(.18,.06,.11),"fR":(.18,-.04,.11)}),(.65,{"p":(0,-.10,-.23),"pr":(30,0,0),"sp":(46,0,0),"hL":(.28,.32,.64),"hR":(.28,.32,.64),"fL":(.18,.06,.11),"fR":(.18,-.04,.11)}),(1,{})], loop=False)
    pet = {**KNEEL, "sp": (18,0,0), "hd": (8,0,0), "hL": (.24,.20,.62)}
    keys("pet_animal", d, 45, [(0,{**pet,"hR":(.16,.38,.76)}),(.35,{**pet,"hR":(.14,.34,.66),"hd":(12,0,9)}),(.6,{**pet,"hR":(.16,.38,.76)}),(.8,{**pet,"hR":(.14,.34,.68),"hd":(10,0,6)})], face="happy")
    def jig(t):
        k = S(t,2); l = max(0,S(t,4)); r = max(0,-S(t,4))
        return {"p": (.04*k,0,-.02+.04*abs(S(t,4))), "sp": (0,10*k,-7*k), "hd": (0,-8*k,10*k),
                "hL": (.50,.10,.96+.12*k), "hR": (.50,.10,.96-.12*k), "fL": (.14+.07*l,.10*l,.11+.15*l), "fR": (.14+.07*r,.10*r,.11+.15*r)}
    clip("dance_jig", d, 48, jig, True, "laughing")
    clip("dance_spin", d, 60, lambda t: {"yaw": 360*t, "p": (0,0,.03*abs(S(t,3))-.01), "hd": (-6,0,8*S(t,2)),
         "hL": (.56,.04,.98+.08*S(t,2)), "hR": (.30,.10,.70), "fL": (.14,.02,.11+.12*max(0,S(t,3))), "fR": (.14,-.02,.11+.12*max(0,-S(t,3))), "sp": (-4,0,6*S(t))}, True, "happy")
    keys("celebrate_jump", d, 36, [(0,{"p":(0,0,-.10),"hL":(.34,.20,.76),"hR":(.34,.20,.76),"sp":(12,0,0)}),(.35,{"root":(0,0,.26),"hL":(.55,.06,1.20),"hR":(.55,.06,1.20),"fL":(.20,-.08,.45),"fR":(.20,-.08,.45),"fpL":30,"fpR":30,"sp":(-9,0,0),"hd":(-12,0,0)}),(.7,{"p":(0,0,-.08),"hL":(.54,.08,1.10),"hR":(.54,.08,1.10)})], face="excited")
    keys("rest_lean", d, 120, [(0,{"pr":(-6,0,0),"sp":(-6,0,0),"p":(0,-.05,-.02),"fL":(.13,.10,.11),"fR":(-.02,.13,.12),"fpR":22,"hL":(-.04,.23,.77),"hR":(-.0,.22,.73),"hd":(6,8,0)}),(.5,{"pr":(-6,0,0),"sp":(-4,0,0),"p":(0,-.05,-.025),"fL":(.13,.10,.11),"fR":(-.02,.13,.12),"fpR":22,"hL":(-.04,.23,.78),"hR":(-.0,.22,.74),"hd":(11,-6,4)})], face="tired")
    keys("nod_yes", d, 36, [(0,{}),(.2,{"hd":(17,0,0)}),(.4,{"hd":(-5,0,0)}),(.6,{"hd":(15,0,0)}),(.85,{})], loop=False, face="happy", upper=True)
    keys("shake_no", d, 42, [(0,{}),(.2,{"hd":(2,26,0)}),(.4,{"hd":(2,-26,0)}),(.6,{"hd":(2,20,0)}),(.8,{"hd":(2,-12,0)})], loop=False, face="sad", upper=True)
    keys("bow_greet", d, 54, [(0,{}),(.3,{"sp":(34,0,0),"pr":(8,0,0),"hd":(10,0,0),"hR":(.0,.24,.80),"hL":(.46,-.12,.66)}),(.65,{"sp":(36,0,0),"pr":(8,0,0),"hd":(12,0,0),"hR":(.0,.24,.80),"hL":(.46,-.12,.66)}),(1,{})], loop=False, face="happy")
    keys("point", d, 50, [(0,{}),(.25,{"hR":(.22,.38,.93),"sp":(3,6,0),"hd":(-2,-6,0),"gR":1}),(.75,{"hR":(.23,.38,.95),"sp":(3,6,0),"hd":(-2,-6,0),"gR":1}),(1,{})], loop=False, upper=True)
    wave = {"sp": (0,0,-4), "hd": (0,0,-9)}
    keys("wave", d, 40, [(0,{**wave,"hR":(.54,.12,1.04)}),(.25,{**wave,"hR":(.62,.10,.98)}),(.5,{**wave,"hR":(.52,.12,1.08)}),(.75,{**wave,"hR":(.63,.10,.96)})], face="waving", upper=True)
    keys("shrug", d, 45, [(0,{}),(.3,{"hL":(.46,.20,.84),"hR":(.46,.20,.84),"hd":(0,0,13),"p":(0,0,-.008)}),(.65,{"hL":(.48,.20,.86),"hR":(.48,.20,.86),"hd":(0,0,13)}),(1,{})], loop=False, face="confused", upper=True)
    keys("clap", d, 18, [(0,{"hL":(.17,.33,.90),"hR":(.17,.33,.90),"hd":(2,0,3)}),(.5,{"hL":(.0,.36,.90),"hR":(.0,.36,.90),"hd":(5,0,3)})], face="happy", upper=True)
    keys("beckon", d, 40, [(0,{"hR":(.30,.36,.92),"gR":0}),(.35,{"hR":(.22,.20,.95),"gR":1,"hd":(6,0,8)}),(.6,{"hR":(.30,.36,.92),"gR":0}),(.8,{"hR":(.24,.22,.95),"gR":1})], face="happy", upper=True)

def _farming():
    f = "farming"
    wide = {"fL": (.19,.11,.11), "fR": (.19,-.11,.11)}
    def strike(name, cat, frames, up, mid, down, base, items, face="neutral", **kw):
        keys(name, cat, frames, [(0,mid),(.34,up),(.44,up),(.56,down),(.68,down),(.84,mid)], base={**wide, **base}, items=items, face=face, **kw)
    strike("till_hoe", f, 42, {"hR":(.26,.20,1.02),"hL":(.0,.30,.98),"aR":(0,-.5,1),"sp":(-6,0,0),"hd":(4,0,0)},
           {"hR":(.26,.28,.80),"hL":(.02,.32,.82),"aR":(0,.5,1),"sp":(10,0,0)},
           {"hR":(.24,.32,.66),"hL":(.02,.32,.72),"aR":(0,1,-.2),"sp":(30,0,0),"p":(0,0,-.06),"hd":(-6,0,0)}, {}, ("hoe",))
    strike("dig_shovel", f, 54, {"hR":(.42,.10,.93),"hL":(.0,.33,.94),"aR":(.5,-.3,.8),"sp":(2,-28,0)},
           {"hR":(.28,.24,.82),"hL":(.03,.32,.74),"aR":(0,-.3,1),"sp":(16,0,0)},
           {"hR":(.24,.28,.70),"hL":(.04,.32,.60),"aR":(0,-.2,1),"sp":(34,8,0),"p":(0,0,-.09),"fpL":-8}, {}, ("shovel",))
    keys("plant_seeds", f, 60, [(0,{"hR":(.10,.30,.78)}),(.3,{"hR":(.12,.36,.60),"sp":(42,0,0),"p":(0,-.06,-.24),"gR":0}),(.5,{"hR":(.16,.36,.57),"sp":(42,0,0),"p":(0,-.06,-.24),"gR":1}),(.75,{"hR":(.08,.30,.76),"gR":.8})],
         base={**KNEEL,"hL":(.24,.24,.70),"hd":(2,0,0)}, items=("herbs",))
    keys("water_crops", f, 75, [(0,{"hR":(.30,.28,.78),"sp":(8,-14,0)}),(.3,{"hR":(.30,.36,.78),"aR":(0,.65,.75),"sp":(16,-14,0),"hd":(12,-8,0)}),(.6,{"hR":(.28,.36,.80),"aR":(0,.75,.65),"sp":(18,16,0),"hd":(12,8,0)}),(.85,{"hR":(.32,.24,.76),"sp":(8,8,0)})], base={"aR":(0,0,1),"hL":(.34,.10,.68)}, items=("watering_can",))
    strike("harvest_scythe", f, 40, {"hR":(.48,.08,.84),"hL":(.04,.33,.80),"aR":(.9,-.2,.45),"sp":(14,-32,0),"hd":(4,16,0)},
           {"hR":(.28,.30,.74),"hL":(-.05,.33,.74),"aR":(.2,.7,.5),"sp":(22,0,0)},
           {"hR":(-.04,.34,.70),"hL":(-.12,.24,.76),"aR":(-.8,.5,.15),"sp":(22,34,0),"hd":(6,-14,0)}, {"p":(0,0,-.05)}, ("scythe",))
    keys("harvest_pick", f, 50, [(0,{"hR":(.14,.38,.70),"sp":(30,6,0),"gR":0}),(.3,{"hR":(.14,.38,.66),"sp":(34,6,0),"gR":1}),(.55,{"hR":(.36,.26,.90),"sp":(12,-10,0),"gR":1,"hd":(0,0,6)}),(.8,{"hR":(.02,.26,.72),"sp":(18,8,0),"gR":0})],
         base={"p":(0,-.04,-.10),"hL":(.22,.28,.68),"aL":(0,0,1),"hd":(6,0,0),**wide}, items=("basket_hand",), face="happy")
    keys("pull_weeds", f, 48, [(0,{"hR":(.10,.36,.60),"hL":(.10,.36,.60),"sp":(46,0,0),"gL":0,"gR":0}),(.3,{"hR":(.08,.36,.60),"hL":(.08,.36,.60),"sp":(48,0,0),"gL":1,"gR":1}),(.5,{"hR":(.12,.24,.84),"hL":(.12,.24,.84),"sp":(10,0,0),"gL":1,"gR":1,"p":(0,-.10,-.20),"hd":(-4,0,0)}),(.75,{"hR":(.46,.10,.72),"hL":(.20,.24,.70),"sp":(20,-20,0),"gR":0})],
         base={"p":(0,-.06,-.23),"fL":(.20,.05,.11),"fR":(.20,-.05,.11),"pr":(14,0,0)}, face="angry")
    keys("feed_animals", f, 56, [(0,{"hR":(.08,.30,.74),"sp":(8,10,0)}),(.3,{"hR":(.46,-.04,.76),"sp":(6,-24,0),"gR":1}),(.55,{"hR":(.44,.34,.92),"sp":(8,22,0),"gR":0,"hd":(8,-8,0)}),(.8,{"hR":(.26,.34,.74),"sp":(10,8,0),"gR":0})],
         base={"hL":(.14,.30,.72),"aL":(0,0,1),"hd":(10,0,0),**wide}, items=("bucket",), face="happy")
    milk = {**SIT, "p": (0,-.10,-.20), "sp": (24,0,0), "hd": (6,0,0)}
    keys("milk_cow", f, 28, [(0,{**milk,"hL":(.12,.37,.74),"hR":(.12,.37,.60),"gL":1,"gR":0}),(.5,{**milk,"hL":(.12,.37,.60),"hR":(.12,.37,.74),"gL":0,"gR":1,"hd":(8,3,3)})], items=("bucket",))
    keys("collect_eggs", f, 72, [(0,{"hR":(.20,.32,.76),"sp":(12,0,0)}),(.25,{"hR":(.14,.38,.62),"sp":(40,10,0),"p":(0,-.08,-.20),"gR":0}),(.45,{"hR":(.14,.38,.62),"sp":(40,10,0),"p":(0,-.08,-.20),"gR":1}),(.65,{"hR":(.02,.33,.82),"sp":(8,0,0),"hd":(18,6,0),"gR":1}),(.85,{"hR":(.02,.28,.72),"sp":(14,8,0),"gR":0})],
         base={"hL":(.20,.28,.72),"aL":(0,0,1),"hd":(8,0,0),"fL":(.18,.06,.11),"fR":(.18,-.06,.11)}, items=("basket_hand",))
    keys("cut_grass", f, 34, [(0,{"hR":(.46,.20,.62),"aR":(.8,.5,-.1),"sp":(36,-22,0)}),(.45,{"hR":(.02,.36,.60),"aR":(-.6,.7,-.1),"sp":(36,24,0)}),(.7,{"hR":(.20,.34,.70),"sp":(32,4,0)})],
         base={**KNEEL,"hL":(.28,.22,.62),"hd":(-6,0,0)}, items=("scythe",))
    strike("pitch_hay", f, 46, {"hR":(.34,.18,1.06),"hL":(.0,.34,1.02),"aR":(.3,-.55,.85),"sp":(-10,-22,0),"hd":(-8,8,0)},
           {"hR":(.28,.26,.82),"hL":(.02,.32,.80),"aR":(0,.3,1),"sp":(12,0,0)},
           {"hR":(.24,.30,.66),"hL":(.02,.33,.64),"aR":(0,1,.05),"sp":(34,10,0),"p":(0,0,-.08)}, {}, ("pitchfork",), face="happy")

def _professions():
    f = "professions"
    wide = {"fL": (.19,.11,.11), "fR": (.19,-.11,.11)}
    def swing(name, frames, up, mid, down, items, base=None, face="neutral", **kw):
        keys(name, f, frames, [(0,mid),(.36,up),(.46,up),(.57,down),(.66,down),(.82,mid)], base={**wide, **(base or {})}, items=items, face=face, **kw)
    swing("mine_overhead", 40, {"hR":(.34,.0,1.18),"hL":(.04,.24,1.08),"aR":(0,-.9,.45),"sp":(-14,-10,0),"hd":(-4,6,0)},
          {"hR":(.30,.26,.86),"hL":(.02,.32,.84),"aR":(0,.1,1),"sp":(6,0,0)},
          {"hR":(.20,.34,.68),"hL":(-.02,.32,.72),"aR":(0,1,-.15),"sp":(34,8,0),"p":(0,0,-.07),"hd":(-10,-4,0)}, ("pickaxe",), face="angry")
    swing("mine_low", 34, {"hR":(.46,.02,.92),"hL":(.06,.30,.86),"aR":(.4,-.8,.4),"sp":(20,-28,0)},
          {"hR":(.28,.28,.72),"hL":(.04,.32,.72),"aR":(0,.4,1),"sp":(30,0,0)},
          {"hR":(.14,.36,.62),"hL":(-.04,.32,.66),"aR":(-.2,1,-.35),"sp":(38,20,0),"hd":(-12,-10,0)}, ("pickaxe",), base={**KNEEL})
    swing("chop_tree", 44, {"hR":(.52,-.06,.96),"hL":(.0,.28,.96),"aR":(.6,-.8,.2),"sp":(0,-40,0),"hd":(0,30,0)},
          {"hR":(.34,.24,.84),"hL":(.0,.32,.84),"aR":(.4,0,1),"sp":(4,-6,0)},
          {"hR":(.02,.37,.82),"hL":(-.12,.28,.82),"aR":(-.7,.7,.05),"sp":(10,32,0),"hd":(4,-18,0)}, ("axe",), face="angry")
    swing("split_log", 46, {"hR":(.28,.02,1.22),"hL":(.0,.22,1.14),"aR":(0,-.8,.6),"sp":(-16,0,0),"p":(0,0,.01)},
          {"hR":(.26,.28,.86),"hL":(.0,.32,.86),"aR":(0,.2,1),"sp":(4,0,0)},
          {"hR":(.18,.35,.66),"hL":(-.02,.33,.70),"aR":(0,1,-.1),"sp":(38,0,0),"p":(0,-.03,-.11),"hd":(-12,0,0)}, ("axe",), face="angry")
    keys("saw_wood", f, 24, [(0,{"hR":(.30,.10,.78),"sp":(24,-14,0)}),(.5,{"hR":(.22,.37,.72),"sp":(30,10,0),"hd":(4,-6,0)})],
         base={**wide,"hL":(.22,.34,.68),"aR":(0,.9,-.3),"hd":(6,0,0)}, items=("saw",))
    bench = {"hL": (.14,.35,.74), "sp": (16,0,0), "hd": (10,0,0), **wide}
    keys("hammer_bench", f, 22, [(0,{"hR":(.36,.20,.98),"aR":(0,-.1,1)}),(.42,{"hR":(.14,.36,.76),"aR":(0,1,.15),"sp":(20,4,0),"hd":(13,0,0)}),(.6,{"hR":(.18,.34,.82),"aR":(0,.85,.45)})], base=bench, items=("hammer",))
    swing("forge_hammer", 36, {"hR":(.46,.04,1.12),"aR":(.1,-.8,.6),"sp":(-4,-16,0)},
          {"hR":(.34,.26,.88),"aR":(0,.2,1),"sp":(10,0,0)},
          {"hR":(.12,.36,.74),"aR":(0,1,-.05),"sp":(24,14,0),"hd":(14,-8,0),"p":(0,0,-.03)}, ("sledge",), base={"hL":(.14,.36,.72),"hd":(8,0,0),"gL":1})
    keys("forge_bellows", f, 44, [(0,{"hL":(.12,.30,.98),"hR":(.12,.30,.98),"sp":(-4,0,0),"p":(0,0,0),"gL":1,"gR":1}),(.5,{"hL":(.12,.36,.66),"hR":(.12,.36,.66),"sp":(30,0,0),"p":(0,-.03,-.09),"hd":(-8,0,0),"gL":1,"gR":1})], base=wide, face="tired")
    keys("cook_stir", f, 32, [(t/4,{"hR":(.12+.09*math.cos(TAU*t/4),.34+.04*math.sin(TAU*t/4),.82),"aR":(.22*math.cos(TAU*t/4),.22*math.sin(TAU*t/4),1),"sp":(9,4*math.cos(TAU*t/4),0)}) for t in range(4)],
         base={"hL":(.28,.28,.72),"hd":(14,0,0)}, items=("ladle",), face="happy")
    keys("cook_flip", f, 40, [(0,{"hR":(.20,.34,.76),"aR":(0,0,1)}),(.3,{"hR":(.20,.36,.68),"aR":(0,.2,1),"sp":(10,0,0)}),(.45,{"hR":(.20,.33,.94),"aR":(0,-.45,1),"sp":(-4,0,0),"hd":(-10,0,0)}),(.65,{"hR":(.20,.36,.78),"aR":(0,0,1),"hd":(8,0,0)})],
         base={"hL":(.34,.10,.68),"hd":(10,0,0)}, items=("pan",), face="happy")
    keys("fish_cast", f, 60, [(0,{"hR":(.30,.28,.80),"aR":(0,.2,1)}),(.3,{"hR":(.46,-.08,1.10),"aR":(.1,-.9,.4),"sp":(-12,-22,0),"hL":(.10,.32,.86)}),(.48,{"hR":(.30,.34,.96),"aR":(0,.8,.55),"sp":(14,10,0),"hd":(-4,0,0)}),(.7,{"hR":(.28,.34,.80),"aR":(0,.55,.8),"sp":(6,0,0)})],
         base={"hL":(.04,.33,.76),**wide}, loop=False, items=("fishing_rod",))
    keys("fish_wait", f, 110, [(0,{"hR":(.26,.30,.78),"hL":(.02,.33,.72),"aR":(0,.5,.85),"hd":(6,0,0)}),(.45,{"hR":(.26,.30,.79),"hL":(.02,.33,.73),"aR":(0,.52,.84),"hd":(2,14,6),"p":(.02,0,-.008)}),(.7,{"hR":(.26,.30,.80),"hL":(.02,.33,.74),"aR":(0,.55,.83),"hd":(8,-10,0)})], base=wide, items=("fishing_rod",))
    keys("fish_reel", f, 20, [(t/4,{"hL":(.02+.05*math.cos(TAU*t/4),.33,.76+.05*math.sin(TAU*t/4)),"hR":(.24,.24,.84+.015*math.sin(TAU*t/2)),"aR":(0,.45,.9+.04*math.sin(TAU*t/2))}) for t in range(4)],
         base={**wide,"sp":(-10,0,0),"hd":(-4,0,0)}, items=("fishing_rod",), face="excited")
    keys("sew", f, 36, [(0,{"hR":(.02,.36,.80),"gR":1}),(.3,{"hR":(.08,.37,.76),"gR":1}),(.6,{"hR":(.34,.28,.94),"gR":1,"hd":(12,-6,4)}),(.8,{"hR":(.10,.34,.82),"gR":1})],
         base={**SIT,"hL":(.04,.36,.74),"hd":(18,0,0),"sp":(8,0,0)}, items=("needle",))
    keys("cut_cloth", f, 30, [(t/4,{"hR":(.22-.05*t,.36,.76),"aR":(-.2 + (.22 if t%2 else -.22),1,.1),"gR":1}) for t in range(4)],
         base={**wide,"hL":(.20,.36,.72),"sp":(20,0,0),"hd":(10,0,0)}, items=("scissors",))
    keys("build_wall", f, 58, [(0,{"hR":(.26,.34,.64),"hL":(.26,.34,.64),"sp":(36,-20,0),"p":(0,-.04,-.12)}),(.3,{"hR":(.22,.30,.74),"hL":(.22,.30,.74),"sp":(10,-14,0)}),(.55,{"hR":(.14,.37,.94),"hL":(.14,.37,.94),"sp":(4,16,0),"hd":(0,-6,0)}),(.75,{"hR":(.14,.38,.88),"hL":(.14,.38,.88),"sp":(8,16,0)})],
         base={**wide,"hd":(2,0,0),"gL":.9,"gR":.9})
    keys("nail_high", f, 24, [(0,{"hR":(.46,.16,1.14),"aR":(0,-.4,1)}),(.45,{"hR":(.28,.34,1.08),"aR":(-.1,1,.35),"sp":(-4,8,0)}),(.65,{"hR":(.34,.30,1.10),"aR":(0,.6,.7)})],
         base={"hL":(.18,.36,1.04),"hd":(-16,0,0),"fpL":14,"fpR":14,"fL":(.15,.03,.13),"fR":(.15,-.03,.13),"p":(0,0,.012)}, items=("hammer",))
    keys("repair_kneel", f, 40, [(0,{"hR":(.14,.36,.66),"aR":(0,.4,1)}),(.3,{"hR":(.18,.32,.80),"aR":(0,-.1,1)}),(.45,{"hR":(.14,.37,.64),"aR":(0,1,0),"hd":(12,0,0)}),(.7,{"hR":(.18,.32,.78),"aR":(0,.1,1),"hd":(8,0,12)})],
         base={**KNEEL,"sp":(30,0,0),"hL":(.18,.34,.62),"hd":(6,0,0)}, items=("hammer",))
    keys("brew_potion", f, 64, [(0,{"hR":(.18,.34,.86),"hL":(.20,.34,.76)}),(.3,{"hR":(.10,.36,.98),"aR":(-.7,.4,.5),"hd":(9,0,0)}),(.55,{"hR":(.10,.36,.96),"aR":(-.8,.4,.3),"hd":(13,6,0)}),(.75,{"hR":(.24,.30,.90),"hL":(.10,.36,.78),"hd":(2,0,8),"sp":(-4,0,0)})],
         base={"aR":(0,0,1),"sp":(8,0,0),"hd":(10,0,0),**wide}, items=("flask",), face="thinking")
    keys("inspect_flask", f, 80, [(0,{"hR":(.26,.33,.92),"aR":(0,0,1),"hd":(0,0,0)}),(.3,{"hR":(.16,.36,1.04),"aR":(.3,0,1),"hd":(-7,-6,10)}),(.55,{"hR":(.16,.36,1.05),"aR":(-.3,0,1),"hd":(-7,-6,-6)}),(.8,{"hR":(.26,.32,.90),"aR":(0,0,1),"hd":(6,0,0)})],
         base={"hL":(.25,.04,.68)}, items=("flask",), face="surprised")
    keys("cast_spell_circle", f, 72, [(t/6,{"hR":(.34+.22*math.cos(TAU*t/6),.26,.98+.20*math.sin(TAU*t/6)),"aR":(.3*math.cos(TAU*t/6),.3,1),"sp":(-4,10*math.cos(TAU*t/6),5*math.sin(TAU*t/6)),"hL":(.30+.04*math.sin(TAU*t/3),.32,.86),"gL":0}) for t in range(6)],
         base={"hd":(-6,0,0),**wide}, items=("staff",), face="angry")
    keys("play_lute", f, 32, [(0,{"hR":(.06,.30,.70),"hd":(8,-8,10),"sp":(0,0,3)}),(.25,{"hR":(.04,.31,.82)}),(.5,{"hR":(.07,.30,.70),"hd":(2,8,-6),"sp":(0,0,-3),"fpR":-14}),(.75,{"hR":(.04,.31,.82)})],
         base={"hL":(.30,.24,.84),"aL":(.55,0,.83),"fL":(.16,0,.11),"fR":(.16,.05,.11)}, items=("lute",), face="happy")
    keys("lute_sing", f, 96, [(0,{"hR":(.06,.30,.70),"sp":(-6,-14,0),"hd":(-14,-14,8),"jaw":12,"p":(.03,0,0)}),(.25,{"hR":(.04,.31,.84),"jaw":4}),(.5,{"hR":(.06,.30,.70),"sp":(-6,14,0),"hd":(-12,14,-8),"jaw":14,"p":(-.03,0,0),"fpL":-16}),(.75,{"hR":(.04,.31,.84),"jaw":5})],
         base={"hL":(.30,.24,.84),"aL":(.55,0,.83)}, items=("lute",), face="excited")
    keys("heal_patient", f, 70, [(t/4,{"hL":(.10+.05*math.cos(TAU*t/4),.36,.74+.04*math.sin(TAU*t/4)),"hR":(.10-.05*math.cos(TAU*t/4),.36,.72-.04*math.sin(TAU*t/4)),"hd":(14,4*math.cos(TAU*t/4),6)}) for t in range(4)],
         base={**KNEEL,"sp":(22,0,0),"gL":0,"gR":0}, face="happy")
    keys("bandage", f, 40, [(t/4,{"hR":(.06+.09*math.cos(TAU*t/4),.34,.80+.09*math.sin(TAU*t/4)),"gR":1}) for t in range(4)],
         base={"hL":(.08,.36,.76),"sp":(16,0,0),"hd":(16,0,0),**wide}, items=("bandage",))
    keys("guard_stand", f, 140, [(0,{"hd":(-3,0,0)}),(.2,{"hd":(-3,28,0)}),(.4,{"hd":(-3,28,0),"p":(0,0,-.006)}),(.6,{"hd":(-3,-28,0)}),(.8,{"hd":(-3,-28,0),"p":(0,0,-.006)})],
         base={"hR":(.40,.16,.74),"aR":(0,0,1),"hL":(.34,.0,.64),"fL":(.17,0,.11),"fR":(.17,0,.11),"sp":(-3,0,0)}, items=("spear",))
    keys("serve_mug", f, 56, [(0,{"hR":(.30,.20,.80),"sp":(0,-10,0)}),(.4,{"hR":(.14,.38,.80),"sp":(16,8,0),"hd":(0,0,8),"jaw":6}),(.65,{"hR":(.14,.38,.78),"sp":(18,8,0),"hd":(2,0,8),"jaw":0}),(.9,{"hR":(.30,.22,.78),"sp":(2,0,0)})],
         base={"hL":(.26,.04,.68),"aR":(0,0,1)}, items=("mug",), face="happy", upper=True)
    keys("read_scroll", f, 100, [(0,{"hd":(14,-6,0),"jaw":0}),(.25,{"hd":(17,6,0),"jaw":8}),(.5,{"hd":(-6,0,0),"jaw":0,"sp":(-6,0,0)}),(.75,{"hd":(16,-4,0),"jaw":9})],
         base={"hL":(.20,.33,.88),"hR":(.20,.33,.88),"aR":(.0,.2,1)}, items=("scroll",), upper=True)
    keys("rope_coil", f, 36, [(t/4,{"hR":(.14+.14*math.cos(TAU*t/4),.34,.80+.13*math.sin(TAU*t/4)),"sp":(8,7*math.cos(TAU*t/4),0),"gR":1}) for t in range(4)],
         base={"hL":(.18,.30,.74),"gL":1,"hd":(12,0,0),**wide}, items=("rope",))
    keys("present_scepter", f, 90, [(0,{"hR":(.36,.20,.76),"aR":(0,0,1)}),(.3,{"hR":(.40,.22,1.12),"aR":(0,.25,1),"sp":(-8,0,0),"hd":(-12,0,0),"hL":(.48,.16,.78)}),(.7,{"hR":(.40,.22,1.14),"aR":(0,.25,1),"sp":(-9,0,0),"hd":(-12,8,0),"hL":(.50,.16,.80)})],
         base={"fL":(.17,.02,.11),"fR":(.17,-.02,.11)}, items=("scepter",))

def _combat():
    f = "combat"
    st = {"fL": (.18,.12,.11), "fR": (.19,-.12,.11), "p": (0,0,-.05), "sp": (8,8,0), "hd": (0,-6,0)}
    guard = {"hL": (.20,.30,.94), "hR": (.20,.22,.90), "gL": 1.0, "gR": 1.0}
    def atk(name, frames, wind, hit, ready=None, items=(), face="angry", at=.45, **kw):
        ready = {**st, **(ready or guard)}
        keys(name, f, frames, [(0,ready),(at-.18,{**st,**(ready),**wind}),(at,{**st,**ready,**hit}),(at+.16,{**st,**ready,**hit}),(1,ready)], loop=False, items=items, face=face, **kw)
    keys("combat_idle", f, 40, [(0,{**st,**guard}),(.5,{**st,**guard,"p":(0,0,-.066),"hL":(.20,.30,.92),"hR":(.20,.22,.88)})], face="angry")
    atk("punch_left", 24, {"hL":(.30,.10,.90),"sp":(6,22,0)}, {"hL":(.04,.40,.96),"sp":(14,-22,0),"p":(0,.05,-.05)}, upper=True)
    atk("punch_right", 28, {"hR":(.42,-.08,.90),"sp":(6,-32,0)}, {"hR":(.02,.40,.95),"sp":(16,30,0),"p":(0,.07,-.05),"hd":(0,-20,0)}, upper=True)
    atk("kick_front", 32, {"fR":(.16,.08,.34),"p":(.04,0,-.02),"sp":(-6,0,0)}, {"fR":(.14,.40,.46),"fpR":-30,"p":(.06,.04,-.02),"sp":(-20,0,0),"hL":(.36,.12,.90),"hR":(.46,-.06,.80)})
    sw = {"hR": (.32,.24,.84), "aR": (.1,.4,1), "hL": (.22,.28,.86), "gR": 1.0}
    atk("sword_slash", 30, {"hR":(.52,-.02,1.14),"aR":(.5,-.6,.7),"sp":(-2,-30,6),"hd":(0,22,0)}, {"hR":(.04,.37,.72),"aR":(-.6,.8,-.1),"sp":(20,28,-6),"hd":(4,-18,0),"p":(0,.06,-.07)}, sw, ("sword",))
    atk("sword_backhand", 30, {"hR":(-.04,.28,1.02),"aR":(-.9,-.2,.4),"sp":(6,36,0),"hd":(0,-24,0)}, {"hR":(.56,.20,.88),"aR":(.9,.5,0),"sp":(8,-30,0),"hd":(0,20,0),"p":(0,.04,-.06)}, sw, ("sword",))
    atk("sword_thrust", 28, {"hR":(.38,-.06,.82),"aR":(0,1,.15),"sp":(2,-28,0),"p":(0,-.05,-.06)}, {"hR":(.14,.40,.88),"aR":(0,1,0),"sp":(18,18,0),"p":(0,.10,-.09),"fL":(.18,.24,.11)}, sw, ("sword",))
    two = {"hR": (.28,.26,.82), "hL": (.0,.32,.86), "aR": (.1,.2,1), "gL": 1.0, "gR": 1.0}
    atk("axe_swing", 36, {"hR":(.54,-.06,1.0),"hL":(.06,.28,.98),"aR":(.8,-.6,.2),"sp":(0,-42,0),"hd":(0,30,0)}, {"hR":(.0,.37,.80),"hL":(-.14,.28,.80),"aR":(-.8,.6,0),"sp":(12,36,0),"hd":(0,-22,0)}, two, ("axe",))
    atk("axe_overhead", 38, {"hR":(.28,-.02,1.22),"hL":(.0,.20,1.16),"aR":(0,-.8,.6),"sp":(-16,0,0)}, {"hR":(.20,.35,.68),"hL":(-.02,.33,.72),"aR":(0,1,-.15),"sp":(36,0,0),"p":(0,.04,-.11)}, two, ("axe",))
    atk("hammer_slam", 48, {"hR":(.34,-.06,1.18),"hL":(.02,.18,1.16),"aR":(.1,-1,.3),"sp":(-20,-12,0),"root":(0,0,.12),"fL":(.18,.10,.24),"fR":(.19,-.10,.24)},
        {"hR":(.18,.36,.60),"hL":(-.04,.32,.66),"aR":(0,1,-.45),"sp":(44,8,0),"p":(0,.02,-.17),"hd":(-20,0,0)}, two, ("sledge",), at=.55)
    spear = {"hR": (.36,.06,.80), "hL": (.02,.34,.82), "aR": (0,1,.12), "gL": 1.0, "gR": 1.0}
    atk("spear_thrust", 30, {"hR":(.42,-.12,.82),"hL":(.10,.28,.84),"sp":(2,-30,0),"p":(0,-.06,-.07)}, {"hR":(.20,.34,.84),"hL":(-.02,.38,.86),"sp":(16,16,0),"p":(0,.11,-.09),"fL":(.18,.26,.11)}, spear, ("spear",))
    atk("spear_sweep", 40, {"hR":(.50,-.02,.84),"hL":(.14,.30,.86),"aR":(1,.1,.1),"sp":(4,-34,0)}, {"hR":(.02,.34,.80),"hL":(-.12,.26,.84),"aR":(-.9,.4,.05),"sp":(10,36,0)}, spear, ("spear",))
    bow = {"hL": (.20,.34,.92), "hR": (.26,.22,.82), "aL": (0,0,1), "gL": 1.0}
    keys("bow_draw", f, 36, [(0,{**st,**bow}),(.45,{**st,**bow,"hL":(.22,.36,1.0),"hR":(.0,.33,1.0),"sp":(0,-24,0),"hd":(0,20,0)}),(1,{**st,"hL":(.28,.34,1.0),"aL":(0,0,1),"hR":(.34,.0,1.02),"sp":(-4,-36,0),"hd":(0,32,0),"gL":1,"gR":1})], loop=False, items=("bow","arrow"), face="angry")
    keys("bow_release", f, 24, [(0,{**st,"hL":(.28,.34,1.0),"hR":(.34,.0,1.02),"sp":(-4,-36,0),"hd":(0,32,0),"gL":1,"gR":1}),(.15,{**st,"hL":(.30,.35,.99),"hR":(.50,-.12,1.0),"sp":(-6,-38,0),"hd":(0,32,0),"gL":1,"gR":0}),(.6,{**st,"hL":(.30,.34,.94),"hR":(.50,-.08,.94),"sp":(-2,-26,0),"hd":(0,22,0)}),(1,{**st,**bow})], loop=False, base={"aL":(0,0,1)}, items=("bow",), face="angry")
    atk("magic_bolt", 34, {"hR":(.46,-.06,1.02),"aR":(0,-.4,1),"sp":(-4,-26,0),"hL":(.20,.34,.90),"gL":0}, {"hR":(.18,.39,.94),"aR":(0,1,.3),"sp":(14,18,0),"p":(0,.06,-.06),"hL":(.44,-.04,.80),"gL":0}, {"hR":(.32,.26,.82),"aR":(0,.1,1)}, ("staff",))
    atk("magic_area", 60, {"hR":(.36,.14,1.20),"hL":(.52,.14,1.10),"aR":(0,0,1),"sp":(-14,0,0),"hd":(-18,0,0),"root":(0,0,.10),"fL":(.18,.10,.22),"fR":(.19,-.10,.22),"gL":0},
        {"hR":(.40,.30,.66),"hL":(.52,.18,.64),"aR":(0,.1,1),"sp":(26,0,0),"p":(0,0,-.15),"hd":(-12,0,0),"gL":0}, {"hR":(.34,.22,.84),"aR":(0,.1,1),"hL":(.30,.26,.82)}, ("staff",), at=.58)
    atk("block_shield", 30, {"hL":(.12,.36,.90)}, {"hL":(.06,.36,.96),"hR":(.40,-.04,.82),"sp":(14,-14,0),"p":(0,-.05,-.10),"hd":(8,6,0)}, {"hL":(.22,.30,.84),"hR":(.32,.18,.80),"aL":(0,0,1),"aR":(.1,.4,1)}, ("shield","sword"), at=.3)
    atk("block_weapon", 30, {"hR":(.30,.28,.96)}, {"hR":(.26,.32,1.08),"hL":(.20,.32,1.08),"aR":(-1,.1,.2),"sp":(-6,0,0),"p":(0,-.04,-.09),"hd":(6,0,0)}, {"hR":(.28,.26,.84),"aR":(.1,.4,1),"hL":(.22,.28,.86)}, ("sword",), at=.3)
    for n, x in (("dodge_left", 1), ("dodge_right", -1)):
        keys(n, f, 26, [(0,{**st,**guard}),(.25,{**st,**guard,"p":(.02*x,0,-.13),"sp":(10,0,8*x)}),(.55,{**st,**guard,"root":(.34*x,0,.06),"p":(.06*x,0,-.06),"sp":(8,0,22*x),"hd":(0,0,-14*x),"fL":(.18,.10,.19),"fR":(.19,-.10,.19)}),(1,{**st,**guard,"root":(.45*x,0,0)})], loop=False, face="surprised", root=True)
    keys("dodge_back", f, 28, [(0,{**st,**guard}),(.2,{**st,**guard,"p":(0,-.02,-.13)}),(.55,{**st,**guard,"root":(0,-.34,.10),"sp":(-16,0,0),"hd":(8,0,0),"fL":(.18,.16,.24),"fR":(.19,-.06,.24)}),(1,{**st,**guard,"root":(0,-.46,0)})], loop=False, face="surprised", root=True)
    atk("parry", 24, {"hR":(.06,.30,.98),"aR":(-.6,.2,.8),"sp":(4,18,0)}, {"hR":(.50,.28,1.02),"aR":(.6,.5,.7),"sp":(0,-22,0),"hd":(0,10,0)}, {"hR":(.28,.26,.84),"aR":(.1,.4,1),"hL":(.22,.28,.86)}, ("sword",), at=.38)
    def react(name, frames, poses, face="sad", loop=False, **kw):
        keys(name, f, frames, poses, loop=loop, face=face, **kw)
    react("hit_front", 20, [(0,{**st,**guard}),(.25,{**st,"sp":(-18,8,0),"hd":(-22,0,6),"p":(0,-.07,-.05),"hL":(.46,.16,.92),"hR":(.46,.10,.86)}),(1,{**st,**guard})], face="angry")
    react("hit_back", 22, [(0,{**st,**guard}),(.25,{**st,"sp":(30,0,0),"hd":(22,0,-6),"p":(0,.07,-.06),"hL":(.46,-.14,.86),"hR":(.46,-.14,.86),"fL":(.18,.22,.11)}),(1,{**st,**guard})])
    react("hit_heavy", 40, [(0,{**st,**guard}),(.18,{"sp":(-30,-14,0),"hd":(-30,0,12),"p":(0,-.12,-.04),"root":(0,-.08,.05),"hL":(.56,.10,1.06),"hR":(.56,-.04,.96),"fL":(.18,.20,.22),"fR":(.19,-.16,.11)}),(.45,{"sp":(-8,0,0),"root":(0,-.22,0),"p":(0,-.06,-.12),"hL":(.50,.10,.70),"hR":(.50,.10,.70),"fR":(.19,-.20,.11)}),(1,{**st,**guard,"root":(0,-.22,0)})], root=True)
    react("stagger", 60, [(0,{}),(.2,{"sp":(14,-10,14),"hd":(12,0,18),"p":(.07,0,-.07),"fL":(.27,.03,.11),"hL":(.52,.10,.74),"hR":(.30,.20,.70)}),(.45,{"sp":(-8,8,-14),"hd":(-8,0,-16),"p":(-.07,-.02,-.05),"fR":(.27,-.06,.11),"hL":(.34,.16,.72),"hR":(.52,.06,.80)}),(.7,{"sp":(18,0,8),"hd":(16,0,10),"p":(.03,.03,-.09),"fL":(.18,.14,.11)}),(1,{})], face="confused")
    floor = {"pr": (-84,0,0), "p": (0,-.05,-.31), "fL": (.20,.34,.20), "fR": (.26,.28,.17), "fpL": -60, "fpR": -40, "hd": (4,22,0), "hL": (.56,-.02,.86), "hR": (.52,.04,.62)}
    react("knockout", 60, [(0,{}),(.2,{"sp":(-16,0,6),"hd":(-20,0,0),"hL":(.52,.14,.96),"hR":(.52,.14,.96),"p":(0,-.08,-.04)}),(.5,{"pr":(-46,0,0),"p":(0,-.12,-.20),"hL":(.56,.14,.96),"hR":(.56,.14,.96),"fL":(.17,.24,.20),"fR":(.19,.14,.13)}),(.72,floor),(.82,{**floor,"p":(0,-.05,-.29)}),(1,floor)], face="sleeping")
    react("knocked_idle", 120, [(0,floor),(.5,{**floor,"sp":(3,0,0),"hd":(5,26,0)})], face="sleeping", loop=True)
    react("get_up", 70, [(0,floor),(.25,{"pr":(-44,0,0),"p":(0,-.12,-.25),"sp":(22,0,0),"fL":(.18,.28,.11),"fR":(.19,.22,.11),"hL":(.44,-.20,.62),"hR":(.44,-.20,.62),"hd":(6,0,0)}),(.55,{**KNEEL,"sp":(36,0,0),"hR":(.20,.34,.58),"hL":(.22,.28,.62)}),(.78,{"p":(0,0,-.09),"sp":(18,0,0),"hd":(0,18,0)}),(1,{})], face="tired")
    keys("victory_fist", f, 48, [(0,{"p":(0,0,-.07),"hR":(.24,.24,.80),"hL":(.34,.12,.72),"gR":1}),(.3,{"hR":(.46,.14,1.22),"sp":(-10,-6,0),"hd":(-12,0,0),"gR":1,"root":(0,0,.14),"fL":(.16,.04,.30),"fR":(.18,-.06,.26)}),(.55,{"hR":(.44,.20,1.05),"sp":(0,0,0),"gR":1,"p":(0,0,-.05)}),(.75,{"hR":(.46,.14,1.22),"sp":(-10,6,0),"hd":(-12,0,0),"gR":1})], base={"hL":(.30,.10,.74),"gL":1}, face="excited")
    keys("victory_weapon", f, 80, [(0,{"hR":(.34,.20,.82),"aR":(.1,.4,1)}),(.3,{"hR":(.44,.12,1.22),"aR":(0,0,1),"sp":(-12,0,0),"hd":(-16,0,0),"p":(0,0,.01)}),(.55,{"hR":(.46,.14,1.18),"aR":(.2,.1,1),"sp":(-10,8,0),"hd":(-12,10,0)}),(.75,{"hR":(.44,.12,1.22),"aR":(-.1,0,1),"sp":(-12,-8,0),"hd":(-14,-10,0)})], base={"hL":(.28,.08,.70),"fL":(.20,.04,.11),"fR":(.20,-.04,.11)}, items=("sword",), face="laughing")

def _emotions():
    f = "emotions"
    def emo(name, face, poses, frames=80, **kw):
        keys("emo_" + name, f, frames, poses, face=face, **kw)
    emo("neutral", "neutral", [(0,{"hd":(0,0,0),"sp":(0,0,0)}),(.5,{"hd":(1,0,0),"sp":(-1.5,0,0)})])
    emo("happy", "happy", [(0,{"hd":(-3,0,9),"p":(0,0,0),"hL":(.30,-.12,.66),"hR":(.30,-.12,.66)}),(.25,{"hd":(-5,0,0),"p":(0,0,.015),"fpL":12,"fpR":12}),(.5,{"hd":(-3,0,-9),"p":(0,0,0),"hL":(.30,-.12,.66),"hR":(.30,-.12,.66)}),(.75,{"hd":(-5,0,0),"p":(0,0,.015),"fpL":12,"fpR":12})], 48)
    emo("excited", "excited", [(0,{"p":(0,0,-.07),"hL":(.14,.30,.94),"hR":(.14,.30,.94),"gL":1,"gR":1}),(.5,{"root":(0,0,.10),"hL":(.20,.28,1.02),"hR":(.20,.28,1.02),"gL":1,"gR":1,"fL":(.15,0,.21),"fR":(.15,0,.21),"hd":(-9,0,0)})], 18)
    emo("sad", "sad", [(0,{"sp":(15,0,0),"hd":(22,0,6),"hL":(.34,.08,.58),"hR":(.34,.08,.58),"p":(0,0,-.015)}),(.5,{"sp":(18,0,0),"hd":(26,7,6),"hL":(.34,.09,.56),"hR":(.34,.09,.56),"p":(0,0,-.022),"fR":(.13,.09,.11),"fpR":-18})], 110)
    emo("angry", "angry", [(0,{"sp":(10,0,0),"hd":(6,0,0),"hL":(.38,.04,.62),"hR":(.38,.04,.62)}),(.3,{"sp":(13,4,0),"hd":(3,-5,0),"hL":(.34,.10,.66),"hR":(.34,.10,.66)}),(.45,{"fR":(.19,.03,.24)}),(.56,{"fR":(.18,.03,.11),"p":(0,0,-.03),"hd":(10,0,0)}),(.8,{"sp":(10,-4,0),"hd":(4,6,0)})], 56, base={"gL":1.0,"gR":1.0,"fL":(.18,0,.11),"fR":(.18,0,.11)})
    emo("afraid", "afraid", [(t/6,{"hL":(.10,.30,.96),"hR":(.10,.30,.96),"sp":(-8,(-1)**t*3,0),"hd":(9,(-1)**t*5,0),"p":((-1)**t*.008,-.06,-.07),"fL":(.10,.02,.11),"fR":(.12,-.08,.11)}) for t in range(6)], 24)
    emo("surprised", "surprised", [(0,{}),(.14,{"root":(0,-.04,.09),"sp":(-13,0,0),"hd":(-12,0,0),"hL":(.52,.20,.98),"hR":(.52,.20,.98),"gL":0,"gR":0,"fL":(.17,0,.19),"fR":(.17,0,.19)}),(.35,{"root":(0,-.09,0),"sp":(-8,0,0),"hd":(-6,0,0),"hL":(.46,.24,.90),"hR":(.46,.24,.90),"gL":0,"gR":0}),(.75,{"root":(0,-.09,0),"sp":(-6,0,0),"hL":(.40,.24,.86),"hR":(.40,.24,.86)}),(1,{})], 60, loop=False)
    emo("confused", "confused", [(0,{"hd":(0,0,14),"hR":(.14,.33,.98)}),(.3,{"hd":(4,16,14),"hR":(.14,.33,1.0)}),(.55,{"hd":(0,-12,-12),"hR":(.46,.10,1.12)}),(.8,{"hd":(2,-12,-12),"hR":(.48,.08,1.16)})], 100, base={"hL":(.08,.24,.72)})
    emo("thinking", "thinking", [(0,{"hR":(.07,.35,1.02),"hd":(-6,12,9)}),(.3,{"hR":(.05,.36,1.04),"hd":(-9,-10,9),"fpL":-12}),(.55,{"hR":(.07,.35,1.02),"hd":(-6,-12,-6),"fpL":0}),(.8,{"hR":(.06,.35,1.03),"hd":(5,0,4)})], 130, base={"hL":(.0,.24,.74),"sp":(-3,0,0)})
    emo("embarrassed", "embarrassed", [(0,{"hd":(14,18,10),"sp":(6,8,0),"hR":(.46,.06,1.08),"hL":(.20,.20,.66),"fR":(.06,.05,.11),"fpR":20}),(.5,{"hd":(17,22,12),"sp":(8,-4,0),"hR":(.47,.05,1.13),"hL":(.18,.20,.64),"fR":(.08,.08,.11),"fpR":26})], 70)
    emo("tired", "tired", [(0,{"sp":(12,0,0),"hd":(13,0,8),"hL":(.34,.12,.57),"hR":(.34,.12,.57)}),(.3,{"sp":(-8,0,0),"hd":(-18,0,0),"jaw":16,"hR":(.06,.38,1.04),"hL":(.52,.02,.90)}),(.55,{"sp":(-6,0,0),"hd":(-14,0,0),"jaw":14,"hR":(.08,.37,1.0),"hL":(.46,.04,.80)}),(.8,{"sp":(16,0,0),"hd":(20,0,10),"jaw":0,"hL":(.34,.12,.55),"hR":(.34,.12,.55)})], 120)
    emo("laughing", "laughing", [(t/8,{"sp":(-8 if t < 5 else 18, 0, 0),"hd":(-12 if t < 5 else 12,0,6),"p":(0,0,-.03 if t%2 else 0),"hL":(.10,.26,.72),"hR":(.10,.26,.72),"jaw":14 if t%2 else 6}) for t in range(8)], 56)
    emo("crying", "crying", [(t/6,{"sp":(18+(3 if t%2 else 0),0,0),"hd":(20,0,(-1)**t*3),"hL":(.14,.37,1.03),"hR":(.14,.37,1.03),"p":(0,0,-.04-(.008 if t%2 else 0)),"gL":1,"gR":1}) for t in range(6)], 36)
    emo("winking", "winking", [(0,{}),(.3,{"hR":(.38,.30,.96),"hd":(0,-8,-13),"sp":(3,-8,0),"gR":1,"hL":(.25,.03,.68),"fR":(.16,.06,.11),"fpR":-14}),(.7,{"hR":(.38,.31,.97),"hd":(2,-8,-13),"sp":(3,-8,0),"gR":1,"hL":(.25,.03,.68),"fR":(.16,.06,.11),"fpR":-14}),(1,{})], 50)
    emo("sleepy_standing", "sleeping", [(0,{"sp":(6,0,0),"hd":(10,0,6)}),(.45,{"sp":(15,0,7),"hd":(30,0,14),"p":(.02,.02,-.02)}),(.55,{"sp":(-3,0,0),"hd":(-4,0,0),"p":(0,0,0)}),(.75,{"sp":(5,0,-4),"hd":(12,0,-8)})], 130, base={"hL":(.34,.08,.58),"hR":(.34,.08,.58)})

for _build in (_locomotion, _daily, _farming, _professions, _combat, _emotions):
    _build()
