"""Store the baked textures as JPEG: same look, far smaller files. blender -b --python slim.py -- OUT_DIR FILE.glb ..."""
import bpy, json, os, struct, sys, tempfile
out, *files = sys.argv[sys.argv.index("--") + 1:]
for f in files:
    d = open(f, "rb").read()
    n = struct.unpack("<I", d[12:16])[0]
    j, b = json.loads(d[20:20 + n]), d[28 + n:]
    swap = {}
    with tempfile.TemporaryDirectory() as t:
        for i, im in enumerate(j["images"]):
            v = j["bufferViews"][im["bufferView"]]
            p = os.path.join(t, f"{i}.png")
            open(p, "wb").write(b[v.get("byteOffset", 0):v.get("byteOffset", 0) + v["byteLength"]])
            x = bpy.data.images.load(p)
            x.pixels[0]                       # load before switching format
            x.file_format = "JPEG"
            q = os.path.join(t, f"{i}.jpg")
            x.save(filepath=q, quality=93)
            swap[im["bufferView"]] = open(q, "rb").read()
            assert swap[im["bufferView"]][:2] == b"\xff\xd8"
            im["mimeType"] = "image/jpeg"
            bpy.data.images.remove(x)
    B = bytearray()
    for i, v in enumerate(j["bufferViews"]):
        o = v.get("byteOffset", 0)
        data = swap.get(i, b[o:o + v["byteLength"]])
        B += b"\0" * (-len(B) % 4)
        v["byteOffset"], v["byteLength"] = len(B), len(data)
        B += data
    B += b"\0" * (-len(B) % 4)
    j["buffers"][0]["byteLength"] = len(B)
    J = json.dumps(j, separators=(",", ":")).encode()
    J += b" " * (-len(J) % 4)
    r = struct.pack("<4sII", b"glTF", 2, 28 + len(J) + len(B)) + struct.pack("<I4s", len(J), b"JSON") + J + struct.pack("<I4s", len(B), b"BIN\0") + bytes(B)
    open(os.path.join(out, os.path.basename(f)), "wb").write(r)
    print("SLIM", os.path.basename(f), len(d) // 1024, "->", len(r) // 1024)
