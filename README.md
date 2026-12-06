# palmistry

hand tracking thing. you wave your hands at the webcam and stuff happens. thats it thats the project

it tracks both hands (21 points each, mediapipe does the heavy lifting not me) and turns them into effects and lil games. portal between your hands, fruit slicing, lightsabers, 3d shapes, air drawing, whatever. made it at like 2am, it works, dont ask too many questions

runs fully on your machine. no account, no cloud, nothing

## run it

```bash
git clone https://github.com/RynLarps/palmistry.git
cd palmistry
bash run.sh
```

first run installs stuff and grabs the hand model (~8 mb), takes a few minutes. go get water or something. after that it opens in like 2 seconds

on mac you gotta let your terminal use the camera: **System Settings > Privacy & Security > Camera**, turn it on, reopen the terminal. yes you have to reopen it. no i dont know why either

needs python 3.9+ and a webcam. tested on my macbook (apple silicon). windows/linux probably work idk havent tried

## modes

number keys, `tab`, or just hold up **two fists** to switch. fists is more fun

| # | mode | what it does |
|---|------|--------------|
| 1 | **portal** | thumbs + index fingers of both hands make a shape, inside gets a filter. invert, thermal, edge, rainbow, ascii, glitch, kaleido, neon, sketch, blur, pixel, noir, comic, zoom. touch thumb to pinky for the next one. `space` saves a pic. this is the main one ngl |
| 2 | **track** | skeleton, finger count, gesture names. thumbs up, peace, rock on, shaka, ok, fist etc |
| 3 | **3d** | pinch + drag to spin a cube/pyramid/diamond/ring. pinch with both hands to move, resize, twist it |
| 4 | **slice** | fruit ninja but worse. swipe fast, dont hit bombs, 3 misses and ur done |
| 5 | **saber** | point your index finger, blade comes out. cross two blades, sparks. pew |
| 6 | **draw** | pinch to paint in the air, peace sign erases |
| 7 | **sparks** | fingertips shoot sparks. make a fist and its a black hole. kinda hypnotic |
| 8 | **bubbles** | pop bubbles for 45 secs. gold ones are +5 |
| 9 | **volume** | pinch to change your mac volume. mac only. felt cool, mostly useless |

## keys

| key | does |
|-----|------|
| `1`-`9`, `tab` | switch mode |
| `f` | next filter / shape / color |
| `n` | next camera (it remembers) |
| `m` | mirror |
| `b` | hide the camera feed |
| `g` | smoothing on/off |
| `s` | screenshot, goes in `snapshots/` |
| `h` | help |
| `q` | quit. go to sleep |

if it grabs the wrong camera (looking at you iphone continuity camera) press `n`, or run `bash run.sh --camera 0`

## if tracking is being weird

- more light on your hands. seriously this fixes like 90% of it
- plain background helps
- dont shove your hands in the camera, arm's length is good

## how it works (short version)

webcam frame → mediapipe hand landmarker → 21 points per hand. a one euro filter smooths them so they dont jitter when ur hand is still but still keep up when u move fast. then its just geometry. which fingers are up, how close thumb and index are, how fast ur fingertip is moving. every mode is built on that

```
handfx/
  app.py        main loop, hud, keys
  camera.py     webcam on its own thread so it doesnt lag
  hands.py      landmarks, gestures, smoothing
  filters.py    portal filters
  ui.py         text and drawing stuff
  modes/        one file per mode
models/         hand model lands here on first run
```

wanna add a mode? make a class with `name`, `hint`, `update(img, hands, dt, t)` and maybe `key(k)`, then add it in `handfx/modes/__init__.py`. thats literally it

## credits

- hand model: [mediapipe hand landmarker](https://ai.google.dev/edge/mediapipe/solutions/vision/hand_landmarker) by google, apache 2.0. they did the hard part

## license

MIT. do whatever
