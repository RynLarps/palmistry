import math
import random

import cv2
import numpy as np

from .. import ui
from ..hands import seg_hit
from .base import Mode


class Saber(Mode):
    name = "Saber"
    hint = "Point your index finger to ignite  ·  cross two blades to clash  ·  f = colors"
    SETS = [("Blue / Red", (255, 120, 40), (40, 40, 255)), ("Green / Pink", (90, 255, 90), (255, 60, 200)), ("Gold / White", (40, 220, 255), (255, 255, 255))]

    def __init__(self):
        super().__init__()
        self.ext = {}
        self.sparks = []
        self.c = 0

    def update(self, img, hands, dt, t):
        layer = np.zeros_like(img)
        blades = []
        for i, h in enumerate(hands):
            on = h.up[1] and not h.up[3] and not h.up[4]
            e = self.ext.get(i, 0.0)
            e = min(1.0, e + dt * 5) if on else max(0.0, e - dt * 6)
            self.ext[i] = e
            if e <= 0:
                continue
            p = h.pts
            vx, vy = p[8][0] - p[5][0], p[8][1] - p[5][1]
            n = math.hypot(vx, vy) or 1.0
            L = h.palm * 4.2 * e
            a = p[8]
            b = (int(a[0] + vx / n * L), int(a[1] + vy / n * L))
            color = self.SETS[self.c][1 + i % 2]
            cv2.line(layer, a, b, color, 26, cv2.LINE_AA)
            blades.append((a, b, color))
        sh, sw = layer.shape[0] // 4, layer.shape[1] // 4
        glow = cv2.resize(cv2.GaussianBlur(cv2.resize(layer, (sw, sh)), (0, 0), 3), (layer.shape[1], layer.shape[0]))
        img[:] = cv2.add(cv2.convertScaleAbs(img, alpha=0.7), cv2.convertScaleAbs(glow, alpha=2.2))
        for a, b, color in blades:
            cv2.line(img, a, b, color, 10, cv2.LINE_AA)
            cv2.line(img, a, b, ui.WHITE, 5, cv2.LINE_AA)
        if len(blades) >= 2:
            hit = seg_hit(blades[0][0], blades[0][1], blades[1][0], blades[1][1])
            if hit is not None:
                for _ in range(10):
                    ang = random.uniform(0, 2 * math.pi)
                    s = random.uniform(150, 600)
                    self.sparks.append([hit[0], hit[1], math.cos(ang) * s, math.sin(ang) * s, random.uniform(0.2, 0.5)])
                cv2.circle(img, (int(hit[0]), int(hit[1])), random.randint(10, 22), ui.WHITE, -1, cv2.LINE_AA)
        live = []
        for s in self.sparks:
            s[0] += s[2] * dt
            s[1] += s[3] * dt
            s[3] += 600 * dt
            s[4] -= dt
            if s[4] > 0:
                live.append(s)
                cv2.circle(img, (int(s[0]), int(s[1])), 2, (120, 240, 255), -1, cv2.LINE_AA)
        self.sparks = live[-400:]
        for h in hands:
            ui.draw_tips(img, h, (4, 8), 4)
        self.status = self.SETS[self.c][0]

    def key(self, k):
        if k == ord("f"):
            self.c = (self.c + 1) % len(self.SETS)
