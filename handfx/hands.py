import math

import numpy as np

TIPS = (4, 8, 12, 16, 20)
CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (5, 9), (9, 10), (10, 11), (11, 12),
    (9, 13), (13, 14), (14, 15), (15, 16),
    (13, 17), (0, 17), (17, 18), (18, 19), (19, 20),
]


def dist(p, q):
    return math.hypot(p[0] - q[0], p[1] - q[1])


def midpoint(p, q):
    return (p[0] + q[0]) // 2, (p[1] + q[1]) // 2


def seg_hit(p1, p2, p3, p4):
    d = (p2[0] - p1[0]) * (p4[1] - p3[1]) - (p2[1] - p1[1]) * (p4[0] - p3[0])
    if d == 0:
        return None
    u = ((p3[0] - p1[0]) * (p4[1] - p3[1]) - (p3[1] - p1[1]) * (p4[0] - p3[0])) / d
    v = ((p3[0] - p1[0]) * (p2[1] - p1[1]) - (p3[1] - p1[1]) * (p2[0] - p1[0])) / d
    if 0 <= u <= 1 and 0 <= v <= 1:
        return p1[0] + u * (p2[0] - p1[0]), p1[1] + u * (p2[1] - p1[1])
    return None


def seg_point_dist(a, b, p):
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = dx * dx + dy * dy
    if L == 0:
        return dist(a, p)
    u = max(0.0, min(1.0, ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / L))
    return dist((a[0] + u * dx, a[1] + u * dy), p)


class Hand:
    def __init__(self, pts, label):
        self.pts = pts
        self.label = label
        self.palm = dist(pts[0], pts[9]) or 1.0
        self.up = self._fingers_up()
        self.count = sum(self.up)
        self.gesture = self._gesture()

    def _fingers_up(self):
        p = self.pts
        thumb = dist(p[4], p[17]) > dist(p[3], p[17]) and dist(p[4], p[5]) / self.palm > 0.45
        out = [thumb]
        for tip, pip in ((8, 6), (12, 10), (16, 14), (20, 18)):
            out.append(dist(p[tip], p[0]) > dist(p[pip], p[0]) * 1.1)
        return out

    def pinch(self):
        return dist(self.pts[4], self.pts[8]) / self.palm

    def pinch_point(self):
        return midpoint(self.pts[4], self.pts[8])

    def thumb_pinky(self):
        return dist(self.pts[4], self.pts[20]) / self.palm < 0.35

    def center(self):
        xs = [self.pts[j][0] for j in (0, 5, 9, 13, 17)]
        ys = [self.pts[j][1] for j in (0, 5, 9, 13, 17)]
        return int(sum(xs) / 5), int(sum(ys) / 5)

    def _gesture(self):
        t, i, m, r, k = self.up
        p = self.pts
        if self.pinch() < 0.25 and m and r and k:
            return "OK"
        if not any(self.up):
            return "FIST"
        if all(self.up):
            return "OPEN PALM"
        if t and not any((i, m, r, k)):
            return "THUMBS UP" if p[4][1] < p[2][1] else "THUMBS DOWN"
        if i and m and not r and not k:
            return "PEACE"
        if i and k and not m and not r:
            return "ROCK ON"
        if t and k and not i and not m and not r:
            return "SHAKA"
        if t and i and not m and not r and not k:
            return "L"
        if i and not any((m, r, k)):
            return "POINT"
        return ""


class OneEuro:
    def __init__(self, x, t, min_cut=1.2, beta=0.012, d_cut=1.0):
        self.x = x.copy()
        self.dx = np.zeros_like(x)
        self.t = t
        self.min_cut = min_cut
        self.beta = beta
        self.d_cut = d_cut

    @staticmethod
    def alpha(cut, dt):
        r = 2 * math.pi * cut * dt
        return r / (r + 1)

    def __call__(self, x, t):
        dt = max(t - self.t, 1e-3)
        self.t = t
        ad = self.alpha(self.d_cut, dt)
        self.dx = ad * (x - self.x) / dt + (1 - ad) * self.dx
        a = self.alpha(self.min_cut + self.beta * np.abs(self.dx), dt)
        self.x = a * x + (1 - a) * self.x
        return self.x


class Smoother:
    HOLD = 0.15

    def __init__(self):
        self.tracks = []
        self.enabled = True

    def update(self, raw, t):
        if not self.enabled:
            self.tracks = []
            hands = [Hand([(int(x), int(y)) for x, y in h.pts], h.label) for h in raw]
            hands.sort(key=lambda h: h.pts[0][0])
            return hands
        free = list(range(len(self.tracks)))
        out = []
        for h in raw:
            x = np.array(h.pts, np.float64)
            best, bd = None, 1e9
            for k in free:
                d = dist(self.tracks[k]["pts"][0], h.pts[0])
                if d < bd:
                    best, bd = k, d
            if best is not None and bd < 0.9 * max(h.palm, 80) + 60:
                free.remove(best)
                tr = self.tracks[best]
                tr["pts"] = tr["f"](x, t)
                tr["seen"] = t
                tr["label"] = h.label
            else:
                tr = {"f": OneEuro(x, t), "pts": x, "seen": t, "label": h.label}
                self.tracks.append(tr)
            out.append(tr)
        keep = []
        for tr in self.tracks:
            if t - tr["seen"] <= self.HOLD:
                keep.append(tr)
                if not any(tr is o for o in out):
                    out.append(tr)
        self.tracks = keep
        hands = [Hand([(int(p[0]), int(p[1])) for p in tr["pts"]], tr["label"]) for tr in out]
        hands.sort(key=lambda h: h.pts[0][0])
        return hands
