import math
import random

import cv2
import numpy as np

from .. import ui
from ..hands import TIPS
from .base import Mode


class Sparks(Mode):
    name = "Sparks"
    hint = "Fingertips shoot sparks  ·  make a fist to pull them in like a black hole"

    def __init__(self):
        super().__init__()
        self.ps = []
        self.prev = {}

    def update(self, img, hands, dt, t):
        layer = np.zeros_like(img)
        holes = []
        for hi, h in enumerate(hands):
            if h.gesture == "FIST":
                holes.append(h.center())
                continue
            for f, tip in enumerate(TIPS):
                if not h.up[f]:
                    continue
                x, y = h.pts[tip]
                px, py = self.prev.get((hi, tip), (x, y))
                vx0 = (x - px) / max(dt, 1e-3) * 0.35
                vy0 = (y - py) / max(dt, 1e-3) * 0.35
                self.prev[(hi, tip)] = (x, y)
                for _ in range(3):
                    a = random.uniform(0, 2 * math.pi)
                    s = random.uniform(30, 160)
                    self.ps.append([x, y, vx0 + math.cos(a) * s, vy0 + math.sin(a) * s - 60, random.uniform(0.6, 1.4), (t * 50 + f * 30) % 180])
        if not hands:
            self.prev.clear()
        alive = []
        for p in self.ps[-1400:]:
            for hx, hy in holes:
                dx, dy = hx - p[0], hy - p[1]
                d = math.hypot(dx, dy) + 1
                p[2] = (p[2] + dx / d * 2600 * dt) * 0.97
                p[3] = (p[3] + dy / d * 2600 * dt) * 0.97
                if d < 18:
                    p[4] = 0
            if not holes:
                p[3] += 220 * dt
            p[0] += p[2] * dt
            p[1] += p[3] * dt
            p[4] -= dt
            if p[4] > 0:
                alive.append(p)
                cv2.circle(layer, (int(p[0]), int(p[1])), max(1, int(p[4] * 4)), ui.hue_color(p[5]), -1)
        self.ps = alive
        sh, sw = layer.shape[0] // 4, layer.shape[1] // 4
        glow = cv2.resize(cv2.GaussianBlur(cv2.resize(layer, (sw, sh)), (0, 0), 2), (layer.shape[1], layer.shape[0]))
        img[:] = cv2.add(cv2.convertScaleAbs(img, alpha=0.55), cv2.add(layer, cv2.convertScaleAbs(glow, alpha=2.0)))
        for hx, hy in holes:
            cv2.circle(img, (hx, hy), 22, (0, 0, 0), -1, cv2.LINE_AA)
            cv2.circle(img, (hx, hy), 26, ui.hue_color(t * 90), 2, cv2.LINE_AA)
        self.status = "Fist = black hole"

    def key(self, k):
        if k == ord("c"):
            self.ps.clear()
