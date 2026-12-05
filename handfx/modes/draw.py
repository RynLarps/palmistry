import cv2
import numpy as np

from .. import ui
from ..hands import midpoint
from .base import Mode


class Draw(Mode):
    name = "Draw"
    hint = "Pinch to paint  ·  peace sign erases  ·  k = color  ·  c = clear"
    COLORS = [("Rainbow", None), ("Red", (60, 60, 255)), ("Orange", (60, 170, 255)), ("Yellow", (60, 230, 255)), ("Green", (120, 255, 120)), ("Blue", (255, 180, 60)), ("Pink", (200, 110, 255)), ("White", (255, 255, 255))]

    def __init__(self):
        super().__init__()
        self.canvas = None
        self.last = {}
        self.ci = 0

    def color(self, t):
        return self.COLORS[self.ci][1] or ui.hue_color(t * 60)

    def update(self, img, hands, dt, t):
        if self.canvas is None or self.canvas.shape != img.shape:
            self.canvas = np.zeros_like(img)
        active = set()
        for i, h in enumerate(hands):
            p = h.pts
            if h.pinch() < 0.33:
                mid = h.pinch_point()
                c = self.color(t)
                if i in self.last:
                    cv2.line(self.canvas, self.last[i], mid, c, 9, cv2.LINE_AA)
                self.last[i] = mid
                active.add(i)
                cv2.circle(img, mid, 14, c, 2, cv2.LINE_AA)
            elif h.up[1] and h.up[2] and not h.up[3] and not h.up[4]:
                e = midpoint(p[8], p[12])
                cv2.circle(self.canvas, e, 36, (0, 0, 0), -1)
                cv2.circle(img, e, 36, ui.WHITE, 2, cv2.LINE_AA)
            else:
                cv2.circle(img, p[8], 6, ui.WHITE, 2, cv2.LINE_AA)
        for i in list(self.last):
            if i not in active:
                del self.last[i]
        mask = cv2.cvtColor(self.canvas, cv2.COLOR_BGR2GRAY) > 0
        img[mask] = self.canvas[mask]
        for h in hands:
            ui.draw_skeleton(img, h, light=True)
        self.status = f"Brush  ·  {self.COLORS[self.ci][0]}"

    def key(self, k):
        if k == ord("c") and self.canvas is not None:
            self.canvas[:] = 0
            ui.notify("Canvas cleared")
        elif k == ord("k"):
            self.ci = (self.ci + 1) % len(self.COLORS)
