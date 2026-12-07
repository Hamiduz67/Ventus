import sys, math, subprocess, numpy as np, cv2
from PIL import Image
import render as R
import render2 as _V2
_V2.DUR = 101.0
import render2 as V
from render2 import *
DUR = 101.0

SUBS = [
 (1.0, 4.8, "Raat ke gyarah baje.\nZain site se nikal raha tha.", "N"),
 (5.3, 9.6, "Teen saal. Beti se ek wada:\n'Papa jaldi aaunga.'", "N"),
 (10.3, 14.6, "Office mein bas ek\naakhri file baaki thi.", "N"),
 (15.4, 19.6, "Concrete test report.\nNeeche... Zain ki signature.", "N"),
 (20.3, 23.7, "Signature sahi. Date sahi.\nBas ek masla.", "N"),
 (24.8, 28.3, "14 November.\nUs din Zain site pe tha hi nahi.", "N"),
 (28.9, 32.6, "Toh ye dastkhat\nkisne kiye?", "N"),
 (33.3, 38.0, "Usne apne sabse purane dost\nko call kiya. Rehan ko.", "N"),
 (39.2, 42.8, "Teen ring.\nPhir khamoshi.", "N"),
 (43.4, 48.6, "Rehan ka locker. Wahan woh\napni har cheez rakhta tha.", "N"),
 (49.3, 53.6, "Locker khula tha...\nand bilkul khaali.", "N"),
 (54.3, 59.2, "Andar sirf ek chaabi.\nAur uske saath ek ulta tag.", "N"),
 (60.4, 64.4, "Tabhi phone bajaa.\nScreen par naam: Inaya.", "N"),
 (65.3, 69.8, "Papa, aap Thursday\nschool aa rahe ho na?", "I"),
 (70.8, 73.8, "Haan beta... pakka.", "Z"),
 (74.1, 75.9, "Ye uska pehla jhoot tha.", "N"),
 (76.4, 80.8, "Usay nahi pata tha...\nThursday tak woh kahan hoga.", "N"),
 (82.0, 85.5, "Usne chaabi palti...", "N"),
 (97.3, 100.3, "Thursday... bas kuch hi\ndin door hai.", "N"),
]
import json
_T=json.load(open('vo/timing6.json'))
_D={s0:d for (_,s0,_,d) in _T}
SUBS=[(s,s+_D[s]+0.5,tx,w) for (s,e,tx,w) in SUBS]
SUBIMG = [R.make_sub(t, w) for (_, _, t, w) in SUBS]
THURS = R.make_sub("THURSDAY", "N")
from PIL import ImageDraw, ImageFont
def big(text, size=104, color=(240,240,235)):
    f = ImageFont.truetype(R.FONT, size)
    lines = text.split("\n"); w = max(int(f.getlength(l)) for l in lines) + 80; h = int(size*1.25)*len(lines) + 40
    im = Image.new("RGBA", (w, h), (0,0,0,0)); d = ImageDraw.Draw(im)
    for k,l in enumerate(lines):
        x = (w-int(f.getlength(l)))//2; y = 20 + k*int(size*1.25)
        d.text((x,y), l, font=f, fill=color, stroke_width=7, stroke_fill=(0,0,0,255))
    return np.array(im)
Q1, Q2, Q3 = big("YE CHAABI\nKIS TALE KI?"), big("WO SIGNATURE\nKISNE KIYE?"), big("AUR REHAN...\nKAHAN HAI?")
CUTS = [0, 5, 10, 15, 20, 24, 28.5, 33, 39, 43, 49, 54, 60, 65, 70.5, 76, 81.5, 86, 88, 91, 94, 97, 101]

def shot_idx(t):
    for i in range(len(CUTS) - 1):
        if CUTS[i] <= t < CUTS[i + 1]: return i + 1
    return len(CUTS) - 1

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

def phone_panels(t, t0, rings, missed_from, slide):
    canvas = np.zeros((H, W, 3), np.uint8); shk = 0.0
    ph = 0.0
    for rt in rings:
        if rt <= t < rt + 1.2: ph = max(ph, 1 - (t - rt) / 1.2)
    tq = math.floor(t * 12) / 12
    sp = [dict(name="phone", fx=800, fy=2200, hgt=1050, bob=math.sin(tq * 1.3) * 2)]
    top, _, _ = scene(2, 770 + 6 * math.sin(t * 0.8), 1290, lerp(1.45, 1.6, smooth(t0, t0 + 10, t)), 1000, 880, sp)
    top = (top.astype(np.float32) * (0.9 + 0.2 * ph)).astype(np.uint8)
    bgp = scene(2, 720, 1800, 1.0, 1000, 760)[0]
    bgp = (cv2.GaussianBlur(bgp, (0, 0), 6) * 0.35).astype(np.uint8)
    missed = t >= missed_from
    card = CARD_MISS if missed else CARD_CALL
    pul = 1 + (0.04 * ph if not missed else 0.0)
    cc = cv2.resize(card, (int(900 * pul), int(520 * pul)), interpolation=cv2.INTER_AREA)
    blend(bgp, cc, (1000 - cc.shape[1]) // 2, (760 - cc.shape[0]) // 2)
    if not missed:
        for rt in rings:
            if rt <= t < rt + 1.2: ring_arcs(bgp, 500, 120, (t - rt) / 1.2, 150)
    panel(canvas, (40, 120, 1000, 880), top, smooth(slide, slide + 0.35, t), -1)
    panel(canvas, (40, 1040, 1000, 760), bgp, smooth(slide + 0.15, slide + 0.5, t), 1)
    for rt in rings:
        if rt <= t < rt + 0.45: shk = max(shk, 9 * (1 - (t - rt) / 0.45))
    return canvas, shk

def locker_panels(t, slide):
    canvas = np.zeros((H, W, 3), np.uint8)
    k = smooth(slide, slide + 5, t)
    top, _, _ = scene(3, 690, lerp(1580, 1540, k), lerp(0.88, 0.95, k), 1000, 880, [dict(name="stare", fx=700, fy=2010, hgt=900)])
    bot, _, _ = scene(3, 790, 1230, lerp(1.25, 1.6, k), 1000, 760)
    panel(canvas, (40, 120, 1000, 880), top, smooth(slide, slide + 0.35, t), -1)
    panel(canvas, (40, 1040, 1000, 760), bot, smooth(slide + 0.2, slide + 0.55, t), 1)
    return canvas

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

def render(t):
    tq = math.floor(t * 12) / 12.0
    i = shot_idx(t); flicker = 0.0; shk = 0.0

    if i == 1:
        frame = walk(1, t, 0.5, 5.0, 200, 470, 1990, 1000, lambda x: cam(t, 0, 5, (675, 1300, 1.0), (690, 1340, 1.12)))
    elif i == 2:
        frame = walk(1, t, 5.0, 9.8, 470, 780, 1990, 1000, lambda x: (x + 80, 1470, lerp(1.28, 1.38, smooth(5, 10, t))))
    elif i == 3:
        cx, cy, z = cam(t, 10, 15, (720, 1450, 1.0), (770, 1620, 1.18))
        frame, _, _ = scene(2, cx, cy, z, W, H, [dict(name="sit", fx=880, fy=2160, hgt=930, sy=1 + 0.006 * math.sin(t * 2.2))])
        flicker = (-0.20 if int(t * 17) % 11 == 0 else 0) + 0.03 * math.sin(t * 40)
    elif i == 4:
        cx, cy, z = cam(t, 15, 20, (770, 1620, 1.18), (780, 1640, 1.26))
        frame, _, _ = scene(2, cx, cy, z, W, H, [dict(name="sit", fx=880, fy=2160, hgt=930)])
        flicker = 0.03 * math.sin(t * 40)
        u = t - 15.2
        kk = smooth(15.2, 15.65, t)
        over = 1 + 0.14 * math.exp(-max(u, 0) * 9) * math.cos(max(u, 0) * 22)
        frame = (frame.astype(np.float32) * (1 - 0.60 * kk)).astype(np.uint8)
        sc = lerp(0.6, 1.0, kk) * over
        card = cv2.resize(R.REPORT, (int(R.REPORT.shape[1] * sc), int(R.REPORT.shape[0] * sc)), interpolation=cv2.INTER_AREA)
        M = cv2.getRotationMatrix2D((card.shape[1] / 2, card.shape[0] / 2), -2.5 * (1 - kk) - 1.0, 1.0)
        card = cv2.warpAffine(card, M, (card.shape[1], card.shape[0]))
        cxp, cyp = (W - card.shape[1]) // 2, 290
        sh = np.zeros_like(card); sh[..., 3] = (card[..., 3] * 0.55).astype(np.uint8)
        blend(frame, cv2.GaussianBlur(sh, (0, 0), 14), cxp + 20, cyp + 28, kk)
        blend(frame, card, cxp, cyp, kk)
        shk = 16 * math.exp(-max(u, 0) * 10)
    elif i == 5:
        frame, _, _ = scene(2, 760, 1650, 1.2, W, H)
        frame = (cv2.GaussianBlur(frame, (0, 0), 10) * 0.30).astype(np.uint8)
        s = lerp(1.9, 2.25, smooth(20, 24, t))
        h0, w0 = R.REPORT.shape[:2]
        card = cv2.resize(R.REPORT, (int(w0 * s), int(h0 * s)), interpolation=cv2.INTER_CUBIC)
        px = int(W * 0.5 - 0.30 * card.shape[1]); py = int(H * 0.40 - 0.63 * card.shape[0])
        blend(frame, card, px, py)
        # red marker ring around signature
        k = smooth(21.0, 21.8, t)
        cxs, cys = int(px + 0.30 * card.shape[1]), int(py + 0.63 * card.shape[0])
        ov = frame.copy(); cv2.ellipse(ov, (cxs + 40, cys + 10), (int(330 * k) + 1, int(120 * k) + 1), -4, 0, 360, (40, 40, 220), 10)
        cv2.addWeighted(ov, 0.9 * k, frame, 1 - 0.9 * k, 0, frame)
    elif i == 6:
        cx, cy, z = cam(t, 24, 28.5, (790, 1560, 1.12), (800, 1500, 1.4))
        since = t - 24.0
        punch = 1 + 0.12 * math.exp(-since * 7) * math.cos(since * 18)
        recoil = -40 * math.exp(-since * 6)
        frame, rects, _ = scene(2, cx, cy, z, W, H, [dict(name="shock", fx=800 + recoil, fy=2210, hgt=1080 * punch, bob=math.sin(tq * 1.4) * 3)])
        flicker = -0.22 if int(t * 19) % 13 == 0 else 0
        if since < 0.08: frame = 255 - frame
        elif since < 0.7:
            hx, hy, hw, hh = rects[0]
            frame = burst(frame, int(hx + hw * 0.5), int(hy + hh * 0.14), 1 - (since - 0.08) / 0.62)
        shk = 26 * math.exp(-since * 5)
    elif i == 7:
        cx, cy, z = cam(t, 28.5, 33, (800, 1330, 1.2), (800, 1285, 1.5))
        frame, _, _ = scene(2, cx, cy, z, W, H, [dict(name="shock", fx=800, fy=2210, hgt=1080, bob=math.sin(tq * 1.4) * 3)])
        frame = (frame.astype(np.float32) * 0.85).astype(np.uint8)
        flicker = -0.2 if int(t * 21) % 9 == 0 else 0.02 * math.sin(t * 30)
        shk = 2.5 * (0.5 + 0.5 * math.sin(t * 4)) ** 4 * 4
    elif i == 8:
        frame, shk = phone_panels(t, 33, [33.4, 35.4, 37.4], 99, 33.0)
        flicker = -0.15 if int(t * 17) % 12 == 0 else 0
    elif i == 9:
        frame, shk = phone_panels(t, 33, [], 39.0, 33.0)
        flicker = -0.15 if int(t * 17) % 12 == 0 else 0
    elif i == 10:
        k = smooth(43.6, 48.4, t); x = lerp(1000, 640, k)
        moving, name, bob, _ = walk_pose(t, 43.6, 48.4, 0.40)
        cx, cy, z = cam(t, 43, 49, (700, 1500, 1.0), (640, 1560, 1.12))
        frame, _, (x0, y0) = scene(3, cx, cy, z, W, H, [dict(name=name if moving else "stare", fx=x, fy=2150, hgt=1080, flip=moving, bob=bob)])
        puffs = [(43.6 + n * 0.40, lerp(1000, 640, smooth(43.6, 48.4, 43.6 + n * 0.40)) + 40, 2150, 1) for n in range(1, 12)]
        dust(frame, puffs, t, z, x0, y0)
        flicker = 0.05 * math.sin(t * 2.0)
    elif i == 11:
        frame = locker_panels(t, 49.0)
        flicker = 0.05 * math.sin(t * 2.0) + (-0.2 if int(t * 15) % 17 == 0 else 0)
    elif i == 12:
        frame, shk = dark_key(t, 54.0, R.KEY_BLANK, 54.3)
        flicker = 0.05 * math.sin(t * 2.0)
    elif i == 13:
        cx, cy, z = cam(t, 60, 65, (620, 1380, 1.0), (640, 1420, 1.15))
        frame, rects, _ = scene(1, cx, cy, z, W, H, [dict(name="phone", fx=650, fy=1995, hgt=1000, bob=math.sin(tq * 1.2) * 2)])
        hx, hy, hw, hh = rects[0]; gx, gy = int(hx + hw * 0.16), int(hy + hh * 0.2)
        glow = np.zeros((H // 4, W // 4, 3), np.uint8); cv2.circle(glow, (gx // 4, gy // 4), 40, (255, 235, 150), -1)
        glow = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 14), (W, H))
        frame = np.clip(frame.astype(np.int16) + glow.astype(np.int16) * 0.3, 0, 255).astype(np.uint8)
        k = smooth(60.3, 60.8, t)
        cc = cv2.resize(R.CALL, (int(R.CALL.shape[1] * (1 + 0.02 * math.sin(t * 9))),) * 1 + (int(R.CALL.shape[0] * (1 + 0.02 * math.sin(t * 9))),), interpolation=cv2.INTER_AREA)
        blend(frame, cc, (W - cc.shape[1]) // 2, 200, k)
        for rt in (60.3, 61.3): 
            if rt <= t < rt + 1.0: ring_arcs(frame, gx, gy, (t - rt) / 1.0, 70)
        if 60.3 <= t < 62.5: shk = 6 * (0.5 + 0.5 * math.sin(t * 60))
    elif i == 14:
        cx, cy, z = cam(t, 65, 70.5, (650, 1470, 1.3), (650, 1420, 1.5))
        frame, rects, _ = scene(1, cx, cy, z, W, H, [dict(name="phone", fx=650, fy=1995, hgt=1000, bob=math.sin(tq * 1.2) * 2)])
        hx, hy, hw, hh = rects[0]; gx, gy = int(hx + hw * 0.16), int(hy + hh * 0.2)
        glow = np.zeros((H // 4, W // 4, 3), np.uint8); cv2.circle(glow, (gx // 4, gy // 4), 50, (255, 235, 150), -1)
        glow = cv2.resize(cv2.GaussianBlur(glow, (0, 0), 14), (W, H))
        frame = np.clip(frame.astype(np.int16) + glow.astype(np.int16) * 0.35, 0, 255).astype(np.uint8)
    elif i == 15:
        cx, cy, z = cam(t, 70.5, 76, (650, 1420, 1.45), (640, 1380, 1.0))
        frame, _, _ = scene(1, cx, cy, z, W, H, [dict(name="phone", fx=650, fy=1995, hgt=1000, bob=math.sin(tq * 1.2) * 2)])
    elif i == 16:
        cx, cy, z = cam(t, 76, 81.5, (760, 1350, 1.05), (790, 1280, 1.4))
        frame, _, _ = scene(3, cx, cy, z, W, H)
        frame = (frame.astype(np.float32) * 0.45).astype(np.uint8)
        flicker = 0.05 * math.sin(t * 2.0) + (-0.25 if int(t * 13) % 19 == 0 else 0)
        blend(frame, THURS, (W - THURS.shape[1]) // 2, 560, smooth(77.0, 78.0, t) * (1 - smooth(80.5, 81.4, t)))
    elif i == 17:
        frame, shk = dark_key(t, 81.5, R.KEY_BLANK, 81.8, sc=0.86, y=400, extra=0.05)
        flicker = 0.04 * math.sin(t * 2.0)
    elif i == 18:
        frame, _ = dark_key(t, 86.0, R.KEY_ZAIN, 99, sc=0.86, y=400)
        since = t - 86.2
        if since >= 0:
            frame = burst(frame, W // 2, 900, max(0.0, 1 - since / 0.9))
            shk = 22 * math.exp(-since * 6)
        if 86.2 <= t < 86.26: frame = 255 - frame
    elif i == 19:
        u = t - 88.0
        frame, _ = dark_key(t, 80.0, R.KEY_ZAIN, 99, sc=0.95 + 0.03 * u, y=380 - int(10 * u), extra=0.03)
        flicker = 0.04 * math.sin(t * 2.0)
        blend(frame, Q1, (W - Q1.shape[1]) // 2, 1180, smooth(88.2, 88.7, t))
    elif i == 20:
        frame, _, _ = scene(2, 760, 1650, 1.2, W, H)
        frame = (cv2.GaussianBlur(frame, (0, 0), 10) * 0.30).astype(np.uint8)
        s = lerp(1.9, 2.1, smooth(91, 94, t))
        h0, w0 = R.REPORT.shape[:2]
        card = cv2.resize(R.REPORT, (int(w0 * s), int(h0 * s)), interpolation=cv2.INTER_CUBIC)
        px = int(W * 0.5 - 0.30 * card.shape[1]); py = int(H * 0.38 - 0.63 * card.shape[0])
        blend(frame, card, px, py)
        cxs, cys = int(px + 0.30 * card.shape[1]), int(py + 0.63 * card.shape[0])
        ov = frame.copy(); cv2.ellipse(ov, (cxs + 40, cys + 10), (330, 120), -4, 0, 360, (40, 40, 220), 10)
        cv2.addWeighted(ov, 0.9, frame, 0.1, 0, frame)
        shk = 8 * math.exp(-(t - 91.0) * 8)
        blend(frame, Q2, (W - Q2.shape[1]) // 2, 1180, smooth(91.2, 91.7, t))
    elif i == 21:
        cx, cy, z = cam(t, 94, 97, (760, 1400, 1.0), (790, 1330, 1.3))
        frame, _, _ = scene(3, cx, cy, z, W, H)
        frame = (frame.astype(np.float32) * 0.45).astype(np.uint8)
        flicker = 0.05 * math.sin(t * 2.0) + (-0.25 if int(t * 13) % 19 == 0 else 0)
        blend(frame, Q3, (W - Q3.shape[1]) // 2, 1000, smooth(94.2, 94.7, t))
    elif i == 22:
        frame, _, _ = scene(3, 790, 1330, 1.3, W, H)
        frame = (frame.astype(np.float32) * (0.45 - 0.25 * smooth(97, 101, t))).astype(np.uint8)
        flicker = 0.04 * math.sin(t * 2.0)
        blend(frame, THURS, (W - THURS.shape[1]) // 2, 560, smooth(97.2, 97.9, t))

    frame = V.shake(frame, shk, t)
    frame = V.finish(frame, t, flicker)
    for (s, e, _, _), img in zip(SUBS, SUBIMG):
        if s - 0.2 <= t <= e + 0.2:
            a = smooth(s - 0.2, s + 0.1, t) * (1 - smooth(e - 0.1, e + 0.2, t))
            blend(frame, img, (W - img.shape[1]) // 2, 1590, a)
    if 0.0 <= t < 2.6:
        blend(frame, R.TITLE, (W - R.TITLE.shape[1]) // 2, 190, smooth(0.1, 0.8, t) * (1 - smooth(2.0, 2.6, t)))
    if t > 98.6:
        blend(frame, R.NEXT, (W - R.NEXT.shape[1]) // 2, 1250, smooth(98.6, 99.3, t))
    fade = smooth(0, 1.0, t) * (1 - smooth(100.2, 101.0, t))
    if fade < 1.0: frame = (frame.astype(np.float32) * fade).astype(np.uint8)
    return frame

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        for t in map(float, sys.argv[2:]): Image.fromarray(render(t)).save(f"t3_{t:05.1f}.png")
    else:
        p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-i", sys.argv[3], "-c:v", "libx264", "-preset", "veryfast", "-crf", "24", "-maxrate", "12M", "-bufsize", "24M",
                              "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", sys.argv[2]], stdin=subprocess.PIPE)
        for n in range(int(DUR * FPS)):
            p.stdin.write(render(n / FPS).tobytes())
            if n % 240 == 0: print("frame", n, flush=True)
        p.stdin.close(); p.wait()
