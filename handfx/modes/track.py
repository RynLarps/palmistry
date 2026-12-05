from collections import deque

import cv2

from .. import ui
from .base import Mode


class Track(Mode):
    name = "Track"
    hint = "21-point skeleton, finger count and gestures"

    def __init__(self):
        super().__init__()
        self.trail = deque(maxlen=24)

    def update(self, img, hands, dt, t):
        if hands:
            self.trail.appendleft(hands[0].pts[8])
        else:
            self.trail.clear()
        n = len(self.trail)
        for k in range(1, n):
            cv2.line(img, self.trail[k - 1], self.trail[k], ui.ACCENT, max(1, int(6 * (1 - k / n))), cv2.LINE_AA)
        for h in hands:
            ui.draw_skeleton(img, h)
            x = min(q[0] for q in h.pts)
            y = min(q[1] for q in h.pts)
            parts = [(h.label, ui.WHITE, True), (str(h.count), ui.ACCENT, True)]
            if h.gesture:
                parts.append((h.gesture.title(), ui.DIM, False))
            ui.pill(img, parts, max(8, x - 10), max(64, y - 44), 14)
        total = sum(h.count for h in hands)
        self.status = f"{total} finger{'s' if total != 1 else ''}"
