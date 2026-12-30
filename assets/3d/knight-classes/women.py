"""The six designs."""
import math
from mathutils import Matrix, Vector as V
from ladies import Lady, w_bone, w_torso, w_skirt, w_hair, w_arm, spline, CL, SS, RAD, TAU, skull, HEAD, MID

# accessories sculpted for the old, bigger heads
def fit(k=.84, dz=0, tilt=0):
    o = Matrix.Translation((0, 0, 1.95))
    return HEAD @ Matrix.Translation((0, 0, dz)) @ o @ Matrix.Rotation(RAD(tilt), 4, "Y") @ Matrix.Diagonal((k, k, .92, 1)) @ o.inverted()


def about(c, k):
    return Matrix.Translation(c) @ Matrix.Scale(k, 4) @ Matrix.Translation(-V(c))


def rings(q, L, z, lift, r, mat, a0=-180, a1=180, n=48, tilt=0):
    q.tube([L.at(z + tilt * math.cos(RAD(a0 + (a1 - a0) * i / n)), a0 + (a1 - a0) * i / n, lift) for i in range(n + (0 if a1 - a0 == 360 else 1))], r, mat, 8, 0, a1 - a0 == 360)


def lacing(q, L, mat, z0=.62, z1=.88, n=5, w=9, lift=.012):
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        for s in (-1, 1):
            q.tube([L.at(a, s * w, lift), L.at((a + b) / 2, 0, lift + .006), L.at(b, -s * w, lift)], .006, mat, 6)


def bow(q, at, r, mat, knot="T", out=(0, 1, 0), tails=.36):
    o = V(at)
    y = 1 if out[1] > 0 else -1
    for s in (-1, 1):
        q.ribbon([o, o + V((s * r * .6, y * .05, r * .42)), o + V((s * r * 1.15, y * .07, r * .10)), o + V((s * r * .62, y * .06, -r * .22)), o], [r * .16, r * .34, r * .40, r * .30, r * .12], .022, mat, lambda p: V((0, y, 0)), 10, 18, .05)
        q.ribbon([o, o + V((s * r * .32, y * .05, -tails * .5)), o + V((s * r * .50, y * .06, -tails))], [r * .12, r * .24, r * .30], .014, mat, lambda p: V((0, y, 0)), 8, 10, .05)
    q.ball(o + V((0, y * .03, 0)), (r * .22, r * .18, r * .24), knot, 12)


def samurai():
    L = Lady("Samurai_F", {"Naginata": None}, dict(A=(.42, .035, .10), C=(.80, .72, .66), D=(.035, .03, .075), T=(.80, .53, .17), H=(.012, .010, .014), U=(.86, .42, .48), L=(.05, .035, .09), B=(.93, .50, .58)))
    L.face((.50, .03, .05), (.86, .24, .24))
    # kimono under lacquered armour: crossed collar, small-waisted do, obi
    L.torso(lambda d, z: "C" if z > 1.0 else "A" if z > .80 else "D" if z > .62 else "A")
    q = L.part("Collar", w_torso)                                         # bare V at the throat between crossed collar bands
    q.grid(lambda u, v: L.at(1.055 + .150 * v, (2 * u - 1) * (2 + 46 * v), .005), 14, 10, "S", closed=False)
    for s, up in ((1, .016), (-1, .022)):
        q.ribbon([L.at(.95, -s * 26, up), L.at(1.0, -s * 10, up), L.at(1.055, s * 4, up), L.at(1.13, s * 30, up), L.at(1.19, s * 60, up)], [.022, .026, .028, .028, .024], .010, "U", (0, 0, 1.0), 8, 16, 0)
    q.done()
    q = L.part("Do", w_torso)
    for i in range(4):
        rings(q, L, .80 + i * .042, .010 + .002 * i, .010, "T" if i in (0, 3) else "D", 24 if i > 2 else -180, 336 if i > 2 else 180)
    for i in range(3):
        rings(q, L, .655 + .055 * i, .014, .024, "U" if i == 1 else "D", -180, 180)
    rings(q, L, .71, .036, .010, "T", -180, 180)
    q.flower(L.at(.71, 0, .05), (0, -1, 0), .055, "B")
    bow(q, L.at(.73, 180, .04), .24, "U", "T", (0, 1, 0), .42)
    q.done()
    L.limbs("C", "S", .10, "C", "D", None)
    L.skirt("Kimono", [(.60, .235), (.50, .325), (.34, .37), (.16, .41), (.055, .45)], "C", "B", (7, .018), 7, thick=.012)
    q = L.part("Tassets", w_skirt)                                       # lacquered plates over the kimono
    for i in range(8):
        a = RAD(-90 + (i - 3.5) * 40)
        o, u = V((math.cos(a), .92 * math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        for j in range(3):
            q.plate([(-.105, 0), (.105, 0), (.115 + .008 * j, -.095), (-.115 - .008 * j, -.095)], o * (.325 + .032 * j) + V((0, 0, .58 - .082 * j)), u, V((0, 0, 1)) - o * .30, .014, "A" if j != 1 else "D", .8)
            q.tube([o * (.341 + .034 * j) + u * x - o * .8 * x * x + V((0, 0, .492 - .082 * j)) for x in (-.115, 0, .115)], .008, "T", 6)
    q.done()
    L.bell(.40, .74, .066, .16, .20, "A", "B")
    q = L.part("Sode", w_arm)
    for s in (-1, 1):
        for i in range(3):
            q.plate([(-.085, -.04), (.085, -.04), (.085, .04), (-.085, .04)], (s * (.235 + .062 * i), 0, 1.212 - .012 * i), (0, 1, 0), (s, 0, -.25), .015, "A" if i != 1 else "D", 2.2)
            q.tube([(s * (.265 + .062 * i), y, 1.212 - .014 * i - 2.2 * y * y) for y in (-.085, -.04, 0, .04, .085)], .007, "T", 6)
    q.done()
    q = L.hair("hime", .86, .0, 1, 1., 0, 11, 1.12, 70)
    # high knot, combs and blossoms
    q.ball((0, .16, 2.17), (.15, .14, .12), "H", 16)
    for s in (-1, 1):
        q.tube([(s * .05, .10, 2.16), (s * .34, .22, 2.27)], [.012, .010], "T", 8)
        q.ball((s * .35, .225, 2.275), .026, "A", 10)
    q.tube([(.15 * math.cos(a), .16 + .14 * math.sin(a), 2.105) for a in (i * TAU / 20 for i in range(20))], .020, "A", 8, 0, True)
    for az, pol, r in ((-28, 58, .095), (-14, 74, .070), (-42, 70, .055)):
        p = skull(az, pol, 1.15)
        q.flower(p, p - MID, r, "B")
    for j in range(3):
        p = skull(-14, 86, 1.15)
        q.tube([p + V((0, j * .035 - .03, 0)), p + V((.01, j * .035 - .03, -.16 - .03 * j))], .004, "T", 5)
        q.ball(p + V((.01, j * .035 - .03, -.17 - .03 * j)), .016, "B", 8)
    q.done()
    return L


def necromancer():
    L = Lady("Necromancer_F", {"Scythe": None, "Bone_Crown": fit(.80, .02)},
             dict(A=(.115, .018, .125), C=(.05, .012, .075), D=(.02, .014, .03), T=(.66, .62, .53), H=(.62, .62, .72), U=(.42, .10, .36), L=(.03, .02, .035), F=(.50, .50, .56)))
    L.face((.28, .02, .10), (.60, .22, .36))
    L.torso(lambda d, z: "S" if z > 1.035 else "A" if abs(d) < 26 else "D")
    q = L.part("Rib_Corset", w_torso)
    for i, z in enumerate((.955, .885, .82, .76)):
        for s in (-1, 1):
            q.tube([L.at(z, s * 4, .012), L.at(z + .018, s * 34, .015), L.at(z + .012, s * 66, .013), L.at(z - .035, s * 92, .006)], [.016, .015 - .001 * i, .012, .004], "T", 8, 14)
    q.tube([L.at(z, 0, .012) for z in (1.0, .92, .84, .76, .69)], [.012, .018, .016, .014, .006], "T", 8, 12)
    rings(q, L, 1.033, .006, .013, "U")
    rings(q, L, .645, .012, .016, "T", -180, 180, 48, -.02)
    q.ball(L.at(1.035, 0, .012), (.032, .022, .038), "G", 12)
    q.ball(L.at(.63, 0, .022), (.040, .032, .044), "T", 14)                 # small skull clasp
    for s in (-1, 1):
        q.ball(L.at(.636, s * 3.6, .050), (.010, .008, .012), "G", 8)
    q.tube([(.095 * math.cos(a), .085 * math.sin(a) + .012, 1.235) for a in (i * TAU / 24 for i in range(24))], .012, "D", 8, 0, True)
    q.ball((0, -.088, 1.222), (.016, .012, .022), "G", 10)
    q.done()
    L.limbs("S", "D", .24, "D", "D", None)
    L.skirt("Gown", [(.655, .218), (.52, .335), (.34, .39), (.16, .47), (.03, .56)], "A", "T", (8, .040), 13, hem_v=.965)
    L.skirt("Underskirt", [(.62, .20), (.45, .29), (.25, .35), (.05, .42)], "D", None, (11, .02))
    L.skirt("Overlay", [(.665, .226), (.56, .325), (.44, .385), (.32, .43)], "C", "U", (10, .030), 34, scallop=.07, hem_v=.90)
    L.bell(.40, .73, .062, .15, .24, "C", "U")
    q = L.part("Shoulder_Bones", w_arm)
    for s in (-1, 1):
        q.ball((s * .245, -.01, 1.195), (.078, .080, .060), "T", 14)
        for y in (-.034, .034):
            q.ball((s * (.262 + .0), y - .046, 1.205), (.016, .012, .017), "G", 8)
        for i in range(3):
            q.tube([(s * .24, -.05 + .05 * i, 1.24), (s * .30, -.06 + .06 * i, 1.30), (s * .37, -.05 + .06 * i, 1.33)], [.018, .012, .002], "T", 7, 7)
    q.done()
    q = L.hair("side", .50, .060, 1.6, 1.05, .02, 11, 1.00, 68)
    q.done()
    return L


def dragoon():
    L = Lady("Dragoon_F", {"Dragon_Lance": None, "Horned_Circlet": fit(.80), "Wings": about((0, .30, 1.1), .82)},
             dict(A=(.36, .012, .016), C=(.60, .20, .03), D=(.10, .012, .016), T=(.86, .55, .16), H=(.72, .42, .13), U=(.80, .72, .56), L=(.10, .04, .025), F=(.66, .68, .72)))
    L.face((.46, .06, .06), (.84, .28, .20))
    L.torso(lambda d, z: "S" if z > 1.07 else "A" if z > .80 else "D")
    q = L.part("Scale_Bodice", w_torso)
    for j in range(9):                                                     # overlapping scales that follow the figure
        z = .655 + j * .046
        n = 22
        for i in range(n):
            d = (i + .5 * (j % 2)) * 360 / n - 180
            p, p2 = L.at(z, d, .004), L.at(z + .03, d, .004)
            o = (L.at(z, d, .05) - L.at(z, d, 0)).normalized()
            up = (p2 - p).normalized()
            u = up.cross(o).normalized()
            q.ball(p + o * .002, 1, "A" if (i + j) % 5 else "T" if j == 8 else "A", 7, Matrix((u * .036, up * .036, o * .013)).transposed().to_4x4())
    rings(q, L, 1.066, .010, .014, "T", -180, 180)
    for s in (-1, 1):
        q.tube([L.at(1.06, s * 3, .016), L.at(.99, s * 22, .016), L.at(.90, s * 30, .016), L.at(.80, s * 14, .014), L.at(.72, 0, .014)], [.010, .013, .012, .010, .006], "T", 8, 16)
    q.ball(L.at(1.045, 0, .018), (.034, .022, .040), "G", 12)
    rings(q, L, .625, .014, .024, "L")
    q.ball(L.at(.62, 0, .035), (.045, .025, .038), "T", 14)
    q.done()
    L.limbs("S", "A", .30, "D", "A", "T", plate="T")
    L.skirt("Battle_Skirt", [(.60, .24), (.52, .335), (.42, .40), (.31, .455)], "A", "T", (10, .024), 0, thick=.014, hem_v=.93)
    L.skirt("Petticoat", [(.56, .28), (.44, .35), (.30, .40), (.265, .42)], "U", None, (14, .022), 0)
    q = L.part("Tassets", w_skirt)
    for i in range(7):
        a = RAD(-90 + (i - 3) * 44)
        o, u = V((math.cos(a), .92 * math.sin(a), 0)), V((-math.sin(a), math.cos(a), 0))
        for j in range(2):
            pts = [(-.080, 0), (.080, 0), (.086, -.09), (0, -.165), (-.086, -.09)]
            q.plate(pts, o * (.315 + .060 * j) + V((0, 0, .585 - .095 * j)), u, V((0, 0, 1)) - o * .62, .016, "A", .9)
            q.tube([o * (.315 + .060 * j) + V((0, 0, .585 - .095 * j)) + (V((0, 0, 1)) - o * .62).normalized() * y + u * x + o * .010 for x, y in ((-.084, -.09), (0, -.163), (.084, -.09))], .008, "T", 6)
    q.done()
    q = L.part("Pauldrons", w_arm)
    for s in (-1, 1):
        for i in range(3):
            q.ball((s * (.225 + .062 * i), 0, 1.165 - .016 * i), (.078 - .006 * i, .108 - .010 * i, .078 - .008 * i), "A" if i != 1 else "T", 16)
        q.tube([(s * .24, 0, 1.23), (s * .29, .01, 1.31), (s * .37, .03, 1.37)], [.026, .018, .002], "U", 8, 8)
        q.tube([(s * .52, .075 * math.cos(a), 1.11 + .075 * math.sin(a)) for a in (i * TAU / 16 for i in range(16))], .014, "T", 8, 0, True)
        q.grid(lambda u, v: V((s * (.52 + .17 * v), (.072 - .020 * v) * math.cos(u * TAU), 1.11 + (.072 - .020 * v) * math.sin(u * TAU))), 16, 6, "A", thick=.008)
        q.plate([(-.02, 0), (.04, .06), (.10, .015), (.10, 0)], (s * .55, 0, 1.17), (s, 0, 0), (0, 0, 1), .018, "T")
    q.done()
    q = L.hair("side", .96, .02, 1.5, 1.05, 0, 11, 1.22, 66)
    L.braid(q, [(.30, .34, 1.50), (.46, .20, 1.36), (.44, -.12, 1.20), (.33, -.33, 1.04), (.28, -.36, .84), (.28, -.33, .66)], .115, "H", 14)
    q.tube([(.28 + .055 * math.cos(a), -.335 + .055 * math.sin(a), .69) for a in (i * TAU / 12 for i in range(12))], .020, "T", 8, 0, True)
    q.ribbon([(.28, -.335, .70), (.29, -.35, .60), (.27, -.33, .50)], [.04, .06, .006], .03, "H", (0, 0, .6), 10, 8)
    q.done()
    return L


def corsair():
    L = Lady("Corsair_F", {"Cutlass": None, "Flintlock": None, "Tricorn": fit(.80, -.03, 9)},
             dict(A=(.34, .018, .035), T=(.86, .55, .16), C=(.02, .26, .26), D=(.028, .022, .032), L=(.12, .045, .022), H=(.36, .050, .012), U=(.84, .79, .69)))
    L.face((.56, .06, .05), (.86, .30, .20))
    L.torso(lambda d, z: "S" if z > 1.035 else "U" if z > .94 else "L" if abs(d) > 13 else "D")
    q = L.part("Corset", w_torso)
    lacing(q, L, "T", .655, .93, 6, 11, .010)
    for s in (-1, 1):
        for d in (15, 42, 72, 104, 136, 167):
            q.tube([L.at(z, s * d * (1 + .1 * SS(.7, .95, z)), .008) for z in (.655, .72, .80, .88, .945)], .007, "T" if d == 15 else "D", 6, 14)
    for i in range(6):                                                      # laced at the back too
        z = .66 + .046 * i
        for k in (-1, 1):
            q.tube([L.at(z, 180 - k * 11, .010), L.at(z + .023, 180, .016), L.at(z + .046, 180 + k * 11, .010)], .006, "U", 6)
    rings(q, L, .948, .008, .010, "T")
    for i in range(30):                                                     # ruffled neckline
        d = -180 + i * 12
        p = L.at(1.045 - .012 * math.cos(RAD(d)), d, .012)
        q.ball(p, (.030, .026, .022), "U", 8)
    q.ribbon([L.at(.655, -60, .02), L.at(.63, 0, .035), L.at(.60, 60, .03)], [.035, .042, .04], .018, "C", (0, 0, .62), 10, 12, .08)
    rings(q, L, .625, .016, .024, "C")
    q.plate([(-.045, -.04), (.045, -.04), (.045, .04), (-.045, .04)], L.at(.625, 0, .045), (1, 0, 0), (0, 0, 1), .018, "T")
    q.ball((0, -.115, 1.18), (.018, .012, .024), "G", 10)
    rings(q, L, 1.165, .010, .005, "T")
    q.done()
    L.limbs("S", "L", .30, "D", "L", "T")
    L.puff(.15, .40, .125, "U", "T")
    q = L.part("Cuffs", w_arm)
    for s in (-1, 1):
        q.grid(lambda u, v: (lambda r: V((s * (.60 + .11 * v), r * math.cos(u * TAU), 1.11 + r * math.sin(u * TAU))))(.052 + .040 * v + .008 * v * math.cos(9 * u * TAU)), 40, 5, lambda u, v: "T" if v > .8 else "A", thick=.008)
    q.done()
    L.skirt("Skirt", [(.61, .235), (.50, .335), (.38, .39), (.28, .43)], "A", "T", (11, .030), 0, hem_v=.93)
    L.skirt("Ruffle", [(.50, .30), (.36, .37), (.25, .42), (.215, .445)], "U", None, (18, .024), 0)
    L.skirt("Coat_Tails", [(.625, .255), (.50, .375), (.30, .485), (.12, .56), (.06, .58)], "A", "T", (7, .022), 74, hem_v=.955)
    q = L.part("Sash", w_skirt)
    bow(q, (-.275, -.09, .60), .10, "C", "T", (0, -1, 0), .30)
    q.done()
    q = L.hair("curtain", .92, .035, 1.6, 1.12, .02, 11, None, 66, layers=2, hat=1.86)
    for i in range(13):                                                     # tumbling ringlets
        t = i / 6 - 1
        a = RAD(90 + t * 122)
        c, n = math.cos(a), math.sin(a)
        L.ringlet(q, (c * .46, n * .46 + .01, 1.56), (c * (.44 if abs(t) > .5 else .33), max(n * .40, -.24) if abs(t) > .5 else max(n * .34, .22), .98 + .10 * abs(t) - .07 * (i % 2)), .058, .046, 4, i * 1.9)
    for s in (-1, 1):
        q.tube([(s * .44 + .034 * math.cos(a), -.10, 1.40 + .034 * math.sin(a)) for a in (i * TAU / 14 for i in range(14))], .008, "T", 6, 0, True)
    q.done()
    return L


def plague():
    L = Lady("Plague_Doctor_F", {"Lantern_Cane": None, "Flask": None, "Hat": fit(.80, -.02, -7)},
             dict(A=(.085, .035, .15), C=(.035, .016, .062), D=(.016, .012, .024), T=(.70, .43, .20), L=(.19, .075, .05), H=(.022, .013, .028), U=(.74, .66, .54), B=(.42, .035, .10)))
    L.face((.36, .03, .07), (.72, .24, .22))
    L.torso(lambda d, z: "U" if z > 1.00 and abs(d) < 34 else "A" if z > .95 else "L" if abs(d) > 11 else "D")
    q = L.part("Corset", w_torso)
    lacing(q, L, "U", .655, .93, 6, 10, .010)
    for s in (-1, 1):
        for d in (13, 40, 70, 110, 150):
            q.tube([L.at(z, s * d, .008) for z in (.655, .72, .80, .88, .945)], .007, "T" if d == 13 else "D", 6, 12)
    rings(q, L, .952, .008, .010, "T")
    for j in range(4):                                                      # cravat
        q.ribbon([(0, -.10, 1.20 - .045 * j), (0, -.20 - .01 * j, 1.17 - .05 * j), (0, -.235, 1.10 - .045 * j)], [.05, .075 - .006 * j, .06], .012, "U", (0, 0, 1.6), 10, 8, .25)
    q.ball((0, -.135, 1.195), (.028, .020, .032), "G", 12)
    rings(q, L, .632, .014, .024, "D")
    q.plate([(-.045, -.038), (.045, -.038), (.045, .038), (-.045, .038)], L.at(.632, 0, .044), (1, 0, 0), (0, 0, 1), .018, "T")
    for i, (d, k) in enumerate(((-58, "G"), (-38, "B"), (40, "G"))):            # potion vials on the belt
        p = L.at(.60, d, .06)
        q.tube([p + V((0, 0, -.07)), p], [.026, .026], k, 10); q.tube([p, p + V((0, 0, .03))], [.026, .012], "U", 10); q.ball(p + V((0, 0, .04)), .015, "L", 8)
    q.done()
    L.limbs("A", "D", .30, "D", "L", "T")
    L.skirt("Skirt", [(.63, .232), (.52, .34), (.38, .41), (.20, .47), (.085, .52)], "A", "T", (9, .028), 0, hem_v=.97)
    L.skirt("Skirt_Tier", [(.635, .24), (.54, .345), (.44, .40), (.33, .445)], "C", "T", (13, .026), 0, scallop=.04, hem_v=.94)
    L.skirt("Lace_Hem", [(.25, .42), (.12, .49), (.05, .525)], "U", None, (20, .018), 0)
    q = L.part("Capelet", lambda p: {**{k: v * SS(.42, .16, abs(p.x)) for k, v in {"chest": 1}.items()}, ("upperarm.l" if p.x > 0 else "upperarm.r"): 1 - SS(.42, .16, abs(p.x))})
    def cape(u, v):
        a = RAD(-90 + 12 + 336 * u)
        z, r = spline([(1.215, .10), (1.205, .20), (1.13, .335), (1.03, .385)], v)
        r += .014 * v * math.cos(14 * a)
        return V((r * 1.02 * math.cos(a), r * .72 * math.sin(a), z - .03 * abs(math.sin(7 * a)) * v ** 3))
    q.grid(cape, 72, 10, lambda u, v: "T" if v > .92 or u < .015 or u > .985 else "C", closed=False, thick=.012)
    q.done()
    q = L.part("Hip_Mask", w_skirt)                                          # the beak mask, carried at her side
    c = V((.33, -.17, .47)); d = V((.55, -.80, -.22)).normalized()
    q.ball(c, (.075, .070, .080), "U", 14)
    q.tube([c + d * .03, c + d * .11, c + d * .19 + V((0, 0, -.02)), c + d * .25 + V((0, 0, -.06))], [.056, .042, .024, .003], "U", 10, 10)
    u = d.cross(V((0, 0, 1))).normalized()
    for s in (-1, 1):
        q.tube([c + d * .045 + u * s * .035 + V((0, 0, .040)), c + d * .078 + u * s * .040 + V((0, 0, .046))], .026, "T", 12)
        q.ball(c + d * .078 + u * s * .040 + V((0, 0, .046)), .019, "G", 8)
    q.done()
    q = L.hair("curtain", 1.10, .03, 1.2, 1.05, .03, 11, 1.20, 68, hat=1.88)
    pts = [(-.30, .30, 1.42), (-.42, .08, 1.28), (-.38, -.22, 1.12), (-.30, -.36, .98), (-.27, -.37, .82)]
    L.braid(q, pts, .10, "H", 12)
    bow(q, (-.27, -.40, .84), .075, "B", "T", (0, -1, 0), .14)
    q.done()
    q = L.part("Hat_Roses", w_bone("head"), True)
    for x, z, r in ((.38, 1.985, .085), (.27, 1.975, .060), (.46, 1.96, .055)):
        p = V((x, -.30 - (.42 - x) * .5, z + .02))
        q.flower(p, (.5, -.85, .25), r, "B", "T", 6)
        q.flower(p + V((.01, -.02, .008)), (.5, -.85, .25), r * .55, "B", "T", 5)
    q.done()
    return L


def archer():
    L = Lady("Archer_F", {"Longbow": None, "Arrow": None, "Leaf_Circlet": fit(.80), "Quiver": Matrix.Translation((0, .082, .16)) @ Matrix.Diagonal((.84, .909, .84, 1))},
             dict(A=(.022, .165, .11), C=(.012, .085, .070), T=(.80, .56, .20), L=(.20, .085, .035), H=(.44, .135, .025), U=(.76, .70, .54), D=(.05, .032, .022), B=(.24, .40, .07)))
    L.face((.54, .12, .09), (.88, .34, .22))
    L.torso(lambda d, z: "S" if z > 1.05 else "U" if z > .985 and abs(d) < 60 else "A" if z > .62 else "L")
    q = L.part("Leaf_Bodice", w_torso)
    leaf = [(0, 0), (.036, .05), (.030, .11), (0, .17), (-.030, .11), (-.036, .05)]
    for j, (z, n, k) in enumerate(((.80, 12, "A"), (.70, 12, "C"))):
        for i in range(n):
            d = (i + .5 * (j % 2)) * 360 / n - 180
            p, p2 = L.at(z, d, .010), L.at(z + .10, d, .010)
            up = (p2 - p).normalized()
            o = (L.at(z + .05, d, .06) - L.at(z + .05, d, 0)).normalized()
            q.plate([(x * 1.15, y * .95) for x, y in leaf], p, up.cross(o), up, .010, k, 1.5)
    for s in (-1, 1):                                                        # gold vines
        q.tube([L.at(.66, s * 3, .016), L.at(.74, s * 16, .018), L.at(.84, s * 8, .020), L.at(.93, s * 22, .016), L.at(1.0, s * 40, .014), L.at(1.05, s * 62, .012)], [.008, .008, .008, .008, .007, .003], "T", 7, 24)
    rings(q, L, 1.052, .008, .012, "T")
    q.ball(L.at(1.045, 0, .016), (.026, .018, .032), "G", 10)
    rings(q, L, .628, .014, .022, "L")
    q.ball(L.at(.628, 0, .036), (.036, .020, .036), "T", 12)
    q.done()
    L.limbs("S", "L", .36, "S", "L", "T")
    q = L.part("Petal_Skirt", w_skirt)                                       # long leaves, layered
    for j, (n, ln, r0, r1, k, z0) in enumerate(((11, .36, .30, .47, "C", .60), (11, .28, .30, .43, "A", .605), (9, .17, .27, .375, "B", .615))):
        for i in range(n):
            a = RAD((i + .5 * (j % 2)) * 360 / n - 90)
            o = V((math.cos(a), .92 * math.sin(a), 0))
            w = .118 if j < 2 else .095
            q.ribbon([o * .22 + V((0, 0, z0)), o * r0 + V((0, 0, z0 - ln * .25)), o * (r0 + r1) * .5 + V((0, 0, z0 - ln * .62)), o * r1 + V((0, 0, z0 - ln)), o * (r1 + .03) + V((0, 0, z0 - ln - .06))],
                     [w * .55, w * .95, w, w * .55, .004], .011, k, lambda p: V((p.x, p.y, .10)), 10, 10, .22)
    q.done()
    q = L.part("Sleeves", w_arm)
    for s in (-1, 1):
        for i in range(5):                                                    # leaf shoulders, off the neck
            a = RAD(-70 + i * 35)
            d = V((s * .55, math.sin(a) * .65, 0))
            q.ribbon([V((s * .185, math.sin(a) * .085, 1.175)), V((s * .25, math.sin(a) * .125, 1.185 - .03 * abs(math.sin(a)))), V((s * .33, math.sin(a) * .13, 1.15 - .05 * abs(math.sin(a))))], [.03, .048, .004], .010, "A" if i % 2 else "B", (s * .25, 0, 1.05), 8, 8, .2)
        q.grid(lambda u, v: (lambda r: V((s * (.50 + .20 * v), r * math.cos(u * TAU), 1.11 + r * math.sin(u * TAU))))(.066 - .014 * v), 16, 6, "L", thick=.008)
        for x, r in ((.505, .072), (.695, .058)):
            q.tube([(s * x, r * math.cos(a), 1.11 + r * math.sin(a)) for a in (i * TAU / 16 for i in range(16))], .009, "T", 7, 0, True)
    q.done()
    q = L.part("Cloak", lambda p: {"chest": 1 - .4 * SS(.8, .3, p.z), "hips": .4 * SS(.8, .3, p.z)})
    def cloak(u, v):
        a = RAD(18 + 144 * u)
        z, r = spline([(1.17, .20), (1.05, .27), (.75, .33), (.42, .40), (.20, .46)], v)
        r += .022 * v * math.cos(9 * a)
        return V((r * math.cos(a) * (.95 + .1 * v), r * math.sin(a) * .95 + .03, z - .07 * abs(math.sin(4.5 * a)) * v ** 4))
    q.grid(cloak, 48, 14, lambda u, v: "T" if v > .955 else "C", closed=False, thick=.012)
    q.done()
    q = L.hair("center", .60, .045, 1.8, 1.05, .02, 11, 1.06, 66)
    for s in (-1, 1):                                                        # braids gathered at the back
        L.braid(q, [skull(-90 + s * 60, 62, 1.12), skull(-90 + s * 95, 64, 1.13), skull(-90 + s * 135, 68, 1.14), skull(90 - s * 6, 74, 1.16)], .062, "H", 9)
    p = skull(90, 74, 1.18)
    q.flower(p, (0, 1, 0), .08, "U")
    for az, r in ((-32, .05), (-20, .038)):
        p = skull(az, 70, 1.16)
        q.flower(p, p - MID, r, "U")
    q.done()
    return L


ALL = (samurai, necromancer, dragoon, corsair, plague, archer)
