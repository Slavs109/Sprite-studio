"""Full-body clips. Every channel is a short list of (time 0..1, value) keys, eased between keys; angles are degrees from the
painted pose (negative lifts an arm forward), lengths are pixels of the 256 cell, feet move against the ground, "tool" is the
direction a tool points in the world (0 up, 90 forward, 180 down). python3 build.py writes them to clips.json."""
import math


def K(*a):
    return [[round(t, 3), round(float(v), 3)] for t, v in a]


def wave(amp, phase=0., mid=0., n=8, cycles=1):
    return [[round(i / n, 3), round(mid + amp * math.sin(2 * math.pi * (cycles * i / n + phase)), 3)] for i in range(n + 1)]


def step(reach, lift, stance=.5, phase=0., bias=0., n=16, toe=24):
    """A foot: on the ground it moves back at one even speed (so it does not slide), then swings forward."""
    X, Y, A = [], [], []
    for i in range(n + 1):
        p = (i / n + phase) % 1.
        if p < stance:
            x, y, a = reach * (1 - 2 * p / stance), 0., 0.
        else:
            q = (p - stance) / (1 - stance)
            s = q * q * (3 - 2 * q)
            x, y, a = reach * (-1 + 2 * s), -lift * math.sin(math.pi * q), toe * math.sin(math.pi * q) * (1 - 1.7 * q)
        X.append([round(i / n, 4), round(x + bias, 3)])
        Y.append([round(i / n, 4), round(y, 3)])
        A.append([round(i / n, 4), round(a, 3)])
    return X, Y, A


def clip(dur, ch, loop=True, **o):
    return {'dur': dur, 'loop': loop, **o, 'ch': ch}


def walk(dur, reach, lift, stance, bounce, lean, arms, bend=0.):
    lx, ly, la = step(reach, lift, stance, 0., 9)
    rx, ry, ra = step(reach, lift, stance, .5, -9)
    up = -.04 if stance >= .5 else .12
    return clip(dur, dict(
        foot_l_x=lx, foot_l_y=ly, foot_l_a=la, foot_r_x=rx, foot_r_y=ry, foot_r_a=ra,
        pelvis_y=wave(bounce, .25 + up, bounce * .4, 16, 2), pelvis=wave(2.4, .25), spine=K((0, lean), (1, lean)), chest=wave(3.2, .75), head=wave(1.8, .3, -lean * .8, 8, 2),
        arm_l=wave(arms, .75, -6), fore_l=wave(arms * .4, .7, -8 - bend), arm_r=wave(arms, .25, 6 if not bend else 0), fore_r=wave(arms * .4, .2, -8 - bend),
        tool=wave(6, .25, 22), scale_y=wave(.012, .1, 1, 8, 2)), stride=round(2 * reach / stance, 2), move=True)


H = {}
H['idle'] = clip(2.8, dict(pelvis_y=wave(.9, 0, .9), chest=wave(.9, .1), spine=wave(.6, 0), head=wave(1.2, .35), arm_l=wave(2, .2), arm_r=wave(2, .7, 2), fore_l=wave(2, .1), fore_r=wave(2, .6), tool=wave(1.5, .5, 14), scale_y=wave(.008, .25, 1), gaze=K((0, 0), (.3, 0), (.36, 2), (.62, 2), (.68, -1), (.9, 0), (1, 0))))
H['walk'] = walk(.72, 13, 9, .52, 2.0, 3, 24)
H['run'] = walk(.46, 20, 15, .36, 4.2, 9, 40, 38)
c = walk(.86, 11, 7, .54, 1.8, -4, 5)
c['ch'].update(arm_l=wave(2, .1, -58), fore_l=wave(2, 0, -46), arm_r=wave(2, .1, 8), fore_r=wave(2, 0, -14), tool=wave(1.5, .2, 0, 8, 2), hand_r=K((0, 0), (1, 0)))
H['carry'] = dict(c, gear='basket', two=True)
H['dig'] = clip(1.5, dict(
    spine=K((0, 2), (.22, -6), (.38, 17), (.5, 19), (.68, 8), (.82, -8), (1, 2)), chest=K((0, 2), (.22, -4), (.4, 9), (.68, 2), (.82, -8), (1, 2)), head=K((0, 0), (.3, 4), (.45, -8), (.8, 4), (1, 0)),
    pelvis_y=K((0, 1), (.2, -1), (.4, 9), (.52, 10), (.8, 1), (1, 1)), pelvis_x=K((0, 0), (.22, -4), (.42, 5), (.8, -3), (1, 0)),
    arm_r=K((0, -20), (.22, -62), (.4, -14), (.52, -16), (.8, -70), (1, -20)), fore_r=K((0, -20), (.22, -34), (.4, -8), (.55, -34), (.8, -30), (1, -20)),
    arm_l=K((0, -50), (.22, -66), (.4, -46), (.8, -80), (1, -50)), fore_l=K((0, -30), (.4, -16), (.8, -40), (1, -30)),
    tool=K((0, 118), (.22, 146), (.38, 154), (.52, 138), (.66, 100), (.82, 52), (1, 118)), foot_l_x=K((0, 8), (1, 8)), foot_l_y=K((0, 0), (.14, 0), (.26, -9), (.38, 0), (1, 0)), strike=K((0, 0), (.24, 0), (.38, 1), (.5, 1), (.62, 0), (1, 0))), gear='shovel', two=True, target=[108, 6], hit=.39, dust='earth')
H['hoe'] = clip(1.1, dict(
    spine=K((0, -8), (.18, -10), (.42, 16), (.62, 12), (1, -8)), chest=K((0, -5), (.2, -7), (.42, 8), (.65, 4), (1, -5)), head=K((0, 4), (.42, -8), (1, 4)), pelvis_y=K((0, 0), (.42, 6), (.62, 4), (1, 0)), pelvis_x=K((0, -3), (.42, 3), (.65, -2), (1, -3)),
    arm_r=K((0, -96), (.18, -108), (.42, -30), (.62, -22), (1, -96)), fore_r=K((0, -30), (.42, -12), (.62, -30), (1, -30)), arm_l=K((0, -96), (.18, -106), (.42, -52), (.62, -46), (1, -96)), fore_l=K((0, -20), (.42, -10), (1, -20)),
    tool=K((0, 6), (.18, -12), (.42, 112), (.62, 118), (1, 6)), foot_l_x=K((0, 9), (1, 9)), strike=K((0, 0), (.24, 0), (.42, 1), (.55, .8), (.7, 0), (1, 0))), gear='hoe', two=True, target=[118, 2], hit=.42, dust='earth')
H['hammer'] = clip(.86, dict(
    spine=K((0, -5), (.2, -8), (.46, 11), (.6, 8), (1, -5)), chest=K((0, -5), (.2, -8), (.46, 8), (1, -5)), head=K((0, 3), (.46, -5), (1, 3)), pelvis_y=K((0, 0), (.2, -1), (.46, 4), (1, 0)),
    arm_r=K((0, -112), (.2, -128), (.46, -44), (.58, -52), (1, -112)), fore_r=K((0, -44), (.2, -52), (.46, -6), (1, -44)), hand_r=K((0, -10), (.46, 8), (1, -10)), arm_l=K((0, -40), (.46, -30), (1, -40)), fore_l=K((0, -60), (1, -60)),
    tool=K((0, -18), (.2, -34), (.46, 98), (.56, 80), (.7, 40), (1, -18)), strike=K((0, 0), (.3, 0), (.46, 1), (.54, .6), (.7, 0), (1, 0)), foot_l_x=K((0, 6), (1, 6))), gear='hammer', target=[116, -58], hit=.46, dust='spark')
H['chop'] = clip(1.05, dict(
    spine=K((0, -4), (.26, -11), (.48, 12), (.66, 8), (1, -4)), chest=K((0, -6), (.26, -14), (.48, 12), (1, -6)), head=K((0, 4), (.26, 9), (.48, -8), (1, 4)), pelvis_x=K((0, -2), (.26, -6), (.48, 6), (1, -2)), pelvis_y=K((0, 2), (.48, 5), (1, 2)),
    arm_r=K((0, -84), (.26, -118), (.48, -58), (.62, -56), (1, -84)), fore_r=K((0, -36), (.26, -48), (.48, -4), (1, -36)), arm_l=K((0, -92), (.26, -112), (.48, -78), (1, -92)), fore_l=K((0, -30), (.48, -6), (1, -30)),
    tool=K((0, 6), (.26, -42), (.48, 84), (.62, 80), (.8, 40), (1, 6)), foot_l_x=K((0, 10), (1, 10)), foot_r_x=K((0, -4), (1, -4)), strike=K((0, 0), (.34, 0), (.48, 1), (.62, .9), (.74, 0), (1, 0))), gear='axe', two=True, target=[132, -66], hit=.48, dust='wood')
H['mine'] = clip(1.1, dict(
    spine=K((0, -8), (.24, -13), (.46, 17), (.62, 13), (1, -8)), chest=K((0, -6), (.24, -11), (.46, 12), (1, -6)), head=K((0, 6), (.24, 9), (.46, -10), (1, 6)), pelvis_y=K((0, 1), (.24, -2), (.46, 8), (.62, 7), (1, 1)), pelvis_x=K((0, -3), (.24, -5), (.46, 4), (1, -3)),
    arm_r=K((0, -122), (.24, -146), (.46, -46), (.62, -44), (1, -122)), fore_r=K((0, -34), (.24, -42), (.46, -6), (1, -34)), arm_l=K((0, -122), (.24, -140), (.46, -66), (1, -122)), fore_l=K((0, -20), (.46, -4), (1, -20)),
    tool=K((0, -20), (.24, -52), (.46, 116), (.62, 112), (.8, 40), (1, -20)), foot_l_x=K((0, 10), (1, 10)), foot_r_x=K((0, -5), (1, -5)), strike=K((0, 0), (.32, 0), (.46, 1), (.62, .9), (.76, 0), (1, 0))), gear='pickaxe', two=True, target=[118, -22], hit=.46, dust='stone')
H['saw'] = clip(.8, dict(
    spine=wave(7, .75, 12), chest=wave(4, .75, 4), head=wave(2, .25, -8), pelvis_x=wave(3, .75), pelvis_y=wave(1, 0, 6), arm_r=wave(26, .25, -46), fore_r=wave(20, .75, -30), arm_l=K((0, -58), (1, -58)), fore_l=wave(3, .5, -26),
    tool=wave(4, 0, 108), foot_l_x=K((0, 10), (1, 10)), foot_r_x=K((0, -4), (1, -4))), gear='saw', hit=.25, dust='wood')
H['water'] = clip(2.2, dict(
    spine=K((0, 3), (.3, 9), (.75, 9), (1, 3)), chest=wave(2, 0, 3), head=K((0, 0), (.3, 6), (.75, 5), (1, 0)), pelvis_y=wave(1, 0, 2), arm_r=K((0, -34), (.3, -52), (.5, -46), (.75, -56), (1, -34)), fore_r=K((0, -20), (.3, -28), (.75, -28), (1, -20)),
    arm_l=K((0, -28), (.3, -40), (1, -28)), fore_l=K((0, -24), (1, -24)), tool=K((0, 2), (.28, 38), (.5, 44), (.75, 38), (1, 2)), foot_l_x=K((0, 5), (1, 5))), gear='watering_can', emit=[.26, .8, 'water'])
H['plant'] = clip(2.0, dict(
    spine=K((0, 4), (.3, 22), (.6, 24), (.85, 8), (1, 4)), chest=K((0, 2), (.3, 12), (.6, 13), (1, 2)), head=K((0, 0), (.3, 4), (.6, 2), (1, 0)), pelvis_y=K((0, 1), (.3, 15), (.62, 16), (.88, 3), (1, 1)), pelvis_x=K((0, 0), (.3, -5), (.6, -5), (1, 0)),
    arm_l=K((0, -44), (.18, -66), (.34, -40), (.46, -52), (.58, -38), (.8, -60), (1, -44)), fore_l=K((0, -50), (.34, -10), (.46, -26), (.58, -8), (1, -50)), arm_r=K((0, -30), (.3, -34), (.6, -34), (1, -30)), fore_r=K((0, -46), (1, -46)),
    tool=K((0, 8), (.12, 34), (.22, 8), (1, 8)), foot_l_x=K((0, 12), (1, 12)), foot_r_x=K((0, -8), (1, -8))), gear='seed_bag', hit=.4, dust='seed')
H['harvest'] = clip(1.3, dict(
    spine=K((0, 12), (.25, 9), (.5, 22), (.7, 18), (1, 12)), chest=K((0, 6), (.25, 0), (.5, 13), (1, 6)), head=K((0, -4), (.5, -8), (1, -4)), pelvis_y=K((0, 9), (.5, 13), (1, 9)),
    arm_r=K((0, -54), (.25, -84), (.5, -34), (.7, -38), (1, -54)), fore_r=K((0, -30), (.25, -40), (.5, -8), (1, -30)), arm_l=K((0, -52), (.4, -58), (.6, -48), (.8, -74), (1, -52)), fore_l=K((0, -18), (.6, -10), (.8, -46), (1, -18)),
    tool=K((0, 74), (.25, 34), (.5, 112), (.7, 104), (1, 74)), foot_l_x=K((0, 11), (1, 11)), foot_r_x=K((0, -7), (1, -7))), gear='sickle', hit=.5, dust='leaf')
H['cook'] = clip(1.6, dict(
    spine=wave(2, 0, 6), chest=wave(2, .2, 3), head=wave(2, .5, 4), pelvis_y=wave(.8, 0, 1, 8, 2), arm_r=wave(10, 0, -50), fore_r=wave(16, .25, -34), arm_l=wave(3, .1, -34), fore_l=K((0, -66), (1, -66)), tool=wave(18, .25, 128), foot_l_x=K((0, 5), (1, 5))), gear='ladle', emit=[0, 1, 'steam'])
H['fish'] = clip(4.0, dict(
    spine=K((0, -2), (.08, -9), (.16, 7), (.25, 2), (.78, 2), (.84, -10), (.93, -7), (1, -2)), chest=K((0, 0), (.08, -8), (.16, 6), (.25, 1), (.78, 1), (.84, -8), (1, 0)), head=K((0, 0), (.3, 5), (.78, 5), (.84, -3), (1, 0)), pelvis_y=wave(1, 0, 1.5),
    arm_r=K((0, -40), (.08, -100), (.16, -52), (.25, -44), (.5, -46), (.78, -44), (.84, -92), (.93, -78), (1, -40)), fore_r=K((0, -34), (.08, -56), (.16, -14), (.25, -28), (.78, -28), (.84, -48), (1, -34)), arm_l=K((0, -44), (.78, -44), (.84, -70), (1, -44)), fore_l=K((0, -58), (1, -58)),
    tool=K((0, 34), (.08, -38), (.16, 74), (.25, 56), (.5, 59), (.78, 56), (.84, 6), (.93, 14), (1, 34)), foot_l_x=K((0, 7), (1, 7))), gear='fishing_rod', two=True, line=[.14, .9])
H['eat'] = clip(1.5, dict(
    spine=wave(1, 0, 1), head=K((0, 0), (.28, 5), (.4, 3), (.7, 0), (1, 0)), chest=K((0, 0), (.3, 2), (1, 0)), pelvis_y=wave(.7, 0, .7), arm_r=K((0, -44), (.26, -84), (.4, -82), (.62, -48), (1, -44)), fore_r=K((0, -56), (.26, -86), (.4, -84), (.62, -60), (1, -56)),
    arm_l=K((0, -20), (1, -20)), fore_l=K((0, -56), (1, -56)), feed=K((0, 0), (.24, 1), (.42, 1), (.62, 0), (1, 0)), tool=K((0, 10), (.26, -14), (.62, 8), (1, 10)), jaw=K((0, .1), (.2, .3), (.29, 1), (.38, .1), (.48, .55), (.56, .1), (.66, .5), (.74, .1), (.84, .4), (1, .1))), gear='bread')
H['drink'] = clip(2.2, dict(
    spine=K((0, 0), (.3, -5), (.6, -7), (.8, 0), (1, 0)), head=K((0, 0), (.3, -9), (.6, -15), (.78, 0), (1, 0)), chest=K((0, 0), (.6, -4), (1, 0)), pelvis_y=wave(.7, 0, .7), arm_r=K((0, -40), (.26, -82), (.6, -92), (.8, -46), (1, -40)), fore_r=K((0, -52), (.26, -80), (.6, -88), (.8, -56), (1, -52)),
    arm_l=wave(1.5, 0, -4), feed=K((0, 0), (.24, 1), (.62, 1), (.8, 0), (1, 0)), tool=K((0, 0), (.22, -8), (.34, -44), (.6, -72), (.78, -4), (1, 0)), jaw=K((0, 0), (.24, .2), (.32, .6), (.6, .6), (.7, .1), (1, 0)), blink=K((0, 0), (.3, 0), (.38, .8), (.6, .8), (.7, 0), (1, 0))), gear='mug')
H['sleep'] = clip(3.6, dict(
    root=K((0, -84), (1, -84)), root_x=K((0, 92), (1, 92)), root_y=wave(1.2, 0, -62), pelvis_y=K((0, 0), (1, 0)), chest=wave(1.4, 0, 2), head=wave(1.2, .1, 5), arm_l=K((0, -22), (1, -22)), fore_l=wave(2, 0, -64), arm_r=K((0, 4), (1, 4)), fore_r=K((0, -6), (1, -6)), foot_l_x=K((0, 10), (1, 10)), foot_l_y=K((0, -6), (1, -6)), foot_r_x=K((0, -8), (1, -8)), blink=K((0, 1), (1, 1)), jaw=wave(.16, 0, .2), scale_x=wave(.016, 0, 1), tool=K((0, 90), (1, 90))), empty=True, still=True, emit=[0, 1, 'zzz'])
H['sit'] = clip(3.0, dict(
    pelvis_y=wave(.6, 0, 25), pelvis_x=K((0, -8), (1, -8)), spine=wave(1, 0, -3), chest=wave(1.2, .1), head=wave(1.8, .4, 2), arm_l=wave(1.5, .2, -34), fore_l=K((0, -34), (1, -34)), arm_r=wave(1.5, .6, -16), fore_r=K((0, -34), (1, -34)), foot_l_x=K((0, 34), (1, 34)), foot_r_x=K((0, 22), (1, 22)), foot_l_y=K((0, -7), (1, -7)), foot_r_y=K((0, -5), (1, -5)), foot_l_a=K((0, -28), (1, -28)), foot_r_a=K((0, -28), (1, -28)), tool=K((0, 30), (1, 30))))
H['talk'] = clip(2.4, dict(
    spine=wave(1.4, 0, 1), chest=wave(2, .2), head=K((0, 0), (.15, 4), (.3, -2), (.5, 3), (.7, -3), (.85, 2), (1, 0)), pelvis_y=wave(1, 0, 1), pelvis_x=wave(1.4, .1), arm_r=K((0, -16), (.2, -58), (.35, -42), (.5, -66), (.7, -24), (1, -16)), fore_r=K((0, -18), (.2, -62), (.35, -30), (.5, -58), (.7, -30), (1, -18)), hand_r=wave(14, 0, 0, 8, 2),
    arm_l=K((0, -4), (.4, -10), (.65, -46), (.82, -34), (1, -4)), fore_l=K((0, -10), (.4, -16), (.65, -54), (1, -10)), tool=wave(5, 0, 14), jaw=K((0, .1), (.06, .8), (.12, .2), (.2, .9), (.27, .1), (.34, .6), (.42, .9), (.5, .1), (.58, .7), (.64, .2), (.72, .9), (.8, .1), (.88, .5), (1, .1))), empty=True)
H['wave'] = clip(1.2, dict(
    spine=wave(1.6, 0, -2), chest=wave(2, .1, -2), head=wave(3, .1, 3), pelvis_y=wave(1, 0, 1, 8, 2), arm_r=wave(5, 0, -88), fore_r=wave(20, .1, -34, 8, 2), hand_r=wave(12, .2, 0, 8, 2), arm_l=wave(2, .2), jaw=K((0, .5), (.3, .8), (.6, .4), (1, .5)), tool=K((0, 14), (1, 14))), empty=True)
H['dance'] = clip(1.6, dict(
    pelvis_x=wave(7, 0), pelvis_y=wave(4, .75, 4, 16, 2), pelvis=wave(6, 0), spine=wave(7, .5), chest=wave(5, .6), head=wave(6, .1), arm_l=wave(48, .1, 40), fore_l=wave(26, .3, 30), arm_r=wave(44, .6, -56), fore_r=wave(24, .8, -32),
    foot_l_y=K((0, 0), (.06, 0), (.22, -13), (.4, 0), (1, 0)), foot_l_x=K((0, 4), (.22, 12), (.4, 4), (1, 4)), foot_r_y=K((0, 0), (.56, 0), (.72, -13), (.9, 0), (1, 0)), foot_r_x=K((0, -4), (.56, -4), (.72, -12), (.9, -4), (1, -4)), jaw=wave(.3, 0, .4, 8, 2), blink=K((0, 0), (.45, 0), (.5, .9), (.7, .9), (.75, 0), (1, 0)), tool=wave(26, 0, 0)), empty=True)
H['cheer'] = clip(.9, dict(
    pelvis_y=K((0, 6), (.2, 8), (.45, -16), (.6, -13), (.85, 7), (1, 6)), foot_l_y=K((0, 0), (.22, 0), (.45, -15), (.6, -13), (.82, 0), (1, 0)), foot_r_y=K((0, 0), (.22, 0), (.45, -13), (.6, -12), (.82, 0), (1, 0)), spine=K((0, 5), (.45, -6), (1, 5)), head=K((0, 4), (.45, -8), (1, 4)), arm_l=K((0, 62), (.45, 108), (1, 62)), fore_l=K((0, 44), (.45, 6), (1, 44)), arm_r=K((0, -66), (.45, -104), (1, -66)), fore_r=K((0, -44), (.45, -6), (1, -44)), jaw=K((0, .5), (.45, 1), (1, .5)), tool=K((0, 10), (1, 10))))
H['hurt'] = clip(.5, dict(
    pelvis_x=K((0, 0), (.2, -13), (.6, -8), (1, 0)), pelvis_y=K((0, 0), (.2, 5), (1, 0)), spine=K((0, 0), (.2, -16), (.6, -8), (1, 0)), chest=K((0, 0), (.2, -9), (1, 0)), head=K((0, 0), (.14, -16), (.4, 11), (1, 0)), arm_l=K((0, 0), (.2, -56), (1, 0)), fore_l=K((0, 0), (.2, -38), (1, 0)), arm_r=K((0, 0), (.2, -64), (1, 0)), fore_r=K((0, 0), (.2, -30), (1, 0)), foot_l_x=K((0, 0), (.25, -10), (1, 0)), foot_l_y=K((0, 0), (.14, -7), (.3, 0), (1, 0)), blink=K((0, 0), (.1, 1), (.7, 1), (.9, 0), (1, 0)), jaw=K((0, 0), (.1, .9), (.6, .5), (1, 0)), tool=K((0, 14), (.2, -30), (1, 14))), False)
H['attack'] = clip(.52, dict(
    spine=K((0, 0), (.28, -13), (.5, 15), (.7, 10), (1, 0)), chest=K((0, 0), (.28, -12), (.5, 13), (1, 0)), head=K((0, 0), (.28, 7), (.5, -9), (1, 0)), pelvis_x=K((0, 0), (.28, -7), (.5, 14), (.7, 11), (1, 0)), pelvis_y=K((0, 0), (.28, 2), (.5, 7), (1, 0)),
    arm_r=K((0, -20), (.28, -142), (.5, -50), (.7, -30), (1, -20)), fore_r=K((0, -10), (.28, -46), (.5, 0), (1, -10)), arm_l=K((0, 0), (.28, -34), (.5, 24), (1, 0)), fore_l=K((0, 0), (.28, -40), (1, 0)), tool=K((0, 20), (.28, -62), (.4, 20), (.5, 104), (.7, 128), (1, 20)),
    foot_l_x=K((0, 0), (.28, 2), (.44, 20), (.75, 18), (1, 0)), foot_l_y=K((0, 0), (.3, -7), (.44, 0), (.8, -4), (1, 0)), foot_r_x=K((0, 0), (.5, -6), (1, 0)), jaw=K((0, 0), (.4, .7), (.7, .2), (1, 0))), False, gear='sword', hit=.48)
H['block'] = clip(1.6, dict(spine=wave(1, 0, 6), chest=wave(1, .2, 3), head=wave(1, .3, -3), pelvis_y=wave(1, 0, 9), pelvis_x=K((0, -3), (1, -3)), arm_l=wave(2, .1, -72), fore_l=wave(2, 0, -26), arm_r=wave(2, .1, -8), fore_r=K((0, -34), (1, -34)), tool=wave(3, 0, -16), foot_l_x=K((0, 12), (1, 12)), foot_r_x=K((0, -8), (1, -8))), gear='sword', off='shield')
H['shoot'] = clip(1.5, dict(
    spine=K((0, 0), (.55, -5), (.7, -2), (1, 0)), chest=K((0, 0), (.55, -4), (1, 0)), head=K((0, 0), (.5, -1), (1, 0)), pelvis_y=wave(.6, 0, 3), pelvis_x=K((0, 0), (.55, -3), (1, 0)), arm_r=K((0, -34), (.2, -58), (.8, -58), (1, -34)), fore_r=K((0, -8), (.2, -6), (.8, -6), (1, -8)), arm_l=K((0, -30), (.2, -70), (.55, -48), (1, -30)), fore_l=K((0, -40), (.2, -30), (.55, -80), (1, -40)),
    tool=K((0, 20), (.2, 0), (.8, 0), (1, 20)), draw=K((0, 0), (.24, 0), (.55, 1), (.68, 1), (.7, 0), (1, 0)), nock=K((0, 0), (.2, 0), (.21, 1), (.69, 1), (.7, 0), (1, 0)), foot_l_x=K((0, 8), (1, 8)), foot_r_x=K((0, -6), (1, -6))), gear='bow', hit=.7)
H['cast'] = clip(1.3, dict(
    spine=K((0, 0), (.4, -9), (.6, 9), (1, 0)), chest=K((0, 0), (.4, -6), (.6, 7), (1, 0)), head=K((0, 0), (.4, -6), (.6, 3), (1, 0)), pelvis_y=K((0, 0), (.4, -2), (.6, 4), (1, 0)), arm_r=K((0, -26), (.4, -126), (.6, -74), (.8, -70), (1, -26)), fore_r=K((0, -14), (.4, -26), (.6, -4), (1, -14)), arm_l=K((0, -6), (.4, -88), (.6, -60), (1, -6)), fore_l=K((0, -10), (.4, -40), (.6, -8), (1, -10)),
    tool=K((0, 8), (.4, -16), (.6, 46), (.8, 42), (1, 8)), foot_l_x=K((0, 0), (.6, 9), (1, 0)), jaw=K((0, 0), (.4, .5), (.6, .9), (.8, 0), (1, 0))), False, gear='magic_staff', hit=.6)
H['climb'] = clip(1.0, dict(
    spine=wave(4, 0, 2), chest=wave(3, .5), head=wave(2, 0, -8), pelvis_y=wave(3, 0, 0, 16, 2), pelvis=wave(4, 0), arm_l=wave(28, .25, -86), fore_l=wave(22, .5, -30), arm_r=wave(26, .75, -84), fore_r=wave(22, 0, -34), foot_l_x=K((0, 12), (1, 12)), foot_r_x=K((0, 2), (1, 2)),
    foot_l_y=wave(11, .75, -12), foot_r_y=wave(11, .25, -12), tool=K((0, 0), (1, 0))), empty=True, still=True)
H['jump'] = clip(.8, dict(
    pelvis_y=K((0, 0), (.2, 14), (.36, -22), (.54, -42), (.72, -18), (.82, 13), (1, 0)), foot_l_y=K((0, 0), (.24, 0), (.36, -14), (.54, -50), (.74, -8), (.8, 0), (1, 0)), foot_r_y=K((0, 0), (.24, 0), (.36, -10), (.54, -44), (.74, -8), (.8, 0), (1, 0)), foot_l_a=K((0, 0), (.3, 26), (.54, 6), (.8, 0), (1, 0)), foot_r_a=K((0, 0), (.3, 26), (.54, 6), (.8, 0), (1, 0)),
    spine=K((0, 0), (.2, 14), (.4, -5), (.82, 11), (1, 0)), head=K((0, 0), (.2, -6), (.4, -4), (.82, 6), (1, 0)), arm_l=K((0, 0), (.2, 36), (.42, 96), (.82, 14), (1, 0)), arm_r=K((0, 0), (.2, 26), (.42, -88), (.82, 10), (1, 0)), fore_l=K((0, -8), (.42, -20), (1, -8)), fore_r=K((0, -8), (.42, -20), (1, -8)), scale_y=K((0, 1), (.2, .94), (.38, 1.05), (.54, 1), (.84, .94), (1, 1)), tool=K((0, 14), (.42, -20), (1, 14))), False, air=True)
H['sweep'] = clip(1.2, dict(spine=wave(5, 0, 6), chest=wave(5, .1, 2), head=wave(2, .5), pelvis_x=wave(3, 0), pelvis_y=wave(1, 0, 2, 8, 2), arm_r=wave(20, .25, -26), fore_r=wave(6, 0, -14), arm_l=wave(14, .25, -58), fore_l=wave(6, 0, -34), tool=wave(26, 0, 4), foot_l_x=K((0, 5), (1, 5))), gear='broom', two=True, hit=.25, dust='earth')
H['read'] = clip(4.0, dict(spine=wave(.8, 0, 2), chest=wave(1, .1, 1), head=K((0, 6), (.4, 9), (.5, 6), (.9, 9), (1, 6)), pelvis_y=wave(.8, 0, .8), arm_r=wave(1, 0, -38), fore_r=wave(1, .2, -78), arm_l=wave(1, 0, -48), fore_l=K((0, -66), (.44, -66), (.5, -86), (.56, -66), (1, -66)), gaze=K((0, -1), (.4, 2), (.48, -1), (.9, 2), (1, -1)), tool=wave(1.5, 0, 0)), gear='book')
H['kneel'] = clip(2.6, dict(
    pelvis_y=wave(.5, 0, 17), pelvis_x=K((0, -4), (1, -4)), spine=wave(.8, 0, 1), chest=wave(1, .1, -2), head=wave(1.2, .3, -7), foot_l_x=K((0, 15), (1, 15)), foot_r_x=K((0, -20), (1, -20)), foot_r_a=K((0, 38), (1, 38)),
    arm_r=wave(2, .2, -64), fore_r=wave(2, .4, -14), arm_l=wave(1.5, .1, -30), fore_l=K((0, -44), (1, -44)), tool=wave(2, .3, 6)))
H['sad'] = clip(3.4, dict(
    pelvis_y=wave(1, 0, 4), spine=wave(1, 0, 8), chest=wave(1.2, .1, 6), head=K((0, 13), (.3, 16), (.45, 11), (.6, 16), (1, 13)), arm_l=wave(1.2, .2, -6), fore_l=wave(1, .3, -6), arm_r=wave(1.2, .5, -8), fore_r=wave(1, .1, -6),
    blink=K((0, 0), (.28, 0), (.32, 1), (.46, 1), (.5, 0), (1, 0)), tool=K((0, 30), (1, 30))))
H['hug'] = clip(2.8, dict(
    pelvis_y=wave(.8, 0, 1), pelvis_x=wave(1.2, .1, 3), spine=wave(1.2, 0, 5), chest=wave(1.2, .1, 3), head=wave(2, .3, 5), arm_r=wave(2, .2, -78), fore_r=wave(2, .1, -18), arm_l=wave(2, .5, -70), fore_l=wave(2, .4, -20),
    blink=K((0, 1), (.6, 1), (.66, 0), (.9, 0), (.96, 1), (1, 1))), empty=True)
H['ready'] = clip(.96, dict(
    pelvis_y=wave(1.8, 0, 5), pelvis_x=wave(1.2, .25), spine=wave(1.2, .1, 5), chest=wave(1.4, .2, 3), head=wave(1.4, .4, -5), foot_l_x=K((0, 9), (1, 9)), foot_r_x=K((0, -8), (1, -8)),
    arm_r=wave(3, .2, -26), fore_r=wave(3, .1, -26), arm_l=wave(3, .6, -22), fore_l=wave(2, .5, -36), tool=wave(3, .3, 24)))
H['crouch'] = clip(.9, dict(
    pelvis_y=wave(1, 0, 19), pelvis_x=K((0, -7), (1, -7)), spine=wave(1, .1, 17), chest=wave(1, .2, 8), head=wave(1, .4, -15), foot_l_x=K((0, 11), (1, 11)), foot_r_x=K((0, -11), (1, -11)),
    arm_r=wave(2, .2, -18), fore_r=wave(2, .1, -26), arm_l=wave(2, .6, -14), fore_l=wave(2, .5, -20), tool=wave(2, .3, 48)))
H['die'] = clip(1.0, dict(root=K((0, 0), (.25, -10), (.7, -88), (.8, -80), (1, -84)), root_x=K((0, 0), (.7, 84), (1, 88)), root_y=K((0, 0), (.3, -4), (.7, -36), (.8, -55), (1, -52)), spine=K((0, 0), (.25, -12), (.7, 5), (1, 0)), head=K((0, 0), (.2, -14), (.7, 14), (1, 4)), arm_l=K((0, 0), (.4, -96), (.8, 8), (1, 4)), arm_r=K((0, 0), (.4, -80), (.8, -110), (1, -104)), foot_l_y=K((0, 0), (.5, -18), (.8, -2), (1, 0)), blink=K((0, 0), (.3, 1), (1, 1)), jaw=K((0, 0), (.2, .8), (.7, .2), (1, .1)), tool=K((0, 14), (.4, -60), (.8, 110), (1, 100))), False, hold=True, still=True)


# --- animals: lengths of feet are parts of the leg, "down" bends the neck until the muzzle is at the ground -------------
def beat(dur, reach, lift, stance, order, bounce, pitch, head, tail):
    ch = {}
    for leg, ph in zip(('hind_l', 'front_l', 'hind_r', 'front_r'), order):
        ch[leg + '_x'], ch[leg + '_y'], ch[leg + '_a'] = step(reach, lift, stance, ph, toe=20)
    ch.update(pelvis_y=wave(bounce, .1, bounce, 16, 2), body=wave(pitch, .1), chest=wave(pitch * .7, .4), neck=wave(head, .25, 0, 8, 2), head=wave(head * .8, .5, 0, 8, 2), tail=wave(tail, 0), ear=wave(4, .2, 0, 8, 2))
    return clip(dur, ch, stride=round(2 * reach / stance, 3), move=True)


A = {}
A['idle'] = clip(3.2, dict(pelvis_y=wave(.8, 0, .8), body=wave(.5, .1), neck=wave(1.6, .2), head=wave(1.8, .4), tail=wave(9, 0, 0, 16, 2), ear=K((0, 0), (.4, 0), (.44, -14), (.5, 0), (1, 0)), scale_y=wave(.008, .1, 1)))
A['walk'] = beat(.9, .36, .2, .6, (0, .75, .5, .25), 1.2, 1.2, 2.5, 10)
A['run'] = beat(.46, .62, .42, .38, (0, .45, .12, .57), 5, 5, 4, 14)
A['run']['ch']['pelvis_y'] = wave(5, .55, 0, 16)
A['graze'] = clip(3.0, dict(down=K((0, 1), (1, 1)), neck=wave(2, 0), head=K((0, 0), (.15, 5), (.3, -3), (.45, 5), (.6, -2), (.8, 4), (1, 0)), chest=K((0, 2), (1, 2)), jaw=wave(.35, 0, .35, 16, 4), tail=wave(12, 0), pelvis_y=wave(.6, 0, 1), ear=wave(6, 0)))
A['eat'] = clip(1.1, dict(down=K((0, .92), (.25, 1), (.55, .9), (1, .92)), neck=wave(3, 0), head=K((0, 0), (.25, 6), (.45, -4), (.7, 5), (1, 0)), chest=K((0, 3), (1, 3)), jaw=wave(.45, 0, .45, 16, 3), tail=wave(14, 0), pelvis_y=wave(.8, 0, 1)))
A['drink'] = clip(1.4, dict(down=K((0, 1), (1, 1)), neck=wave(1.5, 0), head=wave(2, 0, 4, 16, 3), chest=K((0, 4), (1, 4)), jaw=wave(.3, 0, .35, 16, 5), tail=wave(8, 0), pelvis_y=wave(.6, 0, 1)))
A['sleep'] = clip(3.8, dict(lie=K((0, 1), (1, 1)), down=K((0, .86), (1, .86)), pelvis_y=wave(1, 0), body=wave(.5, .1), head=wave(1, .1, -4), tail=K((0, 12), (1, 12)), blink=K((0, 1), (1, 1)), ear=K((0, 10), (1, 10)), scale_y=wave(.018, 0, 1)), still=True, emit=[0, 1, 'zzz'])
A['sit'] = clip(3.0, dict(sit=K((0, 1), (1, 1)), pelvis_y=wave(.6, 0), neck=wave(1.4, .1), head=wave(2.4, .3), tail=wave(16, 0, 0, 16, 2), ear=K((0, 0), (.6, 0), (.65, -12), (.72, 0), (1, 0)), jaw=wave(.2, 0, .25, 16, 4)))
A['play'] = clip(1.4, dict(
    pelvis_y=K((0, 0), (.3, 2), (.55, -12), (.7, 0), (1, 0)), body=K((0, 0), (.15, 13), (.34, 13), (.55, -9), (.75, 0), (1, 0)), chest=K((0, 0), (.15, 6), (.34, 6), (.6, 0), (1, 0)), neck=K((0, 0), (.2, -18), (.55, 8), (1, 0)), head=K((0, 0), (.15, -10), (.24, 6), (.34, -8), (.55, 6), (1, 0)), jaw=K((0, .5), (.3, 1), (.6, .5), (1, .5)), tail=wave(30, 0, 0, 24, 4),
    front_l_x=K((0, 0), (.15, .34), (.36, .34), (.6, 0), (1, 0)), front_r_x=K((0, 0), (.15, .28), (.36, .28), (.6, 0), (1, 0)), hind_l_y=K((0, 0), (.45, 0), (.55, -.3), (.68, 0), (1, 0)), hind_r_y=K((0, 0), (.45, 0), (.55, -.3), (.68, 0), (1, 0)), front_l_y=K((0, 0), (.38, 0), (.52, -.42), (.68, 0), (1, 0)), front_r_y=K((0, 0), (.38, 0), (.5, -.36), (.66, 0), (1, 0))), air=True)
A['hurt'] = clip(.5, dict(pelvis_x=K((0, 0), (.2, -9), (1, 0)), pelvis_y=K((0, 0), (.2, 6), (1, 0)), body=K((0, 0), (.2, -7), (1, 0)), neck=K((0, 0), (.2, -14), (.5, 6), (1, 0)), head=K((0, 0), (.15, -14), (.45, 8), (1, 0)), blink=K((0, 0), (.1, 1), (.7, 1), (.9, 0), (1, 0)), jaw=K((0, 0), (.12, 1), (.6, .3), (1, 0)), tail=K((0, 0), (.2, 34), (1, 0)), ear=K((0, 0), (.15, -16), (.7, -10), (1, 0)), wing=K((0, 0), (.2, -30), (1, 0)), open=K((0, 0), (.08, 1), (.7, 1), (1, 0))), False)
A['attack'] = clip(.6, dict(pelvis_x=K((0, 0), (.3, -8), (.5, 14), (1, 0)), pelvis_y=K((0, 0), (.3, 5), (.5, -3), (1, 0)), body=K((0, 0), (.3, -5), (.5, 6), (1, 0)), neck=K((0, 0), (.3, -18), (.5, 18), (1, 0)), head=K((0, 0), (.3, -10), (.5, 10), (1, 0)), jaw=K((0, 0), (.3, 1), (.5, 1), (.56, 0), (1, 0)), front_l_y=K((0, 0), (.3, 0), (.42, -.3), (.55, 0), (1, 0)), front_l_x=K((0, 0), (.5, .3), (1, 0)), tail=K((0, 0), (.3, -16), (.5, 20), (1, 0)), ear=K((0, 0), (.3, 24), (1, 0)), wing=K((0, 0), (.3, -34), (.55, 14), (1, 0)), open=K((0, 0), (.1, 1), (.8, 1), (1, 0))), False, hit=.5)
fly = dict(
    pelvis_y=wave(7, .5, -46), body=wave(2, .1, -6), neck=wave(3, .3, 10), head=wave(3, .55, 4), tail=wave(8, .2), wing=wave(52, .25, -12, 16), wing_mid=wave(30, .08, 4, 16), wing_tip=wave(26, .95, 4, 16), open=K((0, 1), (1, 1)), tuck=K((0, 1), (1, 1)))
A['fly'] = clip(.62, fly, air=True, move=True, stride=0)
A['takeoff'] = clip(1.0, dict(
    pelvis_y=K((0, 0), (.22, 9), (.4, -8), (.7, -34), (1, -46)), body=K((0, 0), (.22, 7), (.45, -14), (1, -6)), neck=K((0, 0), (.22, 6), (.5, 14), (1, 10)), head=K((0, 0), (1, 4)), wing=K((0, 0), (.12, -46), (.28, -58), (.44, 40), (.6, -58), (.76, 40), (.92, -50), (1, -12)), wing_mid=K((0, 0), (.28, 22), (.44, -22), (.6, 26), (.76, -22), (1, 4)), wing_tip=K((0, 0), (.3, 20), (.46, -20), (.62, 22), (.78, -20), (1, 4)), open=K((0, 0), (.1, 1), (1, 1)), tuck=K((0, 0), (.36, 0), (.6, 1), (1, 1)), tail=K((0, 0), (.3, 16), (1, 0))), False, air=True, then='fly')
A['land'] = clip(1.0, dict(
    pelvis_y=K((0, -46), (.4, -20), (.66, 0), (.76, 9), (1, 0)), body=K((0, -6), (.4, -15), (.72, 4), (1, 0)), neck=K((0, 10), (.5, 8), (.76, 5), (1, 0)), head=K((0, 4), (.76, 6), (1, 0)), wing=K((0, -12), (.12, -58), (.26, 36), (.4, -56), (.54, 34), (.7, -44), (.88, 0), (1, 0)), wing_mid=K((0, 4), (.14, 24), (.28, -20), (.42, 24), (.56, -20), (.72, 14), (1, 0)), wing_tip=K((0, 4), (.16, 20), (.3, -18), (.44, 20), (.58, -18), (1, 0)), open=K((0, 1), (.82, 1), (.94, 0), (1, 0)), tuck=K((0, 1), (.4, .6), (.64, 0), (1, 0)), tail=K((0, 0), (.5, 18), (1, 0))), False, air=True)

HUMAN = ['root', 'root_x', 'root_y', 'scale_x', 'scale_y', 'pelvis_x', 'pelvis_y', 'pelvis', 'spine', 'chest', 'head', 'arm_l', 'fore_l', 'hand_l', 'arm_r', 'fore_r', 'hand_r', 'tool', 'foot_l_x', 'foot_l_y', 'foot_l_a', 'foot_r_x', 'foot_r_y', 'foot_r_a', 'jaw', 'blink', 'gaze', 'strike', 'draw', 'nock', 'feed']
ANIMAL = ['root', 'root_x', 'root_y', 'scale_x', 'scale_y', 'pelvis_x', 'pelvis_y', 'body', 'chest', 'neck', 'head', 'down', 'lie', 'sit', 'jaw', 'blink', 'ear', 'tail', 'wing', 'wing_mid', 'wing_tip', 'open', 'tuck'] + \
         [l + a for l in ('hind_l', 'front_l', 'hind_r', 'front_r') for a in ('_x', '_y', '_a')]


def table():
    for clips, names in ((H, HUMAN), (A, ANIMAL)):
        for n, c in clips.items():
            assert set(c['ch']) <= set(names), (n, set(c['ch']) - set(names))
            for k, v in c['ch'].items():
                assert v[0][0] == 0 and v[-1][0] == 1 and all(a[0] < b[0] for a, b in zip(v, v[1:])), (n, k)
                assert not c['loop'] or abs(v[0][1] - v[-1][1]) < 1e-3, (n, k, 'does not close')
    return {'version': 1, 'rate': 32, 'humans': {'channels': HUMAN, 'clips': H}, 'animals': {'channels': ANIMAL, 'clips': A}}
