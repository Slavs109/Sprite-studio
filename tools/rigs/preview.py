"""Contact sheets of the separated layers, for looking at.  usage: preview.py humans|animals OUT.png [names]"""
import sys
import numpy as np
from PIL import Image, ImageDraw
import cutting as C


def sheet(rows, path, bg=(118, 160, 128), k=1.):
    w = max(len(r[1]) for r in rows)
    s = Image.new('RGB', (w * 200, len(rows) * 214), bg)
    d = ImageDraw.Draw(s)
    for y, (name, ls) in enumerate(rows):
        for x, (n, im) in enumerate(ls):
            q = Image.fromarray(im).resize((200, 200), Image.LANCZOS)
            s.paste(q, (x * 200, y * 214 + 14), q)
            d.text((x * 200 + 3, y * 214 + 2), name + ' ' + n, fill='white')
    s.save(path)


if __name__ == '__main__':
    import build
    src = build.cut_humans() if sys.argv[1] == 'humans' else build.cut_animals()
    names = sys.argv[3:] or list(src)
    sheet([(n, [('painted', C.cell(src[n]['cell']))] + [(k, v) for k, v in src[n]['layers'].items()]) for n in names], sys.argv[2])
