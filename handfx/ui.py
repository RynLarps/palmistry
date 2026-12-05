import time

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .hands import CONNECTIONS, TIPS

WHITE = (255, 255, 255)
ACCENT = (178, 255, 124)
WARM = (90, 200, 255)
DIM = (175, 175, 175)
BG = (16, 16, 20)

FONT_FILES = {
    False: [
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Helvetica.ttc",
        "/System/Library/Fonts/Supplemental/Arial.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/segoeui.ttf",
    ],
    True: [
        "/System/Library/Fonts/SFNS.ttf",
        "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "C:/Windows/Fonts/segoeuib.ttf",
    ],
}

_fonts = {}
_text_cache = {}
_rrect_cache = {}
_notes = []


def get_font(size, bold=False):
    key = (size, bold)
    if key in _fonts:
        return _fonts[key]
    font = None
    for path in FONT_FILES[bold]:
        try:
            font = ImageFont.truetype(path, size)
        except OSError:
            continue
        if path.endswith("SFNS.ttf"):
            try:
                font.set_variation_by_name("Semibold" if bold else "Regular")
            except Exception:
                pass
        break
    if font is None:
        try:
            font = ImageFont.load_default(size)
        except TypeError:
            font = ImageFont.load_default()
    _fonts[key] = font
    return font


def text_mask(s, size, bold=False):
    key = (s, size, bold)
    m = _text_cache.get(key)
    if m is None:
        f = get_font(size, bold)
        asc, desc = f.getmetrics()
        l, _, r, _ = f.getbbox(s or " ")
        off = -min(l, 0)
        im = Image.new("L", (max(1, int(r + off) + 1), asc + desc), 0)
        ImageDraw.Draw(im).text((off, 0), s, font=f, fill=255)
        m = np.asarray(im, dtype=np.float32) / 255.0
        if len(_text_cache) > 800:
            _text_cache.clear()
        _text_cache[key] = m
    return m


def text_size(s, size, bold=False):
    m = text_mask(s, size, bold)
    return m.shape[1], m.shape[0]


def blend_mask(img, mask, x, y, color, alpha=1.0):
    H, W = img.shape[:2]
    h, w = mask.shape
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, W), min(y + h, H)
    if x1 <= x0 or y1 <= y0 or alpha <= 0:
        return
    m = mask[y0 - y:y1 - y, x0 - x:x1 - x][..., None] * alpha
    roi = img[y0:y1, x0:x1]
    roi[:] = (roi * (1 - m) + np.array(color, np.float32) * m).astype(np.uint8)


def draw_text(img, s, x, y, size=16, color=WHITE, bold=False, anchor="l", alpha=1.0, shadow=False):
    m = text_mask(s, size, bold)
    w = m.shape[1]
    if anchor == "c":
        x -= w // 2
    elif anchor == "r":
        x -= w
    x, y = int(x), int(y)
    if shadow:
        blend_mask(img, m, x + 1, y + 2, (0, 0, 0), alpha * 0.6)
    blend_mask(img, m, x, y, color, alpha)
    return w, m.shape[0]


def rrect_mask(w, h, r):
    key = (w, h, r)
    m = _rrect_cache.get(key)
    if m is None:
        r = max(1, min(r, h // 2, w // 2))
        a = np.zeros((h, w), np.uint8)
        cv2.rectangle(a, (r, 0), (w - 1 - r, h - 1), 255, -1)
        cv2.rectangle(a, (0, r), (w - 1, h - 1 - r), 255, -1)
        for cx, cy in ((r, r), (w - 1 - r, r), (r, h - 1 - r), (w - 1 - r, h - 1 - r)):
            cv2.circle(a, (cx, cy), r, 255, -1, cv2.LINE_AA)
        m = a.astype(np.float32) / 255.0
        if len(_rrect_cache) > 300:
            _rrect_cache.clear()
        _rrect_cache[key] = m
    return m


def panel(img, x, y, w, h, alpha=0.6, r=12, color=BG):
    if w <= 0 or h <= 0:
        return
    blend_mask(img, rrect_mask(int(w), int(h), r), int(x), int(y), color, alpha)


def pill(img, parts, x, y, size=15, anchor="l", alpha=1.0, bg=0.55, pad=(12, 7), gap=8):
    if isinstance(parts, str):
        parts = [(parts, WHITE, False)]
    sizes = [text_size(t, size, b) for t, _, b in parts]
    w = sum(s[0] for s in sizes) + gap * (len(parts) - 1) + pad[0] * 2
    h = max(s[1] for s in sizes) + pad[1] * 2
    if anchor == "c":
        x -= w // 2
    elif anchor == "r":
        x -= w
    x, y = int(x), int(y)
    panel(img, x, y, w, h, bg * alpha, r=h // 2)
    cx = x + pad[0]
    for (t, c, b), (tw, th) in zip(parts, sizes):
        draw_text(img, t, cx, y + pad[1], size, c, b, alpha=alpha)
        cx += tw + gap
    return x, y, w, h


def hue_color(h, s=230, v=255):
    hsv = np.uint8([[[int(h) % 180, s, v]]])
    b, g, r = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)[0][0]
    return int(b), int(g), int(r)


def draw_skeleton(img, hand, bone=(235, 235, 235), tip=ACCENT, thickness=2, light=False):
    p = hand.pts
    for a, b in CONNECTIONS:
        cv2.line(img, p[a], p[b], bone, 1 if light else thickness, cv2.LINE_AA)
    for i, q in enumerate(p):
        if i in TIPS:
            cv2.circle(img, q, 6 if not light else 4, tip, -1, cv2.LINE_AA)
            cv2.circle(img, q, 6 if not light else 4, WHITE, 1, cv2.LINE_AA)
        elif not light:
            cv2.circle(img, q, 3, WHITE, -1, cv2.LINE_AA)


def draw_tips(img, hand, idx=(4, 8), r=5, color=WHITE):
    for j in idx:
        cv2.circle(img, hand.pts[j], r, color, -1, cv2.LINE_AA)


def notify(s):
    _notes.append((s, time.time()))
    del _notes[:-3]


def draw_notes(img):
    if not _notes:
        return
    s, t0 = _notes[-1]
    age = time.time() - t0
    if age > 2.4:
        return
    a = min(1.0, (2.4 - age) / 0.5)
    H, W = img.shape[:2]
    pill(img, [(s, ACCENT, True)], W // 2, H - 100, 15, anchor="c", alpha=a)


def big_message(img, title, sub=""):
    H, W = img.shape[:2]
    tw, th = text_size(title, 46, True)
    sw = text_size(sub, 16)[0] if sub else 0
    pw = max(tw, sw) + 80
    ph = th + (44 if sub else 0) + 50
    panel(img, (W - pw) // 2, H // 2 - ph // 2, pw, ph, 0.7, 20)
    draw_text(img, title, W // 2, H // 2 - ph // 2 + 24, 46, WHITE, True, "c")
    if sub:
        draw_text(img, sub, W // 2, H // 2 - ph // 2 + 32 + th, 16, DIM, False, "c")
