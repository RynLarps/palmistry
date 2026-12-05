import math
import random

import cv2
import numpy as np

from .ui import hue_color

ASCII_RAMP = " .:-=+*#%@"
CELL_W, CELL_H = 7, 10


def _make_glyphs():
    gl = np.zeros((len(ASCII_RAMP), CELL_H, CELL_W), np.uint8)
    for i, ch in enumerate(ASCII_RAMP):
        cv2.putText(gl[i], ch, (0, CELL_H - 2), cv2.FONT_HERSHEY_PLAIN, 0.65, 255, 1, cv2.LINE_AA)
    return gl


GLYPHS = _make_glyphs()


def gray(roi):
    return cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)


def edges(roi, lo, hi):
    return cv2.Canny(cv2.GaussianBlur(gray(roi), (5, 5), 0), lo, hi)


def invert(roi, ox, oy, t):
    return 255 - roi


def thermal(roi, ox, oy, t):
    return cv2.applyColorMap(gray(roi), cv2.COLORMAP_JET)


def edge(roi, ox, oy, t):
    out = np.zeros_like(roi)
    out[edges(roi, 40, 100) > 0] = (0, 235, 255)
    return out


def rainbow(roi, ox, oy, t):
    h, w = roi.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    hue = (((xx + ox + yy + oy + int(t * 120)) // 22) * 24) % 180
    hsv = np.dstack([hue.astype(np.uint8), np.full((h, w), 230, np.uint8), np.full((h, w), 255, np.uint8)])
    return cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)


def ascii_art(roi, ox, oy, t):
    h, w = roi.shape[:2]
    gw, gh = max(1, w // CELL_W), max(1, h // CELL_H)
    small = cv2.resize(roi, (gw, gh), interpolation=cv2.INTER_AREA)
    idx = gray(small).astype(np.int32) * (len(ASCII_RAMP) - 1) // 255
    tiles = GLYPHS[idx].transpose(0, 2, 1, 3).reshape(gh * CELL_H, gw * CELL_W)
    col = cv2.resize(cv2.convertScaleAbs(small, alpha=1.4), (gw * CELL_W, gh * CELL_H), interpolation=cv2.INTER_NEAREST)
    art = (col.astype(np.uint16) * tiles[..., None] // 255).astype(np.uint8)
    out = np.zeros_like(roi)
    out[: gh * CELL_H, : gw * CELL_W] = art[:h, :w]
    return out


def glitch(roi, ox, oy, t):
    h = roi.shape[0]
    out = roi.copy()
    s = int(6 + 6 * math.sin(t * 9))
    out[:, :, 2] = np.roll(roi[:, :, 2], s, axis=1)
    out[:, :, 0] = np.roll(roi[:, :, 0], -s, axis=1)
    rng = random.Random(int(t * 12))
    for _ in range(5):
        y = rng.randint(0, max(0, h - 1))
        hh = rng.randint(3, 18)
        out[y:y + hh] = np.roll(out[y:y + hh], rng.randint(-40, 40), axis=1)
    return out


def kaleido(roi, ox, oy, t):
    h, w = roi.shape[:2]
    q = roi[:max(1, h // 2), :max(1, w // 2)]
    top = np.hstack([q, cv2.flip(q, 1)])
    return cv2.resize(np.vstack([top, cv2.flip(top, 0)]), (w, h), interpolation=cv2.INTER_LINEAR)


def sketch(roi, ox, oy, t):
    g = gray(roi)
    b = cv2.GaussianBlur(255 - g, (0, 0), 8)
    return cv2.cvtColor(cv2.divide(g, 255 - b, scale=256), cv2.COLOR_GRAY2BGR)


def blur(roi, ox, oy, t):
    h, w = roi.shape[:2]
    s = cv2.resize(roi, (max(1, w // 8), max(1, h // 8)), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(s, (0, 0), 2), (w, h), interpolation=cv2.INTER_LINEAR)


def pixel(roi, ox, oy, t):
    h, w = roi.shape[:2]
    s = cv2.resize(roi, (max(1, w // 14), max(1, h // 14)), interpolation=cv2.INTER_LINEAR)
    return cv2.resize(s, (w, h), interpolation=cv2.INTER_NEAREST)


def noir(roi, ox, oy, t):
    return cv2.cvtColor(cv2.equalizeHist(gray(roi)), cv2.COLOR_GRAY2BGR)


def comic(roi, ox, oy, t):
    q = (roi // 64) * 64 + 32
    q[cv2.dilate(edges(roi, 60, 120), None) > 0] = 0
    return q


def neon(roi, ox, oy, t):
    out = np.zeros_like(roi)
    out[cv2.dilate(edges(roi, 40, 100), None) > 0] = hue_color(t * 80)
    return cv2.add(out, cv2.GaussianBlur(out, (0, 0), 4))


def zoom(roi, ox, oy, t):
    h, w = roi.shape[:2]
    c = roi[h // 4: h // 4 + max(1, h // 2), w // 4: w // 4 + max(1, w // 2)]
    return cv2.resize(c, (w, h), interpolation=cv2.INTER_LINEAR)


FILTERS = [
    ("Invert", invert),
    ("Thermal", thermal),
    ("Edge", edge),
    ("Rainbow", rainbow),
    ("ASCII", ascii_art),
    ("Glitch", glitch),
    ("Kaleido", kaleido),
    ("Neon", neon),
    ("Sketch", sketch),
    ("Blur", blur),
    ("Pixel", pixel),
    ("Noir", noir),
    ("Comic", comic),
    ("Zoom", zoom),
]
