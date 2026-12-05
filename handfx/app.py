import argparse
import sys
import time
import cv2
import mediapipe as mp
import numpy as np
from mediapipe.tasks.python import BaseOptions
from mediapipe.tasks.python import vision

from . import ui
from .camera import Camera, open_first
from .hands import Hand, Smoother
from .modes import all_modes
from .paths import CAM_FILE, MODEL, MODEL_URL, SNAP_DIR
DISPLAY_W = 960
DETECT_W = 768
WINDOW = "handfx"
KEYS = [
    ("1-9  tab", "switch mode (or hold two fists)"),
    ("n", "next camera"),
    ("m", "mirror"),
    ("b", "hide camera"),
    ("g", "smoothing on / off"),
    ("s", "screenshot"),
    ("h", "this help"),
    ("q", "quit"),
]


def saved_camera():
    try:
        return int(CAM_FILE.read_text().strip())
    except (OSError, ValueError):
        return None


def draw_hud(img, modes, current, switched_t, now, show_help, fps, smoothing):
    H, W = img.shape[:2]
    mode = modes[current]
    ui.pill(img, [(str(current + 1), ui.ACCENT, True), (mode.name, ui.WHITE, True)], 16, 16, 16)
    if mode.status:
        ui.pill(img, mode.status, W - 16, 16, 15, anchor="r")
    age = now - switched_t
    if age < 1.4:
        a = min(1.0, (1.4 - age) / 0.4)
        ui.draw_text(img, mode.name, W // 2, int(H * 0.36), 56, ui.WHITE, True, "c", alpha=a, shadow=True)
    if age < 6.0 and not show_help:
        a = min(1.0, (6.0 - age) / 0.6)
        ui.pill(img, mode.hint, W // 2, H - 56, 14, anchor="c", alpha=a)
    ui.draw_notes(img)
    ui.draw_text(img, "h  help", W - 16, H - 30, 13, ui.DIM, False, "r", alpha=0.85, shadow=True)
    if show_help:
        draw_help(img, modes, current, fps, smoothing)


def draw_help(img, modes, current, fps, smoothing):
    H, W = img.shape[:2]
    pw, ph = 760, 44 + len(modes) * 30 + 30 + len(KEYS) * 24 + 56
    x, y = (W - pw) // 2, max(10, (H - ph) // 2)
    ui.panel(img, x, y, pw, ph, 0.78, 18)
    ui.draw_text(img, "handfx", x + 28, y + 20, 24, ui.WHITE, True)
    ui.draw_text(img, f"{fps:.0f} fps  ·  smoothing {'on' if smoothing else 'off'}", x + pw - 28, y + 26, 13, ui.DIM, False, "r")
    yy = y + 64
    for i, m in enumerate(modes):
        c = ui.ACCENT if i == current else ui.WHITE
        ui.draw_text(img, str(i + 1), x + 28, yy, 15, ui.ACCENT, True)
        ui.draw_text(img, m.name, x + 52, yy, 15, c, True)
        ui.draw_text(img, short(m.hint), x + 140, yy + 1, 13, ui.DIM)
        yy += 30
    yy += 14
    for k, d in KEYS:
        ui.draw_text(img, k, x + 28, yy, 13, ui.WHITE, True)
        ui.draw_text(img, d, x + 140, yy, 13, ui.DIM)
        yy += 24


def short(s, n=86):
    return s if len(s) <= n else s[: n - 1].rstrip() + "…"


def ensure_model():
    if MODEL.exists():
        return True
    import ssl
    import urllib.request

    print("Downloading the hand model (about 8 MB, first run only)...")
    try:
        import certifi

        ctx = ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        ctx = ssl.create_default_context()
    MODEL.parent.mkdir(parents=True, exist_ok=True)
    tmp = MODEL.with_suffix(".part")
    try:
        with urllib.request.urlopen(MODEL_URL, context=ctx, timeout=60) as r, open(tmp, "wb") as f:
            f.write(r.read())
        tmp.replace(MODEL)
        return True
    except Exception as e:
        print(f"Download failed: {e}")
        print(f"Get it manually from {MODEL_URL} and save it as {MODEL}")
        return False


def build_landmarker():
    options = vision.HandLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=str(MODEL)),
        running_mode=vision.RunningMode.VIDEO,
        num_hands=2,
        min_hand_detection_confidence=0.5,
        min_hand_presence_confidence=0.5,
        min_tracking_confidence=0.5,
    )
    return vision.HandLandmarker.create_from_options(options)


def main():
    parser = argparse.ArgumentParser(prog="handfx", description="Webcam hand tracking playground")
    parser.add_argument("--camera", type=int, default=None, help="camera index to use")
    args = parser.parse_args()

    if not ensure_model():
        sys.exit(1)

    if args.camera is not None:
        order = [args.camera]
    else:
        s = saved_camera()
        order = ([s] if s is not None else []) + [1, 0, 2, 3]
    cam = open_first(order)
    if cam is None:
        print("Can't open a camera.")
        print("macOS: System Settings > Privacy & Security > Camera, allow your terminal app, then reopen it.")
        sys.exit(1)
    print(f"handfx: using camera {cam.index} (press n in the window to switch)")

    landmarker = build_landmarker()
    smoother = Smoother()
    modes = all_modes()
    current = 0
    mirror = True
    show_cam = True
    show_help = False
    fps = 0.0
    prev = time.time()
    start = prev
    switched_t = prev
    last_ts = -1
    last_seq = -1
    fist_t = 0.0

    cv2.namedWindow(WINDOW, cv2.WINDOW_NORMAL)
    cv2.resizeWindow(WINDOW, 1280, 720)

    while True:
        seq, frame = cam.read()
        if seq == last_seq or frame is None:
            if (cv2.waitKey(2) & 0xFF) in (ord("q"), 27):
                break
            continue
        last_seq = seq

        fh, fw = frame.shape[:2]
        dw, dh = DISPLAY_W, int(DISPLAY_W * fh / fw)
        img = cv2.resize(frame, (dw, dh), interpolation=cv2.INTER_AREA)
        if mirror:
            img = cv2.flip(img, 1)

        small = cv2.resize(img, (DETECT_W, int(DETECT_W * dh / dw)), interpolation=cv2.INTER_AREA)
        ts = max(last_ts + 1, int((time.time() - start) * 1000))
        last_ts = ts
        result = landmarker.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(small, cv2.COLOR_BGR2RGB)), ts)

        raw = []
        for i, lms in enumerate(result.hand_landmarks):
            label = result.handedness[i][0].category_name if result.handedness else "Hand"
            raw.append(Hand([(l.x * dw, l.y * dh) for l in lms], label))
        now = time.time()
        hands = smoother.update(raw, now)

        if not show_cam:
            img = np.zeros_like(img)

        dt = min(0.1, now - prev)
        prev = now
        fps = 0.9 * fps + 0.1 / max(dt, 1e-6)

        if len(hands) >= 2 and hands[0].gesture == "FIST" and hands[1].gesture == "FIST":
            fist_t += dt
            if fist_t > 0.7 and now - switched_t > 1.5:
                current = (current + 1) % len(modes)
                switched_t = now
                fist_t = 0.0
        else:
            fist_t = 0.0

        modes[current].update(img, hands, dt, now)
        draw_hud(img, modes, current, switched_t, now, show_help, fps, smoother.enabled)

        cv2.imshow(WINDOW, img)
        key = cv2.waitKey(1) & 0xFF
        if key in (ord("q"), 27):
            break
        if ord("1") <= key <= ord("0") + len(modes):
            current = key - ord("1")
            switched_t = now
        elif key == 9:
            current = (current + 1) % len(modes)
            switched_t = now
        elif key == ord("m"):
            mirror = not mirror
        elif key == ord("b"):
            show_cam = not show_cam
        elif key == ord("h"):
            show_help = not show_help
        elif key == ord("g"):
            smoother.enabled = not smoother.enabled
            ui.notify(f"Smoothing {'on' if smoother.enabled else 'off'}")
        elif key == ord("s"):
            SNAP_DIR.mkdir(exist_ok=True)
            name = time.strftime("screen_%Y%m%d_%H%M%S.png")
            cv2.imwrite(str(SNAP_DIR / name), img)
            ui.notify(f"Saved snapshots/{name}")
        elif key == ord("n"):
            old = cam.index
            cam.close()
            nxt = open_first([(old + k) % 5 for k in range(1, 6)])
            cam = nxt if nxt is not None else Camera(old)
            CAM_FILE.write_text(str(cam.index))
            ui.notify(f"Camera {cam.index}")
            last_seq = -1
        elif key != 255:
            modes[current].key(key)

    landmarker.close()
    cam.close()
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
