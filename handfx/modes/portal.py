import time

import cv2
import numpy as np

from .. import ui
from ..filters import FILTERS
from ..paths import SNAP_DIR
from .base import Edge, Mode


class Portal(Mode):
    name = "Portal"
    hint = "Thumbs + index fingers of both hands make the shape  ·  thumb to pinky = next filter  ·  space = snap"

    def __init__(self):
        super().__init__()
        self.f = 0
        self.edge = Edge()
        self.flash = 0.0
        self.snap = False

    def update(self, img, hands, dt, t):
        H, W = img.shape[:2]
        for i, h in enumerate(hands):
            if self.edge.rising(i, h.thumb_pinky()):
                self.next()
        poly = None
        if len(hands) >= 2:
            a, b = hands[0], hands[1]
            poly = np.array([a.pts[8], b.pts[8], b.pts[4], a.pts[4]], np.int32)
            x1, y1 = np.clip(poly.min(axis=0), 0, [W - 1, H - 1])
            x2, y2 = np.clip(poly.max(axis=0) + 1, 1, [W, H])
            if x2 - x1 < 8 or y2 - y1 < 8:
                poly = None
        if poly is not None:
            roi = img[y1:y2, x1:x2]
            eff = FILTERS[self.f][1](roi, x1, y1, t)
            mask = np.zeros((y2 - y1, x2 - x1), np.uint8)
            cv2.fillPoly(mask, [poly - [x1, y1]], 255)
            m = mask > 0
            roi[m] = eff[m]
            cv2.polylines(img, [poly], True, ui.WHITE, 2, cv2.LINE_AA)
            if self.snap:
                self.save(img[y1:y2, x1:x2].copy())
        elif self.snap:
            self.save(img.copy())
        self.snap = False
        for h in hands:
            ui.draw_skeleton(img, h, light=True)
            for j in (4, 8):
                cv2.circle(img, h.pts[j], 7, ui.WHITE, -1, cv2.LINE_AA)
        if poly is None:
            ui.pill(img, "Show both hands to open a portal", W // 2, H // 2 - 18, 17, anchor="c")
        if self.flash > 0:
            img[:] = cv2.addWeighted(img, 1 - self.flash, np.full_like(img, 255), self.flash, 0)
            self.flash = max(0.0, self.flash - dt * 3)
        self.status = FILTERS[self.f][0]

    def next(self):
        self.f = (self.f + 1) % len(FILTERS)

    def save(self, pic):
        SNAP_DIR.mkdir(exist_ok=True)
        name = time.strftime("portal_%Y%m%d_%H%M%S.png")
        cv2.imwrite(str(SNAP_DIR / name), pic)
        ui.notify(f"Saved snapshots/{name}")
        self.flash = 0.6

    def key(self, k):
        if k == ord("f"):
            self.next()
        elif k == ord(" "):
            self.snap = True
