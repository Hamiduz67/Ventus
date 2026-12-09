import math, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import render as R
from render2 import *
def big(text, size=104, color=(240,240,235)):
    f = ImageFont.truetype(R.FONT, size)
    lines = text.split("\n"); w = max(int(f.getlength(l)) for l in lines) + 80; h = int(size*1.25)*len(lines) + 40
    im = Image.new("RGBA", (w, h), (0,0,0,0)); d = ImageDraw.Draw(im)
    for k,l in enumerate(lines):
        x = (w-int(f.getlength(l)))//2; y = 20 + k*int(size*1.25)
        d.text((x,y), l, font=f, fill=color, stroke_width=7, stroke_fill=(0,0,0,255))
    return np.array(im)
Q1, Q2, Q3 = big("YE CHAABI\nKIS TALE KI?"), big("WO SIGNATURE\nKISNE KIYE?"), big("AUR REHAN...\nKAHAN HAI?")

def cam(t, t0, t1, a, b):
    k = smooth(t0, t1, t); return [lerp(a[i], b[i], k) for i in range(3)]


def walk(bg, t, ts, te, xa, xb, fy, hgt, camf, step=0.36, flip=False, idle="walkA"):
    k = smooth(ts, te, t); x = lerp(xa, xb, k)
    moving, name, bob, _ = walk_pose(t, ts, te, step)
    cx, cy, z = camf(x)
    frame, rects, (x0, y0) = scene(bg, cx, cy, z, W, H, [dict(name=name if moving else idle, fx=x, fy=fy, hgt=hgt, bob=bob, flip=flip)])
    d = -1 if flip else 1
    puffs = [(ts + n * step, lerp(xa, xb, smooth(ts, te, ts + n * step)) - 40 * d, fy, -d) for n in range(1, int((te - ts) / step) + 1)]
    dust(frame, puffs, t, z, x0, y0)
    return frame


def dark_key(t, t0, key_img, beat_t0, sc=0.78, y=430, extra=0.0):
    frame, _, _ = scene(3, 760, 1300, 1.1, W, H)
    frame = (frame.astype(np.float32) * 0.40).astype(np.uint8)
    frame = np.clip(frame.astype(np.int16) + (R.GLOW * 0.55).astype(np.int16), 0, 255).astype(np.uint8)
    pulse = max(0.0, math.sin((t - beat_t0) * 2 * math.pi / 0.95)) ** 6
    beat = 1.0 + 0.05 * pulse
    key = cv2.resize(key_img, (int(key_img.shape[1] * sc * beat), int(key_img.shape[0] * sc * beat)), interpolation=cv2.INTER_AREA)
    frame = burst(frame, W // 2, 900, 0.10 + 0.10 * pulse + extra)
    blend(frame, key, (W - key.shape[1]) // 2, y, smooth(t0, t0 + 0.8, t))
    return frame, 5 * pulse

