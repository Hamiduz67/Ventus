import sys, math, subprocess, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 24
DUR = 90.0
import os
U = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "bg") + "/"
CW, CH = 1350, 2418            # background canvas
S = CW / 768.0                  # image->canvas scale

def load_bg(name):
    im = Image.open(U + name).convert("RGB").resize((CW, CH), Image.LANCZOS)
    return np.array(im)
BG = {1: load_bg("BG1_SiteGate_Night.jpg"), 2: load_bg("BG2_SiteOffice_Night.jpg"), 3: load_bg("BG3_LockerRoom_Night.jpg")}

def load_sprite(path):
    im = Image.open(path).convert("RGBA")
    a = np.array(im)
    alpha = a[..., 3]
    # keep largest blob only (drop label specks)
    n, lab, st, _ = cv2.connectedComponentsWithStats((alpha > 40).astype(np.uint8))
    if n > 2:
        k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
        keep = cv2.dilate((lab == k).astype(np.uint8), np.ones((9, 9), np.uint8))
        alpha = alpha * keep
    rgb = a[..., :3].astype(np.float32)
    rgb *= np.array([0.80, 0.90, 0.95], np.float32)      # cooler / darker to sit in noir scenes
    a[..., :3] = np.clip(rgb, 0, 255).astype(np.uint8)
    a[..., 3] = alpha
    ys, xs = np.where(alpha > 20)
    a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return a
SP = {
    "walk": load_sprite("cut/Zain_10.png"),
    "sit": load_sprite("cut/Zain_12.png"),
    "phone": load_sprite("cut/Zain_13.png"),
    "stand": load_sprite("cut/Zain_01.png"),
    "stand2": load_sprite("cut/Zain_02.png"),
    "crouch": load_sprite("cut/Zain_14.png"),
}
_cache = {}
def scaled(name, h):
    key = (name, int(h))
    if key not in _cache:
        s = SP[name]
        w = max(1, int(s.shape[1] * h / s.shape[0]))
        r = cv2.resize(s, (w, int(h)), interpolation=cv2.INTER_CUBIC)
        r = cv2.GaussianBlur(r, (0, 0), 0.8)          # soften upscale
        _cache[key] = r
    return _cache[key]

FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
SERIF_I = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

def blend(dst, src_rgba, x, y, opacity=1.0):
    """alpha-composite RGBA array onto RGB frame at top-left (x,y); handles clipping"""
    h, w = src_rgba.shape[:2]
    x0, y0 = max(x, 0), max(y, 0)
    x1, y1 = min(x + w, dst.shape[1]), min(y + h, dst.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    s = src_rgba[y0 - y:y1 - y, x0 - x:x1 - x]
    a = (s[..., 3:4].astype(np.float32) / 255.0) * opacity
    d = dst[y0:y1, x0:x1].astype(np.float32)
    dst[y0:y1, x0:x1] = (d * (1 - a) + s[..., :3].astype(np.float32) * a).astype(np.uint8)

def smooth(a, b, t):
    t = min(max((t - a) / (b - a), 0), 1)
    return t * t * (3 - 2 * t)

def lerp(a, b, t):
    return a + (b - a) * t

# ---------------------------------------------------------------- insert cards
def make_report_card():
    w, h = 820, 1040
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 18, fill=(214, 208, 190, 245), outline=(40, 36, 30, 255), width=5)
    f1 = ImageFont.truetype(MONO, 44); f2 = ImageFont.truetype(MONO, 36); f3 = ImageFont.truetype(MONO, 30)
    d.text((50, 50), "CONCRETE TEST REPORT", font=f1, fill=(30, 30, 30))
    d.line((50, 112, w - 50, 112), fill=(30, 30, 30), width=4)
    rows = [("Pour Ref", "PR-0471"), ("Element", "Slab / Level 3"), ("Date", "14 NOV"), ("7-day result", "PASS"), ("Slump", "OK")]
    y = 150
    for k, v in rows:
        d.text((50, y), k, font=f3, fill=(70, 70, 70)); d.text((340, y), v, font=f2, fill=(20, 20, 20)); y += 74
    d.line((50, y + 10, w - 50, y + 10), fill=(60, 60, 60), width=2)
    d.text((50, y + 40), "Approved by:", font=f3, fill=(70, 70, 70))
    # signature scribble + name
    sig = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSerif-BoldItalic.ttf", 84)
    d.text((70, y + 90), "Z. Malik", font=sig, fill=(18, 40, 120))
    d.line((70, y + 205, 420, y + 190), fill=(18, 40, 120), width=5)
    d.text((50, y + 250), "Date signed: 14 NOV", font=f3, fill=(70, 70, 70))
    # stamp
    st = Image.new("RGBA", (330, 120), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle((2, 2, 327, 117), 14, outline=(170, 30, 30, 230), width=8)
    sd.text((28, 28), "APPROVED", font=ImageFont.truetype(MONO, 52), fill=(170, 30, 30, 230))
    st = st.rotate(12, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(st, (w - 400, h - 330))
    return np.array(im)

def make_key(tag_text):
    w, h = 760, 1100
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    gold = (178, 142, 70, 255); dark = (96, 72, 30, 255)
    cx = w // 2
    d.ellipse((cx - 120, 40, cx + 120, 280), outline=gold, width=44)         # bow
    d.ellipse((cx - 36, 130, cx + 36, 202), fill=(0, 0, 0, 0), outline=dark, width=6)
    d.rectangle((cx - 28, 270, cx + 28, 760), fill=gold, outline=dark, width=5)  # shaft
    for k, off in enumerate((560, 640, 710)):                                      # teeth
        d.rectangle((cx + 28, off, cx + 120 - k * 14, off + 34), fill=gold, outline=dark, width=4)
    # string + tag
    d.line((cx, 270, cx - 60, 400), fill=(200, 200, 190, 255), width=6)
    d.polygon([(cx - 210, 400), (cx + 90, 400), (cx + 90, 640), (cx - 210, 640)], fill=(222, 214, 190, 255), outline=(60, 50, 40, 255))
    d.ellipse((cx - 90, 410, cx - 60, 440), fill=(40, 40, 40, 255))
    if tag_text:
        f = ImageFont.truetype(FONT, 66)
        tw = d.textlength(tag_text, font=f)
        d.text((cx - 60 - tw / 2, 500), tag_text, font=f, fill=(25, 25, 25, 255))
    else:
        d.line((cx - 180, 500, cx + 60, 560), fill=(90, 80, 70, 255), width=5)
        d.line((cx - 180, 540, cx + 40, 595), fill=(90, 80, 70, 255), width=5)
    return np.array(im.rotate(-14, expand=True, resample=Image.BICUBIC))
KEY_BLANK, KEY_ZAIN = make_key(None), make_key("ZAIN")

def make_call_card():
    w, h = 640, 300
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, w - 1, h - 1), 40, fill=(14, 22, 28, 235), outline=(90, 200, 210, 255), width=4)
    d.ellipse((40, 70, 160, 190), fill=(60, 90, 100, 255))
    d.text((72, 96), "I", font=ImageFont.truetype(FONT, 72), fill=(220, 240, 240))
    d.text((190, 70), "Inaya", font=ImageFont.truetype(FONT, 66), fill=(235, 245, 245))
    d.text((190, 160), "calling...", font=ImageFont.truetype(FONT, 42), fill=(120, 220, 230))
    d.ellipse((540, 100, 600, 160), fill=(60, 190, 110, 255))
    return np.array(im)
REPORT, CALL = make_report_card(), make_call_card()
_g = np.zeros((H, W, 3), np.uint8); cv2.circle(_g, (W // 2, 900), 380, (60, 120, 160), -1)
GLOW = (cv2.GaussianBlur(cv2.resize(_g, (W // 4, H // 4)), (0, 0), 30) ).astype(np.int16)
GLOW = cv2.resize(GLOW.astype(np.uint8), (W, H)).astype(np.int16)

# ---------------------------------------------------------------- subtitles
SUBS = [  # start, end, text, who  (N narrator, Z Zain, I Inaya)
    (1.0, 5.0, "Report pe sign mera tha.\nDate bhi sahi thi.", "N"),
    (5.2, 8.9, "Bas ek problem thi...\nus din main site pe tha hi nahi.", "N"),
    (10.0, 14.0, "Concrete pour ka test report.\nNeeche meri signature.", "N"),
    (14.4, 19.0, "Date: 14 November.", "N"),
    (21.0, 28.0, "14 November...\nus din toh main chhutti pe tha.", "Z"),
    (31.0, 35.5, "Rehan... yaar phone utha.", "Z"),
    (38.0, 44.0, "Rehan. Mera dost.\nAakhri file usi ne dekhi thi.", "N"),
    (47.0, 52.5, "Locker khali.", "N"),
    (53.0, 57.5, "Jaise koi yahan\nkabhi tha hi nahi.", "N"),
    (67.0, 71.5, "Papa, aap Thursday\nschool aa rahe ho na?", "I"),
    (72.5, 75.5, "Haan beta... pakka.", "Z"),
    (76.0, 80.0, "Mujhe nahi pata tha ye wada\nnibhana kitna mushkil hone wala hai.", "N"),
    (81.0, 85.0, "Aur us chaabi pe...", "N"),
    (85.8, 89.0, "naam mera likha tha.", "N"),
]
COL = {"N": (240, 240, 235), "Z": (255, 196, 90), "I": (130, 225, 235)}
def make_sub(text, who):
    f = ImageFont.truetype(FONT, 56)
    lines = text.split("\n")
    wmax = max(int(ImageDraw.Draw(Image.new("L", (1, 1))).textlength(l, font=f)) for l in lines) + 40
    hh = 78 * len(lines) + 20
    im = Image.new("RGBA", (wmax, hh), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for i, l in enumerate(lines):
        tw = d.textlength(l, font=f)
        d.text(((wmax - tw) / 2, 10 + i * 78), l, font=f, fill=COL[who] + (255,), stroke_width=6, stroke_fill=(0, 0, 0, 255))
    return np.array(im)
SUBIMG = [make_sub(t, w) for (_, _, t, w) in SUBS]
TITLE = make_sub("AAKHRI SIGNATURE\nPART 1", "N")
NEXT = make_sub("Part 2 jald", "N")

# ---------------------------------------------------------------- shots
# each shot: bg, time range, camera (cx0,cy0,z0 -> cx1,cy1,z1) in canvas coords
SHOTS = [
    dict(t0=0.0,  t1=9.0,  bg=1, cam=((675, 1300, 1.00), (675, 1380, 1.22))),
    dict(t0=9.0,  t1=20.0, bg=2, cam=((675, 1350, 1.00), (720, 1500, 1.30))),
    dict(t0=20.0, t1=30.0, bg=2, cam=((760, 1500, 1.18), (800, 1560, 1.45))),
    dict(t0=30.0, t1=45.0, bg=2, cam=((760, 1450, 1.10), (700, 1400, 1.00))),
    dict(t0=45.0, t1=58.0, bg=3, cam=((675, 1350, 1.00), (700, 1400, 1.18))),
    dict(t0=58.0, t1=66.0, bg=3, cam=((760, 1300, 1.10), (790, 1250, 1.55))),
    dict(t0=66.0, t1=80.0, bg=1, cam=((600, 1350, 1.05), (640, 1400, 1.25))),
    dict(t0=80.0, t1=90.0, bg=3, cam=((760, 1250, 1.50), (790, 1230, 1.65))),
]

def cam_at(shot, t):
    k = (t - shot["t0"]) / (shot["t1"] - shot["t0"])
    k = k * k * (3 - 2 * k)
    (a, b) = shot["cam"]
    return lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)

def draw_char(frame, cx_, cy_, z, name, foot_x, foot_y, height, t, bob=0.0, flip=False, opacity=1.0):
    """foot_x/foot_y/height in canvas coords"""
    spr = scaled(name, height * z)
    if flip:
        spr = spr[:, ::-1]
    x0 = cx_ - W / (2 * z); y0 = cy_ - H / (2 * z)
    fx = (foot_x - x0) * z; fy = (foot_y - y0) * z - bob * z
    # shadow
    sh = np.zeros((int(60 * z), int(spr.shape[1] * 1.1), 4), np.uint8)
    cv2.ellipse(sh, (sh.shape[1] // 2, sh.shape[0] // 2), (sh.shape[1] // 2 - 2, sh.shape[0] // 2 - 2), 0, 0, 360, (0, 0, 0, 150), -1)
    sh = cv2.GaussianBlur(sh, (0, 0), 10 * z)
    blend(frame, sh, int(fx - sh.shape[1] / 2), int(fy - sh.shape[0] / 2), opacity)
    blend(frame, spr, int(fx - spr.shape[1] / 2), int(fy - spr.shape[0]), opacity)
    return fx, fy

def grade(frame, t, flicker=0.0):
    f = frame.astype(np.float32)
    # vignette
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.sqrt(((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.7)) ** 2)
    vig = np.clip(1.15 - r * 0.75, 0.25, 1.0)[..., None]
    f *= vig
    f *= np.array([0.96, 1.0, 1.04], np.float32)      # cold grade
    f *= (1.0 + flicker)
    # grain
    rng = np.random.default_rng(int(t * FPS) + 7)
    f += rng.normal(0, 5.5, (H, W, 1)).astype(np.float32)
    return np.clip(f, 0, 255).astype(np.uint8)

def render(t):
    shot = next(s for s in SHOTS if s["t0"] <= t < s["t1"]) if t < DUR else SHOTS[-1]
    cx_, cy_, z = cam_at(shot, t)
    bg = BG[shot["bg"]]
    cw, ch = W / z, H / z
    x0 = int(np.clip(cx_ - cw / 2, 0, CW - cw)); y0 = int(np.clip(cy_ - ch / 2, 0, CH - ch))
    # recompute cx/cy so sprites line up with the clipped crop
    cx_ = x0 + cw / 2; cy_ = y0 + ch / 2
    crop = bg[y0:y0 + int(ch), x0:x0 + int(cw)]
    frame = cv2.resize(crop, (W, H), interpolation=cv2.INTER_LINEAR)
    lt = t - shot["t0"]; flicker = 0.0
    i = SHOTS.index(shot) + 1

    if i == 1:   # walks in from the left, slows, stops
        k = smooth(0.8, 7.2, t)
        fx = lerp(260, 700, k); moving = 0.8 < t < 7.2
        bob = (abs(math.sin(t * 5.2)) * 14) if moving else 0
        draw_char(frame, cx_, cy_, z, "walk" if moving else "stand", fx, 1960, 930, t, bob)
    elif i == 2:
        draw_char(frame, cx_, cy_, z, "sit", 930, 2160, 760, t, math.sin(t * 1.6) * 2)
        flicker = (-0.18 if (int(t * 17) % 11 == 0) else 0.0) + 0.03 * math.sin(t * 40)
        if t > 12.0:   # report card pops up
            k = smooth(12.0, 12.6, t); k2 = smooth(19.2, 20.0, t)
            sc = lerp(0.82, 1.0, k) * (1 + 0.012 * (t - 12))
            card = cv2.resize(REPORT, (int(REPORT.shape[1] * sc), int(REPORT.shape[0] * sc)), interpolation=cv2.INTER_AREA)
            dark = np.zeros((H, W, 3), np.uint8)
            frame[:] = (frame.astype(np.float32) * (1 - 0.55 * k * (1 - k2))).astype(np.uint8)
            blend(frame, card, (W - card.shape[1]) // 2, int(300 - 8 * (t - 12)), k * (1 - k2))
    elif i == 3:
        flicker = (-0.2 if (int(t * 19) % 13 == 0) else 0.0)
        draw_char(frame, cx_, cy_, z, "stand", 780, 2200, 1020, t, math.sin(t * 1.4) * 3)
        if 21.0 < t < 21.3:   # shock flash
            frame[:] = np.clip(frame.astype(np.float32) * 1.6 + 30, 0, 255).astype(np.uint8)
    elif i == 4:
        flicker = (-0.15 if (int(t * 17) % 12 == 0) else 0.0)
        draw_char(frame, cx_, cy_, z, "phone", 760, 2200, 1000, t, math.sin(t * 1.3) * 2)
        # phone screen glow
        ring = ((33.0 < t < 34.5) or (36.0 < t < 37.5) or (39.0 < t < 40.5) or (31.0 < t < 32.5))
        if ring:
            xx0 = cx_ - W / (2 * z); yy0 = cy_ - H / (2 * z)
            gx = int((835 - xx0) * z); gy = int((1550 - yy0) * z)
            ov = frame.copy(); cv2.circle(ov, (gx, gy), int(120 * z), (255, 230, 120), -1)
            ov = cv2.GaussianBlur(ov, (0, 0), 40)
            frame[:] = cv2.addWeighted(frame, 0.75, ov, 0.25, 0)
    elif i == 5:
        k = smooth(45.6, 52.0, t)
        fx = lerp(180, 640, k); moving = 45.6 < t < 52.0
        bob = (abs(math.sin(t * 5.0)) * 14) if moving else 0
        draw_char(frame, cx_, cy_, z, "walk" if moving else "stand2", fx, 2120, 1080, t, bob)
        flicker = 0.05 * math.sin(t * 2.0) + (-0.2 if (int(t * 15) % 17 == 0) else 0)
    elif i == 6:
        flicker = 0.05 * math.sin(t * 2.0)
        frame[:] = (frame.astype(np.float32) * 0.42).astype(np.uint8)
        k = smooth(58.0, 59.0, t)
        beat = 1.0 + 0.04 * max(0.0, math.sin((t - 58) * 2 * math.pi / 0.9)) ** 4
        kk = cv2.resize(KEY_BLANK, (int(KEY_BLANK.shape[1] * 0.78 * beat), int(KEY_BLANK.shape[0] * 0.78 * beat)), interpolation=cv2.INTER_AREA)
        frame[:] = np.clip(frame.astype(np.int16) + (GLOW * 0.55).astype(np.int16), 0, 255).astype(np.uint8)
        blend(frame, kk, (W - kk.shape[1]) // 2, 430, k)
    elif i == 7:
        draw_char(frame, cx_, cy_, z, "phone", 640, 1960, 920, t, math.sin(t * 1.2) * 2)
        xx0 = cx_ - W / (2 * z); yy0 = cy_ - H / (2 * z)
        gx = int((700 - xx0) * z); gy = int((1480 - yy0) * z)
        ov = frame.copy(); cv2.circle(ov, (gx, gy), int(90 * z), (255, 235, 150), -1)
        ov = cv2.GaussianBlur(ov, (0, 0), 35); frame[:] = cv2.addWeighted(frame, 0.8, ov, 0.2, 0)
        k = smooth(66.2, 66.8, t) * (1 - smooth(79.0, 80.0, t))
        pul = 1.0 + 0.02 * math.sin(t * 9)
        cc = cv2.resize(CALL, (int(CALL.shape[1] * pul), int(CALL.shape[0] * pul)), interpolation=cv2.INTER_AREA)
        blend(frame, cc, (W - cc.shape[1]) // 2, 200, k)
    elif i == 8:
        frame[:] = (frame.astype(np.float32) * 0.35).astype(np.uint8)
        k = smooth(80.0, 81.2, t)
        sway = math.sin(t * 1.6) * 3
        kk = KEY_ZAIN
        sc = 0.80 + 0.01 * (t - 80)
        kk = cv2.resize(kk, (int(kk.shape[1] * sc), int(kk.shape[0] * sc)), interpolation=cv2.INTER_AREA)
        M = cv2.getRotationMatrix2D((kk.shape[1] / 2, 120), sway, 1.0)
        kk = cv2.warpAffine(kk, M, (kk.shape[1], kk.shape[0]))
        frame[:] = np.clip(frame.astype(np.int16) + (GLOW * 0.55).astype(np.int16), 0, 255).astype(np.uint8)
        blend(frame, kk, (W - kk.shape[1]) // 2, 400, k)

    frame = grade(frame, t, flicker)

    # subtitles
    for (s, e, _, _), img in zip(SUBS, SUBIMG):
        if s - 0.2 <= t <= e + 0.2:
            a = smooth(s - 0.2, s + 0.1, t) * (1 - smooth(e - 0.1, e + 0.2, t))
            blend(frame, img, (W - img.shape[1]) // 2, 1560, a)
    if 0.0 <= t < 2.6:
        a = smooth(0.1, 0.8, t) * (1 - smooth(2.0, 2.6, t))
        blend(frame, TITLE, (W - TITLE.shape[1]) // 2, 190, a)
    if t > 87.6:
        blend(frame, NEXT, (W - NEXT.shape[1]) // 2, 1400, smooth(87.6, 88.4, t))
    # fade in / out
    fade = smooth(0, 1.0, t) * (1 - smooth(89.0, 90.0, t))
    # shot-cut dip
    for s in SHOTS[1:]:
        d = abs(t - s["t0"])
        if d < 0.15:
            fade *= 0.35 + 0.65 * (d / 0.15)
    if fade < 1.0:
        frame = (frame.astype(np.float32) * fade).astype(np.uint8)
    return frame

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        for t in map(float, sys.argv[2:]):
            Image.fromarray(render(t)).save(f"test_{t:05.1f}.png")
    else:
        out = sys.argv[2]
        p = subprocess.Popen(["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                              "-i", sys.argv[3], "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                              "-c:a", "aac", "-b:a", "192k", "-shortest", out], stdin=subprocess.PIPE)
        for n in range(int(DUR * FPS)):
            p.stdin.write(render(n / FPS).tobytes())
            if n % 240 == 0:
                print("frame", n, flush=True)
        p.stdin.close(); p.wait()
