import sys, math, json, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
import p2helpers as R4
import render as R
import render2 as V
import p2plan
from render2 import scene, panel, burst, ring_arcs, dust, walk_pose, smooth, lerp, blend, W, H, FPS
P = p2plan.build(); SH = P['shots']; CL = P['clips']; DUR = P['total']
F = R.FONT
def font(s): return ImageFont.truetype(F, s)

def fit_sub(text, who, maxw=980):
    sz = 56
    while True:
        f = font(sz); lines = text.split("\n")
        dm = ImageDraw.Draw(Image.new("L", (1, 1)))
        wm = max(int(dm.textlength(l, font=f)) for l in lines)
        if wm <= maxw or sz <= 36: break
        sz -= 2
    hh = int(sz * 1.4) * len(lines) + 20
    im = Image.new("RGBA", (wm + 40, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=f)
        d.text(((wm + 40 - tw) / 2, 10 + i * int(sz * 1.4)), l, font=f, fill=R.COL[who] + (255,), stroke_width=6, stroke_fill=(0, 0, 0, 255))
    return np.array(im)
SUBL = [(c['start'], c['start'] + c['dur'] + 0.45, fit_sub(p2plan.SUBS[c['i']], c['who'])) for c in CL if c['i'] <= 15]

# ---------------------------------------------------------------- props
def paper(w, h, col=(222, 214, 190)):
    im = Image.new("RGBA", (w, h), col + (255,)); return im, ImageDraw.Draw(im)
def reg_card(variant):
    w, h = 880, 760
    im, d = paper(w, h)
    d.rectangle((0, 0, w - 1, h - 1), outline=(60, 50, 40, 255), width=6)
    d.text((40, 30), "GATE REGISTER  -  NOV", font=font(48), fill=(30, 30, 30))
    d.line((30, 100, w - 30, 100), fill=(40, 40, 40), width=4)
    d.text((40, 115), "DATE", font=font(34), fill=(90, 80, 70)); d.text((250, 115), "TIME", font=font(34), fill=(90, 80, 70)); d.text((430, 115), "NAME", font=font(34), fill=(90, 80, 70))
    d.text((690, 115), "GUARD", font=font(34), fill=(90, 80, 70))
    rows = [("13 NOV", "18:05", "S. IQBAL", "RAJU"), ("13 NOV", "21:40", "A. SHAH", "RAJU"), ("14 NOV", "02:10", "Z. MALIK", "" if variant == 2 else "RAJU"), ("14 NOV", "07:30", "A. SHAH", "SALIM"), ("14 NOV", "18:15", "S. IQBAL", "SALIM")]
    for k, (a, b, c, g) in enumerate(rows):
        y = 175 + k * 100
        if k == 2:
            d.rectangle((20, y - 10, w - 20, y + 70), fill=(236, 214, 150, 255))
        for x, tx in ((40, a), (250, b), (430, c), (690, g)):
            d.text((x, y), tx, font=font(44), fill=(25, 25, 40))
        if k == 2 and variant == 2:
            d.line((690, y + 40, 840, y + 20), fill=(30, 30, 30), width=6)
            d.line((690, y + 10, 850, y + 50), fill=(30, 30, 30), width=6)
        d.line((30, y + 80, w - 30, y + 80), fill=(150, 140, 120), width=2)
    return np.array(im)
REG1, REG2 = reg_card(1), reg_card(2)

def id_card(tint=(255, 255, 255)):
    w, h = 820, 520
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 36, fill=(24, 52, 96, 255), outline=(200, 210, 230, 255), width=5)
    d.rectangle((0, 40, w, 120), fill=(240, 180, 40, 255))
    d.text((40, 52), "SITE ACCESS  -  ID", font=font(46), fill=(20, 20, 20))
    d.rounded_rectangle((40, 160, 250, 440), 16, fill=(110, 130, 160, 255))
    d.ellipse((95, 190, 195, 290), fill=(60, 70, 90, 255)); d.pieslice((70, 300, 220, 470), 180, 360, fill=(60, 70, 90, 255))
    d.text((290, 180), "ZAIN MALIK", font=font(58), fill=(250, 250, 250))
    d.text((290, 265), "QA / QC ENGINEER", font=font(38), fill=(190, 205, 230))
    d.text((290, 335), "ID  4471", font=font(46), fill=(240, 180, 40))
    d.rectangle((290, 410, 780, 440), fill=(230, 230, 230, 255))
    for x in range(296, 776, 9): d.line((x, 410, x, 440), fill=(20, 20, 20), width=3 if x % 18 == 0 else 1)
    return np.array(im)
ID1 = id_card()

def drawing(text_big=False):
    w, h = 820, 980
    im, d = paper(w, h, (240, 236, 220))
    d.rectangle((0, 0, w - 1, h - 1), outline=(190, 180, 160, 255), width=8)
    def person(cx, base, hh, col, big):
        r = int(hh * 0.18)
        d.ellipse((cx - r, base - hh, cx + r, base - hh + 2 * r), outline=col, width=9)
        d.line((cx, base - hh + 2 * r, cx, base - hh * 0.35), fill=col, width=9)
        d.line((cx, base - hh * 0.35, cx - hh * 0.2, base), fill=col, width=9); d.line((cx, base - hh * 0.35, cx + hh * 0.2, base), fill=col, width=9)
        return cx, base - hh * 0.72
    a = person(300, 700, 420, (210, 120, 30), 1); b = person(520, 700, 250, (40, 150, 170), 0)
    d.line((a[0], a[1], b[0], b[1] + 30), fill=(120, 90, 90), width=9)
    d.ellipse((a[0] - 10, a[1] - 10, a[0] + 10, a[1] + 10), fill=(200, 60, 60))
    d.line((80, 720, 740, 720), fill=(80, 160, 70), width=10)
    d.ellipse((560, 70, 700, 210), fill=(250, 210, 60))
    d.text((60, 780), "PAPA + INAYA", font=font(70), fill=(60, 60, 150))
    d.text((60, 880), "Thursday  -  pakka!", font=font(60), fill=(200, 60, 80))
    return np.array(im.rotate(2.0, expand=True, resample=Image.BICUBIC, fillcolor=(0, 0, 0, 0)))
DRAW = drawing()

KEY_BACK = np.ascontiguousarray(cv2.rotate(R.KEY_ZAIN, cv2.ROTATE_180))
def numtag():
    im = Image.new("RGBA", (560, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, 559, 259), 30, fill=(222, 214, 190, 255), outline=(60, 50, 40, 255), width=6)
    d.text((70, 20), "207", font=font(190), fill=(120, 30, 30)); return np.array(im)
NUM207 = numtag()
BIG = R4.big
QS = [BIG("GHAR KE BAHAR\nKAUN HAI?"), BIG("207 KIS TALE\nKA NUMBER?"), BIG("ZAIN KA CARD\nKISNE BANAYA?")]
DING = BIG("DING - DONG", 120, (255, 220, 120))
TITLE = fit_sub("AAKHRI SIGNATURE\nPART 2", "N"); NEXTC = fit_sub("Part 3 jald", "N")

def dimbg(k, cx, cy, z, dim=0.30, blur=10):
    fr, _, _ = scene(k, cx, cy, z, W, H)
    return (cv2.GaussianBlur(fr, (0, 0), blur) * dim).astype(np.uint8)
def card_on(frame, card, s, cx=W // 2, cy=H // 2, rot=0.0, k=1.0):
    c = cv2.resize(card, (int(card.shape[1] * s), int(card.shape[0] * s)), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    if rot:
        M = cv2.getRotationMatrix2D((c.shape[1] / 2, c.shape[0] / 2), rot, 1.0); c = cv2.warpAffine(c, M, (c.shape[1], c.shape[0]))
    sh = np.zeros_like(c); sh[..., 3] = (c[..., 3] * 0.55).astype(np.uint8)
    blend(frame, cv2.GaussianBlur(sh, (0, 0), 12), cx - c.shape[1] // 2 + 18, cy - c.shape[0] // 2 + 26, k)
    blend(frame, c, cx - c.shape[1] // 2, cy - c.shape[0] // 2, k)
    return c.shape
def punch(since, amp=0.12, dec=8, fr=20): return 1 + amp * math.exp(-max(since, 0) * dec) * math.cos(max(since, 0) * fr)
def glow(frame, rect, k=0.3):
    hx, hy, hw, hh = rect; gx, gy = int(hx + hw * 0.16), int(hy + hh * 0.2)
    g = np.zeros((H // 4, W // 4, 3), np.uint8); cv2.circle(g, (gx // 4, gy // 4), 45, (255, 235, 150), -1)
    g = cv2.resize(cv2.GaussianBlur(g, (0, 0), 14), (W, H))
    return np.clip(frame.astype(np.int16) + g.astype(np.int16) * k, 0, 255).astype(np.uint8), gx, gy
def phone_scene(t, s, e, z0, z1, bg=1, fx=650, fy=1995):
    z = lerp(z0, z1, smooth(s, e, t)); tq = math.floor(t * 12) / 12
    fr, rects, _ = scene(bg, 640, lerp(1470, 1420, smooth(s, e, t)), z, W, H, [dict(name="phone", fx=fx, fy=fy, hgt=1000, bob=math.sin(tq * 1.2) * 2)])
    return fr, rects

def shot_idx(t):
    for sg in SH:
        if sg['start'] <= t < sg['end']: return sg['i'], sg['start'], sg['end']
    return SH[-1]['i'], SH[-1]['start'], SH[-1]['end']

def render(t):
    tq = math.floor(t * 12) / 12.0; flicker = 0.0; shk = 0.0
    if t >= P['door_at'] - 0.001 or False:
        i, s, e = 16, P['door_at'], DUR
    else:
        i, s, e = shot_idx(t)
    u = t - s
    if i == 1:
        frame, shk = R4.dark_key(t, s + 0.3, R.KEY_ZAIN, s + 0.6, sc=0.80, y=420)
        flicker = 0.05 * math.sin(t * 2.0)
    elif i == 2:
        frame, _ = R4.dark_key(t, s + 0.2, KEY_BACK, 999, sc=0.80, y=420)
        h = s + 3.6
        if t >= h:
            frame = burst(frame, W // 2, 1250, max(0.0, 1 - (t - h) / 0.8))
            k = punch(t - h, 0.18, 8, 22); card_on(frame, NUM207, 1.0 * k, W // 2, 1330, -3, smooth(h, h + 0.12, t))
            shk = 20 * math.exp(-(t - h) * 6)
    elif i == 3:
        frame = R4.walk(1, t, s + 0.2, e - 0.5, 300, 760, 1990, 1000, lambda x: (x + 80, 1470, lerp(1.28, 1.38, smooth(s, e, t))))
    elif i in (4, 5):
        frame = dimbg(1, 700, 1500, 1.1, 0.28)
        k = smooth(s, s + 0.3, t); sc = lerp(0.95, 1.12, smooth(s, e, t)) * (punch(t - s, 0.10, 9, 22) if i == 4 else 1)
        card_on(frame, REG1 if i == 4 else REG2, sc, W // 2, 900, -1.5, k)
        if i == 4:
            kk = smooth(s + 1.4, s + 2.1, t)
            ov = frame.copy(); cv2.ellipse(ov, (W // 2 - 10, int(900 + (2 - 2) * 0 + (-760 / 2 + 175 + 200 + 40) * sc)), (int(380 * kk * sc) + 1, int(56 * kk * sc) + 1), 0, 0, 360, (40, 40, 220), 9)
            cv2.addWeighted(ov, 0.9 * kk, frame, 1 - 0.9 * kk, 0, frame)
        else:
            kk = smooth(s + 1.0, s + 1.6, t)
            ov = frame.copy(); cv2.ellipse(ov, (int(W // 2 + 290 * sc), int(900 + (-380 + 175 + 200 + 40) * sc)), (int(130 * kk * sc) + 1, int(56 * kk * sc) + 1), 0, 0, 360, (40, 40, 220), 9)
            cv2.addWeighted(ov, 0.9 * kk, frame, 1 - 0.9 * kk, 0, frame)
            shk = 9 * math.exp(-max(t - (s + 1.0), 0) * 6) if t > s + 1.0 else 0
        flicker = 0.03 * math.sin(t * 30)
        if i == 4: shk = 16 * math.exp(-u * 10)
    elif i in (6, 7):
        canvas = np.zeros((H, W, 3), np.uint8)
        top, _, _ = scene(3, 690, lerp(1580, 1540, smooth(s, e, t)), lerp(0.88, 0.95, smooth(s, e, t)), 1000, 880, [dict(name="stare", fx=700, fy=2010, hgt=900)])
        bot = dimbg(3, 790, 1300, 1.2, 0.35, 5)[:760, :1000]
        bot = np.ascontiguousarray(bot)
        pc = punch(t - s, 0.10, 9, 22)
        card_on(bot, ID1, 0.92 * pc, 500, 380, 0 if i == 6 else -4, 1.0)
        if i == 7:
            k = smooth(s + 0.4, s + 1.0, t)
            ghost = ID1.copy(); ghost[..., 3] = (ghost[..., 3] * 0.55).astype(np.uint8)
            card_on(bot, ghost, 0.92, 580, 450, 6, k)
            q = BIG("?", 190, (240, 70, 70)); blend(bot, q, 820, 150, smooth(s + 1.2, s + 1.6, t))
        panel(canvas, (40, 120, 1000, 880), top, smooth(s, s + 0.35, t), -1)
        panel(canvas, (40, 1040, 1000, 760), bot, smooth(s + 0.15, s + 0.5, t), 1)
        frame = canvas; flicker = 0.04 * math.sin(t * 2.0)
        if i == 7 and t - s > 0.4: shk = 8 * math.exp(-(t - s - 0.4) * 7)
    elif i in (8, 9):
        frame = dimbg(2, 760, 1650, 1.2, 0.30)
        sc = lerp(0.82, 1.0, smooth(s, e, t)) if i == 8 else lerp(1.0, 1.25, smooth(s, e, t))
        cy = 900 if i == 8 else int(lerp(900, 700, smooth(s, e, t)))
        card_on(frame, DRAW, sc * punch(t - s, 0.07, 8, 20), W // 2, cy, 0, smooth(s, s + 0.3, t))
        warm = np.zeros_like(frame); warm[...] = (40, 20, 0)
        frame = np.clip(frame.astype(np.int16) + warm * 0.4, 0, 255).astype(np.uint8)
        flicker = 0.03 * math.sin(t * 25)
    elif i in (10, 11, 12, 13):
        z0, z1 = {10: (1.0, 1.15), 11: (1.3, 1.5), 12: (1.45, 1.35), 13: (1.2, 1.7)}[i]
        frame, rects = phone_scene(t, s, e, z0, z1)
        frame, gx, gy = glow(frame, rects[0], 0.3 if i != 13 else 0.22)
        ring_t = P['ring_at']
        if i == 10:
            # card + rings during the ring window (inside this shot's tail)
            if t >= ring_t - 0.1:
                kk = smooth(ring_t - 0.1, ring_t + 0.4, t)
                cc = cv2.resize(R.CALL, (int(R.CALL.shape[1] * (1 + 0.02 * math.sin(t * 9))), int(R.CALL.shape[0] * (1 + 0.02 * math.sin(t * 9)))), interpolation=cv2.INTER_AREA)
                blend(frame, cc, (W - cc.shape[1]) // 2, 200, kk)
                for k2 in range(3):
                    rt = ring_t + k2 * 1.0
                    if rt <= t < rt + 1.0: ring_arcs(frame, gx, gy, (t - rt) / 1.0, 70)
                shk = 6 * (0.5 + 0.5 * math.sin(t * 60)) if t < ring_t + 2.8 else 0
        if i in (11, 12, 13):
            cc = cv2.resize(R.CALL, (int(R.CALL.shape[1] * 0.8), int(R.CALL.shape[0] * 0.8)), interpolation=cv2.INTER_AREA)
            blend(frame, cc, (W - cc.shape[1]) // 2, 170, 0.9)
        if i == 13:
            frame = (frame.astype(np.float32) * (0.85 - 0.2 * smooth(s, e, t))).astype(np.uint8)
            flicker = -0.2 if int(t * 17) % 11 == 0 else 0.03 * math.sin(t * 40)
            shk = 3 + 5 * smooth(s + 1, e, t)
    elif i == 14:
        cx, cy, z = R4.cam(t, s, e, (800, 1330, 1.2), (800, 1285, 1.5))
        since = t - s
        frame, rects, _ = scene(1, cx, cy, z, W, H, [dict(name="shock", fx=800 - 40 * math.exp(-since * 6), fy=2210, hgt=1080 * punch(since, 0.12, 7, 18), bob=math.sin(tq * 1.4) * 3)])
        if since < 0.08: frame = 255 - frame
        elif since < 0.7:
            hx, hy, hw, hh = rects[0]; frame = burst(frame, int(hx + hw * 0.5), int(hy + hh * 0.14), 1 - (since - 0.08) / 0.62)
        shk = 22 * math.exp(-since * 5)
        flicker = -0.2 if int(t * 19) % 13 == 0 else 0
    elif i == 15:
        frame, rects = phone_scene(t, s, e, 1.3, 1.55)
        frame, _, _ = glow(frame, rects[0], 0.25)
        frame = (frame.astype(np.float32) * (0.75 - 0.4 * smooth(s, e, t))).astype(np.uint8)
        flicker = 0.04 * math.sin(t * 2.0) + (-0.25 if int(t * 13) % 19 == 0 else 0)
    else:   # 16: doorbell + three questions
        dt = t - s
        k = max(0, min(2, int((t - P['qs'][0] + 0.0) // 3.6))) if t >= P['qs'][0] else -1
        bgk = [3, 1, 2][max(k, 0)]
        frame = dimbg(bgk, 760, 1500, 1.15, 0.38 + 0.04 * math.sin(t * 2), 6)
        if dt < 2.4:
            hit = smooth(0.0, 0.1, dt)
            frame = np.clip(frame.astype(np.int16) + int(160 * math.exp(-dt * 14)), 0, 255).astype(np.uint8)
            blend(frame, DING, (W - DING.shape[1]) // 2, 780, smooth(0.35, 0.6, dt) * (1 - smooth(1.9, 2.4, dt)))
            shk = 18 * math.exp(-dt * 6)
        if k >= 0:
            q0 = P['qs'][k]; kk = smooth(q0, q0 + 0.35, t) * (1 - smooth(q0 + 3.2, q0 + 3.55, t) * (1 if k < 2 else 0))
            sc = punch(t - q0, 0.10, 9, 22)
            q = QS[k]; qs_ = cv2.resize(q, (int(q.shape[1] * sc), int(q.shape[0] * sc)))
            frame = burst(frame, W // 2, 900, max(0.0, 0.25 * (1 - (t - q0) / 0.7)))
            blend(frame, qs_, (W - qs_.shape[1]) // 2, 760, kk)
            if t - q0 < 0.6: shk = max(shk, 10 * math.exp(-(t - q0) * 7))
        flicker = 0.04 * math.sin(t * 2.0)
        if t > P['qs'][2] + 1.2: blend(frame, NEXTC, (W - NEXTC.shape[1]) // 2, 1250, smooth(P['qs'][2] + 1.2, P['qs'][2] + 1.9, t))
    frame = V.shake(frame, shk, t)
    frame = V.finish(frame, t, flicker)
    for s0, e0, img in SUBL:
        if s0 - 0.2 <= t <= e0 + 0.2:
            a = smooth(s0 - 0.2, s0 + 0.1, t) * (1 - smooth(e0 - 0.1, e0 + 0.2, t))
            blend(frame, img, (W - img.shape[1]) // 2, 1590, a)
    if 0.0 <= t < 2.2: blend(frame, TITLE, (W - TITLE.shape[1]) // 2, 190, smooth(0.1, 0.7, t) * (1 - smooth(1.7, 2.2, t)))
    fade = smooth(0, 0.8, t) * (1 - smooth(DUR - 1.0, DUR, t))
    if fade < 1.0: frame = (frame.astype(np.float32) * fade).astype(np.uint8)
    return frame

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        for t in map(float, sys.argv[2:]): Image.fromarray(render(t)).save(f"/tmp/p2f_{t:05.1f}.png")
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", sys.argv[3], "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", "12M", "-bufsize", "24M", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", sys.argv[2]], stdin=subprocess.PIPE)
        for n in range(int(DUR * FPS)):
            p.stdin.write(render(n / FPS).tobytes())
            if n % 240 == 0: print("frame", n, flush=True)
        p.stdin.close(); p.wait()
