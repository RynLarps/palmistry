import math
import random

import cv2

from .. import ui
from ..hands import dist
from .base import Mode

GOLD = (60, 215, 255)


class Bubbles(Mode):
    name = "Bubbles"
    hint = "Pop bubbles with your fingertips  ·  gold = +5  ·  45 seconds"
    LENGTH = 45.0

    def __init__(self):
        super().__init__()
        self.best = 0
        self.restart()

    def restart(self):
        self.bubbles = []
        self.pops = []
        self.score = 0
        self.left = self.LENGTH
        self.spawn = 0.0
        self.over = False
        self.end_t = 0.0

    def update(self, img, hands, dt, t):
        H, W = img.shape[:2]
        if not self.over:
            self.left -= dt
            if self.left <= 0:
                self.left = 0
                self.over = True
                self.end_t = t
                self.best = max(self.best, self.score)
            self.spawn -= dt
            if self.spawn <= 0:
                self.spawn = 0.75 - 0.5 * (1 - self.left / self.LENGTH)
                gold = random.random() < 0.08
                r = random.randint(18, 26) if gold else random.randint(24, 46)
                self.bubbles.append([random.randint(r, W - r), H + r, r, random.uniform(70, 150) * (1.3 if gold else 1), gold, random.uniform(0, 6.28)])
        tips = [h.pts[i] for h in hands for i in (4, 8, 12)]
        keep = []
        for b in self.bubbles:
            b[1] -= b[3] * dt
            b[5] += dt * 2
            x = b[0] + math.sin(b[5]) * 12
            if not self.over and any(dist(tp, (x, b[1])) < b[2] + 6 for tp in tips):
                self.score += 5 if b[4] else 1
                self.pops.append([x, b[1], b[2], 0.35, b[4]])
            elif b[1] > -b[2]:
                keep.append(b)
                c = GOLD if b[4] else ui.hue_color(b[2] * 7 + 90, 120)
                cv2.circle(img, (int(x), int(b[1])), b[2], c, 3 if b[4] else 2, cv2.LINE_AA)
                cv2.circle(img, (int(x - b[2] * 0.35), int(b[1] - b[2] * 0.35)), max(2, b[2] // 6), ui.WHITE, -1, cv2.LINE_AA)
        self.bubbles = keep
        live = []
        for p in self.pops:
            p[3] -= dt
            if p[3] > 0:
                live.append(p)
                k = 1 - p[3] / 0.35
                c = GOLD if p[4] else ui.WHITE
                for a in range(8):
                    ang = a * math.pi / 4
                    r1, r2 = p[2] * (0.6 + k), p[2] * (0.9 + k * 1.2)
                    cv2.line(img, (int(p[0] + math.cos(ang) * r1), int(p[1] + math.sin(ang) * r1)), (int(p[0] + math.cos(ang) * r2), int(p[1] + math.sin(ang) * r2)), c, 2, cv2.LINE_AA)
        self.pops = live
        for h in hands:
            for i in (4, 8, 12):
                cv2.circle(img, h.pts[i], 8, ui.ACCENT, 2, cv2.LINE_AA)
        self.status = f"Score {self.score}  ·  {int(math.ceil(self.left))}s  ·  Best {self.best}"
        if self.over:
            ui.big_message(img, "Time's up", f"Score {self.score}  ·  open palm or R to play again")
            if t - self.end_t > 1.5 and any(h.gesture == "OPEN PALM" for h in hands):
                self.restart()

    def key(self, k):
        if k == ord("r"):
            self.restart()
