"""The gradients of a theme's HOME background: their shapes, as a grey picture.

Black stands for the theme's background colour, white for the gradient's own. The console mixes the two through
palette entries (patches.home_layout), so one picture serves the light and the dark theme, each with its own
colours. The editor draws the same shapes: gradientShade in assets/editor/index.html. Keep the two alike.

x, y run over the 16 x 9 screen from its centre, y down. The angle turns clockwise from "up".
"""
import numpy as np

W, H = 160, 90                                              # drawn smoothly over the whole screen
TYPES = ('straight', 'band', 'waves', 'corner', 'sweep', 'mist', 'glow', 'edges', 'diamond')
TURNS = TYPES[:6]                                           # the ones the angle changes
MIST = ((-5.5, -2.5, 2.7, .85), (4.5, 2.8, 3.1, 1.0), (6.5, -3.8, 2.0, .5), (-2.5, 4.5, 2.0, .6))    # x, y, size, weight


def _smooth(v):
    v = np.clip(v, 0, 1)
    return v * v * (3 - 2 * v)


def shade(kind, angle):
    """(90, 160) of 0..1."""
    y, x = np.mgrid[0:H, 0:W]
    x, y = (x + .5) / W * 16 - 8, (y + .5) / H * 9 - 4.5
    dx, dy = np.sin(np.radians(angle)), -np.cos(np.radians(angle))
    s = (x * dx + y * dy) / (8 * abs(dx) + 4.5 * abs(dy))   # -1..1 along the angle
    if kind == 'straight':
        return (s + 1) / 2
    if kind == 'band':
        return (1 + np.cos(np.pi * s)) / 2
    if kind == 'waves':
        return (1 - np.cos(np.pi * (1.25 * (s + 1) + .28 * np.sin((y * dx - x * dy) * .5)))) / 2
    if kind == 'corner':
        k = min(8 / max(abs(dx), 1e-9), 4.5 / max(abs(dy), 1e-9))
        return _smooth(1 - np.hypot(x - dx * k, y - dy * k) / 13)
    if kind == 'sweep':
        return (1 + np.cos(np.arctan2(x, -y) - np.radians(angle))) / 2
    if kind == 'mist':
        clear = 1.0
        for mx, my, size, weight in MIST:
            cx, cy = -mx * dy - my * dx, mx * dx - my * dy
            clear = clear * (1 - weight * np.exp(-((x - cx) ** 2 + (y - cy) ** 2) / (2 * size * size)))
        return 1 - clear
    if kind == 'diamond':
        return _smooth(1 - (abs(x) / 8 + abs(y) / 4.5) / 1.3)
    glow = _smooth(1 - np.hypot(x / 8, y / 4.5) / 2 ** .5)
    return glow if kind == 'glow' else 1 - glow


def picture(kind, angle):
    """The shape as a PIL image."""
    from PIL import Image
    return Image.fromarray(np.rint(shade(kind, angle) * 255).astype(np.uint8)).convert('RGB')
