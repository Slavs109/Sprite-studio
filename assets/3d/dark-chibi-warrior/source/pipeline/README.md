# Build pipeline

Tested with Python 3.13, `bpy` 5.2.6, numpy, scipy and Pillow on Linux. A full build takes about 10 minutes on two cores.

```sh
pip install bpy==5.2.6 numpy scipy pillow && npm i gltf-validator
git clone https://github.com/makehumancommunity/mpfb2 third_party/mpfb2 && git -C third_party/mpfb2 checkout 30c159e4632c
git clone https://github.com/KayKit-Game-Assets/KayKit-Character-Pack-Adventures-1.0 third_party/kaykit && git -C third_party/kaykit checkout 672074b73ba2
bash all.sh                       # everything into ../../runtime; `bash all.sh id1,id2` re-bakes only those items
python3 checks.py ../../runtime validation.json && node validate.cjs ../../runtime
python3 blend.py && python3 turn.py
```

| Script | Does |
|---|---|
| `base.py` | CC0 base mesh to semi-chibi proportions, face styling, joints, weights |
| `geo.py` | Polygon tools, full skeleton, body morphs |
| `items*.py` | Every garment, armour piece, hairstyle and weapon |
| `assemble.py`, `bake.py`, `hairtex.py`, `marks.py` | Facial morphs, unwrap, PBR bake, hair strands, face paint |
| `anim.py` | Retargeting, leg IK, authored clips |
| `export.py`, `catalog.py` | Detail levels, GLB files, catalogue, presets and generator rules |

Only assets are taken from MPFB2 (CC0). None of its GPL code is imported.
