import math
import random
from collections import deque

import cv2

from .. import ui
from ..hands import dist, seg_point_dist
from .base import Mode

FRUITS = [
    ((60, 170, 60), (70, 70, 235)),
    ((30, 140, 255), (90, 200, 255)),
    ((40, 40, 210), (200, 230, 245)),
    ((40, 230, 250), (170, 250, 255)),
    ((40, 110, 90), (90, 220, 160)),
    ((150, 60, 120), (230, 170, 220)),
]
GRAVITY = 900.0


class Slice(Mode):
    name = "Slice"
    hint = "Swipe your index finger fast to slice fruit  ·  avoid bombs  ·  3 misses and you're out"

    def __init__(self):
        super().__init__()
        self.best = 0
        self.restart()

    def restart(self):
        self.items = []
        self.halves = []
        self.juice = []
        self.score = 0
        self.lives = 3
        self.spawn = 1.0
        self.over = False
        self.end_t = 0.0
        self.prev_tip = {}
        self.trail = {}
        self.combo_t = 0.0
        self.combo = 0

    def spawn_wave(self, W, H):
        level = min(1.0, self.score / 80)
        self.spawn = random.uniform(0.7, 1.4) * (1 - 0.45 * level)
        for _ in range(random.choice([1, 1, 1, 2, 2, 3])):
            x = random.uniform(W * 0.15, W * 0.85)
            self.items.append({
                "x": x,
                "y": H + 40,
                "vx": (W / 2 - x) * random.uniform(0.4, 0.9) + random.uniform(-60, 60),
                "vy": -random.uniform(math.sqrt(2 * GRAVITY * H * 0.55), math.sqrt(2 * GRAVITY * H * 0.85)),
                "r": random.randint(28, 40),
                "bomb": random.random() < 0.12 + 0.1 * level,
                "kind": random.randrange(len(FRUITS)),
                "rot": 0.0,
            })

    def burst(self, x, y, color, n, speed):
        for _ in range(n):
            a = random.uniform(0, 2 * math.pi)
            s = random.uniform(speed * 0.25, speed)
            self.juice.append([x, y, math.cos(a) * s, math.sin(a) * s, 0.6, color])

    def update(self, img, hands, dt, t):
        H, W = img.shape[:2]
        if not self.over:
            self.spawn -= dt
            if self.spawn <= 0:
                self.spawn_wave(W, H)
        blades = []
        for i, h in enumerate(hands):
            tip = h.pts[8]
            prev = self.prev_tip.get(i)
            self.prev_tip[i] = tip
            self.trail.setdefault(i, deque(maxlen=10)).appendleft(tip)
            if prev is not None and dist(prev, tip) / max(dt, 1e-3) > 700:
                blades.append((prev, tip))
        for i in list(self.trail):
            if i >= len(hands):
                self.trail[i].clear()
                self.prev_tip.pop(i, None)
        keep = []
        sliced = 0
        for it in self.items:
            it["vy"] += GRAVITY * dt
            it["x"] += it["vx"] * dt
            it["y"] += it["vy"] * dt
            it["rot"] += dt * 3
            hit = None
            if not self.over:
                for a, b in blades:
                    if seg_point_dist(a, b, (it["x"], it["y"])) < it["r"] + 8:
                        hit = (a, b)
                        break
            if hit:
                if it["bomb"]:
                    self.lives = 0
                    self.burst(it["x"], it["y"], (60, 120, 255), 40, 600)
                    ui.notify("BOOM")
                else:
                    sliced += 1
                    self.score += 1
                    a, b = hit
                    ang = math.atan2(b[1] - a[1], b[0] - a[0])
                    nx, ny = -math.sin(ang), math.cos(ang)
                    for sgn in (1, -1):
                        self.halves.append({"x": it["x"], "y": it["y"], "vx": it["vx"] + sgn * nx * 160, "vy": it["vy"] + sgn * ny * 160 - 100, "r": it["r"], "kind": it["kind"], "ang": math.degrees(ang) + (0 if sgn > 0 else 180), "spin": sgn * 200, "life": 1.2})
                    self.burst(it["x"], it["y"], FRUITS[it["kind"]][1], 14, 350)
                continue
            if it["y"] > H + 60 and it["vy"] > 0:
                if not it["bomb"] and not self.over:
                    self.lives -= 1
                continue
            keep.append(it)
            self.draw_item(img, it)
        self.items = keep
        if sliced:
            self.combo = self.combo + sliced if t - self.combo_t < 0.35 else sliced
            self.combo_t = t
            if self.combo >= 3:
                self.score += self.combo
                ui.notify(f"Combo x{self.combo}  +{self.combo}")
                self.combo = 0
        self.draw_halves(img, dt, H)
        self.draw_juice(img, dt)
        for tr in self.trail.values():
            pts = list(tr)
            for k in range(1, len(pts)):
                cv2.line(img, pts[k - 1], pts[k], ui.WHITE, max(1, 10 - k), cv2.LINE_AA)
        if self.lives <= 0 and not self.over:
            self.over = True
            self.end_t = t
            self.best = max(self.best, self.score)
        self.status = f"Score {self.score}  ·  Lives {max(0, self.lives)}  ·  Best {self.best}"
        if self.over:
            ui.big_message(img, "Game over", f"Score {self.score}  ·  open palm or R to play again")
            if t - self.end_t > 1.5 and any(h.gesture == "OPEN PALM" for h in hands):
                self.restart()

    def draw_halves(self, img, dt, H):
        live = []
        for hf in self.halves:
            hf["vy"] += GRAVITY * dt
            hf["x"] += hf["vx"] * dt
            hf["y"] += hf["vy"] * dt
            hf["ang"] += hf["spin"] * dt
            hf["life"] -= dt
            if hf["life"] > 0 and hf["y"] < H + 80:
                live.append(hf)
                outer, inner = FRUITS[hf["kind"]]
                c = (int(hf["x"]), int(hf["y"]))
                cv2.ellipse(img, c, (hf["r"], hf["r"]), hf["ang"], 0, 180, outer, -1, cv2.LINE_AA)
                r2 = int(hf["r"] * 0.8)
                cv2.ellipse(img, c, (r2, r2), hf["ang"], 0, 180, inner, -1, cv2.LINE_AA)
        self.halves = live

    def draw_juice(self, img, dt):
        live = []
        for j in self.juice:
            j[0] += j[2] * dt
            j[1] += j[3] * dt
            j[3] += GRAVITY * 0.6 * dt
            j[4] -= dt
            if j[4] > 0:
                live.append(j)
                cv2.circle(img, (int(j[0]), int(j[1])), 3, j[5], -1, cv2.LINE_AA)
        self.juice = live[-600:]

    def draw_item(self, img, it):
        c = (int(it["x"]), int(it["y"]))
        r = it["r"]
        if it["bomb"]:
            cv2.circle(img, c, r, (30, 30, 30), -1, cv2.LINE_AA)
            cv2.circle(img, c, r, (60, 60, 255), 3, cv2.LINE_AA)
            fx = int(c[0] + math.cos(it["rot"]) * 6)
            cv2.line(img, (c[0], c[1] - r), (fx, c[1] - r - 14), (120, 200, 255), 3, cv2.LINE_AA)
            cv2.circle(img, (fx, c[1] - r - 14), 5, (60, 230, 255), -1, cv2.LINE_AA)
            cv2.line(img, (c[0] - 9, c[1] - 9), (c[0] + 9, c[1] + 9), (60, 60, 255), 3, cv2.LINE_AA)
            cv2.line(img, (c[0] + 9, c[1] - 9), (c[0] - 9, c[1] + 9), (60, 60, 255), 3, cv2.LINE_AA)
            return
        outer, _ = FRUITS[it["kind"]]
        cv2.circle(img, c, r, outer, -1, cv2.LINE_AA)
        hl = tuple(min(255, v + 80) for v in outer)
        cv2.circle(img, (int(c[0] - r * 0.35), int(c[1] - r * 0.35)), max(3, r // 4), hl, -1, cv2.LINE_AA)
        cv2.circle(img, c, r, (20, 20, 20), 2, cv2.LINE_AA)

    def key(self, k):
        if k == ord("r"):
            self.restart()
