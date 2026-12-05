import sys
import threading
import time

import cv2


class Camera:
    def __init__(self, index):
        self.index = index
        backend = cv2.CAP_AVFOUNDATION if sys.platform == "darwin" else cv2.CAP_ANY
        self.cap = cv2.VideoCapture(index, backend)
        self.cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
        self.cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)
        self.frame = None
        self.seq = 0
        self.lock = threading.Lock()
        self.running = False
        self.ok = False
        self.thread = None
        if self.cap.isOpened():
            ok, f = self.cap.read()
            if ok:
                self.ok = True
                self.frame = f
                self.running = True
                self.thread = threading.Thread(target=self._loop, daemon=True)
                self.thread.start()
        if not self.ok:
            self.cap.release()

    def _loop(self):
        while self.running:
            ok, f = self.cap.read()
            if not ok:
                time.sleep(0.005)
                continue
            with self.lock:
                self.frame = f
                self.seq += 1

    def read(self):
        with self.lock:
            return self.seq, self.frame

    def close(self):
        self.running = False
        if self.thread is not None:
            self.thread.join(timeout=1.0)
            self.cap.release()


def open_first(indices):
    seen = set()
    for i in indices:
        if i in seen:
            continue
        seen.add(i)
        cam = Camera(i)
        if cam.ok:
            return cam
    return None
