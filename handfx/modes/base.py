class Mode:
    name = ""
    hint = ""

    def __init__(self):
        self.status = ""

    def update(self, img, hands, dt, t):
        pass

    def key(self, k):
        pass


class Edge:
    def __init__(self):
        self.prev = {}

    def rising(self, key, value):
        r = value and not self.prev.get(key, False)
        self.prev[key] = value
        return r
