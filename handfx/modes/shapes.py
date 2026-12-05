import math

import cv2
import numpy as np

from .. import ui
from ..hands import dist
from .base import Edge, Mode


def cube():
    v = [(x, y, z) for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]
    f = [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]
    return np.array(v, float), f


def pyramid():
    v = [(-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1), (0, -1.3, 0)]
    f = [(0, 1, 2, 3), (0, 4, 1), (1, 4, 2), (2, 4, 3), (3, 4, 0)]
    return np.array(v, float), f


def diamond():
    v = [(1.2, 0, 0), (-1.2, 0, 0), (0, 1.4, 0), (0, -1.4, 0), (0, 0, 1.2), (0, 0, -1.2)]
    f = [(0, 2, 4), (4, 2, 1), (1, 2, 5), (5, 2, 0), (0, 4, 3), (4, 1, 3), (1, 5, 3), (5, 0, 3)]
    return np.array(v, float), f


def ring(n=14):
    v = []
    for i in range(n):
        a = 2 * math.pi * i / n
        for rr, zz in ((1.3, -0.3), (1.3, 0.3), (0.8, 0.3), (0.8, -0.3)):
            v.append((math.cos(a) * rr, math.sin(a) * rr, zz))
    f = []
    for i in range(n):
        j = (i + 1) % n
        for k in range(4):
            k2 = (k + 1) % 4
            f.append((i * 4 + k, j * 4 + k, j * 4 + k2, i * 4 + k2))
    return np.array(v, float), f


class Shapes(Mode):
    name = "3D"
    hint = "Pinch + drag to spin  ·  pinch with both hands to move, resize, twist  ·  thumb to pinky = next shape"
    SHAPES = [("Cube", cube()), ("Pyramid", pyramid()), ("Diamond", diamond()), ("Ring", ring())]

    def __init__(self):
        super().__init__()
        self.i = 0
        self.rx, self.ry, self.rz = 0.5, 0.6, 0.0
        self.vx, self.vy = 0.3, 0.5
        self.scale = 110.0
        self.center = None
        self.grab = None
        self.two = None
        self.edge = Edge()

    def update(self, img, hands, dt, t):
        H, W = img.shape[:2]
        if self.center is None:
            self.center = [W / 2, H / 2]
        for i, h in enumerate(hands):
            if self.edge.rising(i, h.thumb_pinky()):
                self.i = (self.i + 1) % len(self.SHAPES)
        pinching = [h for h in hands if h.pinch() < 0.35]
        if len(pinching) >= 2:
            pa, pb = pinching[0].pinch_point(), pinching[1].pinch_point()
            d = max(dist(pa, pb), 1)
            ang = math.atan2(pb[1] - pa[1], pb[0] - pa[0])
            if self.two is not None:
                d0, a0, s0, z0 = self.two
                self.scale = max(30, min(400, s0 * d / d0))
                self.rz = z0 + (ang - a0)
            else:
                self.two = (d, ang, self.scale, self.rz)
            self.center = [(pa[0] + pb[0]) / 2, (pa[1] + pb[1]) / 2]
            self.grab = None
            self.vx *= 0.9
            self.vy *= 0.9
            cv2.line(img, pa, pb, ui.DIM, 1, cv2.LINE_AA)
        else:
            self.two = None
            if pinching:
                p = pinching[0].pinch_point()
                if self.grab is not None:
                    dx, dy = p[0] - self.grab[0], p[1] - self.grab[1]
                    self.vy = dx / 120 / max(dt, 1e-3) * 0.5 + self.vy * 0.5
                    self.vx = -dy / 120 / max(dt, 1e-3) * 0.5 + self.vx * 0.5
                self.grab = p
                cv2.circle(img, p, 12, ui.WHITE, 2, cv2.LINE_AA)
            else:
                self.grab = None
                self.vx *= 0.985
                self.vy *= 0.985
        self.rx += self.vx * dt
        self.ry += self.vy * dt
        self.render(img, t)
        for h in hands:
            ui.draw_tips(img, h, (4, 8, 20), 4)
        self.status = self.SHAPES[self.i][0]

    def render(self, img, t):
        v, faces = self.SHAPES[self.i][1]
        cx, cy, cz = math.cos(self.rx), math.cos(self.ry), math.cos(self.rz)
        sx, sy, sz = math.sin(self.rx), math.sin(self.ry), math.sin(self.rz)
        Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
        Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
        Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
        p = v @ (Rz @ Ry @ Rx).T
        z = p[:, 2] + 5.0
        f = 5.0 * self.scale
        xy = np.stack([self.center[0] + p[:, 0] * f / z, self.center[1] + p[:, 1] * f / z], axis=1)
        light = np.array([0.3, -0.5, -0.8])
        light /= np.linalg.norm(light)
        order = sorted(range(len(faces)), key=lambda k: -np.mean(z[list(faces[k])]))
        overlay = img.copy()
        for k in order:
            idx = list(faces[k])
            a, b, c = p[idx[0]], p[idx[1]], p[idx[2]]
            n = np.cross(b - a, c - a)
            n = n / (np.linalg.norm(n) or 1.0)
            shade = 0.35 + 0.65 * abs(float(n @ light))
            col = ui.hue_color(t * 25 + k * 18, 200, int(255 * shade))
            poly = xy[idx].astype(np.int32)
            cv2.fillPoly(overlay, [poly], col, cv2.LINE_AA)
            cv2.polylines(overlay, [poly], True, ui.WHITE, 2, cv2.LINE_AA)
        img[:] = cv2.addWeighted(overlay, 0.85, img, 0.15, 0)

    def key(self, k):
        if k == ord("f"):
            self.i = (self.i + 1) % len(self.SHAPES)
