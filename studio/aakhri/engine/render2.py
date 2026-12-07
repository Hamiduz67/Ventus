import sys, math, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import render as R                      # reuse backgrounds, cards, subtitles, helpers

W, H, FPS, DUR = 1080, 1920, 24, 90.0
CW, CH = R.CW, R.CH
smooth, lerp, blend = R.smooth, R.lerp, R.blend

# ------------------------------------------------------------------ sprites
def load_spr(name):
    a = np.array(Image.open(f"spr/{name}.png").convert("RGBA"))
    rgb = a[..., :3].astype(np.float32) * np.array([0.82, 0.90, 0.96], np.float32)
    a[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    al = a[..., 3].astype(np.float32)
    h, w = al.shape
    rows = al[int(h * 0.15):int(h * 0.55)]
    xs = np.arange(w)[None, :]
    ax = float((rows * xs).sum() / max(rows.sum(), 1))     # torso centre of mass = anchor
    return dict(img=a, ax=ax)
SPR = {n: load_spr(n) for n in ["walkA", "walkB", "sit", "shock", "phone", "stare"]}

def draw_sprite(frame, name, fx, fy, hgt, z, x0, y0, flip=False, bob=0.0, sx=1.0, sy=1.0, op=1.0):
    s = SPR[name]; img = s["img"]; nh, nw = img.shape[:2]
    h = max(2, int(hgt * z * sy)); w = max(2, int(nw * (hgt * z / nh) * sx))
    interp = cv2.INTER_AREA if h < nh else cv2.INTER_CUBIC
    r = cv2.resize(img, (w, h), interpolation=interp)
    ax = s["ax"] * w / nw
    if flip:
        r = r[:, ::-1]; ax = w - ax
    px = (fx - x0) * z; py = (fy - y0) * z - bob * z
    # contact shadow
    sw, shh = int(w * 0.9), int(46 * z)
    sh = np.zeros((shh * 2, sw, 4), np.uint8)
    cv2.ellipse(sh, (sw // 2, shh), (sw // 2 - 4, shh // 2), 0, 0, 360, (0, 0, 0, 170), -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 7 * z)
    blend(frame, sh, int(px - sw / 2), int(py - shh), op)
    blend(frame, r, int(px - ax), int(py - h), op)
    return (px - ax, py - h, w, h)           # sprite rect in frame coords

def scene(bgkey, cx, cy, z, ow, oh, sprites=(), seed_t=0.0):
    """render a window of a background canvas with sprites; z = output px per canvas px"""
    cw, ch = ow / z, oh / z
    x0 = float(np.clip(cx - cw / 2, 0, CW - cw)); y0 = float(np.clip(cy - ch / 2, 0, CH - ch))
    crop = R.BG[bgkey][int(y0):int(y0 + ch) + 1, int(x0):int(x0 + cw) + 1]
    frame = cv2.resize(crop, (ow, oh), interpolation=cv2.INTER_LINEAR)
    rects = []
    for sp in sprites:
        rects.append(draw_sprite(frame, z=z, x0=x0, y0=y0, **sp))
    return frame, rects, (x0, y0)

# ------------------------------------------------------------------ effects
def shake(frame, amp, t):
    if amp < 0.5: return frame
    rng = np.random.default_rng(int(t * 24) + 99)
    dx, dy = rng.uniform(-amp, amp), rng.uniform(-amp, amp)
    M = np.float32([[1, 0, dx], [0, 1, dy]])
    return cv2.warpAffine(frame, M, (frame.shape[1], frame.shape[0]), borderMode=cv2.BORDER_REFLECT)

_burst_rng = np.random.default_rng(5)
BURST = [(_burst_rng.uniform(0, 2 * math.pi), _burst_rng.uniform(0.008, 0.03), _burst_rng.uniform(150, 420)) for _ in range(72)]
def burst(frame, cx, cy, k, color=255):
    if k <= 0.01: return frame
    m = np.zeros(frame.shape[:2], np.uint8)
    for ang, wid, r0 in BURST:
        r1 = 2200
        p = np.array([[cx + math.cos(ang - wid) * r1, cy + math.sin(ang - wid) * r1],
                      [cx + math.cos(ang + wid) * r1, cy + math.sin(ang + wid) * r1],
                      [cx + math.cos(ang) * r0, cy + math.sin(ang) * r0]], np.int32)
        cv2.fillConvexPoly(m, p, 255)
    a = (m.astype(np.float32) / 255.0 * min(k, 1.0) * 0.85)[..., None]
    return (frame.astype(np.float32) * (1 - a) + color * a).astype(np.uint8)

def dust(frame, puffs, t, z, x0, y0):
    for (tb, wx, wy, d) in puffs:
        age = t - tb
        if 0 <= age < 0.55:
            k = age / 0.55
            for j in range(3):
                px = int((wx + d * (14 + 30 * k) * (j + 1) / 2 - x0) * z); py = int((wy - 14 * k * (j + 1) - y0) * z)
                rad = int((14 + 30 * k + j * 8) * z)
                ov = frame.copy(); cv2.circle(ov, (px, py), rad, (150, 150, 140), -1)
                cv2.addWeighted(ov, 0.22 * (1 - k), frame, 1 - 0.22 * (1 - k), 0, frame)

# halftone dots (fixed grid, rotated), applied in shadows for a printed-comic feel
def make_dots():
    P = np.zeros((H, W), np.float32)
    step = 10
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u = (xx * 0.7071 + yy * 0.7071) % step - step / 2; v = (xx * -0.7071 + yy * 0.7071) % step - step / 2
    P = (np.sqrt(u * u + v * v) < 2.4).astype(np.float32)
    return P
DOTS = make_dots()
YY, XX = np.mgrid[0:H, 0:W].astype(np.float32)
VIG = np.clip(1.15 - np.sqrt(((XX - W / 2) / (W * 0.75)) ** 2 + ((YY - H / 2) / (H * 0.7)) ** 2) * 0.75, 0.25, 1.0)[..., None]

def finish(frame, t, flicker=0.0):
    f = frame.astype(np.float32)
    lum = (f[..., 0] * 0.3 + f[..., 1] * 0.59 + f[..., 2] * 0.11) / 255.0
    f *= (1 - 0.10 * DOTS * (1 - lum) ** 2)[..., None]       # halftone in shadows
    f *= VIG
    f *= np.array([0.97, 1.0, 1.04], np.float32)
    f *= (1.0 + flicker)
    rng = np.random.default_rng(int(t * FPS) + 7)
    f += rng.normal(0, 4.0, (H, W, 1)).astype(np.float32)
    return np.clip(f, 0, 255).astype(np.uint8)

# ------------------------------------------------------------------ panels
def panel(canvas, rect, img, k, side):
    """comic panel with white keyline; slides in from `side` (-1 left, +1 right) as k goes 0->1"""
    x, y, w, h = rect
    ease = 1 - (1 - k) ** 3
    off = int((1 - ease) * 700 * side)
    pad = 7
    x2 = x + off
    cv2.rectangle(canvas, (x2 - pad, y - pad), (x2 + w + pad, y + h + pad), (205, 205, 195), -1)
    xa, xb = max(x2, 0), min(x2 + w, canvas.shape[1])
    if xa < xb:
        canvas[y:y + h, xa:xb] = img[:, xa - x2:xb - x2]

def make_card(name, status, tint):
    w, h = 900, 520
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 60, fill=(12, 20, 26, 255), outline=tint + (255,), width=6)
    d.ellipse((70, 140, 290, 360), fill=(60, 90, 100, 255))
    d.text((140, 170), name[0], font=ImageFont.truetype(R.FONT, 130), fill=(220, 240, 240))
    d.text((330, 130), name, font=ImageFont.truetype(R.FONT, 110), fill=(235, 245, 245))
    d.text((330, 280), status, font=ImageFont.truetype(R.FONT, 64), fill=tint)
    return np.array(im)
CARD_CALL = make_card("Rehan", "calling...", (120, 220, 230))
CARD_MISS = make_card("Rehan", "no answer", (240, 90, 90))

def ring_arcs(frame, cx, cy, k, size=110):
    if k <= 0 or k >= 1: return
    for j in range(3):
        rr = int(size * (0.8 + 0.7 * j) + 60 * k)
        a = max(0.0, 1 - k) * (1 - 0.25 * j)
        ov = frame.copy()
        cv2.ellipse(ov, (cx, cy), (rr, rr), 0, 200, 340, (255, 255, 255), 7)
        cv2.addWeighted(ov, a * 0.9, frame, 1 - a * 0.9, 0, frame)

# ------------------------------------------------------------------ the film
SHOTS = [0, 9, 20, 30, 45, 58, 66, 80, 90]
def shot_of(t):
    for i in range(8):
        if SHOTS[i] <= t < SHOTS[i + 1]: return i + 1
    return 8
def cam_lerp(t, t0, t1, a, b):
    k = smooth(t0, t1, t)
    return [lerp(a[i], b[i], k) for i in range(3)]

def walk_pose(t, ts, te, step=0.36):
    tq = math.floor(t * 12) / 12.0
    moving = ts <= t < te
    idx = int(max(tq - ts, 0) / step)
    name = "walkA" if idx % 2 == 0 else "walkB"
    ph = ((max(tq - ts, 0)) % step) / step
    bob = 18 * math.sin(math.pi * ph) if moving else 0.0
    return moving, name, bob, ts + idx * step

PUFFS = []
def render(t):
    tq = math.floor(t * 12) / 12.0                 # sprite motion "on twos" (12 fps)
    i = shot_of(t)
    flicker = 0.0; shk = 0.0
    frame = None

    if i == 1:
        cx, cy, z = cam_lerp(t, 0, 9, (675, 1300, 1.0), (675, 1380, 1.2))
        k = smooth(0.8, 7.4, t); x = lerp(230, 720, k)
        moving, name, bob, last = walk_pose(t, 0.8, 7.4)
        sprites = [dict(name=name if moving else "walkA", fx=x, fy=1990, hgt=1000, bob=bob)]
        frame, rects, (x0, y0) = scene(1, cx, cy, z, W, H, sprites)
        puffs = [(0.8 + n * 0.36, 230 + (720 - 230) * smooth(0.8, 7.4, 0.8 + n * 0.36) - 40, 1990, -1) for n in range(1, 19)]
        dust(frame, puffs, t, z, x0, y0)

    elif i == 2:
        cx, cy, z = cam_lerp(t, 9, 20, (720, 1450, 1.0), (760, 1650, 1.28))
        breathe = 1 + 0.006 * math.sin(t * 2.2)
        sprites = [dict(name="sit", fx=880, fy=2160, hgt=930, sy=breathe)]
        frame, rects, (x0, y0) = scene(2, cx, cy, z, W, H, sprites)
        flicker = (-0.20 if (int(t * 17) % 11 == 0) else 0.0) + 0.03 * math.sin(t * 40)
        if t > 12.0:
            kk = smooth(12.0, 12.45, t); k2 = smooth(19.2, 20.0, t)
            over = 1 + 0.14 * math.exp(-(t - 12.0) * 9) * math.cos((t - 12.0) * 22)    # springy pop
            sc = lerp(0.6, 1.0, kk) * over * (1 + 0.01 * (t - 12))
            frame = (frame.astype(np.float32) * (1 - 0.60 * kk * (1 - k2))).astype(np.uint8)
            card = cv2.resize(R.REPORT, (int(R.REPORT.shape[1] * sc), int(R.REPORT.shape[0] * sc)), interpolation=cv2.INTER_AREA)
            M = cv2.getRotationMatrix2D((card.shape[1] / 2, card.shape[0] / 2), -2.5 * (1 - kk) - 1.0, 1.0)
            card = cv2.warpAffine(card, M, (card.shape[1], card.shape[0]))
            cxp, cyp = (W - card.shape[1]) // 2, int(290 - 8 * (t - 12))
            shadow = np.zeros_like(card); shadow[..., 3] = (card[..., 3] * 0.55).astype(np.uint8)
            blend(frame, cv2.GaussianBlur(shadow, (0, 0), 14), cxp + 20, cyp + 28, kk * (1 - k2))
            blend(frame, card, cxp, cyp, kk * (1 - k2))
            shk = 16 * math.exp(-(t - 12.0) * 10)

    elif i == 3:
        cx, cy, z = cam_lerp(t, 20, 30, (790, 1560, 1.12), (800, 1500, 1.42))
        since = t - 21.0
        punch = 1.0
        if since >= 0:
            punch = 1 + 0.12 * math.exp(-since * 7) * math.cos(since * 18)
        recoil = -40 * math.exp(-max(since, 0) * 6) if since >= 0 else 0
        sprites = [dict(name="shock", fx=800 + recoil, fy=2210, hgt=1080 * punch if since >= 0 else 1080, bob=math.sin(tq * 1.4) * 3)]
        frame, rects, (x0, y0) = scene(2, cx, cy, z, W, H, sprites)
        flicker = (-0.22 if (int(t * 19) % 13 == 0) else 0.0)
        if 21.0 <= t < 21.08:
            frame = 255 - frame                                  # impact frame: inverted
        elif 21.08 <= t < 21.7:
            hx, hy, hw, hh = rects[0]
            frame = burst(frame, int(hx + hw * 0.5), int(hy + hh * 0.14), 1 - (t - 21.08) / 0.62)
        shk = 26 * math.exp(-max(since, 0) * 5) if since >= 0 else 0

    elif i == 4:
        if t < 31.0:
            cx, cy, z = cam_lerp(t, 30, 31, (780, 1520, 1.15), (780, 1480, 1.2))
            sprites = [dict(name="phone", fx=800, fy=2200, hgt=1050, bob=math.sin(tq * 1.3) * 2)]
            frame, rects, _ = scene(2, cx, cy, z, W, H, sprites)
        else:
            canvas = np.zeros((H, W, 3), np.uint8)
            rings = [31.0, 33.0, 36.0, 39.0]
            ph = 0.0
            for rt in rings:
                if rt <= t < rt + 1.2: ph = max(ph, 1 - (t - rt) / 1.2)
            sprites = [dict(name="phone", fx=800, fy=2200, hgt=1050, bob=math.sin(tq * 1.3) * 2)]
            top, rects, _ = scene(2, 770 + 6 * math.sin(t * 0.8), 1290, lerp(1.45, 1.6, smooth(31, 45, t)), 1000, 880, sprites)
            top = (top.astype(np.float32) * (0.9 + 0.2 * ph)).astype(np.uint8)
            # bottom panel: the phone screen
            bgp = scene(2, 720, 1800, 1.0, 1000, 760)[0]
            bgp = cv2.GaussianBlur(bgp, (0, 0), 6); bgp = (bgp * 0.35).astype(np.uint8)
            missed = t >= 41.0
            card = CARD_MISS if missed else CARD_CALL
            pul = 1 + (0.04 * ph if not missed else 0.0)
            cc = cv2.resize(card, (int(900 * pul), int(520 * pul)), interpolation=cv2.INTER_AREA)
            blend(bgp, cc, (1000 - cc.shape[1]) // 2, (760 - cc.shape[0]) // 2)
            if not missed:
                for rt in rings:
                    if rt <= t < rt + 1.2: ring_arcs(bgp, 500, 120, (t - rt) / 1.2, 150)
            k1 = smooth(31.0, 31.35, t); k2 = smooth(31.15, 31.5, t)
            panel(canvas, (40, 120, 1000, 880), top, k1, -1)
            panel(canvas, (40, 1040, 1000, 760), bgp, k2, 1)
            frame = canvas
            for rt in rings:
                if rt <= t < rt + 0.45: shk = max(shk, 9 * (1 - (t - rt) / 0.45))
        flicker = (-0.15 if (int(t * 17) % 12 == 0) else 0.0)

    elif i == 5:
        if t < 53.0:
            cx, cy, z = cam_lerp(t, 45, 53, (700, 1500, 1.0), (640, 1560, 1.12))
            k = smooth(45.6, 52.4, t); x = lerp(1000, 640, k)
            moving, name, bob, _ = walk_pose(t, 45.6, 52.4, 0.40)
            sp = [dict(name=name if moving else "stare", fx=x, fy=2150, hgt=1080, flip=not moving and False or moving, bob=bob)]
            if not moving:
                sp = [dict(name="stare", fx=640, fy=2150, hgt=1080)]
            else:
                sp[0]["flip"] = True
            frame, rects, (x0, y0) = scene(3, cx, cy, z, W, H, sp)
            puffs = [(45.6 + n * 0.40, lerp(1000, 640, smooth(45.6, 52.4, 45.6 + n * 0.40)) + 40, 2150, 1) for n in range(1, 18)]
            dust(frame, puffs, t, z, x0, y0)
        else:
            canvas = np.zeros((H, W, 3), np.uint8)
            top, _, _ = scene(3, 690, lerp(1580, 1540, smooth(53, 58, t)), lerp(0.88, 0.95, smooth(53, 58, t)), 1000, 880,
                              [dict(name="stare", fx=700, fy=2010, hgt=900)])
            bot, _, _ = scene(3, 790, 1230, lerp(1.25, 1.6, smooth(53, 58, t)), 1000, 760)
            panel(canvas, (40, 120, 1000, 880), top, smooth(53.0, 53.35, t), -1)
            panel(canvas, (40, 1040, 1000, 760), bot, smooth(53.2, 53.55, t), 1)
            frame = canvas
        flicker = 0.05 * math.sin(t * 2.0) + (-0.2 if (int(t * 15) % 17 == 0) else 0)

    elif i == 6:
        cx, cy, z = (760, 1300, 1.1)
        frame, _, _ = scene(3, cx, cy, z, W, H)
        frame = (frame.astype(np.float32) * 0.40).astype(np.uint8)
        frame = np.clip(frame.astype(np.int16) + (R.GLOW * 0.55).astype(np.int16), 0, 255).astype(np.uint8)
        kk = smooth(58.0, 59.0, t)
        beat = 1.0 + 0.05 * max(0.0, math.sin((t - 58) * 2 * math.pi / 0.95)) ** 4
        key = cv2.resize(R.KEY_BLANK, (int(R.KEY_BLANK.shape[1] * 0.78 * beat), int(R.KEY_BLANK.shape[0] * 0.78 * beat)), interpolation=cv2.INTER_AREA)
        pulse = max(0.0, math.sin((t - 58) * 2 * math.pi / 0.95)) ** 6
        frame = burst(frame, W // 2, 900, 0.10 + 0.10 * pulse)
        blend(frame, key, (W - key.shape[1]) // 2, 430, kk)
        shk = 5 * pulse
        flicker = 0.05 * math.sin(t * 2.0)

    elif i == 7:
        cx, cy, z = cam_lerp(t, 66, 80, (620, 1400, 1.05), (650, 1450, 1.22))
        sprites = [dict(name="phone", fx=650, fy=1995, hgt=1000, bob=math.sin(tq * 1.2) * 2)]
        frame, rects, (x0, y0) = scene(1, cx, cy, z, W, H, sprites)
        hx, hy, hw, hh = rects[0]
        gx, gy = int(hx + hw * 0.16), int(hy + hh * 0.2)
        ov = cv2.resize(cv2.GaussianBlur(cv2.resize(frame, (W // 4, H // 4)), (0, 0), 1), (W, H))
        glow = np.zeros((H // 4, W // 4, 3), np.uint8); cv2.circle(glow, (gx // 4, gy // 4), 40, (255, 235, 150), -1)
        glow = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 14), (W, H))
        frame = np.clip(frame.astype(np.int16) + (glow.astype(np.int16) * 0.30), 0, 255).astype(np.uint8)
        k = smooth(66.2, 66.8, t) * (1 - smooth(79.0, 80.0, t))
        pul = 1.0 + 0.02 * math.sin(t * 9)
        cc = cv2.resize(R.CALL, (int(R.CALL.shape[1] * pul), int(R.CALL.shape[0] * pul)), interpolation=cv2.INTER_AREA)
        blend(frame, cc, (W - cc.shape[1]) // 2, 200, k)
        for rt in (66.2, 67.2):
            if rt <= t < rt + 1.0: ring_arcs(frame, gx, gy, (t - rt) / 1.0, 70)
        if 66.2 <= t < 68.4: shk = 6 * (0.5 + 0.5 * math.sin(t * 60))

    else:
        cx, cy, z = (760, 1250, 1.5)
        frame, _, _ = scene(3, cx, cy, z, W, H)
        frame = (frame.astype(np.float32) * 0.35).astype(np.uint8)
        frame = np.clip(frame.astype(np.int16) + (R.GLOW * 0.55).astype(np.int16), 0, 255).astype(np.uint8)
        kk = smooth(80.0, 81.2, t)
        sway = math.sin(t * 1.6) * 3
        sc = 0.80 + 0.01 * (t - 80)
        key = cv2.resize(R.KEY_ZAIN, (int(R.KEY_ZAIN.shape[1] * sc), int(R.KEY_ZAIN.shape[0] * sc)), interpolation=cv2.INTER_AREA)
        M = cv2.getRotationMatrix2D((key.shape[1] / 2, 120), sway, 1.0)
        key = cv2.warpAffine(key, M, (key.shape[1], key.shape[0]))
        since = t - 80.6
        if since >= 0:
            frame = burst(frame, W // 2, 900, max(0.0, 1 - since / 0.9))
            shk = 22 * math.exp(-since * 6)
        blend(frame, key, (W - key.shape[1]) // 2, 400, kk)
        if 80.6 <= t < 80.66:
            frame = 255 - frame

    frame = shake(frame, shk, t)
    frame = finish(frame, t, flicker)

    for (s, e, _, _), img in zip(R.SUBS, R.SUBIMG):
        if s - 0.2 <= t <= e + 0.2:
            a = smooth(s - 0.2, s + 0.1, t) * (1 - smooth(e - 0.1, e + 0.2, t))
            blend(frame, img, (W - img.shape[1]) // 2, 1590, a)
    if 0.0 <= t < 2.6:
        blend(frame, R.TITLE, (W - R.TITLE.shape[1]) // 2, 190, smooth(0.1, 0.8, t) * (1 - smooth(2.0, 2.6, t)))
    if t > 87.6:
        blend(frame, R.NEXT, (W - R.NEXT.shape[1]) // 2, 1400, smooth(87.6, 88.4, t))
    fade = smooth(0, 1.0, t) * (1 - smooth(89.0, 90.0, t))
    for s in SHOTS[1:-1]:
        d = abs(t - s)
        if d < 0.12: fade *= 0.3 + 0.7 * (d / 0.12)
    if fade < 1.0:
        frame = (frame.astype(np.float32) * fade).astype(np.uint8)
    return frame

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        for t in map(float, sys.argv[2:]):
            Image.fromarray(render(t)).save(f"t2_{t:05.1f}.png")
    else:
        out = sys.argv[2]
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-i", sys.argv[3], "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", "12M", "-bufsize", "24M",
                              "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", out], stdin=subprocess.PIPE)
        for n in range(int(DUR * FPS)):
            p.stdin.write(render(n / FPS).tobytes())
            if n % 120 == 0: print("frame", n, flush=True)
        p.stdin.close(); p.wait()
