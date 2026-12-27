"""icon.jpg, the Homebrew Menu icon (256x256): the Gen2 UI mark, cream on ink, from the editor's icon.svg.
usage: python3 tools/icon.py ../gen2ui/assets/editor/icon.svg icon.jpg   (needs Pillow)"""
import re
import sys

from PIL import Image, ImageDraw

INK, CREAM, SIZE, SS = '#0D0D0F', '#F1E9DA', 256, 8


def outlines(path):                                        # M, C and Z only: all the mark uses
    for part in path.split('M')[1:]:
        n = [float(v) for v in re.findall(r'-?\d+(?:\.\d+)?', part)]
        x, y, out = n[0], n[1], []
        for i in range(2, len(n), 6):
            a, b, c, d, e, f = n[i:i + 6]
            for s in range(1, 33):
                t = s / 32
                u = 1 - t
                out.append((u**3 * x + 3 * u * u * t * a + 3 * u * t * t * c + t**3 * e,
                            u**3 * y + 3 * u * u * t * b + 3 * u * t * t * d + t**3 * f))
            x, y = e, f
        yield out


svg = open(sys.argv[1], encoding='utf-8').read()
mark = re.search(r'scale\(([\d.]+)\)"><path fill="%s" d="([^"]+)"' % CREAM, svg)
k = float(mark.group(1)) * SIZE * SS / 96                  # the svg is 96 wide, its origin moved to the middle
im = Image.new('RGB', (SIZE * SS,) * 2, INK)
draw = ImageDraw.Draw(im)
for points in outlines(mark.group(2)):
    draw.polygon([(SIZE * SS / 2 + x * k, SIZE * SS / 2 + y * k) for x, y in points], fill=CREAM)
im.resize((SIZE, SIZE), Image.LANCZOS).save(sys.argv[2], quality=95, subsampling=0)
