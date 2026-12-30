"""Small reusable reward medal: gold rim, enamel face, raised star, two ribbon tails. Original work."""
import math

PROJECT = "streak_medal"


def star(bm, r1, r2, y0, y1, mat, n=5):
    front, back = [], []
    for i in range(n * 2):
        a, r = math.pi / 2 + i * math.pi / n, r1 if i % 2 == 0 else r2
        back.append(bm.verts.new((math.cos(a) * r, y0, math.sin(a) * r)))
        front.append(bm.verts.new((math.cos(a) * r * .9, y1, math.sin(a) * r * .9)))
    tip = bm.verts.new((0, y1 - .05, 0))
    faces = [bm.faces.new(back)]
    for i in range(n * 2):
        j = (i + 1) % (n * 2)
        faces.append(bm.faces.new((back[i], back[j], front[j], front[i])))
        faces.append(bm.faces.new((front[i], front[j], tip)))
    for f in faces:
        f.material_index = mat


def run(live, tk):
    import bpy, bmesh
    tk.clear_scene()
    gold = tk.material("Medal gold", (.95, .58, .10), .3, .85)
    enamel = tk.material("Medal enamel", (.012, .05, .2), .35, .1, coat=.3)
    ribbon = tk.material("Medal ribbon", (.5, .02, .04), .8)
    yield "Shaping the medal"
    bm = bmesh.new()
    ring = [(math.cos(a) * .92, 0, math.sin(a) * .92) for a in (i * math.tau / 48 for i in range(48))]
    tk.tube(bm, ring, [.12] * 48, 10, 0, True)
    rim = tk.new_mesh("Medal_Rim", bm, [gold])
    yield .3
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=48, radius1=.9, radius2=.9, depth=.12)
    bmesh.ops.rotate(bm, verts=bm.verts, matrix=__import__("mathutils").Matrix.Rotation(math.pi / 2, 3, "X"))
    face = tk.new_mesh("Medal_Face", bm, [enamel])
    bm = bmesh.new()
    star(bm, .66, .29, -.05, -.17, 0)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    st = tk.new_mesh("Medal_Star", bm, [gold], crease=.3)
    yield "Adding the ribbon"
    bm = bmesh.new()
    for s in (-1, 1):
        pts = [(s * .10, -.55), (s * .62, -.45), (s * .92, -1.62), (s * .62, -1.45), (s * .36, -1.72)]
        lo = [bm.verts.new((x, .10, z)) for x, z in pts]
        hi = [bm.verts.new((x, .16, z)) for x, z in pts]
        bm.faces.new(lo); bm.faces.new(hi)
        for i in range(5):
            j = (i + 1) % 5
            bm.faces.new((lo[i], lo[j], hi[j], hi[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    rib = tk.new_mesh("Medal_Ribbon", bm, [ribbon], crease=.5)
    parts = [rim, face, st, rib]
    for o in parts:
        tk.uv_unwrap(o)
    live.frame(parts)
    bad = 0
    for o in parts:
        b = bmesh.new(); b.from_mesh(o.data)
        bad += sum(1 for e in b.edges if not e.is_manifold) + sum(1 for f in b.faces if f.calc_area() < 1e-8)
        b.free()
    if bad:
        raise live.Refused(f"Geometry check failed: {bad} open edges or empty faces")
    tris = tk.triangles(parts)
    live.log(f"Geometry clean, {tris} triangles")
    yield "Lighting"
    tk.camera(at=(0, -9, .15), target=(0, 0, -.32), lens=100, size=(384, 384))
    tk.three_point_light(target=(0, 0, 0), rim=(.7, .8, 1), power=.8)
    sc = bpy.context.scene
    sc.render.film_transparent = True
    sc.view_settings.view_transform = "Standard"
    sc.render.image_settings.file_format, sc.render.image_settings.color_mode = "PNG", "RGBA"
    live.checkpoint("medal")
    yield "Rendering"
    live.render(True, "streak_medal")
    yield from live.wait_render()
    yield "Exporting GLB"
    r = yield from tk.export_apart(tk.game_objects(), live.folder("exports") / "streak_medal.glb")
    return {"triangles": tris, "export": r}
