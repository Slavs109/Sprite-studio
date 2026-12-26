"""Profession definitions, body shapes and deterministic random citizens."""
import random
from mathutils import Vector
import models as M

# hair, hair colour, beard, hat, top(style, main, sleeve, vest), apron, legs, skirt, boots, cape, accessories, items, work clips
def C(hair="messy", hc="brown", beard=None, hat=None, top=("tunic","cream",None,None), apron=None, legs=("trousers","navy"),
      skirt=None, boots=("boots","leather"), cape=None, acc=(), right=None, left=None, female=False, build="average",
      skin="skin", work=("hammer_bench",)):
    return dict(locals())

PROFESSIONS = {
 "peasant": C(top=("tunic","cream",None,"leather"), work=("sweep", "carry_light_walk")),
 "farmer": C(hat="straw", top=("tunic","cream",None,"leather"), legs=("patched","leather"), right="pitchfork", work=("till_hoe","pitch_hay")),
 "rancher": C(hat="cowboy", top=("tunic","cream",None,"leather"), legs=("trousers","dleather"), right="rope", work=("feed_animals","rope_coil")),
 "fisher": C(hat="cap", top=("sailor","blue",None,"leather"), legs=("trousers","navy"), right="fishing_rod", work=("fish_cast","fish_reel")),
 "miner": C(hat="miner", top=("tunic","cream",None,"leather"), legs=("trousers","dleather"), right="pickaxe", acc=("pouches",), work=("mine_overhead","mine_low")),
 "lumberjack": C(hat="beanie", beard="short", hc="dbrown", top=("lumber","red",None,None), legs=("trousers","navy"), right="axe", build="stocky", work=("chop_tree","split_log")),
 "builder": C(hat="hardhat", top=("tunic","blue",None,"leather"), legs=("trousers","navy"), right="hammer", acc=("pouches",), work=("build_wall","nail_high")),
 "blacksmith": C(hair="short", hc="dbrown", beard="full", top=("smith","navy",None,None), apron=("leather",True), legs=("trousers","black"),
                 right="sledge", build="stocky", work=("forge_hammer","forge_bellows")),
 "carpenter": C(hair="short", top=("tunic","cream",None,None), apron=("leather",True), legs=("trousers","dleather"), left="plank", right="saw", work=("saw_wood","hammer_bench")),
 "tailor": C(hair="ponytail", female=True, top=("tunic","linen",None,"leather"), skirt=("long","dleather",None), right="scissors", work=("cut_cloth","sew")),
 "chef": C(hair="short", hat="chef", top=("tunic","linen",None,None), apron=("linen",True), legs=("trousers","navy"), right="pan", work=("cook_stir","cook_flip")),
 "merchant": C(hair="swept" if False else "messy", top=("tunic","cream",None,"dleather"), legs=("trousers","dleather"), acc=("backpack",), left="coin_pouch", work=("trade_offer","trade_receive")),
 "innkeeper": C(hair="long", female=True, top=("tunic","cream",None,"leather"), apron=("cream",False), skirt=("long","dleather",None), right="mug", work=("serve_mug","scrub")),
 "healer": C(hair="bun", female=True, hat="nurse", top=("dress","linen",None,None), skirt=("long","linen","red"), acc=("satchel",), right="bandage", work=("heal_patient","bandage")),
 "alchemist": C(hair="long", hat="alchemist", female=True, top=("robe","dgreen",None,None), skirt=("coat","dgreen","leather"), right="flask", work=("brew_potion","inspect_flask")),
 "mage": C(hair="long", hc="dbrown", female=True, hat="wizard", top=("robe","purple",None,None), skirt=("long","purple","gold"), cape=("purple",None,"cape"), right="staff", work=("cast_spell_circle","magic_area")),
 "scholar": C(hat="glasses", top=("tunic","blue",None,"navy"), legs=("trousers","dleather"), right="book", work=("read","write")),
 "guard": C(hat="guard", top=("guard","dsteel",None,None), legs=("greaves","dsteel"), skirt=("tabard","faction",None), boots=("sabatons","dsteel"), right="spear", work=("guard_stand","patrol_walk")),
 "knight": C(hat="knight", top=("armor","steel",None,None), legs=("greaves","dsteel"), boots=("sabatons","steel"), cape=("red",None,"cape"), right="sword", left="shield", work=("sword_slash","block_shield")),
 "archer": C(hair="short", hat="hood", top=("tunic","green","dgreen","dgreen"), legs=("trousers","dleather"), acc=("quiver",), left="bow", work=("bow_draw","bow_release")),
 "bard": C(hair="long", hat="bard", beard="goatee", top=("bard","plaid","red",None), legs=("trousers","dleather"), cape=("plaid",None,"cape"), right=None, left="lute", work=("play_lute","lute_sing")),
 "king": C(hair="short", hc="dbrown", beard="full", hat="crown", top=("royal","red",None,None), legs=("trousers","dleather"), skirt=("coat","red","linen"),
           cape=("red","linen","cape"), right="scepter", build="stocky", work=("present_scepter","wave")),
 "queen": C(hair="long", female=True, hat="tiara", top=("dress","pink","lpink",None), skirt=("gown","pink","gold"), boots=("boots","pink"), acc=("necklace",), work=("wave","bow_greet")),
 "noble": C(hair="curly", hc="blond", hat="circlet", top=("royal","blue",None,None), legs=("trousers","navy"), skirt=("coat","blue","gold"), acc=("necklace",), right="scroll", work=("bow_greet","talk_explain")),
 "undead": C(hair=None, hat="darkhood", top=("robe","shadow",None,None), skirt=("coat","shadow",None), legs=("trousers","black"), boots=("boots","black"), skin="skull", work=("stagger","cast_spell_circle")),
 # beyond the atlas
 "shepherd": C(hat="straw", beard="elder", hc="grey", top=("robe","dleather",None,None), skirt=("coat","dleather",None), acc=("shoulder_fur",), right="staff", work=("feed_animals","pet_animal")),
 "gardener": C(hair="braids", female=True, hat="straw", top=("tunic","cream",None,"green"), skirt=("long","green",None), right="watering_can", work=("water_crops","plant_seeds")),
 "baker": C(hair="bun", female=True, hat="kerchief", top=("tunic","linen",None,None), apron=("linen",True), skirt=("long","leather",None), right="bread", work=("cook_stir","serve_mug")),
}
# the eight front-row citizens of the atlas
BASE = {
 "base_peasant": PROFESSIONS["peasant"],
 "base_villager": C(hair="long", hc="red", female=True, hat="kerchief", top=("tunic","linen",None,"leather"), skirt=("long","leather",None), apron=("linen",False), boots=("boots","dleather")),
 "base_elder": C(hair="short", hc="grey", beard="elder", hat="goggles", top=("sailor","blue",None,"leather"), apron=("leather",False), legs=("trousers","navy"), boots=("boots","dleather"), build="stocky"),
 "base_knight": {**PROFESSIONS["knight"], "right": None},
 "base_mage": PROFESSIONS["mage"],
 "base_archer": {**PROFESSIONS["archer"], "left": None},
 "base_king": {**PROFESSIONS["king"], "right": None},
 "base_princess": PROFESSIONS["queen"],
}
HAIR_STYLES = ["messy", "short", "spiky", "long", "braids", "ponytail", "bun", "curly", "fringe_only"]
HAIR_COLORS = ["brown", "dbrown", "black", "auburn", "ginger", "blond", "grey", "red"]
SKINS = ["skin", "skin5", "skin2", "skin3", "skin4"]
BEARDS = ["short", "full", "elder", "mustache", "goatee"]
HATS = ["straw","cowboy","cap","miner","beanie","hardhat","chef","nurse","kerchief","goggles","wizard","alchemist","guard",
        "knight","hood","darkhood","crown","tiara","bard","circlet","glasses"]

def modules(d):
    """The meshes one citizen wears, as (builder, args)."""
    out = [(M.skull, ())] if d["skin"] == "skull" else [(M.head, (d["skin"],)), (M.face, (d["skin"], d["hc"] if d["hc"] != "grey" else "stone", d["female"]))]
    if d["hair"]:
        style = d["hair"]
        if style in ("messy", "short", "spiky", "curly") and d["hat"] not in (None, "glasses", "goggles", "circlet", "tiara", "crown"):
            style = "under"
        covered = d["hat"] not in (None, "glasses", "goggles", "circlet", "tiara", "crown")
        out.append((M.hair, (style, d["hc"], covered)))
    if d["beard"]: out.append((M.beard, (d["beard"], d["hc"])))
    if d["hat"]: out.append((M.hat, (d["hat"],)))
    out.append((M.top, (d["top"][0], d["top"][1], d["top"][2], "dleather", d["top"][3])))
    if d["apron"]: out.append((M.apron, d["apron"]))
    if d["legs"] and not (d["skirt"] and d["skirt"][0] in ("long", "gown")): out.append((M.legs, d["legs"]))
    elif d["skirt"]: out.append((M.legs, ("trousers", d["skirt"][1])))
    if d["skirt"]: out.append((M.skirt, d["skirt"]))
    out.append((M.boots, d["boots"]))
    if d["cape"]: out.append((M.cape, d["cape"]))
    out += [(M.accessory, (a,)) for a in d["acc"]]
    return out

# ------------------------------------------------------------------ body morphs (shape keys on every body mesh)
def morph(girth, female=False, belly=0.0):
    def f(p, w, tag):
        arm = sum(v for k, v in w.items() if k.split(".")[0] in ("upper_arm","upper_arm_twist","forearm","forearm_twist","hand","thumb_01","thumb_02","fingers_01","fingers_02"))
        leg = sum(v for k, v in w.items() if k.split(".")[0] in ("thigh","thigh_twist","shin","shin_twist","foot","toe"))
        head = sum(v for k, v in w.items() if k in ("head","jaw","hat","hair_back","neck") or k.startswith("eye"))
        body = max(0, 1 - arm - leg - head)
        side = 1 if p.x > 0 else -1
        g = girth - 1
        off = Vector((0,0,0))
        if body:
            gx, gy = g, g*1.1
            if female:
                waist = max(0, 1 - abs(p.z-.72)/.16); chest = max(0, 1 - abs(p.z-.90)/.14)
                gx += -.11*waist - .07*chest + (.07 if p.z < .62 else 0)
                gy += -.06*waist
            front = max(0, -p.y/.15) * max(0, 1 - abs(p.z-.70)/.17)
            off += Vector((p.x*gx, p.y*gy - belly*front, 0))*body
        if arm:
            axis_x = side*(.215 + (.945-p.z)*.62)
            fem = -.14 if female else 0
            off += Vector(((p.x-axis_x)*(g*.7+fem) + side*(.20*g + (-.022 if female else 0)), p.y*(g*.7+fem), 0))*arm
        if leg:
            axis_x = side*.13
            off += Vector(((p.x-axis_x)*(g*.75) + side*.11*g, p.y*g*.75, 0))*leg
        return off
    return f
MORPHS = {"slim": morph(.86), "stocky": morph(1.20, belly=.02), "heavy": morph(1.38, belly=.085), "female": morph(.96, True)}
BUILD_WEIGHTS = {"slim": {"slim":1}, "average": {}, "stocky": {"stocky":1}, "heavy": {"heavy":1}}
def body_weights(d):
    w = dict(BUILD_WEIGHTS[d["build"]])
    if d["female"]: w["female"] = 1
    return w
AGES = {"child": {"scale": .68, "head": 1.16}, "teen": {"scale": .84, "head": 1.07}, "adult": {"scale": 1.0, "head": 1.0},
        "elder": {"scale": .95, "head": 1.0}}

def random_citizen(seed):
    """Same seed, same citizen."""
    r = random.Random(seed)
    name = r.choice(sorted(PROFESSIONS))
    d = dict(PROFESSIONS[name])
    age = r.choices(list(AGES), [1, 1.5, 6, 1.5])[0]
    if name != "undead":
        d["female"] = r.random() < .5
        d["skin"] = r.choice(SKINS)
        d["hc"] = "grey" if age == "elder" else r.choice(HAIR_COLORS[:6])
        d["hair"] = r.choice(["long","braids","ponytail","bun","curly","short"] if d["female"] else ["messy","short","spiky","curly","fringe_only"])
        d["beard"] = None if d["female"] or age in ("child","teen") else r.choice([None,None,"short","full","mustache","goatee"] + (["elder"]*3 if age == "elder" else []))
        d["build"] = r.choices(["slim","average","stocky","heavy"], [2,5,2,1])[0]
    return {"seed": seed, "profession": name, "age": age, **d}
