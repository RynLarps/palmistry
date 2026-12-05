import subprocess
import sys
import time

import cv2

from .. import ui
from .base import Mode


class Volume(Mode):
    name = "Volume"
    hint = "Curl middle, ring and pinky, then pinch thumb + index to set the volume  ·  open hand locks it"

    def __init__(self):
        super().__init__()
        self.vol = None
        self.sent = None
        self.last_send = 0.0

    def update(self, img, hands, dt, t):
        H, W = img.shape[:2]
        if sys.platform != "darwin":
            ui.pill(img, "Volume control only works on macOS", W // 2, H // 2, 17, anchor="c")
            self.status = ""
            return
        for h in hands[:1]:
            p = h.pts
            ui.draw_skeleton(img, h, light=True)
            adjusting = not h.up[2] and not h.up[3] and not h.up[4]
            v = int(max(0, min(100, (h.pinch() - 0.25) / 1.1 * 100)))
            c = ui.ACCENT if adjusting else ui.DIM
            cv2.line(img, p[4], p[8], c, 4, cv2.LINE_AA)
            cv2.circle(img, h.pinch_point(), 9, c, -1, cv2.LINE_AA)
            if adjusting:
                self.vol = v
                now = time.time()
                if (self.sent is None or abs(v - self.sent) >= 2) and now - self.last_send > 0.12:
                    subprocess.Popen(["osascript", "-e", f"set volume output volume {v}"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    self.sent = v
                    self.last_send = now
        x, y1, y2 = W - 52, 90, H - 110
        ui.panel(img, x - 6, y1 - 6, 30, y2 - y1 + 12, 0.55, 15)
        if self.vol is not None:
            fill = int((y2 - y1) * self.vol / 100)
            if fill > 0:
                ui.panel(img, x, y2 - fill, 18, fill, 1.0, 9, ui.ACCENT)
        locked = not hands or hands[0].up[2] or hands[0].up[3] or hands[0].up[4]
        self.status = f"Volume {self.vol if self.vol is not None else '--'}%  ·  {'locked' if locked else 'adjusting'}"
