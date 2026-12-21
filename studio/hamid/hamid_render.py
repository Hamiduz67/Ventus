"""Hamid: Zero Se Shuru — 2D episode renderer (reusable across episodes).
Usage: hamid_render.py <episode dir> [still:t1,t2,...]"""
import json, math, subprocess, sys
from functools import lru_cache
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops

D = sys.argv[1]; ONLY = sys.argv[2] if len(sys.argv) > 2 else None
W, H, FPS, SS = 1080, 1920, 30, 2
TL = json.load(open(f"{D}/timeline.json")); TOTAL = TL["total"]; LINES = TL["lines"]; SCENES = TL["scenes"]
META = json.load(open(f"{D}/meta.json"))
LS = np.load(f"{D}/lipsync.npz"); ENV = {k: LS[k] for k in LS.files}
import os
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fonts") + "/"; EMOJI = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
YEL = (255, 210, 60); WHITE = (255, 255, 255); RED = (230, 60, 70); GRN = (40, 190, 110); INK = (34, 28, 40)
NAMES = {"H": ("HAMID", (60, 150, 255)), "A": ("AMMI", (230, 90, 140)), "B": ("ABBU", (150, 120, 90)), "L": ("BILAL", (255, 130, 40)), "C": ("CHACHA", (110, 140, 170)),
         "G": ("CHACHA GHAFOOR", (120, 150, 80)), "M": ("MANAGER", (80, 110, 170)), "T": ("MASTER SALEEM", (150, 50, 70)), "Z": ("BACHA", (230, 130, 50)), "R": ("SETH RAUF", (40, 110, 70)), "P": ("SIR", (40, 60, 110)), "N": ("AMMA JI", (150, 120, 200)), "J": ("JADUGAR", (110, 50, 170)), "W": ("PAKODE WALA", (200, 110, 30)), "S": ("SADIA", (220, 70, 140)), "F": ("SADIA KE ABBU", (80, 82, 96)), "X": ("THANEDAR", (40, 60, 120))}

@lru_cache(None)
def fnt(name, size): return ImageFont.truetype(F + name, size)
@lru_cache(None)
def emoji(ch, size):
    f = ImageFont.truetype(EMOJI, 109); im = Image.new("RGBA", (170, 170), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((85, 85), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox()); r = size / max(im.size)
    return im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
def eob(x):
    x = min(max(x, 0), 1); c1 = 1.70158; c3 = c1 + 1
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2
def eo(x): x = min(max(x, 0), 1); return 1 - (1 - x) ** 3
def eio(x): x = min(max(x, 0), 1); return x * x * (3 - 2 * x)
def lerp(a, b, x): return a + (b - a) * x
def mixc(c1, c2, x): return tuple(int(lerp(c1[i], c2[i], x)) for i in range(3))
def paste_c(base, im, cx, cy, scale=1.0, rot=0.0, alpha=1.0):
    if scale <= 0.01 or alpha <= 0.01: return
    if scale != 1: im = im.resize((max(1, int(im.width * scale)), max(1, int(im.height * scale))), Image.BILINEAR)
    if rot: im = im.rotate(rot, Image.BICUBIC, expand=True)
    if alpha < 1: im = im.copy(); im.putalpha(im.getchannel("A").point(lambda v: int(v * alpha)))
    base.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
@lru_cache(None)
def text_img(txt, name, size, color, stroke=0, sfill=INK):
    f = fnt(name, size); l, t, r, b = f.getbbox(txt, stroke_width=stroke)
    im = Image.new("RGBA", (r - l + 24, b - t + 24), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((12 - l, 12 - t), txt, font=f, fill=color, stroke_width=stroke, stroke_fill=sfill)
    return im
@lru_cache(None)
def glow_text(txt, name, size, color, glow):
    base = text_img(txt, name, size, color, 6, INK)
    g = Image.new("RGBA", (base.width + 80, base.height + 80), (0, 0, 0, 0))
    g.alpha_composite(text_img(txt, name, size, glow, 10, glow), (40, 40)); g = g.filter(ImageFilter.GaussianBlur(16))
    g.alpha_composite(base, (40, 40)); return g
@lru_cache(None)
def pill(txt, size, bg, fg=INK, name="Poppins-Black.ttf"):
    ti = text_img(txt, name, size, fg); pw, ph = ti.width + 56, ti.height + 22
    im = Image.new("RGBA", (pw + 10, ph + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 8, pw + 6, ph + 8], radius=ph // 2, fill=(0, 0, 0, 80))
    d.rounded_rectangle([0, 0, pw, ph], radius=ph // 2, fill=bg, outline=INK, width=5)
    im.alpha_composite(ti, ((pw - ti.width) // 2, (ph - ti.height) // 2)); return im
def ssf(im): return im.resize((im.width // SS, im.height // SS), Image.LANCZOS)

# ======================= CHARACTERS
SKIN = {"H": (214, 164, 128), "A": (214, 160, 122), "B": (182, 128, 92), "L": (176, 122, 84), "K": (190, 136, 98), "C": (176, 124, 90), "X": (170, 118, 82), "G": (186, 132, 96), "M": (196, 142, 104), "T": (192, 138, 100), "Z": (168, 116, 80), "R": (188, 130, 92), "P": (184, 130, 94), "N": (206, 156, 120), "J": (194, 140, 102), "W": (180, 126, 88), "S": (226, 180, 150), "F": (196, 140, 104)}
HW = 300
@lru_cache(None)
def head(who, eyes, mouth, brows, look=0):
    s = SS; c = HW * s; im = Image.new("RGBA", (c, c), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy, r = c / 2, c / 2 + 14 * s, 112 * s; skin = SKIN[who]
    if who in ("A", "N"):  # dupatta / white chaddar behind head
        d.ellipse([cx - r - 34 * s, cy - r - 34 * s, cx + r + 34 * s, cy + r + 70 * s], fill=(40, 140, 110) if who == "A" else (236, 236, 240), outline=INK, width=6 * s)
    if who == "S":  # Sadia (Day 27): long black hair falling behind the shoulders + a braid on her right side
        hc = (30, 22, 24)   # owner's photo (2026-11-27): straight, shoulder-length dark hair with a centre parting
        d.ellipse([cx - r - 4 * s, cy - r - 8 * s, cx + r + 4 * s, cy + 40 * s], fill=hc, outline=INK, width=6 * s)
        for sx in (-1, 1):   # hair falling straight down each side to the shoulders, ends curving softly
            d.rounded_rectangle([cx + (sx * (r * 0.55) if sx > 0 else -r - 10 * s), cy - 20 * s, cx + (r + 10 * s if sx > 0 else -r * 0.55), cy + r + 20 * s],
                                radius=34 * s, fill=hc, outline=INK, width=6 * s)
        d.rectangle([cx - r * 0.7, cy + 20 * s, cx + r * 0.7, cy + r + 4 * s], fill=hc)
    fw = r * 0.86 if who == "S" else r   # Sadia (owner, 2026-11-27): slim, pretty - narrower oval face, no ears showing
    if who != "S":
        for sx in (-1, 1):
            d.ellipse([cx + sx * r - 24 * s, cy - 6 * s, cx + sx * r + 24 * s, cy + 44 * s], fill=skin, outline=INK, width=6 * s)
    if who in ("H", "S"):   # owner's photos (2026-11-27): a defined jawline - Hamid squarer with a firm chin, Sadia a soft V
        # subtle (owner: "less, not fake"): an ellipse whose lower half is only gently squared (Hamid) or gently tapered (Sadia)
        fwid = r if who == "H" else fw
        pts = [(cx + fwid * math.cos(math.radians(a)), cy + r * 1.02 * math.sin(math.radians(a))) for a in range(180, 360, 6)]
        n_, R_ = (2.35, r * 1.08) if who == "H" else (2.0, r * 1.1)
        for a in range(0, 181, 6):
            c_, sn = math.cos(math.radians(a)), math.sin(math.radians(a))
            x_ = fwid * math.copysign(abs(c_) ** (2 / n_), c_) * (1 - (0.1 * sn ** 3 if who == "S" else 0.0))
            pts.append((cx + x_, cy + R_ * abs(sn) ** (2 / n_)))
        FACE_PTS = pts
        d.polygon(pts, fill=skin); d.line(pts + [pts[0], pts[1]], fill=INK, width=7 * s, joint="curve")
    else:
        d.ellipse([cx - r, cy - r * 1.02, cx + r, cy + r * 1.08], fill=skin, outline=INK, width=7 * s)
    if who == "H":
        hc = (24, 20, 24)
        # short trimmed beard like the photo: light (skin shows through), crisp cheek line angled down to the moustache, follows the jaw
        bm = Image.new("L", im.size, 0); bmd = ImageDraw.Draw(bm)
        bmd.polygon([(cx - r * 0.99, cy + 14 * s), (cx - r * 0.8, cy + 40 * s), (cx - 50 * s, cy + 56 * s), (cx - 26 * s, cy + 46 * s), (cx, cy + 45 * s),
                     (cx + 26 * s, cy + 46 * s), (cx + 50 * s, cy + 56 * s), (cx + r * 0.8, cy + 40 * s), (cx + r * 0.99, cy + 14 * s),
                     (cx + r * 1.1, cy + r * 0.6), (cx, cy + r * 1.3), (cx - r * 1.1, cy + r * 0.6)], fill=105)
        bmd.ellipse([cx - 38 * s, cy + 52 * s, cx + 38 * s, cy + 86 * s], fill=0)   # skin around the lips
        fm = Image.new("L", im.size, 0); ImageDraw.Draw(fm).polygon(FACE_PTS, fill=255)
        bm = ImageChops.multiply(bm, fm)
        im.paste(Image.new("RGBA", im.size, (45, 34, 32, 255)), (0, 0), bm); d = ImageDraw.Draw(im)
        d.line(FACE_PTS[30:] + [FACE_PTS[0]], fill=INK, width=7 * s, joint="curve")   # keep the jaw outline crisp over the beard
        for sx in (-1, 1): d.line([(cx + sx * r * 0.8, cy + 40 * s), (cx + sx * 50 * s, cy + 56 * s)], fill=(120, 88, 72), width=2 * s)   # crisp, subtle cheek line
        # medium-length wavy hair: one soft mass with a wavy top (stays inside the head canvas), short sides, a swoop over the forehead
        pts = [(cx - r + 6 * s, cy - 10 * s)]
        for k in range(13):
            a_ = math.pi * (1 - k / 12)
            rr_ = (r + 12 * s) + (8 * s if k % 2 else -4 * s)
            pts.append((cx + rr_ * math.cos(a_) * (0.96 if k in (0, 12) else 1.0), cy - 22 * s - rr_ * math.sin(a_) * 0.95))
        pts += [(cx + r - 6 * s, cy - 10 * s), (cx + r - 22 * s, cy - 62 * s),
                (cx + 40 * s, cy - 80 * s), (cx - 6 * s, cy - 62 * s), (cx - 40 * s, cy - 50 * s), (cx - 66 * s, cy - 60 * s), (cx - r + 20 * s, cy - 40 * s)]
        d.polygon(pts, fill=hc, outline=INK); d.line(pts + [pts[0]], fill=INK, width=6 * s, joint="curve")
        d.arc([cx - 70 * s, cy - r - 20 * s, cx + 10 * s, cy - r + 30 * s], 200, 300, fill=(84, 78, 88), width=4 * s)   # shine
        d.arc([cx - 10 * s, cy - r - 10 * s, cx + 60 * s, cy - r + 40 * s], 220, 320, fill=(84, 78, 88), width=4 * s)
    elif who == "A":
        d.chord([cx - r - 14 * s, cy - r - 30 * s, cx + r + 14 * s, cy + 2 * s], 180, 360, fill=(48, 160, 125), outline=INK, width=6 * s)
        d.line([(cx, cy - r + 8 * s), (cx, cy - r + 30 * s)], fill=(30, 22, 25), width=8 * s)
        d.ellipse([cx + 22 * s, cy + 22 * s, cx + 30 * s, cy + 30 * s], fill=(255, 220, 90))  # nose pin
    elif who == "N":  # Amma ji (Seth Rauf's mother, Day 17): white chaddar, grey hair, wrinkles
        d.chord([cx - r - 14 * s, cy - r - 30 * s, cx + r + 14 * s, cy + 2 * s], 180, 360, fill=(245, 245, 248), outline=INK, width=6 * s)
        for sx in (-1, 1): d.chord([cx + sx * 30 * s - 44 * s, cy - r + 6 * s, cx + sx * 30 * s + 44 * s, cy - r + 50 * s], 0, 180, fill=(175, 175, 182), outline=INK, width=3 * s)
        for sx in (-1, 1):
            d.arc([cx + sx * 74 * s - 18 * s, cy + 40 * s, cx + sx * 74 * s + 18 * s, cy + 80 * s], 90 if sx < 0 else 0, 180 if sx < 0 else 90, fill=(150, 100, 75), width=4 * s)
        d.line([(cx - 30 * s, cy - 70 * s), (cx + 30 * s, cy - 70 * s)], fill=(160, 112, 85), width=3 * s)
    elif who == "S":  # Sadia: centre-parted black hair + pink dupatta draped over the head, small gold earrings
        hc = (30, 22, 24)
        for sx in (-1, 1):   # each curtain: from the parting, over the temple, down past the cheek to the jaw
            d.polygon([(cx + sx * 2 * s, cy - r - 4 * s), (cx + sx * (fw * 0.55), cy - r + 6 * s), (cx + sx * (fw + 10 * s), cy - 40 * s),
                       (cx + sx * (fw + 8 * s), cy + 100 * s), (cx + sx * (fw - 16 * s), cy + 96 * s), (cx + sx * (fw - 30 * s), cy - 20 * s),
                       (cx + sx * (fw * 0.45), cy - r * 0.62), (cx + sx * 6 * s, cy - r * 0.78)], fill=hc)
            d.arc([cx + sx * 20 * s - 40 * s, cy - r + 4 * s, cx + sx * 20 * s + 40 * s, cy - r + 60 * s], 200 if sx < 0 else 260, 280 if sx < 0 else 340, fill=(85, 70, 70), width=4 * s)   # shine
        for sx in (-1, 1): d.ellipse([cx + sx * (fw - 6 * s) - 6 * s, cy + 40 * s, cx + sx * (fw - 6 * s) + 6 * s, cy + 52 * s], fill=(250, 210, 90), outline=INK, width=2 * s)   # tiny studs
    elif who == "W":  # pakode wala (Day 26): orange head rumal tied at the side, short black hair under it
        d.chord([cx - r - 8 * s, cy - r - 24 * s, cx + r + 8 * s, cy - 6 * s], 180, 360, fill=(235, 120, 40), outline=INK, width=6 * s)
        for k in range(5): d.ellipse([cx - r + 20 * s + k * 42 * s, cy - r - 4 * s, cx - r + 34 * s + k * 42 * s, cy - r + 10 * s], fill=(255, 200, 80))
        d.polygon([(cx + r - 4 * s, cy - 60 * s), (cx + r + 50 * s, cy - 90 * s), (cx + r + 40 * s, cy - 30 * s)], fill=(235, 120, 40), outline=INK)
    elif who == "J":  # Jadugar (Day 19, street "paise double" trickster): slick black hair (top hat = tophat())
        d.chord([cx - r - 6 * s, cy - r - 20 * s, cx + r + 6 * s, cy + 4 * s], 180, 360, fill=(20, 18, 26), outline=INK, width=6 * s)
    elif who == "K":  # Ali, the tuition kid: neat side-parted hair
        d.chord([cx - r - 6 * s, cy - r - 18 * s, cx + r + 6 * s, cy + 10 * s], 180, 360, fill=(40, 30, 28), outline=INK, width=6 * s)
        d.polygon([(cx - r, cy - 30 * s), (cx + 30 * s, cy - r - 8 * s), (cx + r, cy - 40 * s), (cx + r, cy - 70 * s), (cx - r, cy - 70 * s)], fill=(40, 30, 28))
    elif who == "C":  # Chacha (kind stranger): white topi + white beard
        d.chord([cx - 82 * s, cy + 10 * s, cx + 82 * s, cy + r * 1.35], 0, 180, fill=(240, 240, 238), outline=INK, width=5 * s)
        d.rounded_rectangle([cx - r + 8 * s, cy - r - 30 * s, cx + r - 8 * s, cy - r + 34 * s], radius=26 * s, fill=(250, 250, 248), outline=INK, width=6 * s)
        for k in range(5): d.line([(cx - r + 30 * s + k * 40 * s, cy - r - 20 * s), (cx - r + 30 * s + k * 40 * s, cy - r + 26 * s)], fill=(200, 200, 205), width=3 * s)
    elif who == "X":  # station guard: blue peaked cap + thick moustache
        d.chord([cx - r - 6 * s, cy - r - 40 * s, cx + r + 6 * s, cy - 4 * s], 180, 360, fill=(40, 60, 120), outline=INK, width=6 * s)
        d.rounded_rectangle([cx - r - 10 * s, cy - 40 * s, cx + 40 * s, cy - 18 * s], radius=10 * s, fill=(25, 35, 70), outline=INK, width=5 * s)
        d.ellipse([cx - 14 * s, cy - r - 10 * s, cx + 14 * s, cy - r + 18 * s], fill=(255, 210, 60), outline=INK, width=3 * s)
    elif who == "G":  # Chacha Ghafoor (bike + room landlord): bald + shine, grey side tufts
        for sx in (-1, 1):
            d.chord([cx + sx * (r - 8 * s) - 38 * s, cy - 80 * s, cx + sx * (r - 8 * s) + 38 * s, cy + 20 * s], 90 if sx < 0 else -90, 270 if sx < 0 else 90, fill=(175, 175, 180))
        d.ellipse([cx - 62 * s, cy - r + 14 * s, cx - 10 * s, cy - r + 42 * s], fill=(255, 235, 215))
    elif who == "T":  # Master Saleem (retired teacher): swept-back white hair
        for k in range(6):
            x = cx - r + 6 * s + k * 44 * s
            d.ellipse([x - 32 * s, cy - r - 22 * s - (k % 2) * 8 * s, x + 32 * s, cy - r + 36 * s], fill=(236, 236, 232), outline=INK, width=4 * s)
        d.chord([cx - r + 4 * s, cy - r + 4 * s, cx + r - 4 * s, cy - 6 * s], 180, 360, fill=(236, 236, 232))
        for sx in (-1, 1): d.chord([cx + sx * (r - 6 * s) - 34 * s, cy - 60 * s, cx + sx * (r - 6 * s) + 34 * s, cy + 24 * s], 90 if sx < 0 else -90, 270 if sx < 0 else 90, fill=(240, 240, 236))
    elif who == "M":  # delivery office manager: neat side-parted hair + pen behind the ear
        d.chord([cx - r - 6 * s, cy - r - 22 * s, cx + r + 6 * s, cy + 6 * s], 180, 360, fill=(30, 26, 30), outline=INK, width=6 * s)
        d.polygon([(cx - r, cy - 40 * s), (cx - 40 * s, cy - r - 4 * s), (cx + r, cy - 50 * s), (cx + r, cy - 80 * s), (cx - r, cy - 80 * s)], fill=(30, 26, 30))
        d.line([(cx + r - 10 * s, cy - 40 * s), (cx + r + 40 * s, cy + 20 * s)], fill=(40, 90, 200), width=9 * s)
    elif who == "Z":  # street kid (Karachi): messy spiky hair + dust smudge on the cheek
        for k in range(8):
            x = cx - r + 4 * s + k * 30 * s
            d.polygon([(x - 26 * s, cy - r + 30 * s), (x + (k % 3 - 1) * 14 * s, cy - r - 34 * s - (k % 2) * 16 * s), (x + 26 * s, cy - r + 26 * s)], fill=(70, 45, 30), outline=INK)
        d.chord([cx - r - 4 * s, cy - r - 12 * s, cx + r + 4 * s, cy - 20 * s], 180, 360, fill=(70, 45, 30))
        d.ellipse([cx + 50 * s, cy + 30 * s, cx + 92 * s, cy + 52 * s], fill=(140, 100, 75))
    elif who == "R":  # Seth Rauf (Karachi dhaba owner): slicked black hair with a grey streak, chubby cheeks
        d.chord([cx - r - 8 * s, cy - r - 28 * s, cx + r + 8 * s, cy + 0 * s], 180, 360, fill=(22, 20, 26), outline=INK, width=6 * s)
        d.polygon([(cx - r, cy - 40 * s), (cx - 30 * s, cy - r - 16 * s), (cx + r, cy - 30 * s), (cx + r, cy - 80 * s), (cx - r, cy - 80 * s)], fill=(22, 20, 26))
        d.line([(cx + 10 * s, cy - r - 14 * s), (cx + 70 * s, cy - r + 20 * s)], fill=(170, 170, 175), width=12 * s)
        for sx in (-1, 1): d.ellipse([cx + sx * 70 * s - 26 * s, cy + 30 * s, cx + sx * 70 * s + 26 * s, cy + 62 * s], fill=(225, 120, 110))
    elif who == "P":  # college professor (Day 15): receding black hair with grey sides + neat beard
        for sx in (-1, 1): d.chord([cx + sx * (r - 6 * s) - 40 * s, cy - 90 * s, cx + sx * (r - 6 * s) + 40 * s, cy + 24 * s], 90 if sx < 0 else -90, 270 if sx < 0 else 90, fill=(120, 120, 128))
        d.chord([cx - r + 10 * s, cy - r - 10 * s, cx + r - 10 * s, cy - 40 * s], 180, 360, fill=(30, 26, 30), outline=INK, width=5 * s)
        d.chord([cx - 84 * s, cy + 20 * s, cx + 84 * s, cy + r * 1.25], 0, 180, fill=(70, 66, 72), outline=INK, width=5 * s)
    elif who == "L":  # Bilal: curly hair puffs + backwards red cap
        for k in range(6):
            x = cx - r + 10 * s + k * 42 * s
            d.ellipse([x - 30 * s, cy - r - 10 * s, x + 30 * s, cy - r + 46 * s], fill=(45, 30, 25), outline=INK, width=4 * s)
        d.chord([cx - r + 6 * s, cy - r - 30 * s, cx + r - 6 * s, cy - 10 * s], 180, 360, fill=(220, 50, 60), outline=INK, width=6 * s)
        d.rounded_rectangle([cx - r - 40 * s, cy - 44 * s, cx - r + 40 * s, cy - 22 * s], radius=10 * s, fill=(190, 35, 45), outline=INK, width=5 * s)
        d.ellipse([cx - 10 * s, cy - r - 38 * s, cx + 10 * s, cy - r - 18 * s], fill=(255, 210, 60), outline=INK, width=3 * s)
    elif who == "F":  # Rasheed Sahab, Sadia's Abbu (Day 36, strict accountant): grey karakul cap, salt-and-pepper sides
        for sx in (-1, 1):
            d.chord([cx + sx * (r - 8 * s) - 38 * s, cy - 76 * s, cx + sx * (r - 8 * s) + 38 * s, cy + 22 * s], 90 if sx < 0 else -90, 270 if sx < 0 else 90, fill=(120, 118, 124))
        d.polygon([(cx - r + 4 * s, cy - r + 40 * s), (cx - r + 18 * s, cy - r - 46 * s), (cx + r - 18 * s, cy - r - 46 * s), (cx + r - 4 * s, cy - r + 40 * s)], fill=(95, 92, 100), outline=INK)
        d.line([(cx - r + 4 * s, cy - r + 40 * s), (cx - r + 18 * s, cy - r - 46 * s), (cx + r - 18 * s, cy - r - 46 * s), (cx + r - 4 * s, cy - r + 40 * s), (cx - r + 4 * s, cy - r + 40 * s)], fill=INK, width=6 * s)
        for k in range(7):   # karakul curls
            for j in range(2):
                d.arc([cx - r + 30 * s + k * 28 * s, cy - r - 34 * s + j * 34 * s, cx - r + 54 * s + k * 28 * s, cy - r - 14 * s + j * 34 * s], 0, 300, fill=(60, 58, 66), width=4 * s)
        d.arc([cx - 40 * s, cy - 40 * s, cx + 40 * s, cy - 20 * s], 200, 340, fill=(160, 110, 85), width=3 * s)   # forehead line
    else:
        for sx in (-1, 1):
            d.chord([cx + sx * (r - 8 * s) - 38 * s, cy - 70 * s, cx + sx * (r - 8 * s) + 38 * s, cy + 24 * s], 90 if sx < 0 else -90, 270 if sx < 0 else 90, fill=(170, 170, 175))
        d.chord([cx - 82 * s, cy + 18 * s, cx + 82 * s, cy + r * 1.22], 0, 180, fill=(185, 185, 190), outline=INK, width=5 * s)
    ey = cy - 2 * s
    for sx in (-1, 1):
        ex = cx + sx * 44 * s
        if eyes == "closed":
            d.arc([ex - 22 * s, ey - 12 * s, ex + 22 * s, ey + 12 * s], 10, 170, fill=INK, width=7 * s)
        elif eyes == "happy":
            d.arc([ex - 22 * s, ey - 4 * s, ex + 22 * s, ey + 22 * s], 200, 340, fill=INK, width=8 * s)
        else:
            rr = 28 if eyes == "wide" else 22
            d.ellipse([ex - rr * s, ey - (rr + 4) * s, ex + rr * s, ey + (rr + 4) * s], fill=WHITE, outline=INK, width=5 * s)
            dy = 8 * s if eyes == "down" else 0
            pr = 8 if eyes == "wide" else 11
            lx_ = look * 7 * s
            d.ellipse([ex - pr * s + lx_, ey - pr * s + dy, ex + pr * s + lx_, ey + pr * s + dy], fill=INK)
            d.ellipse([ex - 3 * s + lx_, ey - 8 * s + dy, ex + 4 * s + lx_, ey - 1 * s + dy], fill=WHITE)
        if who == "H" and eyes in ("open", "down"):   # relaxed, slightly hooded upper lid (owner's photo)
            d.chord([ex - 26 * s, ey - 32 * s, ex + 26 * s, ey - 6 * s], 180, 360, fill=SKIN["H"])
            d.arc([ex - 24 * s, ey - 26 * s, ex + 24 * s, ey - 8 * s], 200, 340, fill=INK, width=5 * s)
        by = ey - 42 * s; bw = 10 * s if who not in ("A", "S") else 7 * s
        if who == "H": by = ey - 38 * s; bw = 15 * s
        if who == "S":   # thin arched brows
            lift = {"up": 10, "sad": -2, "angry": -6}.get(brows, 4) * s
            d.arc([ex - 26 * s, by - 6 * s - lift, ex + 26 * s, by + 22 * s - lift], 200, 340, fill=(35, 26, 26), width=8 * s); continue
        bcol = (25, 22, 28) if who not in ("B", "C", "G", "N") else (150, 150, 155)
        if who == "G": bw = 13 * s
        if who == "L": bw = 12 * s
        if who == "F": bw = 15 * s; bcol = (70, 68, 74)
        if brows == "sad":
            d.line([(ex - 22 * s, by + (0 if sx > 0 else 10 * s)), (ex + 22 * s, by + (10 * s if sx > 0 else 0))], fill=bcol, width=bw)
        elif brows == "angry":
            d.line([(ex - 22 * s, by + (12 * s if sx > 0 else 0)), (ex + 22 * s, by + (0 if sx > 0 else 12 * s))], fill=bcol, width=bw)
        elif brows == "up":
            d.arc([ex - 24 * s, by - 14 * s, ex + 24 * s, by + 10 * s], 200, 340, fill=bcol, width=bw)
        else:
            d.line([(ex - 22 * s, by + 4 * s), (ex + 22 * s, by)], fill=bcol, width=bw)
    if who == "T":   # round gold glasses
        for sx in (-1, 1):
            ex = cx + sx * 44 * s; d.ellipse([ex - 36 * s, ey - 34 * s, ex + 36 * s, ey + 34 * s], outline=(200, 150, 40), width=6 * s)
        d.line([(cx - 8 * s, ey), (cx + 8 * s, ey)], fill=(200, 150, 40), width=6 * s)
    if who == "N":   # small round silver glasses
        for sx in (-1, 1):
            ex = cx + sx * 44 * s; d.ellipse([ex - 32 * s, ey - 30 * s, ex + 32 * s, ey + 30 * s], outline=(150, 150, 165), width=5 * s)
        d.line([(cx - 10 * s, ey), (cx + 10 * s, ey)], fill=(150, 150, 165), width=5 * s)
    if who == "J":   # dark round sunglasses
        for sx in (-1, 1):
            ex = cx + sx * 44 * s; d.ellipse([ex - 38 * s, ey - 30 * s, ex + 38 * s, ey + 30 * s], fill=(20, 20, 30), outline=INK, width=6 * s)
            d.ellipse([ex - 22 * s, ey - 20 * s, ex - 6 * s, ey - 6 * s], fill=(120, 120, 170))
        d.line([(cx - 8 * s, ey), (cx + 8 * s, ey)], fill=INK, width=6 * s)
    if who == "P":   # black rectangular glasses
        for sx in (-1, 1):
            ex = cx + sx * 44 * s; d.rounded_rectangle([ex - 38 * s, ey - 28 * s, ex + 38 * s, ey + 28 * s], radius=8 * s, outline=INK, width=7 * s)
        d.line([(cx - 8 * s, ey), (cx + 8 * s, ey)], fill=INK, width=6 * s)
    if who == "B":
        for sx in (-1, 1):
            ex = cx + sx * 44 * s; d.ellipse([ex - 34 * s, ey - 32 * s, ex + 34 * s, ey + 32 * s], outline=INK, width=6 * s)
        d.line([(cx - 10 * s, ey), (cx + 10 * s, ey)], fill=INK, width=6 * s)
    if who == "H":
        d.line([(cx + 4 * s, cy - 18 * s), (cx + 10 * s, cy + 18 * s)], fill=(170, 120, 92), width=5 * s)
        d.arc([cx - 18 * s, cy + 8 * s, cx + 18 * s, cy + 38 * s], 300, 80, fill=INK, width=5 * s)
    else: d.arc([cx - 14 * s, cy + 6 * s, cx + 14 * s, cy + 34 * s], 300, 80, fill=INK, width=5 * s)
    my = cy + 62 * s
    if mouth == "sad":
        d.arc([cx - 28 * s, my - 2 * s, cx + 28 * s, my + 26 * s], 200, 340, fill=INK, width=7 * s)
    elif mouth == 0:
        d.arc([cx - 30 * s, my - 22 * s, cx + 30 * s, my + 12 * s], 20, 160, fill=INK, width=7 * s)
    else:
        h = {1: 14, 2: 26, 3: 38, 4: 30}[mouth]; w = {1: 28, 2: 34, 3: 30, 4: 17}[mouth]
        d.rounded_rectangle([cx - w * s, my - h * s / 2, cx + w * s, my + h * s / 2 + 8 * s], radius=min(h, w) * s * 0.9, fill=(110, 20, 35), outline=INK, width=6 * s)
        if h > 18: d.ellipse([cx - 13 * s, my + h * s / 2 - 8 * s, cx + 13 * s, my + h * s / 2 + 6 * s], fill=(235, 90, 110))
        d.rectangle([cx - (w - 8) * s, my - h * s / 2 + 3 * s, cx + (w - 8) * s, my - h * s / 2 + 10 * s], fill=WHITE)
    if who == "X":
        d.chord([cx - 56 * s, my - 34 * s, cx + 56 * s, my + 4 * s], 180, 360, fill=(30, 25, 25), outline=INK, width=3 * s)
    if who == "G":   # big curled grey moustache
        d.chord([cx - 74 * s, my - 40 * s, cx + 74 * s, my + 4 * s], 180, 360, fill=(190, 190, 195), outline=INK, width=4 * s)
        for sx in (-1, 1): d.arc([cx + sx * 74 * s - 22 * s, my - 40 * s, cx + sx * 74 * s + 22 * s, my + 4 * s], 270 if sx > 0 else 180, 90 if sx > 0 else 0, fill=INK, width=5 * s)
    if who == "R":   # big black handlebar moustache + double chin
        d.chord([cx - 80 * s, my - 44 * s, cx + 80 * s, my + 6 * s], 180, 360, fill=(22, 20, 26), outline=INK, width=4 * s)
        for sx in (-1, 1): d.arc([cx + sx * 80 * s - 24 * s, my - 52 * s, cx + sx * 80 * s + 24 * s, my - 4 * s], 270 if sx > 0 else 180, 90 if sx > 0 else 0, fill=INK, width=6 * s)
        d.arc([cx - 60 * s, my + 30 * s, cx + 60 * s, my + 60 * s], 20, 160, fill=INK, width=4 * s)
    if who == "J":   # thin curled moustache
        for sx in (-1, 1): d.arc([cx + sx * 34 * s - 34 * s, my - 36 * s, cx + sx * 34 * s + 34 * s, my - 2 * s], 180 if sx < 0 else 270, 270 if sx < 0 else 360, fill=INK, width=7 * s)
        for sx in (-1, 1): d.arc([cx + sx * 72 * s - 12 * s, my - 52 * s, cx + sx * 72 * s + 12 * s, my - 26 * s], 0 if sx > 0 else 180, 180 if sx > 0 else 360, fill=INK, width=6 * s)
    if who == "F":   # thick salt-and-pepper moustache
        d.chord([cx - 66 * s, my - 42 * s, cx + 66 * s, my + 4 * s], 180, 360, fill=(80, 78, 84), outline=INK, width=4 * s)
        for k in range(5): d.line([(cx - 44 * s + k * 22 * s, my - 34 * s), (cx - 40 * s + k * 22 * s, my - 22 * s)], fill=(150, 150, 156), width=3 * s)
    if who == "W":   # thin black moustache
        d.chord([cx - 46 * s, my - 30 * s, cx + 46 * s, my + 0 * s], 180, 360, fill=(30, 25, 25), outline=INK, width=3 * s)
    if who == "T":   # neat white moustache
        d.chord([cx - 50 * s, my - 30 * s, cx + 50 * s, my + 2 * s], 180, 360, fill=(245, 245, 242), outline=INK, width=3 * s)
    if who == "C":
        for sx in (-1, 1): d.ellipse([cx + sx * 4 * s - (50 * s if sx < 0 else 0), my - 28 * s, cx + sx * 4 * s + (50 * s if sx > 0 else 0), my - 8 * s], fill=(235, 235, 235), outline=INK, width=3 * s)
    if who == "B":
        for sx in (-1, 1):
            d.ellipse([cx + sx * 4 * s - (56 * s if sx < 0 else 0), my - 30 * s, cx + sx * 4 * s + (56 * s if sx > 0 else 0), my - 6 * s], fill=(160, 160, 165))
    if who == "S":   # Sadia (owner, 2026-11-27: "slim and attractive, very pretty"): long lashes, kohl, rosy cheeks, pink lips
        ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); od = ImageDraw.Draw(ov)
        for sx in (-1, 1): od.ellipse([cx + sx * 62 * s - 26 * s, cy + 26 * s, cx + sx * 62 * s + 26 * s, cy + 48 * s], fill=(240, 110, 130, 110))
        im.alpha_composite(ov); d = ImageDraw.Draw(im)
        for sx in (-1, 1):
            ex = cx + sx * 44 * s; top = ey - (26 if eyes == "open" or eyes == "down" else 32 if eyes == "wide" else 4) * s
            if eyes in ("open", "down"):
                d.arc([ex - 24 * s, ey - 27 * s, ex + 24 * s, ey + 22 * s], 200, 340, fill=INK, width=7 * s)   # kohl line
            for j in range(3):   # lashes on the outer corner
                ax = ex + sx * (10 + j * 8) * s; ay = top + (j * 4) * s
                d.line([(ax, ay), (ax + sx * 14 * s, ay - 12 * s)], fill=INK, width=5 * s)
        if eyes in ("open", "down", "wide"):   # warm brown irises
            for sx in (-1, 1):
                ex = cx + sx * 44 * s + look * 6 * s; dy = 8 * s if eyes == "down" else 0
                d.ellipse([ex - 14 * s, ey - 14 * s + dy, ex + 14 * s, ey + 14 * s + dy], fill=(115, 70, 40), outline=INK, width=3 * s)
                d.ellipse([ex - 7 * s, ey - 7 * s + dy, ex + 7 * s, ey + 7 * s + dy], fill=INK)
                d.ellipse([ex - 8 * s, ey - 11 * s + dy, ex - 1 * s, ey - 4 * s + dy], fill=WHITE)
        if mouth == 0:
            d.chord([cx - 26 * s, my - 18 * s, cx + 26 * s, my + 12 * s], 20, 160, fill=(215, 70, 105), outline=INK, width=4 * s)
        elif mouth == "sad":
            d.arc([cx - 24 * s, my, cx + 24 * s, my + 24 * s], 200, 340, fill=(200, 60, 95), width=8 * s)
    return ssf(im)

@lru_cache(None)
def torso(who):
    s = SS; w, h = 440 * s, 440 * s; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if who == "H":
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(245, 245, 240), outline=INK, width=7 * s)
        d.polygon([(w / 2 - 50 * s, 50 * s), (w / 2, 110 * s), (w / 2 + 50 * s, 50 * s)], fill=SKIN["H"], outline=INK)
        d.line([(w / 2, 110 * s), (w / 2, 220 * s)], fill=INK, width=4 * s)
        for k in range(3): d.ellipse([w / 2 - 7 * s, (130 + 30 * k) * s, w / 2 + 7 * s, (144 + 30 * k) * s], fill=(200, 200, 205), outline=INK, width=2 * s)
    elif who == "A":
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(150, 40, 70), outline=INK, width=7 * s)
        d.polygon([(40 * s, 70 * s), (w - 40 * s, 70 * s), (w - 120 * s, 230 * s), (140 * s, 240 * s)], fill=(48, 160, 125), outline=INK)
    elif who == "K":
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(150, 200, 240), outline=INK, width=7 * s)
        d.polygon([(w / 2 - 50 * s, 50 * s), (w / 2, 110 * s), (w / 2 + 50 * s, 50 * s)], fill=SKIN["K"], outline=INK)
        d.rectangle([w / 2 - 70 * s, 150 * s, w / 2 - 20 * s, 190 * s], outline=INK, width=4 * s)
    elif who == "C":
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(110, 140, 170), outline=INK, width=7 * s)
        d.polygon([(50 * s, 90 * s), (w / 2 - 20 * s, 60 * s), (120 * s, h), (60 * s, h)], fill=(150, 95, 60), outline=INK)   # shawl
        d.polygon([(w - 50 * s, 90 * s), (w / 2 + 20 * s, 60 * s), (w - 120 * s, h), (w - 60 * s, h)], fill=(150, 95, 60), outline=INK)
    elif who == "X":
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(190, 170, 120), outline=INK, width=7 * s)
        d.line([(w / 2, 60 * s), (w / 2, h)], fill=INK, width=4 * s); d.rectangle([w / 2 + 40 * s, 150 * s, w / 2 + 110 * s, 190 * s], fill=(40, 60, 120), outline=INK, width=3 * s)
        d.line([(70 * s, 120 * s), (w - 90 * s, h)], fill=(120, 90, 50), width=14 * s)
    elif who == "G":   # white banyan + checked gamcha on the shoulder
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(240, 240, 232), outline=INK, width=7 * s)
        d.chord([w / 2 - 110 * s, -40 * s, w / 2 + 110 * s, 170 * s], 0, 180, fill=SKIN["G"], outline=INK, width=5 * s)
        d.polygon([(70 * s, 60 * s), (170 * s, 50 * s), (130 * s, h), (60 * s, h)], fill=(210, 60, 60), outline=INK)
        for k in range(6): d.line([(80 * s, (90 + k * 55) * s), (160 * s, (80 + k * 55) * s)], fill=WHITE, width=5 * s)
    elif who == "M":   # light blue shirt, red tie, ID card
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(170, 205, 240), outline=INK, width=7 * s)
        d.polygon([(w / 2 - 50 * s, 50 * s), (w / 2, 110 * s), (w / 2 + 50 * s, 50 * s)], fill=SKIN["M"], outline=INK)
        d.polygon([(w / 2 - 14 * s, 105 * s), (w / 2 + 14 * s, 105 * s), (w / 2 + 22 * s, 300 * s), (w / 2, 330 * s), (w / 2 - 22 * s, 300 * s)], fill=(200, 40, 50), outline=INK)
        d.line([(w / 2 - 40 * s, 60 * s), (w / 2 + 90 * s, 200 * s)], fill=(40, 90, 200), width=5 * s)
        d.rectangle([w / 2 + 70 * s, 190 * s, w / 2 + 130 * s, 260 * s], fill=WHITE, outline=INK, width=4 * s)
    elif who == "T":   # white shirt + maroon sweater vest + pen
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(240, 240, 235), outline=INK, width=7 * s)
        d.rounded_rectangle([95 * s, 95 * s, w - 95 * s, h + 80 * s], radius=90 * s, fill=(140, 40, 60), outline=INK, width=6 * s)
        d.polygon([(w / 2 - 70 * s, 95 * s), (w / 2, 230 * s), (w / 2 + 70 * s, 95 * s)], fill=(240, 240, 235), outline=INK)
        d.polygon([(w / 2 - 40 * s, 50 * s), (w / 2, 100 * s), (w / 2 + 40 * s, 50 * s)], fill=SKIN["T"], outline=INK)
        d.line([(w / 2 + 80 * s, 140 * s), (w / 2 + 80 * s, 200 * s)], fill=(40, 90, 200), width=8 * s)
    elif who == "Z":   # faded, oversized orange T-shirt with a patch
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(225, 140, 70), outline=INK, width=7 * s)
        d.chord([w / 2 - 70 * s, 10 * s, w / 2 + 70 * s, 110 * s], 0, 180, fill=SKIN["Z"], outline=INK, width=5 * s)
        d.rectangle([w / 2 + 40 * s, 200 * s, w / 2 + 110 * s, 260 * s], fill=(120, 110, 160), outline=INK, width=4 * s)
        for k in range(3): d.line([(w / 2 + 50 * s + k * 22 * s, 205 * s), (w / 2 + 50 * s + k * 22 * s, 255 * s)], fill=INK, width=2 * s)
    elif who == "R":   # cream kameez + dark green waistcoat + gold pen, a little paunch
        d.rounded_rectangle([40 * s, 50 * s, w - 40 * s, h + 80 * s], radius=150 * s, fill=(240, 230, 205), outline=INK, width=7 * s)
        d.rounded_rectangle([70 * s, 90 * s, w - 70 * s, h + 80 * s], radius=110 * s, fill=(30, 100, 70), outline=INK, width=6 * s)
        d.polygon([(w / 2 - 60 * s, 90 * s), (w / 2, 260 * s), (w / 2 + 60 * s, 90 * s)], fill=(240, 230, 205), outline=INK)
        d.polygon([(w / 2 - 40 * s, 50 * s), (w / 2, 100 * s), (w / 2 + 40 * s, 50 * s)], fill=SKIN["R"], outline=INK)
        for k in range(3): d.ellipse([w / 2 - 7 * s, (280 + 40 * k) * s, w / 2 + 7 * s, (294 + 40 * k) * s], fill=(230, 190, 70), outline=INK, width=2 * s)
        d.line([(w / 2 + 90 * s, 150 * s), (w / 2 + 90 * s, 215 * s)], fill=(230, 190, 70), width=9 * s)
    elif who == "N":   # lavender kameez + white chaddar over the shoulders
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(170, 150, 200), outline=INK, width=7 * s)
        for k in range(4): d.ellipse([w / 2 - 70 * s + k * 46 * s, 280 * s, w / 2 - 56 * s + k * 46 * s, 294 * s], fill=(235, 225, 245))
        d.polygon([(40 * s, 70 * s), (w - 40 * s, 70 * s), (w - 110 * s, 250 * s), (w / 2, 200 * s), (110 * s, 250 * s)], fill=(245, 245, 248), outline=INK)
    elif who == "P":   # navy blazer, white shirt, maroon tie
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(40, 55, 95), outline=INK, width=7 * s)
        d.polygon([(w / 2 - 70 * s, 55 * s), (w / 2, 250 * s), (w / 2 + 70 * s, 55 * s)], fill=(245, 245, 240), outline=INK)
        d.polygon([(w / 2 - 40 * s, 50 * s), (w / 2, 100 * s), (w / 2 + 40 * s, 50 * s)], fill=SKIN["P"], outline=INK)
        d.polygon([(w / 2 - 12 * s, 100 * s), (w / 2 + 12 * s, 100 * s), (w / 2 + 18 * s, 230 * s), (w / 2, 252 * s), (w / 2 - 18 * s, 230 * s)], fill=(140, 40, 60), outline=INK)
    elif who == "S":   # Sadia, slim (owner, 2026-11-27): fitted sky-blue kurta with a narrow waist, white neckline embroidery, pink dupatta sash
        d.polygon([(125 * s, 70 * s), (w - 125 * s, 70 * s), (w - 150 * s, 250 * s), (w - 120 * s, h + 80 * s), (120 * s, h + 80 * s), (150 * s, 250 * s)], fill=(110, 180, 235), outline=INK)
        d.line([(125 * s, 70 * s), (150 * s, 250 * s), (120 * s, h + 80 * s)], fill=INK, width=7 * s); d.line([(w - 125 * s, 70 * s), (w - 150 * s, 250 * s), (w - 120 * s, h + 80 * s)], fill=INK, width=7 * s)
        d.rounded_rectangle([118 * s, 50 * s, w - 118 * s, 110 * s], radius=30 * s, fill=(110, 180, 235), outline=INK, width=7 * s)
        d.chord([w / 2 - 50 * s, 20 * s, w / 2 + 50 * s, 110 * s], 0, 180, fill=SKIN["S"], outline=INK, width=5 * s)
        for k in range(5): d.ellipse([w / 2 - 46 * s + k * 20 * s, 108 * s, w / 2 - 38 * s + k * 20 * s, 116 * s], fill=WHITE)
        # pink dupatta: a slim fold over her left shoulder falling straight down (not a sash), gota dots at the hem
        d.polygon([(w / 2 - 92 * s, 52 * s), (w / 2 - 48 * s, 58 * s), (w / 2 - 64 * s, h + 80 * s), (w / 2 - 108 * s, h + 80 * s)], fill=(235, 100, 160), outline=INK)
        for k in range(3): d.ellipse([w / 2 - 92 * s, (380 + k * 22) * s, w / 2 - 80 * s, (392 + k * 22) * s], fill=(250, 200, 60))
    elif who == "F":   # white kameez + charcoal waistcoat + pen + spectacle case in the pocket
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(245, 245, 240), outline=INK, width=7 * s)
        d.rounded_rectangle([90 * s, 90 * s, w - 90 * s, h + 80 * s], radius=100 * s, fill=(70, 72, 82), outline=INK, width=6 * s)
        d.polygon([(w / 2 - 60 * s, 90 * s), (w / 2, 250 * s), (w / 2 + 60 * s, 90 * s)], fill=(245, 245, 240), outline=INK)
        d.polygon([(w / 2 - 40 * s, 50 * s), (w / 2, 100 * s), (w / 2 + 40 * s, 50 * s)], fill=SKIN["F"], outline=INK)
        for k in range(3): d.ellipse([w / 2 - 7 * s, (280 + 40 * k) * s, w / 2 + 7 * s, (294 + 40 * k) * s], fill=(200, 200, 205), outline=INK, width=2 * s)
        d.line([(w / 2 + 80 * s, 150 * s), (w / 2 + 80 * s, 210 * s)], fill=(40, 90, 200), width=8 * s)
        d.line([(w / 2 + 100 * s, 150 * s), (w / 2 + 100 * s, 210 * s)], fill=(200, 60, 60), width=8 * s)
    elif who == "W":   # green banyan + white apron with oil spots
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(90, 140, 90), outline=INK, width=7 * s)
        d.chord([w / 2 - 70 * s, 10 * s, w / 2 + 70 * s, 110 * s], 0, 180, fill=SKIN["W"], outline=INK, width=5 * s)
        d.rounded_rectangle([110 * s, 170 * s, w - 110 * s, h + 80 * s], radius=30 * s, fill=(245, 242, 230), outline=INK, width=5 * s)
        for (ox, oy) in ((170, 250), (260, 300), (200, 360)): d.ellipse([ox * s, oy * s, (ox + 30) * s, (oy + 22) * s], fill=(225, 180, 90))
    elif who == "J":   # black waistcoat with gold stars over a red shirt + bow tie
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(200, 50, 60), outline=INK, width=7 * s)
        d.rounded_rectangle([90 * s, 90 * s, w - 90 * s, h + 80 * s], radius=100 * s, fill=(30, 28, 40), outline=INK, width=6 * s)
        d.polygon([(w / 2 - 60 * s, 90 * s), (w / 2, 240 * s), (w / 2 + 60 * s, 90 * s)], fill=(200, 50, 60), outline=INK)
        d.polygon([(w / 2 - 40 * s, 50 * s), (w / 2, 100 * s), (w / 2 + 40 * s, 50 * s)], fill=SKIN["J"], outline=INK)
        d.polygon([(w / 2 - 40 * s, 92 * s), (w / 2 + 40 * s, 128 * s), (w / 2 + 40 * s, 92 * s), (w / 2 - 40 * s, 128 * s)], fill=(240, 190, 50), outline=INK)
        for (sx_, sy_) in ((130, 260), (300, 300), (150, 380), (290, 400)): d.regular_polygon((sx_ * s, sy_ * s, 16 * s), 5, fill=(240, 190, 50))
    elif who == "L":
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(255, 190, 50), outline=INK, width=7 * s)
        d.chord([w / 2 - 60 * s, 20 * s, w / 2 + 60 * s, 100 * s], 0, 180, fill=SKIN["L"], outline=INK, width=5 * s)
        d.rectangle([90 * s, 200 * s, w - 90 * s, 240 * s], fill=(230, 60, 70))
    else:
        d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(200, 200, 195), outline=INK, width=7 * s)
        d.polygon([(85 * s, 110 * s), (w / 2 - 30 * s, 70 * s), (w / 2 - 30 * s, h), (75 * s, h)], fill=(120, 80, 50), outline=INK)
        d.polygon([(w - 85 * s, 110 * s), (w / 2 + 30 * s, 70 * s), (w / 2 + 30 * s, h), (w - 75 * s, h)], fill=(120, 80, 50), outline=INK)
    return ssf(im)

@lru_cache(None)
def arm(who):
    s = SS; L = 220; im = Image.new("RGBA", (66 * s, (L + 66) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    sleeve = {"H": (245, 245, 240), "A": (150, 40, 70), "B": (200, 200, 195), "L": (255, 190, 50), "K": (150, 200, 240), "C": (110, 140, 170), "X": (190, 170, 120), "G": SKIN["G"], "M": (170, 205, 240), "T": (240, 240, 235), "Z": (225, 140, 70), "R": (240, 230, 205), "P": (40, 55, 95), "N": (170, 150, 200), "J": (30, 28, 40), "W": (90, 140, 90), "S": (110, 180, 235), "F": (245, 245, 240)}[who]
    d.rounded_rectangle([6 * s, 6 * s, 60 * s, (L - 40) * s], radius=26 * s, fill=sleeve, outline=INK, width=6 * s)
    if who == "S":   # Sadia: gold bangles at the wrist
        for k in range(2): d.rounded_rectangle([6 * s, (L - 58 + k * 10) * s, 60 * s, (L - 51 + k * 10) * s], radius=3 * s, fill=(250, 200, 60), outline=INK, width=2 * s)
    d.ellipse([4 * s, (L - 58) * s, 62 * s, L * s], fill=SKIN[who], outline=INK, width=6 * s)
    return ssf(im)
def rot_arm(img, who, sx, sy, angle, sc=1.0):
    a = arm(who); big = Image.new("RGBA", (a.height * 2, a.height * 2), (0, 0, 0, 0))
    big.alpha_composite(a, (big.width // 2 - a.width // 2, big.height // 2 - 20)); big = big.rotate(angle, Image.BICUBIC)
    paste_c(img, big, sx, sy, sc)

def speaking(who, t):
    e = ENV.get(who); k = int(t * FPS)
    return float(e[k]) if e is not None and k < len(e) else 0.0
def blink(t, seed): return (t + seed) % 3.6 < 0.11

def draw_char(img, who, x, y, t, mood="n", sc=1.0, arms=(-15, 15), hold=None, laugh=False):
    if V2: return draw_char2(img, who, x, y, t, mood, sc, arms, hold, laugh)
    amp = speaking(who, t)
    if laugh: amp = max(amp, 0.35 + 0.5 * abs(math.sin(t * 11 + x)))
    talking = amp > 0.08
    breathe = math.sin(t * 2.1 + hash(who) % 3) * 4 * sc
    bob = math.sin(t * 9) * 5 * min(1, amp * 1.5) * sc if talking else 0
    ga = (math.sin(t * 4.2) * 0.5 + 0.5) * 40 if talking else 0
    ax = 100 if who == "S" else 150   # Sadia is slim: arms closer to the body
    rot_arm(img, who, x - ax * sc, y + 110 * sc + breathe, arms[0] - ga * 0.3, sc * (0.85 if who == "S" else 1.0))
    rot_arm(img, who, x + ax * sc, y + 110 * sc + breathe, arms[1] + ga, sc * (0.85 if who == "S" else 1.0))
    paste_c(img, torso(who), x, y + 190 * sc + breathe, sc)
    if hold: hold(img, x, y, sc)
    eyes = {"sad": "down", "happy": "happy" if (not talking or laugh) else "open", "shock": "wide", "det": "open"}.get(mood, "open")
    if blink(t, hash(who) % 5 * 0.7) and eyes in ("open", "down"): eyes = "closed"
    if mood == "sleep": eyes = "closed"
    brows = {"sad": "sad", "shock": "up", "det": "angry", "happy": "up"}.get(mood, "n")
    if talking: mouth = 1 if amp < 0.3 else (2 if amp < 0.6 else 3)
    else: mouth = "sad" if mood in ("sad",) else (2 if mood == "shock" else 0)
    paste_c(img, head(who, eyes, mouth, brows), x, y - 70 * sc + breathe + bob, sc, rot=math.sin(t * 1.3 + x) * 2)

# ======================= STYLE 2 (owner, 2026-12-05: "make these reels look like the famous reels" - no paid apps, no GPU)
# Opt-in per episode with meta.json "style": 2. Adds: a speaker-following camera (punch-ins on whoever talks, slow drift on
# narration, a punch + shake on wordless beats, handheld float), whip-pan cuts, spring follow-through on arms (overshoot +
# settle), walk bounce + lean, eye-lines + head turns toward the speaker, listener nods, rounder mouth shapes, bloom +
# contrast/colour grade + vignette, floating light motes. Old episodes render exactly as before.
from PIL import ImageEnhance
V2 = META.get("style", 1) >= 2
CANVAS = [None]; POS = {}; POS_PREV = {}; _SPR = {}
def spring(key, target, t, w=16.0, z=0.42):
    """Per-frame spring for sequential renders (overshoot + settle); stills and jumps snap to the target."""
    st = _SPR.get(key)
    if st is None or not (0 < t - st[2] <= 0.1):
        _SPR[key] = [target, 0.0, t]; return target
    x, v, t0 = st; h = (t - t0) / 4
    for _ in range(4):
        a = w * w * (target - x) - 2 * z * w * v; v += a * h; x += v * h
    _SPR[key] = [x, v, t]; return x
def cur_line(t):
    cur = None
    for l in LINES:
        if l["start"] - 0.05 <= t: cur = l
        else: break
    return cur
def draw_char2(img, who, x, y, t, mood, sc, arms, hold, laugh):
    main = img is CANVAS[0]; key = (who, main)
    px = _SPR.get(key + ("x",)); vx = 0.0
    if px and 0 < t - px[2] <= 0.1: vx = (x - px[0]) / (t - px[2])
    _SPR[key + ("x",)] = [x, 0.0, t]
    walking = abs(vx) > 80
    amp = speaking(who, t)
    if laugh: amp = max(amp, 0.35 + 0.5 * abs(math.sin(t * 11 + x)))
    talking = amp > 0.08
    breathe = math.sin(t * 2.1 + hash(who) % 3) * 4 * sc
    bob = math.sin(t * 9) * 6 * min(1, amp * 1.5) * sc if talking else 0
    ga = (math.sin(t * 4.2) * 0.5 + 0.5) * 45 if talking else 0
    step = abs(math.sin(t * 13)) * 18 * sc if walking else 0
    lean = max(-8, min(8, -vx / 70)) if walking else 0
    y2 = y - step
    cl = cur_line(t)
    spk = cl["who"] if cl and cl.get("mode") == "talk" and t <= cl["end"] + 0.3 else None
    look = 0; turn = 0; nod = 0
    if spk and spk != who and spk in POS_PREV and abs(POS_PREV[spk][0] - x) > 20:
        look = 1 if POS_PREV[spk][0] > x else -1; turn = -3.5 * look
        nod = 4 * max(0, math.sin((t - cl["start"]) * 4.5)) * sc
    elif talking:
        others = [(abs(p[0] - x), p[0]) for w2, p in POS_PREV.items() if w2 != who and abs(p[0] - x) > 20]
        if others: look = 1 if min(others)[1] > x else -1
    a0 = spring(key + ("a0",), arms[0], t); a1 = spring(key + ("a1",), arms[1], t)
    ax = 100 if who == "S" else 150; asc = sc * (0.85 if who == "S" else 1.0)
    rot_arm(img, who, x - ax * sc, y2 + 110 * sc + breathe, a0 - ga * 0.3, asc)
    rot_arm(img, who, x + ax * sc, y2 + 110 * sc + breathe, a1 + ga, asc)
    tor = torso(who)
    if abs(lean) > 0.5: tor = tor.rotate(lean, Image.BICUBIC, expand=True)
    if main:
        paste_c(img, shadow_of("t", who), x + 16 * sc, y2 + 190 * sc + breathe + 10 * sc, sc)
        paste_c(img, shadow_of("h", who), x + 16 * sc, y2 - 60 * sc + breathe, sc)
    paste_c(img, tor, x, y2 + 190 * sc + breathe, sc)
    if hold: hold(img, x, y2, sc)
    eyes = {"sad": "down", "happy": "happy" if (not talking or laugh) else "open", "shock": "wide", "det": "open"}.get(mood, "open")
    if blink(t, hash(who) % 5 * 0.7) and eyes in ("open", "down"): eyes = "closed"
    if mood == "sleep": eyes = "closed"
    brows = {"sad": "sad", "shock": "up", "det": "angry", "happy": "up"}.get(mood, "n")
    if talking:
        syl = int((t + (hash(who) % 7) * 0.03) * 8); r_ = (syl * 7919) % 9
        mouth = 1 if amp < 0.3 else ((4 if r_ < 2 else 2) if amp < 0.6 else (4 if r_ < 3 else 3))
    else: mouth = "sad" if mood in ("sad",) else (2 if mood == "shock" else 0)
    hr = math.sin(t * 1.3 + x) * 2 + turn + (amp * 5 * math.sin(t * 4.3) if talking else 0) + lean * 0.6
    paste_c(img, head(who, eyes, mouth, brows, look), x + lean * 2, y2 - 70 * sc + breathe + bob + nod, sc, rot=hr)
    if main: POS[who] = (x, y2, sc)

@lru_cache(None)
def shadow_of(kind, who):
    im = torso(who) if kind == "t" else head(who, "open", 0, "n")
    a = im.getchannel("A").reduce(2).filter(ImageFilter.GaussianBlur(7)).resize(im.size, Image.BILINEAR)
    sh = Image.new("RGBA", im.size, (20, 10, 35, 0)); sh.putalpha(a.point(lambda v: int(v * 0.38))); return sh
@lru_cache(None)
def vignette_layer():
    m = Image.new("L", (W // 4, H // 4), 0); ImageDraw.Draw(m).ellipse([-W // 10, -H // 14, W // 4 + W // 10, H // 4 + H // 14], fill=255)
    m = m.filter(ImageFilter.GaussianBlur(45)).resize((W, H), Image.BILINEAR)
    lay = Image.new("RGBA", (W, H), (12, 6, 24, 0)); lay.putalpha(m.point(lambda v: int((255 - v) * 0.5)))
    return lay
def grade(img):
    rgb = img.convert("RGB")
    br = rgb.reduce(4).point(lambda v: max(0, v - 205) * 2).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    rgb = ImageChops.add(rgb, br.point(lambda v: int(v * 0.4)))
    rgb = ImageEnhance.Color(ImageEnhance.Contrast(rgb).enhance(1.06)).enhance(1.1)
    out = rgb.convert("RGBA"); out.alpha_composite(vignette_layer()); return out
def motes(img, t):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j in range(22):
        sx = (j * 397 % W + 30 * math.sin(t * 0.6 + j)) % W
        sy = (H - ((t * (18 + j % 5 * 7) + j * 233) % (H + 100))) % H
        r = 3 + j % 4 * 2; a = int(40 + 40 * (0.5 + 0.5 * math.sin(t * 2 + j)))
        d.ellipse([sx - r, sy - r, sx + r, sy + r], fill=(255, 240, 200, a))
    img.alpha_composite(lay)
def frame2(t, plain=False):
    POS_PREV.clear(); POS_PREV.update(POS); POS.clear()
    s = next((x for x in SCENES if x["vstart"] <= t < x["vend"]), SCENES[-1])
    lt = t - s["vstart"]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255)); CANVAS[0] = img
    SC[s["scene"]](img, t, lt)
    if plain: return img.convert("RGB")
    # camera: follow whoever talks, drift on narration, punch on beats
    cl = cur_line(t); hx, hy, z = W / 2, H * 0.46, 1.03
    if cl and cl["start"] >= s["vstart"] - 0.2:
        if cl.get("mode") == "talk" and cl["who"] in POS:
            px_, py_, ps_ = POS[cl["who"]]
            hx = lerp(W / 2, px_, 0.3); hy = lerp(H * 0.46, py_ - 40 * ps_, 0.2); z = 1.08
        elif cl.get("mode") == "beat": z = 1.06
        else: hx = W / 2 + 25 * math.sin(t * 0.35 + len(s["scene"])); z = 1.03 + 0.025 * eio((t - cl["start"]) / 3)
    ck = ("cam", s["scene"])
    hx = spring(ck + ("x",), hx, t, 4.5, 0.95); hy = spring(ck + ("y",), hy, t, 4.5, 0.95); z = spring(ck + ("z",), z, t, 4.5, 0.95)
    shx = 5 * math.sin(t * 1.7) + 3 * math.sin(t * 3.1); shy = 4 * math.sin(t * 1.3 + 1)
    if cl and cl.get("mode") == "beat":
        k = t - cl["start"]; z += 0.07 * (1 - eo(k / 0.35)); a = 16 * (1 - eo(k / 0.4))
        shx += a * math.sin(t * 90); shy += a * math.cos(t * 70)
    cw, ch = W / z, H / z
    x0 = min(max(hx - cw / 2 + shx, 0), W - cw); y0 = min(max(hy - ch / 2 + shy, 0), H - ch)
    img = img.resize((W, H), Image.BILINEAR, box=(x0, y0, x0 + cw, y0 + ch))
    # whip-pan cut
    if lt < 0.2 and s is not SCENES[0]:
        off = (1 - eo(lt / 0.2)) * 320; acc = None
        for j in range(5):
            sh = ImageChops.offset(img, int(off * (1 - j * 0.22)), 0)
            acc = sh if acc is None else Image.blend(acc, sh, 1 / (j + 1))
        img = acc
    img = grade(img); motes(img, t)
    if hook_on(): img = hook_fx(img, t)
    outro(img, t); hud(img, t); caption(img, t)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([80, 1868, W - 80, 1878], radius=5, fill=(70, 70, 90)); d.rounded_rectangle([80, 1868, 80 + (W - 160) * t / TOTAL, 1878], radius=5, fill=YEL)
    return img.convert("RGB")

# ======================= BACKGROUNDS
def grad(c1, c2, h=H):
    im = Image.new("RGBA", (W, h)); d = ImageDraw.Draw(im)
    for y in range(h): d.line([(0, y), (W, y)], fill=mixc(c1, c2, y / h) + (255,))
    return im

@lru_cache(None)
def bg_room(mode):
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    wall = {"day": (120, 200, 190), "night": (40, 60, 95), "eve": (205, 150, 110)}[mode]
    floor = {"day": (190, 140, 100), "night": (60, 50, 60), "eve": (150, 100, 70)}[mode]
    d.rectangle([0, 0, W * s, 1250 * s], fill=wall)
    for y in range(0, 1250, 70): d.line([(0, y * s), (W * s, y * s)], fill=mixc(wall, (0, 0, 0), 0.06), width=2 * s)
    d.rectangle([0, 1250 * s, W * s, H * s], fill=floor)
    if mode != "eve":
        wx = 640; sky = (150, 210, 250) if mode == "day" else (20, 30, 60)
        d.rectangle([wx * s, 330 * s, (wx + 330) * s, 700 * s], fill=sky, outline=INK, width=10 * s)
        for k in range(1, 6): d.line([((wx + k * 55) * s, 330 * s), ((wx + k * 55) * s, 700 * s)], fill=(60, 60, 70), width=5 * s)
        d.line([(wx * s, 515 * s), ((wx + 330) * s, 515 * s)], fill=(60, 60, 70), width=5 * s)
        if mode == "night":
            d.ellipse([(wx + 230) * s, 370 * s, (wx + 290) * s, 430 * s], fill=(250, 245, 210))
        # calendar
        d.rectangle([120 * s, 360 * s, 300 * s, 560 * s], fill=(250, 250, 245), outline=INK, width=6 * s)
        d.rectangle([120 * s, 360 * s, 300 * s, 410 * s], fill=RED, outline=INK, width=6 * s)
        for r in range(4):
            for c in range(5): d.rectangle([(138 + c * 32) * s, (430 + r * 30) * s, (156 + c * 32) * s, (446 + r * 30) * s], fill=(200, 200, 200))
    else:
        # courtyard evening: brick wall + string light + plant
        for y in range(300, 1250, 60):
            off = 0 if (y // 60) % 2 else 60
            for x in range(-60 + off, W, 120): d.rectangle([x * s, y * s, (x + 112) * s, (y + 52) * s], fill=mixc(wall, (150, 70, 50), 0.35))
        d.rectangle([0, 0, W * s, 300 * s], fill=(250, 170, 110))
        d.ellipse([760 * s, 90 * s, 900 * s, 230 * s], fill=(255, 220, 140))
    return ssf(im)

def fan(img, cx, cy, t, col=(240, 240, 240)):
    ov = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
    for k in range(3):
        a = t * 6 + k * 2.094
        x2, y2 = 180 + math.cos(a) * 170, 180 + math.sin(a) * 40
        d.line([(180, 180), (x2, y2)], fill=col + (255,), width=26)
    d.ellipse([160, 165, 200, 195], fill=(120, 120, 130), outline=INK, width=3)
    img.alpha_composite(ov, (int(cx - 180), int(cy - 180)))
    ImageDraw.Draw(img).line([(cx, 0), (cx, cy - 10)], fill=(100, 100, 110), width=8)

@lru_cache(None)
def skyline(mode):
    top, bot = {"golden": ((255, 150, 90), (255, 215, 150)), "dawn": ((90, 120, 190), (255, 190, 150))}[mode]
    im = grad(top, bot, H)
    d = ImageDraw.Draw(im)
    sun = (255, 230, 150) if mode == "golden" else (255, 210, 170)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([600, 520, 900, 820], fill=sun + (255,))
    im.alpha_composite(g.filter(ImageFilter.GaussianBlur(6)))
    sil = (70, 40, 60) if mode == "golden" else (50, 50, 80)
    base = 1180
    # Minar-style tower silhouette
    d.polygon([(230, base), (250, 820), (268, 470), (276, 470), (294, 820), (314, base)], fill=sil)
    for k in range(5): d.polygon([(190 + k * 30, base), (215 + k * 30, 1060), (240 + k * 30, base)], fill=sil)
    d.rectangle([262, 440, 282, 470], fill=sil); d.polygon([(266, 440), (272, 400), (278, 440)], fill=sil)
    # mosque domes + minarets
    for (x, r) in [(560, 70), (660, 95), (760, 70)]:
        d.pieslice([x - r, 980 - r, x + r, 980 + r], 180, 360, fill=sil); d.polygon([(x - 4, 980 - r), (x, 980 - r - 40), (x + 4, 980 - r)], fill=sil)
    d.rectangle([480, 980, 840, base], fill=sil)
    for x in (465, 855):
        d.rectangle([x - 14, 760, x + 14, base], fill=sil); d.polygon([(x - 20, 760), (x, 700), (x + 20, 760)], fill=sil)
    # rooftops + water tanks
    r = np.random.default_rng(3); x = -20
    while x < W:
        w = r.uniform(80, 160); h = r.uniform(60, 220)
        d.rectangle([x, base - h + 120, x + w, H], fill=mixc(sil, (0, 0, 0), 0.15))
        if r.random() < 0.6: d.rounded_rectangle([x + 20, base - h + 80, x + 70, base - h + 122], radius=8, fill=mixc(sil, (0, 0, 0), 0.15))
        x += w + 4
    d.rectangle([0, 1300, W, H], fill=mixc(sil, (0, 0, 0), 0.3))
    for k in range(3): d.line([(0, 1060 + k * 22), (W, 1110 + k * 30)], fill=mixc(sil, (0, 0, 0), 0.4), width=3)
    return im

def kites(img, t, n=4):
    d = ImageDraw.Draw(img)
    cols = [(230, 60, 70), (60, 150, 255), (255, 200, 40), (40, 190, 110)]
    for k in range(n):
        x = 150 + k * 230 + math.sin(t * 0.7 + k) * 40; y = 200 + (k % 2) * 160 + math.cos(t * 0.9 + k * 2) * 30
        a = math.sin(t * 1.5 + k) * 0.3; sz = 46
        pts = [(x + math.sin(a) * sz, y - math.cos(a) * sz), (x + math.cos(a) * sz * 0.8, y + math.sin(a) * sz * 0.8),
               (x - math.sin(a) * sz, y + math.cos(a) * sz), (x - math.cos(a) * sz * 0.8, y - math.sin(a) * sz * 0.8)]
        d.polygon(pts, fill=cols[k % 4] + (255,), outline=INK)
        tail = [(pts[2][0] + math.sin(t * 5 + j + k) * 10, pts[2][1] + j * 14) for j in range(6)]
        d.line([pts[2]] + tail, fill=(250, 250, 250), width=3)
        d.line([pts[2], (x + 300, 1400)], fill=(255, 255, 255, 90), width=1)

# ======================= PROPS
@lru_cache(None)
def result_card():
    im = Image.new("RGBA", (260, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 259, 179], radius=14, fill=(252, 250, 240), outline=INK, width=5)
    d.text((18, 14), "RESULT", font=fnt("Poppins-Black.ttf", 30), fill=INK)
    d.text((18, 58), "82%", font=fnt("Anton-Regular.ttf", 86), fill=GRN)
    return im
def hold_card(img, x, y, sc): paste_c(img, result_card(), x + 120 * sc, y + 200 * sc, sc * 0.9, rot=-6)

@lru_cache(None)
def phone_screen():
    w, h = 560, 900; im = Image.new("RGBA", (w + 40, h + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w + 39, h + 39], radius=60, fill=(25, 25, 30), outline=INK, width=6)
    d.rounded_rectangle([20, 20, w + 19, h + 19], radius=44, fill=(245, 247, 252))
    d.rectangle([20, 70, w + 19, 190], fill=(30, 90, 170))
    d.text((50, 100), "UNIVERSITY ADMISSIONS", font=fnt("Poppins-Black.ttf", 30), fill=WHITE)
    d.text((50, 240), "BS Engineering", font=fnt("Poppins-Black.ttf", 40), fill=INK)
    d.text((50, 310), "Fee per year", font=fnt("Poppins-Bold.ttf" if False else "Poppins-Black.ttf", 28), fill=(120, 120, 130))
    d.rounded_rectangle([50, 600, w - 10, 690], radius=20, fill=(30, 90, 170)); d.text((150, 618), "APPLY NOW", font=fnt("Poppins-Black.ttf", 38), fill=WHITE)
    return im

@lru_cache(None)
def form_paper():
    im = Image.new("RGBA", (300, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 299, 399], fill=(250, 250, 245), outline=INK, width=4)
    d.text((22, 18), "ADMISSION", font=fnt("Poppins-Black.ttf", 34), fill=INK); d.text((22, 60), "FORM", font=fnt("Poppins-Black.ttf", 34), fill=INK)
    for k in range(9): d.line([(22, 130 + k * 28), (276, 130 + k * 28)], fill=(170, 170, 180), width=3)
    return im

# ======================= HUD + CAPTIONS
def hud(img, t):
    if t < SCENES[1]["vstart"] + 1.6: return
    paste_c(img, pill(f"DAY {META['day']}", 40, YEL), 140, 110, 1.0)
    m = META["money"]
    pay = ([l for l in LINES if l["scene"] == META.get("money_scene", "pay")] or [None])[-1]
    if "money_steps" in META:   # [[line index, amount, delay s], ...] — counter rolls to each amount
        m = META["money_start"]
        for idx, amt, dl in META["money_steps"]:
            k = eo((t - LINES[idx]["start"] - dl) / 0.8)
            if k > 0: m = int(lerp(m, amt, k))
    elif "money_start" in META and pay:
        k = eo((t - pay["end"] + 0.6) / 1.0); m = int(lerp(META["money_start"], META["money"], k))
    ms = str(m)
    if m >= 100000:   # Indian grouping for lakhs (Day 54+): 5,00,000
        h3, rest = ms[-3:], ms[:-3]; g = []
        while len(rest) > 2: g.insert(0, rest[-2:]); rest = rest[:-2]
        ms = ",".join(([rest] if rest else []) + g + [h3])
    paste_c(img, pill(f"Rs {ms}", 40, WHITE, GRN), W - (190 if m >= 100000 else 150), 110, 1.0)

def caption(img, t):
    cur = next((l for l in LINES if l.get("mode") != "beat" and l["start"] - 0.05 <= t < l["end"] + 0.2), None)
    if not cur: return
    ws = cur["words"]; hl = max([i for i, w in enumerate(ws) if w["t"] <= t] or [0])
    band = Image.new("RGBA", (W, 420), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    for y in range(420): bd.line([(0, y), (W, y)], fill=(10, 8, 20, int(min(200, y * 1.2))))
    img.alpha_composite(band, (0, 1420))
    if cur["mode"] == "talk":
        nm, col = META.get("names", {}).get(cur["who"], NAMES[cur["who"]]); col = tuple(col); paste_c(img, pill(nm, 34, col, WHITE), W / 2, 1520, eob((t - cur["start"]) / 0.2))
    parts = [text_img(w["w"].replace('"', "").upper(), "Poppins-Black.ttf", 60, YEL if i == hl else WHITE, 6, INK) for i, w in enumerate(ws)]
    rows, row, rw = [], [], 0
    for p in parts:
        if row and rw + p.width > 980: rows.append(row); row, rw = [], 0
        row.append(p); rw += p.width - 10
    if row: rows.append(row)
    y = 1580
    for r in rows[:4]:
        x = (W - sum(p.width - 10 for p in r)) / 2
        for p in r: img.alpha_composite(p, (int(x), int(y))); x += p.width - 10
        y += 76

# ======================= SCENES
def L(scene): return [l for l in LINES if l["scene"] == scene]

def sc_hook(img, t, lt):
    img.alpha_composite(bg_room("night")); fan(img, 360, 210, t, (90, 100, 130))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([300, 600, 900, 1300], fill=(255, 200, 120, 70))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(80)))
    draw_char(img, "H", W / 2, 900, t, "sad", 1.25, arms=(-10, 40), hold=hold_card)
    paste_c(img, glow_text("82% NUMBER…", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("PHIR BHI COLLEGE NAHI?", "Anton-Regular.ttf", 84, YEL, (255, 120, 40)), W / 2, 460, eob((lt - 1.6) / 0.35))

def sc_daycard(img, t, lt):
    img.alpha_composite(skyline("golden")); kites(img, t)
    paste_c(img, glow_text(f"DAY {META['day']}", "Anton-Regular.ttf", 230, WHITE, (255, 120, 40)), W / 2, 560, eob((lt - 0.2) / 0.4))
    paste_c(img, text_img(META["city"].upper(), "Anton-Regular.ttf", 110, YEL, 7, INK), W / 2, 760, eob((lt - 0.7) / 0.35))
    paste_c(img, pill(f"JEB MEIN: Rs {META.get('money_start', META['money'])}", 52, WHITE, GRN), W / 2, 900, eob((lt - 1.4) / 0.35))

def sc_home(img, t, lt):
    img.alpha_composite(bg_room("day")); fan(img, 540, 200, t)
    ls = L("home"); happy_t = ls[1]["start"] if len(ls) > 1 else 1e9
    draw_char(img, "A", 300, 930, t, "happy" if t > happy_t else "n", 1.0)
    draw_char(img, "H", 790, 920, t, "happy" if t > happy_t else "n", 1.0, arms=(-10, 40), hold=hold_card)
    if t > happy_t:
        k = t - happy_t
        for j in range(14):
            r = np.random.default_rng(j); x = r.uniform(80, 1000); sp = r.uniform(250, 420)
            y = 250 + ((k * sp + r.uniform(0, 600)) % 900)
            ImageDraw.Draw(img).rectangle([x, y, x + 14, y + 22], fill=[(255, 200, 40), (230, 60, 70), (60, 150, 255), (40, 190, 110)][j % 4] + (255,))
        paste_c(img, glow_text("82%!", "Anton-Regular.ttf", 160, GRN, (60, 255, 140)), W / 2, 360, eob(k / 0.35) * (1 + 0.04 * math.sin(t * 8)))
    if len(ls) > 2 and t > ls[2]["start"] + 0.6:
        for j in range(2):
            q = ((t - ls[2]["start"]) * 0.8 + j * 0.5) % 1
            paste_c(img, emoji("💧", 30), 300 + (j * 2 - 1) * 46, 900 + q * 90, 1.0, alpha=1 - q)
        paste_c(img, pill("ENGINEER BANEGA!", 46, YEL), 300, 600, eob((t - ls[2]["start"] - 0.6) / 0.3), rot=-6)

def sc_fees(img, t, lt):
    img.alpha_composite(grad((30, 40, 70), (10, 12, 30)))
    zoom = 1.0 + 0.08 * eio(lt / 4)
    ph = phone_screen().copy(); d = ImageDraw.Draw(ph)
    val = int(200000 * eo((lt - 1.3) / 1.8)); s = f"{val:,}"
    # Pakistani grouping 2,00,000
    if val >= 100000: s = f"{val // 100000},{(val % 100000) // 1000:02d},{val % 1000:03d}"
    d.text((50, 360), f"Rs {s}", font=fnt("Anton-Regular.ttf", 100), fill=RED)
    paste_c(img, ph, W / 2, 760, zoom * eob(lt / 0.4))
    if lt > 3.0: paste_c(img, emoji("😳", 150), W / 2 + 300, 1250, eob((lt - 3.0) / 0.3))

def charpai(img):
    d = ImageDraw.Draw(img)
    d.rectangle([90, 1150, 560, 1180], fill=(150, 100, 60), outline=INK, width=4)
    for x in range(100, 560, 22): d.line([(x, 1150), (x + 10, 1180)], fill=(230, 210, 170), width=4)
    for x in (100, 540): d.rectangle([x, 1180, x + 22, 1320], fill=(150, 100, 60), outline=INK, width=4)

def sc_abbu(img, t, lt):
    img.alpha_composite(bg_room("eve"))
    draw_char(img, "B", 320, 900, t, "sad" if t > L("abbu")[0]["end"] else "n", 0.95)
    charpai(img)
    draw_char(img, "H", 820, 880, t, "sad", 1.0)
    vo = L("abbu")[1] if len(L("abbu")) > 1 else None
    if vo and t > vo["start"] + 0.8:
        k = t - vo["start"] - 0.8
        bub = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(bub)
        d.ellipse([0, 0, 419, 239], fill=(255, 255, 255, 235), outline=INK, width=5)
        for (cx, cy, r) in [(60, 262, 18), (30, 290, 10)]: d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, 235), outline=INK, width=4)
        bub.alpha_composite(emoji("🏠", 90), (60, 70)); d.text((170, 70), "KIRAYA", font=fnt("Poppins-Black.ttf", 40), fill=INK)
        d.text((170, 120), "BAAQI!", font=fnt("Poppins-Black.ttf", 40), fill=RED)
        paste_c(img, bub, 470, 470, eob(k / 0.35))

def sc_night(img, t, lt):
    img.alpha_composite(bg_room("night"))
    d = ImageDraw.Draw(img)
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([200, 700, 1000, 1500], fill=(255, 200, 110, 110))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(90)))
    draw_char(img, "H", W / 2, 860, t, "det", 1.1, arms=(-30, 30))
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, 1290], fill=(120, 80, 50), outline=INK, width=4); d.rectangle([0, 1290, W, 1420], fill=(90, 60, 40))
    ln = L("night")[0]; tear_t = ln["start"] + 0.9
    if t < tear_t: paste_c(img, form_paper(), W / 2, 1150, 1.0, rot=math.sin(t * 2) * 2)
    else:
        k = t - tear_t; p = form_paper()
        lft = p.crop((0, 0, 150, 400)); rgt = p.crop((150, 0, 300, 400))
        paste_c(img, lft, W / 2 - 75 - k * 260, 1150 + k * k * 300, 1.0, rot=k * 70)
        paste_c(img, rgt, W / 2 + 75 + k * 260, 1150 + k * k * 300, 1.0, rot=-k * 70)
    pw = [w for w in ln["words"] if w["w"].startswith("PLAN")]
    if pw and t > pw[0]["t"] - 0.6:
        k = t - (pw[0]["t"] - 0.6)
        diary = Image.new("RGBA", (520, 330), (0, 0, 0, 0)); dd = ImageDraw.Draw(diary)
        dd.rounded_rectangle([0, 0, 519, 329], radius=16, fill=(250, 245, 225), outline=INK, width=6)
        for j in range(6): dd.line([(30, 70 + j * 44), (490, 70 + j * 44)], fill=(180, 200, 230), width=3)
        txt = text_img("PLAN B", "Anton-Regular.ttf", 150, (40, 60, 170))
        rev = eo(k / 1.0); cw = int(txt.width * rev)
        if cw > 2: diary.alpha_composite(txt.crop((0, 0, cw, txt.height)), (50, 70))
        paste_c(img, diary, W / 2, 470, eob(k / 0.35), rot=-3)

def sc_end(img, t, lt):
    img.alpha_composite(skyline("dawn")); kites(img, t, 3)
    draw_char(img, "H", W / 2, 1000, t, "det", 1.15, arms=(-20, 20))
    paste_c(img, glow_text("ZERO SE SHURU", "Anton-Regular.ttf", 140, WHITE, (255, 140, 40)), W / 2, 330, eob((lt - 0.4) / 0.4))
    paste_c(img, pill(f"DAY {META['day'] + 1} KAL • FOLLOW +", 50, RED, WHITE), W / 2, 480, eob((lt - 2.2) / 0.35) * (1 + 0.04 * math.sin(t * 8)))

# ======================= DAY 2+: DHABA WORLD (reusable)
@lru_cache(None)
def bg_dhaba(mode):
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    sky = {"day": ((255, 200, 120), (250, 230, 180)), "night": ((25, 30, 60), (60, 50, 80))}[mode]
    for y in range(0, 700 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc(sky[0], sky[1], y / (700 * s)))
    wall = (200, 120, 70) if mode == "day" else (110, 70, 55); dark = mixc(wall, (0, 0, 0), 0.25)
    d.rectangle([0, 520 * s, W * s, 1250 * s], fill=wall)
    for y in range(540, 1250, 50): d.line([(0, y * s), (W * s, y * s)], fill=dark, width=2 * s)
    # tin roof awning
    d.polygon([(-20 * s, 420 * s), (W * s + 20 * s, 420 * s), (W * s + 20 * s, 540 * s), (-20 * s, 540 * s)], fill=(150, 160, 170), outline=INK)
    for x in range(0, W, 60): d.line([(x * s, 420 * s), (x * s, 540 * s)], fill=(110, 120, 130), width=4 * s)
    # sign board (original, no brand)
    d.rounded_rectangle([290 * s, 250 * s, 790 * s, 400 * s], radius=20 * s, fill=(40, 120, 80), outline=INK, width=8 * s)
    d.text((540 * s, 325 * s), "CHAI DHABA", font=fnt("Anton-Regular.ttf", 90 * s), fill=(255, 230, 120), anchor="mm")
    for x in (310, 770): d.line([(x * s, 180 * s), (x * s, 250 * s)], fill=INK, width=5 * s)
    # shelf with cups
    d.rectangle([60 * s, 640 * s, 460 * s, 660 * s], fill=(120, 80, 50), outline=INK, width=4 * s)
    for k in range(6):
        x = 80 + k * 64; d.rounded_rectangle([x * s, 590 * s, (x + 44) * s, 640 * s], radius=6 * s, fill=(245, 245, 240, 220), outline=INK, width=3 * s)
    # counter + stove
    d.rectangle([0, 1180 * s, W * s, H * s], fill=(90, 70, 60) if mode == "day" else (50, 40, 45))
    d.rectangle([600 * s, 960 * s, 1060 * s, 1180 * s], fill=(160, 110, 70), outline=INK, width=6 * s)
    d.rectangle([660 * s, 900 * s, 980 * s, 960 * s], fill=(70, 70, 80), outline=INK, width=5 * s)
    # bulb
    d.line([(540 * s, 420 * s), (540 * s, 560 * s)], fill=INK, width=4 * s)
    d.ellipse([515 * s, 555 * s, 565 * s, 610 * s], fill=(255, 235, 150), outline=INK, width=3 * s)
    return ssf(im)

def bulb_glow(img, a=60):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([340, 380, 740, 780], fill=(255, 220, 120, a))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(70)))

@lru_cache(None)
def kettle_img():
    im = Image.new("RGBA", (300, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc([180, 60, 290, 190], 270, 90, fill=INK, width=14)
    d.polygon([(40, 120), (0, 60), (14, 54), (70, 110)], fill=(190, 190, 200), outline=INK)
    d.ellipse([40, 70, 230, 250], fill=(190, 190, 200), outline=INK, width=7)
    d.rectangle([90, 50, 180, 90], fill=(170, 170, 180), outline=INK, width=6)
    d.ellipse([120, 30, 150, 58], fill=INK)
    return im

def steam(img, x, y, t, n=3, sc=1.0):
    d = ImageDraw.Draw(img)
    for k in range(n):
        q = (t * 0.7 + k / n) % 1
        cx = x + math.sin(t * 3 + k * 2) * 20 * sc; cy = y - q * 220 * sc; r = (18 + q * 30) * sc
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 255, 255, int(150 * (1 - q))))

@lru_cache(None)
def cup_img(broken=False):
    im = Image.new("RGBA", (90, 100), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(8, 10), (82, 10), (70, 95), (20, 95)], fill=(245, 240, 230, 235), outline=INK)
    d.rectangle([14, 26, 76, 50], fill=(180, 120, 70))
    return im

@lru_cache(None)
def notes_img(amount, w=260):
    im = Image.new("RGBA", (w + 30, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(3):
        d.rounded_rectangle([k * 12, 30 - k * 12, w + k * 12, 140 - k * 12], radius=10, fill=(120, 190, 130) if k < 2 else (150, 210, 150), outline=INK, width=4)
    d.text((w // 2 + 24, 76), f"Rs {amount}", font=fnt("Anton-Regular.ttf", 56), fill=INK, anchor="mm")
    return im
def hold_notes(img, x, y, sc): paste_c(img, notes_img(450, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def hold_tray(img, x, y, sc):
    d = ImageDraw.Draw(img); tx, ty = x + 150 * sc, y + 170 * sc
    d.ellipse([tx - 120 * sc, ty - 18 * sc, tx + 120 * sc, ty + 22 * sc], fill=(200, 200, 210), outline=INK, width=5)
    for k in (-1, 0, 1): paste_c(img, cup_img(), tx + k * 70 * sc, ty - 40 * sc, sc * 0.75)

def clock(img, cx, cy, hours):
    d = ImageDraw.Draw(img); r = 90
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(250, 250, 245), outline=INK, width=8)
    for k in range(12):
        a = k / 12 * 2 * math.pi; d.line([(cx + math.sin(a) * 70, cy - math.cos(a) * 70), (cx + math.sin(a) * 80, cy - math.cos(a) * 80)], fill=INK, width=4)
    ah = hours / 12 * 2 * math.pi; am = (hours % 1) * 2 * math.pi
    d.line([(cx, cy), (cx + math.sin(ah) * 45, cy - math.cos(ah) * 45)], fill=INK, width=10)
    d.line([(cx, cy), (cx + math.sin(am) * 68, cy - math.cos(am) * 68)], fill=RED, width=6)
    d.ellipse([cx - 9, cy - 9, cx + 9, cy + 9], fill=INK)

def word_t(line, prefix, default=None, exact=False):
    w = [x for x in line["words"] if (x["w"].lower().strip(".,…!?") == prefix.lower() if exact else x["w"].lower().strip(".,…!?").startswith(prefix.lower()))]
    return w[0]["t"] if w else default

def sc_hook_dhaba(img, t, lt):
    img.alpha_composite(bg_dhaba("night")); bulb_glow(img, 90)
    draw_char(img, "H", W / 2, 1040, t, "sad", 1.15, arms=(-10, 40), hold=hold_notes)
    paste_c(img, glow_text("12 GHANTE KAAM…", "Anton-Regular.ttf", 110, WHITE, (90, 160, 255)), W / 2, 560, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("SIRF Rs 450?", "Anton-Regular.ttf", 120, YEL, (255, 120, 40)), W / 2, 690, eob((lt - 1.8) / 0.35))

def sc_dhaba(img, t, lt):
    img.alpha_composite(bg_dhaba("day"))
    paste_c(img, kettle_img(), 820, 830, 0.8); steam(img, 760, 760, t)
    ln = L("dhaba")[0]; k = eio((t - ln["start"]) / max(1, ln["end"] - ln["start"]))
    clock(img, 170, 300, 6 + 12 * k)
    paste_c(img, pill("6 AM" if k < 0.5 else "6 PM", 40, YEL), 170, 430, 1.0)
    hx = 360 + math.sin(t * 2.2) * 120
    draw_char(img, "H", hx, 960, t, "n", 1.0, arms=(-10, -60), hold=hold_tray)
    for i, (wd, col, y) in enumerate([("chai", YEL, 600), ("bartan", WHITE, 700), ("table", (120, 200, 255), 800)]):
        wt = word_t(ln, wd)
        if wt and t > wt - 0.1:
            paste_c(img, pill(wd.upper() + ("!" if i == 2 else ""), 54, col), 800 - i * 10, y - 120, eob((t - wt + 0.1) / 0.3), rot=(-6, 4, -3)[i])

def sc_burn(img, t, lt):
    img.alpha_composite(bg_dhaba("day"))
    shake = math.sin(t * 60) * 10 * max(0, 1 - (lt - 1.0) / 0.6) if lt > 1.0 else 0
    ln = L("burn")[0]; ct = word_t(ln, "cup", ln["end"] - 0.6)
    draw_char(img, "H", 380 + shake, 900, t, "shock" if lt > 1.0 else "n", 1.15, arms=(-10, -95))
    paste_c(img, kettle_img(), 720 + shake, 900, 1.15, rot=-15 if lt < 1.0 else 10); steam(img, 640, 820, t, 4, 1.2)
    if lt > 1.0:
        paste_c(img, emoji("🔥", 110), 600, 760, eob((lt - 1.0) / 0.25))
        paste_c(img, glow_text("AAAH!", "Anton-Regular.ttf", 130, WHITE, (255, 80, 40)), W / 2, 560, eob((lt - 1.0) / 0.3), rot=-5)
    if t < ct:
        q = max(0, (t - (ct - 0.7)) / 0.7); paste_c(img, cup_img(), 760, 1060 + q * q * 160, 1.1, rot=q * 120)
    else:
        k = t - ct; d = ImageDraw.Draw(img)
        for j in range(7):
            r = np.random.default_rng(j + 40); vx = r.uniform(-260, 260); vy = r.uniform(-380, -120)
            px = 760 + vx * k; py = min(1300, 1220 + vy * k + 900 * k * k)
            d.polygon([(px, py), (px + 22, py + 8), (px + 6, py + 26)], fill=(245, 240, 230), outline=INK)
        paste_c(img, pill("CRASH!", 60, RED, WHITE), 760, 1000, eob(k / 0.25), rot=8)

def sc_pay(img, t, lt):
    img.alpha_composite(bg_dhaba("night")); bulb_glow(img, 70)
    draw_char(img, "H", 820, 960, t, "sad", 0.95)
    ln = L("pay")[0]; t450 = word_t(ln, "450", ln["start"] + 1.8); t50 = word_t(ln, "50", ln["end"] - 1.0, exact=True)
    paste_c(img, notes_img(500), 360, 620, eob((lt - 0.3) / 0.35), rot=-4)
    if t > t450 - 0.2:
        k = t - t450 + 0.2; d = ImageDraw.Draw(img)
        d.line([(200, 680), (200 + 330 * eo(k / 0.3), 560)], fill=RED, width=16)
        paste_c(img, notes_img(450), 360, 850, eob((k - 0.3) / 0.35), rot=3)
    if t > t50 - 0.1:
        k = t - t50 + 0.1
        paste_c(img, pill("-50 CUP KE", 56, RED, WHITE), 360, 1060, eob(k / 0.3), rot=-5)
        paste_c(img, cup_img(), 600, 1060, eob(k / 0.3) * 0.8, rot=20)

def sc_bilal(img, t, lt):
    img.alpha_composite(bg_room("eve"))
    ls = L("bilal"); ht = ls[1]["start"] if len(ls) > 1 else 1e9
    jump = abs(math.sin(t * 6)) * 25 if t < ht else 0
    draw_char(img, "L", 300, 930 - jump, t, "happy", 1.0, arms=(-150, 150) if t < ht else (-20, 20))
    draw_char(img, "H", 790, 930, t, "n" if t < ht else "sad", 1.0, arms=(-15, 15))
    if t > ls[0]["start"] + 0.4:
        k = t - ls[0]["start"] - 0.4
        paste_c(img, pill("PAISE DOUBLE!", 58, YEL), 330, 470, eob(k / 0.3) * (1 + 0.04 * math.sin(t * 9)), rot=-6)
        paste_c(img, emoji("🤑", 110), 600, 400, eob((k - 0.3) / 0.3))
    if t > ht + 0.3: paste_c(img, emoji("🙄", 120), 900, 560, eob((t - ht - 0.3) / 0.3))

def sc_end_diary(img, t, lt):
    if META.get("diary_bg") == "ghafoor":
        img.alpha_composite(bg_ghafoor("night")); bulb_glow(img, 60)
        paste_c(img, bike_img(True), 560, 1230, 0.75)
        draw_char(img, "H", 300, 1000, t, "happy", 0.92, arms=(-20, 20))
        return _diary(img, t, lt)
    if META.get("diary_bg") == "station":
        img.alpha_composite(bg_station("night")); tube_glow(img)
        draw_char(img, "H", W / 2, 1060, t, "det", 0.95, arms=(-30, 30), hold=hold_bag)
        mosquitoes(img, t, 540, 860, 2)
        return _diary(img, t, lt)
    img.alpha_composite(bg_room("night"))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([200, 700, 1000, 1500], fill=(255, 200, 110, 110))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(90)))
    draw_char(img, "H", W / 2, 900, t, "det", 1.05, arms=(-30, 30))
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, 1290], fill=(120, 80, 50), outline=INK, width=4); d.rectangle([0, 1290, W, 1420], fill=(90, 60, 40))
    _diary(img, t, lt)
def _diary(img, t, lt):
    diary = Image.new("RGBA", (620, 380), (0, 0, 0, 0)); dd = ImageDraw.Draw(diary)
    dd.rounded_rectangle([0, 0, 619, 379], radius=16, fill=(250, 245, 225), outline=INK, width=6)
    for j in range(7): dd.line([(30, 60 + j * 44), (590, 60 + j * 44)], fill=(180, 200, 230), width=3)
    rows = [(r[0], tuple(r[1])) for r in META["diary"]] if "diary" in META else [(f"DAY {META['day']}: +Rs 450", (40, 60, 170)), ("AAJ BHI BACH GAYE", GRN), ("KAL: BILAL KI SCHEME?!", RED)]
    for j, (txt, col) in enumerate(rows):
        ti = text_img(txt, "Anton-Regular.ttf", 62, col); rev = eo((lt - 0.6 - j * 1.2) / 0.9); cw = int(ti.width * rev)
        if cw > 2: diary.alpha_composite(ti.crop((0, 0, cw, ti.height)), (36, 30 + j * 110))
    paste_c(img, diary, W / 2, 460, eob(lt / 0.35), rot=-2)
    if META.get("diary_follow", True):
        paste_c(img, pill(f"DAY {META['day'] + 1} KAL • FOLLOW +", 50, RED, WHITE), W / 2, 1180, eob((lt - 4.0) / 0.35) * (1 + 0.04 * math.sin(t * 8)))


# ======================= DAY 3+: BAZAAR, PHONES, ROOFTOP (reusable)
@lru_cache(None)
def bg_bazaar():
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    for y in range(0, 900 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc((250, 170, 100), (255, 225, 170), y / (900 * s)))
    r = np.random.default_rng(7); x = -30
    while x < W:   # back buildings
        w = r.uniform(140, 220); h = r.uniform(380, 640); col = mixc((190, 120, 90), (120, 100, 140), r.random())
        d.rectangle([x * s, (900 - h) * s, (x + w) * s, 1250 * s], fill=col, outline=INK, width=4 * s)
        for wy in range(int(900 - h + 40), 820, 110):
            for wx in range(int(x + 25), int(x + w - 40), 70): d.rectangle([wx * s, wy * s, (wx + 36) * s, (wy + 50) * s], fill=(255, 225, 150), outline=INK, width=3 * s)
        x += w
    # wires
    for k in range(3): d.line([(0, (230 + k * 40) * s), (W * s, (300 + k * 30) * s)], fill=INK, width=3 * s)
    # stall awnings (striped)
    cols = [(230, 60, 70), (60, 150, 255), (40, 190, 110), (255, 200, 40)]
    for i, ax in enumerate((-40, 360, 760)):
        c1 = cols[i]; 
        for k in range(6):
            d.polygon([((ax + k * 60) * s, 760 * s), ((ax + k * 60 + 60) * s, 760 * s), ((ax + k * 60 + 70) * s, 860 * s), ((ax + k * 60 + 10) * s, 860 * s)], fill=c1 if k % 2 == 0 else (250, 245, 235), outline=INK)
        d.rectangle([ax * s, 860 * s, (ax + 370) * s, 1250 * s], fill=mixc(c1, (60, 40, 40), 0.55), outline=INK, width=4 * s)
    # string lights
    for x in range(20, W, 70):
        yy = 700 + 30 * math.sin(x / 90)
        d.ellipse([(x - 10) * s, (yy - 10) * s, (x + 10) * s, (yy + 10) * s], fill=cols[(x // 70) % 4], outline=INK, width=2 * s)
    d.rectangle([0, 1250 * s, W * s, H * s], fill=(130, 115, 105))
    for x in range(0, W, 120): d.line([(x * s, 1250 * s), ((x - 80) * s, H * s)], fill=(115, 100, 92), width=4 * s)
    # phone stall table with phones + sign (original, no brands)
    d.rectangle([520 * s, 1120 * s, 1060 * s, 1170 * s], fill=(150, 100, 60), outline=INK, width=5 * s)
    d.rectangle([540 * s, 1170 * s, 1040 * s, 1330 * s], fill=(120, 80, 50), outline=INK, width=5 * s)
    for k in range(6): d.rounded_rectangle([(550 + k * 82) * s, 1050 * s, (610 + k * 82) * s, 1120 * s], radius=10 * s, fill=(30, 30, 40), outline=INK, width=3 * s)
    d.rounded_rectangle([340 * s, 560 * s, 740 * s, 650 * s], radius=14 * s, fill=(255, 235, 120), outline=INK, width=5 * s)
    for x in (360, 720): d.line([(x * s, 500 * s), (x * s, 560 * s)], fill=INK, width=5 * s)
    d.text((540 * s, 605 * s), "SASTA MOBILE", font=fnt("Anton-Regular.ttf", 58 * s), fill=RED, anchor="mm")
    return ssf(im)

@lru_cache(None)
def phone_img(lit=False):
    s = SS; w, h = 120, 220; im = Image.new("RGBA", (w * s, h * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w * s - 1, h * s - 1], radius=20 * s, fill=(35, 35, 45), outline=INK, width=5 * s)
    d.rounded_rectangle([10 * s, 22 * s, (w - 10) * s, (h - 26) * s], radius=8 * s, fill=(90, 160, 230) if lit else (20, 22, 30))
    if lit:   # printed sticker "screen" of a dummy phone
        for r_ in range(3):
            for c in range(3):
                d.rounded_rectangle([(20 + c * 30) * s, (40 + r_ * 34) * s, (42 + c * 30) * s, (62 + r_ * 34) * s], radius=5 * s, fill=[(255, 200, 40), (230, 60, 70), (40, 190, 110)][(r_ + c) % 3])
    d.ellipse([(w / 2 - 8) * s, (h - 20) * s, (w / 2 + 8) * s, (h - 6) * s], fill=(70, 70, 80))
    return ssf(im)

@lru_cache(None)
def box_img(open_=False):
    im = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([20, 110, 400, 290], fill=(200, 150, 95), outline=INK, width=6)
    d.line([(20, 160), (400, 160)], fill=(170, 120, 75), width=4)
    if open_:
        d.polygon([(20, 110), (-0, 40), (150, 30), (180, 110)], fill=(215, 165, 110), outline=INK)
        d.polygon([(400, 110), (420, 40), (270, 30), (240, 110)], fill=(215, 165, 110), outline=INK)
    else:
        d.rectangle([20, 90, 400, 120], fill=(215, 165, 110), outline=INK, width=6)
    d.text((210, 225), "10 PCS", font=fnt("Anton-Regular.ttf", 56), fill=INK, anchor="mm")
    return im

def hold_phone(img, x, y, sc): paste_c(img, phone_img(True), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)

def sc_hook_scheme(img, t, lt):
    img.alpha_composite(bg_room("night")); fan(img, 360, 210, t, (90, 100, 130))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([300, 600, 900, 1300], fill=(255, 200, 120, 70))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(80)))
    paste_c(img, box_img(True), 250, 1290, 0.9)
    for k, (px, rr) in enumerate([(820, 20), (900, -35), (760, 60)]): paste_c(img, phone_img(True), px, 1300 + k * 20, 0.8, rot=rr)
    draw_char(img, "H", W / 2, 960, t, "shock", 1.15, arms=(-10, 40), hold=hold_phone)
    paste_c(img, glow_text("Rs 2000 KE PHONE…", "Anton-Regular.ttf", 108, WHITE, (90, 160, 255)), W / 2, 380, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("EK BHI ON NAHI!", "Anton-Regular.ttf", 120, YEL, (255, 120, 40)), W / 2, 510, eob((lt - 2.0) / 0.35))

def sc_market(img, t, lt):
    img.alpha_composite(bg_bazaar())
    ls = L("market"); ht = ls[1]["start"] if len(ls) > 1 else 1e9
    jump = abs(math.sin(t * 6)) * 22 if t < ht else 0
    draw_char(img, "L", 290, 1000 - jump, t, "happy", 0.95, arms=(-140, 140) if t < ht else (-20, 60))
    draw_char(img, "H", 780, 1000, t, "n" if t < ht else "det", 0.95, arms=(-15, 15) if t < ht else (-60, 15))
    if t > ls[0]["start"] + 0.3 and t < ht:
        k = t - ls[0]["start"] - 0.3
        paste_c(img, pill("10 PHONE = Rs 2000!", 54, YEL), W / 2, 330, eob(k / 0.3) * (1 + 0.04 * math.sin(t * 9)), rot=-4)
        paste_c(img, emoji("🤑", 110), 880, 300, eob((k - 0.3) / 0.3))
    if t >= ht:
        k = t - ht
        for j, (sx, d0) in enumerate([(780, 0.2), (290, 1.4)]):
            q = eio((k - d0) / 0.8)
            if k > d0: paste_c(img, notes_img(1000, 200), lerp(sx, W / 2, q), lerp(1120, 760, q) - 160 * math.sin(q * math.pi), 0.8 * (1 - 0.3 * q), rot=(1 - q) * 20)
        if k > 2.4: paste_c(img, pill("PLAN PAKKA!", 56, GRN, WHITE), W / 2, 330, eob((k - 2.4) / 0.3), rot=3)

def sc_dummy(img, t, lt):
    img.alpha_composite(bg_room("day")); fan(img, 540, 200, t)
    ls = L("dummy"); lt_ = ls[1]["start"] if len(ls) > 1 else 1e9
    ln = ls[0]; tn = word_t(ln, "naqli", ln["start"] + 2.4)
    d = ImageDraw.Draw(img); d.rectangle([140, 1180, 940, 1230], fill=(120, 80, 50), outline=INK, width=5)
    draw_char(img, "H", 760, 900, t, "shock" if t > tn - 0.2 else "n", 0.95, arms=(-15, -70))
    draw_char(img, "L", 280, 940, t, "sad" if t >= lt_ else "n", 0.9, arms=(-20, 20) if t < lt_ else (-150, -30))
    opened = lt > 0.8
    paste_c(img, box_img(opened), W / 2, 1100, 0.85)
    if opened:
        for j in range(4):
            q = eo((lt - 0.8 - j * 0.15) / 0.5)
            paste_c(img, phone_img(True), W / 2 + (j - 1.5) * 85 * q, 1060 - 110 * q + 25 * abs(j - 1.5), 0.62, rot=(j - 1.5) * 22 * q)
    if t > tn - 0.2:
        k = t - tn + 0.2
        paste_c(img, glow_text("NAQLI!", "Anton-Regular.ttf", 150, WHITE, (230, 60, 70)), W / 2, 440, eob(k / 0.3), rot=-6)
        paste_c(img, pill("PLASTIC KE KHILONE!", 50, RED, WHITE), W / 2, 590, eob((k - 0.6) / 0.3))
    if t >= lt_ + 0.2: paste_c(img, emoji("😅", 110), 150, 700, eob((t - lt_ - 0.2) / 0.3))

def sc_rooftop(img, t, lt):
    img.alpha_composite(skyline("golden")); kites(img, t)
    ln = L("rooftop")[0]; th = word_t(ln, "phir", ln["start"] + 1.4)
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, 1300], fill=(170, 120, 90), outline=INK, width=5); d.rectangle([0, 1300, W, 1420], fill=(120, 85, 70))
    angry = t < th
    sh = abs(math.sin(t * 9)) * 18 if not angry else 0
    draw_char(img, "H", 720, 980 - sh, t, "det" if angry else "happy", 1.0, arms=(-20, 20) if angry else (-60, 140), laugh=not angry)
    draw_char(img, "L", 330, 980 - sh * 0.8, t, "sad" if angry else "happy", 1.0, arms=(-15, 15) if angry else (-140, 60), laugh=not angry)
    if angry: paste_c(img, emoji("😤", 120), 720, 640, eob((lt - 0.2) / 0.3))
    else:
        k = t - th
        paste_c(img, emoji("😂", 130), 520, 560, eob(k / 0.3) * (1 + 0.08 * math.sin(t * 10)))
        paste_c(img, glow_text("HAHAHA!", "Anton-Regular.ttf", 120, WHITE, (255, 140, 40)), W / 2, 380, eob((k - 0.3) / 0.3), rot=-4)
        q = (k * 0.9) % 1.6   # a dummy phone flips in the air
        paste_c(img, phone_img(True), 540 + q * 80, 860 - 380 * math.sin(min(q, 1) * math.pi), 0.7, rot=q * 400)

# ======================= DAY 4+: STREET AT DAWN, CYCLE, TUITION ROOM, PHONE CALL (reusable)
def LB(scene): return [l for l in LINES if l["scene"] == scene and l.get("mode") == "beat"]
def LV(scene): return [l for l in LINES if l["scene"] == scene and l.get("mode") != "beat"]

@lru_cache(None)
def bg_street(mode="dawn"):
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    top, bot = {"dawn": ((90, 70, 140), (255, 170, 120)), "day": ((120, 190, 240), (230, 240, 250)), "night": ((10, 14, 35), (45, 45, 85))}[mode]
    for y in range(0, 1000 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc(top, bot, y / (1000 * s)))
    if mode == "night":
        d.ellipse([780 * s, 200 * s, 880 * s, 300 * s], fill=(250, 245, 210))
        rs = np.random.default_rng(5)
        for _ in range(40):
            x_, y_ = rs.uniform(0, W), rs.uniform(60, 600); d.ellipse([x_ * s, y_ * s, (x_ + 4) * s, (y_ + 4) * s], fill=(230, 230, 255))
    else: d.ellipse([700 * s, 640 * s, 900 * s, 840 * s], fill=(255, 220, 140))
    r = np.random.default_rng(21); x = -20
    while x < W:   # row of mohalla houses with doors
        w = r.uniform(200, 260); h = r.uniform(420, 560); col = mixc((210, 160, 120), (150, 130, 170), r.random())
        if mode == "night": col = mixc(col, (20, 20, 50), 0.55)
        d.rectangle([x * s, (1180 - h) * s, (x + w) * s, 1180 * s], fill=col, outline=INK, width=5 * s)
        d.rectangle([x * s, (1180 - h) * s, (x + w) * s, (1180 - h + 26) * s], fill=mixc(col, (0, 0, 0), 0.25), outline=INK, width=4 * s)
        dx = x + w / 2 - 45; d.rounded_rectangle([dx * s, 1020 * s, (dx + 90) * s, 1180 * s], radius=10 * s, fill=(110, 70, 50), outline=INK, width=4 * s)
        lit = r.random() < 0.5
        d.rectangle([(x + 24) * s, (1180 - h + 70) * s, (x + 84) * s, (1180 - h + 140) * s], fill=(255, 220, 150) if lit and mode != "night" else ((60, 70, 100) if mode != "night" else (40, 45, 70)), outline=INK, width=3 * s)
        x += w
    for k in range(2): d.line([(0, (360 + k * 40) * s), (W * s, (420 + k * 30) * s)], fill=INK, width=3 * s)
    d.rectangle([0, 1180 * s, W * s, H * s], fill=(120, 110, 115) if mode != "night" else (60, 58, 75))
    for x in range(-40, W, 160): d.rectangle([x * s, 1320 * s, (x + 90) * s, 1334 * s], fill=(230, 225, 210))
    return ssf(im)

@lru_cache(None)
def cycle_img(broken=False):
    s = SS; im = Image.new("RGBA", (460 * s, 300 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for cx in (100, 360):
        d.ellipse([(cx - 90) * s, 110 * s, (cx + 90) * s, 290 * s], outline=INK, width=12 * s)
        d.ellipse([(cx - 12) * s, 188 * s, (cx + 12) * s, 212 * s], fill=INK)
        for a in range(0, 180, 30):
            ra = math.radians(a); d.line([((cx - 80 * math.cos(ra)) * s, (200 - 80 * math.sin(ra)) * s), ((cx + 80 * math.cos(ra)) * s, (200 + 80 * math.sin(ra)) * s)], fill=(90, 90, 100), width=2 * s)
    fr = (40, 110, 200)
    for a_, b_ in [((100, 200), (220, 200)), ((220, 200), (300, 90)), ((300, 90), (170, 90)), ((170, 90), (100, 200)), ((170, 90), (220, 200)), ((300, 90), (360, 200)), ((300, 90), (310, 50))]:
        d.line([(a_[0] * s, a_[1] * s), (b_[0] * s, b_[1] * s)], fill=fr, width=12 * s)
    d.line([(280 * s, 50 * s), (340 * s, 40 * s)], fill=INK, width=10 * s)
    d.rounded_rectangle([140 * s, 70 * s, 210 * s, 88 * s], radius=8 * s, fill=INK)
    d.ellipse([200 * s, 180 * s, 240 * s, 220 * s], outline=INK, width=6 * s)
    if broken:
        d.line([(100 * s, 230 * s), (40 * s, 290 * s)], fill=(150, 150, 160), width=5 * s); d.line([(240 * s, 220 * s), (300 * s, 296 * s)], fill=(150, 150, 160), width=5 * s)
    else:
        d.line([(100 * s, 190 * s), (220 * s, 182 * s)], fill=(150, 150, 160), width=5 * s); d.line([(100 * s, 210 * s), (220 * s, 218 * s)], fill=(150, 150, 160), width=5 * s)
    d.rectangle([20 * s, 70 * s, 110 * s, 110 * s], fill=(250, 245, 235), outline=INK, width=4 * s)   # paper bundle on the carrier
    return ssf(im)

@lru_cache(None)
def paper_roll():
    im = Image.new("RGBA", (110, 50), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([2, 4, 108, 46], radius=20, fill=(245, 242, 230), outline=INK, width=4)
    for k in range(3): d.line([(24 + k * 26, 12), (24 + k * 26, 38)], fill=(150, 150, 160), width=3)
    return im

@lru_cache(None)
def alarm_img():
    im = Image.new("RGBA", (260, 280), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for x in (40, 220): d.ellipse([x - 38, 10, x + 38, 80], fill=(230, 60, 70), outline=INK, width=5)
    d.ellipse([20, 40, 240, 260], fill=(230, 60, 70), outline=INK, width=7)
    d.ellipse([45, 65, 215, 235], fill=(252, 250, 240), outline=INK, width=5)
    d.text((130, 150), "5:00", font=fnt("Anton-Regular.ttf", 64), fill=INK, anchor="mm")
    return im

def bubble(lines_, size=44, col=INK, tail="left"):
    ts = [text_img(x, "Poppins-Black.ttf", size, c) for x, c in lines_]
    w = max(t_.width for t_ in ts) + 70; h = sum(t_.height for t_ in ts) + 60
    im = Image.new("RGBA", (w + 20, h + 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    tx = 60 if tail == "left" else w - 60
    d.polygon([(tx - 25, h - 10), (tx + 25, h - 10), (tx + (-40 if tail == "left" else 40), h + 60)], fill=WHITE, outline=INK)
    d.rounded_rectangle([0, 0, w, h], radius=40, fill=WHITE, outline=INK, width=6)
    d.polygon([(tx - 22, h - 12), (tx + 22, h - 12), (tx + (-34 if tail == "left" else 34), h + 46)], fill=WHITE)
    y = 30
    for t_ in ts: im.alpha_composite(t_, ((w - t_.width) // 2, y)); y += t_.height
    return im

def hold_paper(img, x, y, sc):
    for k in range(3): paste_c(img, paper_roll(), x + 140 * sc, y + 160 * sc + k * 26 * sc, sc * 0.9, rot=-10)
def hold_copy(img, x, y, sc):
    c = Image.new("RGBA", (220, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 219, 159], fill=(250, 250, 245), outline=INK, width=5)
    d.text((110, 80), "10/10", font=fnt("Anton-Regular.ttf", 76), fill=GRN, anchor="mm")
    paste_c(img, c, x + 20 * sc, y - 330 * sc, sc, rot=-6)

def zzz(img, x, y, t, n=3):
    for k in range(n):
        q = (t * 0.6 + k / n) % 1
        paste_c(img, text_img("Z", "Anton-Regular.ttf", int(50 + 40 * q), (200, 220, 255), 5, INK), x + q * 90 + math.sin(t * 3 + k) * 10, y - q * 200, 1.0, alpha=1 - q)


def tuition_room(img, t, board=True):
    img.alpha_composite(bg_room("night"))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([180, 560, 900, 1280], fill=(255, 200, 110, 120))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(90)))
    d = ImageDraw.Draw(img)
    if not board: return
    d.rectangle([120, 300, 560, 560], fill=(40, 70, 60), outline=(150, 100, 60), width=12)   # small blackboard
    d.text((340, 400), "7 x 8 = ?", font=fnt("Anton-Regular.ttf", 76), fill=(240, 240, 230), anchor="mm")
    d.text((340, 490), "Ali • Class 5", font=fnt("Poppins-Black.ttf", 30), fill=(200, 210, 200), anchor="mm")
def tuition_table(img):
    d = ImageDraw.Draw(img); d.rectangle([60, 1170, W - 60, 1215], fill=(150, 100, 60), outline=INK, width=5); d.rectangle([100, 1215, W - 100, 1420], fill=(120, 80, 50), outline=INK, width=5)
    d.rectangle([380, 1140, 560, 1172], fill=(250, 250, 245), outline=INK, width=3); d.rectangle([600, 1150, 700, 1170], fill=(230, 60, 70), outline=INK, width=3)
def mom_door(img, t, k):
    if k <= 0: return
    d = ImageDraw.Draw(img); x0 = 760
    d.rectangle([x0, 300, x0 + 300, 1170], fill=(255, 230, 170), outline=INK, width=8)
    ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov); cx = x0 + 150; a = int(235 * min(1, k))
    o.ellipse([cx - 120, 380, cx + 120, 640], fill=(40, 30, 50, a)); o.rounded_rectangle([cx - 130, 560, cx + 130, 1170], radius=110, fill=(40, 30, 50, a))
    o.ellipse([cx - 50, 470, cx - 20, 500], fill=(255, 255, 255, a)); o.ellipse([cx + 20, 470, cx + 50, 500], fill=(255, 255, 255, a))
    o.line([(cx - 60, 450), (cx - 15, 465)], fill=(255, 255, 255, a), width=8); o.line([(cx + 60, 450), (cx + 15, 465)], fill=(255, 255, 255, a), width=8)
    img.alpha_composite(ov)

def sc_hook_tuition(img, t, lt):
    tuition_room(img, t, board=False)
    draw_char(img, "K", 280, 930, t, "shock", 0.8, arms=(-15, -80))
    draw_char(img, "H", 700, 900 + 10 * math.sin(t * 1.5), t, "sleep", 1.05, arms=(-20, 20))
    tuition_table(img); zzz(img, 800, 700, t)
    paste_c(img, glow_text("TEEN NAUKRIYAN…", "Anton-Regular.ttf", 112, WHITE, (90, 160, 255)), W / 2, 230, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("TEESRI PE SO GAYA?!", "Anton-Regular.ttf", 96, YEL, (255, 120, 40)), W / 2, 360, eob((lt - 2.0) / 0.35))

def sc_alarm(img, t, lt):
    img.alpha_composite(bg_room("night")); charpai(img)
    b = LB("alarm")[0]; slap = b["start"] + 1.6
    awake = t > slap
    draw_char(img, "H", 330, 860, t, "shock" if awake else "sleep", 0.95, arms=(-15, -110 if abs(t - slap) < 0.35 else 15))
    shake = 0 if awake else math.sin(t * 70) * 14
    paste_c(img, alarm_img(), 760 + shake, 1060, 1.0, rot=shake * 0.6)
    if not awake:
        paste_c(img, pill("TRRRING!", 60, RED, WHITE), 760, 830, eob((lt - 0.1) / 0.25), rot=-8)
        zzz(img, 420, 650, t)
    else:
        k = t - slap; paste_c(img, emoji("😵", 100), 560, 560, eob(k / 0.3))
    v = LV("alarm")[0]
    if t > v["start"] + 1.4:
        paste_c(img, pill("JOB 1: AKHBAAR • 5 AM", 54, YEL), W / 2, 330, eob((t - v["start"] - 1.4) / 0.3), rot=-4)

def paper_count(lt_t0, t, a, b, dur):
    return int(lerp(a, b, eio((t - lt_t0) / dur)))

def sc_paper(img, t, lt):
    img.alpha_composite(bg_street("dawn"))
    span = next(x for x in SCENES if x["scene"] == "paper"); dur = span["vend"] - span["vstart"]
    cx = 300 + 140 * math.sin(lt * 0.9); bob = abs(math.sin(t * 10)) * 6
    paste_c(img, cycle_img(), cx, 1250 - bob, 1.0)
    draw_char(img, "H", cx + 20, 920 - bob, t, "det" if lt < dur * 0.6 else "happy", 0.8, arms=(-70, -150 if (lt % 1.1) < 0.3 else -40))
    for k in range(int(lt / 1.1) + 1):   # thrown papers fly to doors
        q = (lt - k * 1.1) / 0.8
        if 0 < q < 1.6:
            qq = min(q, 1); tx = 700 + (k % 3) * 120
            paste_c(img, paper_roll(), lerp(cx + 120, tx, qq), lerp(880, 1120, qq) - 260 * math.sin(qq * math.pi), 0.9, rot=q * 600 if q < 1 else 0)
    n = paper_count(span["vstart"], t, 1, 60, dur)
    paste_c(img, pill(f"AKHBAAR: {n}/100", 50, WHITE, INK), W / 2, 300, eob(lt / 0.3))

def sc_chain(img, t, lt):
    img.alpha_composite(bg_street("day"))
    b0, b1 = LB("chain"); v = LV("chain")[0]; snap = b0["start"] + 0.5
    if t < b1["start"]:
        sh = math.sin(t * 60) * 10 * max(0, 1 - (t - snap) / 0.5) if t > snap else 0
        paste_c(img, cycle_img(t > snap), 420 + sh, 1250, 1.0, rot=4 if t > snap else 0)
        draw_char(img, "H", 440 + sh, 920, t, "shock" if t < v["start"] else "sad", 0.8, arms=(-60, -60))
        if t > snap:
            k = t - snap
            paste_c(img, glow_text("CHAIN TOOTI!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 360, eob(k / 0.3), rot=-5)
            for j in range(6):   # papers spill
                r = np.random.default_rng(j + 70); vx = r.uniform(-300, 300); vy = r.uniform(-500, -200)
                paste_c(img, paper_roll(), 360 + vx * min(k, 1.2), min(1340, 1150 + vy * min(k, 1.2) + 700 * min(k, 1.2) ** 2), 0.8, rot=j * 50 + k * 200)
        if t > v["start"]:
            paste_c(img, pill("BAAKI 40 GHAR… PAIDAL", 52, YEL), W / 2, 520, eob((t - v["start"] - 1.2) / 0.3), rot=3)
        paste_c(img, pill("AKHBAAR: 60/100", 50, WHITE, INK), W / 2, 230, 1.0)
    else:   # running on foot, dog chasing
        k = t - b1["start"]; q = k / (b1["end"] - b1["start"])
        hx = lerp(-80, 1180, eio(q * 1.05)); jmp = abs(math.sin(t * 13)) * 30
        draw_char(img, "H", hx, 950 - jmp, t, "shock", 0.8, arms=(-150, 150), hold=hold_paper)
        dx = hx - 360; paste_c(img, emoji("🐕", 170), dx, 1250 - abs(math.sin(t * 14)) * 30)
        if (k % 0.45) < 0.3: paste_c(img, pill("BHOW!", 46, WHITE, INK), dx - 40, 1070, 1.0, rot=-10)
        n = int(lerp(60, 100, eio(q * 1.2)))
        paste_c(img, pill(f"AKHBAAR: {n}/100", 50, GRN if n >= 100 else WHITE, WHITE if n >= 100 else INK), W / 2, 230, 1.0)
        if q > 0.6: paste_c(img, pill("+Rs 150", 62, GRN, WHITE), W / 2, 400, eob((q - 0.6) / 0.12), rot=-4)

def sc_late(img, t, lt):
    img.alpha_composite(bg_dhaba("day"))
    b0, b1 = LB("late"); v = LV("late")[0]
    paste_c(img, kettle_img(), 820, 830, 0.8); steam(img, 760, 760, t)
    if t < b1["start"]:
        clock(img, 170, 300, 9 + 40 / 60); paste_c(img, pill("9:40 AM", 40, RED, WHITE), 170, 430, 1.0)
        hx = lerp(-100, 420, eo((t - b0["start"]) / 1.0))
        draw_char(img, "H", hx, 960, t, "shock" if t < v["start"] + 2 else "sad", 1.0, arms=(-120, 120) if t < b0["end"] else (-15, 15))
        if t > b0["start"] + 1.2:
            paste_c(img, pill("DER SE AAYE?!", 56, RED, WHITE), 640, 640, eob((t - b0["start"] - 1.2) / 0.25), rot=6)
        wt = word_t(v, "kat", None)
        if wt and t > wt - 0.2:
            paste_c(img, glow_text("-Rs 100", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 1180, eob((t - wt + 0.2) / 0.3), rot=-4)
    else:   # montage: tray, cups, clock to 6 PM, pay
        k = t - b1["start"]; q = k / (b1["end"] - b1["start"])
        hrs = 10 + 8 * eio(min(q / 0.7, 1)); clock(img, 170, 300, hrs)
        paste_c(img, pill(f"{int(hrs) if hrs < 13 else int(hrs) - 12}:00 {'AM' if hrs < 12 else 'PM'}", 40, YEL), 170, 430, 1.0)
        hx = 380 + math.sin(t * 4) * 170
        draw_char(img, "H", hx, 960, t, "det", 1.0, arms=(-10, -60), hold=hold_tray)
        for j, (txt, col) in enumerate([("CHAI x 80", YEL), ("BARTAN x 200", WHITE)]):
            if q > 0.1 + j * 0.25 and q < 0.75: paste_c(img, pill(txt, 50, col), 760, 560 + j * 110, eob((q - 0.1 - j * 0.25) / 0.08), rot=(-5, 4)[j])
        if q > 0.72:
            paste_c(img, notes_img(450), W / 2, 620, eob((q - 0.72) / 0.1), rot=-4)
            paste_c(img, pill("450 - 100 = +Rs 350", 54, GRN, WHITE), W / 2, 800, eob((q - 0.8) / 0.1), rot=3)

def sc_tuition(img, t, lt):
    tuition_room(img, t)
    v = LV("tuition")[0]; b = LB("tuition")[0]
    sleepy = 0 if t < b["start"] else (t - b["start"]) / (b["end"] - b["start"])
    nod = 0 if sleepy < 0.3 else max(0, math.sin((t - b["start"]) * 4)) * 40 * sleepy
    draw_char(img, "K", 280, 930, t, "n", 0.8, arms=(-15, -80))
    mood = "det" if sleepy == 0 else ("sad" if (t * 2) % 1.4 > 0.5 or sleepy < 0.3 else "sleep")
    draw_char(img, "H", 700, 900 + nod, t, mood, 1.05, arms=(-120 if sleepy == 0 else -20, 20))
    tuition_table(img)
    if sleepy > 0.2:
        txt = ["7 x 8 =", "7 x 8 = 5…", "7 x 8 = Zzz…"][min(2, int((sleepy - 0.2) / 0.27))]
        paste_c(img, bubble([(txt, INK)], 46, tail="right"), 700, 520, eob((sleepy - 0.2) / 0.1))
    if sleepy > 0.75: zzz(img, 820, 700, t)
    paste_c(img, pill("JOB 3: TUITION • 9 PM", 50, YEL), W / 2, 230, eob((t - v["start"] - 0.4) / 0.3), rot=-3)

def sc_asleep(img, t, lt):
    tuition_room(img, t)
    b0, b1 = LB("asleep"); v = LV("asleep")[0]
    wt = word_t(v, "khuli", v["start"] + 0.8)
    awake = t > wt
    mom_door(img, t, (t - v["start"] - 0.2) / 0.6 if t > v["start"] else 0)
    draw_char(img, "K", 280, 930, t, "shock" if t > v["start"] else "happy", 0.8, arms=(-60, -140) if t < v["start"] else (-15, 15))
    draw_char(img, "H", 560, 920, t, "shock" if awake else "sleep", 1.0, arms=(-20, 20))
    tuition_table(img)
    if not awake:
        zzz(img, 650, 720, t)
        if t > b0["start"] + 0.6: paste_c(img, bubble([("SIR…?", INK), ("AAP SO GAYE!", RED)], 44), 300, 470, eob((t - b0["start"] - 0.6) / 0.25))
    else:
        k = t - wt
        paste_c(img, emoji("😱", 120), 420, 560, eob(k / 0.25))
        if t > v["start"] + 1.6: paste_c(img, bubble([("YEH KYA", INK), ("HO RAHA HAI?!", RED)], 46, tail="right"), 720, 340, eob((t - v["start"] - 1.6) / 0.25))
        if t > b1["start"]:
            for j in range(3):
                q = ((t - b1["start"]) * 1.2 + j / 3) % 1
                paste_c(img, emoji("💦", 46), 470 + j * 40, 700 + q * 100, 1.0, alpha=1 - q)
            paste_c(img, pill("NAUKRI GAYI?!", 56, RED, WHITE), W / 2, 1100, eob((t - b1["start"]) / 0.25), rot=-4)

def sc_wake(img, t, lt):
    tuition_room(img, t)
    v = LV("wake")[0]; b = LB("wake")[0]
    mom_door(img, t, 1.0)
    draw_char(img, "K", 280, 920, t, "happy", 0.8, arms=(-15, -170), hold=hold_copy)
    draw_char(img, "H", 560, 920, t, "sad" if t < b["start"] else "happy", 1.0, arms=(-20, 20))
    tuition_table(img)
    if t > v["start"] + 0.8: paste_c(img, emoji("😉", 100), 130, 800, eob((t - v["start"] - 0.8) / 0.3))
    if t > b["start"] + 0.2:
        k = t - b["start"] - 0.2
        paste_c(img, bubble([("SHABASH!", GRN), ("KAL BHI AANA.", INK)], 46, tail="right"), 720, 340, eob(k / 0.25))
    if t > b["start"] + 1.2:
        k = t - b["start"] - 1.2; q = eio(k / 0.8)
        paste_c(img, notes_img(300, 200), lerp(900, 600, q), lerp(700, 640, q) - 120 * math.sin(q * math.pi), 0.85, rot=(1 - q) * 25)
        if k > 0.8: paste_c(img, pill("+Rs 300", 62, GRN, WHITE), 600, 520, eob((k - 0.8) / 0.25), rot=-4)

def sc_end_call(img, t, lt):
    img.alpha_composite(bg_room("night"))
    v = LV("end_call")[0]; b = LB("end_call"); dead = word_t(v, "percent", v["end"] - 0.5) + 0.3
    draw_char(img, "H", 290, 1000, t, "shock" if t > b[0]["start"] + 0.6 else "n", 0.95, arms=(-20, -120))
    sh = math.sin(t * 50) * 8 if (t < dead and ((t - b[0]["start"]) % 0.8) < 0.45) else 0
    ph = Image.new("RGBA", (420, 700), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, 419, 699], radius=50, fill=(25, 25, 30), outline=INK, width=6)
    if t < dead:
        d.rounded_rectangle([18, 18, 401, 681], radius=36, fill=(30, 40, 70))
        d.text((210, 130), "UNKNOWN", font=fnt("Poppins-Black.ttf", 40), fill=WHITE, anchor="mm")
        d.text((210, 180), "NUMBER", font=fnt("Poppins-Black.ttf", 40), fill=WHITE, anchor="mm")
        d.text((210, 250), "+92 3XX XXXXXXX", font=fnt("Poppins-Black.ttf", 26), fill=(170, 180, 210), anchor="mm")
        d.text((210, 330), "\"Delivery job?…\"", font=fnt("Poppins-Black.ttf", 30), fill=YEL, anchor="mm")
        d.ellipse([60, 520, 160, 620], fill=GRN); d.ellipse([260, 520, 360, 620], fill=RED)
        if (t * 2.5) % 1 < 0.6 or t > v["start"]:
            d.rounded_rectangle([300, 40, 380, 76], radius=8, outline=RED, width=4); d.rectangle([306, 46, 312, 70], fill=RED)
            d.text((290, 58), "1%", font=fnt("Poppins-Black.ttf", 30), fill=RED, anchor="rm")
    else:
        d.rounded_rectangle([18, 18, 401, 681], radius=36, fill=(5, 5, 8))
    paste_c(img, ph, 720 + sh, 800, eob((lt - 0.1) / 0.3) * 0.85, rot=-6 + sh * 0.5)
    if t > dead:
        k = t - dead
        paste_c(img, emoji("📵", 120), 720, 800, eob(k / 0.3))
        paste_c(img, glow_text("PHONE MAR GAYA?!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 280, eob((k - 0.2) / 0.3), rot=-3)
        paste_c(img, pill(f"DAY {META['day'] + 1} KAL • FOLLOW +", 50, RED, WHITE), W / 2, 1240, eob((k - 0.9) / 0.35) * (1 + 0.04 * math.sin(t * 8)))

# ======================= DAY 5+: DEAD PHONE, LOADSHEDDING, NIGHT STREET, MOBILE SHOP, CHACHA (reusable)
def phone_big(state, t=0.0, batt=None):
    """Big phone screen card. state: dead | charging | calling | nobal | offer | fare"""
    ph = Image.new("RGBA", (440, 760), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, 439, 759], radius=52, fill=(25, 25, 30), outline=INK, width=7)
    scr = {"dead": (5, 5, 8), "charging": (5, 5, 8), "calling": (30, 40, 70), "nobal": (40, 20, 30), "offer": (245, 248, 240), "fare": (245, 248, 240)}[state]
    d.rounded_rectangle([18, 18, 421, 741], radius=38, fill=scr)
    f = lambda n: fnt("Poppins-Black.ttf", n)
    if state == "charging":
        b = batt if batt is not None else 0
        d.rounded_rectangle([120, 300, 320, 420], radius=14, outline=WHITE, width=8); d.rectangle([320, 335, 340, 385], fill=WHITE)
        if b > 0: d.rectangle([132, 312, 132 + int(176 * b / 100), 408], fill=GRN if b > 10 else RED)
        d.text((220, 480), f"{int(b)}%", font=f(64), fill=WHITE, anchor="mm")
        d.polygon([(230, 250), (190, 330), (222, 330), (205, 400), (255, 310), (222, 310)], fill=YEL)
    elif state == "calling":
        d.text((220, 150), "CALLING…", font=f(44), fill=WHITE, anchor="mm")
        d.text((220, 220), "+92 3XX XXXXXXX", font=f(28), fill=(170, 180, 210), anchor="mm")
        for k in range(3):
            q = (t * 1.2 + k / 3) % 1; rr = 60 + q * 90
            d.ellipse([220 - rr, 430 - rr, 220 + rr, 430 + rr], outline=(90, 160, 255, int(255 * (1 - q))), width=6)
        d.ellipse([170, 600, 270, 700], fill=RED)
    elif state == "nobal":
        d.text((220, 200), "BALANCE", font=f(56), fill=WHITE, anchor="mm")
        d.text((220, 300), "Rs 0.00", font=fnt("Anton-Regular.ttf", 110), fill=RED, anchor="mm")
        for k, ln in enumerate(["Call nahi ho", "sakti. Recharge", "karein."]): d.text((220, 450 + k * 50), ln, font=f(34), fill=(230, 200, 210), anchor="mm")
    elif state == "offer":
        d.rectangle([18, 18, 421, 120], fill=(40, 190, 110)); d.text((220, 70), "JOB OFFER", font=f(46), fill=WHITE, anchor="mm")
        rows = [("DELIVERY RIDER", INK, 38), ("Rs 25,000 / MAHINA", (40, 140, 80), 34), ("KARACHI", RED, 64), ("PARSON • 9 AM", INK, 38)]
        for k, (txt, c, n) in enumerate(rows): d.text((220, 210 + k * 120), txt, font=f(n) if n < 60 else fnt("Anton-Regular.ttf", n), fill=c, anchor="mm")
    elif state == "fare":
        d.rectangle([18, 18, 421, 120], fill=(60, 110, 200)); d.text((220, 70), "BUS TICKET", font=f(46), fill=WHITE, anchor="mm")
        d.text((220, 220), "LAHORE", font=fnt("Anton-Regular.ttf", 70), fill=INK, anchor="mm")
        d.polygon([(195, 280), (245, 280), (245, 300), (265, 300), (220, 335), (175, 300), (195, 300)], fill=(120, 120, 130))
        d.text((220, 380), "KARACHI", font=fnt("Anton-Regular.ttf", 70), fill=INK, anchor="mm")
        d.text((220, 520), "Rs 1,500", font=fnt("Anton-Regular.ttf", 100), fill=RED, anchor="mm")
        d.text((220, 630), "18 GHANTE", font=f(36), fill=(120, 120, 130), anchor="mm")
    return ph

def hold_dead(img, x, y, sc): paste_c(img, phone_img(False), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)
def candle(img, x, y, t):
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).ellipse([x - 380, y - 420, x + 380, y + 340], fill=(255, 170, 70, 90 + int(15 * math.sin(t * 13))))
    img.alpha_composite(gl.filter(ImageFilter.GaussianBlur(70)))
    d = ImageDraw.Draw(img); d.rectangle([x - 22, y - 60, x + 22, y + 60], fill=(250, 245, 230), outline=INK, width=4)
    fl = 1 + 0.15 * math.sin(t * 17)
    d.ellipse([x - 13, y - 60 - 50 * fl, x + 13, y - 62], fill=(255, 200, 60), outline=(255, 140, 40), width=3)
def socket(img, x, y):
    d = ImageDraw.Draw(img); d.rounded_rectangle([x - 60, y - 70, x + 60, y + 70], radius=10, fill=(240, 238, 230), outline=INK, width=5)
    for dx in (-20, 20): d.ellipse([x + dx - 8, y - 18, x + dx + 8, y - 2], fill=INK)
def generator(img, x, y, t):
    sh = math.sin(t * 50) * 3; d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - 110 + sh, y - 90, x + 110 + sh, y + 90], radius=16, fill=(220, 70, 60), outline=INK, width=6)
    d.rectangle([x - 70 + sh, y - 50, x + 70 + sh, y + 10], fill=(60, 60, 70), outline=INK, width=4)
    for k in range(4):
        q = (t * 0.7 + k / 4) % 1
        paste_c(img, emoji("💨", 50), x + 120 + q * 60, y - 100 - q * 160, 0.6 + q, alpha=1 - q)
def shop_front(img, t):
    d = ImageDraw.Draw(img)
    d.rectangle([90, 420, 990, 1180], fill=(50, 45, 70), outline=INK, width=8)
    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(gl).rectangle([130, 560, 950, 1170], fill=(255, 230, 150, 255)); img.alpha_composite(gl)
    d = ImageDraw.Draw(img)
    d.rectangle([110, 430, 970, 560], fill=(40, 190, 110), outline=INK, width=6)
    d.text((540, 470), "MOBILE POINT", font=fnt("Anton-Regular.ttf", 66), fill=WHITE, anchor="mm")
    d.text((540, 530), "CHARGING • RECHARGE • REPAIR", font=fnt("Poppins-Black.ttf", 28), fill=INK, anchor="mm")
    for k in range(6):   # phones on charge on a shelf
        x = 200 + k * 130; d.rounded_rectangle([x, 640, x + 70, 770], radius=10, fill=(30, 30, 40), outline=INK, width=4)
        d.rectangle([x + 22, 690, x + 48, 720], fill=GRN if (t * 2 + k) % 2 > 0.6 else (90, 200, 120))
        d.line([(x + 35, 770), (x + 35, 820)], fill=INK, width=4)
    d.rectangle([110, 960, 970, 1000], fill=(150, 100, 60), outline=INK, width=5)
    for k in range(5):
        r = np.random.default_rng(k); q = (t * 0.5 + k / 5) % 1
        d.ellipse([140 + k * 180, 420 - 6, 152 + k * 180, 432 - 6], fill=(255, 220, 90) if (t * 3 + k) % 2 > 1 else (255, 150, 60))

def sc_hook_dead(img, t, lt):
    img.alpha_composite(bg_room("night"))
    paste_c(img, phone_big("calling" if lt < 1.6 else "dead", t), 760, 760, eob(lt / 0.3) * 0.75, rot=-6 + (math.sin(t * 50) * 3 if lt < 1.6 else 0))
    draw_char(img, "H", 330, 960, t, "shock", 1.05, arms=(-20, -110))
    if lt > 1.6:
        paste_c(img, emoji("📵", 140), 760, 760, eob((lt - 1.6) / 0.3))
    paste_c(img, glow_text("NAUKRI KI CALL…", "Anton-Regular.ttf", 112, WHITE, (90, 160, 255)), W / 2, 230, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("PHONE MAR GAYA!", "Anton-Regular.ttf", 112, YEL, (230, 60, 70)), W / 2, 360, eob((lt - 1.7) / 0.35), rot=-3)

def sc_bijli(img, t, lt):
    b0, b1 = LB("bijli"); v = LV("bijli")[0]
    off = word_t(v, "bijli", v["start"] + 1.2)
    img.alpha_composite(bg_room("night"))
    if t < off:
        bulb_glow(img, 90)
        socket(img, 840, 900); d = ImageDraw.Draw(img); d.line([(840, 900), (760, 1050)], fill=INK, width=6)
        batt = 1 + 2 * eio((t - b0["start"]) / 2.5)
        paste_c(img, phone_big("charging", t, batt), 700, 1120, 0.42, rot=-4)
        draw_char(img, "H", 330, 930, t, "happy" if t > b0["start"] + 0.8 else "n", 1.0, arms=(-20, -60))
        if t > b0["start"] + 0.6: paste_c(img, pill("CHARGING…", 54, GRN, WHITE), W / 2, 360, eob((t - b0["start"] - 0.6) / 0.3), rot=-3)
    else:
        k = t - off
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 10, 225)))
        if k < 0.25: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(160 * (1 - k / 0.25)))))
        if k > 0.9: candle(img, 760, 1100, t)
        draw_char(img, "H", 330, 930, t, "shock" if t < b1["start"] else "sad", 1.0, arms=(-20, 20))
        ov = Image.new("RGBA", (W, H), (0, 0, 15, 60 if k > 0.9 else 150)); img.alpha_composite(ov)
        paste_c(img, glow_text("BIJLI GAYI!", "Anton-Regular.ttf", 130, WHITE, (90, 120, 255)), W / 2, 330, eob(k / 0.3), rot=-4)
        if t > b1["start"] + 0.2:
            paste_c(img, pill("LOADSHEDDING: 3 GHANTE", 50, YEL), W / 2, 520, eob((t - b1["start"] - 0.2) / 0.3), rot=3)
        if t > b1["start"] + 1.2:
            paste_c(img, pill("PHONE: 0%", 50, RED, WHITE), W / 2, 640, eob((t - b1["start"] - 1.2) / 0.3))

def sc_run(img, t, lt):
    img.alpha_composite(bg_street("night"))
    span = next(x for x in SCENES if x["scene"] == "run"); q = lt / (span["vend"] - span["vstart"])
    hx = lerp(-60, 1140, q); jmp = abs(math.sin(t * 13)) * 30
    draw_char(img, "H", hx, 960 - jmp, t, "det", 0.8, arms=(-150, 150))
    for k in range(3): paste_c(img, emoji("💨", 50), hx - 170 - k * 50, 1300 - k * 10, 0.8, alpha=0.7 - k * 0.2)
    paste_c(img, pill("CHALO, BILAL KE GHAR!", 54, YEL), W / 2, 330, eob(lt / 0.3), rot=-3)
    paste_c(img, pill("RAAT 10 BAJE", 40, WHITE, INK), W / 2, 450, eob((lt - 0.4) / 0.3))

def sc_bilal_door(img, t, lt):
    img.alpha_composite(bg_street("night"))
    d = ImageDraw.Draw(img); d.rectangle([150, 620, 520, 1190], fill=(255, 225, 150), outline=INK, width=8)
    v = LV("bilal_door")[0]; b = LB("bilal_door")[0]
    draw_char(img, "L", 335, 940, t, "happy", 0.95, arms=(-20, 140) if t < v["end"] else (-20, 20), laugh=t < v["start"] + 0.6 and t > v["start"])
    face = t > word_t(v, "bech", v["end"] - 0.6)
    draw_char(img, "H", 770, 950, t, "sad" if face else "n", 1.0, arms=(-20, -165) if face else (-20, 20))
    if t > v["start"] + 0.3: paste_c(img, emoji("🔌", 90), 470, 560, eob((t - v["start"] - 0.3) / 0.3), rot=10)
    if face: paste_c(img, emoji("🤦", 130), 900, 620, eob((t - word_t(v, "bech", v["end"] - 0.6)) / 0.3))
    if t > b["start"] + 0.1:
        k = t - b["start"] - 0.1
        paste_c(img, glow_text("BILAL KI SCHEME #2", "Anton-Regular.ttf", 92, WHITE, (255, 130, 40)), W / 2, 260, eob(k / 0.3), rot=-3)
        paste_c(img, pill("CHARGER BECH DIYA: Rs 80", 48, YEL), W / 2, 400, eob((k - 0.6) / 0.3), rot=3)

def sc_shop(img, t, lt):
    img.alpha_composite(bg_street("night")); shop_front(img, t); generator(img, 880, 1250, t)
    b0, b1 = LB("shop"); v = LV("shop")[0]
    pay = b1["start"]
    draw_char(img, "H", 380, 1000, t, "n" if t < b1["start"] else "det", 0.9, arms=(-20, -90 if abs(t - pay - 0.3) < 0.6 else 20))
    if t < pay: paste_c(img, pill("CHARGING: Rs 50 / GHANTA", 50, RED, WHITE), W / 2, 330, eob((t - b0["start"] - 0.4) / 0.3), rot=-3)
    else:
        k = t - pay; q = min(1, k / (b1["end"] - pay))
        if k < 1.0: paste_c(img, notes_img(50, 180), lerp(500, 700, eo(k / 0.6)), 1100 - 60 * math.sin(min(1, k / 0.6) * math.pi), 0.8, rot=-8)
        clock(img, 180, 330, 22 + q * 1.0)
        paste_c(img, pill(f"{10 + int(q * 59) // 60}:{int(q * 59) % 60:02d} PM", 40, YEL), 180, 460, 1.0)
        paste_c(img, phone_big("charging", t, 15 * eio(q)), 800, 700, 0.42, rot=4)
        paste_c(img, pill("-Rs 50", 58, RED, WHITE), 560, 300, eob(k / 0.3), rot=-4)
        if q > 0.3: zzz(img, 470, 700, t)

def sc_balance(img, t, lt):
    img.alpha_composite(grad((40, 30, 60), (12, 10, 25)))
    v = LV("balance")[0]; b = LB("balance")[0]; nob = word_t(v, "balance", v["end"] - 0.8)
    if t < v["start"] + 0.9: st = "charging"
    elif t < nob: st = "calling"
    else: st = "nobal"
    paste_c(img, phone_big(st, t, 15), W / 2, 760, eob(lt / 0.3) * 1.15 * (1 + 0.03 * eio(lt / 4)), rot=(math.sin(t * 50) * 2 if st == "nobal" and t < nob + 0.4 else 0))
    if st == "charging": paste_c(img, pill("PHONE ON!", 56, GRN, WHITE), W / 2, 230, eob((lt - 0.2) / 0.3))
    if st == "nobal":
        k = t - nob
        paste_c(img, glow_text("BALANCE ZERO!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 280, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("😭", 150), 880, 1250, eob((k - 0.4) / 0.3))
        if t > b["start"] + 0.4: paste_c(img, pill("RECHARGE WALI DUKAAN BAND!", 40, YEL), W / 2, 1300, eob((t - b["start"] - 0.4) / 0.3))

def sc_stranger(img, t, lt):
    img.alpha_composite(bg_street("night")); shop_front(img, t); generator(img, 880, 1250, t)
    b0, b1 = LB("stranger"); v = LV("stranger")[0]
    cx = lerp(1250, 760, eo((t - b0["start"] - 0.1) / 1.2))
    draw_char(img, "H", 330, 1000, t, "sad" if t < v["start"] + 1.2 else "shock" if t < b1["start"] else "happy", 0.9, arms=(-20, 20) if t < b1["start"] + 0.6 else (-20, -110))
    hand = t > v["start"] + 1.0
    draw_char(img, "C", cx, 990, t, "happy" if hand else "n", 0.92, arms=(-15 if not hand else -95, 15))
    if t > b0["start"] + 0.6 and t < v["start"] + 0.4: paste_c(img, pill("TAP TAP", 40, WHITE, INK), cx - 180, 700, 1.0, rot=-8)
    if hand:
        k = t - v["start"] - 1.0; q = eio(k / 1.0)
        paste_c(img, phone_img(True), lerp(cx - 230, 470, q), lerp(1060, 1130, q), 0.8, rot=-10)
        paste_c(img, bubble([("LO BETA,", INK), ("KAR LO CALL.", GRN)], 48, tail="right"), 760, 450, eob((k - 0.2) / 0.3))
    if t > b1["start"] + 0.8: paste_c(img, emoji("🥹", 110), 200, 650, eob((t - b1["start"] - 0.8) / 0.3))

def sc_callback(img, t, lt):
    img.alpha_composite(bg_street("night"))
    v = LV("callback")[0]; b = LB("callback")[0]; kar = word_t(v, "karachi", v["start"] + 1.4)
    happy = t < kar
    jmp = abs(math.sin(t * 9)) * 40 if t < kar and t > v["start"] + 0.2 else 0
    draw_char(img, "H", 300, 1000 - jmp, t, "happy" if happy else "shock", 0.95, arms=(-20, -150) if happy else (-110, -150))
    draw_char(img, "C", 860, 1010, t, "happy", 0.85, arms=(-15, 15))
    paste_c(img, phone_big("offer", t), 600, 680, eob((lt - 0.2) / 0.35) * 0.72, rot=4)
    if happy and t > v["start"] + 0.2: paste_c(img, glow_text("NAUKRI PAKKI!", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 270, eob((t - v["start"] - 0.2) / 0.3), rot=-3)
    if not happy:
        k = t - kar
        paste_c(img, glow_text("PAR… KARACHI?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 270, eob(k / 0.3), rot=-3)
        if t > b["start"] + 0.4: paste_c(img, pill("LAHORE SE KARACHI: 1,200 KM", 46, WHITE, INK), W / 2, 1250, eob((t - b["start"] - 0.4) / 0.3))
        if t > b["start"] + 1.4: paste_c(img, emoji("😳", 110), 140, 640, eob((t - b["start"] - 1.4) / 0.3))

def sc_ticket(img, t, lt):
    img.alpha_composite(bg_room("night"))
    b0, b1 = LB("ticket"); v, va = LV("ticket")
    draw_char(img, "H", 300, 980, t, "sad" if t < va["start"] else "shock", 0.95, arms=(-20, -100))
    paste_c(img, phone_big("fare", t), 700, 700, eob((lt - 0.2) / 0.35) * 0.7, rot=-4)
    jt = word_t(v, "jeb", v["start"] + 1.6)
    if t > jt: 
        paste_c(img, pill("JEB: Rs 950", 56, WHITE, GRN), 300, 400, eob((t - jt) / 0.3), rot=-4)
        paste_c(img, pill("KAMI: Rs 550!", 56, RED, WHITE), 300, 520, eob((t - jt - 0.6) / 0.3), rot=3)
    if t > va["start"] - 0.3:
        k = t - va["start"] + 0.3
        ax = lerp(1300, 860, eo(k / 0.6))
        draw_char(img, "A", ax, 1000, t, "shock", 0.92, arms=(-60, 20))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, glow_text("AMMI NE SUN LIYA!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 290, eob(k / 0.3), rot=-3)
        paste_c(img, pill(f"DAY {META['day'] + 1} KAL • FOLLOW +", 50, RED, WHITE), W / 2, 1290, eob((k - 0.7) / 0.35) * (1 + 0.04 * math.sin(t * 8)))


# ======================= DAY 6+: KABADI, POTLI, BUS, KARACHI BUS STATION, GUARD (reusable)
@lru_cache(None)
def bag_img():
    im = Image.new("RGBA", (300, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc([90, 0, 210, 110], 180, 360, fill=INK, width=12)
    d.rounded_rectangle([10, 50, 290, 195], radius=40, fill=(60, 90, 150), outline=INK, width=7)
    d.line([(30, 110), (270, 110)], fill=(40, 60, 110), width=6); d.rectangle([130, 95, 170, 125], fill=(220, 200, 90), outline=INK, width=3)
    return im
@lru_cache(None)
def potli_img(open_=False):
    im = Image.new("RGBA", (300, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if not open_:
        d.ellipse([20, 70, 280, 250], fill=(220, 80, 90), outline=INK, width=7)
        d.polygon([(110, 80), (150, 10), (190, 80)], fill=(220, 80, 90), outline=INK)
        d.line([(110, 82), (190, 82)], fill=(255, 210, 60), width=10)
        for k in range(6): d.ellipse([50 + k * 38, 140 + (k % 2) * 40, 64 + k * 38, 154 + (k % 2) * 40], fill=(255, 230, 120))
    else:
        d.ellipse([0, 120, 300, 260], fill=(220, 80, 90), outline=INK, width=7)
        for k in range(3): d.ellipse([50 + k * 20, 90 - k * 22, 250 - k * 20, 170 - k * 22], fill=(225, 175, 95), outline=INK, width=5)
        d.rounded_rectangle([190, 20, 290, 80], radius=6, fill=(120, 190, 130), outline=INK, width=4)
        d.text((240, 50), "400", font=fnt("Anton-Regular.ttf", 36), fill=INK, anchor="mm")
    return im
def hold_bag(img, x, y, sc): paste_c(img, bag_img(), x + 170 * sc, y + 240 * sc, sc * 0.8, rot=-4)
def hold_potli(img, x, y, sc): paste_c(img, potli_img(False), x - 150 * sc, y + 230 * sc, sc * 0.6, rot=6)

@lru_cache(None)
def bus_img():
    s = SS; im = Image.new("RGBA", (900 * s, 420 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10 * s, 20 * s, 890 * s, 340 * s], radius=40 * s, fill=(245, 200, 60), outline=INK, width=8 * s)
    for k, c in enumerate([(230, 60, 70), (40, 160, 120), (60, 110, 220)]): d.rectangle([14 * s, (250 + k * 22) * s, 886 * s, (268 + k * 22) * s], fill=c)
    for k in range(6): d.rounded_rectangle([(60 + k * 125) * s, 60 * s, (165 + k * 125) * s, 170 * s], radius=14 * s, fill=(40, 50, 80), outline=INK, width=5 * s)
    d.rounded_rectangle([800 * s, 60 * s, 880 * s, 230 * s], radius=14 * s, fill=(70, 90, 130), outline=INK, width=5 * s)
    for k in range(9): d.polygon([((40 + k * 95) * s, 20 * s), ((80 + k * 95) * s, 20 * s), ((60 + k * 95) * s, 50 * s)], fill=(230, 60, 70))
    d.rectangle([340 * s, 190 * s, 560 * s, 236 * s], fill=WHITE, outline=INK, width=4 * s)
    d.text((450 * s, 213 * s), "LAHORE - KARACHI", font=fnt("Poppins-Black.ttf", 26 * s), fill=INK, anchor="mm")
    return ssf(im)
def wheel(img, x, y, t, r=55):
    d = ImageDraw.Draw(img); d.ellipse([x - r, y - r, x + r, y + r], fill=(35, 35, 40), outline=INK, width=6)
    d.ellipse([x - 22, y - 22, x + 22, y + 22], fill=(180, 180, 190))
    a = t * 12
    for k in range(3): d.line([(x, y), (x + math.cos(a + k * 2.1) * 20, y + math.sin(a + k * 2.1) * 20)], fill=INK, width=5)

@lru_cache(None)
def bg_station(mode="night"):
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    top, bot = {"night": ((8, 12, 32), (40, 40, 80)), "dawn": ((120, 150, 210), (255, 200, 150))}[mode]
    for y in range(0, 900 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc(top, bot, y / (900 * s)))
    r = np.random.default_rng(66); x = -30; sil = (25, 28, 55) if mode == "night" else (110, 110, 150)
    while x < W:   # city towers behind the adda
        w = r.uniform(70, 150); h = r.uniform(250, 560)
        d.rectangle([x * s, (900 - h) * s, (x + w) * s, 900 * s], fill=sil)
        if mode == "night":
            for wy in range(int(900 - h) + 20, 880, 40):
                for wx in range(int(x) + 12, int(x + w) - 16, 28):
                    if r.random() < 0.35: d.rectangle([wx * s, wy * s, (wx + 10) * s, (wy + 14) * s], fill=(255, 220, 130))
        x += w + 6
    d.rectangle([0, 900 * s, W * s, H * s], fill=(70, 66, 80) if mode == "night" else (150, 140, 135))
    for x in range(-40, W, 200): d.rectangle([x * s, 1330 * s, (x + 120) * s, 1342 * s], fill=(200, 190, 150))
    # shelter roof + pillars
    d.polygon([(0, 300 * s), (W * s, 300 * s), (W * s, 400 * s), (0, 400 * s)], fill=(150, 160, 170), outline=INK)
    d.rectangle([0, 400 * s, W * s, 420 * s], fill=(90, 95, 110))
    for px in (80, 980): d.rectangle([(px - 25) * s, 420 * s, (px + 25) * s, 1250 * s], fill=(170, 170, 180), outline=INK, width=5 * s)
    d.rounded_rectangle([330 * s, 315 * s, 750 * s, 390 * s], radius=10 * s, fill=(30, 110, 70), outline=INK, width=5 * s)
    d.text((540 * s, 352 * s), "KARACHI BUS ADDA", font=fnt("Anton-Regular.ttf", 46 * s), fill=WHITE, anchor="mm")
    for lx in (250, 830): d.rounded_rectangle([(lx - 70) * s, 430 * s, (lx + 70) * s, 448 * s], radius=8 * s, fill=(240, 250, 255) if mode == "night" else (200, 200, 210))
    # bench
    d.rectangle([260 * s, 1110 * s, 820 * s, 1140 * s], fill=(60, 120, 170), outline=INK, width=5 * s)
    d.rectangle([260 * s, 1040 * s, 820 * s, 1070 * s], fill=(60, 120, 170), outline=INK, width=5 * s)
    for bx in (280, 780): d.rectangle([bx * s, 1140 * s, (bx + 22) * s, 1250 * s], fill=(80, 80, 90), outline=INK, width=4 * s)
    return ssf(im)
def tube_glow(img):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(g)
    for lx in (250, 830): o.ellipse([lx - 300, 380, lx + 300, 1100], fill=(200, 230, 255, 45))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
def mosquitoes(img, t, cx, cy, n=4):
    for k in range(n):
        x = cx + math.sin(t * 7 + k * 1.7) * 120 + math.sin(t * 13 + k) * 20; y = cy + math.cos(t * 6 + k * 2.3) * 90
        paste_c(img, emoji("🦟", 40), x, y, 1.0)

def sc_hook_station(img, t, lt):
    img.alpha_composite(bg_station("night")); tube_glow(img)
    draw_char(img, "H", 540, 1000, t, "sad", 0.95, arms=(-20, 20), hold=hold_bag)
    mosquitoes(img, t, 540, 760, 3)
    paste_c(img, glow_text("KARACHI KI PEHLI RAAT", "Anton-Regular.ttf", 96, WHITE, (90, 160, 255)), W / 2, 520, eob((lt - 0.2) / 0.35))
    paste_c(img, pill("JEB MEIN: Rs 120", 60, RED, WHITE), W / 2, 650, eob((lt - 2.2) / 0.35) * (1 + 0.04 * math.sin(t * 8)), rot=-3)

def sc_ammi(img, t, lt):
    img.alpha_composite(bg_room("night")); bulb_glow(img, 70)
    va, vh = LV("ammi"); b = LB("ammi")[0]
    draw_char(img, "A", 300, 950, t, "det" if t < b["start"] else "sad", 0.98, arms=(-20, -120) if t < va["end"] else (-20, 20))
    draw_char(img, "H", 790, 960, t, "sad" if t < vh["start"] else "det", 0.98, arms=(-20, 20), hold=hold_bag)
    if t < vh["start"] + 0.2: paste_c(img, glow_text("NAHI JAANA!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 330, eob((lt - 0.3) / 0.3), rot=-4)
    else: paste_c(img, pill("Rs 25,000 / MAHINA", 56, WHITE, GRN), W / 2, 330, eob((t - vh["start"] - 0.2) / 0.3), rot=3)
    if t > b["start"]:
        k = t - b["start"]
        paste_c(img, pill("AMMI CHUP… AUR KAMRE SE BAHAR", 40, YEL), W / 2, 460, eob(k / 0.3))
        for j in range(2):
            q = (k * 0.8 + j * 0.5) % 1; paste_c(img, emoji("💧", 30), 300 + (j * 2 - 1) * 44, 900 + q * 90, 1.0, alpha=1 - q)

def sc_kabadi(img, t, lt):
    img.alpha_composite(bg_street("day"))
    b0, b1 = LB("kabadi"); v = LV("kabadi")[0]
    d = ImageDraw.Draw(img)   # kabadi cart
    d.rectangle([700, 1050, 1060, 1200], fill=(150, 100, 60), outline=INK, width=6)
    for k in range(5): d.rectangle([710 + k * 68, 980 - (k % 2) * 40, 770 + k * 68, 1050], fill=[(150, 150, 160), (120, 90, 70), (200, 190, 160), (90, 120, 150), (170, 160, 150)][k], outline=INK, width=4)
    wheel(img, 760, 1220, 0, 50); wheel(img, 1000, 1220, 0, 50)
    d = ImageDraw.Draw(img); d.rectangle([720, 880, 1040, 950], fill=YEL, outline=INK, width=5)
    d.text((880, 915), "PURANA SAMAAN", font=fnt("Poppins-Black.ttf", 34), fill=INK, anchor="mm")
    sold = t > word_t(v, "bech", v["start"] + 1.4)
    cx = lerp(150, 520, eo((t - b0["start"]) / 1.2)) if not sold else lerp(520, 640, eo((t - word_t(v, "bech", 0)) / 0.6))
    paste_c(img, cycle_img(True), cx + 120, 1210, 0.8)
    draw_char(img, "H", 260, 1000, t, "sad" if sold else "det", 0.9, arms=(-20, -40))
    if t < v["start"]: paste_c(img, pill("PURANI CYCLE • TICKET KE LIYE", 46, YEL), W / 2, 330, eob((t - b0["start"] - 0.2) / 0.3), rot=-3)
    if t > v["start"] + 1.0: paste_c(img, bubble([("BAS 300!", RED)], 54, tail="right"), 840, 640, eob((t - v["start"] - 1.0) / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, notes_img(300, 180), 330, 1250, eob(k / 0.3) * 0.8, rot=-8)
        paste_c(img, pill("ABHI BHI KAMI: Rs 250", 54, RED, WHITE), W / 2, 330, eob((k - 0.3) / 0.3), rot=3)

def sc_potli(img, t, lt):
    img.alpha_composite(bg_room("night"))
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([200, 600, 1000, 1400], fill=(255, 200, 110, 100))
    img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(90)))
    b0, b1 = LB("potli"); v = LV("potli")[0]
    paste_c(img, bag_img(), 820, 1230, 0.8)
    draw_char(img, "H", 720, 960, t, "sad" if t < v["start"] else ("shock" if t < b1["start"] + 0.4 else "happy"), 0.95, arms=(-20, 20))
    ax = lerp(-200, 300, eo((t - b0["start"] - 0.2) / 1.0))
    draw_char(img, "A", ax, 970, t, "sad", 0.95, arms=(-15, -95 if t > v["start"] else 15), hold=None)
    if t < b1["start"]: paste_c(img, potli_img(False), ax + 230, 1120, 0.55, rot=6)
    if t < v["start"]: paste_c(img, pill("RAAT 1 BAJE…", 48, WHITE, INK), W / 2, 330, eob((t - b0["start"] - 0.2) / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, potli_img(True), 540, 760, eob(k / 0.3) * 1.1)
        paste_c(img, pill("AMMI KI BACHAT: Rs 400", 52, WHITE, GRN), W / 2, 330, eob((k - 0.2) / 0.3), rot=-3)
        paste_c(img, pill("+ 6 PARATHAY", 44, YEL), W / 2, 450, eob((k - 0.6) / 0.3), rot=3)

def sc_abbu_door(img, t, lt):
    img.alpha_composite(bg_room("eve"))
    d = ImageDraw.Draw(img); d.rectangle([110, 520, 520, 1250], fill=(255, 225, 160), outline=INK, width=8)
    b = LB("abbu_door")[0]; k = t - b["start"]
    draw_char(img, "B", 315, 950, t, "sad" if k < 0.8 else "n", 0.95, arms=(-15, -50 if k > 0.6 else 15))
    draw_char(img, "H", 780, 960, t, "sad" if k < 0.8 else "happy", 0.95, arms=(-20, 20), hold=hold_bag)
    paste_c(img, pill("ABBU KUCH NAHI BOLE…", 50, WHITE, INK), W / 2, 300, eob(k / 0.3))
    if k > 0.7: paste_c(img, pill("…BAS SAR PE HAATH RAKHA", 50, YEL), W / 2, 420, eob((k - 0.7) / 0.3), rot=-2)

def sc_bus(img, t, lt):
    img.alpha_composite(grad((10, 14, 40), (50, 40, 90)))
    d = ImageDraw.Draw(img)
    for k in range(30):
        r = np.random.default_rng(k + 90)
        x_ = r.uniform(0, W); y_ = r.uniform(80, 700); d.ellipse([x_, y_, x_ + 4, y_ + 4], fill=(230, 230, 255))
    d.ellipse([820, 180, 920, 280], fill=(250, 245, 210))
    d.rectangle([0, 1200, W, H], fill=(45, 45, 55)); d.rectangle([0, 1180, W, 1200], fill=(90, 90, 100))
    for k in range(8):   # road dashes + poles scroll by
        x = W - ((t * 700 + k * 300) % (W + 300)); d.rectangle([x, 1420, x + 140, 1436], fill=(240, 220, 120))
        px = W - ((t * 420 + k * 380) % (W + 400)); d.rectangle([px, 760, px + 14, 1180], fill=(80, 80, 95))
    b0, b1 = LB("bus"); bob = math.sin(t * 9) * 5
    hx = 540 + 25 * math.sin(t * 0.8)
    paste_c(img, bus_img(), hx, 1020 + bob, 1.0)
    paste_c(img, head("H", "down" if t < b1["start"] else "open", 0, "sad"), hx + 35, 885 + bob, 0.32)
    wheel(img, hx - 280, 1185 + bob * 0.3, t); wheel(img, hx + 270, 1185 + bob * 0.3, t)
    if t < LV("bus")[0]["start"] + 0.2:
        k = t - b0["start"]
        paste_c(img, pill("TICKET: -Rs 1,500", 56, RED, WHITE), W / 2, 330, eob(k / 0.3), rot=-3)
    if t > b1["start"] - 0.3:
        k = t - b1["start"] + 0.3; km = int(lerp(1200, 0, eio(k / 1.6)))
        sign = Image.new("RGBA", (420, 200), (0, 0, 0, 0)); sd = ImageDraw.Draw(sign)
        sd.rounded_rectangle([0, 0, 419, 199], radius=18, fill=(30, 120, 70), outline=WHITE, width=8)
        sd.text((210, 60), "KARACHI", font=fnt("Anton-Regular.ttf", 64), fill=WHITE, anchor="mm")
        sd.text((210, 145), f"{km} KM", font=fnt("Anton-Regular.ttf", 70), fill=YEL, anchor="mm")
        paste_c(img, sign, W / 2, 400, eob(k / 0.3))

def chai_stall(img, t):
    d = ImageDraw.Draw(img)
    d.rectangle([700, 960, 1040, 1250], fill=(150, 100, 60), outline=INK, width=6)
    d.rectangle([690, 900, 1050, 960], fill=(230, 60, 70), outline=INK, width=5)
    d.text((870, 930), "CHAI • Rs 30", font=fnt("Poppins-Black.ttf", 34), fill=WHITE, anchor="mm")
    paste_c(img, kettle_img(), 870, 1070, 0.45); steam(img, 870, 1010, t, 3, 0.6)

def sc_station(img, t, lt):
    img.alpha_composite(bg_station("night")); tube_glow(img); chai_stall(img, t)
    b0, b1 = LB("station"); v = LV("station")[0]
    hx = lerp(-150, 380, eo(lt / 1.4))
    sip = t > v["start"] + 1.2
    draw_char(img, "H", hx, 1000, t, "shock" if t < v["start"] + 0.5 else ("sad" if not sip else "n"), 0.9, arms=(-20, -60 if sip else 20), hold=hold_bag)
    if sip: paste_c(img, cup_img(), hx + 140, 1000, 0.9); steam(img, hx + 140, 960, t, 2, 0.4)
    paste_c(img, pill("RAAT 2 BAJE • KARACHI", 52, YEL), W / 2, 540, eob((lt - 0.4) / 0.3), rot=-3)
    if t > v["start"] + 1.4: paste_c(img, pill("-Rs 30", 60, RED, WHITE), 860, 760, eob((t - v["start"] - 1.4) / 0.3), rot=5)
    if t > b1["start"] + 0.2: paste_c(img, pill("BACHE: Rs 120", 56, WHITE, GRN), W / 2, 660, eob((t - b1["start"] - 0.2) / 0.3), rot=2)

def guard_char(img, x, y, t, sc=0.95, whistle=False, arm_up=False):
    draw_char(img, "X", x, y, t, "det", sc, arms=(-20, -120 if arm_up else 20))
    if whistle:
        d = ImageDraw.Draw(img); d.rounded_rectangle([x - 20 * sc, y - 10 * sc, x + 50 * sc, y + 15 * sc], radius=8, fill=(200, 200, 210), outline=INK, width=4)

def sc_guard(img, t, lt):
    img.alpha_composite(bg_station("night")); tube_glow(img)
    b0, b1 = LB("guard"); v = LV("guard")[0]
    up = t > word_t(v, "guard", v["start"] + 1.4)
    if not up:
        draw_char(img, "H", 420, 990, t, "sleep", 0.9, arms=(-40, 40), hold=hold_bag)
        zzz(img, 470, 760, t)
    else:
        draw_char(img, "H", 420, 990, t, "shock", 0.9, arms=(-20, 20), hold=hold_bag)
    gx = lerp(1350, 840, eo((t - b0["start"] - 0.1) / 1.0))
    guard_char(img, gx, 990, t, 0.95, whistle=t > v["start"], arm_up=up)
    if t > v["start"] and t < v["start"] + 1.4:
        paste_c(img, pill("PHREEET!", 56, WHITE, INK), gx - 120, 640, eob((t - v["start"]) / 0.2), rot=-8)
    if t > b1["start"] - 0.2:
        paste_c(img, bubble([("YAHAN SONA", INK), ("MANA HAI!", RED)], 52, tail="right"), 720, 470, eob((t - b1["start"] + 0.2) / 0.3))

def sc_floor(img, t, lt):
    img.alpha_composite(bg_station("night")); tube_glow(img)
    b0, b1 = LB("floor"); v = LV("floor")[0]
    d = ImageDraw.Draw(img); d.rectangle([60, 420, 140, 1260], fill=(170, 170, 180), outline=INK, width=5)
    opened = t > word_t(v, "potli", v["start"] + 1.6) + 0.2
    draw_char(img, "H", 330, 1080, t, "sad" if not opened else ("shock" if t < b1["start"] + 0.5 else "happy"), 0.9, arms=(-60, -40), hold=hold_bag)
    mosquitoes(img, t, 330, 800, 4 if not opened else 2)
    # a shady guy eyeing the bag
    sx = lerp(1250, 900, eo((t - b0["start"]) / 1.0)) if t < v["start"] + 1.2 else lerp(900, 1300, eo((t - v["start"] - 1.2) / 0.8))
    if sx < 1200:
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); o = ImageDraw.Draw(ov)
        o.ellipse([sx - 90, 700, sx + 90, 880], fill=(20, 18, 30, 235)); o.rounded_rectangle([sx - 110, 850, sx + 110, 1260], radius=90, fill=(20, 18, 30, 235))
        o.ellipse([sx - 50, 770, sx - 20, 790], fill=(255, 240, 120, 255)); o.ellipse([sx + 10, 770, sx + 40, 790], fill=(255, 240, 120, 255))
        img.alpha_composite(ov)
        if t < v["start"] + 1.2: paste_c(img, pill("KOI BAG DEKH RAHA HAI…", 46, RED, WHITE), W / 2, 330, eob((t - b0["start"] - 0.3) / 0.3), rot=-3)
    if opened:
        k = t - word_t(v, "potli", v["start"] + 1.6) - 0.2
        paste_c(img, potli_img(True), 700, 1080, eob(k / 0.3) * 0.9)
    if t > b1["start"]:
        k = t - b1["start"]
        note = Image.new("RGBA", (560, 230), (0, 0, 0, 0)); nd = ImageDraw.Draw(note)
        nd.rounded_rectangle([0, 0, 559, 229], radius=14, fill=(250, 245, 225), outline=INK, width=6)
        nd.text((280, 80), "ROZ PHONE KARNA.", font=fnt("Anton-Regular.ttf", 58), fill=(40, 60, 170), anchor="mm")
        nd.text((280, 170), "— AMMI", font=fnt("Anton-Regular.ttf", 54), fill=RED, anchor="mm")
        paste_c(img, note, W / 2, 480, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("🥹", 110), 880, 760, eob((k - 0.5) / 0.3))

def sc_morning(img, t, lt):
    img.alpha_composite(bg_station("dawn"))
    bs = LB("morning"); b0, b1 = bs[0], bs[1]; v = LV("morning")[0]
    awake = t > v["start"]
    draw_char(img, "H", 330, 1060, t, "shock" if awake else "sleep", 0.9, arms=(-60, -40) if not awake else (-110, -150), hold=hold_bag if not awake else None)
    if not awake: zzz(img, 360, 820, t)
    clock(img, 800, 820, 8 + 40 / 60)
    if t < v["start"] + 0.3: paste_c(img, pill("SUBAH…", 50, WHITE, INK), 800, 980, eob((lt - 0.1) / 0.3))
    if awake:
        k = t - v["start"]; shake = math.sin(t * 50) * 4 if k < 0.8 else 0
        paste_c(img, glow_text("8:40!", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), 800 + shake, 1010, eob(k / 0.3))
    ol = next((l for l in LINES if l.get("outro")), None)
    if t > b1["start"] and not (ol and t > ol["start"] - 0.15):
        k = t - b1["start"]
        paste_c(img, pill("INTERVIEW: 9 AM", 50, WHITE, INK), W / 2, 260, eob(k / 0.25), rot=-3)
        paste_c(img, pill("ADDRESS: 25 KM DOOR", 50, YEL), W / 2, 370, eob((k - 0.25) / 0.25), rot=2)
        paste_c(img, pill("RICKSHAW: Rs 400", 50, RED, WHITE), W / 2, 480, eob((k - 0.5) / 0.25), rot=-2)
        paste_c(img, pill("JEB: Rs 120", 50, WHITE, GRN), W / 2, 590, eob((k - 0.75) / 0.25), rot=3)
    if len(bs) > 2 and t > bs[2]["start"]:
        k = t - bs[2]["start"]
        paste_c(img, glow_text("AB KYA?!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), 760, 1250, eob(k / 0.3), rot=-4)

# ======================= DAY 7+: RICKSHAW, GHAFOOR BIKE CENTER, MOTORBIKE RIDES, TRAFFIC, GALI, OFFICE, DELIVERY (reusable)
@lru_cache(None)
def bike_img(dent=False, box=False):
    """Rented 70cc motorbike, side view facing right. 620x380."""
    s = SS; im = Image.new("RGBA", (620 * s, 380 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda *xy: [v * s for v in xy]
    if box:   # delivery box on the carrier
        d.rounded_rectangle(P(15, 0, 165, 140), radius=12 * s, fill=(230, 60, 70), outline=INK, width=6 * s)
        d.text((90 * s, 50 * s), "TEZ", font=fnt("Anton-Regular.ttf", 50 * s), fill=WHITE, anchor="mm")
        d.text((90 * s, 102 * s), "DELIVERY", font=fnt("Poppins-Black.ttf", 20 * s), fill=YEL, anchor="mm")
    d.arc(P(40, 200, 220, 380), 180, 330, fill=(60, 60, 70), width=14 * s)                # rear mudguard
    d.line(P(90, 300, 330, 268), fill=(200, 200, 210), width=16 * s)                          # exhaust
    d.line(P(70, 306, 120, 300), fill=(120, 120, 130), width=20 * s)
    for cx in (130, 500):
        d.ellipse(P(cx - 82, 208, cx + 82, 372), fill=(30, 30, 36), outline=INK, width=6 * s)
        d.ellipse(P(cx - 54, 236, cx + 54, 344), fill=(170, 170, 180), outline=INK, width=4 * s)
        d.ellipse(P(cx - 16, 274, cx + 16, 306), fill=INK)
    d.line(P(130, 290, 280, 220), fill=(50, 50, 60), width=16 * s)                           # swing arm
    d.rounded_rectangle(P(230, 205, 370, 300), radius=22 * s, fill=(90, 90, 100), outline=INK, width=6 * s)  # engine
    for k in range(4): d.line(P(250 + k * 28, 220, 250 + k * 28, 285), fill=(60, 60, 70), width=5 * s)
    d.line(P(500, 290, 440, 110), fill=(160, 160, 170), width=18 * s)                        # front fork
    d.arc(P(410, 205, 590, 385), 200, 340, fill=(200, 40, 50), width=14 * s)                 # front mudguard
    d.polygon(P(230, 210, 260, 140, 410, 130, 430, 200, 360, 215), fill=(210, 40, 50), outline=INK)   # tank + side panel
    d.line(P(260, 140, 410, 130), fill=INK, width=5 * s)
    d.rounded_rectangle(P(275, 160, 345, 190), radius=8 * s, fill=WHITE, outline=INK, width=3 * s)
    d.text((310 * s, 175 * s), "70cc", font=fnt("Poppins-Black.ttf", 20 * s), fill=INK, anchor="mm")
    d.rounded_rectangle(P(100, 132, 300, 170), radius=18 * s, fill=(25, 25, 30), outline=INK, width=5 * s)   # seat
    d.ellipse(P(450, 120, 520, 190), fill=(255, 230, 120), outline=INK, width=6 * s)          # headlight
    d.line(P(400, 95, 470, 100), fill=INK, width=12 * s)                                     # handlebar
    d.rounded_rectangle(P(386, 86, 420, 108), radius=8 * s, fill=(40, 40, 45))
    d.line(P(445, 105, 440, 60), fill=(160, 160, 170), width=5 * s); d.ellipse(P(425, 40, 460, 70), fill=(200, 220, 240), outline=INK, width=4 * s)  # mirror
    d.rectangle(P(10, 200, 70, 240), fill=(250, 250, 240), outline=INK, width=4 * s)
    d.text((40 * s, 220 * s), "KHI 7", font=fnt("Poppins-Black.ttf", 16 * s), fill=INK, anchor="mm")
    if dent:
        d.chord(P(330, 120, 420, 190), 200, 340, fill=(120, 20, 30), outline=INK, width=4 * s)
        for a_, b_ in [((360, 140), (340, 175)), ((375, 140), (395, 178)), ((368, 140), (368, 182))]: d.line(P(*a_, *b_), fill=INK, width=4 * s)
        d.line(P(560, 250, 600, 225), fill=(200, 40, 50), width=12 * s)                       # bent mudguard
    return ssf(im)

def ride(img, x, y, t, mood="det", sc=1.0, tilt=0.0, dent=False, box=False, bounce=True, arms=(70, 38), helmet=False):
    """Hamid riding the bike; (x, y) = bike centre. tilt in degrees (counter-clockwise)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bob = math.sin(t * 22) * 4 * sc if bounce else 0
    draw_char(lay, "H", x - 70 * sc, y - 310 * sc + bob, t, mood, 0.78 * sc, arms=arms)
    paste_c(lay, bike_img(dent, box), x, y + bob * 0.4, sc)
    if tilt: lay = lay.rotate(tilt, Image.BICUBIC, center=(x, y))
    img.alpha_composite(lay)

def speedlines(img, t, n=10, y0=300, y1=1350, col=(255, 255, 255)):
    d = ImageDraw.Draw(img)
    for k in range(n):
        r = np.random.default_rng(k + 300); y_ = r.uniform(y0, y1); ln = r.uniform(120, 300)
        x_ = W - ((t * 1900 + r.uniform(0, 2000)) % (W + 600))
        d.line([(x_, y_), (x_ + ln, y_)], fill=col + (170,), width=6)

def dust(img, x, y, t, n=3, sc=1.0):
    for k in range(n):
        q = (t * 1.6 + k / n) % 1
        paste_c(img, emoji("💨", 60), x - q * 160 * sc, y - q * 20, (0.6 + q) * sc, alpha=1 - q)

@lru_cache(None)
def rickshaw_img():
    s = SS; im = Image.new("RGBA", (560 * s, 460 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda *xy: [v * s for v in xy]
    d.rounded_rectangle(P(30, 30, 520, 120), radius=40 * s, fill=(250, 200, 40), outline=INK, width=7 * s)   # canopy
    for k in range(7): d.polygon(P(60 + k * 66, 110, 92 + k * 66, 110, 76 + k * 66, 140), fill=(230, 60, 70))
    d.line(P(80, 120, 80, 330), fill=INK, width=10 * s); d.line(P(480, 120, 470, 300), fill=INK, width=10 * s)
    d.polygon(P(40, 250, 520, 240, 540, 380, 30, 380), fill=(40, 160, 110), outline=INK)
    d.rounded_rectangle(P(240, 160, 470, 260), radius=20 * s, fill=(40, 50, 80), outline=INK, width=5 * s)   # back seat
    for k, c in enumerate([(230, 60, 70), (60, 110, 220), (250, 200, 40)]): d.rectangle(P(40, 300 + k * 18, 535, 312 + k * 18), fill=c)
    for cx in (110, 440):
        d.ellipse(P(cx - 60, 340, cx + 60, 455), fill=(30, 30, 36), outline=INK, width=6 * s); d.ellipse(P(cx - 20, 378, cx + 20, 418), fill=(170, 170, 180))
    # driver silhouette in front
    d.ellipse(P(100, 140, 190, 230), fill=(60, 40, 40), outline=INK, width=4 * s); d.rounded_rectangle(P(90, 220, 200, 300), radius=30 * s, fill=(90, 110, 90), outline=INK, width=4 * s)
    return ssf(im)

@lru_cache(None)
def bg_ghafoor(mode="day"):
    im = bg_street(mode).copy(); d = ImageDraw.Draw(im)
    dark = mode == "night"
    d.rectangle([60, 470, 1020, 1180], fill=(70, 55, 60) if not dark else (40, 32, 40), outline=INK, width=8)
    d.rectangle([90, 600, 990, 1180], fill=(120, 100, 90) if not dark else (70, 58, 60))
    d.rectangle([70, 480, 1010, 600], fill=(250, 200, 40) if not dark else (190, 150, 40), outline=INK, width=6)
    d.text((540, 520), "GHAFOOR BIKE CENTER", font=fnt("Anton-Regular.ttf", 60), fill=INK, anchor="mm")
    d.text((540, 575), "KIRAYE PAR BIKE • KAMRE BHI", font=fnt("Poppins-Black.ttf", 28), fill=(150, 40, 40), anchor="mm")
    for k in range(3):   # old tyres stacked
        d.ellipse([120, 1040 - k * 60, 260, 1100 - k * 60], fill=(35, 35, 40), outline=INK, width=5); d.ellipse([165, 1055 - k * 60, 215, 1085 - k * 60], fill=(120, 100, 90))
    d.rectangle([780, 640, 960, 700], fill=WHITE, outline=INK, width=4)
    d.text((870, 670), "Rs 100 / DIN", font=fnt("Poppins-Black.ttf", 28), fill=RED, anchor="mm")
    return im

@lru_cache(None)
def bg_road(mode="day"):
    im = bg_street(mode).copy(); d = ImageDraw.Draw(im)
    d.rectangle([0, 1180, W, H], fill=(70, 70, 78)); d.rectangle([0, 1170, W, 1190], fill=(170, 170, 160))
    return im

def car_img(col, kind=0):
    im = Image.new("RGBA", (420, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == 0:
        d.rounded_rectangle([90, 20, 330, 110], radius=30, fill=col, outline=INK, width=6)
        d.rounded_rectangle([115, 35, 200, 100], radius=10, fill=(170, 210, 240), outline=INK, width=4); d.rounded_rectangle([215, 35, 305, 100], radius=10, fill=(170, 210, 240), outline=INK, width=4)
        d.rounded_rectangle([10, 90, 410, 180], radius=30, fill=col, outline=INK, width=6)
    else:   # mini truck / suzuki
        d.rounded_rectangle([250, 10, 400, 180], radius=20, fill=col, outline=INK, width=6); d.rectangle([270, 30, 380, 90], fill=(170, 210, 240), outline=INK, width=4)
        d.rectangle([10, 60, 255, 180], fill=mixc(col, (255, 255, 255), 0.3), outline=INK, width=6)
    for cx in (90, 330): d.ellipse([cx - 45, 140, cx + 45, 228], fill=(30, 30, 36), outline=INK, width=5); d.ellipse([cx - 15, 170, cx + 15, 200], fill=(170, 170, 180))
    return im

def timer_pill(t):
    """Delivery countdown: 30:00 at the start of 'delivery', stops at 01:12 at the door."""
    sd = next(x for x in SCENES if x["scene"] == "delivery")["vstart"]; dr = next(x for x in SCENES if x["scene"] == "door")
    stop = dr["vstart"] + 0.9
    q = eio((min(t, stop) - sd) / (stop - sd)); sec = int(1800 - q * (1800 - 72))
    col = GRN if t >= stop else (RED if sec < 600 else WHITE)
    return pill(f"⏱ {sec // 60:02d}:{sec % 60:02d}".replace("⏱ ", "TIMER "), 46, col, INK if col != RED else WHITE)

def sc_hook_bike(img, t, lt):
    img.alpha_composite(bg_road("day"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 14, 250, 1300, (255, 255, 255)); img.alpha_composite(lay)
    ride(img, 560, 1110, t, "shock", 1.0, tilt=-6 + 3 * math.sin(t * 9), arms=(100, 70))
    dust(img, 250, 1250, t, 3)
    paste_c(img, glow_text("KIRAYE KI BIKE…", "Anton-Regular.ttf", 112, WHITE, (90, 160, 255)), W / 2, 260, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("BRAKE HI NAHI!", "Anton-Regular.ttf", 124, YEL, (230, 60, 70)), W / 2, 400, eob((lt - 1.7) / 0.35) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
    if lt > 2.2: paste_c(img, emoji("😱", 120), 860, 640, eob((lt - 2.2) / 0.3))

def sc_rickshaw(img, t, lt):
    img.alpha_composite(bg_station("dawn"))
    b0, b1 = LB("rickshaw"); v = LV("rickshaw")[0]
    rx = 760 if t < b1["start"] + 0.2 else lerp(760, 1500, eo((t - b1["start"] - 0.2) / 1.0) ** 1.5)
    hx = lerp(-150, 330, eo((t - b0["start"]) / 0.9))
    draw_char(img, "H", hx, 1000, t, "shock" if t < v["start"] + 1.6 else "sad", 0.9, arms=(-20, -100) if t < v["start"] else (-20, 20), hold=hold_bag)
    paste_c(img, rickshaw_img(), rx, 1110, 0.95)
    if t > b1["start"] + 0.2: dust(img, rx - 260, 1260, t, 3)
    clock(img, 170, 560, 8 + 43 / 60); paste_c(img, pill("8:43 AM", 38, YEL), 170, 690, 1.0)
    if t > b0["start"] + 0.5 and t < b1["start"] + 0.3:
        paste_c(img, bubble([("Rs 400!", RED), ("KAM NAHI HOGA.", INK)], 46, tail="right"), 640, 640, eob((t - b0["start"] - 0.5) / 0.3))
    if t > v["start"] + 1.6: paste_c(img, pill("JEB: Rs 120", 54, WHITE, GRN), W / 2, 225, eob((t - v["start"] - 1.6) / 0.3), rot=-4)
    if t > b1["start"] + 0.4: paste_c(img, glow_text("AB KYA?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), 640, 560, eob((t - b1["start"] - 0.4) / 0.3), rot=3)

def sc_ghafoor(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    b0, b1 = LB("ghafoor"); vg, vh = LV("ghafoor")
    paste_c(img, bike_img(), 560, 1220, 0.72)
    draw_char(img, "G", 820, 960, t, "n" if t < vg["end"] else "happy", 0.92, arms=(-20, -130) if (vg["start"] < t < vg["end"]) else (-20, 20))
    pay = b1["start"]
    hx = lerp(-150, 250, eo((t - b0["start"]) / 0.9))
    draw_char(img, "H", hx, 980, t, "sad" if t < vh["start"] else "det", 0.92, arms=(-20, 95 if abs(t - pay - 0.4) < 0.6 else 20), hold=hold_bag)
    if t < vg["start"] + 0.2: paste_c(img, pill("KARACHI KA JUGAAD?", 50, YEL), W / 2, 330, eob((t - b0["start"] - 0.3) / 0.3), rot=-3)
    if vg["start"] + 1.4 < t < pay + 0.2: paste_c(img, bubble([("BRAKE?", INK), ("NO GUARANTEE!", RED)], 44, tail="right"), 760, 330, eob((t - vg["start"] - 1.4) / 0.3))
    if t > pay:
        k = t - pay
        if k < 0.9: paste_c(img, notes_img(100, 180), lerp(400, 760, eo(k / 0.6)), 1060 - 70 * math.sin(min(1, k / 0.6) * math.pi), 0.8, rot=-8)
        paste_c(img, pill("KIRAYA: -Rs 100", 56, RED, WHITE), W / 2, 330, eob(k / 0.3), rot=-3)
        if k > 0.6: paste_c(img, pill("KICK! KICK! PHAT-PHAT!", 46, WHITE, INK), 560, 1000, eob((k - 0.6) / 0.25) * (1 + 0.05 * math.sin(t * 30)), rot=4)

def sc_traffic(img, t, lt):
    img.alpha_composite(bg_road("day"))
    b0, b1 = LB("traffic"); v = LV("traffic")[0]
    cars = [((230, 60, 70), 0, 160), ((60, 110, 220), 1, 560), ((250, 200, 40), 0, 950)]
    for j, (c, kd, cx) in enumerate(cars):
        paste_c(img, car_img(c, kd), cx + math.sin(t * 3 + j) * 3, 1090, 0.9)
    for j, (c, kd, cx) in enumerate(cars):
        paste_c(img, car_img(mixc(c, (40, 40, 60), 0.3), (kd + 1) % 2), cx + 180, 1280, 1.0)
    weave = t > b1["start"]
    bx = 300 if not weave else lerp(300, 1250, eio((t - b1["start"]) / 1.3))
    ride(img, bx, 1250, t, "shock" if not weave else "det", 0.62, bounce=weave, tilt=0 if not weave else -4)
    for j in range(3):
        if (t * 2.3 + j * 0.7) % 1 < 0.5: paste_c(img, pill(["PEEP!", "POM POM!", "HATO!"][j], 40, YEL), 220 + j * 330, 900 - (j % 2) * 60, 1.0, rot=(-6, 5, -3)[j])
    clock(img, 170, 330, 8 + 50 / 60); paste_c(img, pill("8:50!", 46, RED, WHITE), 170, 460, 1.0)
    paste_c(img, pill("TRAFFIC JAM", 60, RED, WHITE), 620, 330, eob((t - b0["start"] - 0.2) / 0.3), rot=-3)
    if weave: paste_c(img, pill("GALI SE SHORTCUT!", 54, YEL), 620, 470, eob((t - b1["start"]) / 0.3), rot=3)

def sc_gali(img, t, lt):
    img.alpha_composite(bg_street("day"))
    d = ImageDraw.Draw(img); d.rectangle([0, 1180, W, H], fill=(140, 120, 100))
    for k in range(3): d.line([(0, 380 + k * 34), (W, 330 + k * 40)], fill=INK, width=3)
    v = LV("gali")[0]; b0, b1 = LB("gali")
    stop = v["start"] + 1.4
    bx = lerp(-200, 330, eo((t - LINES[LINES.index(v)]["start"] + 0.3) / 1.1)) if t < b1["start"] else lerp(330, 1300, eio((t - b1["start"]) / 1.3))
    by = 1200
    bxx = 760 if t < b1["start"] else lerp(760, 960, eo((t - b1["start"]) / 0.6))
    paste_c(img, emoji("🐃", 380), bxx, 1080, 1.0, rot=0 if t < b0["start"] else 4 * math.sin(t * 6))
    squeeze = t > b1["start"]
    ride(img, bx, by, t, "shock" if t > stop and not squeeze else ("happy" if squeeze else "det"), 0.62, tilt=0 if not squeeze else 6 * math.sin(t * 8))
    if t > stop - 0.3 and t < b1["start"] + 0.2:
        paste_c(img, glow_text("BHAINS!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 300, eob((t - stop + 0.3) / 0.3), rot=-4)
    if t > b0["start"] + 0.3 and t < b1["start"]:
        paste_c(img, pill("MOOOO…", 50, WHITE, INK), 820, 800, eob((t - b0["start"] - 0.3) / 0.3), rot=5)
        paste_c(img, pill("8:54!", 46, RED, WHITE), 200, 450, 1.0)
    if squeeze:
        paste_c(img, pill("SORRY BHAINS JI!", 56, YEL), W / 2, 330, eob((t - b1["start"]) / 0.3), rot=-3)
        paste_c(img, emoji("😂", 100), 900, 520, eob((t - b1["start"] - 0.4) / 0.3))

def sc_downhill(img, t, lt):
    b0, b1 = LB("downhill"); v = LV("downhill")[0]
    span = next(x for x in SCENES if x["scene"] == "downhill")
    fail = t > word_t(v, "kuch", v["start"] + 2.2) - 0.1
    sp = 1.0 if not fail else 1.0 + 1.2 * eo((t - word_t(v, "kuch", v["start"] + 2.2)) / 1.0)
    bg = bg_road("day").rotate(-9, Image.BICUBIC, center=(W / 2, H / 2)).resize((int(W * 1.25), int(H * 1.25)), Image.BILINEAR)
    img.alpha_composite(bg.crop((int(W * 0.125), int(H * 0.125), int(W * 0.125) + W, int(H * 0.125) + H)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t * sp, int(8 + 10 * (sp - 1)), 200, 1350); img.alpha_composite(lay)
    shake = math.sin(t * 50) * 8 * (sp - 1)
    ride(img, 520 + shake, 1150, t, "shock" if fail else "det", 0.95, tilt=-9 + shake * 0.3, arms=(100, 60) if fail else (70, 38))
    dust(img, 200, 1300, t * sp, 3)
    if t < v["start"] + 0.3: paste_c(img, pill("DHALWAAN ↓".replace("↓", "AAGE"), 54, YEL), W / 2, 330, eob((t - b0["start"] - 0.2) / 0.3), rot=-4)
    # brake lever close-up inset
    if t > word_t(v, "brake", v["start"] + 1.0) - 0.2:
        k = t - word_t(v, "brake", v["start"] + 1.0) + 0.2
        ins = Image.new("RGBA", (320, 320), (0, 0, 0, 0)); o = ImageDraw.Draw(ins)
        o.ellipse([0, 0, 319, 319], fill=(250, 245, 230), outline=INK, width=8)
        o.line([(40, 150), (280, 140)], fill=INK, width=24); o.line([(120, 175), (270, 215 - 30 * eio(k / 0.4))], fill=(160, 160, 170), width=16)
        o.ellipse([170, 150, 290, 260], fill=SKIN["H"], outline=INK, width=6)
        o.text((160, 75), "BRAKE", font=fnt("Anton-Regular.ttf", 56), fill=RED, anchor="mm")
        paste_c(img, ins, 860, 640, eob(k / 0.25) * 0.9)
        if fail: paste_c(img, emoji("❌", 120), 860, 640, eob((t - word_t(v, "kuch", v["start"] + 2.2)) / 0.25))
    if fail:
        k = t - word_t(v, "kuch", v["start"] + 2.2)
        paste_c(img, glow_text("BRAKE FAIL!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2 + shake, 330, eob(k / 0.3), rot=-5)
        if t > b1["start"] + 0.3: paste_c(img, pill("SPEED: 60… 70… 80!", 50, YEL), 380, 520, eob((t - b1["start"] - 0.3) / 0.3), rot=3)

@lru_cache(None)
def bg_office():
    im = bg_road("day").copy(); d = ImageDraw.Draw(im)
    d.rectangle([60, 300, 1020, 1180], fill=(225, 225, 230), outline=INK, width=8)
    for r_ in range(3):
        for c_ in range(4): d.rectangle([110 + c_ * 230, 560 + r_ * 150, 260 + c_ * 230, 660 + r_ * 150], fill=(150, 200, 235), outline=INK, width=5)
    d.rectangle([60, 300, 1020, 470], fill=(230, 60, 70), outline=INK, width=8)
    d.text((540, 365), "TEZ DELIVERY", font=fnt("Anton-Regular.ttf", 92), fill=WHITE, anchor="mm")
    d.text((540, 440), "HEAD OFFICE • KARACHI", font=fnt("Poppins-Black.ttf", 30), fill=YEL, anchor="mm")
    d.rectangle([380, 900, 700, 1180], fill=(90, 70, 60), outline=INK, width=6)   # gate
    for k in range(6): d.line([(400 + k * 55, 900), (400 + k * 55, 1180)], fill=INK, width=5)
    return im

def box_stack(img, t, hit=None):
    cols = [(200, 150, 90), (180, 130, 80), (215, 165, 100)]
    pos = [(780, 1130), (900, 1130), (840, 1030), (780, 930), (900, 930)]
    for j, (x, y) in enumerate(pos):
        if hit is not None and t > hit:
            k = t - hit; r = np.random.default_rng(j + 70); vx = r.uniform(-500, 600); vy = r.uniform(-900, -400)
            x, y = x + vx * k, min(1250, y + vy * k + 1600 * k * k); ang = (j * 40 + 300 * k) * (1 if j % 2 else -1)
        else: ang = 0
        b = Image.new("RGBA", (130, 110), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
        bd.rectangle([2, 2, 127, 107], fill=cols[j % 3], outline=INK, width=5); bd.line([(65, 2), (65, 40)], fill=(240, 220, 160), width=12)
        paste_c(img, b, x, y, 1.0, rot=ang)

def sc_crash(img, t, lt):
    img.alpha_composite(bg_office())
    b0, b1 = LB("crash"); v = LV("crash")[0]
    hit = b0["start"] + 0.75
    if t < hit:
        bx = lerp(-300, 700, eio((t - b0["start"] + 0.1) / 0.85)); ride(img, bx, 1180, t, "shock", 0.8, tilt=-4, arms=(100, 60)); dust(img, bx - 220, 1300, t, 3)
        box_stack(img, t)
    else:
        k = t - hit
        box_stack(img, t, hit)
        paste_c(img, bike_img(True), 700, 1240, 0.7, rot=-14)
        draw_char(img, "H", 560, 1010, t, "shock" if t < v["start"] + 1.6 else "happy", 0.85, arms=(-150, 150) if k < 0.6 else (-20, -120))
        if k < 1.4: paste_c(img, glow_text("DHADAAM!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 620, eob(k / 0.2), rot=-6)
        if k < 0.25: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(170 * (1 - k / 0.25)))))
        if k > 0.3: paste_c(img, emoji("💫", 90), 560, 760, 1.0, rot=t * 200)
    if t > v["start"] + 1.4:
        k = t - v["start"] - 1.4
        clock(img, 180, 620, 9.0); paste_c(img, pill("9:00 AM!", 50, GRN, WHITE), 180, 750, eob(k / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]; mx = lerp(1300, 880, eo(k / 0.8))
        draw_char(img, "M", mx, 990, t, "shock", 0.9, arms=(-20, -60))

def clipboard(img, x, y, sc):
    c = Image.new("RGBA", (170, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 10, 169, 219], radius=10, fill=(150, 100, 60), outline=INK, width=5); d.rectangle([18, 30, 151, 205], fill=WHITE, outline=INK, width=3)
    d.rounded_rectangle([55, 0, 115, 26], radius=6, fill=(160, 160, 170), outline=INK, width=3)
    for k in range(5): d.line([(30, 60 + k * 28), (140, 60 + k * 28)], fill=(170, 170, 180), width=4)
    paste_c(img, c, x - 140 * sc, y + 200 * sc, sc * 0.9, rot=8)

def sc_manager(img, t, lt):
    img.alpha_composite(bg_office())
    vh, vo = LV("manager"); b = LB("manager")[0]
    paste_c(img, bike_img(True), 830, 1260, 0.55, rot=-8)
    draw_char(img, "M", 790, 960, t, "shock" if t < b["start"] else "happy", 0.95, arms=(-20, 20), hold=clipboard, laugh=b["start"] < t < b["start"] + 1.0)
    draw_char(img, "H", 300, 980, t, "sad" if t < b["start"] else "det", 0.95, arms=(-20, -150) if t < vh["end"] else (-20, 20))
    # cardboard box stuck on Hamid's head (funny)
    if t < b["start"] + 0.4:
        bx = Image.new("RGBA", (170, 120), (0, 0, 0, 0)); bd = ImageDraw.Draw(bx); bd.rectangle([2, 2, 167, 117], fill=(200, 150, 90), outline=INK, width=5)
        paste_c(img, bx, 300, 760, 1.0, rot=-12)
    if t < vh["start"] + 0.1: paste_c(img, bubble([("YEH KYA", INK), ("ENTRY THI?!", RED)], 50, tail="right"), 760, 400, eob((lt - 0.1) / 0.3))
    if t > b["start"]:
        k = t - b["start"]
        if t < vo["start"] + 0.2:
            paste_c(img, bubble([("HAHA! BIKE TOH", INK), ("CHALA LETE HO.", INK), ("TEST DO!", GRN)], 46, tail="right"), 720, 420, eob(k / 0.3))
    if t > vo["start"]:
        k = t - vo["start"]
        paste_c(img, pill("PEHLA ORDER: 30 MINUTE", 54, YEL), W / 2, 560, eob(k / 0.3), rot=-3)
        if t > word_t(vo, "baghair", vo["start"] + 2.4) - 0.1: paste_c(img, pill("BINA BRAKE KE!", 54, RED, WHITE), W / 2, 680, eob((t - word_t(vo, "baghair", vo["start"] + 2.4) + 0.1) / 0.3), rot=3)

def sparks(img, x, y, t, n=6):
    d = ImageDraw.Draw(img)
    for k in range(n):
        q = (t * 3 + k / n) % 1; a = math.pi + 0.4 + k * 0.25
        x0, y0 = x + math.cos(a) * q * 150, y + math.sin(a) * q * 70 - 10
        d.line([(x0, y0), (x0 + 22, y0 + 6)], fill=(255, 200 - int(120 * q), 40), width=6)

def sc_delivery(img, t, lt):
    img.alpha_composite(bg_road("day"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 300, 1300); img.alpha_composite(lay)
    b0, b1 = LB("delivery"); va = LV("delivery")[0]
    ride(img, 520, 1200, t, "det", 0.95, box=True, tilt=-3 * math.sin(t * 3))
    sparks(img, 470, 1360, t)   # foot dragging on the road = brake
    paste_c(img, timer_pill(t), W / 2, 300, 1.0)
    if t < va["start"]: paste_c(img, pill("CHAPPAL = BRAKE", 52, YEL), W / 2, 420, eob((t - b0["start"] - 0.3) / 0.3), rot=-3)
    if t > va["start"] - 0.2:
        k = t - va["start"] + 0.2
        vn = Image.new("RGBA", (560, 150), (0, 0, 0, 0)); o = ImageDraw.Draw(vn)
        o.rounded_rectangle([0, 0, 559, 149], radius=40, fill=(225, 250, 215), outline=INK, width=6)
        o.ellipse([20, 25, 120, 125], fill=(230, 90, 140), outline=INK, width=4); o.text((70, 75), "A", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
        for j in range(14): hh = 12 + 40 * abs(math.sin(j * 1.7 + (t * 6 if t < va["end"] else 0))); o.rounded_rectangle([150 + j * 24, 75 - hh / 2, 162 + j * 24, 75 + hh / 2], radius=5, fill=(40, 140, 90))
        o.text((520, 120), "0:04", font=fnt("Poppins-Black.ttf", 24), fill=INK, anchor="rm")
        paste_c(img, vn, W / 2, 540, eob(k / 0.3))
        paste_c(img, pill("AMMI KA VOICE NOTE", 40, (230, 90, 140), WHITE), W / 2, 430, eob(k / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, glow_text("ABHI NAHI AMMI!", "Anton-Regular.ttf", 110, YEL, (230, 90, 140)), W / 2, 760, eob(k / 0.3), rot=-4)
        paste_c(img, emoji("😅", 100), 880, 900, eob((k - 0.3) / 0.3))

def sc_stairs(img, t, lt):
    img.alpha_composite(grad((235, 225, 205), (200, 185, 165)))
    d = ImageDraw.Draw(img)
    for k in range(9):   # diagonal stairs
        x0 = 60 + k * 110; y0 = 1360 - k * 90
        d.polygon([(x0, y0), (x0 + 110, y0), (x0 + 110, H), (x0, H)], fill=(170, 160, 150), outline=INK)
        d.line([(x0, y0), (x0 + 110, y0)], fill=INK, width=6)
    d.line([(60, 1200), (1050, 390)], fill=(120, 80, 50), width=12)
    b0, b1 = LB("stairs")
    q = eio((t - b0["start"]) / (b1["end"] - b0["start"]))
    hx = lerp(150, 900, q); hy = lerp(1040, 390, q) - abs(math.sin(t * 14)) * 30
    draw_char(img, "H", hx, hy, t, "det", 0.7, arms=(-150, 120), hold=None)
    paste_c(img, bag_img(), hx + 110, hy + 170, 0.5)
    d = ImageDraw.Draw(img); d.rectangle([700, 1100, 1010, 1250], fill=WHITE, outline=INK, width=6)
    d.text((855, 1145), "LIFT", font=fnt("Anton-Regular.ttf", 52), fill=INK, anchor="mm"); d.text((855, 1210), "KHARAB HAI", font=fnt("Poppins-Black.ttf", 32), fill=RED, anchor="mm")
    fl = 1 + int(q * 4.99)
    paste_c(img, pill(f"FLOOR {fl} / 5", 50, YEL), 260, 420, 1.0, rot=-3)
    paste_c(img, timer_pill(t), W / 2, 300, 1.0)
    if t > b1["start"] + 0.5: paste_c(img, emoji("🥵", 100), hx - 140, hy - 160, eob((t - b1["start"] - 0.5) / 0.3))

def review_card(stars_k):
    c = Image.new("RGBA", (640, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 639, 419], radius=40, fill=WHITE, outline=INK, width=7)
    d.rectangle([7, 7, 632, 90], fill=(230, 60, 70)); d.text((320, 50), "TEZ DELIVERY • RATING", font=fnt("Poppins-Black.ttf", 32), fill=WHITE, anchor="mm")
    for j in range(5):
        cx, cy = 110 + j * 105, 170; on = stars_k > j
        pts = [(cx + math.cos(math.pi / 2 + m * math.pi / 5) * (44 if m % 2 == 0 else 19), cy - math.sin(math.pi / 2 + m * math.pi / 5) * (44 if m % 2 == 0 else 19)) for m in range(10)]
        d.polygon(pts, fill=(255, 200, 40) if on else (220, 220, 225), outline=INK)
    d.text((320, 270), '"Bohat tez! Shukriya beta."', font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    d.text((320, 350), "TIP: + Rs 50", font=fnt("Anton-Regular.ttf", 58), fill=GRN, anchor="mm")
    return c

def sc_door(img, t, lt):
    img.alpha_composite(grad((235, 225, 205), (200, 185, 165)))
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, H], fill=(170, 160, 150))
    b0, b1 = LB("door"); v = LV("door")[0]
    d.rectangle([600, 360, 960, 1250], fill=(130, 85, 60), outline=INK, width=8)
    op = eo((t - b0["start"] - 0.1) / 0.4)
    d.rectangle([600, 360, 600 + 360 * (1 - 0.7 * op), 1250], fill=(150, 100, 70), outline=INK, width=6)
    d.rectangle([640, 300, 920, 350], fill=WHITE, outline=INK, width=4); d.text((780, 325), "FLAT 5-B", font=fnt("Poppins-Black.ttf", 28), fill=INK, anchor="mm")
    hand_k = eo((t - b0["start"] - 0.4) / 0.4)
    draw_char(img, "H", 300, 1010, t, "det" if t < v["start"] else "happy", 0.95, arms=(-20, 90 if t < b0["start"] + 1.2 else 20))
    if t < b0["start"] + 1.2:
        paste_c(img, bag_img(), lerp(520, 640, max(0, (t - b0["start"] - 0.8) / 0.4)), 1080, 0.55)
    if op > 0.3:   # aunty's hand from the door
        d = ImageDraw.Draw(img); hx = lerp(700, 560, hand_k)
        d.rounded_rectangle([hx, 1040, 720, 1090], radius=24, fill=(150, 40, 70), outline=INK, width=5); d.ellipse([hx - 30, 1035, hx + 30, 1095], fill=SKIN["A"], outline=INK, width=5)
    paste_c(img, timer_pill(t), W / 2, 230, 1.0)
    if t > b0["start"] + 0.9: paste_c(img, pill("DELIVERED ✓".replace(" ✓", "!"), 50, GRN, WHITE), W / 2, 340, eob((t - b0["start"] - 0.9) / 0.3), rot=3)
    if t > v["start"] - 0.2:
        k = t - v["start"] + 0.2
        paste_c(img, review_card(int(k / 0.22) + 1 if k > 0 else 0), W / 2, 590, eob(k / 0.3) * 0.95, rot=-2)
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, glow_text("NAUKRI PAKKI!", "Anton-Regular.ttf", 120, WHITE, (40, 190, 110)), W / 2, 1230, eob(k / 0.3), rot=-3)
        for j in range(12):
            r = np.random.default_rng(j); x = r.uniform(80, 1000); y = 250 + ((k * r.uniform(250, 420) + r.uniform(0, 500)) % 900)
            ImageDraw.Draw(img).rectangle([x, y, x + 14, y + 22], fill=[(255, 200, 40), (230, 60, 70), (60, 150, 255), (40, 190, 110)][j % 4])

def sc_dent(img, t, lt):
    img.alpha_composite(bg_ghafoor("night")); bulb_glow(img, 60)
    b0, b1 = LB("dent"); v = LV("dent")[0]
    ol = next((l for l in LINES if l.get("outro")), None); pre = not (ol and t > ol["start"] - 0.15)
    look = t < v["start"]
    gx = lerp(1250, 870, eo((t - b0["start"]) / 0.8))
    draw_char(img, "G", gx, 940, t, "shock" if look else "det", 0.92, arms=(-20, 20) if look else (-100, 20))
    draw_char(img, "H", 210, 960, t, "n" if look else "shock", 0.9, arms=(-20, 20))
    paste_c(img, bike_img(True), 560, 1240, 0.85)
    if look and t > b0["start"] + 0.5:
        g_ = Image.new("RGBA", (200, 260), (0, 0, 0, 0)); o = ImageDraw.Draw(g_)
        o.ellipse([10, 10, 170, 170], fill=(200, 230, 255, 120), outline=INK, width=10); o.line([(140, 150), (190, 250)], fill=(120, 80, 50), width=22)
        paste_c(img, g_, 620, 1120, eob((t - b0["start"] - 0.5) / 0.3))
    if t > v["start"] + 0.5 and pre: paste_c(img, pill("DENT!", 60, RED, WHITE), 470, 1070, eob((t - v["start"] - 0.5) / 0.3), rot=8)
    if t > b1["start"] and pre:
        k = t - b1["start"]
        paste_c(img, pill("JURMANA: Rs 500", 60, RED, WHITE), W / 2, 300, eob(k / 0.3), rot=-3)
        paste_c(img, pill("JEB: Rs 70", 60, WHITE, GRN), W / 2, 430, eob((k - 0.4) / 0.3), rot=3)
        paste_c(img, emoji("😰", 110), 380, 700, eob((k - 0.7) / 0.3))

# ======================= DAY 8+: RAIN, FLOODED ROAD, CAKE ORDER, MASTER SALEEM'S HOME (reusable)
def rain(img, t, n=70, dark=90, col=(200, 220, 255)):
    if dark: img.alpha_composite(Image.new("RGBA", (W, H), (20, 30, 60, dark)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for k in range(n):
        r = np.random.default_rng(k + 900); x0 = r.uniform(-200, W + 100); sp = r.uniform(1800, 2600); ln = r.uniform(50, 110)
        y = (r.uniform(0, H) + t * sp) % (H + 200) - 100; x = x0 + (y / H) * 160
        d.line([(x, y), (x + ln * 0.3, y + ln)], fill=col + (170,), width=4)
    img.alpha_composite(lay)

def clouds(img, t, k=1.0, y=230):
    d = ImageDraw.Draw(img)
    for j in range(5):
        cx = (j * 260 + t * 25) % (W + 400) - 200; c = (70, 75, 95) if j % 2 else (90, 95, 115)
        for dx, dy, rr in ((0, 0, 110), (110, -30, 90), (-110, -10, 80), (60, 40, 90)):
            d.ellipse([cx + dx - rr, y + dy - rr * k, cx + dx + rr, y + dy + rr * k], fill=c)

def drips(img, x, y, t, n=5):
    d = ImageDraw.Draw(img)
    for k in range(n):
        q = (t * 1.8 + k / n) % 1; dx = (k - n / 2) * 40
        d.ellipse([x + dx - 9, y + q * 160 - 14, x + dx + 9, y + q * 160 + 14], fill=(150, 200, 255, int(255 * (1 - q))), outline=INK, width=3)

def water(img, t, top=1150, col=(90, 120, 150)):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    pts = [(x, top + 14 * math.sin(x / 70 + t * 4)) for x in range(0, W + 20, 20)]
    d.polygon(pts + [(W, H), (0, H)], fill=col + (225,))
    for k in range(8):
        r = np.random.default_rng(k + 50); x = (r.uniform(0, W) + t * 60) % W; yy = r.uniform(top + 60, H - 100)
        d.arc([x - 60, yy - 10, x + 60, yy + 10], 200, 340, fill=(200, 225, 245, 200), width=5)
    img.alpha_composite(lay)

@lru_cache(None)
def cake_img(ruined=False):
    s = SS; im = Image.new("RGBA", (420 * s, 360 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.polygon(P(10, 150, 410, 150, 380, 350, 40, 350), fill=(210, 160, 100), outline=INK)   # open box
    d.line(P(10, 150, 410, 150), fill=INK, width=6 * s)
    if not ruined:
        d.rounded_rectangle(P(80, 120, 340, 300), radius=30 * s, fill=(255, 180, 200), outline=INK, width=6 * s)
        d.rounded_rectangle(P(80, 120, 340, 170), radius=24 * s, fill=(255, 245, 250), outline=INK, width=5 * s)
        d.text((210 * s, 235 * s), "HAPPY B'DAY", font=fnt("Poppins-Black.ttf", 34 * s), fill=(200, 40, 90), anchor="mm")
    else:   # melted, slumped cake
        d.polygon(P(60, 300, 90, 210, 160, 240, 230, 190, 300, 250, 360, 230, 370, 300), fill=(255, 180, 200), outline=INK)
        for x_ in (110, 200, 290): d.rounded_rectangle(P(x_, 270, x_ + 22, 340), radius=10 * s, fill=(255, 180, 200))
        d.text((210 * s, 270 * s), "HAP. . Y B'..Y", font=fnt("Poppins-Black.ttf", 28 * s), fill=(200, 40, 90), anchor="mm")
        for k in range(6): d.ellipse(P(60 + k * 55, 160 + (k % 2) * 20, 80 + k * 55, 185 + (k % 2) * 20), fill=(150, 200, 255), outline=INK, width=3 * s)
    return ssf(im)

def order_card(t0, t):
    c = Image.new("RGBA", (620, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 619, 559], radius=40, fill=(25, 25, 32), outline=INK, width=8)
    d.rounded_rectangle([24, 24, 595, 535], radius=24, fill=WHITE)
    d.rectangle([24, 24, 595, 110], fill=(230, 60, 70)); d.text((310, 67), "NEW ORDER!", font=fnt("Anton-Regular.ttf", 54), fill=WHITE, anchor="mm")
    rows = [("BIRTHDAY CAKE • 3 KG", INK), ("DOOR: FLAT 2-A, PECHS", (90, 90, 100)), ("TIME: 25 MINUTE", RED), ('"DHYAAN SE! NAAZUK HAI"', (40, 90, 200))]
    for j, (tx, col) in enumerate(rows):
        if t > t0 + 0.25 * j: d.text((310, 170 + j * 85), tx, font=fnt("Poppins-Black.ttf", 36), fill=col, anchor="mm")
    return c

def sc_hook_rain(img, t, lt):
    img.alpha_composite(bg_road("day")); clouds(img, t, 1.0, 200)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 8, 300, 1250); img.alpha_composite(lay)
    water(img, t, 1300)
    ride(img, 540, 1150, t, "shock", 1.0, box=True, tilt=-4 + 3 * math.sin(t * 7), arms=(100, 70))
    drips(img, 470, 760, t, 4)
    rain(img, t, 80, 70)
    if (lt % 2.3) < 0.08: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, 140)))
    paste_c(img, glow_text("BARISH MEIN CAKE…", "Anton-Regular.ttf", 104, WHITE, (90, 160, 255)), W / 2, 330, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("DABBA GEELA!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 470, eob((lt - 1.8) / 0.35) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
    if lt > 2.3: paste_c(img, emoji("🎂", 110), 870, 700, eob((lt - 2.3) / 0.3), rot=-12)

def sc_deal(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    b0, b1 = LB("deal"); vg, vh = LV("deal")
    paste_c(img, bike_img(True), 560, 1230, 0.72)
    draw_char(img, "G", 820, 960, t, "det" if t < vh["start"] else "happy", 0.92, arms=(-20, -120) if vg["start"] < t < vg["end"] else (-20, 20))
    draw_char(img, "H", 250, 980, t, "sad" if t < vh["start"] else "det", 0.92, arms=(-20, 20) if t < b1["start"] else (-20, 100))
    if t < vg["start"] + 0.1: paste_c(img, bubble([("DENT KA", INK), ("Rs 500 KAB?", RED)], 46, tail="right"), 760, 380, eob((lt - 0.2) / 0.3))
    if vg["start"] + 0.4 < t: paste_c(img, pill("QIST: Rs 50 ROZ", 56, YEL), W / 2, 330, eob((t - vg["start"] - 0.4) / 0.3), rot=-3)
    if vg["start"] + 1.4 < t: paste_c(img, pill("+ KIRAYA Rs 100", 50, RED, WHITE), W / 2, 450, eob((t - vg["start"] - 1.4) / 0.3), rot=3)
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, emoji("🤝", 150), 540, 760, eob(k / 0.3))
        paste_c(img, pill("DEAL PAKKI!", 54, GRN, WHITE), 540, 600, eob((k - 0.3) / 0.3), rot=-4)

def sc_order(img, t, lt):
    img.alpha_composite(bg_office())
    b0, v, b1 = L("order")
    sky = eio((t - b1["start"]) / 1.0)
    if sky > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (30, 35, 60, int(110 * sky)))); clouds(img, t, sky, 150)
    paste_c(img, bike_img(True, True), 760, 1240, 0.62)
    draw_char(img, "H", 300, 990, t, "shock" if t < v["start"] else "happy", 0.9, arms=(-20, 110) if t < b1["start"] else (-20, 20), hold=hold_phone)
    if t < b1["start"]: paste_c(img, order_card(b0["start"] + 0.2, t), 640, 650, eob((t - b0["start"] - 0.1) / 0.3) * 0.95, rot=3)
    if t > word_t(v, "saalgirah", v["start"] + 1.2) - 0.1 and t < b1["start"]: paste_c(img, emoji("🎂", 130), 900, 380, eob((t - word_t(v, "saalgirah", v["start"] + 1.2) + 0.1) / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, pill("MAUSAM: BARISH 90%", 52, (60, 110, 220), WHITE), W / 2, 450, eob((k - 0.3) / 0.3), rot=-3)
        paste_c(img, emoji("⛈️", 140), 820, 620, eob((k - 0.6) / 0.3))
        paste_c(img, emoji("😬", 100), 420, 720, eob((k - 0.8) / 0.3))

def sc_rain(img, t, lt):
    img.alpha_composite(bg_road("day")); clouds(img, t, 1.0, 180)
    b0, v, b1 = L("rain")
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 8, 300, 1250); img.alpha_composite(lay)
    ride(img, 540, 1160, t, "shock" if t < b1["start"] else "det", 0.95, box=True, tilt=-3 * math.sin(t * 3), arms=(70, 38) if t < b1["start"] else (60, 150))
    heavy = eo((t - b0["start"] - 0.3) / 1.0)
    rain(img, t, int(20 + 80 * heavy), int(40 + 60 * heavy))
    fl = t - b0["start"] - 0.5
    if 0 < fl < 0.25: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - fl / 0.25)))))
    if fl > 0 and t < v["start"] + 0.2: paste_c(img, glow_text("KADAK!", "Anton-Regular.ttf", 140, YEL, (90, 160, 255)), W / 2, 380, eob(fl / 0.2), rot=-6)
    if t > word_t(v, "barish", v["start"] + 1.4) - 0.1: paste_c(img, glow_text("KARACHI KI BARISH!", "Anton-Regular.ttf", 100, WHITE, (60, 110, 220)), W / 2, 330, eob((t - word_t(v, "barish", v["start"] + 1.4) + 0.1) / 0.3), rot=-3)
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, pill("SHIRT SE DABBA DHAKO!", 50, YEL), W / 2, 500, eob(k / 0.3), rot=3)
        drips(img, 470, 760, t, 4)

def sc_flood(img, t, lt):
    img.alpha_composite(bg_road("day")); clouds(img, t, 1.0, 180)
    v, b0, b1 = L("flood")
    rise = eo((t - v["start"]) / 1.2)
    walk = 0 if t < b1["start"] else eio((t - b1["start"]) / 1.4)
    hx = lerp(380, 640, walk)
    draw_char(img, "H", hx - 170, 980 + 10 * math.sin(t * 5), t, "shock" if t < b0["start"] else ("sad" if t < b1["start"] else "det"), 0.9, arms=(-20, 70), hold=None)
    paste_c(img, bike_img(False, True), hx + 160, 1230 + 6 * math.sin(t * 3), 0.7)
    water(img, t, int(lerp(1330, 1150, rise)))
    rain(img, t, 80, 70)
    if t > word_t(v, "engine", v["start"] + 1.4) - 0.1 and t < b0["start"] + 0.2:
        paste_c(img, pill("ENGINE BAND!", 62, RED, WHITE), W / 2, 330, eob((t - word_t(v, "engine", v["start"] + 1.4) + 0.1) / 0.3), rot=-4)
        paste_c(img, pill("PHUT… PHUT… PHUSS", 42, WHITE, INK), 760, 860, eob((t - word_t(v, "engine", v["start"] + 1.4)) / 0.3), rot=5)
    if b0["start"] < t:   # chappal floats away (funny)
        k = t - b0["start"]
        paste_c(img, emoji("🩴", 110), lerp(hx - 120, 1250, eio(k / 2.4)), 1170 + 12 * math.sin(t * 6), 1.0, rot=20 * math.sin(t * 4))
        if t < b1["start"]:
            paste_c(img, glow_text("CHAPPAL BEH GAYI!", "Anton-Regular.ttf", 104, YEL, (230, 60, 70)), W / 2, 340, eob(k / 0.3), rot=-3)
            paste_c(img, emoji("😭", 100), 820, 560, eob((k - 0.3) / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, pill("2 KM PAIDAL… DHAKKA!", 52, YEL), W / 2, 340, eob(k / 0.3), rot=3)
        paste_c(img, pill("TIMER 06:40", 46, RED, WHITE), W / 2, 460, eob((k - 0.3) / 0.3))

def sc_vnote(img, t, lt):
    img.alpha_composite(bg_road("day")); clouds(img, t, 1.0, 180)
    va, b = L("vnote")
    draw_char(img, "H", 420, 980 + 10 * math.sin(t * 5), t, "shock" if t < b["start"] else "happy", 0.9, arms=(-20, 120), hold=hold_phone)
    paste_c(img, bike_img(False, True), 760, 1240, 0.62)
    water(img, t, 1150); rain(img, t, 80, 70)
    k = t - va["start"] + 0.2
    vn = Image.new("RGBA", (560, 150), (0, 0, 0, 0)); o = ImageDraw.Draw(vn)
    o.rounded_rectangle([0, 0, 559, 149], radius=40, fill=(225, 250, 215), outline=INK, width=6)
    o.ellipse([20, 25, 120, 125], fill=(230, 90, 140), outline=INK, width=4); o.text((70, 75), "A", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    for j in range(14): hh = 12 + 40 * abs(math.sin(j * 1.7 + (t * 6 if t < va["end"] else 0))); o.rounded_rectangle([150 + j * 24, 75 - hh / 2, 162 + j * 24, 75 + hh / 2], radius=5, fill=(40, 140, 90))
    paste_c(img, pill("AMMI KA VOICE NOTE", 40, (230, 90, 140), WHITE), W / 2, 330, eob(k / 0.3))
    paste_c(img, vn, W / 2, 450, eob(k / 0.3))
    if t > b["start"]:
        kb = t - b["start"]
        paste_c(img, glow_text("BAHAR HI HOON AMMI…", "Anton-Regular.ttf", 96, YEL, (230, 90, 140)), W / 2, 640, eob(kb / 0.3), rot=-3)
        paste_c(img, emoji("😅", 100), 860, 800, eob((kb - 0.3) / 0.3))

def sc_cake(img, t, lt):
    img.alpha_composite(bg_street("day"))
    d = ImageDraw.Draw(img); d.rectangle([0, 1180, W, H], fill=(110, 110, 120))
    d.polygon([(0, 360), (W, 360), (W - 40, 470), (40, 470)], fill=(40, 140, 110), outline=INK)   # shop awning
    for k in range(8): d.line([(60 + k * 130, 360), (50 + k * 130, 470)], fill=(250, 240, 220), width=10)
    b0, v, b1 = L("cake")
    opened = t > b0["start"] + 0.6
    draw_char(img, "H", 300, 980, t, "det" if not opened else "shock", 0.92, arms=(-20, 70))
    drips(img, 300, 700, t, 3)
    paste_c(img, cake_img(opened), 720, 1150, 1.05 if not opened else 1.15)
    if not opened: paste_c(img, pill("DHEERE… DHEERE…", 52, WHITE, INK), W / 2, 560, eob((t - b0["start"]) / 0.3), rot=-3)
    if opened and t < b1["start"] + 0.2:
        k = t - b0["start"] - 0.6
        paste_c(img, glow_text("CAKE KA HALWA!", "Anton-Regular.ttf", 112, WHITE, (230, 90, 140)), W / 2, 560, eob(k / 0.3), rot=-4)
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, pill("CAKE: Rs 1,200", 58, RED, WHITE), W / 2, 540, eob(k / 0.3), rot=-3)
        paste_c(img, pill("PAISE KATENGE?!", 54, YEL), W / 2, 660, eob((k - 0.35) / 0.3), rot=3)
        paste_c(img, emoji("😨", 110), 880, 820, eob((k - 0.6) / 0.3))
    rain(img, t, 60, 30)

def bg_flat_door(img, t, op):
    img.alpha_composite(grad((215, 205, 190), (180, 170, 160)))
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, H], fill=(150, 140, 130))
    d.rectangle([560, 360, 960, 1250], fill=(250, 220, 150), outline=INK, width=8)   # warm light inside
    d.rectangle([560, 360, 560 + 400 * (1 - 0.75 * op), 1250], fill=(120, 80, 60), outline=INK, width=6)
    d.rectangle([620, 290, 900, 345], fill=WHITE, outline=INK, width=4); d.text((760, 318), "FLAT 2-A", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")

def sc_tdoor(img, t, lt):
    b0, vh, vt = L("tdoor")
    op = eo((t - b0["start"] - 0.2) / 0.5); bg_flat_door(img, t, op)
    if op > 0.4: draw_char(img, "T", 780, 960, t, "shock" if t < vt["start"] else "happy", 0.92, arms=(-20, 20) if t < vt["end"] - 1.0 else (-20, -110))
    draw_char(img, "H", 280, 1000, t, "sad", 0.92, arms=(-20, 70))
    paste_c(img, cake_img(True), 330, 1260, 0.55)
    drips(img, 280, 720, t, 4)
    paste_c(img, pill("DING DONG", 46, YEL), 760, 230, eob((t - b0["start"]) / 0.25) if t < b0["end"] + 0.4 else 0)
    if op > 0.4 and t < vh["start"]: paste_c(img, pill("MASTER SALEEM • RETIRED TEACHER", 38, (150, 50, 70), WHITE), W / 2, 330, eob((t - b0["start"] - 0.6) / 0.3))
    if t > vt["start"] + 1.0:
        paste_c(img, emoji("☕", 100), 640, 700, eob((t - vt["start"] - 1.0) / 0.3))

@lru_cache(None)
def bg_troom():
    im = bg_room("eve").copy(); d = ImageDraw.Draw(im)
    d.rectangle([640, 330, 1020, 1100], fill=(120, 80, 50), outline=INK, width=8)   # bookshelf
    cols = [(200, 60, 70), (60, 110, 220), (40, 160, 110), (250, 200, 40), (150, 90, 160)]
    for r_ in range(4):
        d.line([(640, 520 + r_ * 190), (1020, 520 + r_ * 190)], fill=INK, width=8)
        for c_ in range(9): d.rectangle([660 + c_ * 38, 400 + r_ * 190, 690 + c_ * 38, 515 + r_ * 190], fill=cols[(r_ + c_) % 5], outline=INK, width=3)
    d.rectangle([90, 400, 470, 650], fill=(250, 245, 230), outline=INK, width=6)   # framed certificate
    d.text((280, 470), "BEST TEACHER", font=fnt("Anton-Regular.ttf", 44), fill=(150, 50, 70), anchor="mm"); d.text((280, 540), "1998", font=fnt("Anton-Regular.ttf", 50), fill=INK, anchor="mm")
    return im

def tip_card(k):
    c = Image.new("RGBA", (640, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 639, 399], radius=40, fill=WHITE, outline=INK, width=7)
    d.rectangle([7, 7, 632, 90], fill=(230, 60, 70)); d.text((320, 50), "TEZ DELIVERY • RATING", font=fnt("Poppins-Black.ttf", 32), fill=WHITE, anchor="mm")
    for j in range(5):
        cx, cy = 110 + j * 105, 170; on = k > j * 0.2
        pts = [(cx + math.cos(math.pi / 2 + m * math.pi / 5) * (44 if m % 2 == 0 else 19), cy - math.sin(math.pi / 2 + m * math.pi / 5) * (44 if m % 2 == 0 else 19)) for m in range(10)]
        d.polygon(pts, fill=(255, 200, 40) if on else (220, 220, 225), outline=INK)
    d.text((320, 262), '"Mehnati bacha hai."', font=fnt("Poppins-Black.ttf", 32), fill=INK, anchor="mm")
    d.text((320, 335), "TIP: + Rs 200", font=fnt("Anton-Regular.ttf", 60), fill=GRN, anchor="mm")
    return c

def sc_troom(img, t, lt):
    img.alpha_composite(bg_troom())
    b0, vt, vh, b1, v, b2 = L("troom")
    draw_char(img, "T", 780, 1000, t, "n" if t < vh["end"] else "shock", 0.92, arms=(-20, 20))
    draw_char(img, "H", 300, 1010, t, "sad" if t < v["start"] else "happy", 0.92, arms=(-20, 70) if t < b1["start"] else (-20, 20))
    d = ImageDraw.Draw(img); d.rounded_rectangle([190, 800, 410, 860], radius=28, fill=WHITE, outline=INK, width=5)   # towel on head
    for k in range(4): d.line([(220 + k * 55, 808), (220 + k * 55, 852)], fill=(200, 200, 210), width=5)
    paste_c(img, cup_img(), 470, 1110, 0.8)
    if t < vt["start"]: paste_c(img, pill("GARAM CHAI + TOWEL", 50, YEL), W / 2, 330, eob((lt - 0.2) / 0.3), rot=-3)
    if t > word_t(vh, "bayaasi", vh["start"] + 0.2) and t < v["start"]:
        k = t - word_t(vh, "bayaasi", vh["start"] + 0.2)
        paste_c(img, glow_text("82%?!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), 780, 400, eob(k / 0.3), rot=-5)
    if t > b1["start"] and t < v["start"]:
        paste_c(img, bubble([("CAKE KI FIKAR MAT KARO,", INK), ("MITHAAS WOHI HAI!", GRN)], 40, tail="right"), 650, 600, eob((t - b1["start"]) / 0.3))
    if t > v["start"] - 0.2:
        k = t - v["start"] + 0.2
        paste_c(img, tip_card(k), W / 2, 560, eob(k / 0.3) * 0.95, rot=-2)
    if t > b2["start"]:
        k = t - b2["start"]
        paste_c(img, pill('"KAL SUBAH AANA…"', 50, (150, 50, 70), WHITE), W / 2, 830, eob(k / 0.3), rot=3)
        paste_c(img, emoji("✉️", 100), 820, 880, eob((k - 0.3) / 0.3))

def chit_img():
    c = Image.new("RGBA", (440, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 439, 329], radius=12, fill=(250, 245, 225), outline=INK, width=6)
    for j, (tx, col) in enumerate([("KAL SUBAH 8 BAJE", RED), ("AANA. EK IMTIHAAN", INK), ("HAI. — M. SALEEM", (150, 50, 70))]):
        d.text((220, 70 + j * 90), tx, font=fnt("Poppins-Black.ttf", 34), fill=col, anchor="mm")
    return c

def msg_img():
    c = Image.new("RGBA", (440, 330), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 439, 329], radius=36, fill=(25, 25, 32), outline=INK, width=6)
    d.rounded_rectangle([20, 20, 419, 309], radius=22, fill=(225, 250, 215))
    d.text((220, 70), "MANAGER", font=fnt("Anton-Regular.ttf", 46), fill=(80, 110, 170), anchor="mm")
    d.text((220, 150), "KAL 8 BAJE DUTY.", font=fnt("Poppins-Black.ttf", 34), fill=INK, anchor="mm")
    d.text((220, 230), "LATE = NAUKRI KHATAM", font=fnt("Poppins-Black.ttf", 30), fill=RED, anchor="mm")
    return c

def sc_cliff(img, t, lt):
    img.alpha_composite(bg_ghafoor("night")); bulb_glow(img, 60)
    b0, v, b1, vo = L("cliff")
    pre = t < vo["start"] - 0.15
    paste_c(img, bike_img(True), 760, 1250, 0.6)
    draw_char(img, "H", W / 2, 1000, t, "n" if t < v["start"] else "shock", 0.9, arms=(-110, 110))
    if pre:
        paste_c(img, chit_img(), 270, 520, eob((t - b0["start"] - 0.1) / 0.3) * 0.95, rot=-5)
        if t > word_t(v, "duty", v["start"] + 2.0) - 0.4: paste_c(img, msg_img(), 810, 560, eob((t - word_t(v, "duty", v["start"] + 2.0) + 0.4) / 0.3) * 0.95, rot=5)
        if t > b1["start"]:
            k = t - b1["start"]
            clock(img, W / 2, 820, 8.0); paste_c(img, glow_text("DONO 8 BAJE?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 280, eob(k / 0.3), rot=-3)


# ======================= DAY 9+: FORK SIGNPOST, KICK-START, OFFICE BRIEFING, DOORSTEP TEST, HUNGER RUSH, STREET KID (reusable)
def signpost(img, x, y, left="IMTIHAAN", right="NAUKRI", hl=None):
    d = ImageDraw.Draw(img)
    d.rectangle([x - 16, y - 40, x + 16, 1185], fill=(120, 80, 50), outline=INK, width=5)
    for j, (txt, sd) in enumerate(((left, -1), (right, 1))):
        yy = y + j * 120; tw = fnt("Anton-Regular.ttf", 58).getlength(txt) + 70
        x0, x1 = (x - tw - 10, x + 30) if sd < 0 else (x - 30, x + tw + 10)
        tip = x0 - 45 if sd < 0 else x1 + 45
        col = (250, 245, 225) if hl != j else (255, 210, 60)
        pts = [(x0, yy), (x1, yy), (tip, yy + 45), (x1, yy + 90), (x0, yy + 90)] if sd > 0 else [(x1, yy), (x0, yy), (tip, yy + 45), (x0, yy + 90), (x1, yy + 90)]
        d.polygon(pts, fill=col, outline=INK); d.line(pts + [pts[0]], fill=INK, width=6)
        d.text(((x0 + x1) / 2, yy + 45), txt, font=fnt("Anton-Regular.ttf", 58), fill=INK if j == 0 else (180, 40, 50), anchor="mm")

def phone_card(title, rows, t0, t, col=(230, 60, 70), w=620):
    h = 150 + 82 * len(rows); c = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=40, fill=(25, 25, 32), outline=INK, width=8)
    d.rounded_rectangle([24, 24, w - 25, h - 25], radius=24, fill=WHITE)
    d.rectangle([24, 24, w - 25, 110], fill=col); d.text((w / 2, 67), title, font=fnt("Anton-Regular.ttf", 52), fill=WHITE, anchor="mm")
    for j, (tx, cc) in enumerate(rows):
        if t > t0 + 0.25 * j: d.text((w / 2, 165 + j * 82), tx, font=fnt("Poppins-Black.ttf", 34), fill=cc, anchor="mm")
    return c

def petrol_bottle():
    c = Image.new("RGBA", (120, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([10, 50, 110, 195], radius=20, fill=(240, 200, 60, 200), outline=INK, width=5)
    d.rectangle([40, 10, 80, 55], fill=(200, 50, 50), outline=INK, width=4); d.rectangle([20, 110, 100, 150], fill=WHITE, outline=INK, width=3)
    d.text((60, 130), "PETROL", font=fnt("Poppins-Black.ttf", 18), fill=INK, anchor="mm")
    return c
def hold_bottle(img, x, y, sc): paste_c(img, petrol_bottle(), x - 150 * sc, y + 170 * sc, sc, rot=10)

def sc_hook_fork(img, t, lt):
    img.alpha_composite(bg_road("day")); signpost(img, 540, 640, hl=int(lt * 2) % 2)
    look = math.sin(lt * 5)
    ride(img, 560, 1260, t, "shock", 0.9, bounce=False, tilt=look * 2)
    paste_c(img, pill("7:50 AM", 44, YEL), 200, 1120, 1.0, rot=-4)
    paste_c(img, glow_text("NAUKRI…", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), 540, 300, eob((lt - 0.2) / 0.35))
    paste_c(img, glow_text("YA IMTIHAAN?", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), 540, 440, eob((lt - 1.5) / 0.35) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
    paste_c(img, emoji("🤯" if lt > 2.4 else "😟", 100), 880, 940, eob((lt - 0.6) / 0.3))

def sc_kick(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    b0, b1, vg, vh, b2 = L("kick")
    paid = vh["start"] + 0.8
    kick_on = t < vg["start"]
    jolt = -abs(math.sin((t - b0["start"]) * math.pi / 0.42)) * 28 if kick_on else 0
    started = t > b2["start"]
    ride(img, 470, 1230 + jolt, t, "det" if kick_on else ("happy" if started else "sad"), 0.78, bounce=started, dent=True)
    draw_char(img, "G", 870, 960, t, "happy", 0.85, arms=(-20, 20) if t < vg["start"] else (-20, -110), laugh=vg["start"] < t < vg["start"] + 0.6 or (b1["start"] + 0.4 < t < vg["start"]),
              hold=hold_bottle if t > vg["start"] + 0.5 else None)
    if kick_on:
        n = int((t - b0["start"]) / 0.42)
        for j in range(min(n + 1, 4)):
            paste_c(img, pill(["KICK!", "KICK!!", "KICK!!!", "PHUSS…"][j], 48, YEL if j < 3 else WHITE, INK), 200 + (j % 2) * 220, 700 + j * 90, 1.0, rot=(-6, 5, -3, 4)[j])
        if t > b1["start"] + 0.3: paste_c(img, emoji("😤", 100), 640, 760, eob((t - b1["start"] - 0.3) / 0.3))
    if vg["start"] < t < vh["start"]:
        paste_c(img, pill("TANKI: KHAALI", 56, RED, WHITE), W / 2, 330, eob((t - vg["start"]) / 0.3), rot=-3)
    if t > vh["start"]:
        k = t - vh["start"]
        paste_c(img, pill("PETROL: -Rs 100", 58, RED, WHITE), W / 2, 330, eob(k / 0.3), rot=-3)
        if k < 1.2: paste_c(img, notes_img(100, 180), lerp(380, 760, eo(k / 0.8)), 960 - 80 * math.sin(min(1, k / 0.8) * math.pi), 0.8, rot=-8)
    if started:
        k = t - b2["start"]
        paste_c(img, pill("JEB: Rs 20", 58, WHITE, GRN), W / 2, 450, eob(k / 0.3), rot=3)
        paste_c(img, pill("PHAT-PHAT-PHAT!", 46, WHITE, INK), 470, 860, eob((k - 0.2) / 0.25) * (1 + 0.05 * math.sin(t * 30)), rot=4)
        dust(img, 220, 1330, t, 3, 0.8)

def sc_fork(img, t, lt):
    img.alpha_composite(bg_road("day"))
    b0, v, b1 = L("fork")
    go = t > b1["start"]
    signpost(img, 540, 600, hl=1 if t > word_t(v, "duty", v["start"] + 2.5) - 0.1 else None)
    bx = 560 if not go else lerp(560, 1400, eio((t - b1["start"] - 0.15) / 1.0))
    ride(img, bx, 1260, t, "sad" if t < v["start"] + 1.2 else "det", 0.9, bounce=go, tilt=-3 if go else 0)
    if go: dust(img, bx - 280, 1380, t, 3)
    clock(img, 170, 330, 7 + 52 / 60); paste_c(img, pill("7:52 AM", 40, YEL), 170, 460, 1.0)
    if not go:
        paste_c(img, chit_img(), 190, 920, eob((t - b0["start"] - 0.1) / 0.3) * 0.52, rot=-5)
        paste_c(img, msg_img(), 890, 920, eob((t - b0["start"] - 0.4) / 0.3) * 0.52, rot=5)
        if t > word_t(v, "dawai", v["start"] + 1.4) - 0.1: paste_c(img, emoji("💊", 90), 900, 760, eob((t - word_t(v, "dawai", v["start"] + 1.4) + 0.1) / 0.3))
    else:
        k = t - b1["start"]
        paste_c(img, glow_text("PEHLE DUTY!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 330, eob(k / 0.3), rot=-3)
        paste_c(img, pill("SORRY MASTER SAHAB…", 44, (150, 50, 70), WHITE), W / 2, 470, eob((k - 0.3) / 0.3) * (1 - eo((k - 0.9) / 0.3)), rot=-4)

def sc_briefing(img, t, lt):
    img.alpha_composite(bg_office())
    b0, b1, b2, vh, b3 = L("briefing")
    growl = b2["start"] < t < vh["end"]
    shake = math.sin(t * 70) * 8 if b2["start"] < t < b2["start"] + 0.7 else 0
    draw_char(img, "M", 790, 970, t, "det" if t < b2["start"] else ("shock" if t < b3["start"] else "happy"), 0.95, arms=(-20, -120) if b0["start"] < t < b2["start"] else (-20, 20),
              hold=clipboard, laugh=t > b3["start"])
    draw_char(img, "H", 290 + shake, 990, t, "det" if t < b2["start"] else ("shock" if t < vh["start"] else "happy"), 0.95, arms=(-20, 20) if t < b2["start"] else (-60, 40))
    if t < b2["start"]:
        paste_c(img, bubble([("AAJ 10 ORDER!", INK)], 52, tail="right"), 700, 600, eob((t - b0["start"] - 0.1) / 0.3))
        if t > b1["start"]: paste_c(img, pill("EK BHI LATE = BAHAR!", 56, RED, WHITE), W / 2, 790, eob((t - b1["start"]) / 0.3) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
    if growl:
        k = t - b2["start"]
        paste_c(img, glow_text("GRRRRRR…", "Anton-Regular.ttf", 120, YEL, (150, 90, 40)), 330 + shake, 620, eob(k / 0.25), rot=-6)
        paste_c(img, emoji("😳", 100), 900, 600, eob((k - 0.3) / 0.3))
    if t > b3["start"]:
        k = t - b3["start"]
        paste_c(img, pill("HAHAHA! CHALO, KAAM PE!", 50, YEL), W / 2, 620, eob(k / 0.3), rot=3)
        paste_c(img, emoji("😂", 100), 900, 470, eob((k - 0.2) / 0.3))

def sc_montage(img, t, lt):
    img.alpha_composite(bg_road("day"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 12, 300, 1300); img.alpha_composite(lay)
    b0, b1 = L("montage")
    ride(img, 520, 1200, t, "det", 0.95, box=True, dent=True, tilt=-3 * math.sin(t * 3))
    sparks(img, 470, 1360, t); dust(img, 220, 1330, t, 3)
    n = 1 if t < b1["start"] else 2
    paste_c(img, pill(f"ORDER {n}/10", 62, YEL), W / 2, 330, 1.0, rot=-3)
    for j, b in enumerate((b0, b1)):
        k = t - b["start"] - 0.45
        if k > 0 and t < b["end"] + 0.1:
            paste_c(img, pill("DELIVERED!", 56, GRN, WHITE), W / 2, 480, eob(k / 0.25), rot=4 - 8 * j)
            paste_c(img, emoji("📦", 100), 860, 640, eob(k / 0.25))
    clock(img, 170, 600, 8.5 + 0.8 * eio((t - b0["start"]) / 2.2))

def sc_order3(img, t, lt):
    img.alpha_composite(bg_road("day"))
    b0, v = L("order3")
    paste_c(img, bike_img(True, True), 760, 1240, 0.62)
    mt = word_t(v, "master", v["start"] + 1.6)
    draw_char(img, "H", 300, 990, t, "n" if t < mt else "shock", 0.9, arms=(-20, 110), hold=hold_phone)
    rows = [("DOOR: FLAT 2-A, PECHS", INK), ("NAAM: M. SALEEM", (150, 50, 70)), ("TIME: 20 MINUTE", RED)]
    paste_c(img, phone_card("ORDER 3/10", rows, b0["start"] + 0.2, t), 650, 640, eob((t - b0["start"] - 0.1) / 0.3) * 0.9, rot=3)
    if t > mt - 0.1:
        k = t - mt + 0.1
        paste_c(img, glow_text("MASTER SAHAB?!", "Anton-Regular.ttf", 112, YEL, (230, 60, 70)), W / 2, 300, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("😳", 110), 860, 980, eob((k - 0.2) / 0.3))

def qpaper_img(n_ans, ink_out=False, stamp=0.0, t=0.0):
    c = Image.new("RGBA", (760, 820), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 759, 819], radius=18, fill=(252, 250, 240), outline=INK, width=7)
    d.text((380, 62), "TEST • M. SALEEM", font=fnt("Anton-Regular.ttf", 54), fill=(150, 50, 70), anchor="mm")
    d.line([(40, 110), (720, 110)], fill=(150, 50, 70), width=5)
    qs = [("1)  15 x 12 =", "180"), ("2)  800 ka 25% =", "200"), ("3)  3/4 + 1/4 =", "1"), ("4)  144 ka square root =", "12"), ("5)  1200 ÷ 16 =", "75")]
    for j, (q, a) in enumerate(qs):
        y = 175 + j * 118
        d.text((50, y), q, font=fnt("Poppins-Black.ttf", 40), fill=INK, anchor="lm")
        qx = 60 + fnt("Poppins-Black.ttf", 40).getlength(q)
        if j < int(n_ans):
            d.text((qx + 10, y), a, font=fnt("Anton-Regular.ttf", 58), fill=(40, 70, 200), anchor="lm")
            if stamp > 0: d.line([(690, y - 5), (705, y + 20), (740, y - 30)], fill=(220, 40, 50), width=8)
        elif j == int(n_ans) and ink_out:
            d.line([(qx + 10, y + 5), (qx + 50, y - 2)], fill=(150, 170, 220), width=6)   # faded stroke: pen dried up
    if stamp > 0:
        st = Image.new("RGBA", (300, 200), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.ellipse([10, 10, 290, 190], outline=(220, 40, 50), width=12); sd.text((150, 100), "5/5", font=fnt("Anton-Regular.ttf", 110), fill=(220, 40, 50), anchor="mm")
        paste_c(c, st, 520, 690, eob(stamp / 0.3) * (1.6 - 0.6 * eo(stamp / 0.3)), rot=-12)
    return c

def sc_exam(img, t, lt):
    b0, vt, vh, vt2 = L("exam")
    op = eo((t - b0["start"] - 0.1) / 0.5); bg_flat_door(img, t, op)
    if op > 0.4: draw_char(img, "T", 780, 960, t, "shock" if t < vt["start"] + 0.6 else "det", 0.92, arms=(-20, 20) if t < vt["start"] + 1.0 else (-20, -120))
    draw_char(img, "H", 280, 1000, t, "shock" if t > vt["start"] + 0.8 else "n", 0.92, arms=(-20, 70))
    paste_c(img, bag_img(), 420, 1230, 0.5)
    paste_c(img, pill("DING DONG", 46, YEL), 760, 230, eob((t - b0["start"]) / 0.25) if t < b0["end"] + 0.3 else 0)
    pt = word_t(vt, "paanch", vt["start"] + 1.6)
    if t > pt - 0.1 and t < vh["start"] + 0.2: paste_c(img, pill("TEST: 5 SAWAAL • 5 MINUTE", 46, (150, 50, 70), WHITE), W / 2, 330, eob((t - pt + 0.1) / 0.3), rot=-3)
    if t > vh["start"]:
        paste_c(img, pill("ORDER TIMER: 14:00", 50, RED, WHITE), W / 2, 330, eob((t - vh["start"]) / 0.3), rot=3)
    if t > vt2["start"]:
        paste_c(img, glow_text("JALDI!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 520, eob((t - vt2["start"]) / 0.3), rot=-5)

def sc_paper(img, t, lt):
    img.alpha_composite(grad((245, 225, 190), (205, 175, 140)))
    b0, b1, b2, b3 = L("paper")
    span = b3["start"] - b0["start"]
    sec = int(300 - 230 * eio((min(t, b3["start"]) - b0["start"]) / span))
    if t < b1["start"]: n = 2 * eio((t - b0["start"] - 0.1) / 0.8)
    elif t < b2["start"]: n = 2
    else: n = 2 + 3 * eio((t - b2["start"] - 0.25) / 0.8)
    ink_out = b1["start"] + 0.2 < t < b2["start"] + 0.3
    stamp = max(0.0, t - b3["start"] - 0.1)
    paste_c(img, qpaper_img(n, ink_out, stamp, t), W / 2, 820, 1.0, rot=-1.5)
    paste_c(img, pill(f"TIMER {sec // 60:02d}:{sec % 60:02d}", 50, RED if sec < 120 else WHITE, WHITE if sec < 120 else INK), W / 2, 280, 1.0)
    draw_char(img, "H", 190, 1330, t, "det" if t < b1["start"] or t > b2["start"] else "shock", 0.72, arms=(-20, -60))
    draw_char(img, "T", 900, 1340, t, "n" if t < b3["start"] else "happy", 0.72, arms=(-20, 20) if not (b2["start"] < t < b2["start"] + 0.9) else (-120, 20))
    if ink_out:
        k = t - b1["start"] - 0.2
        paste_c(img, glow_text("INK KHATAM!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 1530, eob(k / 0.3) * (1 + 0.04 * math.sin(t * 20)), rot=-4)
        paste_c(img, emoji("🖊️", 110), 760, 1080, eob(k / 0.3), rot=20 * math.sin(t * 8)); paste_c(img, emoji("❌", 80), 800, 1040, eob((k - 0.3) / 0.3))
    if b2["start"] < t < b3["start"] + 0.1:
        k = t - b2["start"]
        pen = Image.new("RGBA", (300, 50), (0, 0, 0, 0)); pd = ImageDraw.Draw(pen)
        pd.rounded_rectangle([0, 10, 260, 40], radius=14, fill=(220, 170, 50), outline=INK, width=5); pd.polygon([(258, 14), (298, 25), (258, 36)], fill=INK)
        paste_c(img, pen, lerp(1100, 700, eo(k / 0.4)), 1150, 1.0, rot=25)
        paste_c(img, pill("LO, MERA KALAM!", 54, (150, 50, 70), WHITE), W / 2, 1530, eob(k / 0.3), rot=3)
    if t > b3["start"] + 0.3:
        paste_c(img, emoji("🎉", 110), 180, 470, eob((t - b3["start"] - 0.3) / 0.3)); paste_c(img, emoji("🎉", 110), 900, 470, eob((t - b3["start"] - 0.4) / 0.3))

def sc_result(img, t, lt):
    bg_flat_door(img, t, 1.0)
    vt, vh, b = L("result")
    run = t > b["start"] + 0.5
    draw_char(img, "T", 780, 960, t, "happy", 0.92, arms=(-20, -130) if t < vt["end"] else (-20, 20))
    hx = 280 if not run else lerp(280, -250, eio((t - b["start"] - 0.5) / 0.6))
    draw_char(img, "H", hx, 1000, t, "shock" if t < b["start"] else "happy", 0.92, arms=(-20, 20) if t < vh["start"] else (-150, 150))
    st = word_t(vt, "scholarship", vt["start"] + 1.3)
    if t > st - 0.1 and t < b["start"] + 0.2:
        paste_c(img, glow_text("SCHOLARSHIP?!", "Anton-Regular.ttf", 120, YEL, (90, 160, 255)), W / 2, 330, eob((t - st + 0.1) / 0.3), rot=-3)
        paste_c(img, emoji("🎓", 120), 540, 520, eob((t - st - 0.2) / 0.3))
    if t > vh["start"] + 0.3 and t < b["start"] + 0.2: paste_c(img, pill("COLLEGE KA SAPNA… WAPAS?", 46, WHITE, (150, 50, 70)), W / 2, 660, eob((t - vh["start"] - 0.3) / 0.3), rot=3)
    if t > b["start"]:
        k = t - b["start"]
        paste_c(img, pill("ORDER! 3 MINUTE BAAKI!", 56, RED, WHITE), W / 2, 330, eob(k / 0.3) * (1 + 0.04 * math.sin(t * 14)), rot=-3)
        paste_c(img, emoji("🏃", 110), 540, 560, eob((k - 0.3) / 0.3))

def sc_rush(img, t, lt):
    b0, v, b1, b2 = L("rush")
    dizzy = t > b1["start"]
    wob = math.sin(t * 6) * 4 * (1 if b1["start"] < t < b2["start"] + 0.3 else 0)
    img.alpha_composite(bg_road("day"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 14, 300, 1300); img.alpha_composite(lay)
    ride(img, 520, 1200, t, "det" if not dizzy else ("sad" if t < b2["start"] + 0.3 else "happy"), 0.95, box=True, dent=True, tilt=-3 * math.sin(t * 3) + wob)
    dust(img, 220, 1330, t, 3)
    q = eio((t - b0["start"]) / (b2["end"] - b0["start"]))
    n = min(10, 3 + int(q * 7.99))
    done = t > b2["start"] + 0.3
    paste_c(img, pill(f"ORDER {10 if done else n}/10", 62, GRN if done else YEL, WHITE if done else INK), W / 2, 330, 1.0, rot=-3)
    clock(img, 170, 560, 10 + 8 * q); paste_c(img, pill("6 PM" if done else "DOPEHAR", 40, YEL), 170, 690, 1.0)
    if t > word_t(v, "khaali", v["start"] + 1.2) - 0.1 and not dizzy:
        paste_c(img, pill("PET: KHAALI", 50, RED, WHITE), 820, 520, eob((t - word_t(v, "khaali", v["start"] + 1.2) + 0.1) / 0.3), rot=4)
    if b1["start"] < t < b2["start"] + 0.3:
        k = t - b1["start"]
        paste_c(img, glow_text("CHAKKAR…", "Anton-Regular.ttf", 120, WHITE, (150, 90, 200)), W / 2, 470, eob(k / 0.3), rot=wob)
        paste_c(img, emoji("😵", 110), 380, 700, eob((k - 0.2) / 0.3), rot=t * 120)
        if k < 0.9: img.alpha_composite(Image.new("RGBA", (W, H), (60, 30, 90, int(70 * math.sin(k / 0.9 * math.pi)))))
    if done:
        k = t - b2["start"] - 0.3
        paste_c(img, glow_text("10/10 DONE!", "Anton-Regular.ttf", 130, WHITE, (40, 190, 110)), W / 2, 480, eob(k / 0.3), rot=-3)

def biscuit_img(open_=False):
    c = Image.new("RGBA", (220, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    if not open_:
        d.rounded_rectangle([0, 10, 219, 110], radius=14, fill=(250, 200, 40), outline=INK, width=5)
        d.text((110, 45), "BISKUT", font=fnt("Anton-Regular.ttf", 40), fill=(180, 40, 50), anchor="mm"); d.text((110, 88), "Rs 20", font=fnt("Poppins-Black.ttf", 22), fill=INK, anchor="mm")
    else:
        for k in range(4): d.ellipse([10 + k * 50, 30, 70 + k * 50, 90], fill=(220, 160, 80), outline=INK, width=4)
    return c
def hold_biscuit(img, x, y, sc): paste_c(img, biscuit_img(), x + 150 * sc, y + 170 * sc, sc * 0.9, rot=-8)
def hold_half(img, x, y, sc): paste_c(img, biscuit_img(True), x + 150 * sc, y + 170 * sc, sc * 0.6, rot=-8)
def hold_half_l(img, x, y, sc): paste_c(img, biscuit_img(True), x - 150 * sc, y + 170 * sc, sc * 0.6, rot=8)

def kiosk(img):
    d = ImageDraw.Draw(img)
    d.rectangle([20, 760, 330, 1190], fill=(80, 120, 160), outline=INK, width=7)
    d.rectangle([10, 700, 340, 780], fill=(230, 60, 70), outline=INK, width=6); d.text((175, 740), "KHOKHA", font=fnt("Anton-Regular.ttf", 48), fill=WHITE, anchor="mm")
    for r_ in range(3):
        for c_ in range(4): d.rectangle([45 + c_ * 70, 810 + r_ * 70, 100 + c_ * 70, 860 + r_ * 70], fill=[(250, 200, 40), (230, 60, 70), (60, 150, 255), (40, 190, 110)][(r_ + c_) % 4], outline=INK, width=3)

def sc_end_kid(img, t, lt):
    img.alpha_composite(bg_street("dawn")); kiosk(img)
    b0, b1, v, b2 = L("end_kid")
    shared = t > word_t(v, "aadhe", v["start"] + 1.2) - 0.1
    kx = lerp(1250, 830, eo((t - b1["start"]) / 0.8))
    draw_char(img, "H", 460, 990, t, "n" if t < b1["start"] + 0.5 else ("det" if not shared else "happy"), 0.9,
              arms=(-20, 20) if t < b0["start"] + 0.3 else (-20, 100), hold=(hold_half if shared else (hold_biscuit if t > b0["start"] + 0.6 else None)))
    if t > b1["start"]:
        draw_char(img, "Z", kx, 1090, t, "sad" if not shared else "happy", 0.7, arms=(-20, 20) if not shared else (-90, 20), hold=hold_half_l if shared else None)
    if t < b1["start"]:
        k = t - b0["start"]
        if k < 0.9: paste_c(img, notes_img(20, 150), lerp(600, 200, eo(k / 0.6)), 1180 - 60 * math.sin(min(1, k / 0.6) * math.pi), 0.7, rot=-8)
        paste_c(img, pill("AAKHRI Rs 20", 54, RED, WHITE), W / 2, 330, eob(k / 0.3), rot=-3)
    if b1["start"] < t < v["start"] + 0.2: paste_c(img, emoji("🥺", 90), kx + 110, 760, eob((t - b1["start"] - 0.5) / 0.3))
    if shared:
        k = t - word_t(v, "aadhe", v["start"] + 1.2) + 0.1
        paste_c(img, pill("AADHA AADHA", 54, YEL), W / 2, 330, eob(k / 0.3), rot=3)
        paste_c(img, emoji("💛", 90), 650, 760, eob((k - 0.3) / 0.3) * (1 + 0.08 * math.sin(t * 6)))
    if t > b2["start"] - 0.4:
        paste_c(img, glow_text("AAJ BHI BACH GAYE", "Anton-Regular.ttf", 100, WHITE, (40, 190, 110)), W / 2, 480, eob((t - b2["start"] + 0.4) / 0.3), rot=-3)

def sc_cliff9(img, t, lt):
    img.alpha_composite(bg_street("night"))
    b0, v, b1, vo = L("cliff9")
    pre = t < vo["start"] - 0.15
    draw_char(img, "H", 300, 1000, t, "n" if t < v["start"] else "shock", 0.92, arms=(-20, 110), hold=hold_phone)
    if pre:
        rows = [("SCHOLARSHIP TEST: PARSON", INK), ("FORM FEE: Rs 1,000", RED), ("AAKHRI DIN: KAL!", (150, 50, 70))]
        fade = 1 - eo((t - b1["start"]) / 0.25) if t > b1["start"] else 1
        paste_c(img, phone_card("MASTER SALEEM", rows, b0["start"] + 0.2, t, (150, 50, 70), 640), 680, 620, eob((t - b0["start"] - 0.1) / 0.3) * 0.88 * max(0.01, fade), rot=3)
        if t > b1["start"]:
            k = t - b1["start"]
            paste_c(img, pill("JEB: Rs 0", 60, WHITE, RED), W / 2, 300, eob(k / 0.3), rot=-3)
            paste_c(img, glow_text("Rs 1,000", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 520, eob((k - 0.2) / 0.3), rot=-3)
            paste_c(img, glow_text("KAHAN SE?!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 690, eob((k - 0.3) / 0.3), rot=-3)


# ======================= DAY 10+: CALL INSET, SETH RAUF'S HOTEL, CHAI TRAY, PAY SCREEN (reusable)
def call_inset(img, who, cx, cy, t, mood="n", bg=((250, 225, 180), (230, 190, 150)), label="", k=1.0, arms=(-20, 20), laugh=False, hold=None):
    """Video-call style framed inset with a character (Ammi/Bilal/... on the phone)."""
    if k <= 0.01: return
    fw, fh = 440, 520
    cv = Image.new("RGBA", (fw, fh), (0, 0, 0, 0)); cv.alpha_composite(grad(bg[0], bg[1], fh).crop((0, 0, fw, fh)))
    draw_char(cv, who, fw / 2, 230, t, mood, 0.72, arms=arms, laugh=laugh, hold=hold)
    m = Image.new("L", (fw, fh), 0); ImageDraw.Draw(m).rounded_rectangle([0, 0, fw - 1, fh - 1], radius=40, fill=255)
    fr = Image.new("RGBA", (fw + 24, fh + 24), (0, 0, 0, 0)); fd = ImageDraw.Draw(fr)
    fd.rounded_rectangle([0, 0, fw + 23, fh + 23], radius=50, fill=(25, 25, 32), outline=INK, width=6)
    fr.paste(cv, (12, 12), m)
    if label:
        lb = pill(label, 30, NAMES[who][1], WHITE); fr.alpha_composite(lb, ((fr.width - lb.width) // 2, fr.height - lb.height - 22))
    paste_c(img, fr, cx, cy, k)

@lru_cache(None)
def bg_rauf(mode="night"):
    im = bg_dhaba(mode).copy(); d = ImageDraw.Draw(im)
    d.rounded_rectangle([250, 240, 830, 410], radius=20, fill=(30, 100, 70), outline=INK, width=8)
    d.text((540, 305), "SETH RAUF HOTEL", font=fnt("Anton-Regular.ttf", 74), fill=(255, 230, 120), anchor="mm")
    d.text((540, 375), "CHAI • PARATHA • KARACHI", font=fnt("Poppins-Black.ttf", 26), fill=WHITE, anchor="mm")
    return im

def helper_sign(img, x, y, sc=1.0, rot=4):
    c = Image.new("RGBA", (360, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.polygon([(6, 10), (354, 0), (350, 196), (0, 188)], fill=(205, 160, 105), outline=INK); d.line([(6, 10), (354, 0), (350, 196), (0, 188), (6, 10)], fill=INK, width=6)
    d.text((180, 70), "HELPER CHAHIYE", font=fnt("Anton-Regular.ttf", 46), fill=INK, anchor="mm")
    d.text((180, 140), "RAAT KI SHIFT", font=fnt("Poppins-Black.ttf", 32), fill=RED, anchor="mm")
    paste_c(img, c, x, y, sc, rot=rot)

def tray_cups(img, x, y, sc, n=6, gone=-1):
    d = ImageDraw.Draw(img)
    d.ellipse([x - 150 * sc, y - 20 * sc, x + 150 * sc, y + 24 * sc], fill=(200, 200, 210), outline=INK, width=5)
    for j in range(n):
        if j == gone: continue
        paste_c(img, cup_img(), x + (j - (n - 1) / 2) * 50 * sc, y - 38 * sc - (j % 2) * 6 * sc, sc * 0.62)

def pay_screen(state, sel=0.0):
    """state: pick | sent. sel: 0..1 highlight of the AMMI button."""
    c = Image.new("RGBA", (600, 860), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 599, 859], radius=56, fill=(25, 25, 32), outline=INK, width=8)
    d.rounded_rectangle([22, 22, 577, 837], radius=40, fill=(246, 248, 242))
    d.rectangle([22, 60, 577, 150], fill=(40, 150, 100)); d.rounded_rectangle([22, 22, 577, 100], radius=40, fill=(40, 150, 100))
    d.text((300, 100), "PAISE BHEJO", font=fnt("Anton-Regular.ttf", 58), fill=WHITE, anchor="mm")
    d.text((300, 205), "BALANCE", font=fnt("Poppins-Black.ttf", 30), fill=(120, 120, 130), anchor="mm")
    d.text((300, 275), "Rs 40" if state == "sent" else "Rs 1,040", font=fnt("Anton-Regular.ttf", 96), fill=RED if state == "sent" else (40, 140, 80), anchor="mm")
    for j, (lab, sub) in enumerate((("FORM FEE", "M. SALEEM"), ("AMMI", "ABBU KI DAWAI"))):
        y0 = 370 + j * 220
        on = j == 1 and (sel > 0.5 or state == "sent")
        col = (40, 190, 110) if on else (235, 236, 240)
        d.rounded_rectangle([60, y0, 540, y0 + 180], radius=30, fill=col, outline=INK, width=6)
        d.text((340, y0 + 70), lab, font=fnt("Anton-Regular.ttf", 64), fill=WHITE if on else INK, anchor="mm")
        d.text((340, y0 + 135), ("SENT!  Rs 1,000" if (on and state == "sent") else sub), font=fnt("Poppins-Black.ttf", 28), fill=WHITE if on else (120, 120, 130), anchor="mm")
        c.alpha_composite(emoji("🎓" if j == 0 else "💊", 90), (80, y0 + 45))
    return c

def sc_hook10(img, t, lt):
    img.alpha_composite(bg_street("dawn"))
    v, b = L("hook10")
    draw_char(img, "H", W / 2, 1000, t, "shock", 1.0, arms=(-20, 110), hold=hold_phone)
    paste_c(img, glow_text("Rs 1,000", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), W / 2, 300, eob((lt - 0.1) / 0.35) * (1 + 0.03 * math.sin(t * 10)), rot=-3)
    dt = word_t(v, "do", v["start"] + 1.6, exact=True)
    if t > dt - 0.15:
        k = t - dt + 0.15
        paste_c(img, pill("FORM FEE", 52, (150, 50, 70), WHITE), 260, 520, eob(k / 0.3), rot=-6)
        paste_c(img, pill("???", 52, RED, WHITE), 820, 520, eob((k - 0.3) / 0.3), rot=6)
        paste_c(img, emoji("🎓", 90), 260, 640, eob((k - 0.1) / 0.3)); paste_c(img, emoji("💊", 90), 820, 640, eob((k - 0.4) / 0.3))
    if t > b["start"]:
        k = t - b["start"]
        paste_c(img, pill("JEB: Rs 0", 64, WHITE, RED), W / 2, 760, eob(k / 0.3) * (1 + 0.04 * math.sin(t * 14)), rot=3)
        paste_c(img, emoji("😰", 100), 830, 900, eob((k - 0.2) / 0.3))

def sc_advance10(img, t, lt):
    img.alpha_composite(bg_office())
    b0, vh, b1, b2 = L("advance10")
    no = t > b1["start"]
    draw_char(img, "M", 790, 970, t, "n" if t < b1["start"] else "happy", 0.95, arms=(-20, -120) if b2["start"] < t else (-20, 20), hold=clipboard, laugh=b1["start"] < t < b2["start"] + 0.2)
    draw_char(img, "H", 290, 990, t, "n" if t < vh["start"] else ("det" if not no else "sad"), 0.95, arms=(-20, 20) if t < vh["start"] else (-60, 60))
    if t < vh["start"]:
        paste_c(img, pill("9 AM • TEZ DELIVERY", 46, YEL), W / 2, 560, eob((t - b0["start"]) / 0.3), rot=-3)
        paste_c(img, emoji("🙏", 100), 300, 650, eob((t - b0["start"] - 0.4) / 0.3))
    if vh["start"] - 0.1 < t < b1["start"] + 0.1:
        at = word_t(vh, "advance", vh["start"] + 1.6)
        if t > at - 0.1: paste_c(img, pill("ADVANCE: Rs 1,000?", 54, WHITE, INK), W / 2, 560, eob((t - at + 0.1) / 0.3), rot=-3)
    if no:
        k = t - b1["start"]
        paste_c(img, bubble([("ADVANCE?", INK), ("HAHAHA!", RED)], 54, tail="right"), 730, 560, eob(k / 0.3))
        paste_c(img, emoji("😂", 90), 950, 420, eob((k - 0.2) / 0.3))
    if t > b2["start"]:
        k = t - b2["start"]
        paste_c(img, pill("PEHLE MAHINA POORA KARO!", 48, RED, WHITE), W / 2, 230, eob(k / 0.3), rot=3)
        st = Image.new("RGBA", (360, 220), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([10, 10, 350, 210], radius=24, outline=RED, width=16); sd.text((180, 110), "NO", font=fnt("Anton-Regular.ttf", 150), fill=RED, anchor="mm")
        paste_c(img, st, 300, 610, eob((k - 0.15) / 0.25) * (1.5 - 0.5 * eo((k - 0.15) / 0.25)), rot=-14)

def sc_bilal10(img, t, lt):
    img.alpha_composite(bg_road("day"))
    b0, vl, vh, b1 = L("bilal10")
    cut = t > b1["start"]
    paste_c(img, bike_img(True, True), 260, 1250, 0.55)
    draw_char(img, "H", 300, 1000, t, "n" if t < vl["start"] + 1.0 else ("det" if t < b1["start"] + 0.5 else "sad"), 0.9, arms=(-20, 110), hold=hold_phone)
    kin = eob((t - b0["start"] - 0.1) / 0.35) * (1 - eo((t - b1["start"] - 0.15) / 0.3) if cut else 1)
    call_inset(img, "L", 770, 760, t, "happy", ((255, 220, 120), (250, 170, 80)), "BILAL • VIDEO CALL", kin, arms=(-20, -120) if t > vl["start"] else (-20, 20))
    if t < vl["start"]: paste_c(img, pill("RING RING…", 46, YEL), 770, 420, eob((t - b0["start"]) / 0.3) * (1 + 0.05 * math.sin(t * 25)), rot=-4)
    if vl["start"] < t < vh["start"] + 0.2:
        st = word_t(vl, "scheme", vl["start"] + 1.8)
        if t > st - 0.1:
            paste_c(img, pill("SCHEME 2.0: PAISE TRIPLE!", 44, (255, 130, 40), WHITE), W / 2, 330, eob((t - st + 0.1) / 0.3), rot=-3)
            paste_c(img, emoji("🤑", 100), 960, 470, eob((t - st) / 0.3))
    if t > vh["start"]:
        k = t - vh["start"]
        paste_c(img, glow_text("NO SCHEME!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 330 if not cut else 330, eob(k / 0.3), rot=-4)
    if cut:
        k = t - b1["start"]
        paste_c(img, pill("CALL CUT", 52, RED, WHITE), 770, 760, eob((k - 0.2) / 0.3), rot=5)
        paste_c(img, emoji("🤦", 110), 560, 620, eob((k - 0.3) / 0.3))

def sc_tips10(img, t, lt):
    img.alpha_composite(bg_road("day"))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 12, 300, 1300); img.alpha_composite(lay)
    bs = L("tips10")
    ride(img, 520, 1200, t, "det", 0.95, box=True, dent=True, tilt=-3 * math.sin(t * 3)); dust(img, 220, 1330, t, 3)
    j = max([i for i, b in enumerate(bs) if t >= b["start"] - 0.05] or [0])
    paste_c(img, pill(f"ORDER {(4, 7, 10)[j]}/10", 62, YEL), W / 2, 330, 1.0, rot=-3)
    k = t - bs[j]["start"] - 0.2
    if k > 0: paste_c(img, pill(f"TIP +Rs {(120, 170, 150)[j]}", 60, GRN, WHITE), W / 2, 470, eob(k / 0.25), rot=4 - 8 * (j % 2))
    if k > 0.15: paste_c(img, emoji(("🙂", "⭐", "🤩")[j], 100), 860, 640, eob((k - 0.15) / 0.25))
    clock(img, 170, 600, 10 + 8 * eio((t - bs[0]["start"]) / (bs[-1]["end"] - bs[0]["start"])))

def sc_call10(img, t, lt):
    img.alpha_composite(bg_street("dawn"))
    b0, va, vh, b1, v = L("call10")
    paste_c(img, bike_img(True, True), 260, 1250, 0.55)
    mood = "happy" if t < va["start"] + 0.3 else ("sad" if t < vh["start"] else ("det" if t < b1["start"] else "shock"))
    draw_char(img, "H", 300, 1000, t, mood, 0.9, arms=(-20, 110), hold=hold_phone)
    paste_c(img, pill("6 PM", 40, YEL), 140, 440, 1.0)
    if t < va["start"]:
        k = t - b0["start"]
        paste_c(img, pill("AMMI CALLING…", 50, (230, 90, 140), WHITE), 740, 560, eob(k / 0.3) * (1 + 0.05 * math.sin(t * 25)), rot=-4)
        paste_c(img, emoji("❤️", 90), 740, 700, eob((k - 0.2) / 0.3))
    if va["start"] - 0.2 < t < b1["start"] + 0.1:
        kin = eob((t - va["start"] + 0.2) / 0.35) * (1 - eo((t - b1["start"] + 0.2) / 0.3))
        call_inset(img, "A", 770, 720, t, "sad", ((240, 210, 170), (210, 170, 130)), "AMMI • LAHORE", kin)
        dt = word_t(va, "dawai", va["start"] + 1.5)
        if t > dt - 0.1: paste_c(img, pill("ABBU KI DAWAI: Rs 1,000", 46, RED, WHITE), W / 2, 330, eob((t - dt + 0.1) / 0.3), rot=-3)
        if t > dt: paste_c(img, emoji("💊", 90), 960, 450, eob((t - dt) / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        rows = [("FORM FEE      Rs 1,000", (150, 50, 70)), ("ABBU KI DAWAI  Rs 1,000", RED), ("JEB MEIN        Rs 440", (40, 140, 80))]
        card = phone_card("HISAAB", rows, b1["start"] + 0.1, t, (60, 110, 200), 660)
        paste_c(img, card, 650, 600, eob(k / 0.3) * 0.98, rot=3)
    if t > v["start"]:
        k = t - v["start"]; dt = word_t(v, "do", v["start"] + 1.4, exact=True)
        if t > dt - 0.1: paste_c(img, glow_text("Rs 2,000?!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 300, eob((t - dt + 0.1) / 0.3) * (1 + 0.03 * math.sin(t * 12)), rot=-3)

def sc_rauf10(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img, 70)
    b0, vr, vh = L("rauf10")
    helper_sign(img, 230, 820, 0.85, 5)
    hx = lerp(-150, 270, eo((t - b0["start"]) / 0.8))
    loud = vr["start"] < t < vr["end"]
    draw_char(img, "R", 790, 960 + (math.sin(t * 40) * 4 if loud else 0), t, "det" if t < vh["start"] else "happy", 1.0, arms=(-20, -130) if loud else (-20, 20))
    draw_char(img, "H", hx, 1010, t, "n" if t < vr["start"] else ("shock" if t < vh["start"] else "happy"), 0.9, arms=(-20, 20) if t < vh["start"] else (-20, 120))
    if t < vr["start"]: paste_c(img, pill("RAAT 9 BAJE", 46, YEL), W / 2, 560, eob((t - b0["start"] - 0.2) / 0.3), rot=-3)
    if loud or (vr["end"] <= t < vh["start"] + 0.1):
        k = t - vr["start"]
        paste_c(img, pill("RAAT KI SHIFT: Rs 500", 52, YEL), W / 2, 500, eob(k / 0.3), rot=-3)
        ct = word_t(vr, "cup", vr["start"] + 2.5)
        if t > ct - 0.1:
            paste_c(img, pill("CUP TOOTA = PAISE KATENGE!", 44, RED, WHITE), W / 2, 620, eob((t - ct + 0.1) / 0.3) * (1 + 0.04 * math.sin(t * 16)), rot=3)
            paste_c(img, emoji("☕", 90), 990, 720, eob((t - ct) / 0.3))
    if t > vh["start"]:
        k = t - vh["start"]
        paste_c(img, pill("DEAL!", 60, GRN, WHITE), W / 2, 600, eob((k - 0.2) / 0.3), rot=-4)
        paste_c(img, emoji("🤝", 110), W / 2, 740, eob((k - 0.4) / 0.3))

def sc_shift10(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img, 70)
    b0, b1, b2, b3, b4, vr = L("shift10")
    fall0 = b2["start"]; land = b3["start"] + 0.35
    hx, hy, sc_ = 360, 1000, 0.95
    shock = fall0 < t < land
    draw_char(img, "R", 860, 1010, t, "shock" if fall0 < t < b4["start"] else "happy", 0.85, arms=(-20, -140) if t > vr["start"] else (-20, 20),
              laugh=b4["start"] < t < vr["start"])
    tx, ty = hx + 160 * sc_, hy + 150 * sc_
    draw_char(img, "H", hx + math.sin(t * 7) * (8 if t < fall0 else 0), hy, t, "det" if t < fall0 else ("shock" if shock else "happy"), sc_, arms=(-20, 95))
    gone = 5 if t > fall0 else -1
    tray_cups(img, tx, ty, 1.0, 6, gone)
    clock(img, 170, 330, 21.5 + 4.5 * eio((t - b0["start"]) / (b2["start"] - b0["start"])))
    if t < fall0:   # orders fly in
        orders = [("10 CHAI!", YEL, 760, 470), ("4 PARATHA!", WHITE, 300, 560), ("JALDI KARO!", RED, 760, 640), ("2 DOODH PATTI!", YEL, 330, 420)]
        for j, (tx_, col, x_, y_) in enumerate(orders):
            kk = t - b0["start"] - j * 0.55
            if kk > 0: paste_c(img, pill(tx_, 44, col, WHITE if col == RED else INK), x_, y_, eob(kk / 0.25), rot=(-5, 4, -3, 6)[j])
        steam(img, tx, ty - 60, t, 3, 0.7)
    if fall0 <= t < land:   # the cup flips off the tray, spins high and drops
        q = (t - fall0) / (land - fall0)
        cx_ = lerp(tx + 125, hx, q); cy_ = lerp(ty - 40, hy - 250, q) - 420 * math.sin(q * math.pi)
        paste_c(img, cup_img(), cx_, cy_, 0.9, rot=q * 720)
        if t < b3["start"]:
            paste_c(img, glow_text("NAHIIII!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 300, eob((t - fall0) / 0.25), rot=-4)
            img.alpha_composite(Image.new("RGBA", (W, H), (20, 10, 40, int(60 * math.sin(min(1, (t - fall0) / 0.9) * math.pi)))))
            paste_c(img, pill("SLOW MOTION…", 40, WHITE), W / 2, 430, eob((t - fall0 - 0.2) / 0.25))
    if t >= land:   # lands on Hamid's head - not one drop spilled
        paste_c(img, cup_img(), hx, hy - 240 + 4 * math.sin(t * 6), 0.9, rot=3 * math.sin(t * 5))
        k = t - land
        paste_c(img, glow_text("LAHORE KI TRAINING!", "Anton-Regular.ttf", 96, YEL, (40, 190, 110)), W / 2, 300, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("😎", 90), hx + 150, hy - 260, eob((k - 0.2) / 0.3))
    if t > b4["start"]:
        k = t - b4["start"]
        paste_c(img, pill("EK BOOND BHI NAHI GIRI!", 44, WHITE, GRN), W / 2, 430, eob(k / 0.3), rot=3)
        for j in range(3): paste_c(img, emoji("👏", 70), 640 + j * 90, 640 + 15 * math.sin(t * 12 + j), eob((k - 0.1 * j) / 0.3))
    if t > vr["start"]:
        k = t - vr["start"]; st = word_t(vr, "sau", vr["start"] + 1.0)
        if t > st - 0.1 and t - st < 1.4: paste_c(img, notes_img(600, 200), lerp(840, 520, eo((t - st) / 0.7)), 760, 0.75, rot=-8)
        if t > st + 0.6: paste_c(img, pill("Rs 500 + Rs 100 INAAM", 46, GRN, WHITE), W / 2, 560, eob((t - st - 0.6) / 0.3), rot=-3)

def sc_choice10(img, t, lt):
    img.alpha_composite(bg_street("night"))
    b0, v, b1, b2 = L("choice10")
    sent = t > b1["start"] + 0.55
    draw_char(img, "H", 230, 1080, t, "n" if t < v["start"] else ("det" if not sent else ("sad" if t > b2["start"] else "det")), 0.85, arms=(-20, 110))
    sel = 1.0 if t > b1["start"] + 0.45 else 0.0
    paste_c(img, pay_screen("sent" if sent else "pick", sel), 680, 820, eob((t - b0["start"] - 0.05) / 0.3) * 0.9, rot=2)
    hrs = 23 + 58 / 60 + (2 / 60) * eio((t - b2["start"]) / 0.6)
    clock(img, 170, 330, hrs); paste_c(img, pill("12:00 AM" if t > b2["start"] + 0.5 else "11:58 PM", 40, YEL), 170, 460, 1.0)
    if b0["start"] < t < b1["start"]:   # finger hovers between the two buttons
        fy = 820 + 0 * math.sin(t * 3) ; fx = 680 + 130 * math.sin(t * 2.6)
        paste_c(img, emoji("👆", 110), fx + 120, 1120 + 40 * math.sin(t * 3.2), 1.0)
    if b1["start"] <= t:
        q = eo((t - b1["start"]) / 0.45); paste_c(img, emoji("👆", 110), 800, lerp(1120, 1020, q), 1.0 if t < b1["start"] + 0.9 else max(0.01, 1 - (t - b1["start"] - 0.9) / 0.3))
    if sent and t < b2["start"]:
        k = t - b1["start"] - 0.55
        paste_c(img, glow_text("DAWAI PEHLE.", "Anton-Regular.ttf", 120, WHITE, (40, 190, 110)), W / 2, 300, eob(k / 0.3), rot=-3)
    if t > b2["start"] + 0.4:
        k = t - b2["start"] - 0.4
        st = Image.new("RGBA", (760, 230), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([10, 10, 750, 220], radius=28, fill=(255, 255, 255, 220), outline=RED, width=14); sd.text((380, 115), "FORM: BAND", font=fnt("Anton-Regular.ttf", 130), fill=RED, anchor="mm")
        paste_c(img, st, 600, 540, eob(k / 0.25) * (1.4 - 0.4 * eo(k / 0.25)), rot=-10)

def sc_end10(img, t, lt):
    img.alpha_composite(bg_street("night"))
    v, b0, b1 = L("end10")
    draw_char(img, "H", 300, 1000, t, "sad" if t < word_t(v, "dawai", v["start"] + 1.2) else "happy", 0.92, arms=(-20, 110), hold=hold_phone)
    rows = [("DAWAI LE AAYE BETA.", INK), ("ABBU NE KHA LI.", (40, 140, 80)), ("JEETE RAHO ❤", (230, 90, 140))]
    rows = [(a.replace(" ❤", ""), c) for a, c in rows]
    paste_c(img, phone_card("AMMI", rows, v["start"] + 1.0, t, (230, 90, 140), 640), 690, 620, eob((t - v["start"] - 0.9) / 0.3) * 0.98, rot=3)
    if t > v["start"] + 1.6: paste_c(img, emoji("❤️", 80), 920, 860, eob((t - v["start"] - 1.6) / 0.3) * (1 + 0.08 * math.sin(t * 6)))
    if t > b0["start"] - 0.5:
        paste_c(img, glow_text("AAJ BHI BACH GAYE", "Anton-Regular.ttf", 100, WHITE, (40, 190, 110)), W / 2, 300, eob((t - b0["start"] + 0.5) / 0.3), rot=-3)
    if t > b1["start"]:
        paste_c(img, pill("JEB: Rs 40 • FORM: GAYA", 46, WHITE, INK), W / 2, 1230, eob((t - b1["start"]) / 0.3), rot=-2)

def sc_cliff10(img, t, lt):
    img.alpha_composite(bg_street("night"))
    b0, v, b1, vo = L("cliff10")
    draw_char(img, "H", 300, 1000, t, "n" if t < b0["start"] + 0.5 else "shock", 0.92, arms=(-20, 110), hold=hold_phone)
    paste_c(img, pill("12:07 AM", 40, YEL), 170, 300, 1.0)
    if t < vo["start"] - 0.15:
        rows = [("FORM MAINE BHAR DIYA.", (40, 140, 80)), ("KAL SUBAH 9 BAJE TEST.", INK), ("PAR EK SHART HAI…", RED)]
        paste_c(img, phone_card("MASTER SALEEM", rows, b0["start"] + 0.2, t, (150, 50, 70), 660), 680, 610, eob((t - b0["start"] - 0.05) / 0.3) * 0.98, rot=3)
        if t > b1["start"]:
            k = t - b1["start"]
            paste_c(img, glow_text("EK SHART?!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 300, eob(k / 0.3) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
            paste_c(img, emoji("🤔", 110), 860, 1000, eob((k - 0.2) / 0.3))

# ======================= DAY 11+: TEST CENTER, PRINT SHOP, CITY BUS, EXAM HALL (blackout), RESULT NOTICE BOARD (reusable)
@lru_cache(None)
def bg_center(mode="day"):
    im = bg_road(mode).copy(); d = ImageDraw.Draw(im)
    d.rectangle([40, 330, 700, 1180], fill=(235, 225, 200), outline=INK, width=8)
    d.rectangle([40, 330, 700, 500], fill=(40, 90, 160), outline=INK, width=8)
    d.text((370, 395), "SCHOLARSHIP", font=fnt("Anton-Regular.ttf", 84), fill=WHITE, anchor="mm")
    d.text((370, 465), "TEST CENTER • KARACHI", font=fnt("Poppins-Black.ttf", 30), fill=YEL, anchor="mm")
    for c_ in range(3): d.rectangle([90 + c_ * 200, 560, 210 + c_ * 200, 680], fill=(150, 200, 235), outline=INK, width=5)
    d.rectangle([230, 860, 520, 1180], fill=(90, 70, 60), outline=INK, width=6)   # gate
    for k in range(6): d.line([(250 + k * 50, 860), (250 + k * 50, 1180)], fill=INK, width=5)
    d.rectangle([740, 640, 1050, 1180], fill=(200, 110, 80), outline=INK, width=7)   # print shop
    d.rectangle([730, 580, 1060, 660], fill=YEL, outline=INK, width=6)
    d.text((895, 620), "PHOTOCOPY", font=fnt("Anton-Regular.ttf", 50), fill=INK, anchor="mm")
    d.rectangle([770, 700, 1020, 780], fill=WHITE, outline=INK, width=4)
    d.text((895, 740), "PRINT Rs 20", font=fnt("Poppins-Black.ttf", 34), fill=RED, anchor="mm")
    return im

@lru_cache(None)
def city_bus_img():
    im = bus_img().copy(); d = ImageDraw.Draw(im)
    d.rectangle([340, 190, 560, 236], fill=WHITE, outline=INK, width=4)
    d.text((450, 213), "ROUTE 11 • SADDAR", font=fnt("Poppins-Black.ttf", 24), fill=INK, anchor="mm")
    return im

@lru_cache(None)
def admit_card():
    c = Image.new("RGBA", (420, 280), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 419, 279], radius=16, fill=(252, 250, 240), outline=INK, width=6)
    d.rectangle([6, 6, 413, 70], fill=(40, 90, 160)); d.text((210, 38), "ADMIT CARD", font=fnt("Anton-Regular.ttf", 46), fill=WHITE, anchor="mm")
    d.rectangle([30, 100, 130, 230], fill=(200, 210, 225), outline=INK, width=4)
    d.text((270, 130), "HAMID", font=fnt("Anton-Regular.ttf", 50), fill=INK, anchor="mm")
    d.text((270, 195), "ROLL NO: 0011", font=fnt("Poppins-Black.ttf", 28), fill=(150, 50, 70), anchor="mm")
    return c

@lru_cache(None)
def bg_hall():
    im = grad((215, 200, 170), (190, 170, 140)).copy(); d = ImageDraw.Draw(im)
    d.rectangle([300, 230, 1000, 560], fill=(40, 70, 55), outline=(120, 80, 50), width=14)   # blackboard
    d.text((650, 330), "SCHOLARSHIP TEST", font=fnt("Anton-Regular.ttf", 66), fill=WHITE, anchor="mm")
    d.text((650, 430), "50 SAWAAL • 60 MINUTE", font=fnt("Poppins-Black.ttf", 36), fill=YEL, anchor="mm")
    d.rectangle([40, 300, 240, 700], fill=(170, 215, 245), outline=INK, width=8)   # window
    d.line([(140, 300), (140, 700)], fill=INK, width=6); d.line([(40, 500), (240, 500)], fill=INK, width=6)
    d.rectangle([0, 1180, W, H], fill=(150, 120, 95))
    for r_ in range(2):   # back rows of desks with other students
        y = 820 + r_ * 150
        for c_ in range(4):
            x = 140 + c_ * 250 + r_ * 60
            d.ellipse([x - 40, y - 90, x + 40, y - 10], fill=(70, 50, 40), outline=INK, width=4)
            d.rectangle([x - 90, y, x + 90, y + 40], fill=(150, 100, 60), outline=INK, width=4)
    return im

def front_desk(img, y=1230):
    d = ImageDraw.Draw(img)
    d.rectangle([180, y, 900, y + 70], fill=(170, 115, 70), outline=INK, width=7)
    d.rectangle([220, y + 70, 250, 1420], fill=(120, 80, 50), outline=INK, width=5); d.rectangle([830, y + 70, 860, 1420], fill=(120, 80, 50), outline=INK, width=5)

def answer_sheet(n):
    c = Image.new("RGBA", (360, 230), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 359, 229], fill=(252, 250, 240), outline=INK, width=5)
    for j in range(5):
        for k in range(10):
            on = j * 10 + k < n
            d.ellipse([22 + k * 33, 22 + j * 40, 46 + k * 33, 46 + j * 40], fill=(40, 70, 200) if on else (252, 250, 240), outline=INK, width=2)
    return c

@lru_cache(None)
def notice_board(hl=False):
    c = Image.new("RGBA", (820, 760), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 819, 759], fill=(150, 100, 60), outline=INK, width=8)
    d.rectangle([30, 30, 789, 729], fill=(250, 248, 238), outline=INK, width=4)
    d.text((410, 90), "RESULT • SCHOLARSHIP TEST", font=fnt("Anton-Regular.ttf", 52), fill=(40, 90, 160), anchor="mm")
    d.line([(60, 140), (760, 140)], fill=INK, width=4)
    rows = [("ALI RAZA", "94%"), ("SANA KHAN", "91%"), ("HAMID", "89%"), ("FAHAD MIRZA", "86%"), ("NIDA ASIF", "83%")]
    for j, (nm, p) in enumerate(rows):
        y = 200 + j * 90
        if hl and nm == "HAMID": d.rectangle([50, y - 38, 770, y + 38], fill=(255, 220, 80))
        d.text((90, y), nm, font=fnt("Poppins-Black.ttf", 42), fill=INK, anchor="lm")
        d.text((730, y), p, font=fnt("Anton-Regular.ttf", 54), fill=RED if nm == "HAMID" else INK, anchor="rm")
    d.text((410, 680), "SCHOLARSHIP: 90% YA ZYADA", font=fnt("Poppins-Black.ttf", 34), fill=(150, 50, 70), anchor="mm")
    return c

def sc_hook11(img, t, lt):
    img.alpha_composite(bg_street("dawn"))
    v, b = L("hook11")
    draw_char(img, "H", W / 2, 1000, t, "shock", 1.0, arms=(-20, 110), hold=hold_phone)
    paste_c(img, glow_text("90%", "Anton-Regular.ttf", 220, YEL, (230, 60, 70)), W / 2, 320, eob((lt - 0.1) / 0.35) * (1 + 0.03 * math.sin(t * 10)), rot=-3)
    ht = word_t(v, "hazaar", v["start"] + 1.4)
    if t > ht - 0.15:
        k = t - ht + 0.15
        paste_c(img, pill("YA Rs 1,000 KARZA!", 60, RED, WHITE), W / 2, 540, eob(k / 0.3), rot=3)
        paste_c(img, emoji("💸", 100), 880, 680, eob((k - 0.2) / 0.3))
    if t > b["start"]:
        k = t - b["start"]
        st = Image.new("RGBA", (520, 220), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([10, 10, 510, 210], radius=24, fill=(255, 255, 255, 220), outline=(150, 50, 70), width=14)
        sd.text((260, 112), "EK SHART", font=fnt("Anton-Regular.ttf", 120), fill=(150, 50, 70), anchor="mm")
        paste_c(img, st, 300, 720, eob(k / 0.25) * (1.4 - 0.4 * eo(k / 0.25)), rot=-10)
        paste_c(img, emoji("😰", 100), 830, 900, eob((k - 0.2) / 0.3))

def sc_shart11(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img, 70)
    b0, b1, vh, b2 = L("shart11")
    tray_cups(img, 820, 1150, 0.9, 5)
    clock(img, 170, 330, 6.0)
    if t < b1["start"]: paste_c(img, pill("SUBAH 6 BAJE", 40, YEL), 170, 460, 1.0)
    mood = "n" if t < b1["start"] else ("shock" if t < vh["start"] else ("det" if t < b2["start"] else "sad"))
    draw_char(img, "H", 300, 1000, t, mood, 0.92, arms=(-20, 110) if t < b2["start"] else (-20, 20), hold=hold_phone if t < b2["start"] else None)
    if t < b2["start"]:
        rows = [("SHART: 90% SE KAM AAYE…", INK), ("…TOH Rs 1,000 WAPAS!", RED), ("TEST: AAJ SUBAH 9 BAJE", (150, 50, 70))]
        paste_c(img, phone_card("MASTER SALEEM", rows, b0["start"] + 0.15, t, (150, 50, 70), 660), 680, 720, eob((t - b0["start"] - 0.05) / 0.3) * 0.95, rot=3)
    if b1["start"] < t < vh["start"] + 0.3:
        k = t - b1["start"]
        paste_c(img, glow_text("90% SE KAM = KARZA", "Anton-Regular.ttf", 96, YEL, (230, 60, 70)), W / 2, 470, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("😳", 100), 300, 700, eob((k - 0.2) / 0.3))
    if vh["start"] + 0.3 < t < b2["start"]:
        k = t - vh["start"] - 0.3
        paste_c(img, glow_text("MANZOOR!", "Anton-Regular.ttf", 120, WHITE, (40, 190, 110)), W / 2, 470, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("💪", 100), 120, 760, eob((k - 0.3) / 0.3))
    if t > b2["start"]:
        k = t - b2["start"]
        paste_c(img, pill("RAAT BHAR SHIFT", 54, (40, 110, 70), WHITE), W / 2, 520, eob(k / 0.3), rot=-3)
        paste_c(img, pill("NEEND: 0 GHANTE", 54, RED, WHITE), W / 2, 640, eob((k - 0.25) / 0.3), rot=3)
        paste_c(img, emoji("🥱", 110), 470, 820, eob((k - 0.4) / 0.3))

def sc_sleep11(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img, 70)
    b0, b1, vr, b2 = L("sleep11")
    up = t > b2["start"]
    if not up:
        draw_char(img, "H", 330, 1060, t, "sleep", 0.9, arms=(-60, 60)); zzz(img, 380, 820, t)
    else:
        k = t - b2["start"]
        hx = lerp(330, -300, eio((k - 0.6) / 0.6)); hy = 1000 - 120 * math.sin(min(1, k / 0.4) * math.pi)
        draw_char(img, "H", hx, hy, t, "shock", 0.9, arms=(-120, 120))
    d = ImageDraw.Draw(img); d.rectangle([80, 1230, 620, 1290], fill=(160, 110, 70), outline=INK, width=6)   # bench
    hrs = 6.08 + (8.25 - 6.08) * eio((t - b1["start"]) / 1.1) if t > b1["start"] else 6.08
    clock(img, 170, 330, hrs)
    if t < b1["start"]: paste_c(img, bubble([("BAS 5 MINUTE…", INK)], 44, tail="left"), 460, 560, eob((t - b0["start"]) / 0.3))
    if b1["start"] <= t < vr["start"]:
        k = t - b1["start"]
        paste_c(img, pill("2 GHANTE BAAD…", 56, WHITE), W / 2, 460, eob(k / 0.3), rot=-3)
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 220, 150, int(50 * eo(k / 1.0)))))
    if t > vr["start"] - 0.3:
        rx = lerp(1300, 820, eo((t - vr["start"] + 0.3) / 0.5)); loud = vr["start"] < t < vr["end"]
        draw_char(img, "R", rx, 980 + (math.sin(t * 40) * 4 if loud else 0), t, "det", 0.95, arms=(-20, -130) if loud else (-20, 20))
        if loud: paste_c(img, pill("AATH BAJ GAYE!", 56, RED, WHITE), W / 2, 460, eob((t - vr["start"]) / 0.3), rot=3)
    if up:
        k = t - b2["start"]
        paste_c(img, glow_text("8:15!!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 540, eob(k / 0.25), rot=-4)
        paste_c(img, pill("TEST 9 BAJE • 12 KM DOOR", 46, WHITE, RED), W / 2, 700, eob((k - 0.2) / 0.3), rot=3)
        paste_c(img, emoji("😱", 110), 560, 830, eob((k - 0.1) / 0.3))

def sc_ghafoor11(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    b0, vg, b1 = L("ghafoor11")
    paste_c(img, bike_img(True), 760, 1290, 0.55)
    hx = lerp(-200, 300, eo((t - b0["start"]) / 0.6))
    draw_char(img, "G", 790, 990, t, "det" if t > vg["start"] else "n", 0.92, arms=(-20, -120) if vg["start"] < t < vg["end"] else (-20, 20))
    draw_char(img, "H", hx, 1000, t, "det" if t < vg["start"] else ("shock" if t < b1["start"] else "sad"), 0.9, arms=(-20, 90) if t < vg["start"] else (-20, 20))
    if t < vg["start"]:
        paste_c(img, bubble([("CHACHA, BIKE DO!", INK), ("JALDI HAI!", RED)], 46, tail="left"), 440, 560, eob((t - b0["start"] - 0.3) / 0.3))
    if vg["start"] < t < b1["start"] + 0.1:
        k = t - vg["start"]
        paste_c(img, pill("PEHLE JURMANA: Rs 450", 50, RED, WHITE), W / 2, 330, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("😤", 100), 930, 720, eob((k - 0.2) / 0.3))
    if t > b1["start"]:
        k = t - b1["start"]
        paste_c(img, pill("JEB: Rs 40", 56, WHITE, RED), 300, 250, eob(k / 0.3), rot=-4)
        paste_c(img, pill("JURMANA: Rs 450", 56, RED, WHITE), 760, 370, eob((k - 0.2) / 0.3), rot=4)
        st = Image.new("RGBA", (560, 220), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
        sd.rounded_rectangle([10, 10, 550, 210], radius=24, fill=(255, 255, 255, 220), outline=RED, width=14); sd.text((280, 112), "NO BIKE", font=fnt("Anton-Regular.ttf", 120), fill=RED, anchor="mm")
        paste_c(img, st, W / 2, 680, eob((k - 0.45) / 0.25) * (1.4 - 0.4 * eo((k - 0.45) / 0.25)), rot=-8)

def sc_bus11(img, t, lt):
    img.alpha_composite(bg_road("day"))
    b0, b1, va, b2, vh, b3 = L("bus11")
    run = t > b3["start"]
    if not run:
        moving = t < b2["start"] or t > vh["start"] + 1.2
        if moving and t > b0["start"] + 0.8: lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 300, 900); img.alpha_composite(lay)
        if t > b2["start"]:   # jam: cars ahead
            for j, (cx_, col) in enumerate(((-60, (230, 60, 70)), (1120, (60, 110, 220)))): paste_c(img, car_img(col, j), cx_, 1230, 0.8)
        bx = lerp(1500, 520, eo((t - b0["start"]) / 0.8)); bob = math.sin(t * 9) * 5 if moving else 0
        paste_c(img, city_bus_img(), bx, 1010 + bob, 1.0)
        for j, who in enumerate(("C", "K", "X", "M", "C", "K")):   # packed windows
            paste_c(img, head(who, "open", 0, "n"), bx - 340 + j * 125, 900 + bob, 0.26)
        wheel(img, bx - 300, 1180 + bob * 0.3, t if moving else 0); wheel(img, bx + 250, 1180 + bob * 0.3, t if moving else 0)
        off = vh["start"] + 0.5 < t
        if not off: draw_char(img, "H", bx + 420, 870 + bob, t, "shock" if t < b1["start"] + 0.6 else ("happy" if va["start"] < t < b2["start"] else "det"), 0.5, arms=(-20, -150))
        else:
            k = t - vh["start"] - 0.5
            draw_char(img, "H", lerp(bx + 420, 760, eo(k / 0.4)), lerp(870, 1030, eo(k / 0.4)), t, "det", lerp(0.5, 0.8, eo(k / 0.4)), arms=(60, -60))
        if t < b1["start"]:
            k = t - b0["start"]
            paste_c(img, pill("KIRAYA: -Rs 30", 58, RED, WHITE), W / 2, 330, eob((k - 0.5) / 0.3), rot=-3)
        if b1["start"] <= t < va["start"]:
            k = t - b1["start"]
            paste_c(img, pill("BUS FULL… LATAK KE!", 56, YEL), W / 2, 330, eob(k / 0.3), rot=3)
            paste_c(img, emoji("😬", 100), 940, 560, eob((k - 0.2) / 0.3))
        if va["start"] - 0.2 < t < va["end"] + 0.3:
            kin = eob((t - va["start"] + 0.2) / 0.3) * (1 - eo((t - va["end"]) / 0.3) if t > va["end"] else 1)
            call_inset(img, "A", 540, 470, t, "happy", ((240, 210, 170), (210, 170, 130)), "AMMI • VOICE NOTE", kin * 0.85, arms=(-20, -100))
            if t > va["start"] + 1.2: paste_c(img, emoji("🤲", 90), 820, 330, eob((t - va["start"] - 1.2) / 0.3))
        if b2["start"] <= t < vh["start"] + 1.2:
            k = t - b2["start"]
            paste_c(img, glow_text("JAM!", "Anton-Regular.ttf", 160, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 16)), rot=-4)
            paste_c(img, pill("8:40 AM", 50, YEL), W / 2, 470, eob((k - 0.2) / 0.3))
            clock(img, 160, 620, 8 + 40 / 60)
    else:
        img.alpha_composite(bg_road("day"))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 14, 300, 1350); img.alpha_composite(lay)
        k = t - b3["start"]
        draw_char(img, "H", 540 + 20 * math.sin(t * 12), 1000 - abs(math.sin(t * 12)) * 30, t, "det", 1.0, arms=(-60 + 50 * math.sin(t * 12), 60 - 50 * math.sin(t * 12)))
        dust(img, 300, 1330, t, 3)
        paste_c(img, pill("BHAAG HAMID BHAAG!", 58, YEL), W / 2, 330, eob(k / 0.3), rot=-3)
        clock(img, 170, 520, 8 + 40 / 60 + 10 / 60 * eio(k / 1.2)); paste_c(img, pill("8:50", 40, RED, WHITE), 170, 650, 1.0)

def sc_gate11(img, t, lt):
    img.alpha_composite(bg_center("day"))
    b0, b1, vh, b2 = L("gate11")
    hx = lerp(-200, 260, eo((t - b0["start"]) / 0.6))
    guard_char(img, 560, 1000, t, 0.9, arm_up=t < b1["start"] + 0.5)
    mood = "det" if t < b0["start"] + 0.6 else ("shock" if t < b2["start"] else "sad")
    draw_char(img, "H", hx, 1010, t, mood, 0.88, arms=(-20, 110) if t > b1["start"] else (-20, 20), hold=hold_phone if t > b1["start"] else None)
    if t < b0["start"] + 1.0:
        for j in range(3): paste_c(img, emoji("💦", 50), hx + 120 + j * 30, 720 - ((t * 2 + j * 0.3) % 1) * -60, 1.0)
    if b0["start"] + 0.3 < t < vh["start"]:
        paste_c(img, bubble([("ADMIT CARD KA", INK), ("PRINT DIKHAO!", RED)], 46, tail="right"), 650, 520, eob((t - b0["start"] - 0.3) / 0.3))
    if b1["start"] < t < vh["start"] + 0.2:
        k = t - b1["start"]
        paste_c(img, pill("SIRF PHONE PE HAI…", 46, WHITE), 330, 230, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("👉", 90), 900, 820, eob((k - 0.4) / 0.3) * (1 + 0.1 * math.sin(t * 10)), rot=180)
    if vh["start"] < t < b2["start"]:
        k = t - vh["start"]
        paste_c(img, pill("PRINT: Rs 20", 54, YEL), 760, 210, eob(k / 0.3), rot=3)
        paste_c(img, pill("JEB: Rs 10", 54, RED, WHITE), 320, 300, eob((k - 0.6) / 0.3), rot=-3)
    if t > b2["start"]:
        k = t - b2["start"]
        clock(img, 900, 580, 8 + 55 / 60)
        paste_c(img, glow_text("5 MINUTE BAAQI!", "Anton-Regular.ttf", 110, WHITE, (230, 60, 70)), W / 2, 230, eob(k / 0.3) * (1 + 0.03 * math.sin(t * 14)), rot=-3)

def sc_kid11(img, t, lt):
    img.alpha_composite(bg_center("day"))
    b0, b1, vh, b2 = L("kid11")
    guard_char(img, 560, 1000, t, 0.9, arm_up=t < b2["start"] + 0.3)
    kx = lerp(1300, 880, eo((t - b0["start"]) / 0.7))
    given = t > b1["start"] + 0.5
    draw_char(img, "H", 260, 1010, t, "sad" if t < b0["start"] + 0.5 else ("shock" if not given else "happy"), 0.88, arms=(-20, 20) if not given else (-20, 90))
    draw_char(img, "Z", kx, 1100, t, "happy", 0.7, arms=(-20, -100) if t < b1["start"] else (-90, 20))
    if t < b1["start"]:
        paste_c(img, bubble([("BHAIYAAA!", (230, 130, 50))], 54, tail="right"), kx - 120, 640, eob((t - b0["start"] - 0.2) / 0.3))
    if b1["start"] <= t < vh["start"] + 0.3:
        k = t - b1["start"]
        paste_c(img, emoji("🪙", 80), lerp(kx - 120, 400, eo(k / 0.5)), 1050 - 120 * math.sin(min(1, k / 0.5) * math.pi), 1.0)
        paste_c(img, pill("+Rs 10", 64, GRN, WHITE), W / 2, 230, eob((k - 0.4) / 0.3), rot=-3)
    if t > vh["start"] and t < b2["start"]:
        bt = word_t(vh, "biscuit", vh["start"] + 1.3)
        paste_c(img, pill("WOHI BACHA!", 58, (230, 130, 50), WHITE), W / 2, 200, eob((t - vh["start"]) / 0.3), rot=3)
        if t > bt - 0.1:
            paste_c(img, pill("BISCUIT KA BADLA", 50, YEL), W / 2, 300, eob((t - bt + 0.1) / 0.3), rot=-3)
            paste_c(img, emoji("💛", 90), kx, 760, eob((t - bt) / 0.3) * (1 + 0.08 * math.sin(t * 6)))
    if t > b2["start"]:
        k = t - b2["start"]
        paste_c(img, admit_card(), 300, 640, eob(k / 0.3) * 0.95, rot=-5)
        clock(img, 900, 580, 8 + 59 / 60); paste_c(img, pill("8:59", 44, YEL), 900, 710, 1.0)
        paste_c(img, glow_text("ANDAR!", "Anton-Regular.ttf", 150, YEL, (40, 190, 110)), W / 2, 260, eob((k - 0.3) / 0.3), rot=-3)

def sc_hall11(img, t, lt):
    b0, b1, b2, vh, b3, b4 = L("hall11")
    dark = b2["start"] < t
    img.alpha_composite(bg_hall())
    fan(img, 540, 160, t if not dark else 1.0, (120, 120, 130))
    cnt = (0 if t < b1["start"] else 24 * eio((t - b1["start"]) / 1.1)) if t < vh["start"] else (24 + 8 * eio((t - vh["start"]) / 1.5) if t < b3["start"] else (32 + 18 * eio((t - b3["start"]) / 1.1)))
    if dark:   # blackout + window light on Hamid's desk
        img.alpha_composite(Image.new("RGBA", (W, H), (10, 10, 30, int(170 * eo((t - b2["start"]) / 0.2)))))
        if t > vh["start"]:
            g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).polygon([(40, 300), (240, 300), (900, 1300), (200, 1400)], fill=(255, 240, 190, 70))
            img.alpha_composite(g.filter(ImageFilter.GaussianBlur(30)))
            ImageDraw.Draw(img).rectangle([40, 300, 240, 700], fill=(200, 230, 250), outline=INK, width=8)
    hx = 540 if t < vh["start"] else lerp(540, 420, eo((t - vh["start"]) / 0.6))
    mood = "det" if t < b2["start"] else ("shock" if t < vh["start"] else "det")
    wr = math.sin(t * 18) * 15 if (b1["start"] < t < b2["start"] or t > vh["start"]) and t < b4["start"] else 0
    draw_char(img, "H", hx, 1000, t, mood, 0.95, arms=(-30, -40 + wr))
    front_desk(img); paste_c(img, answer_sheet(int(cnt)), 640, 1225, 0.62, rot=-2)
    clock(img, 900, 680, 9 + 50 / 60 * eio((t - b0["start"]) / (b4["start"] - b0["start"] + 0.5)))
    paste_c(img, pill(f"{int(cnt)}/50", 56, GRN if cnt >= 50 else WHITE, WHITE if cnt >= 50 else INK), 900, 830, 1.0)
    if t < b1["start"]: paste_c(img, pill("PAPER SHURU!", 56, YEL), W / 2, 620, eob((t - b0["start"] - 0.2) / 0.3), rot=-3)
    if b1["start"] < t < b2["start"]: paste_c(img, emoji("✍️", 100), 760, 1130, 1.0, rot=10 * math.sin(t * 14))
    if b2["start"] < t < vh["start"] + 0.3:
        k = t - b2["start"]
        paste_c(img, glow_text("BIJLI GAYI!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 420, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 16)), rot=-4)
        paste_c(img, pill("PANKHA BAND • ANDHERA", 46, RED, WHITE), W / 2, 580, eob((k - 0.3) / 0.3), rot=3)
    if b3["start"] < t < b4["start"]:
        k = t - b3["start"]
        paste_c(img, pill("KHIDKI KI ROSHNI", 54, YEL), W / 2, 420, eob(k / 0.3), rot=-3)
        for j in range(3): paste_c(img, emoji("💦", 50), hx - 120 + j * 110, 760 + ((t * 1.5 + j * 0.33) % 1) * 80, 1.0)
    if t > b4["start"]:
        k = t - b4["start"]
        paste_c(img, glow_text("TIME UP!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 420, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🔔", 100), 860, 470, eob((k - 0.1) / 0.3), rot=15 * math.sin(t * 20))

def sc_end11(img, t, lt):
    img.alpha_composite(bg_center("day"))
    vt, vh, b0, v, b1 = L("end11")
    draw_char(img, "T", 790, 990, t, "happy" if t > vh["end"] else "n", 0.92, arms=(-20, 20) if t < b0["start"] else (-140, 20))
    draw_char(img, "H", 300, 1010, t, "sad" if t < vh["start"] else "happy", 0.9, arms=(-20, 20))
    if t < vh["start"]: paste_c(img, pill("PAPER KHATAM", 50, YEL), W / 2, 230, eob((t - vt["start"]) / 0.3), rot=-3)
    if vh["start"] < t < b0["start"]:
        paste_c(img, emoji("💪", 100), 300, 680, eob((t - vh["start"] - 0.5) / 0.3))
    if b0["start"] < t < v["start"] - 0.2:
        k = t - b0["start"]
        paste_c(img, pill("RESULT: SHAAM 6 BAJE", 50, (150, 50, 70), WHITE), W / 2, 230, eob(k / 0.3), rot=3)
        paste_c(img, emoji("🤞", 90), 560, 760, eob((k - 0.3) / 0.3))
    if t > v["start"] - 0.2:
        paste_c(img, glow_text("AAJ BHI BACH GAYE", "Anton-Regular.ttf", 100, WHITE, (40, 190, 110)), W / 2, 240, eob((t - v["start"] + 0.2) / 0.3), rot=-3)
    if t > b1["start"]:
        paste_c(img, pill("JEB: Rs 0 • TEST: DE DIYA", 46, WHITE, INK), W / 2, 1300, eob((t - b1["start"]) / 0.3), rot=-2)

def sc_cliff11(img, t, lt):
    img.alpha_composite(bg_center("day")); img.alpha_composite(Image.new("RGBA", (W, H), (120, 60, 40, 90)))
    b0, b1, v, b2, vo = L("cliff11")
    hl = t > b1["start"]
    paste_c(img, notice_board(hl), 600, 700, eob((t - b0["start"]) / 0.35) * 0.95)
    draw_char(img, "H", 220, 1150, t, "n" if t < b1["start"] else "shock", 0.75, arms=(-20, -150) if t < b1["start"] + 0.3 else (-20, 20))
    if t < v["start"]: paste_c(img, pill("SHAAM 6 BAJE", 40, YEL), 880, 1180, 1.0)
    if t < b1["start"]:
        fy = 520 + 180 * eio((t - b0["start"] - 0.3) / 0.9)
        paste_c(img, emoji("👆", 90), 900, fy, 1.0, rot=90)
    if hl and t < vo["start"] - 0.15:
        k = t - b1["start"]
        paste_c(img, glow_text("89%?!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 230, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        if t > v["start"]:
            k2 = t - v["start"]
            paste_c(img, pill("SHART: 90%", 56, WHITE, (150, 50, 70)), 560, 1180, eob(k2 / 0.3), rot=3)
            paste_c(img, pill("Rs 1,000 KARZA?", 56, RED, WHITE), 640, 1300, eob((k2 - 0.5) / 0.3), rot=-3)
        if t > b2["start"]: paste_c(img, emoji("😨", 110), 400, 1000, eob((t - b2["start"]) / 0.3))

# ======================= DAY 12: Ek Number Kam (karza + no bike, Rauf's day shift, chase, Saleem's tuition deal, bike back, recheck call)
def hold_notes550(img, x, y, sc): paste_c(img, notes_img(550, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def hold_notes450(img, x, y, sc): paste_c(img, notes_img(450, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def stamp(img, txt, x, y, k, col=RED, rot=-10, size=120):
    f = fnt("Anton-Regular.ttf", size); tw = int(f.getlength(txt)) + 80
    st = Image.new("RGBA", (tw, size + 100), (0, 0, 0, 0)); sd = ImageDraw.Draw(st)
    sd.rounded_rectangle([10, 10, tw - 10, size + 90], radius=24, fill=(255, 255, 255, 220), outline=col, width=14)
    sd.text((tw / 2, (size + 100) / 2), txt, font=f, fill=col, anchor="mm")
    paste_c(img, st, x, y, eob(k / 0.25) * (1.4 - 0.4 * eo(k / 0.25)), rot=rot)

def sc_hook12(img, t, lt):
    img.alpha_composite(bg_center("day")); img.alpha_composite(Image.new("RGBA", (W, H), (120, 60, 40, 70)))
    v, b = L("hook12")
    paste_c(img, notice_board(True), 600, 760, 0.8)
    draw_char(img, "H", 200, 1150, t, "shock", 0.75, arms=(-20, 20))
    paste_c(img, glow_text("89%", "Anton-Regular.ttf", 210, YEL, (230, 60, 70)), W / 2, 300, eob((lt - 0.1) / 0.35) * (1 + 0.03 * math.sin(t * 10)), rot=-3)
    ht = word_t(v, "hazaar", v["start"] + 1.4)
    if t > ht - 0.15:
        k = t - ht + 0.15
        paste_c(img, pill("Rs 1,000 KA KARZA!", 60, RED, WHITE), W / 2, 470, eob(k / 0.3), rot=3)
        paste_c(img, emoji("💸", 100), 900, 1180, eob((k - 0.2) / 0.3))
    if t > b["start"]:
        stamp(img, "EK NUMBER KAM", W / 2, 1270, t - b["start"], (150, 50, 70), -6, 100)
        paste_c(img, emoji("😰", 100), 360, 960, eob((t - b["start"] - 0.2) / 0.3))

def sc_msg12(img, t, lt):
    img.alpha_composite(bg_rauf("day"))
    b0, b1, vh, b2 = L("msg12")
    mood = "n" if t < b0["start"] + 0.5 else ("shock" if t < b2["start"] else "sad")
    draw_char(img, "H", 540 if t > vh["start"] else 300, 1010, t, mood, 0.9, arms=(-20, 110) if t < b2["start"] else (-20, 20), hold=hold_phone if t < b2["start"] else None)
    if t < vh["start"]:
        rows = [("SHART YAAD HAI?", INK), ("Rs 1,000 WAPAS…", RED), ("…ITWAAR TAK", (150, 50, 70))]
        c1 = phone_card("MASTER SALEEM", rows, b0["start"] + 0.15, t, (150, 50, 70), 620)
        if t < b1["start"]: paste_c(img, c1, 700, 640, eob((t - b0["start"] - 0.05) / 0.3) * 0.95, rot=3)
        else:
            rows2 = [("BIKE KE BINA DUTY NAHI!", INK), ("KAL TAK BIKE LAO…", RED), ("…WARNA NAUKRI KHATAM", RED)]
            paste_c(img, phone_card("TEZ DELIVERY", rows2, b1["start"] + 0.15, t, (40, 90, 200), 660), 700, 680, eob((t - b1["start"] - 0.05) / 0.3) * 0.95, rot=-3)
            paste_c(img, emoji("📳", 90), 250, 560, 1.0, rot=10 * math.sin(t * 30))
    elif t < b2["start"]:
        k = t - vh["start"]
        paste_c(img, pill("KARZA", 64, (150, 50, 70), WHITE), 230, 540, eob(k / 0.3), rot=-6)
        paste_c(img, pill("NAUKRI", 64, (40, 90, 200), WHITE), 850, 520, eob((k - 0.6) / 0.3), rot=6)
        paste_c(img, emoji("😵", 100), 540, 640, eob((k - 1.0) / 0.3))
    else:
        k = t - b2["start"]
        paste_c(img, pill("KARZA      Rs 1,000", 50, WHITE), W / 2, 470, eob(k / 0.3), rot=-2)
        paste_c(img, pill("+ JURMANA  Rs 450", 50, WHITE, RED), W / 2, 565, eob((k - 0.25) / 0.3), rot=2)
        paste_c(img, glow_text("= Rs 1,450", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 690, eob((k - 0.5) / 0.3), rot=-3)
        paste_c(img, pill("JEB: Rs 0", 56, RED, WHITE), 860, 860, eob((k - 0.8) / 0.3), rot=4)

def sc_rauf12(img, t, lt):
    img.alpha_composite(bg_rauf("day"))
    b0, vr, b1, b2, b3 = L("rauf12")
    loud = vr["start"] < t < vr["end"]
    rush = t > b1["start"]
    if rush:   # customer at a table on the right (he will run later)
        d = ImageDraw.Draw(img)
        draw_char(img, "K", 880, 1060, t, "happy", 0.7, arms=(-20, -60))
        d.rectangle([720, 1180, 1060, 1215], fill=(160, 110, 70), outline=INK, width=6); paste_c(img, cup_img(), 820, 1150, 0.6)
        paste_c(img, emoji("🍛", 70), 950, 1150, 1.0)
    if not rush:
        draw_char(img, "R", 790, 960 + (math.sin(t * 40) * 4 if loud else 0), t, "det", 1.0, arms=(-20, -130) if loud else (-20, 20))
        hx = lerp(-150, 270, eo((t - b0["start"]) / 0.7))
        draw_char(img, "H", hx, 1010, t, "det" if t < vr["start"] else "shock", 0.9, arms=(-20, 20))
        if t < vr["start"]: paste_c(img, bubble([("SETH JI…", INK), ("DIN KI SHIFT?", RED)], 46, tail="left"), 450, 560, eob((t - b0["start"] - 0.3) / 0.3))
        if t > vr["start"]:
            k = t - vr["start"]
            paste_c(img, pill("DIN KI SHIFT: Rs 500", 52, YEL), W / 2, 480, eob(k / 0.3), rot=-3)
            tt = word_t(vr, "toota", vr["start"] + 2.2)
            if t > tt - 0.1: paste_c(img, pill("TOOTA = KATEGA!", 50, RED, WHITE), W / 2, 600, eob((t - tt + 0.1) / 0.3) * (1 + 0.04 * math.sin(t * 16)), rot=3)
    else:
        wob = 0 if t < b2["start"] or t > b3["start"] else 14 * math.sin(t * 18)
        hx = 330 + 60 * math.sin(t * 3.2) if t < b2["start"] else 330
        draw_char(img, "H", hx, 1010, t, "det" if t < b2["start"] else ("shock" if t < b3["start"] else "happy"), 0.9, arms=(-20, -110))
        tray_cups(img, hx + 10 + wob, 590 + abs(wob) * 0.5, 0.9, 6)
        if t < b2["start"]:
            k = t - b1["start"]
            paste_c(img, glow_text("LUNCH RUSH!", "Anton-Regular.ttf", 130, WHITE, (230, 120, 40)), W / 2, 490, eob(k / 0.25), rot=-3)
            for j, e in enumerate(("🍛", "☕", "🫓")): paste_c(img, emoji(e, 70), 700 + j * 130, 620 + 20 * math.sin(t * 6 + j), eob((k - 0.2 - j * 0.15) / 0.3))
        elif t < b3["start"]:
            k = t - b2["start"]
            paste_c(img, pill("TRAY HIL GAYI!", 60, RED, WHITE), W / 2, 480, eob(k / 0.25) * (1 + 0.05 * math.sin(t * 20)), rot=4)
            paste_c(img, emoji("😬", 100), 580, 760, eob((k - 0.2) / 0.3))
        else:
            k = t - b3["start"]
            paste_c(img, pill("12 TABLE • 40 CHAI", 52, YEL), W / 2, 470, eob(k / 0.3), rot=-3)
            paste_c(img, pill("1 HAMID", 60, (40, 110, 70), WHITE), 760, 580, eob((k - 0.3) / 0.3), rot=3)

def sc_chase12(img, t, lt):
    b0, vr, b1, vh, b2, b3, b4, b5 = L("chase12")
    if t < b1["start"]:
        img.alpha_composite(bg_rauf("day"))
        kx = lerp(880, 1300, eio((t - b0["start"] - 0.4) / 0.7))
        draw_char(img, "K", kx, 1010, t, "det", 0.85, arms=(60, -60))
        d = ImageDraw.Draw(img); d.rectangle([720, 1180, 1060, 1215], fill=(160, 110, 70), outline=INK, width=6)
        paste_c(img, pill("BILL: Rs 300", 50, WHITE, INK), 880, 1110, 1.0, rot=-4)
        loud = vr["start"] < t < vr["end"]
        if t > vr["start"] - 0.3:
            rx = lerp(-200, 260, eo((t - vr["start"] + 0.3) / 0.4))
            draw_char(img, "R", rx, 960 + (math.sin(t * 40) * 4 if loud else 0), t, "det", 0.95, arms=(-20, -130) if loud else (-20, 20))
            draw_char(img, "H", 560, 1010, t, "shock", 0.85, arms=(-20, 20))
        else:
            draw_char(img, "H", 330, 1010, t, "shock", 0.88, arms=(-20, -110)); tray_cups(img, 340, 640, 0.9, 6)
        if t < vr["start"]:
            k = t - b0["start"]
            paste_c(img, glow_text("BINA PAISE?!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 500, eob((k - 0.4) / 0.25), rot=-3)
            paste_c(img, emoji("🏃", 100), 960, 760, eob((k - 0.5) / 0.3))
        else:
            k = t - vr["start"]
            paste_c(img, pill("Rs 300 TERE KATENGE!", 52, RED, WHITE), W / 2, 470, eob(k / 0.3), rot=-3)
            paste_c(img, glow_text("-Rs 300?", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 600, eob((k - 0.6) / 0.3), rot=3)
        return
    img.alpha_composite(bg_road("day"))
    if t < b4["start"]:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 14, 300, 1350); img.alpha_composite(lay)
        jump = 0
        if b2["start"] < t < b3["start"]:
            jk = (t - b2["start"] - 0.35) / 0.6
            if 0 < jk < 1: jump = 220 * math.sin(jk * math.pi)
        run = math.sin(t * 13)
        draw_char(img, "K", 860 + 15 * math.sin(t * 11), 1030 - abs(math.sin(t * 11)) * 25, t, "shock", 0.72, arms=(-60 + 50 * run, 60 - 50 * run))
        draw_char(img, "H", 330 + 15 * run, 1010 - abs(run) * 30 - jump, t, "det" if t < b3["start"] else "shock", 0.9, arms=(-60 + 50 * run, 60 - 50 * run))
        dust(img, 200, 1330, t, 3)
        if t < vh["start"]: paste_c(img, glow_text("PAKRO!!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 330, eob((t - b1["start"]) / 0.25), rot=-4)
        if vh["start"] <= t < b2["start"]:
            paste_c(img, pill("POORA BAZAAR…", 56, WHITE), W / 2, 300, eob((t - vh["start"]) / 0.3), rot=3)
        if b2["start"] <= t < b3["start"]:
            k = t - b2["start"]
            gx = lerp(1250, -200, k / 1.3)
            paste_c(img, emoji("🐐", 200), gx, 1230, 1.0)
            paste_c(img, pill("BAKRI!", 70, YEL), W / 2, 300, eob(k / 0.25), rot=-4)
            if k > 0.5: paste_c(img, pill("JUMP!", 56, GRN, WHITE), W / 2, 430, eob((k - 0.5) / 0.25), rot=4)
        if t >= b3["start"]:
            k = t - b3["start"]
            paste_c(img, emoji("🩴", 110), lerp(330, 700, k / 1.1), 1300 - 500 * math.sin(min(1, k / 1.1) * math.pi), 1.0, rot=k * 500)
            paste_c(img, pill("CHAPPAL GAYI!", 62, RED, WHITE), W / 2, 300, eob(k / 0.25), rot=-3)
            paste_c(img, emoji("😂", 90), 900, 560, eob((k - 0.3) / 0.3))
    else:
        d = ImageDraw.Draw(img)   # bus stop
        d.rectangle([600, 760, 1060, 800], fill=(40, 110, 70), outline=INK, width=6); d.rectangle([620, 800, 640, 1180], fill=(90, 90, 100)); d.rectangle([1020, 800, 1040, 1180], fill=(90, 90, 100))
        d.text((830, 780), "BUS STOP", font=fnt("Anton-Regular.ttf", 34), fill=WHITE, anchor="mm")
        draw_char(img, "K", 820, 1020, t, "sad" if t < b5["start"] else "happy", 0.88, arms=(-20, 20) if t < b5["start"] else (-20, -100))
        draw_char(img, "H", 330, 1010, t, "det" if t < b5["start"] else "happy", 0.9, arms=(-20, 90))
        for j in range(3): paste_c(img, emoji("💦", 50), 450 + j * 30, 700 - ((t * 2 + j * 0.3) % 1) * -60, 1.0)
        if t < b5["start"]:
            k = t - b4["start"]
            paste_c(img, bubble([("ANKAL… BILL?", RED)], 50, tail="left"), 360, 520, eob(k / 0.3))
            paste_c(img, bubble([("ARRE! JALDI MEIN", INK), ("BHOOL GAYA!", INK)], 44, tail="right"), 760, 380, eob((k - 0.5) / 0.3))
        else:
            k = t - b5["start"]
            paste_c(img, notes_img(350, 200), lerp(760, 470, eo(k / 0.5)), 760, 0.9, rot=-6)
            paste_c(img, pill("Rs 300 + Rs 50 TIP", 56, GRN, WHITE), W / 2, 330, eob((k - 0.3) / 0.3), rot=-3)
            paste_c(img, glow_text("PAKRA!", "Anton-Regular.ttf", 120, YEL, (40, 190, 110)), W / 2, 470, eob((k - 0.1) / 0.25), rot=3)

def sc_paid12(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img, 70)
    b0, b1 = L("paid12")
    draw_char(img, "R", 790, 960, t, "happy", 1.0, arms=(-20, -100) if t < b1["start"] else (-140, 20))
    draw_char(img, "H", 300, 1010, t, "happy", 0.9, arms=(-20, 90), hold=hold_notes550)
    paste_c(img, pill("SHIFT Rs 500 + TIP Rs 50", 50, GRN, WHITE), W / 2, 480, eob((t - b0["start"]) / 0.3), rot=-3)
    paste_c(img, emoji("🩴", 70), 220, 1340, 1.0, rot=20)
    if t > b1["start"]:
        paste_c(img, bubble([("BHAAG BHI LETA HAI…", INK), ("KAL BHI AANA!", GRN)], 44, tail="right"), 680, 640, eob((t - b1["start"]) / 0.3))

def sc_saleem12(img, t, lt):
    img.alpha_composite(bg_troom())
    b0, vh, vt, b1, v, b2 = L("saleem12")
    draw_char(img, "T", 780, 1000, t, "n" if t < vt["start"] else "happy", 0.92, arms=(-20, 20) if t < b1["start"] else (-140, 20))
    give = t < vt["start"] + 0.5
    hx = lerp(-150, 300, eo((t - b0["start"]) / 0.6))
    draw_char(img, "H", hx, 1010, t, "sad" if t < vt["start"] else ("shock" if t < b1["start"] else "happy"), 0.92, arms=(-20, 90) if give else (-20, 20), hold=hold_notes550 if give else None)
    if t < vh["start"]: paste_c(img, pill("MASTER SAHAB KA GHAR", 48, (150, 50, 70), WHITE), W / 2, 260, eob((t - b0["start"]) / 0.3), rot=-3)
    if vh["start"] <= t < vt["start"]:
        paste_c(img, pill("Rs 550 / Rs 1,000", 56, YEL), W / 2, 260, eob((t - vh["start"]) / 0.3), rot=3)
    if vt["start"] <= t < b1["start"]:
        k = t - vt["start"]
        paste_c(img, pill("PAISE RAKHO!", 60, GRN, WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        pt = word_t(vt, "parhao", vt["start"] + 2.6)
        if t > pt - 0.6: paste_c(img, pill("MOHALLE KE BACHE • ROZ SHAAM", 42, WHITE, (150, 50, 70)), W / 2, 380, eob((t - pt + 0.6) / 0.3), rot=2)
    if t >= b1["start"]:
        k = t - b1["start"]
        c = Image.new("RGBA", (760, 260), (0, 0, 0, 0)); cd = ImageDraw.Draw(c)
        cd.rounded_rectangle([0, 0, 759, 259], radius=28, fill=(252, 250, 240), outline=INK, width=8)
        cd.text((380, 80), "10 DIN TUITION", font=fnt("Anton-Regular.ttf", 80), fill=(150, 50, 70), anchor="mm")
        cd.text((380, 180), "= KARZA KHATAM", font=fnt("Anton-Regular.ttf", 80), fill=GRN, anchor="mm")
        paste_c(img, c, W / 2, 330, eob(k / 0.3) * 0.95, rot=-2)
        paste_c(img, emoji("🤝", 110), W / 2, 560, eob((k - 0.3) / 0.3))
    if t >= b2["start"]:
        paste_c(img, emoji("📚", 100), 160, 640, eob((t - b2["start"]) / 0.3), rot=-10)
        paste_c(img, pill("KAL SE CLASS!", 50, YEL), 300, 760, eob((t - b2["start"] - 0.2) / 0.3), rot=-4)

def sc_ghafoor12(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    b0, vg, b1, v, b2 = L("ghafoor12")
    if t < b1["start"]:
        paste_c(img, bike_img(True), 760, 1290, 0.55)
        draw_char(img, "G", 790, 990, t, "n" if t < vg["start"] else "happy", 0.92, arms=(-20, 20) if t < vg["start"] else (-20, -120))
        hx = lerp(-200, 300, eo((t - b0["start"]) / 0.5))
        paid = t > b0["start"] + 0.9
        draw_char(img, "H", hx, 1000, t, "det", 0.9, arms=(-20, 90) if not paid else (-20, 20), hold=hold_notes450 if not paid else None)
        if t < vg["start"]:
            paste_c(img, pill("JURMANA: Rs 450", 56, RED, WHITE), W / 2, 300, eob((t - b0["start"] - 0.2) / 0.3), rot=-3)
            if paid: stamp(img, "PAID", W / 2, 470, t - b0["start"] - 0.9, GRN, -8, 110)
        else:
            k = t - vg["start"]
            paste_c(img, emoji("🔑", 100), lerp(700, 380, eo(k / 0.6)), 760 - 120 * math.sin(min(1, k / 0.6) * math.pi), 1.0, rot=k * 300)
            kt = word_t(vg, "kiraya", vg["end"] - 0.8)
            if t > kt - 0.1: paste_c(img, pill("KIRAYA: Rs 100 ROZ", 50, YEL), W / 2, 300, eob((t - kt + 0.1) / 0.3), rot=3)
    else:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 8, 300, 1000); img.alpha_composite(lay)
        ride(img, 560, 1230, t, "happy", 1.0, dent=True)
        k = t - b1["start"]
        if t < v["start"]:
            paste_c(img, pill("BIKE WAPAS!", 64, GRN, WHITE), W / 2, 300, eob(k / 0.3), rot=-3)
            paste_c(img, pill("NAUKRI BACH GAYI", 54, YEL), W / 2, 420, eob((k - 0.3) / 0.3), rot=3)
        else:
            paste_c(img, glow_text("AAJ BHI BACH GAYE", "Anton-Regular.ttf", 100, WHITE, (40, 190, 110)), W / 2, 300, eob((t - v["start"]) / 0.3), rot=-3)
        if t > b2["start"]:
            paste_c(img, pill("JEB: Rs 100 • KARZA: TUITION SE", 40, WHITE, INK), W / 2, 440, eob((t - b2["start"]) / 0.3), rot=-2)

def sc_cliff12(img, t, lt):
    img.alpha_composite(bg_room("night"))
    b0, va, b1, b2, v, b3, vo = L("cliff12")
    d = ImageDraw.Draw(img); d.rectangle([80, 1230, 620, 1290], fill=(160, 110, 70), outline=INK, width=6)
    if t < v["start"]: clock(img, 900, 230, 11.75 if t < b2["start"] else 12.0)
    if t < b2["start"]:
        draw_char(img, "H", 330, 1030, t, "sad", 0.9, arms=(-20, 110), hold=hold_phone)
        if t < va["start"]: paste_c(img, pill("RAAT 11:45", 50, YEL), W / 2, 260, eob((t - b0["start"]) / 0.3), rot=-3)
        if va["start"] - 0.2 < t < b1["start"] + 0.2:
            kin = eob((t - va["start"] + 0.2) / 0.3)
            call_inset(img, "A", 720, 640, t, "happy", ((240, 210, 170), (210, 170, 130)), "AMMI • VOICE NOTE", kin * 0.8, arms=(-20, -100))
        if t > b1["start"]:
            k = t - b1["start"]
            paste_c(img, pill('"AMMI, 89%…"', 52, WHITE, INK), W / 2, 260, eob(k / 0.3), rot=-3)
            if k > 0.6: stamp(img, "DELETE", W / 2, 400, k - 0.6, RED, 6, 90)
            paste_c(img, emoji("😔", 90), 560, 700, eob((k - 0.3) / 0.3))
    else:
        up = t > v["start"]
        draw_char(img, "H", 330, 1030 - (40 if up else 0), t, "shock", 0.9, arms=(-20, 110), hold=hold_phone)
        rows = [("AAPKI COPY RECHECK HUI…", INK), ("SAWAAL 37 MEIN GHALTI", RED), ("NAYA RESULT: ??%", (150, 50, 70))]
        paste_c(img, phone_card("SCHOLARSHIP OFFICE", rows, b2["start"] + 0.3, t, (40, 90, 160), 660), 680, 620, eob((t - b2["start"]) / 0.3) * 0.92, rot=3)
        if t < b2["start"] + 0.8: paste_c(img, emoji("📳", 90), 560, 870, 1.0, rot=12 * math.sin(t * 30))
        if up:
            k = t - v["start"]
            paste_c(img, glow_text("89% → ??%", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 250, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        if t > b3["start"]: paste_c(img, emoji("😳", 110), 560, 900, eob((t - b3["start"]) / 0.3))


# ======================= DAY 13: Asli Certificate (90% -> scholarship, original certificate in Lahore, Bilal's bus scheme, dummy phone)
@lru_cache(None)
def lifafa_img(open_=False):
    c = Image.new("RGBA", (300, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([6, 50, 294, 214], fill=(215, 180, 120), outline=INK, width=6)
    if open_: d.polygon([(6, 50), (150, -0), (294, 50)], fill=(230, 200, 145), outline=INK)
    else: d.polygon([(6, 50), (150, 140), (294, 50)], fill=(230, 200, 145), outline=INK)
    d.line([(6, 214), (130, 120)], fill=(170, 135, 85), width=4); d.line([(294, 214), (170, 120)], fill=(170, 135, 85), width=4)
    d.text((150, 185), "HAMID • KARACHI", font=fnt("Poppins-Black.ttf", 22), fill=INK, anchor="mm")
    return c
@lru_cache(None)
def cert_img():
    c = Image.new("RGBA", (300, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 299, 379], fill=(252, 248, 230), outline=(150, 110, 40), width=10)
    d.text((150, 60), "CERTIFICATE", font=fnt("Anton-Regular.ttf", 46), fill=(150, 50, 70), anchor="mm")
    d.text((150, 120), "12th CLASS • LAHORE", font=fnt("Poppins-Black.ttf", 22), fill=INK, anchor="mm")
    d.text((150, 200), "HAMID", font=fnt("Anton-Regular.ttf", 56), fill=INK, anchor="mm")
    d.text((150, 265), "82%", font=fnt("Anton-Regular.ttf", 50), fill=GRN, anchor="mm")
    d.ellipse([200, 290, 270, 360], fill=(230, 60, 70), outline=INK, width=4)
    return c
def hold_lifafa(img, x, y, sc): paste_c(img, lifafa_img(False), x + 150 * sc, y + 170 * sc, sc * 0.75, rot=-8)
def plane(img, x, y, rot=0, sc=1.0):
    p = Image.new("RGBA", (160, 90), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.polygon([(0, 45), (160, 10), (60, 60)], fill=WHITE, outline=INK); d.polygon([(60, 60), (160, 10), (80, 88)], fill=(220, 225, 235), outline=INK)
    paste_c(img, p, x, y, sc, rot=rot)
def kids(img, t, lt, wild=1.0, laugh=False):
    for j, (who, x, ph) in enumerate((("Z", 150, 0.0), ("K", 400, 1.3), ("Z", 680, 2.1), ("K", 930, 0.7))):
        jump = abs(math.sin(t * 7 + ph)) * 40 * wild
        draw_char(img, who, x, 1180 - jump, t, "happy", 0.5, arms=(-60 - 50 * math.sin(t * 9 + ph) * wild, 60 + 50 * math.sin(t * 8 + ph) * wild), laugh=laugh or wild > 0.5)

def sc_hook13(img, t, lt):
    img.alpha_composite(bg_room("night"))
    v = L("hook13")[0]
    st = word_t(v, "scholarship", v["start"] + 1.2); kt = word_t(v, "bas", v["start"] + 2.4)
    draw_char(img, "H", 330, 1030, t, "happy" if t < kt else "shock", 0.92, arms=(-20, 110), hold=hold_phone)
    rows = [("NAYA RESULT…", INK), ("HAMID: 90%", GRN), ("SCHOLARSHIP: MANZOOR", (40, 90, 160))]
    paste_c(img, phone_card("SCHOLARSHIP OFFICE", rows, v["start"] + 0.1, t, (40, 90, 160), 660), 680, 700, eob((t - v["start"]) / 0.3) * 0.88, rot=3)
    paste_c(img, glow_text("90%!", "Anton-Regular.ttf", 210, YEL, (40, 190, 110)), W / 2, 280, eob((lt - 0.1) / 0.3) * (1 + 0.03 * math.sin(t * 10)), rot=-3)
    if t > st - 0.1 and t < kt: paste_c(img, pill("SCHOLARSHIP PAKKI!", 60, GRN, WHITE), W / 2, 450, eob((t - st + 0.1) / 0.3), rot=3)
    if t > kt - 0.1:
        k = t - kt + 0.1
        stamp(img, "EK KAGHAZ KAM!", W / 2, 460, k, RED, 4, 100)
        paste_c(img, cert_img(), 880, 1110, eob((k - 0.2) / 0.3) * 0.55, rot=10)
        paste_c(img, glow_text("?", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), 980, 950, eob((k - 0.4) / 0.3), rot=12)

def sc_office13(img, t, lt):
    img.alpha_composite(bg_hall()); front_desk(img, 1190)
    vt, vh, b = L("office13")
    draw_char(img, "T", 760, 960, t, "happy" if t < vh["start"] else "shock", 0.9, arms=(-20, -110) if t < vh["start"] else (-20, 20))
    draw_char(img, "H", 300, 1000, t, "happy" if t < vh["start"] else "shock", 0.9, arms=(-20, 20))
    if t < vh["start"]:
        k = t - vt["start"]
        paste_c(img, pill("MUBARAK! 90%", 60, GRN, WHITE), W / 2, 640, eob(k / 0.3), rot=-3)
        ct = word_t(vt, "certificate", vt["start"] + 2.0)
        if t > ct - 0.3:
            paste_c(img, cert_img(), 820, 560, eob((t - ct + 0.3) / 0.3) * 0.7, rot=6)
            paste_c(img, pill("ASAL CERTIFICATE", 46, (150, 50, 70), WHITE), 760, 790, eob((t - ct) / 0.3), rot=3)
    elif t < b["start"]:
        k = t - vh["start"]
        lt_ = word_t(vh, "lahore", vh["start"] + 1.4)
        paste_c(img, glow_text("ASAL?!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 640, eob(k / 0.25), rot=-3)
        if t > lt_ - 0.1:
            paste_c(img, pill("LAHORE - 1,200 KM - KARACHI", 40, YEL), W / 2, 790, eob((t - lt_ + 0.1) / 0.3), rot=2)
            paste_c(img, emoji("📍", 90), 180, 640, eob((t - lt_) / 0.3))
    else:
        k = t - b["start"]
        paste_c(img, pill("ASAL CERTIFICATE: LAHORE", 44, WHITE, INK), W / 2, 650, 1.0, rot=-2)
        stamp(img, "DEADLINE: KAL 5 BAJE", W / 2, 800, k, RED, -5, 84)
        clock(img, 900, 300, 5.0)

def sc_tuition13(img, t, lt):
    tuition_room(img, t, board=False)
    d = ImageDraw.Draw(img)
    d.rectangle([110, 280, 600, 540], fill=(40, 70, 60), outline=(150, 100, 60), width=12)
    d.text((355, 370), "A B C • 2 + 2", font=fnt("Anton-Regular.ttf", 70), fill=(240, 240, 230), anchor="mm")
    d.text((355, 470), "PEHLI CLASS", font=fnt("Poppins-Black.ttf", 34), fill=YEL, anchor="mm")
    v0, va, vh, b = L("tuition13")
    calm = t > va["start"] - 0.2 and t < b["start"]
    phone = t > va["start"] - 0.3
    draw_char(img, "H", 540, 900, t, "shock" if (t < v0["start"] + 1.4 or t > vh["start"]) else ("sad" if calm else "det"), 0.82,
              arms=(-20, 110) if phone else (-90 - 40 * math.sin(t * 6), 90 + 40 * math.sin(t * 6)), hold=hold_phone if phone else None)
    kids(img, t, lt, 0.35 if calm else 1.0, laugh=t > b["start"])
    if t < va["start"]:
        k = t - v0["start"]
        paste_c(img, pill("10 BACHAY", 60, YEL), 820, 330, eob(k / 0.3), rot=4)
        for j, e in enumerate(("📢", "🥁", "🔊")): paste_c(img, emoji(e, 80), 720 + j * 120, 470 + 18 * math.sin(t * 9 + j), eob((k - 0.6 - j * 0.2) / 0.3), rot=10 * math.sin(t * 12 + j))
        if k > 1.6: paste_c(img, glow_text("SHOR!!", "Anton-Regular.ttf", 110, WHITE, (230, 120, 40)), 820, 640, eob((k - 1.6) / 0.25) * (1 + 0.05 * math.sin(t * 20)), rot=-4)
    elif t < b["start"]:
        call_inset(img, "A", 820, 520, t, "sad", ((240, 210, 170), (210, 170, 130)), "AMMI • LAHORE", eob((t - va["start"] + 0.2) / 0.3) * 0.75, arms=(-20, -100))
        if t > va["start"] + 0.6: paste_c(img, pill("COURIER: 3 DIN", 52, RED, WHITE), 300, 640, eob((t - va["start"] - 0.6) / 0.3), rot=-4)
        if t > vh["start"]:
            paste_c(img, pill("DEADLINE: 1 DIN!", 52, WHITE, (150, 50, 70)), 300, 760, eob((t - vh["start"]) / 0.3), rot=3)
            paste_c(img, emoji("😰", 90), 300, 860, eob((t - vh["start"] - 0.4) / 0.3))
    else:
        k = t - b["start"]
        q = min(1, k / 0.35)
        if q < 1: plane(img, lerp(150, 590, q), lerp(1150, 790, q), rot=30, sc=0.9)
        else:
            plane(img, 610, 760, rot=-40, sc=0.9)
            paste_c(img, glow_text("TAK!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), 790, 620, eob((k - 0.35) / 0.15), rot=8)
            paste_c(img, emoji("😂", 80), 200, 900, eob((k - 0.35) / 0.2))

def sc_bilal13(img, t, lt):
    img.alpha_composite(bg_room("night"))
    v1, vh, v2 = L("bilal13")
    draw_char(img, "H", 280, 1050, t, "det" if t < vh["start"] else ("det" if t < v2["start"] else "sad"), 0.85, arms=(-20, 110), hold=hold_phone)
    call_inset(img, "L", 760, 620, t, "happy", ((255, 220, 150), (240, 170, 90)), "BILAL • VIDEO CALL", eob((t - v1["start"] + 0.2) / 0.3) * 0.95,
               arms=(-20, -120), laugh=t > v2["start"])
    if t < vh["start"]:
        k = t - v1["start"]
        paste_c(img, pill("BILAL KI SCHEME 3.0", 52, (255, 130, 40), WHITE), W / 2, 250, eob(k / 0.3), rot=-3)
        bt = word_t(v1, "bus", v1["start"] + 1.6)
        if t > bt - 0.2:
            paste_c(img, bus_img(), 560, 1260, eob((t - bt + 0.2) / 0.3) * 0.5, rot=0)
            paste_c(img, pill("RAAT KI BUS • CONDUCTOR COUSIN", 38, YEL), W / 2, 1060, eob((t - bt) / 0.3), rot=2)
    elif t < v2["start"]:
        k = t - vh["start"]
        th = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); ImageDraw.Draw(th).ellipse([0, 0, 419, 299], fill=WHITE, outline=INK, width=6)
        for j, rr in enumerate((-20, 5, 30)): paste_c(th, phone_img(True), 130 + j * 80, 150, 0.8, rot=rr)
        paste_c(img, th, 300, 470, eob(k / 0.3) * 0.9)
        if k > 0.7: stamp(img, "DUMMY!", 300, 300, k - 0.7, RED, -8, 90)
        paste_c(img, emoji("🤨", 90), 470, 820, eob((k - 0.4) / 0.3))
    else:
        k = t - v2["start"]
        paste_c(img, pill("IS BAAR PAKKA!", 56, GRN, WHITE), W / 2, 250, eob(k / 0.3), rot=-3)
        paste_c(img, pill("CHAI-PAANI: Rs 100", 48, WHITE, RED), 330, 420, eob((k - 0.8) / 0.3), rot=3)
        paste_c(img, lifafa_img(False), 560, 1220, eob((k - 1.4) / 0.3) * 0.7, rot=-6)
        paste_c(img, pill("AMMI > BILAL > BUS", 40, YEL), 560, 1090, eob((k - 1.6) / 0.3), rot=2)

def sc_adda13(img, t, lt):
    v1, b, v2 = L("adda13")
    ft = word_t(v2, "full", v2["start"] + 1.0)
    if t < ft - 0.1:
        img.alpha_composite(bg_station("dawn"))
        if t < b["start"]:
            k = t - v1["start"]
            draw_char(img, "H", 540, 1000, t, "det", 0.85, arms=(-20, 20) if (t * 2) % 2 < 1 else (-20, -40))
            clock(img, 880, 560, 4.0 + 0.4 * eio(k / 2.6))
            paste_c(img, pill("AGLE DIN • 4:00 PM", 50, YEL), W / 2, 220, eob(k / 0.3), rot=-3)
            if k > 1.0: paste_c(img, pill("BUS LATE!", 66, RED, WHITE), 300, 600, eob((k - 1.0) / 0.25) * (1 + 0.04 * math.sin(t * 14)), rot=-5)
            paste_c(img, emoji("⏳", 80), 200, 760, eob((k - 0.6) / 0.3))
        else:
            bx = lerp(1500, 600, eo((t - b["start"]) / 0.45)) if t < v2["start"] else 600
            paste_c(img, bus_img(), bx, 1080, 1.0)
            for wx in (-280, 300): wheel(img, bx + wx, 1265, t if t < v2["start"] else 0, 55)
            draw_char(img, "H", 200, 1040, t, "shock" if t < v2["start"] else "happy", 0.75, arms=(-20, 110) if t > v2["start"] else (-20, 20), hold=hold_lifafa if t > v2["start"] else None)
            if t < v2["start"]: stamp(img, "AA GAYI!", W / 2, 360, t - b["start"], GRN, -6, 110)
            else:
                k = t - v2["start"]
                paste_c(img, pill("LIFAFA MILA!", 64, GRN, WHITE), W / 2, 300, eob(k / 0.3), rot=-3)
                paste_c(img, pill("-Rs 100 CHAI-PAANI", 44, WHITE, RED), W / 2, 420, eob((k - 0.3) / 0.3), rot=3)
    else:
        img.alpha_composite(bg_road("day"))
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 16, 300, 1350); img.alpha_composite(lay)
        ride(img, 560, 1230, t, "det", 1.0, tilt=4, dent=True)
        dust(img, 260, 1330, t, 3)
        k = t - ft + 0.1
        paste_c(img, glow_text("FULL SPEED!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 300, eob(k / 0.25), rot=-4)
        paste_c(img, pill("4:35 PM • 25 KM", 50, WHITE, INK), W / 2, 450, eob((k - 0.3) / 0.3), rot=3)

def sc_cliff13(img, t, lt):
    img.alpha_composite(bg_hall()); front_desk(img, 1190)
    vt, vo, b, vd, outro_l = L("cliff13")
    opened = t > vo["start"] + 0.6
    shock = t > b["start"]
    draw_char(img, "T", 780, 960, t, "happy" if not shock else "shock", 0.85, arms=(-20, -110) if t < vo["start"] else (-20, 20))
    draw_char(img, "H", 290, 990, t, "happy" if t < vo["start"] else ("det" if not shock else "shock"), 0.88, arms=(-20, 20))
    if t < vo["start"]:
        clock(img, 900, 300, 4 + 59 / 60)
        k = t - vt["start"]
        paste_c(img, pill("4:59 PM", 70, GRN, WHITE), 380, 300, eob(k / 0.3), rot=-4)
        paste_c(img, glow_text("BILKUL WAQT PAR!", "Anton-Regular.ttf", 100, WHITE, (40, 190, 110)), W / 2, 500, eob((k - 0.6) / 0.3), rot=3)
        paste_c(img, lifafa_img(False), 540, 1170, 0.7, rot=-4)
    else:
        paste_c(img, lifafa_img(opened), 540, 1170, 0.75, rot=-4)
        if not shock:
            k = t - vo["start"]
            paste_c(img, pill("LIFAFA KHOLA…", 60, YEL), W / 2, 330, eob(k / 0.3), rot=-3)
            if k > 1.4: paste_c(img, pill("CERTIFICATE NAHI!", 64, RED, WHITE), W / 2, 470, eob((k - 1.4) / 0.25) * (1 + 0.04 * math.sin(t * 16)), rot=3)
            paste_c(img, glow_text("?", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), 540, 920, eob((k - 0.8) / 0.3) * (1 + 0.06 * math.sin(t * 8)))
        else:
            k = t - b["start"]
            py = lerp(1150, 760, eo(k / 0.35)); paste_c(img, phone_img(True), 540, py, 1.25, rot=-12 + 6 * math.sin(min(k, 1) * 12) * (1 - min(k, 1)))
            stamp(img, "DUMMY PHONE!", W / 2, 360, k, RED, -6, 100)
            if t > vd["start"]:
                k2 = t - vd["start"]
                bt = word_t(vd, "bilal", vd["start"] + 1.0)
                if t > bt - 0.1: paste_c(img, pill("BILAAAL!!", 70, (255, 130, 40), WHITE), W / 2, 540, eob((t - bt + 0.1) / 0.25) * (1 + 0.05 * math.sin(t * 18)), rot=4)
                paste_c(img, emoji("😱", 100), 160, 700, eob(k2 / 0.3))
                paste_c(img, emoji("📜", 80), 900, 640, eob((k2 - 0.4) / 0.3)); paste_c(img, glow_text("?", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), 960, 580, eob((k2 - 0.5) / 0.3))


# ======================= DAY 14: Dummy Phone (envelopes swapped, Bilal in Karachi, race to the adda, afsar's chai, class vs duty)
@lru_cache(None)
def cert_oily():
    c = cert_img().copy(); o = Image.new("RGBA", c.size, (0, 0, 0, 0)); od = ImageDraw.Draw(o)
    for (x, y, r) in ((70, 300, 46), (230, 150, 34), (120, 90, 26)): od.ellipse([x - r, y - r, x + r, y + r], fill=(200, 150, 40, 110))
    c.alpha_composite(o); return c
def hold_cert(img, x, y, sc): paste_c(img, cert_oily(), x + 150 * sc, y + 170 * sc, sc * 0.55, rot=-8)
def hold_cert_l(img, x, y, sc): paste_c(img, cert_oily(), x - 150 * sc, y + 170 * sc, sc * 0.55, rot=8)
def hold_samosa(img, x, y, sc):
    s = Image.new("RGBA", (130, 120), (0, 0, 0, 0)); ImageDraw.Draw(s).polygon([(6, 112), (65, 6), (124, 112)], fill=(220, 160, 70), outline=INK)
    ImageDraw.Draw(s).line([(6, 112), (65, 6), (124, 112), (6, 112)], fill=INK, width=6)
    paste_c(img, s, x + 150 * sc, y + 150 * sc, sc * 0.9, rot=-10)
def hold_cup(img, x, y, sc): paste_c(img, cup_img(), x + 150 * sc, y + 120 * sc, sc * 0.9); steam(img, x + 150 * sc, y + 60 * sc, 0, 2, 0.4 * sc)
def afsar_door(img, cups=1):
    d = ImageDraw.Draw(img)
    d.rectangle([800, 560, 1060, 1190], fill=(120, 80, 55), outline=INK, width=7)
    d.rounded_rectangle([815, 600, 1045, 680], radius=10, fill=(40, 90, 160), outline=INK, width=4)
    d.text((930, 640), "AFSAR", font=fnt("Anton-Regular.ttf", 50), fill=WHITE, anchor="mm")
    d.ellipse([1010, 860, 1034, 884], fill=YEL, outline=INK, width=3)
    for j in range(cups): paste_c(img, cup_img(), 850 + j * 70, 1150, 0.5)
def signal(img, x, y, red=True):
    d = ImageDraw.Draw(img)
    d.rectangle([x - 12, y + 150, x + 12, y + 520], fill=(60, 60, 70), outline=INK, width=4)
    d.rounded_rectangle([x - 60, y - 160, x + 60, y + 160], radius=24, fill=(30, 30, 38), outline=INK, width=6)
    for j, c in enumerate(((230, 40, 50), (240, 190, 40), (40, 200, 90))):
        on = (j == 0) == red if j != 1 else False
        d.ellipse([x - 40, y - 140 + j * 98, x + 40, y - 60 + j * 98], fill=c if on else mixc(c, (20, 20, 25), 0.75), outline=INK, width=4)
def gauge(img, x, y, k):
    g = Image.new("RGBA", (300, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.pieslice([10, 10, 290, 290], 180, 360, fill=WHITE, outline=INK, width=8)
    d.text((40, 150), "E", font=fnt("Anton-Regular.ttf", 46), fill=RED, anchor="mm"); d.text((260, 150), "F", font=fnt("Anton-Regular.ttf", 46), fill=INK, anchor="mm")
    a = math.pi * (1 - 0.3 * (1 - k)); d.line([(150, 150), (150 + math.cos(a) * 110, 150 - math.sin(a) * 110)], fill=RED, width=10)
    d.ellipse([136, 136, 164, 164], fill=INK)
    paste_c(img, g, x, y, 1.0)

def sc_hook14(img, t, lt):
    img.alpha_composite(bg_hall()); front_desk(img, 1190)
    v0, vt = L("hook14")
    draw_char(img, "T", 790, 960, t, "shock", 0.85, arms=(-20, 20) if t < vt["start"] else (-20, -110))
    draw_char(img, "H", 290, 990, t, "shock", 0.88, arms=(-20, 20))
    paste_c(img, lifafa_img(True), 540, 1170, 0.75, rot=-4)
    paste_c(img, phone_img(True), 540, 760 + 10 * math.sin(t * 3), 1.25, rot=-12)
    dp = word_t(v0, "dummy", v0["start"] + 1.3)
    if t < dp: paste_c(img, glow_text("CERTIFICATE?", "Anton-Regular.ttf", 110, WHITE, (90, 160, 255)), W / 2, 300, eob((lt - 0.05) / 0.25), rot=-3)
    else: stamp(img, "DUMMY PHONE!", W / 2, 300, t - dp, RED, -5, 100)
    et = word_t(v0, "ek", v0["start"] + 2.4, exact=True)
    if t > et - 0.1:
        clock(img, 930, 520, 4 + 59 / 60)
        paste_c(img, pill("4:59 PM • 1 MINUTE!", 50, RED, WHITE), 470, 480, eob((t - et + 0.1) / 0.25) * (1 + 0.04 * math.sin(t * 14)), rot=3)
    if t > vt["start"]:
        k = t - vt["start"]
        paste_c(img, pill("DAFTAR BAND: 5:00", 56, (150, 50, 70), WHITE), 470, 610, eob(k / 0.3), rot=-2)
        paste_c(img, emoji("🔒", 90), 900, 640, eob((k - 0.3) / 0.3))

def sc_call14(img, t, lt):
    img.alpha_composite(bg_hall()); front_desk(img, 1190)
    vl1, vh, vl2, b, vt = L("call14")
    if t < vt["start"]:
        draw_char(img, "H", 280, 1020, t, "shock" if t < vl2["start"] else ("det" if t < b["start"] else "shock"), 0.85,
                  arms=(-20, 110) if t < b["start"] else (-150, 110), hold=hold_phone)
        ks = eob((t - vl1["start"] + 0.2) / 0.3) * 0.95
        call_inset(img, "L", 760, 620, t, "shock" if t < vl2["start"] else "happy", ((150, 200, 240), (255, 200, 150)), "BILAL • VIDEO CALL", ks,
                   arms=(-20, 20), laugh=t > vl2["start"], hold=hold_cert)
        if t < vh["start"]:
            k = t - vl1["start"]
            paste_c(img, pill("LIFAFAY BADAL GAYE!", 54, (255, 130, 40), WHITE), W / 2, 250, eob(k / 0.3), rot=-3)
            if k > 1.6: paste_c(img, pill("CERTIFICATE: BILAL KE PAAS", 40, YEL), W / 2, 1000, eob((k - 1.6) / 0.3), rot=2)
        elif t < vl2["start"]:
            paste_c(img, glow_text("KAHAN?!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 260, eob((t - vh["start"]) / 0.25), rot=-3)
        elif t < b["start"]:
            k = t - vl2["start"]
            paste_c(img, glow_text("SURPRISE!", "Anton-Regular.ttf", 130, YEL, (255, 120, 40)), W / 2, 260, eob(k / 0.25), rot=-3)
            if k > 0.9: paste_c(img, pill("BILAL • KARACHI BUS ADDA", 44, (30, 110, 70), WHITE), W / 2, 1000, eob((k - 0.9) / 0.3), rot=2)
            paste_c(img, emoji("🚌", 90), 180, 560, eob((k - 0.5) / 0.3))
        else:
            k = t - b["start"]
            paste_c(img, emoji("🤦", 170), 300, 640, eob(k / 0.2), rot=-8)
            stamp(img, "BILAAAL!", W / 2, 280, k, (255, 130, 40), 5, 110)
    else:
        k = t - vt["start"]
        afsar_door(img, 1)
        draw_char(img, "T", 640, 960, t, "det", 0.85, arms=(-20, 110), hold=hold_cup)
        hx = lerp(300, -260, eo((k - 1.6) / 0.8)) if k > 1.6 else 300
        draw_char(img, "H", hx, 1000, t, "det", 0.85, arms=(-80, 80) if k > 1.6 else (-20, 20))
        paste_c(img, pill("PLAN: AFSAR KO CHAI", 54, (30, 110, 70), WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("🤫", 90), 470, 560, eob((k - 0.3) / 0.3))
        if k > 1.6: paste_c(img, glow_text("BHAAGO!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 420, eob((k - 1.6) / 0.25), rot=4)

def sc_race14(img, t, lt):
    v1, v2, b = L("race14")
    img.alpha_composite(bg_road("day"))
    st = word_t(v2, "signal", v2["start"]) ; pt = word_t(v2, "petrol", v2["start"] + 1.4)
    moving = t < st or (t > st + 0.9 and t < pt)
    if t > st - 0.1: signal(img, 920, 600, red=t < st + 0.9)
    if moving:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 16, 300, 1350); img.alpha_composite(lay); dust(img, 260, 1330, t, 3)
    stopped = t > b["start"]
    ride(img, 520, 1230, t, "det" if t < pt else "shock", 1.0, tilt=4 if moving else 0, dent=True, bounce=moving)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("ADDA: 5 KM", 60, YEL), W / 2, 260, eob(k / 0.3), rot=-3)
        clock(img, 160, 470, 5 + 2 / 60); paste_c(img, pill("5:02", 44, RED, WHITE), 160, 600, 1.0)
        if k > 1.0: paste_c(img, glow_text("FULL SPEED!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 420, eob((k - 1.0) / 0.25), rot=-4)
    elif t < pt:
        paste_c(img, pill("SIGNAL LAAL!", 64, RED, WHITE), 440, 280, eob((t - st) / 0.25), rot=-4)
    elif not stopped:
        gauge(img, 360, 360, 0.0)
        paste_c(img, pill("PETROL KHATAM!", 64, RED, WHITE), 600, 560, eob((t - pt) / 0.25) * (1 + 0.04 * math.sin(t * 16)), rot=3)
    else:
        k = t - b["start"]
        gauge(img, 360, 360, 0.0)
        paste_c(img, emoji("💨", 130), 180, 1200, eob(k / 0.2))
        paste_c(img, glow_text("PHUT… PHUT…", "Anton-Regular.ttf", 110, WHITE, (120, 120, 140)), W / 2, 580, eob(k / 0.2), rot=-3)

def sc_adda14(img, t, lt):
    img.alpha_composite(bg_station("dawn")); chai_stall(img, t)
    v1, vl, b, vr = L("adda14")
    if t < vr["start"]:
        hx = lerp(-200, 260, eo((t - v1["start"]) / 0.9))
        draw_char(img, "H", hx, 1000, t, "shock" if t < vl["start"] else ("det" if t < b["start"] else "shock"), 0.85,
                  arms=(-70, 70) if t < v1["start"] + 0.9 else (-20, 20), hold=hold_cert_l if t > vl["start"] + 1.0 else None)
        draw_char(img, "L", 640, 1000, t, "happy", 0.85, arms=(-20, 110), hold=hold_samosa if t < vl["start"] + 1.0 else None, laugh=t > vl["start"])
        if t < vl["start"]:
            k = t - v1["start"]
            paste_c(img, pill("5:10 PM • BUS ADDA", 50, YEL), W / 2, 230, eob(k / 0.3), rot=-3)
            st_ = word_t(v1, "samosay", v1["start"] + 2.4)
            if t > st_ - 0.2: paste_c(img, pill("SAMOSA PARTY!", 60, (255, 130, 40), WHITE), 640, 560, eob((t - st_ + 0.2) / 0.25), rot=4); paste_c(img, emoji("😋", 90), 820, 700, eob((t - st_) / 0.3))
        elif t < b["start"]:
            k = t - vl["start"]
            paste_c(img, cert_oily(), 460, 600, eob((k - 0.6) / 0.3) * 0.9, rot=6)
            paste_c(img, pill("ASAL CERTIFICATE!", 50, GRN, WHITE), 460, 330, eob(k / 0.3), rot=-3)
        else:
            k = t - b["start"]
            paste_c(img, cert_oily(), 460, 600, 0.9 + 0.25 * eob(k / 0.25), rot=6)
            stamp(img, "TEL!", 820, 760, k, (200, 140, 30), 8, 110); paste_c(img, emoji("😂", 100), 200, 560, eob((k - 0.1) / 0.2))
    else:
        k = t - vr["start"]
        rx = lerp(1500, 700, eo(k / 0.6))
        paste_c(img, rickshaw_img(), rx, 1110, 0.95)
        draw_char(img, "H", 200, 1000, t, "happy", 0.8, arms=(-20, -120), hold=hold_cert_l)
        draw_char(img, "L", 420, 1020, t, "sad", 0.78, arms=(-20, 20))
        paste_c(img, glow_text("RICKSHAW!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 250, eob(k / 0.25), rot=-3)
        if k > 1.0: paste_c(img, pill("KIRAYA: BILAL", 60, WHITE, (255, 130, 40)), W / 2, 410, eob((k - 1.0) / 0.25), rot=3); paste_c(img, emoji("😭", 90), 420, 700, eob((k - 1.2) / 0.3))

def sc_back14(img, t, lt):
    img.alpha_composite(bg_hall()); front_desk(img, 1190)
    v1, vt, b, va = L("back14")
    cups = 3 if t > v1["start"] + 1.6 else 2
    afsar_door(img, cups)
    draw_char(img, "T", 600, 960, t, "happy" if t > vt["start"] else "det", 0.85, arms=(-20, 110) if t < vt["start"] else (-20, -120), hold=hold_cup if t < vt["start"] else None)
    draw_char(img, "H", 260, 990, t, "happy" if t > vt["start"] else "det", 0.88, arms=(-20, 110), hold=hold_cert if t < b["start"] else None)
    if t < vt["start"]:
        k = t - v1["start"]
        clock(img, 160, 360, 5 + 20 / 60); paste_c(img, pill("5:20 PM", 50, RED, WHITE), 160, 490, eob(k / 0.3))
        if k > 1.6: paste_c(img, pill("CHAI #3", 70, (150, 90, 50), WHITE), 920, 470, eob((k - 1.6) / 0.25) * (1 + 0.05 * math.sin(t * 12)), rot=5); paste_c(img, emoji("☕", 100), 700, 470, eob((k - 1.8) / 0.3))
    elif t < b["start"]:
        k = t - vt["start"]
        paste_c(img, cert_oily(), 450, 1130, 0.6, rot=-5)
        paste_c(img, glow_text("JAMA HO GAYA!", "Anton-Regular.ttf", 120, WHITE, (40, 190, 110)), W / 2, 330, eob(k / 0.25), rot=-3)
    else:
        paste_c(img, cert_oily(), 450, 1130, 0.6, rot=-5)
        k = t - b["start"]
        stamp(img, "SCHOLARSHIP: PAKKI", W / 2, 330, k, GRN, -5, 90)
        if t > va["start"]: paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 520, eob((t - va["start"]) / 0.25), rot=3)
        for j in range(8):
            q = ((t - b["start"]) * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 60), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff14(img, t, lt):
    img.alpha_composite(bg_street("dawn"))
    vl, vh, ol = L("cliff14")
    if t < vh["start"]:
        k = t - vl["start"]
        draw_char(img, "H", 300, 1000, t, "shock", 0.85, arms=(-20, 20))
        draw_char(img, "L", 760, 1000, t, "happy", 0.85, arms=(-20, -130), hold=hold_bag, laugh=True)
        paste_c(img, pill("MAIN BHI YAHIN RAHUNGA!", 50, (255, 130, 40), WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("😅", 100), 300, 640, eob((k - 0.6) / 0.3))
    else:
        k = t - vh["start"]
        draw_char(img, "H", 300, 1030, t, "shock", 0.88, arms=(-20, 110), hold=hold_phone)
        draw_char(img, "L", 860, 1060, t, "shock", 0.7, arms=(-20, 20))
        rows = [("CLASSES SHURU: KAL", INK), ("SUBAH 8 BAJE", RED)]
        paste_c(img, phone_card("SCHOLARSHIP LETTER", rows, vh["start"] + 0.1, t, (40, 90, 160), 600), 650, 520, eob(k / 0.3) * 0.85, rot=3)
        dt = word_t(vh, "duty", vh["start"] + 2.0)
        if t > dt - 0.2:
            k2 = t - dt + 0.2
            clock(img, 300, 700, 8.0); clock(img, 780, 820, 8.0)
            paste_c(img, pill("CLASS 8:00", 44, (40, 90, 160), WHITE), 300, 830, eob(k2 / 0.25), rot=-3)
            paste_c(img, pill("DUTY 8:00", 44, RED, WHITE), 780, 950, eob((k2 - 0.2) / 0.25), rot=3)
            paste_c(img, glow_text("DONO 8 BAJE?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 230, eob((k2 - 0.3) / 0.25), rot=-3)


# ======================= DAY 15: Class Ya Duty (Bilal does Hamid's duty in a helmet, phone confiscated, samosa complaint, new shift, Abbu in hospital)
@lru_cache(None)
def helmet_img(visor_up=False):
    s = SS; im = Image.new("RGBA", (300 * s, 300 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda *xy: [v * s for v in xy]
    d.chord(P(22, 6, 278, 300), 180, 360, fill=(230, 60, 70), outline=INK, width=7 * s)          # shell (top half)
    d.rectangle(P(26, 150, 274, 186), fill=(230, 60, 70), outline=INK, width=7 * s)              # rim
    d.rectangle(P(26, 150, 274, 186), fill=(230, 60, 70))
    d.line(P(26, 186, 274, 186), fill=INK, width=7 * s)
    d.rounded_rectangle(P(110, 30, 190, 60), radius=12 * s, fill=WHITE, outline=INK, width=4 * s)
    d.text((150 * s, 45 * s), "TEZ", font=fnt("Anton-Regular.ttf", 24 * s), fill=RED, anchor="mm")
    if visor_up: d.rounded_rectangle(P(40, 70, 260, 120), radius=20 * s, fill=(70, 90, 120, 200), outline=INK, width=5 * s)
    else: d.rounded_rectangle(P(36, 120, 264, 250), radius=40 * s, fill=(40, 55, 80, 215), outline=INK, width=6 * s)   # dark visor over the eyes
    if not visor_up: d.line(P(70, 140, 120, 140), fill=(200, 220, 255, 180), width=8 * s)
    return ssf(im)
def helmet_on(img, x, y, sc, k=1.0, visor_up=False):
    """Helmet on a character drawn with draw_char(x, y, sc); k<1 drops it in from above."""
    if k <= 0: return
    paste_c(img, helmet_img(visor_up), x, y - 70 * sc - 60 * sc - (1 - eo(k)) * 500, sc * 1.02)
def ride_who(img, who, x, y, t, mood="det", sc=1.0, tilt=0.0, helmet=False, bounce=True):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bob = math.sin(t * 22) * 4 * sc if bounce else 0
    draw_char(lay, who, x - 70 * sc, y - 310 * sc + bob, t, mood, 0.78 * sc, arms=(70, 38))
    if helmet: helmet_on(lay, x - 70 * sc, y - 310 * sc + bob, 0.78 * sc)
    paste_c(lay, bike_img(True, True), x, y + bob * 0.4, sc)
    if tilt: lay = lay.rotate(tilt, Image.BICUBIC, center=(x, y))
    img.alpha_composite(lay)
@lru_cache(None)
def bg_class():
    im = bg_hall().copy(); d = ImageDraw.Draw(im)
    d.rectangle([307, 237, 993, 553], fill=(40, 70, 55))
    d.text((650, 320), "BBA • CLASS 1", font=fnt("Anton-Regular.ttf", 70), fill=WHITE, anchor="mm")
    d.text((650, 420), "WELCOME, SCHOLARS!", font=fnt("Poppins-Black.ttf", 40), fill=YEL, anchor="mm")
    d.text((650, 500), "8:00 AM", font=fnt("Poppins-Black.ttf", 34), fill=(200, 230, 210), anchor="mm")
    return im
def hold_book(img, x, y, sc):
    b = Image.new("RGBA", (190, 140), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
    bd.rounded_rectangle([0, 0, 189, 139], radius=10, fill=(40, 90, 160), outline=INK, width=6); bd.line([(95, 0), (95, 139)], fill=INK, width=5)
    paste_c(img, b, x + 150 * sc, y + 190 * sc, sc * 0.9, rot=-6)

def sc_hook15(img, t, lt):
    img.alpha_composite(bg_street("dawn"))
    (v0,) = L("hook15")
    d = ImageDraw.Draw(img); d.line([(540, 200), (540, 1400)], fill=WHITE, width=10)
    paste_c(img, pill("CLASS", 70, (40, 90, 160), WHITE), 270, 300, eob((t - 0.3) / 0.3), rot=-4)
    paste_c(img, pill("DUTY", 70, RED, WHITE), 810, 300, eob((t - 1.0) / 0.3), rot=4)
    clock(img, 270, 520, 8.0); clock(img, 810, 520, 8.0)
    paste_c(img, emoji("📚", 120), 270, 760, eob((t - 0.4) / 0.3)); paste_c(img, bike_img(True, True), 810, 820, 0.45 * eob((t - 1.1) / 0.3))
    draw_char(img, "H", 540, 1030, t, "shock", 0.9, arms=(-120, 120) if t > 1.5 else (-20, 20))
    dt = word_t(v0, "duty", v0["start"] + 1.3)
    if t > dt: paste_c(img, glow_text("DONO 8 BAJE!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 1330, eob((t - dt) / 0.25) * (1 + 0.03 * math.sin(t * 14)), rot=-3)

def sc_plan15(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    vl, vh, vl2, b = L("plan15")
    if t < b["start"]:
        paste_c(img, bike_img(True, True), 820, 1250, 0.6)
        draw_char(img, "H", 290, 1000, t, "happy" if t < vh["start"] else ("shock" if t < vl2["start"] else "sad"), 0.85,
                  arms=(-20, 20) if t < vh["start"] else (-110, 20), hold=hold_book)
        draw_char(img, "L", 760, 1000, t, "happy", 0.85, arms=(-20, -130) if t < vh["start"] else (-20, 20), laugh=t > vl2["start"] + 1.0)
        hk = (t - vl2["start"] - 0.5) / 0.35 if t > vl2["start"] else 0
        helmet_on(img, 760, 1000, 0.85, hk)
        paste_c(img, pill("7:15 AM", 44, YEL), 150, 420, 1.0)
        if t < vh["start"]:
            k = t - vl["start"]
            paste_c(img, pill("BILAL KA PLAN", 60, (255, 130, 40), WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
            if k > 0.8: paste_c(img, bubble([("TERI DUTY", INK), ("MAIN KARUNGA!", RED)], 44, tail="right"), 720, 560, eob((k - 0.8) / 0.3))
        elif t < vl2["start"]:
            k = t - vh["start"]
            paste_c(img, glow_text("TU?!", "Anton-Regular.ttf", 150, WHITE, (90, 160, 255)), 300, 520, eob(k / 0.25), rot=-6)
            paste_c(img, emoji("🗺️", 100), 760, 560, eob((k - 0.4) / 0.3)); paste_c(img, glow_text("?", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), 860, 500, eob((k - 0.6) / 0.3), rot=10)
        else:
            k = t - vl2["start"]
            paste_c(img, pill("HELMET = DISGUISE", 56, RED, WHITE), W / 2, 260, eob((k - 0.6) / 0.3), rot=-3)
            if k > 1.2: paste_c(img, emoji("😎", 100), 900, 560, eob((k - 1.2) / 0.3)); paste_c(img, emoji("🤦", 110), 300, 560, eob((k - 1.4) / 0.3), rot=-8)
    else:
        k = t - b["start"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 500, 1350); img.alpha_composite(lay)
        draw_char(img, "H", 230, 1000, t, "shock", 0.8, arms=(-20, 20), hold=hold_book)
        ride_who(img, "L", lerp(720, 1250, eio(k / 0.7)), 1240, t, "happy", 0.85, tilt=6 * math.sin(t * 9), helmet=True)
        stamp(img, "VROOOM!", 620, 420, k, (255, 130, 40), -6, 110)
        dust(img, lerp(500, 1200, eo(k / 0.6)), 1330, t, 3)

def sc_class15(img, t, lt):
    img.alpha_composite(bg_class())
    v1, vl, vh, v2, b = L("class15")
    took = t > v2["start"] + 0.6
    # the professor at the blackboard
    px = 820 if t < v2["start"] else lerp(820, 600, eo((t - v2["start"]) / 0.4))
    draw_char(img, "P", px, 860, t, "happy" if t < vl["start"] else ("det" if t < v2["start"] else "det"), 0.75,
              arms=(-20, -120) if t < vl["start"] else ((-20, 20) if not took else (-20, 110)), hold=hold_phone if took else None)
    front_desk(img, 1230)
    draw_char(img, "H", 330, 1000, t, "happy" if t < vl["start"] else ("shock" if t < vh["start"] or t > v2["start"] else "det"), 0.88,
              arms=(-20, 20) if t < vl["start"] or took else (-20, 110), hold=hold_phone if (vl["start"] - 0.4 < t and not took) else None)
    if t < vl["start"]:
        k = t - v1["start"]
        paste_c(img, pill("PEHLI CLASS!", 60, GRN, WHITE), 300, 640, eob(k / 0.3), rot=-4)
        for j in range(5):
            q = (k * 0.6 + j * 0.2) % 1
            paste_c(img, emoji("⭐", 50), 120 + j * 200, 700 - q * 300, 0.9, alpha=1 - q)
        if k > 1.8: paste_c(img, glow_text("SAPNA SACH!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 1150, eob((k - 1.8) / 0.25), rot=-3)
    if vl["start"] - 0.4 < t < vh["start"]:
        k = t - vl["start"] + 0.4
        paste_c(img, emoji("📳", 90), 470, 960, 1.0, rot=12 * math.sin(t * 30))
        kin = eob((k - 0.2) / 0.3)
        call_inset(img, "L", 760, 1000 - 460, t, "shock", ((150, 200, 240), (255, 200, 150)), "BILAL • DUTY PE", kin, arms=(-20, 20))
        # helmet on the inset's Bilal: canvas (440x520, head at x=220, y=230) framed with a 12 px border
        helmet_on(img, 760, 540 + (230 + 12 - 272) * kin, 0.72 * kin, 1.0)
        if k > 0.9: paste_c(img, pill("GHAR NAHI MIL RAHA!", 50, RED, WHITE), W / 2, 220, eob((k - 0.9) / 0.3), rot=-3)
    elif vh["start"] <= t < v2["start"]:
        k = t - vh["start"]
        paste_c(img, emoji("🤫", 110), 160, 640, eob(k / 0.25))
        paste_c(img, pill("LOCATION SENT", 50, (40, 90, 200), WHITE), 330, 780, eob((k - 0.3) / 0.3), rot=3)
        paste_c(img, emoji("📍", 80), 600, 760, eob((k - 0.4) / 0.3))
        if k > 1.0: paste_c(img, emoji("👀", 90), 760, 560, eob((k - 1.0) / 0.3))
    elif t >= v2["start"]:
        k = t - v2["start"]
        stamp(img, "PHONE ZABT!", W / 2, 260, k - 0.4, RED, -6, 110)
        paste_c(img, emoji("😱", 110), 150, 640, eob((k - 0.5) / 0.3))
        if t > b["start"]: paste_c(img, bubble([("CLASS MEIN", INK), ("PHONE?!", RED)], 46, tail="right"), 700, 520, eob((t - b["start"]) / 0.25))

def sc_msg15(img, t, lt):
    img.alpha_composite(bg_center("day"))
    v1, v2, b = L("msg15")
    draw_char(img, "H", 300, 1010, t, "shock" if t < b["start"] else "det", 0.9, arms=(-20, 110) if t < b["start"] else (-120, 120), hold=hold_phone if t < b["start"] else None)
    paste_c(img, pill("BREAK • 10:30 AM", 44, YEL), 300, 640, eob((t - v1["start"]) / 0.3), rot=-3)
    if t < v2["start"]:
        rows = [("BILAL  (5)", (255, 130, 40)), ("MANAGER  (4)", RED), ("9 MISSED CALLS", INK)]
        paste_c(img, phone_card("MISSED CALLS", rows, v1["start"] + 0.2, t, RED, 600), 720, 620, eob((t - v1["start"] - 0.1) / 0.3) * 0.92, rot=3)
        paste_c(img, emoji("📵", 90), 900, 300, eob((t - v1["start"] - 0.6) / 0.3))
    elif t < b["start"]:
        rows = [("CUSTOMER COMPLAINT:", INK), ("RIDER NE SAMOSAY", RED), ("KHA LIYE!", RED), ("OFFICE AAO - ABHI!", (40, 90, 200))]
        paste_c(img, phone_card("TEZ DELIVERY", rows, v2["start"] + 0.1, t, (40, 90, 200), 660), 700, 640, eob((t - v2["start"]) / 0.3) * 0.92, rot=-3)
        paste_c(img, emoji("🥟", 90), 980, 330, eob((t - v2["start"] - 1.2) / 0.3), rot=10)
    else:
        k = t - b["start"]
        stamp(img, "BILAAAL!", W / 2, 360, k, (255, 130, 40), -5, 140)
        paste_c(img, emoji("🤦", 160), 760, 760, eob(k / 0.2), rot=-8)

def sc_office15(img, t, lt):
    img.alpha_composite(bg_office())
    v1, vl, vh, v2, b, va = L("office15")
    hx = lerp(-200, 190, eo((t - v1["start"]) / 0.7))
    mm = "det" if t < vh["start"] else ("n" if t < v2["start"] else "happy")
    draw_char(img, "M", 880, 980, t, mm, 0.85, arms=(-20, 20) if t < v2["start"] else (-20, -120), hold=clipboard)
    draw_char(img, "L", 520, 1010, t, "happy" if t < vl["start"] else ("shock" if t < vh["start"] else "sad"), 0.82,
              arms=(-20, 110) if t < v2["start"] else (-20, 20), hold=hold_samosa if t < v2["start"] else None, laugh=vl["start"] < t < vl["end"])
    helmet_on(img, 520, 1010, 0.82, 1.0, visor_up=t > vl["start"])
    draw_char(img, "H", hx, 1000, t, "shock" if t < vh["start"] else ("det" if t < v2["start"] else "happy"), 0.85,
              arms=(-70, 70) if t < v1["start"] + 0.7 else (-20, 20))
    if t < vl["start"]:
        k = t - v1["start"]
        paste_c(img, pill("10:45 AM • OFFICE", 46, YEL), W / 2, 230, eob(k / 0.3), rot=-3)
        if k > 1.3: paste_c(img, bubble([("YEH KAUN HAI?!", RED)], 48, tail="right"), 820, 560, eob((k - 1.3) / 0.3))
        if k > 1.0: paste_c(img, emoji("😬", 80), 520, 560, eob((k - 1.0) / 0.3))
    elif t < vh["start"]:
        k = t - vl["start"]
        paste_c(img, pill("SAMOSA QUALITY CHECK", 50, (255, 130, 40), WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        if k > 1.6: paste_c(img, emoji("😂", 90), 180, 560, eob((k - 1.6) / 0.3)); paste_c(img, emoji("😡", 90), 900, 560, eob((k - 1.8) / 0.3))
    elif t < v2["start"]:
        k = t - vh["start"]
        paste_c(img, pill("SUBAH: CLASS", 56, (40, 90, 160), WHITE), W / 2, 260, eob((k - 0.6) / 0.3), rot=-3)
        ct = word_t(vh, "shaam", vh["start"] + 2.2)
        if t > ct - 0.1: paste_c(img, pill("SHAAM: DOUBLE DUTY", 56, RED, WHITE), W / 2, 380, eob((t - ct + 0.1) / 0.3), rot=3)
        paste_c(img, emoji("🙏", 90), 200, 600, eob((k - 0.2) / 0.3))
    elif t < b["start"]:
        k = t - v2["start"]
        paste_c(img, bubble([("THEEK HAI!", GRN)], 52, tail="right"), 820, 560, eob(k / 0.3))
        paste_c(img, pill("DUTY: 2 PM - 10 PM", 54, GRN, WHITE), W / 2, 260, eob((k - 0.3) / 0.3), rot=-3)
        st_ = word_t(v2, "samoson", v2["start"] + 1.8)
        if t > st_ - 0.1: paste_c(img, pill("SAMOSAY: -Rs 150 (TANKHWAH SE)", 40, RED, WHITE), W / 2, 380, eob((t - st_ + 0.1) / 0.3) * (1 + 0.03 * math.sin(t * 12)), rot=2)
    else:
        k = t - b["start"]
        stamp(img, "CLASS + NAUKRI: BACH GAYE", W / 2, 300, k, GRN, -5, 76)
        if t > va["start"]: paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 530, eob((t - va["start"]) / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 60), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff15(img, t, lt):
    img.alpha_composite(bg_street("night"))
    va, vh, ol = L("cliff15")
    paste_c(img, bike_img(True, True), 820, 1260, 0.55)
    draw_char(img, "H", 300, 1000, t, "shock", 0.9, arms=(-20, 110) if t < vh["start"] else (-20, 20), hold=hold_phone if t < vh["start"] else None)
    paste_c(img, pill("10:15 PM", 44, YEL), 150, 420, 1.0)
    if t < vh["start"] + 0.2:
        kin = eob((t - va["start"] + 0.3) / 0.35) * (1 - eo((t - vh["start"]) / 0.2))
        call_inset(img, "A", 760, 640, t, "sad", ((240, 210, 170), (210, 170, 130)), "AMMI • LAHORE", kin)
        ht = word_t(va, "hospital", va["start"] + 1.0)
        if t > ht - 0.1: paste_c(img, pill("ABBU: HOSPITAL", 60, RED, WHITE), W / 2, 260, eob((t - ht + 0.1) / 0.3) * (1 + 0.04 * math.sin(t * 14)), rot=-3); paste_c(img, emoji("🏥", 90), 940, 360, eob((t - ht) / 0.3))
    else:
        k = t - vh["start"]
        paste_c(img, pill("ABBU: HOSPITAL", 60, RED, WHITE), W / 2, 260, 1.0, rot=-3)
        paste_c(img, glow_text("JEB: Rs 0", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), 680, 600, eob((k - 0.6) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, emoji("😰", 110), 300, 640, eob((k - 0.3) / 0.3))


# ======================= DAY 16 (Paanch Hazaar): night office tint, packet prop, Rs 5,000 notes (reusable)
def night_tint(img, a=110): img.alpha_composite(Image.new("RGBA", (W, H), (12, 14, 40, a)))
@lru_cache(None)
def packet_img():
    s = SS; im = Image.new("RGBA", (300 * s, 220 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    P = lambda *xy: [v * s for v in xy]
    d.rounded_rectangle(P(8, 8, 292, 212), radius=14 * s, fill=(176, 128, 78), outline=INK, width=7 * s)
    d.line(P(150, 8, 150, 212), fill=(240, 225, 190), width=10 * s); d.line(P(8, 110, 292, 110), fill=(240, 225, 190), width=10 * s)
    d.ellipse(P(124, 84, 176, 136), fill=(190, 30, 40), outline=INK, width=5 * s)
    d.text((40 * s, 40 * s), "?", font=fnt("Anton-Regular.ttf", 56 * s), fill=(110, 70, 40), anchor="mm")
    return ssf(im)
def hold_packet(img, x, y, sc): paste_c(img, packet_img(), x - 150 * sc, y + 170 * sc, sc * 0.75, rot=8)
def hold_notes5000(img, x, y, sc): paste_c(img, notes_img(5000, 240), x - 140 * sc, y + 200 * sc, sc * 0.9, rot=8)

def sc_hook16(img, t, lt):
    img.alpha_composite(bg_street("night"))
    (v0,) = L("hook16")
    draw_char(img, "H", 330, 1010, t, "shock", 0.95, arms=(-20, 110), hold=hold_phone)
    paste_c(img, pill("10:15 PM", 44, YEL), 150, 420, 1.0)
    paste_c(img, emoji("🏥", 150), 800, 560, eob((t - 1.4) / 0.3) * (1 + 0.04 * math.sin(t * 8)))
    paste_c(img, pill("ABBU: HOSPITAL", 60, RED, WHITE), W / 2, 260, eob((t - 1.5) / 0.3), rot=-3)
    zt = word_t(v0, "zero", v0["start"] + 2.4)
    if t > zt - 0.1:
        k = t - zt + 0.1
        paste_c(img, glow_text("JEB: Rs 0", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), 720, 820, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-4)
        paste_c(img, emoji("😰", 100), 900, 1000, eob((k - 0.2) / 0.3))

def sc_call16(img, t, lt):
    img.alpha_composite(bg_street("night"))
    va, vh = L("call16")
    draw_char(img, "H", 280, 1010, t, "shock" if t < vh["start"] else "det", 0.9, arms=(-20, 110), hold=hold_phone)
    call_inset(img, "A", 770, 640, t, "sad", ((240, 210, 170), (210, 170, 130)), "AMMI • HOSPITAL", eob((t - va["start"] + 0.3) / 0.35) * 0.95)
    if t < vh["start"]:
        pt = word_t(va, "paanch", va["start"] + 1.4)
        if t > pt - 0.1:
            k = t - pt + 0.1
            paste_c(img, glow_text("Rs 5,000", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 250, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
            paste_c(img, pill("SUBAH TAK!", 52, RED, WHITE), 300, 420, eob((k - 0.3) / 0.3), rot=-5)
            paste_c(img, emoji("💉", 90), 960, 1000, eob((k - 0.2) / 0.3), rot=-15)
    else:
        k = t - vh["start"]
        paste_c(img, pill("Rs 5,000 • SUBAH TAK", 50, RED, WHITE), W / 2, 250, 1.0, rot=-3)
        paste_c(img, bubble([("MAIN", INK), ("BHEJUNGA!", (40, 140, 80))], 48, tail="left"), 330, 560, eob(k / 0.3))
        bt = word_t(vh, "bhejunga", vh["start"] + 1.6)
        if t > bt: paste_c(img, pill("PAR KAHAN SE?!", 48, WHITE, RED), 330, 1240, eob((t - bt) / 0.3) * (1 + 0.04 * math.sin(t * 14)), rot=3); paste_c(img, emoji("😬", 80), 560, 1240, eob((t - bt - 0.2) / 0.3))

def sc_office16(img, t, lt):
    img.alpha_composite(bg_office()); night_tint(img, 120)
    v1, v2, b = L("office16")
    draw_char(img, "H", 280, 1020, t, "det" if t < v2["start"] else ("shock" if t < b["start"] else "sad"), 0.9, arms=(-20, 110), hold=hold_phone)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("KOSHISH #1: MANAGER", 48, YEL), W / 2, 240, eob(k / 0.3), rot=-3)
        rows = [("SIR, Rs 5,000", INK), ("ADVANCE MIL SAKTA HAI?", INK), ("ABBU HOSPITAL MEIN HAIN", RED)]
        paste_c(img, phone_card("HAMID → MANAGER", rows, v1["start"] + 0.2, t, (40, 90, 200), 660), 700, 680, eob((k - 0.1) / 0.3) * 0.9, rot=3)
        paste_c(img, emoji("🙏", 80), 520, 1000, eob((k - 0.6) / 0.3))
    else:
        k = t - v2["start"]
        rows = [("SAMOSAY WALAY KO?", (255, 130, 40)), ("ADVANCE?", INK), ("BILKUL NAHI!", RED)]
        paste_c(img, phone_card("MANAGER", rows, v2["start"] + 0.3, t, RED, 640), 700, 660, eob(k / 0.3) * 0.9, rot=-3)
        paste_c(img, emoji("🥟", 90), 960, 380, eob((k - 0.4) / 0.3), rot=12)
        if t > b["start"] - 0.1: stamp(img, "REJECTED!", W / 2, 260, t - b["start"] + 0.1, RED, -8, 120)

def sc_bilal16(img, t, lt):
    img.alpha_composite(bg_room("night"))
    vl, vh = L("bilal16")
    draw_char(img, "H", 290, 1010, t, "sad" if t < vh["start"] else "det", 0.88, arms=(-20, 20) if t < vh["start"] else (-120, 20))
    draw_char(img, "L", 770, 1000, t, "happy", 0.88, arms=(-130, 20) if t < vh["start"] else (-20, 20), hold=hold_phone if t < vh["start"] + 0.6 else None,
              laugh=t > vh["start"] + 0.9)
    if t < vh["start"]:
        k = t - vl["start"]
        paste_c(img, pill("KOSHISH #2: BILAL", 52, (255, 130, 40), WHITE), W / 2, 240, eob(k / 0.3), rot=-3)
        bt = word_t(vl, "phone", vl["start"] + 1.2)
        if t > bt - 0.1:
            paste_c(img, pill("PHONE BECHO = Rs 5,000!", 46, GRN, WHITE), W / 2, 380, eob((t - bt + 0.1) / 0.3), rot=3)
            paste_c(img, emoji("🤑", 90), 960, 560, eob((t - bt) / 0.3))
    else:
        k = t - vh["start"]
        paste_c(img, pill("KOSHISH #2: BILAL", 52, (255, 130, 40), WHITE), W / 2, 240, 1.0, rot=-3)
        # the phone pops: it's plastic
        paste_c(img, phone_img(False), 620, lerp(1120, 560, eo(k / 0.4)), 1.2, rot=-20 + 360 * eo(k / 0.6))
        if k > 0.5: stamp(img, "DUMMY!", 620, 420, k - 0.5, RED, -8, 110)
        paste_c(img, emoji("🤦", 110), 180, 620, eob((k - 0.3) / 0.3), rot=-8)
        if k > 1.1: paste_c(img, emoji("😂", 90), 940, 620, eob((k - 1.1) / 0.3))
        if k > 1.2: paste_c(img, pill("DAY 3 WALA!", 44, YEL), 820, 1260, eob((k - 1.2) / 0.3), rot=-3)

def sc_rauf16(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img)
    v1, vr, vh, b, vr2 = L("rauf16")
    loud = vr["start"] < t < vr["end"]
    gave = t > vr2["start"]
    draw_char(img, "R", 790, 960 + (math.sin(t * 40) * 5 if loud else 0), t, "det" if t < vr2["start"] else "n", 1.0,
              arms=(-130, 20) if loud else ((-20, 20) if not gave else (-110, 20)), hold=hold_notes5000 if gave else None)
    hx = lerp(-150, 270, eo((t - v1["start"]) / 0.7))
    draw_char(img, "H", hx, 1010, t, "det" if t < vr["start"] else ("shock" if t < vh["start"] else ("sad" if t < vr2["start"] else "happy")), 0.9,
              arms=(-20, 20) if t < vh["start"] or gave else (-100, -100))
    if t < vr["start"]:
        k = t - v1["start"]
        paste_c(img, pill("KOSHISH #3", 54, (40, 110, 70), WHITE), W / 2, 470, eob(k / 0.3), rot=-3)
        clock(img, 150, 640, 0.0); paste_c(img, pill("12:00 AM", 40, YEL), 150, 770, eob(k / 0.3))
    elif t < vh["start"]:
        k = t - vr["start"]
        pt = word_t(vr, "pagal", vr["start"] + 1.0)
        paste_c(img, glow_text("Rs 5,000?!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 500, eob(k / 0.25), rot=-3)
        if t > pt - 0.1: paste_c(img, glow_text("PAGAL HO?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), 760, 650, eob((t - pt + 0.1) / 0.25) * (1 + 0.04 * math.sin(t * 16)), rot=5)
    elif t < b["start"]:
        k = t - vh["start"]
        paste_c(img, pill("ABBU KA ILAAJ", 54, RED, WHITE), W / 2, 480, eob(k / 0.3), rot=-3)
        mt = word_t(vh, "muft", vh["start"] + 1.6)
        if t > mt - 0.1: paste_c(img, pill("MUFT KAAM • HAR RAAT", 50, YEL), W / 2, 600, eob((t - mt + 0.1) / 0.3), rot=3)
    elif t < vr2["start"]:
        k = t - b["start"]
        paste_c(img, bubble([("…", INK)], 70, tail="right"), 760, 560, eob(k / 0.2))
        paste_c(img, emoji("😟", 80), 280, 640, eob(k / 0.2))
    else:
        k = t - vr2["start"]
        paste_c(img, glow_text("ADVANCE: Rs 5,000", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 490, eob(k / 0.3), rot=-3)
        rt = word_t(vr2, "rona", vr2["start"] + 1.4)
        if t > rt - 0.1: paste_c(img, pill("RONA BAND KARO!", 50, (40, 110, 70), WHITE), W / 2, 620, eob((t - rt + 0.1) / 0.3), rot=3)
        if k > 0.6: paste_c(img, emoji("🥹", 90), 470, 700, eob((k - 0.6) / 0.3))

def sc_send16(img, t, lt):
    img.alpha_composite(bg_street("night"))
    v1, va, b, vb = L("send16")
    draw_char(img, "H", 290, 1010, t, "det" if t < va["start"] else "happy", 0.9, arms=(-20, 110) if t < b["start"] else (-120, 120),
              hold=hold_phone if t < b["start"] else None)
    clock(img, 150, 330, 1.0); paste_c(img, pill("1:00 AM", 40, YEL), 150, 460, 1.0)
    if t < va["start"]:
        k = t - v1["start"]
        rows = [("AMMI • LAHORE", INK), ("Rs 5,000", (40, 140, 80)), ("SENT!", (40, 140, 80))]
        paste_c(img, phone_card("PAISE BHEJO", rows, v1["start"] + 0.3, t, (40, 150, 100), 620), 720, 660, eob(k / 0.3) * 0.9, rot=3)
        if k > 1.0: paste_c(img, emoji("✅", 100), 930, 900, eob((k - 1.0) / 0.3))
    elif t < b["start"]:
        k = t - va["start"]
        call_inset(img, "A", 770, 640, t, "happy", ((240, 210, 170), (210, 170, 130)), "AMMI • HOSPITAL", eob(k / 0.3) * 0.95)
        it = word_t(va, "abbu", va["start"] + 1.2)
        if t > it - 0.1: paste_c(img, pill("ABBU THEEK HAIN!", 56, GRN, WHITE), W / 2, 250, eob((t - it + 0.1) / 0.3), rot=-3); paste_c(img, emoji("❤️", 80), 960, 1000, eob((t - it) / 0.3) * (1 + 0.08 * math.sin(t * 6)))
    else:
        k = t - b["start"]
        paste_c(img, pill("ABBU THEEK HAIN!", 56, GRN, WHITE), W / 2, 250, 1.0, rot=-3)
        paste_c(img, emoji("🙏", 130), 760, 700, eob(k / 0.3))
        if t > vb["start"] - 0.1: paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 450, eob((t - vb["start"] + 0.1) / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "🎉"][j % 2], 56), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff16(img, t, lt):
    img.alpha_composite(bg_rauf("night")); night_tint(img, 130)
    v1, v2, vh, ol = L("cliff16")
    lean = 0.0 if t < v1["start"] else eo((t - v1["start"]) / 0.5)
    draw_char(img, "R", 760 - 60 * lean, 980, t, "det", 1.0, arms=(-110, 20), hold=hold_packet)
    draw_char(img, "H", 280, 1010, t, "n" if t < v1["start"] + 1.0 else "shock", 0.9, arms=(-20, 20))
    paste_c(img, pill("RAAT 1:30 AM", 40, YEL), 200, 560, 1.0)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, glow_text("EK SHART…", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.3), rot=-3)
        dt = word_t(v1, "kal", v1["start"] + 1.6)
        if t > dt - 0.1: paste_c(img, pill("KAL RAAT 2 BAJE", 54, RED, WHITE), W / 2, 420, eob((t - dt + 0.1) / 0.3), rot=3)
    elif t < vh["start"]:
        k = t - v2["start"]
        paste_c(img, pill("KAL RAAT 2 BAJE", 54, RED, WHITE), W / 2, 420, 1.0, rot=3)
        stamp(img, "KHOLNA MAT!", W / 2, 260, k - 0.1, RED, -6, 110)
        bt = word_t(v2, "batana", v2["start"] + 1.4)
        if t > bt - 0.1: paste_c(img, emoji("🤫", 110), 470, 620, eob((t - bt + 0.1) / 0.3))
    else:
        k = t - vh["start"]
        paste_c(img, glow_text("PACKET MEIN", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 250, eob(k / 0.3), rot=-3)
        paste_c(img, glow_text("KYA HAI?!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 410, eob((k - 0.4) / 0.3) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, glow_text("?", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), 760, 1150, eob((k - 0.6) / 0.3) * (1 + 0.06 * math.sin(t * 9)), rot=12)



# ======================= DAY 17: Raat 2 Baje (the sealed packet; Amma ji = Seth Rauf's mother; police naka)
@lru_cache(None)
def packet_open_img():
    """Opened packet: dawai boxes + strips and a folded chit. 420x300."""
    im = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(20, 110), (400, 110), (370, 290), (50, 290)], fill=(176, 128, 78), outline=INK)
    d.polygon([(20, 110), (90, 30), (150, 110)], fill=(196, 148, 98), outline=INK); d.polygon([(400, 110), (330, 30), (270, 110)], fill=(196, 148, 98), outline=INK)
    d.rounded_rectangle([80, 70, 190, 200], radius=8, fill=WHITE, outline=INK, width=5); d.rectangle([80, 100, 190, 130], fill=(60, 150, 255))
    d.text((135, 165), "+", font=fnt("Anton-Regular.ttf", 50), fill=RED, anchor="mm")
    d.rounded_rectangle([200, 60, 300, 190], radius=8, fill=(250, 240, 200), outline=INK, width=5); d.rectangle([200, 90, 300, 115], fill=(40, 190, 110))
    for k in range(2):
        for j in range(3): d.ellipse([214 + j * 28, 130 + k * 26, 234 + j * 28, 150 + k * 26], fill=(230, 60, 70), outline=INK, width=2)
    d.polygon([(300, 80), (390, 60), (400, 160), (310, 175)], fill=WHITE, outline=INK); d.line([(320, 100), (380, 88)], fill=(90, 90, 110), width=4); d.line([(322, 125), (385, 113)], fill=(90, 90, 110), width=4)
    return im
@lru_cache(None)
def chit17():
    im = Image.new("RGBA", (760, 440), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 750, 430], radius=16, fill=(252, 248, 230), outline=INK, width=7)
    for y in range(110, 420, 70): d.line([(40, y), (720, y)], fill=(180, 200, 230), width=3)
    d.text((380, 150), "AMMI,", font=fnt("Anton-Regular.ttf", 90), fill=(40, 60, 150), anchor="mm")
    d.text((380, 260), "MAAF KARNA…", font=fnt("Anton-Regular.ttf", 90), fill=(40, 60, 150), anchor="mm")
    d.text((520, 370), "— AAPKA RAUF", font=fnt("Anton-Regular.ttf", 64), fill=(170, 40, 50), anchor="mm")
    return im
@lru_cache(None)
def bg_haveli():
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    for y in range(0, 1200 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc((8, 10, 28), (40, 36, 70), y / (1200 * s)))
    d.ellipse(P(820, 140, 920, 240), fill=(250, 245, 210))
    rs = np.random.default_rng(9)
    for _ in range(30):
        x_, y_ = rs.uniform(0, W), rs.uniform(40, 420); d.ellipse(P(x_, y_, x_ + 4, y_ + 4), fill=(230, 230, 255))
    d.rectangle(P(60, 420, 1020, 1200), fill=(92, 70, 72), outline=INK, width=8)
    for x in range(60, 1020, 80): d.rectangle(P(x, 400, x + 50, 440), fill=(92, 70, 72), outline=INK, width=4)   # battlements
    for y in range(470, 1200, 60):
        for x in range(60 + (y // 60 % 2) * 40, 1020, 80): d.rectangle(P(x, y, x + 78, y + 58), outline=(72, 54, 58), width=2)
    for wx in (140, 800):   # arched windows, one with a candle glow
        d.rectangle(P(wx, 560, wx + 140, 760), fill=(30, 26, 40) if wx == 140 else (240, 190, 90), outline=INK, width=6); d.chord(P(wx, 490, wx + 140, 630), 180, 360, fill=(30, 26, 40) if wx == 140 else (240, 190, 90), outline=INK, width=6)
        d.line(P(wx + 70, 500, wx + 70, 760), fill=INK, width=5)
    d.chord(P(330, 640, 750, 1000), 180, 360, fill=(20, 16, 24), outline=INK, width=8); d.rectangle(P(330, 820, 750, 1200), fill=(20, 16, 24), outline=INK, width=8)
    d.rectangle(P(0, 1200, W, H), fill=(50, 46, 58))
    d.rectangle(P(300, 1200, 780, 1240), fill=(110, 100, 105), outline=INK, width=4)
    return ssf(im)
def haveli_door(img, k):
    """Two wooden door leaves in the arch; k = 0 closed .. 1 open."""
    d = ImageDraw.Draw(img); half = 210 * (1 - 0.8 * eo(k))
    for sx, x0 in ((1, 330), (-1, 750)):
        xa, xb = (x0, x0 + half) if sx > 0 else (x0 - half, x0)
        d.rectangle([xa, 820, xb, 1200], fill=(110, 66, 40), outline=INK, width=6)
        for j in range(3): d.ellipse([(xa + xb) / 2 - 10, 900 + j * 100, (xa + xb) / 2 + 10, 920 + j * 100], fill=(210, 170, 70), outline=INK, width=2)
def lantern(img, x, y, t):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x - 200, y - 200, x + 200, y + 200], fill=(255, 200, 90, int(90 + 20 * math.sin(t * 9))))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(img); d.line([(x, y - 90), (x, y - 50)], fill=INK, width=6)
    d.rounded_rectangle([x - 40, y - 50, x + 40, y + 50], radius=10, fill=(255, 220, 120), outline=INK, width=6); d.ellipse([x - 12, y - 20, x + 12, y + 20], fill=(255, 140, 40))
def hold_lantern(img, x, y, sc): lantern(img, x - 150 * sc, y + 210 * sc, 0.0)
def hold_packet_r(img, x, y, sc): paste_c(img, packet_img(), x + 150 * sc, y + 170 * sc, sc * 0.75, rot=-8)
def hold_notes500(img, x, y, sc): paste_c(img, notes_img(500, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def barrier(img, y=1180):
    d = ImageDraw.Draw(img)
    for x in (560, 1060): d.rectangle([x - 14, y - 160, x + 14, y + 60], fill=(200, 200, 205), outline=INK, width=4)
    for k in range(6): d.rectangle([560 + k * 84, y - 150, 560 + (k + 1) * 84, y - 110], fill=RED if k % 2 == 0 else WHITE, outline=INK, width=3)
def torch_beam(img, x, y, tx, ty, a=110):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).polygon([(x, y - 12), (x, y + 12), (tx + 150, ty + 160), (tx - 150, ty - 160)], fill=(255, 240, 170, a))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(14)))
def dogs(img, x, t, n=3, y=1290):
    for j in range(n):
        paste_c(img, emoji("🐕", 150 - j * 15), x - j * 190, y - abs(math.sin(t * 14 + j)) * 30 - j * 20)
        if ((t + j * 0.2) % 0.5) < 0.3: paste_c(img, pill("BHOW!", 40, WHITE, INK), x - j * 190 - 30, y - 150 - j * 20, 1.0, rot=-10 + j * 8)

def sc_hook17(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 60)
    (v0,) = L("hook17")
    draw_char(img, "H", 330, 1010, t, "shock", 0.95, arms=(-110, 20), hold=hold_packet)
    clock(img, 160, 420, 2.0); paste_c(img, pill("2:00 AM", 44, YEL), 160, 550, 1.0)
    paste_c(img, packet_img(), 780, 700, eob((t - 1.4) / 0.3) * 1.5 * (1 + 0.04 * math.sin(t * 8)), rot=-8)
    kt = word_t(v0, "kholna", v0["start"] + 2.2)
    if t > kt - 0.1: stamp(img, "KHOLNA MAT!", 760, 960, t - kt + 0.1, RED, -8, 100)
    if t > 1.6: paste_c(img, pill("SETH KA PACKET", 54, (30, 100, 70), WHITE), W / 2, 250, eob((t - 1.6) / 0.3), rot=-3)

def sc_bilal17(img, t, lt):
    img.alpha_composite(bg_room("night")); bulb_glow(img, 40)
    v1, vh, v2, b = L("bilal17")
    sn = t > b["start"]; k = t - b["start"]
    lean = eo((t - v2["start"]) / 0.4) if t > v2["start"] and not sn else 0
    draw_char(img, "L", 790 - 140 * lean, 1000 + (math.sin(t * 50) * 8 if sn and k < 0.4 else 0), t, "happy" if not sn else "shock", 0.88,
              arms=(-130, 20) if t < vh["start"] else (-20, 20), laugh=sn and k > 0.3)
    # packet: in Hamid's hand, flies up on the sneeze and lands back
    if not sn: draw_char(img, "H", 290, 1010, t, "n" if t < vh["start"] else "det", 0.88, arms=(-110, 20), hold=hold_packet)
    else:
        q = min(1, k / 0.6); px = lerp(150, 330, q); py = 1180 - 700 * 4 * q * (1 - q) - 0 * q
        draw_char(img, "H", 290, 1010, t, "shock", 0.88, arms=(-140, 140))
        paste_c(img, packet_img(), px + 40, py - 120 * q, 0.9, rot=q * 360)
    if t < vh["start"]:
        k1 = t - v1["start"]
        paste_c(img, pill("BILAL KA IDEA", 52, (255, 130, 40), WHITE), W / 2, 240, eob(k1 / 0.3), rot=-3)
        nt = word_t(v1, "note", v1["start"] + 1.0)
        if t > nt - 0.1: paste_c(img, glow_text("NOTE HONGE?!", "Anton-Regular.ttf", 110, YEL, (40, 150, 90)), W / 2, 420, eob((t - nt + 0.1) / 0.25), rot=3); paste_c(img, emoji("🤑", 90), 900, 600, eob((t - nt) / 0.3))
    elif t < v2["start"]:
        k2 = t - vh["start"]
        paste_c(img, glow_text("NAHI!", "Anton-Regular.ttf", 150, WHITE, (230, 60, 70)), W / 2, 330, eob(k2 / 0.25), rot=-4)
        paste_c(img, emoji("🙅", 100), 170, 600, eob((k2 - 0.2) / 0.3))
        paste_c(img, pill("SETH NE MANA KIYA HAI", 46, RED, WHITE), W / 2, 480, eob((k2 - 0.4) / 0.3), rot=3)
    elif not sn:
        k3 = t - v2["start"]
        paste_c(img, pill("SOONGH TOH LE!", 52, YEL), W / 2, 280, eob(k3 / 0.3), rot=-3)
        paste_c(img, emoji("👃", 90), 560, 640, eob((k3 - 0.3) / 0.3) * (1 + 0.1 * math.sin(t * 20)))
        if k3 > 0.5: paste_c(img, text_img("SNIFF… SNIFF…", "Poppins-Black.ttf", 50, WHITE, 6, INK), 620, 480, eob((k3 - 0.5) / 0.3), rot=-6)
    else:
        paste_c(img, glow_text("AAACHHOO!", "Anton-Regular.ttf", 150, WHITE, (255, 130, 40)), W / 2, 330, eob(k / 0.2) * (1 + 0.05 * math.sin(t * 30)), rot=-5)
        paste_c(img, emoji("🤧", 110), 860, 560, eob(k / 0.2))

def sc_ride17(img, t, lt):
    v1, v2, b, v3, v4 = L("ride17")
    img.alpha_composite(bg_road("night")); night_tint(img, 70)
    pt = word_t(v2, "puncture", v2["start"] + 1.3)
    if t < pt:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 14, 300, 1350); img.alpha_composite(lay); dust(img, 260, 1330, t, 3)
        ride(img, 520, 1230, t, "det", 1.0, tilt=4, dent=True, box=True)
        if t < v2["start"]:
            k = t - v1["start"]
            clock(img, 160, 420, 1.5); paste_c(img, pill("1:30 AM", 44, YEL), 160, 550, 1.0)
            paste_c(img, pill("PURANI HAVELI • 10 KM", 52, YEL), W / 2, 260, eob(k / 0.3), rot=-3)
            paste_c(img, packet_img(), 860, 560, eob((k - 0.4) / 0.3) * 0.8, rot=8)
        else:
            paste_c(img, pill("AADHA RAASTA…", 52, WHITE, INK), W / 2, 260, eob((t - v2["start"]) / 0.3), rot=-3)
    elif t < v3["start"]:
        k = t - pt; sh = math.sin(t * 60) * 10 * max(0, 1 - k / 0.5)
        ride(img, 520 + sh, 1240, t, "shock", 1.0, tilt=-3, dent=True, box=True, bounce=False)
        paste_c(img, glow_text("PUNCTURE!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.25), rot=-4)
        if t > b["start"] - 0.05:
            paste_c(img, emoji("💨", 120), 300, 1330, eob((t - b["start"]) / 0.2), rot=10)
            paste_c(img, glow_text("PHUSSS…", "Anton-Regular.ttf", 110, YEL, (120, 120, 140)), 380, 470, eob((t - b["start"]) / 0.2), rot=4)
    elif t < v4["start"]:
        k = t - v3["start"]
        ride(img, 600, 1240, t, "shock", 1.0, dent=True, box=True, bounce=False)
        dogs(img, lerp(-120, 330, eo(k / 0.8)), t)
        paste_c(img, glow_text("TEEN KUTTAY!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 300, eob((k - 0.3) / 0.25) * (1 + 0.03 * math.sin(t * 14)), rot=-3)
        if k > 0.9: paste_c(img, emoji("😱", 100), 880, 560, eob((k - 0.9) / 0.3))
    else:   # pushing the bike at a run, dogs chasing, clock ticks to 2:00
        k = t - v4["start"]; q = k / max(0.1, v4["end"] - v4["start"])
        bx = lerp(380, 820, eio(q)); jmp = abs(math.sin(t * 13)) * 20
        paste_c(img, bike_img(True, True), bx, 1250, 0.85)
        draw_char(img, "H", bx - 300, 960 - jmp, t, "shock", 0.82, arms=(-70, -70))
        dogs(img, bx - 560, t, 3, 1320)
        clock(img, 160, 420, 1.0 + 59 / 60 + q / 60); paste_c(img, pill("1:59 AM" if q < 0.85 else "2:00 AM ✓", 44, YEL if q < 0.85 else GRN, INK if q < 0.85 else WHITE), 160, 550, 1.0)
        paste_c(img, pill("DHAKKA DO… BHAAGO!", 48, RED, WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        speedlines(img, t, 8, 600, 1100)

def sc_haveli17(img, t, lt):
    v1, b, v2 = L("haveli17")
    img.alpha_composite(bg_haveli())
    ok = eo((t - v1["start"] - 1.0) / 1.2)
    haveli_door(img, ok)
    paste_c(img, pill("PURANI HAVELI", 52, YEL), W / 2, 280, eob((t - v1["start"]) / 0.3), rot=-3)
    if t > v1["start"] + 1.0 and t < v2["start"]:
        paste_c(img, text_img("CHARRR…", "Anton-Regular.ttf", 110, WHITE, 8, INK), 760, 560, eob((t - v1["start"] - 1.0) / 0.3), rot=8)
    if t > b["start"] and t < v2["start"]:   # two glowing eyes in the dark doorway
        k = t - b["start"]
        for sx in (-1, 1):
            ImageDraw.Draw(img).ellipse([540 + sx * 50 - 18, 930 - 12, 540 + sx * 50 + 18, 930 + 12], fill=(255, 230, 120))
        paste_c(img, emoji("😨", 110), 230, 720, eob(k / 0.2))
    if t > v2["start"]:
        k = t - v2["start"]
        draw_char(img, "N", 560, 1000 + 40 * (1 - eo(k / 0.5)), t, "n", 0.8, arms=(-110, 15), hold=hold_lantern)
        paste_c(img, pill("BOORHI AMMA?!", 50, (150, 120, 200), WHITE), W / 2, 420, eob((k - 0.6) / 0.3), rot=3)
    draw_char(img, "H", 170, 1060, t, "shock", 0.85, arms=(-110, 20), hold=hold_packet)

def sc_inside17(img, t, lt):
    v1, v2, v3, v4, v5 = L("inside17")
    img.alpha_composite(bg_room("night")); bulb_glow(img, 70)
    gave = t > word_t(v4, "paanch", v4["start"] + 1.2) - 0.1
    draw_char(img, "N", 780, 1000, t, "sad" if t < v3["start"] else ("happy" if t > v4["start"] else "sad"), 0.85,
              arms=(-20, 20) if not (v4["start"] < t < v5["start"] + 0.5) else (-20, -60), hold=hold_notes500 if v4["start"] + 0.4 < t < v5["start"] else None)
    draw_char(img, "H", 280, 1010, t, "n" if t < v2["start"] else ("sad" if t < v3["start"] else "happy"), 0.88,
              arms=(-20, 20) if t < v5["start"] else (-130, 130), hold=hold_notes500 if t > v5["start"] else None)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, packet_open_img(), W / 2, 560, eob(k / 0.3) * 1.25)
        dt = word_t(v1, "dawaiyan", v1["start"] + 1.2)
        if t > dt - 0.1: paste_c(img, pill("DAWAIYAN!", 56, (60, 150, 255), WHITE), 300, 300, eob((t - dt + 0.1) / 0.3), rot=-4); paste_c(img, emoji("💊", 90), 860, 330, eob((t - dt) / 0.3))
        ct = word_t(v1, "chit", v1["end"] - 0.5)
        if t > ct - 0.1: paste_c(img, pill("…AUR EK CHIT", 50, YEL), 760, 780, eob((t - ct + 0.1) / 0.3), rot=4)
    elif t < v3["start"]:
        k = t - v2["start"]
        paste_c(img, chit17(), W / 2, 520, eob(k / 0.35) * 0.95, rot=-3)
        if k > 1.6:   # Amma's tears
            for sx in (-1, 1):
                q = ((k - 1.6) * 1.2 + (sx + 1) * 0.3) % 1
                ImageDraw.Draw(img).ellipse([780 + sx * 38 - 8, 950 + q * 70, 780 + sx * 38 + 8, 970 + q * 70], fill=(120, 190, 255))
    elif t < v4["start"]:
        k = t - v3["start"]
        call_inset(img, "R", 540, 560, t, "det", ((60, 120, 90), (30, 80, 60)), "SETH RAUF", eob(k / 0.3) * 0.85)
        paste_c(img, pill("SAKHT", 50, RED, WHITE), 200, 330, eob((k - 0.2) / 0.3), rot=-6); paste_c(img, emoji("😠", 80), 200, 440, eob((k - 0.3) / 0.3))
        nt = word_t(v3, "naram", v3["start"] + 1.6)
        if t > nt - 0.1: paste_c(img, pill("ANDAR SE NARAM", 50, GRN, WHITE), 800, 860, eob((t - nt + 0.1) / 0.3), rot=5); paste_c(img, emoji("🥹", 80), 960, 760, eob((t - nt) / 0.3))
    elif t < v5["start"]:
        k = t - v4["start"]
        paste_c(img, emoji("🤲", 120), 560, 400, eob(k / 0.3))
        paste_c(img, pill("DUA + Rs 500", 60, GRN, WHITE), W / 2, 250, eob((k - 0.4) / 0.3), rot=-3)
    else:
        k = t - v5["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 380, eob(k / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "🎉"][j % 2], 56), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff17(img, t, lt):
    v1, v2, ol = L("cliff17")
    img.alpha_composite(bg_road("night")); night_tint(img, 90)
    barrier(img)
    fl = (t * 3) % 1 < 0.5   # police light flash
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([700, 200, 1100, 600], fill=((230, 40, 50, 90) if fl else (40, 90, 255, 90)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    guard_char(img, 820, 960, t, 0.95, arm_up=True)
    paste_c(img, pill("POLICE", 34, (40, 60, 120), WHITE), 820, 1180, 1.0)
    torch_beam(img, 680, 1080, 300, 900, 90)
    paste_c(img, bike_img(True, True), 330, 1260, 0.7)
    draw_char(img, "H", 260, 1000, t, "shock", 0.85, arms=(-60, -60))
    if t < v2["start"]:
        k = t - v1["start"]
        clock(img, 160, 420, 2.75); paste_c(img, pill("2:45 AM", 44, YEL), 160, 550, 1.0)
        nt = word_t(v1, "police", v1["start"] + 0.9)
        if t > nt - 0.1: paste_c(img, glow_text("POLICE NAKA!", "Anton-Regular.ttf", 130, WHITE, (40, 90, 255)), W / 2, 260, eob((t - nt + 0.1) / 0.25), rot=-3); paste_c(img, emoji("🚨", 100), 960, 420, eob((t - nt) / 0.3) * (1 + 0.08 * math.sin(t * 12)))
    else:
        k = t - v2["start"]
        paste_c(img, bubble([("KAGHAZ", INK), ("DIKHAO!", RED)], 50, tail="right"), 780, 520, eob(k / 0.25))
        gt = word_t(v2, "ghafoor", v2["start"] + 1.4)
        if t > gt - 0.1: paste_c(img, pill("KAGHAZ: GHAFOOR KE PAAS!", 46, RED, WHITE), W / 2, 260, eob((t - gt + 0.1) / 0.3) * (1 + 0.04 * math.sin(t * 14)), rot=-3); paste_c(img, emoji("😰", 90), 470, 700, eob((t - gt) / 0.3))

# ======================= DAY 18: Kaghaz Dikhao (police naka, Ghafoor asleep, Seth Rauf comes in pajamas, Bilal takes the Rs 500)
def police_light(img, t, cx=900, cy=400):
    fl = (t * 3) % 1 < 0.5
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([cx - 200, cy - 200, cx + 200, cy + 200], fill=((230, 40, 50, 90) if fl else (40, 90, 255, 90)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
def naka_bg(img, t):
    img.alpha_composite(bg_road("night")); night_tint(img, 90); barrier(img); police_light(img, t)
def nightcap(img, x, y, sc, t):
    """Striped night cap with a pom-pom on a character's head (x, y = draw_char anchor)."""
    d = ImageDraw.Draw(img); hy = y - 70 * sc - 150 * sc; sw = math.sin(t * 3) * 10 * sc
    pts = [(x - 120 * sc, hy + 40 * sc), (x + 120 * sc, hy + 40 * sc), (x + 150 * sc + sw, hy - 110 * sc)]
    d.polygon(pts, fill=(90, 140, 230), outline=INK); d.line(pts + [pts[0]], fill=INK, width=int(6 * sc))
    for j in (0.35, 0.65):
        a = (lerp(pts[0][0], pts[2][0], j), lerp(pts[0][1], pts[2][1], j)); b = (lerp(pts[1][0], pts[2][0], j), lerp(pts[1][1], pts[2][1], j))
        d.line([a, b], fill=WHITE, width=int(14 * sc))
    d.rounded_rectangle([x - 130 * sc, hy + 20 * sc, x + 130 * sc, hy + 60 * sc], radius=int(18 * sc), fill=WHITE, outline=INK, width=int(5 * sc))
    d.ellipse([pts[2][0] - 26 * sc, pts[2][1] - 26 * sc, pts[2][0] + 26 * sc, pts[2][1] + 26 * sc], fill=WHITE, outline=INK, width=int(5 * sc))
@lru_cache(None)
def pillow_img():
    im = Image.new("RGBA", (520, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 20, 510, 200], radius=70, fill=(235, 235, 250), outline=INK, width=8)
    for x in range(60, 480, 70): d.line([(x, 40), (x + 20, 180)], fill=(200, 205, 235), width=6)
    return im
@lru_cache(None)
def chit18():
    im = Image.new("RGBA", (780, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 770, 410], radius=16, fill=(252, 248, 230), outline=INK, width=7)
    for y in range(100, 400, 70): d.line([(40, y), (740, y)], fill=(180, 200, 230), width=3)
    d.text((390, 130), "PAISE DOUBLE", font=fnt("Anton-Regular.ttf", 92), fill=(40, 60, 150), anchor="mm")
    d.text((390, 240), "KARKE LAATA HOON!", font=fnt("Anton-Regular.ttf", 80), fill=(40, 60, 150), anchor="mm")
    d.text((520, 345), "— BILAL ;)", font=fnt("Anton-Regular.ttf", 64), fill=(200, 110, 20), anchor="mm")
    return im

def sc_hook18(img, t, lt):
    naka_bg(img, t)
    (v0,) = L("hook18")
    guard_char(img, 820, 960, t, 0.95, arm_up=True); paste_c(img, pill("POLICE", 34, (40, 60, 120), WHITE), 820, 1180, 1.0)
    torch_beam(img, 680, 1080, 300, 900, 100)
    paste_c(img, bike_img(True, True), 330, 1260, 0.7)
    draw_char(img, "H", 260, 1000, t, "shock", 0.85, arms=(-60, -60))
    paste_c(img, pill("2:45 AM", 44, YEL), 160, 420, 1.0)
    kt = word_t(v0, "kaghaz", v0["start"] + 2.0)
    if t > 1.5: paste_c(img, bubble([("KAGHAZ", INK), ("DIKHAO!", RED)], 50, tail="right"), 780, 520, eob((t - 1.5) / 0.25))
    if t > kt - 0.1:
        k = t - kt + 0.1
        paste_c(img, glow_text("KAGHAZ: NAHI!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, emoji("📄", 100), 470, 700, eob((k - 0.1) / 0.3), rot=-10); paste_c(img, emoji("❌", 70), 500, 720, eob((k - 0.3) / 0.3))

def sc_naka18(img, t, lt):
    naka_bg(img, t)
    v1, v2 = L("naka18")
    guard_char(img, 820, 960, t, 0.95, arm_up=t < v2["start"]); paste_c(img, pill("HAVALDAR", 34, (40, 60, 120), WHITE), 820, 1180, 1.0)
    paste_c(img, bike_img(True, True), 330, 1260, 0.7)
    draw_char(img, "H", 260, 1000, t, "shock" if t < v2["start"] else "sad", 0.85, arms=(-60, -60) if t < v2["start"] else (-20, 20))
    if t < v2["start"]:
        k = t - v1["start"]
        tt = word_t(v1, "thane", v1["start"] + 1.3)
        paste_c(img, bubble([("BIKE THANE", INK), ("JAYEGI!", RED)], 50, tail="right"), 760, 500, eob(k / 0.25))
        if t > tt - 0.1:
            q = eo((t - tt + 0.1) / 0.6)
            paste_c(img, emoji("🚓", 170), lerp(1250, 830, q), 1330, 1.0)
            stamp(img, "THANA!", W / 2, 250, t - tt + 0.1, RED, -8, 120)
    else:
        k = t - v2["start"]
        paste_c(img, emoji("🚓", 170), 830, 1330, 1.0)
        paste_c(img, pill("BIKE GAYI =", 56, WHITE, INK), W / 2, 230, eob(k / 0.25), rot=-3)
        nt = word_t(v2, "naukri", v2["start"] + 1.0)
        if t > nt - 0.1:
            paste_c(img, glow_text("NAUKRI GAYI!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 370, eob((t - nt + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
            paste_c(img, emoji("😰", 100), 470, 640, eob((t - nt) / 0.3))

def sc_call18(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 110); police_light(img, t, 980, 300)
    v1, b1, v2, v3, vr, vh, b2, vr2 = L("call18")
    sad = t > vr["start"]
    draw_char(img, "H", 260, 1010, t, "det" if t < b1["start"] else ("shock" if t < v3["start"] else ("det" if t < vh["start"] else "sad" if t < vr2["start"] else "happy")), 0.88,
              arms=(-20, 110), hold=hold_phone)
    if t < v2["start"]:
        k = t - v1["start"]
        rows = [("GHAFOOR CHACHA", INK), ("CALLING…", (90, 90, 110))]
        paste_c(img, phone_card("CALLING", rows, v1["start"] + 0.2, t, (120, 150, 80), 600), 720, 640, eob(k / 0.3) * 0.9, rot=3)
        if t > b1["start"] - 0.1:
            kb = t - b1["start"] + 0.1
            paste_c(img, text_img("TRING… TRING…", "Anton-Regular.ttf", 90, WHITE, 8, INK), W / 2, 260, eob(kb / 0.2) * (1 + 0.05 * math.sin(t * 30)), rot=-4)
    elif t < v3["start"]:
        k = t - v2["start"]
        call_inset(img, "G", 760, 640, t, "sleep", ((70, 80, 120), (40, 45, 80)), "CHACHA GHAFOOR", eob(k / 0.3) * 0.95)
        zzz(img, 860, 420, t)
        stamp(img, "BAND!", 300, 300, k, RED, -8, 120)
        if k > 0.7: paste_c(img, text_img("KHURRR… KHURRR…", "Anton-Regular.ttf", 80, YEL, 8, INK), 700, 1000, eob((k - 0.7) / 0.25) * (1 + 0.05 * math.sin(t * 8)), rot=4); paste_c(img, emoji("😴", 90), 960, 1120, eob((k - 0.8) / 0.3))
    elif t < vr["start"]:
        k = t - v3["start"]
        paste_c(img, pill("AAKHRI UMEED…", 54, YEL), W / 2, 240, eob(k / 0.3), rot=-3)
        rows = [("SETH RAUF", (40, 110, 70)), ("CALLING… 3:00 AM", (90, 90, 110))]
        paste_c(img, phone_card("CALLING", rows, v3["start"] + 0.4, t, (40, 110, 70), 600), 720, 640, eob((k - 0.3) / 0.3) * 0.9, rot=3)
        paste_c(img, emoji("🙏", 90), 560, 1020, eob((k - 0.8) / 0.3))
    else:
        mood = "det" if t < vh["start"] else ("sad" if t < vr2["start"] else "n")
        loud = vr["start"] < t < vr["end"]
        call_inset(img, "R", 760, 620, t + (math.sin(t * 40) * 0.0), mood, ((60, 120, 90), (30, 80, 60)), "SETH RAUF", 0.95 * (1 + (0.02 * math.sin(t * 40) if loud else 0)))
        if t < vh["start"]:
            k = t - vr["start"]
            paste_c(img, glow_text("3 BAJE?!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 250, eob(k / 0.25), rot=-3)
            pt = word_t(vr, "pagal", vr["start"] + 1.0)
            if t > pt - 0.1: paste_c(img, glow_text("PAGAL HO?!", "Anton-Regular.ttf", 100, YEL, (230, 60, 70)), 700, 1000, eob((t - pt + 0.1) / 0.25) * (1 + 0.04 * math.sin(t * 16)), rot=5)
        elif t < b2["start"]:
            k = t - vh["start"]
            paste_c(img, bubble([("AAPKI AMMI KE", INK), ("GHAR SE…", (150, 120, 200))], 46, tail="left"), 330, 470, eob(k / 0.3))
            if k > 1.0: paste_c(img, emoji("🏠", 90), 560, 1040, eob((k - 1.0) / 0.3))
        elif t < vr2["start"]:
            k = t - b2["start"]
            paste_c(img, glow_text("…", "Anton-Regular.ttf", 160, WHITE, (90, 160, 255)), W / 2, 250, eob(k / 0.2))
        else:
            k = t - vr2["start"]
            paste_c(img, pill("10 MINUTE • WAHIN RUKO", 50, (40, 110, 70), WHITE), W / 2, 250, eob(k / 0.3), rot=-3)
            paste_c(img, emoji("😮", 90), 520, 1020, eob((k - 0.4) / 0.3))

def sc_rauf18(img, t, lt):
    naka_bg(img, t)
    v1, vr, v2 = L("rauf18")
    laugh = t > v2["start"]
    draw_char(img, "X", 840, 960, t, "happy" if laugh else "det", 0.9, arms=(-20, 20) if not laugh else (-20, -60), laugh=laugh)
    paste_c(img, pill("HAVALDAR", 34, (40, 60, 120), WHITE), 840, 1170, 1.0)
    paste_c(img, bike_img(True, True), 250, 1290, 0.6)
    draw_char(img, "H", 200, 1020, t, "shock" if t < vr["start"] else ("n" if t < v2["start"] else "happy"), 0.8, arms=(-20, 20))
    rx = lerp(1300, 520, eo((t - v1["start"]) / 0.9)); loud = vr["start"] < t < vr["end"]
    draw_char(img, "R", rx, 980 + (math.sin(t * 40) * 4 if loud else 0), t, "det" if t < v2["start"] else "happy", 0.9,
              arms=(-130, 20) if loud else (-20, 20), hold=hold_cup if t > word_t(vr, "chai", vr["start"] + 1.6) - 0.1 else None)
    nightcap(img, rx, 980, 0.9, t)
    paste_c(img, emoji("🩴", 70), rx + 70, 1400, 1.0, rot=-10)
    if t < vr["start"]:
        k = t - v1["start"]
        paste_c(img, pill("SETH RAUF AAYE!", 54, (40, 110, 70), WHITE), W / 2, 230, eob(k / 0.3), rot=-3)
        pt = word_t(v1, "pajame", v1["start"] + 1.2)
        if t > pt - 0.1:
            paste_c(img, glow_text("PAJAMA +", "Anton-Regular.ttf", 100, WHITE, (90, 160, 255)), W / 2, 370, eob((t - pt + 0.1) / 0.25), rot=3)
            paste_c(img, glow_text("EK CHAPPAL!", "Anton-Regular.ttf", 110, YEL, (255, 130, 40)), W / 2, 490, eob((t - pt - 0.3) / 0.25), rot=-3)
            if t > pt + 0.6: paste_c(img, emoji("😂", 90), 960, 640, eob((t - pt - 0.6) / 0.3))
    elif t < v2["start"]:
        k = t - vr["start"]
        paste_c(img, bubble([("YEH MERA", INK), ("BANDA HAI!", (40, 110, 70))], 50, tail="left"), 560, 330, eob(k / 0.25))
        ct = word_t(vr, "chai", vr["start"] + 1.6)
        if t > ct - 0.1: paste_c(img, pill("CHAI MERI TARAF SE!", 46, YEL), W / 2, 560, eob((t - ct + 0.1) / 0.3), rot=3); paste_c(img, emoji("☕", 80), 860, 660, eob((t - ct) / 0.3))
    else:
        k = t - v2["start"]
        paste_c(img, text_img("HA HA HA!", "Anton-Regular.ttf", 90, WHITE, 8, INK), 840, 560, eob(k / 0.25), rot=6)
        jt = word_t(v2, "jaane", v2["start"] + 1.4)
        if t > jt - 0.1: stamp(img, "JAANE DIYA!", W / 2, 280, t - jt + 0.1, GRN, -6, 110)

def sc_end18(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 70)
    vr, vh, b, va = L("end18")
    turned = b["start"] < t < va["start"]
    rx = 780 + (40 * eo((t - b["start"]) / 0.3) if turned else 0)
    draw_char(img, "R", rx, 980, t, "sad" if t < va["start"] else "happy", 0.9, arms=(-20, 20) if not turned else (-20, -150), hold=None)
    nightcap(img, rx, 980, 0.9, t)
    draw_char(img, "H", 280, 1010, t, "n" if t < va["start"] else "happy", 0.88, arms=(-20, 20) if t < va["start"] else (-130, 130))
    if t < vh["start"]: paste_c(img, pill("3:15 AM", 44, YEL), 160, 420, 1.0)
    if t < vh["start"]:
        k = t - vr["start"]
        paste_c(img, bubble([("AMMI…", INK), ("KAISI THIN?", (150, 120, 200))], 52, tail="right"), 740, 470, eob(k / 0.3))
    elif t < b["start"]:
        k = t - vh["start"]
        paste_c(img, bubble([("AAPKO BOHAT", INK), ("YAAD KAR RAHI THIN", (150, 120, 200))], 44, tail="left"), 380, 470, eob(k / 0.3))
        if k > 0.8: paste_c(img, emoji("❤️", 80), 560, 680, eob((k - 0.8) / 0.3) * (1 + 0.08 * math.sin(t * 6)))
    elif t < va["start"]:
        k = t - b["start"]
        for sx in (-1, 1):   # Seth's tears
            q = (k * 1.4 + (sx + 1) * 0.3) % 1
            ImageDraw.Draw(img).ellipse([rx + sx * 34 - 8, 930 + q * 70, rx + sx * 34 + 8, 950 + q * 70], fill=(120, 190, 255))
        paste_c(img, emoji("🥹", 110), 540, 560, eob(k / 0.2))
        paste_c(img, pill("SAKHT SETH…", 48, (40, 110, 70), WHITE), W / 2, 260, eob(k / 0.2), rot=-3)
    else:
        k = t - va["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 380, eob(k / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "🎉"][j % 2], 56), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff18(img, t, lt):
    img.alpha_composite(bg_room("day"))
    v1, v2, ol = L("cliff18")
    gt = word_t(v1, "ghayab", v1["end"] - 0.6)
    d = ImageDraw.Draw(img); d.rounded_rectangle([90, 1120, 990, 1290], radius=20, fill=(150, 100, 70), outline=INK, width=7)   # charpai/bed
    d.rectangle([110, 1090, 970, 1140], fill=(230, 220, 200), outline=INK, width=5)
    lift = eo((t - v1["start"] - 0.4) / 0.5)
    paste_c(img, pillow_img(), 720, 1050 - 220 * lift, 0.8, rot=-12 * lift)
    draw_char(img, "H", 300, 980, t, "n" if t < gt - 0.1 else "shock", 0.88, arms=(-20, 20) if lift < 0.1 else (-20, -110))
    clock(img, 150, 330, 8.0); paste_c(img, pill("SUBAH", 40, YEL), 150, 460, 1.0)
    if t < v2["start"]:
        if t > gt - 0.1:
            k = t - gt + 0.1
            paste_c(img, glow_text("Rs 500 GHAYAB!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
            paste_c(img, emoji("😱", 100), 900, 560, eob((k - 0.2) / 0.3))
    else:
        k = t - v2["start"]
        paste_c(img, chit18(), W / 2, 520, eob(k / 0.35) * 0.95, rot=-3)
        if k > 1.2: paste_c(img, pill("BILAL SCHEME 4.0?!", 50, (255, 130, 40), WHITE), W / 2, 800, eob((k - 1.2) / 0.3) * (1 + 0.04 * math.sin(t * 14)), rot=3)

# ======================= DAY 19: Jadugar Ka Dabba (Bilal's Scheme 4.0 at Sea View, the "double box" trickster, a camel, Ammi: Abbu ka ilaaj Karachi mein)
@lru_cache(None)
def bg_beach():
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    for y in range(0, 900 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc((110, 190, 245), (235, 245, 250), y / (900 * s)))
    d.ellipse([760 * s, 560 * s, 920 * s, 720 * s], fill=(255, 225, 140))
    for cx_, cy_ in ((200, 330), (620, 240)):   # clouds
        for dx, dy, rr in ((-60, 10, 50), (0, -10, 65), (60, 10, 50)): d.ellipse([(cx_ + dx - rr) * s, (cy_ + dy - rr) * s, (cx_ + dx + rr) * s, (cy_ + dy + rr) * s], fill=WHITE)
    d.rectangle([0, 880 * s, W * s, 1120 * s], fill=(40, 130, 190))
    for k in range(5):
        y = 900 + k * 45
        for x in range(-40 + (k % 2) * 60, W, 120): d.arc([x * s, y * s, (x + 80) * s, (y + 30) * s], 200, 340, fill=(200, 235, 250), width=4 * s)
    d.polygon([(0, 1120 * s), (W * s, 1090 * s), (W * s, 1150 * s), (0, 1170 * s)], fill=(245, 250, 250))   # foam line
    d.rectangle([0, 1150 * s, W * s, H * s], fill=(236, 206, 150)); d.polygon([(0, 1170 * s), (W * s, 1150 * s), (W * s, 1160 * s), (0, 1180 * s)], fill=(236, 206, 150))
    r = np.random.default_rng(19)
    for _ in range(140):
        x_, y_ = r.uniform(0, W), r.uniform(1180, H); d.ellipse([x_ * s, y_ * s, (x_ + 6) * s, (y_ + 4) * s], fill=(210, 178, 120))
    for ux, col in ((120, (230, 60, 70)), (960, (255, 200, 60))):   # beach umbrellas far away
        d.line([(ux * s, 1060 * s), (ux * s, 1200 * s)], fill=INK, width=5 * s)
        d.chord([(ux - 80) * s, 1010 * s, (ux + 80) * s, 1110 * s], 180, 360, fill=col, outline=INK, width=4 * s)
    return ssf(im)

def tophat(img, x, y, sc, t=0.0, rot=0.0, cx=None, cy=None):
    """Jadugar's tall purple top hat (x, y = draw_char anchor) or free-standing at (cx, cy)."""
    hat = Image.new("RGBA", (340, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(hat)
    d.rectangle([80, 20, 260, 210], fill=(110, 50, 170), outline=INK, width=7)
    d.rectangle([84, 150, 256, 185], fill=(240, 190, 50))
    d.regular_polygon((170, 90, 28), 5, fill=(255, 220, 80), outline=INK)
    d.rounded_rectangle([20, 200, 320, 240], radius=16, fill=(70, 30, 110), outline=INK, width=7)
    if cx is None: cx, cy = x, y - 70 * sc - 112 * sc - 85 * sc + math.sin(t * 2.1 + hash("J") % 3) * 4 * sc
    paste_c(img, hat, cx, cy, sc, rot=rot)

@lru_cache(None)
def dabba_img(broken=False):
    im = Image.new("RGBA", (420, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if not broken:
        d.rounded_rectangle([20, 60, 400, 320], radius=20, fill=(120, 50, 180), outline=INK, width=8)
        d.rectangle([20, 60, 400, 110], fill=(90, 30, 140), outline=INK, width=6); d.rounded_rectangle([150, 76, 270, 94], radius=8, fill=INK)  # note slot
        d.text((210, 185), "DOUBLE", font=fnt("Anton-Regular.ttf", 80), fill=(255, 220, 80), anchor="mm", stroke_width=4, stroke_fill=INK)
        d.text((210, 270), "BOX", font=fnt("Poppins-Black.ttf", 44), fill=WHITE, anchor="mm")
        for sx_, sy_ in ((60, 150), (360, 150), (70, 290), (350, 290)): d.regular_polygon((sx_, sy_, 18), 5, fill=(255, 220, 80))
    else:
        d.polygon([(20, 160), (190, 120), (200, 320), (30, 320)], fill=(120, 50, 180), outline=INK)
        d.line([(20, 160), (190, 120), (200, 320), (30, 320), (20, 160)], fill=INK, width=8)
        d.polygon([(230, 130), (400, 170), (390, 320), (220, 320)], fill=(120, 50, 180), outline=INK)
        d.line([(230, 130), (400, 170), (390, 320), (220, 320), (230, 130)], fill=INK, width=8)
        d.text((110, 240), "DOU", font=fnt("Anton-Regular.ttf", 60), fill=(255, 220, 80), anchor="mm"); d.text((310, 250), "BLE", font=fnt("Anton-Regular.ttf", 60), fill=(255, 220, 80), anchor="mm")
    return im
@lru_cache(None)
def raddi_img(k=0):
    im = Image.new("RGBA", (150, 110), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([4, 4, 146, 106], fill=(232, 228, 210), outline=INK, width=4)
    for y in range(22, 100, 16): d.line([(16, y), (16 + 110 - (y * 7 + k * 13) % 40, y)], fill=(150, 150, 150), width=5)
    return im
def hold_dabba(img, x, y, sc): paste_c(img, dabba_img(), x, y + 250 * sc, sc * 0.75)

@lru_cache(None)
def camel_img(chew=0):
    """Beach camel with a colourful saddle cloth, side view facing LEFT. 640x700."""
    s = SS; im = Image.new("RGBA", (640 * s, 700 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    fur, dk = (205, 160, 100), (170, 125, 75)
    for lx in (230, 290, 450, 510):   # legs
        d.rounded_rectangle(P(lx - 22, 400, lx + 22, 680), radius=18 * s, fill=fur if lx in (290, 510) else dk, outline=INK, width=6 * s)
        d.ellipse(P(lx - 34, 650, lx + 34, 696), fill=dk, outline=INK, width=5 * s)
    d.ellipse(P(190, 250, 590, 470), fill=fur, outline=INK, width=7 * s)       # body
    d.ellipse(P(300, 140, 480, 330), fill=fur, outline=INK, width=7 * s)       # hump
    d.chord(P(300, 150, 480, 330), 180, 360, fill=fur)
    d.polygon(P(240, 300, 300, 330, 320, 420, 250, 440), fill=(230, 60, 90), outline=INK)   # saddle cloth
    d.rectangle(P(320, 250, 470, 410), fill=(230, 60, 90), outline=INK, width=6 * s)
    for k in range(4): d.rectangle(P(330 + k * 36, 360, 350 + k * 36, 410), fill=(255, 210, 60))
    for k in range(6): d.ellipse(P(320 + k * 26, 404, 336 + k * 26, 422), fill=(60, 160, 220), outline=INK, width=2 * s)
    d.polygon(P(230, 300, 120, 120, 70, 130, 175, 330), fill=fur, outline=INK)    # neck
    d.line(P(230, 300, 120, 120), fill=INK, width=7 * s); d.line(P(70, 130, 175, 330), fill=INK, width=7 * s)
    d.ellipse(P(20, 60, 170, 170), fill=fur, outline=INK, width=7 * s)          # head
    d.ellipse(P(-10, 100, 80, 175), fill=fur, outline=INK, width=6 * s)          # snout
    d.ellipse(P(100, 40, 130, 80), fill=dk, outline=INK, width=4 * s)            # ear
    d.ellipse(P(70, 85, 104, 121), fill=WHITE, outline=INK, width=4 * s); d.ellipse(P(78, 97, 96, 115), fill=INK)
    d.line(P(66, 84, 108, 92), fill=INK, width=5 * s)                           # lazy eyelid
    d.arc(P(0, 140 + chew * 6, 60, 170 + chew * 6), 20, 160, fill=INK, width=5 * s)
    d.line(P(560, 300, 600, 420), fill=dk, width=12 * s)                        # tail
    return ssf(im)

@lru_cache(None)
def status_img():
    w, h = 560, 760; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=44, fill=(25, 25, 32), outline=INK, width=8)
    pic = grad((110, 190, 245), (40, 130, 190), 520).crop((0, 0, w - 48, 520)); im.alpha_composite(pic, (24, 110))
    d.rectangle([24, 500, w - 25, 630], fill=(236, 206, 150))
    d.rectangle([24, 24, w - 25, 110], fill=(30, 30, 40)); d.rounded_rectangle([40, 44, w - 40, 54], radius=4, fill=(200, 200, 210))
    d.text((w / 2, 85), "BILAL • STATUS", font=fnt("Poppins-Black.ttf", 26), fill=WHITE, anchor="mm")
    d.rectangle([24, 630, w - 25, h - 25], fill=(25, 25, 32))
    d.text((w / 2, 668), "PAISE DOUBLE", font=fnt("Anton-Regular.ttf", 46), fill=YEL, anchor="mm")
    d.text((w / 2, 712), "HO RAHE HAIN!", font=fnt("Anton-Regular.ttf", 40), fill=WHITE, anchor="mm")
    im.alpha_composite(head("L", "happy", 0, "up").resize((260, 260)), (150, 250))
    paste_c(im, emoji("😎", 70), 420, 260, 1.0)
    paste_c(im, pill("SEA VIEW", 30, RED, WHITE), w / 2, 570, 1.0)
    return im

def sand_puff(img, x, y, k, n=9, spread=160):
    if k < 0 or k > 1: return
    d = ImageDraw.Draw(img)
    for j in range(n):
        a = j / n * math.pi; rr = 30 + 40 * k
        px, py = x + math.cos(a) * spread * k * (0.6 + 0.4 * ((j * 7) % 3) / 2), y - math.sin(a) * spread * 0.6 * k
        al = int(220 * (1 - k)); d.ellipse([px - rr, py - rr * 0.7, px + rr, py + rr * 0.7], fill=(230, 200, 140, al))

def sc_hook19(img, t, lt):
    img.alpha_composite(bg_room("day"))
    (v0,) = L("hook19")
    d = ImageDraw.Draw(img); d.rounded_rectangle([90, 1120, 990, 1290], radius=20, fill=(150, 100, 70), outline=INK, width=7)
    d.rectangle([110, 1090, 970, 1140], fill=(230, 220, 200), outline=INK, width=5)
    paste_c(img, pillow_img(), 760, 860, 0.7, rot=-12)
    draw_char(img, "H", 300, 980, t, "shock", 0.9, arms=(-20, -110))
    paste_c(img, chit18(), 740, 640, 0.62, rot=-5)
    bt = word_t(v0, "bilal", v0["start"] + 1.6)
    if t > bt - 0.1:
        k = t - bt + 0.1
        paste_c(img, glow_text("Rs 500 GAYAB!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, emoji("💸", 110), 860, 980, eob((k - 0.2) / 0.3), rot=10 * math.sin(t * 6))

def sc_status19(img, t, lt):
    img.alpha_composite(bg_room("day"))
    v1, v2 = L("status19")
    draw_char(img, "H", 260, 1010, t, "det" if t < v2["start"] else "shock", 0.88, arms=(-20, 110), hold=hold_phone)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, phone_card("CALLING", [("BILAL 😜" if False else "BILAL", INK), ("SWITCHED OFF", RED)], v1["start"] + 0.2, t, (255, 130, 40), 600), 720, 640, eob(k / 0.3) * 0.9, rot=3)
        bt = word_t(v1, "band", v1["start"] + 0.8)
        if t > bt - 0.1: stamp(img, "BAND!", 300, 300, t - bt + 0.1, RED, -8, 120)
    else:
        k = t - v2["start"]
        paste_c(img, status_img(), 720, 760, eob(k / 0.3) * 0.95, rot=3)
        st = word_t(v2, "sea", v2["start"] + 1.3)
        if t > st - 0.1:
            paste_c(img, glow_text("SEA VIEW!", "Anton-Regular.ttf", 130, YEL, (40, 130, 190)), W / 2, 250, eob((t - st + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
            paste_c(img, emoji("🏖️", 90), 300, 600, eob((t - st) / 0.3))

def sc_beach19(img, t, lt):
    img.alpha_composite(bg_beach())
    v1, vb1, vb2, vh, b = L("beach19")
    sweat = t > b["start"]
    # Jadugar + table with the box
    d = ImageDraw.Draw(img); d.rounded_rectangle([640, 1300, 960, 1330], radius=8, fill=(150, 100, 60), outline=INK, width=6)
    for lx in (670, 930): d.rectangle([lx - 8, 1330, lx + 8, 1500], fill=(120, 80, 50), outline=INK, width=4)
    jx = 800 + (math.sin(t * 30) * 4 if sweat else 0)
    draw_char(img, "J", jx, 930, t, "shock" if sweat else "happy", 0.85, arms=(-60, -130) if not sweat else (-20, 20))
    tophat(img, jx, 930, 0.85, t)
    paste_c(img, dabba_img(), 800, 1210, 0.5 * (1 + 0.04 * math.sin(t * 5)))
    for j in range(5):   # sparkles around the box
        a = t * 2 + j * 1.26; paste_c(img, emoji("✨", 40), 800 + math.cos(a) * 140, 1200 + math.sin(a) * 80, 1.0)
    hx = lerp(-200, 170, eo((t - vh["start"] + 0.3) / 0.5))
    draw_char(img, "L", 440, 1000, t, "happy" if t < vh["start"] else ("shock" if sweat else "n"), 0.85, arms=(-130, -60) if t < vh["start"] else (-20, 20))
    if t > vh["start"] - 0.3: draw_char(img, "H", hx, 1020, t, "det", 0.85, arms=(-20, -120))
    if t < vb1["start"]:
        k = t - v1["start"]
        paste_c(img, pill("SEA VIEW • 11 AM", 48, (40, 130, 190), WHITE), W / 2, 230, eob(k / 0.3), rot=-3)
        jt = word_t(v1, "jadugar", v1["start"] + 1.4)
        if t > jt - 0.1: paste_c(img, glow_text("JADUGAR?!", "Anton-Regular.ttf", 120, YEL, (110, 50, 170)), W / 2, 380, eob((t - jt + 0.1) / 0.25), rot=3); paste_c(img, emoji("🎩", 80), 940, 470, eob((t - jt) / 0.3))
    elif t < vb2["start"]:
        k = t - vb1["start"]
        paste_c(img, bubble([("500 DAALO…", INK), ("1000 NIKALO!", (110, 50, 170))], 50, tail="left"), 470, 470, eob(k / 0.25))
        dt = word_t(vb1, "daalo", vb1["start"] + 0.8)
        q = eo((t - dt) / 0.6)
        if 0 < q < 1: paste_c(img, notes_img(500, 200), lerp(470, 800, q), lerp(1150, 1170, q), 0.7 * (1 - 0.7 * q), rot=-20 * q)
        if t > dt + 0.6: paste_c(img, text_img("GULP!", "Anton-Regular.ttf", 70, WHITE, 7, INK), 800, 1080, eob((t - dt - 0.6) / 0.2), rot=-6)
    elif t < vh["start"]:
        k = t - vb2["start"]
        paste_c(img, glow_text("1 GHANTE MEIN", "Anton-Regular.ttf", 100, WHITE, (110, 50, 170)), W / 2, 260, eob(k / 0.25), rot=-3)
        paste_c(img, glow_text("DOUBLE!", "Anton-Regular.ttf", 140, YEL, (255, 120, 40)), W / 2, 400, eob((k - 0.2) / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=3)
        paste_c(img, emoji("🤑", 90), 470, 640, eob((k - 0.3) / 0.3))
    elif t < b["start"]:
        k = t - vh["start"]
        paste_c(img, bubble([("OYE JADUGAR!", INK), ("PEHLE DABBA KHOLO!", RED)], 46, tail="left"), 420, 470, eob(k / 0.25))
    else:
        k = t - b["start"]
        for sx in (-1, 1):   # sweat drops
            q = (k * 2 + (sx + 1) * 0.25) % 1
            ImageDraw.Draw(img).ellipse([jx + sx * 120 - 10, 860 + q * 60, jx + sx * 120 + 10, 886 + q * 60], fill=(120, 190, 255), outline=INK)
        paste_c(img, glow_text("…GULP", "Anton-Regular.ttf", 110, WHITE, (110, 50, 170)), W / 2, 300, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("😰", 100), 960, 620, eob(k / 0.2))

def sc_chase19(img, t, lt):
    img.alpha_composite(bg_beach())
    v1, v2, v3 = L("chase19")
    if t < v2["start"]:
        k = t - v1["start"]
        jx = lerp(300, 1250, k / (v1["end"] - v1["start"] + 0.3))
        for j in range(4): ImageDraw.Draw(img).line([(jx - 220 - j * 40, 1000 + j * 60), (jx - 120 - j * 40, 1000 + j * 60)], fill=WHITE, width=10)
        draw_char(img, "J", jx, 980 + abs(math.sin(t * 14)) * -30, t, "shock", 0.8, arms=(60, 60), hold=hold_dabba)
        tophat(img, jx, 980 + abs(math.sin(t * 14)) * -30, 0.8, t, rot=-10)
        sand_puff(img, jx - 150, 1400, (k * 3) % 1, 6, 120)
        paste_c(img, glow_text("BHAAGA!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 280, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 14)), rot=-4)
        paste_c(img, emoji("🏃", 100), 200, 520, eob((k - 0.2) / 0.3))
    elif t < v3["start"]:
        k = t - v2["start"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        ride_who(lay, "H", 560, 1300, t, "shock", 1.0, tilt=6 * math.sin(t * 18), bounce=False)
        img.alpha_composite(lay)
        d = ImageDraw.Draw(img); d.chord([200, 1360, 920, 1560], 180, 360, fill=(236, 206, 150), outline=(200, 170, 110), width=6)   # sand swallowing the wheels
        sand_puff(img, 300, 1400, (k * 2.5) % 1, 8, 200)
        paste_c(img, glow_text("BIKE PHANS GAYI!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 270, eob(k / 0.25), rot=-3)
        paste_c(img, text_img("VROOOM… VROOOM…", "Anton-Regular.ttf", 70, WHITE, 7, INK), W / 2, 420, eob((k - 0.3) / 0.25) * (1 + 0.05 * math.sin(t * 30)), rot=3)
        paste_c(img, emoji("😫", 90), 880, 760, eob((k - 0.4) / 0.3))
    else:
        k = t - v3["start"]
        gt = word_t(v3, "gira", v3["start"] + 1.8)
        fall = eo((t - gt + 0.25) / 0.3)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        bx = lerp(150, 400, min(1, k / max(0.1, gt - v3["start"])))
        draw_char(lay, "L", bx, 1060 + abs(math.sin(t * 14)) * -25 * (1 - fall), t, "shock" if fall > 0 else "det", 0.85, arms=(70, -70) if fall < 0.5 else (-160, 160))
        lay = lay.rotate(-82 * fall, Image.BICUBIC, center=(bx, 1380))
        img.alpha_composite(lay)
        if fall > 0:
            sand_puff(img, bx + 300, 1400, (t - gt + 0.05) / 0.8, 10, 220)
            stamp(img, "DHADAAM!", W / 2, 300, t - gt + 0.05, (255, 130, 40), -8, 120)
            if t > gt + 0.4: paste_c(img, emoji("😂", 100), 900, 620, eob((t - gt - 0.4) / 0.3))
        else:
            paste_c(img, pill("BILAL BHI BHAAGA!", 54, (255, 130, 40), WHITE), W / 2, 260, eob(k / 0.3), rot=-3)

def sc_camel19(img, t, lt):
    img.alpha_composite(bg_beach())
    v1, b, v2 = L("camel19")
    cx = lerp(1300, 720, eo((t - v1["start"]) / 0.9))
    chew = int(t * 6) % 2
    if t < b["start"]:
        k = t - v1["start"]
        paste_c(img, camel_img(chew), cx, 1080, 0.85)
        jx = lerp(-150, 260, min(1, k / 2.0))
        draw_char(img, "J", jx, 980 + abs(math.sin(t * 14)) * -30, t, "det", 0.75, arms=(60, 60), hold=hold_dabba)
        tophat(img, jx, 980 + abs(math.sin(t * 14)) * -30, 0.75, t, rot=-10)
        ot = word_t(v1, "oont", v1["start"] + 1.4)
        paste_c(img, pill("TABHI SAAMNE…", 50, WHITE, INK), W / 2, 240, eob(k / 0.3), rot=-3)
        if t > ot - 0.1: paste_c(img, glow_text("OONT!", "Anton-Regular.ttf", 170, YEL, (255, 120, 40)), W / 2, 400, eob((t - ot + 0.1) / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=4); paste_c(img, emoji("🐪", 90), 900, 560, eob((t - ot) / 0.3))
    elif t < v2["start"]:
        k = t - b["start"]
        sh = 18 * (1 - min(1, k / 0.5)); ox, oy = math.sin(t * 90) * sh, math.cos(t * 70) * sh
        paste_c(img, camel_img(0), 720 + ox, 1080 + oy, 0.85)
        jx = lerp(260, 460, eo(k / 0.15))
        draw_char(img, "J", jx + ox, 980 + oy, t, "shock", 0.75, arms=(-150, 150))
        stamp(img, "DHAMM!", W / 2, 320, k, RED, -8, 150)
        for j in range(5):
            a = t * 6 + j * 1.26; paste_c(img, emoji("⭐", 50), jx + math.cos(a) * 150, 760 + math.sin(a) * 40, 1.0)
    else:
        k = t - v2["start"]
        paste_c(img, camel_img(chew), 800, 1080, 0.85)
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        draw_char(lay, "J", 430, 1000, t, "sleep", 0.7, arms=(-160, 160))
        lay = lay.rotate(80, Image.BICUBIC, center=(430, 1250)); img.alpha_composite(lay)
        tophat(img, 0, 0, 0.6, t, rot=30, cx=240, cy=1340)
        for j in range(4):
            a = t * 5 + j * 1.57; paste_c(img, emoji("⭐", 44), 230 + math.cos(a) * 110, 1100 + math.sin(a) * 30, 1.0)
        tt = word_t(v2, "dabba", v2["start"] + 1.8)
        if t < tt - 0.1:
            paste_c(img, dabba_img(), 560, 1360, 0.45, rot=-10)
            paste_c(img, glow_text("OONT SE TAKKAR!", "Anton-Regular.ttf", 110, WHITE, (255, 120, 40)), W / 2, 270, eob(k / 0.25), rot=-3)
        else:
            q = t - tt + 0.1
            paste_c(img, dabba_img(True), 560, 1370, 0.5)
            for j in range(10):   # raddi papers fly out
                a = -math.pi / 2 + (j - 4.5) * 0.28; r_ = 420 * eo(q / 0.8)
                paste_c(img, raddi_img(j), 560 + math.cos(a) * r_, 1330 + math.sin(a) * r_ + 300 * max(0, q - 0.8) ** 2, 0.6, rot=(j * 37 + q * 200) % 360)
            paste_c(img, glow_text("DABBA TOOT GAYA!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 270, eob(q / 0.25), rot=-3)
        paste_c(img, text_img("chap… chap…", "Poppins-Black.ttf", 40, WHITE, 5, INK), 660, 860, 1.0, rot=-4)

def sc_box19(img, t, lt):
    img.alpha_composite(bg_beach())
    v1, vb, va = L("box19")
    d = ImageDraw.Draw(img)
    for j in range(6): paste_c(img, raddi_img(j), 120 + (j * 173) % 860, 1180 + (j * 37) % 60, 0.6, rot=(j * 53) % 360)
    nt = word_t(v1, "hamara", v1["start"] + 2.0)
    got = t > nt - 0.1
    draw_char(img, "H", 300, 1000, t, "shock" if t < nt - 0.1 else ("happy" if t < vb["start"] or t > va["start"] else "n"), 0.88,
              arms=(-20, 20) if not got else (-20, -120), hold=hold_notes500 if got else None)
    bl_sandy = True
    draw_char(img, "L", 780, 1010, t, "sad" if t > vb["start"] - 0.2 else "shock", 0.85, arms=(-20, 20))
    if bl_sandy:
        for j in range(7): d.ellipse([780 - 70 + j * 22, 930 + (j % 3) * 18, 780 - 58 + j * 22, 942 + (j % 3) * 18], fill=(215, 180, 120))
    for j in range(7): paste_c(img, raddi_img(j + 3), 150 + j * 130, 1400 + (j % 2) * 30, 0.6, rot=(j * 41) % 60 - 30)
    paste_c(img, dabba_img(True), 540, 1360, 0.5)
    if t < vb["start"]:
        k = t - v1["start"]
        paste_c(img, glow_text("SIRF RADDI!", "Anton-Regular.ttf", 130, WHITE, (150, 150, 150)), W / 2, 250, eob(k / 0.25), rot=-3)
        if got:
            q = t - nt + 0.1
            paste_c(img, glow_text("Rs 500 WAPAS!", "Anton-Regular.ttf", 120, YEL, (40, 190, 110)), W / 2, 400, eob(q / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=3)
            paste_c(img, emoji("💵", 90), 560, 620, eob((q - 0.2) / 0.3))
    elif t < va["start"]:
        k = t - vb["start"]
        paste_c(img, bubble([("SORRY YAAR…", INK), ("SCHEME 4.0 FAIL!", (255, 130, 40))], 46, tail="right"), 700, 470, eob(k / 0.25))
        if k > 0.9: stamp(img, "FAIL", 300, 300, k - 0.9, RED, -10, 110)
    else:
        k = t - va["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 380, eob(k / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "🎉"][j % 2], 56), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff19(img, t, lt):
    img.alpha_composite(bg_beach()); img.alpha_composite(Image.new("RGBA", (W, H), (230, 110, 60, 70)))
    va1, va2, vh, ol = L("cliff19")
    draw_char(img, "H", 260, 1010, t, "n" if t < va1["start"] + 0.6 else "shock", 0.88, arms=(-20, 110), hold=hold_phone)
    call_inset(img, "A", 760, 640, t, "sad", ((250, 225, 180), (230, 190, 150)), "AMMI", eob((t - va1["start"] + 0.3) / 0.3) * 0.95)
    if t < va2["start"]:
        k = t - va1["start"]
        kt = word_t(va1, "karachi", va1["start"] + 1.8)
        paste_c(img, pill("SHAAM 5 BAJE", 44, YEL), 230, 420, 1.0)
        if t > kt - 0.1:
            paste_c(img, glow_text("ABBU KARACHI!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 250, eob((t - kt + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
            paste_c(img, emoji("🏥", 90), 470, 700, eob((t - kt) / 0.3))
    elif t < vh["start"]:
        k = t - va2["start"]
        paste_c(img, glow_text("KAL SUBAH!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 250, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=3)
        clock(img, 170, 460, 8.0)
        paste_c(img, emoji("🚌", 90), 470, 700, eob((k - 0.2) / 0.3))
    else:
        k = t - vh["start"]
        paste_c(img, pill("ILAAJ: Rs ???", 60, RED, WHITE), W / 2, 240, eob(k / 0.3), rot=-3)
        pt = word_t(vh, "paanch", vh["start"] + 2.3)
        if t > pt - 0.1: paste_c(img, pill("JEB: Rs 500", 60, WHITE, GRN), W / 2, 370, eob((t - pt + 0.1) / 0.3), rot=3); paste_c(img, emoji("😰", 100), 470, 640, eob((t - pt) / 0.3))

# ======================= DAY 20: Hospital Ki Line (Abbu collapses at the bus adda, rickshaw Rs 400, hospital queue + parchi Rs 300, Bilal's garland, Abbu's folded Rs 200, operation Rs 50,000)
@lru_cache(None)
def bg_hospital(mode="day"):
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    wall = (200, 230, 215) if mode == "day" else (120, 140, 140)
    d.rectangle(P(0, 0, W, 1180), fill=wall)
    d.rectangle(P(0, 820, W, 1180), fill=mixc(wall, (90, 150, 130), 0.35))      # dado paint
    d.rectangle(P(0, 812, W, 826), fill=(70, 120, 105))
    for y in range(1180, H, 90):                                                   # tiled floor
        d.rectangle(P(0, y, W, y + 90), fill=(225, 225, 220) if (y // 90) % 2 else (205, 208, 205))
    for x in range(0, W, 120): d.line(P(x, 1180, x - 160, H), fill=(180, 182, 180), width=3 * s)
    for lx in (220, 860): d.rounded_rectangle(P(lx - 120, 40, lx + 120, 64), radius=10 * s, fill=(250, 255, 250), outline=INK, width=4 * s)   # tube lights
    d.rounded_rectangle(P(300, 110, 780, 210), radius=16 * s, fill=(30, 110, 160), outline=INK, width=6 * s)
    d.text(P(540, 160), "CITY HOSPITAL • OPD", font=fnt("Anton-Regular.ttf", 56 * s), fill=WHITE, anchor="mm")
    d.ellipse(P(800, 110, 900, 210), fill=WHITE, outline=INK, width=5 * s)        # red cross
    d.rectangle(P(838, 124, 862, 196), fill=RED); d.rectangle(P(814, 148, 886, 172), fill=RED)
    # parchi window (right)
    d.rectangle(P(700, 400, 1060, 820), fill=(240, 230, 200), outline=INK, width=7 * s)
    d.rectangle(P(740, 470, 1020, 700), fill=(60, 80, 100), outline=INK, width=6 * s)
    for gx in range(760, 1020, 40): d.line(P(gx, 470, gx, 700), fill=(170, 180, 190), width=4 * s)
    d.rectangle(P(700, 700, 1060, 740), fill=(150, 100, 70), outline=INK, width=5 * s)
    d.rounded_rectangle(P(720, 410, 1040, 462), radius=10 * s, fill=RED, outline=INK, width=4 * s)
    d.text(P(880, 436), "PARCHI • Rs 300", font=fnt("Anton-Regular.ttf", 40 * s), fill=WHITE, anchor="mm")
    # poster + door (left)
    d.rectangle(P(60, 330, 300, 640), fill=WHITE, outline=INK, width=5 * s)
    d.text(P(180, 380), "SAAF HAATH", font=fnt("Poppins-Black.ttf", 28 * s), fill=(30, 110, 160), anchor="mm")
    paste_c(im, emoji("🧼", 120 * s // 2), 180 * s, 510 * s, 1.0)
    return ssf(im)

def waiting_people(img, t, n=7, x0=120, x1=1040, y=1050, sc=0.75, seed=20):
    """Simple faceless queue of patients/relatives (back/side view) to show a long line."""
    r = np.random.default_rng(seed); d = ImageDraw.Draw(img)
    cols = [(150, 110, 160), (90, 140, 190), (200, 150, 90), (120, 160, 110), (180, 90, 90), (110, 110, 140), (210, 180, 120)]
    for j in range(n):
        x = lerp(x0, x1, j / max(1, n - 1)); s_ = sc * r.uniform(0.85, 1.05); bob = math.sin(t * 1.5 + j) * 3
        c = cols[j % len(cols)]
        d.rounded_rectangle([x - 70 * s_, y - 60 * s_ + bob, x + 70 * s_, y + 330 * s_], radius=int(50 * s_), fill=c, outline=INK, width=5)
        d.ellipse([x - 55 * s_, y - 190 * s_ + bob, x + 55 * s_, y - 70 * s_ + bob], fill=(60, 45, 40) if j % 3 else (230, 230, 230), outline=INK, width=5)

@lru_cache(None)
def haar_img():
    """Marigold garland (phoolon ka haar), worn/hanging loop. 380x520."""
    s = SS; im = Image.new("RGBA", (380 * s, 520 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for j in range(26):
        a = j / 26 * 2 * math.pi; x = 190 + math.sin(a) * 150; y = 240 + math.cos(a) * 220
        c = (255, 140, 20) if j % 2 else (255, 205, 40); r = 30
        d.ellipse([(x - r) * s, (y - r) * s, (x + r) * s, (y + r) * s], fill=c, outline=(160, 70, 10), width=3 * s)
        d.ellipse([(x - 8) * s, (y - 8) * s, (x + 8) * s, (y + 8) * s], fill=(200, 80, 10))
    for j in range(3):   # tassel
        d.ellipse([(170 - 10 + j * 10) * s, (470 + j * 14) * s, (210 - 10 + j * 10) * s, (505 + j * 14) * s], fill=(230, 40, 60), outline=INK, width=2 * s)
    return ssf(im)
def hold_haar(img, x, y, sc): paste_c(img, haar_img(), x, y + 150 * sc, sc * 0.72)
def hold_notes200(img, x, y, sc): paste_c(img, notes_img(200, 180), x + 140 * sc, y + 190 * sc, sc * 0.8, rot=-12)
def hold_parchi(img, x, y, sc):
    p = Image.new("RGBA", (220, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.rectangle([4, 4, 216, 156], fill=(255, 250, 230), outline=INK, width=5); d.text((110, 46), "PARCHI", font=fnt("Anton-Regular.ttf", 46), fill=(30, 110, 160), anchor="mm")
    d.text((110, 110), "No. 101", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    paste_c(img, p, x + 140 * sc, y + 180 * sc, sc * 0.9, rot=-8)

def sc_hook20(img, t, lt):
    img.alpha_composite(bg_station("dawn"))
    (v0,) = L("hook20")
    paste_c(img, bus_img(), 640, 880, 0.9)
    gt = word_t(v0, "gir", v0["start"] + 1.6)
    fall = eo((t - gt + 0.3) / 0.35)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_char(img, "A", 880, 980, t, "shock" if fall > 0 else "n", 0.78, arms=(-20, 20) if fall <= 0 else (-120, -60))
    draw_char(lay, "B", 420, 960, t, "sleep" if fall > 0.5 else "sad", 0.78, arms=(-30, 30) if fall < 0.5 else (-150, 150))
    lay = lay.rotate(-72 * fall, Image.BICUBIC, center=(420, 1340)); img.alpha_composite(lay)
    draw_char(img, "H", 150, 1020, t, "shock" if fall > 0 else "happy", 0.82, arms=(-20, 20) if fall <= 0 else (-130, 40))
    paste_c(img, pill("SUBAH 7 BAJE", 48, YEL), W / 2, 250, 1.0, rot=-2)
    if fall > 0:
        q = t - gt + 0.3
        stamp(img, "DHAPP!", W / 2, 560, q, RED, -8, 130)
        paste_c(img, emoji("😱", 100), 200, 700, eob((q - 0.2) / 0.3))

def sc_adda20(img, t, lt):
    img.alpha_composite(bg_station("dawn"))
    va, vr, vp = L("adda20")
    # Abbu sitting weak on the bench, Ammi beside him, Hamid in front
    draw_char(img, "B", 420, 900, t, "sad", 0.75, arms=(-10, 10))
    draw_char(img, "A", 640, 900, t, "sad", 0.75, arms=(-20, -70))
    rx = lerp(1500, 860, eo((t - vr["start"] + 0.2) / 0.6)) if t > vr["start"] - 0.2 else 1600
    if t > vr["start"] - 0.2: paste_c(img, rickshaw_img(), rx, 1150, 0.95)
    draw_char(img, "H", 200, 1030, t, "shock" if va["start"] <= t < vp["start"] else "det", 0.85, arms=(-20, 20) if t < vp["start"] else (-20, 110),
              hold=(hold_notes500 if t < vp["start"] + 0.4 else None))
    if t < vr["start"]:
        k = t - va["start"]
        paste_c(img, glow_text("JALDI HOSPITAL!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 260, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🚑", 100), 900, 470, eob((k - 0.2) / 0.3))
    elif t < vp["start"]:
        k = t - vr["start"]
        paste_c(img, bubble([("Rs 400!", RED), ("KAM NAHI HOGA.", INK)], 46, tail="right"), 720, 620, eob((k - 0.3) / 0.3))
        paste_c(img, pill("RICKSHAW", 46, (250, 200, 40)), W / 2, 250, eob(k / 0.3), rot=-3)
    else:
        k = t - vp["start"]
        q = eo(k / 0.6)
        if q < 1: paste_c(img, notes_img(400, 200), lerp(320, 760, q), lerp(1200, 1050, q), 0.7, rot=-20 * q)
        paste_c(img, pill("-Rs 400", 60, RED, WHITE), W / 2, 250, eob(k / 0.3), rot=-3)
        paste_c(img, pill("JEB: Rs 100", 60, WHITE, GRN), W / 2, 520, eob((k - 0.4) / 0.3), rot=3)

def sc_hosp20(img, t, lt):
    img.alpha_composite(bg_hospital())
    v1, v2, b, v3 = L("hosp20")
    waiting_people(img, t, 8, 160, 1000, 1060, 0.72)
    draw_char(img, "H", 230 if t < v2["start"] else 300, 1060, t, "shock" if t > v2["start"] else "sad", 0.85,
              arms=(-20, 20) if t < v3["start"] else (-150, 150))
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, glow_text("LAMBI LINE!", "Anton-Regular.ttf", 140, YEL, (30, 110, 160)), W / 2, 300, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 10)), rot=-3)
        st = word_t(v1, "sau", v1["start"] + 1.0)
        if t > st - 0.1: paste_c(img, pill("100+ LOG", 56, RED, WHITE), W / 2, 450, eob((t - st + 0.1) / 0.3), rot=3); paste_c(img, emoji("😩", 90), 160, 620, eob((t - st) / 0.3))
    elif t < b["start"]:
        k = t - v2["start"]
        ring = Image.new("RGBA", (380, 120), (0, 0, 0, 0)); ImageDraw.Draw(ring).rounded_rectangle([4, 4, 376, 116], radius=30, outline=YEL, width=12)
        paste_c(img, ring, 880, 436, 1 + 0.06 * math.sin(t * 12))
        tt = word_t(v2, "teen", v2["start"] + 1.6)
        if t > tt - 0.1: paste_c(img, glow_text("PARCHI Rs 300", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 280, eob((t - tt + 0.1) / 0.25), rot=-3)
    elif t < v3["start"]:
        k = t - b["start"]
        stamp(img, "Rs 200 KAM!", W / 2, 320, k, RED, -8, 130)
    else:
        k = t - v3["start"]
        paste_c(img, pill("JEB: Rs 100", 56, WHITE, GRN), 300, 260, 1.0, rot=-3)
        paste_c(img, pill("PARCHI: Rs 300", 56, RED, WHITE), 760, 260, 1.0, rot=3)
        paste_c(img, glow_text("AB KYA?!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 450, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=-3)
        paste_c(img, emoji("😰", 100), 560, 640, eob((k - 0.2) / 0.3))

def sc_bilal20(img, t, lt):
    img.alpha_composite(bg_hospital())
    v1, v2, v3 = L("bilal20")
    waiting_people(img, t, 4, 640, 1020, 1060, 0.68, seed=7)
    bx = lerp(1300, 720, eo((t - v1["start"] + 0.2) / 0.6))
    draw_char(img, "H", 280, 1040, t, "happy" if t < v2["start"] else "shock", 0.85, arms=(-20, 20) if t < v2["start"] else (-150, 150))
    draw_char(img, "L", bx, 1030, t, "happy" if t < v3["start"] else "n", 0.85, arms=(-130, -60) if t < v3["start"] else (-60, -130), hold=hold_haar)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, glow_text("BILAL AA GAYA!", "Anton-Regular.ttf", 120, YEL, (255, 130, 40)), W / 2, 280, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("😎", 90), 920, 560, eob((k - 0.2) / 0.3))
    elif t < v3["start"]:
        k = t - v2["start"]
        paste_c(img, pill("PAISE? ❌", 56, RED, WHITE) if False else pill("PAISE? NAHI!", 56, RED, WHITE), W / 2, 240, eob(k / 0.3), rot=-3)
        ht = word_t(v2, "phoolon", v2["start"] + 1.4)
        if t > ht - 0.1:
            paste_c(img, glow_text("PHOOLON KA HAAR!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 390, eob((t - ht + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
            paste_c(img, emoji("🌼", 80), 160, 560, eob((t - ht) / 0.3))
    else:
        k = t - v3["start"]
        paste_c(img, bubble([("ABBU KA WELCOME", INK), ("TOH BANTA HAI!", (255, 130, 40))], 46, tail="right"), 650, 470, eob(k / 0.25))
        paste_c(img, emoji("🤦", 100), 200, 620, eob((k - 0.6) / 0.3), rot=-8)

def sc_abbu20(img, t, lt):
    img.alpha_composite(bg_hospital())
    v1, v2, vb, b, v3 = L("abbu20")
    d = ImageDraw.Draw(img)   # waiting bench
    d.rectangle([90, 1180, 700, 1220], fill=(60, 120, 170), outline=INK, width=6)
    for lx in (120, 660): d.rectangle([lx, 1220, lx + 22, 1330], fill=(80, 80, 90), outline=INK, width=4)
    nt = word_t(v1, "nikala", v1["start"] + 1.8)
    has = t > nt - 0.2
    given = t > b["start"] - 0.05
    draw_char(img, "A", 560, 880, t, "sad", 0.72, arms=(-20, 20))
    draw_char(img, "B", 260, 880, t, "n" if t > vb["start"] else "sad", 0.78, arms=(-15, -60) if has and not given else (-15, 15),
              hold=hold_notes200 if has and not given else None)
    draw_char(img, "H", 830, 1020, t, "happy" if t > v3["start"] else ("sad" if t > v2["start"] else "n"), 0.85,
              arms=(-110, 20) if given else (-20, 20), hold=(hold_parchi if t > v3["start"] else None))
    if given and t < v3["start"]: paste_c(img, notes_img(200, 180), 700, 1180, 0.7, rot=10)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("TABHI…", 56, WHITE, INK), W / 2, 250, eob(k / 0.3), rot=-3)
        if has: paste_c(img, emoji("✨", 70), 420, 1020, eob((t - nt + 0.2) / 0.3))
    elif t < vb["start"]:
        k = t - v2["start"]
        paste_c(img, glow_text("ABBU KI BACHAT", "Anton-Regular.ttf", 110, YEL, (150, 120, 90)), W / 2, 270, eob(k / 0.25), rot=-3)
        paste_c(img, pill("Rs 200 • TEH KIYE HUE", 46, WHITE, GRN), W / 2, 410, eob((k - 0.3) / 0.3), rot=3)
    elif t < b["start"]:
        k = t - vb["start"]
        paste_c(img, bubble([("RAKH LO…", INK), ("BETA.", (150, 120, 90))], 50, tail="left"), 360, 480, eob(k / 0.25))
    elif t < v3["start"]:
        k = t - b["start"]
        paste_c(img, emoji("🥹", 130), 820, 560, eob(k / 0.25))
        paste_c(img, emoji("❤️", 70), 560, 700 - k * 120, eob(k / 0.2))
    else:
        k = t - v3["start"]
        stamp(img, "PARCHI BAN GAYI!", W / 2, 260, k, GRN, -6, 100)
        at = word_t(v3, "aaj", v3["start"] + 1.0)
        if t > at - 0.1:
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 430, eob((t - at + 0.1) / 0.25), rot=3)

def sc_cliff20(img, t, lt):
    img.alpha_composite(bg_hospital("eve")); img.alpha_composite(Image.new("RGBA", (W, H), (150, 20, 40, 60)))
    va1, va2, vh, ol = L("cliff20")
    d = ImageDraw.Draw(img); d.rectangle([60, 330, 380, 820], fill=(240, 240, 235), outline=INK, width=7)   # doctor's door
    d.rounded_rectangle([90, 360, 350, 420], radius=10, fill=(30, 110, 160)); d.text((220, 390), "DOCTOR", font=fnt("Anton-Regular.ttf", 44), fill=WHITE, anchor="mm")
    draw_char(img, "A", 330, 1010, t, "sad", 0.85, arms=(-20, -100))
    for sx in (-1, 1):   # tears
        q = (t * 1.5 + (sx + 1) * 0.3) % 1
        d.ellipse([330 + sx * 50 - 9, 960 + q * 70, 330 + sx * 50 + 9, 984 + q * 70], fill=(120, 190, 255), outline=INK, width=2)
    draw_char(img, "H", 790, 1020, t, "shock" if t > va1["start"] + 1.0 else "sad", 0.85, arms=(-20, 20) if t < vh["start"] else (-150, 150))
    if t < va2["start"]:
        k = t - va1["start"]
        ot = word_t(va1, "operation", va1["start"] + 1.6)
        if t > ot - 0.1:
            paste_c(img, glow_text("OPERATION!", "Anton-Regular.ttf", 160, WHITE, (230, 60, 70)), W / 2, 270, eob((t - ot + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
            paste_c(img, emoji("🏥", 100), 640, 520, eob((t - ot) / 0.3))
    elif t < vh["start"]:
        k = t - va2["start"]
        paste_c(img, glow_text("Rs 50,000", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 270, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=3)
        ht = word_t(va2, "ek", va2["start"] + 1.5)
        if t > ht - 0.1: paste_c(img, pill("SIRF 1 HAFTA!", 60, RED, WHITE), W / 2, 450, eob((t - ht + 0.1) / 0.3), rot=-3); clock(img, 900, 600, 7.0)
    else:
        k = t - vh["start"]
        paste_c(img, pill("CHAHIYE: Rs 50,000", 58, RED, WHITE), W / 2, 250, eob(k / 0.3), rot=-3)
        st = word_t(vh, "sifar", vh["start"] + 2.0)
        if t > st - 0.1: paste_c(img, pill("JEB: Rs 0", 66, WHITE, GRN), W / 2, 390, eob((t - st + 0.1) / 0.3), rot=3); paste_c(img, emoji("😰", 100), 600, 600, eob((t - st) / 0.3))

# ======================= DAY 21: Ek Hi Din (Rs 50,000 plan, Bilal's lottery torn, guard throws Ammi out at night, Rauf gives his upstairs room + donation dabba Rs 3,000, operation moved to parson)
def calendar_strip(img, cx, cy, n=7, crossed=0, sc=1.0, red_from=99):
    c = Image.new("RGBA", (n * 120 + 20, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    for j in range(n):
        x0 = 10 + j * 120
        d.rounded_rectangle([x0, 10, x0 + 108, 160], radius=14, fill=(255, 250, 235) if j < red_from else (255, 200, 200), outline=INK, width=5)
        d.rectangle([x0 + 4, 14, x0 + 104, 50], fill=RED)
        d.text((x0 + 54, 105), str(j + 1), font=fnt("Anton-Regular.ttf", 60), fill=INK, anchor="mm")
        if j < crossed:
            d.line([(x0 + 18, 60), (x0 + 90, 150)], fill=RED, width=10); d.line([(x0 + 90, 60), (x0 + 18, 150)], fill=RED, width=10)
    paste_c(img, c, cx, cy, sc)

@lru_cache(None)
def lottery_img(torn=0):
    """Gaudy lottery ticket (original design). torn: 0 whole, 1 left half, 2 right half."""
    s = SS; im = Image.new("RGBA", (360 * s, 200 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rectangle(P(4, 4, 356, 196), fill=(255, 225, 90), outline=INK, width=6 * s)
    d.rectangle(P(4, 4, 356, 60), fill=(200, 40, 140))
    d.text(P(180, 34), "LUCKY LOTTERY", font=fnt("Anton-Regular.ttf", 40 * s), fill=WHITE, anchor="mm")
    d.text(P(180, 105), "1 CRORE!", font=fnt("Anton-Regular.ttf", 60 * s), fill=RED, anchor="mm")
    d.text(P(180, 165), "No. 777777", font=fnt("Poppins-Black.ttf", 26 * s), fill=INK, anchor="mm")
    for x in range(14, 350, 24): d.ellipse(P(x, 186, x + 8, 194), fill=INK)
    im = ssf(im)
    if torn == 1: im = im.crop((0, 0, 170, 200))
    elif torn == 2: im = im.crop((170, 0, 360, 200))
    return im
def hold_lottery(img, x, y, sc): paste_c(img, lottery_img(), x - 170 * sc, y + 150 * sc, sc * 0.8, rot=10)

@lru_cache(None)
def chanda_box(n=0):
    """Clear donation box on the counter: 'ABBU KA OPERATION'. n = notes inside (0..12)."""
    s = SS; im = Image.new("RGBA", (360 * s, 380 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    r = np.random.default_rng(21)
    d.rounded_rectangle(P(20, 120, 340, 370), radius=18 * s, fill=(215, 235, 250), outline=INK, width=7 * s)
    for j in range(n):   # notes inside, piling up
        x = r.uniform(40, 250); y = 350 - (j // 3) * 40 - r.uniform(0, 14)
        d.rounded_rectangle(P(x, y - 34, x + 80, y), radius=6 * s, fill=(120, 190, 130) if j % 2 else (230, 150, 170), outline=INK, width=3 * s)
    d.line(P(50, 140, 50, 340), fill=WHITE, width=8 * s); d.line(P(70, 140, 70, 200), fill=WHITE, width=6 * s)   # glass shine
    d.rounded_rectangle(P(20, 120, 340, 370), radius=18 * s, outline=INK, width=7 * s)
    d.rectangle(P(130, 112, 230, 128), fill=INK)   # slot
    d.rounded_rectangle(P(0, 10, 360, 105), radius=16 * s, fill=RED, outline=INK, width=6 * s)
    d.text(P(180, 42), "ABBU KA", font=fnt("Anton-Regular.ttf", 40 * s), fill=WHITE, anchor="mm")
    d.text(P(180, 82), "OPERATION 🙏" if False else "OPERATION", font=fnt("Anton-Regular.ttf", 40 * s), fill=YEL, anchor="mm")
    return ssf(im)

def sc_hook21(img, t, lt):
    img.alpha_composite(bg_hospital("eve")); img.alpha_composite(Image.new("RGBA", (W, H), (150, 20, 40, 50)))
    (v0,) = L("hook21")
    draw_char(img, "H", W / 2, 1010, t, "shock", 0.9, arms=(-140, 140) if t > 1.5 else (-20, 20))
    st = word_t(v0, "saat", v0["start"] + 1.4)
    if t > st - 0.1: calendar_strip(img, W / 2, 520, 7, 0, 1.0 * eob((t - st + 0.1) / 0.3))
    paste_c(img, glow_text("Rs 50,000", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 280, eob((t - 1.4) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
    kt = word_t(v0, "khaali", v0["start"] + 2.6)
    if t > kt - 0.1:
        paste_c(img, pill("JEB: Rs 0", 66, WHITE, GRN), W / 2, 720, eob((t - kt + 0.1) / 0.3), rot=3)
        paste_c(img, emoji("😰", 100), 830, 860, eob((t - kt) / 0.3))

def sc_plan21(img, t, lt):
    img.alpha_composite(bg_hospital())
    v1, vl, vh, b, vl2 = L("plan21")
    d = ImageDraw.Draw(img)   # waiting bench
    d.rectangle([90, 1180, 1000, 1220], fill=(60, 120, 170), outline=INK, width=6)
    for lx in (120, 960): d.rectangle([lx, 1220, lx + 22, 1330], fill=(80, 80, 90), outline=INK, width=4)
    torn = t > vh["start"] + 1.2
    bx = lerp(1300, 790, eo((t - vl["start"] + 0.25) / 0.5)) if t > vl["start"] - 0.25 else 1400
    hm = "det" if t < vl["start"] else ("shock" if t < vh["start"] else "det")
    draw_char(img, "H", 300, 1000, t, hm, 0.85, arms=(-20, 20) if t < vh["start"] else (-120, 120), hold=hold_book if t < vl["start"] else None)
    if t > vl["start"] - 0.25:
        draw_char(img, "L", bx, 1000, t, "happy" if t < vh["start"] else ("shock" if t < vl2["start"] else "sad"), 0.85,
                  arms=(-130, -60) if not torn else (-150, 150), hold=hold_lottery if t < vh["start"] + 0.5 else None)
    if t < vl["start"]:
        k = t - v1["start"]
        rows = [("Rs 50,000 ÷ 7 DIN", INK), ("= Rs 7,000 ROZ!", RED)]
        paste_c(img, phone_card("HISAAB", rows, v1["start"] + 0.3, t, (40, 90, 160), 620), W / 2, 440, eob(k / 0.3) * 0.95, rot=-3)
    elif t < vh["start"]:
        k = t - vl["start"]
        paste_c(img, glow_text("SCHEME 5.0!", "Anton-Regular.ttf", 120, YEL, (200, 40, 140)), W / 2, 270, eob(k / 0.25), rot=-3)
        lt_ = word_t(vl, "lottery", vl["start"] + 1.3)
        if t > lt_ - 0.1: paste_c(img, lottery_img(), W / 2, 500, eob((t - lt_ + 0.1) / 0.3) * 1.1, rot=4 * math.sin(t * 6)); paste_c(img, emoji("🤑", 90), 900, 640, eob((t - lt_) / 0.3))
    elif not torn:
        k = t - vh["start"]
        paste_c(img, pill("SCHEME #5?", 60, RED, WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        paste_c(img, lottery_img(), W / 2, 500, 1.1, rot=-4)
    else:
        k = t - (vh["start"] + 1.2)
        q = min(1.0, k / 0.7)
        paste_c(img, lottery_img(1), W / 2 - 110 - 140 * q, 500 + 500 * q * q, 1.0, rot=-25 * q - 5)
        paste_c(img, lottery_img(2), W / 2 + 110 + 140 * q, 500 + 520 * q * q, 1.0, rot=30 * q + 5)
        if t < vl2["start"]: stamp(img, "PHARRR!", W / 2, 270, k, RED, -8, 140)
        else:
            k2 = t - vl2["start"]
            paste_c(img, bubble([("WOH JEETNE", INK), ("WALI THI!", (200, 40, 140))], 50, tail="right"), 700, 420, eob(k2 / 0.25))
            paste_c(img, emoji("😭", 110), 900, 640, eob((k2 - 0.2) / 0.3), rot=8 * math.sin(t * 8))
            paste_c(img, emoji("🙄", 90), 230, 640, eob((k2 - 0.5) / 0.3))

def sc_ward21(img, t, lt):
    img.alpha_composite(bg_hospital("eve")); night_tint(img, 90)
    v1, v2, v3, va, b = L("ward21")
    d = ImageDraw.Draw(img)
    d.rectangle([90, 1180, 640, 1220], fill=(60, 120, 170), outline=INK, width=6)
    for lx in (120, 600): d.rectangle([lx, 1220, lx + 22, 1330], fill=(80, 80, 90), outline=INK, width=4)
    clock(img, 200, 300, 10.0); paste_c(img, pill("RAAT 10 BAJE", 40, YEL), 210, 430, 1.0)
    gx = lerp(1300, 880, eo((t - v1["start"] - 0.3) / 0.6))
    guard_char(img, gx, 990, t, 0.9, whistle=t < v2["end"], arm_up=v2["start"] - 0.2 < t < v3["start"])
    draw_char(img, "A", 470, 960, t, "sad", 0.8, arms=(-20, 20) if t < va["start"] else (-20, -90))
    draw_char(img, "H", 230, 1040, t, "shock" if t < v3["end"] else "sad", 0.85, arms=(-20, 20))
    if t < v2["start"]:
        k = t - v1["start"]
        sv = word_t(v1, "seeti", v1["start"] + 1.6)
        if t > sv - 0.1: paste_c(img, pill("PHREEET!", 64, WHITE, INK), gx - 60, 640, eob((t - sv + 0.1) / 0.2), rot=-8)
    elif t < v3["start"]:
        k = t - v2["start"]
        paste_c(img, bubble([("BAHAR NIKLO!", RED), ("RAAT KO RUKNA MANA!", INK)], 44, tail="right"), 640, 560, eob(k / 0.25))
        paste_c(img, emoji("👉", 90), 1000, 820, eob((k - 0.3) / 0.3), rot=180)
    elif t < va["start"]:
        k = t - v3["start"]
        paste_c(img, glow_text("HOTEL: Rs 2,000", "Anton-Regular.ttf", 110, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.25), rot=-3)
        paste_c(img, pill("JEB: Rs 0", 60, WHITE, GRN), W / 2, 450, eob((k - 0.4) / 0.3), rot=3)
        paste_c(img, emoji("🏨", 90), 860, 620, eob((k - 0.2) / 0.3))
    elif t < b["start"]:
        k = t - va["start"]
        paste_c(img, bubble([("MAIN FOOTPATH PE", INK), ("SO JAUNGI…", (40, 140, 110))], 46, tail="left"), 560, 520, eob(k / 0.25))
    else:
        k = t - b["start"]
        paste_c(img, emoji("💔", 130), W / 2, 520, eob(k / 0.2))

def sc_rauf21(img, t, lt):
    img.alpha_composite(bg_hospital("eve")); night_tint(img, 70)
    vr, vh, vr2 = L("rauf21")
    rx = lerp(1350, 800, eo((t - vr["start"] + 0.3) / 0.5))
    draw_char(img, "A", 470, 960, t, "shock" if t < vr2["start"] else "happy", 0.8, arms=(-20, 20) if t < vr2["end"] - 0.5 else (-110, 110))
    draw_char(img, "H", 230, 1040, t, "shock" if t < vh["start"] + 0.6 else ("happy" if t > vr2["start"] else "n"), 0.85,
              arms=(-150, 150) if vh["start"] < t < vh["start"] + 1.2 else (-20, 20))
    draw_char(img, "R", rx, 980, t, "det" if t < vr2["start"] else "n", 0.95, arms=(-130, 20) if t < vh["start"] else (-110, 20) if t > vr2["start"] else (-20, 20))
    if t < vh["start"]:
        k = t - vr["start"]
        paste_c(img, glow_text("FOOTPATH PE?!", "Anton-Regular.ttf", 120, YEL, (40, 110, 70)), W / 2, 280, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 14)), rot=-3)
        paste_c(img, emoji("😤", 90), 940, 560, eob((k - 0.3) / 0.3))
    elif t < vr2["start"]:
        k = t - vh["start"]
        paste_c(img, pill("SETH RAUF!", 66, (40, 110, 70), WHITE), W / 2, 270, eob(k / 0.25), rot=-3)
        bt = word_t(vh, "bilal", vh["start"] + 1.0)
        if t > bt - 0.1: paste_c(img, pill("BILAL NE BATAYA 🤫" if False else "BILAL NE BATAYA", 46, YEL), W / 2, 400, eob((t - bt + 0.1) / 0.3), rot=3)
    else:
        k = t - vr2["start"]
        key = Image.new("RGBA", (200, 90), (0, 0, 0, 0)); kd = ImageDraw.Draw(key)
        kd.ellipse([4, 14, 74, 84], fill=(240, 200, 60), outline=INK, width=5); kd.ellipse([26, 36, 52, 62], fill=(0, 0, 0, 0), outline=INK, width=4)
        kd.rectangle([70, 40, 190, 58], fill=(240, 200, 60), outline=INK, width=4); kd.rectangle([150, 56, 166, 78], fill=(240, 200, 60), outline=INK, width=3)
        paste_c(img, key, rx - 210, 1140, eob((k - 0.3) / 0.3) * 1.2, rot=-10 + 8 * math.sin(t * 5))
        paste_c(img, glow_text("UPAR WALA KAMRA", "Anton-Regular.ttf", 100, WHITE, (40, 190, 110)), W / 2, 280, eob(k / 0.25), rot=-3)
        at = word_t(vr2, "ammi", vr2["start"] + 2.6)
        if t > at - 0.1: paste_c(img, pill("AAJ SE AMMI KA!", 56, YEL), W / 2, 420, eob((t - at + 0.1) / 0.3), rot=3); paste_c(img, emoji("🥹", 90), 470, 620, eob((t - at) / 0.3))

def sc_hotel21(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img)
    v1, v2, v3 = L("hotel21")
    d = ImageDraw.Draw(img); d.rectangle([520, 1120, 1080, 1180], fill=(150, 100, 70), outline=INK, width=6)   # counter top
    d.rectangle([540, 1180, 1060, 1500], fill=(120, 80, 55), outline=INK, width=6)
    mt = word_t(v2, "teen", v2["start"] + 1.8)
    n = 0 if t < v2["start"] else (int(min(12, (t - v2["start"]) / max(0.2, mt - v2["start"]) * 12)))
    draw_char(img, "H", 260, 1000, t, "n" if t < v2["start"] else ("shock" if t < v3["start"] else "happy"), 0.85,
              arms=(-20, 20) if t < v3["start"] else (-140, 140))
    paste_c(img, chanda_box(n), 800, 960, eob((t - v1["start"]) / 0.35) * 0.95)
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("SETH KA DABBA", 56, (40, 110, 70), WHITE), W / 2, 520, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("👇", 90), 800, 680, eob((k - 0.3) / 0.3))
    elif t < v3["start"]:
        k = t - v2["start"]
        for j in range(5):   # hands dropping notes
            q = ((k * 1.4) + j * 0.2) % 1
            paste_c(img, notes_img([50, 100, 500, 20, 1000][j], 160), 800 + (j - 2) * 50, 640 + q * 220, 0.5 * (1 - q * 0.3), rot=(j - 2) * 12)
        paste_c(img, pill("RAAT BHAR…", 50, WHITE, INK), 300, 640, eob(k / 0.3), rot=-3)
        if t > mt - 0.1: paste_c(img, glow_text("Rs 3,000!", "Anton-Regular.ttf", 140, YEL, (40, 190, 110)), W / 2, 500, eob((t - mt + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
    else:
        k = t - v3["start"]
        paste_c(img, pill("AMMI KO CHHAT MILI 🏠" if False else "AMMI KO CHHAT MILI", 52, GRN, WHITE), W / 2, 500, eob(k / 0.3), rot=-3)
        at = word_t(v3, "aaj", v3["start"] + 1.2)
        if t > at - 0.1: paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 650, eob((t - at + 0.1) / 0.25), rot=3)
        for j in range(6):
            q = (k * 0.8 + j * 0.17) % 1
            paste_c(img, emoji(["⭐", "🙏"][j % 2], 52), 120 + j * 160, 560 + q * 500, 0.9, rot=q * 200)

def sc_cliff21(img, t, lt):
    img.alpha_composite(bg_rauf("night")); night_tint(img, 120); img.alpha_composite(Image.new("RGBA", (W, H), (150, 20, 40, 50)))
    v1, v2, v3, ol = L("cliff21")
    draw_char(img, "H", 300, 1010, t, "n" if t < v1["start"] + 0.8 else "shock", 0.9, arms=(-20, 110) if t < v3["start"] else (-150, 150), hold=hold_phone if t < v3["start"] else None)
    if t < v3["start"]:
        k = t - v1["start"]
        rows = [("OPERATION: PARSON!", RED), ("PAISE: KAL SHAAM TAK", INK), ("Rs 50,000", RED)]
        tt = v1["start"] + 0.8
        if t > tt - 0.2: paste_c(img, phone_card("CITY HOSPITAL", rows, tt + 0.2, t, (30, 110, 160), 620), 730, 640, eob((t - tt + 0.2) / 0.3) * 0.85, rot=4)
        if t < v2["start"]: paste_c(img, pill("NAYA MESSAGE", 50, (30, 110, 160), WHITE), W / 2, 400, eob(k / 0.3), rot=-3)
        else: paste_c(img, glow_text("PARSON?!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 260, eob((t - v2["start"]) / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=-3)
    else:
        k = t - v3["start"]
        calendar_strip(img, W / 2, 520, 7, 6 if k > 0.3 else 0, 1.0, red_from=6)
        paste_c(img, glow_text("SIRF 1 DIN!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 270, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=3)
        dt = word_t(v3, "ek", v3["start"] + 1.4)
        if t > dt - 0.1: paste_c(img, pill("BAAKI: Rs 47,000", 60, RED, WHITE), W / 2, 720, eob((t - dt + 0.1) / 0.3), rot=-3); clock(img, 900, 880, 5.0)

# ======================= DAY 22: Kaali Gaari (double duty, puncture, Bilal's pump scheme #6 works, Ghafoor takes Rs 1,000 kiraya, Master Saleem brings the mohalla's chanda Rs 15,000 + broken gullaks, a black car's parchi)
@lru_cache(None)
def pump_img():
    """Hand air pump (cylinder + T handle + hose). 160x420; handle drawn separately by pump()."""
    s = SS; im = Image.new("RGBA", (160 * s, 420 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rounded_rectangle(P(20, 390, 140, 414), radius=8 * s, fill=(60, 60, 70), outline=INK, width=5 * s)   # foot plate
    d.rounded_rectangle(P(55, 120, 105, 400), radius=12 * s, fill=(40, 130, 210), outline=INK, width=6 * s)
    d.rectangle(P(62, 160, 72, 360), fill=(140, 200, 250))
    d.arc(P(-60, 250, 90, 420), 200, 300, fill=INK, width=8 * s)   # hose
    return ssf(im)
def pump(img, x, y, k, sc=1.0):
    """k: 0..1 handle position (0 up, 1 down). (x, y) = foot of the pump."""
    hy = y - 420 * sc + 40 * sc + k * 150 * sc
    d = ImageDraw.Draw(img)
    d.line([(x, hy), (x, y - 300 * sc)], fill=(170, 170, 180), width=int(10 * sc))
    d.rounded_rectangle([x - 70 * sc, hy - 14 * sc, x + 70 * sc, hy + 14 * sc], radius=int(10 * sc), fill=(230, 60, 70), outline=INK, width=5)
    paste_c(img, pump_img(), x, y - 210 * sc, sc)

def flat_tyre(img, bx, by, sc, amt):
    """Squash the front wheel of bike_img pasted at (bx, by): amt 1 = flat, 0 = full."""
    if amt <= 0.02: return
    d = ImageDraw.Draw(img); cx, cy = bx + 190 * sc, by + 100 * sc
    d.ellipse([cx - 90 * sc, cy + 45 * sc - 30 * amt * sc, cx + 90 * sc, cy + 95 * sc], fill=(30, 30, 36), outline=INK, width=5)
    for j in range(3): d.line([(cx - 60 * sc + j * 50 * sc, cy + 60 * sc), (cx - 40 * sc + j * 50 * sc, cy + 84 * sc)], fill=(80, 80, 90), width=4)

@lru_cache(None)
def gullak_img(broken=0):
    """Clay piggy-pot (gullak). broken 0 = whole, 1..3 = shard variants."""
    s = SS; im = Image.new("RGBA", (200 * s, 200 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    clay, dark = (200, 110, 60), (150, 75, 40)
    if not broken:
        d.ellipse(P(20, 40, 180, 195), fill=clay, outline=INK, width=6 * s)
        d.rounded_rectangle(P(70, 15, 130, 55), radius=10 * s, fill=clay, outline=INK, width=6 * s)
        d.rectangle(P(80, 28, 120, 36), fill=INK)   # slot
        d.arc(P(40, 80, 160, 170), 20, 160, fill=dark, width=6 * s)
    else:
        r = np.random.default_rng(broken)
        for j in range(4):
            x, y = r.uniform(20, 140), r.uniform(80, 150); a = r.uniform(0, 6.28)
            pts = [(x + math.cos(a + q * 2.1) * r.uniform(25, 45), y + math.sin(a + q * 2.1) * r.uniform(18, 35)) for q in range(3)]
            d.polygon([(px * s, py * s) for px, py in pts], fill=clay if j % 2 else dark, outline=INK)
        for j in range(5):   # coins
            x = r.uniform(30, 170); d.ellipse(P(x - 14, 170, x + 14, 192), fill=(240, 200, 60), outline=INK, width=3 * s)
    return ssf(im)

@lru_cache(None)
def black_car(win=0.0):
    """Shiny black sedan, tinted windows; win 0..1 = rear window rolled down (shows only darkness + a gold-ringed hand)."""
    s = SS; im = Image.new("RGBA", (760 * s, 330 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.polygon(P(170, 120, 250, 30, 540, 30, 630, 120), fill=(22, 22, 28), outline=INK)
    d.polygon(P(195, 118, 262, 46, 385, 46, 385, 118), fill=(45, 50, 70), outline=INK)   # front window (tinted)
    d.polygon(P(400, 118, 400, 46, 530, 46, 595, 118), fill=(45, 50, 70), outline=INK)   # rear window
    if win > 0:
        top = 46 + 72 * win
        d.polygon(P(400, 118, 400, 46, 530, 46, 595, 118), fill=(8, 8, 12))
        d.polygon(P(400, 118, 400, top, 530 + 65 * (top - 46) / 72, top, 595, 118), fill=(45, 50, 70), outline=INK) if win < 0.98 else None
    d.rounded_rectangle(P(10, 110, 750, 250), radius=50 * s, fill=(28, 28, 34), outline=INK, width=7 * s)
    d.line(P(60, 150, 700, 150), fill=(90, 95, 120), width=5 * s)   # shine
    d.ellipse(P(700, 140, 745, 175), fill=(255, 245, 190), outline=INK, width=4 * s)   # headlight (car faces right)
    d.rectangle(P(15, 145, 40, 175), fill=(220, 40, 40))   # tail light
    for cx in (170, 590):
        d.ellipse(P(cx - 70, 190, cx + 70, 326), fill=(20, 20, 24), outline=INK, width=6 * s); d.ellipse(P(cx - 30, 228, cx + 30, 288), fill=(190, 190, 200), outline=INK, width=3 * s)
    return ssf(im)

def parchi22():
    c = Image.new("RGBA", (620, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 619, 359], radius=14, fill=(250, 245, 225), outline=INK, width=7)
    d.text((310, 80), "BAAKI PAISE MERE.", font=fnt("Poppins-Black.ttf", 44), fill=INK, anchor="mm")
    d.text((310, 170), "BAS EK KAAM", font=fnt("Anton-Regular.ttf", 72), fill=RED, anchor="mm")
    d.text((310, 260), "KARNA HOGA…", font=fnt("Anton-Regular.ttf", 72), fill=RED, anchor="mm")
    d.text((560, 330), "— ?", font=fnt("Poppins-Black.ttf", 30), fill=(90, 90, 100), anchor="mm")
    return c

def sc_hook22(img, t, lt):
    img.alpha_composite(bg_hospital("eve")); img.alpha_composite(Image.new("RGBA", (W, H), (150, 20, 40, 50)))
    (v0,) = L("hook22")
    draw_char(img, "H", W / 2, 1010, t, "shock", 0.9, arms=(-140, 140) if t > 1.6 else (-20, 20))
    paste_c(img, glow_text("Rs 47,000", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 280, eob((t - 1.4) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
    et = word_t(v0, "ek", v0["start"] + 2.0)
    calendar_strip(img, W / 2, 500, 7, 6 if t > et else 0, 0.9 * eob((t - 1.5) / 0.3), red_from=6)
    if t > et - 0.1:
        paste_c(img, pill("SIRF 1 DIN!", 66, RED, WHITE), W / 2, 700, eob((t - et + 0.1) / 0.3), rot=3)
        clock(img, 880, 860, 5.0); paste_c(img, emoji("😰", 100), 200, 860, eob((t - et) / 0.3))

def sc_road22(img, t, lt):
    img.alpha_composite(bg_road("dawn"))
    v2, v3, b, vl, vh = L("road22")
    pt = word_t(v3, "puncture", v3["start"] + 1.6)
    if t < pt:   # riding
        speedlines(img, t, 8, 300, 1100)
        bx = lerp(-200, 520, eo((t - v2["start"]) / 0.8)) if t < v3["start"] else 520 + math.sin(t * 3) * 20
        ride(img, bx, 1250, t, "det", 0.95, box=True)
        dust(img, bx - 330, 1340, t)
        if t < v3["start"]:
            k = t - v2["start"]
            paste_c(img, pill("SUBAH 7 BAJE", 48, YEL), W / 2, 250, eob(k / 0.3), rot=-2); clock(img, 880, 420, 7.0)
            dt = word_t(v2, "double", v2["start"] + 1.0)
            if t > dt - 0.1: paste_c(img, glow_text("DOUBLE DUTY!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 560, eob((t - dt + 0.1) / 0.25), rot=-3)
        else:
            paste_c(img, pill("ORDER #1", 54, (230, 60, 70), WHITE), W / 2, 260, eob((t - v3["start"]) / 0.3), rot=-3)
        return
    # stopped bike with a flat tyre; Bilal arrives with a pump
    bx, by = 640, 1260
    pump_start = word_t(vl, "hawa", vl["start"] + 1.4)
    infl = eo((t - pump_start) / max(1.0, vh["start"] + 0.8 - pump_start)) if t > pump_start else 0
    paste_c(img, bike_img(True, True), bx, by, 0.85, rot=4 * (1 - infl))
    flat_tyre(img, bx, by, 0.85, 1 - infl)
    hm = "shock" if t < b["start"] else ("sad" if t < vl["start"] else ("n" if t < vh["start"] else "happy"))
    draw_char(img, "H", 230, 1040, t, hm, 0.82, arms=(-150, 150) if b["start"] <= t < vl["start"] else ((-120, 120) if t > vh["start"] + 0.4 else (-20, 20)))
    if t > vl["start"] - 0.3:
        lx = lerp(1300, 900, eo((t - vl["start"] + 0.3) / 0.5))
        draw_char(img, "L", lx, 1000, t, "happy", 0.8, arms=(-150, 150) if t < pump_start else (-40, -40))
        if t > pump_start - 0.2:
            pk = 0.5 + 0.5 * math.sin((t - pump_start) * 11) if t < vh["start"] + 1.0 else 0
            pump(img, 760, 1390, pk, 0.75)
    if t < b["start"]:
        k = t - pt
        stamp(img, "PHUSSS!", W / 2, 420, k, RED, -8, 140)
        paste_c(img, emoji("💨", 110), bx + 230, by + 40, eob(k / 0.3))
    elif t < vl["start"]:
        k = t - b["start"]
        paste_c(img, pill("TYRE PUNCTURE", 56, RED, WHITE), W / 2, 330, 1.0, rot=-3)
        paste_c(img, emoji("😩", 120), W / 2, 560, eob(k / 0.2))
    elif t < vh["start"]:
        k = t - vl["start"]
        paste_c(img, glow_text("SCHEME 6.0!", "Anton-Regular.ttf", 120, YEL, (255, 130, 40)), W / 2, 270, eob(k / 0.25), rot=-3)
        if t > pump_start - 0.1: paste_c(img, bubble([("MAIN HAWA", INK), ("BHARUNGA!", (255, 130, 40))], 48, tail="right"), 680, 520, eob((t - pump_start + 0.1) / 0.25))
    else:
        k = t - vh["start"]
        paste_c(img, glow_text("PEHLI BAAR", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 260, eob(k / 0.25), rot=-3)
        ct = word_t(vh, "chal", vh["start"] + 1.6)
        if t > ct - 0.1:
            paste_c(img, glow_text("CHAL GAYI!", "Anton-Regular.ttf", 130, YEL, (40, 190, 110)), W / 2, 400, eob((t - ct + 0.1) / 0.25), rot=3)
            paste_c(img, pill("SCHEMES: 5 FAIL • 1 PASS", 40, WHITE, INK), W / 2, 560, eob((t - ct - 0.2) / 0.3))
            paste_c(img, emoji("😎", 90), 980, 760, eob((t - ct) / 0.3))

def sc_count22(img, t, lt):
    img.alpha_composite(bg_ghafoor("dawn"))
    v7, vg, v9, b = L("count22")
    paste_c(img, bike_img(False, True), 700, 1290, 0.7)
    gx = lerp(1300, 820, eo((t - vg["start"] + 0.3) / 0.5)) if t > vg["start"] - 0.3 else 1500
    paid = t > v9["start"] + 0.3
    draw_char(img, "H", 260, 1030, t, "happy" if t < vg["start"] else ("shock" if t < v9["start"] else "sad"), 0.85,
              arms=(-20, 110) if t < vg["start"] else ((-20, 120) if not paid else (-20, 20)), hold=hold_phone if t < vg["start"] else None)
    if t > vg["start"] - 0.3:
        draw_char(img, "G", gx, 1000, t, "det" if not paid else "happy", 0.88, arms=(-130, 20) if t < v9["start"] else (-110, 20),
                  hold=hold_notes_g if paid else None)
    if t < vg["start"]:
        k = t - v7["start"]
        rows = [("ORDERS: 20/20", GRN), ("KAMAI: Rs 2,000", INK)]
        paste_c(img, phone_card("SHAAM 6 BAJE", rows, v7["start"] + 0.4, t, (40, 90, 160), 600), 720, 560, eob(k / 0.3) * 0.85, rot=3)
        dt = word_t(v7, "do", v7["start"] + 1.8, exact=True)
        if t > dt: paste_c(img, pill("+Rs 2,000", 60, GRN, WHITE), 300, 400, eob((t - dt) / 0.3), rot=-3)
    elif t < v9["start"]:
        k = t - vg["start"]
        paste_c(img, bubble([("DAS DIN KA KIRAYA!", INK), ("ABHI DO!", RED)], 48, tail="right"), 560, 560, eob(k / 0.25))
        paste_c(img, pill("Rs 1,000", 64, RED, WHITE), W / 2, 280, eob((k - 0.4) / 0.3), rot=-3)
    elif t < b["start"]:
        k = t - v9["start"]
        q = eo(k / 0.6)
        if q < 1: paste_c(img, notes_img(1000, 200), lerp(380, 700, q), lerp(1150, 1080, q), 0.7, rot=-20 * q)
        paste_c(img, pill("-Rs 1,000", 64, RED, WHITE), W / 2, 280, eob(k / 0.3), rot=-3)
        ct = word_t(v9, "chaar", v9["start"] + 1.6)
        if t > ct - 0.1: paste_c(img, pill("JEB: Rs 4,000", 60, WHITE, GRN), W / 2, 420, eob((t - ct + 0.1) / 0.3), rot=3)
    else:
        k = t - b["start"]
        paste_c(img, glow_text("BAAKI: Rs 46,000", "Anton-Regular.ttf", 110, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("💔", 120), W / 2, 520, eob(k / 0.2))
def hold_notes_g(img, x, y, sc): paste_c(img, notes_img(1000, 200), x - 150 * sc, y + 200 * sc, sc * 0.8, rot=10)

def sc_saleem22(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img)
    v1, vt, v3, v4, v5 = L("saleem22")
    tx = lerp(1300, 800, eo((t - v1["start"] - 0.5) / 0.6))
    if t > v3["start"] - 0.3:   # two mohalla kids peeking up behind the table
        kq = eo((t - v3["start"] + 0.3) / 0.4)
        draw_char(img, "K", 450, lerp(1300, 1060, kq), t, "happy", 0.52, arms=(-100, 20))
        draw_char(img, "Z", 600, lerp(1300, 1070, kq), t, "happy", 0.52, arms=(-20, -100))
    d = ImageDraw.Draw(img); d.rectangle([300, 1250, 780, 1300], fill=(150, 100, 70), outline=INK, width=6)   # low table
    d.rectangle([330, 1300, 750, 1460], fill=(120, 80, 55), outline=INK, width=6)
    draw_char(img, "T", tx, 980, t, "happy" if t > vt["start"] else "n", 0.9, arms=(-120, 20) if vt["start"] < t < v3["start"] + 0.6 else (-20, 20),
              hold=hold_lifafa_l if t < v4["start"] else None)
    draw_char(img, "H", 230, 1030, t, "shock" if t < v4["start"] else "happy", 0.85,
              arms=(-20, 20) if t < v4["start"] else ((-140, 140) if t > v5["start"] else (-60, 60)))
    if t < vt["start"]:
        k = t - v1["start"]
        paste_c(img, pill("RAAT 9 BAJE", 48, YEL), W / 2, 500, eob(k / 0.3), rot=-2)
        mt = word_t(v1, "master", v1["start"] + 1.6)
        if t > mt - 0.1: paste_c(img, glow_text("MASTER SAHAB!", "Anton-Regular.ttf", 110, WHITE, (150, 50, 70)), W / 2, 650, eob((t - mt + 0.1) / 0.25), rot=-3)
    elif t < v3["start"]:
        k = t - vt["start"]
        paste_c(img, bubble([("POORE MOHALLE NE", INK), ("CHANDA KIYA HAI!", (150, 50, 70))], 46, tail="right"), 600, 560, eob(k / 0.25))
    elif t < v4["start"]:
        k = t - v3["start"]
        for j in range(3): paste_c(img, gullak_img(j + 1), 400 + j * 140, 1210, eob((k - j * 0.15) / 0.3) * 0.8)
        paste_c(img, glow_text("GULLAK TOOTE!", "Anton-Regular.ttf", 110, YEL, (200, 110, 60)), W / 2, 560, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🥹", 100), 250, 740, eob((k - 0.4) / 0.3))
    else:
        for j in range(3): paste_c(img, gullak_img(j + 1), 400 + j * 140, 1210, 0.8)
        n = min(12, int((t - v4["start"]) / 1.4 * 12))
        for j in range(n):   # notes piling on the table
            paste_c(img, notes_img([500, 1000, 100, 5000][j % 4], 150), 420 + (j % 4) * 80, 1225 - (j // 4) * 22, 0.6, rot=(j % 3 - 1) * 9)
        if t < v5["start"]:
            k = t - v4["start"]
            paste_c(img, pill("GINTI…", 50, WHITE, INK), 300, 500, eob(k / 0.3), rot=-3)
            pt = word_t(v4, "pandrah", v4["start"] + 1.0)
            if t > pt - 0.1: paste_c(img, glow_text("Rs 15,000!", "Anton-Regular.ttf", 150, YEL, (40, 190, 110)), W / 2, 640, eob((t - pt + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
        else:
            k = t - v5["start"]
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 520, eob(k / 0.25), rot=-3)
            bt = word_t(v5, "ikattees", v5["start"] + 1.6)
            if t > bt - 0.1: paste_c(img, pill("BAAKI: Rs 31,000", 60, RED, WHITE), W / 2, 680, eob((t - bt + 0.1) / 0.3), rot=3)
def hold_lifafa_l(img, x, y, sc): paste_c(img, lifafa_img(False), x - 150 * sc, y + 170 * sc, sc * 0.75, rot=8)

def sc_cliff22(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 60)
    v1, v2, v3, ol = L("cliff22")
    cx = lerp(1500, 680, eo((t - v1["start"]) / 0.9))
    win = eo((t - v2["start"] - 0.2) / 0.8) if t > v2["start"] else 0
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ld = ImageDraw.Draw(lay)   # headlight beam
    ld.polygon([(cx + 370, 1180), (W + 200, 1050), (W + 200, 1450)], fill=(255, 245, 190, 70)); img.alpha_composite(lay)
    paste_c(img, black_car(round(win, 2)), cx, 1200, 0.95)
    draw_char(img, "H", 180, 1030, t, "shock", 0.82, arms=(-20, 20) if t < v3["start"] else (-20, 110))
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, glow_text("KAALI GAARI…", "Anton-Regular.ttf", 130, WHITE, (90, 90, 120)), W / 2, 330, eob((k - 0.3) / 0.25), rot=-3)
        paste_c(img, emoji("😨", 100), 180, 640, eob((k - 0.6) / 0.3))
    elif t < v3["start"]:
        k = t - v2["start"]
        paste_c(img, pill("SHEESHA NEECHE…", 54, INK, WHITE), W / 2, 330, eob(k / 0.3), rot=-3)
        pt = word_t(v2, "parchi", v2["start"] + 1.6)
        if t > pt - 0.2:
            q = eo((t - pt + 0.2) / 0.7)
            paste_c(img, parchi22(), lerp(cx + 10, 520, q), lerp(1130, 700, q), lerp(0.15, 0.55, q), rot=lerp(40, -6, q) + 8 * math.sin(t * 6) * (1 - q))
    else:
        k = t - v3["start"]
        paste_c(img, parchi22(), W / 2, 560, lerp(0.55, 1.4, eo(k / 0.4)) , rot=-4 + math.sin(t * 2))
        kt = word_t(v3, "kaam", v3["start"] + 2.2)
        if t > kt - 0.1: paste_c(img, glow_text("KAUN SA KAAM?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 960, eob((t - kt + 0.1) / 0.25), rot=3)

# ======================= DAY 23: Gaari Mein Kaun? (the black car is Amma ji's; her kaam: bring Rauf; Rauf refuses, the car leaves,
# Bilal's Scheme 7.0 = lies down in front of the car, Rauf runs barefoot, maa-beta milap, Amma ji's lifafa Rs 31,000; O-negative blood cliffhanger)
def parchi23():
    c = Image.new("RGBA", (620, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 619, 359], radius=14, fill=(250, 245, 225), outline=INK, width=7)
    d.text((310, 70), "KAAM:", font=fnt("Poppins-Black.ttf", 46), fill=INK, anchor="mm")
    d.text((310, 160), "RAUF KO", font=fnt("Anton-Regular.ttf", 76), fill=RED, anchor="mm")
    d.text((310, 255), "MERE PAAS LAO", font=fnt("Anton-Regular.ttf", 76), fill=RED, anchor="mm")
    d.text((520, 330), "— AMMA JI", font=fnt("Poppins-Black.ttf", 28), fill=(120, 100, 170), anchor="mm")
    return c

@lru_cache(None)
def blood_bag():
    s = SS; im = Image.new("RGBA", (240 * s, 360 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rectangle(P(105, 0, 135, 40), fill=(220, 220, 225), outline=INK, width=4 * s)
    d.rounded_rectangle(P(20, 30, 220, 300), radius=40 * s, fill=(200, 30, 45), outline=INK, width=7 * s)
    d.rounded_rectangle(P(45, 110, 195, 220), radius=12 * s, fill=WHITE, outline=INK, width=4 * s)
    d.text(P(120, 145), "O-", font=fnt("Anton-Regular.ttf", 56 * s), fill=RED, anchor="mm")
    d.text(P(120, 195), "NEGATIVE", font=fnt("Poppins-Black.ttf", 22 * s), fill=INK, anchor="mm")
    d.line(P(120, 300, 120, 350), fill=(200, 30, 45), width=8 * s)
    return ssf(im)

def lying(img, who, x, y, t, mood="happy", sc=0.75, arms=(-150, 150)):
    """Character lying flat on the ground (head to the right). (x, y) = body centre on the ground."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_char(lay, who, W / 2, H / 2, t, mood, sc, arms=arms)
    lay = lay.rotate(-90, Image.BICUBIC, center=(W / 2, H / 2 + 100 * sc))
    img.alpha_composite(lay, (int(x - W / 2), int(y - H / 2 - 100 * sc)))

def tears(img, x, y, k, sp=34):
    for sx in (-1, 1):
        q = (k * 1.4 + (sx + 1) * 0.3) % 1
        ImageDraw.Draw(img).ellipse([x + sx * sp - 8, y + q * 70, x + sx * sp + 8, y + 20 + q * 70], fill=(120, 190, 255))

def car_glow(img, cx, cy, a=70):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).polygon([(cx + 330, cy - 20), (W + 300, cy - 160), (W + 300, cy + 260)], fill=(255, 245, 190, a))
    img.alpha_composite(lay)

def sc_hook23(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 70)
    (v0,) = L("hook23")
    car_glow(img, 700, 1200); paste_c(img, black_car(0.0), 700, 1200, 0.9)
    draw_char(img, "H", 200, 1030, t, "shock", 0.82, arms=(-150, 150) if t > 1.6 else (-20, 20))
    paste_c(img, glow_text("AJNABI KI GAARI", "Anton-Regular.ttf", 110, WHITE, (90, 90, 120)), W / 2, 300, eob((t - 1.45) / 0.25), rot=-3)
    kt = word_t(v0, "khatarnak", v0["start"] + 2.3)
    if t > kt - 0.1:
        paste_c(img, glow_text("KHATARNAK KAAM?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 470, eob((t - kt + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
        paste_c(img, parchi22(), 760, 760, eob((t - kt) / 0.3) * 0.5, rot=-8 + 3 * math.sin(t * 4))

def sc_car23(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 60)
    vl, v3, b, v5, v6 = L("car23")
    win = eo((t - v3["start"] - 0.3) / 0.9) if t > v3["start"] else 0
    car_glow(img, 760, 1220, 60 + int(40 * win))
    paste_c(img, black_car(round(win, 2)), 760, 1220, 0.8)
    out = t > b["end"] - 0.05   # Amma ji has stepped out
    if t < v5["start"]:
        draw_char(img, "L", 120, 1050, t, "shock", 0.7, arms=(-150, 60))   # Bilal pulling back, shaking
        if t < v3["start"]: paste_c(img, text_img("THAR THAR…", "Poppins-Black.ttf", 40, WHITE, 6, INK), 150, 740, 1.0, rot=-6 + 6 * math.sin(t * 30))
    if out:
        k = t - b["end"] + 0.05
        draw_char(img, "N", 820, 1000 + 40 * (1 - eo(k / 0.4)), t, "sad" if t < v6["start"] else "n", 0.8, arms=(-20, 20) if t < v6["start"] else (-110, 20))
    draw_char(img, "H", 420 if t < v5["start"] else 300, 1030, t, "shock" if t < v6["start"] else "n", 0.82, arms=(-20, 20))
    if t < v3["start"]:
        k = t - vl["start"]
        paste_c(img, bubble([("MAT JA!", INK), ("YEH KOI DON HAI!", (255, 130, 40))], 46, tail="left"), 380, 560, eob(k / 0.25))
        paste_c(img, emoji("😱", 100), 900, 380, eob((k - 0.3) / 0.3) * (1 + 0.06 * math.sin(t * 14)))
    elif t < b["start"]:
        k = t - v3["start"]
        paste_c(img, pill("DARWAZA KHULA…", 56, INK, WHITE), W / 2, 300, eob(k / 0.3), rot=-3)
        at = word_t(v3, "andar", v3["start"] + 1.4)
        if t > at - 0.1: paste_c(img, glow_text("ANDAR…?", "Anton-Regular.ttf", 130, YEL, (90, 90, 120)), W / 2, 470, eob((t - at + 0.1) / 0.25), rot=3)
    elif t < v5["start"]:
        k = t - b["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * max(0, 1 - k / 0.25)))))
        paste_c(img, glow_text("?!", "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), W / 2, 450, eob(k / 0.2), rot=-6)
    elif t < v6["start"]:
        k = t - v5["start"]
        paste_c(img, glow_text("AMMA JI!", "Anton-Regular.ttf", 150, WHITE, (150, 120, 200)), W / 2, 290, eob(k / 0.25), rot=-3)
        st = word_t(v5, "seth", v5["start"] + 0.8)
        if t > st - 0.1: paste_c(img, pill("SETH RAUF KI AMMI", 54, (150, 120, 200), WHITE), W / 2, 450, eob((t - st + 0.1) / 0.3), rot=3); paste_c(img, emoji("😲", 90), 300, 640, eob((t - st) / 0.3))
    else:
        k = t - v6["start"]
        paste_c(img, parchi23(), W / 2, 470, eob(k / 0.35) * 1.15, rot=-3 + math.sin(t * 2))

def sc_rauf23(img, t, lt):
    img.alpha_composite(bg_rauf("night")); bulb_glow(img)
    v7, vr, b = L("rauf23")
    gone = t > b["start"]
    if not gone:
        draw_char(img, "R", 790, 980, t, "n" if t < word_t(v7, "bhadak", v7["start"] + 1.3) - 0.1 else "det", 0.95,
                  arms=(-20, 20) if t < vr["start"] else (-150, 20))
    draw_char(img, "H", 260, 1030, t, "n" if t < v7["start"] + 1.0 else "shock", 0.85, arms=(-20, 20) if not gone else (-150, 150))
    if t < vr["start"]:
        k = t - v7["start"]
        paste_c(img, pill("RAAT 10 BAJE • HOTEL", 46, YEL), W / 2, 640, eob(k / 0.3), rot=-2)
        bt = word_t(v7, "bhadak", v7["start"] + 1.3)
        if t > bt - 0.1:
            paste_c(img, glow_text("BHADAK GAYE!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 430, eob((t - bt + 0.1) / 0.25) * (1 + 0.04 * math.sin(t * 14)), rot=-3)
            paste_c(img, emoji("😡", 100), 950, 620, eob((t - bt) / 0.3))
    elif not gone:
        k = t - vr["start"]
        paste_c(img, bubble([("BEES SAAL BAAD", INK), ("YAAD AAYA?!", (40, 110, 70))], 50, tail="right"), 560, 470, eob(k / 0.25))
        nt = word_t(vr, "nahi", vr["start"] + 2.0)
        if t > nt - 0.1: stamp(img, "NAHI JAUNGA!", W / 2, 680, t - nt + 0.1, RED, -6, 100)
    else:
        k = t - b["start"]
        stamp(img, "DHADAM!", W / 2, 420, k, RED, -8, 150)
        paste_c(img, emoji("🚪", 130), 900, 650, eob(k / 0.2), rot=10)

def sc_lane23(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 60)
    v10, vl, v12 = L("lane23")
    lt_ = word_t(vl, "lait", vl["start"] + 1.6)
    stop = lt_ + 0.2
    cx = 400 + 90 * eio((min(t, stop) - v10["start"] - 0.6) / 3.0)
    car_glow(img, cx, 1220)
    if t < stop: dust(img, cx - 380, 1320, t, 3)
    if t > vl["start"] - 0.2:   # Bilal: runs in, then lies flat in front of the car
        if t < lt_ - 0.1: draw_char(img, "L", lerp(1300, 880, eo((t - vl["start"] + 0.2) / 0.5)), 1020, t, "det", 0.72, arms=(-150, 150))
        else: lying(img, "L", 740, 1400, t, "happy" if t < v12["start"] else "shock", 0.6)
    paste_c(img, black_car(0.0), cx, 1220, 0.8)
    draw_char(img, "H", 170, 1040, t, "shock", 0.8, arms=(-20, 20) if t < v12["start"] else (-160, -20))
    if t < vl["start"]:
        k = t - v10["start"]
        paste_c(img, glow_text("GAARI JA RAHI HAI!", "Anton-Regular.ttf", 110, WHITE, (230, 60, 70)), W / 2, 300, eob((k - 0.6) / 0.25), rot=-3)
        paste_c(img, text_img("VROOOM…", "Anton-Regular.ttf", 80, WHITE, 8, INK), 760, 480, eob((k - 0.9) / 0.3), rot=4)
    elif t < v12["start"]:
        k = t - vl["start"]
        paste_c(img, glow_text("SCHEME 7.0!", "Anton-Regular.ttf", 130, YEL, (255, 130, 40)), W / 2, 280, eob(k / 0.25), rot=-3)
        if t > lt_ - 0.1:
            stamp(img, "CHEEEN!", W / 2, 470, t - lt_ + 0.1, RED, 6, 120)
            paste_c(img, emoji("😎", 90), 980, 1150, eob((t - lt_) / 0.3))
    else:
        k = t - v12["start"]
        paste_c(img, bubble([("SETH!", RED), ("AMMI JA RAHI HAIN!", INK)], 50, tail="left"), 470, 480, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 16)))
        paste_c(img, pill("GAARI RUKI • BILAL NEECHE", 40, WHITE, INK), W / 2, 280, eob((k - 0.6) / 0.3), rot=3)

def sc_hug23(img, t, lt):
    img.alpha_composite(bg_road("night")); night_tint(img, 40)
    v13, vr, v15, v16 = L("hug23")
    paste_c(img, black_car(1.0), 1120, 1220, 0.8)
    if t < vr["start"]:   # Rauf runs in barefoot
        k = t - v13["start"]
        speedlines(img, t, 10, 500, 1200)
        rx = lerp(-200, 520, eo(k / 1.2)); jmp = abs(math.sin(t * 14)) * 24
        draw_char(img, "N", 800, 1000, t, "shock", 0.8, arms=(-20, 20))
        draw_char(img, "R", rx, 980 - jmp, t, "sad", 0.92, arms=(-80, 80))
        paste_c(img, glow_text("NANGAY PAON!", "Anton-Regular.ttf", 130, YEL, (40, 110, 70)), W / 2, 300, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🦶", 90), rx, 1460, eob((k - 0.3) / 0.3), rot=-10)
        return
    hug = t < v15["start"] + 0.4
    draw_char(img, "R", 600, 990, t, "sad" if t < v16["start"] else "happy", 0.92, arms=(-20, -110) if hug else (-20, 20))
    draw_char(img, "N", 820, 1000, t, "sad" if t < v15["start"] else "happy", 0.8, arms=(110, 20) if hug else ((-20, -100) if t < v16["start"] else (-20, 20)))
    if t > v15["start"] - 0.2: draw_char(img, "H", 210, 1030, t, "shock" if t < v16["start"] else "happy", 0.82, arms=(-20, 20) if t < v16["start"] else (-140, 140))
    if t < v15["start"]:
        k = t - vr["start"]
        tears(img, 600, 940, k); tears(img, 820, 950, k + 0.3)
        paste_c(img, bubble([("AMMI…", INK), ("MAAF KAR DO", (40, 110, 70))], 52, tail="right"), 480, 460, eob(k / 0.25))
        for j in range(4):
            q = (k * 0.6 + j * 0.25) % 1
            paste_c(img, emoji("❤️", 60), 700 + (j - 1.5) * 90, 860 - q * 380, 1 - q * 0.5)
        paste_c(img, pill("20 SAAL BAAD…", 48, (150, 120, 200), WHITE), W / 2, 260, eob((k - 0.3) / 0.3), rot=-3)
    elif t < v16["start"]:
        k = t - v15["start"]
        q = eo((k - 0.4) / 0.7)
        paste_c(img, lifafa_img(False), lerp(700, 330, q), lerp(1120, 1180, q), 0.75, rot=lerp(-10, 8, q))
        it = word_t(v15, "ikattees", v15["start"] + 1.7)
        paste_c(img, pill("AMMA JI KA LIFAFA", 50, (150, 120, 200), WHITE), W / 2, 270, eob(k / 0.3), rot=-3)
        if t > it - 0.1: paste_c(img, glow_text("Rs 31,000!", "Anton-Regular.ttf", 150, YEL, (40, 190, 110)), W / 2, 450, eob((t - it + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
    else:
        k = t - v16["start"]
        paste_c(img, lifafa_img(True), 330, 1180, 0.75, rot=8)
        paste_c(img, glow_text("Rs 50,000 POORE!", "Anton-Regular.ttf", 120, YEL, (40, 190, 110)), W / 2, 290, eob(k / 0.25), rot=-3)
        at = word_t(v16, "aaj", v16["start"] + 1.5)
        if t > at - 0.1: paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, WHITE, (255, 120, 40)), W / 2, 450, eob((t - at + 0.1) / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "🎉"][j % 2], 56), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff23(img, t, lt):
    img.alpha_composite(bg_hospital("day"))
    v17, v18, ol = L("cliff23")
    red = t > v18["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 260, 1030, t, "happy" if t < word_t(v17, "phir", v17["start"] + 1.4) else "shock", 0.85,
              arms=(-20, 120) if t < v17["start"] + 1.2 else ((-20, 20) if not red else (-150, 150)))
    if not red:
        k = t - v17["start"]
        q = eo(k / 0.8)
        if q < 1: paste_c(img, notes_img(5000, 220), lerp(420, 880, q), lerp(1150, 720, q), 0.7, rot=-15 * q)
        if k > 0.8: stamp(img, "JAMA ✓" if False else "JAMA!", 880, 600, k - 0.8, GRN, -8, 110)
        pt = word_t(v17, "doctor", v17["start"] + 1.9)
        if t > pt - 0.1: paste_c(img, pill("DOCTOR:", 56, (30, 110, 160), WHITE), W / 2, 330, eob((t - pt + 0.1) / 0.3), rot=-3)
    else:
        k = t - v18["start"]
        paste_c(img, glow_text("KHOON CHAHIYE!", "Anton-Regular.ttf", 130, WHITE, (200, 30, 45)), W / 2, 340, eob(k / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=-3)
        paste_c(img, blood_bag(), 820, 900, eob((k - 0.4) / 0.3) * 0.9, rot=6 + 3 * math.sin(t * 5))
        dt = word_t(v18, "do", v18["start"] + 1.8, exact=True)
        if t > dt - 0.1: paste_c(img, pill("SIRF 2 GHANTE!", 56, RED, WHITE), W / 2, 520, eob((t - dt + 0.1) / 0.3), rot=-4); clock(img, 900, 1080, 2.0)

# ======================= DAY 24: O-Negative (blood bank out of stock, Hamid B+ / Bilal A+, Ammi: 1 ghanta, Bilal's Scheme 8.0 = rickshaw
# loudspeaker in the bazaar, the jadugar from Day 19 raises his hand: O-negative donor; operation kamyab; manager: naukri khatam)
def group_card(txt, ok=None, w=300):
    c = Image.new("RGBA", (w, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([4, 4, w - 4, 216], radius=24, fill=WHITE, outline=INK, width=7)
    d.rectangle([4, 4, w - 4, 70], fill=(200, 30, 45)); d.text((w / 2, 38), "BLOOD GROUP", font=fnt("Poppins-Black.ttf", 28), fill=WHITE, anchor="mm")
    d.text((w / 2, 140), txt, font=fnt("Anton-Regular.ttf", 96), fill=(200, 30, 45), anchor="mm")
    if ok is False: d.line([(30, 200), (w - 30, 80)], fill=RED, width=14)
    return c

def donor_card():
    c = Image.new("RGBA", (420, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([4, 4, 416, 256], radius=24, fill=(255, 250, 235), outline=INK, width=7)
    d.rectangle([4, 4, 416, 72], fill=(110, 50, 170)); d.text((210, 40), "DONOR CARD", font=fnt("Anton-Regular.ttf", 48), fill=WHITE, anchor="mm")
    d.text((210, 160), "O-NEG", font=fnt("Anton-Regular.ttf", 110), fill=(200, 30, 45), anchor="mm")
    d.text((210, 232), "♥", font=fnt("Poppins-Black.ttf", 26), fill=(200, 30, 45), anchor="mm")
    return c
def hold_donor(img, x, y, sc): paste_c(img, donor_card(), x + 250 * sc, y - 300 * sc, sc * 0.8, rot=-6)
def hold_mega(img, x, y, sc): paste_c(img, emoji("📢", 120), x - 190 * sc, y + 40 * sc, sc, rot=-20)

def bank_sign(img):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([700, 380, 1060, 470], radius=12, fill=(200, 30, 45), outline=INK, width=6)
    d.text((880, 425), "BLOOD BANK", font=fnt("Anton-Regular.ttf", 54), fill=WHITE, anchor="mm")

def sc_hook24(img, t, lt):
    img.alpha_composite(bg_hospital("eve")); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    (v0,) = L("hook24")
    draw_char(img, "H", 300, 1030, t, "shock", 0.88, arms=(-150, 150) if t > 1.6 else (-20, 20))
    paste_c(img, blood_bag(), 820, 900, eob((t - 1.4) / 0.3) * 0.9, rot=6 + 3 * math.sin(t * 5))
    paste_c(img, glow_text("KHOON NAHI MILA…", "Anton-Regular.ttf", 110, WHITE, (200, 30, 45)), W / 2, 290, eob((t - 1.45) / 0.25), rot=-3)
    ot = word_t(v0, "operation", v0["start"] + 2.2)
    if t > ot - 0.1:
        stamp(img, "OPERATION NAHI!", W / 2, 470, t - ot + 0.1, RED, 4, 100)
        clock(img, 860, 1230, 2.0)

def sc_bank24(img, t, lt):
    img.alpha_composite(bg_hospital("day")); bank_sign(img)
    v1, v2, b = L("bank24")
    run = t < v2["start"]
    hx = lerp(-150, 480, eo((t - v1["start"]) / 1.2)) if run else 520
    if run: speedlines(img, t, 8, 600, 1300)
    draw_char(img, "H", hx, 1040 - (abs(math.sin(t * 14)) * 20 if run else 0), t, "det" if run else ("shock" if t > b["start"] else "n"), 0.85,
              arms=(-60, 60) if run else ((-150, 150) if t > b["start"] else (-20, 20)))
    if run:
        paste_c(img, glow_text("BLOOD BANK!", "Anton-Regular.ttf", 130, WHITE, (200, 30, 45)), W / 2, 260, eob((t - v1["start"]) / 0.25), rot=-3)
        paste_c(img, emoji("🏃", 90), 160, 560, eob((t - v1["start"] - 0.3) / 0.3))
    elif t < b["start"]:
        k = t - v2["start"]
        paste_c(img, bubble([("O-NEGATIVE?", INK), ("STOCK KHATAM!", RED)], 48, tail="right"), 700, 640, eob((k - 0.4) / 0.25))
        paste_c(img, pill("JAWAB:", 50, YEL), W / 2, 260, eob(k / 0.3), rot=-3)
    else:
        k = t - b["start"]
        stamp(img, "KHATAM!", W / 2, 330, k, RED, -8, 150)
        paste_c(img, emoji("😨", 110), 300, 640, eob((k - 0.1) / 0.25))

def sc_test24(img, t, lt):
    img.alpha_composite(bg_hospital("day"))
    v1, vl, v3, va = L("test24")
    ammi = t > va["start"] - 0.2
    if ammi:
        img.alpha_composite(Image.new("RGBA", (W, H), (150, 20, 40, 50)))
        draw_char(img, "A", 780, 1000, t, "sad", 0.85, arms=(-20, -100))
        tears(img, 780, 940, t - va["start"])
        draw_char(img, "H", 260, 1030, t, "shock", 0.85, arms=(-20, 20))
        k = t - va["start"]
        paste_c(img, bubble([("SIRF EK GHANTA", RED), ("BACHA HAI!", INK)], 50, tail="right"), 600, 480, eob(k / 0.25))
        clock(img, 200, 640, 1.0 - min(0.4, k * 0.1))
        paste_c(img, pill("1 GHANTA BAAKI", 54, RED, WHITE), W / 2, 260, eob((k - 0.2) / 0.3), rot=-3)
        return
    draw_char(img, "H", 300, 1030, t, "shock" if t > v1["start"] + 1.6 else "n", 0.85, arms=(-20, 20) if t < vl["start"] else (-20, 20))
    if t > vl["start"] - 0.2:
        bx = lerp(1300, 780, eo((t - vl["start"] + 0.2) / 0.5))
        draw_char(img, "L", bx, 1030, t, "happy" if t < v3["start"] + 1.4 else "sad", 0.85, arms=(-130, -60) if t < v3["start"] else (-20, 20))
    if t < vl["start"]:
        k = t - v1["start"]
        paste_c(img, pill("TEST…", 54, WHITE, INK), W / 2, 250, eob(k / 0.3), rot=-3)
        bt = word_t(v1, "b-positive", v1["start"] + 1.6)
        if t > bt - 0.1:
            paste_c(img, group_card("B+", None), 300, 560, eob((t - bt + 0.1) / 0.25))
            paste_c(img, pill("CHAHIYE: O-", 54, RED, WHITE), 760, 560, eob((t - bt) / 0.3), rot=4)
            if t > bt + 0.5: paste_c(img, emoji("❌", 90), 420, 470, eob((t - bt - 0.5) / 0.25))
    elif t < v3["start"]:
        k = t - vl["start"]
        paste_c(img, bubble([("MERA LO!", (255, 130, 40)), ("MERA TEST KARO!", INK)], 48, tail="right"), 620, 520, eob(k / 0.25))
        paste_c(img, emoji("💪", 90), 960, 760, eob((k - 0.3) / 0.3), rot=-10)
    else:
        k = t - v3["start"]
        paste_c(img, group_card("A+", None), 780, 520, eob(k / 0.25))
        mt = word_t(v3, "match", v3["start"] + 1.6)
        if t > mt - 0.1: stamp(img, "MATCH NAHI!", W / 2, 280, t - mt + 0.1, RED, -6, 110)

def sc_scheme24(img, t, lt):
    img.alpha_composite(bg_bazaar())
    vl, v2, vl2, b = L("scheme24")
    waiting_people(img, t, 6, 120, 1000, 1150, 0.62, seed=24)
    drive = t > v2["start"] - 0.2
    rx = lerp(1400, 560, eo((t - v2["start"] + 0.2) / 1.0)) if drive else 1500
    if drive: paste_c(img, rickshaw_img(), rx, 1300, 1.0)
    if not drive:
        draw_char(img, "L", 640, 1050, t, "happy", 0.85, arms=(-140, 20), hold=hold_mega)
        draw_char(img, "H", 260, 1060, t, "shock", 0.82, arms=(-20, 20))
        k = t - vl["start"]
        paste_c(img, glow_text("SCHEME 8.0!", "Anton-Regular.ttf", 140, YEL, (255, 130, 40)), W / 2, 280, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, pill("LOUD SPEAKER!", 54, WHITE, INK), W / 2, 440, eob((k - 0.4) / 0.3), rot=3)
        return
    # Bilal hanging off the rickshaw's side with the megaphone
    draw_char(img, "L", rx + 300, 1030 - abs(math.sin(t * 9)) * 10, t, "det", 0.74, arms=(-140, 20), hold=hold_mega)
    if t < vl2["start"]:
        k = t - v2["start"]
        paste_c(img, pill("POORA BAZAAR", 54, YEL), W / 2, 260, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("📢", 90), 900, 420, eob((k - 0.5) / 0.3) * (1 + 0.08 * math.sin(t * 12)))
    elif t < b["start"]:
        k = t - vl2["start"]
        paste_c(img, glow_text("O-NEGATIVE CHAHIYE!", "Anton-Regular.ttf", 100, WHITE, (200, 30, 45)), W / 2, 300, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 16)), rot=-3)
        paste_c(img, glow_text("KOI HAI?", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 460, eob((k - 1.0) / 0.25), rot=3)
    else:
        k = t - b["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (10, 10, 30, 90)))
        paste_c(img, pill("SANNATA…", 70, WHITE, INK), W / 2, 380, eob(k / 0.2), rot=-4)
        paste_c(img, emoji("🦗", 90), 820, 560, eob((k - 0.1) / 0.2))

def sc_jadu24(img, t, lt):
    img.alpha_composite(bg_bazaar())
    v1, v2, v3 = L("jadu24")
    waiting_people(img, t, 6, 120, 1000, 1150, 0.62, seed=24)
    up = t > word_t(v1, "haath", v1["start"] + 1.3) - 0.1
    jx = 720; jy = 1000 - (60 * eo((t - v1["start"] - 0.8) / 0.4) if up else 0)
    draw_char(img, "J", jx, jy, t, "happy", 0.72, arms=(-20, 150) if up else (-20, 20), hold=hold_donor if t > v3["start"] + 0.6 else None)
    tophat(img, jx, jy, 0.72, t)
    draw_char(img, "H", 230, 1060, t, "shock" if t > v2["start"] else "sad", 0.82, arms=(-20, 20) if t < v2["start"] else (-150, 150))
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("PHIR…", 56, WHITE, INK), W / 2, 260, eob(k / 0.3), rot=-3)
        if up: paste_c(img, glow_text("EK HAATH!", "Anton-Regular.ttf", 130, YEL, (110, 50, 170)), W / 2, 420, eob((t - v1["start"] - 0.8) / 0.25), rot=3); paste_c(img, emoji("✋", 90), 960, 560, eob((k - 1.0) / 0.3))
    elif t < v3["start"]:
        k = t - v2["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(180 * max(0, 1 - k / 0.25)))))
        paste_c(img, glow_text("WAHI JADUGAR!", "Anton-Regular.ttf", 130, YEL, (110, 50, 170)), W / 2, 300, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, pill("DABBE WALA (DAY 19)", 46, (110, 50, 170), WHITE), W / 2, 460, eob((k - 0.6) / 0.3), rot=3)
        paste_c(img, emoji("🎩", 90), 200, 620, eob((k - 0.3) / 0.3))
    else:
        k = t - v3["start"]
        paste_c(img, pill("USKA CARD…", 56, WHITE, INK), W / 2, 250, eob(k / 0.3), rot=-3)
        ct = word_t(v3, "o-negative", v3["start"] + 1.2)
        if t > ct - 0.1:
            paste_c(img, glow_text("O-NEGATIVE!", "Anton-Regular.ttf", 150, WHITE, (40, 190, 110)), W / 2, 420, eob((t - ct + 0.1) / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=3)
            for j in range(5):
                a = t * 2 + j * 1.26; paste_c(img, emoji("✨", 50), 900 + math.cos(a) * 160, 880 + math.sin(a) * 90, 1.0)

def sc_give24(img, t, lt):
    img.alpha_composite(bg_hospital("day"))
    v1, v2 = L("give24")
    d = ImageDraw.Draw(img)
    # donor chair + drip stand with the filling bag
    d.rounded_rectangle([600, 1130, 980, 1200], radius=20, fill=(60, 120, 170), outline=INK, width=6)
    d.line([(540, 560), (540, 1300)], fill=(120, 120, 130), width=10); d.line([(500, 560), (600, 560)], fill=(120, 120, 130), width=10)
    paste_c(img, blood_bag(), 540, 700, 0.6 * (1 + 0.04 * math.sin(t * 4)))
    d.line([(540, 810), (640, 1000), (700, 1040)], fill=(200, 30, 45), width=7)
    draw_char(img, "J", 800, 960, t, "happy", 0.78, arms=(-90, 20))
    tophat(img, 800, 960, 0.78, t)
    draw_char(img, "H", 230, 1040, t, "happy" if t > v1["start"] + 0.8 else "n", 0.85, arms=(-20, 20) if t < v2["start"] else (-150, 150))
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, glow_text("ASLI CHEEZ!", "Anton-Regular.ttf", 140, YEL, (110, 50, 170)), W / 2, 280, eob((k - 0.8) / 0.25), rot=-3)
        paste_c(img, pill("IS BAAR DHOKA NAHI!", 50, WHITE, (110, 50, 170)), W / 2, 440, eob((k - 1.3) / 0.3), rot=3)
        paste_c(img, emoji("😂", 90), 230, 640, eob((k - 1.5) / 0.3))
    else:
        k = t - v2["start"]
        stamp(img, "OPERATION KAMYAB!", W / 2, 290, k, GRN, -5, 96)
        at = word_t(v2, "aaj", v2["start"] + 1.3)
        if t > at - 0.1: paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 100, YEL, (255, 120, 40)), W / 2, 460, eob((t - at + 0.1) / 0.25), rot=3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "❤️"][j % 2], 56), 120 + j * 120, 200 + q * 900, 0.9, rot=q * 200)

def sc_cliff24(img, t, lt):
    img.alpha_composite(bg_hospital("eve"))
    v1, v2, ol = L("cliff24")
    red = t > v2["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 260, 1040, t, "happy" if t < v1["start"] + 1.0 else "shock", 0.85, arms=(-20, 110) if not red else (-150, 150))
    rows = [("3 DIN SE GHAYAB?", INK), ("NAUKRI KHATAM.", RED), ("BIKE WAPAS KARO.", INK)]
    pt = v1["start"] + 0.9
    if t > pt: paste_c(img, phone_card("MANAGER", rows, pt + 0.3, t), 680, 700, eob((t - pt) / 0.3) * 1.05, rot=3)
    if not red:
        paste_c(img, pill("PHIR…", 56, WHITE, INK), W / 2, 260, eob((t - v1["start"]) / 0.3), rot=-3)
    else:
        nt = word_t(v2, "naukri", v2["start"] + 1.6)
        if t > nt - 0.1: stamp(img, "NAUKRI KHATAM?!", W / 2, 300, t - nt + 0.1, RED, -6, 110)

# ======================= DAY 25: Pachaas Biryani (fired: manager won't listen; Ghafoor takes the bike back; urgent wedding order of 50 biryani,
# no rider free; Bilal's Scheme 9.0 = his cousin's rickshaw; speed breaker, a box flies, Bilal catches it; on time at 8 PM: naukri wapas + Rs 500 inaam;
# cliffhanger: professor - kal quiz, fail = scholarship khatam; Bilal sold Hamid's books to the raddi wala)
from PIL import ImageOps
@lru_cache(None)
def biryani_box(n=1):
    """A stack of n takeaway biryani boxes (white box, orange band, red label)."""
    bw, bh = 200, 92
    im = Image.new("RGBA", (bw + 20, bh * n + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k in range(n):
        y = im.height - 10 - (k + 1) * bh; x = 10 + (6 if k % 2 else 0) - 3
        d.rounded_rectangle([x, y, x + bw - 6, y + bh - 4], radius=10, fill=(252, 250, 242), outline=INK, width=5)
        d.rectangle([x + 4, y + 30, x + bw - 10, y + 58], fill=(250, 150, 40))
        d.text((x + (bw - 6) / 2, y + 44), "BIRYANI", font=fnt("Anton-Regular.ttf", 30), fill=(150, 20, 30), anchor="mm")
    return im
def hold_biryani(img, x, y, sc): paste_c(img, biryani_box(1), x + 20 * sc, y - 330 * sc, sc * 0.9, rot=-6)
def hold_biryani_low(img, x, y, sc): paste_c(img, biryani_box(1), x + 170 * sc, y + 190 * sc, sc * 0.85, rot=-4)
@lru_cache(None)
def rickshaw_r(): return ImageOps.mirror(rickshaw_img())
def speed_breaker(img, x, y, w=300):
    d = ImageDraw.Draw(img)
    d.chord([x - w / 2, y - 60, x + w / 2, y + 60], 180, 360, fill=(250, 200, 40), outline=INK, width=6)
    for k in range(5):
        xx = x - w / 2 + 30 + k * (w - 60) / 4
        d.polygon([(xx - 14, y - 4), (xx + 6, y - 4), (xx + 22, y - 40), (xx + 2, y - 40)], fill=INK)
@lru_cache(None)
def bg_shaadi():
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im)
    for y in range(0, 1200 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc((14, 12, 40), (60, 30, 80), y / (1200 * s)))
    P = lambda *xy: [v * s for v in xy]
    d.rectangle(P(60, 380, 1020, 1180), fill=(245, 225, 200), outline=INK, width=8 * s)
    d.rectangle(P(60, 380, 1020, 520), fill=(150, 30, 60), outline=INK, width=8 * s)
    d.text((540 * s, 450 * s), "SHAADI HALL", font=fnt("Anton-Regular.ttf", 100 * s), fill=(255, 220, 110), anchor="mm")
    d.arc(P(330, 640, 750, 1360), 180, 360, fill=INK, width=10 * s)   # arched entrance
    d.rectangle(P(330, 1000, 750, 1180), fill=(255, 220, 140)); d.chord(P(334, 644, 746, 1356), 180, 360, fill=(255, 220, 140))
    for k in range(10):   # genda garlands
        x = 90 + k * 95
        for j in range(5): d.ellipse(P(x - 12, 540 + j * 26, x + 12, 564 + j * 26), fill=(255, 150, 30) if j % 2 else (250, 200, 40), outline=INK, width=2 * s)
    for row, y0 in enumerate((380, 640)):   # string lights
        for k in range(24):
            x = 60 + k * 40; yy = y0 + 18 * math.sin(k / 23 * math.pi)
            d.ellipse(P(x - 9, yy - 9, x + 9, yy + 9), fill=[(255, 90, 90), (255, 220, 90), (120, 220, 255), (140, 255, 140)][(k + row) % 4])
    d.rectangle(P(0, 1180, W, H), fill=(80, 70, 80)); d.rectangle(P(0, 1170, W, 1190), fill=(170, 160, 160))
    return ssf(im)
def twinkle(img, t):
    d = ImageDraw.Draw(img)
    for k in range(24):
        if (int(t * 6) + k) % 3 == 0:
            x = 60 + k * 40; yy = 380 + 18 * math.sin(k / 23 * math.pi); d.ellipse([x - 16, yy - 16, x + 16, yy + 16], outline=(255, 255, 200), width=4)

def sc_hook25(img, t, lt):
    img.alpha_composite(bg_office()); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    (v0,) = L("hook25")
    draw_char(img, "M", 820, 1000, t, "det", 0.82, arms=(-20, -150))
    draw_char(img, "H", 280, 1030, t, "shock", 0.86, arms=(-150, 150) if t > 1.6 else (-20, 20))
    kt = word_t(v0, "khatam", v0["start"] + 0.6)
    if t > 1.45: stamp(img, "NAUKRI KHATAM!", W / 2, 300, t - max(1.45, kt), RED, -6, 104)
    bt = word_t(v0, "bike", v0["start"] + 1.6)
    if t > bt - 0.1:
        k = t - bt + 0.1
        paste_c(img, bike_img(True), 600, 1330, 0.5 * eob(k / 0.3), rot=-6)
        paste_c(img, pill("BIKE BHI?!", 60, YEL), W / 2, 480, eob(k / 0.25), rot=3)
        if k > 0.4: paste_c(img, emoji("❌", 110), 640, 1290, eob((k - 0.4) / 0.25))

def sc_office25(img, t, lt):
    img.alpha_composite(bg_office())
    v1, v2, b = L("office25")
    out = t > b["start"]
    hx = 300 if not out else lerp(300, -60, eo((t - b["start"]) / 0.35))
    draw_char(img, "M", 800, 1000, t, "det", 0.85, arms=(-20, -150) if t > v2["start"] else (-20, 20), hold=None if t > v2["start"] else clipboard)
    draw_char(img, "H", hx, 1030, t, "sad" if t > v2["start"] else "det", 0.86, arms=(-20, 110) if t < v2["start"] else (-20, 20))
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("3 DIN GHAYAB…", 54, WHITE, INK), W / 2, 250, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("🏥", 100), 560, 600, eob((k - 0.6) / 0.3))
    elif not out:
        k = t - v2["start"]
        paste_c(img, bubble([("RULE IS RULE!", INK), ("BAHAR!", RED)], 54, tail="right"), 720, 560, eob(k / 0.25))
        paste_c(img, emoji("🙉", 100), 230, 640, eob((k - 0.5) / 0.3))
    else:
        k = t - b["start"]
        stamp(img, "DHADAM!", W / 2, 330, k, RED, -8, 140)
        paste_c(img, emoji("💥", 120), 120, 1060, eob(k / 0.2))

def sc_ghafoor25(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    vg, v2 = L("ghafoor25")
    paste_c(img, bike_img(True), 640, 1300, 0.55)
    draw_char(img, "G", 820, 990, t, "det", 0.9, arms=(-20, -150) if t < v2["start"] else (-20, -100))
    draw_char(img, "H", 260, 1030, t, "shock" if t < v2["start"] else "sad", 0.86, arms=(-20, 20) if t < v2["start"] else (-20, 90))
    if t < v2["start"]:
        k = t - vg["start"]
        paste_c(img, bubble([("NAUKRI GAYI?", INK), ("BIKE WAPAS!", RED)], 52, tail="right"), 640, 520, eob(k / 0.25))
        paste_c(img, emoji("😠", 90), 960, 760, eob((k - 0.4) / 0.3))
    else:
        k = t - v2["start"]
        paste_c(img, emoji("🔑", 100), lerp(360, 760, eo(k / 0.6)), 900 - 160 * math.sin(min(1, k / 0.6) * math.pi), 1.0, rot=k * 300)
        paste_c(img, pill("CHAABI BHI GAYI", 54, RED, WHITE), W / 2, 260, eob(k / 0.3), rot=-3)
        pt = word_t(v2, "paidal", v2["start"] + 1.4)
        if t > pt - 0.1: paste_c(img, glow_text("AB PAIDAL!", "Anton-Regular.ttf", 130, WHITE, (90, 160, 255)), W / 2, 430, eob((t - pt + 0.1) / 0.25), rot=3); paste_c(img, emoji("🚶", 100), 160, 640, eob((t - pt) / 0.3))

def sc_turn25(img, t, lt):
    img.alpha_composite(bg_office())
    v1, v2, v3 = L("turn25")
    mx = lerp(1300, 790, eo((t - v1["start"]) / 0.6))
    draw_char(img, "M", mx, 1000, t, "shock", 0.85, arms=(-20, 150) if t > v2["start"] else (-60, 60), hold=hold_phone if t > v2["start"] - 0.2 else None)
    draw_char(img, "H", 260, 1030, t, "sad" if t < v2["start"] else ("shock" if t < v3["start"] else "det"), 0.86, arms=(-20, 20) if t < v3["start"] else (-150, 20))
    if t < v2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("TABHI…", 60, YEL), W / 2, 250, eob(k / 0.3), rot=-3)
        speedlines(img, t, 6, 800, 1300)
    elif t < v3["start"]:
        k = t - v2["start"]
        rows = [("SHAADI HALL", INK), ("50 BIRYANI", (230, 100, 20)), ("8 BAJE TAK!", RED)]
        paste_c(img, phone_card("URGENT ORDER", rows, v2["start"] + 0.2, t, RED, 600), 560, 640, eob(k / 0.3) * 0.95, rot=-3)
        pt = word_t(v2, "pachaas", v2["start"] + 1.0)
        if t > pt - 0.1: paste_c(img, glow_text("50 BIRYANI!", "Anton-Regular.ttf", 130, YEL, (230, 100, 20)), W / 2, 240, eob((t - pt + 0.1) / 0.25), rot=-3)
        if k > 1.6: paste_c(img, pill("KOI RIDER NAHI!", 50, RED, WHITE), 760, 1000, eob((k - 1.6) / 0.25), rot=4)
    else:
        k = t - v3["start"]
        paste_c(img, glow_text("MAIN LE JAUNGA!", "Anton-Regular.ttf", 120, WHITE, (40, 190, 110)), W / 2, 280, eob(k / 0.25), rot=-3)
        if k > 0.7: paste_c(img, bubble([("BIKE KAHAN HAI?", RED)], 48, tail="right"), 720, 560, eob((k - 0.7) / 0.25))

def sc_scheme25(img, t, lt):
    img.alpha_composite(bg_office())
    vl, v2 = L("scheme25")
    rx = lerp(1400, 600, eo((t - vl["start"] + 0.1) / 0.7))
    paste_c(img, rickshaw_img(), rx, 1290, 1.0)
    if t > v2["start"]:
        n = min(6, int((t - v2["start"]) / 0.35) + 1)
        paste_c(img, biryani_box(n), rx + 80, 1180 - n * 40, 0.8)
    draw_char(img, "L", rx + 330, 1010 - abs(math.sin(t * 9)) * 8, t, "happy", 0.74, arms=(-140, 20))
    draw_char(img, "H", 170, 1040, t, "shock" if t < v2["start"] else "det", 0.8, arms=(-20, 20) if t < v2["start"] else (-20, 110), hold=hold_biryani_low if t > v2["start"] else None)
    if t < v2["start"]:
        k = t - vl["start"]
        paste_c(img, glow_text("SCHEME 9.0!", "Anton-Regular.ttf", 140, YEL, (255, 130, 40)), W / 2, 260, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 12)), rot=-3)
        paste_c(img, pill("COUSIN KA RICKSHAW", 48, WHITE, INK), W / 2, 420, eob((k - 0.6) / 0.3), rot=3)
    else:
        k = t - v2["start"]
        cnt = min(50, int(k / 2.4 * 50) + 1)
        paste_c(img, pill(f"DABBE: {cnt}/50", 60, YEL), W / 2, 260, 1.0, rot=-3)
        paste_c(img, emoji("😅", 90), 860, 440, eob((k - 0.8) / 0.3))

def sc_ride25(img, t, lt):
    img.alpha_composite(bg_road("dawn"))
    v1, b, vl = L("ride25")
    st = word_t(v1, "speed", v1["start"] + 1.0)
    hop = t > st and t < b["end"]
    # speed breaker scrolls in from the right
    sbx = lerp(1300, 560, eo((t - st + 0.6) / 0.6)) if t > st - 0.6 else 1500
    if t > b["start"]: sbx = lerp(560, -300, eo((t - b["start"]) / 0.8))
    speed_breaker(img, sbx, 1400)
    speedlines(img, t, 8, 300, 1100)
    jy = -110 * math.sin(min(1, (t - st) / 0.55) * math.pi) if hop else 0
    rx, ry = 520, 1290 + jy
    rot = 5 * math.sin(min(1, max(0, (t - st) / 0.55)) * math.pi) if hop else math.sin(t * 20) * 1.2
    caught = t > vl["start"]
    # the box stack on the back seat (left side of the right-facing rickshaw)
    paste_c(img, rickshaw_r(), rx, ry, 1.0, rot=rot)
    draw_char(img, "H", rx + 10, ry - 250, t, "shock" if t > st else "det", 0.5, arms=(-150, 150) if t > st else (-60, 60))
    paste_c(img, biryani_box(5), rx - 130, ry - 160, 0.75, rot=rot)
    # Bilal hanging off the back
    blx = rx - 330
    if not caught:
        draw_char(img, "L", blx, ry - 260, t, "shock" if t > st else "happy", 0.62, arms=(-150, 20))
    else:
        k = t - vl["start"]
        draw_char(img, "L", blx, ry - 260, t, "happy", 0.62, arms=(-170, -150), hold=hold_biryani, laugh=True)
    if t > st and not caught:   # the flying box
        q = min(1.0, (t - st) / (vl["start"] - st))
        bx = lerp(rx - 130, blx + 10, q); by = lerp(ry - 260, ry - 540, q) - 380 * math.sin(q * math.pi)
        paste_c(img, biryani_box(1), bx, by, 0.75, rot=q * 540)
    if t < st:
        k = t - v1["start"]
        paste_c(img, pill("SHAAM 7:40", 54, YEL), W / 2, 240, eob(k / 0.3), rot=-3); clock(img, 900, 420, 7.67)
    elif t < b["start"]:
        k = t - st
        paste_c(img, glow_text("SPEED BREAKER!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.2), rot=-3)
    elif not caught:
        k = t - b["start"]
        stamp(img, "DHAMAK!", W / 2, 260, k, RED, -8, 130)
        paste_c(img, emoji("😱", 110), 900, 520, eob(k / 0.2))
    else:
        k = t - vl["start"]
        paste_c(img, glow_text("PAKAD LIYA!", "Anton-Regular.ttf", 130, WHITE, (40, 190, 110)), W / 2, 240, eob(k / 0.25), rot=-3)
        bt = word_t(vl, "boti", vl["start"] + 1.2)
        if t > bt - 0.1:
            paste_c(img, pill("BOTI BACH GAYI!", 52, YEL), W / 2, 400, eob((t - bt + 0.1) / 0.25), rot=3)
            paste_c(img, emoji("🍗", 90), 900, 400, eob((t - bt) / 0.25))

def sc_hall25(img, t, lt):
    img.alpha_composite(bg_shaadi()); twinkle(img, t)
    v1, v2, v3 = L("hall25")
    paste_c(img, rickshaw_img(), 860, 1330, 0.75)
    paid = t > v2["start"] + 1.0
    draw_char(img, "H", 300, 1040, t, "happy", 0.85, arms=(-20, 110) if t < v2["start"] else ((-20, 90) if t < v3["start"] else (-150, 150)),
              hold=hold_biryani_low if t < v2["start"] else (hold_notes500 if paid and t < v3["start"] else None))
    draw_char(img, "L", 680, 1050, t, "happy", 0.78, arms=(-150, 150) if t > v3["start"] else (-20, 20), laugh=t > v3["start"])
    if t < v2["start"]:
        k = t - v1["start"]
        clock(img, 880, 640, 8.0)
        paste_c(img, glow_text("THEEK 8 BAJE!", "Anton-Regular.ttf", 130, YEL, (150, 30, 60)), W / 2, 260, eob((k - 0.6) / 0.25), rot=-3)
        if k > 1.2: stamp(img, "DELIVERED!", 420, 640, k - 1.2, GRN, -6, 90)
    elif t < v3["start"]:
        k = t - v2["start"]
        rows = [("NAUKRI WAPAS.", GRN), ("LAST WARNING!", RED)]
        paste_c(img, phone_card("MANAGER", rows, v2["start"] + 0.2, t, (40, 90, 200), 560), 720, 600, eob(k / 0.3) * 0.9, rot=3)
        if paid: paste_c(img, pill("+ Rs 500 INAAM", 56, GRN, WHITE), W / 2, 260, eob((k - 1.0) / 0.3), rot=-3)
    else:
        k = t - v3["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 300, eob(k / 0.25), rot=-3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 700, 0.9, rot=q * 200)

def sc_cliff25(img, t, lt):
    img.alpha_composite(bg_rauf("night")); night_tint(img, 90)
    v1, v2, vl, ol = L("cliff25")
    red = t > v2["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 260, 1040, t, "n" if t < v1["start"] + 0.9 else "shock", 0.85, arms=(-20, 110) if t < vl["start"] else (-150, 150), hold=hold_phone if t < vl["start"] else None)
    pt = v1["start"] + 0.7
    if t < vl["start"]:
        rows = [("3 CLASS MISS.", INK), ("KAL 8 BAJE QUIZ!", RED), ("FAIL = SCHOLARSHIP", INK), ("KHATAM.", RED)]
        if t > pt: paste_c(img, phone_card("PROFESSOR", rows, pt + 0.3, t, (40, 60, 110), 640), 680, 680, eob((t - pt) / 0.3) * 0.95, rot=3)
        if not red: paste_c(img, pill("RAAT 11 BAJE…", 54, WHITE, INK), W / 2, 250, eob((t - v1["start"]) / 0.3), rot=-3)
        else:
            qt = word_t(v2, "quiz", v2["start"] + 0.5)
            if t > qt - 0.1: stamp(img, "KAL QUIZ!", W / 2, 260, t - qt + 0.1, RED, -6, 120)
    else:
        k = t - vl["start"]
        lx = lerp(1300, 790, eo(k / 0.5))
        draw_char(img, "L", lx, 1030, t, "sad", 0.82, arms=(-20, 100), hold=lambda im, x, y, sc: paste_c(im, notes_img(200, 160), x + 150 * sc, y + 200 * sc, sc * 0.8, rot=-8))
        paste_c(img, pill("KITAABEIN?", 60, YEL), W / 2, 250, eob(k / 0.3), rot=-3)
        rt = word_t(vl, "raddi", vl["start"] + 1.3)
        if t > rt - 0.1:
            kk = t - rt + 0.1
            paste_c(img, glow_text("RADDI MEIN?!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 420, eob(kk / 0.25), rot=3)
            paste_c(img, emoji("📚", 110), 540, 650, eob(kk / 0.25)); paste_c(img, emoji("❌", 80), 600, 690, eob((kk - 0.2) / 0.25))

# ======================= Day 26: Pakode Wali Kitaab (books sold to the raddi wala -> pakora bags; quiz from a pakora bag; 9/10;
# cliffhanger: duty at 2 PM, but the bike is still with Ghafoor)
@lru_cache(None)
def paper_bag(k=0, oil=True):
    """A pakora paper bag (lifafa) made from a book page: printed lines, a chapter heading, an oil stain."""
    im = Image.new("RGBA", (170, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(10, 6), (160, 6), (150, 194), (20, 194)], fill=(240, 230, 200), outline=INK); d.line([(10, 6), (160, 6), (150, 194), (20, 194), (10, 6)], fill=INK, width=5)
    d.text((85, 34), f"CH {(k % 6) + 1}", font=fnt("Anton-Regular.ttf", 30), fill=(40, 70, 160), anchor="mm")
    for y in range(62, 180, 16): d.line([(30, y), (30 + 110 - (y * 5 + k * 17) % 40, y)], fill=(140, 140, 150), width=5)
    if oil: d.ellipse([70 + (k * 13) % 40, 110, 140 + (k * 13) % 40 - 20, 170], fill=(220, 170, 60, 120))
    return im
@lru_cache(None)
def pakora_img():
    im = Image.new("RGBA", (70, 54), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([3, 3, 67, 51], fill=(205, 125, 40), outline=INK, width=4)
    for (x, y) in ((20, 18), (42, 14), (34, 32), (52, 30)): d.ellipse([x - 5, y - 4, x + 5, y + 4], fill=(150, 80, 20))
    return im
def hold_bag(img, x, y, sc): paste_c(img, paper_bag(4), x + 150 * sc, y + 180 * sc, sc * 0.8, rot=-8)
def hold_pakora(img, x, y, sc): paste_c(img, pakora_img(), x + 150 * sc, y + 160 * sc, sc * 1.1)
def kadhai_cart(img, x, y, t):
    """Pakora thela: wooden cart, black kadhai with bubbling oil, a pile of pakoras, steam."""
    d = ImageDraw.Draw(img)
    d.rectangle([x - 300, y, x + 300, y + 120], fill=(170, 110, 60), outline=INK, width=7)
    for wx in (x - 210, x + 210):
        d.ellipse([wx - 60, y + 100, wx + 60, y + 220], fill=(70, 60, 60), outline=INK, width=6); d.ellipse([wx - 16, y + 144, wx + 16, y + 176], fill=(160, 160, 160))
    d.chord([x - 230, y - 120, x + 30, y + 60], 0, 180, fill=(40, 36, 44), outline=INK, width=6)
    d.ellipse([x - 220, y - 40, x + 20, y + 0], fill=(230, 170, 50), outline=INK, width=4)
    for k in range(5):
        bx = x - 190 + k * 45 + 8 * math.sin(t * 7 + k); d.ellipse([bx - 9, y - 30, bx + 9, y - 14], fill=(255, 220, 120))
    for k in range(9): paste_c(img, pakora_img(), x + 100 + (k % 4) * 40 + (k // 4) * 18, y - 20 - (k // 4) * 30, 0.8)
    steam(img, x - 160, y - 50, t, 2, 0.5)
    d.rectangle([x - 290, y + 20, x + 290, y + 60], fill=(250, 200, 40), outline=INK, width=4)
    d.text((x, y + 40), "GARMA GARAM PAKODE", font=fnt("Anton-Regular.ttf", 34), fill=(150, 20, 30), anchor="mm")
def shutter_shop(img, x, y, t, lit=0.0):
    """Closed raddi shop: rolled-down shutter, sign, upstairs window (lights up when lit > 0)."""
    d = ImageDraw.Draw(img)
    d.rectangle([x - 320, y - 760, x + 320, y], fill=(150, 120, 100), outline=INK, width=8)
    d.rectangle([x - 300, y - 540, x + 300, y - 440], fill=(60, 90, 60), outline=INK, width=6)
    d.text((x, y - 490), "RADDI • KABAAD", font=fnt("Anton-Regular.ttf", 64), fill=YEL, anchor="mm")
    d.rectangle([x - 280, y - 420, x + 280, y], fill=(150, 155, 165), outline=INK, width=6)
    for k in range(14): d.line([(x - 280, y - 400 + k * 29), (x + 280, y - 400 + k * 29)], fill=(110, 115, 125), width=5)
    d.rectangle([x - 40, y - 30, x + 40, y - 10], fill=(80, 80, 90), outline=INK, width=4)   # lock
    win = mixc((40, 40, 70), (255, 220, 120), lit)
    d.rectangle([x - 110, y - 720, x + 110, y - 570], fill=win, outline=INK, width=7); d.line([(x, y - 720), (x, y - 570)], fill=INK, width=5)

def sc_hook26(img, t, lt):
    img.alpha_composite(bg_rauf("night")); night_tint(img, 70)
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    (v0,) = L("hook26")
    draw_char(img, "H", 300, 1030, t, "shock", 0.88, arms=(-150, 150) if t > 1.5 else (-20, 20))
    for j in range(6):   # pages flying away
        q = ((t * 0.5) + j / 6) % 1
        paste_c(img, raddi_img(j), 620 + j * 70 + q * 200, 1250 - q * 900, 0.8, rot=q * 300 + j * 40)
    qt = word_t(v0, "quiz", v0["start"] + 1.9)
    if t > qt - 0.1:
        k = t - qt + 0.1
        paste_c(img, pill("KAL QUIZ!", 64, RED, WHITE), 760, 1180, eob(k / 0.25), rot=4)
        clock(img, 820, 1380, 8.0)

def sc_raddi26(img, t, lt):
    img.alpha_composite(bg_bazaar()); night_tint(img, 175)
    v1, vl, b, v2 = L("raddi26")
    lit = eo((t - b["start"]) / 0.2) if t > b["start"] else 0.0
    shutter_shop(img, 600, 1180, t, lit)
    knock = vl["start"] < t < v2["start"]
    draw_char(img, "H", 230, 1040, t, "shock" if t < v2["start"] else "sad", 0.8, arms=(-20, -100) if knock and int(t * 6) % 2 else (-20, 20))
    draw_char(img, "L", 860, 1050, t, "shock", 0.76, arms=(-140, 20) if t > vl["start"] else (-20, 20))
    if t < vl["start"]:
        k = t - v1["start"]
        paste_c(img, pill("RAAT 11:20", 54, WHITE, INK), W / 2, 250, eob(k / 0.3), rot=-3)
        if k > 1.2: stamp(img, "BAND!", W / 2, 420, k - 1.2, RED, -8, 140)
    elif t < b["start"]:
        k = t - vl["start"]
        paste_c(img, glow_text("THAK! THAK!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 280, eob(k / 0.2) * (1 + 0.05 * math.sin(t * 20)), rot=-4)
        paste_c(img, emoji("✊", 90), 420, 1000 + 20 * math.sin(t * 30), 1.0)
    elif t < v2["start"]:
        k = t - b["start"]
        paste_c(img, emoji("💡", 110), 600, 300, eob(k / 0.2))
        paste_c(img, pill("KHIRKI KHULI!", 60, YEL), W / 2, 220, eob(k / 0.2), rot=-3)
    else:
        k = t - v2["start"]
        paste_c(img, emoji("👴", 110), 600, 535, 1.0)
        paste_c(img, bubble([("BIK GAYIN!", RED), ("PAKODE WALE KO!", INK)], 50, tail="left"), 720, 280, eob(k / 0.25))
        pt = word_t(v2, "pakode", v2["start"] + 1.0)
        if t > pt - 0.1: paste_c(img, emoji("🍤", 100), 160, 640, eob((t - pt + 0.1) / 0.25)); paste_c(img, glow_text("?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), 300, 600, eob((t - pt) / 0.25), rot=8)

def sc_pakora26(img, t, lt):
    img.alpha_composite(bg_bazaar()); night_tint(img, 160)
    v1, vl, v2 = L("pakora26")
    draw_char(img, "W", 560, 960, t, "happy", 0.8, arms=(-20, -120) if t < v2["start"] else (-20, 110), hold=hold_bag if t > v2["start"] else None)
    kadhai_cart(img, 560, 1160, t)
    draw_char(img, "H", 170, 1060, t, "shock" if t < v2["start"] else "det", 0.74, arms=(-20, 20) if t < v2["start"] else (-20, 110))
    draw_char(img, "L", 930, 1070, t, "happy", 0.7, arms=(-20, -140) if t < vl["start"] else (-150, 20), hold=hold_pakora if t > vl["start"] else None, laugh=vl["start"] < t < v2["start"])
    if t < vl["start"]:
        k = t - v1["start"]
        for j in range(5):
            paste_c(img, paper_bag(j), 160 + j * 190, 330 + (j % 2) * 30, 0.9 * eob((k - 0.3 - j * 0.15) / 0.25), rot=(j * 17) % 30 - 15)
        lt_ = word_t(v1, "lifafe", v1["start"] + 1.6)
        if t > lt_ - 0.1: paste_c(img, glow_text("KITAAB = LIFAFE!", "Anton-Regular.ttf", 110, WHITE, (230, 60, 70)), W / 2, 560, eob((t - lt_ + 0.1) / 0.25), rot=-3)
    elif t < v2["start"]:
        k = t - vl["start"]
        paste_c(img, bubble([("PAKODE BHI KHAO,", INK), ("PADHAI BHI KARO!", (230, 100, 20))], 46, tail="right"), 640, 360, eob(k / 0.25))
        paste_c(img, emoji("😂", 90), 960, 620, eob((k - 0.4) / 0.25))
    else:
        k = t - v2["start"]
        paste_c(img, glow_text("SAARE LIFAFE!", "Anton-Regular.ttf", 120, YEL, (230, 100, 20)), W / 2, 260, eob(k / 0.25), rot=-3)
        paste_c(img, pill("- Rs 100", 70, RED, WHITE), W / 2, 420, eob((k - 1.1) / 0.25), rot=3)
        for j in range(6):
            q = min(1, max(0, (k - 0.3 - j * 0.12) / 0.5))
            if q > 0: paste_c(img, paper_bag(j + 2), lerp(560, 200 + j * 25, q), lerp(900, 860 - j * 30, q) - 200 * math.sin(q * math.pi), 0.7, rot=q * 360)

def sc_night26(img, t, lt):
    img.alpha_composite(bg_rauf("night")); night_tint(img, 80)
    v1, v2, vl, vl2 = L("night26")
    d = ImageDraw.Draw(img)
    d.rectangle([120, 1240, 960, 1300], fill=(170, 115, 70), outline=INK, width=6)   # floor mat / table
    n = min(8, int((t - v1["start"]) / 0.35) + 1)
    for j in range(n): paste_c(img, raddi_img(j), 220 + (j % 4) * 120, 1180 + (j // 4) * 40, 0.7, rot=(j * 23) % 20 - 10)
    draw_char(img, "H", 300, 1030, t, "det" if t < v2["start"] else ("shock" if t < vl2["start"] else "happy"), 0.8,
              arms=(-20, 110) if t < v2["start"] else (-150, 150) if t < vl["start"] else (-20, 20), hold=hold_bag if t < v2["start"] else None)
    draw_char(img, "L", 790, 1040, t, "happy" if t > vl["start"] else "n", 0.78, arms=(-20, 20) if t < vl["start"] else (-150, 20), hold=hold_pakora if t > vl["start"] else None, laugh=t > vl["start"])
    if t < v2["start"]:
        k = t - v1["start"]
        clock(img, 900, 320, 2.0 + k * 0.6)
        paste_c(img, pill("RAAT BHAR…", 56, WHITE, INK), W / 2, 230, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("🧴", 80), 600, 1110, eob((k - 0.6) / 0.3)); paste_c(img, pill("TEL + TAPE", 44, YEL), 600, 980, eob((k - 0.8) / 0.3), rot=4)
    elif t < vl["start"]:
        k = t - v2["start"]
        paste_c(img, glow_text("CHAPTER 5?", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 260, eob(k / 0.25), rot=-3)
        if k > 1.0: stamp(img, "GHAYAB!", W / 2, 430, k - 1.0, RED, -6, 120)
    elif t < vl2["start"]:
        k = t - vl["start"]
        paste_c(img, paper_bag(4), 930, 760, eob(k / 0.25) * 0.9, rot=12)
        paste_c(img, pill("CH 5 = PAKODE KA LIFAFA", 46, YEL), W / 2, 260, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("🤦", 110), 170, 640, eob((k - 0.6) / 0.25))
    else:
        k = t - vl2["start"]
        paste_c(img, pill("BILAL SIR KI CLASS", 50, (255, 130, 40), WHITE), W / 2, 220, eob(k / 0.3), rot=-3)
        y0 = 360
        for j, (tx, col) in enumerate([("PAKODE KAM", INK), ("BHOOK ZYADA", (40, 90, 200)), ("DAAM DOUBLE!", RED)]):
            paste_c(img, pill(tx, 54, WHITE if j < 2 else YEL, col), W / 2 + (j - 1) * 30, y0 + j * 110, eob((k - 0.2 - j * 0.9) / 0.25), rot=(-3, 3, -2)[j])

def sc_quiz26(img, t, lt):
    img.alpha_composite(bg_class())
    v1, v2, b, v3 = L("quiz26")
    draw_char(img, "P", 820, 860, t, "det", 0.75, arms=(-20, -120) if t < v2["start"] else (-20, 20))
    front_desk(img, 1230)
    draw_char(img, "H", 330, 1000, t, "det" if t < v2["start"] else ("shock" if t < v3["start"] + 0.8 else "happy"), 0.88, arms=(-20, 20) if t < v3["start"] + 0.8 else (-20, -120))
    sheet = Image.new("RGBA", (420, 260), (0, 0, 0, 0)); sd = ImageDraw.Draw(sheet)
    sd.rectangle([0, 0, 419, 259], fill=(252, 250, 240), outline=INK, width=5)
    sd.text((210, 40), "QUIZ • ECONOMICS", font=fnt("Anton-Regular.ttf", 40), fill=INK, anchor="mm")
    sd.text((24, 100), "Q1. Demand barhe aur", font=fnt("Poppins-Black.ttf", 28), fill=INK); sd.text((24, 140), "supply kam ho toh?", font=fnt("Poppins-Black.ttf", 28), fill=INK)
    if t > v3["start"] + 1.0: sd.text((24, 190), "-> DAAM BARHTE HAIN", font=fnt("Poppins-Black.ttf", 30), fill=(40, 70, 200))
    if t > v2["start"]: paste_c(img, sheet, 560, 1200, 0.85, rot=-2)
    if t < v2["start"]:
        k = t - v1["start"]
        clock(img, 160, 400, 8.0)
        paste_c(img, pill("SUBAH 8:00", 56, YEL), W / 2, 230, eob(k / 0.3), rot=-3)
        if k > 1.2: stamp(img, "QUIZ!", W / 2, 400, k - 1.2, RED, -6, 140)
    elif t < v3["start"]:
        k = t - v2["start"]
        paste_c(img, glow_text("CHAPTER 5!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 260, eob(k / 0.25) * (1 + 0.03 * math.sin(t * 14)), rot=-3)
        if t > b["start"]: paste_c(img, emoji("😰", 120), 160, 620, eob((t - b["start"]) / 0.2)); paste_c(img, pill("WOHI GHAYAB WALA!", 50, RED, WHITE), W / 2, 430, eob((t - b["start"]) / 0.2), rot=3)
    else:
        k = t - v3["start"]
        # thought bubble: Bilal with a pakora
        call_inset(img, "L", 640, 520, t, "happy", ((255, 220, 160), (255, 190, 120)), "YAAD AAYA…", eob(k / 0.3), arms=(-150, 20), laugh=True, hold=hold_pakora)
        if k > 1.6: paste_c(img, pill("DAAM DOUBLE!", 60, YEL), W / 2, 220, eob((k - 1.6) / 0.25), rot=-3)

def sc_result26(img, t, lt):
    img.alpha_composite(bg_class())
    v1, v2 = L("result26")
    draw_char(img, "P", 760, 860, t, "happy", 0.75, arms=(-20, 110))
    front_desk(img, 1230)
    draw_char(img, "H", 330, 1000, t, "happy", 0.88, arms=(-150, 150) if t > v2["start"] else (-20, 110))
    k = t - v1["start"]
    sheet = Image.new("RGBA", (360, 240), (0, 0, 0, 0)); sd = ImageDraw.Draw(sheet)
    sd.rectangle([0, 0, 359, 239], fill=(252, 250, 240), outline=INK, width=5)
    sd.text((180, 50), "QUIZ", font=fnt("Anton-Regular.ttf", 46), fill=INK, anchor="mm")
    sd.text((180, 150), "9/10", font=fnt("Anton-Regular.ttf", 110), fill=RED, anchor="mm")
    paste_c(img, sheet, 520, 560, eob(k / 0.3) * 0.95, rot=-4)
    if k > 0.6: stamp(img, "SHABASH!", 830, 430, k - 0.6, GRN, 8, 80)
    if t < v2["start"]:
        paste_c(img, pill("SCHOLARSHIP BACH GAYI!", 52, GRN, WHITE), W / 2, 260, eob((k - 1.3) / 0.3), rot=-3)
    else:
        kk = t - v2["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 700, 0.9, rot=q * 200)

def sc_cliff26(img, t, lt):
    img.alpha_composite(bg_street("day"))
    v1, v2, ol = L("cliff26")
    red = t > v2["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 260, 1040, t, "happy" if t < v1["start"] + 1.0 else "shock", 0.85, arms=(-20, 110), hold=hold_phone)
    pt = v1["start"] + 0.8
    rows = [("AAJ 2 BAJE DUTY.", INK), ("LATE = NAUKRI", RED), ("KHATAM!", RED)]
    if t > pt: paste_c(img, phone_card("MANAGER", rows, pt + 0.3, t, (40, 90, 200), 600), 690, 620, eob((t - pt) / 0.3) * 0.92, rot=3)
    if not red: paste_c(img, pill("COLLEGE KE BAHAR…", 52, WHITE, INK), W / 2, 230, eob((t - v1["start"]) / 0.3), rot=-3)
    else:
        k = t - v2["start"]
        bt = word_t(v2, "bike", v2["start"] + 1.4)
        if t > bt - 0.1:
            kk = t - bt + 0.1
            paste_c(img, bike_img(True), 760, 1250, 0.5 * eob(kk / 0.3), rot=-4)
            paste_c(img, pill("BIKE: GHAFOOR KE PAAS", 50, RED, WHITE), W / 2, 230, eob(kk / 0.25), rot=-3)
            paste_c(img, emoji("🔒", 90), 900, 1120, eob((kk - 0.3) / 0.25))
        clock(img, 900, 1000, 13.0 + min(1.0, k * 0.4))


# ======================= Day 27: Petrol Chor (bike chaabi from Ghafoor - Rs 400 + Bilal "girwi" washing dishes; petrol runs out
# with Rs 0; Sadia (new: S) at Noor General Store gives a litre of generator petrol on udhaar; office at 1:59;
# cliffhanger: the first order is from that same shop - note: "petrol chor ko bhejo!")
@lru_cache(None)
def bg_store():
    im = bg_street("day").copy(); d = ImageDraw.Draw(im)
    d.rectangle([380, 420, 1060, 1180], fill=(235, 225, 205), outline=INK, width=8)
    for k in range(10):   # green/white awning
        d.polygon([(380 + k * 68, 560), (448 + k * 68, 560), (458 + k * 68, 650), (390 + k * 68, 650)], fill=(40, 150, 90) if k % 2 == 0 else (250, 248, 240), outline=INK)
    d.rectangle([390, 440, 1050, 550], fill=(40, 120, 80), outline=INK, width=6)
    d.text((720, 478), "NOOR GENERAL STORE", font=fnt("Anton-Regular.ttf", 58), fill=YEL, anchor="mm")
    d.text((720, 528), "DOODH • CHEENI • ATTA", font=fnt("Poppins-Black.ttf", 24), fill=WHITE, anchor="mm")
    cols = [(230, 60, 70), (60, 120, 220), (250, 200, 40), (40, 170, 110), (240, 140, 50)]
    for row in range(3):   # shelves with boxes and bottles
        y = 700 + row * 120
        d.rectangle([410, y + 80, 1040, y + 94], fill=(150, 100, 60), outline=INK, width=4)
        for k in range(11):
            x = 425 + k * 56; c = cols[(k + row * 2) % 5]
            if (k + row) % 3 == 0: d.rounded_rectangle([x, y + 18, x + 30, y + 80], radius=8, fill=c, outline=INK, width=3)
            else: d.rectangle([x, y + 30, x + 46, y + 80], fill=c, outline=INK, width=3)
    return im
def store_counter(img):
    d = ImageDraw.Draw(img)
    d.rectangle([430, 1040, 1060, 1110], fill=(170, 115, 70), outline=INK, width=7)
    d.rectangle([450, 1110, 1040, 1300], fill=(140, 95, 60), outline=INK, width=6)
    d.rectangle([500, 1140, 990, 1270], fill=(180, 210, 230), outline=INK, width=5)
    for k in range(5): paste_c(img, emoji(["🍬", "🍪", "🥚", "🍬", "🍪"][k], 60), 560 + k * 95, 1205, 1.0)
def lock_chain(img, x, y):
    d = ImageDraw.Draw(img)
    for k in range(9): d.ellipse([x - 200 + k * 46, y - 14 + (k % 2) * 6, x - 160 + k * 46, y + 14 + (k % 2) * 6], outline=(150, 150, 160), width=8)
    paste_c(img, emoji("🔒", 90), x, y + 30, 1.0)
def fuel_gauge(img, cx, cy, v):
    g = Image.new("RGBA", (260, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.rounded_rectangle([0, 0, 259, 199], radius=30, fill=WHITE, outline=INK, width=6)
    d.pieslice([10, 10, 250, 250], 180, 360, fill=(30, 30, 36), outline=INK, width=6)
    d.text((130, 170), "FUEL", font=fnt("Anton-Regular.ttf", 34), fill=INK, anchor="mm")
    d.text((40, 120), "E", font=fnt("Anton-Regular.ttf", 40), fill=RED, anchor="mm"); d.text((220, 120), "F", font=fnt("Anton-Regular.ttf", 40), fill=WHITE, anchor="mm")
    a = math.radians(180 + 180 * v); d.line([(130, 130), (130 + 95 * math.cos(a), 130 + 95 * math.sin(a))], fill=(255, 80, 60), width=9)
    d.ellipse([116, 116, 144, 144], fill=WHITE, outline=INK, width=3)
    paste_c(img, g, cx, cy, 1.0)
def dish_tub(img, x, y, t):
    d = ImageDraw.Draw(img)
    d.chord([x - 150, y - 90, x + 150, y + 90], 0, 180, fill=(80, 140, 200), outline=INK, width=7)
    for k in range(4): d.ellipse([x - 110 + k * 50, y - 30 - (k % 2) * 16, x - 40 + k * 50, y + 10 - (k % 2) * 16], fill=(245, 245, 240), outline=INK, width=4)
    for k in range(6):
        q = (t * 0.9 + k / 6) % 1
        d.ellipse([x - 120 + k * 45 - 14, y - 40 - q * 160 - 14, x - 120 + k * 45 + 14, y - 40 - q * 160 + 14], outline=(220, 240, 255), width=4)

def sc_hook27(img, t, lt):
    img.alpha_composite(bg_ghafoor("day")); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    (v0,) = L("hook27")
    paste_c(img, bike_img(True), 700, 1300, 0.55); lock_chain(img, 700, 1290)
    draw_char(img, "H", 280, 1030, t, "shock", 0.86, arms=(-150, 150) if t > 1.5 else (-20, 20))
    clock(img, 840, 380, 13.0 + max(0, t - 1.5) * 0.2)
    dt = word_t(v0, "duty", v0["start"] + 1.0)
    if t > max(1.45, dt - 0.1): paste_c(img, pill("2 BAJE DUTY!", 64, YEL), W / 2, 230, eob((t - max(1.45, dt - 0.1)) / 0.25), rot=-3)
    bt = word_t(v0, "bike", v0["start"] + 1.6)
    if t > max(1.5, bt - 0.1): stamp(img, "BIKE NAHI!", 680, 1050, t - max(1.5, bt - 0.1), RED, 6, 100)

def sc_ghafoor27(img, t, lt):
    img.alpha_composite(bg_ghafoor("day"))
    v2, vg, v4, vl, vg2, b = L("ghafoor27")
    got = t > b["start"]
    paste_c(img, bike_img(True), 640, 1310, 0.55)
    if not got: lock_chain(img, 640, 1300)
    gm = "det" if t < vg2["start"] else "happy"
    draw_char(img, "G", 840, 990, t, gm, 0.88, arms=(-20, -150) if vg["start"] < t < v4["start"] else ((-20, -110) if got and t < b["end"] else (-20, 20)), laugh=vg2["start"] < t < b["start"])
    hx = lerp(-120, 240, eo((t - v2["start"]) / 0.5))
    hm = "det" if t < vg["start"] else ("shock" if t < vl["start"] else ("happy" if t > vg2["start"] else "sad"))
    draw_char(img, "H", hx, 1030, t, hm, 0.84, arms=(-20, 110) if v4["start"] < t < vl["start"] else ((-150, 150) if got else (-20, 20)),
              hold=(lambda im, x, y, sc: paste_c(im, notes_img(400, 180), x + 140 * sc, y + 190 * sc, sc * 0.8, rot=-10)) if v4["start"] < t < vg2["start"] else None)
    if t > vl["start"]:
        lx = lerp(1300, 520, eo((t - vl["start"]) / 0.45))
        draw_char(img, "L", lx, 1060, t, "happy" if t < vg2["start"] + 0.6 else "sad", 0.72, arms=(-150, 20) if t < vg2["start"] else (-60, 60), laugh=vl["start"] < t < vg2["start"])
        if t > vg2["start"] + 0.6: dish_tub(img, lx, 1330, t); paste_c(img, pill("GIRWI", 40, (255, 130, 40), WHITE), lx, 1440, 1.0, rot=-4)
    if t < vg["start"]:
        k = t - v2["start"]
        paste_c(img, pill("1:05 PM", 54, WHITE, INK), W / 2, 240, eob(k / 0.3), rot=-3); dust(img, hx - 120, 1250, t)
    elif t < v4["start"]:
        k = t - vg["start"]
        paste_c(img, bubble([("PEHLE KIRAYA!", INK), ("Rs 1,000!", RED)], 54, tail="right"), 660, 520, eob(k / 0.25))
        paste_c(img, emoji("😠", 90), 980, 760, eob((k - 0.4) / 0.3))
    elif t < vl["start"]:
        k = t - v4["start"]
        paste_c(img, pill("JEB: Rs 400", 60, WHITE, GRN), W / 2, 240, eob(k / 0.25), rot=-3)
        paste_c(img, pill("600 KAM!", 60, RED, WHITE), W / 2, 380, eob((k - 0.8) / 0.25), rot=3)
    elif t < vg2["start"]:
        k = t - vl["start"]
        paste_c(img, pill("SCHEME 10.0", 50, (255, 130, 40), WHITE), W / 2, 220, eob(k / 0.3), rot=-3)
        paste_c(img, bubble([("BAAKI KE BADLE…", INK), ("MAIN GIRWI!", RED)], 50, tail="right"), 560, 450, eob((k - 0.2) / 0.25))
    elif not got:
        k = t - vg2["start"]
        paste_c(img, bubble([("THEEK HAI…", INK), ("CHAL BARTAN DHO!", (40, 90, 200))], 50, tail="right"), 640, 380, eob(k / 0.25))
        paste_c(img, emoji("😂", 90), 980, 700, eob((k - 0.3) / 0.25)); paste_c(img, emoji("🧽", 90), 300, 640, eob((k - 0.8) / 0.25), rot=-10)
    else:
        k = t - b["start"]
        q = min(1, k / 0.5)
        paste_c(img, emoji("🔑", 110), lerp(760, 360, eo(q)), 880 - 220 * math.sin(q * math.pi), 1.0, rot=k * 400)
        if k > 0.3: stamp(img, "CHAABI MILI!", W / 2, 300, k - 0.3, GRN, -6, 110)

def sc_road27(img, t, lt):
    img.alpha_composite(bg_road("day"))
    r1, r2 = L("road27")
    pt = word_t(r1, "petrol", r1["start"] + 1.2)
    if t < r2["start"]:
        k = t - r1["start"]
        x = lerp(1300, 560, eo(min(1, k / max(0.3, pt - r1["start"]))))
        moving = t < pt
        if moving: speedlines(img, t, 8)
        ride(img, x, 1300, t, "happy" if moving else "shock", 0.62, tilt=0 if moving else 2 * math.sin(t * 30) * max(0, 1 - (t - pt) / 0.4), box=True, dent=True, bounce=moving)
        if moving:
            dust(img, x - 200, 1380, t)
            paste_c(img, pill("1:30 PM", 54, WHITE, INK), W / 2, 240, eob(k / 0.3), rot=-3)
        else:
            kk = t - pt
            paste_c(img, emoji("💨", 90), x - 230, 1360, 1.0, alpha=max(0, 1 - kk))
            fuel_gauge(img, 260, 560, 0.0 + 0.05 * math.sin(t * 25) * max(0, 1 - kk))
            stamp(img, "PETROL KHATAM!", W / 2, 260, kk, RED, -6, 100)
            paste_c(img, emoji("⛽", 110), 780, 560, eob(kk / 0.25)); paste_c(img, emoji("❌", 80), 830, 610, eob((kk - 0.2) / 0.25))
    else:
        k = t - r2["start"]
        d = ImageDraw.Draw(img)   # sign board: PUMP 2 KM
        d.line([(880, 1180), (880, 760)], fill=INK, width=12)
        d.polygon([(720, 700), (1010, 700), (1060, 760), (1010, 820), (720, 820)], fill=(40, 120, 80), outline=INK)
        d.text((870, 760), "PUMP 2 KM", font=fnt("Anton-Regular.ttf", 54), fill=WHITE, anchor="mm")
        bx = 520 + 30 * math.sin(k * 1.5)
        draw_char(img, "H", bx - 300, 1040, t, "sad", 0.8, arms=(-20, 95))
        paste_c(img, bike_img(True, True), bx, 1320, 0.55)
        paste_c(img, emoji("☀️", 120), 150, 330, 1.0, rot=t * 20)
        for j in range(3): paste_c(img, emoji("💧", 44), bx - 160 + j * 90, 860 + ((t * 1.5 + j * 0.3) % 1) * 120, 1.0)
        paste_c(img, pill("2 KM DOOR…", 56, WHITE, INK), W / 2, 240, eob(k / 0.3), rot=-3)
        jt = word_t(r2, "jeb", r2["start"] + 1.6)
        if t > jt - 0.1: paste_c(img, pill("JEB: Rs 0", 64, RED, WHITE), W / 2, 390, eob((t - jt + 0.1) / 0.25), rot=3)

def sc_shop27(img, t, lt):
    img.alpha_composite(bg_store())
    s1, ss1, s2, ss2, b, s3 = L("shop27")
    pour = b["start"] - 0.1 < t < b["end"] + 0.2
    if t > s1["start"] + 0.4:
        sm = "happy"
        draw_char(img, "S", 760, 860, t, sm, 0.78, arms=(-20, 20) if t < ss2["start"] else ((-140, 20) if not pour else (-60, 20)),
                  hold=hold_bottle if ss2["start"] < t < b["end"] + 0.2 else None, laugh=ss2["start"] + 1.0 < t < b["start"] or (t > s3["start"] + 0.6))
    store_counter(img)
    bx = 330 if t > s1["start"] + 0.6 else lerp(-120, 330, eo((t - s1["start"]) / 0.6))
    paste_c(img, bike_img(True, True), bx - 220, 1350, 0.5)
    hm = "sad" if t < ss1["start"] else ("shock" if t < s2["start"] else ("det" if t < ss2["start"] else "happy"))
    draw_char(img, "H", bx, 1060, t, hm, 0.8, arms=(-20, 20) if t < s3["start"] else (-20, 110))
    if t < ss1["start"]:
        k = t - s1["start"]
        paste_c(img, pill("1:40 PM", 54, WHITE, INK), W / 2, 240, eob(k / 0.3), rot=-3); clock(img, 180, 420, 13.66)
        paste_c(img, emoji("🥵", 100), 330, 760, eob((k - 0.6) / 0.25))
    elif t < s2["start"]:
        k = t - ss1["start"]
        paste_c(img, bubble([("OHO!", (220, 70, 140)), ("PAANI PIYOGE?", INK)], 50, tail="right"), 640, 330, eob(k / 0.25))
        paste_c(img, emoji("🥛", 90), 560, 1010, eob((k - 0.2) / 0.25))
    elif t < ss2["start"]:
        k = t - s2["start"]
        paste_c(img, bubble([("PAANI NAHI…", INK), ("PETROL!", RED)], 54, tail="left"), 420, 330, eob(k / 0.25))
        paste_c(img, emoji("⛽", 100), 860, 330, eob((k - 0.6) / 0.25))
    elif t < b["start"]:
        k = t - ss2["start"]
        paste_c(img, bubble([("GENERATOR WALA HAI…", INK), ("1 LITRE, UDHAAR!", (40, 140, 90))], 44, tail="right"), 600, 300, eob(k / 0.25))
        ut = word_t(ss2, "udhaar", ss2["start"] + 1.6)
        if t > ut - 0.1: stamp(img, "UDHAAR!", 760, 520, t - ut + 0.1, GRN, 6, 90)
    elif t < s3["start"]:
        k = t - b["start"]
        paste_c(img, petrol_bottle(), bx - 150, 1150, 0.9, rot=-120)
        d = ImageDraw.Draw(img)
        for j in range(5):
            q = (k * 3 + j / 5) % 1; d.ellipse([bx - 200 - 8, 1210 + q * 70 - 10, bx - 200 + 8, 1210 + q * 70 + 10], fill=(240, 200, 60), outline=INK, width=2)
        paste_c(img, glow_text("GLUG GLUG!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(k / 0.2), rot=-4)
    else:
        k = t - s3["start"]
        st = word_t(s3, "sadia", s3["start"] + 1.4)
        paste_c(img, pill("NAAM?", 56, WHITE, INK), W / 2, 230, eob(k / 0.25), rot=-3)
        if t > st - 0.1:
            kk = t - st + 0.1
            paste_c(img, glow_text("SADIA", "Anton-Regular.ttf", 160, WHITE, (235, 100, 160)), W / 2, 400, eob(kk / 0.25), rot=-3)
            for j in range(5): paste_c(img, emoji("✨", 60), 300 + j * 120, 540 + 20 * math.sin(t * 5 + j), eob((kk - 0.1 * j) / 0.25))
            paste_c(img, emoji("💓", 80), bx + 110, 820 + 10 * math.sin(t * 14), eob((kk - 0.3) / 0.2) * (1 + 0.12 * math.sin(t * 14)))

def sc_office27(img, t, lt):
    img.alpha_composite(bg_office())
    o1, o2 = L("office27")
    draw_char(img, "M", 800, 1000, t, "det" if t < o1["start"] + 1.4 else "happy", 0.85, arms=(-20, -120) if t < o1["start"] + 1.4 else (-20, 110))
    hx = lerp(-150, 300, eo((t - o1["start"]) / 0.5))
    draw_char(img, "H", hx, 1030, t, "shock" if t < o2["start"] else "happy", 0.86, arms=(-20, 20) if t < o2["start"] else (-150, 150))
    clock(img, 540, 560, 13.98)
    if t < o2["start"]:
        k = t - o1["start"]
        paste_c(img, pill("1:59 PM!", 64, YEL), W / 2, 240, eob(k / 0.25), rot=-3)
        dust(img, hx - 120, 1250, t)
        if k > 1.4: stamp(img, "TIME PE!", W / 2, 820, k - 1.4, GRN, 6, 110)
    else:
        kk = t - o2["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 700, 0.9, rot=q * 200)

def sc_cliff27(img, t, lt):
    img.alpha_composite(bg_office())
    c1, c2, ol = L("cliff27")
    red = t > c2["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 260, 1040, t, "happy" if t < c1["start"] + 1.0 else "shock", 0.85, arms=(-20, 110), hold=hold_phone)
    pt = c1["start"] + 0.5
    nt = word_t(c2, "note", c2["start"] + 0.4)
    rows = [("NOOR GENERAL STORE", INK), ("1 DOODH, 1 ATTA", INK)] + ([("NOTE: PETROL CHOR", RED), ("KO BHEJO!", RED)] if t > nt else [])
    if t > pt: paste_c(img, phone_card("ORDER #1", rows, pt + 0.3 if t < nt else pt - 1, t, (40, 90, 200), 640), 690, 680, eob((t - pt) / 0.3) * 0.9, rot=3)
    if not red:
        paste_c(img, pill("PEHLA ORDER…", 54, WHITE, INK), W / 2, 230, eob((t - c1["start"]) / 0.3), rot=-3)
        dt = word_t(c1, "dukaan", c1["start"] + 1.5)
        if t > dt - 0.1: paste_c(img, emoji("🏪", 100), 180, 640, eob((t - dt + 0.1) / 0.25)); paste_c(img, glow_text("?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), 300, 600, eob((t - dt) / 0.25), rot=8)
    else:
        ct = word_t(c2, "chor", c2["start"] + 1.4)
        if t > ct - 0.1: stamp(img, "PETROL CHOR?!", W / 2, 250, t - ct + 0.1, RED, -6, 110)
        paste_c(img, emoji("😨", 100), 160, 640, eob((t - c2["start"]) / 0.25))


# ======================= Day 28: Tees Ande (Sadia teases the "petrol chor", 30 eggs for Master Saleem - "ek bhi toota toh paise tumhare";
# pothole, kids' cricket ball - he catches something one-handed and pockets it; Saleem counts 29 eggs + 1 ball: he had caught the EGG;
# egg comes out of his pocket salamat, Rs 100 tip; cliffhanger: Bilal broke 10 plates at Ghafoor's - Rs 2,000)
@lru_cache(None)
def egg_tray(n=30, ball=False):
    s = 2; im = Image.new("RGBA", (380 * s, 320 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([6 * s, 6 * s, 374 * s, 314 * s], radius=26 * s, fill=(205, 170, 115), outline=INK, width=7 * s)
    for j in range(30):
        r, c = divmod(j, 6); cx, cy = (42 + c * 59) * s, (44 + r * 58) * s
        d.ellipse([cx - 26 * s, cy - 24 * s, cx + 26 * s, cy + 24 * s], fill=(170, 135, 90), outline=(120, 90, 60), width=3 * s)
        if ball and j == 29:
            d.ellipse([cx - 25 * s, cy - 25 * s, cx + 25 * s, cy + 25 * s], fill=(200, 30, 40), outline=INK, width=4 * s)
            d.arc([cx - 40 * s, cy - 25 * s, cx + 10 * s, cy + 25 * s], -50, 50, fill=WHITE, width=3 * s)
        elif j < n:
            d.ellipse([cx - 21 * s, cy - 27 * s, cx + 21 * s, cy + 24 * s], fill=(250, 242, 225), outline=INK, width=4 * s)
            d.ellipse([cx - 10 * s, cy - 18 * s, cx - 2 * s, cy - 6 * s], fill=WHITE)
    return im.resize((380, 320), Image.LANCZOS)
@lru_cache(None)
def egg_img(sz=120):
    s = 2; im = Image.new("RGBA", (sz * s, int(sz * 1.25) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w, h = sz * s, int(sz * 1.25) * s
    d.ellipse([8 * s, 6 * s, w - 8 * s, h - 6 * s], fill=(250, 242, 225), outline=INK, width=6 * s)
    d.ellipse([w * 0.28, h * 0.18, w * 0.42, h * 0.38], fill=WHITE)
    return im.resize((sz, int(sz * 1.25)), Image.LANCZOS)
@lru_cache(None)
def cricket_ball(sz=90):
    s = 2; im = Image.new("RGBA", (sz * s, sz * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([4 * s, 4 * s, (sz - 4) * s, (sz - 4) * s], fill=(200, 30, 40), outline=INK, width=5 * s)
    d.arc([-sz * 0.35 * s, 6 * s, sz * 0.62 * s, (sz - 6) * s], -55, 55, fill=WHITE, width=4 * s)
    return im.resize((sz, sz), Image.LANCZOS)
def hold_tray30(img, x, y, sc): paste_c(img, egg_tray(30), x + 150 * sc, y + 190 * sc, sc * 0.6, rot=-4)
def hold_tray29(img, x, y, sc): paste_c(img, egg_tray(29, True), x + 150 * sc, y + 190 * sc, sc * 0.6, rot=-4)
def hold_egg(img, x, y, sc): paste_c(img, egg_img(110), x + 150 * sc, y + 120 * sc, sc * 0.9)
def hold_notes100(img, x, y, sc): paste_c(img, notes_img(100, 180), x + 140 * sc, y + 190 * sc, sc * 0.8, rot=-10)
def pothole(img, x, y, w=260):
    d = ImageDraw.Draw(img); d.ellipse([x - w / 2, y - 34, x + w / 2, y + 34], fill=(45, 40, 45), outline=INK, width=6)
    d.ellipse([x - w / 2 + 30, y - 18, x + w / 2 - 30, y + 26], fill=(25, 22, 28))

def sc_hook28(img, t, lt):
    img.alpha_composite(bg_store()); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    store_counter(img)
    draw_char(img, "H", 300, 1040, t, "shock", 0.86, arms=(-20, 110) if t < 1.5 else (-150, 150), hold=hold_phone if t < 1.5 else None)
    paste_c(img, egg_tray(30), 760, 1010, 0.7, rot=4)
    if t > 1.5:
        k = t - 1.5
        paste_c(img, phone_card("ORDER #1", [("NOTE: PETROL CHOR", RED), ("KO BHEJO!", RED)], 1.5, t, (40, 90, 200), 600), 700, 640, eob(k / 0.3) * 0.85, rot=4)
        paste_c(img, emoji("😨", 100), 300, 700, eob((k - 0.2) / 0.25))

def sc_shop28(img, t, lt):
    img.alpha_composite(bg_store())
    s0, h1, s2, s3 = L("shop28")
    draw_char(img, "S", 760, 860, t, "happy", 0.78, arms=(-20, 20) if t < s2["start"] else (-140, 20), laugh=(s0["start"] + 0.3 < t < h1["start"]) or t > s3["start"] + 0.8)
    store_counter(img)
    if t > s2["start"] + 0.3:   # tray slides onto the counter, then into Hamid's hands
        if t < s3["start"] + 0.8: paste_c(img, egg_tray(30), lerp(900, 680, eo((t - s2["start"] - 0.3) / 0.4)), 1000, 0.62, rot=3)
    bx = lerp(-150, 330, eo((t - s0["start"]) / 0.5))
    paste_c(img, bike_img(True, True), bx - 220, 1350, 0.5)
    hm = "shock" if t < h1["start"] else ("det" if t < s2["start"] else ("happy" if t < s3["start"] else "shock"))
    draw_char(img, "H", bx, 1060, t, hm, 0.8, arms=(-20, 110) if h1["start"] < t < s2["start"] else (-20, 20), hold=hold_tray30 if t > s3["start"] + 0.8 else None)
    if t < h1["start"]:
        k = t - s0["start"]
        paste_c(img, bubble([("AA GAYE PETROL CHOR?", INK), ("PEHLE MERA LITRE!", (220, 70, 140))], 46, tail="right"), 600, 330, eob(k / 0.25))
        paste_c(img, emoji("⛽", 100), 900, 560, eob((k - 0.8) / 0.25)); paste_c(img, emoji("😏", 80), 980, 680, eob((k - 1.0) / 0.25))
    elif t < s2["start"]:
        k = t - h1["start"]
        paste_c(img, pill("JEB: Rs 0", 64, RED, WHITE), W / 2, 240, eob(k / 0.25), rot=-3)
        tt = word_t(h1, "tankhwah", h1["start"] + 2.0)
        if t > tt - 0.1: paste_c(img, bubble([("TANKHWAH PE!", (40, 90, 200))], 54, tail="left"), 430, 420, eob((t - tt + 0.1) / 0.25))
        paste_c(img, emoji("😅", 90), 160, 760, eob((k - 0.5) / 0.25))
    elif t < s3["start"]:
        k = t - s2["start"]
        paste_c(img, pill("30 ANDE", 72, YEL), W / 2, 240, eob(k / 0.25), rot=-3)
        mt = word_t(s2, "master", s2["start"] + 1.8)
        if t > mt - 0.1: paste_c(img, pill("MASTER SALEEM KA GHAR", 46, (150, 50, 70), WHITE), W / 2, 380, eob((t - mt + 0.1) / 0.25), rot=2)
    else:
        k = t - s3["start"]
        paste_c(img, bubble([("EK BHI TOOTA…", INK), ("TOH PAISE TUMHARE!", RED)], 48, tail="right"), 600, 300, eob(k / 0.25))
        if k > 0.9: stamp(img, "RISK!", 300, 640, k - 0.9, RED, 8, 100)

def sc_ride28(img, t, lt):
    img.alpha_composite(bg_road("day"))
    r0, b, r2, r3 = L("ride28")
    hit = r0["start"] + 0.7
    if t < r2["start"]:
        k = t - r0["start"]
        px = 640; pothole(img, px, 1440)
        x = lerp(1300, 380, eo(min(1, k / 1.0))) if t < b["end"] else 380
        bump = max(0, 1 - abs(t - hit) / 0.25) if t < b["start"] else max(0, 1 - abs(t - b["start"] - 0.1) / 0.3)
        speedlines(img, t, 8)
        ride(img, x, 1300 - 70 * bump, t, "det" if t < hit else "shock", 0.62, tilt=8 * math.sin(t * 40) * bump, box=False, dent=True)
        paste_c(img, egg_tray(30), x - 150, 1110 - 70 * bump - 30 * bump, 0.35, rot=-6 + 10 * math.sin(t * 30) * bump)
        if t > hit - 0.05:   # eggs jump out and fall back
            kk = t - hit
            for j in range(5):
                q = min(1, (kk + 0.08 * j) / 0.9); yy = 1060 - 260 * math.sin(q * math.pi) - 60 * j % 3
                if q < 1: paste_c(img, egg_img(60), x - 230 + j * 40, yy, 1.0, rot=kk * 500 + j * 60)
            paste_c(img, pill("GADDHA!", 64, RED, WHITE), W / 2, 240, eob(kk / 0.2), rot=-4)
        else: paste_c(img, pill("2:10 PM", 54, WHITE, INK), W / 2, 240, eob(k / 0.3), rot=-3)
        if b["start"] - 0.05 < t < b["end"] + 0.1:
            paste_c(img, glow_text("DHAMAK!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 520, eob((t - b["start"]) / 0.15), rot=5)
            paste_c(img, emoji("😱", 110), 820, 760, 1.0)
    else:
        caught = t > r3["start"] + 0.15
        x = 380
        draw_char(img, "Z", 900, 1180, t, "happy", 0.5, arms=(-150, 30), laugh=True)
        draw_char(img, "K", 1010, 1200, t, "shock" if not caught else "happy", 0.46, arms=(-150, 150) if caught else (-20, 20), laugh=caught)
        d = ImageDraw.Draw(img); d.line([(820, 1080), (930, 1180)], fill=(200, 150, 80), width=18)   # bat
        ride(img, x, 1300, t, "shock" if not caught else "happy", 0.62, dent=True, bounce=False, arms=(70, 38) if not caught else (-160, 38))
        paste_c(img, egg_tray(30), x - 150, 1110, 0.35, rot=-6)
        if t < r3["start"] + 0.15:   # ball arcs from the kids towards Hamid
            q = min(1, max(0, (t - r2["start"] - 0.8) / (r3["start"] + 0.15 - r2["start"] - 0.8)))
            bxx = lerp(880, 400, q); byy = 1000 - 420 * math.sin(q * math.pi)
            if q > 0: paste_c(img, cricket_ball(80), bxx, byy, 1.0 + 0.5 * q, rot=t * 600)
            paste_c(img, pill("CRICKET BALL!", 60, (40, 140, 90), WHITE), W / 2, 240, eob((t - r2["start"]) / 0.25), rot=-3)
            if q > 0.6: paste_c(img, emoji("😨", 100), 220, 640, eob((q - 0.6) / 0.15))
        else:
            k = t - r3["start"] - 0.15
            hx, hy = x - 70 * 0.62 - 120, 1300 - 310 * 0.62 - 110   # raised hand: something white-ish (it's a blur!)
            paste_c(img, emoji("💨", 90), hx + 60, hy + 40, max(0, 1 - k))
            stamp(img, "CATCH!", W / 2, 300, k, GRN, -6, 120)
            jt = word_t(r3, "jeb", r3["start"] + 1.3)
            if t > jt - 0.1:
                paste_c(img, pill("…JEB MEIN!", 56, WHITE, INK), W / 2, 500, eob((t - jt + 0.1) / 0.25), rot=3)
                paste_c(img, emoji("👖", 80), 240, 760, eob((t - jt) / 0.25))

def sc_door28(img, t, lt):
    d0, d1, d2, b, d4, d5, d6 = L("door28")
    op = eo((t - d0["start"]) / 0.4); bg_flat_door(img, t, op)
    tm = "happy" if t < d1["start"] else ("shock" if t < d5["start"] else "happy")
    tray = hold_tray29 if d0["start"] + 0.5 < t < d5["start"] else None
    if op > 0.4: draw_char(img, "T", 780, 960, t, tm, 0.9, arms=(-20, 110) if tray else ((-20, -110) if t > d5["start"] + 1.5 else (-20, 20)), hold=tray,
                           laugh=d5["start"] < t < d6["start"])
    hm = "happy" if t < d1["start"] else ("shock" if t < d4["start"] else "happy")
    hh = hold_tray30 if t < d0["start"] + 0.5 else (hold_egg if b["start"] < t < d5["start"] + 1.5 else (hold_notes100 if t > d5["start"] + 1.5 else None))
    draw_char(img, "H", 280, 1000, t, hm, 0.9, arms=(-20, 110) if hh else ((-150, 150) if t > d6["start"] else (-20, 20)), hold=hh)
    if t < d1["start"]:
        k = t - d0["start"]
        paste_c(img, pill("FLAT 2-A • DING DONG", 46, YEL), W / 2, 230, eob(k / 0.25), rot=-3)
        if k > 0.7:
            n = min(29, int((k - 0.7) / 1.0 * 29) + 1)
            paste_c(img, glow_text(str(n), "Anton-Regular.ttf", 160, WHITE, (90, 160, 255)), 780, 420, 1.0)
    elif t < d2["start"]:
        k = t - d1["start"]
        paste_c(img, glow_text("29", "Anton-Regular.ttf", 170, RED, (255, 200, 60)), 700, 420, eob(k / 0.2))
        paste_c(img, emoji("🥚", 90), 860, 420, eob(k / 0.2))
        gt = word_t(d1, "gend", d1["start"] + 1.4)
        if t > gt - 0.1:
            paste_c(img, glow_text("+", "Anton-Regular.ttf", 120, WHITE, (40, 40, 60)), 560, 600, 1.0)
            paste_c(img, cricket_ball(110), 700, 600, eob((t - gt + 0.1) / 0.2), rot=t * 90)
            paste_c(img, glow_text("?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), 840, 600, eob((t - gt) / 0.2), rot=8)
        if k > 0.6: stamp(img, "1 ANDA KAM!", 300, 640, k - 0.6, RED, 6, 90)
    elif t < b["start"]:
        k = t - d2["start"]
        paste_c(img, bubble([("MAINE CATCH…", INK), ("ANDA KIYA THA!", RED)], 52, tail="left"), 430, 360, eob(k / 0.25))
        paste_c(img, emoji("🤦", 110), 140, 660, eob((k - 0.6) / 0.25))
    elif t < d4["start"]:
        k = t - b["start"]
        paste_c(img, egg_img(220), 420, 560 - 80 * eo(k / 0.4), eob(k / 0.3), rot=-10 + 10 * math.sin(t * 8))
        for j in range(6): paste_c(img, emoji("✨", 56), 420 + 160 * math.cos(j + t * 3), 560 + 160 * math.sin(j + t * 3), eob(k / 0.3))
    elif t < d5["start"]:
        k = t - d4["start"]
        stamp(img, "SALAMAT!", W / 2, 320, k, GRN, -6, 120)
        st = word_t(d4, "salamat", d4["start"] + 1.0)
        if t > st: paste_c(img, pill("30 / 30 ANDE!", 60, GRN, WHITE), W / 2, 520, eob((t - st) / 0.25), rot=3)
    elif t < d6["start"]:
        k = t - d5["start"]
        paste_c(img, bubble([("WAAH! AISA CATCH…", INK), ("YEH LO Rs 100!", (40, 140, 90))], 50, tail="right"), 640, 300, eob(k / 0.25))
        paste_c(img, emoji("😂", 90), 960, 560, eob((k - 0.3) / 0.25))
        if k > 1.5: paste_c(img, pill("+ Rs 100 TIP", 60, GRN, WHITE), W / 2, 560, eob((k - 1.5) / 0.25), rot=-3)
    else:
        kk = t - d6["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "🥚"][j % 2], 56), 120 + j * 120, 420 + q * 700, 0.9, rot=q * 200)

def sc_cliff28(img, t, lt):
    img.alpha_composite(bg_street("dawn")); night_tint(img, 50)
    c0, c1, ol = L("cliff28")
    red = t > c1["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 270, 1060, t, "happy" if t < c1["start"] + 0.6 else "shock", 0.85, arms=(-20, 110), hold=hold_phone)
    kin = eob((t - c0["start"] - 0.4) / 0.3)
    call_inset(img, "L", 760, 760, t, "shock", ((150, 200, 240), (120, 160, 210)), "BILAL • VOICE NOTE", kin * 0.95, arms=(-150, 150) if red else (-20, 20))
    if not red:
        paste_c(img, pill("SHAAM 7 BAJE…", 54, WHITE, INK), W / 2, 230, eob((t - c0["start"]) / 0.3), rot=-3)
        paste_c(img, emoji("🎤", 80), 600, 470, kin)
    else:
        k = t - c1["start"]
        pt = word_t(c1, "pletein", c1["start"] + 0.9)
        if t > pt - 0.1:
            kk = t - pt + 0.1
            for j in range(4): paste_c(img, emoji("🍽️", 80), 640 + j * 90 + 30 * math.sin(j * 2 + kk * 6), 1120 + 60 * min(1, kk * 2) * (j % 2), eob(kk / 0.2), rot=kk * 200 * (1 if j % 2 else -1))
            paste_c(img, emoji("💥", 120), 820, 1150, eob(kk / 0.15) * (1 + 0.1 * math.sin(t * 20)))
        ht = word_t(c1, "hazaar", c1["start"] + 3.6)
        if t > ht - 0.3: stamp(img, "Rs 2,000!", W / 2, 260, t - ht + 0.3, RED, -6, 120)
        else: paste_c(img, pill("10 PLATE TOOTI!", 56, RED, WHITE), W / 2, 230, eob(k / 0.25), rot=-3)
        if t > ht + 0.3: paste_c(img, pill("KARZA: 600 SE 2,000!", 48, WHITE, RED), W / 2, 440, eob((t - ht - 0.3) / 0.25), rot=3)


# ======================= Day 29: Steel Ki Plate (Ghafoor wants Rs 2,000 for Bilal's 10 broken plates; Rs 100 laughed off; Bilal's
# Scheme 11.0 - glue: the plate doesn't join, his fingers do; Sadia gives 10 steel plates (Rs 100 now, baaki udhaar); Ghafoor drops one -
# TANNN, doesn't break: hisaab barabar, Bilal azaad; cliffhanger: Ammi - Abbu discharged tomorrow, he says Hamid Lahore wapas chale)
@lru_cache(None)
def plate_img(kind="china", sz=200):
    """kind: china (white, blue rim) | steel | broken (china shards)."""
    s = 2; w = sz * s; im = Image.new("RGBA", (w, w), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    if kind == "broken":
        r = np.random.default_rng(29)
        for k in range(6):
            cx, cy = w * (0.2 + 0.6 * r.random()), w * (0.25 + 0.5 * r.random())
            pts = [(cx + math.cos(a) * w * (0.08 + 0.1 * r.random()), cy + math.sin(a) * w * (0.06 + 0.08 * r.random())) for a in np.linspace(0, 2 * math.pi, 4, endpoint=False) + r.random()]
            d.polygon(pts, fill=(250, 250, 245), outline=INK); d.line(pts[:2], fill=(60, 110, 200), width=5 * s)
        return im.resize((sz, sz), Image.LANCZOS)
    steel = kind == "steel"
    d.ellipse([6 * s, sz * 0.3 * s, w - 6 * s, sz * 0.7 * s * 1.0 + sz * 0.3 * s - sz * 0.3 * s], fill=(205, 210, 220) if steel else (250, 250, 245), outline=INK, width=6 * s)
    d.ellipse([sz * 0.18 * s, sz * 0.38 * s, w - sz * 0.18 * s, sz * 0.62 * s], fill=(180, 188, 200) if steel else (255, 255, 255), outline=(120, 130, 145) if steel else (60, 110, 200), width=4 * s)
    if steel: d.arc([sz * 0.12 * s, sz * 0.33 * s, w - sz * 0.5 * s, sz * 0.6 * s], 190, 260, fill=WHITE, width=6 * s)
    return im.resize((sz, sz), Image.LANCZOS)
@lru_cache(None)
def steel_stack(n=10):
    im = Image.new("RGBA", (260, 80 + n * 14), (0, 0, 0, 0))
    for k in range(n): im.alpha_composite(plate_img("steel", 240).crop((0, 60, 240, 180)), (10, (n - 1 - k) * 14))
    return im
@lru_cache(None)
def glue_tube():
    s = 2; im = Image.new("RGBA", (220 * s, 90 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10 * s, 15 * s, 160 * s, 75 * s], radius=14 * s, fill=(250, 200, 40), outline=INK, width=5 * s)
    d.polygon([(160 * s, 25 * s), (200 * s, 40 * s), (200 * s, 50 * s), (160 * s, 65 * s)], fill=(240, 240, 240), outline=INK)
    d.text((85 * s, 45 * s), "GOND", font=fnt("Anton-Regular.ttf", 34 * s), fill=RED, anchor="mm")
    return im.resize((220, 90), Image.LANCZOS)
def hold_glue(img, x, y, sc): paste_c(img, glue_tube(), x + 150 * sc, y + 170 * sc, sc * 0.9, rot=-25)
def hold_shard(img, x, y, sc): paste_c(img, plate_img("china", 260), x + 150 * sc, y + 170 * sc + 8 * math.sin(T_NOW[0] * 30) * sc, sc * 0.85, rot=20 + 14 * math.sin(T_NOW[0] * 30))
def hold_steel(img, x, y, sc): paste_c(img, plate_img("steel", 220), x - 150 * sc, y - 60 * sc, sc * 0.9, rot=-10)
def hold_note100(img, x, y, sc): paste_c(img, notes_img(100, 180), x + 140 * sc, y + 190 * sc, sc * 0.8, rot=-10)
T_NOW = [0.0]
def shards(img, x, y, t):
    paste_c(img, plate_img("broken", 380), x, y, 1.0)
    paste_c(img, plate_img("broken", 320), x + 200, y + 30, 1.0, rot=120)
    paste_c(img, plate_img("broken", 280), x - 200, y + 20, 1.0, rot=60)
def soap(img, x, y, t, n=7):
    d = ImageDraw.Draw(img)
    for k in range(n):
        q = (t * 0.7 + k / n) % 1; r = 10 + 8 * (k % 3)
        d.ellipse([x - 140 + k * 40 - r, y - q * 260 - r, x - 140 + k * 40 + r, y - q * 260 + r], outline=(210, 235, 255), width=4)

def sc_hook29(img, t, lt):
    img.alpha_composite(bg_ghafoor("night")); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    shards(img, 560, 1420, t)
    draw_char(img, "L", 760, 1060, t, "sad", 0.72, arms=(-60, 60)); dish_tub(img, 760, 1330, t)
    draw_char(img, "H", 280, 1040, t, "shock", 0.86, arms=(-20, 110), hold=hold_note100)
    if t > 1.5:
        k = t - 1.5
        stamp(img, "Rs 2,000!", W / 2, 300, k, RED, -6, 130)
        paste_c(img, pill("JEB: Rs 100", 60, WHITE, INK), W / 2, 480, eob((k - 0.4) / 0.25), rot=3)

def sc_ghafoor29(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_ghafoor("night"))
    g0, l1, h2, g3, l4, b, h5 = L("ghafoor29")
    stuck = t > b["start"] + 0.2
    shards(img, 520, 1430, t)
    draw_char(img, "G", 900, 990, t, "det" if t < g3["start"] else ("happy" if t < l4["start"] else "shock"), 0.86,
              arms=(-20, -150) if t < l1["start"] else (-20, 20), laugh=g3["start"] < t < l4["start"] or t > h5["start"] + 0.3)
    larms = (-60, 60) if t < l4["start"] else ((-20, -120) if not stuck else (-20, -150 + 25 * math.sin(t * 22)))
    lhold = None if t < l4["start"] else (hold_glue if not stuck else hold_shard)
    draw_char(img, "L", 560, 1060, t, "sad" if t < l4["start"] else ("happy" if not stuck else "shock"), 0.72, arms=larms, hold=lhold)
    if t < l4["start"]: dish_tub(img, 560, 1330, t); soap(img, 560, 1260, t)
    draw_char(img, "H", 165, 1040, t, "shock" if t < h2["start"] else ("det" if t < g3["start"] else ("sad" if t < l4["start"] else "happy")), 0.82,
              arms=(-20, 110) if h2["start"] < t < l4["start"] else (-20, 20), hold=hold_note100 if h2["start"] < t < l4["start"] else None,
              laugh=t > h5["start"] + 0.4)
    if t < l1["start"]:
        k = t - g0["start"]
        paste_c(img, bubble([("10 PLETEIN!", INK), ("Rs 2,000 NIKALO!", RED)], 52, tail="right"), 640, 330, eob(k / 0.25))
        paste_c(img, emoji("😠", 90), 980, 620, eob((k - 0.3) / 0.25))
        paste_c(img, pill("10:05 PM", 50, WHITE, INK), 200, 600, eob((k - 0.2) / 0.3), rot=-3)
    elif t < h2["start"]:
        k = t - l1["start"]
        paste_c(img, bubble([("SAABUN THA…", INK), ("PHISAL GAYI!", (40, 90, 200))], 52, tail="left"), 470, 360, eob(k / 0.25))
        paste_c(img, emoji("🧼", 100), 760, 760, eob((k - 0.3) / 0.25), rot=20 * math.sin(t * 6))
    elif t < g3["start"]:
        k = t - h2["start"]
        paste_c(img, pill("SIRF Rs 100…", 64, YEL), W / 2, 260, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🥺", 90), 200, 700, eob((k - 0.3) / 0.25))
    elif t < l4["start"]:
        k = t - g3["start"]
        paste_c(img, bubble([("SAU?!", RED), ("SAAL BHAR BARTAN!", INK)], 50, tail="right"), 640, 330, eob(k / 0.25))
        paste_c(img, emoji("😂", 90), 1000, 620, eob((k - 0.2) / 0.25))
        if k > 1.0: paste_c(img, pill("365 DIN!", 50, (255, 130, 40), WHITE), 560, 600, eob((k - 1.0) / 0.25), rot=4)
    elif t < b["start"]:
        k = t - l4["start"]
        paste_c(img, pill("SCHEME 11.0", 56, (255, 130, 40), WHITE), W / 2, 230, eob(k / 0.3), rot=-3)
        paste_c(img, bubble([("GOND SE", INK), ("JOD DOONGA!", (40, 140, 90))], 52, tail="left"), 520, 420, eob((k - 0.2) / 0.25))
    elif t < h5["start"]:
        k = t - b["start"]
        paste_c(img, glow_text("CHIPAK!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 330, eob(k / 0.15), rot=-5)
    else:
        k = t - h5["start"]
        paste_c(img, pill("PLATE NAHI JUDI…", 54, WHITE, INK), W / 2, 230, eob(k / 0.25), rot=-3)
        ut = word_t(h5, "ungli", h5["start"] + 1.6)
        if t > ut - 0.1: stamp(img, "UNGLIYAN JUD GAYIN!", W / 2, 400, t - ut + 0.1, RED, 5, 84)
        paste_c(img, emoji("😵", 90), 560, 640, eob((k - 0.4) / 0.25))

def sc_store29(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_store()); night_tint(img, 70)
    lamp = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lamp).ellipse([420, 560, 1060, 1200], fill=(255, 210, 120, 60)); img.alpha_composite(lamp.filter(ImageFilter.GaussianBlur(60)))
    h0, s1, h2, s3 = L("store29")
    draw_char(img, "S", 760, 860, t, "happy", 0.78, arms=(-20, 20) if t < s3["start"] else (-140, 20), laugh=(s1["start"] + 0.3 < t < h2["start"]) or t > s3["start"] + 1.8)
    store_counter(img)
    if t > s3["start"] + 0.3: paste_c(img, steel_stack(10), lerp(950, 700, eo((t - s3["start"] - 0.3) / 0.4)), 1000, 0.8)
    bx = lerp(-150, 340, eo((t - h0["start"]) / 0.6))
    draw_char(img, "L", bx - 190, 1110, t, "sad", 0.62, arms=(-20, -150 + 25 * math.sin(t * 22)), hold=hold_shard)
    pay = word_t(s3, "sau", s3["start"] + 1.2)
    hm = "det" if t < s1["start"] else ("sad" if t < h2["start"] else ("det" if t < s3["start"] else "happy"))
    draw_char(img, "H", bx, 1060, t, hm, 0.8, arms=(-20, 110) if s3["start"] < t < pay + 0.4 else (-20, 20), hold=hold_note100 if s3["start"] < t < pay + 0.4 else None)
    if t < s1["start"]:
        k = t - h0["start"]
        paste_c(img, pill("10:20 PM", 54, WHITE, INK), W / 2, 230, eob(k / 0.3), rot=-3)
        paste_c(img, pill("AAKHRI UMEED…", 60, YEL), W / 2, 370, eob((k - 0.4) / 0.3), rot=2)
    elif t < h2["start"]:
        k = t - s1["start"]
        paste_c(img, bubble([("PHIR UDHAAR?", (220, 70, 140)), ("PEHLE PETROL, AB KYA?", INK)], 44, tail="right"), 620, 320, eob(k / 0.25))
        paste_c(img, emoji("⛽", 90), 960, 560, eob((k - 0.6) / 0.25)); paste_c(img, emoji("😏", 80), 1000, 680, eob((k - 0.8) / 0.25))
    elif t < s3["start"]:
        k = t - h2["start"]
        paste_c(img, bubble([("PLETEIN…", INK), ("JO KABHI NA TOOTEIN!", (40, 90, 200))], 48, tail="left"), 460, 340, eob(k / 0.25))
        paste_c(img, emoji("🍽️", 90), 200, 640, eob((k - 0.4) / 0.25))
    else:
        k = t - s3["start"]
        paste_c(img, pill("STEEL x10 • Rs 500", 56, (90, 100, 120), WHITE), W / 2, 230, eob(k / 0.25), rot=-3)
        if t > pay - 0.1: paste_c(img, pill("Rs 100 ABHI", 52, GRN, WHITE), W / 2, 370, eob((t - pay + 0.1) / 0.25), rot=2)
        ut = word_t(s3, "udhaar", s3["start"] + 2.2)
        if t > ut - 0.1: stamp(img, "BAAKI UDHAAR!", 640, 560, t - ut + 0.1, (220, 70, 140), 6, 84)

def sc_test29(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_ghafoor("night"))
    g0, b, l2, g3, h4 = L("test29")
    drop = b["start"]
    free = t > l2["start"]
    gm = "det" if t < drop else ("shock" if t < g3["start"] else "happy")
    draw_char(img, "G", 820, 990, t, gm, 0.86, arms=(-20, -175) if t < drop else ((-150, 150) if t < g3["start"] else (-20, 20)),
              hold=hold_steel if t < drop else None, laugh=t > g3["start"])
    # the plate falls, bounces, spins on the floor - in one piece
    if drop <= t < g3["start"]:
        k = t - drop
        if k < 0.28: px, py, rot = 700, lerp(820, 1450, (k / 0.28) ** 2), k * 300
        else:
            kk = k - 0.28; px = 700 - 60 * min(1, kk); py = 1450 - 120 * abs(math.sin(min(kk, 0.9) * math.pi * 2)) * max(0, 1 - kk / 0.9); rot = 90 + kk * 500 * max(0, 1 - kk / 2)
        paste_c(img, plate_img("steel", 220), px, py, 1.0, rot=rot)
        if 0.25 < k and t < l2["start"]:
            paste_c(img, glow_text("TANNN!", "Anton-Regular.ttf", 170, WHITE, (90, 160, 255)), W / 2, 420, eob((k - 0.25) / 0.12) * (1 + 0.06 * math.sin(t * 40)), rot=-5)
            d = ImageDraw.Draw(img)
            for j in range(8):
                a = j / 8 * 2 * math.pi; r0 = 140 + 60 * ((k * 3) % 1)
                d.line([(700 + math.cos(a) * r0, 1450 + math.sin(a) * r0 * 0.5), (700 + math.cos(a) * (r0 + 50), 1450 + math.sin(a) * (r0 + 50) * 0.5)], fill=YEL, width=8)
    ly = 1060 - (abs(math.sin(t * 7)) * 50 if free and t < h4["start"] else 0)
    draw_char(img, "L", 480, ly, t, "shock" if not free else "happy", 0.74, arms=(-150, 150) if free else (-20, -150 + 25 * math.sin(t * 22)),
              hold=None if free else hold_shard, laugh=free)
    draw_char(img, "H", 190, 1040, t, "det" if t < drop else ("shock" if not free else "happy"), 0.82, arms=(-150, 150) if t > h4["start"] else (-20, 20), laugh=t > g3["start"])
    if t < drop:
        k = t - g0["start"]
        paste_c(img, bubble([("STEEL?", INK), ("DEKHTE HAIN!", RED)], 54, tail="right"), 600, 330, eob(k / 0.25))
        paste_c(img, emoji("🤨", 90), 980, 600, eob((k - 0.3) / 0.25))
    elif t < l2["start"]: pass
    elif t < g3["start"]:
        k = t - l2["start"]
        stamp(img, "TOOTI NAHI!", W / 2, 300, k, GRN, -6, 120)
        at = word_t(l2, "azaad", l2["start"] + 1.4)
        if t > at - 0.1: paste_c(img, glow_text("BILAL AZAAD!", "Anton-Regular.ttf", 120, YEL, (255, 120, 40)), W / 2, 500, eob((t - at + 0.1) / 0.2), rot=4)
        if k < 1.2: paste_c(img, plate_img("china", 220), 600 - 260 * k, 880 - 900 * k + 300 * k * k, 1.0, rot=k * 500)   # the glued plate finally flies off his fingers
    elif t < h4["start"]:
        k = t - g3["start"]
        paste_c(img, bubble([("HISAAB BARABAR!", (40, 140, 90)), ("KIRAYA TANKHWAH PE!", INK)], 46, tail="right"), 620, 320, eob(k / 0.25))
        paste_c(img, emoji("🤝", 100), 640, 620, eob((k - 0.4) / 0.25))
    else:
        kk = t - h4["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 700, 0.9, rot=q * 200)

def sc_cliff29(img, t, lt):
    img.alpha_composite(bg_street("night")); night_tint(img, 40)
    c0, c1, ol = L("cliff29")
    red = t > c1["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 270, 1060, t, "happy" if t < c1["start"] + 0.6 else "shock", 0.85, arms=(-20, 110), hold=hold_phone)
    kin = eob((t - c0["start"] - 0.4) / 0.3)
    call_inset(img, "A", 760, 760, t, "sad", ((250, 225, 180), (230, 190, 150)), "AMMI • VOICE NOTE", kin * 0.95)
    if not red:
        paste_c(img, pill("RAAT 11 BAJE…", 54, WHITE, INK), W / 2, 230, eob((t - c0["start"]) / 0.3), rot=-3)
        paste_c(img, emoji("🎤", 80), 600, 470, kin)
    else:
        k = t - c1["start"]
        paste_c(img, pill("KAL ABBU KI CHHUTTI", 52, GRN, WHITE), W / 2, 230, eob(k / 0.25), rot=-3)
        lt_ = word_t(c1, "lahore", c1["start"] + 2.8)
        if t > lt_ - 0.2:
            stamp(img, "LAHORE WAPAS?!", W / 2, 400, t - lt_ + 0.2, RED, -6, 110)
            paste_c(img, emoji("🚌", 110), 200, 640, eob((t - lt_) / 0.25), rot=-6)
            paste_c(img, emoji("😨", 90), 120, 800, eob((t - lt_ - 0.2) / 0.25))


# ======================= Day 30: Lahore Wapas? (Abbu discharged: three bus tickets for tonight, "sadkon pe dhakke - ye naukri hai?";
# office message: late at 2 = chhutti; Seth Rauf walks in - "raat ko bartan, din mein delivery, subah college!" + "mere 5,000 kaun dega?";
# Abbu: "ek mahina… kuch ban ke dikhao" and tears Hamid's ticket; cliffhanger at the bus adda: "ek mahine mein tees hazaar… warna Lahore!")
@lru_cache(None)
def bus_ticket(torn=0, name="HAMID"):
    """Plain bus ticket (original design). torn: 0 whole, 1 left half, 2 right half."""
    s = SS; im = Image.new("RGBA", (360 * s, 190 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rounded_rectangle(P(4, 4, 356, 186), radius=14 * s, fill=(235, 245, 255), outline=INK, width=6 * s)
    d.rectangle(P(6, 6, 354, 56), fill=(30, 110, 70))
    d.text(P(180, 31), "KARACHI → LAHORE", font=fnt("Anton-Regular.ttf", 36 * s), fill=WHITE, anchor="mm")
    d.text(P(180, 98), name, font=fnt("Anton-Regular.ttf", 50 * s), fill=INK, anchor="mm")
    d.text(P(180, 152), "RAAT 10:00 • SEAT 14", font=fnt("Poppins-Black.ttf", 24 * s), fill=RED, anchor="mm")
    for y in range(60, 184, 16): d.line(P(268, y, 268, y + 8), fill=INK, width=3 * s)
    im = ssf(im)
    if torn == 1: im = im.crop((0, 0, 175, 190))
    elif torn == 2: im = im.crop((175, 0, 360, 190))
    return im
def ticket_fan(img, x, y, k, sc=1.0, n=3):
    for j, nm in enumerate(["ABBU", "AMMI", "HAMID"][:n]):
        paste_c(img, bus_ticket(0, nm), x + (j - 1) * 120 * sc, y + abs(j - 1) * 20 * sc, sc * 0.75 * eob((k - j * 0.12) / 0.25), rot=(j - 1) * 14)
def hold_tickets(img, x, y, sc):
    for j in range(3): paste_c(img, bus_ticket(0, ["ABBU", "AMMI", "HAMID"][j]), x + 130 * sc + j * 22 * sc, y + 160 * sc - j * 14 * sc, sc * 0.45, rot=-12 + j * 12)
def hold_fruit(img, x, y, sc):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x + 90 * sc, y + 170 * sc, x + 250 * sc, y + 310 * sc], radius=int(20 * sc), fill=(250, 245, 230), outline=INK, width=5)
    for j, e in enumerate("🍌🍎🍊"): paste_c(img, emoji(e, 64), x + 120 * sc + j * 50 * sc, y + 170 * sc, sc)
def ward_bed(img):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([40, 1050, 520, 1150], radius=16, fill=(240, 244, 248), outline=INK, width=6)   # mattress
    d.rectangle([40, 1150, 520, 1180], fill=(130, 150, 170), outline=INK, width=5)
    for lx in (60, 490): d.rectangle([lx, 1180, lx + 22, 1330], fill=(130, 150, 170), outline=INK, width=4)
    d.rectangle([30, 900, 60, 1180], fill=(130, 150, 170), outline=INK, width=5)
    d.rounded_rectangle([70, 1000, 230, 1060], radius=24, fill=WHITE, outline=INK, width=5)    # pillow
    d.rounded_rectangle([300, 1040, 520, 1110], radius=10, fill=(120, 170, 220), outline=INK, width=5)   # folded blanket
def phone_buzz(img, x, y, k):
    paste_c(img, phone_img(True), x + 8 * math.sin(k * 60), y, eob(k / 0.15) * 0.95, rot=-8 + 6 * math.sin(k * 50))
    paste_c(img, pill("BZZZ!", 50, YEL), x + 10, y - 190, eob((k - 0.05) / 0.15), rot=8)

def sc_hook30(img, t, lt):
    img.alpha_composite(bg_hospital()); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    ward_bed(img)
    draw_char(img, "B", 300, 900, t, "det", 0.8, arms=(-20, -100), hold=hold_tickets)
    draw_char(img, "H", 790, 1040, t, "shock", 0.88, arms=(-150, 150) if t > 1.5 else (-20, 20))
    if t > 1.5:
        k = t - 1.5
        paste_c(img, bus_img(), W / 2, 380, eob(k / 0.25) * 0.7, rot=-3)
        stamp(img, "RAAT 10 BAJE!", W / 2, 640, k - 0.2, RED, -6, 100)

def sc_ward30(img, t, lt):
    img.alpha_composite(bg_hospital())
    b2, h3, b4, bt, h6, b7, a8 = L("ward30")
    ward_bed(img)
    angry = b4["start"] < t < b4["end"] + 0.2 or b7["start"] < t < b7["end"] + 0.2
    draw_char(img, "B", 260, 900, t, "det" if t < a8["start"] else "sad", 0.8, arms=(-20, -110) if t < h3["start"] else ((-20, -160 + 20 * math.sin(t * 14)) if angry else (-20, 20)),
              hold=hold_tickets if t < h3["start"] else None)
    draw_char(img, "A", 560, 930, t, "sad", 0.74, arms=(-20, 20) if t < a8["start"] else (-20, -90))
    phone = bt["start"] < t < b7["start"]
    hm = "n" if t < h3["start"] else ("det" if t < b4["start"] else ("shock" if t < a8["start"] else "sad"))
    draw_char(img, "H", 860, 1040, t, hm, 0.86, arms=(-20, 110) if phone else ((-120, 120) if h3["start"] < t < h3["end"] else (-20, 20)), hold=hold_phone if phone else None)
    if t < h3["start"]:
        k = t - b2["start"]
        paste_c(img, bubble([("BAS!", RED), ("TEEN TICKET!", INK)], 54, tail="left"), 480, 330, eob(k / 0.25))
        ticket_fan(img, W / 2, 600, k - 0.6, 1.0)
    elif t < b4["start"]:
        k = t - h3["start"]
        paste_c(img, bubble([("MERI PADHAI?", (40, 90, 200)), ("MERI NAUKRI?", (40, 140, 90))], 52, tail="right"), 640, 340, eob(k / 0.25))
        paste_c(img, emoji("📚", 90), 220, 560, eob((k - 0.2) / 0.25), rot=-8); paste_c(img, emoji("🛵", 90), 380, 600, eob((k - 0.6) / 0.25), rot=6)
    elif t < bt["start"]:
        k = t - b4["start"]
        paste_c(img, bubble([("SADKON PE DHAKKE!", INK), ("YE NAUKRI HAI?", RED)], 50, tail="left"), 500, 330, eob(k / 0.25))
        paste_c(img, emoji("😠", 90), 120, 620, eob((k - 0.3) / 0.25))
    elif t < h6["start"]:
        phone_buzz(img, 640, 600, t - bt["start"])
    elif t < b7["start"]:
        k = t - h6["start"]
        paste_c(img, pill("OFFICE KA MESSAGE", 54, WHITE, INK), W / 2, 240, eob(k / 0.25), rot=-3)
        lt_ = word_t(h6, "late", h6["start"] + 1.6)
        if t > lt_ - 0.1: paste_c(img, glow_text("2 BAJE LATE?", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 400, eob((t - lt_ + 0.1) / 0.2), rot=-3)
        ct = word_t(h6, "chhutti", h6["start"] + 2.6)
        if t > ct - 0.1: stamp(img, "CHHUTTI!", W / 2, 580, t - ct + 0.1, RED, 6, 120)
        clock(img, 160, 560, 9.0)
    elif t < a8["start"]:
        k = t - b7["start"]
        stamp(img, "SAAMAAN BAANDHO!", W / 2, 320, k, RED, -6, 96)
        paste_c(img, bag_img(), 640, 1250, eob((k - 0.3) / 0.25) * 0.9, rot=-4)
        paste_c(img, emoji("😤", 90), 120, 620, eob((k - 0.2) / 0.25))
    else:
        k = t - a8["start"]
        paste_c(img, bubble([("BETA…", (40, 140, 110)), ("ABBU KI BAAT MAAN LO", INK)], 46, tail="left"), 600, 360, eob(k / 0.25))
        paste_c(img, emoji("💔", 110), 860, 660, eob((k - 0.6) / 0.25) * (1 + 0.05 * math.sin(t * 8)))

def sc_rauf30(img, t, lt):
    img.alpha_composite(bg_hospital())
    h9, r10, r11, r12 = L("rauf30")
    ward_bed(img)
    rx = lerp(1350, 830, eo((t - h9["start"] - 0.3) / 0.6))
    draw_char(img, "B", 260, 900, t, "det" if t < r11["start"] else ("shock" if t < r12["start"] else "n"), 0.8, arms=(-20, 20))
    draw_char(img, "H", 520, 1040, t, "shock" if t < r11["start"] else ("happy" if t < r12["start"] else "shock"), 0.84,
              arms=(-20, 20) if t < r12["start"] else (-150, 150), laugh=t > r12["start"] + 0.8)
    draw_char(img, "R", rx, 980, t, "det" if t < r11["start"] else "happy", 0.92, arms=(-20, -130) if r10["start"] < t < r11["start"] else (-20, 20),
              hold=hold_fruit, laugh=t > r12["start"] + 0.9)
    if t < r10["start"]:
        k = t - h9["start"]
        paste_c(img, pill("TABHI DARWAZE PE…", 54, WHITE, INK), W / 2, 230, eob(k / 0.25), rot=-3)
        st = word_t(h9, "seth", h9["start"] + 1.2)
        if t > st - 0.1: paste_c(img, glow_text("SETH RAUF!", "Anton-Regular.ttf", 140, YEL, (40, 110, 70)), W / 2, 420, eob((t - st + 0.1) / 0.2), rot=-3)
    elif t < r11["start"]:
        k = t - r10["start"]
        paste_c(img, bubble([("KAUN", INK), ("LAHORE JA RAHA HAI?", RED)], 50, tail="right"), 600, 340, eob(k / 0.2))
        paste_c(img, emoji("😤", 90), 980, 640, eob((k - 0.2) / 0.25))
    elif t < r12["start"]:
        for j, (w_, txt, e, col) in enumerate((("raat", "RAAT: BARTAN", "🌙", (60, 70, 140)), ("din", "DIN: DELIVERY", "☀️", (230, 120, 30)), ("subah", "SUBAH: COLLEGE", "📚", (40, 140, 90)))):
            wt = word_t(r11, w_, r11["start"] + 0.2 + j * 1.0)
            if t > wt - 0.1:
                kk = t - wt + 0.1
                paste_c(img, pill(txt, 56, col, WHITE), W / 2 + 40, 260 + j * 140, eob(kk / 0.2), rot=(-3, 2, -2)[j])
                paste_c(img, emoji(e, 80), 150, 260 + j * 140, eob(kk / 0.2))
    else:
        k = t - r12["start"]
        paste_c(img, bubble([("AUR MERE", INK), ("Rs 5,000 KAUN DEGA?", RED)], 48, tail="right"), 600, 340, eob(k / 0.2))
        if k > 0.8: paste_c(img, emoji("😂", 100), 980, 640, eob((k - 0.8) / 0.25), rot=10 * math.sin(t * 8))
        if k > 1.0: paste_c(img, emoji("😅", 90), 520, 700, eob((k - 1.0) / 0.25))

def sc_tear30(img, t, lt):
    img.alpha_composite(bg_hospital())
    bt, b14, h15, h16 = L("tear30")
    ward_bed(img)
    tear = word_t(h15, "phaad", h15["start"] + 1.4)
    torn = t > tear - 0.1
    draw_char(img, "B", 300, 900, t, "n" if t < h15["start"] else "happy", 0.8, arms=(-20, -120) if not torn else (-150, 150))
    draw_char(img, "R", 900, 980, t, "happy", 0.9, arms=(-20, 20), hold=hold_fruit, laugh=t > h16["start"])
    draw_char(img, "H", 610, 1040, t, "shock" if t < b14["start"] + 0.8 else ("det" if not torn else "happy"), 0.84,
              arms=(-20, 20) if t < h16["start"] else (-150, 150), laugh=t > h16["start"])
    tx, ty = W / 2, 560
    if not torn:
        paste_c(img, bus_ticket(0, "HAMID"), tx, ty, eob((t - bt["start"]) / 0.25) * 1.15, rot=-4 + 2 * math.sin(t * 3))
    else:
        k = t - tear + 0.1; q = min(1.0, k / 0.8)
        paste_c(img, bus_ticket(1, "HAMID"), tx - 100 - 160 * q, ty + 620 * q * q, 1.15, rot=-25 * q - 5)
        paste_c(img, bus_ticket(2, "HAMID"), tx + 100 + 160 * q, ty + 640 * q * q, 1.15, rot=30 * q + 5)
    if t < b14["start"]:
        paste_c(img, pill("…", 70, WHITE, INK), 300, 330, eob((t - bt["start"]) / 0.2))
    elif t < h15["start"]:
        k = t - b14["start"]
        paste_c(img, bubble([("EK MAHINA…", (150, 120, 90)), ("KUCH BAN KE DIKHAO!", INK)], 46, tail="left"), 540, 300, eob(k / 0.25))
        calendar_strip(img, W / 2 + 20, 745, 7, 0, 0.6 * eob((k - 0.5) / 0.3))
    elif t < h16["start"]:
        k = t - h15["start"]
        if torn: stamp(img, "PHARRR!", W / 2, 300, t - tear + 0.1, RED, -8, 140)
        else: paste_c(img, pill("ABBU NE…", 56, WHITE, INK), W / 2, 280, eob(k / 0.2), rot=-3)
        if torn: paste_c(img, emoji("🥹", 100), 610, 760, eob((t - tear) / 0.25))
    else:
        kk = t - h16["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["🎉", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 600, 0.9, rot=q * 200)

def sc_cliff30(img, t, lt):
    img.alpha_composite(bg_station("night")); tube_glow(img)
    c0, c1, ol = L("cliff30")
    red = t > c1["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    bx = 640 + (max(0.0, t - ol["start"]) ** 2) * 60
    bus = bus_img(); paste_c(img, bus, bx, 1000, 1.0)
    # Abbu's face in the bus window (lip-synced)
    amp = speaking("B", t); mouth = 1 if amp < 0.3 else (2 if amp < 0.6 else 3)
    if amp <= 0.08: mouth = 0
    wx, wy = bx - 450 + 237, 1000 - 210 + 118
    d = ImageDraw.Draw(img); d.rounded_rectangle([wx - 55, wy - 58, wx + 55, wy + 52], radius=14, fill=(250, 220, 150))
    paste_c(img, head("B", "open" if not red else "open", mouth, "angry" if red else "n"), wx, wy + 6, 0.4)
    d.rounded_rectangle([wx - 55, wy - 58, wx + 55, wy + 52], radius=14, outline=INK, width=6)
    draw_char(img, "H", 200, 1180, t, "n" if not red else "shock", 0.8, arms=(-20, -150) if not red else (-20, 20))
    if not red:
        k = t - c0["start"]
        paste_c(img, pill("RAAT 10 BAJE…", 54, WHITE, INK), W / 2, 230, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("👋", 80), 120, 980, eob((k - 0.3) / 0.25), rot=12 * math.sin(t * 8))
    else:
        k = t - c1["start"]
        paste_c(img, bubble([("EK MAHINE MEIN", INK), ("Rs 30,000…", RED)], 50, tail="left"), 560, 470, eob(k / 0.25))
        lt_ = word_t(c1, "warna", c1["start"] + 1.9)
        if t > lt_ - 0.1:
            stamp(img, "WARNA LAHORE!", W / 2, 240, t - lt_ + 0.1, RED, -6, 110)
            paste_c(img, emoji("😨", 90), 330, 920, eob((t - lt_) / 0.25))


# ======================= Day 31: Exam Special Chai (Abbu's condition: Rs 30,000 in 30 days = Rs 1,000 a day; plan: chai at the college gate;
# Rauf lends a kettle - "doodh tumhara" (Rs 400 milk on udhaar); guard's whistle - "yahan thela mana hai"; across the road nobody stops, chai cold;
# Bilal's Scheme 12: "Exam special chai! Ek cup, poora syllabus yaad!" - a line, even the guard takes 2 cups ("kisi ko mat batana");
# 40 cups, Rs 800 after milk; cliffhanger: office message - duty from tomorrow at 8 AM (= class time, = chai time))
@lru_cache(None)
def bg_college():
    im = bg_road("day").copy(); d = ImageDraw.Draw(im)
    d.rectangle([0, 760, W, 1180], fill=(225, 215, 190), outline=INK, width=6)   # boundary wall
    d.rectangle([120, 520, 960, 1180], fill=(240, 228, 200), outline=INK, width=8)   # college block
    d.rectangle([120, 520, 960, 650], fill=(120, 40, 50), outline=INK, width=8)
    d.text((540, 572), "CITY COLLEGE", font=fnt("Anton-Regular.ttf", 80), fill=WHITE, anchor="mm")
    d.text((540, 628), "BBA • COMMERCE • KARACHI", font=fnt("Poppins-Black.ttf", 28), fill=YEL, anchor="mm")
    for c_ in range(5): d.rectangle([170 + c_ * 160, 690, 270 + c_ * 160, 790], fill=(160, 205, 235), outline=INK, width=5)
    d.rectangle([330, 860, 750, 1180], fill=(90, 90, 100), outline=INK, width=7)   # gate
    for k in range(9): d.line([(355 + k * 47, 860), (355 + k * 47, 1180)], fill=(40, 40, 48), width=6)
    d.rectangle([300, 820, 360, 1180], fill=(200, 190, 170), outline=INK, width=6); d.rectangle([720, 820, 780, 1180], fill=(200, 190, 170), outline=INK, width=6)
    d.rectangle([800, 900, 1020, 980], fill=WHITE, outline=INK, width=5)
    d.text((910, 940), "THELA MANA!", font=fnt("Poppins-Black.ttf", 30), fill=RED, anchor="mm")
    return im

@lru_cache(None)
def thela_img(special=False, kettle=True):
    """Hamid's small chai cart (original): wooden box on two wheels, kettle + cups, hand-painted sign."""
    s = SS; im = Image.new("RGBA", (440 * s, 420 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rectangle(P(20, 190, 420, 330), fill=(170, 115, 65), outline=INK, width=7 * s)
    for x in range(60, 420, 60): d.line(P(x, 194, x, 326), fill=(140, 92, 50), width=4 * s)
    d.rectangle(P(10, 170, 430, 198), fill=(130, 85, 45), outline=INK, width=6 * s)
    d.line(P(420, 230, 440, 200), fill=INK, width=10 * s)
    for cx in (100, 340):
        d.ellipse(P(cx - 48, 300, cx + 48, 396), fill=(40, 40, 46), outline=INK, width=6 * s); d.ellipse(P(cx - 14, 334, cx + 14, 362), fill=(170, 170, 180))
    sign = (230, 60, 70) if special else (40, 110, 70)
    d.rounded_rectangle(P(70, 218, 370, 300), radius=12 * s, fill=sign, outline=INK, width=5 * s)
    d.text(P(220, 246), "EXAM SPECIAL" if special else "HAMID CHAI", font=fnt("Anton-Regular.ttf", 34 * s), fill=YEL if special else WHITE, anchor="mm")
    d.text(P(220, 284), "1 CUP • Rs 30", font=fnt("Poppins-Black.ttf", 22 * s), fill=WHITE, anchor="mm")
    im = ssf(im)
    if kettle: paste_c(im, kettle_img(), 140, 120, 0.42)
    for k in range(4): paste_c(im, cup_img(), 270 + (k % 2) * 56, 140 - (k // 2) * 40, 0.62)
    return im
def thela(img, x, y, t, special=False, hot=True, kettle=True):
    paste_c(img, thela_img(special, kettle), x, y, 1.0)
    if hot: steam(img, x - 80, y - 120, t, 3, 0.55)
def hold_kettle(img, x, y, sc): paste_c(img, kettle_img(), x + 150 * sc, y + 190 * sc, sc * 0.55, rot=-6)
def hold_cups2(img, x, y, sc):
    paste_c(img, cup_img(), x + 140 * sc, y + 160 * sc, sc * 0.8); paste_c(img, cup_img(), x - 140 * sc, y + 160 * sc, sc * 0.8)
def hold_sign31(img, x, y, sc):
    c = Image.new("RGBA", (380, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.polygon([(6, 12), (374, 0), (370, 196), (0, 186)], fill=(205, 160, 105)); d.line([(6, 12), (374, 0), (370, 196), (0, 186), (6, 12)], fill=INK, width=6)
    d.text((190, 70), "EXAM SPECIAL", font=fnt("Anton-Regular.ttf", 50), fill=RED, anchor="mm")
    d.text((190, 140), "CHAI • Rs 30", font=fnt("Poppins-Black.ttf", 34), fill=INK, anchor="mm")
    d.line([(190, 196), (190, 200)], fill=INK, width=8)
    paste_c(img, c, x + 20 * sc, y - 340 * sc, sc * 0.95, rot=-5 + 3 * math.sin(t_glob[0] * 6))
t_glob = [0.0]
def walkers(img, t, y=1080, n=4, speed=260, sc=0.7):
    """Students walking past along the pavement (faceless, back/side view), left to right, ignoring him."""
    d = ImageDraw.Draw(img); cols = [(90, 140, 190), (200, 150, 90), (150, 110, 160), (120, 160, 110)]
    for j in range(n):
        x = ((t * speed + j * (W + 300) / n) % (W + 300)) - 150; bob = abs(math.sin(t * 8 + j)) * 8
        c = cols[j % 4]
        d.rounded_rectangle([x - 60 * sc, y - 60 * sc - bob, x + 60 * sc, y + 300 * sc - bob], radius=int(45 * sc), fill=c, outline=INK, width=5)
        d.ellipse([x - 50 * sc, y - 180 * sc - bob, x + 50 * sc, y - 70 * sc - bob], fill=(60, 45, 40), outline=INK, width=5)
        d.rectangle([x - 75 * sc, y - 20 * sc - bob, x - 50 * sc, y + 120 * sc - bob], fill=(60, 60, 140), outline=INK, width=4)   # backpack strap/bag

def sc_hook31(img, t, lt):
    img.alpha_composite(bg_street("dawn")); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 60 + int(30 * math.sin(t * 6)))))
    (v0,) = L("hook31")
    draw_char(img, "H", 300, 1040, t, "shock", 0.88, arms=(-150, 150) if t > 1.5 else (-20, 20))
    if t > 1.5:
        k = t - 1.5
        calendar_strip(img, W / 2, 330, 7, min(7, int(k * 5)), 1.0 * eob(k / 0.3), red_from=5)
        stamp(img, "Rs 30,000", 730, 620, k - 0.2, RED, -6, 110)
        zt = word_t(v0, "zero", v0["start"] + 2.6)
        if t > zt - 0.1: paste_c(img, pill("JEB: Rs 0", 64, WHITE, INK), 760, 860, eob((t - zt + 0.1) / 0.25), rot=4)

def sc_plan31(img, t, lt):
    img.alpha_composite(bg_rauf("day"))
    h2, h3, r4, h5 = L("plan31")
    rx = lerp(1350, 820, eo((t - r4["start"] + 0.4) / 0.6))
    rauf_in = t > r4["start"] - 0.4
    got = t > r4["end"] - 0.6
    draw_char(img, "H", 300 if rauf_in else W / 2, 1040, t, "det" if t < h3["start"] else ("happy" if t < h5["start"] else "shock"), 0.86,
              arms=(-20, 110) if not got else (-20, 20), hold=hold_book if t < r4["start"] else (hold_kettle if got else None))
    if rauf_in: draw_char(img, "R", rx, 980, t, "happy", 0.92, arms=(-20, -100) if not got else (-20, 20), hold=hold_kettle if not got else None, laugh=r4["start"] + 1.0 < t < r4["end"])
    if t < h3["start"]:
        k = t - h2["start"]
        paste_c(img, pill("30,000 ÷ 30 DIN =", 56, WHITE, INK), W / 2, 540, eob(k / 0.25), rot=-3)
        ht = word_t(h2, "hazaar", h2["start"] + 0.9)
        if t > ht - 0.1: paste_c(img, glow_text("Rs 1,000 ROZ!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 700, eob((t - ht + 0.1) / 0.2), rot=-3)
        wt = word_t(h2, "warna", h2["start"] + 2.3)
        if t > wt - 0.1: paste_c(img, pill("WARNA LAHORE!", 52, RED, WHITE), W / 2, 850, eob((t - wt + 0.1) / 0.2), rot=3)
    elif t < r4["start"]:
        k = t - h3["start"]
        paste_c(img, pill("PLAN:", 60, YEL), W / 2, 520, eob(k / 0.2), rot=-4)
        paste_c(img, bubble([("COLLEGE KE GATE PE", INK), ("CHAI!", RED)], 54, tail="left"), 620, 700, eob((k - 0.3) / 0.25))
        paste_c(img, emoji("☕", 120), 860, 700, eob((k - 0.7) / 0.25) * (1 + 0.06 * math.sin(t * 9)))
        paste_c(img, emoji("💡", 100), 160, 640, eob((k - 0.1) / 0.25))
    elif t < h5["start"]:
        k = t - r4["start"]
        paste_c(img, bubble([("KETLI LE JAO…", INK), ("DOODH TUMHARA!", RED)], 50, tail="right"), 620, 600, eob(k / 0.25))
        if k > 1.4: paste_c(img, emoji("😂", 90), 960, 640, eob((k - 1.4) / 0.25), rot=10 * math.sin(t * 8))
    else:
        k = t - h5["start"]
        paste_c(img, emoji("🥛", 140), W / 2 + 200, 560, eob(k / 0.25), rot=-6)
        paste_c(img, pill("DOODH: Rs 400", 58, WHITE, INK), W / 2, 720, eob((k - 0.2) / 0.25), rot=-3)
        ut = word_t(h5, "udhaar", h5["start"] + 1.8)
        if t > ut - 0.1: stamp(img, "UDHAAR!", W / 2 + 120, 870, t - ut + 0.1, RED, 6, 100)

def sc_gate31(img, t, lt):
    img.alpha_composite(bg_college())
    bt, g7, h8, h9 = L("gate31")
    moved = t > h8["start"]
    q = eo((t - g7["end"] + 0.3) / 0.6)
    tx = lerp(780, 860, q)
    hot = t < h9["start"]
    if moved: walkers(img, t, 1090, 4, 300, 0.72)
    thela(img, tx, 1240, t, False, hot)
    gx = 150
    guard_char(img, gx, 1000, t, 0.9, whistle=t < h8["start"], arm_up=t < h8["start"])
    hm = "shock" if t < h8["start"] else "sad"
    draw_char(img, "H", tx - 300, 1040, t, hm, 0.82, arms=(-20, 20) if t < h9["start"] else (-60, 60))
    if t < g7["start"]:
        stamp(img, "TRRRRR!", W / 2, 330, t - bt["start"], RED, -8, 140)
    elif t < h8["start"]:
        k = t - g7["start"]
        paste_c(img, pill("GUARD KI SEETI!", 54, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        yt = word_t(g7, "yahan", g7["start"] + 1.1)
        if t > yt - 0.1: paste_c(img, bubble([("YAHAN THELA", INK), ("MANA HAI!", RED)], 54, tail="left"), 420, 600, eob((t - yt + 0.1) / 0.2))
    elif t < h9["start"]:
        k = t - h8["start"]
        paste_c(img, pill("SADAK KE PAAR…", 54, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        nt = word_t(h8, "koi", h8["start"] + 1.1)
        if t > nt - 0.1: paste_c(img, glow_text("0 CUP!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 400, eob((t - nt + 0.1) / 0.2), rot=-3)
    else:
        k = t - h9["start"]
        clock(img, 940, 400, 7.75)
        paste_c(img, pill("7:45 • CLASS 8 BAJE", 50, RED, WHITE), W / 2, 230, eob(k / 0.2), rot=-3)
        ct = word_t(h9, "thandi", h9["start"] + 1.6)
        if t > ct - 0.1: paste_c(img, glow_text("CHAI THANDI!", "Anton-Regular.ttf", 120, (150, 210, 255), (40, 90, 200)), W / 2, 420, eob((t - ct + 0.1) / 0.2), rot=-3)
        mt = word_t(h9, "main", h9["start"] + 2.6)
        if t > mt - 0.1:
            paste_c(img, emoji("🥶", 120), tx - 120, 820, eob((t - mt + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 30)))
            paste_c(img, pill("MAIN BHI!", 50, WHITE, INK), W / 2 + 160, 540, eob((t - mt) / 0.2), rot=5)

def sc_sell31(img, t, lt):
    img.alpha_composite(bg_college())
    l10, l11, bt, h13, h14, h15, h16 = L("sell31")
    t_glob[0] = t
    rush = t > bt["start"]
    tx = 840
    if rush:   # queue of students sliding in
        q = eo((t - bt["start"]) / 0.5)
        waiting_people(img, t, 5, lerp(-300, 300, q), lerp(0, 640, q), 1130, 0.62, seed=31)
    lx = lerp(-200, 560, eo((t - l10["start"]) / 0.5)) if not rush else 120
    if rush: lx = lerp(560, 190, eo((t - bt["start"]) / 0.4))
    draw_char(img, "L", lx, 1060, t, "happy", 0.78, arms=(-20, -150), hold=hold_sign31)
    draw_char(img, "H", tx, 980, t, "shock" if t < l11["end"] else "happy", 0.78, arms=(-20, 20) if t < h13["start"] else (-20, -60 + 30 * math.sin(t * 10)), laugh=t > h16["start"])
    thela(img, tx, 1290, t, True, True)
    if t > h13["start"] + 0.9:
        gq = eo((t - h13["start"] - 0.9) / 0.6)
        guard_char(img, lerp(-150, 520, gq) if t < h16["start"] else 520, 1020, t, 0.86) if t < h14["start"] else draw_char(img, "X", 520, 1020, t, "happy", 0.86, arms=(-60, 60), hold=hold_cups2)
    if t < l11["start"]:
        k = t - l10["start"]
        paste_c(img, bubble([("RUKO!", RED), ("SCHEME NO. 12!", INK)], 54, tail="left"), 520, 330, eob(k / 0.2))
        paste_c(img, emoji("😏", 90), 160, 620, eob((k - 0.3) / 0.25))
    elif t < bt["start"]:
        k = t - l11["start"]
        paste_c(img, glow_text("EXAM SPECIAL CHAI!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 280, eob(k / 0.2), rot=-3)
        st = word_t(l11, "ek", l11["start"] + 1.5)
        if t > st - 0.1:
            paste_c(img, pill("1 CUP = POORA SYLLABUS", 50, WHITE, (40, 90, 200)), W / 2, 450, eob((t - st + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("📚", 90), 960, 300, eob((t - st) / 0.25), rot=8)
    elif t < h13["start"]:
        stamp(img, "RUSH!", W / 2, 300, t - bt["start"], RED, -6, 140)
    elif t < h14["start"]:
        k = t - h13["start"]
        paste_c(img, pill("LINE LAG GAYI!", 60, GRN, WHITE), W / 2, 260, eob(k / 0.2), rot=-3)
        for j in range(5):
            qq = (k * 1.2 + j * 0.2) % 1
            paste_c(img, cup_img(), tx - 40 + j * 20, 1100 - qq * 500, 0.8 * (1 - qq * 0.3), rot=qq * 90)
    elif t < h15["start"]:
        k = t - h14["start"]
        paste_c(img, bubble([("KISI KO", INK), ("MAT BATANA!", RED)], 52, tail="left"), 560, 360, eob(k / 0.2))
        mt = word_t(h14, "kisi", h14["start"] + 1.4)
        if t > mt - 0.1: paste_c(img, emoji("🤫", 110), 660, 680, eob((t - mt + 0.1) / 0.25))
    elif t < h16["start"]:
        k = t - h15["start"]
        n = min(40, int(eo(k / 1.2) * 40))
        paste_c(img, glow_text(f"{n} CUP!", "Anton-Regular.ttf", 140, YEL, (255, 120, 40)), W / 2, 280, eob(k / 0.2), rot=-3)
        pt = word_t(h15, "doodh", h15["start"] + 1.0)
        if t > pt - 0.1: paste_c(img, pill("Rs 1,200 − Rs 400 DOODH", 46, WHITE, INK), W / 2, 450, eob((t - pt + 0.1) / 0.2), rot=2)
        at = word_t(h15, "aath", h15["start"] + 2.6)
        if t > at - 0.1:
            stamp(img, "= Rs 800!", W / 2 + 120, 640, t - at + 0.1, GRN, -5, 110)
    else:
        kk = t - h16["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 500, 0.9, rot=q * 200)

def sc_cliff31(img, t, lt):
    img.alpha_composite(bg_college())
    v1, v2, ol = L("cliff31")
    red = t > v2["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    thela(img, 860, 1260, t, True, False)
    draw_char(img, "H", 300, 1040, t, "happy" if t < v1["start"] + 1.2 else "shock", 0.85, arms=(-20, 110), hold=hold_phone)
    pt = v1["start"] + 1.2
    rows = [("KAL SE DUTY:", INK), ("SUBAH 8 BAJE!", RED), ("LATE = CHHUTTI", RED)]
    if not red:
        paste_c(img, pill("CLASS KE BAAD…", 52, WHITE, INK), W / 2, 230, eob((t - v1["start"]) / 0.3), rot=-3)
        if t > pt: paste_c(img, phone_card("OFFICE", rows, pt + 0.3, t, (40, 90, 200), 600), 700, 640, eob((t - pt) / 0.3) * 0.92, rot=3)
    else:
        k = t - v2["start"]
        paste_c(img, phone_card("OFFICE", rows, -9, t, (40, 90, 200), 600), 700, 560, 0.75, rot=3)
        ct = word_t(v2, "college", v2["start"] + 2.0)
        for j, (txt, e, col, w_) in enumerate((("COLLEGE 8:00", "📚", (40, 90, 200), "college"), ("CHAI 7:00", "☕", (40, 140, 90), "chai"), ("DUTY 8:00", "🛵", RED, "kal"))):
            wt = word_t(v2, w_, v2["start"] + 0.2 + j * 1.0) if w_ != "kal" else v2["start"] + 0.2
            if t > wt - 0.1:
                px, py = [(270, 820), (830, 820), (W / 2, 220)][j]; kk = eob((t - wt + 0.1) / 0.2)
                paste_c(img, pill(txt, 48, col, WHITE), px, py, kk, rot=(-4, 4, -3)[j]); paste_c(img, emoji(e, 70), px, py - 85, kk)
        clock(img, 880, 1120, 8.0)


# ======================= Day 32: Ek Hamid, Do Jagah (duty at 8 = class at 8; chai at 6:30 - college empty, only 10 cups (+Rs 300);
# Bilal's Scheme 13: he sits in Hamid's class as "Hamid"; Hamid's first order = naashta for Room 3, City College = his own class;
# sir asks "tum Hamid ho?" - Bilal: "aaj thoda mota lag raha hoon"; the real Hamid holds sir's breakfast; truth -> "shaam ki class mein aao";
# tip Rs 100 -> Rs 1,200; cliffhanger: evening batch 6 PM, first bench - Sadia: "Tum? Mera petrol kab doge?")
@lru_cache(None)
def bg_class32(evening=False):
    im = bg_hall().copy(); d = ImageDraw.Draw(im)
    d.rectangle([307, 237, 993, 553], fill=(40, 70, 55))
    d.text((650, 320), "BBA • ROOM 3", font=fnt("Anton-Regular.ttf", 70), fill=WHITE, anchor="mm")
    d.text((650, 420), "EVENING BATCH" if evening else "MORNING BATCH", font=fnt("Poppins-Black.ttf", 40), fill=YEL, anchor="mm")
    d.text((650, 500), "6:00 PM" if evening else "8:00 AM", font=fnt("Poppins-Black.ttf", 34), fill=(200, 230, 210), anchor="mm")
    if evening:
        d.rectangle([48, 308, 232, 692], fill=(40, 50, 110)); d.line([(140, 300), (140, 700)], fill=INK, width=6); d.line([(40, 500), (240, 500)], fill=INK, width=6)
        d.ellipse([170, 330, 220, 380], fill=(250, 240, 200))
    # classroom door on the right
    d.rectangle([1010, 600, 1080, 1180], fill=(130, 85, 50), outline=INK, width=6)
    return im
@lru_cache(None)
def naashta_img():
    """Delivery breakfast box (original): kraft box, red TEZ sticker, a paratha peeking out."""
    s = SS; im = Image.new("RGBA", (240 * s, 200 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.chord(P(40, 10, 200, 110), 180, 360, fill=(235, 190, 110), outline=INK, width=5 * s)
    for (x, y) in ((80, 40), (120, 30), (160, 45)): d.ellipse(P(x - 8, y - 6, x + 8, y + 6), fill=(190, 130, 60))
    d.rounded_rectangle(P(10, 60, 230, 190), radius=12 * s, fill=(196, 150, 96), outline=INK, width=6 * s)
    d.rounded_rectangle(P(60, 96, 180, 156), radius=10 * s, fill=(230, 60, 70), outline=INK, width=4 * s)
    d.text(P(120, 126), "TEZ", font=fnt("Anton-Regular.ttf", 40 * s), fill=WHITE, anchor="mm")
    return ssf(im)
def hold_naashta(img, x, y, sc): paste_c(img, naashta_img(), x + 150 * sc, y + 190 * sc, sc * 0.85, rot=-6)
def seat_char(img, who, x, y, t, mood, sc=0.78, arms=(-20, 20), laugh=False, hold=None):
    """A student sitting at the front desk: character drawn, desk in front hides the legs."""
    draw_char(img, who, x, y, t, mood, sc, arms=arms, laugh=laugh, hold=hold)
    d = ImageDraw.Draw(img)
    d.rectangle([x - 260, y + 330 * sc, x + 260, y + 330 * sc + 70], fill=(170, 115, 70), outline=INK, width=7)
    d.rectangle([x - 230, y + 330 * sc + 70, x - 200, 1500], fill=(120, 80, 50), outline=INK, width=5)
    d.rectangle([x + 200, y + 330 * sc + 70, x + 230, 1500], fill=(120, 80, 50), outline=INK, width=5)

def sc_hook32(img, t, lt):
    img.alpha_composite(bg_street("dawn")); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    (v0,) = L("hook32")
    d = ImageDraw.Draw(img); d.line([(540, 200), (540, 1400)], fill=WHITE, width=10)
    paste_c(img, pill("DUTY", 70, RED, WHITE), 270, 300, eob((t - 0.3) / 0.3), rot=-4)
    paste_c(img, pill("CLASS", 70, (40, 90, 160), WHITE), 810, 300, eob((t - 1.1) / 0.3), rot=4)
    clock(img, 270, 520, 8.0); clock(img, 810, 520, 8.0)
    paste_c(img, bike_img(True, True), 270, 820, 0.45 * eob((t - 0.4) / 0.3)); paste_c(img, emoji("📚", 120), 810, 760, eob((t - 1.2) / 0.3))
    sw = 40 * math.sin(t * 7) if t > 1.6 else 0
    draw_char(img, "H", 540 + sw, 1030, t, "shock", 0.9, arms=(-120, 120) if t > 1.5 else (-20, 20))
    kt = word_t(v0, "kahan", v0["start"] + 2.6)
    if t > kt - 0.15: paste_c(img, glow_text("JAAUN KAHAN?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 1330, eob((t - kt + 0.15) / 0.25) * (1 + 0.03 * math.sin(t * 14)), rot=-3)

def sc_chai32(img, t, lt):
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (255, 170, 90, 40)))   # early dawn light
    h2, h3, l4, h5 = L("chai32")
    t_glob[0] = t
    tx = 840
    thela(img, tx, 1290, t, False, True)
    bil = t > l4["start"] - 0.3
    lx = lerp(-250, 260, eo((t - l4["start"] + 0.3) / 0.5))
    hm = "det" if t < h3["start"] else ("sad" if t < l4["start"] else ("happy" if t < h5["start"] else "shock"))
    draw_char(img, "H", tx, 980, t, hm, 0.78, arms=(-20, 20) if t < h5["start"] else (-120, 120))
    if bil: draw_char(img, "L", lx, 1040, t, "happy", 0.82, arms=(-20, -140), hold=hold_book, laugh=t > h5["start"])
    if t < h3["start"]:
        k = t - h2["start"]
        clock(img, 180, 420, 6.5)
        paste_c(img, pill("6:30 AM", 56, YEL), 180, 600, eob(k / 0.25), rot=-4)
        paste_c(img, bubble([("DUTY SE PEHLE", INK), ("CHAI!", RED)], 54, tail="right"), 640, 380, eob((k - 0.4) / 0.25))
    elif t < l4["start"]:
        k = t - h3["start"]
        paste_c(img, pill("COLLEGE KHAALI…", 56, WHITE, INK), W / 2, 260, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("🦗", 90), 300, 1000, eob((k - 0.3) / 0.25), rot=8 * math.sin(t * 9))
        ct = word_t(h3, "das", h3["start"] + 1.6)
        if t > ct - 0.1:
            paste_c(img, glow_text("SIRF 10 CUP!", "Anton-Regular.ttf", 130, WHITE, (230, 60, 70)), W / 2, 430, eob((t - ct + 0.1) / 0.2), rot=-3)
            paste_c(img, pill("+Rs 300", 52, GRN, WHITE), W / 2, 590, eob((t - ct - 0.3) / 0.2), rot=3)
    elif t < h5["start"]:
        k = t - l4["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 13", 50, (255, 130, 40), WHITE), W / 2, 240, eob(k / 0.25), rot=-3)
        st = word_t(l4, "teri", l4["start"] + 1.0)
        if t > st - 0.1: paste_c(img, bubble([("TERI CLASS MEIN", INK), ("MAIN BAITHUNGA!", RED)], 52, tail="left"), 560, 450, eob((t - st + 0.1) / 0.2))
        if k > 1.6: paste_c(img, emoji("😎", 100), 130, 700, eob((k - 1.6) / 0.25))
    else:
        k = t - h5["start"]
        paste_c(img, glow_text("BILAL…", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 300, eob(k / 0.2), rot=-4)
        bt = word_t(h5, "bba", h5["start"] + 0.9)
        if t > bt - 0.1:
            paste_c(img, glow_text("AUR BBA?!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 460, eob((t - bt + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🤦", 110), 960, 700, eob((t - bt) / 0.25), rot=-8)

def sc_office32(img, t, lt):
    img.alpha_composite(bg_office())
    bt, h7, h8 = L("office32")
    if t < h7["start"]:
        k = t - bt["start"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 500, 1350); img.alpha_composite(lay)
        ride_who(img, "H", lerp(-200, 560, eo(k / 0.5)), 1240, t, "det", 0.9, tilt=-4, helmet=True)
        stamp(img, "7:59!", W / 2, 620, k, RED, -6, 130)
        dust(img, lerp(-300, 400, eo(k / 0.5)), 1330, t, 3)
        return
    got = t > h8["start"]
    draw_char(img, "M", 800, 980, t, "det", 0.88, arms=(-20, 20), hold=clipboard)
    draw_char(img, "H", 300, 1000, t, "det" if not got else "shock", 0.86, arms=(-20, 110), hold=hold_phone)
    if not got:
        k = t - h7["start"]
        clock(img, 900, 560, 8.0)
        paste_c(img, pill("8:00 AM • DUTY", 56, RED, WHITE), W / 2, 260, eob(k / 0.2), rot=-3)
        ot = word_t(h7, "order", h7["start"] + 1.5)
        if t > ot - 0.1: paste_c(img, emoji("📳", 100), 470, 940, eob((t - ot + 0.1) / 0.2), rot=12 * math.sin(t * 30))
    else:
        k = t - h8["start"]
        rows = [("NAASHTA • 1 BOX", INK), ("CITY COLLEGE", (40, 90, 200)), ("ROOM NO. 3", RED)]
        paste_c(img, phone_card("NEW ORDER", rows, h8["start"] + 0.2, t, (230, 60, 70), 600), 640, 560, eob(k / 0.25) * 0.92, rot=3)
        rt = word_t(h8, "teen", h8["start"] + 2.2)
        if t > rt - 0.1:
            paste_c(img, glow_text("MERI CLASS?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 220, eob((t - rt + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😳", 100), 170, 760, eob((t - rt) / 0.25))

def sc_class32(img, t, lt):
    img.alpha_composite(bg_class32(False))
    h9, h10, l11, bt, h13 = L("class32")
    t_glob[0] = t
    # sir at the board, Bilal in Hamid's front seat, the real Hamid at the door (right) with sir's breakfast
    pm = "det" if t < l11["start"] else ("shock" if t < bt["start"] else "happy")
    draw_char(img, "P", 560, 820, t, pm, 0.72, arms=(-20, -120) if h10["start"] < t < l11["start"] else (-20, 20), laugh=bt["start"] < t < h13["start"])
    seat_char(img, "L", 320, 1010, t, "happy" if t < h10["start"] else "shock", 0.76, arms=(-20, 20) if t < l11["start"] else (-140, 20), hold=hold_book if t < l11["start"] else None)
    hx = lerp(1250, 900, eo((t - h9["start"]) / 0.5))
    draw_char(img, "H", hx, 1000, t, "shock", 0.82, arms=(-20, 110), hold=hold_naashta)
    if t < h10["start"]:
        k = t - h9["start"]
        paste_c(img, pill("ROOM 3 • DARWAZA KHOLA…", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        st = word_t(h9, "bilal", h9["start"] + 1.3)
        if t > st - 0.1:
            paste_c(img, glow_text("MERI SEAT PE!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 610, eob((t - st + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("👇", 100), 320, 820, eob((t - st) / 0.25) * (1 + 0.08 * math.sin(t * 10)))
    elif t < l11["start"]:
        k = t - h10["start"]
        paste_c(img, bubble([("TUM", INK), ("HAMID HO?", RED)], 56, tail="left"), 760, 640, eob((k - 0.3) / 0.2))
        paste_c(img, emoji("🧐", 90), 560, 600, eob(k / 0.25))
    elif t < bt["start"]:
        k = t - l11["start"]
        paste_c(img, bubble([("JI SIR… AAJ THODA", INK), ("MOTA LAG RAHA HOON!", RED)], 48, tail="left"), 600, 560, eob(k / 0.2))
        paste_c(img, emoji("😅", 100), 130, 820, eob((k - 0.4) / 0.25) * (1 + 0.05 * math.sin(t * 20)))
    elif t < h13["start"]:
        k = t - bt["start"]
        stamp(img, "HAHAHA!", W / 2, 380, k, (255, 130, 40), -6, 140)
        for j in range(7):
            q = (k * 1.4 + j * 0.15) % 1
            paste_c(img, emoji("😂", 60), 140 + j * 130, 900 - q * 300, 0.9, alpha=1 - q)
    else:
        k = t - h13["start"]
        paste_c(img, pill("ASLI HAMID", 56, GRN, WHITE), 840, 600, eob(k / 0.2), rot=4)
        paste_c(img, emoji("👇", 80), 900, 710, eob((k - 0.1) / 0.2) * (1 + 0.08 * math.sin(t * 10)))
        nt = word_t(h13, "naashta", h13["start"] + 2.0)
        if t > nt - 0.1:
            paste_c(img, glow_text("SIR KA NAASHTA!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 260, eob((t - nt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("😬", 90), 1000, 840, eob((t - nt) / 0.25))

def sc_sir32(img, t, lt):
    img.alpha_composite(bg_class32(False))
    h14, h15, h16 = L("sir32")
    t_glob[0] = t
    tip = t > h16["start"]
    seat_char(img, "L", 230, 1060, t, "happy" if t > h15["start"] else "sad", 0.66, arms=(-20, 20), laugh=tip)
    draw_char(img, "P", 760, 900, t, "det" if t < h15["start"] else "happy", 0.82, arms=(-20, 20) if t < h15["start"] else (-20, -110), hold=hold_naashta if t > h15["start"] else None)
    draw_char(img, "H", 470, 980, t, "det" if t < h15["start"] else ("happy" if not tip else "happy"), 0.84,
              arms=(-20, 110) if t < h15["start"] else ((-20, 20) if not tip else (-20, 110)), hold=hold_naashta if t < h15["start"] else (hold_notes100 if tip else None), laugh=tip)
    if t < h15["start"]:
        k = t - h14["start"]
        paste_c(img, pill("SACH BATAYA:", 54, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        ct = word_t(h14, "chai", h14["start"] + 1.4); dt_ = word_t(h14, "duty", h14["start"] + 2.6)
        if t > ct - 0.1: paste_c(img, pill("SUBAH: CHAI", 50, (40, 140, 90), WHITE), 330, 400, eob((t - ct + 0.1) / 0.2), rot=-4); paste_c(img, emoji("☕", 70), 330, 300, eob((t - ct) / 0.2))
        if t > dt_ - 0.1: paste_c(img, pill("DIN: DUTY", 50, RED, WHITE), 780, 400, eob((t - dt_ + 0.1) / 0.2), rot=4)
        if t > dt_ - 0.1: paste_c(img, emoji("🛵", 70), 780, 300, eob((t - dt_) / 0.2))
    elif t < h16["start"]:
        k = t - h15["start"]
        paste_c(img, bubble([("TOH SHAAM KI", INK), ("CLASS MEIN AAO!", RED)], 54, tail="right"), 600, 360, eob(k / 0.2))
        st = word_t(h15, "shaam", h15["start"] + 1.2)
        if t > st - 0.1: paste_c(img, pill("EVENING BATCH • 6 PM", 48, GRN, WHITE), W / 2, 600, eob((t - st + 0.1) / 0.2) * (1 + 0.04 * math.sin(t * 9)), rot=-3)
        if k > 1.6: paste_c(img, emoji("🙏", 90), 300, 760, eob((k - 1.6) / 0.25))
    else:
        k = t - h16["start"]
        stamp(img, "+Rs 100 TIP", W / 2, 260, k, GRN, -5, 110)
        at = word_t(h16, "aaj", h16["start"] + 1.4)
        if t > at - 0.1:
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 450, eob((t - at + 0.1) / 0.25), rot=-3)
            for j in range(8):
                q = ((t - at) * 0.8 + j * 0.13) % 1
                paste_c(img, emoji(["⭐", "☕"][j % 2], 56), 120 + j * 120, 560 + q * 400, 0.9, rot=q * 200)

def sc_cliff32(img, t, lt):
    img.alpha_composite(bg_class32(True))
    v1, s2, ol = L("cliff32")
    t_glob[0] = t
    # spotlight on the first bench
    spot = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(spot).ellipse([60, 700, 640, 1500], fill=(255, 230, 160, 90))
    img.alpha_composite(spot.filter(ImageFilter.GaussianBlur(60)))
    sk = eo((t - v1["start"] - 1.8) / 0.5)
    if sk > 0: seat_char(img, "S", 330, 1010, t, "happy" if t < s2["start"] else "det", 0.76, arms=(-20, 20) if t < s2["start"] else (-20, -120))
    hx = lerp(1250, 860, eo((t - v1["start"]) / 0.6))
    draw_char(img, "H", hx, 1000, t, "happy" if t < v1["start"] + 2.0 else "shock", 0.82, arms=(-20, 110), hold=hold_book)
    if t < s2["start"]:
        k = t - v1["start"]
        paste_c(img, pill("6:00 PM • NAYI CLASS", 52, (40, 90, 200), WHITE), W / 2, 220, eob(k / 0.2), rot=-3)
        bt = word_t(v1, "bench", v1["start"] + 2.6)
        if t > bt - 0.1: paste_c(img, pill("PEHLI BENCH…", 52, WHITE, INK), 330, 640, eob((t - bt + 0.1) / 0.2), rot=-4)
    else:
        k = t - s2["start"]
        paste_c(img, glow_text("SADIA?!", "Anton-Regular.ttf", 150, (255, 150, 200), (220, 70, 140)), W / 2, 260, eob(k / 0.2), rot=-4)
        pt = word_t(s2, "petrol", s2["start"] + 0.8)
        if t > pt - 0.1:
            paste_c(img, bubble([("MERA PETROL", INK), ("KAB DOGE?", RED)], 52, tail="left"), 600, 520, eob((t - pt + 0.1) / 0.2))
            paste_c(img, pill("UDHAAR: Rs 400 + 1 LITRE", 44, RED, WHITE), W / 2, 760, eob((t - pt - 0.3) / 0.2), rot=3)
            paste_c(img, emoji("⛽", 80), 960, 640, eob((t - pt) / 0.25), rot=8)
        if k > 0.4: paste_c(img, emoji("💓", 80), hx + 120, 820, eob((k - 0.4) / 0.25) * (1 + 0.12 * abs(math.sin(t * 8))))


# ======================= Day 33: Petrol Ka Hisaab (Sadia in the evening class: "mera petrol… aaj hi!"; Hamid offers to drop her home;
# Ghafoor's bike dies halfway - "petrol chor… phir se?!"; Bilal's Rs 100 "sasta petrol" bottle = Ammi's water bottle; they push 2 km together,
# Sadia also works days; at the pump Hamid pays Rs 400 + 1 litre (Rs 300) -> Rs 400 left; Sadia: "kal se chai mein partner?";
# cliffhanger: Ammi's video call - "Hamid! Yeh larki kaun hai?!")
def ride_pillion(img, x, y, t, hm="det", sm="happy", sc=1.0, tilt=0.0, bounce=True, s_arms=(40, 20), s_laugh=False):
    """Hamid riding Ghafoor's bike (no delivery box) with Sadia sitting behind him; (x, y) = bike centre."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bob = math.sin(t * 22) * 4 * sc if bounce else 0
    draw_char(lay, "S", x - 215 * sc, y - 300 * sc + bob, t, sm, 0.74 * sc, arms=s_arms, laugh=s_laugh)
    draw_char(lay, "H", x - 60 * sc, y - 310 * sc + bob, t, hm, 0.78 * sc, arms=(70, 38))
    paste_c(lay, bike_img(True, False), x, y + bob * 0.4, sc)
    if tilt: lay = lay.rotate(tilt, Image.BICUBIC, center=(x, y))
    img.alpha_composite(lay)
@lru_cache(None)
def bg_pump33():
    """Night petrol pump (original, no real brand): canopy, pillars, lit forecourt."""
    im = bg_road("night").copy(); d = ImageDraw.Draw(im)
    d.rectangle([0, 1180, W, H], fill=(92, 92, 100)); d.rectangle([0, 1170, W, 1190], fill=(190, 190, 180))
    for x in (120, 960): d.rectangle([x - 26, 470, x + 26, 1180], fill=(235, 235, 240), outline=INK, width=6)
    d.rectangle([0, 360, W, 480], fill=(30, 140, 90), outline=INK, width=8); d.rectangle([0, 470, W, 492], fill=(255, 210, 60), outline=INK, width=4)
    d.text((W / 2, 420), "SHAHRAH PETROL • 24 GHANTE", font=fnt("Anton-Regular.ttf", 64), fill=WHITE, anchor="mm")
    for k in range(5): d.rectangle([80 + k * 210, 492, 200 + k * 210, 506], fill=(255, 250, 220))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(glow).polygon([(0, 506), (W, 506), (W + 300, 1500), (-300, 1500)], fill=(255, 245, 200, 60))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(30)))
    return im
def dispenser33(img, x, y, rs, ltr):
    """Fuel dispenser: (x, y) = bottom centre; rs / ltr shown on the display."""
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - 130, y - 520, x + 130, y], radius=20, fill=(240, 240, 235), outline=INK, width=7)
    d.rectangle([x - 130, y - 520, x + 130, y - 450], fill=(30, 140, 90), outline=INK, width=6)
    d.text((x, y - 485), "PETROL", font=fnt("Anton-Regular.ttf", 44), fill=WHITE, anchor="mm")
    d.rounded_rectangle([x - 105, y - 430, x + 105, y - 250], radius=10, fill=(20, 24, 30), outline=INK, width=5)
    d.text((x - 90, y - 395), "Rs", font=fnt("Poppins-Black.ttf", 26), fill=(200, 200, 200), anchor="lm")
    d.text((x + 92, y - 385), f"{rs:,.0f}", font=fnt("Anton-Regular.ttf", 64), fill=(255, 90, 60), anchor="rm")
    d.text((x - 90, y - 300), "LTR", font=fnt("Poppins-Black.ttf", 24), fill=(200, 200, 200), anchor="lm")
    d.text((x + 92, y - 295), f"{ltr:.2f}", font=fnt("Anton-Regular.ttf", 54), fill=(120, 255, 140), anchor="rm")
    d.rounded_rectangle([x + 60, y - 220, x + 110, y - 120], radius=10, fill=(40, 40, 45), outline=INK, width=4)   # nozzle holder
    d.arc([x + 40, y - 200, x + 260, y + 60], 180, 300, fill=INK, width=10)   # hose
def hold_bottle_r(img, x, y, sc): paste_c(img, petrol_bottle(), x + 150 * sc, y + 170 * sc, sc, rot=-10)

def sc_hook33(img, t, lt):
    img.alpha_composite(bg_road("night")); img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (v0,) = L("hook33")
    jit = 3 * math.sin(t * 30) * max(0, 1 - lt / 0.8)
    ride_pillion(img, 600, 1330, t, "shock", "det" if t < 2.0 else "shock", 0.95, tilt=jit, bounce=False)
    paste_c(img, emoji("💨", 100), 220, 1380, 1.0, alpha=max(0, 1 - lt / 1.2))
    fuel_gauge(img, 200, 300, 0.02 * abs(math.sin(t * 20)))
    pt = word_t(v0, "peeche", v0["start"] + 1.4)
    if t > pt - 0.1:
        k = t - pt + 0.1
        paste_c(img, glow_text("PEECHE SADIA!", "Anton-Regular.ttf", 120, (255, 150, 200), (220, 70, 140)), W / 2, 560, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("👇", 100), 400, 760, eob((k - 0.1) / 0.2) * (1 + 0.08 * math.sin(t * 10)))
        paste_c(img, emoji("😳", 100), 860, 760, eob((k - 0.3) / 0.25))

def sc_class33(img, t, lt):
    img.alpha_composite(bg_class32(True))
    s1, h2 = L("class33")
    seat_char(img, "S", 330, 1010, t, "happy", 0.76, arms=(-20, -120) if t < h2["start"] else (-20, 20), laugh=t > h2["start"] + 1.0)
    draw_char(img, "H", 840, 1000, t, "shock" if t < h2["start"] else "happy", 0.82, arms=(-20, 110) if t < h2["start"] else (-20, -120), hold=hold_book if t < h2["start"] else None)
    if t < h2["start"]:
        k = t - s1["start"]
        paste_c(img, pill("6:00 PM • EVENING BATCH", 46, (40, 90, 200), WHITE), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, bubble([("MERA PETROL…", INK), ("AAJ HI!", RED)], 56, tail="left"), 560, 470, eob((k - 0.2) / 0.2))
        pt = word_t(s1, "aaj", s1["start"] + 1.6)
        if t > pt - 0.1: paste_c(img, pill("UDHAAR: Rs 400 + 1 LITRE", 46, RED, WHITE), W / 2, 700, eob((t - pt + 0.1) / 0.2) * (1 + 0.03 * math.sin(t * 12)), rot=3)
    else:
        k = t - h2["start"]
        paste_c(img, pill("UDHAAR: Rs 400 + 1 LITRE", 46, RED, WHITE), W / 2, 220, 1.0, rot=3)
        paste_c(img, bubble([("CHALO, GHAR", INK), ("CHHOD DETA HOON!", (40, 140, 80))], 52, tail="right"), 600, 470, eob(k / 0.2))
        if k > 1.2: paste_c(img, emoji("😎", 100), 960, 720, eob((k - 1.2) / 0.25), rot=-6)
        if k > 1.6: paste_c(img, emoji("🏍️", 100), 150, 720, eob((k - 1.6) / 0.25))

def sc_ride33(img, t, lt):
    img.alpha_composite(bg_road("night"))
    h4, bt, s6 = L("ride33")
    bd = word_t(h4, "band", h4["start"] + 2.6)
    moving = t < bd
    x = 560 if not moving else lerp(1300, 560, eo((t - h4["start"]) / 0.8))
    if moving: speedlines(img, t, 8)
    ph = word_t(h4, "phat", h4["start"] + 1.2)
    jerk = 3 * math.sin(t * 40) if ph < t < bd + 0.3 else 0
    ride_pillion(img, x, 1330, t, "happy" if t < ph else ("shock" if t < s6["start"] else "sad"), "happy" if t < bd else ("shock" if t < s6["start"] else "happy"),
                 0.95, tilt=jerk, bounce=moving, s_laugh=t > s6["start"], s_arms=(40, 20) if t < s6["start"] else (40, -120))
    if t < bt["start"]:
        k = t - h4["start"]
        paste_c(img, pill("8:30 PM • GHAR KA RAASTA", 46, WHITE, INK), W / 2, 240, eob(k / 0.25), rot=-3)
        if t > ph - 0.1:
            for j in range(2):
                q = ((t - ph) * 1.8 + j * 0.5) % 1
                paste_c(img, emoji("💨", 80), x - 330 - q * 160, 1370 - q * 60, 1.0, alpha=1 - q)
            paste_c(img, glow_text("PHAT… PHAT…", "Anton-Regular.ttf", 110, WHITE, (90, 90, 110)), W / 2, 520, eob((t - ph + 0.1) / 0.2), rot=-4 + 3 * math.sin(t * 20))
    elif t < s6["start"]:
        k = t - bt["start"]
        stamp(img, "BAND!", W / 2, 420, k, RED, -8, 170)
        fuel_gauge(img, 880, 680, 0.0)
    else:
        k = t - s6["start"]
        fuel_gauge(img, 880, 680, 0.0)
        paste_c(img, bubble([("PETROL CHOR…", (220, 70, 140)), ("PHIR SE?!", INK)], 56, tail="left"), 460, 450, eob(k / 0.2))
        if k > 0.8: paste_c(img, emoji("😂", 90), 200, 760, eob((k - 0.8) / 0.25) * (1 + 0.05 * math.sin(t * 20)))
        if k > 1.0: paste_c(img, emoji("🫣", 90), 700, 800, eob((k - 1.0) / 0.25))

def sc_bilal33(img, t, lt):
    img.alpha_composite(bg_road("night"))
    h7, l8, h9, l10 = L("bilal33")
    paste_c(img, bike_img(True, False), 380, 1340, 0.5)
    draw_char(img, "S", 140, 1020, t, "happy" if t < h9["start"] else "happy", 0.7, arms=(-20, 20) if t < l10["start"] else (-20, -120), laugh=t > l10["start"] + 0.4)
    pour = h9["start"] - 0.1 < t < word_t(h9, "khaansi", h9["start"] + 1.2)
    lx = lerp(1300, 880, eo((t - h7["start"] - 0.3) / 0.5))
    draw_char(img, "L", lx, 1030, t, "happy" if t < h9["start"] else ("shock" if t < l10["start"] else "sad"), 0.8,
              arms=(-20, -140) if t < h9["start"] else (-20, 20), hold=hold_bottle if t < h9["start"] else None)
    hm = "shock" if t < l8["start"] else ("happy" if t < h9["start"] else ("shock" if t < l10["start"] else "sad"))
    draw_char(img, "H", 600, 1010, t, hm, 0.8, arms=(-20, 20) if not pour else (-20, -60), hold=hold_bottle if pour else None)
    if pour: paste_c(img, petrol_bottle(), 430, 1180, 0.9, rot=120)
    if t < l8["start"]:
        k = t - h7["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 14", 50, (255, 130, 40), WHITE), W / 2, 240, eob(k / 0.25), rot=-3)
        if k > 0.6: paste_c(img, emoji("🍾", 80), lx, 760, eob((k - 0.6) / 0.25))
    elif t < h9["start"]:
        k = t - l8["start"]
        paste_c(img, bubble([("SASTA PETROL!", RED), ("SIRF Rs 100!", INK)], 54, tail="right"), 640, 460, eob(k / 0.2))
        st = word_t(l8, "sau", l8["start"] + 1.4)
        if t > st - 0.1: paste_c(img, pill("-Rs 100", 56, RED, WHITE), 600, 700, eob((t - st + 0.1) / 0.2), rot=3)
    elif t < l10["start"]:
        k = t - h9["start"]
        kt = word_t(h9, "khaansi", h9["start"] + 1.2); pt = word_t(h9, "paani", h9["start"] + 2.6)
        if t > kt - 0.1:
            for j in range(3):
                q = ((t - kt) * 1.6 + j * 0.33) % 1
                paste_c(img, emoji("💨", 70), 220 - q * 120, 1360 - q * 100, 1.0, alpha=1 - q)
            paste_c(img, glow_text("KHON! KHON!", "Anton-Regular.ttf", 100, WHITE, (90, 90, 110)), W / 2, 320, eob((t - kt + 0.1) / 0.2), rot=-4 + 3 * math.sin(t * 22))
        if t > pt - 0.1:
            paste_c(img, glow_text("PAANI?!", "Anton-Regular.ttf", 170, (120, 200, 255), (30, 90, 200)), W / 2, 520, eob((t - pt + 0.1) / 0.2), rot=3)
            for j in range(4): paste_c(img, emoji("💧", 56), 300 + j * 140, 700 + ((t * 1.4 + j * 0.25) % 1) * 140, 1.0)
    else:
        k = t - l10["start"]
        paste_c(img, bubble([("AMMI KI PAANI", INK), ("WALI BOTTLE!", (30, 90, 200))], 52, tail="right"), 640, 440, eob(k / 0.2))
        if k > 0.6: paste_c(img, emoji("🤦", 110), 600, 720, eob((k - 0.6) / 0.25), rot=-8)

def sc_push33(img, t, lt):
    img.alpha_composite(bg_road("night"))
    h11, s12, h13 = L("push33")
    d = ImageDraw.Draw(img)   # sign: PUMP 2 KM
    d.line([(900, 1180), (900, 780)], fill=INK, width=12)
    d.polygon([(740, 720), (1030, 720), (1075, 780), (1030, 840), (740, 840)], fill=(40, 120, 80), outline=INK)
    d.text((890, 780), "PUMP 2 KM", font=fnt("Anton-Regular.ttf", 54), fill=WHITE, anchor="mm")
    bx = 560 + 30 * math.sin(lt * 1.5)
    paste_c(img, bike_img(True, False), bx, 1330, 0.6)
    draw_char(img, "H", bx + 120, 1030, t, "sad" if t < s12["start"] else "happy", 0.78, arms=(-95, -20))
    if t > s12["start"]: draw_char(img, "S", bx - 300, 1040, t, "det" if t < h13["start"] else "happy", 0.74, arms=(80, 95))
    for j in range(3): paste_c(img, emoji("💧", 40), bx + 40 + j * 70, 860 + ((t * 1.5 + j * 0.3) % 1) * 100, 1.0)
    if t < s12["start"]:
        k = t - h11["start"]
        paste_c(img, pill("2 KM… DHAKKA!", 60, WHITE, INK), W / 2, 240, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🥵", 90), 180, 760, eob((k - 0.5) / 0.25))
    elif t < h13["start"]:
        k = t - s12["start"]
        paste_c(img, bubble([("HATO! MAIN BHI", INK), ("DHAKKA LAGAUNGI!", (220, 70, 140))], 52, tail="left"), 480, 420, eob(k / 0.2))
        if k > 0.8: paste_c(img, emoji("💪", 100), 160, 700, eob((k - 0.8) / 0.25), rot=8 * math.sin(t * 8))
    else:
        k = t - h13["start"]
        paste_c(img, pill("SADIA:", 50, (220, 70, 140), WHITE), W / 2, 220, eob(k / 0.2), rot=-3)
        dt_ = word_t(h13, "din", h13["start"] + 1.2); kt = word_t(h13, "kaam", h13["start"] + 1.8)
        if t > dt_ - 0.2:
            paste_c(img, pill("DIN MEIN: DUKAAN", 46, (40, 140, 90), WHITE), 300, 380, eob((t - dt_ + 0.2) / 0.2), rot=-4); paste_c(img, emoji("🏪", 70), 300, 480, eob((t - dt_) / 0.2))
        if t > kt - 0.1:
            paste_c(img, pill("SHAAM: COLLEGE", 46, (40, 90, 200), WHITE), 790, 380, eob((t - kt + 0.1) / 0.2), rot=4); paste_c(img, emoji("📚", 70), 790, 480, eob((t - kt) / 0.2))
            paste_c(img, emoji("💓", 70), bx + 230, 840, eob((t - kt - 0.2) / 0.25) * (1 + 0.12 * abs(math.sin(t * 8))))

def sc_pump33(img, t, lt):
    img.alpha_composite(bg_pump33())
    h14, h15, s16, h17 = L("pump33")
    fill = eio((t - h14["start"] - 0.3) / 1.8)
    dispenser33(img, 860, 1240, 300 * fill, 1.0 * fill)
    paste_c(img, bike_img(True, False), 470, 1350, 0.5)
    draw_char(img, "S", 160, 1030, t, "happy" if t < h15["start"] else ("sad" if t < s16["start"] else "happy"), 0.72,
              arms=(-20, 20) if t < s16["start"] else (-20, -120), laugh=t > h17["start"])
    hm = "det" if t < h15["start"] else ("sad" if t < s16["start"] else ("shock" if t < h17["start"] else "happy"))
    draw_char(img, "H", 520, 1010, t, hm, 0.8, arms=(-20, 110) if t < h15["start"] else ((-20, 20) if t < h17["start"] else (-120, 120)),
              hold=hold_notes500 if t < h15["start"] else None, laugh=t > h17["start"])
    if t < h15["start"]:
        k = t - h14["start"]
        cs = word_t(h14, "chaar", h14["start"] + 0.9); lt_ = word_t(h14, "litre", h14["start"] + 2.4)
        if t > cs - 0.1: paste_c(img, pill("UDHAAR Rs 400: PAID", 50, GRN, WHITE), 330, 620, eob((t - cs + 0.1) / 0.2), rot=-4)
        if t > lt_ - 0.1: paste_c(img, pill("1 LITRE Rs 300: PAID", 50, GRN, WHITE), 330, 740, eob((t - lt_ + 0.1) / 0.2), rot=3)
    elif t < s16["start"]:
        k = t - h15["start"]
        paste_c(img, glow_text("JEB: Rs 400", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 620, eob(k / 0.2), rot=-3)
        tt = word_t(h15, "tees", h15["start"] + 1.4)
        if t > tt - 0.1:
            paste_c(img, pill("GOAL Rs 30,000… AUR DOOR!", 46, RED, WHITE), W / 2, 780, eob((t - tt + 0.1) / 0.2) * (1 + 0.03 * math.sin(t * 12)), rot=3)
            paste_c(img, emoji("😩", 90), 520, 900, eob((t - tt) / 0.25))
    elif t < h17["start"]:
        k = t - s16["start"]
        paste_c(img, bubble([("HISAAB BARABAR…", INK), ("KAL SE CHAI MEIN", (220, 70, 140)), ("PARTNER?", RED)], 50, tail="left"), 480, 640, eob(k / 0.2))
        pt = word_t(s16, "partner", s16["start"] + 2.0)
        if t > pt - 0.1: paste_c(img, emoji("🤝", 110), 340, 900, eob((t - pt + 0.1) / 0.25) * (1 + 0.06 * math.sin(t * 10)))
    else:
        k = t - h17["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 640, eob(k / 0.25), rot=-3)
        for j in range(8):
            q = (k * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["⭐", "☕"][j % 2], 56), 120 + j * 120, 760 + q * 320, 0.9, rot=q * 200)

def sc_cliff33(img, t, lt):
    img.alpha_composite(bg_pump33()); night_tint(img, 70)
    v18, a19, ol = L("cliff33")
    dispenser33(img, 860, 1240, 300, 1.0)
    draw_char(img, "S", 590, 1040, t, "happy" if t < a19["start"] else "shock", 0.72, arms=(-20, -140) if t > a19["start"] + 0.5 else (-20, 20))
    draw_char(img, "H", 260, 1010, t, "happy" if t < a19["start"] else "shock", 0.82, arms=(-20, 110), hold=hold_phone)
    call_inset(img, "A", 790, 760, t, "shock" if t > a19["start"] else "n", ((240, 210, 170), (210, 170, 130)), "AMMI • VIDEO CALL", eob((t - v18["start"] - 0.6) / 0.35) * 0.85)
    if t < a19["start"]:
        k = t - v18["start"]
        paste_c(img, emoji("📳", 110), 420, 960, eob(k / 0.2), rot=14 * math.sin(t * 30))
    else:
        k = t - a19["start"]
        paste_c(img, glow_text("YEH LARKI", "Anton-Regular.ttf", 110, WHITE, (230, 90, 140)), W / 2, 215, eob(k / 0.2), rot=-3)
        kt = word_t(a19, "kaun", a19["start"] + 1.2)
        if t > kt - 0.1: paste_c(img, glow_text("KAUN HAI?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 375, eob((t - kt + 0.1) / 0.2), rot=3)
        if k > 0.5: paste_c(img, emoji("👋", 80), 640, 760, eob((k - 0.5) / 0.25), rot=20 * math.sin(t * 10))
        if k > 0.8: paste_c(img, emoji("😱", 90), 150, 760, eob((k - 0.8) / 0.25))


# ======================= OUTRO HOOK (owner, 2026-11-15): every reel ends with "Agay Hamid kya karega? Follow karein…"
# Mark the last line of the script with "outro": true (Hamid vo). It plays over the cliffhanger frame.
def outro(img, t):
    ol = next((l for l in LINES if l.get("outro")), None)
    if not ol or t < ol["start"] - 0.15: return
    k = t - ol["start"] + 0.15
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(200 * eo(k / 0.3)))))
    paste_c(img, glow_text("AGAY HAMID", "Anton-Regular.ttf", 140, WHITE, (90, 160, 255)), W / 2, 560, eob(k / 0.3), rot=-3)
    paste_c(img, glow_text("KYA KAREGA?", "Anton-Regular.ttf", 150, YEL, (255, 120, 40)), W / 2, 720, eob((k - 0.25) / 0.3), rot=-3)
    paste_c(img, pill(f"FOLLOW KAREIN • DAY {META['day'] + 1} NEXT PART", 46, RED, WHITE), W / 2, 920, eob((k - 0.6) / 0.35) * (1 + 0.05 * math.sin(t * 8)))
    paste_c(img, emoji("👉", 110), W / 2, 1080, eob((k - 0.9) / 0.3) * (1 + 0.08 * math.sin(t * 10)))

SC = {"hook": sc_hook, "daycard": sc_daycard, "home": sc_home, "fees": sc_fees, "abbu": sc_abbu, "night": sc_night, "end": sc_end,
      "hook_dhaba": sc_hook_dhaba, "dhaba": sc_dhaba, "burn": sc_burn, "pay": sc_pay, "bilal": sc_bilal, "end_diary": sc_end_diary,
      "hook_scheme": sc_hook_scheme, "market": sc_market, "dummy": sc_dummy, "rooftop": sc_rooftop,
      "hook_tuition": sc_hook_tuition, "alarm": sc_alarm, "paper": sc_paper, "chain": sc_chain, "late": sc_late,
      "tuition": sc_tuition, "asleep": sc_asleep, "wake": sc_wake, "end_call": sc_end_call,
      "hook_dead": sc_hook_dead, "bijli": sc_bijli, "run": sc_run, "bilal_door": sc_bilal_door, "shop": sc_shop, "balance": sc_balance,
      "stranger": sc_stranger, "callback": sc_callback, "ticket": sc_ticket,
      "hook_station": sc_hook_station, "ammi": sc_ammi, "kabadi": sc_kabadi, "potli": sc_potli, "abbu_door": sc_abbu_door, "bus": sc_bus,
      "station": sc_station, "guard": sc_guard, "floor": sc_floor, "morning": sc_morning,
      "hook_bike": sc_hook_bike, "rickshaw": sc_rickshaw, "ghafoor": sc_ghafoor, "traffic": sc_traffic, "gali": sc_gali, "downhill": sc_downhill,
      "crash": sc_crash, "manager": sc_manager, "delivery": sc_delivery, "stairs": sc_stairs, "door": sc_door, "dent": sc_dent,
      "hook_rain": sc_hook_rain, "deal": sc_deal, "order": sc_order, "rain": sc_rain, "flood": sc_flood, "cake": sc_cake,
      "tdoor": sc_tdoor, "troom": sc_troom, "cliff": sc_cliff, "vnote": sc_vnote,
      "hook_fork": sc_hook_fork, "kick": sc_kick, "fork": sc_fork, "briefing": sc_briefing, "montage": sc_montage, "order3": sc_order3,
      "exam": sc_exam, "paper": sc_paper, "result": sc_result, "rush": sc_rush, "end_kid": sc_end_kid, "cliff9": sc_cliff9,
      "hook10": sc_hook10, "advance10": sc_advance10, "bilal10": sc_bilal10, "tips10": sc_tips10, "call10": sc_call10, "rauf10": sc_rauf10,
      "shift10": sc_shift10, "choice10": sc_choice10, "end10": sc_end10, "cliff10": sc_cliff10,
      "hook11": sc_hook11, "shart11": sc_shart11, "sleep11": sc_sleep11, "ghafoor11": sc_ghafoor11, "bus11": sc_bus11, "gate11": sc_gate11,
      "kid11": sc_kid11, "hall11": sc_hall11, "end11": sc_end11, "cliff11": sc_cliff11,
      "hook12": sc_hook12, "msg12": sc_msg12, "rauf12": sc_rauf12, "chase12": sc_chase12, "paid12": sc_paid12, "saleem12": sc_saleem12,
      "ghafoor12": sc_ghafoor12, "cliff12": sc_cliff12,
      "hook13": sc_hook13, "office13": sc_office13, "tuition13": sc_tuition13, "bilal13": sc_bilal13, "adda13": sc_adda13, "cliff13": sc_cliff13,
      "hook14": sc_hook14, "call14": sc_call14, "race14": sc_race14, "adda14": sc_adda14, "back14": sc_back14, "cliff14": sc_cliff14,
      "hook15": sc_hook15, "plan15": sc_plan15, "class15": sc_class15, "msg15": sc_msg15, "office15": sc_office15, "cliff15": sc_cliff15,
      "hook16": sc_hook16, "call16": sc_call16, "office16": sc_office16, "bilal16": sc_bilal16, "rauf16": sc_rauf16, "send16": sc_send16, "cliff16": sc_cliff16,
      "hook17": sc_hook17, "bilal17": sc_bilal17, "ride17": sc_ride17, "haveli17": sc_haveli17, "inside17": sc_inside17, "cliff17": sc_cliff17,
      "hook18": sc_hook18, "naka18": sc_naka18, "call18": sc_call18, "rauf18": sc_rauf18, "end18": sc_end18, "cliff18": sc_cliff18,
      "hook19": sc_hook19, "status19": sc_status19, "beach19": sc_beach19, "chase19": sc_chase19, "camel19": sc_camel19, "box19": sc_box19, "cliff19": sc_cliff19,
      "hook20": sc_hook20, "adda20": sc_adda20, "hosp20": sc_hosp20, "bilal20": sc_bilal20, "abbu20": sc_abbu20, "cliff20": sc_cliff20,
      "hook21": sc_hook21, "plan21": sc_plan21, "ward21": sc_ward21, "rauf21": sc_rauf21, "hotel21": sc_hotel21, "cliff21": sc_cliff21,
      "hook22": sc_hook22, "road22": sc_road22, "count22": sc_count22, "saleem22": sc_saleem22, "cliff22": sc_cliff22,
      "hook23": sc_hook23, "car23": sc_car23, "rauf23": sc_rauf23, "lane23": sc_lane23, "hug23": sc_hug23, "cliff23": sc_cliff23,
      "hook24": sc_hook24, "bank24": sc_bank24, "test24": sc_test24, "scheme24": sc_scheme24, "jadu24": sc_jadu24, "give24": sc_give24, "cliff24": sc_cliff24,
      "hook25": sc_hook25, "office25": sc_office25, "ghafoor25": sc_ghafoor25, "turn25": sc_turn25, "scheme25": sc_scheme25, "ride25": sc_ride25, "hall25": sc_hall25, "cliff25": sc_cliff25,
      "hook26": sc_hook26, "raddi26": sc_raddi26, "pakora26": sc_pakora26, "night26": sc_night26, "quiz26": sc_quiz26, "result26": sc_result26, "cliff26": sc_cliff26,
      "hook27": sc_hook27, "ghafoor27": sc_ghafoor27, "road27": sc_road27, "shop27": sc_shop27, "office27": sc_office27, "cliff27": sc_cliff27,
      "hook28": sc_hook28, "shop28": sc_shop28, "ride28": sc_ride28, "door28": sc_door28, "cliff28": sc_cliff28,
      "hook29": sc_hook29, "ghafoor29": sc_ghafoor29, "store29": sc_store29, "test29": sc_test29, "cliff29": sc_cliff29,
      "hook30": sc_hook30, "ward30": sc_ward30, "rauf30": sc_rauf30, "tear30": sc_tear30, "cliff30": sc_cliff30,
      "hook31": sc_hook31, "plan31": sc_plan31, "gate31": sc_gate31, "sell31": sc_sell31, "cliff31": sc_cliff31,
      "hook32": sc_hook32, "chai32": sc_chai32, "office32": sc_office32, "class32": sc_class32, "sir32": sc_sir32, "cliff32": sc_cliff32,
      "hook33": sc_hook33, "class33": sc_class33, "ride33": sc_ride33, "bilal33": sc_bilal33, "push33": sc_push33, "pump33": sc_pump33, "cliff33": sc_cliff33}


# ======================= Day 34: Chai Partner (Ammi's video call at the pump: "yeh larki kaun hai?" - Sadia: "aunty salaam, class fellow";
# "raat ko pump par?"; Bilal pops in "main bhi hoon!" - Ammi: "Bilal bhi? phir toh pakki gadbad!"; next morning Sadia brings rusk from
# her shop on udhaar; a new thela across the road sells chai at Rs 20 - students leave; Bilal's Rs 10 shout; Sadia's combo chai + rusk
# Rs 40 - line; even the rival buys rusk; 50 x 40 = 2,000 - 800 = 1,200 / 2 -> Rs 1,000; cliffhanger: Ammi "hum kal Karachi aa rahe hain… us larki se milne!")
@lru_cache(None)
def rusk_img(sz=160):
    """One golden rusk (original): rounded rectangle with toasted edge and sesame dots."""
    s = SS; im = Image.new("RGBA", (sz * s, int(sz * 0.62) * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w, h = im.size
    d.rounded_rectangle([4 * s, 4 * s, w - 4 * s, h - 4 * s], radius=int(h * 0.3), fill=(200, 130, 60), outline=INK, width=5 * s)
    d.rounded_rectangle([16 * s, 14 * s, w - 16 * s, h - 16 * s], radius=int(h * 0.25), fill=(240, 190, 110))
    r = np.random.default_rng(7)
    for _ in range(9):
        x, y = r.uniform(30, sz - 30) * s, r.uniform(22, sz * 0.62 - 26) * s
        d.ellipse([x - 4 * s, y - 3 * s, x + 4 * s, y + 3 * s], fill=(255, 245, 210))
    return ssf(im)
@lru_cache(None)
def rusk_tray():
    """Steel tray piled with rusk + a small 'RUSK' label."""
    im = Image.new("RGBA", (420, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for j in range(7): paste_c(im, rusk_img(130), 80 + (j % 4) * 85 + (j // 4) * 40, 150 - (j // 4) * 45, 1.0, rot=(j * 23) % 30 - 15)
    d.rounded_rectangle([8, 170, 412, 232], radius=24, fill=(205, 210, 220), outline=INK, width=6)
    d.text((210, 202), "RUSK • NOOR STORE", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    return im
def hold_rusk_tray(img, x, y, sc): paste_c(img, rusk_tray(), x + 40 * sc, y + 150 * sc, sc * 0.85, rot=-3)
def hold_rusk(img, x, y, sc): paste_c(img, rusk_img(150), x + 150 * sc, y + 130 * sc, sc * 0.9, rot=-20)
def hold_sign34(img, x, y, sc):
    c = Image.new("RGBA", (340, 190), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.polygon([(6, 12), (334, 0), (330, 186), (0, 176)], fill=(255, 230, 120)); d.line([(6, 12), (334, 0), (330, 186), (0, 176), (6, 12)], fill=INK, width=6)
    d.text((170, 70), "SIRF Rs 10!", font=fnt("Anton-Regular.ttf", 58), fill=RED, anchor="mm")
    d.text((170, 140), "HAMID CHAI", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    paste_c(img, c, x + 20 * sc, y - 340 * sc, sc * 0.95, rot=-6 + 4 * math.sin(T_NOW[0] * 7))
@lru_cache(None)
def thela_rival():
    """The new rival cart across the road: same build as Hamid's, red sign SASTI CHAI Rs 20."""
    s = SS; im = Image.new("RGBA", (440 * s, 420 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rectangle(P(20, 190, 420, 330), fill=(90, 110, 150), outline=INK, width=7 * s)
    for x in range(60, 420, 60): d.line(P(x, 194, x, 326), fill=(70, 88, 125), width=4 * s)
    d.rectangle(P(10, 170, 430, 198), fill=(60, 75, 110), outline=INK, width=6 * s)
    for cx in (100, 340):
        d.ellipse(P(cx - 48, 300, cx + 48, 396), fill=(40, 40, 46), outline=INK, width=6 * s); d.ellipse(P(cx - 14, 334, cx + 14, 362), fill=(170, 170, 180))
    d.rounded_rectangle(P(70, 218, 370, 300), radius=12 * s, fill=(230, 60, 70), outline=INK, width=5 * s)
    d.text(P(220, 246), "SASTI CHAI", font=fnt("Anton-Regular.ttf", 36 * s), fill=YEL, anchor="mm")
    d.text(P(220, 284), "1 CUP • Rs 20", font=fnt("Poppins-Black.ttf", 22 * s), fill=WHITE, anchor="mm")
    im = ssf(im)
    paste_c(im, kettle_img(), 140, 120, 0.42)
    for k in range(4): paste_c(im, cup_img(), 270 + (k % 2) * 56, 140 - (k // 2) * 40, 0.62)
    return im
def dunk(img, cx, cy, k, t):
    """Close-up insert: rusk dipping into a steaming cup."""
    if k <= 0.01: return
    c = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.ellipse([10, 10, 410, 410], fill=(255, 240, 200), outline=INK, width=8)
    paste_c(c, cup_img(), 210, 270, 2.0)
    dy = 40 * abs(math.sin(t * 3.2))
    paste_c(c, rusk_img(170), 230, 120 + dy, 1.0, rot=-60)
    steam(c, 150, 150, t, 3, 0.5)
    paste_c(img, c, cx, cy, k)

def sc_hook34(img, t, lt):
    img.alpha_composite(bg_pump33()); night_tint(img, 60)
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (v0,) = L("hook34")
    dispenser33(img, 900, 1240, 300, 1.0)
    draw_char(img, "S", 560, 1040, t, "shock", 0.72, arms=(-20, -130))
    draw_char(img, "H", 250, 1010, t, "shock", 0.82, arms=(-20, 110), hold=hold_phone)
    call_inset(img, "A", 790, 700, t, "shock", ((240, 210, 170), (210, 170, 130)), "AMMI • VIDEO CALL", 0.85)
    st = word_t(v0, "saath", v0["start"] + 1.6)
    if t > st - 0.1:
        k = t - st + 0.1
        paste_c(img, glow_text("SAATH MEIN SADIA!", "Anton-Regular.ttf", 110, (255, 150, 200), (220, 70, 140)), W / 2, 260, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("😳", 100), 560, 640, eob((k - 0.2) / 0.25))

def sc_call34(img, t, lt):
    img.alpha_composite(bg_pump33()); night_tint(img, 60)
    a2, s3, a4, l5, a6 = L("call34")
    T_NOW[0] = t
    dispenser33(img, 900, 1240, 300, 1.0)
    bl = t > l5["start"] - 0.2
    if bl:
        lx = lerp(-250, 165, eo((t - l5["start"] + 0.2) / 0.35))
        draw_char(img, "L", lx, 1050, t, "happy", 0.74, arms=(-150, -20) if t < a6["start"] else (-20, 20), laugh=t < a6["start"])
    sm = "happy" if t < a4["start"] else ("shock" if t < a6["start"] else "happy")
    draw_char(img, "S", 560 if not bl else 600, 1040, t, sm, 0.72, arms=(-20, -150 + 25 * math.sin(t * 9)) if s3["start"] < t < s3["end"] else (-20, 20),
              laugh=t > a6["start"] + 0.6)
    hm = "shock" if t < s3["start"] else ("sad" if t < l5["start"] else ("shock" if t < a6["start"] else "sad"))
    draw_char(img, "H", 330 if bl else 250, 1010, t, hm, 0.8, arms=(-20, 110), hold=hold_phone)
    am = "shock" if t < s3["start"] else ("n" if t < a4["start"] else ("shock" if t < a6["start"] else "sad"))
    call_inset(img, "A", 820, 620, t, am, ((240, 210, 170), (210, 170, 130)), "AMMI • VIDEO CALL", 0.8)
    if t < s3["start"]:
        k = t - a2["start"]
        paste_c(img, glow_text("BOLO!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), 330, 300, eob(k / 0.2), rot=-5 + 3 * math.sin(t * 25))
        if k > 0.6: paste_c(img, emoji("😠", 90), 600, 300, eob((k - 0.6) / 0.25))
    elif t < a4["start"]:
        k = t - s3["start"]
        paste_c(img, bubble([("AUNTY SALAAM!", INK), ("MAIN SADIA,", (220, 70, 140)), ("CLASS FELLOW", INK)], 46, tail="left"), 360, 330, eob(k / 0.2))
        if k > 0.5: paste_c(img, emoji("👋", 90), 470, 780, eob((k - 0.5) / 0.25), rot=20 * math.sin(t * 10))
    elif t < l5["start"]:
        k = t - a4["start"]
        paste_c(img, pill("CLASS FELLOW?", 50, WHITE, INK), 330, 240, eob(k / 0.2), rot=-4)
        rt = word_t(a4, "raat", a4["start"] + 1.2)
        if t > rt - 0.1:
            paste_c(img, glow_text("RAAT KO", "Anton-Regular.ttf", 110, WHITE, (230, 60, 70)), 330, 380, eob((t - rt + 0.1) / 0.2), rot=-3)
            paste_c(img, glow_text("PUMP PAR?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), 330, 510, eob((t - rt - 0.2) / 0.2), rot=3)
            paste_c(img, emoji("🤨", 90), 660, 700, eob((t - rt) / 0.25))
    elif t < a6["start"]:
        k = t - l5["start"]
        paste_c(img, bubble([("AUNTY,", INK), ("MAIN BHI HOON!", (255, 130, 40))], 52, tail="left"), 360, 330, eob(k / 0.2))
        paste_c(img, emoji("🙋", 90), lx + 40, 700, eob((k - 0.2) / 0.25), rot=10 * math.sin(t * 9))
    else:
        k = t - a6["start"]
        paste_c(img, pill("BILAL BHI?", 52, (255, 130, 40), WHITE), 330, 240, eob(k / 0.2), rot=-4)
        pt = word_t(a6, "pakki", a6["start"] + 1.6)
        if t > pt - 0.1:
            stamp(img, "PAKKI GADBAD!", 380, 420, t - pt + 0.1, RED, -6, 100)
            paste_c(img, emoji("🤦", 100), 640, 700, eob((t - pt) / 0.25))
            paste_c(img, emoji("😂", 80), 140, 700, eob((t - pt - 0.4) / 0.25), rot=10 * math.sin(t * 8))

def sc_gate34(img, t, lt):
    img.alpha_composite(bg_college())
    h7, s8 = L("gate34")
    tx = 820
    thela(img, tx, 1260, t, False, True)
    sx = lerp(-250, 380, eo((t - h7["start"] - 0.6) / 0.6))
    draw_char(img, "S", sx, 1040, t, "happy", 0.76, arms=(-20, 20), hold=hold_rusk_tray)
    draw_char(img, "H", tx - 20, 960, t, "shock" if t < h7["start"] + 1.0 else "happy", 0.78, arms=(-20, 20))
    if t < s8["start"]:
        k = t - h7["start"]
        clock(img, 940, 330, 6.5)
        paste_c(img, pill("6:30 AM • COLLEGE GATE", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        pt = word_t(h7, "partner", h7["start"] + 2.0)
        if t > pt - 0.1:
            paste_c(img, glow_text("NAYI PARTNER!", "Anton-Regular.ttf", 120, (255, 150, 200), (220, 70, 140)), W / 2, 420, eob((t - pt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🤝", 100), 160, 560, eob((t - pt) / 0.25))
    else:
        k = t - s8["start"]
        paste_c(img, bubble([("DUKAAN SE RUSK", INK), ("LAAYI HOON…", (220, 70, 140))], 50, tail="left"), 480, 330, eob(k / 0.2))
        ut = word_t(s8, "udhaar", s8["start"] + 1.6)
        if t > ut - 0.1:
            stamp(img, "UDHAAR!", 760, 560, t - ut + 0.1, RED, 6, 100)
            paste_c(img, pill("RUSK: Rs 400", 48, RED, WHITE), 300, 600, eob((t - ut) / 0.2), rot=-4)

def sc_rival34(img, t, lt):
    img.alpha_composite(bg_college())
    h9, bt, l11, h12 = L("rival34")
    T_NOW[0] = t
    rx = lerp(1400, 860, eo((t - h9["start"] - 0.3) / 0.6))
    draw_char(img, "W", rx, 950, t, "happy", 0.74, arms=(-20, -130), laugh=t > bt["start"])
    paste_c(img, thela_rival(), rx, 1270, 1.0); steam(img, rx - 80, 1150, t, 3, 0.55)
    paste_c(img, thela_img(False), 260, 1290, 0.85)
    draw_char(img, "S", 130, 1060, t, "shock" if t < h12["start"] else "sad", 0.7, arms=(-20, 20), hold=hold_rusk_tray if t < l11["start"] else None)
    bil = t > l11["start"] - 0.2
    if bil: draw_char(img, "L", lerp(-200, 480, eo((t - l11["start"] + 0.2) / 0.35)), 1060, t, "happy", 0.74, arms=(-20, -150), hold=hold_sign34)
    draw_char(img, "H", 360 if not bil else 280, 980, t, "shock" if t < h12["start"] else "sad", 0.78,
              arms=(-20, 20) if t < h12["start"] else (-150, 20))
    if bt["start"] - 0.3 < t < l11["start"] + 0.4:   # students walk over to the rival cart
        q = eo((t - bt["start"] + 0.3) / 0.9)
        walkers_x = [lerp(300 + j * 90, 640 + j * 110, q) for j in range(4)]
        d = ImageDraw.Draw(img)
        for j, x in enumerate(walkers_x):
            c = [(90, 140, 190), (200, 150, 90), (150, 110, 160), (120, 160, 110)][j]; bob = abs(math.sin(t * 9 + j)) * 8; sc_ = 0.62
            y = 1200
            d.rounded_rectangle([x - 60 * sc_, y - 60 * sc_ - bob, x + 60 * sc_, y + 300 * sc_ - bob], radius=28, fill=c, outline=INK, width=5)
            d.ellipse([x - 50 * sc_, y - 180 * sc_ - bob, x + 50 * sc_, y - 70 * sc_ - bob], fill=(60, 45, 40), outline=INK, width=5)
    if t < bt["start"]:
        k = t - h9["start"]
        paste_c(img, pill("SAAMNE… NAYA THELA!", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        bt_ = word_t(h9, "bees", h9["start"] + 1.6)
        if t > bt_ - 0.1:
            paste_c(img, glow_text("Rs 20!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), 760, 430, eob((t - bt_ + 0.1) / 0.2), rot=4)
            paste_c(img, emoji("😨", 90), 330, 640, eob((t - bt_) / 0.25))
    elif t < l11["start"]:
        stamp(img, "SAB CHALE GAYE!", W / 2, 360, t - bt["start"], RED, -6, 120)
    elif t < h12["start"]:
        k = t - l11["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 15", 48, (255, 130, 40), WHITE), W / 2, 200, eob(k / 0.2), rot=-3)
        paste_c(img, bubble([("HAMARI CHAI", INK), ("Rs 10!", RED)], 60, tail="left"), 600, 380, eob((k - 0.1) / 0.2))
    else:
        k = t - h12["start"]
        paste_c(img, glow_text("Rs 10 MEIN?!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 250, eob(k / 0.2), rot=-3)
        dt_ = word_t(h12, "doodh", h12["start"] + 1.0)
        if t > dt_ - 0.1:
            paste_c(img, pill("DOODH BHI NAHI AATA!", 50, RED, WHITE), W / 2, 400, eob((t - dt_ + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🥛", 100), 130, 640, eob((t - dt_) / 0.25), rot=-8)
            paste_c(img, emoji("🤦", 100), 660, 690, eob((t - dt_ - 0.2) / 0.25))

def sc_combo34(img, t, lt):
    img.alpha_composite(bg_college())
    s13, h14 = L("combo34")
    tx = 780
    rush = word_t(h14, "line", h14["start"] + 1.4)
    if t > rush - 0.2:
        q = eo((t - rush + 0.2) / 0.6)
        waiting_people(img, t, 5, lerp(-400, 260, q), lerp(-100, 720, q), 1150, 0.6, seed=341)
    thela(img, tx, 1260, t, False, True)
    draw_char(img, "S", 230, 1040, t, "det" if t < h14["start"] else "happy", 0.76, arms=(-20, -140) if t < h14["start"] else (-20, 20),
              hold=None if t < h14["start"] else hold_rusk_tray)
    draw_char(img, "H", tx - 20, 960, t, "shock" if t < s13["start"] + 1.2 else "happy", 0.78, arms=(-20, 110) if t > h14["start"] else (-20, 20),
              hold=hold_rusk if t > h14["start"] else None)
    if t < h14["start"]:
        k = t - s13["start"]
        paste_c(img, bubble([("SASTI NAHI…", INK), ("BEHTAR!", (220, 70, 140))], 56, tail="left"), 420, 320, eob(k / 0.2))
        ct = word_t(s13, "chai", s13["start"] + 1.4)
        if t > ct - 0.1:
            paste_c(img, glow_text("CHAI + RUSK", "Anton-Regular.ttf", 120, WHITE, (220, 70, 140)), W / 2, 540, eob((t - ct + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("☕", 90), 200, 660, eob((t - ct) / 0.25)); paste_c(img, emoji("🍞", 90), 880, 660, eob((t - ct - 0.1) / 0.25))
        rt = word_t(s13, "chaalees", s13["start"] + 2.2)
        if t > rt - 0.1: stamp(img, "= Rs 40", W / 2, 700, t - rt + 0.1, GRN, -5, 110)
    else:
        k = t - h14["start"]
        dunk(img, W / 2, 460, eob(k / 0.25) * (0.9 if t < rush else 0.7), t)
        if t > rush - 0.1:
            paste_c(img, pill("LINE LAG GAYI!", 60, GRN, WHITE), W / 2, 220, eob((t - rush + 0.1) / 0.2), rot=-3)
            for j in range(4):
                qq = ((t - rush) * 1.2 + j * 0.25) % 1
                paste_c(img, cup_img(), tx - 40 + j * 20, 1100 - qq * 400, 0.8 * (1 - qq * 0.3), rot=qq * 90)

def sc_win34(img, t, lt):
    img.alpha_composite(bg_college())
    h15, h16, h17 = L("win34")
    tx = 780
    waiting_people(img, t, 4, 120, 560, 1150, 0.58, seed=342)
    thela(img, tx, 1260, t, False, True)
    if t < h16["start"]:
        wx = lerp(1350, 930, eo((t - h15["start"] - 0.4) / 0.5))
        draw_char(img, "W", wx, 980, t, "happy", 0.72, arms=(-20, 110) if t > h15["start"] + 1.6 else (-20, 20), hold=hold_rusk if t > h15["start"] + 1.6 else None)
    draw_char(img, "S", 230, 1040, t, "happy", 0.74, arms=(-20, 20) if t < h17["start"] else (-20, -140), hold=hold_rusk_tray if t < h17["start"] else None, laugh=t > h17["start"])
    draw_char(img, "H", tx - 120, 960, t, "shock" if t < h15["start"] + 1.6 else "happy", 0.78,
              arms=(-20, 20) if t < h17["start"] else (-120, 120), laugh=t > h15["start"] + 1.8 and t < h16["start"] or t > h17["start"])
    if t < h16["start"]:
        k = t - h15["start"]
        paste_c(img, pill("SAAMNE WALA BHI…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        rt = word_t(h15, "rusk", h15["start"] + 1.2)
        if t > rt - 0.1:
            paste_c(img, glow_text("RUSK LENE AAYA!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 380, eob((t - rt + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("😂", 100), 900, 640, eob((t - rt) / 0.25), rot=10 * math.sin(t * 8))
    elif t < h17["start"]:
        k = t - h16["start"]
        paste_c(img, pill("50 x Rs 40 = Rs 2,000", 48, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, pill("- Rs 800 DOODH + RUSK", 44, RED, WHITE), W / 2, 330, eob((k - 0.4) / 0.2), rot=2)
        at = word_t(h16, "aadha", h16["start"] + 0.1)
        paste_c(img, pill("AADHA: SADIA Rs 600", 44, (220, 70, 140), WHITE), W / 2, 440, eob((t - at - 0.8) / 0.2), rot=-2)
        et = word_t(h16, "ek", h16["start"] + 2.2)
        if t > et - 0.1: paste_c(img, glow_text("JEB: Rs 1,000!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 600, eob((t - et + 0.1) / 0.2), rot=-3)
    else:
        kk = t - h17["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 400, 0.9, rot=q * 200)

def sc_cliff34(img, t, lt):
    img.alpha_composite(bg_rauf("night")); night_tint(img, 80)
    c18, a19, ol = L("cliff34")
    red = t > a19["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    draw_char(img, "H", 270, 1060, t, "happy" if t < a19["start"] + 0.6 else "shock", 0.85, arms=(-20, 110), hold=hold_phone)
    kin = eob((t - c18["start"] - 0.4) / 0.3)
    call_inset(img, "A", 760, 760, t, "n" if not red else "shock", ((250, 225, 180), (230, 190, 150)), "AMMI • VOICE NOTE", kin * 0.95)
    if not red:
        paste_c(img, pill("RAAT 11 BAJE…", 54, WHITE, INK), W / 2, 230, eob((t - c18["start"]) / 0.3), rot=-3)
        paste_c(img, emoji("🎤", 80), 600, 470, kin)
    else:
        k = t - a19["start"]
        kt = word_t(a19, "karachi", a19["start"] + 0.8)
        if t > kt - 0.1:
            paste_c(img, glow_text("KAL KARACHI!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 230, eob((t - kt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🚌", 100), 160, 420, eob((t - kt) / 0.25), rot=-6)
        lt_ = word_t(a19, "larki", a19["start"] + 2.0)
        if t > lt_ - 0.1:
            stamp(img, "LARKI SE MILNE!", W / 2, 390, t - lt_ + 0.1, RED, -5, 100)
            paste_c(img, emoji("😱", 100), 140, 800, eob((t - lt_ - 0.2) / 0.25))

SC.update({"hook34": sc_hook34, "call34": sc_call34, "gate34": sc_gate34, "rival34": sc_rival34, "combo34": sc_combo34, "win34": sc_win34, "cliff34": sc_cliff34})


# ======================= Day 35: Ammi Ka Imtihaan (Ammi arrives at the Karachi bus adda at dawn - "salaam baad mein, pehle larki dikhao!";
# "pehle chai bechni hai"; at the college gate Ammi tests Sadia - "chai banao… dekhti hoon" - sip - "oonh, cheeni zyada!"; Chacha Ghafoor shows up:
# "chhe sau kiraya… aaj hi!" - Ammi: "udhaar bhi?!"; Sadia's hisaab: 50 cups, today's share Rs 600 -> straight into Ghafoor's hand;
# Ghafoor sips: "waah! cheeni bilkul theek!" - Ammi: "mujhe pata hai… test kar rahi thi!"; Ammi: "hisaab ki pakki hai… larki theek hai";
# jeb still Rs 1,000; cliffhanger: Sadia's phone - "mere Abbu… gate par aa rahe hain!")
def bus_at_adda(img, x, y, t):
    paste_c(img, bus_img(), x, y, 1.0)
    for wx in (x - 300, x + 290): wheel(img, wx, y + 175, 0)
def hold_cup_l(img, x, y, sc):
    paste_c(img, cup_img(), x - 150 * sc, y + 120 * sc, sc * 0.9); steam(img, x - 150 * sc, y + 60 * sc, T_NOW[0], 2, 0.4 * sc)
def hold_note600(img, x, y, sc): paste_c(img, notes_img(600, 200), x + 140 * sc, y + 190 * sc, sc * 0.85, rot=-10)
def hold_note600_l(img, x, y, sc): paste_c(img, notes_img(600, 200), x - 150 * sc, y + 190 * sc, sc * 0.85, rot=10)

def sc_hook35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_station("dawn"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 35 + int(25 * math.sin(t * 6)))))
    (v0,) = L("hook35")
    bus_at_adda(img, 640, 860, t)
    ax = lerp(760, 690, eo((t - v0["start"]) / 0.5))
    draw_char(img, "A", ax, 1060, t, "det", 0.82, arms=(-20, -140 + 15 * math.sin(t * 8)), hold=hold_potli)
    draw_char(img, "H", 250, 1060, t, "shock", 0.82, arms=(-20, 20))
    st = word_t(v0, "larki", v0["start"] + 2.2)
    if t > st - 0.1:
        k = t - st + 0.1
        paste_c(img, glow_text("LARKI KAHAN HAI?", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 470, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("🤨", 100), 960, 700, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("😰", 90), 250, 640, eob((k - 0.3) / 0.25))

def sc_adda35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_station("dawn"))
    a2, h3 = L("adda35")
    bus_at_adda(img, 640, 860, t)
    draw_char(img, "A", 720, 1060, t, "det" if t < h3["start"] else "shock", 0.84,
              arms=(-20, -150 + 20 * math.sin(t * 9)) if t < h3["start"] else (-20, 20), hold=hold_potli)
    draw_char(img, "H", 280, 1060, t, "shock" if t < h3["start"] else "det", 0.84, arms=(-20, 20) if t < h3["start"] else (-20, 110), hold=None if t < h3["start"] else hold_kettle)
    clock(img, 940, 330, 6.0)
    if t < h3["start"]:
        k = t - a2["start"]
        paste_c(img, pill("SUBAH 6 BAJE • BUS ADDA", 46, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        paste_c(img, bubble([("SALAAM", INK), ("BAAD MEIN!", RED)], 54, tail="left"), 520, 380, eob((k - 0.1) / 0.2))
        pt = word_t(a2, "pehle", a2["start"] + 1.6)
        if t > pt - 0.1:
            stamp(img, "PEHLE LARKI DIKHAO!", W / 2, 600, t - pt + 0.1, RED, -5, 90)
            paste_c(img, emoji("👉", 90), 900, 760, eob((t - pt) / 0.25), rot=10 * math.sin(t * 9))
    else:
        k = t - h3["start"]
        paste_c(img, bubble([("AMMI… PEHLE", INK), ("CHAI BECHNI HAI!", (40, 140, 80))], 52, tail="left"), 440, 360, eob(k / 0.2))
        paste_c(img, emoji("☕", 100), 160, 620, eob((k - 0.3) / 0.25), rot=-8)
        paste_c(img, pill("6:30 • GATE PE DUKAAN", 44, GRN, WHITE), W / 2, 620, eob((k - 0.6) / 0.2), rot=3)

def sc_test35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h4, a5, bt, a7 = L("test35")
    tx = 820
    thela(img, tx, 1260, t, False, True)
    sip = t > bt["start"] - 0.1
    draw_char(img, "S", tx - 40, 980, t, "happy" if t < a5["start"] else ("det" if t < a7["start"] else "sad"), 0.74,
              arms=(-20, 110) if a5["start"] < t < a7["start"] else (-20, 20), hold=hold_kettle if a5["start"] < t < a7["start"] else None)
    draw_char(img, "A", 380, 1050, t, "det" if t < a7["start"] else "shock", 0.8,
              arms=(-140, 20) if sip else (-20, 20), hold=hold_cup_l if sip else hold_potli)
    draw_char(img, "H", 130, 1100, t, "shock" if t > a7["start"] else "sad", 0.7, arms=(-20, 20))
    if t < a5["start"]:
        k = t - h4["start"]
        paste_c(img, pill("6:30 AM • COLLEGE GATE", 46, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        it = word_t(h4, "imtihaan", h4["start"] + 1.4)
        if t > it - 0.1:
            paste_c(img, glow_text("AMMI KA IMTIHAAN!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 360, eob((t - it + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("📝", 100), 160, 560, eob((t - it) / 0.25), rot=-10)
    elif t < bt["start"]:
        k = t - a5["start"]
        paste_c(img, bubble([("CHAI BANAO…", INK), ("DEKHTI HOON!", RED)], 54, tail="left"), 420, 330, eob(k / 0.2))
        paste_c(img, emoji("🧐", 90), 860, 420, eob((k - 0.4) / 0.25))
    elif t < a7["start"]:
        k = t - bt["start"]
        paste_c(img, glow_text("SLURRP…", "Anton-Regular.ttf", 120, WHITE, INK), W / 2, 300, eob(k / 0.15), rot=-4)
        paste_c(img, emoji("😬", 100), tx - 40, 640, eob((k - 0.1) / 0.2))
    else:
        k = t - a7["start"]
        paste_c(img, pill("OONH…", 50, WHITE, INK), 380, 220, eob(k / 0.2), rot=-4)
        ct = word_t(a7, "cheeni", a7["start"] + 0.8)
        if t > ct - 0.1:
            stamp(img, "CHEENI ZYADA!", W / 2, 380, t - ct + 0.1, RED, -6, 110)
            paste_c(img, emoji("🍬", 90), 860, 560, eob((t - ct) / 0.25), rot=15 * math.sin(t * 8))
            paste_c(img, emoji("😟", 80), tx - 40, 640, eob((t - ct - 0.2) / 0.25))

def sc_ghafoor35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h8, g9, a10 = L("ghafoor35")
    paste_c(img, thela_img(False), 160, 1290, 0.8)
    gx = lerp(1350, 840, eo((t - h8["start"] - 0.2) / 0.6))
    draw_char(img, "G", gx, 1000, t, "det", 0.8, arms=(-20, -150 + 20 * math.sin(t * 9)) if t > g9["start"] else (-20, 20))
    draw_char(img, "S", 140, 1080, t, "shock" if t > g9["start"] else "sad", 0.68, arms=(-20, 20))
    draw_char(img, "A", 520, 1050, t, "det" if t < a10["start"] else "shock", 0.8, arms=(-20, 20) if t < a10["start"] else (-150, 150), hold=hold_potli if t < a10["start"] else None)
    draw_char(img, "H", 330, 1100, t, "shock" if t < a10["start"] else "sad", 0.72, arms=(-20, 20))
    if t < g9["start"]:
        k = t - h8["start"]
        paste_c(img, pill("PHIR AA GAYE…", 50, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("CHACHA GHAFOOR!", "Anton-Regular.ttf", 110, YEL, (120, 150, 80)), W / 2, 340, eob((k - 0.6) / 0.2), rot=3)
        paste_c(img, emoji("😩", 90), 330, 700, eob((k - 0.8) / 0.25))
    elif t < a10["start"]:
        k = t - g9["start"]
        paste_c(img, bubble([("HAMID! CHHE SAU", INK), ("KIRAYA…", RED)], 54, tail="right"), 600, 330, eob(k / 0.2))
        at = word_t(g9, "aaj", g9["start"] + 1.8)
        if t > at - 0.1:
            stamp(img, "AAJ HI!", 760, 480, t - at + 0.1, RED, 6, 120)
            paste_c(img, pill("KIRAYA: Rs 600", 46, RED, WHITE), 290, 480, eob((t - at) / 0.2), rot=-4)
    else:
        k = t - a10["start"]
        paste_c(img, glow_text("UDHAAR BHI?!", "Anton-Regular.ttf", 140, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.2), rot=-3 + 2 * math.sin(t * 25))
        paste_c(img, emoji("😱", 100), 520, 640, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("🫣", 80), 330, 760, eob((k - 0.4) / 0.25))

def sc_hisaab35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    s11, h12, g13, a14 = L("hisaab35")
    paste_c(img, thela_img(False), 160, 1290, 0.8)
    gave = t > h12["start"] + 0.9
    draw_char(img, "G", 860, 1000, t, "happy" if t > g13["start"] else ("shock" if gave else "det"), 0.8,
              arms=(-140, 20) if g13["start"] < t else ((-20, 110) if gave else (-20, 20)),
              hold=hold_cup_l if t > g13["start"] else (hold_note600 if gave else None), laugh=g13["start"] < t < a14["start"] and t > g13["end"] - 0.4)
    draw_char(img, "S", 140, 1080, t, "det" if t < h12["start"] else "happy", 0.68, arms=(-20, -140) if t < h12["start"] else (-20, 20))
    draw_char(img, "A", 560, 1050, t, "n" if t < a14["start"] else "shock", 0.8, arms=(-20, 20) if t < a14["start"] else (-150, 20), hold=hold_potli if t < a14["start"] else None)
    hx = lerp(330, 680, eo((t - h12["start"]) / 0.6)) if t > h12["start"] else 330
    if t > h12["start"] + 1.4: hx = lerp(680, 330, eo((t - h12["start"] - 1.4) / 0.4))
    draw_char(img, "H", hx, 1100, t, "det" if t < g13["start"] else "happy", 0.72,
              arms=(-20, 110) if t < h12["start"] + 0.9 else (-20, 20), hold=hold_note600 if t < h12["start"] + 0.9 and t > s11["start"] + 1.6 else None)
    if t < h12["start"]:
        k = t - s11["start"]
        paste_c(img, pill("SADIA KA HISAAB", 48, (220, 70, 140), WHITE), W / 2, 190, eob(k / 0.2), rot=-3)
        paste_c(img, pill("50 CUP x Rs 40 = Rs 2,000", 44, WHITE, INK), W / 2, 300, eob((k - 0.2) / 0.2), rot=2)
        ht = word_t(s11, "hissa", s11["start"] + 1.8)
        if t > ht - 0.1:
            paste_c(img, glow_text("HISSA: Rs 600", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 450, eob((t - ht + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🧮", 90), 160, 620, eob((t - ht) / 0.25))
    elif t < g13["start"]:
        k = t - h12["start"]
        paste_c(img, glow_text("SEEDHA CHACHA KO!", "Anton-Regular.ttf", 100, WHITE, (230, 60, 70)), W / 2, 260, eob(k / 0.2), rot=-3)
        if gave: stamp(img, "KIRAYA PAID!", W / 2, 440, t - h12["start"] - 0.9, GRN, -6, 100)
        paste_c(img, emoji("💸", 90), 760, 640, eob((k - 0.5) / 0.25), rot=10 * math.sin(t * 8))
    elif t < a14["start"]:
        k = t - g13["start"]
        paste_c(img, bubble([("WAAH! CHEENI", INK), ("BILKUL THEEK!", (40, 140, 80))], 52, tail="right"), 620, 330, eob(k / 0.2))
        paste_c(img, emoji("👍", 100), 940, 620, eob((k - 0.4) / 0.25), rot=10 * math.sin(t * 8))
        paste_c(img, emoji("😳", 90), 560, 700, eob((k - 0.8) / 0.25))
    else:
        k = t - a14["start"]
        paste_c(img, bubble([("MUJHE PATA HAI…", INK), ("TEST KAR RAHI THI!", RED)], 48, tail="left"), 480, 330, eob(k / 0.2))
        paste_c(img, emoji("😅", 100), 560, 690, eob((k - 0.3) / 0.25))
        if k > 1.2:
            paste_c(img, emoji("😂", 90), 140, 760, eob((k - 1.2) / 0.25), rot=10 * math.sin(t * 8))
            paste_c(img, emoji("🤭", 80), 330, 760, eob((k - 1.4) / 0.25))

def sc_win35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    a15, h16, h17 = L("win35")
    thela(img, 860, 1260, t, False, True)
    draw_char(img, "S", 640, 1060, t, "happy", 0.72, arms=(-20, 20), laugh=t > h17["start"])
    draw_char(img, "A", 380, 1040, t, "happy", 0.82, arms=(-20, -120) if t < h16["start"] else (-20, 20))
    draw_char(img, "H", 150, 1100, t, "happy" if t > a15["start"] + 1.2 else "shock", 0.72,
              arms=(-20, 20) if t < h17["start"] else (-140, 140), laugh=t > h17["start"])
    if t < h16["start"]:
        k = t - a15["start"]
        paste_c(img, bubble([("HISAAB KI", INK), ("PAKKI HAI…", (220, 70, 140))], 54, tail="left"), 460, 320, eob(k / 0.2))
        lt_ = word_t(a15, "larki", a15["start"] + 1.8)
        if t > lt_ - 0.1:
            stamp(img, "PASS!", 760, 560, t - lt_ + 0.1, GRN, -8, 140)
            paste_c(img, emoji("✅", 90), 200, 600, eob((t - lt_) / 0.25))
            paste_c(img, emoji("😊", 80), 640, 760, eob((t - lt_ - 0.3) / 0.25))
    elif t < h17["start"]:
        k = t - h16["start"]
        paste_c(img, pill("KIRAYA SAAF • CHACHA KHUSH", 42, GRN, WHITE), W / 2, 200, eob(k / 0.2), rot=-3)
        jt = word_t(h16, "jeb", h16["start"] + 1.0)
        if t > jt - 0.1:
            paste_c(img, glow_text("JEB: Rs 1,000", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 340, eob((t - jt + 0.1) / 0.2), rot=-3)
            paste_c(img, pill("GOAL Rs 30,000 • ABHI Rs 1,000", 40, WHITE, INK), W / 2, 465, eob((t - jt - 0.4) / 0.2), rot=2)
    else:
        kk = t - h17["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 400, 0.9, rot=q * 200)

def sc_cliff35(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    c18, s19, ol = L("cliff35")
    red = t > s19["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    sh = 8 * math.sin(t * 40) if c18["start"] < t < s19["start"] else 0
    draw_char(img, "S", 620 + sh, 1040, t, "shock", 0.8, arms=(-20, 110), hold=hold_phone)
    draw_char(img, "A", 870, 1060, t, "shock" if red else "n", 0.76, arms=(-20, 20))
    draw_char(img, "H", 260, 1080, t, "shock" if red else "n", 0.8, arms=(-20, 20))
    if not red:
        k = t - c18["start"]
        paste_c(img, pill("PHIR… TRRRING!", 54, WHITE, INK), W / 2, 220, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("📱", 100), 800, 560, eob((k - 0.2) / 0.25), rot=15 * math.sin(t * 30))
        paste_c(img, pill("ABBU CALLING…", 44, RED, WHITE), 800, 680, eob((k - 0.4) / 0.25), rot=3)
    else:
        at = word_t(s19, "abbu", s19["start"] + 0.5)
        if t > at - 0.1:
            paste_c(img, glow_text("SADIA KE ABBU!", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 230, eob((t - at + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("👨", 100), 140, 460, eob((t - at) / 0.25))
        gt = word_t(s19, "gate", s19["start"] + 1.4)
        if t > gt - 0.1:
            stamp(img, "GATE PAR AA RAHE!", W / 2, 400, t - gt + 0.1, RED, -5, 96)
            paste_c(img, emoji("😱", 100), 260, 760, eob((t - gt - 0.2) / 0.25))

SC.update({"hook35": sc_hook35, "adda35": sc_adda35, "test35": sc_test35, "ghafoor35": sc_ghafoor35, "hisaab35": sc_hisaab35, "win35": sc_win35, "cliff35": sc_cliff35})


# ======================= Day 36: Sadia Ke Abbu (Sadia's Abbu, Rasheed Sahab - a strict accountant - storms up to the gate while Ammi is still there:
# "yeh chai ka thela kya hai?! aur yeh larka kaun hai?" - Ammi: "mera beta hai! aap kaun?"; "beti parhne aati hai… chai bechne nahi!";
# Bilal's Scheme 16: "uncle! partner bano… paise double!" - "yeh sab fraud hai!"; Sadia shows her register - every cup written - "ek ek paisa…
# bilkul sahi!"; "aur fees main khud bhar rahi hoon"; he softens: "theek hai… aur mere daftar ke liye roz bees cup!" (Rs 800, half = Rs 400 -> Rs 1,400);
# cliffhanger: the committee's truck arrives - "thela utha rahe hain!")
@lru_cache(None)
def register_img(open_=True):
    """Sadia's hisaab register (original): a red cloth-bound ledger, open with neat rows of cups and rupees."""
    if not open_:
        im = Image.new("RGBA", (230, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle([0, 0, 229, 299], radius=14, fill=(170, 40, 50), outline=INK, width=6)
        d.rectangle([20, 0, 44, 299], fill=(120, 25, 35)); d.rectangle([70, 100, 200, 150], fill=(250, 240, 210), outline=INK, width=4)
        d.text((135, 125), "HISAAB", font=fnt("Anton-Regular.ttf", 34), fill=INK, anchor="mm")
        return im
    im = Image.new("RGBA", (620, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 10, 619, 419], radius=18, fill=(170, 40, 50), outline=INK, width=6)
    for k, x0 in enumerate((20, 314)):
        d.rectangle([x0, 24, x0 + 286, 400], fill=(252, 248, 232), outline=INK, width=4)
        for r_ in range(9): d.line([(x0 + 10, 80 + r_ * 36), (x0 + 276, 80 + r_ * 36)], fill=(150, 190, 230), width=2)
        d.line([(x0 + 200, 40), (x0 + 200, 390)], fill=(230, 120, 120), width=2)
    d.line([(310, 24), (310, 400)], fill=INK, width=5)
    f = fnt("Poppins-Black.ttf", 22)
    rows = [("SOMVAAR 50", "2000"), ("DOODH + RUSK", "-800"), ("SADIA", "600"), ("HAMID", "600"), ("MANGAL 48", "1920"), ("DOODH + RUSK", "-760")]
    rows2 = [("BUDH 52", "2080"), ("DOODH + RUSK", "-820"), ("SADIA", "630"), ("HAMID", "630"), ("FEES JAMA", "1500"), ("BAAKI", "260")]
    for c_, rs in ((20, rows), (314, rows2)):
        d.text((c_ + 143, 50), "HISAAB", font=fnt("Anton-Regular.ttf", 30), fill=(170, 40, 50), anchor="mm")
        for r_, (a, b) in enumerate(rs):
            d.text((c_ + 16, 98 + r_ * 36), a, font=f, fill=(30, 50, 120), anchor="lm")
            d.text((c_ + 270, 98 + r_ * 36), b, font=f, fill=(200, 40, 50) if b.startswith("-") else (30, 120, 60), anchor="rm")
    return im
def hold_register(img, x, y, sc): paste_c(img, register_img(False), x + 150 * sc, y + 190 * sc, sc * 0.6, rot=-8)
def hold_register_open(img, x, y, sc): paste_c(img, register_img(True), x + 40 * sc, y + 200 * sc, sc * 0.55, rot=-4)
@lru_cache(None)
def committee_truck():
    """Original 'committee' anti-encroachment pickup: orange mini truck, flashing roof light, crane hook."""
    im = Image.new("RGBA", (560, 380), (0, 0, 0, 0)); im.alpha_composite(car_img((235, 140, 40), 1).resize((560, 307)), (0, 73))
    d = ImageDraw.Draw(im)
    d.rectangle([30, 160, 330, 220], fill=(250, 245, 230), outline=INK, width=4)
    d.text((180, 190), "COMMITTEE", font=fnt("Anton-Regular.ttf", 40), fill=RED, anchor="mm")
    d.line([(60, 150), (20, 30)], fill=INK, width=12); d.line([(20, 30), (-0 + 5, 120)], fill=(80, 80, 90), width=6)
    d.rounded_rectangle([400, 60, 460, 86], radius=8, fill=(255, 120, 40), outline=INK, width=4)
    return im
def truck_at(img, x, y, t):
    paste_c(img, committee_truck(), x, y, 1.0)
    fl = (t * 3) % 1 < 0.5
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x + 150 - 160, y - 150 - 160, x + 150 + 160, y - 150 + 160], fill=((255, 120, 30, 110) if fl else (230, 40, 50, 90)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(50)))

def sc_hook36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 35 + int(25 * math.sin(t * 6)))))
    (v0,) = L("hook36")
    thela(img, 860, 1260, t, False, True)
    fx = lerp(1300, 760, eo((t - v0["start"]) / 0.6))
    draw_char(img, "F", fx, 1000, t, "det", 0.86, arms=(-20, -150 + 15 * math.sin(t * 8)), hold=hold_register if False else None)
    draw_char(img, "S", 520, 1060, t, "shock", 0.74, arms=(-20, 110), hold=hold_phone)
    draw_char(img, "A", 150, 1060, t, "det", 0.8, arms=(-20, 20), hold=hold_potli)
    draw_char(img, "H", 340, 1110, t, "shock", 0.72, arms=(-20, 20))
    at = word_t(v0, "ammi", v0["start"] + 1.6)
    if t > at - 0.1:
        k = t - at + 0.1
        paste_c(img, glow_text("AMMI BHI YAHIN!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 400, eob(k / 0.25), rot=-3)
        paste_c(img, emoji("😰", 90), 340, 760, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("😠", 90), 760, 640, eob((k - 0.3) / 0.25))

def sc_gate36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    f2, f3, a4 = L("gate36")
    thela(img, 860, 1260, t, False, True)
    point_thela = t < f3["start"]; point_h = f3["start"] <= t < a4["start"]
    draw_char(img, "F", 640, 1000, t, "det" if t < a4["start"] else "shock", 0.86,
              arms=(-20, -70 + 10 * math.sin(t * 9)) if point_thela else ((-150 + 10 * math.sin(t * 9), 20) if point_h else (-20, 20)))
    draw_char(img, "S", 900, 1040, t, "sad", 0.7, arms=(-20, 20))
    draw_char(img, "H", 360, 1110, t, "shock", 0.72, arms=(-20, 20))
    draw_char(img, "A", 140, 1060, t, "n" if t < a4["start"] else "det", 0.8, arms=(-20, 20) if t < a4["start"] else (-20, -150 + 20 * math.sin(t * 9)), hold=hold_potli if t < a4["start"] else None)
    if t < f3["start"]:
        k = t - f2["start"]
        paste_c(img, pill("RASHEED SAHAB • SADIA KE ABBU", 40, WHITE, INK), W / 2, 190, eob(k / 0.2), rot=-2)
        paste_c(img, bubble([("SADIA! YEH CHAI KA", INK), ("THELA KYA HAI?!", RED)], 50, tail="right"), 600, 360, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("😡", 90), 940, 600, eob((k - 0.6) / 0.25))
    elif t < a4["start"]:
        k = t - f3["start"]
        paste_c(img, bubble([("AUR YEH LARKA", INK), ("KAUN HAI?", RED)], 54, tail="right"), 560, 340, eob(k / 0.2))
        paste_c(img, emoji("👉", 100), 470, 640, eob((k - 0.2) / 0.25), rot=180)
        paste_c(img, emoji("😳", 90), 360, 760, eob((k - 0.4) / 0.25))
    else:
        k = t - a4["start"]
        paste_c(img, bubble([("MERA BETA HAI!", (40, 140, 80)), ("AAP KAUN?", RED)], 56, tail="left"), 400, 340, eob(k / 0.2))
        kt = word_t(a4, "kaun", a4["start"] + 1.2)
        if t > kt - 0.1:
            paste_c(img, emoji("🤨", 100), 140, 620, eob((t - kt + 0.1) / 0.25))
            paste_c(img, emoji("😲", 90), 700, 620, eob((t - kt) / 0.25))

def sc_face36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h5, f6, bt = L("face36")
    img.alpha_composite(Image.new("RGBA", (W, H), (30, 10, 40, 60)))
    sh = 10 * math.sin(t * 45) if t > bt["start"] - 0.05 else 0
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 300, 1200, (255, 200, 80)); img.alpha_composite(lay)
    draw_char(img, "A", 230 + sh, 1000, t, "det", 0.95, arms=(-20, -120 + 10 * math.sin(t * 7)))
    draw_char(img, "F", 850 - sh, 990, t, "det", 0.95, arms=(-150 + 10 * math.sin(t * 7), 20) if t > f6["start"] else (-20, 20))
    draw_char(img, "H", 540, 1200, t, "shock", 0.6, arms=(-20, 20))
    for j in range(3):
        q = ((t * 1.4) + j * 0.33) % 1
        paste_c(img, emoji("💧", 44), 470 + j * 70, 820 + q * 90, 1 - q)
    if t < f6["start"]:
        k = t - h5["start"]
        paste_c(img, glow_text("AAMNE SAAMNE!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.2), rot=-3)
        bt_ = word_t(h5, "beech", h5["start"] + 1.4)
        if t > bt_ - 0.1:
            paste_c(img, pill("…AUR HAMID BEECH MEIN!", 48, RED, WHITE), W / 2, 400, eob((t - bt_ + 0.1) / 0.2), rot=3)
        paste_c(img, emoji("⚡", 110), W / 2, 620, eob((k - 0.3) / 0.25) * (1 + 0.1 * math.sin(t * 20)))
    elif t < bt["start"]:
        k = t - f6["start"]
        paste_c(img, bubble([("BETI PARHNE AATI HAI…", INK), ("CHAI BECHNE NAHI!", RED)], 48, tail="right"), 600, 330, eob(k / 0.2))
        paste_c(img, emoji("📚", 90), 900, 560, eob((k - 0.4) / 0.25), rot=-8)
        ct = word_t(f6, "chai", f6["start"] + 1.5)
        if t > ct - 0.1: paste_c(img, emoji("🚫", 90), 160, 560, eob((t - ct + 0.1) / 0.25))
    else:
        stamp(img, "PARTNERSHIP KHATAM?!", W / 2, 400, t - bt["start"], RED, -6, 92)
        paste_c(img, emoji("💔", 110), W / 2, 620, eob((t - bt["start"] - 0.1) / 0.2))

def sc_bilal36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h8, l9, f10 = L("bilal36")
    thela(img, 860, 1260, t, False, True)
    bx = lerp(-250, 300, eo((t - h8["start"] - 0.2) / 0.6))
    draw_char(img, "L", bx, 1040, t, "happy", 0.8, arms=(-130, 130) if l9["start"] < t < f10["start"] else (-20, 20), laugh=t < l9["start"] and t > h8["start"] + 0.8)
    draw_char(img, "F", 720, 1000, t, "det" if t < f10["start"] else "shock", 0.86, arms=(-20, 20) if t < f10["start"] else (-150, 150 + 10 * math.sin(t * 20)))
    draw_char(img, "H", 520, 1120, t, "shock" if t < f10["start"] else "sad", 0.66, arms=(-20, 20) if t < f10["start"] else (-20, -160))
    if t < l9["start"]:
        k = t - h8["start"]
        paste_c(img, pill("AUR PHIR…", 52, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        bt = word_t(h8, "bilal", h8["start"] + 0.8)
        if t > bt - 0.1:
            paste_c(img, glow_text("BILAL AA GAYA!", "Anton-Regular.ttf", 120, YEL, (255, 130, 40)), W / 2, 340, eob((t - bt + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🙈", 90), 520, 760, eob((t - bt) / 0.25))
    elif t < f10["start"]:
        k = t - l9["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 16", 46, (255, 130, 40), WHITE), W / 2, 190, eob(k / 0.2), rot=-3)
        paste_c(img, bubble([("UNCLE! PARTNER BANO…", INK), ("PAISE DOUBLE!", (40, 140, 80))], 48, tail="left"), 480, 360, eob((k - 0.1) / 0.2))
        for j in range(5):
            q = (k * 0.9 + j * 0.2) % 1
            paste_c(img, emoji("💸", 60), 140 + j * 200, 520 + q * 300, 0.9 * (1 - q * 0.5), rot=q * 120)
    else:
        k = t - f10["start"]
        stamp(img, "FRAUD!", W / 2, 320, k, RED, -8, 150)
        paste_c(img, bubble([("DOUBLE?!", RED)], 56, tail="right"), 760, 520, eob((k - 0.05) / 0.2))
        paste_c(img, emoji("🤦", 100), 520, 760, eob((k - 0.4) / 0.25))

def sc_register36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    s11, h12, bt, f14, s15 = L("register36")
    thela(img, 900, 1260, t, False, True)
    reading = t > h12["start"]
    draw_char(img, "S", 330, 1050, t, "det" if t < s15["start"] else "happy", 0.76,
              arms=(-20, 110) if t < h12["start"] + 0.4 else ((-20, 20) if t < s15["start"] else (-140, 20)), hold=hold_register if t < h12["start"] + 0.4 else None)
    draw_char(img, "F", 700, 1000, t, "det" if t < f14["start"] else ("shock" if t < s15["start"] else "sad"), 0.84,
              arms=(-110, 110) if reading else (-20, 20), hold=hold_register_open if reading else None)
    draw_char(img, "H", 120, 1120, t, "sad" if t < f14["start"] else "happy", 0.62, arms=(-20, 20))
    if t < h12["start"]:
        k = t - s11["start"]
        paste_c(img, bubble([("ABBU… PEHLE", INK), ("HISAAB DEKHEIN!", (220, 70, 140))], 50, tail="left"), 420, 340, eob(k / 0.2))
        paste_c(img, emoji("📒", 100), 620, 600, eob((k - 0.3) / 0.25), rot=-8)
    elif t < f14["start"]:
        k = t - h12["start"]
        paste_c(img, register_img(True), W / 2, 500, eob((k - 0.1) / 0.25) * 1.25, rot=-2)
        paste_c(img, pill("EK EK CUP LIKHA!", 48, (220, 70, 140), WHITE), W / 2, 210, eob(k / 0.2), rot=-3)
        if t > bt["start"] - 0.05:
            q = eo((t - bt["start"]) / 0.4)
            paste_c(img, emoji("🔍", 120), lerp(330, 760, q), 460 + 40 * math.sin(t * 9), 1.0, rot=-15)
    elif t < s15["start"]:
        k = t - f14["start"]
        paste_c(img, register_img(True), W / 2, 500, 1.0, rot=-2)
        bt_ = word_t(f14, "bilkul", f14["start"] + 1.0)
        if t > bt_ - 0.1:
            stamp(img, "BILKUL SAHI!", W / 2, 470, t - bt_ + 0.1, GRN, -6, 110)
            paste_c(img, emoji("✅", 100), 900, 650, eob((t - bt_) / 0.25))
        paste_c(img, pill("EK EK PAISA…", 48, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
    else:
        k = t - s15["start"]
        paste_c(img, bubble([("AUR FEES… MAIN KHUD", INK), ("BHAR RAHI HOON!", (220, 70, 140))], 46, tail="left"), 460, 330, eob(k / 0.2))
        ft = word_t(s15, "khud", s15["start"] + 1.2)
        if t > ft - 0.1:
            paste_c(img, pill("FEES JAMA: Rs 1,500", 48, GRN, WHITE), W / 2, 560, eob((t - ft + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🥹", 90), 700, 700, eob((t - ft - 0.2) / 0.25))

def sc_win36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    f16, h17, h18 = L("win36")
    thela(img, 880, 1260, t, False, True)
    draw_char(img, "F", 620, 1000, t, "happy", 0.84, arms=(-20, 110) if t < h17["start"] else (-140, 20), hold=hold_cup if t < h17["start"] else None)
    draw_char(img, "S", 820, 1060, t, "happy", 0.7, arms=(-20, 20), laugh=t > h18["start"])
    draw_char(img, "A", 160, 1060, t, "happy", 0.8, arms=(-20, 20), laugh=f16["start"] + 1.5 < t < h17["start"])
    draw_char(img, "H", 380, 1110, t, "shock" if t < f16["start"] + 1.4 else "happy", 0.72,
              arms=(-20, 20) if t < h18["start"] else (-140, 140), laugh=t > h18["start"])
    if t < h17["start"]:
        k = t - f16["start"]
        paste_c(img, bubble([("THEEK HAI… AUR", INK), ("ROZ BEES CUP!", (40, 140, 80))], 52, tail="right"), 620, 330, eob(k / 0.2))
        dt_ = word_t(f16, "daftar", f16["start"] + 1.2)
        if t > dt_ - 0.1:
            stamp(img, "DAFTAR KA ORDER!", W / 2, 540, t - dt_ + 0.1, GRN, -5, 96)
            paste_c(img, emoji("🏢", 90), 150, 640, eob((t - dt_) / 0.25))
    elif t < h18["start"]:
        k = t - h17["start"]
        paste_c(img, pill("20 CUP x Rs 40 = Rs 800", 46, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        paste_c(img, pill("AADHA MERA: Rs 400", 46, (220, 70, 140), WHITE), W / 2, 310, eob((k - 0.4) / 0.2), rot=2)
        jt = word_t(h17, "jeb", h17["start"] + 1.6)
        if t > jt - 0.1:
            paste_c(img, glow_text("JEB: Rs 1,400!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 460, eob((t - jt + 0.1) / 0.2), rot=-3)
            paste_c(img, pill("GOAL Rs 30,000", 40, WHITE, INK), W / 2, 590, eob((t - jt - 0.3) / 0.2), rot=2)
    else:
        kk = t - h18["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 280, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 420 + q * 400, 0.9, rot=q * 200)

def sc_cliff36(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h19, s20, ol = L("cliff36")
    red = t > s20["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    tx = lerp(1400, 760, eo((t - h19["start"] - 0.2) / 0.8))
    truck_at(img, tx, 1110, t)
    cx_ = 560 + (lerp(0, 220, eo((t - s20["start"] - 0.3) / 1.2)) if red else 0)
    thela(img, cx_, 1290, t, False, not red)
    if red:   # the hook rope pulling the thela
        d = ImageDraw.Draw(img); d.line([(tx - 280, 920), (cx_ + 120, 1180)], fill=INK, width=8)
    draw_char(img, "S", 330, 1060, t, "shock", 0.74, arms=(-20, -150) if red else (-20, 20))
    draw_char(img, "H", 140, 1100, t, "shock", 0.76, arms=(-20, 110) if red else (-20, 20))
    if not red:
        k = t - h19["start"]
        paste_c(img, pill("TABHI…", 54, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        gt = word_t(h19, "committee", h19["start"] + 0.6)
        if t > gt - 0.1:
            paste_c(img, glow_text("COMMITTEE KI GAARI!", "Anton-Regular.ttf", 104, YEL, (230, 60, 70)), W / 2, 330, eob((t - gt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🚨", 100), 900, 520, eob((t - gt) / 0.25), rot=10 * math.sin(t * 12))
    else:
        k = t - s20["start"]
        stamp(img, "THELA UTHA RAHE HAIN!", W / 2, 330, k, RED, -5, 84)
        paste_c(img, emoji("😱", 100), 330, 720, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("☕", 90), cx_, 1000, eob((k - 0.4) / 0.25), rot=20 * math.sin(t * 10))

SC.update({"hook36": sc_hook36, "gate36": sc_gate36, "face36": sc_face36, "bilal36": sc_bilal36, "register36": sc_register36, "win36": sc_win36, "cliff36": sc_cliff36})


# ======================= Day 37: Thela Gaya! (the committee tows the thela to its godaam; Hamid chases the truck - "ruko! thela hamara hai!";
# Sadia: "11 baje Abbu ka order hai… bees cup!"; at the godaam: jurmana Rs 2,000 vs Rs 1,400 in his pocket; Bilal's Scheme 17: "deewar phalaang kar
# le aate hain!" - "pagal hai? phir hum bhi andar band!"; Sadia: "thela dono ka… jurmana bhi aadha aadha!" (Rs 1,000 each -> Rs 400);
# 10:58 run with 20 cups to Rasheed Sahab's daftar - "ek minute pehle? waah… pakke business wale!" (+Rs 400 -> Rs 800); cliffhanger: a notice
# stuck on the thela - "PERMIT… Rs 5,000?!")
@lru_cache(None)
def bg_godown():
    """Original committee godaam: yard behind a chain-link fence, seized carts inside, padlocked gate, sign board."""
    im = bg_road("day").copy(); d = ImageDraw.Draw(im)
    d.rectangle([0, 700, W, 1180], fill=(205, 195, 175))   # yard ground
    d.rectangle([40, 520, 600, 760], fill=(150, 150, 160), outline=INK, width=7)   # tin shed
    for k in range(9): d.line([(70 + k * 62, 530), (70 + k * 62, 755)], fill=(120, 120, 130), width=5)
    for j, (x, y, sc) in enumerate(((220, 900, 0.55), (520, 880, 0.5), (800, 900, 0.55))):   # seized carts
        paste_c(im, thela_img(False), x, y, sc, rot=(-4, 3, -2)[j])
    d.rectangle([0, 640, W, 1180], outline=None)
    for x in range(-400, W + 400, 46):   # chain-link mesh
        d.line([(x, 640), (x + 540, 1180)], fill=(110, 115, 125), width=3); d.line([(x + 540, 640), (x, 1180)], fill=(110, 115, 125), width=3)
    for x in (10, 360, 720, 1070): d.rectangle([x - 10, 600, x + 10, 1180], fill=(80, 85, 95), outline=INK, width=4)
    d.line([(0, 640), (W, 640)], fill=(80, 85, 95), width=10)
    d.rounded_rectangle([250, 380, 830, 500], radius=14, fill=(250, 245, 230), outline=INK, width=7)
    d.text((540, 425), "COMMITTEE GODAAM", font=fnt("Anton-Regular.ttf", 62), fill=RED, anchor="mm")
    d.text((540, 476), "ZABT SHUDA SAMAAN", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    d.line([(400, 500), (400, 640)], fill=INK, width=8); d.line([(680, 500), (680, 640)], fill=INK, width=8)
    return im
def padlock(img, x, y, sc=1.0):
    d = ImageDraw.Draw(img)
    d.arc([x - 36 * sc, y - 70 * sc, x + 36 * sc, y + 10 * sc], 180, 360, fill=(120, 120, 130), width=int(12 * sc))
    d.rounded_rectangle([x - 50 * sc, y - 30 * sc, x + 50 * sc, y + 60 * sc], radius=int(12 * sc), fill=(235, 180, 50), outline=INK, width=6)
    d.ellipse([x - 10 * sc, y + 4 * sc, x + 10 * sc, y + 24 * sc], fill=INK)
@lru_cache(None)
def challan_img(permit=False):
    """Original fine slip / notice (no real logos)."""
    im = Image.new("RGBA", (520, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 519, 639], fill=(252, 248, 232), outline=INK, width=7)
    d.rectangle([0, 0, 519, 110], fill=(230, 60, 70) if not permit else (40, 60, 120), outline=INK, width=7)
    d.text((260, 56), "NOTICE" if permit else "CHALLAN", font=fnt("Anton-Regular.ttf", 70), fill=WHITE, anchor="mm")
    f = fnt("Poppins-Black.ttf", 30)
    rows = ([("THELA:", "HAMID CHAI"), ("JAGAH:", "COLLEGE GATE"), ("WAJAH:", "BINA PERMIT")] if not permit else
            [("KAL SE:", "PERMIT ZAROORI"), ("WARNA:", "THELA ZABT"), ("FEES:", "")])
    for r_, (a, b) in enumerate(rows):
        d.text((30, 170 + r_ * 70), a, font=f, fill=(120, 120, 130), anchor="lm"); d.text((490, 170 + r_ * 70), b, font=f, fill=INK, anchor="rm")
    d.line([(30, 390), (490, 390)], fill=INK, width=4)
    d.text((260, 480), "Rs 5,000" if permit else "Rs 2,000", font=fnt("Anton-Regular.ttf", 120), fill=RED, anchor="mm")
    d.text((260, 590), "JURMANA" if not permit else "PERMIT FEES", font=fnt("Poppins-Black.ttf", 32), fill=(120, 120, 130), anchor="mm")
    return im
def hold_notes1000(img, x, y, sc): paste_c(img, notes_img(1000, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def hold_notes400(img, x, y, sc): paste_c(img, notes_img(400, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def hold_notes1000_l(img, x, y, sc): paste_c(img, notes_img(1000, 200), x - 130 * sc, y + 200 * sc, sc * 0.9, rot=8)
def hold_tray20(img, x, y, sc):
    tx, ty = x + 150 * sc, y + 150 * sc
    tray_cups(img, tx, ty, sc * 1.1, 6); tray_cups(img, tx, ty - 44 * sc, sc * 0.9, 5)
@lru_cache(None)
def bg_daftar():
    """Rasheed Sahab's accounts office (original): files on shelves, window, wall clock at 10:58."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 1180], fill=(225, 215, 185)); d.rectangle([0, 1180, W, H], fill=(150, 110, 80))
    for k in range(0, W, 120): d.line([(k, 1180), (k - 200, H)], fill=(130, 95, 70), width=4)
    d.rectangle([620, 260, 1000, 640], fill=(150, 205, 235), outline=INK, width=8); d.line([(810, 260), (810, 640)], fill=INK, width=6)
    d.rectangle([60, 420, 520, 1000], fill=(160, 110, 70), outline=INK, width=7)   # file shelf
    cols = [(230, 60, 70), (40, 110, 160), (240, 190, 60), (40, 140, 90)]
    for r_ in range(4):
        y0 = 440 + r_ * 140; d.line([(60, y0 + 124), (520, y0 + 124)], fill=INK, width=6)
        for c_ in range(8): d.rectangle([80 + c_ * 54, y0 + 10 + (c_ * 7 + r_ * 3) % 20, 124 + c_ * 54, y0 + 120], fill=cols[(c_ + r_) % 4], outline=INK, width=3)
    d.rounded_rectangle([640, 700, 980, 770], radius=10, fill=WHITE, outline=INK, width=5)
    d.text((810, 735), "HISAAB KITAAB DAFTAR", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    return im
def desk(img):
    d = ImageDraw.Draw(img)
    d.rectangle([520, 1120, 1080, 1180], fill=(130, 85, 50), outline=INK, width=7); d.rectangle([540, 1180, 1060, 1500], fill=(150, 100, 60), outline=INK, width=7)
    for k in range(3): d.rectangle([600 + k * 40, 1060 - k * 8, 760 + k * 40, 1120 - k * 8], fill=(250, 245, 230), outline=INK, width=4)
def wall_clock(img, t, m0, m1, k):
    hh = 10 + lerp(m0, m1, k) / 60
    clock(img, 290, 260, hh)
    paste_c(img, pill(f"10:{int(round(lerp(m0, m1, k))):02d}", 44, RED, WHITE), 290, 400, 1.0, rot=-3)

def sc_hook37(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_road("day"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 35 + int(25 * math.sin(t * 6)))))
    tx = 640 + 120 * t
    truck_at(img, tx, 1080, t)
    thela(img, tx - 470, 1240, t, False, False)
    d = ImageDraw.Draw(img); d.line([(tx - 280, 900), (tx - 360, 1150)], fill=INK, width=8)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 8, 900, 1350, (255, 230, 160)); img.alpha_composite(lay)
    draw_char(img, "H", 140 + 40 * math.sin(t * 9), 1120, t, "shock", 0.72, arms=(-150 + 20 * math.sin(t * 14), 150))

def sc_chase37(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_road("day"))
    c2, c3, s4 = L("chase37")
    tx = lerp(700, 1500, eo((t - c2["start"]) / 3.0))
    if t < c3["start"] + 1.0:
        truck_at(img, tx, 1080, t); thela(img, tx - 470, 1240, t, False, False)
        d = ImageDraw.Draw(img); d.line([(tx - 280, 900), (tx - 360, 1150)], fill=INK, width=8)
    if t < c3["start"]:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 900, 1380, (255, 230, 160)); img.alpha_composite(lay)
        draw_char(img, "H", 230 + 60 * math.sin(t * 10), 1120 - abs(math.sin(t * 10)) * 30, t, "shock", 0.74, arms=(-150 + 20 * math.sin(t * 14), 150))
        k = t - c2["start"]
        paste_c(img, bubble([("RUKO! RUKO!", RED), ("THELA HAMARA HAI!", INK)], 54, tail="left"), 440, 360, eob(k / 0.2), rot=-3 + 2 * math.sin(t * 12))
        for j in range(3):
            q = (k * 1.3 + j * 0.33) % 1
            paste_c(img, emoji("💨", 70), 60 - q * 60, 1260 - j * 50, 1 - q)
    elif t < s4["start"]:
        k = t - c3["start"]
        for j in range(5):   # dust cloud where the truck went
            q = min(1, k / 1.4); paste_c(img, emoji("💨", 120), 860 + j * 60 + q * 120, 1200 - j * 30, (1 - q) * 1.2)
        draw_char(img, "H", 420, 1130, t, "sad", 0.78, arms=(-20, -160) if k > 0.6 else (-150, 150))
        gt = word_t(c3, "nikal", c3["start"] + 0.5)
        if t > gt - 0.1: paste_c(img, glow_text("GAARI NIKAL GAYI!", "Anton-Regular.ttf", 112, YEL, (230, 60, 70)), W / 2, 330, eob((t - gt + 0.1) / 0.2), rot=-3)
        st = word_t(c3, "sarak", c3["start"] + 1.6)
        if t > st - 0.1:
            paste_c(img, pill("…AUR HAMID SARAK PAR!", 50, RED, WHITE), W / 2, 470, eob((t - st + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("😩", 100), 640, 760, eob((t - st) / 0.25))
    else:
        k = t - s4["start"]
        sx = lerp(1300, 760, eo(k / 0.5))
        draw_char(img, "S", sx, 1060, t, "shock", 0.76, arms=(-20, 110), hold=hold_phone)
        draw_char(img, "H", 330, 1130, t, "shock", 0.78, arms=(-20, 20))
        paste_c(img, bubble([("11 BAJE ABBU KA ORDER…", INK), ("BEES CUP!", (220, 70, 140))], 48, tail="right"), 560, 330, eob((k - 0.1) / 0.2))
        clock(img, 220, 620, 10 + 15 / 60 + k * 0.02)
        paste_c(img, pill("10:15", 44, RED, WHITE), 220, 750, eob((k - 0.3) / 0.2), rot=-3)
        bt = word_t(s4, "bees", s4["start"] + 1.6)
        if t > bt - 0.1:
            for j in range(5): paste_c(img, cup_img(), 560 + j * 70, 620 - (j % 2) * 20, eob((t - bt + 0.1 - j * 0.06) / 0.2) * 0.7)
            paste_c(img, pill("x 20", 46, WHITE, INK), 900, 720, eob((t - bt - 0.2) / 0.2), rot=6)

def sc_godown37(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_godown())
    g5, bt, g7, g8 = L("godown37")
    padlock(img, 540, 1000, 1.2 + (0.15 * math.sin(t * 20) if g5["start"] + 1.6 < t < g5["start"] + 2.2 else 0))
    draw_char(img, "H", 230, 1150, t, "sad" if t < bt["start"] else "shock", 0.76,
              arms=(-150, 20) if t < bt["start"] else (-20, 110), hold=None if t < g8["start"] else hold_notes1000)
    draw_char(img, "S", 860, 1110, t, "sad" if t < bt["start"] else "shock", 0.7, arms=(-20, 20))
    if t < bt["start"]:
        k = t - g5["start"]
        bd = word_t(g5, "band", g5["start"] + 2.0)
        paste_c(img, pill("COMMITTEE KA GODAAM", 50, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        if t > bd - 0.1:
            paste_c(img, glow_text("THELA ANDAR BAND!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 320, eob((t - bd + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🔒", 100), 720, 820, eob((t - bd) / 0.25))
    elif t < g8["start"]:
        k = t - bt["start"]
        paste_c(img, challan_img(False), W / 2, 640, eob(k / 0.2) * 0.85, rot=-4)
        if t > g7["start"] + 0.9: stamp(img, "JURMANA!", W / 2, 260, t - g7["start"] - 0.9, RED, -8, 110)
    else:
        k = t - g8["start"]
        paste_c(img, challan_img(False), 800, 560, 0.5, rot=-4)
        paste_c(img, pill("JEB: Rs 1,400", 58, WHITE, GRN), 330, 300, eob(k / 0.2), rot=-3)
        ct = word_t(g8, "chaudah", g8["start"] + 1.0)
        if t > ct - 0.1:
            paste_c(img, glow_text("Rs 600 KAM!", "Anton-Regular.ttf", 100, RED, (255, 200, 60)), 330, 520, eob((t - ct + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😰", 90), 560, 760, eob((t - ct) / 0.25))

def sc_bilal37(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_godown())
    l9, h10 = L("bilal37")
    padlock(img, 540, 1000, 1.2)
    bx = lerp(-250, 760, eo((t - l9["start"]) / 0.5))
    draw_char(img, "L", bx, 1060, t, "happy", 0.8, arms=(-150 + 10 * math.sin(t * 10), 130) if t < h10["start"] else (-20, 20), laugh=t < h10["start"])
    draw_char(img, "H", 260, 1140, t, "shock" if t < h10["start"] else "det", 0.74, arms=(-20, 20) if t < h10["start"] else (-150 + 15 * math.sin(t * 9), 20))
    if t < h10["start"]:
        k = t - l9["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 17", 46, (255, 130, 40), WHITE), W / 2, 190, eob(k / 0.2), rot=-3)
        paste_c(img, bubble([("FIKAR NA KAR!", INK), ("DEEWAR PHALAANG KAR…", (255, 130, 40))], 46, tail="right"), 580, 350, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("🪜", 140), 980, 820, eob((k - 0.5) / 0.25), rot=-10 + 5 * math.sin(t * 8))
        paste_c(img, emoji("🧗", 100), 900, 640 - 40 * abs(math.sin(t * 6)), eob((k - 0.8) / 0.25))
    else:
        k = t - h10["start"]
        paste_c(img, bubble([("PAGAL HAI?!", RED), ("PHIR HUM BHI ANDAR BAND!", INK)], 46, tail="left"), 470, 340, eob(k / 0.2))
        bd = word_t(h10, "band", h10["start"] + 1.4)
        if t > bd - 0.15:
            kk = t - bd + 0.15   # gag: bars slam over Bilal's face
            d = ImageDraw.Draw(img); yb = lerp(400, 700, eo(kk / 0.25))
            for j in range(6): d.rectangle([600 + j * 60, yb, 616 + j * 60, yb + 430], fill=(70, 75, 85), outline=INK, width=3)
            paste_c(img, emoji("😳", 90), 760, 560, eob((kk - 0.2) / 0.25))
            paste_c(img, emoji("🤦", 100), 260, 760, eob((kk - 0.3) / 0.25))

def sc_split37(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_godown())
    s11, h12 = L("split37")
    free = word_t(h12, "azaad", h12["end"] - 0.8)
    if t < free - 0.1: padlock(img, 540, 1000, 1.2)
    else:   # gate opens, the thela rolls out
        k = t - free + 0.1
        thela(img, lerp(540, 540, k), lerp(980, 1300, eo(k / 0.6)), t, False, False)
        paste_c(img, emoji("🔓", 100), 820, 860, eob(k / 0.25))
    draw_char(img, "S", 760, 1080, t, "det" if t < h12["start"] else "happy", 0.76, arms=(-20, 110) if t < h12["start"] + 1.2 else (-20, 20), hold=hold_notes1000 if t < h12["start"] + 1.2 else None)
    draw_char(img, "H", 230, 1130, t, "shock" if t < h12["start"] else "happy", 0.76, arms=(-20, 110) if t < h12["start"] + 1.2 else (-140, 140), hold=hold_notes1000 if t < h12["start"] + 1.2 else None, laugh=t > free)
    if t < h12["start"]:
        k = t - s11["start"]
        paste_c(img, bubble([("THELA DONO KA…", INK), ("JURMANA BHI AADHA!", (220, 70, 140))], 50, tail="right"), 560, 340, eob(k / 0.2))
        at = word_t(s11, "aadha", s11["start"] + 1.4)
        if t > at - 0.1: stamp(img, "50 / 50", W / 2, 560, t - at + 0.1, (220, 70, 140), -6, 120)
    else:
        k = t - h12["start"]
        paste_c(img, pill("Rs 1,000 + Rs 1,000 = Rs 2,000", 44, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        for j in range(2):   # notes fly to the gate
            q = eo((k - 0.6 - j * 0.3) / 0.6)
            if 0 < q < 1: paste_c(img, notes_img(1000, 200), lerp((380, 900)[j], 540, q), lerp(1050, 900, q), 0.8, rot=q * 180)
        if t > free - 0.1:
            stamp(img, "THELA AAZAAD!", W / 2, 360, t - free + 0.1, GRN, -6, 110)

def sc_office37(img, t, lt):
    T_NOW[0] = t
    o13, bt, f15 = L("office37")
    img.alpha_composite(bg_daftar())
    wall_clock(img, t, 58, 59, eo((t - bt["start"]) / 0.3))
    draw_char(img, "F", 800, 960, t, "det" if t < f15["start"] else ("shock" if t < f15["start"] + 1.3 else "happy"), 0.8,
              arms=(-20, 20) if t < f15["start"] + 1.3 else (-140, 140))
    desk(img)
    hx = lerp(-200, 330, eo((t - o13["start"]) / 0.9))
    run = t < bt["start"] + 0.4
    draw_char(img, "H", hx + (20 * math.sin(t * 12) if run else 0), 1140 - (abs(math.sin(t * 12)) * 25 if run else 0), t, "shock" if t < f15["start"] else "happy", 0.74, arms=(-20, 110), hold=hold_tray20)
    if t < bt["start"]:
        k = t - o13["start"]
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 700, 1350, (255, 230, 160)); img.alpha_composite(lay)
        paste_c(img, glow_text("BEES CUP… DAUD!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 560, eob((k - 0.6) / 0.2), rot=-3)
        for j in range(3):
            q = ((k * 1.4) + j * 0.33) % 1
            paste_c(img, emoji("💦", 44), hx + 60 + j * 30, 760 - q * 60, 1 - q)
    elif t < f15["start"]:
        stamp(img, "10:59!", W / 2, 640, t - bt["start"], GRN, -6, 130)
    else:
        k = t - f15["start"]
        paste_c(img, bubble([("EK MINUTE PEHLE?", INK), ("WAAH…", (40, 140, 80))], 52, tail="right"), 660, 400, eob(k / 0.2))
        pt = word_t(f15, "pakke", f15["start"] + 2.0)
        if t > pt - 0.1:
            stamp(img, "PAKKE BUSINESS WALE!", W / 2, 640, t - pt + 0.1, GRN, -5, 84)
            paste_c(img, emoji("👏", 100), 960, 900, eob((t - pt) / 0.25), rot=10 * math.sin(t * 10))

def sc_win37(img, t, lt):
    T_NOW[0] = t
    h16, h17 = L("win37")
    img.alpha_composite(bg_daftar())
    clock(img, 290, 260, 11.0)
    draw_char(img, "F", 800, 960, t, "happy", 0.8, arms=(-20, 110), hold=hold_cup)
    desk(img)
    draw_char(img, "H", 330, 1140, t, "happy", 0.76, arms=(-20, 110) if t < h17["start"] else (-140, 140), hold=hold_notes400 if t < h17["start"] else None, laugh=t > h17["start"])
    if t < h17["start"]:
        k = t - h16["start"]
        paste_c(img, pill("20 CUP x Rs 40 = Rs 800", 46, WHITE, INK), W / 2, 500, eob(k / 0.2), rot=-3)
        paste_c(img, pill("CHAAR SAU MERE: Rs 400", 46, (220, 70, 140), WHITE), W / 2, 610, eob((k - 0.4) / 0.2), rot=2)
        jt = word_t(h16, "jeb", h16["start"] + 1.6)
        if t > jt - 0.1:
            paste_c(img, glow_text("JEB: Rs 800!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 760, eob((t - jt + 0.1) / 0.2), rot=-3)
    else:
        kk = t - h17["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 560, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 680 + q * 400, 0.9, rot=q * 200)

def sc_cliff37(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h18, s19, ol = L("cliff37")
    red = t > s19["start"]
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 50 + int(30 * math.sin(t * 6)))))
    thela(img, 600, 1270, t, False, False)
    paste_c(img, challan_img(True), 640, 1180, 0.22, rot=-6)   # the notice stuck on the cart
    draw_char(img, "S", 900, 1060, t, "shock" if red else "n", 0.72, arms=(-20, -150) if red else (-20, 20))
    draw_char(img, "H", 230, 1110, t, "shock" if t > h18["start"] + 0.8 else "n", 0.76, arms=(-20, 20))
    k = t - h18["start"]
    if not red:
        paste_c(img, pill("PAR…", 54, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        nt = word_t(h18, "notice", h18["start"] + 0.7)
        if t > nt - 0.1:
            kk = t - nt + 0.1
            paste_c(img, challan_img(True), lerp(640, W / 2, eo(kk / 0.4)), lerp(1180, 640, eo(kk / 0.4)), lerp(0.22, 0.85, eo(kk / 0.4)), rot=-4)
    else:
        kk = t - s19["start"]
        paste_c(img, challan_img(True), W / 2, 640, 0.85 * (1 + 0.03 * math.sin(t * 10)), rot=-4)
        pt = word_t(s19, "paanch", s19["start"] + 0.8)
        if t > pt - 0.1:
            stamp(img, "PERMIT Rs 5,000?!", W / 2, 300, t - pt + 0.1, RED, -5, 96)
            paste_c(img, emoji("😱", 100), 900, 860, eob((t - pt) / 0.25))

SC.update({"hook37": sc_hook37, "chase37": sc_chase37, "godown37": sc_godown37, "bilal37": sc_bilal37, "split37": sc_split37, "office37": sc_office37, "win37": sc_win37, "cliff37": sc_cliff37})


# ======================= Day 38: Permit Ka Chakkar (permit Rs 5,000 by 5 PM, half each = Rs 2,500 vs Rs 800 in his pocket; the rival drops to
# Rs 15 and the customers walk over; Bilal's Scheme 18: "permit ki photocopy… rangeen!" - "jaali permit? seedha jail!"; Sadia: cricket final,
# 200 log -> thela at the ground, 80 cups, Hamid's half Rs 1,600 (Rs 2,400); still Rs 100 short - Ammi buys "ek chai… sau rupay ki!";
# 4:59 permit manzoor (Rs 0); cliffhanger: Seth Rauf - "mere paanch hazaar… aur tu thela chala raha hai?!")
@lru_cache(None)
def bg_committee():
    """Original committee office hall: green walls, a counter with a barred PERMIT KHIRKI, notice board, wall clock spot."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 1180], fill=(170, 200, 170)); d.rectangle([0, 1180, W, H], fill=(140, 140, 130))
    for k in range(0, W + 200, 110): d.line([(k, 1180), (k - 220, H)], fill=(120, 120, 112), width=4)
    d.rectangle([0, 1000, W, 1180], fill=(150, 180, 150))
    d.rectangle([380, 380, 1040, 1180], fill=(120, 90, 70), outline=INK, width=8)   # counter wall
    d.rectangle([470, 520, 950, 900], fill=(60, 70, 80), outline=INK, width=8)   # khirki opening
    d.rectangle([450, 900, 970, 950], fill=(150, 110, 80), outline=INK, width=6)   # sill
    d.rounded_rectangle([450, 410, 970, 500], radius=12, fill=(40, 60, 120), outline=INK, width=6)
    d.text((710, 455), "PERMIT KHIRKI", font=fnt("Anton-Regular.ttf", 62), fill=WHITE, anchor="mm")
    d.rounded_rectangle([40, 620, 330, 900], radius=8, fill=(200, 160, 110), outline=INK, width=6)   # notice board
    for j in range(4): d.rectangle([60 + (j % 2) * 135, 640 + (j // 2) * 125, 180 + (j % 2) * 135, 750 + (j // 2) * 125], fill=(250, 248, 235), outline=INK, width=3)
    d.text((185, 940), "COMMITTEE DAFTAR", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    return im
def khirki_bars(img):
    d = ImageDraw.Draw(img)
    for k in range(7): d.line([(500 + k * 66, 520), (500 + k * 66, 900)], fill=(70, 75, 85), width=8)
@lru_cache(None)
def thela_rival_p(price=15):
    """The rival cart with a new price sign."""
    im = thela_rival().copy(); d = ImageDraw.Draw(im)
    d.rounded_rectangle([70, 218, 370, 300], radius=12, fill=(230, 60, 70), outline=INK, width=5)
    d.text((220, 246), "SASTI CHAI", font=fnt("Anton-Regular.ttf", 36), fill=YEL, anchor="mm")
    d.text((220, 284), f"1 CUP • Rs {price}", font=fnt("Poppins-Black.ttf", 22), fill=WHITE, anchor="mm")
    return im
@lru_cache(None)
def permit_img(fake=False):
    """Original street-vendor permit (no real logos); fake = Bilal's colour photocopy."""
    im = Image.new("RGBA", (520, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, 519, 639], fill=(235, 250, 235) if not fake else (255, 230, 245), outline=INK, width=7)
    d.rectangle([0, 0, 519, 110], fill=(40, 140, 80) if not fake else (200, 80, 220), outline=INK, width=7)
    d.text((260, 56), "PERMIT", font=fnt("Anton-Regular.ttf", 76), fill=WHITE if not fake else YEL, anchor="mm")
    f = fnt("Poppins-Black.ttf", 30)
    for r_, (a, b) in enumerate((("THELA:", "HAMID CHAI"), ("JAGAH:", "COLLEGE GATE"), ("MUDDAT:", "1 SAAL"))):
        d.text((30, 170 + r_ * 70), a, font=f, fill=(120, 120, 130), anchor="lm"); d.text((490, 170 + r_ * 70), b, font=f, fill=INK, anchor="rm")
    d.ellipse([170, 400, 350, 580], outline=(40, 140, 80) if not fake else (255, 120, 200), width=10)
    d.text((260, 490), "MANZOOR" if not fake else "COPY", font=fnt("Anton-Regular.ttf", 44), fill=(40, 140, 80) if not fake else (255, 90, 190), anchor="mm")
    if fake:
        for k in range(6): d.line([(0, 120 + k * 90), (519, 60 + k * 90)], fill=(255, 200, 60), width=6)
    return im
def hold_permit(img, x, y, sc): paste_c(img, permit_img(False), x + 150 * sc, y + 170 * sc, sc * 0.5, rot=-8)
def hold_fake(img, x, y, sc): paste_c(img, permit_img(True), x - 150 * sc, y + 160 * sc, sc * 0.5, rot=10 + 6 * math.sin(T_NOW[0] * 9))
def hold_notes800(img, x, y, sc): paste_c(img, notes_img(800, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def hold_notes2400(img, x, y, sc): paste_c(img, notes_img("2,400", 240), x + 130 * sc, y + 200 * sc, sc * 0.85, rot=-8)
def hold_notes2500(img, x, y, sc): paste_c(img, notes_img("2,500", 240), x + 130 * sc, y + 200 * sc, sc * 0.85, rot=-8)
def hold_notes100_l(img, x, y, sc): paste_c(img, notes_img(100, 180), x - 140 * sc, y + 190 * sc, sc * 0.8, rot=10)
@lru_cache(None)
def bg_ground():
    """Original college cricket ground: sky, stands with a crowd, green field, pitch, stumps, boundary rope + scoreboard."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    for y in range(0, 700, 4):
        q = y / 700; d.rectangle([0, y, W, y + 4], fill=(int(lerp(110, 190, q)), int(lerp(180, 225, q)), int(lerp(240, 245, q))))
    d.rectangle([0, 520, W, 760], fill=(150, 150, 160), outline=INK, width=6)   # stands
    r = np.random.default_rng(38); cols = [(230, 60, 70), (40, 110, 160), (240, 190, 60), (40, 140, 90), (250, 250, 245), (150, 90, 160)]
    for row in range(3):
        for c_ in range(22):
            x = 20 + c_ * 49 + (row % 2) * 24; y = 560 + row * 62
            d.rounded_rectangle([x - 18, y + 8, x + 18, y + 50], radius=8, fill=cols[int(r.integers(0, 6))], outline=INK, width=3)
            d.ellipse([x - 14, y - 18, x + 14, y + 10], fill=(60, 45, 40), outline=INK, width=3)
    d.rectangle([0, 760, W, H], fill=(90, 170, 80))
    for k in range(0, H, 140): d.rectangle([0, 760 + k, W, 830 + k], fill=(100, 180, 88))
    d.line([(0, 840), (W, 840)], fill=WHITE, width=8)   # boundary rope
    d.polygon([(470, 860), (610, 860), (700, 1180), (380, 1180)], fill=(215, 190, 130))   # pitch
    for k in range(3): d.line([(520 + k * 20, 870), (520 + k * 20, 930)], fill=(245, 240, 220), width=7)
    return im
def crowd_cheer(img, t, k=1.0):
    for j in range(6):
        q = (t * 0.9 + j * 0.17) % 1
        paste_c(img, emoji(["🙌", "🎉", "📣"][j % 3], 60), 80 + j * 180, 600 - q * 80, k * (1 - q))

def sc_hook38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    thela(img, 760, 1270, t, False, False)
    paste_c(img, challan_img(True), W / 2 + 60, 640, 0.8 * (1 + 0.03 * math.sin(t * 10)), rot=-4)
    draw_char(img, "H", 200, 1110, t, "shock", 0.76, arms=(-20, 110), hold=hold_notes800)
    jt = word_t(LINES[0], "jeb", 1.8)
    if t > jt - 0.1:
        paste_c(img, pill("JEB: Rs 800", 60, WHITE, GRN), 300, 300, eob((t - jt + 0.1) / 0.2), rot=-3)
        paste_c(img, emoji("😰", 100), 110, 520, eob((t - jt) / 0.25))

def sc_office38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_committee())
    o2, s3, h4 = L("office38")
    draw_char(img, "M", 710, 700, t, "det", 0.62, arms=(-20, 20))
    khirki_bars(img)
    clock(img, 185, 500, 1.0)
    paste_c(img, pill("1:00 PM", 40, WHITE, INK), 185, 625, 1.0, rot=-3)
    walkers(img, t * 0.15, 1320, 3, 120, 0.62)   # slow queue shuffling
    draw_char(img, "S", 860, 1180, t, "det" if t < h4["start"] else "sad", 0.72, arms=(-20, 110) if s3["start"] < t < h4["start"] else (-20, 20), hold=hold_register if s3["start"] < t < h4["start"] else None)
    draw_char(img, "H", 230, 1200, t, "n" if t < s3["start"] else "shock", 0.74, arms=(-20, 110) if t > h4["start"] else (-20, 20), hold=hold_notes800 if t > h4["start"] else None)
    if t < s3["start"]:
        k = t - o2["start"]
        paste_c(img, pill("COMMITTEE DAFTAR", 54, WHITE, INK), W / 2, 170, eob(k / 0.2), rot=-3)
        pt = word_t(o2, "paanch", o2["start"] + 1.2)
        if t > pt - 0.1:
            stamp(img, "SHAAM 5 BAJE TAK!", W / 2, 330, t - pt + 0.1, RED, -5, 92)
            paste_c(img, emoji("⏰", 100), 930, 220, eob((t - pt) / 0.25), rot=12 * math.sin(t * 12))
    elif t < h4["start"]:
        k = t - s3["start"]
        paste_c(img, bubble([("AADHA AADHA…", INK), ("Rs 2,500 TUMHARE!", (220, 70, 140))], 48, tail="right"), 560, 260, eob(k / 0.2))
        paste_c(img, pill("PERMIT: Rs 5,000 = 2,500 + 2,500", 38, WHITE, (40, 60, 120)), W / 2, 990, eob((k - 0.4) / 0.2), rot=2)
    else:
        k = t - h4["start"]
        paste_c(img, pill("HAMID: Rs 800", 56, WHITE, GRN), W / 2, 200, eob(k / 0.2), rot=-3)
        at = word_t(h4, "aath", h4["start"] + 1.0)
        if t > at - 0.1:
            paste_c(img, glow_text("Rs 1,700 KAM!", "Anton-Regular.ttf", 120, RED, (255, 200, 60)), W / 2, 350, eob((t - at + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😩", 90), 430, 940, eob((t - at) / 0.25))

def sc_rival38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h5, bt, h7 = L("rival38")
    rx = 840
    draw_char(img, "W", rx, 950, t, "happy", 0.74, arms=(-20, -130), laugh=t > bt["start"])
    paste_c(img, thela_rival_p(15), rx, 1270, 1.0); steam(img, rx - 80, 1150, t, 3, 0.55)
    thela(img, 260, 1290, t, False, True)
    draw_char(img, "H", 300, 990, t, "shock" if t < h7["start"] else "sad", 0.76, arms=(-20, 20) if t < h7["start"] else (-150, 20))
    if bt["start"] - 0.3 < t:   # students walk over to the rival cart
        q = eo((t - bt["start"] + 0.3) / 1.0)
        d = ImageDraw.Draw(img)
        for j in range(4):
            x = lerp(260 + j * 70, 600 + j * 110, q); c = [(90, 140, 190), (200, 150, 90), (150, 110, 160), (120, 160, 110)][j]
            bob = abs(math.sin(t * 9 + j)) * 8 * (1 - q * 0.6); sc_ = 0.62; y = 1230
            d.rounded_rectangle([x - 60 * sc_, y - 60 * sc_ - bob, x + 60 * sc_, y + 300 * sc_ - bob], radius=28, fill=c, outline=INK, width=5)
            d.ellipse([x - 50 * sc_, y - 180 * sc_ - bob, x + 50 * sc_, y - 70 * sc_ - bob], fill=(60, 45, 40), outline=INK, width=5)
    if t < bt["start"]:
        k = t - h5["start"]
        paste_c(img, pill("UPAR SE… SAAMNE WALA!", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        pt = word_t(h5, "pandrah", h5["start"] + 2.2)
        if t > pt - 0.1:
            paste_c(img, glow_text("Rs 15!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), 780, 430, eob((t - pt + 0.1) / 0.2), rot=4)
            paste_c(img, emoji("😨", 90), 120, 820, eob((t - pt) / 0.25))
    elif t < h7["start"]:
        stamp(img, "Rs 15?!", W / 2, 380, t - bt["start"], RED, -6, 130)
    else:
        k = t - h7["start"]
        stamp(img, "SAARE GAHAK UDHAR!", W / 2, 330, k, RED, -5, 90)
        paste_c(img, emoji("💸", 90), 140, 620, eob((k - 0.2) / 0.25), rot=-10)

def sc_bilal38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l8, h9 = L("bilal38")
    thela(img, 820, 1290, t, False, True)
    bx = lerp(-250, 720, eo((t - l8["start"]) / 0.5))
    draw_char(img, "L", bx, 1040, t, "happy", 0.8, arms=(-150 + 10 * math.sin(t * 10), 20) if t < h9["start"] else (-150, 20), hold=hold_fake, laugh=t < h9["start"])
    draw_char(img, "H", 250, 1120, t, "shock" if t < h9["start"] else "det", 0.76, arms=(-20, 20) if t < h9["start"] else (-150 + 15 * math.sin(t * 9), 20))
    if t < h9["start"]:
        k = t - l8["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 18", 46, (255, 130, 40), WHITE), W / 2, 190, eob(k / 0.2), rot=-3)
        ft = word_t(l8, "photo", l8["start"] + 1.6)
        if t > ft - 0.1:
            paste_c(img, bubble([("PERMIT KI PHOTOCOPY…", INK), ("RANGEEN!", (200, 80, 220))], 46, tail="right"), 580, 340, eob((t - ft + 0.1) / 0.2))
            for j in range(5):
                q = (t * 0.8 + j * 0.2) % 1
                paste_c(img, emoji("✨", 50), 520 + j * 90, 760 - q * 120, 1 - q)
    else:
        k = t - h9["start"]
        paste_c(img, bubble([("JAALI PERMIT?!", RED), ("SEEDHA JAIL!", INK)], 52, tail="left"), 470, 340, eob(k / 0.2))
        jt = word_t(h9, "jail", h9["start"] + 1.3)
        if t > jt - 0.15:   # gag: jail bars slam over Bilal
            kk = t - jt + 0.15
            d = ImageDraw.Draw(img); yb = lerp(380, 690, eo(kk / 0.25))
            for j in range(6): d.rectangle([560 + j * 60, yb, 576 + j * 60, yb + 430], fill=(70, 75, 85), outline=INK, width=3)
            paste_c(img, emoji("🚓", 110), 950, 600, eob((kk - 0.1) / 0.25))
            paste_c(img, emoji("😳", 90), 720, 560, eob((kk - 0.2) / 0.25))

def sc_ground38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_ground())
    s10, h11, bt, h13 = L("ground38")
    crowd_cheer(img, t, 1.0 if t > h11["start"] else 0.5)
    tx = lerp(1300, 760, eo((t - h11["start"]) / 0.7)) if t > h11["start"] else 1400
    if t > h11["start"]: thela(img, tx, 1300, t, False, True)
    draw_char(img, "S", 820 if t < h11["start"] else 980, 1060, t, "happy", 0.72, arms=(-20, -150) if t < h11["start"] else (-20, 110), hold=None if t < h11["start"] else hold_cups2)
    draw_char(img, "H", 260, 1130, t, "shock" if t < h11["start"] else "happy", 0.76, arms=(-20, 110) if t > h11["start"] else (-20, 20), hold=hold_cup if t > h11["start"] else None, laugh=t > bt["start"])
    if t < h11["start"]:
        k = t - s10["start"]
        paste_c(img, bubble([("AAJ CRICKET FINAL!", INK), ("200 LOG!", (220, 70, 140))], 52, tail="right"), 560, 300, eob(k / 0.2))
        paste_c(img, emoji("🏏", 110), 160, 470, eob((k - 0.3) / 0.25), rot=-20)
    elif t < h13["start"]:
        k = t - h11["start"]
        for j, w_ in enumerate(("chhakka", "chai")):
            wt = word_t(h11, w_, h11["start"] + 1.4 + j * 0.6)
            if t > wt - 0.1: paste_c(img, pill(("CHHAKKA!", "CHAI!")[j], 60, (YEL, WHITE)[j], INK), (300, 760)[j], 260 + j * 110, eob((t - wt + 0.1) / 0.2), rot=(-5, 4)[j])
        if t > bt["start"] - 0.1:   # the ball flies over the crowd
            kk = t - bt["start"] + 0.1
            paste_c(img, emoji("⚾", 70), lerp(500, 1100, kk / 0.9), 900 - 700 * kk + 500 * kk * kk, 1.0, rot=kk * 500)
            stamp(img, "CHHAKKA!", W / 2, 620, kk, (40, 140, 80), -6, 130)
    else:
        k = t - h13["start"]
        paste_c(img, pill("80 CUP x Rs 40 = Rs 3,200", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        ht = word_t(h13, "solah", h13["start"] + 1.0)
        if t > ht - 0.1:
            paste_c(img, glow_text("MERA HISSA: Rs 1,600!", "Anton-Regular.ttf", 100, YEL, (40, 160, 90)), W / 2, 360, eob((t - ht + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("💰", 90), 140, 560, eob((t - ht) / 0.25))

def sc_ammi38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_ground())
    h14, a15, h16 = L("ammi38")
    thela(img, 760, 1300, t, False, True)
    ax = lerp(1350, 830, eo((t - a15["start"] + 0.3) / 0.6)) if t > a15["start"] - 0.3 else 1500
    if t > a15["start"] - 0.3:
        draw_char(img, "A", ax, 1050, t, "happy", 0.78, arms=(-130, 20), hold=hold_notes100_l)
    draw_char(img, "H", 260, 1130, t, "sad" if t < a15["start"] else ("shock" if t < h16["start"] else "happy"), 0.76,
              arms=(-20, 110) if t < a15["start"] else (-20, 20) if t < h16["start"] else (-140, 140), hold=hold_notes2400 if t < a15["start"] else None, laugh=t > h16["start"] + 0.4)
    if t < a15["start"]:
        k = t - h14["start"]
        paste_c(img, pill("Rs 2,400 / Rs 2,500", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        st = word_t(h14, "sau", h14["start"] + 0.9)
        if t > st - 0.1:
            stamp(img, "Rs 100 KAM!", W / 2, 390, t - st + 0.1, RED, -5, 110)
            paste_c(img, emoji("😫", 90), 430, 800, eob((t - st) / 0.25))
    elif t < h16["start"]:
        k = t - a15["start"]
        paste_c(img, bubble([("EK CHAI DENA…", INK), ("Rs 100 KI!", (230, 90, 140))], 52, tail="right"), 580, 300, eob(k / 0.2))
        paste_c(img, emoji("☕", 100), 900, 560, eob((k - 0.4) / 0.25), rot=8 * math.sin(t * 6))
    else:
        k = t - h16["start"]
        paste_c(img, glow_text("SAB SE MEHNGI CHAI!", "Anton-Regular.ttf", 104, YEL, (230, 90, 140)), W / 2, 300, eob(k / 0.2), rot=-3)
        for j in range(6):
            q = (k * 0.7 + j * 0.17) % 1
            paste_c(img, emoji("❤️", 54), 200 + j * 130, 820 - q * 260, 1 - q)

def sc_permit38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_committee())
    h17, bt = L("permit38")
    sh = eo((t - h17["start"]) / 2.0)   # the shutter is coming down
    draw_char(img, "M", 710, 700, t, "det" if t < bt["start"] else "happy", 0.62, arms=(-20, 20))
    d = ImageDraw.Draw(img); d.rectangle([470, 520, 950, 520 + 190 * sh], fill=(150, 150, 160), outline=INK, width=6)
    for k in range(int(190 * sh) // 24): d.line([(470, 540 + k * 24), (950, 540 + k * 24)], fill=(120, 120, 130), width=3)
    khirki_bars(img)
    clock(img, 185, 500, 4 + 59 / 60)
    paste_c(img, pill("4:59 PM", 46, RED, WHITE), 185, 625, 1.0, rot=-3)
    run = t < h17["start"] + 0.9
    hx = lerp(-200, 330, eo((t - h17["start"]) / 0.8))
    draw_char(img, "S", 880, 1190, t, "shock" if t < bt["start"] else "happy", 0.72, arms=(-20, 20) if t < bt["start"] else (-140, 140))
    draw_char(img, "H", hx + (20 * math.sin(t * 12) if run else 0), 1200 - (abs(math.sin(t * 12)) * 25 if run else 0), t,
              "shock" if t < bt["start"] else "happy", 0.74, arms=(-20, 110), hold=hold_notes2500 if t < bt["start"] else hold_permit)
    k = t - h17["start"]
    if t < bt["start"]:
        if run:
            lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 10, 900, 1450, (255, 230, 160)); img.alpha_composite(lay)
        mt = word_t(h17, "manzoor", h17["start"] + 2.2)
        if t < mt - 0.1: paste_c(img, glow_text("4:59!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 230, eob(k / 0.2), rot=-3)
        if t > mt - 0.1:
            stamp(img, "PERMIT MANZOOR!", W / 2, 300, t - mt + 0.1, GRN, -5, 96)
    else:
        kk = t - bt["start"]
        paste_c(img, permit_img(False), 640, 760, eob(kk / 0.2) * 0.7, rot=-4)
        stamp(img, "PERMIT MANZOOR!", W / 2, 300, 1.0, GRN, -5, 96)

def sc_win38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h19, h20 = L("win38")
    thela(img, 620, 1270, t, False, True)
    paste_c(img, permit_img(False), 700, 1180, 0.2, rot=-6)   # the permit stuck on the cart
    draw_char(img, "S", 920, 1060, t, "happy", 0.72, arms=(-20, 20) if t < h20["start"] else (-140, 140), laugh=t > h20["start"])
    draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-20, 20) if t < h20["start"] else (-140, 140), laugh=t > h20["start"])
    if t < h20["start"]:
        k = t - h19["start"]
        paste_c(img, pill("JEB: Rs 0", 60, WHITE, RED), 300, 230, eob(k / 0.2), rot=-3)
        pt = word_t(h19, "thela", h19["start"] + 1.6)
        if t > pt - 0.1:
            paste_c(img, glow_text("THELA HAMARA!", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 420, eob((t - pt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🎉", 90), 900, 300, eob((t - pt) / 0.25))
    else:
        kk = t - h20["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 420, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 560 + q * 400, 0.9, rot=q * 200)

def sc_cliff38(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    r21, ol = L("cliff38")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 45 + int(30 * math.sin(t * 6)))))
    thela(img, 560, 1290, t, False, False)
    paste_c(img, permit_img(False), 640, 1200, 0.2, rot=-6)
    rx = lerp(1350, 850, eo((t - r21["start"]) / 0.5))
    draw_char(img, "R", rx, 980, t, "det", 0.9, arms=(-20, -140 + 15 * math.sin(t * 9)))
    draw_char(img, "H", 200, 1110, t, "shock", 0.76, arms=(-20, 20))
    k = t - r21["start"]
    if t < ol["start"]:
        paste_c(img, glow_text("SETH RAUF!", "Anton-Regular.ttf", 130, YEL, (40, 110, 70)), W / 2, 220, eob(k / 0.2), rot=-3)
        pt = word_t(r21, "paanch", r21["start"] + 0.9)
        if t > pt - 0.1:
            paste_c(img, bubble([("MERE Rs 5,000…", RED), ("AUR TU THELA?!", INK)], 52, tail="right"), 520, 400, eob((t - pt + 0.1) / 0.2))
            paste_c(img, emoji("😠", 100), 960, 620, eob((t - pt) / 0.25), rot=10 * math.sin(t * 10))

SC.update({"hook38": sc_hook38, "office38": sc_office38, "rival38": sc_rival38, "bilal38": sc_bilal38, "ground38": sc_ground38,
           "ammi38": sc_ammi38, "permit38": sc_permit38, "win38": sc_win38, "cliff38": sc_cliff38})

# ======================= Day 39: Seth Ka Gussa
@lru_cache(None)
def cooker_img():
    """Original pressure cooker (no brand): steel pot, black handle, whistle on the lid."""
    im = Image.new("RGBA", (360, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([40, 110, 300, 290], radius=30, fill=(195, 198, 208), outline=INK, width=7)
    d.ellipse([30, 80, 310, 140], fill=(215, 218, 226), outline=INK, width=7)
    d.rounded_rectangle([250, 92, 355, 122], radius=12, fill=(40, 40, 46), outline=INK, width=5)   # handle
    d.rectangle([155, 40, 185, 92], fill=(60, 60, 66), outline=INK, width=5); d.ellipse([145, 22, 195, 58], fill=(70, 70, 76), outline=INK, width=5)   # whistle
    d.line([(70, 170), (270, 170)], fill=(165, 168, 178), width=6)
    return im
@lru_cache(None)
def thermos_img():
    im = Image.new("RGBA", (160, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 60, 140, 330], radius=30, fill=(220, 70, 120), outline=INK, width=7)
    d.rounded_rectangle([34, 10, 126, 70], radius=14, fill=(250, 250, 245), outline=INK, width=6)
    d.rectangle([20, 170, 140, 210], fill=(250, 220, 90), outline=INK, width=5)
    d.text((80, 190), "CHAI", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    return im
def hold_thermos(img, x, y, sc): paste_c(img, thermos_img(), x + 150 * sc, y + 150 * sc, sc * 0.6, rot=-10)
def hold_cooker(img, x, y, sc): paste_c(img, cooker_img(), x + 160 * sc, y + 170 * sc, sc * 0.6, rot=-6 + 4 * math.sin(T_NOW[0] * 14))
@lru_cache(None)
def thela_rival_free():
    im = thela_rival().copy(); d = ImageDraw.Draw(im)
    d.rounded_rectangle([70, 218, 370, 300], radius=12, fill=(40, 160, 90), outline=INK, width=5)
    d.text((220, 246), "MUFT CHAI!", font=fnt("Anton-Regular.ttf", 36), fill=YEL, anchor="mm")
    d.text((220, 284), "KAL SE • Rs 0", font=fnt("Poppins-Black.ttf", 22), fill=WHITE, anchor="mm")
    return im

def sc_hook39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    thela(img, 560, 1290, t, False, True)
    draw_char(img, "R", 860, 980, t, "det", 0.9, arms=(-20, -140 + 15 * math.sin(t * 9)))
    draw_char(img, "H", 200, 1110, t, "shock", 0.76, arms=(-20, 20))
    h0 = LINES[0]
    zt = word_t(h0, "zero", h0["start"] + 2.0)
    if t > zt - 0.1:
        paste_c(img, pill("JEB: Rs 0", 60, WHITE, RED), 300, 300, eob((t - zt + 0.1) / 0.2), rot=-3)
        paste_c(img, emoji("😰", 100), 110, 520, eob((t - zt) / 0.25))

def sc_rauf39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    r2, h3, r4 = L("rauf39")
    thela(img, 560, 1290, t, False, True)
    paste_c(img, permit_img(False), 640, 1200, 0.2, rot=-6)
    draw_char(img, "R", 860, 980, t, "det", 0.9, arms=(-20, -140 + 15 * math.sin(t * 9)) if t < h3["start"] or t > r4["start"] else (-20, 20))
    draw_char(img, "H", 200, 1110, t, "shock" if t < h3["start"] else ("det" if t < r4["start"] else "shock"), 0.76,
              arms=(-20, 20) if t < h3["start"] else ((-150, 150) if t < r4["start"] else (-20, 20)))
    if t < h3["start"]:
        k = t - r2["start"]
        paste_c(img, glow_text("SETH RAUF!", "Anton-Regular.ttf", 120, YEL, (40, 110, 70)), W / 2, 210, eob(k / 0.2), rot=-3)
        tt = word_t(r2, "thela", r2["start"] + 2.0)
        paste_c(img, bubble([("RAAT KA KAAM CHHODA…", INK), ("AUR DIN MEIN THELA?!", RED)], 46, tail="right"), 560, 400, eob((t - r2["start"] - 0.4) / 0.2))
        if t > tt - 0.1: paste_c(img, emoji("😠", 100), 980, 640, eob((t - tt) / 0.25), rot=10 * math.sin(t * 10))
    elif t < r4["start"]:
        k = t - h3["start"]
        paste_c(img, bubble([("SETH…", INK), ("RAAT KO BHI AAUNGA!", (40, 110, 70))], 50, tail="left"), 470, 360, eob(k / 0.2))
        paste_c(img, emoji("🙏", 90), 420, 760, eob((k - 0.2) / 0.25))
    else:
        k = t - r4["start"]
        paste_c(img, bubble([("PAISE AAJ…", INK), ("WARNA THELA BAND!", RED)], 52, tail="right"), 560, 360, eob(k / 0.2))
        bt = word_t(r4, "band", r4["start"] + 1.4)
        if t > bt - 0.1: stamp(img, "THELA BAND?!", W / 2, 700, t - bt + 0.1, RED, -6, 110)

def sc_ketli39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h5, bt, s7 = L("ketli39")
    gone = t > h5["start"] + 1.0
    thela(img, 560, 1290, t, False, not gone, kettle=not gone)
    rx = 820 if not gone else lerp(820, 1180, min(1.0, (t - h5["start"] - 1.0) / 3.0))
    draw_char(img, "R", rx, 980, t, "det", 0.9, arms=(-20, 110) if gone else (-20, 20), hold=hold_kettle if gone else None)
    draw_char(img, "H", 200, 1110, t, "shock" if t < s7["start"] else "sad", 0.76, arms=(-150, 20) if gone and t < s7["start"] else (-20, 20))
    if t > s7["start"] - 0.5:
        sx = lerp(1300, 860, eo((t - s7["start"] + 0.5) / 0.5))
        draw_char(img, "S", sx, 1060, t, "shock", 0.72, arms=(-20, -150))
    if t < bt["start"]:
        k = t - h5["start"]
        paste_c(img, pill("JAATE JAATE…", 54, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        if gone:
            paste_c(img, glow_text("KETLI BHI GAYI!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 390, eob((t - h5["start"] - 1.0) / 0.2), rot=-3)
    elif t < s7["start"]:
        stamp(img, "NO KETLI = NO CHAI!", W / 2, 380, t - bt["start"], RED, -5, 92)
        paste_c(img, emoji("😱", 110), 200, 700, eob((t - bt["start"]) / 0.2))
    else:
        k = t - s7["start"]
        paste_c(img, bubble([("11 BAJE ABBU KA ORDER…", INK), ("BEES CUP!", (220, 70, 140))], 48, tail="right"), 580, 300, eob(k / 0.2))
        clock(img, 160, 560, 10 + 40 / 60)
        paste_c(img, pill("10:40 AM", 44, RED, WHITE), 160, 690, eob((k - 0.2) / 0.2), rot=-3)

def sc_bilal39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l8, h9, bt, l11 = L("bilal39")
    thela(img, 560, 1290, t, False, False, kettle=False)
    pop = t > bt["start"] - 0.2
    bx = lerp(-250, 700, eo((t - l8["start"]) / 0.5))
    if not pop:
        draw_char(img, "L", bx, 1040, t, "happy", 0.8, arms=(-20, 110), hold=hold_cooker, laugh=True)
    else:
        draw_char(img, "L", 700, 1040, t, "shock" if t < l11["start"] else "happy", 0.8, arms=(-150, 150), laugh=t > l11["start"])
        paste_c(img, cooker_img(), 560, 1080, 0.55)
    draw_char(img, "H", 230, 1120, t, "shock" if t < l11["start"] else "sad", 0.76, arms=(-20, 20) if t < bt["start"] else (-150, 150))
    if t < h9["start"]:
        k = t - l8["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 19", 46, (255, 130, 40), WHITE), W / 2, 190, eob(k / 0.2), rot=-3)
        ct = word_t(l8, "pressure", l8["start"] + 1.0)
        if t > ct - 0.1:
            paste_c(img, bubble([("PRESSURE COOKER", INK), ("MEIN CHAI!", (255, 120, 40))], 48, tail="right"), 600, 360, eob((t - ct + 0.1) / 0.2))
    elif t < bt["start"]:
        k = t - h9["start"]
        st = word_t(h9, "seeti", h9["start"] + 0.1)
        if t > st - 0.1:
            paste_c(img, glow_text("SEETI!", "Anton-Regular.ttf", 140, WHITE, (255, 120, 40)), 760, 300, eob((t - st + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 30)), rot=6)
            steam(img, 690, 920, t * 3, 5, 1.2)
    if pop:   # gag: chai fountain out of the cooker, then rains down on everyone
        kk = t - bt["start"] + 0.2
        d = ImageDraw.Draw(img)
        top = 1010 - min(1.0, kk / 0.3) * 620
        for j in range(int((1010 - top) / 22) + 1):   # wobbly chai fountain from the cooker whistle
            y = 1010 - j * 22; w = 22 + j * 1.2 + 6 * math.sin(t * 20 + j)
            d.ellipse([560 - w + 8 * math.sin(t * 15 + j * 0.7), y - 20, 560 + w + 8 * math.sin(t * 15 + j * 0.7), y + 20], fill=(190, 125, 70, 235))
        if kk > 0.25:
            for j in range(10):   # splash crown
                a = math.pi * (0.1 + 0.8 * j / 9); r = 60 + 40 * ((kk * 3) % 1)
                d.ellipse([560 - math.cos(a) * r * 2 - 16, top - math.sin(a) * r - 16, 560 - math.cos(a) * r * 2 + 16, top - math.sin(a) * r + 16], fill=(190, 125, 70, 220), outline=INK, width=2)
        for j in range(18):
            q = (kk * 0.9 + j * 0.055) % 1
            x = 120 + (j * 137) % 860; y = 200 + q * 1000
            d.ellipse([x - 12, y - 18, x + 12, y + 18], fill=(190, 125, 70, 220), outline=INK, width=2)
        if t < l11["start"]: stamp(img, "CHAI HAWA MEIN!", W / 2, 300, kk, (190, 110, 50), -5, 100)
        else:
            paste_c(img, bubble([("CHAI NAHI…", INK), ("BAARISH HAI!", (40, 110, 200))], 52, tail="right"), 600, 330, eob((t - l11["start"]) / 0.2))
            paste_c(img, emoji("😂", 90), 960, 620, eob((t - l11["start"] - 0.3) / 0.25), rot=10 * math.sin(t * 8))
            paste_c(img, emoji("☔", 90), 140, 620, eob((t - l11["start"] - 0.5) / 0.25))

def sc_hotel39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    h12, s13, bt, r15 = L("hotel39")
    draw_char(img, "R", 820, 980, t, "det" if t < r15["start"] else "shock", 0.92, arms=(-20, 20) if t < bt["start"] else (-20, 110), hold=hold_cup if t > bt["start"] else None)
    draw_char(img, "S", 540, 1060, t, "det" if t < r15["start"] else "happy", 0.72, arms=(-20, 110) if t < bt["start"] else (-20, 20), hold=hold_thermos if t > s13["start"] - 0.2 and t < bt["start"] else None)
    draw_char(img, "H", 200, 1110, t, "sad" if t < s13["start"] else ("shock" if t < r15["start"] else "happy"), 0.76, arms=(-20, 20) if t < r15["start"] else (-150, 150))
    if t < s13["start"]:
        k = t - h12["start"]
        paste_c(img, pill("AAKHRI UMEED…", 56, WHITE, INK), W / 2, 520, eob(k / 0.2), rot=-3)
        ht = word_t(h12, "hotel", h12["start"] + 1.4)
        if t > ht - 0.1: paste_c(img, emoji("🙏", 100), 200, 700, eob((t - ht) / 0.25))
    elif t < bt["start"]:
        k = t - s13["start"]
        paste_c(img, bubble([("SETH JI, THERMOS KI CHAI…", INK), ("EK GHOONT!", (220, 70, 140))], 44, tail="left"), 520, 580, eob(k / 0.2))
    elif t < r15["start"]:
        k = t - bt["start"]
        paste_c(img, pill("SLURRRP…", 70, YEL, INK), W / 2, 560, eob(k / 0.15), rot=-4)
        paste_c(img, emoji("😶", 100), 950, 560, eob((k - 0.2) / 0.2))
    else:
        k = t - r15["start"]
        paste_c(img, glow_text("WAAH!", "Anton-Regular.ttf", 160, YEL, (40, 160, 90)), W / 2, 530, eob(k / 0.2), rot=-4)
        ht = word_t(r15, "hotel", r15["start"] + 1.0)
        if t > ht - 0.1:
            paste_c(img, pill("MERE HOTEL SE ACHHI!", 54, WHITE, (40, 110, 70)), W / 2, 700, eob((t - ht + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("😋", 100), 980, 620, eob((t - ht) / 0.25))

def sc_deal39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    r16, h17, r18 = L("deal39")
    give = t > r18["start"] + 0.6
    draw_char(img, "R", 820, 980, t, "happy", 0.92, arms=(-20, -120) if t < r18["start"] else (-20, 110), hold=hold_kettle if t > r18["start"] and not give else None, laugh=t > r18["start"] + 1.0)
    draw_char(img, "S", 540, 1060, t, "happy", 0.72, arms=(-140, 140) if h17["start"] < t < r18["start"] else (-20, 20))
    draw_char(img, "H", 200, 1110, t, "shock" if t < h17["start"] else "happy", 0.76, arms=(-20, 110) if give else ((-150, 150) if t > h17["start"] else (-20, 20)), hold=hold_kettle if give else None, laugh=give)
    if t < h17["start"]:
        k = t - r16["start"]
        paste_c(img, pill("SETH KI DEAL:", 54, WHITE, INK), W / 2, 470, eob(k / 0.2), rot=-3)
        paste_c(img, pill("ROZ 30 CUP = HOTEL", 50, YEL, INK), W / 2, 585, eob((k - 0.4) / 0.2), rot=2)
        pt = word_t(r16, "paanch", r16["start"] + 2.0)
        if t > pt - 0.1: paste_c(img, pill("Rs 500 ROZ KARZE MEIN", 50, WHITE, (40, 110, 70)), W / 2, 700, eob((t - pt + 0.1) / 0.2), rot=-2)
    elif t < r18["start"]:
        k = t - h17["start"]
        paste_c(img, pill("Rs 5,000 ÷ 500 = 10 DIN", 52, WHITE, INK), W / 2, 480, eob(k / 0.2), rot=-3)
        kt = word_t(h17, "karza", h17["start"] + 0.9)
        if t > kt - 0.1:
            stamp(img, "KARZA KHATAM!", W / 2, 640, t - kt + 0.1, GRN, -5, 110)
            paste_c(img, emoji("🤝", 110), 160, 640, eob((t - kt) / 0.25))
    else:
        k = t - r18["start"]
        paste_c(img, bubble([("AUR YEH LO…", INK), ("KETLI BHI!", (40, 110, 70))], 52, tail="right"), 600, 580, eob(k / 0.2))
        if give: paste_c(img, emoji("😂", 90), 960, 640, eob((k - 0.6) / 0.25), rot=10 * math.sin(t * 8))

def sc_win39(img, t, lt):
    T_NOW[0] = t
    h19, h20 = L("win39")
    if t < h20["start"]:
        img.alpha_composite(bg_daftar())
        clock(img, 290, 260, 11.0); paste_c(img, pill("11:00", 44, GRN, WHITE), 290, 400, 1.0, rot=-3)
        draw_char(img, "F", 800, 960, t, "happy", 0.8, arms=(-140, 140))
        desk(img)
        draw_char(img, "H", 330, 1140, t, "happy", 0.74, arms=(-20, 110), hold=hold_tray20)
        k = t - h19["start"]
        stamp(img, "11:00 • TIME PAR!", W / 2, 560, k, GRN, -5, 96)
        bt = word_t(h19, "bees", h19["start"] + 1.0)
        if t > bt - 0.1: paste_c(img, pill("+ Rs 400", 64, WHITE, GRN), W / 2, 720, eob((t - bt + 0.1) / 0.2), rot=3)
    else:
        img.alpha_composite(bg_college())
        thela(img, 620, 1270, t, False, True)
        draw_char(img, "S", 920, 1060, t, "happy", 0.72, arms=(-140, 140), laugh=True)
        draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-140, 140), laugh=True)
        kk = t - h20["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 420, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 560 + q * 400, 0.9, rot=q * 200)

def sc_cliff39(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h21, ol = L("cliff39")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 45 + int(30 * math.sin(t * 6)))))
    thela(img, 260, 1290, t, False, True)
    draw_char(img, "W", 840, 950, t, "happy", 0.74, arms=(-20, -140 + 15 * math.sin(t * 8)), laugh=True)
    paste_c(img, thela_rival_free(), 840, 1270, 1.0)
    draw_char(img, "H", 300, 990, t, "shock", 0.76, arms=(-20, 20))
    k = t - h21["start"]
    if t < ol["start"]:
        paste_c(img, pill("PAR SAAMNE WALA…", 54, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        mt = word_t(h21, "muft", h21["start"] + 1.8)
        if t > mt - 0.1:
            paste_c(img, glow_text("KAL SE CHAI MUFT?!", "Anton-Regular.ttf", 112, YEL, (230, 60, 70)), W / 2, 400, eob((t - mt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("😱", 100), 140, 620, eob((t - mt) / 0.25))

SC.update({"hook39": sc_hook39, "rauf39": sc_rauf39, "ketli39": sc_ketli39, "bilal39": sc_bilal39, "hotel39": sc_hotel39,
           "deal39": sc_deal39, "win39": sc_win39, "cliff39": sc_cliff39})



# ======================= Day 40: Muft Chai
@lru_cache(None)
def parchi40():
    """The rival chai wala's offer slip."""
    im = Image.new("RGBA", (780, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 770, 460], radius=16, fill=(252, 248, 230), outline=INK, width=7)
    for y in range(110, 450, 75): d.line([(40, y), (740, y)], fill=(180, 200, 230), width=3)
    d.text((390, 105), "MERE PARTNER BANO", font=fnt("Anton-Regular.ttf", 66), fill=(40, 60, 150), anchor="mm")
    d.text((390, 215), "ROZ Rs 2,000!", font=fnt("Anton-Regular.ttf", 100), fill=(40, 140, 70), anchor="mm")
    d.text((390, 335), "BAS SADIA KO CHHODO", font=fnt("Anton-Regular.ttf", 66), fill=RED, anchor="mm")
    d.text((560, 420), "— SAAMNE WALA", font=fnt("Anton-Regular.ttf", 40), fill=(200, 110, 20), anchor="mm")
    return im
@lru_cache(None)
def biscuit_sign40():
    """Small board on the rival cart: the catch in the free chai."""
    im = Image.new("RGBA", (420, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 8, 412, 212], radius=14, fill=(255, 245, 200), outline=INK, width=6)
    d.text((210, 70), "BISCUIT Rs 50", font=fnt("Anton-Regular.ttf", 62), fill=RED, anchor="mm")
    d.text((210, 155), "LAZMI!", font=fnt("Anton-Regular.ttf", 74), fill=INK, anchor="mm")
    return im
def hold_tinycup(img, x, y, sc): paste_c(img, cup_img(), x + 150 * sc, y + 130 * sc, sc * 0.3)
def hold_parchi(img, x, y, sc): paste_c(img, parchi40(), x - 140 * sc, y + 170 * sc, sc * 0.3, rot=8)
def gate_pair40(img, t, hot=True, rival=True):
    """Our thela left, the MUFT CHAI cart right (Day 39 layout)."""
    thela(img, 260, 1290, t, False, hot)
    if rival:
        paste_c(img, thela_rival_free(), 840, 1270, 1.0); steam(img, 760, 1150, t, 3, 0.55)
def students40(img, t, x0, x1, n=5, seed=401):
    waiting_people(img, t, n, x0, x1, 1150, 0.58, seed=seed)

def sc_hook40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    students40(img, t, 640, 1040)
    draw_char(img, "W", 840, 950, t, "happy", 0.74, arms=(-20, -140 + 15 * math.sin(t * 8)), laugh=True)
    gate_pair40(img, t)
    draw_char(img, "S", 130, 1060, t, "shock", 0.7, arms=(-20, 20))
    draw_char(img, "H", 330, 990, t, "shock", 0.76, arms=(-20, 20))
    h0 = LINES[0]
    kt = word_t(h0, "khaali", h0["start"] + 2.0)
    if t > kt - 0.1:
        paste_c(img, pill("HAMARI LINE: 0", 60, WHITE, RED), 330, 300, eob((t - kt + 0.1) / 0.2), rot=-3)
        paste_c(img, emoji("😰", 100), 110, 520, eob((t - kt) / 0.25))

def sc_rival40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h2, s3, h4 = L("rival40")
    q = eo((t - h2["start"] - 0.3) / 1.2)   # the last students walk across to the free cart
    students40(img, t, lerp(250, 640, q), 1040)
    draw_char(img, "W", 840, 950, t, "happy", 0.74, arms=(-20, -140 + 15 * math.sin(t * 8)), laugh=True)
    gate_pair40(img, t)
    draw_char(img, "S", 130, 1060, t, "shock" if t < h4["start"] else "sad", 0.7, arms=(-20, 20) if t < s3["start"] else (-150, 150) if t < h4["start"] else (-20, 110),
              hold=hold_cups2 if t < s3["start"] else None)
    draw_char(img, "H", 330, 990, t, "shock" if t < h4["start"] else "sad", 0.76, arms=(-20, 20))
    if t < s3["start"]:
        k = t - h2["start"]
        mt = word_t(h2, "muft", h2["start"] + 0.5)
        if t > mt - 0.1: paste_c(img, glow_text("MUFT CHAI!", "Anton-Regular.ttf", 150, YEL, (40, 160, 90)), W / 2, 260, eob((t - mt + 0.1) / 0.2), rot=-4)
        st = word_t(h2, "students", h2["start"] + 1.8)
        if t > st - 0.1:
            paste_c(img, pill("SAB UDHAR!", 60, WHITE, RED), W / 2, 420, eob((t - st + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🏃", 90), 560, 820, eob((t - st) / 0.25))
    elif t < h4["start"]:
        k = t - s3["start"]
        paste_c(img, bubble([("EK CUP BHI", INK), ("NAHI BIKA!", RED)], 54, tail="left"), 420, 330, eob(k / 0.2))
        paste_c(img, emoji("😩", 90), 200, 700, eob((k - 0.3) / 0.25))
    else:
        k = t - h4["start"]
        paste_c(img, emoji("🥛", 130), 300, 330, eob(k / 0.25), rot=-8 + 4 * math.sin(t * 6))
        pt = word_t(h4, "paanch", h4["start"] + 1.0)
        if t > pt - 0.1:
            paste_c(img, pill("DOODH: Rs 500", 60, WHITE, INK), 640, 300, eob((t - pt + 0.1) / 0.2), rot=3)
            stamp(img, "BARBAAD?!", 600, 470, t - pt - 0.4, RED, -6, 110)

def sc_bilal40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l5, h6, l7, bt = L("bilal40")
    students40(img, t, 640, 1040)
    draw_char(img, "W", 840, 950, t, "happy", 0.74, arms=(-20, -140 + 15 * math.sin(t * 8)), laugh=True)
    gate_pair40(img, t)
    run = t > bt["start"] - 0.4
    bx = lerp(-250, 560, eo((t - l5["start"]) / 0.5)) if not run else lerp(560, 1250, eo((t - bt["start"] + 0.4) / 0.8))
    draw_char(img, "L", bx + (15 * math.sin(t * 14) if run else 0), 1060 - (abs(math.sin(t * 14)) * 25 if run else 0), t,
              "happy", 0.78, arms=(-20, -150) if t < h6["start"] else ((-150, 20) if t < l7["start"] else (-20, 110)), laugh=t < h6["start"] or t > l7["start"] + 0.6)
    draw_char(img, "H", 260 if t < h6["start"] else 280, 990, t, "shock" if t < h6["start"] else ("det" if t < l7["start"] else "sad"), 0.76,
              arms=(-20, 20) if t < h6["start"] else ((-150, 150) if t < l7["start"] else (-20, 20)))
    if run:
        lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); speedlines(lay, t, 8, 900, 1400, (255, 230, 160)); img.alpha_composite(lay)
    if t < h6["start"]:
        k = t - l5["start"]
        paste_c(img, pill("BILAL KI SCHEME NO. 20", 46, (255, 130, 40), WHITE), W / 2, 190, eob(k / 0.2), rot=-3)
        mt = word_t(l5, "hum", l5["start"] + 1.3)
        if t > mt - 0.1:
            paste_c(img, bubble([("HUM BHI DENGE…", INK), ("MUFT CHAI, MUFT RUSK!", (255, 120, 40))], 46, tail="right"), 560, 360, eob((t - mt + 0.1) / 0.2))
            paste_c(img, emoji("🍞", 80), 860, 640, eob((t - mt - 0.3) / 0.25), rot=-10)
    elif t < l7["start"]:
        k = t - h6["start"]
        paste_c(img, glow_text("PAGAL!", "Anton-Regular.ttf", 150, WHITE, (230, 60, 70)), 380, 260, eob(k / 0.15), rot=-5 + 3 * math.sin(t * 25))
        kt = word_t(h6, "seth", h6["start"] + 0.8)
        if t > kt - 0.1:
            paste_c(img, bubble([("PHIR SETH KA KARZA", INK), ("KAUN DEGA?", RED)], 48, tail="left"), 470, 450, eob((t - kt + 0.1) / 0.2))
            paste_c(img, pill("KARZA: Rs 5,000", 46, RED, WHITE), 300, 640, eob((t - kt - 0.3) / 0.2), rot=-4)
    elif t < bt["start"]:
        k = t - l7["start"]
        paste_c(img, bubble([("ACHHA… TOH MAIN", INK), ("WAHAN SE MUFT", (255, 120, 40)), ("PEE AATA HOON!", INK)], 46, tail="right"), 560, 330, eob(k / 0.2))
        paste_c(img, emoji("😋", 90), 880, 700, eob((k - 0.6) / 0.25))
    else:
        paste_c(img, emoji("🤦", 120), 260, 560, eob((t - bt["start"]) / 0.2))
        paste_c(img, pill("GADDAAR!", 70, YEL, INK), 300, 330, eob((t - bt["start"]) / 0.15), rot=-5)

def sc_spy40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l9, l10, bt = L("spy40")
    students40(img, t, 640, 1040)
    draw_char(img, "W", 840, 950, t, "shock" if t > l10["start"] + 0.4 else "happy", 0.74, arms=(-20, 20) if t > l10["start"] + 0.4 else (-20, -140 + 15 * math.sin(t * 8)))
    gate_pair40(img, t)
    if t > l10["start"] + 0.8:
        paste_c(img, biscuit_sign40(), 840, 1110, eob((t - l10["start"] - 0.8) / 0.25) * 0.75, rot=4)
    bx = lerp(1150, 560, eo((t - l9["start"] + 0.2) / 0.5))
    draw_char(img, "L", bx, 1060, t, "shock", 0.78, arms=(-20, 110) if t < l10["start"] else (-150, 110), hold=hold_tinycup)
    draw_char(img, "S", 110, 1060, t, "shock" if t < bt["start"] else "happy", 0.68, arms=(-20, 20))
    draw_char(img, "H", 300, 990, t, "shock" if t < bt["start"] else "happy", 0.76, arms=(-20, 20))
    if t < l10["start"]:
        k = t - l9["start"]
        # magnifier inset on the tiny cup
        c = Image.new("RGBA", (360, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
        d.ellipse([10, 10, 350, 350], fill=(255, 245, 215), outline=INK, width=10)
        paste_c(c, cup_img(), 180, 190, 0.7); d.text((180, 290), "MINI CUP", font=fnt("Anton-Regular.ttf", 44), fill=RED, anchor="mm")
        paste_c(img, c, 700, 560, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("🔍", 90), 860, 420, eob((k - 0.3) / 0.25), rot=-15)
        paste_c(img, glow_text("ITNA SA CUP!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 230, eob((k - 0.6) / 0.2), rot=-3)
    elif t < bt["start"]:
        k = t - l10["start"]
        paste_c(img, bubble([("CHAI MUFT…", INK), ("PAR BISCUIT Rs 50", RED), ("LAZMI!", INK)], 50, tail="right"), 560, 330, eob(k / 0.2))
        paste_c(img, emoji("🍪", 100), 900, 640, eob((k - 0.8) / 0.25), rot=10 * math.sin(t * 6))
        for j in range(3): paste_c(img, emoji("😲", 60), 700 + j * 120, 640, eob((k - 1.2 - j * 0.1) / 0.2))
    else:
        stamp(img, "CHAKKAR PAKRA!", W / 2, 330, t - bt["start"], RED, -6, 110)

def sc_shout40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    s12, h13 = L("shout40")
    q = eo((t - h13["start"] + 0.2) / 1.2)
    if t < h13["start"] - 0.2: students40(img, t, 640, 1040)
    else: students40(img, t, lerp(640, 40, q), lerp(1040, 520, q))
    draw_char(img, "W", 840, 950, t, "sad" if t > h13["start"] else "shock", 0.74, arms=(-20, 20))
    gate_pair40(img, t)
    paste_c(img, biscuit_sign40(), 840, 1110, 0.75, rot=4)
    draw_char(img, "S", 150, 1060, t, "det" if t < h13["start"] else "happy", 0.72, arms=(-20, -150) if t < h13["start"] else (-20, 110), hold=None if t < h13["start"] else hold_rusk_tray)
    draw_char(img, "H", 360, 990, t, "happy", 0.76, arms=(-20, 110), hold=hold_cup, laugh=t > h13["start"] + 0.4)
    if t < h13["start"]:
        k = t - s12["start"]
        paste_c(img, bubble([("HAMARI CHAI POORI…", INK), ("RUSK KE SAATH!", (220, 70, 140))], 48, tail="left"), 460, 300, eob(k / 0.2))
        ct = word_t(s12, "chaalees", s12["start"] + 2.0)
        if t > ct - 0.1:
            stamp(img, "SIRF Rs 40!", W / 2, 560, t - ct + 0.1, GRN, -5, 120)
            paste_c(img, emoji("☕", 90), 160, 700, eob((t - ct) / 0.25)); paste_c(img, emoji("🍞", 90), 920, 700, eob((t - ct - 0.1) / 0.25))
    else:
        k = t - h13["start"]
        paste_c(img, glow_text("LINE WAPAS!", "Anton-Regular.ttf", 140, YEL, (40, 160, 90)), W / 2, 300, eob((k - 0.3) / 0.2), rot=-3)
        paste_c(img, emoji("🎉", 100), 880, 480, eob((k - 0.5) / 0.25))

def sc_win40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h14, h15 = L("win40")
    waiting_people(img, t, 4, 560, 1000, 1150, 0.58, seed=402)
    thela(img, 560, 1290, t, False, True)
    draw_char(img, "S", 920, 1060, t, "happy", 0.72, arms=(-20, 20) if t < h15["start"] else (-140, 140), laugh=t > h15["start"])
    draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-20, 110) if t < h15["start"] else (-140, 140), hold=hold_notes600 if t < h15["start"] else None, laugh=t > h15["start"])
    if t < h15["start"]:
        k = t - h14["start"]
        paste_c(img, pill("60 CUP x Rs 40 = Rs 2,400", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, pill("- Rs 1,200 DOODH + RUSK", 44, RED, WHITE), W / 2, 330, eob((k - 0.4) / 0.2), rot=2)
        ht = word_t(h14, "hissa", h14["start"] + 1.4)
        if t > ht - 0.1:
            paste_c(img, glow_text("MERA HISSA: Rs 600!", "Anton-Regular.ttf", 100, YEL, (40, 160, 90)), W / 2, 480, eob((t - ht + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("💰", 90), 900, 640, eob((t - ht) / 0.25))
    else:
        kk = t - h15["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 420, eob(kk / 0.25), rot=-3)
        for j in range(8):
            q = (kk * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 560 + q * 400, 0.9, rot=q * 200)
def hold_notes600(img, x, y, sc): paste_c(img, notes_img(600, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)

def sc_cliff40(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college()); night_tint(img, 40)
    bt, h17, h18, ol = L("cliff40")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 45 + int(30 * math.sin(t * 6)))))
    gate_pair40(img, t, hot=False)
    wx = lerp(1350, 760, eo((t - bt["start"]) / 0.8))
    draw_char(img, "W", wx, 980, t, "happy", 0.76, arms=(-20, -120) if t > h17["start"] + 1.2 else (-20, 20), hold=hold_parchi if t > h17["start"] + 1.2 else None)
    draw_char(img, "H", 260, 1000, t, "shock", 0.78, arms=(-20, 20))
    if t < ol["start"]:
        if h17["start"] < t < h18["start"]:
            k = t - h17["start"]
            paste_c(img, pill("SAAMNE WALA…", 54, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
            pt = word_t(h17, "parchi", h17["start"] + 1.6)
            if t > pt - 0.1: paste_c(img, emoji("📝", 100), 900, 560, eob((t - pt) / 0.25), rot=10)
        if t > h18["start"]:
            k = t - h18["start"]
            paste_c(img, parchi40(), W / 2, 480, eob(k / 0.25) * 1.15, rot=-3)
            st = word_t(h18, "sadia", h18["start"] + 1.6)
            if t > st - 0.1:
                paste_c(img, emoji("😱", 110), 150, 760, eob((t - st) / 0.25))
                paste_c(img, emoji("💔", 90), 560, 780, eob((t - st - 0.2) / 0.25))

SC.update({"hook40": sc_hook40, "rival40": sc_rival40, "bilal40": sc_bilal40, "spy40": sc_spy40, "shout40": sc_shout40,
           "win40": sc_win40, "cliff40": sc_cliff40})


# ======================= Day 41: Sadia Ya Paisa?
@lru_cache(None)
def parchi_half41(side):
    """One torn half of the rival's offer slip (Day 40 parchi40), jagged edge in the middle."""
    p = parchi40(); w, h = p.size; im = Image.new("RGBA", p.size, (0, 0, 0, 0))
    m = Image.new("L", p.size, 0); d = ImageDraw.Draw(m)
    pts = [(w / 2 + (28 if k % 2 else -22), k * h / 10) for k in range(11)]
    poly = ([(0, 0)] + pts + [(0, h)]) if side == 0 else ([(w, 0)] + pts + [(w, h)])
    d.polygon(poly, fill=255); im.paste(p, (0, 0), m)
    return im
def hold_parchi_r(img, x, y, sc): paste_c(img, parchi40(), x + 150 * sc, y + 170 * sc, sc * 0.3, rot=-8)
def milk_boil41(img, x, y, t, k):
    """Kettle on the thela boiling over: white foam spilling down + black smoke puffs."""
    d = ImageDraw.Draw(img)
    q = min(1.0, k / 0.6)
    d.ellipse([x - 90, y - 70, x + 90, y + 10], fill=(252, 250, 240), outline=INK, width=4)   # foam cap over the kettle
    for side in (-1, 1):   # foam spilling down both sides of the cart
        for j in range(6):
            yy = y - 10 + j * 32 * q; ww = 30 + j * 4 + 5 * math.sin(t * 9 + j)
            xx = x + side * (70 + j * 14)
            d.ellipse([xx - ww, yy - 22, xx + ww, yy + 22], fill=(252, 250, 240), outline=INK, width=3)
    for j in range(4):
        q = (t * 0.7 + j * 0.25) % 1
        r = 30 + 50 * q
        d.ellipse([x + 60 - r + j * 30, y - 80 - q * 300 - r, x + 60 + r + j * 30, y - 80 - q * 300 + r], fill=(60, 60, 66, int(200 * (1 - q))))
def broken_lock41(img, x, y, k):
    """Snapped chain on the thela + an open padlock."""
    d = ImageDraw.Draw(img)
    for i in range(4): d.ellipse([x - 230 + i * 46, y - 14 + (i % 2) * 6, x - 190 + i * 46, y + 14 + (i % 2) * 6], outline=(150, 150, 160), width=8)
    for i in range(4): d.ellipse([x + 40 + i * 46, y + 20 + i * 16, x + 80 + i * 46, y + 48 + i * 16], outline=(150, 150, 160), width=8)
    paste_c(img, emoji("🔓", 150), x + 110, y - 30, eob(k / 0.25), rot=-20)

def sc_hook41(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    gate_pair40(img, t)
    draw_char(img, "W", 800, 980, t, "happy", 0.76, arms=(-20, -120), hold=hold_parchi, laugh=True)
    draw_char(img, "H", 280, 1000, t, "shock", 0.78, arms=(-20, 20))
    h0 = LINES[0]
    st = word_t(h0, "shart", h0["start"] + 1.6)
    if t > st - 0.1:
        paste_c(img, parchi40(), W / 2, 430, eob((t - st + 0.1) / 0.25) * 1.15, rot=-3)
    sd = word_t(h0, "sadia", h0["start"] + 2.4)
    if t > sd - 0.1:
        paste_c(img, emoji("😱", 110), 140, 700, eob((t - sd) / 0.25))
        paste_c(img, emoji("💔", 90), 560, 720, eob((t - sd - 0.2) / 0.25))

def sc_offer41(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h2, l3, h4 = L("offer41")
    gate_pair40(img, t, rival=True)
    draw_char(img, "W", 840, 950, t, "happy", 0.74, arms=(-20, -140 + 15 * math.sin(t * 8)), laugh=t < l3["start"])
    if t > l3["start"] - 0.3:
        bx = lerp(-250, 620, eo((t - l3["start"] + 0.3) / 0.5))
        draw_char(img, "L", bx, 1060, t, "happy", 0.78, arms=(-20, -150 + 15 * math.sin(t * 9)) if t < h4["start"] else (-20, 20), laugh=t < h4["start"])
    draw_char(img, "H", 260, 1000, t, "shock" if t < h4["start"] else "sad", 0.78, arms=(-20, 110), hold=hold_parchi_r)
    if t < l3["start"]:
        k = t - h2["start"]
        paste_c(img, pill("Rs 2,000 x 30 DIN", 56, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        sh = word_t(h2, "saath", h2["start"] + 1.0)
        if t > sh - 0.1:
            paste_c(img, glow_text("= Rs 60,000!", "Anton-Regular.ttf", 150, YEL, (40, 160, 90)), W / 2, 400, eob((t - sh + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("😳", 100), 150, 620, eob((t - sh) / 0.25))
    elif t < h4["start"]:
        k = t - l3["start"]
        paste_c(img, bubble([("SAATH HAZAAR!", (40, 140, 70)), ("LE LE YAAR, LE LE!", INK)], 50, tail="right"), 600, 330, eob(k / 0.2))
        for j in range(3): paste_c(img, emoji("🤑", 80), 640 + j * 130, 530, eob((k - 0.4 - j * 0.12) / 0.2), rot=10 * math.sin(t * 8 + j))
    else:
        k = t - h4["start"]
        paste_c(img, pill("DIL:", 54, WHITE, INK), 300, 230, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("❤️", 120), 300, 370, eob(k / 0.2))
        paste_c(img, pill("NAHI!", 64, WHITE, RED), 300, 510, eob((k - 0.3) / 0.2), rot=3)
        jt = word_t(h4, "jeb", h4["start"] + 1.6)
        if t > jt - 0.1:
            paste_c(img, pill("JEB:", 54, WHITE, INK), 780, 230, eob((t - jt + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("👖", 120), 780, 370, eob((t - jt + 0.1) / 0.2))
            paste_c(img, pill("HAAN!", 64, WHITE, GRN), 780, 510, eob((t - jt - 0.2) / 0.2), rot=-3)
            paste_c(img, glow_text("VS", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 380, eob((t - jt) / 0.2))

def sc_catch41(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    s5, h6, s7, bt = L("catch41")
    thela(img, 560, 1290, t, False, True)
    leave = t > bt["start"] - 0.1
    sx = 860 if not leave else lerp(860, 1350, eo((t - bt["start"] + 0.1) / 0.5))
    draw_char(img, "S", sx, 1060, t, "det" if t < s7["start"] else "sad" if leave else "det", 0.72,
              arms=(-20, -150) if t < h6["start"] else (-20, 110) if leave else (-150, 150), hold=hold_thermos if leave else None)
    hide = t > h6["start"]
    draw_char(img, "H", 220, 1110, t, "shock", 0.76, arms=(-20, 110) if not hide else (-20, -30), hold=None if hide else hold_parchi_r)
    if t < h6["start"]:
        k = t - s5["start"]
        paste_c(img, bubble([("YEH PARCHI", INK), ("KYA HAI, HAMID?", (220, 70, 140))], 50, tail="right"), 600, 300, eob(k / 0.2))
        c = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
        d.ellipse([10, 10, 410, 410], fill=(252, 248, 230), outline=INK, width=10)
        d.text((210, 170), "BAS SADIA", font=fnt("Anton-Regular.ttf", 64), fill=RED, anchor="mm")
        d.text((210, 250), "KO CHHODO", font=fnt("Anton-Regular.ttf", 64), fill=RED, anchor="mm")
        paste_c(img, c, 380, 640, eob((k - 0.3) / 0.25))
        paste_c(img, emoji("🔍", 90), 560, 500, eob((k - 0.4) / 0.25), rot=-15)
    elif t < s7["start"]:
        k = t - h6["start"]
        paste_c(img, bubble([("KUCH NAHI…", INK), ("KUCH BHI NAHI!", RED)], 52, tail="left"), 430, 330, eob(k / 0.2))
        paste_c(img, emoji("😅", 100), 120, 640, eob((k - 0.2) / 0.25), rot=8 * math.sin(t * 10))
    elif not leave:
        k = t - s7["start"]
        paste_c(img, bubble([("THEEK HAI…", INK), ("APNA THELA", RED), ("KHUD CHALAO!", RED)], 50, tail="right"), 620, 300, eob(k / 0.2))
        paste_c(img, emoji("😤", 100), 960, 640, eob((k - 0.3) / 0.25))
    else:
        stamp(img, "PARTNERSHIP KHATAM?!", W / 2, 420, t - bt["start"] + 0.1, RED, -5, 84)
        paste_c(img, emoji("💔", 120), 220, 640, eob((t - bt["start"]) / 0.2))

def sc_alone41(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h9, h10, l11, h12 = L("alone41")
    thela(img, 560, 1290, t, False, True)
    boil = t > h10["start"] - 0.1
    if boil: milk_boil41(img, 480, 1150, t, t - h10["start"] + 0.1)
    draw_char(img, "H", 220 + (10 * math.sin(t * 16) if h9["start"] + 1.0 < t < l11["start"] else 0), 1110, t,
              "shock" if t < h12["start"] else "det", 0.76, arms=(-150, 150) if t < l11["start"] else (-20, 20) if t < h12["start"] else (-150, -150))
    if t > l11["start"] - 0.3:
        bx = lerp(1350, 880, eo((t - l11["start"] + 0.3) / 0.4)) if t < h12["start"] + 0.9 else lerp(880, 1350, eo((t - h12["start"] - 0.9) / 0.4))
        draw_char(img, "L", bx, 1060, t, "happy" if t < h12["start"] else "shock", 0.78, arms=(-150, 20), laugh=t < h12["start"])
    if t < h10["start"]:
        k = t - h9["start"]
        clock(img, 160, 300, 10 + 50 / 60); paste_c(img, pill("10:50 AM", 44, RED, WHITE), 160, 430, eob(k / 0.2), rot=-3)
        paste_c(img, pill("11 BAJE: 20 CUP", 56, WHITE, INK), 640, 280, eob((k - 0.2) / 0.2), rot=3)
        at = word_t(h9, "akela", h9["start"] + 2.2)
        if t > at - 0.1:
            paste_c(img, glow_text("AKELA!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), 640, 470, eob((t - at + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😰", 100), 900, 640, eob((t - at) / 0.25))
    elif t < l11["start"]:
        k = t - h10["start"]
        paste_c(img, glow_text("DOODH UBAL GAYA!", "Anton-Regular.ttf", 112, WHITE, (90, 160, 255)), W / 2, 260, eob(k / 0.2), rot=-3)
        rt = word_t(h10, "rusk", h10["start"] + 1.3)
        if t > rt - 0.1:
            stamp(img, "RUSK JAL GAYE!", W / 2, 430, t - rt + 0.1, (60, 40, 30), 4, 96)
            paste_c(img, emoji("🔥", 100), 820, 1000, eob((t - rt) / 0.25), rot=8 * math.sin(t * 12))
            paste_c(img, emoji("🍞", 80), 700, 1040, 1.0, rot=30)
    elif t < h12["start"]:
        k = t - l11["start"]
        paste_c(img, bubble([("MAIN MADAD", INK), ("KAROON?", (255, 120, 40))], 54, tail="right"), 640, 330, eob(k / 0.15))
        paste_c(img, pill("BILAL KI MADAD = KHATRA!", 44, YEL, INK), W / 2, 560, eob((k - 0.2) / 0.2), rot=-3)
    else:
        k = t - h12["start"]
        paste_c(img, glow_text("NAHI! BAS!", "Anton-Regular.ttf", 160, WHITE, (230, 60, 70)), 420, 330, eob(k / 0.15), rot=-5 + 3 * math.sin(t * 25))
        paste_c(img, emoji("🙅", 110), 160, 600, eob((k - 0.1) / 0.2))

def sc_tear41(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h13, bt, s15 = L("tear41")
    gate_pair40(img, t)
    torn = t > (word_t(h13, "partner", h13["start"] + 1.4) or h13["start"] + 1.4) - 0.05
    draw_char(img, "W", 840, 950, t, "shock" if torn else "happy", 0.74, arms=(-20, 20))
    draw_char(img, "H", 520, 1000, t, "det" if t < s15["start"] else "happy", 0.78, arms=(-120, 120) if not torn else (-150, 150), laugh=t > s15["start"] + 0.3)
    if t > bt["start"] - 0.2:
        sx = lerp(-250, 170, eo((t - bt["start"] + 0.2) / 0.5))
        draw_char(img, "S", sx, 1060, t, "happy", 0.7, arms=(-20, 110), hold=hold_thermos)
    if not torn:
        k = t - h13["start"]
        paste_c(img, parchi40(), W / 2, 420, eob(k / 0.2) * 1.0, rot=-3 + 2 * math.sin(t * 14))
        paste_c(img, pill("YEH LO APNI PARCHI…", 50, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
    else:
        tt = word_t(h13, "partner", h13["start"] + 1.4)
        k = t - tt
        q = eo(min(1.0, k / 0.5))
        paste_c(img, parchi_half41(0), W / 2 - 40 - 220 * q, 420 + 300 * q, 1.0 - 0.3 * q, rot=-3 - 30 * q)
        paste_c(img, parchi_half41(1), W / 2 + 40 + 220 * q, 420 + 260 * q, 1.0 - 0.3 * q, rot=-3 + 30 * q)
        if t < s15["start"]:
            stamp(img, "PARTNER EK HI HAI!", W / 2, 260, k, GRN, -5, 96)
            paste_c(img, emoji("✊", 100), 380, 600, eob((k - 0.2) / 0.25))
        else:
            k2 = t - s15["start"]
            paste_c(img, bubble([("TOH PHIR…", INK), ("CHAI MAIN", (220, 70, 140)), ("BANATI HOON!", (220, 70, 140))], 50, tail="left"), 440, 300, eob(k2 / 0.2))
            paste_c(img, emoji("☕", 90), 160, 640, eob((k2 - 0.3) / 0.25)); paste_c(img, emoji("😊", 90), 300, 600, eob((k2 - 0.5) / 0.25))

def sc_win41(img, t, lt):
    T_NOW[0] = t
    h16, h17 = L("win41")
    if t < h17["start"]:
        img.alpha_composite(bg_daftar())
        clock(img, 290, 260, 11.0); paste_c(img, pill("11:00", 44, GRN, WHITE), 290, 400, 1.0, rot=-3)
        draw_char(img, "F", 800, 960, t, "happy", 0.8, arms=(-140, 140))
        desk(img)
        draw_char(img, "H", 330, 1140, t, "happy", 0.74, arms=(-20, 110), hold=hold_tray20)
        stamp(img, "11:00 • TIME PAR!", W / 2, 560, t - h16["start"], GRN, -5, 96)
    else:
        img.alpha_composite(bg_college())
        thela(img, 620, 1270, t, False, True)
        draw_char(img, "S", 920, 1060, t, "happy", 0.72, arms=(-140, 140), laugh=True)
        draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-20, 110), hold=hold_notes500)
        kk = t - h17["start"]
        paste_c(img, glow_text("MERA HISSA: Rs 500!", "Anton-Regular.ttf", 100, YEL, (40, 160, 90)), W / 2, 260, eob(kk / 0.2), rot=-3)
        at = word_t(h17, "aaj", h17["start"] + 1.7)
        if t > at - 0.1:
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 440, eob((t - at + 0.1) / 0.25), rot=-3)
            for j in range(8):
                q = ((t - at) * 0.8 + j * 0.13) % 1
                paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 580 + q * 380, 0.9, rot=q * 200)
def hold_notes500(img, x, y, sc): paste_c(img, notes_img(500, 200), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)

def sc_cliff41(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college()); night_tint(img, 120)
    bt, h19, h20, ol = L("cliff41")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 35 + int(25 * math.sin(t * 6)))))
    thela(img, 620, 1290, t, False, False, kettle=False)
    broken_lock41(img, 640, 1210, t - bt["start"])
    draw_char(img, "H", 220, 1110, t, "shock", 0.76, arms=(-150, 150) if t > h20["start"] else (-20, 20))
    if t < ol["start"]:
        if t < h20["start"]:
            k = t - h19["start"]
            if t > h19["start"]: paste_c(img, pill("RAAT KO…", 56, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
            tt = word_t(h19, "taala", h19["start"] + 1.4)
            if t > tt - 0.1: stamp(img, "TAALA TOOTA!", W / 2, 420, t - tt + 0.1, RED, -6, 110)
        else:
            k = t - h20["start"]
            d = ImageDraw.Draw(img)   # dashed outline where the kettle used to sit
            for a in range(0, 360, 30): d.arc([450, 1060, 610, 1200], a, a + 15, fill=YEL, width=8)
            paste_c(img, glow_text("?", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), 530, 1060, eob(k / 0.2))
            gt = word_t(h20, "gayab", h20["start"] + 0.8)
            if t > gt - 0.1:
                paste_c(img, glow_text("KETLI GAYAB!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 380, eob((t - gt + 0.1) / 0.2), rot=-3)
                paste_c(img, emoji("😱", 110), 140, 660, eob((t - gt) / 0.25))
                paste_c(img, emoji("🫖", 100), 900, 600, eob((t - gt - 0.2) / 0.25), rot=10 * math.sin(t * 6))

SC.update({"hook41": sc_hook41, "offer41": sc_offer41, "catch41": sc_catch41, "alone41": sc_alone41, "tear41": sc_tear41,
           "win41": sc_win41, "cliff41": sc_cliff41})


# ======================= Day 42: Ketli Chor Kaun?
@lru_cache(None)
def ketli_new42():
    """The rival's brand-new shiny kettle with the shop price tag still hanging on it."""
    k = kettle_img(); im = Image.new("RGBA", (380, 300), (0, 0, 0, 0)); im.alpha_composite(k, (0, 20))
    d = ImageDraw.Draw(im)
    d.ellipse([90, 110, 130, 170], fill=(255, 255, 255, 200))   # shine
    d.line([(230, 90), (300, 150)], fill=INK, width=4)
    d.rounded_rectangle([250, 140, 376, 210], radius=10, fill=(255, 245, 200), outline=INK, width=4)
    d.text((313, 160), "NAYI", font=fnt("Anton-Regular.ttf", 30), fill=RED, anchor="mm")
    d.text((313, 192), "Rs 1,200", font=fnt("Poppins-Black.ttf", 20), fill=INK, anchor="mm")
    return im
def hold_ketli_new(img, x, y, sc): paste_c(img, ketli_new42(), x - 150 * sc, y + 120 * sc, sc * 0.75, rot=6)
def sparkle42(img, x, y, t, n=5, r=110):
    for j in range(n):
        a = t * 2 + j * 2 * math.pi / n
        paste_c(img, emoji("✨", 50), x + math.cos(a) * r, y + math.sin(a) * r * 0.7, 0.6 + 0.4 * abs(math.sin(t * 5 + j)))
def kabadi_cart42(img, ketli=True):
    d = ImageDraw.Draw(img)
    d.rectangle([640, 1050, 1040, 1200], fill=(150, 100, 60), outline=INK, width=6)
    for k in range(5): d.rectangle([650 + k * 76, 980 - (k % 2) * 40, 715 + k * 76, 1050], fill=[(150, 150, 160), (120, 90, 70), (200, 190, 160), (90, 120, 150), (170, 160, 150)][k], outline=INK, width=4)
    wheel(img, 700, 1220, 0, 50); wheel(img, 980, 1220, 0, 50)
    d = ImageDraw.Draw(img); d.rectangle([660, 860, 1020, 930], fill=YEL, outline=INK, width=5)
    d.text((840, 895), "PURANA SAMAAN", font=fnt("Poppins-Black.ttf", 34), fill=INK, anchor="mm")
    if ketli: paste_c(img, kettle_img(), 840, 950, 0.5, rot=-4)
def hold_ketli42(img, x, y, sc): paste_c(img, kettle_img(), x + 150 * sc, y + 160 * sc, sc * 0.55, rot=-6)
def hold_tray30(img, x, y, sc):
    hold_tray20(img, x, y, sc)

def sc_hook42(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    thela(img, 620, 1290, t, False, False, kettle=False)
    broken_lock41(img, 640, 1210, t)
    d = ImageDraw.Draw(img)
    for a in range(0, 360, 30): d.arc([450, 1060, 610, 1200], a, a + 15, fill=YEL, width=8)
    draw_char(img, "H", 220, 1110, t, "shock", 0.76, arms=(-150, 150))
    h0 = LINES[0]
    at = word_t(h0, "aath", h0["start"] + 1.6)
    if t > at - 0.1:
        k = t - at + 0.1
        clock(img, 880, 700, 8.0); paste_c(img, pill("8 BAJE: 30 CUP!", 60, WHITE, RED), W / 2, 880, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("😱", 100), 120, 700, eob((k - 0.2) / 0.25))

def sc_gate42(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    s2, = L("gate42")
    thela(img, 260, 1290, t, False, False, kettle=False); paste_c(img, thela_rival_free(), 840, 1270, 1.0); steam(img, 760, 1150, t, 3, 0.55)
    draw_char(img, "W", 840, 950, t, "happy", 0.74, arms=(-20, 20))
    draw_char(img, "S", 130, 1060, t, "det", 0.7, arms=(-20, -150) if t > s2["start"] + 0.6 else (-20, 20), hold=None)
    draw_char(img, "H", 380, 1000, t, "det", 0.76, arms=(-20, 20))
    k = t - s2["start"]
    paste_c(img, pill("KETLI: GAYAB", 50, WHITE, RED), 260, 220, eob(k / 0.2), rot=-3)
    paste_c(img, bubble([("YEH USI CHAI WALE", INK), ("KA KAAM HAI!", RED)], 50, tail="left"), 480, 400, eob((k - 0.1) / 0.2))
    paste_c(img, emoji("👉", 100), 600, 640, eob((k - 0.5) / 0.2))
    paste_c(img, emoji("🕵️", 90), 860, 620, eob((k - 0.7) / 0.25))

def sc_rival42(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h3, h4, h5, bt = L("rival42")
    laugh = t > h5["start"] + 0.8
    if laugh: waiting_people(img, t, 4, 560, 1040, 1150, 0.58, seed=421)
    thela(img, 260, 1290, t, False, False, kettle=False); paste_c(img, thela_rival_free(), 840, 1270, 1.0); steam(img, 760, 1150, t, 3, 0.55)
    shown = t > h4["start"] - 0.1
    draw_char(img, "W", 840, 950, t, "happy" if shown else "shock", 0.74, arms=(-150, 20) if shown else (-20, 20), hold=hold_ketli_new if shown else None, laugh=laugh)
    draw_char(img, "H", 420, 1000, t, "det" if t < h4["start"] else "shock" if t < h5["start"] else "sad", 0.78, arms=(-20, -150) if t < h4["start"] else (-20, 20))
    if t < h4["start"]:
        k = t - h3["start"]
        paste_c(img, bubble([("TUM NE HAMARI", INK), ("KETLI CHURAI?", RED)], 52, tail="left"), 470, 330, eob(k / 0.2))
        paste_c(img, emoji("😠", 100), 180, 620, eob((k - 0.2) / 0.25))
    elif t < h5["start"]:
        k = t - h4["start"]
        sparkle42(img, 690, 1060, t)
        paste_c(img, glow_text("BILKUL NAYI!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 280, eob(k / 0.2), rot=-3)
        tt = word_t(h4, "tag", h4["start"] + 2.2)
        if t > tt - 0.1:
            paste_c(img, pill("TAG BHI LAGA HAI!", 54, WHITE, INK), W / 2, 450, eob((t - tt + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🏷️", 100), 760, 660, eob((t - tt) / 0.25))
    else:
        k = t - h5["start"]
        stamp(img, "GHALAT BANDA!", W / 2, 300, k, RED, -6, 110)
        if laugh:
            kk = t - h5["start"] - 0.8
            for j in range(5): paste_c(img, emoji("😂", 70), 600 + j * 95, 820 + 20 * math.sin(t * 9 + j), eob((kk - j * 0.08) / 0.2))
            paste_c(img, pill("HA HA HA!", 56, YEL, INK), 820, 500, eob(kk / 0.2), rot=4)
            paste_c(img, emoji("🫣", 100), 200, 620, eob(kk / 0.25))

def sc_bilal42(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l7, l8, h9 = L("bilal42")
    thela(img, 620, 1290, t, False, False, kettle=False)
    run = t > h9["start"] + 0.5
    bx = 820 if not run else lerp(820, 1400, eo((t - h9["start"] - 0.5) / 0.6))
    draw_char(img, "L", bx, 1060, t, "sad" if t < h9["start"] else "shock", 0.78, arms=(-20, 110) if t < l8["start"] else (-120, 120), hold=hold_notes500 if l8["start"] < t < h9["start"] else None)
    draw_char(img, "H", 260, 1000, t, "n" if t < l8["start"] else "shock" if t < h9["start"] else "det", 0.78, arms=(-20, 20) if t < h9["start"] else (-150, 150))
    if t < l8["start"]:
        k = t - l7["start"]
        paste_c(img, bubble([("YAAR…", INK), ("EK BAAT BATAOON?", (255, 120, 40))], 52, tail="right"), 600, 330, eob(k / 0.2))
        paste_c(img, emoji("😬", 100), 900, 620, eob((k - 0.2) / 0.25))
    elif t < h9["start"]:
        k = t - l8["start"]
        paste_c(img, pill("SCHEME #21", 60, YEL, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        pt = word_t(l8, "purani", l8["start"] + 1.0)
        if t > pt - 0.1:
            paste_c(img, kettle_img(), 330, 450, eob((t - pt + 0.1) / 0.2) * 0.6, rot=-6)
            paste_c(img, glow_text("→ KABADI", "Anton-Regular.ttf", 90, WHITE, (230, 60, 70)), 690, 440, eob((t - pt) / 0.2))
        nt = word_t(l8, "nayi", l8["start"] + 2.6)
        if t > nt - 0.1:
            paste_c(img, pill("NAYI LAANI THI…", 50, WHITE, INK), W / 2, 620, eob((t - nt + 0.1) / 0.2), rot=3)
            paste_c(img, emoji("🤡", 90), 960, 760, eob((t - nt) / 0.25))
    else:
        k = t - h9["start"]
        paste_c(img, glow_text("BILAL!!!", "Anton-Regular.ttf", 170, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.15), rot=-4 + 3 * math.sin(t * 25))
        paste_c(img, pill("KAHAN BECHI?", 56, YEL, INK), W / 2, 480, eob((k - 0.3) / 0.2), rot=3)
        if run:
            for j in range(3): paste_c(img, emoji("💨", 70), bx - 160 - j * 70, 1150 - j * 10, 0.9)

def sc_kabadi42(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    bt, h11, l12, h13 = L("kabadi42")
    got = t > (word_t(h13, "ketli", h13["start"] + 2.0) or h13["start"] + 2.0) - 0.1
    kabadi_cart42(img, ketli=not got)
    if t < h11["start"]:
        k = t - bt["start"]
        for j in range(3): paste_c(img, emoji("💨", 70), 120 + j * 70, 1150, 0.9)
        paste_c(img, pill("KABADI KI DUKAAN", 52, WHITE, INK), W / 2, 240, eob(k / 0.2), rot=-3)
    draw_char(img, "L", 470, 1070, t, "sad", 0.72, arms=(-20, 20) if t < l12["start"] else (-20, 110), hold=hold_notes500 if l12["start"] < t < h13["start"] + 0.6 else None)
    draw_char(img, "H", 200, 1000, t, "shock" if t < h13["start"] else "happy", 0.78, arms=(-20, 20) if not got else (-20, 110), hold=hold_ketli42 if got else None, laugh=got)
    if h11["start"] <= t < l12["start"]:
        k = t - h11["start"]
        paste_c(img, pill("KHAREEDI: Rs 500", 54, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        st = word_t(h11, "saat", h11["start"] + 2.0)
        if t > st - 0.1:
            stamp(img, "WAPAS: Rs 700!", W / 2, 420, t - st + 0.1, RED, 5, 110)
            paste_c(img, emoji("🤯", 100), 940, 640, eob((t - st) / 0.25))
    elif l12["start"] <= t < h13["start"]:
        k = t - l12["start"]
        paste_c(img, bubble([("MERE PAANCH SAU…", INK), ("YEH LO!", (255, 120, 40))], 50, tail="left"), 560, 330, eob(k / 0.2))
        paste_c(img, pill("BAAKI: Rs 200", 54, WHITE, RED), W / 2, 560, eob((k - 0.4) / 0.2), rot=3)
    elif t >= h13["start"]:
        k = t - h13["start"]
        paste_c(img, pill("Rs 200 MERI JEB SE", 54, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        if got:
            kk = t - (word_t(h13, "ketli", h13["start"] + 2.0) or h13["start"] + 2.0) + 0.1
            paste_c(img, glow_text("KETLI WAPAS!", "Anton-Regular.ttf", 140, YEL, (40, 160, 90)), W / 2, 420, eob(kk / 0.2), rot=-3)
            sparkle42(img, 380, 1180, t, 4, 90)

def sc_win42(img, t, lt):
    T_NOW[0] = t
    h14, h15 = L("win42")
    if t < h15["start"]:
        img.alpha_composite(bg_rauf("day"))
        clock(img, 880, 300, 7 + 55 / 60); paste_c(img, pill("7:55 AM", 44, GRN, WHITE), 880, 440, 1.0, rot=-3)
        draw_char(img, "R", 760, 980, t, "happy", 0.8, arms=(-140, 140), laugh=t > h14["start"] + 1.5)
        draw_char(img, "H", 300, 1080, t, "happy", 0.76, arms=(-20, 110), hold=hold_tray20)
        paste_c(img, pill("SETH KE 30 CUP", 56, WHITE, INK), 420, 520, eob((t - h14["start"]) / 0.2), rot=-3)
        tp = word_t(h14, "time", h14["start"] + 2.6)
        if t > tp - 0.1: stamp(img, "TIME PAR!", W / 2, 600, t - tp + 0.1, GRN, -5, 110)
    else:
        img.alpha_composite(bg_college())
        thela(img, 620, 1270, t, False, True)
        draw_char(img, "S", 920, 1060, t, "happy", 0.72, arms=(-140, 140), laugh=True)
        draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-20, 110), hold=hold_notes500)
        kk = t - h15["start"]
        paste_c(img, pill("11 BAJE: 20 CUP - DONE", 50, GRN, WHITE), W / 2, 200, eob(kk / 0.2), rot=3)
        paste_c(img, glow_text("MERA HISSA: Rs 500!", "Anton-Regular.ttf", 100, YEL, (40, 160, 90)), W / 2, 330, eob((kk - 0.1) / 0.2), rot=-3)
        at = word_t(h15, "aaj", h15["start"] + 1.7)
        if t > at - 0.1:
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 500, eob((t - at + 0.1) / 0.25), rot=-3)
            for j in range(8):
                q = ((t - at) * 0.8 + j * 0.13) % 1
                paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 640 + q * 330, 0.9, rot=q * 200)

def sc_cliff42(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    bt, a17, a18, ol = L("cliff42")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "A", 760, 1000, t, "sad" if t < a18["start"] else "shock", 0.86, arms=(-20, -150), hold=None)
    paste_c(img, phone_img(True), 900, 820, 0.9, rot=10)
    draw_char(img, "H", 250, 1060, t, "n" if t < a17["start"] else "shock", 0.8, arms=(-20, 20) if t < a18["start"] else (-150, 150))
    if t < a17["start"]:
        k = t - bt["start"]
        paste_c(img, emoji("📳", 110), 900, 640, eob(k / 0.15), rot=12 * math.sin(t * 40))
        paste_c(img, pill("RAAT 10 BAJE…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    elif t < ol["start"]:
        if t < a18["start"]:
            k = t - a17["start"]
            paste_c(img, pill("LAHORE SE CALL…", 56, WHITE, INK), W / 2, 240, eob(k / 0.2), rot=-3)
        else:
            k = t - a18["start"]
            ht = word_t(a18, "hospital", a18["start"] + 0.6)
            paste_c(img, pill("LAHORE SE CALL…", 56, WHITE, INK), W / 2, 240, 1.0, rot=-3)
            if t > ht - 0.1:
                paste_c(img, glow_text("ABBU HOSPITAL MEIN!", "Anton-Regular.ttf", 112, YEL, (230, 60, 70)), W / 2, 420, eob((t - ht + 0.1) / 0.2), rot=-3)
                paste_c(img, emoji("🏥", 110), 160, 640, eob((t - ht) / 0.25))
                paste_c(img, emoji("😨", 100), 420, 640, eob((t - ht - 0.2) / 0.25))

SC.update({"hook42": sc_hook42, "gate42": sc_gate42, "rival42": sc_rival42, "bilal42": sc_bilal42, "kabadi42": sc_kabadi42,
           "win42": sc_win42, "cliff42": sc_cliff42})


# ======================= Day 43: Aakhri Bus (Abbu in hospital: Rs 5,000 deposit + Ammi's ticket Rs 2,500, Seth says no, Bilal's gullak, Sadia's fees refused, Rauf's secret lifafa, "Lahore wapas aa jao")
def hold_gullak43(img, x, y, sc): paste_c(img, gullak_img(0), x + 150 * sc, y + 160 * sc, sc * 0.8, rot=-6)
def hold_lifafa_r(img, x, y, sc): paste_c(img, lifafa_img(False), x - 150 * sc, y + 170 * sc, sc * 0.75, rot=8)
def hold_phone_l(img, x, y, sc): paste_c(img, phone_img(True), x - 140 * sc, y + 40 * sc, sc * 0.8, rot=10)
def door43(img, x=880, open_=0.0):
    d = ImageDraw.Draw(img)
    d.rectangle([x - 170, 560, x + 170, 1260], fill=(20, 22, 40), outline=INK, width=8)
    w = int(330 * (1 - open_))
    if w > 10:
        d.rectangle([x - 165, 565, x - 165 + w, 1255], fill=(130, 85, 55), outline=INK, width=6)
        if w > 80: d.rectangle([x - 145, 600, x - 165 + w - 20, 880], outline=(95, 60, 40), width=6)
        d.ellipse([x - 165 + w - 50, 900, x - 165 + w - 24, 926], fill=YEL, outline=INK, width=3)

def sc_hook43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (h0,) = L("hook43")
    draw_char(img, "A", 780, 1000, t, "sad", 0.84, arms=(-20, -150), hold=hold_phone_l)
    draw_char(img, "H", 260, 1060, t, "shock", 0.8, arms=(-150, 150))
    paste_c(img, emoji("🏥", 110), 880, 640, eob((t - 1.4) / 0.25))
    at = word_t(h0, "atharah", h0["start"] + 2.2)
    if t > at - 0.1:
        k = t - at + 0.1
        paste_c(img, pill("JEB: Rs 1,800", 64, WHITE, RED), W / 2, 330, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("😰", 100), 140, 640, eob((k - 0.2) / 0.25))

def sc_call43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    a2, h3, h4 = L("call43")
    draw_char(img, "A", 820, 1020, t, "sad", 0.8, arms=(-20, -150), hold=hold_phone_l)
    draw_char(img, "H", 230, 1080, t, "shock" if t < h4["start"] else "det", 0.78, arms=(-20, 20) if t < h4["start"] else (-150, 150))
    rows = [("DEPOSIT: Rs 5,000", RED)]
    if t > h3["start"] + 0.3: rows.append(("AMMI KA TICKET: Rs 2,500", INK))
    if t > h4["start"] + 0.2: rows.append(("KUL: Rs 7,500", (40, 140, 80)))
    paste_c(img, phone_card("CITY HOSPITAL • LAHORE", rows, a2["start"] + 0.3, t, w=700), W / 2, 330 + 41 * len(rows), eob((t - a2["start"]) / 0.25), rot=-2)
    if t < h3["start"]:
        st = word_t(a2, "subah", a2["start"] + 1.6)
        if t > st - 0.1: paste_c(img, pill("SUBAH TAK!", 54, YEL, INK), 820, 700, eob((t - st + 0.1) / 0.2), rot=6)
    elif t < h4["start"]:
        ticket_fan(img, 820, 740, t - h3["start"] - 0.3, 0.9, 1)
    else:
        k = t - h4["start"]
        bt = word_t(h4, "aakhri", h4["start"] + 1.6)
        if t > bt - 0.1:
            kk = t - bt + 0.1
            clock(img, 160, 700, 12.0)
            paste_c(img, glow_text("AAKHRI BUS: 12 BAJE!", "Anton-Regular.ttf", 96, YEL, (230, 60, 70)), W / 2, 820, eob(kk / 0.2) * (1 + 0.03 * math.sin(t * 12)), rot=-3)

def sc_rauf43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("night"))
    h5, r6, bt = L("rauf43")
    hx = lerp(-150, 230, eo((t - h5["start"]) / 0.7))
    draw_char(img, "R", 800, 980, t, "det" if t > r6["start"] - 0.1 else "n", 0.88, arms=(-20, -140 + 15 * math.sin(t * 9)) if t > r6["start"] else (-20, 20))
    draw_char(img, "H", hx, 1090, t, "det" if t < r6["start"] else ("shock" if t < bt["start"] else "sad"), 0.76,
              arms=(-20, 20) if t < r6["start"] else (-150, 150) if t < bt["start"] else (-20, 20))
    if t < r6["start"]:
        k = t - h5["start"]
        paste_c(img, pill("RAAT 9 BAJE", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("SETH RAUF!", "Anton-Regular.ttf", 130, YEL, (40, 110, 70)), W / 2, 360, eob((k - 0.2) / 0.2), rot=3)
        paste_c(img, emoji("🙏", 90), 420, 760, eob((k - 0.6) / 0.25))
    elif t < bt["start"]:
        k = t - r6["start"]
        paste_c(img, bubble([("ADVANCE?", INK), ("PEHLE PURANA KARZA DO!", RED)], 48, tail="right"), 540, 360, eob(k / 0.2))
        paste_c(img, emoji("😡", 100), 980, 640, eob((k - 0.3) / 0.25), rot=10 * math.sin(t * 10))
    else:
        k = t - bt["start"]
        stamp(img, "NAHI!", W / 2, 420, k, RED, -8, 170)
        paste_c(img, emoji("💔", 100), 230, 700, eob((k - 0.15) / 0.2))

def sc_help43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    l8, h9, s10, h11 = L("help43")
    broke = t > (word_t(h9, "toota", h9["start"] + 0.9) or h9["start"] + 0.9) - 0.1
    sx = lerp(1350, 860, eo((t - s10["start"] + 0.3) / 0.6))
    if t < s10["start"] - 0.3:
        draw_char(img, "L", 820, 1060, t, "happy" if not broke else "shock", 0.78, arms=(-20, 110) if not broke else (-150, 150),
                  hold=hold_gullak43 if not broke else None, laugh=broke and t > h9["start"] + 1.8)
    else:
        draw_char(img, "S", sx, 1040, t, "sad" if t < h11["start"] else "shock", 0.72, arms=(-20, -110), hold=hold_notes1000_l)
    draw_char(img, "H", 250, 1060, t, "happy" if t < s10["start"] else ("shock" if t < h11["start"] else "det"), 0.78,
              arms=(-20, 20) if t < h11["start"] else (-20, -150))
    if t < h9["start"]:
        k = t - l8["start"]
        paste_c(img, bubble([("FIKR NA KAR!", INK), ("MERA GULLAK!", (255, 120, 40))], 54, tail="right"), 600, 340, eob(k / 0.2))
        paste_c(img, emoji("😎", 90), 960, 640, eob((k - 0.3) / 0.25))
    elif t < s10["start"]:
        k = t - h9["start"]
        if broke:
            kk = t - (word_t(h9, "toota", h9["start"] + 0.9) or h9["start"] + 0.9) + 0.1
            paste_c(img, gullak_img(2), 560, 1290, 1.4)
            stamp(img, "CHHANNN!", W / 2, 260, kk, RED, -6, 110)
            st = word_t(h9, "saat", h9["start"] + 1.4)
            if t > st - 0.1: paste_c(img, pill("Rs 700", 64, GRN, WHITE), W / 2, 450, eob((t - st + 0.1) / 0.2), rot=3)
            bt = word_t(h9, "button", h9["start"] + 2.6)
            if t > bt - 0.4:
                for j in range(3): paste_c(img, emoji("🔘", 70), 400 + j * 110, 600, eob((t - bt + 0.4 - j * 0.1) / 0.2))
                paste_c(img, pill("+ 3 BUTTON", 50, YEL, INK), W / 2, 720, eob((t - bt + 0.2) / 0.2), rot=-4)
                paste_c(img, emoji("😂", 90), 900, 600, eob((t - bt) / 0.25))
    elif t < h11["start"]:
        k = t - s10["start"]
        paste_c(img, bubble([("YEH LO…", INK), ("MERI FEES KE PAISE.", (200, 60, 120))], 50, tail="right"), 600, 340, eob(k / 0.2))
        paste_c(img, pill("SADIA", 50, (200, 60, 120), WHITE), 860, 560, eob((k - 0.2) / 0.2), rot=4)
    else:
        k = t - h11["start"]
        stamp(img, "NAHI SADIA!", W / 2, 260, k, RED, -6, 120)
        paste_c(img, pill("TUMHARI PARHAI PEHLE!", 50, YEL, INK), W / 2, 450, eob((k - 0.4) / 0.2), rot=3)
        paste_c(img, emoji("📚", 90), 560, 640, eob((k - 0.6) / 0.25))

def sc_lifafa43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    bt, r13, r14 = L("lifafa43")
    op = eo((t - bt["start"] - 0.2) / 0.35)
    door43(img, 860, op)
    if op > 0.3:
        draw_char(img, "R", 860, 980, t, "det" if t < r14["start"] else "happy", 0.84,
                  arms=(-20, -110) if t > r13["start"] - 0.1 and t < r14["start"] else ((-20, -170) if t >= r14["start"] else (-20, 20)),
                  hold=hold_lifafa_r if t > r13["start"] - 0.1 else None)
    draw_char(img, "H", 240, 1080, t, "shock" if t < r14["start"] else "happy", 0.78, arms=(-20, 20) if t < r14["start"] else (-140, 140))
    if t < r13["start"]:
        k = t - bt["start"]
        paste_c(img, pill("TAK! TAK!", 60, YEL, INK), W / 2, 260, eob(k / 0.15), rot=-5 + 4 * math.sin(t * 30))
        paste_c(img, emoji("🚪", 100), 300, 560, eob((k - 0.1) / 0.2))
    elif t < r14["start"]:
        k = t - r13["start"]
        pt = word_t(r13, "paanch", r13["start"] + 0.6)
        paste_c(img, pill("SETH RAUF?!", 54, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        if t > pt - 0.1: paste_c(img, glow_text("Rs 5,000!", "Anton-Regular.ttf", 150, YEL, (40, 160, 90)), W / 2, 380, eob((t - pt + 0.1) / 0.2), rot=3)
        kt = word_t(r13, "karze", r13["start"] + 1.8)
        if t > kt - 0.1: paste_c(img, pill("KARZE MEIN LIKH DIYA!", 50, WHITE, RED), W / 2, 540, eob((t - kt + 0.1) / 0.2), rot=-3)
    else:
        k = t - r14["start"]
        paste_c(img, bubble([("AUR SUNO…", INK), ("KISI KO BATANA NAHI!", (40, 110, 70))], 50, tail="right"), 560, 340, eob(k / 0.2))
        paste_c(img, emoji("🤫", 110), 880, 640, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("🥹", 90), 250, 640, eob((k - 0.6) / 0.25))

def sc_win43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_station("night"))
    h15, h16 = L("win43")
    go = eo((t - h16["start"]) / 2.5)
    paste_c(img, bus_img(), lerp(700, 1500, go), 900, 0.9)
    if go < 0.15: draw_char(img, "A", 700, 980, t, "happy", 0.7, arms=(-20, -160 + 20 * math.sin(t * 8)))
    draw_char(img, "H", 230, 1080, t, "happy", 0.78, arms=(-20, -160 + 20 * math.sin(t * 8)) if t < h16["start"] else (-20, 20),
              laugh=t > h16["start"] + 1.0)
    if t < h16["start"]:
        k = t - h15["start"]
        clock(img, 900, 260, 11 + 50 / 60)
        paste_c(img, phone_card("CITY HOSPITAL", [("Rs 5,000 JAMA - DONE", (40, 140, 80))], h15["start"] + 0.2, t, (40, 140, 80), 520), 380, 300, eob(k / 0.25), rot=-3)
        bt = word_t(h15, "ammi", h15["start"] + 1.6)
        if t > bt - 0.1: paste_c(img, pill("AMMI BUS MEIN - DONE!", 56, GRN, WHITE), W / 2, 560, eob((t - bt + 0.1) / 0.2), rot=3)
    else:
        k = t - h16["start"]
        paste_c(img, pill("JEB: Rs 0", 60, WHITE, RED), W / 2, 240, eob(k / 0.2), rot=-3)
        at = word_t(h16, "aaj", h16["start"] + 1.2)
        if t > at - 0.1:
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 420, eob((t - at + 0.1) / 0.25), rot=-3)
            for j in range(8):
                q = ((t - at) * 0.8 + j * 0.13) % 1
                paste_c(img, emoji(["⭐", "🙏"][j % 2], 56), 120 + j * 120, 560 + q * 300, 0.9, rot=q * 200)

def sc_cliff43(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    bt, a18, a19, ol = L("cliff43")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "H", 330, 1060, t, "n" if t < a18["start"] else "shock", 0.82, arms=(-20, 110) if t < a19["start"] else (-150, 110), hold=hold_phone)
    if t < a18["start"]:
        k = t - bt["start"]
        paste_c(img, emoji("📳", 110), 760, 640, eob(k / 0.15), rot=12 * math.sin(t * 40))
        paste_c(img, pill("SUBAH 7 BAJE…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    elif t < ol["start"]:
        paste_c(img, phone_card("AMMI • LAHORE", [("CALLING…", INK)], a18["start"], t, (60, 110, 220), 460), 790, 620, 1.0, rot=4)
        if t < a19["start"]:
            k = t - a18["start"]
            paste_c(img, pill("ABBU KEH RAHE HAIN…", 54, WHITE, INK), W / 2, 240, eob(k / 0.2), rot=-3)
        else:
            k = t - a19["start"]
            paste_c(img, pill("ABBU KEH RAHE HAIN…", 54, WHITE, INK), W / 2, 240, 1.0, rot=-3)
            paste_c(img, glow_text("LAHORE WAPAS?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 400, eob(k / 0.2), rot=-3)
            ht = word_t(a19, "hamesha", a19["start"] + 1.4)
            if t > ht - 0.1:
                paste_c(img, pill("HAMESHA KE LIYE!", 60, RED, WHITE), W / 2, 880, eob((t - ht + 0.1) / 0.2), rot=3)
                paste_c(img, emoji("😨", 100), 140, 640, eob((t - ht) / 0.25))

SC.update({"hook43": sc_hook43, "call43": sc_call43, "rauf43": sc_rauf43, "help43": sc_help43, "lifafa43": sc_lifafa43,
           "win43": sc_win43, "cliff43": sc_cliff43})

# ======================= Day 44: Abbu Ki Shart (Ammi: "kal ki bus pakdo", Rs 0 for a ticket, Bilal packs the ketli, Rauf's karza + Sadia's question, Hamid's video call to Abbu: "main akela nahi hoon" -> "shart wahi: tees hazaar", fees Rs 12,000 kal)
def hold_bag44(img, x, y, sc): paste_c(img, bag_img(), x - 170 * sc, y + 240 * sc, sc * 0.8, rot=6)
def hold_ketli44(img, x, y, sc): paste_c(img, kettle_img(), x + 150 * sc, y + 120 * sc, sc * 0.55, rot=-14)
def hold_bag_ketli44(img, x, y, sc): hold_bag44(img, x, y, sc); hold_ketli44(img, x, y, sc)
@lru_cache(None)
def abbu_ward44(mood, beat):
    """Abbu in his Lahore hospital bed, cropped for the video-call screen (mood: n/sad/happy/det)."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); im.alpha_composite(bg_hospital("eve")); ward_bed(im)
    return im
def vcall_screen44(t, mood, arms):
    im = abbu_ward44("x", 0).copy()
    draw_char(im, "B", 300, 900, t, mood, 0.95, arms=arms)
    im = im.crop((0, 560, 640, 1320)).resize((420, 500), Image.LANCZOS)
    fr = Image.new("RGBA", (480, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, 479, 639], radius=50, fill=(25, 25, 32), outline=INK, width=8)
    fr.alpha_composite(im, (30, 90))
    d.rounded_rectangle([30, 22, 449, 80], radius=16, fill=(40, 150, 90))
    d.text((240, 51), "ABBU • VIDEO CALL", font=fnt("Poppins-Black.ttf", 28), fill=WHITE, anchor="mm")
    d.ellipse([200, 598, 280, 630], fill=(230, 60, 70), outline=INK, width=3)
    if int(t * 2) % 2: d.ellipse([400, 108, 424, 132], fill=(230, 60, 70))
    return fr

def sc_hook44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (h0,) = L("hook44") or L("hook44b")
    draw_char(img, "H", 330, 1060, t, "shock", 0.84, arms=(-150, 110), hold=hold_phone)
    paste_c(img, phone_card("AMMI • LAHORE", [("WAPAS AA JAO…", RED)], 0.0, t, (60, 110, 220), 460), 800, 640, eob((t - 1.3) / 0.25), rot=4)
    st = word_t(h0, "sab", h0["start"] + 2.4)
    if t > st - 0.1:
        k = t - st + 0.1
        paste_c(img, glow_text("SAB CHHOD DOON?", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 330, eob(k / 0.2), rot=-3)
        for j, e in enumerate("🫖📚💔"): paste_c(img, emoji(e, 90), 620 + j * 140, 960, eob((k - 0.1 - j * 0.08) / 0.2))

def sc_call44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    a2, h3 = L("call44")
    draw_char(img, "H", 260, 1080, t, "sad" if t < h3["start"] else "shock", 0.8, arms=(-20, 110) if t < h3["start"] else (-150, 110), hold=hold_phone)
    rows = [("ABBU KI ZID: WAPAS AAO!", RED)]
    bt = word_t(a2, "kal", a2["start"] + 1.4)
    if t > bt - 0.1: rows.append(("KAL KI BUS PAKDO!", INK))
    paste_c(img, phone_card("AMMI • LAHORE", rows, a2["start"] + 0.2, t, (60, 110, 220), 640), W / 2, 300 + 41 * len(rows), eob((t - a2["start"]) / 0.25), rot=-2)
    if t < h3["start"]:
        if t > bt - 0.1: paste_c(img, bus_img(), 800, 760, eob((t - bt + 0.1) / 0.25) * 0.55, rot=-4)
    else:
        k = t - h3["start"]
        ticket_fan(img, 760, 700, k, 0.9, 1)
        tt = word_t(h3, "ticket", h3["start"] + 0.6)
        if t > tt - 0.1: paste_c(img, pill("TICKET: Rs 2,500", 52, WHITE, INK), 780, 920, eob((t - tt + 0.1) / 0.2), rot=4)
        nt = word_t(h3, "nahi", h3["start"] + 1.4)
        if t > nt - 0.2:
            stamp(img, "JEB: Rs 0!", W / 2, 560, t - nt + 0.2, RED, -6, 120)
            paste_c(img, emoji("😩", 100), 140, 640, eob((t - nt) / 0.25))

def sc_pack44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h4, l5, h6 = L("pack44")
    thela(img, 300, 1290, t, False, True, kettle=t < l5["start"] + 1.0)
    bx = lerp(1350, 820, eo((t - l5["start"] + 0.2) / 0.5))
    grab = t > l5["start"] + 1.0
    if t > l5["start"] - 0.2:
        draw_char(img, "L", bx, 1060, t, "happy" if t < h6["start"] else "shock", 0.78, arms=(-150, 110) if grab else (-150, 20),
                  hold=hold_bag_ketli44 if grab else hold_bag44, laugh=t > h6["start"] + 0.9)
    draw_char(img, "H", 330, 1000, t, "sad" if t < l5["start"] else ("n" if t < h6["start"] else "det"), 0.76,
              arms=(-20, 20) if t < h6["start"] else (-150, 150))
    if t < l5["start"]:
        for j, (w, txt, col) in enumerate((("thela", "THELA", (255, 120, 40)), ("college", "COLLEGE", (60, 110, 220)), ("sadia", "SADIA", (200, 60, 120)))):
            wt = word_t(h4, w, h4["start"] + 0.9 + j * 0.8)
            if t > wt - 0.1: paste_c(img, pill(txt, 60, col, WHITE), 250 + j * 290, 280 + (j % 2) * 90, eob((t - wt + 0.1) / 0.2), rot=(-4, 3, -2)[j])
        if t > h4["start"] + 2.6: paste_c(img, emoji("🥺", 100), 860, 640, eob((t - h4["start"] - 2.6) / 0.25))
    elif t < h6["start"]:
        k = t - l5["start"]
        paste_c(img, bubble([("FIKR NA KAR!", INK), ("BAG MAIN PACK KARTA HOON!", (255, 120, 40))], 48, tail="right"), 560, 340, eob(k / 0.2))
        if grab:
            kk = k - 1.0
            paste_c(img, pill("KETLI BHI?!", 56, YEL, INK), 820, 560, eob(kk / 0.2), rot=5)
            paste_c(img, emoji("🧳", 90), 980, 700, eob((kk - 0.1) / 0.25))
    else:
        k = t - h6["start"]
        paste_c(img, glow_text("KETLI NAHI!", "Anton-Regular.ttf", 150, WHITE, (230, 60, 70)), W / 2, 300, eob(k / 0.15), rot=-4 + 3 * math.sin(t * 25))
        if k > 0.9:
            for j in range(4): paste_c(img, emoji("😂", 70), 620 + j * 100, 820 + 20 * math.sin(t * 9 + j), eob((k - 0.9 - j * 0.08) / 0.2))

def sc_rauf44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    r7, s8, bt = L("rauf44")
    thela(img, 560, 1290, t, False, True)
    rx = lerp(1400, 880, eo((t - r7["start"] + 0.3) / 0.5))
    draw_char(img, "R", rx, 980, t, "det", 0.84, arms=(-20, -140 + 15 * math.sin(t * 9)) if r7["start"] < t < r7["end"] else (-20, 20))
    if t > s8["start"] - 0.3:
        sx = lerp(-200, 560, eo((t - s8["start"] + 0.3) / 0.5))
        draw_char(img, "S", sx, 1040, t, "sad", 0.7, arms=(-20, 20))
    draw_char(img, "H", 220, 1060, t, "shock" if t < s8["start"] else "sad", 0.76, arms=(-20, 20))
    if t < s8["start"]:
        k = t - r7["start"]
        paste_c(img, bubble([("JA RAHA HAI?", INK), ("MERA KARZA KAUN DEGA?", RED)], 50, tail="right"), 540, 340, eob(k / 0.2))
        kt = word_t(r7, "karza", r7["start"] + 1.4)
        if t > kt - 0.1: paste_c(img, pill("KARZA: Rs 5,000 + PURANA", 46, WHITE, RED), W / 2, 540, eob((t - kt + 0.1) / 0.2), rot=3)
        paste_c(img, emoji("😠", 100), 1000, 640, eob((k - 0.3) / 0.25), rot=10 * math.sin(t * 10))
    elif t < bt["start"]:
        k = t - s8["start"]
        paste_c(img, bubble([("TUM… SACH MEIN", INK), ("CHALE JAOGE?", (200, 60, 120))], 52, tail="left"), 560, 340, eob(k / 0.2))
        paste_c(img, emoji("🥺", 90), 760, 640, eob((k - 0.3) / 0.25))
    else:
        k = t - bt["start"]
        paste_c(img, glow_text("KYA KAROON?", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 380, eob(k / 0.15), rot=-3)
        paste_c(img, emoji("💔", 100), 220, 640, eob((k - 0.1) / 0.2))

def sc_vcall44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h10, b11, h12, bt, b14, b15 = L("vcall44")
    thela(img, 560, 1330, t, False, True)
    crew = t > h12["start"] + 0.9
    if crew:
        k = t - h12["start"] - 0.9
        for j, (who, x, mood) in enumerate((("L", 470, "happy"), ("S", 700, "happy"), ("R", 930, "happy"))):
            yy = lerp(1550, 1160, eo((k - j * 0.15) / 0.35))
            draw_char(img, who, x, yy, t, mood, 0.6, arms=(-20, -160 + 25 * math.sin(t * 10 + j)), laugh=bt["start"] < t < bt["end"] + 0.2)
    draw_char(img, "H", 200, 1140, t, "sad" if t < h12["start"] else ("det" if t < b14["start"] else ("shock" if t < b15["end"] + 0.1 else "happy")), 0.7,
              arms=(-20, -150) if t < b14["start"] else (-20, 20))
    amood = "sad" if t < h12["start"] else ("n" if t < b14["start"] else "det")
    aarms = (-20, 20) if t < b15["start"] else (-20, -140)
    paste_c(img, vcall_screen44(t, amood, aarms), 660, 560, eob((t - h10["start"]) / 0.25), rot=2)
    if t < b11["start"]:
        k = t - h10["start"]
        paste_c(img, pill("LAHORE • HOSPITAL", 44, WHITE, INK), 660, 200, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("📱", 100), 200, 640, eob((k - 0.2) / 0.25))
    elif t < h12["start"]:
        k = t - b11["start"]
        paste_c(img, bubble([("BETA…", INK), ("AKELE KAISE RAHOGE?", (40, 110, 70))], 44, tail="right"), 330, 940, eob(k / 0.2))
    elif t < b14["start"]:
        k = t - h12["start"]
        paste_c(img, glow_text("MAIN AKELA NAHI!", "Anton-Regular.ttf", 96, YEL, (40, 160, 90)), W / 2, 930, eob(k / 0.2), rot=-3)
        if crew:
            for j in range(5): paste_c(img, emoji("👋", 70), 420 + j * 130, 1430 + 10 * math.sin(t * 9 + j), eob((t - h12["start"] - 1.1 - j * 0.06) / 0.2))
    else:
        k = t - b14["start"]
        paste_c(img, pill("SHART WAHI:", 48, WHITE, INK), 300, 915, eob(k / 0.2), rot=-3)
        tt = word_t(b14, "tees", b14["start"] + 1.6)
        if t > tt - 0.1: paste_c(img, glow_text("Rs 30,000", "Anton-Regular.ttf", 110, YEL, (40, 160, 90)), 720, 925, eob((t - tt + 0.1) / 0.2), rot=3)
        if t > b15["start"] - 0.1: stamp(img, "WARNA LAHORE!", W / 2, 230, t - b15["start"] + 0.1, RED, -5, 110)

def sc_win44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h16, h17 = L("win44")
    thela(img, 620, 1270, t, False, True)
    draw_char(img, "S", 920, 1060, t, "happy", 0.72, arms=(-140, 140), laugh=t > h17["start"])
    draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-20, 110) if t > h16["start"] + 1.0 else (-150, 150), hold=hold_notes500 if t > h16["start"] + 1.0 else None)
    k = t - h16["start"]
    paste_c(img, pill("DEAL PAKKI!", 56, GRN, WHITE), W / 2, 200, eob(k / 0.2), rot=3)
    ct = word_t(h16, "bees", h16["start"] + 1.4)
    if t > ct - 0.1: paste_c(img, pill("11 BAJE: 20 CUP - DONE", 48, WHITE, INK), W / 2, 310, eob((t - ct + 0.1) / 0.2), rot=-2)
    pt = word_t(h16, "paanch", h16["start"] + 2.4)
    if t > pt - 0.1: paste_c(img, glow_text("Rs 500!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 440, eob((t - pt + 0.1) / 0.2), rot=-3)
    if t > h17["start"] - 0.1:
        at = h17["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 590, eob((t - at + 0.1) / 0.25), rot=-3)
        for j in range(8):
            q = ((t - at) * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 700 + q * 300, 0.9, rot=q * 200)

def sc_cliff44(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    bt, h19, h20, ol = L("cliff44") or L("cliff44b")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "H", 300, 1060, t, "n" if t < h19["start"] else "shock", 0.82, arms=(-20, 110) if t < h20["start"] else (-150, 110), hold=hold_phone)
    if t < h19["start"]:
        k = t - bt["start"]
        paste_c(img, emoji("📳", 110), 780, 640, eob(k / 0.15), rot=12 * math.sin(t * 40))
        paste_c(img, pill("RAAT 11 BAJE…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    else:
        rows = [("SEMESTER FEES:", INK)]
        ft = word_t(h19, "baarah", h19["start"] + 2.2)
        if t > ft - 0.1: rows.append(("Rs 12,000", RED))
        if t > h20["start"] + 0.2: rows.append(("AAKHRI TAREEKH: KAL!", RED))
        paste_c(img, phone_card("CITY COLLEGE", rows, h19["start"] + 0.2, t, (60, 110, 220), 560), 760, 560 + 41 * len(rows), 1.0 if t > h19["start"] + 0.25 else eob((t - h19["start"]) / 0.25), rot=3)
        if t > h20["start"] - 0.1 and t < ol["start"] + 0.5:
            kk = t - h20["start"] + 0.1
            paste_c(img, glow_text("KAL?!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 300, eob(kk / 0.2), rot=-4)
            paste_c(img, emoji("😨", 100), 140, 640, eob((kk - 0.2) / 0.25))

SC.update({"hook44": sc_hook44, "call44": sc_call44, "pack44": sc_pack44, "rauf44": sc_rauf44, "vcall44": sc_vcall44,
           "win44": sc_win44, "cliff44": sc_cliff44})

# ======================= Style-2 sample (owner, 2026-12-05): Day 44 extended to ~68 s with the new camera/acting/grade.
def sc_call44b(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    a2, a3, h4 = L("call44b")
    draw_char(img, "H", 300, 1080, t, "sad" if t < h4["start"] else "shock", 0.84, arms=(-20, 110) if t < h4["start"] else (-150, 110), hold=hold_phone)
    rows = [("ABBU KI ZID: WAPAS AAO!", RED)]
    bt = word_t(a2, "kal", a2["start"] + 1.4)
    if t > bt - 0.1: rows.append(("KAL KI BUS PAKDO!", INK))
    if t > a3["start"] + 0.2: rows.append(("ABBU BOHAT KAMZOR…", (60, 110, 220)))
    paste_c(img, phone_card("AMMI • LAHORE", rows, a2["start"] + 0.2, t, (60, 110, 220), 640), W / 2, 300 + 41 * len(rows), eob((t - a2["start"]) / 0.25), rot=-2)
    if t < a3["start"]:
        if t > bt - 0.1: paste_c(img, bus_img(), 800, 800, eob((t - bt + 0.1) / 0.25) * 0.55, rot=-4)
    elif t < h4["start"]:
        k = t - a3["start"]
        paste_c(img, emoji("🏥", 110), 820, 820, eob(k / 0.25), rot=-6)
        paste_c(img, emoji("😢", 100), 140, 700, eob((k - 0.3) / 0.25))
    else:
        k = t - h4["start"]
        ticket_fan(img, 780, 760, k, 0.9, 1)
        tt = word_t(h4, "ticket", h4["start"] + 0.6)
        if t > tt - 0.1: paste_c(img, pill("TICKET: Rs 2,500", 52, WHITE, INK), 790, 960, eob((t - tt + 0.1) / 0.2), rot=4)
        nt = word_t(h4, "nahi", h4["start"] + 1.4)
        if t > nt - 0.2:
            stamp(img, "JEB: Rs 0!", W / 2, 640, t - nt + 0.2, RED, -6, 120)
            paste_c(img, emoji("😩", 100), 140, 700, eob((t - nt) / 0.25))

def sc_pack44b(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h4, l5, h6, l8 = L("pack44b")
    thela(img, 300, 1290, t, False, True, kettle=t < l5["start"] + 1.0)
    bx = lerp(1350, 800, eo((t - l5["start"] + 0.4) / 0.7))
    grab = t > l5["start"] + 1.0
    if t > l5["start"] - 0.4:
        draw_char(img, "L", bx, 1060, t, "happy" if t < h6["start"] or t > l8["start"] else "shock", 0.8,
                  arms=(-150, 110) if grab else (-150, 20), hold=hold_bag_ketli44 if grab else hold_bag44, laugh=t > h6["start"] + 0.9)
    draw_char(img, "H", 330, 1000, t, "sad" if t < l5["start"] else ("n" if t < h6["start"] else "det"), 0.78,
              arms=(-20, 20) if t < h6["start"] else ((-150, 150) if t < l8["start"] else (-20, -170)))
    if t < l5["start"]:
        for j, (w, txt, col) in enumerate((("thela", "THELA", (255, 120, 40)), ("college", "COLLEGE", (60, 110, 220)), ("sadia", "SADIA", (200, 60, 120)))):
            wt = word_t(h4, w, h4["start"] + 0.9 + j * 0.8)
            if t > wt - 0.1: paste_c(img, pill(txt, 60, col, WHITE), 250 + j * 290, 300 + (j % 2) * 90, eob((t - wt + 0.1) / 0.2), rot=(-4, 3, -2)[j])
        if t > h4["start"] + 2.6: paste_c(img, emoji("🥺", 100), 860, 660, eob((t - h4["start"] - 2.6) / 0.25))
    elif t < h6["start"]:
        k = t - l5["start"]
        paste_c(img, bubble([("FIKR NA KAR!", INK), ("BAG MAIN PACK KARTA HOON!", (255, 120, 40))], 48, tail="right"), 560, 360, eob(k / 0.2))
        if grab:
            kk = k - 1.0
            paste_c(img, pill("KETLI BHI?!", 56, YEL, INK), 820, 580, eob(kk / 0.2), rot=5)
    elif t < l8["start"]:
        k = t - h6["start"]
        paste_c(img, glow_text("KETLI NAHI!", "Anton-Regular.ttf", 150, WHITE, (230, 60, 70)), W / 2, 330, eob(k / 0.15), rot=-4 + 3 * math.sin(t * 25))
    else:
        k = t - l8["start"]
        paste_c(img, bubble([("ACHHA… TOH", INK), ("GULLAK KE BUTTON?", (255, 120, 40))], 50, tail="right"), 560, 360, eob(k / 0.2))
        bt_ = word_t(l8, "button", l8["start"] + 1.6)
        if t > bt_ - 0.3:
            for j in range(3): paste_c(img, emoji("🔘", 70), 700 + j * 90, 620 + 10 * math.sin(t * 8 + j), eob((t - bt_ + 0.3 - j * 0.08) / 0.2))
            paste_c(img, emoji("🤦", 110), 170, 660, eob((t - bt_) / 0.25))
            for j in range(4): paste_c(img, emoji("😂", 66), 600 + j * 100, 860 + 20 * math.sin(t * 9 + j), eob((t - bt_ - 0.3 - j * 0.08) / 0.2))

def sc_rauf44b(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    r7, s8, h11, bt = L("rauf44b")
    thela(img, 560, 1290, t, False, True)
    rx = lerp(1400, 880, eo((t - r7["start"] + 0.5) / 0.7))
    draw_char(img, "R", rx, 980, t, "det" if t < s8["start"] else "sad", 0.86, arms=(-20, -140 + 15 * math.sin(t * 9)) if r7["start"] < t < r7["end"] else (-20, 20))
    if t > s8["start"] - 0.5:
        sx = lerp(-200, 560, eo((t - s8["start"] + 0.5) / 0.7))
        draw_char(img, "S", sx, 1040, t, "sad", 0.72, arms=(-20, 20))
    draw_char(img, "H", 220, 1060, t, "shock" if t < s8["start"] else "sad", 0.78, arms=(-20, 20))
    if t < s8["start"]:
        k = t - r7["start"]
        paste_c(img, bubble([("JA RAHA HAI?", INK), ("MERA KARZA KAUN DEGA?", RED)], 50, tail="right"), 540, 360, eob(k / 0.2))
        kt = word_t(r7, "karza", r7["start"] + 1.4)
        if t > kt - 0.1: paste_c(img, pill("KARZA: Rs 5,000 + PURANA", 46, WHITE, RED), W / 2, 560, eob((t - kt + 0.1) / 0.2), rot=3)
        paste_c(img, emoji("😠", 100), 1000, 660, eob((k - 0.3) / 0.25), rot=10 * math.sin(t * 10))
    elif t < h11["start"]:
        k = t - s8["start"]
        paste_c(img, bubble([("TUM… SACH MEIN", INK), ("CHALE JAOGE?", (200, 60, 120))], 52, tail="left"), 560, 360, eob(k / 0.2))
        paste_c(img, emoji("🥺", 90), 760, 660, eob((k - 0.3) / 0.25))
    elif t < bt["start"]:
        k = t - h11["start"]
        paste_c(img, bubble([("PATA NAHI SADIA…", INK), ("KUCH PATA NAHI.", (60, 110, 220))], 50, tail="left"), 480, 360, eob(k / 0.2))
    else:
        k = t - bt["start"]
        paste_c(img, glow_text("KYA KAROON?", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 400, eob(k / 0.15), rot=-3)
        paste_c(img, emoji("💔", 100), 220, 660, eob((k - 0.1) / 0.2))

def sc_vcall44b(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h10, b11, h12, l16, r17, s18, bt, b14, b15 = L("vcall44b")
    thela(img, 560, 1330, t, False, True)
    for j, (who, x, ln) in enumerate((("L", 470, l16), ("R", 930, r17), ("S", 700, s18))):
        if t > ln["start"] - 0.4:
            yy = lerp(1550, 1160, eo((t - ln["start"] + 0.4) / 0.4))
            draw_char(img, who, x, yy, t, "happy", 0.6, arms=(-20, -160 + 25 * math.sin(t * 10 + j)) if t < ln["end"] or t > bt["start"] else (-20, 20),
                      laugh=bt["start"] < t < bt["end"] + 0.2)
    draw_char(img, "H", 200, 1140, t, "sad" if t < h12["start"] else ("det" if t < b14["start"] else ("shock" if t < b15["end"] + 0.1 else "happy")), 0.7,
              arms=(-20, -150) if t < b14["start"] else (-20, 20))
    amood = "sad" if t < h12["start"] else ("happy" if t < b14["start"] else "det")
    aarms = (-20, 20) if t < b15["start"] else (-20, -140)
    paste_c(img, vcall_screen44(t, amood, aarms), 660, 560, eob((t - h10["start"]) / 0.25), rot=2)
    if t < b11["start"]:
        k = t - h10["start"]
        paste_c(img, pill("LAHORE • HOSPITAL", 44, WHITE, INK), 660, 200, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("📱", 100), 200, 660, eob((k - 0.2) / 0.25))
    elif t < h12["start"]:
        paste_c(img, bubble([("BETA…", INK), ("AKELE KAISE RAHOGE?", (40, 110, 70))], 44, tail="right"), 330, 940, eob((t - b11["start"]) / 0.2))
    elif t < l16["start"]:
        paste_c(img, glow_text("MAIN AKELA NAHI!", "Anton-Regular.ttf", 96, YEL, (40, 160, 90)), W / 2, 930, eob((t - h12["start"]) / 0.2), rot=-3)
    elif t < r17["start"]:
        paste_c(img, bubble([("SALAAM UNCLE!", INK), ("MAIN BILAL!", (255, 120, 40))], 46, tail="left"), 420, 930, eob((t - l16["start"]) / 0.2))
    elif t < s18["start"]:
        paste_c(img, bubble([("AAP KA BETA… SAB SE", INK), ("MEHNATI BANDA HAI!", (40, 110, 70))], 44, tail="right"), 600, 930, eob((t - r17["start"]) / 0.2))
        paste_c(img, emoji("💪", 90), 1000, 900, eob((t - r17["start"] - 0.4) / 0.25))
    elif t < b14["start"]:
        if t < bt["start"]: paste_c(img, bubble([("AUR HUM PARTNER", INK), ("HAIN, UNCLE.", (200, 60, 120))], 46, tail="left"), 560, 930, eob((t - s18["start"]) / 0.2))
        else:
            for j in range(5): paste_c(img, emoji("👋", 70), 420 + j * 130, 1430 + 10 * math.sin(t * 9 + j), eob((t - bt["start"] - j * 0.06) / 0.2))
            paste_c(img, emoji("🥹", 100), 900, 300, eob((t - bt["start"]) / 0.2))
    else:
        k = t - b14["start"]
        paste_c(img, pill("SHART WAHI:", 48, WHITE, INK), 300, 915, eob(k / 0.2), rot=-3)
        tt = word_t(b14, "tees", b14["start"] + 1.6)
        if t > tt - 0.1: paste_c(img, glow_text("Rs 30,000", "Anton-Regular.ttf", 110, YEL, (40, 160, 90)), 720, 925, eob((t - tt + 0.1) / 0.2), rot=3)
        if t > b15["start"] - 0.1: stamp(img, "WARNA LAHORE!", W / 2, 230, t - b15["start"] + 0.1, RED, -5, 110)

def sc_win44b(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h16, s23, h17 = L("win44b")
    thela(img, 600, 1270, t, False, True)
    draw_char(img, "S", 900, 1060, t, "happy", 0.74, arms=(-140, 140) if t < s23["start"] or t > s23["end"] else (-20, -150), laugh=t > h17["start"])
    draw_char(img, "H", 230, 1110, t, "happy", 0.78, arms=(-20, 110) if t > h16["start"] + 1.0 else (-150, 150), hold=hold_notes500 if t > h16["start"] + 1.0 else None)
    k = t - h16["start"]
    if not (s23["start"] <= t < h17["start"]): paste_c(img, pill("DEAL PAKKI!", 56, GRN, WHITE), W / 2, 220, eob(k / 0.2), rot=3)
    if t < s23["start"]:
        ct = word_t(h16, "bees", h16["start"] + 1.4)
        if t > ct - 0.1: paste_c(img, pill("11 BAJE: 20 CUP - DONE", 48, WHITE, INK), W / 2, 330, eob((t - ct + 0.1) / 0.2), rot=-2)
        pt = word_t(h16, "paanch", h16["start"] + 2.4)
        if t > pt - 0.1: paste_c(img, glow_text("Rs 500!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 470, eob((t - pt + 0.1) / 0.2), rot=-3)
    elif t < h17["start"]:
        kk = t - s23["start"]
        paste_c(img, bubble([("PARTNER! TEES HAZAAR…", INK), ("MIL KE KARENGE!", (200, 60, 120))], 50, tail="right"), 560, 380, eob(kk / 0.2))
        paste_c(img, emoji("🤝", 110), W / 2, 640, eob((kk - 0.4) / 0.25))
    else:
        at = h17["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 420, eob((t - at + 0.1) / 0.25), rot=-3)
        for j in range(8):
            q = ((t - at) * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 560 + q * 300, 0.9, rot=q * 200)

SC.update({"call44b": sc_call44b, "pack44b": sc_pack44b, "rauf44b": sc_rauf44b, "vcall44b": sc_vcall44b, "win44b": sc_win44b, "hook44b": sc_hook44, "cliff44b": sc_cliff44})

# ======================= Day 45: Baarah Hazaar (fees Rs 12,000 by 4 PM, no qisht, Bilal's dummy phone, Hamid won't sell his phone (Abbu's calls), 3:55 - "fees jama hai… ek dost", Sadia: "kal se college nahi aaungi")
@lru_cache(None)
def bg_accounts45():
    """City College accounts window (original): cream corridor, maroon ACCOUNTS • FEES sign, barred counter window, notice."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 1260], fill=(236, 224, 196)); d.rectangle([0, 1260, W, H], fill=(170, 160, 150))
    for k in range(0, W, 135): d.line([(k, 1260), (k - 160, H)], fill=(150, 140, 132), width=4)
    d.rectangle([0, 1150, W, 1260], fill=(120, 40, 50), outline=INK, width=6)   # dado strip
    d.rectangle([170, 250, 910, 370], fill=(120, 40, 50), outline=INK, width=8)
    d.text((540, 310), "ACCOUNTS • FEES", font=fnt("Anton-Regular.ttf", 76), fill=WHITE, anchor="mm")
    d.rectangle([250, 440, 830, 940], fill=(40, 46, 60), outline=INK, width=10)   # the window opening (clerk drawn inside)
    d.rectangle([60, 460, 210, 660], fill=WHITE, outline=INK, width=5)   # notice
    d.text((135, 500), "LAST", font=fnt("Poppins-Black.ttf", 30), fill=RED, anchor="mm")
    d.text((135, 545), "DATE", font=fnt("Poppins-Black.ttf", 30), fill=RED, anchor="mm")
    d.text((135, 600), "AAJ 4PM", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    return im
def window_front45(img):
    d = ImageDraw.Draw(img)
    for k in range(7): d.line([(290 + k * 83, 440), (290 + k * 83, 820)], fill=(150, 150, 160), width=9)   # bars
    d.rectangle([250, 440, 830, 940], outline=INK, width=10)
    d.rectangle([200, 820, 880, 940], fill=(150, 100, 60), outline=INK, width=8)   # counter ledge
    d.rectangle([380, 860, 700, 920], fill=(40, 46, 60), outline=INK, width=4)   # money slot
@lru_cache(None)
def register45(paid=False, dost=False):
    c = Image.new("RGBA", (620, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 619, 379], radius=18, fill=(110, 40, 50), outline=INK, width=7)
    d.rectangle([24, 22, 595, 357], fill=(252, 248, 232), outline=INK, width=4); d.line([(310, 22), (310, 357)], fill=INK, width=5)
    for j in range(6): d.line([(40, 90 + j * 46), (580, 90 + j * 46)], fill=(180, 200, 230), width=3)
    d.text((165, 60), "BBA • SEM FEES", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    d.text((165, 130), "HAMID", font=fnt("Poppins-Black.ttf", 38), fill=(40, 60, 170), anchor="mm")
    d.text((165, 190), "Rs 12,000", font=fnt("Anton-Regular.ttf", 52), fill=RED, anchor="mm")
    if paid:
        d.text((455, 120), "PAID", font=fnt("Anton-Regular.ttf", 80), fill=(40, 150, 90), anchor="mm")
        d.line([(400, 190), (430, 225), (510, 160)], fill=(40, 150, 90), width=14)
    if dost:
        d.text((455, 270), "BY:", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
        d.text((455, 315), "EK DOST", font=fnt("Anton-Regular.ttf", 48), fill=(200, 60, 120), anchor="mm")
    return c
def hold_dummy_l(img, x, y, sc): paste_c(img, phone_img(True), x - 140 * sc, y + 40 * sc, sc * 0.9, rot=14 + 8 * math.sin(T_NOW[0] * 12))
def shop_counter45(img):
    d = ImageDraw.Draw(img)
    d.rectangle([520, 1000, 1080, 1290], fill=(60, 70, 90), outline=INK, width=8)
    d.rectangle([540, 1020, 1060, 1120], fill=(170, 215, 240), outline=INK, width=5)   # glass case
    for j in range(5): paste_c(img, phone_img(j % 2 == 0), 590 + j * 105, 1072, 0.42)

def sc_hook45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (h0,) = L("hook45")
    draw_char(img, "H", 300, 1060, t, "shock", 0.84, arms=(-150, 110), hold=hold_phone)
    paste_c(img, phone_card("CITY COLLEGE", [("FEES: Rs 12,000", RED), ("AAJ 4 BAJE TAK!", INK)], 0.0, t, (120, 40, 50), 520), 790, 640, eob((t - 1.3) / 0.25), rot=4)
    clock(img, 860, 1000, 4.0)
    wt = word_t(h0, "warna", h0["start"] + 2.6)
    if t > wt - 0.1:
        stamp(img, "NAAM KAT!", W / 2, 330, t - wt + 0.1, RED, -6, 140)
        paste_c(img, emoji("😱", 100), 140, 700, eob((t - wt) / 0.25))

def sc_window45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_accounts45())
    h2, h3, bt = L("window45")
    draw_char(img, "P", 540, 720, t, "det" if t < bt["start"] else "n", 0.72, arms=(-20, 20))
    window_front45(img)
    draw_char(img, "H", 230, 1090, t, "sad" if t < h3["start"] else ("det" if t < bt["start"] else "shock"), 0.8,
              arms=(-20, 110) if t < h3["start"] else ((-20, -150) if t < bt["start"] else (-150, 150)), hold=hold_notes500 if t < h3["start"] else None)
    if t < h3["start"]:
        k = t - h2["start"]
        paste_c(img, pill("JEB: Rs 500", 60, WHITE, RED), 760, 1080, eob(k / 0.2), rot=4)
        paste_c(img, pill("FEES: Rs 12,000", 56, YEL, INK), 760, 1200, eob((k - 0.3) / 0.2), rot=-3)
    elif t < bt["start"]:
        k = t - h3["start"]
        paste_c(img, bubble([("SIR…", INK), ("QISTON MEIN?", (40, 60, 170))], 50, tail="left"), 640, 1080, eob(k / 0.2))
        paste_c(img, emoji("🙏", 90), 920, 1240, eob((k - 0.3) / 0.25))
    else:
        k = t - bt["start"]
        stamp(img, "QISHT NAHI!", W / 2, 600, k, RED, -6, 130)
        paste_c(img, pill("POORI FEES • AAJ HI!", 50, WHITE, INK), W / 2, 760, eob((k - 0.1) / 0.2), rot=3)

def sc_bilal45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l5, h6, l7 = L("bilal45")
    thela(img, 560, 1300, t, False, True)
    bx = lerp(1350, 830, eo((t - l5["start"] + 0.2) / 0.45))
    draw_char(img, "L", bx, 1060, t, "happy" if t < h6["start"] else ("shock" if t < l7["start"] else "happy"), 0.8,
              arms=(-150, 20), hold=hold_dummy_l, laugh=t > l7["start"])
    draw_char(img, "H", 240, 1060, t, "sad" if t < h6["start"] else ("det" if t < l7["start"] else "n"), 0.78,
              arms=(-20, 20) if t < h6["start"] else (-150, 20))
    if t < h6["start"]:
        k = t - l5["start"]
        paste_c(img, bubble([("FIKR NA KAR!", INK), ("MERA PHONE BECHO!", (255, 120, 40))], 50, tail="right"), 600, 340, eob(k / 0.2))
        paste_c(img, emoji("😎", 90), 980, 640, eob((k - 0.3) / 0.25))
    elif t < l7["start"]:
        dt_ = word_t(h6, "dummy", h6["start"] + 1.1)
        if t > dt_ - 0.15: stamp(img, "DUMMY PHONE!", W / 2, 330, t - dt_ + 0.15, RED, -6, 120)
        paste_c(img, emoji("🤦", 100), 200, 640, eob((t - h6["start"]) / 0.25))
    else:
        k = t - l7["start"]
        paste_c(img, pill("SCHEME #1 (DAY 3)", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("AAKHRI PIECE!", "Anton-Regular.ttf", 130, YEL, (255, 120, 40)), W / 2, 370, eob((k - 0.2) / 0.2), rot=3)
        for j in range(4): paste_c(img, emoji("😂", 70), 560 + j * 120, 820 + 20 * math.sin(t * 9 + j), eob((k - 0.6 - j * 0.08) / 0.2))

def sc_shop45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_bazaar())
    h8, h9, h10 = L("shop45")
    shop_counter45(img)
    draw_char(img, "H", 260, 1080, t, "det" if t < h9["start"] else ("shock" if t < h10["start"] else "sad"), 0.8,
              arms=(-20, 110) if t < h10["start"] else (-20, 150), hold=hold_phone)
    if t < h9["start"]:
        k = t - h8["start"]
        paste_c(img, pill("2 BAJE…", 54, WHITE, INK), 260, 260, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("📱", 100), 520, 760, eob((k - 0.3) / 0.25))
    elif t < h10["start"]:
        k = t - h9["start"]
        pt = word_t(h9, "pandrah", h9["start"] + 0.4)
        if t > pt - 0.1:
            paste_c(img, pill("OFFER:", 48, WHITE, INK), 800, 760, eob((t - pt + 0.1) / 0.2), rot=-3)
            paste_c(img, glow_text("Rs 1,500?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), 740, 900, eob((t - pt) / 0.2), rot=3)
        kt = word_t(h9, "khilona", h9["start"] + 2.2)
        if t > kt - 0.1: paste_c(img, bubble([("YEH PHONE HAI,", INK), ("KHILONA NAHI!", RED)], 50, tail="left"), 560, 300, eob((t - kt + 0.1) / 0.2))
    else:
        k = t - h10["start"]
        paste_c(img, phone_card("ABBU", [("CALLING…", INK)], h10["start"], t, (40, 150, 90), 460), 790, 820, eob(k / 0.25), rot=4)
        paste_c(img, emoji("❤️", 80), 960, 640, eob((k - 0.3) / 0.25))
        nt = word_t(h10, "nahi", h10["start"] + 2.0)
        if t > nt - 0.1: stamp(img, "NAHI BECHA!", W / 2, 300, t - nt + 0.1, (40, 150, 90), -6, 130)

def sc_paid45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_accounts45())
    h11, h12, h13, h14, bt, h16 = L("paid45")
    rt = word_t(h13, "register", h13["start"] + 0.6)
    jt = word_t(h13, "jama", h13["start"] + 1.8)
    draw_char(img, "P", 540, 720, t, "n" if t < jt else "happy", 0.72, arms=(-20, 20))
    window_front45(img)
    mood = "sad" if t < h12["start"] else ("det" if t < jt else ("shock" if t < h16["start"] else "n"))
    draw_char(img, "H", 230, 1090, t, mood, 0.8, arms=(-20, -150) if h12["start"] < t < h13["start"] else ((-150, 150) if h14["start"] < t < bt["end"] else (-20, 20)))
    if t < h12["start"]:
        k = t - h11["start"]
        clock(img, 900, 1080, 3 + 55 / 60)
        paste_c(img, pill("3:55 PM", 60, WHITE, RED), 900, 1240, eob(k / 0.2), rot=4)
        paste_c(img, emoji("🥵", 90), 560, 1180, eob((k - 0.4) / 0.25))
    elif t < h13["start"]:
        k = t - h12["start"]
        paste_c(img, bubble([("SIR, BAS", INK), ("EK DIN AUR!", (40, 60, 170))], 52, tail="left"), 660, 1080, eob(k / 0.2))
        paste_c(img, emoji("🙏", 90), 940, 1250, eob((k - 0.3) / 0.25))
    elif t < h16["start"]:
        if t > rt - 0.15: paste_c(img, register45(t > jt - 0.1, False), 680, 1130, eob((t - rt + 0.15) / 0.25) * 0.95, rot=-3)
        if t > jt - 0.1 and t < h14["start"]: paste_c(img, glow_text("FEES JAMA HAI!", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 470, eob((t - jt + 0.1) / 0.2), rot=-3)
        if h14["start"] <= t < bt["start"]:
            k = t - h14["start"]
            paste_c(img, glow_text("KISNE BHARI?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 470, eob(k / 0.15), rot=-4 + 3 * math.sin(t * 20))
        if t >= bt["start"]:
            paste_c(img, glow_text("KISNE BHARI?!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 470, 1.0, rot=-4)
            stamp(img, "PAID!", 900, 900, t - bt["start"], (40, 150, 90), 8, 120)
    else:
        k = t - h16["start"]
        paste_c(img, register45(True, True), W / 2, 1110, 1.0 + 0.25 * eo(k / 0.4), rot=-3 * (1 - eo(k / 0.4)))
        dt_ = word_t(h16, "ek", h16["start"] + 2.2)
        if t > dt_ - 0.1:
            paste_c(img, glow_text("EK DOST?!", "Anton-Regular.ttf", 140, YEL, (200, 60, 120)), W / 2, 470, eob((t - dt_ + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🤔", 100), 140, 1450, eob((t - dt_) / 0.25))

def sc_win45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    (h17,) = L("win45")
    thela(img, 620, 1270, t, False, True)
    draw_char(img, "L", 920, 1070, t, "happy", 0.74, arms=(-140, 140), laugh=True)
    draw_char(img, "H", 230, 1110, t, "happy", 0.76, arms=(-20, 110), hold=hold_notes500)
    k = t - h17["start"]
    paste_c(img, pill("11 BAJE: 20 CUP - DONE", 48, WHITE, INK), W / 2, 240, eob(k / 0.2), rot=-2)
    paste_c(img, glow_text("+ Rs 500!", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 370, eob((k - 0.2) / 0.2), rot=3)
    at = word_t(h17, "aaj", h17["start"] + 1.3)
    if t > at - 0.1:
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 510, eob((t - at + 0.1) / 0.25), rot=-3)
        for j in range(8):
            q = ((t - at) * 0.8 + j * 0.13) % 1
            paste_c(img, emoji(["☕", "⭐"][j % 2], 56), 120 + j * 120, 600 + q * 300, 0.9, rot=q * 200)

def sc_cliff45(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    bt, h19, s20, ol = L("cliff45")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "H", 300, 1060, t, "n" if t < s20["start"] else "shock", 0.82, arms=(-20, 110) if t < s20["start"] else (-150, 110), hold=hold_phone)
    if t < h19["start"]:
        k = t - bt["start"]
        paste_c(img, emoji("📳", 110), 780, 640, eob(k / 0.15), rot=12 * math.sin(t * 40))
        paste_c(img, pill("RAAT 10 BAJE…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    else:
        rows = [("VOICE NOTE", INK)]
        if t > s20["start"] + 0.3: rows.append(("KAL SE MAIN COLLEGE", RED))
        if t > s20["start"] + 1.2: rows.append(("NAHI AAUNGI.", RED))
        paste_c(img, phone_card("SADIA", rows, h19["start"] + 0.2, t, (200, 60, 120), 600), 750, 540 + 41 * len(rows), 1.0 if t > h19["start"] + 0.25 else eob((t - h19["start"]) / 0.25), rot=3)
        if t > s20["start"] + 1.4 and t < ol["start"] + 0.5:
            kk = t - s20["start"] - 1.4
            paste_c(img, glow_text("KYUN?!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 300, eob(kk / 0.2), rot=-4)
            paste_c(img, emoji("💔", 100), 140, 640, eob((kk - 0.2) / 0.25))

SC.update({"hook45": sc_hook45, "window45": sc_window45, "bilal45": sc_bilal45, "shop45": sc_shop45, "paid45": sc_paid45,
           "win45": sc_win45, "cliff45": sc_cliff45})

# ======================= Day 46: Sadia Ka Raaz (clerk: fees paid by a girl in a blue kameez = Sadia used her own fees; Bilal's "paise double" app scam;
# Hamid's Rs 1,000 into a new "SADIA FEES" gullak; Sadia at night: "mera rishta pakka ho gaya"; viewer question 1 = baat karte / 2 = chup rehte)
def gullak46(img, x, y, sc, k=1.0):
    paste_c(img, gullak_img(0), x, y, sc * eob(k))
    paste_c(img, pill("SADIA FEES", int(40 * sc), (200, 60, 120), WHITE), x, y + 140 * sc, eob(k - 0.15), rot=-4)
def hold_phone_l46(img, x, y, sc): paste_c(img, phone_img(True), x - 190 * sc, y + 150 * sc, sc * 0.8, rot=12 + 6 * math.sin(T_NOW[0] * 10))

def sc_hook46(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (h0,) = L("hook46")
    draw_char(img, "H", 290, 1060, t, "shock", 0.84, arms=(-150, 110), hold=hold_phone)
    rows = [("VOICE NOTE", INK), ("KAL SE COLLEGE", RED), ("NAHI AAUNGI.", RED)]
    paste_c(img, phone_card("SADIA", rows, 0.0, t, (200, 60, 120), 560), 780, 640, eob((t - 1.3) / 0.25), rot=4)
    paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 780, 900, eob((t - 1.6) / 0.25), rot=-3)
    wt = word_t(h0, "meri", h0["start"] + 1.9)
    if t > wt - 0.1:
        paste_c(img, glow_text("MERI WAJAH SE?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 300, eob((t - wt + 0.1) / 0.2), rot=-4)
        paste_c(img, emoji("😰", 100), 140, 700, eob((t - wt) / 0.25))

def sc_window46(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_accounts45())
    h1, bt = L("window46")
    draw_char(img, "P", 540, 720, t, "n", 0.72, arms=(-20, 20))
    window_front45(img)
    draw_char(img, "H", 230, 1090, t, "det" if t < bt["start"] else "shock", 0.8, arms=(-20, 20) if t < bt["start"] else (-150, 150))
    k = t - h1["start"]
    paste_c(img, register45(True, True), 690, 1150, eob(k / 0.25) * 0.85, rot=-3)
    lt_ = word_t(h1, "ladki", h1["start"] + 1.8)
    if t > lt_ - 0.1 and t < bt["start"]:
        paste_c(img, bubble([("EK LADKI THI…", INK), ("NEELI KAMEEZ!", (40, 110, 200))], 50, tail="right"), 560, 320, eob((t - lt_ + 0.1) / 0.2))
    if t >= bt["start"]:
        stamp(img, "SADIA?!", W / 2, 330, t - bt["start"], (200, 60, 120), -6, 150)
        paste_c(img, emoji("😳", 100), 150, 700, eob((t - bt["start"]) / 0.2))

def sc_sadia46(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h3, s4, h5 = L("sadia46")
    draw_char(img, "S", 840, 1050, t, "sad" if t < h5["start"] else "n", 0.74, arms=(-20, 20))
    draw_char(img, "H", 240, 1060, t, "shock" if t < s4["start"] else ("sad" if t < h5["start"] else "det"), 0.78,
              arms=(-20, -150) if t < s4["start"] else ((-20, 20) if t < h5["start"] else (-20, 110)))
    if t < s4["start"]:
        k = t - h3["start"]
        paste_c(img, bubble([("TUMNE APNI FEES", INK), ("MUJHE DE DI?!", RED)], 50, tail="left"), 520, 330, eob(k / 0.2))
        paste_c(img, pill("Rs 12,000", 56, WHITE, RED), 540, 900, eob((k - 0.4) / 0.2), rot=4)
    elif t < h5["start"]:
        k = t - s4["start"]
        paste_c(img, bubble([("TUMHARI DEGREE PEHLE…", INK), ("MERI AGLE SAAL.", (200, 60, 120))], 48, tail="right"), 560, 330, eob(k / 0.2))
        paste_c(img, emoji("🎓", 110), 540, 900, eob((k - 0.3) / 0.25), rot=-8)
        paste_c(img, emoji("💗", 80), 980, 560, eob((k - 0.8) / 0.25))
    else:
        k = t - h5["start"]
        paste_c(img, glow_text("YEH QARZ HAI!", "Anton-Regular.ttf", 130, YEL, (255, 120, 40)), W / 2, 320, eob(k / 0.2), rot=-3)
        paste_c(img, pill("WAPAS KARUNGA • PAKKA", 48, WHITE, INK), W / 2, 470, eob((k - 0.3) / 0.2), rot=3)
        paste_c(img, emoji("✊", 100), 540, 900, eob((k - 0.5) / 0.25))

def sc_bilal46(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l6, h7, bt, l9 = L("bilal46")
    thela(img, 560, 1300, t, False, True)
    bx = lerp(1350, 830, eo((t - l6["start"] + 0.2) / 0.45))
    draw_char(img, "L", bx, 1060, t, "happy" if t < h7["start"] else ("shock" if t < l9["start"] else "sad"), 0.8,
              arms=(-150, 20), hold=hold_phone_l46)
    draw_char(img, "H", 230, 1060, t, "n" if t < h7["start"] else "det", 0.78, arms=(-20, 20) if t < h7["start"] else (-150, 20))
    if t < h7["start"]:
        k = t - l6["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 820, 180, eob(k / 0.2), rot=3)
        paste_c(img, phone_card("PAISE DOUBLE APP", [("Rs 500 = Rs 1,000", (40, 150, 90)), ("SIRF 1 GHANTA!", INK)], l6["start"], t, (40, 150, 90), 560), 560, 470, eob((k - 0.2) / 0.25), rot=-3)
        paste_c(img, emoji("🤑", 90), 960, 700, eob((k - 0.6) / 0.25))
    elif t < bt["start"]:
        k = t - h7["start"]
        stamp(img, "FRAUD!", W / 2, 360, k, RED, -6, 160)
        paste_c(img, emoji("🚨", 100), 160, 640, eob((k - 0.2) / 0.25), rot=10 * math.sin(t * 20))
    else:
        k = t - bt["start"]
        paste_c(img, phone_card("PAISE DOUBLE APP", [("APP NOT FOUND", RED), ("Rs 500 GAYAB", RED)], bt["start"], t, (90, 90, 100), 560), 560, 470, 1.0, rot=-3 + 2 * math.sin(t * 30) * (k < 0.4))
        if t >= l9["start"]:
            kk = t - l9["start"]
            for j in range(4): paste_c(img, emoji("😭" if j % 2 else "💸", 70), 600 + j * 110, 760 + 20 * math.sin(t * 9 + j), eob((kk - 0.3 - j * 0.08) / 0.2))
            paste_c(img, emoji("🤦", 100), 170, 640, eob((kk - 0.2) / 0.25))

def sc_gullak46(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h10, h11 = L("gullak46")
    thela(img, 600, 1290, t, False, True)
    draw_char(img, "H", 250, 1070, t, "det" if t < h11["start"] else "happy", 0.78, arms=(-20, 110), hold=hold_notes1000 if t < h10["start"] + 1.2 else None)
    k = t - h10["start"]
    paste_c(img, pill("JEB: Rs 1,000", 54, WHITE, GRN), 780, 260, eob(k / 0.2), rot=3)
    gullak46(img, 780, 700, 1.3, (k - 0.6) / 0.3)
    if k > 1.2:
        q = min(1, (k - 1.2) / 0.5)
        if q < 1: paste_c(img, notes_img(1000, 180), lerp(420, 780, q), lerp(820, 600, q), 0.6 * (1 - 0.4 * q), rot=-10)
    if t >= h11["start"]:
        kk = t - h11["start"]
        paste_c(img, glow_text("ROZ KA AADHA!", "Anton-Regular.ttf", 120, YEL, (200, 60, 120)), W / 2, 400, eob(kk / 0.2), rot=-3)
        for j in range(3): paste_c(img, emoji("🪙", 60), 780 + (j - 1) * 70, lerp(480, 600, ((t * 1.2 + j * 0.33) % 1)), 0.9)

def sc_cliff46(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    h12, s13, h14, ol = L("cliff46")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "H", 300, 1060, t, "n" if t < s13["start"] else "shock", 0.82, arms=(-20, 110) if t < s13["start"] else (-150, 110), hold=hold_phone)
    if t < s13["start"]:
        k = t - h12["start"]
        paste_c(img, emoji("📳", 110), 780, 640, eob(k / 0.15), rot=12 * math.sin(t * 40))
        paste_c(img, pill("RAAT 11 BAJE…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, phone_card("SADIA", [("CALLING…", INK)], h12["start"], t, (200, 60, 120), 460), 780, 820, eob((k - 0.3) / 0.25), rot=4)
    elif t < h14["start"]:
        k = t - s13["start"]
        paste_c(img, phone_card("SADIA", [("CALLING…", INK)], h12["start"], t, (200, 60, 120), 460), 780, 820, 1.0, rot=4)
        rt = word_t(s13, "rishta", s13["start"] + 0.9)
        if t > rt - 0.1:
            paste_c(img, glow_text("RISHTA PAKKA?!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 330, eob((t - rt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("💔", 110), 150, 640, eob((t - rt) / 0.25))
            paste_c(img, emoji("💍", 100), 930, 600, eob((t - rt - 0.2) / 0.25), rot=-10)
    elif t < ol["start"] - 0.1:
        k = t - h14["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        bt_ = word_t(h14, "baat", h14["start"] + 1.4); ct = word_t(h14, "chup", h14["start"] + 2.4)
        if t > bt_ - 0.1: paste_c(img, pill("1  BAAT KARTE", 70, (40, 150, 90), WHITE), W / 2, 560, eob((t - bt_ + 0.1) / 0.2), rot=-2)
        if t > ct - 0.1: paste_c(img, pill("2  CHUP REHTE", 70, RED, WHITE), W / 2, 720, eob((t - ct + 0.1) / 0.2), rot=2)
        cm = word_t(h14, "comment", h14["start"] + 3.6)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook46": sc_hook46, "window46": sc_window46, "sadia46": sc_sadia46, "bilal46": sc_bilal46, "gullak46": sc_gullak46, "cliff46": sc_cliff46})

# ======================= Day 47: Dubai Wala Rishta (Sadia's rishta = "Dubai wala Faraz"; Bilal recognises him as the "paise double" app guy who took his Rs 500;
# Hamid warns Rasheed Sahab in his daftar - "chai wala mujhe rishte sikhayega?" (whole office laughs); Bilal shows the app ad = same face -> "rishta khatam!";
# cliffhanger: Faraz's threat "kal tera thela nahi bachega!"; viewer question 1 = police bulate / 2 = khud nipatte)
@lru_cache(None)
def faraz_card47(ad=False):
    """Phone photo of 'Faraz' (original character, built on the trickster head J): rishta photo (Dubai towers) or the scam app's ad."""
    w_, h_ = 460, 600
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=50, fill=(25, 25, 32), outline=INK, width=8)
    scr = Image.new("RGBA", (w_ - 60, h_ - 150), (0, 0, 0, 255)); sd = ImageDraw.Draw(scr)
    sw, sh = scr.size
    if ad:
        sd.rectangle([0, 0, sw, sh], fill=(30, 150, 90))
        for k in range(6): sd.ellipse([20 + k * 64, sh - 90 - (k % 2) * 30, 60 + k * 64, sh - 50 - (k % 2) * 30], fill=(250, 210, 60), outline=INK, width=3)
    else:
        for y_ in range(sh): sd.line([(0, y_), (sw, y_)], fill=(int(250 - y_ * 0.25), int(170 + y_ * 0.05), int(110 + y_ * 0.2)))
        for k, (x0, ht) in enumerate(((10, 260), (80, 330), (170, 230), (250, 380), (330, 280))):
            sd.rectangle([x0, sh - ht, x0 + 60, sh], fill=(70, 80, 120), outline=INK, width=3)
            for r_ in range(sh - ht + 20, sh - 10, 34): sd.rectangle([x0 + 14, r_, x0 + 24, r_ + 12], fill=(255, 220, 120))
        sd.polygon([(250 + 30, sh - 380), (250 + 20, sh - 430), (250 + 40, sh - 430)], fill=(70, 80, 120))
    hd = head("J", "open", 0, "n")
    sc_ = 300 / hd.width; hd = hd.resize((int(hd.width * sc_), int(hd.height * sc_)), Image.LANCZOS)
    tor = Image.new("RGBA", (sw, sh), (0, 0, 0, 0)); td = ImageDraw.Draw(tor)
    td.rounded_rectangle([sw / 2 - 130, sh - 120, sw / 2 + 130, sh + 60], radius=60, fill=(20, 20, 26), outline=INK, width=5)   # black suit
    td.polygon([(sw / 2 - 30, sh - 120), (sw / 2 + 30, sh - 120), (sw / 2, sh - 60)], fill=WHITE)
    td.line([(sw / 2 - 60, sh - 112), (sw / 2, sh - 70), (sw / 2 + 60, sh - 112)], fill=(240, 200, 60), width=6)   # gold chain
    scr.alpha_composite(tor)
    scr.alpha_composite(hd, (int(sw / 2 - hd.width / 2), int(sh - 120 - hd.height * 0.86)))
    if ad:
        sd = ImageDraw.Draw(scr)
        sd.rounded_rectangle([20, 14, sw - 20, 70], radius=14, fill=WHITE, outline=INK, width=4)
        sd.text((sw / 2, 42), "Rs 500 = Rs 1,000!", font=fnt("Poppins-Black.ttf", 30), fill=(30, 130, 70), anchor="mm")
    fr.alpha_composite(scr, (30, 100))
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle([30, 24, w_ - 31, 84], radius=16, fill=(40, 150, 90) if ad else (200, 60, 120))
    d.text((w_ / 2, 54), "PAISE DOUBLE APP" if ad else "RISHTA • FARAZ", font=fnt("Poppins-Black.ttf", 30), fill=WHITE, anchor="mm")
    d.rounded_rectangle([w_ / 2 - 40, h_ - 38, w_ / 2 + 40, h_ - 26], radius=6, fill=(90, 90, 100))
    return fr

def sc_hook47(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (h0,) = L("hook47")
    draw_char(img, "H", 290, 1060, t, "shock", 0.84, arms=(-150, 110), hold=hold_phone)
    paste_c(img, faraz_card47(False), 790, 700, 0.95 * eob((t - 1.3) / 0.25), rot=4)
    ft = word_t(h0, "fraud", h0["start"] + 2.2)
    if t > ft - 0.1:
        paste_c(img, glow_text("FRAUD?!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 260, eob((t - ft + 0.1) / 0.2), rot=-4)
        paste_c(img, emoji("😨", 100), 140, 700, eob((t - ft) / 0.25))

def sc_photo47(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h1, l2, bt, l4 = L("photo47")
    thela(img, 560, 1300, t, False, True)
    bx = lerp(1350, 840, eo((t - l2["start"] + 0.3) / 0.4))
    draw_char(img, "L", bx, 1060, t, "shock" if t < l4["start"] else "sad", 0.8, arms=(-150, 20) if t < bt["start"] else (-150, 150))
    draw_char(img, "H", 230, 1060, t, "n" if t < l2["start"] else "shock", 0.78, arms=(-20, 110), hold=hold_phone)
    if t < l2["start"]:
        k = t - h1["start"]
        paste_c(img, faraz_card47(False), W / 2 + 60, 560, eob(k / 0.25), rot=-3)
        paste_c(img, pill("SADIA KA RISHTA", 44, WHITE, (200, 60, 120)), W / 2 + 60, 200, eob((k - 0.2) / 0.2), rot=3)
        dt_ = word_t(h1, "dubai", h1["start"] + 1.5)
        if t > dt_ - 0.1: paste_c(img, pill("DUBAI WALA • FARAZ", 46, WHITE, INK), W / 2 + 60, 920, eob((t - dt_ + 0.1) / 0.2), rot=-2)
    elif t < bt["start"]:
        k = t - l2["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 830, 180, eob(k / 0.2), rot=3)
        paste_c(img, faraz_card47(False), 330, 560, 0.72, rot=-5)
        paste_c(img, faraz_card47(True), 760, 560, 0.72 * eob((k - 0.5) / 0.25), rot=5)
        if k > 0.9: paste_c(img, glow_text("=", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), 545, 560, eob((k - 0.9) / 0.2))
    else:
        paste_c(img, faraz_card47(False), 330, 560, 0.72, rot=-5)
        paste_c(img, faraz_card47(True), 760, 560, 0.72, rot=5)
        stamp(img, "SCAMMER!", W / 2, 560, t - bt["start"], RED, -8, 170)
        if t >= l4["start"]:
            kk = t - l4["start"]
            paste_c(img, bubble([("MERE Rs 500", RED), ("ISI NE KHAAYE!", INK)], 50, tail="right"), 700, 960, eob(kk / 0.2))
            for j in range(3): paste_c(img, emoji("😭" if j % 2 else "💸", 70), 760 + j * 110, 200 + 20 * math.sin(t * 9 + j), eob((kk - 0.3 - j * 0.08) / 0.2))

def sc_daftar47(img, t, lt):
    T_NOW[0] = t
    h5, h6, f7, bt = L("daftar47")
    img.alpha_composite(bg_daftar())
    clock(img, 290, 260, 11.0)
    angry = t >= f7["start"]
    draw_char(img, "F", 800, 960, t, "det" if angry else "n", 0.8, arms=(-20, 20) if t < f7["start"] else (-150, 20))
    desk(img)
    hx = lerp(-200, 330, eo((t - h5["start"]) / 0.9))
    draw_char(img, "H", hx, 1140, t, "sad" if t >= bt["start"] else ("det" if t >= h6["start"] else "n"), 0.74, arms=(-20, 110), hold=hold_tray20)
    if t < h6["start"]:
        k = t - h5["start"]
        paste_c(img, pill("RASHEED SAHAB • SADIA KE ABBU", 40, WHITE, INK), W / 2, 190, eob(k / 0.2), rot=-2)
        paste_c(img, pill("11 BAJE • 20 CHAI", 44, WHITE, (40, 150, 90)), W / 2, 300, eob((k - 0.3) / 0.2), rot=2)
    elif t < f7["start"]:
        k = t - h6["start"]
        paste_c(img, bubble([("UNCLE… YEH LADKA", INK), ("FRAUD HAI!", RED)], 54, tail="left"), 470, 420, eob(k / 0.2))
    elif t < bt["start"]:
        k = t - f7["start"]
        paste_c(img, bubble([("CHAI WALA MUJHE", INK), ("RISHTE SIKHAYEGA?", RED)], 50, tail="right"), 620, 420, eob(k / 0.2))
        paste_c(img, emoji("😡", 90), 980, 640, eob((k - 0.3) / 0.25), rot=8 * math.sin(t * 20))
    else:
        k = t - bt["start"]
        stamp(img, "BEIZZATI!", W / 2, 420, k, RED, -6, 150)
        for j, (x_, y_) in enumerate(((150, 620), (960, 600), (560, 700), (300, 820))):
            paste_c(img, emoji("😂", 80), x_, y_ + 15 * math.sin(t * 12 + j), eob((k - 0.05 - j * 0.06) / 0.15))
        paste_c(img, pill("HA HA HA!", 44, YEL, INK), W / 2, 580, eob((k - 0.1) / 0.15), rot=4)

def sc_proof47(img, t, lt):
    T_NOW[0] = t
    l9, f10, f11 = L("proof47")
    img.alpha_composite(bg_daftar())
    clock(img, 290, 260, 11.0)
    done = t >= f11["start"]
    draw_char(img, "F", 800, 960, t, "shock" if t < f11["start"] else "det", 0.8, arms=(-150, 150) if t >= f10["start"] and not done else (-20, 20))
    desk(img)
    lx = lerp(1350, 900, eo((t - l9["start"] + 0.3) / 0.4))
    draw_char(img, "L", lx, 1140, t, "happy" if done else "shock", 0.72, arms=(-150, 20), hold=hold_phone_l46)
    draw_char(img, "H", 300, 1140, t, "happy" if done else "det", 0.74, arms=(-20, 110), hold=hold_tray20)
    if t < f10["start"]:
        k = t - l9["start"]
        paste_c(img, faraz_card47(True), W / 2, 560, 0.85 * eob(k / 0.25), rot=-3)
        paste_c(img, pill("SABOOT: APP KA AD", 44, WHITE, RED), W / 2, 180, eob((k - 0.2) / 0.2), rot=3)
    elif t < f11["start"]:
        k = t - f10["start"]
        paste_c(img, faraz_card47(True), W / 2, 600, 0.75, rot=-3)
        paste_c(img, glow_text("FARAZ HI HAI!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 230, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("😳", 100), 180, 620, eob((k - 0.2) / 0.25))
    else:
        k = t - f11["start"]
        stamp(img, "RISHTA KHATAM!", W / 2, 360, k, GRN, -6, 130)
        st = word_t(f11, "shukriya", f11["start"] + 2.4)
        if t > st - 0.1:
            paste_c(img, bubble([("BETA… SHUKRIYA.", (40, 140, 80))], 54, tail="right"), 640, 560, eob((t - st + 0.1) / 0.2))
            paste_c(img, emoji("🙏", 90), 180, 640, eob((t - st) / 0.25))

def sc_cliff47(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    h12, h13, ol = L("cliff47")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "H", 300, 1060, t, "shock" if t > h12["start"] + 1.4 else "n", 0.82, arms=(-150, 110) if t > h12["start"] + 1.4 else (-20, 110), hold=hold_phone)
    if t < h13["start"]:
        k = t - h12["start"]
        paste_c(img, pill("RAAT 11 BAJE…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        rows = [("NEW MESSAGE", INK)]
        if k > 1.3: rows.append(("KAL TERA THELA", RED))
        if k > 2.2: rows.append(("NAHI BACHEGA!", RED))
        paste_c(img, phone_card("FARAZ", rows, h12["start"], t, (20, 20, 26), 580), 750, 560 + 41 * len(rows), eob(k / 0.25), rot=3)
        if k > 2.4:
            paste_c(img, glow_text("DHAMKI!", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 360, eob((k - 2.4) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("⚠️", 100), 150, 660, eob((k - 2.5) / 0.25))
    elif t < ol["start"] - 0.1:
        k = t - h13["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        pt = word_t(h13, "police", h13["start"] + 1.2); ct = word_t(h13, "khud", h13["start"] + 2.2)
        if t > pt - 0.1: paste_c(img, pill("1  POLICE BULATE", 70, (40, 110, 200), WHITE), W / 2, 560, eob((t - pt + 0.1) / 0.2), rot=-2)
        if t > ct - 0.1: paste_c(img, pill("2  KHUD NIPATTE", 70, RED, WHITE), W / 2, 720, eob((t - ct + 0.1) / 0.2), rot=2)
        cm = word_t(h13, "comment", h13["start"] + 3.6)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook47": sc_hook47, "photo47": sc_photo47, "daftar47": sc_daftar47, "proof47": sc_proof47, "cliff47": sc_cliff47})

# ======================= Day 48: Thela Bik Gaya (a fake "committee" truck hauls the thela away; the "wardi wala" says it is already SOLD -
# Bilal sold it for Rs 2,000 ("aadhe tumhare!"); the truck's COMMITTEE sticker peels off -> FARAZ TRADERS; Sadia films it live, "police aa rahi hai",
# the fake crew runs, Rs 2,000 stays with Bilal -> Sadia fees gullak; cliffhanger: thane se call - Faraz filed a chori ka case;
# viewer question 1 = Bilal ko maaf karte / 2 = naraz hote)
@lru_cache(None)
def fake_truck48(peel=0.0):
    """Faraz's fake committee pickup: same orange truck, but the COMMITTEE sticker peels off to show FARAZ TRADERS underneath."""
    im = committee_truck().copy(); d = ImageDraw.Draw(im)
    d.rectangle([30, 160, 330, 220], fill=(20, 20, 26), outline=INK, width=4)
    d.text((180, 190), "FARAZ TRADERS", font=fnt("Anton-Regular.ttf", 36), fill=(240, 200, 60), anchor="mm")
    if peel < 1:
        cut = int(30 + 300 * peel)
        st = Image.new("RGBA", (300, 60), (250, 245, 230, 255)); sd = ImageDraw.Draw(st)
        sd.rectangle([0, 0, 299, 59], outline=INK, width=4)
        sd.text((150, 30), "COMMITTEE", font=fnt("Anton-Regular.ttf", 40), fill=RED, anchor="mm")
        st = st.crop((cut - 30, 0, 300, 60))
        im.alpha_composite(st, (cut, 160))
        if peel > 0:   # curled flap
            d.polygon([(cut, 160), (cut, 220), (cut - 40, 200), (cut - 30, 150)], fill=(230, 225, 210), outline=INK)
    return im
def truck48_at(img, x, y, t, peel=0.0, sc=1.0):
    paste_c(img, fake_truck48(round(peel, 2)), x, y, sc)
    fl = (t * 3) % 1 < 0.5
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x + 150 * sc - 160, y - 150 * sc - 160, x + 150 * sc + 160, y - 150 * sc + 160], fill=((255, 120, 30, 110) if fl else (230, 40, 50, 90)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(50)))
def hold_notes2000_l(img, x, y, sc): paste_c(img, notes_img(2000, 200), x - 130 * sc, y + 200 * sc, sc * 0.9, rot=8 + 5 * math.sin(T_NOW[0] * 9))
def hold_rec48(img, x, y, sc):
    paste_c(img, phone_img(True), x - 150 * sc, y + 60 * sc, sc * 0.85, rot=8)
    if (T_NOW[0] * 2) % 1 < 0.6:
        d = ImageDraw.Draw(img); cx_, cy_ = x - 150 * sc, y - 40 * sc
        d.ellipse([cx_ - 16, cy_ - 16, cx_ + 16, cy_ + 16], fill=(230, 30, 40), outline=WHITE, width=3)

def sc_hook48(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    (h0,) = L("hook48")
    tx = 700
    truck48_at(img, tx, 1080, t)
    cx_ = 560 + lerp(0, 160, eo((t - 0.6) / 2.0))
    thela(img, cx_, 1290, t, False, False)
    d = ImageDraw.Draw(img); d.line([(tx - 280, 900), (cx_ + 120, 1180)], fill=INK, width=8)
    draw_char(img, "H", 200, 1080, t, "shock", 0.8, arms=(-150, -150 + 20 * math.sin(t * 10)))
    tt = word_t(h0, "truck", h0["start"] + 1.4)
    if t > tt - 0.1:
        paste_c(img, glow_text("MERA THELA!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 300, eob((t - tt + 0.1) / 0.2), rot=-4)
        paste_c(img, emoji("😱", 100), 160, 640, eob((t - tt) / 0.25))

def sc_truck48(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h1, h2, bt = L("truck48")
    truck48_at(img, 860, 1060, t)
    thela(img, 640, 1300, t, False, False)
    draw_char(img, "X", 760, 1060, t, "det" if t < bt["start"] else "happy", 0.78, arms=(-20, -150) if t >= h2["start"] else (-20, 20))
    draw_char(img, "H", 230, 1080, t, "det" if t < h2["start"] else "shock", 0.8, arms=(-150, 20) if t < h2["start"] else (-150, 150))
    if t < h2["start"]:
        k = t - h1["start"]
        paste_c(img, bubble([("RUKO! YEH MERA THELA HAI…", INK), ("PERMIT HAI!", (40, 140, 80))], 46, tail="left"), 560, 320, eob(k / 0.2))
        paste_c(img, pill("PERMIT: OK", 54, WHITE, (40, 140, 80)), 280, 640, eob((k - 0.5) / 0.2), rot=-6)
    elif t < bt["start"]:
        k = t - h2["start"]
        paste_c(img, pill("'COMMITTEE' WALA", 42, WHITE, INK), 760, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("THELA TOH", INK), ("BIK CHUKA HAI!", RED)], 54, tail="right"), 620, 400, eob((k - 0.2) / 0.2))
    else:
        k = t - bt["start"]
        stamp(img, "BIK GAYA?!", W / 2, 380, k, RED, -6, 170)
        paste_c(img, emoji("😳", 110), 230, 660, eob((k - 0.1) / 0.2))

def sc_bilal48(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    l4, h5, l6 = L("bilal48")
    thela(img, 560, 1300, t, False, False)
    bx = lerp(1350, 830, eo((t - l4["start"] + 0.3) / 0.4))
    draw_char(img, "L", bx, 1060, t, "sad" if t < l6["start"] else "happy", 0.8, arms=(-150, 20), hold=hold_notes2000_l, laugh=t >= l6["start"])
    draw_char(img, "H", 230, 1060, t, "shock" if t < h5["start"] else "det", 0.78, arms=(-20, 20) if t < h5["start"] else (-150, 150))
    if t < h5["start"]:
        k = t - l4["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 820, 180, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("DO HAZAAR MEIN", INK), ("BECH DIYA!", RED)], 54, tail="right"), 600, 380, eob((k - 0.2) / 0.2))
        paste_c(img, emoji("😬", 90), 980, 640, eob((k - 0.5) / 0.25))
    elif t < l6["start"]:
        k = t - h5["start"]
        paste_c(img, glow_text("THELA MERA HAI!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 330, eob(k / 0.2), rot=-3 + 2 * math.sin(t * 25))
        paste_c(img, emoji("😡", 110), 230, 620, eob((k - 0.1) / 0.2), rot=8 * math.sin(t * 20))
    else:
        k = t - l6["start"]
        paste_c(img, bubble([("ISI LIYE TOH…", INK), ("AADHE TUMHARE!", (40, 140, 80))], 54, tail="right"), 600, 330, eob(k / 0.2))
        paste_c(img, pill("Rs 1,000 + Rs 1,000", 48, WHITE, (40, 150, 90)), W / 2, 560, eob((k - 0.4) / 0.2), rot=3)
        paste_c(img, emoji("🤦", 110), 230, 620, eob((k - 0.7) / 0.25))
        paste_c(img, emoji("😂", 80), 980, 680, eob((k - 0.9) / 0.25))

def sc_reveal48(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h7, bt, s9 = L("reveal48")
    ft = word_t(h7, "faraz", h7["start"] + 2.2)
    peel = eo((t - (ft - 0.6)) / 0.6)
    run = t > s9["start"] + 0.9
    truck48_at(img, 640 - 150, 900, t, peel, 1.55)
    if t < s9["start"]:
        draw_char(img, "H", 200, 1120, t, "det" if t < ft else "shock", 0.74, arms=(-20, -150) if t < ft else (-150, 150))
        k = t - h7["start"]
        paste_c(img, pill("PHIR GHAUR SE DEKHA…", 46, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        if t > ft - 0.1:
            paste_c(img, glow_text("FARAZ KA TRUCK!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 340, eob((t - ft + 0.1) / 0.2), rot=-3)
        if t >= bt["start"]:
            stamp(img, "NAQLI COMMITTEE!", W / 2, 600, t - bt["start"], RED, -6, 110)
    else:
        k = t - s9["start"]
        draw_char(img, "X", lerp(820, 1400, eo((k - 1.0) / 0.8)), 1080, t, "shock", 0.74, arms=(-150, 150))
        draw_char(img, "S", lerp(-200, 330, eo(k / 0.4)), 1080, t, "det", 0.76, arms=(-150, 20), hold=hold_rec48)
        paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 380, 200, eob(k / 0.2), rot=-3)
        paste_c(img, pill("REC • LIVE", 54, WHITE, (230, 30, 40)), 380, 330, eob((k - 0.2) / 0.2) * (1 + 0.04 * math.sin(t * 10)), rot=2)
        pt = word_t(s9, "police", s9["start"] + 1.1)
        if t > pt - 0.1:
            paste_c(img, glow_text("POLICE!", "Anton-Regular.ttf", 150, YEL, (40, 110, 200)), 740, 560, eob((t - pt + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("🚓", 100), 900, 700, eob((t - pt) / 0.25))

def sc_win48(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    h10, h11 = L("win48")
    k0 = t - h10["start"]
    if k0 < 1.6: truck48_at(img, lerp(860, 1500, eo(k0 / 1.4)), 1060, t, 1.0)
    thela(img, 560, 1300, t, False, True)
    if t < h11["start"]:
        draw_char(img, "L", 830, 1060, t, "happy", 0.8, arms=(-150, 20), hold=hold_notes2000_l, laugh=True)
        draw_char(img, "H", 230, 1060, t, "happy", 0.78, arms=(-20, 110))
        paste_c(img, glow_text("BHAAG GAYE!", "Anton-Regular.ttf", 140, YEL, (255, 120, 40)), W / 2, 300, eob(k0 / 0.2), rot=-3)
        for j in range(3): paste_c(img, emoji("💨", 80), 1010 + j * 20, 1200 + j * 50, eob((k0 - 0.2 - j * 0.1) / 0.2))
        pt = word_t(h10, "do", h10["start"] + 1.6)
        if t > pt - 0.1: paste_c(img, pill("Rs 2,000 BILAL KE PAAS", 46, WHITE, (40, 150, 90)), W / 2, 460, eob((t - pt + 0.1) / 0.2), rot=3)
    else:
        k = t - h11["start"]
        draw_char(img, "L", 860, 1060, t, "happy", 0.78, arms=(-20, 20))
        draw_char(img, "H", 230, 1060, t, "det" if k < 1.0 else "happy", 0.78, arms=(-20, 110), hold=hold_notes1000 if False else None)
        gullak46(img, 560, 640, 1.3, (k - 0.1) / 0.3)
        q = min(1, max(0, (k - 0.6) / 0.6))
        if q < 1: paste_c(img, notes_img(2000, 180), lerp(840, 560, q), lerp(900, 600, q), 0.7 * (1 - 0.4 * q), rot=-10)
        if k > 1.2:
            paste_c(img, pill("GULLAK: Rs 3,000 / 12,000", 50, WHITE, (200, 60, 120)), W / 2, 260, eob((k - 1.2) / 0.2), rot=-2)
            paste_c(img, emoji("💗", 80), 860, 500, eob((k - 1.4) / 0.25))

def sc_cliff48(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    h12, h13, ol = L("cliff48")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    shock = t > h12["start"] + 1.6
    draw_char(img, "H", 300, 1060, t, "shock" if shock else "n", 0.82, arms=(-150, 110) if shock else (-20, 110), hold=hold_phone)
    if t < h13["start"]:
        k = t - h12["start"]
        paste_c(img, pill("RAAT KO…", 52, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        rows = [("CALLING…", INK)]
        if k > 1.5: rows.append(("FARAZ NE CASE", RED))
        if k > 2.3: rows.append(("KAR DIYA: CHORI!", RED))
        paste_c(img, phone_card("THANA 🚓" if False else "THANA", rows, h12["start"], t, (40, 70, 140), 580), 750, 560 + 41 * len(rows), eob(k / 0.25), rot=3)
        if k > 2.4:
            paste_c(img, glow_text("CHORI KA CASE?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 360, eob((k - 2.4) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("🚨", 100), 150, 660, eob((k - 2.5) / 0.25), rot=10 * math.sin(t * 12))
    elif t < ol["start"] - 0.1:
        k = t - h13["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        mt = word_t(h13, "maaf", h13["start"] + 1.6); nt = word_t(h13, "naraz", h13["start"] + 2.6)
        if t > mt - 0.1: paste_c(img, pill("1  BILAL KO MAAF", 70, (40, 150, 90), WHITE), W / 2, 560, eob((t - mt + 0.1) / 0.2), rot=-2)
        if t > nt - 0.1: paste_c(img, pill("2  NARAZ HOTE", 70, RED, WHITE), W / 2, 720, eob((t - nt + 0.1) / 0.2), rot=2)
        cm = word_t(h13, "comment", h13["start"] + 4.2)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook48": sc_hook48, "truck48": sc_truck48, "bilal48": sc_bilal48, "reveal48": sc_reveal48, "win48": sc_win48, "cliff48": sc_cliff48})

# ======================= Day 49: Thane Mein Hamid (Faraz's false chori case: the thanedar grills Hamid while Faraz smirks; Bilal blurts
# "paise toh maine liye the!" -> "dono ko andar karo!"; Sadia shows her live video of the naqli committee truck -> "Faraz ko pakdo!";
# Faraz goes behind bars; cliffhanger: the video went viral and Abbu saw it - "thane mein? kal hi Lahore wapas aao!";
# viewer question 1 = Abbu ko sach batate / 2 = chup rehte)
FARAZ_ON = [False]
@lru_cache(None)
def faraz_torso49():
    """Faraz's look from his Day 47 photo: black suit, white shirt, gold chain (head = J with dark glasses)."""
    s = SS; w, h = 440 * s, 440 * s; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([60 * s, 50 * s, w - 60 * s, h + 80 * s], radius=130 * s, fill=(26, 26, 34), outline=INK, width=7 * s)
    d.polygon([(w / 2 - 60 * s, 50 * s), (w / 2, 220 * s), (w / 2 + 60 * s, 50 * s)], fill=(245, 245, 240), outline=INK)
    d.polygon([(w / 2 - 40 * s, 50 * s), (w / 2, 100 * s), (w / 2 + 40 * s, 50 * s)], fill=SKIN["J"], outline=INK)
    for sx in (-1, 1): d.line([(w / 2 + sx * 62 * s, 55 * s), (w / 2 + sx * 10 * s, 230 * s)], fill=(60, 60, 75), width=8 * s)   # lapels
    d.arc([w / 2 - 50 * s, 40 * s, w / 2 + 50 * s, 150 * s], 20, 160, fill=(240, 200, 60), width=8 * s)   # gold chain
    return ssf(im)
_torso0_49 = torso
def torso(who):
    return faraz_torso49() if (who == "J" and FARAZ_ON[0]) else _torso0_49(who)
def draw_faraz(img, x, y, t, mood="n", sc=0.8, arms=(-15, 15), hold=None):
    FARAZ_ON[0] = True
    try: draw_char(img, "J", x, y, t, mood, sc, arms=arms, hold=hold)
    finally: FARAZ_ON[0] = False

@lru_cache(None)
def bg_thana49():
    """Police station room (original): pale green wall, notice board, lock-up on the left, blue THANA sign."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 255)); d = ImageDraw.Draw(im)
    d.rectangle([0, 0, W, 1180], fill=(176, 200, 184)); d.rectangle([0, 1180, W, H], fill=(120, 104, 96))
    for k in range(0, W, 120): d.line([(k, 1180), (k - 200, H)], fill=(104, 90, 84), width=4)
    d.rectangle([0, 900, W, 1180], fill=(150, 176, 160))   # dado band
    d.line([(0, 900), (W, 900)], fill=INK, width=5)
    d.rectangle([30, 380, 360, 1180], fill=(40, 40, 52), outline=INK, width=10)   # lock-up (bars drawn on top by lockup49)
    d.rounded_rectangle([360, 210, 720, 300], radius=14, fill=(40, 60, 120), outline=INK, width=6)
    d.text((540, 255), "THANA • SADDAR", font=fnt("Anton-Regular.ttf", 52), fill=WHITE, anchor="mm")
    d.rectangle([780, 380, 1040, 700], fill=(200, 160, 110), outline=INK, width=7)   # notice board
    for j, (x0, y0, c) in enumerate(((800, 400, (250, 250, 240)), (910, 410, (255, 230, 150)), (810, 540, (230, 240, 255)), (920, 560, (250, 250, 240)))):
        d.rectangle([x0, y0, x0 + 100, y0 + 120], fill=c, outline=INK, width=3)
        for r_ in range(4): d.line([(x0 + 12, y0 + 22 + r_ * 24), (x0 + 88, y0 + 22 + r_ * 24)], fill=(150, 150, 160), width=4)
    return im
def lockup49(img, x0=30, x1=360, y0=380, y1=1180):
    d = ImageDraw.Draw(img)
    for x in range(x0 + 30, x1, 46): d.rectangle([x - 7, y0, x + 7, y1], fill=(120, 124, 135), outline=INK, width=3)
    for y in (y0 + 10, (y0 + y1) // 2, y1 - 30): d.rectangle([x0, y - 10, x1, y + 10], fill=(110, 114, 125), outline=INK, width=3)
def desk49(img):
    d = ImageDraw.Draw(img)
    d.rectangle([330, 1150, 760, 1200], fill=(120, 78, 46), outline=INK, width=7); d.rectangle([350, 1200, 740, 1430], fill=(140, 92, 56), outline=INK, width=7)
    d.rectangle([380, 1095, 560, 1150], fill=(240, 220, 160), outline=INK, width=4)   # file
    d.text((470, 1122), "FIR", font=fnt("Anton-Regular.ttf", 36), fill=RED, anchor="mm")
    d.rectangle([600, 1110, 700, 1150], fill=(60, 60, 70), outline=INK, width=4)   # stamp pad
def thana_base(img, t, red=False):
    img.alpha_composite(bg_thana49()); fan(img, 560, 120, t, (220, 225, 230))
    if red: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 35 + int(25 * math.sin(t * 6)))))
@lru_cache(None)
def video_card49():
    """Sadia's phone: the live video of the 'committee' truck with FARAZ TRADERS showing."""
    w_, h_ = 520, 720
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=50, fill=(25, 25, 32), outline=INK, width=8)
    scr = grad((120, 180, 230), (230, 220, 190), h_ - 160).crop((0, 0, w_ - 60, h_ - 160))
    sd = ImageDraw.Draw(scr); sd.rectangle([0, scr.height - 150, scr.width, scr.height], fill=(130, 130, 135))
    tr = fake_truck48(1.0); r = (scr.width - 20) / tr.width
    tr = tr.resize((int(tr.width * r), int(tr.height * r)), Image.LANCZOS); scr.alpha_composite(tr, (10, scr.height - 40 - tr.height))
    sd.rounded_rectangle([16, 16, 196, 66], radius=12, fill=(230, 30, 40)); sd.text((106, 41), "● LIVE", font=fnt("Poppins-Black.ttf", 28), fill=WHITE, anchor="mm")
    fr.alpha_composite(scr, (30, 90))
    d.text((w_ / 2, 50), "SADIA • VIDEO", font=fnt("Poppins-Black.ttf", 30), fill=WHITE, anchor="mm")
    d.rounded_rectangle([w_ / 2 - 40, h_ - 44, w_ / 2 + 40, h_ - 32], radius=6, fill=(90, 90, 100))
    return fr
def viral_card49(views):
    w_, h_ = 560, 560
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=46, fill=(25, 25, 32), outline=INK, width=8)
    d.rounded_rectangle([24, 24, w_ - 25, h_ - 25], radius=28, fill=WHITE)
    vc = video_card49().resize((200, 277), Image.LANCZOS); fr.alpha_composite(vc, (40, 60))
    d.text((390, 120), "VIRAL", font=fnt("Anton-Regular.ttf", 70), fill=RED, anchor="mm")
    d.text((390, 220), views, font=fnt("Anton-Regular.ttf", 56), fill=INK, anchor="mm")
    d.text((390, 280), "VIEWS", font=fnt("Poppins-Black.ttf", 32), fill=(120, 120, 130), anchor="mm")
    d.text((w_ / 2, 400), "'CHAI WALA THANE MEIN'", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    d.text((w_ / 2, 460), "48K LIKES • 9K COMMENTS", font=fnt("Poppins-Black.ttf", 30), fill=(200, 60, 120), anchor="mm")
    return fr
def abbu_call49(t):
    """Video call from Abbu (hospital bed, Lahore): his head talks in the call window."""
    w_, h_ = 520, 640
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=46, fill=(25, 25, 32), outline=INK, width=8)
    scr = grad((235, 240, 245), (190, 210, 220), h_ - 150).crop((0, 0, w_ - 60, h_ - 150)); fr.alpha_composite(scr, (30, 90))
    amp = speaking("B", t); mouth = 1 if amp < 0.3 else (2 if amp < 0.6 else 3)
    if amp < 0.08: mouth = 0
    hd = head("B", "open", mouth, "angry"); r = 330 / hd.width; hd = hd.resize((int(hd.width * r), int(hd.height * r)), Image.LANCZOS)
    fr.alpha_composite(hd, (int(w_ / 2 - hd.width / 2), 150))
    d = ImageDraw.Draw(fr)
    d.rounded_rectangle([30, 30, w_ - 31, 86], radius=14, fill=(40, 140, 90))
    d.text((w_ / 2, 58), "ABBU • VIDEO CALL", font=fnt("Poppins-Black.ttf", 30), fill=WHITE, anchor="mm")
    d.rounded_rectangle([w_ / 2 - 120, h_ - 130, w_ / 2 + 120, h_ - 76], radius=14, fill=(255, 255, 255, 230), outline=INK, width=3)
    d.text((w_ / 2, h_ - 103), "LAHORE • HOSPITAL", font=fnt("Poppins-Black.ttf", 24), fill=INK, anchor="mm")
    return fr
def hold_phone_r49(img, x, y, sc): paste_c(img, phone_img(True), x + 150 * sc, y + 60 * sc, sc * 0.85, rot=-8)

def sc_hook49(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t, True); police_light(img, t, 900, 330)
    (h0,) = L("hook49")
    lockup49(img)
    draw_char(img, "X", 520, 1040, t, "det", 0.8, arms=(-20, -150))
    desk49(img)
    draw_char(img, "H", 860, 1080, t, "shock", 0.8, arms=(-150, 150))
    ct = word_t(h0, "chori", h0["start"] + 1.5)
    if t > ct - 0.1:
        stamp(img, "CHORI: Rs 2,000", W / 2, 330, t - ct + 0.1, RED, -6, 110)
        paste_c(img, emoji("😨", 100), 980, 650, eob((t - ct) / 0.25))

def sc_thana49(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t)
    x1, h2, h3 = L("thana49")
    lockup49(img)
    fx = lerp(-250, 190, eo((t - h3["start"]) / 0.4))
    if t >= h3["start"]: draw_faraz(img, fx, 1090, t, "happy", 0.76, arms=(-20, 20))
    draw_char(img, "X", 520, 1040, t, "det", 0.8, arms=(-20, -150) if t < h2["start"] else (-20, 20))
    desk49(img)
    draw_char(img, "H", 860, 1080, t, "shock" if t < h3["start"] else "det", 0.8, arms=(-20, 20) if t < h2["start"] else (-150, 150))
    if t < h2["start"]:
        k = t - x1["start"]
        paste_c(img, pill("THANEDAR", 42, WHITE, (40, 60, 120)), 520, 400, eob(k / 0.2), rot=-3)
        paste_c(img, bubble([("DO HAZAAR CHORI KIYE?", INK), ("SACH BOLO!", RED)], 48, tail="left"), 600, 560, eob((k - 0.2) / 0.2))
    elif t < h3["start"]:
        k = t - h2["start"]
        paste_c(img, bubble([("SIR, MAINE KUCH", INK), ("NAHI CHURAYA!", (40, 140, 80))], 52, tail="right"), 640, 480, eob(k / 0.2))
        paste_c(img, emoji("🙏", 100), 900, 700, eob((k - 0.3) / 0.25))
    else:
        k = t - h3["start"]
        paste_c(img, pill("FARAZ • SCAMMER", 44, WHITE, INK), 270, 330, eob((k - 0.2) / 0.2), rot=-3)
        ft = word_t(h3, "musk", h3["start"] + 1.4)
        if t > ft - 0.1:
            paste_c(img, glow_text("MUSKURA RAHA THA…", "Anton-Regular.ttf", 96, YEL, (230, 60, 70)), W / 2, 470, eob((t - ft + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("😏", 110), 190, 700, eob((t - ft) / 0.25))

def sc_bilal49(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t)
    bt, l5, x6 = L("bilal49")
    lockup49(img)
    draw_faraz(img, 190, 1090, t, "happy", 0.76, arms=(-20, 20))
    draw_char(img, "X", 520, 1040, t, "shock" if t < x6["start"] else "det", 0.8, arms=(-20, 20) if t < x6["start"] else (-20, -150))
    desk49(img)
    bx = lerp(1350, 900, eo((t - bt["start"]) / 0.35))
    if t < l5["start"] + 0.6:
        draw_char(img, "L", bx, 1080, t, "shock", 0.8, arms=(-150, 150))
    else:
        draw_char(img, "H", 990, 1060, t, "shock", 0.64, arms=(-150, 20))
        draw_char(img, "L", 800, 1080, t, "sad" if t < x6["start"] else "shock", 0.74, arms=(-150, 20) if t < x6["start"] else (-150, 150))
    if t < l5["start"]:
        stamp(img, "BILAL AA GAYA!", W / 2, 400, t - bt["start"], (255, 120, 40), -6, 110)
    elif t < x6["start"]:
        k = t - l5["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 820, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("SIR… PAISE TOH", INK), ("MAINE LIYE THE!", RED)], 52, tail="right"), 600, 400, eob((k - 0.1) / 0.2))
        if k > 0.7: paste_c(img, emoji("🤦", 110), 960, 700, eob((k - 0.7) / 0.25))
        if k > 1.2: paste_c(img, emoji("😂", 80), 190, 700, eob((k - 1.2) / 0.25))
    else:
        k = t - x6["start"]
        stamp(img, "DONO ANDAR!", W / 2, 380, k, RED, -6, 140)
        paste_c(img, emoji("🔒", 110), 900, 640, eob((k - 0.15) / 0.2), rot=8 * math.sin(t * 20))

def sc_proof49(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t)
    s7, h8, x9 = L("proof49")
    lockup49(img)
    if t < x9["start"] + 0.6: draw_faraz(img, 190, 1090, t, "n" if t < h8["start"] else "shock", 0.76, arms=(-20, 20))
    else: draw_faraz(img, lerp(190, -300, eo((t - x9["start"] - 0.6) / 0.6)), 1090, t, "shock", 0.76, arms=(-150, 150))
    draw_char(img, "X", 520, 1040, t, "det" if t < x9["start"] else "shock", 0.8, arms=(-20, 20) if t < x9["start"] else (-20, -150))
    desk49(img)
    sx = lerp(1350, 860, eo((t - s7["start"] + 0.2) / 0.4))
    draw_char(img, "S", sx, 1080, t, "det", 0.78, arms=(-150, 20), hold=hold_rec48)
    if t < h8["start"]:
        k = t - s7["start"]
        paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 760, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("RUKIYE!", RED), ("YEH VIDEO DEKHEIN.", INK)], 52, tail="right"), 600, 420, eob((k - 0.1) / 0.2))
    elif t < x9["start"]:
        k = t - h8["start"]
        paste_c(img, video_card49(), W / 2, 640, 0.9 * eob(k / 0.25), rot=-3)
        nt = word_t(h8, "naqli", h8["start"] + 1.4)
        if t > nt - 0.1: paste_c(img, glow_text("NAQLI TRUCK!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 220, eob((t - nt + 0.1) / 0.2), rot=-3)
    else:
        k = t - x9["start"]
        paste_c(img, video_card49(), 760, 560, 0.55, rot=4)
        stamp(img, "FARAZ KO PAKDO!", W / 2, 330, k - 0.6, RED, -6, 110)
        paste_c(img, emoji("🚨", 100), 180, 600, eob((k - 0.8) / 0.25), rot=10 * math.sin(t * 12))

def sc_win49(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t)
    bt, h11 = L("win49")
    draw_faraz(img, 200, 1000, t, "sad", 0.7, arms=(-150, 150))
    lockup49(img)
    draw_char(img, "L", 920, 1080, t, "happy", 0.7, arms=(-20, 150), laugh=t >= h11["start"])
    draw_char(img, "S", 690, 1080, t, "happy", 0.72, arms=(-20, 20))
    draw_char(img, "H", 460, 1080, t, "happy" if t >= h11["start"] else "shock", 0.78, arms=(-150, 110) if t >= h11["start"] else (-20, 20))
    if t < h11["start"]:
        stamp(img, "ANDAR!", 200, 330, t - bt["start"], RED, -8, 130)
    else:
        k = t - h11["start"]
        paste_c(img, pill("FARAZ ANDAR • HUM BAHAR", 46, WHITE, (40, 150, 90)), W / 2, 200, eob(k / 0.2), rot=-2)
        at = word_t(h11, "aaj", h11["start"] + 1.8)
        if t > at - 0.1:
            paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 450, eob((t - at + 0.1) / 0.25), rot=-3)
            for j in range(3): paste_c(img, emoji("🎉" if j != 1 else "😎", 80), 600 + j * 160, 600 + 15 * math.sin(t * 8 + j), eob((t - at - j * 0.1) / 0.25))

def sc_cliff49(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    h12, b13, h14, ol = L("cliff49")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    shock = t > h12["start"] + 1.6
    draw_char(img, "H", 270, 1080, t, "shock" if shock else "n", 0.8, arms=(-150, 110) if shock else (-20, 110), hold=hold_phone)
    if t < b13["start"]:
        k = t - h12["start"]
        paste_c(img, pill("RAAT KO…", 52, WHITE, INK), W / 2, 210, eob(k / 0.2), rot=-3)
        v = int(lerp(12, 210, eo(k / 1.6)))
        paste_c(img, viral_card49(f"{v // 100}.{v % 100 // 10} LAKH" if v >= 100 else f"{v}K"), 740, 640, 0.95 * eob(k / 0.25), rot=3)
        at = word_t(h12, "abbu", h12["start"] + 1.7)
        if t > at - 0.1:
            paste_c(img, glow_text("ABBU NE DEKH LI!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 360, eob((t - at + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😰", 100), 150, 660, eob((t - at) / 0.25))
    elif t < h14["start"]:
        k = t - b13["start"]
        paste_c(img, abbu_call49(t), 740, 680, 0.95 * eob(k / 0.25), rot=3)
        lt_ = word_t(b13, "lahore", b13["start"] + 1.0)
        if t > lt_ - 0.1:
            paste_c(img, glow_text("LAHORE WAPAS?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 250, eob((t - lt_ + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
    elif t < ol["start"] - 0.1:
        k = t - h14["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        st = word_t(h14, "sach", h14["start"] + 1.6); ct = word_t(h14, "chup", h14["start"] + 2.6)
        if t > st - 0.1: paste_c(img, pill("1  SACH BATATE", 70, (40, 150, 90), WHITE), W / 2, 560, eob((t - st + 0.1) / 0.2), rot=-2)
        if t > ct - 0.1: paste_c(img, pill("2  CHUP REHTE", 70, RED, WHITE), W / 2, 720, eob((t - ct + 0.1) / 0.2), rot=2)
        cm = word_t(h14, "comment", h14["start"] + 4.2)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook49": sc_hook49, "thana49": sc_thana49, "bilal49": sc_bilal49, "proof49": sc_proof49, "win49": sc_win49, "cliff49": sc_cliff49})

# ======================= Day 50: Khandan Ki Naak (the thana video hits the family WhatsApp group - Phuppo: "khandan ki naak kat gayi!";
# Abbu orders "kal hi Lahore wapas aao!"; Hamid begs for one day; next morning a long line at the thela ("thane wala chai wala"),
# Bilal sells selfies for Rs 50; 100 cups = Rs 3,000 (Hamid's half Rs 1,500); Abbu sees it live: "theek hai… mahine ke aakhir tak";
# cliffhanger: Seth Rauf offers Rs 50,000/month at his dhaba - shart: thela band, Sadia bhi nahi; viewer question 1 = thela / 2 = naukri)
def group_card50(t0, t):
    rows = [("PHUPPO:", (200, 60, 120))]
    if t > t0 + 0.5: rows.append(("KHANDAN KI NAAK", RED))
    if t > t0 + 1.0: rows.append(("KAT GAYI!", RED))
    if t > t0 + 1.6: rows.append(("CHACHI: HAYE ALLAH!", INK))
    return phone_card("KHANDAN GROUP", rows, t0, t, (40, 150, 90), 600)
def abbu_call50(t, soft=False):
    if not soft: return abbu_call49(t)
    fr = abbu_call49(t).copy()
    amp = speaking("B", t); mouth = 1 if amp < 0.3 else (2 if amp < 0.6 else 3)
    if amp < 0.08: mouth = 0
    hd = head("B", "open", mouth, "n"); r = 330 / hd.width; hd = hd.resize((int(hd.width * r), int(hd.height * r)), Image.LANCZOS)
    w_ = fr.width; scr = grad((235, 240, 245), (190, 210, 220), 490).crop((0, 0, w_ - 60, 400)); fr.alpha_composite(scr, (30, 90))
    d = ImageDraw.Draw(fr); d.rounded_rectangle([30, 30, w_ - 31, 86], radius=14, fill=(40, 140, 90))
    d.text((w_ / 2, 58), "ABBU • VIDEO CALL", font=fnt("Poppins-Black.ttf", 30), fill=WHITE, anchor="mm")
    fr.alpha_composite(hd, (int(w_ / 2 - hd.width / 2), 150))
    return fr
def selfie_sign50():
    c = Image.new("RGBA", (320, 170), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 319, 169], radius=18, fill=YEL, outline=INK, width=6)
    d.text((160, 58), "SELFIE", font=fnt("Anton-Regular.ttf", 64), fill=INK, anchor="mm")
    d.text((160, 124), "Rs 50 ONLY", font=fnt("Poppins-Black.ttf", 36), fill=RED, anchor="mm")
    return c
def hold_selfie50(img, x, y, sc): paste_c(img, selfie_sign50(), x - 150 * sc, y + 40 * sc, sc * 0.9, rot=8 + 4 * math.sin(T_NOW[0] * 7))
def hold_notes3000_l(img, x, y, sc): paste_c(img, notes_img("3,000", 240), x - 140 * sc, y + 200 * sc, sc * 0.9, rot=8 + 4 * math.sin(T_NOW[0] * 9))
def queue50(img, t, n=5, x0=1180, gap=150, sc=0.5):
    """Line of customers (original faces) holding phones up, bobbing."""
    heads = ["M", "P", "N", "W", "K", "C"]
    for j in range(n - 1, -1, -1):
        x = x0 - j * gap * -1 if False else x0 - (n - 1 - j) * gap
        draw_char(img, heads[j % len(heads)], x, 1150 + 6 * math.sin(t * 5 + j), t, "happy", sc, arms=(-20, -150), hold=hold_phone_r49 if j % 2 == 0 else None)

def sc_hook50(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 40 + int(25 * math.sin(t * 6)))))
    h0, h1 = L("hook50")
    draw_char(img, "H", 250, 1080, t, "shock", 0.8, arms=(-150, 110), hold=hold_phone)
    if t < h1["start"]:
        k = t - h0["start"]
        v = int(lerp(40, 210, eo(k / 1.6)))
        paste_c(img, viral_card49(f"{v // 100}.{v % 100 // 10} LAKH" if v >= 100 else f"{v}K"), 740, 640, 0.95 * eob(k / 0.25), rot=3)
        kt = word_t(h0, "khandan", h0["start"] + 1.6)
        if t > kt - 0.1:
            paste_c(img, glow_text("POORA KHANDAN!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob((t - kt + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😱", 100), 150, 640, eob((t - kt) / 0.25))
    else:
        k = t - h1["start"]
        paste_c(img, group_card50(h1["start"], t), 740, 700, eob(k / 0.25), rot=3)
        nt = word_t(h1, "naak", h1["start"] + 1.8)
        if t > nt - 0.1:
            paste_c(img, glow_text("NAAK KAT GAYI!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 280, eob((t - nt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("🤦", 100), 150, 640, eob((t - nt) / 0.25))

def sc_call50(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    b2, h3 = L("call50")
    draw_char(img, "H", 250, 1080, t, "shock" if t < h3["start"] else "sad", 0.8, arms=(-150, 110), hold=hold_phone)
    paste_c(img, abbu_call50(t), 740, 680, 0.95 * eob((t - b2["start"] + 0.1) / 0.25), rot=3)
    if t < h3["start"]:
        lt_ = word_t(b2, "lahore", b2["start"] + 0.9)
        if t > lt_ - 0.1:
            stamp(img, "LAHORE WAPAS!", W / 2, 250, t - lt_ + 0.1, RED, -6, 130)
    else:
        k = t - h3["start"]
        paste_c(img, bubble([("ABBU, BAS", INK), ("EK DIN DE DEIN!", (40, 140, 80))], 52, tail="left"), 520, 260, eob(k / 0.2))
        paste_c(img, emoji("🙏", 100), 150, 640, eob((k - 0.3) / 0.25))

def sc_rush50(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    bt, h5, l6, h7 = L("rush50")
    queue50(img, t)
    thela(img, 420, 1300, t, False, True)
    draw_char(img, "H", 300, 1040, t, "shock" if t < h5["start"] + 1.2 else "happy", 0.74, arms=(-150, 110) if t < l6["start"] else (-20, 110), hold=hold_cup)
    if t >= l6["start"] - 0.2:
        bx = lerp(1350, 780, eo((t - l6["start"] + 0.2) / 0.4))
        draw_char(img, "L", bx, 1080, t, "happy", 0.72, arms=(-150, 20), hold=hold_selfie50, laugh=t >= h7["start"])
    if t < h5["start"]:
        stamp(img, "LAMBI LINE!", W / 2, 360, t - bt["start"], (255, 120, 40), -6, 150)
    elif t < l6["start"]:
        k = t - h5["start"]
        paste_c(img, pill("AGLI SUBAH…", 52, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        lt_ = word_t(h5, "lambi", h5["start"] + 1.4)
        if t > lt_ - 0.1:
            paste_c(img, glow_text("LAMBI LINE!", "Anton-Regular.ttf", 140, YEL, (255, 120, 40)), W / 2, 360, eob((t - lt_ + 0.1) / 0.2), rot=-3)
            for j in range(3): paste_c(img, emoji("📸", 70), 700 + j * 170, 560 + 15 * math.sin(t * 8 + j), eob((t - lt_ - j * 0.1) / 0.25))
    elif t < h7["start"]:
        k = t - l6["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 760, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("THANE WALA CHAI WALA!", INK), ("SELFIE Rs 50!", RED)], 50, tail="right"), 560, 400, eob((k - 0.1) / 0.2))
    else:
        k = t - h7["start"]
        paste_c(img, glow_text("SELFIE BHI BECH DI!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 320, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("🤦", 100), 300, 560, eob((k - 0.2) / 0.25))
        paste_c(img, emoji("😂", 90), 820, 560, eob((k - 0.4) / 0.25))

def sc_count50(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    s8, h9, b10, h11 = L("count50")
    thela(img, 560, 1300, t, False, True)
    draw_char(img, "S", 820, 1070, t, "happy", 0.76, arms=(-150, 20), hold=hold_notes3000_l)
    draw_char(img, "H", 250, 1060, t, "happy" if t < h9["start"] or t >= b10["start"] else "det", 0.78, arms=(-150, 110) if t >= h9["start"] else (-20, 110), hold=hold_phone if t >= h9["start"] else None)
    if t < h9["start"]:
        k = t - s8["start"]
        paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 760, 200, eob(k / 0.2), rot=3)
        paste_c(img, glow_text("100 CUP = Rs 3,000!", "Anton-Regular.ttf", 110, YEL, (40, 190, 110)), W / 2, 360, eob((k - 0.2) / 0.2), rot=-3)
        if k > 1.0: paste_c(img, pill("HAMID KA HISSA: Rs 1,500", 50, WHITE, (40, 150, 90)), W / 2, 520, eob((k - 1.0) / 0.2), rot=2)
    elif t < h11["start"]:
        soft = t >= b10["start"]
        paste_c(img, abbu_call50(t, soft), 560, 560, 0.75 * eob((t - h9["start"]) / 0.25), rot=-3)
        if t < b10["start"]:
            paste_c(img, pill("LIVE • ABBU DEKH RAHE HAIN", 44, WHITE, (230, 30, 40)), W / 2, 200, eob((t - h9["start"]) / 0.2), rot=-2)
        else:
            k = t - b10["start"]
            paste_c(img, pill("MAHINE KE AAKHIR TAK!", 60, YEL, INK), W / 2, 200, eob(k / 0.2), rot=-3)
            paste_c(img, emoji("🥹", 100), 150, 620, eob((k - 0.4) / 0.25))
    else:
        k = t - h11["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 360, eob(k / 0.25), rot=-3)
        for j in range(3): paste_c(img, emoji("🎉" if j != 1 else "😎", 80), 360 + j * 180, 540 + 15 * math.sin(t * 8 + j), eob((k - j * 0.1) / 0.25))

def sc_cliff50(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_college())
    bt, r13, h14, h15, ol = L("cliff50")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    thela(img, 560, 1300, t, False, False)
    rx = lerp(1350, 840, eo((t - bt["start"]) / 0.4))
    draw_char(img, "R", rx, 1060, t, "happy", 0.8, arms=(-150, 20) if t >= r13["start"] else (-20, 20))
    draw_char(img, "S", 560, 1090, t, "shock" if t >= h14["start"] else "n", 0.68, arms=(-20, 20))
    draw_char(img, "H", 230, 1060, t, "shock", 0.78, arms=(-20, 20) if t < h14["start"] else (-150, 150))
    if t < r13["start"]:
        stamp(img, "SETH RAUF!", W / 2, 360, t - bt["start"], RED, -6, 150)
    elif t < h14["start"]:
        k = t - r13["start"]
        paste_c(img, pill("SETH RAUF • DHABE KA MALIK", 40, WHITE, (40, 110, 70)), 700, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("MERE DHABE PAR AAO…", INK), ("Rs 50,000 MAHINA!", (40, 140, 80))], 50, tail="right"), 560, 400, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("💰", 100), 980, 620, eob((k - 0.6) / 0.25))
    elif t < h15["start"]:
        k = t - h14["start"]
        paste_c(img, pill("SHART?", 70, WHITE, INK), W / 2, 200, eob(k / 0.2), rot=-3)
        tt = word_t(h14, "thela", h14["start"] + 0.9)
        if t > tt - 0.1: stamp(img, "THELA BAND!", W / 2, 360, t - tt + 0.1, RED, -6, 130)
        st = word_t(h14, "sadia", h14["start"] + 1.8)
        if t > st - 0.1:
            paste_c(img, glow_text("SADIA BHI NAHI?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 540, eob((t - st + 0.1) / 0.2), rot=3 + 2 * math.sin(t * 20))
            paste_c(img, emoji("💔", 90), 560, 700, eob((t - st) / 0.25))
    elif t < ol["start"] - 0.1:
        k = t - h15["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        a_ = word_t(h15, "thela", h15["start"] + 1.6); b_ = word_t(h15, "naukri", h15["start"] + 2.2)
        if t > a_ - 0.1: paste_c(img, pill("1  THELA + SADIA", 70, (40, 150, 90), WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
        if t > b_ - 0.1: paste_c(img, pill("2  Rs 50,000 NAUKRI", 70, RED, WHITE), W / 2, 720, eob((t - b_ + 0.1) / 0.2), rot=2)
        cm = word_t(h15, "comment", h15["start"] + 3.8)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook50": sc_hook50, "call50": sc_call50, "rush50": sc_rush50, "count50": sc_count50, "cliff50": sc_cliff50})

# ======================= Day 51: Naukri Ya Dosti (Seth Rauf's Rs 50,000 job: shart thela band + Sadia se door; Ammi: "Phuppo kehti hain chai wala
# mat bano!"; Bilal: "main sign kar doon?"; Sadia sees him with the pen + her fees gullak; Hamid tears the contract - "dosti nahi bechunga!";
# Rauf: "shabash, yeh test tha" - thela outside his dhaba, kiraya free; cliffhanger: Faraz out of jail sends a dhamki; 1 = naukri / 2 = dosti)
def contract51(torn=0.0):
    c = Image.new("RGBA", (440, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 439, 559], fill=(252, 248, 235), outline=INK, width=6)
    d.rectangle([0, 0, 439, 90], fill=(30, 100, 70)); d.text((220, 46), "NAUKRI CONTRACT", font=fnt("Anton-Regular.ttf", 52), fill=(255, 230, 120), anchor="mm")
    d.text((220, 140), "Rs 50,000", font=fnt("Anton-Regular.ttf", 76), fill=(40, 140, 80), anchor="mm")
    d.text((220, 200), "HAR MAHINA", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    d.text((220, 270), "SHART:", font=fnt("Poppins-Black.ttf", 32), fill=RED, anchor="mm")
    d.text((220, 320), "1. THELA BAND", font=fnt("Poppins-Black.ttf", 32), fill=INK, anchor="mm")
    d.text((220, 370), "2. SADIA SE DOOR", font=fnt("Poppins-Black.ttf", 32), fill=INK, anchor="mm")
    d.line([(60, 480), (380, 480)], fill=INK, width=4); d.text((220, 515), "SIGN YAHAN", font=fnt("Poppins-Black.ttf", 24), fill=(120, 120, 130), anchor="mm")
    if torn <= 0: return c
    out = Image.new("RGBA", (440 + int(300 * torn), 560 + int(80 * torn)), (0, 0, 0, 0))
    l = c.crop((0, 0, 220, 560)).rotate(14 * torn, expand=True, resample=Image.BICUBIC)
    r = c.crop((220, 0, 440, 560)).rotate(-14 * torn, expand=True, resample=Image.BICUBIC)
    out.alpha_composite(l, (0, int(40 * torn))); out.alpha_composite(r, (out.width - r.width, 0))
    return out
def hold_contract51(img, x, y, sc): paste_c(img, contract51(), x - 170 * sc, y + 150 * sc, sc * 0.55, rot=8 + 2 * math.sin(T_NOW[0] * 6))
def hold_pen51(img, x, y, sc): paste_c(img, emoji("🖊️", int(110 * sc)), x + 150 * sc, y + 150 * sc, 1.0, rot=-20 + 6 * math.sin(T_NOW[0] * 9))
def hold_gullak51(img, x, y, sc): paste_c(img, gullak_img(0), x - 150 * sc, y + 170 * sc, sc * 0.7, rot=6)
def vn_card51(t, t_end):
    vn = Image.new("RGBA", (560, 150), (0, 0, 0, 0)); o = ImageDraw.Draw(vn)
    o.rounded_rectangle([0, 0, 559, 149], radius=40, fill=(225, 250, 215), outline=INK, width=6)
    o.ellipse([20, 25, 120, 125], fill=(230, 90, 140), outline=INK, width=4); o.text((70, 75), "A", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    for j in range(14):
        hh = 12 + 40 * abs(math.sin(j * 1.7 + (t * 6 if t < t_end else 0)))
        o.rounded_rectangle([150 + j * 24, 75 - hh / 2, 162 + j * 24, 75 + hh / 2], radius=5, fill=(40, 140, 90))
    return vn

def sc_hook51(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    h0, r1 = L("hook51")
    draw_char(img, "H", 250, 1080, t, "shock", 0.8, arms=(-20, 20))
    draw_char(img, "R", 840, 1060, t, "happy", 0.8, arms=(-150, 20), hold=hold_contract51 if t >= r1["start"] else None)
    if t < r1["start"]:
        paste_c(img, contract51(), W / 2 + 60, 760, 0.85 * eob((t - 1.2) / 0.25), rot=-3)
        st = word_t(h0, "sadia", h0["start"] + 2.2)
        if t > st - 0.1:
            paste_c(img, glow_text("SADIA KO CHHODNA?!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 260, eob((t - st + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("💔", 100), 150, 620, eob((t - st) / 0.25))
    else:
        k = t - r1["start"]
        paste_c(img, pill("SETH RAUF • DHABE KA MALIK", 40, WHITE, (40, 110, 70)), 700, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("SIGN KARO!", INK), ("THELA BAND.", RED)], 56, tail="right"), 560, 400, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("💰", 100), 980, 620, eob((k - 0.5) / 0.25))

def sc_family51(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    a2, l3, h4 = L("family51")
    draw_char(img, "H", 280, 1070, t, "sad" if t < l3["start"] else ("shock" if t < h4["start"] else "happy"), 0.8, arms=(-150, 110) if t < l3["start"] else (-20, 20), hold=hold_phone if t < l3["start"] else None, laugh=t >= h4["start"] + 0.3)
    if t >= l3["start"] - 0.2:
        bx = lerp(1350, 820, eo((t - l3["start"] + 0.2) / 0.35))
        draw_char(img, "L", bx, 1080, t, "happy", 0.76, arms=(-20, -150), hold=hold_pen51)
    if t < l3["start"]:
        k = t - a2["start"]
        paste_c(img, pill("AMMI KA VOICE NOTE", 40, (230, 90, 140), WHITE), W / 2, 210, eob(k / 0.25))
        paste_c(img, vn_card51(t, a2["end"]), W / 2, 330, eob(k / 0.25))
        pt = word_t(a2, "phuppo", a2["start"] + 0.1)
        paste_c(img, pill("PHUPPO KEHTI HAIN…", 50, WHITE, INK), W / 2, 480, eob((t - pt) / 0.2), rot=-2)
        ct = word_t(a2, "chai", a2["start"] + 1.0)
        if t > ct - 0.1:
            paste_c(img, glow_text("CHAI WALA MAT BANO!", "Anton-Regular.ttf", 100, YEL, (230, 60, 70)), W / 2, 640, eob((t - ct + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🤦", 100), 880, 800, eob((t - ct) / 0.25))
    elif t < h4["start"]:
        k = t - l3["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 760, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("MAIN SIGN", INK), ("KAR DOON?", RED)], 60, tail="right"), 600, 420, eob((k - 0.1) / 0.2))
    else:
        k = t - h4["start"]
        paste_c(img, glow_text("CHAI BANANI BHI", "Anton-Regular.ttf", 100, WHITE, (90, 160, 255)), W / 2, 300, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("NAHI AATI!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 440, eob((k - 0.3) / 0.2), rot=3)
        paste_c(img, emoji("😂", 100), 540, 620, eob((k - 0.5) / 0.25))

def sc_sadia51(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    bt, h6, s7, h8 = L("sadia51")
    img.alpha_composite(Image.new("RGBA", (W, H), (20, 30, 80, int(60 * eo((t - s7["start"]) / 0.4)) if t > s7["start"] else 0)))
    draw_char(img, "R", 1000, 1060, t, "happy", 0.66, arms=(-20, 20))
    draw_char(img, "H", 260, 1070, t, "det" if t < h6["start"] + 1.0 else "shock", 0.8, arms=(-20, 110), hold=hold_pen51)
    sx = lerp(1350, 700, eo((t - h6["start"] - 0.9) / 0.45))
    if t > h6["start"] + 0.8:
        draw_char(img, "S", sx, 1080, t, "sad", 0.76, arms=(-150, 20), hold=hold_gullak51)
    if t < h6["start"]:
        stamp(img, "SIGN?", W / 2, 360, t - bt["start"], RED, -6, 160)
    elif t < s7["start"]:
        k = t - h6["start"]
        paste_c(img, pill("PEN UTHAYA…", 56, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        st = word_t(h6, "sadia", h6["start"] + 1.2)
        if t > st - 0.1: paste_c(img, glow_text("TABHI SADIA!", "Anton-Regular.ttf", 120, YEL, (200, 60, 120)), W / 2, 380, eob((t - st + 0.1) / 0.2), rot=3)
    elif t < h8["start"]:
        k = t - s7["start"]
        paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 720, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("PARTNER THE NA?", INK), ("THEEK HAI… JAO.", (200, 60, 120))], 52, tail="right"), 560, 400, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("💔", 90), 900, 600, eob((k - 0.6) / 0.25))
    else:
        k = t - h8["start"]
        paste_c(img, glow_text("FEES KA GULLAK!", "Anton-Regular.ttf", 120, YEL, (200, 60, 120)), W / 2, 300, eob(k / 0.2), rot=-3)
        paste_c(img, pill("SADIA FEES", 50, (200, 60, 120), WHITE), 560, 460, eob((k - 0.2) / 0.2), rot=4)
        paste_c(img, emoji("🥺", 100), 200, 620, eob((k - 0.3) / 0.25))

def sc_test51(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    h9, r10, r11, h12 = L("test51")
    if t >= r11["start"]: thela(img, 560, 1320, t, False, True)
    draw_char(img, "S", 560, 1090 if t < r11["start"] else 1070, t, "shock" if t < r10["start"] else "happy", 0.66 if t < r11["start"] else 0.62, arms=(-20, 20))
    draw_char(img, "R", 860, 1060, t, "happy" if t >= r10["start"] else "shock", 0.8, arms=(-150, 20) if t >= r10["start"] else (-20, 20), laugh=r10["start"] <= t < r11["start"])
    draw_char(img, "H", 230, 1060, t, "det" if t < r10["start"] else ("shock" if t < r11["start"] else "happy"), 0.8, arms=(-150, 150) if t < r10["start"] else (-20, 20))
    if t < r10["start"]:
        k = t - h9["start"]
        tr = eo((k - 0.5) / 0.4)
        paste_c(img, contract51(tr), W / 2 - 60, 640 + 300 * eo((k - 1.4) / 0.8), 0.8, rot=-3, alpha=max(0.0, 1 - eo((k - 1.6) / 0.6)))
        dt = word_t(h9, "dosti", h9["start"] + 0.8)
        if t > dt - 0.1:
            paste_c(img, glow_text("DOSTI NAHI BIKEGI!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 260, eob((t - dt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
    elif t < r11["start"]:
        k = t - r10["start"]
        paste_c(img, bubble([("SHABASH!", (40, 140, 80))], 64, tail="right"), 640, 320, eob(k / 0.2))
        tt = word_t(r10, "test", r10["start"] + 1.8)
        if t > tt - 0.1:
            paste_c(img, glow_text("YEH TEST THA!", "Anton-Regular.ttf", 130, YEL, (40, 190, 110)), W / 2, 500, eob((t - tt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("😲", 100), 200, 640, eob((t - tt) / 0.25))
    elif t < h12["start"]:
        k = t - r11["start"]
        paste_c(img, pill("DHABE KE BAHAR THELA", 50, WHITE, (40, 110, 70)), W / 2, 220, eob(k / 0.2), rot=-2)
        ft = word_t(r11, "kiraya", r11["start"] + 1.6)
        if t > ft - 0.1: stamp(img, "KIRAYA FREE!", W / 2, 400, t - ft + 0.1, (40, 150, 90), -6, 140)
    else:
        k = t - h12["start"]
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 330, eob(k / 0.25), rot=-3)
        for j in range(3): paste_c(img, emoji("🎉" if j != 1 else "😎", 80), 360 + j * 180, 510 + 15 * math.sin(t * 8 + j), eob((k - j * 0.1) / 0.25))

def sc_cliff51(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    bt, h14, h15, ol = L("cliff51")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    draw_char(img, "H", 270, 1080, t, "shock", 0.8, arms=(-150, 110), hold=hold_phone)
    if t < h14["start"]:
        stamp(img, "RAAT KO…", W / 2, 360, t - bt["start"], RED, -6, 150)
    elif t < h15["start"]:
        k = t - h14["start"]
        rows = [("THELA LAGA LE…", INK), ("PHIR DEKHTA HOON!", RED), ("— FARAZ", (120, 120, 130))]
        paste_c(img, phone_card("UNKNOWN NUMBER", rows, h14["start"] + 0.2, t, (30, 30, 40), 600), 760, 640, 0.95 * eob(k / 0.25), rot=3)
        ft = word_t(h14, "faraz", h14["start"] + 1.6)
        if t > ft - 0.1:
            paste_c(img, glow_text("FARAZ JAIL SE BAHAR!", "Anton-Regular.ttf", 104, YEL, (230, 60, 70)), W / 2, 250, eob((t - ft + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("😨", 100), 150, 660, eob((t - ft) / 0.25))
    elif t < ol["start"] - 0.1:
        k = t - h15["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        a_ = word_t(h15, "naukri", h15["start"] + 1.4); b_ = word_t(h15, "dosti", h15["start"] + 2.0)
        if t > a_ - 0.1: paste_c(img, pill("1  Rs 50,000 NAUKRI", 70, RED, WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
        if t > b_ - 0.1: paste_c(img, pill("2  DOSTI", 70, (40, 150, 90), WHITE), W / 2, 720, eob((t - b_ + 0.1) / 0.2), rot=2)
        cm = word_t(h15, "comment", h15["start"] + 3.6)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook51": sc_hook51, "family51": sc_family51, "sadia51": sc_sadia51, "test51": sc_test51, "cliff51": sc_cliff51})

# ======================= Day 52: Chai Mein Namak (someone filled the thela's sugar box with salt - a customer (pakode wala, W, now voiced) spits
# "chai hai ya samundar?"; Bilal drinks the whole kettle "mujhe toh achhi lagi"; -Rs 300 doodh; Phuppo forwards the video to Ammi; Sadia: Seth's camera -
# 3 AM a man with a gold chain = Faraz's man; Rauf gives everyone free chai, the line comes back; cliffhanger: notice - thele ka permit cancel;
# viewer question 1 = police / 2 = Faraz se baat)
@lru_cache(None)
def salt_box52(open_=True):
    """The thela's sugar box ('CHEENI' label) full of salt crystals."""
    c = Image.new("RGBA", (300, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([30, 80, 270, 290], radius=26, fill=(235, 215, 120), outline=INK, width=7)
    d.rounded_rectangle([70, 150, 230, 220], radius=12, fill=WHITE, outline=INK, width=4)
    d.text((150, 185), "CHEENI", font=fnt("Anton-Regular.ttf", 46), fill=INK, anchor="mm")
    if open_:
        d.ellipse([40, 50, 260, 120], fill=(250, 250, 252), outline=INK, width=6)
        for k in range(22):
            x = 70 + (k * 37) % 160; y = 66 + (k * 13) % 40
            d.rectangle([x, y, x + 9, y + 9], fill=(205, 215, 230), outline=(150, 160, 180))
    else:
        d.rounded_rectangle([24, 50, 276, 100], radius=18, fill=(220, 60, 70), outline=INK, width=6)
    return c
def hold_salt52(img, x, y, sc): paste_c(img, salt_box52(), x + 160 * sc, y + 150 * sc, sc * 0.7, rot=-8 + 4 * math.sin(T_NOW[0] * 8))
def hold_cup_r52(img, x, y, sc): paste_c(img, cup_img(), x + 150 * sc, y + 70 * sc, sc * 0.95, rot=-12)
def hold_kettle_l52(img, x, y, sc): paste_c(img, kettle_img(), x - 150 * sc, y + 60 * sc, sc * 0.55, rot=-35 + 6 * math.sin(T_NOW[0] * 7))
def spit52(img, x, y, k):
    """Comic chai spray (drops fly out of the mouth)."""
    if not (0 < k < 0.9): return
    d = ImageDraw.Draw(img)
    for j in range(12):
        a = -0.6 + j * 0.1; r_ = 40 + 420 * k * (0.6 + (j % 3) * 0.2)
        px, py = x - math.cos(a) * r_, y + math.sin(a) * r_ * 0.5 + 300 * k * k
        rr = 10 + (j % 4) * 4
        d.ellipse([px - rr, py - rr, px + rr, py + rr], fill=(200, 150, 90), outline=INK, width=3)
@lru_cache(None)
def cctv52_card():
    """Seth Rauf's CCTV playback on Sadia's phone: night, a man with a gold chain bending over the thela."""
    w_, h_ = 600, 760
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=50, fill=(25, 25, 32), outline=INK, width=8)
    scr = Image.new("RGBA", (w_ - 60, h_ - 170), (40, 60, 52, 255)); sd = ImageDraw.Draw(scr)
    sd.rectangle([0, scr.height - 170, scr.width, scr.height], fill=(55, 75, 66))
    th = thela_img().convert("L").convert("RGBA"); th = th.resize((300, 286), Image.LANCZOS)
    tint = Image.new("RGBA", th.size, (120, 200, 150, 90)); th.alpha_composite(Image.composite(tint, Image.new("RGBA", th.size, (0, 0, 0, 0)), th.split()[3]))
    scr.alpha_composite(th, (20, scr.height - 320))
    # hooded man (silhouette) + gold chain
    mx, my = 390, scr.height - 210
    sd.rounded_rectangle([mx - 80, my - 40, mx + 80, my + 210], radius=60, fill=(20, 24, 22), outline=(0, 0, 0), width=4)
    sd.ellipse([mx - 58, my - 150, mx + 58, my - 30], fill=(20, 24, 22))
    sd.arc([mx - 50, my - 40, mx + 50, my + 70], 20, 160, fill=(250, 210, 60), width=10)
    sd.ellipse([mx - 28, my - 105, mx - 8, my - 90], fill=(220, 230, 220)); sd.ellipse([mx + 8, my - 105, mx + 28, my - 90], fill=(220, 230, 220))
    sd.line([(mx - 80, my + 40), (mx - 170, my + 70)], fill=(20, 24, 22), width=26)
    for k in range(scr.height // 6): sd.line([(0, k * 6), (scr.width, k * 6)], fill=(0, 0, 0, 40), width=2)
    sd.text((18, 16), "CAM 2 • 03:07 AM", font=fnt("Poppins-Black.ttf", 30), fill=(250, 250, 250))
    sd.ellipse([scr.width - 52, 20, scr.width - 24, 48], fill=(230, 40, 50))
    fr.alpha_composite(scr, (30, 90))
    d.text((w_ / 2, 50), "SETH RAUF • CCTV", font=fnt("Poppins-Black.ttf", 32), fill=WHITE, anchor="mm")
    return fr
def circle52(img, x, y, r, k, col=RED):
    if k <= 0: return
    d = ImageDraw.Draw(img)
    d.arc([x - r, y - r, x + r, y + r], -90, -90 + 360 * min(1, k), fill=col, width=14)
@lru_cache(None)
def notice52():
    c = Image.new("RGBA", (560, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 559, 639], fill=(252, 248, 235), outline=INK, width=6)
    d.rectangle([0, 0, 559, 100], fill=(40, 60, 120)); d.text((280, 52), "MUNICIPAL NOTICE", font=fnt("Anton-Regular.ttf", 56), fill=WHITE, anchor="mm")
    d.text((280, 160), "HAMID CHAI THELA", font=fnt("Poppins-Black.ttf", 34), fill=INK, anchor="mm")
    d.text((280, 250), "PERMIT", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((280, 350), "CANCEL", font=fnt("Anton-Regular.ttf", 110), fill=RED, anchor="mm")
    d.text((280, 450), "SHIKAYAT: 'F. TRADERS'", font=fnt("Poppins-Black.ttf", 30), fill=(120, 120, 130), anchor="mm")
    d.text((280, 520), "KAL SE THELA BAND", font=fnt("Poppins-Black.ttf", 34), fill=RED, anchor="mm")
    return c

def sc_hook52(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    h0, w1 = L("hook52")
    thela(img, 560, 1330, t)
    draw_char(img, "H", 230, 1070, t, "shock", 0.8, arms=(-20, -150))
    draw_char(img, "W", 860, 1060, t, "det" if t >= w1["start"] else "shock", 0.8, arms=(-150, 20) if t >= w1["start"] else (-20, 120), hold=None if t >= w1["start"] else hold_cup_r52)
    st = word_t(h0, "thook", h0["start"] + 1.6)
    spit52(img, 790, 820, (t - st + 0.3) / 0.8)
    if t < w1["start"]:
        if t > st - 0.2:
            paste_c(img, glow_text("THOOK DIYA!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 270, eob((t - st + 0.2) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("🤮", 100), 960, 560, eob((t - st) / 0.25))
    else:
        k = t - w1["start"]
        paste_c(img, pill("GAHAK • PAKODE WALA", 40, WHITE, (200, 110, 30)), 720, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("CHAI HAI", INK), ("YA SAMUNDAR?!", RED)], 58, tail="right"), 600, 420, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("🌊", 100), 180, 600, eob((k - 0.5) / 0.25))

def sc_sugar52(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    h2, l3, h4 = L("sugar52")
    thela(img, 560, 1330, t)
    draw_char(img, "H", 230, 1070, t, "shock" if t < l3["start"] else ("happy" if t >= h4["start"] else "shock"), 0.8, arms=(-20, 110), hold=hold_salt52, laugh=t >= h4["start"] + 0.3)
    if t >= l3["start"] - 0.25:
        bx = lerp(1350, 840, eo((t - l3["start"] + 0.25) / 0.35))
        draw_char(img, "L", bx, 1080, t, "happy", 0.78, arms=(-150, 20), hold=hold_kettle_l52, laugh=t < h4["start"])
    if t < l3["start"]:
        k = t - h2["start"]
        paste_c(img, salt_box52(), W / 2 + 80, 640, 1.2 * eob(k / 0.25), rot=-4)
        nt = word_t(h2, "namak", h2["start"] + 1.4)
        if t > nt - 0.1:
            circle52(img, W / 2 + 80, 520, 150, (t - nt + 0.1) / 0.35)
            paste_c(img, glow_text("CHEENI NAHI… NAMAK!", "Anton-Regular.ttf", 104, YEL, (230, 60, 70)), W / 2, 250, eob((t - nt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🧂", 110), 200, 560, eob((t - nt) / 0.25))
    elif t < h4["start"]:
        k = t - l3["start"]
        paste_c(img, pill("BILAL • BEST FRIEND", 40, WHITE, (255, 120, 40)), 740, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("MUJHE TOH", INK), ("ACHHI LAGI!", (40, 140, 80))], 60, tail="right"), 600, 420, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("😋", 100), 980, 600, eob((k - 0.4) / 0.25))
    else:
        k = t - h4["start"]
        paste_c(img, glow_text("POORI KETLI", "Anton-Regular.ttf", 110, WHITE, (90, 160, 255)), W / 2, 280, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("PI LI!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 420, eob((k - 0.25) / 0.2), rot=3)
        paste_c(img, emoji("😂", 100), 160, 430, eob((k - 0.4) / 0.25))
        paste_c(img, pill("-Rs 300 DOODH ZAAYA", 48, RED, WHITE), W / 2, 600, eob((k - 0.5) / 0.25), rot=-2)

def sc_family52(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    bt, a6, h7 = L("family52")
    draw_char(img, "H", 280, 1070, t, "sad" if t >= h7["start"] else "shock", 0.8, arms=(-150, 110), hold=hold_phone)
    if t < a6["start"]:
        stamp(img, "PING!", W / 2, 380, t - bt["start"], (40, 140, 90), -6, 150)
        paste_c(img, emoji("📱", 120), 820, 640, eob((t - bt["start"]) / 0.25))
    elif t < h7["start"]:
        k = t - a6["start"]
        paste_c(img, pill("AMMI KA VOICE NOTE", 40, (230, 90, 140), WHITE), W / 2, 210, eob(k / 0.25))
        paste_c(img, vn_card51(t, a6["end"]), W / 2, 330, eob(k / 0.25))
        pt = word_t(a6, "phuppo", a6["start"] + 0.1)
        paste_c(img, pill("PHUPPO NE VIDEO BHEJI…", 48, WHITE, INK), W / 2, 480, eob((t - pt) / 0.2), rot=-2)
        nt = word_t(a6, "namak", a6["start"] + 1.6)
        if t > nt - 0.1:
            paste_c(img, glow_text("NAMAK WALI CHAI?", "Anton-Regular.ttf", 104, YEL, (230, 60, 70)), W / 2, 640, eob((t - nt + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🤦", 100), 880, 800, eob((t - nt) / 0.25))
    else:
        k = t - h7["start"]
        paste_c(img, pill("KHANDAN GROUP", 46, WHITE, (40, 140, 90)), W / 2, 230, eob(k / 0.2))
        paste_c(img, glow_text("PHIR BE-IZZATI!", "Anton-Regular.ttf", 124, YEL, (230, 60, 70)), W / 2, 400, eob((k - 0.15) / 0.2), rot=-4 + 2 * math.sin(t * 20))
        paste_c(img, emoji("😩", 110), 860, 640, eob((k - 0.3) / 0.25))

def sc_cctv52(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    s8, h9, r10 = L("cctv52")
    if t >= r10["start"]: img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(20 * math.sin(t * 6)))))
    draw_char(img, "H", 200, 1080, t, "shock" if t >= h9["start"] else "det", 0.72, arms=(-20, 20))
    draw_char(img, "S", 470, 1090, t, "happy" if t < h9["start"] else "shock", 0.68, arms=(-150, 20), hold=hold_phone if t < s8["end"] else None)
    rx = lerp(1350, 880, eo((t - r10["start"] + 0.25) / 0.35))
    if t >= r10["start"] - 0.25: draw_char(img, "R", rx, 1060, t, "det", 0.8, arms=(-150, -150))
    if t < h9["start"]:
        k = t - s8["start"]
        paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 740, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("SETH SAHAB KA", INK), ("CAMERA DEKHO!", (200, 60, 120))], 56, tail="left"), 620, 400, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("📹", 100), 960, 600, eob((k - 0.4) / 0.25))
    elif t < r10["start"]:
        k = t - h9["start"]
        paste_c(img, cctv52_card(), 770, 620, 0.95 * eob(k / 0.25), rot=2)
        ct = word_t(h9, "chain", h9["start"] + 1.8)
        if t > ct - 0.1:
            circle52(img, 884, 720, 85, (t - ct + 0.1) / 0.35)
            paste_c(img, glow_text("SONE KI CHAIN!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 220, eob((t - ct + 0.1) / 0.2), rot=-3)
    else:
        k = t - r10["start"]
        paste_c(img, cctv52_card(), 540, 560, 0.55, rot=-3)
        paste_c(img, pill("SETH RAUF • DHABE KA MALIK", 40, WHITE, (40, 110, 70)), 640, 200, eob(k / 0.2), rot=3)
        ft = word_t(r10, "faraz", r10["start"] + 0.2)
        if t > ft - 0.1:
            paste_c(img, glow_text("FARAZ KA AADMI!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 320, eob((t - ft + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("😡", 100), 980, 560, eob((t - ft) / 0.25))

def sc_win52(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    r11, h12 = L("win52")
    draw_char(img, "R", 560, 1040, t, "happy", 0.66, arms=(-150, 20), laugh=t >= h12["start"])
    thela(img, 540, 1330, t)
    queue50(img, t, n=3, x0=1160, gap=170, sc=0.5)
    draw_char(img, "H", 200, 1070, t, "happy", 0.8, arms=(-20, 110), hold=hold_cup_r52, laugh=t >= h12["start"] + 0.2)
    if t < h12["start"]:
        k = t - r11["start"]
        paste_c(img, bubble([("SAB KO", INK), ("MUFT CHAI!", (40, 140, 80))], 64, tail="right"), 560, 380, eob(k / 0.2))
        mt = word_t(r11, "meri", r11["start"] + 1.4)
        if t > mt - 0.1: stamp(img, "SETH KI TARAF SE!", W / 2, 600, t - mt + 0.1, (40, 150, 90), -5, 100)
    else:
        k = t - h12["start"]
        paste_c(img, pill("LINE WAPAS!", 64, YEL, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("AAJ BHI BACH GAYE!", "Anton-Regular.ttf", 110, WHITE, (40, 190, 110)), W / 2, 400, eob((k - 0.4) / 0.25), rot=-3)
        for j in range(3): paste_c(img, emoji("🎉" if j != 1 else "☕", 80), 360 + j * 180, 570 + 15 * math.sin(t * 8 + j), eob((k - 0.5 - j * 0.1) / 0.25))

def sc_cliff52(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("night"))
    bt, h14, h15, ol = L("cliff52")
    img.alpha_composite(Image.new("RGBA", (W, H), (160, 20, 30, 30 + int(25 * math.sin(t * 6)))))
    thela(img, 760, 1330, t, hot=False)
    draw_char(img, "H", 260, 1080, t, "shock", 0.8, arms=(-20, 20))
    if t < h14["start"]:
        stamp(img, "SHAAM KO…", W / 2, 360, t - bt["start"], RED, -6, 150)
    elif t < h15["start"]:
        k = t - h14["start"]
        paste_c(img, notice52(), 740, 700, 0.9 * eob(k / 0.25), rot=4)
        pt = word_t(h14, "permit", h14["start"] + 1.6)
        if t > pt - 0.1:
            paste_c(img, glow_text("PERMIT CANCEL!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 250, eob((t - pt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 20))
            paste_c(img, emoji("😨", 100), 150, 640, eob((t - pt) / 0.25))
    elif t < ol["start"] - 0.1:
        k = t - h15["start"]
        img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
        paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
        a_ = word_t(h15, "police", h15["start"] + 1.2); b_ = word_t(h15, "faraz", h15["start"] + 1.8)
        if t > a_ - 0.1: paste_c(img, pill("1  POLICE", 70, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
        if t > b_ - 0.1: paste_c(img, pill("2  FARAZ SE BAAT", 70, RED, WHITE), W / 2, 720, eob((t - b_ + 0.1) / 0.2), rot=2)
        cm = word_t(h15, "comment", h15["start"] + 3.6)
        if t > cm - 0.2:
            paste_c(img, pill("COMMENT KARO!", 54, YEL, INK), W / 2, 880, eob((t - cm + 0.2) / 0.2) * (1 + 0.05 * math.sin(t * 8)))

SC.update({"hook52": sc_hook52, "sugar52": sc_sugar52, "family52": sc_family52, "cctv52": sc_cctv52, "win52": sc_win52, "cliff52": sc_cliff52})

# ======================= Day 53: Thela Gaya (owner's script 2026-12-14, told by Hamid as a story: the committee took the thela at dawn;
# the babu didn't even look up - "Hazaar rupay jurmana, warna thela bhool jao"; Hamid paid Rs 1,000 of the Rs 1,200 meant for Ammi (Rs 200);
# Sadia: "Pagal ho? Ghar kya bhejoge?"; at the godaam Faraz sat next to the thela drinking chai - "Baith Hamid. Baat karni hai.";
# viewer question 1 = sunte / 2 = bhaga dete. No outro line, no follow card.)
def empty_spot53(img, x, y, k=1.0):
    """Where the thela stood: a dashed chalk outline + tyre tracks leading off-screen."""
    d = ImageDraw.Draw(img); a = int(255 * k)
    for j in range(14):
        x0 = x - 230 + j * 34; d.line([(x0, y - 20), (x0 + 18, y - 20)], fill=(250, 250, 240, a), width=7)
        d.line([(x0, y + 80), (x0 + 18, y + 80)], fill=(250, 250, 240, a), width=7)
    for yy in (y - 20, y + 80):
        pass
    d.line([(x - 230, y - 20), (x - 230, y + 80)], fill=(250, 250, 240, a), width=7); d.line([(x + 240, y - 20), (x + 240, y + 80)], fill=(250, 250, 240, a), width=7)
    for j in range(9):
        tx = x + 260 + j * 70
        d.rectangle([tx, y + 40, tx + 40, y + 52], fill=(70, 60, 55)); d.rectangle([tx + 20, y + 100, tx + 60, y + 112], fill=(70, 60, 55))
def truck_thela53(img, x, y, t, sc=0.8):
    """Committee pickup driving off with Hamid's thela on its back."""
    paste_c(img, thela_img(False, kettle=False), x - 40 * sc, y - 190 * sc, sc * 0.72, rot=-6)
    tr = committee_truck(); tr = tr.resize((int(tr.width * sc), int(tr.height * sc)), Image.LANCZOS)
    paste_c(img, tr, x, y, 1.0)
    fl = (t * 3) % 1 < 0.5
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x + 120 * sc - 120, y - 130 * sc - 120, x + 120 * sc + 120, y - 130 * sc + 120], fill=((255, 120, 30, 110) if fl else (230, 40, 50, 90)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(40)))
@lru_cache(None)
def akhbar53():
    """Plain newspaper the babu hides behind (original, no real masthead)."""
    c = Image.new("RGBA", (360, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rectangle([0, 0, 359, 259], fill=(238, 234, 222), outline=INK, width=5); d.line([(180, 0), (180, 259)], fill=(170, 165, 150), width=3)
    d.text((90, 32), "KHABREN", font=fnt("Anton-Regular.ttf", 36), fill=INK, anchor="mm")
    for k in range(7):
        d.line([(16, 70 + k * 26), (164, 70 + k * 26)], fill=(160, 160, 165), width=6); d.line([(196, 30 + k * 30), (344, 30 + k * 30)], fill=(160, 160, 165), width=6)
    return c
def hold_notes1200(img, x, y, sc): paste_c(img, notes_img("1,200", 220), x + 130 * sc, y + 200 * sc, sc * 0.9, rot=-8)
def hold_notes200_53(img, x, y, sc): paste_c(img, notes_img(200, 180), x + 140 * sc, y + 200 * sc, sc * 0.75, rot=-12)
def hold_chai_l53(img, x, y, sc): paste_c(img, cup_img(), x - 236 * sc, y - 70 * sc, sc * 0.9, rot=8); steam(img, x - 236 * sc, y - 130 * sc, T_NOW[0], 2, 0.4 * sc)
def stool53(img, x, y, sc=1.0):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - 110 * sc, y - 20 * sc, x + 110 * sc, y + 20 * sc], radius=int(14 * sc), fill=(60, 110, 200), outline=INK, width=6)
    for sx in (-1, 1): d.line([(x + sx * 80 * sc, y + 20 * sc), (x + sx * 110 * sc, y + 190 * sc)], fill=(50, 90, 170), width=int(16 * sc))

def sc_hook53(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    (h0,) = L("hook53")
    img.alpha_composite(Image.new("RGBA", (W, H), (255, 220, 170, 40)))   # early-morning light
    empty_spot53(img, 600, 1290)
    gt = word_t(h0, "gaya", h0["start"] + 2.6); ct = word_t(h0, "committee", h0["start"] + 3.2)
    tx = lerp(700, 1500, eio((t - 0.3) / 4.0))
    truck_thela53(img, tx, 1180, t, 0.78)
    draw_char(img, "H", 260, 1060, t, "shock" if t > gt - 0.3 else "n", 0.86, arms=(-20, -150) if t > gt - 0.3 else (-20, 20))
    if t > HOOK_LEN - 0.2:
        paste_c(img, pill("SUBAH 6 BAJE", 50, WHITE, INK), W / 2, 520, eob((t - HOOK_LEN + 0.2) / 0.2), rot=-3)
    if t > gt - 0.1:
        paste_c(img, glow_text("THELA GAYA!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 670, eob((t - gt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 18))
    if t > ct - 0.1:
        paste_c(img, pill("COMMITTEE WALE LE GAYE", 50, RED, WHITE), W / 2, 820, eob((t - ct + 0.1) / 0.2), rot=2)
        paste_c(img, emoji("😨", 100), 900, 960, eob((t - ct) / 0.25))

def sc_office53(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_committee())
    h1, m2 = L("office53")
    draw_char(img, "M", 710, 700, t, "n" if t < m2["start"] else "det", 0.62, arms=(-20, 20))
    if t < m2["start"] + 0.2:   # nose in the newspaper: doesn't even look up
        paste_c(img, akhbar53(), 710, 640 + 10 * math.sin(t * 2), 1.0, rot=-2)
    khirki_bars(img)
    draw_char(img, "H", 230, 1200, t, "sad" if t < m2["start"] else "shock", 0.74, arms=(-20, 20))
    if t < m2["start"]:
        k = t - h1["start"]
        paste_c(img, pill("COMMITTEE DAFTAR", 54, WHITE, INK), W / 2, 170, eob(k / 0.2), rot=-3)
        dt_ = word_t(h1, "dekha", h1["start"] + 1.8)
        if t > dt_ - 0.1:
            paste_c(img, glow_text("DEKHA BHI NAHI…", "Anton-Regular.ttf", 104, WHITE, (90, 160, 255)), W / 2, 300, eob((t - dt_ + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("🙄", 100), 960, 420, eob((t - dt_) / 0.25))
    else:
        k = t - m2["start"]
        stamp(img, "Rs 1,000 JURMANA", W / 2, 260, k, RED, -5, 110)
        wt = word_t(m2, "warna", m2["start"] + 1.6)
        if t > wt - 0.1:
            paste_c(img, pill("WARNA THELA BHOOL JAO!", 52, INK, WHITE), W / 2, 1000, eob((t - wt + 0.1) / 0.2), rot=2)

def sc_pay53(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_committee())
    (h3,) = L("pay53")
    at = word_t(h3, "ammi", h3["start"] + 1.6); dt_ = word_t(h3, "de", h3["start"] + 3.0)
    draw_char(img, "M", 710, 700, t, "happy" if t > dt_ else "det", 0.62, arms=(-20, 20))
    khirki_bars(img)
    if t > dt_ - 0.1:   # notes slide through the khirki
        k = eo((t - dt_ + 0.1) / 0.5)
        paste_c(img, notes_img(1000, 200), lerp(430, 710, k), lerp(1100, 880, k), 0.9 * (1 - 0.3 * k), rot=-8)
    draw_char(img, "H", 230, 1200, t, "sad", 0.74, arms=(-20, 110), hold=hold_notes1200 if t < dt_ - 0.1 else hold_notes200_53)
    k = t - h3["start"]
    paste_c(img, pill("JEB MEIN: Rs 1,200", 56, WHITE, GRN), W / 2, 190, eob(k / 0.2), rot=-3)
    if t > at - 0.1:
        paste_c(img, pill("AMMI KO BHEJNE THE…", 50, (230, 90, 140), WHITE), W / 2, 330, eob((t - at + 0.1) / 0.2), rot=2)
        paste_c(img, emoji("🏠", 90), 930, 330, eob((t - at) / 0.25))
    if t > dt_ - 0.1:
        paste_c(img, glow_text("DE DIYE.", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 1010, eob((t - dt_ + 0.1) / 0.2), rot=-4)

def sc_sadia53(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("day"))
    s4, h5 = L("sadia53")
    empty_spot53(img, 560, 1300, 0.7)
    draw_char(img, "S", 790, 1080, t, "shock" if t < h5["start"] else "sad", 0.78, arms=(-150, -150) if t < h5["start"] else (-20, 20))
    draw_char(img, "H", 260, 1070, t, "n" if t < h5["start"] else "happy", 0.8, arms=(-20, 20) if t < h5["start"] else (-150, 20), hold=hold_notes200_53 if t < h5["start"] else None)
    if t < h5["start"]:
        k = t - s4["start"]
        paste_c(img, pill("SADIA • CHAI PARTNER", 40, WHITE, (200, 60, 120)), 740, 200, eob(k / 0.2), rot=3)
        paste_c(img, bubble([("PAGAL HO?", RED), ("GHAR KYA BHEJOGE?", INK)], 54, tail="right"), 600, 420, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("😟", 100), 980, 610, eob((k - 0.4) / 0.25))
    else:
        k = t - h5["start"]
        paste_c(img, bubble([("DEKH LENGE YAAR.", INK)], 54, tail="left"), 420, 360, eob(k / 0.2))
        pt = word_t(h5, "thela", h5["start"] + 1.4)
        if t > pt - 0.1:
            paste_c(img, pill("THELA HOGA TOH PAISE BHI AAYENGE", 40, YEL, INK), W / 2, 560, eob((t - pt + 0.1) / 0.2), rot=-2)
            paste_c(img, emoji("🤞", 90), 920, 700, eob((t - pt) / 0.25))

def sc_yard53(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_godown())
    bt, h6, h7 = L("yard53")
    paste_c(img, thela_img(False), 640, 1180, 0.8, rot=2)   # Hamid's thela, outside the fence
    fm = "happy" if t >= h7["start"] else "det"
    sip = t >= h6["start"] - 0.2 and t < h7["start"] + 0.6
    draw_faraz(img, 880, 1130, t, fm, 0.74, arms=(-150, 20) if sip else ((-20, 20) if t < h7["start"] else (-150, 20)), hold=hold_chai_l53 if sip else None)
    stool53(img, 880, 1330, 0.85)
    draw_char(img, "H", 230, 1080, t, "shock" if t < h7["start"] else "det", 0.8, arms=(-20, 20))
    if t < h6["start"]:
        stamp(img, "GODAAM…", W / 2, 260, t - bt["start"], INK, -6, 130)
    elif t < h7["start"]:
        k = t - h6["start"]
        ft = word_t(h6, "faraz", h6["start"] + 1.8)
        if t > ft - 0.1:
            paste_c(img, glow_text("FARAZ!", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 280, eob((t - ft + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 18))
            paste_c(img, emoji("☕", 100), 960, 520, eob((t - ft) / 0.25))
            paste_c(img, pill("MERE THELE KE PAAS…", 44, WHITE, INK), W / 2, 440, eob((t - ft - 0.3) / 0.2), rot=2)
    else:
        k = t - h7["start"]
        paste_c(img, pill("FARAZ • MUSKURA RAHA THA", 40, WHITE, (20, 20, 26)), 720, 200, eob(k / 0.2), rot=3)
        bt2 = word_t(h7, "baith", h7["start"] + 1.4)
        if t > bt2 - 0.1:
            paste_c(img, bubble([("BAITH HAMID.", INK), ("BAAT KARNI HAI.", RED)], 58, tail="right"), 600, 420, eob((t - bt2 + 0.1) / 0.2))
            paste_c(img, emoji("😏", 100), 980, 620, eob((t - bt2) / 0.25))

def sc_cliff53(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_godown())
    h8, h9, h10 = L("cliff53")
    paste_c(img, thela_img(False), 640, 1180, 0.8, rot=2)
    draw_faraz(img, 880, 1130, t, "happy", 0.74, arms=(-20, 20))
    stool53(img, 880, 1330, 0.85)
    draw_char(img, "H", 230, 1080, t, "det", 0.8, arms=(-20, 20))
    k = t - h8["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h9, "sunte", h9["start"] + 0.1); b_ = word_t(h9, "bhaga", h9["start"] + 1.0)
    if t > a_ - 0.1: paste_c(img, pill("1  SUNTE", 76, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  BHAGA DETE", 76, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h10["start"] - 0.1:
        paste_c(img, pill("COMMENT KARO!", 58, YEL, INK), W / 2, 900, eob((t - h10["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h10["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook53": sc_hook53, "office53": sc_office53, "pay53": sc_pay53, "sadia53": sc_sadia53, "yard53": sc_yard53, "cliff53": sc_cliff53})

# ======================= Day 54: Paanch Lakh (owner's script 2026-12-14, told by Hamid): he sat down with Faraz, too tired to fight;
# Faraz: "thela mujhe bech de, warna roz uthwaunga"; Hamid: "Chai pi le Faraz, aaj aakhri free hai" and got up; Sadia had filmed it -
# 10 lakh views; that evening a huge line at the thela, Seth Rauf in it: "Bees saal pehle mera bhi thela utha tha... Yeh paanch lakh rakh.
# Dukaan khol."; hands shaking on the cheque. Viewer question 1 = Seth ko partner banate / 2 = udhaar samajh ke lautate.
@lru_cache(None)
def cheque54():
    """Original blank-bank cheque (no real bank): Pay Hamid, Rs 5,00,000, Rauf's scribble."""
    c = Image.new("RGBA", (620, 290), (0, 0, 0, 0)); d = ImageDraw.Draw(c)
    d.rounded_rectangle([0, 0, 619, 289], radius=16, fill=(214, 236, 222), outline=INK, width=6)
    for k in range(0, 620, 22): d.line([(k, 6), (k - 40, 284)], fill=(200, 226, 210), width=2)
    d.text((24, 22), "CHEQUE", font=fnt("Anton-Regular.ttf", 40), fill=(30, 100, 70))
    d.text((596, 30), "15-12", font=fnt("Poppins-Black.ttf", 24), fill=INK, anchor="ra")
    d.text((24, 92), "PAY: HAMID", font=fnt("Poppins-Black.ttf", 34), fill=INK)
    d.line([(24, 140), (420, 140)], fill=(120, 130, 125), width=3)
    d.text((24, 150), "PAANCH LAKH ONLY", font=fnt("Poppins-Black.ttf", 26), fill=(60, 70, 66))
    d.rounded_rectangle([370, 190, 600, 250], radius=10, fill=WHITE, outline=INK, width=4)
    d.text((485, 220), "Rs 5,00,000", font=fnt("Anton-Regular.ttf", 38), fill=RED, anchor="mm")
    pts = [(40 + k * 14, 238 + 14 * math.sin(k * 1.3)) for k in range(16)]
    d.line(pts, fill=(30, 50, 140), width=5); d.text((40, 255), "S. RAUF", font=fnt("Poppins-Black.ttf", 18), fill=(90, 90, 100))
    return c
def hold_cheque_l54(img, x, y, sc): paste_c(img, cheque54(), x - 250 * sc, y + 120 * sc, sc * 0.75, rot=6)
def hold_cheque_r54(img, x, y, sc):
    paste_c(img, cheque54(), x + 160 * sc, y + 150 * sc, sc * 0.8, rot=-6 + 3.5 * math.sin(T_NOW[0] * 38))   # shaking hands
def hold_phone_rec54(img, x, y, sc):
    paste_c(img, phone_img(True), x + 150 * sc, y + 60 * sc, sc * 0.85, rot=-8)
    if (T_NOW[0] * 2) % 1 < 0.6: ImageDraw.Draw(img).ellipse([x + 205 * sc, y - 60 * sc, x + 235 * sc, y - 30 * sc], fill=(235, 30, 40))
@lru_cache(None)
def viral_card54(views):
    w_, h_ = 560, 600
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=46, fill=(25, 25, 32), outline=INK, width=8)
    d.rounded_rectangle([24, 24, w_ - 25, h_ - 25], radius=28, fill=WHITE)
    th = grad((160, 120, 90), (90, 70, 60), 280).crop((0, 0, 220, 280)); fr.alpha_composite(th, (40, 50))
    t_ = thela_img(False); r = 190 / t_.width; t_ = t_.resize((190, int(t_.height * r)), Image.LANCZOS); fr.alpha_composite(t_, (55, 320 - t_.height))
    d.polygon([(130, 150), (130, 210), (180, 180)], fill=WHITE, outline=INK)
    d.text((400, 110), "VIRAL", font=fnt("Anton-Regular.ttf", 70), fill=RED, anchor="mm")
    d.text((400, 210), views, font=fnt("Anton-Regular.ttf", 56), fill=INK, anchor="mm")
    d.text((400, 270), "VIEWS", font=fnt("Poppins-Black.ttf", 32), fill=(120, 120, 130), anchor="mm")
    d.text((w_ / 2, 400), "'AAJ AAKHRI FREE HAI'", font=fnt("Poppins-Black.ttf", 32), fill=INK, anchor="mm")
    d.text((w_ / 2, 470), "92K LIKES • 14K COMMENTS", font=fnt("Poppins-Black.ttf", 28), fill=(200, 60, 120), anchor="mm")
    return fr
def godown_set54(img, t):
    img.alpha_composite(bg_godown())
    paste_c(img, thela_img(False), 640, 1180, 0.8, rot=2)

def sc_hook54(img, t, lt):
    T_NOW[0] = t
    godown_set54(img, t)
    (h0,) = L("hook54")
    draw_faraz(img, 880, 1130, t, "happy", 0.74, arms=(-150, 20), hold=hold_chai_l53)
    stool53(img, 880, 1330, 0.85)
    stool53(img, 300, 1330, 0.85)
    sit = word_t(h0, "baith", h0["start"] + 0.5)
    draw_char(img, "H", 300, lerp(1080, 1130, eo((t - sit) / 0.4)), t, "sad", 0.8, arms=(-20, 20))
    if t > HOOK_LEN - 0.1:
        paste_c(img, glow_text("MAIN BAITH GAYA…", "Anton-Regular.ttf", 110, WHITE, (90, 160, 255)), W / 2, 300, eob((t - HOOK_LEN + 0.1) / 0.2), rot=-3)
    tt = word_t(h0, "thak", h0["start"] + 3.0)
    if t > tt - 0.1:
        paste_c(img, pill("SHAYAD THAK GAYA THA", 54, INK, WHITE), W / 2, 470, eob((t - tt + 0.1) / 0.2), rot=2)
        paste_c(img, emoji("😩", 100), 300, 880, eob((t - tt) / 0.25))

def sc_deal54(img, t, lt):
    T_NOW[0] = t
    godown_set54(img, t)
    h1, h2 = L("deal54")
    stool53(img, 880, 1330, 0.85); stool53(img, 300, 1330, 0.85)
    if t < h2["start"]:
        draw_faraz(img, 880, 1100, t, "det", 0.74, arms=(-130, 20))
        draw_char(img, "H", 300, 1130, t, "sad", 0.8, arms=(-20, 20))
        k = t - h1["start"]
        paste_c(img, pill("FARAZ BOLA…", 44, WHITE, (20, 20, 26)), 720, 200, eob(k / 0.2), rot=3)
        bt = word_t(h1, "bech", h1["start"] + 1.2)
        if t > bt - 0.2:
            paste_c(img, bubble([("THELA MUJHE", INK), ("BECH DE!", RED)], 60, tail="right"), 600, 420, eob((t - bt + 0.2) / 0.2))
        wt = word_t(h1, "warna", h1["start"] + 2.4)
        if t > wt - 0.1:
            paste_c(img, pill("WARNA ROZ UTHWAUNGA!", 54, RED, WHITE), W / 2, 640, eob((t - wt + 0.1) / 0.2), rot=-2)
            paste_c(img, emoji("😠", 100), 960, 820, eob((t - wt) / 0.25))
    else:
        ut = word_t(h2, "uth", h2["start"] + 3.8)
        fm = "shock" if t > ut else "det"
        draw_faraz(img, 880, 1100, t, fm, 0.74, arms=(-20, 20) if t > ut else (-150, 20), hold=None if t > ut else hold_chai_l53)
        hx = lerp(300, -260, eio((t - ut) / 1.0)) if t > ut else 300
        draw_char(img, "H", hx, 1080 if t > ut - 0.3 else 1130, t, "happy" if t > ut - 0.3 else "det", 0.8, arms=(-20, 20))
        k = t - h2["start"]
        ct = word_t(h2, "chai", h2["start"] + 0.8)
        if t > ct - 0.1 and t < ut:
            paste_c(img, bubble([("CHAI PI LE FARAZ,", INK), ("AAJ AAKHRI FREE HAI.", RED)], 52, tail="left"), 520, 420, eob((t - ct + 0.1) / 0.2))
            paste_c(img, emoji("☕", 100), 940, 620, eob((t - ct) / 0.25))
        if t > ut - 0.1:
            paste_c(img, glow_text("AUR UTH GAYA!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 380, eob((t - ut + 0.1) / 0.2), rot=-4)
            paste_c(img, emoji("😎", 110), W / 2, 560, eob((t - ut) / 0.25))

def sc_video54(img, t, lt):
    T_NOW[0] = t
    h3, s4 = L("video54")
    if t < s4["start"]:
        godown_set54(img, t)
        draw_faraz(img, 400, 1100, t, "shock", 0.6, arms=(-20, 20)); stool53(img, 400, 1290, 0.7)
        draw_char(img, "S", 800, 1060, t, "happy", 0.78, arms=(-20, -150), hold=hold_phone_rec54)
        k = t - h3["start"]
        paste_c(img, pill("MUJHE KHABAR HI NAHI THI…", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        vt = word_t(h3, "video", h3["start"] + 1.8)
        if t > vt - 0.1:
            paste_c(img, glow_text("SADIA VIDEO BANA RAHI THI!", "Anton-Regular.ttf", 84, YEL, (230, 60, 70)), W / 2, 380, eob((t - vt + 0.1) / 0.2), rot=-3)
            paste_c(img, pill("REC", 50, (235, 30, 40), WHITE), 860, 560, eob((t - vt) / 0.2) * (1 + 0.05 * math.sin(t * 9)))
    else:
        img.alpha_composite(bg_rauf("day"))
        paste_c(img, thela_img(False), 560, 1240, 0.7, rot=-2)
        draw_char(img, "H", 230, 1080, t, "shock", 0.78, arms=(-20, -150))
        draw_char(img, "S", 860, 1080, t, "happy", 0.78, arms=(-150, -150))
        k = t - s4["start"]
        v = int(lerp(120, 1000, eo((k - 0.6) / 1.8)))
        lab = "10 LAKH" if v >= 1000 else (f"{v // 100}.{v % 100 // 10} LAKH" if v >= 100 else f"{v}K")
        paste_c(img, viral_card54(lab), W / 2, 640, 0.95 * eob(k / 0.25), rot=3)
        dt_ = word_t(s4, "das", s4["start"] + 1.4)
        if t > dt_ - 0.1:
            paste_c(img, glow_text("DAS LAKH LOG!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 250, eob((t - dt_ + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 18))
            for j in range(3): paste_c(img, emoji("🔥", 80), (110, 970, 540)[j], (560, 560, 1030)[j], eob((t - dt_ - 0.2 - j * 0.1) / 0.2), rot=10 * math.sin(t * 8 + j))

def sc_line54(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("night"))
    (h5,) = L("line54")
    paste_c(img, thela_img(False), 230, 1240, 0.62, rot=-2)
    draw_char(img, "H", 200, 1010, t, "happy", 0.62, arms=(-20, -150), hold=None)
    heads = ["P", "N", "W", "K"]
    for j, x in enumerate((480, 620, 760, 900)):
        draw_char(img, heads[j], x, 1110 + 6 * math.sin(t * 5 + j), t, "happy", 0.5, arms=(-20, 20))
    rt = word_t(h5, "seth", h5["start"] + 3.4)
    if t > rt - 0.3:
        draw_char(img, "R", lerp(1300, 1010, eo((t - rt + 0.3) / 0.5)), 1090, t, "n", 0.56, arms=(-20, 20))
    k = t - h5["start"]
    paste_c(img, pill("SHAAM KO…", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    it = word_t(h5, "itni", h5["start"] + 1.4)
    if t > it - 0.1 and t < rt - 0.2:
        paste_c(img, glow_text("ITNI LAMBI LINE!", "Anton-Regular.ttf", 120, YEL, (255, 120, 40)), W / 2, 380, eob((t - it + 0.1) / 0.2), rot=-3)
        paste_c(img, emoji("😲", 100), W / 2, 560, eob((t - it) / 0.25))
    if t > rt - 0.1:
        paste_c(img, glow_text("LINE MEIN SETH RAUF?!", "Anton-Regular.ttf", 96, YEL, (230, 60, 70)), W / 2, 380, eob((t - rt + 0.1) / 0.2), rot=-3)
        paste_c(img, emoji("👀", 100), 1010, 760, eob((t - rt) / 0.25))

def sc_rauf54(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("night"))
    r6, r7 = L("rauf54")
    paste_c(img, thela_img(False), 560, 1250, 0.6, rot=-2)
    gv = word_t(r7, "paanch", r7["start"] + 0.6)
    draw_char(img, "R", 800, 1060, t, "det" if t < r7["start"] else "happy", 0.8, arms=((-120, 20) if t > gv - 0.3 else (-20, 20)), hold=hold_cheque_l54 if t > gv - 0.3 else None)
    draw_char(img, "H", 250, 1080, t, "sad" if t < r7["start"] else "shock", 0.78, arms=(-20, 20))
    if t < r7["start"]:
        k = t - r6["start"]
        fb = Image.new("RGBA", (440, 330), (0, 0, 0, 0)); fd = ImageDraw.Draw(fb)
        fd.rounded_rectangle([0, 0, 439, 329], radius=20, fill=(196, 170, 130), outline=INK, width=7)
        tl = thela_img(False).convert("L").convert("RGBA"); r = 300 / tl.width; tl = tl.resize((300, int(tl.height * r)), Image.LANCZOS)
        fb.alpha_composite(tl, (70, 300 - tl.height)); fd.text((220, 40), "20 SAAL PEHLE…", font=fnt("Anton-Regular.ttf", 44), fill=INK, anchor="mm")
        paste_c(img, fb, W / 2, 420, eob(k / 0.25), rot=-3)
        kt = word_t(r6, "koi", r6["start"] + 3.0)
        if t > kt - 0.1:
            paste_c(img, pill("MERE SAATH KOI NAHI THA", 50, (40, 60, 120), WHITE), W / 2, 680, eob((t - kt + 0.1) / 0.2), rot=2)
            paste_c(img, emoji("🥺", 90), 950, 820, eob((t - kt) / 0.25))
    else:
        if t > gv - 0.1:
            paste_c(img, glow_text("5 LAKH!", "Anton-Regular.ttf", 170, YEL, (40, 160, 90)), W / 2, 330, eob((t - gv + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 18))
        dk = word_t(r7, "dukaan", r7["start"] + 1.4)
        if t > dk - 0.1:
            paste_c(img, pill("DUKAAN KHOL.", 64, WHITE, (30, 100, 70)), W / 2, 520, eob((t - dk + 0.1) / 0.2), rot=2)
            paste_c(img, emoji("🏪", 100), 940, 660, eob((t - dk) / 0.25))

def sc_check54(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("night"))
    img.alpha_composite(Image.new("RGBA", (W, H), (255, 220, 120, 30)))
    (h8,) = L("check54")
    draw_char(img, "H", 420, 900, t, "shock", 1.15, arms=(-20, -110), hold=hold_cheque_r54)
    d = ImageDraw.Draw(img)
    for j in range(4):   # shake lines
        a = (T_NOW[0] * 30 + j) % 2
        d.arc([560 + j * 30, 1000 - j * 40, 980 + j * 30, 1400 - j * 40], 300, 340, fill=YEL, width=8)
    k = t - h8["start"]
    paste_c(img, pill("CHECK PAKDA…", 54, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    ht = word_t(h8, "haath", h8["start"] + 1.0)
    if t > ht - 0.1:
        paste_c(img, glow_text("HAATH KAANP RAHE THE", "Anton-Regular.ttf", 92, YEL, (230, 60, 70)), W / 2 + 6 * math.sin(t * 40), 380, eob((t - ht + 0.1) / 0.2), rot=-3)

def sc_cliff54(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_rauf("night"))
    h9, h10, h11 = L("cliff54")
    draw_char(img, "R", 800, 1060, t, "happy", 0.8, arms=(-20, 20))
    draw_char(img, "H", 250, 1080, t, "det", 0.78, arms=(-20, 110), hold=hold_cheque_r54)
    k = t - h9["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h10, "partner", h10["start"] + 0.6); b_ = word_t(h10, "udhaar", h10["start"] + 1.8)
    if t > a_ - 0.2: paste_c(img, pill("1  PARTNER BANATE", 70, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.2) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  UDHAAR, LAUTATE", 70, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h11["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 900, eob((t - h11["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h11["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook54": sc_hook54, "deal54": sc_deal54, "video54": sc_video54, "line54": sc_line54, "rauf54": sc_rauf54, "check54": sc_check54, "cliff54": sc_cliff54})

# ======================= DAY 55: Pehli Dukaan (owner's story script) - first shop opposite the college, Bilal's "HAMID CHAE" board,
# morning shutter, line across the road, Ammi's video call, a week's sale of Rs 2 lakh.
@lru_cache(None)
def shop_img55(board="HAMID CHAE", openk=1.0, lit=True, night=False):
    """Hamid's first chai shop (original): concrete block, hand-painted green board, rolling shutter (openk 0..1), warm interior."""
    w_, h_ = 900, 760
    im = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    wall = (205, 190, 170) if not night else (120, 110, 120)
    d.rectangle([0, 0, w_ - 1, h_ - 1], fill=wall, outline=INK, width=8)
    d.rectangle([0, 0, w_ - 1, 26], fill=mixc(wall, (0, 0, 0), 0.25), outline=INK, width=6)
    # interior
    ix0, iy0, ix1, iy1 = 70, 250, 830, 760
    inner = (255, 214, 140) if lit else (70, 60, 60)
    d.rectangle([ix0, iy0, ix1, iy1], fill=inner, outline=INK, width=6)
    d.rectangle([ix0, iy0 + 40, ix1, iy0 + 56], fill=(150, 100, 60))   # shelf
    for k in range(8):
        x = ix0 + 40 + k * 90; d.rounded_rectangle([x, iy0 + 4, x + 44, iy0 + 40], radius=6, fill=(240, 240, 235), outline=INK, width=3)
    d.rectangle([ix0 + 20, iy1 - 200, ix1 - 20, iy1 - 160], fill=(130, 85, 45), outline=INK, width=6)   # counter top
    d.rectangle([ix0 + 40, iy1 - 160, ix1 - 40, iy1], fill=(170, 115, 65), outline=INK, width=6)
    for x in range(ix0 + 100, ix1 - 40, 90): d.line([(x, iy1 - 156), (x, iy1)], fill=(140, 92, 50), width=4)
    if lit:
        paste_c(im, kettle_img(), ix0 + 160, iy1 - 250, 0.45); paste_c(im, kettle_img(), ix1 - 160, iy1 - 250, 0.45)
    # shutter (rolls up from the bottom)
    sh = int((iy1 - iy0) * (1 - openk))
    if sh > 0:
        d.rectangle([ix0, iy0, ix1, iy0 + sh], fill=(150, 155, 165), outline=INK, width=6)
        for y in range(iy0 + 18, iy0 + sh, 26): d.line([(ix0 + 4, y), (ix1 - 4, y)], fill=(110, 115, 125), width=5)
        d.rectangle([w_ / 2 - 50, iy0 + sh - 30, w_ / 2 + 50, iy0 + sh - 6], fill=(80, 80, 90), outline=INK, width=4)   # handle
    d.rectangle([ix0 - 10, iy0 - 20, ix1 + 10, iy0], fill=(90, 95, 105), outline=INK, width=5)   # shutter box
    # board
    d.rounded_rectangle([40, 50, w_ - 40, 220], radius=18, fill=(30, 110, 70) if board else (230, 225, 210), outline=INK, width=8)
    if board:
        d.text((w_ / 2, 118), board, font=fnt("Anton-Regular.ttf", 104), fill=(255, 230, 120), anchor="mm")
        d.text((w_ / 2, 196), "CHAI • PARATHA • COLLEGE KE SAAMNE", font=fnt("Poppins-Black.ttf", 26), fill=WHITE, anchor="mm")
    else:
        d.text((w_ / 2, 135), "KIRAYE KE LIYE", font=fnt("Anton-Regular.ttf", 84), fill=RED, anchor="mm")
    return im
def board_partial55(n):
    """Board text being painted letter by letter (n letters of HAMID CHAE)."""
    return "HAMID CHAE"[:n]
def college_card55():
    cv = bg_college().crop((60, 480, 1020, 1200)).resize((420, 315), Image.LANCZOS)
    fr = Image.new("RGBA", (450, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, 449, 379], radius=24, fill=WHITE, outline=INK, width=7)
    fr.alpha_composite(cv, (15, 15))
    d.text((225, 352), "BILKUL SAAMNE!", font=fnt("Anton-Regular.ttf", 36), fill=RED, anchor="mm")
    return fr
def hold_key55(img, x, y, sc):
    paste_c(img, emoji("🔑", 90), x + 160 * sc, y + 20 * sc, sc, rot=-20 + 10 * math.sin(T_NOW[0] * 6))
def hold_brush55(img, x, y, sc):
    paste_c(img, emoji("🖌", 80), x + 170 * sc, y - 90 * sc, sc, rot=-30 + 25 * math.sin(T_NOW[0] * 7))
def ladder55(img, x, y0, y1):
    d = ImageDraw.Draw(img)
    for dx in (-55, 55): d.line([(x + dx, y0), (x + dx * 1.25, y1)], fill=(150, 110, 60), width=14)
    for k in range(7):
        y = y0 + 30 + k * (y1 - y0 - 40) / 6; d.line([(x - 58, y), (x + 58, y)], fill=(150, 110, 60), width=10)

def sc_hook55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    (h0,) = L("hook55")
    paste_c(img, shop_img55("", 0.0, False), W / 2, 820, 1.0)
    draw_char(img, "H", 300, 1110, t, "happy", 0.82, arms=(-20, -150), hold=hold_key55)
    ct = word_t(h0, "college", h0["start"] + 1.0)
    if t > HOOK_LEN - 0.1:
        paste_c(img, glow_text("DUKAAN MILI!", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 260, eob((t - HOOK_LEN + 0.1) / 0.2), rot=-3)
    if t > ct - 0.1:
        paste_c(img, college_card55(), 800, 1180, eob((t - ct + 0.1) / 0.25), rot=4)

def sc_board55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("night"))
    h1, l2 = L("board55")
    ca = word_t(h1, "chae", h1["end"] - 0.8)
    # letters appear while Bilal paints, finishing right on the word "Chae"
    n = int(lerp(0, 10, eio((t - h1["start"]) / max(0.5, ca - h1["start"]))))
    paste_c(img, shop_img55(board_partial55(n) if n < 10 else "HAMID CHAE", 0.0, False, True), W / 2, 820, 1.0)
    ladder55(img, 760, 640, 1190)
    draw_char(img, "L", 760, 720, t, "happy", 0.6, arms=(-20, -160 + 20 * math.sin(t * 6)), hold=hold_brush55, laugh=t > l2["start"] and t < l2["end"])
    hm = "n" if t < ca else ("shock" if t < l2["start"] else "sad")
    draw_char(img, "H", 260, 1110, t, hm, 0.78, arms=(-20, 20) if t < ca else (-150, 20))
    if t < l2["start"]:
        k = t - h1["start"]
        paste_c(img, pill("RAAT KO… BILAL KA PAINT", 46, WHITE, (255, 130, 40)), W / 2, 220, eob(k / 0.2), rot=-3)
        cw = word_t(h1, "chai", h1["start"] + 2.6)
        if cw < t < ca - 0.1:
            paste_c(img, pill("LIKHNA THA: HAMID CHAI", 48, (40, 110, 70), WHITE), W / 2, 360, eob((t - cw) / 0.2), rot=2)
        if t > ca - 0.1:
            kk = t - ca + 0.1
            d = ImageDraw.Draw(img); r = 1 if kk > 0.15 else 0
            if r: d.ellipse([575, 495, 835, 625], outline=RED, width=12)
            paste_c(img, glow_text("\"HAMID CHAE\"?!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 330, eob(kk / 0.2), rot=-4)
            paste_c(img, emoji("🤦", 110), 260, 820, eob((kk - 0.1) / 0.25))
    else:
        k = t - l2["start"]
        paste_c(img, bubble([("YAAR,", INK), ("YEH STYLE HAI!", (255, 130, 40))], 56, tail="right"), 560, 300, eob(k / 0.2))
        paste_c(img, emoji("😎", 110), 920, 540, eob((k - 0.15) / 0.25), rot=8 * math.sin(t * 6))
        paste_c(img, emoji("🤦", 110), 260, 820, 1.0)

def sc_shutter55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("dawn"))
    (h3,) = L("shutter55")
    k = t - h3["start"]
    op = eio((t - h3["start"] - 0.3) / max(0.6, h3["end"] - h3["start"] - 0.4))
    paste_c(img, shop_img55("HAMID CHAE", op, op > 0.15), W / 2, 820, 1.0)
    hy = lerp(1110, 1080, op)
    draw_char(img, "H", W / 2, hy, t, "sad" if op < 0.9 else "shock", 0.82, arms=(-150, 150))
    paste_c(img, pill("SUBAH 7 BAJE", 48, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    dt = word_t(h3, "dar", h3["start"] + 1.4)
    if t > dt - 0.1:
        paste_c(img, pill("DAR LAG RAHA THA…", 54, (40, 60, 120), WHITE), W / 2, 340, eob((t - dt + 0.1) / 0.2), rot=2)
        paste_c(img, emoji("😰", 100), 880, 1000, eob((t - dt) / 0.25))
    kt = word_t(h3, "koi", h3["start"] + 3.0)
    if t > kt - 0.1:
        paste_c(img, glow_text("KOI AAYEGA BHI?", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 470, eob((t - kt + 0.1) / 0.2), rot=-3)

def sc_line55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    (h4,) = L("line55")
    paste_c(img, shop_img55("HAMID CHAE", 1.0, True), 760, 860, 0.62)
    draw_char(img, "H", 760, 900, t, "shock", 0.42, arms=(-20, -150))
    k = t - h4["start"]
    heads = ["P", "N", "W", "K", "C", "M", "Z", "T"]
    # line snakes out of the shop and across the road toward the viewer
    pts = [(560, 1150), (460, 1210), (360, 1270), (250, 1330), (140, 1390), (40, 1450), (-60, 1510)]
    for j, (x, y) in enumerate(pts):
        a = eo((k - j * 0.12) / 0.35)
        if a <= 0: continue
        draw_char(img, heads[j % len(heads)], x, lerp(y + 400, y, a) + 6 * math.sin(t * 5 + j), t, "happy", 0.5 + j * 0.04, arms=(-20, 20))
    paste_c(img, glow_text("LINE!", "Anton-Regular.ttf", 150, YEL, (255, 120, 40)), W / 2, 260, eob(k / 0.2), rot=-4)
    pt = word_t(h4, "paar", h4["start"] + 1.2)
    if t > pt - 0.1:
        paste_c(img, pill("SADAK KE PAAR TAK!", 58, RED, WHITE), W / 2, 420, eob((t - pt + 0.1) / 0.2), rot=3)
        paste_c(img, emoji("😲", 100), 920, 1040, eob((t - pt) / 0.25))

def sc_vcall55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("night"))
    h5, a6 = L("vcall55")
    paste_c(img, shop_img55("HAMID CHAE", 1.0, True, True), W / 2, 820, 1.0)
    draw_char(img, "H", 270, 1110, t, "happy", 0.8, arms=(-20, -150), hold=hold_phone)
    k = t - h5["start"]
    call_inset(img, "A", 780, 640, t, "happy" if t > a6["start"] else "n", label="AMMI • LAHORE", k=eob((k - 0.3) / 0.25), arms=(-20, 20))
    if t < a6["start"]:
        paste_c(img, pill("VIDEO CALL • RAAT 11 BAJE", 44, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("📱", 90), 160, 800, eob((k - 0.2) / 0.25))
    else:
        ka = t - a6["start"]
        paste_c(img, pill("ACHHA HAI BETA.", 50, WHITE, (230, 90, 140)), 780, 270, eob(ka / 0.2), rot=-2)
        kt = word_t(a6, "khaana", a6["start"] + 1.4)
        if t > kt - 0.2:
            paste_c(img, bubble([("TUNE KHAANA", INK), ("KHAYA?", (230, 90, 140))], 54, tail="right"), 690, 1080, eob((t - kt + 0.2) / 0.2))
            paste_c(img, emoji("🍲", 100), 970, 1250, eob((t - kt) / 0.25))

def sc_sale55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("night"))
    (h7,) = L("sale55")
    paste_c(img, shop_img55("HAMID CHAE", 1.0, True, True), W / 2, 820, 1.0)
    img.alpha_composite(Image.new("RGBA", (W, H), (10, 8, 24, 90)))
    k = t - h7["start"]
    v = int(lerp(0, 200000, eo((k - 0.6) / 1.6)))
    vs = f"{v // 100000},{v % 100000 // 1000:02d},{v % 1000:03d}" if v >= 100000 else f"{v // 1000},{v % 1000:03d}" if v >= 1000 else str(v)
    paste_c(img, pill("POORE HAFTE KI SALE", 50, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
    paste_c(img, glow_text(f"Rs {vs}", "Anton-Regular.ttf", 150, YEL, (40, 160, 90)), W / 2, 400, eob((k - 0.2) / 0.2), rot=-3)
    for j in range(3): paste_c(img, emoji("💸", 80), (150, 930, 540)[j], (300, 300, 560)[j], eob((k - 1.4 - j * 0.1) / 0.2), rot=12 * math.sin(t * 7 + j))
    at = word_t(h7, "ammi", h7["start"] + 2.6)
    draw_char(img, "H", 300, 1110, t, "happy" if t < at else "sad", 0.82, arms=(-20, 20))
    if t > at - 0.2:
        call_inset(img, "A", 790, 980, t, "n", label="AMMI", k=eob((t - at + 0.2) / 0.25), arms=(-20, 20))
        ft = word_t(h7, "fikar", h7["start"] + 4.0)
        if t > ft - 0.2:
            paste_c(img, pill("BAS KHAANE KI FIKAR", 52, (230, 90, 140), WHITE), W / 2, 620, eob((t - ft + 0.2) / 0.2), rot=2)
            paste_c(img, emoji("🥲", 100), 300, 800, eob((t - ft) / 0.25))

def sc_cliff55(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("night"))
    h8, h9, h10 = L("cliff55")
    paste_c(img, shop_img55("HAMID CHAE", 1.0, True, True), W / 2, 820, 1.0)
    draw_char(img, "H", 300, 1110, t, "det", 0.82, arms=(-20, 20))
    k = t - h8["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h9, "ghar", h9["start"] + 0.8); b_ = word_t(h9, "doosri", h9["start"] + 2.0)
    if t > a_ - 0.2: paste_c(img, pill("1  GHAR BHEJTE 🏠".replace(" 🏠", ""), 70, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.2) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  DOOSRI DUKAAN", 70, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h10["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 900, eob((t - h10["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h10["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook55": sc_hook55, "board55": sc_board55, "shutter55": sc_shutter55, "line55": sc_line55, "vcall55": sc_vcall55, "sale55": sc_sale55, "cliff55": sc_cliff55})

# ======================= DAY 56: Naqli Branch (owner's story script) - an angry customer blames "your other branch"; the fake
# "HAMID CHAI" shop (same name + colour, Faraz inside); Sadia: "is baar chhodna mat"; camera video + old complaint at the thana;
# Faraz led away: "Tu haarta kyun nahi?" - "Haara tha yaar. Bahut baar." Viewer question: 1 = maaf karte / 2 = andar rehne dete.
def counter56(img, x0=110, x1=890, y0=1000, y1=1200):
    """Front counter of a shop_img55 placed at (W/2, 820), redrawn over whoever stands 'inside'."""
    d = ImageDraw.Draw(img)
    d.rectangle([x0, y0, x1, y0 + 40], fill=(130, 85, 45), outline=INK, width=6)
    d.rectangle([x0 + 20, y0 + 40, x1 - 20, y1], fill=(170, 115, 65), outline=INK, width=6)
    for x in range(x0 + 80, x1 - 20, 90): d.line([(x, y0 + 44), (x, y1)], fill=(140, 92, 50), width=4)
def hold_belly56(img, x, y, sc):
    paste_c(img, emoji("🤢", 70), x + 120 * sc, y - 330 * sc, sc, rot=8 * math.sin(T_NOW[0] * 9))
def hold_cuffs56(img, x, y, sc):
    paste_c(img, emoji("🔗", 70), x, y + 60 * sc, sc, rot=10 * math.sin(T_NOW[0] * 6))
@lru_cache(None)
def cam_card56():
    """Phone showing camera footage of the fake shop (Faraz behind the HAMID CHAI board)."""
    w_, h_ = 480, 640
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=46, fill=(25, 25, 32), outline=INK, width=8)
    scr = grad((80, 90, 100), (40, 45, 55), h_ - 150).crop((0, 0, w_ - 60, h_ - 150))
    sh = shop_img55("HAMID CHAI", 1.0, True, False); r = (scr.width - 20) / sh.width
    sh = sh.resize((int(sh.width * r), int(sh.height * r)), Image.LANCZOS); scr.alpha_composite(sh, (10, scr.height - 20 - sh.height))
    sd = ImageDraw.Draw(scr)
    sd.rounded_rectangle([14, 14, 150, 60], radius=10, fill=(230, 30, 40)); sd.text((82, 37), "● REC", font=fnt("Poppins-Black.ttf", 26), fill=WHITE, anchor="mm")
    sd.text((scr.width - 16, 37), "CAM 2", font=fnt("Poppins-Black.ttf", 24), fill=WHITE, anchor="rm")
    fr.alpha_composite(scr, (30, 90))
    d.text((w_ / 2, 50), "CAMERA • VIDEO", font=fnt("Poppins-Black.ttf", 30), fill=WHITE, anchor="mm")
    return fr
@lru_cache(None)
def complaint56():
    w_, h_ = 360, 440
    fr = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(fr)
    d.rectangle([0, 0, w_ - 1, h_ - 1], fill=(250, 240, 205), outline=INK, width=6)
    d.text((w_ / 2, 50), "SHIKAYAT", font=fnt("Anton-Regular.ttf", 54), fill=RED, anchor="mm")
    d.text((w_ / 2, 100), "PURANI • FARAZ", font=fnt("Poppins-Black.ttf", 26), fill=INK, anchor="mm")
    for k in range(8): d.line([(36, 150 + k * 32), (w_ - 36 - (k % 3) * 30, 150 + k * 32)], fill=(150, 150, 160), width=5)
    return fr
def fake_set56(img, t, faraz=0.0):
    img.alpha_composite(bg_street("day"))
    paste_c(img, shop_img55("HAMID CHAI", 1.0, True), W / 2, 820, 1.0)
    if faraz > 0: draw_faraz(img, 540, lerp(1120, 1000, faraz), t, "happy", 0.62, arms=(-20, 20))
    counter56(img)

def sc_hook56(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    (h0,) = L("hook56")
    paste_c(img, shop_img55("HAMID CHAE", 1.0, True), W / 2, 820, 1.0)
    draw_char(img, "H", 760, 1110, t, "shock", 0.8, arms=(-20, -150), hold=hold_kettle_l52 if False else None)
    gx = lerp(-200, 290, eo((t - 0.2) / 0.5))
    draw_char(img, "W", gx, 1120, t, "det", 0.82, arms=(-150 + 20 * math.sin(t * 10), 110), hold=hold_belly56)
    bt = word_t(h0, "doosri", h0["start"] + 1.6)
    if t > bt - 0.2:
        paste_c(img, bubble([("TUMHARI DOOSRI BRANCH", INK), ("KI CHAI SE…", RED)], 50, tail="left"), 560, 300, eob((t - bt + 0.2) / 0.2))
    pt = word_t(h0, "pet", h0["start"] + 3.4)
    if t > pt - 0.1:
        paste_c(img, glow_text("PET KHARAB!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 1330, eob((t - pt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 16))

def sc_branch56(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    (h1,) = L("branch56")
    k = t - h1["start"]
    paste_c(img, shop_img55("HAMID CHAE", 1.0, True), 700, 900, 0.6)
    paste_c(img, pill("SIRF 1 DUKAAN", 46, (40, 110, 70), WHITE), 700, 640, eob((k - 0.3) / 0.2), rot=3)
    draw_char(img, "H", 280, 1110, t, "shock", 0.86, arms=(-150, 150))
    paste_c(img, glow_text("DOOSRI BRANCH?", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.2), rot=-3)
    for j in range(2): paste_c(img, emoji("❓", 100), (180, 400)[j], (560, 500)[j], eob((k - 0.4 - j * 0.15) / 0.25), rot=12 * math.sin(t * 6 + j))
    nt = word_t(h1, "nahi", h1["end"] - 0.6)
    if t > nt - 0.1: paste_c(img, emoji("🤔", 110), 900, 1300, eob((t - nt + 0.1) / 0.25))

def sc_fake56(img, t, lt):
    T_NOW[0] = t
    h2, s3 = L("fake56")
    ft = word_t(h2, "faraz", h2["end"] - 0.7)
    fake_set56(img, t, eo((t - ft + 0.2) / 0.3) if t > ft - 0.2 else 0.0)
    draw_char(img, "H", 190, 1150, t, "shock" if t > ft - 0.1 else "det", 0.76, arms=(-20, 20) if t < s3["start"] else (-20, -150))
    if t > h2["start"] + 0.8 or t > s3["start"]:
        draw_char(img, "S", 900, 1150, t, "det" if t > s3["start"] else "shock", 0.74, arms=(-150, 20) if t > s3["start"] else (-20, 20))
    d = ImageDraw.Draw(img)
    if t < s3["start"]:
        k = t - h2["start"]
        paste_c(img, pill("JAA KE DEKHA…", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        nt = word_t(h2, "naam", h2["start"] + 1.4)
        if t > nt - 0.1:
            if t > nt + 0.05: d.ellipse([110, 450, 890, 650], outline=RED, width=12)
            paste_c(img, pill("MERA NAAM!", 54, RED, WHITE), 300, 360, eob((t - nt + 0.1) / 0.2), rot=-4)
        rt = word_t(h2, "rang", h2["start"] + 2.4)
        if t > rt - 0.1: paste_c(img, pill("MERA RANG!", 54, (30, 110, 70), WHITE), 780, 360, eob((t - rt + 0.1) / 0.2), rot=4)
        if t > ft - 0.1:
            paste_c(img, glow_text("ANDAR FARAZ!", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 1420, eob((t - ft + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("😡", 100), 190, 760, eob((t - ft) / 0.25))
    else:
        k = t - s3["start"]
        paste_c(img, bubble([("IS BAAR", INK), ("CHHODNA MAT, HAMID.", RED)], 54, tail="right"), 560, 380, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("✊", 100), 980, 1340, eob((k - 0.3) / 0.25))

def sc_thana56(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t)
    (h4,) = L("thana56")
    lockup49(img)
    ct = word_t(h4, "camera", h4["start"] + 1.3)
    pt = word_t(h4, "purani", h4["start"] + 2.8)
    tt = word_t(h4, "thanedar", h4["start"] + 4.2)
    draw_char(img, "X", 520, 1040, t, "shock" if t > tt - 0.1 else "det", 0.8, arms=(-20, 20) if t < tt else (-150, 20))
    desk49(img)
    draw_char(img, "H", 860, 1080, t, "det", 0.8, arms=(-150, 20) if ct - 0.2 < t else (-20, 20))
    k = t - h4["start"]
    paste_c(img, glow_text("NAHI CHHODA!", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 250, eob(k / 0.2), rot=-3)
    if t > ct - 0.2: paste_c(img, cam_card56(), 300, 700, 0.8 * eob((t - ct + 0.2) / 0.25), rot=-5)
    if t > pt - 0.2:
        paste_c(img, complaint56(), 790, 680, 0.85 * eob((t - pt + 0.2) / 0.25), rot=5)
    if t > tt - 0.1:
        stamp(img, "SAB SAAMNE!", W / 2, 1330, t - tt + 0.1, RED, -5, 100)

def sc_arrest56(img, t, lt):
    T_NOW[0] = t
    h5, h6 = L("arrest56")
    img.alpha_composite(bg_street("night")); police_light(img, t, 900, 330)
    k = t - h5["start"]
    walk = eio((t - h5["start"]) / (h6["end"] - h5["start"]))
    fx = lerp(820, 600, walk)
    draw_char(img, "X", fx + 230, 1110, t, "det", 0.78, arms=(-150, 20))
    draw_faraz(img, fx, 1110, t, "sad" if t < h6["start"] else "shock", 0.76, arms=(-120, 120), hold=hold_cuffs56)
    draw_char(img, "H", 220, 1110, t, "det" if t < h6["start"] else "sad", 0.8, arms=(-20, 20))
    if t < h6["start"]:
        paste_c(img, pill("LE JAATE HUE…", 46, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        qt = word_t(h5, "tu", h5["start"] + 1.8)
        if t > qt - 0.2:
            paste_c(img, bubble([("TU HAARTA", INK), ("KYUN NAHI?", RED)], 64, tail="right"), 620, 470, eob((t - qt + 0.2) / 0.2))
    else:
        k6 = t - h6["start"]
        paste_c(img, bubble([("HAARA THA YAAR.", INK), ("BAHUT BAAR.", (40, 60, 120))], 60, tail="left"), 470, 330, eob(k6 / 0.2))
        # his old losses flash by: dummy phones, the lifted thela, the rain, the empty wallet
        for j, e in enumerate(("📱", "🛒", "🌧", "👛")):
            a = eob((k6 - 0.5 - j * 0.3) / 0.2)
            if a <= 0: continue
            x = 170 + j * 245
            paste_c(img, emoji(e, 100), x, 620, a)
            if k6 > 0.65 + j * 0.3:
                dd = ImageDraw.Draw(img); dd.line([(x - 55, 565), (x + 55, 675)], fill=RED, width=12); dd.line([(x + 55, 565), (x - 55, 675)], fill=RED, width=12)

def sc_cliff56(img, t, lt):
    T_NOW[0] = t
    thana_base(img, t)
    h7, h8, h9 = L("cliff56")
    draw_faraz(img, 200, 1100, t, "sad", 0.72, arms=(-20, 20))
    lockup49(img)
    draw_char(img, "H", 800, 1110, t, "det", 0.8, arms=(-20, 20))
    k = t - h7["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h8, "maaf", h8["start"] + 0.2); b_ = word_t(h8, "andar", h8["start"] + 1.4)
    if t > a_ - 0.2: paste_c(img, pill("1  MAAF KARTE", 70, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.2) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  ANDAR REHNE DETE", 66, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h9["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 900, eob((t - h9["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h9["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook56": sc_hook56, "branch56": sc_branch56, "fake56": sc_fake56, "thana56": sc_thana56, "arrest56": sc_arrest56, "cliff56": sc_cliff56})

# ======================= DAY 57: Wahi Babu (owner's story script) - six months later 10 "HAMID CHAI" shops across Karachi; Bilal is
# manager in an upside-down tie ("Ab mujhe sir bolo"); the same committee babu comes asking for work ("beti ki fees deni hai");
# flashback: the Rs 1,000 fine; then Hamid's own fee (Rs 2,00,000, torn admission form); "Kal se aa jao. Fees ki fikar mat karo."
# Viewer question: 1 = kaam dete / 2 = mana karte.
KHI_PINS57 = [(300, 520), (520, 470), (760, 540), (420, 700), (650, 720), (860, 760), (280, 880), (520, 930), (760, 960), (420, 1100)]
@lru_cache(None)
def karachi_map57():
    """Plain stylised city map (original): beige land, blue sea bottom-left, a few roads, 'KARACHI' label."""
    w_, h_ = 900, 900
    im = Image.new("RGBA", (w_, h_), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w_ - 1, h_ - 1], radius=40, fill=(240, 226, 190), outline=INK, width=8)
    d.polygon([(8, 640), (180, 700), (330, 820), (420, 892), (8, 892)], fill=(110, 170, 220))   # sea
    d.line([(8, 640), (180, 700), (330, 820), (420, 892)], fill=INK, width=6)
    for a, b in (((60, 120), (860, 300)), ((120, 820), (820, 140)), ((450, 20), (500, 880)), ((40, 420), (880, 560))):
        d.line([a, b], fill=(255, 250, 240), width=26); d.line([a, b], fill=(200, 185, 150), width=4)
    d.text((w_ - 40, h_ - 50), "KARACHI", font=fnt("Anton-Regular.ttf", 64), fill=(60, 70, 90), anchor="rm")
    return im
@lru_cache(None)
def pin57():
    p = Image.new("RGBA", (120, 150), (0, 0, 0, 0)); d = ImageDraw.Draw(p)
    d.polygon([(26, 70), (94, 70), (60, 146)], fill=(30, 110, 70), outline=INK)
    d.ellipse([10, 6, 110, 106], fill=(30, 110, 70), outline=INK, width=6)
    paste_c(p, emoji("☕", 56), 60, 56, 1.0)
    return p
def hold_tie_ulta57(img, x, y, sc):
    """Bilal's manager tie, worn upside down: wide end at the collar, the knot at his belly."""
    d = ImageDraw.Draw(img); bx = x; top = y + 70 * sc
    d.polygon([(bx - 46 * sc, top), (bx + 46 * sc, top), (bx + 22 * sc, top + 150 * sc), (bx - 22 * sc, top + 150 * sc)], fill=(40, 70, 170), outline=INK)
    for k in range(3): d.line([(bx - 36 * sc + k * 6 * sc, top + (20 + k * 40) * sc), (bx + 36 * sc - k * 6 * sc, top + (40 + k * 40) * sc)], fill=YEL, width=int(6 * sc))
    d.polygon([(bx - 22 * sc, top + 150 * sc), (bx + 22 * sc, top + 150 * sc), (bx + 30 * sc, top + 196 * sc), (bx - 30 * sc, top + 196 * sc)], fill=(30, 55, 140), outline=INK)
def badge57(txt="MANAGER"):
    return pill(txt, 30, WHITE, (30, 110, 70))
def hold_apron57(img, x, y, sc):
    paste_c(img, apron57(), x + 190 * sc, y + 170 * sc, sc * 0.8, rot=-8)
@lru_cache(None)
def apron57():
    a = Image.new("RGBA", (220, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(a)
    d.polygon([(50, 10), (170, 10), (210, 250), (10, 250)], fill=(30, 110, 70), outline=INK)
    d.rounded_rectangle([40, 90, 180, 150], radius=10, fill=(255, 230, 120), outline=INK, width=4)
    d.text((110, 120), "HAMID CHAI", font=fnt("Anton-Regular.ttf", 30), fill=INK, anchor="mm")
    return a
def sepia57(img, k=1.0):
    g = img.convert("L").convert("RGBA")
    tint = Image.new("RGBA", (W, H), (180, 140, 90, 255))
    sep = ImageChops.multiply(g, tint) if False else Image.blend(g, tint, 0.35)
    img.alpha_composite(Image.blend(img, sep, 0.85 * k))
    vg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(vg).rectangle([0, 0, W, H], outline=(20, 12, 4, int(160 * k)), width=60)
    img.alpha_composite(vg.filter(ImageFilter.GaussianBlur(40)))
def shop57(img, t, x=W / 2, y=820, s=1.0, night=False):
    paste_c(img, shop_img55("HAMID CHAI", 1.0, True, night), x, y, s)

def sc_hook57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(grad((40, 60, 110), (14, 18, 40)))
    (h0,) = L("hook57")
    paste_c(img, karachi_map57(), W / 2, 860, 1.0)
    dt = word_t(h0, "das", h0["start"] + 1.8)
    n = 0
    for j, (px, py) in enumerate(KHI_PINS57):
        a = eob((t - (dt - 0.6) - j * 0.12) / 0.2)
        if a <= 0: continue
        n += 1
        paste_c(img, pin57(), 90 + px, 260 + py - 60, a)
    if t > HOOK_LEN - 0.1:
        paste_c(img, pill("CHHE MAHINE BAAD…", 52, WHITE, INK), W / 2, 260, eob((t - HOOK_LEN + 0.1) / 0.2), rot=-3)
    if n:
        paste_c(img, glow_text(f"{n} \"HAMID CHAI\"", "Anton-Regular.ttf", 120, YEL, (40, 160, 90)), W / 2, 400, 1.0 if n > 1 else eob((t - dt + 0.6) / 0.2), rot=-3)
    draw_char(img, "H", 900, 1390, t, "happy", 0.5, arms=(-20, -150))

def sc_bilal57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    h1, l2 = L("bilal57")
    shop57(img, t, W / 2, 760, 0.9)
    draw_char(img, "L", 640, 1120, t, "happy", 0.86, arms=(-20, -150) if t > l2["start"] else (-20, 20), hold=hold_tie_ulta57, laugh=False)
    paste_c(img, badge57(), 640, 1480, 1.0)
    draw_char(img, "H", 220, 1150, t, "happy" if t < l2["start"] else "n", 0.74, arms=(-20, 20))
    if t < l2["start"]:
        k = t - h1["start"]
        paste_c(img, glow_text("MANAGER BILAL", "Anton-Regular.ttf", 110, YEL, (255, 120, 40)), W / 2, 240, eob(k / 0.2), rot=-3)
        tt = word_t(h1, "tie", h1["start"] + 1.6)
        if t > tt - 0.1: paste_c(img, pill("TIE PEHENTA HAI…", 48, WHITE, INK), W / 2, 380, eob((t - tt + 0.1) / 0.2), rot=2)
        ut = word_t(h1, "ulti", h1["end"] - 0.5)
        if t > ut - 0.1:
            d = ImageDraw.Draw(img); d.ellipse([540, 1150, 740, 1440], outline=RED, width=12)
            paste_c(img, glow_text("ULTI!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), 900, 1060, eob((t - ut + 0.1) / 0.2), rot=8)
            paste_c(img, emoji("🤦", 100), 220, 880, eob((t - ut) / 0.25))
    else:
        k = t - l2["start"]
        paste_c(img, bubble([("AB MUJHE", INK), ("SIR BOLO.", (255, 120, 40))], 60, tail="right"), 560, 330, eob(k / 0.2))
        paste_c(img, emoji("😎", 110), 930, 560, eob((k - 0.15) / 0.25), rot=8 * math.sin(t * 6))
        paste_c(img, emoji("🙄", 100), 220, 880, eob((k - 0.3) / 0.25))

def sc_babu57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    h3, m4 = L("babu57")
    shop57(img, t, W / 2, 760, 0.9)
    bt = word_t(h3, "babu", h3["start"] + 2.0)
    bx = lerp(1300, 760, eo((t - bt + 0.6) / 0.9))
    draw_char(img, "H", 260, 1120, t, "n" if t < bt else "shock", 0.8, arms=(-20, 20))
    draw_char(img, "M", bx, 1140, t, "sad", 0.78, arms=(-20, 20) if t < m4["start"] else (-110, 110))
    if t < m4["start"]:
        k = t - h3["start"]
        paste_c(img, pill("AUR EK DIN…", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
        if t > bt - 0.1:
            paste_c(img, glow_text("WAHI BABU!", "Anton-Regular.ttf", 140, YEL, (230, 60, 70)), W / 2, 340, eob((t - bt + 0.1) / 0.2), rot=-4 + 2 * math.sin(t * 16))
            paste_c(img, pill("COMMITTEE WALA", 44, (40, 60, 120), WHITE), W / 2, 450, eob((t - bt) / 0.2), rot=2)
        kt = word_t(h3, "kaam", h3["end"] - 1.0)
        if t > kt - 0.1:
            paste_c(img, pill("KAAM MAANGNE…", 54, RED, WHITE), 640, 1480, eob((t - kt + 0.1) / 0.2), rot=-2)
            paste_c(img, emoji("😳", 100), 260, 860, eob((t - kt) / 0.25))
    else:
        k = t - m4["start"]
        paste_c(img, bubble([("HAMID SAHAB,", INK), ("BETI KI FEES", RED), ("DENI HAI.", RED)], 54, tail="right"), 560, 360, eob(k / 0.2))
        paste_c(img, emoji("🎒", 110), 960, 640, eob((k - 0.6) / 0.25), rot=6 * math.sin(t * 4))

def sc_flash57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_committee())
    (h5,) = L("flash57")
    draw_char(img, "M", 710, 700, t, "det", 0.62, arms=(-20, 20))
    khirki_bars(img)
    k = t - h5["start"]
    nk = eo((k - 0.4) / 0.8)
    paste_c(img, notes_img(1000, 200), lerp(430, 710, nk), lerp(1100, 880, nk), 0.9 * (1 - 0.3 * nk), rot=-8)
    draw_char(img, "H", 230, 1200, t, "sad", 0.74, arms=(-20, 110))
    sepia57(img)
    paste_c(img, pill("6 MAHINE PEHLE…", 46, WHITE, INK), W / 2, 170, eob(k / 0.2), rot=-3)
    ht = word_t(h5, "hazaar", h5["start"] + 1.2)
    if t > ht - 0.1: stamp(img, "Rs 1,000 JURMANA", W / 2, 320, t - ht + 0.1, RED, -5, 100)
    yt = word_t(h5, "yaad", h5["end"] - 0.8)
    if t > yt - 0.2:
        paste_c(img, glow_text("SAB YAAD THA.", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 1460, eob((t - yt + 0.2) / 0.2), rot=-3)

def sc_fee57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    (h6,) = L("fee57")
    k = t - h6["start"]
    ph = phone_screen().copy(); d = ImageDraw.Draw(ph)
    d.text((50, 360), "Rs 2,00,000", font=fnt("Anton-Regular.ttf", 100), fill=RED)
    paste_c(img, ph, 720, 760, 0.72 * eob(k / 0.3), rot=4)
    tear = eo((k - 1.0) / 0.4)
    fp = form_paper()
    lh, rh = fp.crop((0, 0, 150, 400)), fp.crop((150, 0, 300, 400))
    paste_c(img, lh, 230 - 40 * tear, 1010, 0.9, rot=-6 - 14 * tear)
    paste_c(img, rh, 360 + 40 * tear, 1010, 0.9, rot=-6 + 14 * tear)
    draw_char(img, "H", 330, 1290, t, "sad", 0.6, arms=(-20, 20))
    sepia57(img)
    paste_c(img, pill("DAY 1 • LAHORE", 46, WHITE, INK), W / 2, 170, eob(k / 0.2), rot=-3)
    ft = word_t(h6, "fees", h6["start"] + 1.0)
    if t > ft - 0.2:
        paste_c(img, glow_text("MERI FEES…", "Anton-Regular.ttf", 130, YEL, (90, 160, 255)), W / 2, 320, eob((t - ft + 0.2) / 0.2), rot=-3)
        paste_c(img, emoji("🥲", 100), 900, 1300, eob((t - ft) / 0.25))

def sc_kal57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    (h7,) = L("kal57")
    shop57(img, t, W / 2, 760, 0.9)
    kt = word_t(h7, "kal", h7["start"] + 1.0)
    ft = word_t(h7, "fees", h7["start"] + 2.2)
    give = eo((t - kt) / 0.6) if t > kt else 0
    draw_char(img, "H", 300, 1120, t, "happy" if t > kt else "det", 0.8, arms=(-20, -60 - 40 * give), hold=hold_apron57 if give < 0.5 else None)
    draw_char(img, "M", 780, 1140, t, "happy" if t > ft else "shock", 0.78, arms=(-110 if give >= 0.5 else -20, 20), hold=(lambda im, x, y, s: paste_c(im, apron57(), x - 190 * s, y + 170 * s, s * 0.8, rot=8)) if give >= 0.5 else None)
    k = t - h7["start"]
    paste_c(img, pill("MAINE KAHA…", 50, WHITE, INK), W / 2, 220, eob(k / 0.2), rot=-3)
    if t > kt - 0.1:
        paste_c(img, bubble([("KAL SE", INK), ("AA JAO.", (30, 110, 70))], 64, tail="left"), 420, 360, eob((t - kt + 0.1) / 0.2))
    if t > ft - 0.2:
        paste_c(img, pill("FEES KI FIKAR MAT KARO", 56, YEL, INK), W / 2, 1470, eob((t - ft + 0.2) / 0.2), rot=2)
        paste_c(img, emoji("🥹", 110), 900, 880, eob((t - ft) / 0.25))

def sc_cliff57(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_street("day"))
    h8, h9, h10 = L("cliff57")
    shop57(img, t, W / 2, 760, 0.9)
    draw_char(img, "H", 300, 1120, t, "det", 0.8, arms=(-20, 20))
    draw_char(img, "M", 780, 1140, t, "sad", 0.78, arms=(-20, 20))
    k = t - h8["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h9, "kaam", h9["start"] + 0.1); b_ = word_t(h9, "mana", h9["start"] + 1.2)
    if t > a_ - 0.1: paste_c(img, pill("1  KAAM DETE", 76, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  MANA KARTE", 76, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h10["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 900, eob((t - h10["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h10["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook57": sc_hook57, "bilal57": sc_bilal57, "babu57": sc_babu57, "flash57": sc_flash57, "fee57": sc_fee57, "kal57": sc_kal57, "cliff57": sc_cliff57})

# ======================= DAY 58: Ek Crore (owner's story script) - a bank SMS: Rs 1,00,00,000 (he counts the zeros three times);
# tells no one, sends two tickets to Lahore; Abbu stops at the door of the new house ("Yeh kiska ghar hai?" - "Aapka, Abbu.");
# Abbu picks up Hamid's old apron from the throw-away box: "Maine kaha tha chai se kuch nahi hoga. Main ghalat tha, beta."
# Viewer question: 1 = ghar ka pehle bata dete / 2 = surprise dete.
def sms58(prog=0.0):
    """Original bank-alert phone (no real bank name). prog 0..1 reveals the zero highlight."""
    w, h = 600, 940; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=60, fill=(25, 25, 30), outline=INK, width=6)
    d.rounded_rectangle([20, 20, w - 21, h - 21], radius=44, fill=(245, 247, 252))
    d.rectangle([20, 70, w - 21, 190], fill=(30, 110, 70))
    d.text((50, 100), "BANK ALERT", font=fnt("Poppins-Black.ttf", 40), fill=WHITE)
    d.rounded_rectangle([44, 230, w - 44, 700], radius=30, fill=(225, 240, 230), outline=(30, 110, 70), width=5)
    d.text((74, 260), "A/C ****58 CREDITED", font=fnt("Poppins-Black.ttf", 30), fill=(60, 70, 80))
    d.text((w / 2, 400), "Rs 1,00,00,000", font=fnt("Anton-Regular.ttf", 84), fill=(30, 110, 70), anchor="mm")
    d.text((74, 480), "Hamid Chai (10 branches)", font=fnt("Poppins-Black.ttf", 28), fill=(60, 70, 80))
    d.text((74, 530), "Available balance:", font=fnt("Poppins-Black.ttf", 28), fill=(120, 120, 130))
    d.text((74, 580), "Rs 1,00,00,000", font=fnt("Poppins-Black.ttf", 40), fill=INK)
    return im

@lru_cache(None)
def ticket58(name):
    """Plain original ticket LAHORE -> KARACHI."""
    s = SS; im = Image.new("RGBA", (360 * s, 190 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rounded_rectangle(P(4, 4, 356, 186), radius=14 * s, fill=(255, 248, 228), outline=INK, width=6 * s)
    d.rectangle(P(6, 6, 354, 56), fill=(40, 70, 170))
    d.text(P(180, 31), "LAHORE → KARACHI", font=fnt("Anton-Regular.ttf", 36 * s), fill=WHITE, anchor="mm")
    d.text(P(180, 100), name, font=fnt("Anton-Regular.ttf", 54 * s), fill=INK, anchor="mm")
    d.text(P(180, 154), "1 SEAT • PAID", font=fnt("Poppins-Black.ttf", 24 * s), fill=RED, anchor="mm")
    for y in range(60, 184, 16): d.line(P(268, y, 268, y + 8), fill=INK, width=3 * s)
    return ssf(im)

@lru_cache(None)
def bg_house58():
    """Bright day, a new two-storey house (original): cream walls, green door, plants, small gate."""
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    for y in range(0, 1250 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc((120, 190, 250), (210, 235, 255), y / (1250 * s)))
    d.ellipse(P(820, 110, 960, 250), fill=(255, 235, 140))
    for cx, cy in ((180, 200), (620, 150)):
        for dx, r in ((0, 50), (55, 64), (115, 48)): d.ellipse(P(cx + dx - r, cy - r, cx + dx + r, cy + r), fill=(250, 252, 255))
    d.rectangle(P(90, 380, 990, 1250), fill=(250, 238, 210), outline=INK, width=8)       # house
    d.rectangle(P(70, 340, 1010, 400), fill=(200, 110, 80), outline=INK, width=8)        # roof slab
    d.rectangle(P(90, 760, 990, 790), fill=(220, 200, 165), outline=INK, width=5)        # floor band
    for wx in (150, 760):   # windows
        for wy in (450, 860):
            d.rectangle(P(wx, wy, wx + 170, wy + 200), fill=(170, 215, 245), outline=INK, width=7)
            d.line(P(wx + 85, wy, wx + 85, wy + 200), fill=INK, width=5); d.line(P(wx, wy + 100, wx + 170, wy + 100), fill=INK, width=5)
    d.rectangle(P(420, 450, 660, 650), fill=(170, 215, 245), outline=INK, width=7)       # balcony window
    d.rectangle(P(400, 650, 680, 690), fill=(120, 90, 70), outline=INK, width=5)
    for x in range(410, 680, 30): d.line(P(x, 600, x, 650), fill=INK, width=4)
    d.rectangle(P(420, 860, 660, 1250), fill=(30, 110, 70), outline=INK, width=8)       # door
    d.rectangle(P(440, 880, 640, 1060), outline=(20, 80, 50), width=6); d.rectangle(P(440, 1080, 640, 1230), outline=(20, 80, 50), width=6)
    d.ellipse(P(612, 1060, 632, 1080), fill=(240, 200, 60), outline=INK, width=3)
    d.rectangle(P(380, 1250, 700, 1290), fill=(200, 190, 175), outline=INK, width=5)      # step
    d.rectangle(P(0, 1290, W, H), fill=(120, 175, 90))                                   # lawn
    d.rectangle(P(0, 1250, 380, 1290), fill=(120, 175, 90)); d.rectangle(P(700, 1250, W, 1290), fill=(120, 175, 90))
    for px in (60, 300, 760, 980):   # pots
        d.polygon(P(px - 40, 1230, px + 40, 1230, px + 28, 1300, px - 28, 1300), fill=(190, 100, 60), outline=INK)
        for a in range(5): d.ellipse(P(px - 50 + a * 22, 1150 - (a % 2) * 30, px - 10 + a * 22, 1230), fill=(60, 150, 70), outline=INK, width=3)
    return ssf(im)

@lru_cache(None)
def apron_old58():
    """Hamid's first, worn apron (stains + patch) - original."""
    a = apron57().copy(); d = ImageDraw.Draw(a)
    for (x, y, r) in ((70, 190, 18), (150, 210, 14), (120, 60, 10), (170, 170, 9)): d.ellipse([x - r, y - r, x + r, y + r], fill=(120, 90, 60, 150))
    d.rectangle([40, 170, 90, 230], fill=(90, 130, 100), outline=INK, width=3)
    for k in range(4): d.line([(42, 175 + k * 14), (88, 175 + k * 14)], fill=INK, width=2)
    return a

@lru_cache(None)
def box58():
    im = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([20, 110, 400, 290], fill=(200, 150, 95), outline=INK, width=6)
    d.polygon([(20, 110), (0, 40), (150, 30), (180, 110)], fill=(215, 165, 110), outline=INK)
    d.polygon([(400, 110), (420, 40), (270, 30), (240, 110)], fill=(215, 165, 110), outline=INK)
    d.text((210, 215), "PHENKNA HAI", font=fnt("Anton-Regular.ttf", 50), fill=RED, anchor="mm")
    return im

def hold_apron58(img, x, y, sc):
    paste_c(img, apron_old58(), x + 200 * sc, y + 150 * sc, sc * 0.85, rot=-6)

def sc_hook58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    (h0,) = L("hook58")
    k = t - h0["start"]
    paste_c(img, sms58(), W / 2 + 140, 820, 0.95 * eob(k / 0.3), rot=4 + 1.5 * math.sin(t * 3))
    draw_char(img, "H", 230, 1270, t, "shock", 0.72, arms=(-20, -120))
    zt = word_t(h0, "zero", h0["start"] + 2.4); tt = word_t(h0, "teen", zt + 0.4); bt = word_t(h0, "baar", tt + 0.4)
    gt = word_t(h0, "gine", bt + 0.4); et = word_t(h0, "ek", h0["end"] - 0.8)
    d = ImageDraw.Draw(img)
    if zt - 0.1 < t < et:   # circle the zeros, count 1-2-3
        n = 1 + (t > tt - 0.05) + (t > bt - 0.05)
        cx = W / 2 + 140 + 40
        d.ellipse([cx - 230 - 8 * n, 780 - 70 - 4 * n, cx + 190 + 8 * n, 780 + 70 + 4 * n], outline=RED, width=10)
        paste_c(img, glow_text(f"{n}…", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), 250, 560, 1.0, rot=-6)
        paste_c(img, emoji("🧐", 100), 420, 880, 1.0)
    if t >= et - 0.1:
        q = eob((t - et + 0.1) / 0.2)
        paste_c(img, glow_text("EK CRORE!", "Anton-Regular.ttf", 170, YEL, (40, 160, 90)), W / 2, 300, q * (1 + 0.04 * math.sin(t * 10)), rot=-4)
        for j in range(6):
            a = t * 3 + j; paste_c(img, emoji("💸", 70), 110 + (j % 2) * 130 + 20 * math.sin(a), 480 + (j * 90 + t * 260) % 400, q)
    elif t > HOOK_LEN - 0.1:
        paste_c(img, pill("BANK KA MESSAGE…", 52, WHITE, INK), W / 2, 260, eob((t - HOOK_LEN + 0.1) / 0.2), rot=-3)

def sc_tick58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    (h1,) = L("tick58")
    k = t - h1["start"]
    draw_char(img, "H", 300, 1120, t, "happy", 0.82, arms=(-20, -140))
    paste_c(img, emoji("🤫", 130), 130, 760, eob(k / 0.25), rot=-6)
    paste_c(img, glow_text("KISI KO NAHI BATAYA", "Anton-Regular.ttf", 96, WHITE, (90, 160, 255)), W / 2, 240, eob(k / 0.2), rot=-3)
    lt_ = word_t(h1, "lahore", h1["start"] + 1.7); dt = word_t(h1, "do", lt_ + 0.4)
    if t > lt_ - 0.1:
        paste_c(img, pill("LAHORE", 60, RED, WHITE), 760, 420, eob((t - lt_ + 0.1) / 0.2), rot=3)
    for j, nm in enumerate(("ABBU", "AMMI")):
        q = eo((t - dt - j * 0.25) / 0.7)
        if t < dt + j * 0.25 - 0.05: continue
        x = lerp(420, 700 + j * 120, q); y = lerp(1100, 700 + j * 210, q)
        paste_c(img, ticket58(nm), x, y, lerp(0.3, 0.9, q), rot=lerp(-20, -6 + j * 12, q))
    if t > dt + 0.6:
        paste_c(img, pill("2 TICKET • BHEJ DI", 54, YEL, INK), W / 2, 1480, eob((t - dt - 0.6) / 0.2), rot=-2)
        paste_c(img, emoji("✈️", 90), 900, 1470, eob((t - dt - 0.7) / 0.2))

def sc_door58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_house58())
    h2, b3, h4 = L("door58")
    k = t - h2["start"]
    ax = lerp(1300, 680, eo(k / 1.0))
    draw_char(img, "A", ax + 220, 1150, t, "shock" if t > b3["start"] else "happy", 0.62, arms=(-20, 20))
    draw_char(img, "B", ax, 1120, t, "shock" if t < h4["start"] + 0.4 else "sad", 0.74, arms=(-20, 20))
    draw_char(img, "H", 230, 1130, t, "happy", 0.78, arms=(-20, -120 if t > h4["start"] else 20))
    if t < b3["start"]:
        paste_c(img, glow_text("NAYA GHAR", "Anton-Regular.ttf", 130, YEL, (40, 160, 90)), W / 2, 250, eob(k / 0.2), rot=-3)
        rt = word_t(h2, "ruk", h2["end"] - 0.6)
        if t > rt - 0.1: paste_c(img, pill("ABBU RUK GAYE…", 52, WHITE, INK), W / 2, 1480, eob((t - rt + 0.1) / 0.2), rot=2)
    elif t < h4["start"]:
        paste_c(img, bubble([("YEH KISKA", INK), ("GHAR HAI?", RED)], 64, tail="right"), 560, 300, eob((t - b3["start"]) / 0.2))
        paste_c(img, emoji("😳", 100), 900, 640, eob((t - b3["start"] - 0.2) / 0.25))
    else:
        q = t - h4["start"]
        paste_c(img, bubble([("AAPKA,", INK), ("ABBU.", (30, 110, 70))], 70, tail="left"), 420, 300, eob(q / 0.2))
        paste_c(img, emoji("🔑", 110), 420, 820, eob((q - 0.2) / 0.25), rot=10 * math.sin(t * 5))
        paste_c(img, emoji("🏠", 100), 880, 560, eob((q - 0.4) / 0.25))

def sc_apron58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    h5 = [l for l in L("apron58") if l["mode"] != "beat"][0]
    pt = word_t(h5, "phir", h5["start"] + 1.6); ut = word_t(h5, "utha", pt + 1.4); pk = word_t(h5, "phenkne", h5["end"] - 1.2)
    picked = t > ut - 0.1
    paste_c(img, box58(), 820, 1280, 0.9)
    if not picked: paste_c(img, apron_old58(), 800, 1150, 0.7, rot=-20)
    draw_char(img, "B", 560, 1100, t, "sad", 0.8, arms=(-20, -60) if picked else (-20, 20), hold=hold_apron58 if picked else None)
    draw_char(img, "H", 190, 1160, t, "n", 0.66, arms=(-20, 20))
    if t < pt:
        paste_c(img, pill("DER TAK CHUP…", 54, WHITE, INK), W / 2, 260, eob(lt / 0.25), rot=-3)
        paste_c(img, emoji("🤐", 100), 560, 700, 1.0)
    else:
        paste_c(img, glow_text("PURANA APRON", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 260, eob((t - pt) / 0.2), rot=-3)
        if picked: d = ImageDraw.Draw(img); d.ellipse([620, 1020, 920, 1380], outline=RED, width=10)
    if t > pk - 0.1:
        paste_c(img, pill("JO MAIN PHENKNE WALA THA", 50, RED, WHITE), W / 2, 400, eob((t - pk + 0.1) / 0.2), rot=2)

def sc_sorry58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    (b6,) = L("sorry58")
    gt = word_t(b6, "ghalat", b6["end"] - 1.2)
    draw_char(img, "B", 640, 1080, t, "sad", 0.92, arms=(-20, -60), hold=hold_apron58)
    tears(img, 640, 1020, t, 30)
    draw_char(img, "A", 190, 1180, t, "sad", 0.6, arms=(-20, -110))
    k = t - b6["start"]
    if t < gt - 0.1:
        paste_c(img, pill("CHAI SE KUCH NAHI HOGA", 62, (225, 205, 170), INK), W / 2, 300, eob(k / 0.25), rot=-3)
        paste_c(img, pill("ABBU NE KAHA THA…", 38, INK, WHITE), W / 2, 200, eob(k / 0.25), rot=-3)
    else:
        q = t - gt
        paste_c(img, pill("CHAI SE KUCH NAHI HOGA", 62, (225, 205, 170), INK), W / 2, 300, 1.0, rot=-3)
        d = ImageDraw.Draw(img); e = eo(q / 0.3)
        d.line([(160, 330), (160 + 760 * e, 270)], fill=RED, width=16)
        paste_c(img, glow_text("MAIN GHALAT THA, BETA.", "Anton-Regular.ttf", 96, YEL, (230, 60, 70)), W / 2, 450, eob((q - 0.1) / 0.2), rot=-2)

def sc_hug58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    (h7,) = L("hug58")
    k = t - h7["start"]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([140, 520, 940, 1500], fill=(255, 220, 140, 90))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(60)))
    draw_char(img, "B", 640, 1080, t, "happy", 0.86, arms=(-130, 60), hold=hold_apron58)
    draw_char(img, "H", 430, 1110, t, "sad", 0.84, arms=(110, 20))
    tears(img, 430, 1050, t, 30)
    paste_c(img, pill("KUCH BOLA HI NAHI GAYA…", 54, WHITE, INK), W / 2, 280, eob(k / 0.2), rot=-3)
    paste_c(img, emoji("🥹", 110), 860, 640, eob((k - 0.3) / 0.25))

def sc_cliff58(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_house58())
    h8, h9, h10 = L("cliff58")
    draw_char(img, "B", 760, 1120, t, "happy", 0.74, arms=(-20, 20))
    draw_char(img, "H", 300, 1130, t, "happy", 0.78, arms=(-20, 20))
    k = t - h8["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h9, "pehle", h9["start"] + 0.5); b_ = word_t(h9, "surprise", h9["start"] + 2.0)
    if t > a_ - 0.1: paste_c(img, pill("1  PEHLE BATA DETE", 70, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  SURPRISE DETE", 70, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h10["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 900, eob((t - h10["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h10["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook58": sc_hook58, "tick58": sc_tick58, "door58": sc_door58, "apron58": sc_apron58, "sorry58": sc_sorry58, "hug58": sc_hug58, "cliff58": sc_cliff58})

# ======================= DAY 59: Matlab Haan? (owner's story script) - Hamid goes to Sadia's house, the same house he was sent
# away from with a "shukriya". Rasheed Sahab: "Paisa aa gaya toh rishta yaad aa gaya?" - "Yaad toh tab bhi tha, uncle. Himmat ab aayi hai."
# "Aur kal paisa chala gaya toh?" Sadia: he paid my fees when he had nothing. Uncle stares at the chai, sips: "Cheeni kam hai.
# Agli baar dhyan rakhna." - "Agli baar! Matlab haan?" Viewer question: 1 = uncle ko maaf karte / 2 = purani baat yaad dilate.
@lru_cache(None)
def bg_gate59():
    """Evening: boundary wall + iron gate of a modest two-storey house with lit windows, small nameplate (original)."""
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    for y in range(0, 1300 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc((70, 60, 130), (250, 150, 110), y / (1300 * s)))
    d.ellipse(P(800, 160, 900, 260), fill=(255, 230, 180))
    d.rectangle(P(160, 300, 920, 1000), fill=(225, 215, 195), outline=INK, width=8)        # house
    d.rectangle(P(140, 270, 940, 320), fill=(150, 90, 70), outline=INK, width=7)
    for wx in (230, 640):
        for wy in (380, 660):
            d.rectangle(P(wx, wy, wx + 200, wy + 190), fill=(255, 215, 120), outline=INK, width=7)
            d.line(P(wx + 100, wy, wx + 100, wy + 190), fill=INK, width=5)
    d.rectangle(P(0, 900, W, 1300), fill=(200, 175, 150), outline=INK, width=8)            # boundary wall
    for x in range(0, W, 90): d.line(P(x, 900, x, 1300), fill=(170, 145, 120), width=3)
    d.rectangle(P(0, 880, W, 910), fill=(170, 150, 130), outline=INK, width=5)
    d.rectangle(P(360, 820, 720, 1300), fill=(40, 45, 55), outline=INK, width=8)            # iron gate
    for x in range(380, 720, 34): d.line(P(x, 840, x, 1290), fill=(90, 95, 110), width=7)
    d.line(P(540, 820, 540, 1300), fill=INK, width=8); d.line(P(360, 1000, 720, 1000), fill=(90, 95, 110), width=8)
    d.rectangle(P(770, 960, 960, 1040), fill=(250, 248, 240), outline=INK, width=5)          # nameplate
    d.text(P(865, 1000), "RASHEED", font=fnt("Anton-Regular.ttf", 40 * s), fill=INK, anchor="mm")
    d.ellipse(P(300, 900, 340, 940), fill=(255, 240, 160), outline=INK, width=3)             # gate lamp
    d.rectangle(P(0, 1300, W, H), fill=(120, 110, 110))
    for x in range(0, W, 160): d.line(P(x, 1300, x - 120, H), fill=(105, 95, 95), width=4)
    return ssf(im)

@lru_cache(None)
def bg_drawing59():
    """Middle-class drawing room: patterned wall, curtains, framed calligraphy-like pattern (abstract), sofa, rug."""
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rectangle(P(0, 0, W, 1180), fill=(235, 215, 180))
    for x in range(30, W, 90):
        for y in range(40, 1180, 110): d.ellipse(P(x - 6, y - 6, x + 6, y + 6), fill=(220, 195, 155))
    d.rectangle(P(0, 1180, W, H), fill=(150, 100, 70))
    d.rectangle(P(140, 1260, 940, 1600), fill=(160, 40, 50), outline=INK, width=6)          # rug
    d.rectangle(P(180, 1300, 900, 1560), outline=(240, 200, 120), width=6)
    d.rectangle(P(700, 250, 1000, 760), fill=(170, 215, 245), outline=INK, width=8)         # window
    d.polygon(P(680, 220, 790, 220, 740, 820, 670, 820), fill=(140, 40, 60), outline=INK)   # curtains
    d.polygon(P(1020, 220, 910, 220, 960, 820, 1030, 820), fill=(140, 40, 60), outline=INK)
    d.rectangle(P(660, 200, 1040, 232), fill=(120, 90, 60), outline=INK, width=4)
    d.rectangle(P(120, 280, 420, 520), fill=(250, 240, 210), outline=(150, 110, 50), width=14)   # frame (abstract pattern)
    for k in range(4): d.arc(P(150 + k * 50, 330, 270 + k * 50, 470), 200, 340, fill=(40, 90, 70), width=6)
    d.rounded_rectangle(P(60, 820, 1020, 1000), radius=40 * s, fill=(90, 120, 110), outline=INK, width=8)   # sofa back
    d.rectangle(P(60, 960, 1020, 1140), fill=(100, 135, 120), outline=INK, width=8)
    d.rounded_rectangle(P(20, 900, 110, 1160), radius=30 * s, fill=(80, 110, 100), outline=INK, width=7)
    d.rounded_rectangle(P(970, 900, 1060, 1160), radius=30 * s, fill=(80, 110, 100), outline=INK, width=7)
    return ssf(im)

def tea_table59(img, cups=2):
    d = ImageDraw.Draw(img)
    d.rectangle([260, 1330, 820, 1380], fill=(120, 80, 50), outline=INK, width=6)
    d.rectangle([290, 1380, 320, 1520], fill=(100, 65, 40), outline=INK, width=4); d.rectangle([760, 1380, 790, 1520], fill=(100, 65, 40), outline=INK, width=4)
    for j in range(cups): paste_c(img, cup_img(), 540 + j * 110, 1300, 0.6)

@lru_cache(None)
def mithai59():
    im = Image.new("RGBA", (360, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([10, 40, 350, 210], fill=(240, 120, 40), outline=INK, width=6)
    d.rectangle([10, 10, 350, 60], fill=(250, 200, 60), outline=INK, width=6)
    d.line([(180, 10), (180, 210)], fill=(200, 30, 50), width=10)
    d.text((180, 140), "MITHAI", font=fnt("Anton-Regular.ttf", 64), fill=WHITE, anchor="mm", stroke_width=3, stroke_fill=INK)
    return im

def hold_mithai59(img, x, y, sc): paste_c(img, mithai59(), x + 160 * sc, y + 170 * sc, sc * 0.75, rot=-4 + 3 * math.sin(T_NOW[0] * 11))

@lru_cache(None)
def fee_slip59():
    im = Image.new("RGBA", (420, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([6, 6, 414, 294], fill=(255, 252, 235), outline=INK, width=6)
    d.rectangle([6, 6, 414, 70], fill=(40, 70, 170))
    d.text((210, 38), "COLLEGE FEE", font=fnt("Anton-Regular.ttf", 44), fill=WHITE, anchor="mm")
    d.text((30, 100), "Name: SADIA", font=fnt("Poppins-Black.ttf", 30), fill=INK)
    d.text((30, 150), "Paid by: HAMID", font=fnt("Poppins-Black.ttf", 30), fill=(200, 40, 60))
    d.ellipse([250, 180, 400, 285], outline=(30, 140, 70), width=7)
    d.text((325, 232), "PAID", font=fnt("Anton-Regular.ttf", 44), fill=(30, 140, 70), anchor="mm")
    return im

def hold_fee59(img, x, y, sc): paste_c(img, fee_slip59(), x - 190 * sc, y + 30 * sc, sc * 0.85, rot=8 + 3 * math.sin(T_NOW[0] * 7))

def sc_hook59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_gate59())
    (h0,) = L("hook59")
    draw_char(img, "H", 300, 1240, t, "det" if t < 2.0 else "shock", 0.9, arms=(-20, 110), hold=hold_mithai59)
    st = word_t(h0, "sadia", h0["start"] + 1.8)
    if HOOK_LEN - 0.1 < t < st - 0.1:
        paste_c(img, pill("EK KAAM BAAKI THA…", 56, WHITE, INK), W / 2, 260, eob((t - HOOK_LEN + 0.1) / 0.2), rot=-3)
    if t >= st - 0.1:
        q = eob((t - st + 0.1) / 0.2)
        paste_c(img, glow_text("SADIA KE GHAR", "Anton-Regular.ttf", 140, YEL, (230, 60, 140)), W / 2, 260, q, rot=-3)
        paste_c(img, emoji("💍", 110), 860, 560, q * (1 + 0.06 * math.sin(t * 9)))
        paste_c(img, emoji("😬", 100), 620, 760, eob((t - st - 0.2) / 0.25))

def sc_gate59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_gate59())
    (h1,) = L("gate59")
    sk = word_t(h1, "shukriya", h1["start"] + 1.6)
    # flashback: Rasheed Sahab at the gate, Hamid with his tray turning away (sepia)
    draw_char(img, "F", 760, 1150, t, "det", 0.8, arms=(-20, -120 if t > sk - 0.1 else 20))
    hx = lerp(380, 220, eio((t - sk - 0.3) / 1.5))
    draw_char(img, "H", hx, 1200, t, "sad", 0.82, arms=(-20, 110), hold=hold_tray20)
    sepia57(img, 1.0)
    paste_c(img, pill("WAHI GHAR…", 58, WHITE, INK), W / 2, 240, eob(lt / 0.2), rot=-3)
    paste_c(img, pill("PEHLE", 40, (180, 140, 90), INK), 160, 150, eob(lt / 0.2), rot=-6)
    if t > sk - 0.1:
        paste_c(img, bubble([("BETA…", INK), ("SHUKRIYA.", (40, 140, 80))], 60, tail="right"), 650, 560, eob((t - sk + 0.1) / 0.2))
        if t > sk + 0.9: stamp(img, "BAHAR!", 300, 900, t - sk - 0.9, RED, -8, 120)

def sc_room59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_drawing59())
    f2, h3, f4 = L("room59")
    draw_char(img, "F", 790, 1050, t, "det" if t < f4["start"] else "shock" if False else "det", 0.86,
              arms=(-150, 20) if (f2["start"] < t < f2["end"] or t > f4["start"]) else (-20, 20))
    hm = "shock" if t < h3["start"] else ("det" if t < f4["start"] else "shock")
    draw_char(img, "H", 270, 1070, t, hm, 0.84, arms=(-20, 110), hold=hold_mithai59)
    tea_table59(img, 0)
    if t < h3["start"]:
        k = t - f2["start"]
        paste_c(img, pill("RASHEED SAHAB • SADIA KE ABBU", 38, WHITE, INK), W / 2, 210, eob(k / 0.2), rot=-2)
        paste_c(img, bubble([("PAISA AAYA TOH", INK), ("RISHTA YAAD AAYA?", RED)], 56, tail="right"), 600, 400, eob((k - 0.1) / 0.2))
        paste_c(img, emoji("🤨", 100), 980, 700, eob((k - 0.3) / 0.25))
    elif t < f4["start"]:
        k = t - h3["start"]; ht = word_t(h3, "himmat", h3["start"] + 1.8)
        paste_c(img, bubble([("YAAD TOH TAB", INK), ("BHI THA, UNCLE.", INK)], 56, tail="left"), 430, 400, eob(k / 0.2))
        if t > ht - 0.1:
            paste_c(img, glow_text("HIMMAT AB AAYI HAI", "Anton-Regular.ttf", 104, YEL, (230, 60, 70)), W / 2, 680, eob((t - ht + 0.1) / 0.2), rot=-3)
            paste_c(img, emoji("💪", 90), 160, 780, eob((t - ht) / 0.25))
    else:
        k = t - f4["start"]
        paste_c(img, bubble([("AUR KAL PAISA", INK), ("CHALA GAYA TOH?", RED)], 58, tail="right"), 600, 400, eob(k / 0.2))
        for j in range(5):
            q = (k * 0.6 + j * 0.2) % 1.0
            paste_c(img, emoji("💸", 80), 300 + j * 120 + 40 * math.sin(t * 4 + j), lerp(900, 560, q), (1 - q) * eob((k - 0.4) / 0.2))
        sweat = ImageDraw.Draw(img)
        if k > 0.6: paste_c(img, emoji("😰", 90), 130, 760, eob((k - 0.6) / 0.2))

def sc_fees59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_drawing59())
    (s5,) = L("fees59")
    k = t - s5["start"]; ft = word_t(s5, "fees", s5["end"] - 1.6)
    draw_char(img, "F", 820, 1050, t, "shock" if t > ft else "det", 0.86, arms=(-20, 20))
    draw_char(img, "H", 190, 1070, t, "shock", 0.8, arms=(-20, 110), hold=hold_mithai59)
    sx = lerp(-150, 520, eo(k / 0.6))
    draw_char(img, "S", sx, 1060, t, "det", 0.82, arms=(-150, 20) if t > ft - 0.3 else (-20, 20), hold=hold_fee59 if t > ft - 0.3 else None)
    tea_table59(img, 0)
    if t < ft - 0.1:
        paste_c(img, bubble([("ABBU, JAB ISKE PAAS", INK), ("KUCH NAHI THA…", RED)], 52, tail="left"), 560, 330, eob((k - 0.2) / 0.2))
    else:
        q = t - ft
        paste_c(img, glow_text("MERI FEES", "Anton-Regular.ttf", 130, YEL, (230, 60, 140)), W / 2, 240, eob(q / 0.2), rot=-3)
        paste_c(img, pill("YEH BHAR RAHA THA!", 60, (220, 70, 140), WHITE), W / 2, 400, eob((q - 0.15) / 0.2), rot=2)
        paste_c(img, emoji("😳", 90), 960, 640, eob((q - 0.3) / 0.25))

def sc_chai59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_drawing59())
    h6, f7 = L("chai59")
    gt = word_t(h6, "phir", h6["start"] + 2.2)
    sip = t > gt + 0.4
    draw_char(img, "S", 180, 1070, t, "shock" if t < f7["start"] else "happy", 0.72, arms=(-20, 20))
    draw_char(img, "H", 380, 1080, t, "shock", 0.76, arms=(-20, 20))
    fy = 1050 - (40 * math.sin(min(1, (t - gt - 0.4) / 0.4) * math.pi) if gt + 0.4 < t < gt + 0.8 else 0)
    draw_char(img, "F", 790, fy, t, "det" if t < f7["start"] else "n", 0.9, arms=(-20, -40 if sip and t < f7["start"] else 110), hold=hold_cup)
    tea_table59(img, 1)
    if t < gt:
        paste_c(img, pill("DER TAK… CHAI DEKHTE RAHE", 50, WHITE, INK), W / 2, 240, eob(lt / 0.2), rot=-3)
        clock(img, 160, 560, 6.0 + (t - h6["start"]) * 0.8)
        paste_c(img, emoji("😶", 90), 600, 620, 1.0)
    elif t < f7["start"]:
        paste_c(img, glow_text("EK GHOONT…", "Anton-Regular.ttf", 140, YEL, (90, 160, 255)), W / 2, 260, eob((t - gt) / 0.2), rot=-3)
        paste_c(img, emoji("🫣", 90), 180, 720, 1.0)
    else:
        k = t - f7["start"]; at = word_t(f7, "agli", f7["start"] + 1.6)
        paste_c(img, bubble([("CHEENI KAM HAI.", INK)], 60, tail="right"), 620, 340, eob(k / 0.2))
        paste_c(img, emoji("🍬", 90), 960, 560, eob((k - 0.2) / 0.25))
        if t > at - 0.1:
            paste_c(img, pill("AGLI BAAR DHYAN RAKHNA", 58, RED, WHITE), W / 2, 560, eob((t - at + 0.1) / 0.2), rot=-2)

def sc_haan59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_drawing59())
    (h8,) = L("haan59")
    k = t - h8["start"]; mt = word_t(h8, "matlab", h8["start"] + 1.2)
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([60, 600, 1020, 1500], fill=(255, 210, 230, 110))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(70)))
    draw_char(img, "F", 860, 1050, t, "n", 0.8, arms=(-20, 110), hold=hold_cup)
    draw_char(img, "S", 560, 1060, t, "happy", 0.82, arms=(-150, -150) if t > mt else (-20, 20))
    draw_char(img, "H", 250, 1070, t, "shock" if t < mt else "happy", 0.84, arms=(-150, -150) if t > mt else (-20, 20))
    paste_c(img, glow_text("AGLI BAAR!", "Anton-Regular.ttf", 150, YEL, (230, 60, 140)), W / 2, 250, eob(k / 0.2) * (1 + 0.04 * math.sin(t * 10)), rot=-4)
    if t > mt - 0.1:
        q = eob((t - mt + 0.1) / 0.2)
        paste_c(img, glow_text("MATLAB HAAN?!", "Anton-Regular.ttf", 130, WHITE, (40, 160, 90)), W / 2, 420, q, rot=3)
        for j in range(7):
            paste_c(img, emoji("❤️" if j % 2 else "💍", 70), 110 + j * 145, 620 + ((j * 97 + (t - mt) * 300) % 300), q)

def sc_cliff59(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_drawing59())
    h9, h10, h11 = L("cliff59")
    draw_char(img, "F", 820, 1050, t, "det", 0.82, arms=(-20, 110), hold=hold_cup)
    draw_char(img, "H", 300, 1070, t, "happy", 0.8, arms=(-20, 20))
    k = t - h9["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(150 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 330, eob(k / 0.2), rot=-3)
    a_ = word_t(h10, "maaf", h10["start"] + 0.6); b_ = word_t(h10, "purani", h10["start"] + 1.8)
    if t > a_ - 0.1: paste_c(img, pill("1  MAAF KARTE", 70, (40, 60, 120), WHITE), W / 2, 560, eob((t - a_ + 0.1) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  PURANI BAAT YAAD DILATE", 58, RED, WHITE), W / 2, 730, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h11["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 900, eob((t - h11["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), W / 2, 1040, eob((t - h11["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook59": sc_hook59, "gate59": sc_gate59, "room59": sc_room59, "fees59": sc_fees59, "chai59": sc_chai59, "haan59": sc_haan59, "cliff59": sc_cliff59})

# ======================= DAY 60: Bees Crore Ya Naam? (owner's story script, last day of the arc) - three days after the wedding a Dubai
# company calls: 50 shops, Rs 20 crore, one condition: the name "Hamid Chai" goes. Bilal: "Bees crore mein mera naam bhi badal do!"
# Sadia: "Yeh naam thele se aaya hai." Sleepless night; Ammi gives a new apron with "Hamid Chai" hand-embroidered; Hamid calls back:
# "Dukaan Dubai mein khulegi. Naam yahi rahega." Long silence, then "Theek hai. Ticket bhej rahe hain." 1 = bees crore lete / 2 = naam rakhte.
@lru_cache(None)
def bg_dubai60(dark=False):
    """Generic Gulf city skyline at dusk (original, no real landmark): glass towers, sea, palm silhouettes."""
    s = SS; im = Image.new("RGBA", (W * s, H * s)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    top, bot = ((25, 30, 70), (120, 70, 110)) if dark else ((60, 80, 170), (255, 170, 110))
    for y in range(0, 1350 * s, 4): d.rectangle([0, y, W * s, y + 4], fill=mixc(top, bot, y / (1350 * s)))
    d.ellipse(P(150, 900, 330, 1080), fill=(255, 210, 130) if not dark else (240, 240, 220))
    towers = [(40, 860, 130), (170, 640, 110), (300, 420, 120), (440, 760, 100), (560, 300, 90), (670, 560, 120), (810, 700, 110), (930, 520, 120)]
    for (x, ty, w_) in towers:
        c = (70, 90, 130) if not dark else (35, 40, 70)
        d.polygon(P(x, 1350, x, ty + 40, x + w_ / 2, ty, x + w_, ty + 40, x + w_, 1350), fill=c, outline=INK)
        for yy in range(ty + 70, 1340, 46):
            for xx in range(x + 16, x + w_ - 16, 28):
                lit = ((xx * 7 + yy * 3) // 11) % 3 != 0
                d.rectangle(P(xx, yy, xx + 14, yy + 22), fill=(255, 220, 130) if lit else mixc(c, (0, 0, 0), 0.2))
    d.rectangle(P(0, 1350, W, H), fill=(40, 110, 160) if not dark else (20, 40, 70))
    for y in range(1370, H, 50): d.line(P(60 + (y * 37) % 200, y, 320 + (y * 37) % 200, y), fill=(120, 180, 220), width=4)
    for px in (90, 990):
        d.line(P(px, 1350, px + 20, 1080), fill=(30, 25, 30), width=18)
        for a in range(6):
            ang = math.radians(200 + a * 28)
            d.line(P(px + 20, 1080, px + 20 + 130 * math.cos(ang), 1080 - 60 * math.sin(ang) + 40), fill=(30, 25, 30), width=14)
    return ssf(im)

def callscreen60(name="DUBAI", sub="+971 • CALLING…", dots=0):
    """Original incoming-call phone screen (no real brand)."""
    w, h = 520, 860; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=56, fill=(25, 25, 30), outline=INK, width=6)
    d.rounded_rectangle([18, 18, w - 19, h - 19], radius=42, fill=(30, 45, 80))
    d.ellipse([w / 2 - 90, 120, w / 2 + 90, 300], fill=(240, 200, 120), outline=INK, width=5)
    paste_c(im, emoji("🏢", 110), w / 2, 210, 1.0)
    d.text((w / 2, 370), name, font=fnt("Anton-Regular.ttf", 78), fill=WHITE, anchor="mm")
    d.text((w / 2, 440), sub, font=fnt("Poppins-Black.ttf", 30), fill=(190, 200, 230), anchor="mm")
    if dots:
        for j in range(3):
            d.ellipse([w / 2 - 75 + j * 60, 520, w / 2 - 35 + j * 60, 560], fill=WHITE if j < dots else (90, 100, 130))
    d.ellipse([70, 680, 190, 800], fill=(220, 50, 60), outline=INK, width=4); d.ellipse([w - 190, 680, w - 70, 800], fill=(40, 170, 90), outline=INK, width=4)
    paste_c(im, emoji("📞", 64), 130, 740, 1.0); paste_c(im, emoji("📞", 64), w - 130, 740, 1.0)
    return im

@lru_cache(None)
def apron_new60():
    """Ammi's new apron: cream cloth, red hand-stitched 'Hamid Chai' with running-stitch border (original)."""
    a = Image.new("RGBA", (220, 260), (0, 0, 0, 0)); d = ImageDraw.Draw(a)
    d.polygon([(50, 10), (170, 10), (210, 250), (10, 250)], fill=(250, 240, 220), outline=INK)
    d.line([(50, 10), (30, -10)], fill=INK, width=4)
    for k in range(0, 200, 16): d.line([(22 + k * 0.08, 30 + k), (28 + k * 0.08, 38 + k)], fill=(200, 40, 60), width=3)
    for k in range(0, 200, 16): d.line([(196 - k * 0.08, 30 + k), (190 - k * 0.08, 38 + k)], fill=(200, 40, 60), width=3)
    d.text((110, 112), "Hamid", font=fnt("Poppins-Black.ttf", 40), fill=(200, 40, 60), anchor="mm")
    d.text((110, 160), "Chai", font=fnt("Poppins-Black.ttf", 40), fill=(200, 40, 60), anchor="mm")
    for k in range(5): d.ellipse([60 + k * 24, 195, 72 + k * 24, 207], fill=(40, 120, 70))
    return a

def hold_apron_new60(img, x, y, sc): paste_c(img, apron_new60(), x - 200 * sc, y + 150 * sc, sc * 0.9, rot=6 + 2 * math.sin(T_NOW[0] * 5))
def wear_apron60(img, x, y, sc): paste_c(img, apron_new60(), x, y + 230 * sc, sc * 0.95)
def hold_callphone60(img, x, y, sc): paste_c(img, phone_img(False), x + 150 * sc, y - 40 * sc, sc * 0.8, rot=-14)

@lru_cache(None)
def ticket60():
    s = SS; im = Image.new("RGBA", (400 * s, 200 * s), (0, 0, 0, 0)); d = ImageDraw.Draw(im); P = lambda *xy: [v * s for v in xy]
    d.rounded_rectangle(P(4, 4, 396, 196), radius=14 * s, fill=(255, 248, 228), outline=INK, width=6 * s)
    d.rectangle(P(6, 6, 394, 58), fill=(200, 40, 60))
    d.text(P(200, 32), "KARACHI → DUBAI", font=fnt("Anton-Regular.ttf", 38 * s), fill=WHITE, anchor="mm")
    d.text(P(200, 106), "HAMID", font=fnt("Anton-Regular.ttf", 58 * s), fill=INK, anchor="mm")
    d.text(P(200, 162), "\"HAMID CHAI\" • DUBAI", font=fnt("Poppins-Black.ttf", 22 * s), fill=(30, 110, 70), anchor="mm")
    for y in range(64, 190, 16): d.line(P(300, y, 300, y + 8), fill=INK, width=3 * s)
    return ssf(im)

@lru_cache(None)
def thela_photo60():
    """Old sepia photo of the first chai cart, white border."""
    ph = Image.new("RGBA", (420, 400), (250, 248, 240, 255)); d = ImageDraw.Draw(ph)
    d.rectangle([20, 20, 400, 330], fill=(205, 180, 140)); d.rectangle([20, 260, 400, 330], fill=(170, 145, 110))
    paste_c(ph, thela_img(False, True), 210, 220, 0.72)
    g = ph.convert("L").convert("RGBA"); ph = Image.blend(ph, Image.blend(g, Image.new("RGBA", ph.size, (180, 140, 90, 255)), 0.35), 0.8)
    d = ImageDraw.Draw(ph); d.rectangle([0, 0, 419, 399], outline=INK, width=5)
    d.text((210, 365), "PEHLA THELA", font=fnt("Poppins-Black.ttf", 30), fill=INK, anchor="mm")
    return ph

def hold_photo60(img, x, y, sc): paste_c(img, thela_photo60(), x + 210 * sc, y + 60 * sc, sc * 0.85, rot=-6 + 2 * math.sin(T_NOW[0] * 4))

def lights60(img, t):
    """Wedding string lights + marigold strings across the top (3 days after the shaadi)."""
    d = ImageDraw.Draw(img)
    for row, (y0, sag) in enumerate(((120, 70), (210, 60))):
        pts = [(x, y0 + sag * math.sin(math.pi * x / W)) for x in range(0, W + 1, 40)]
        d.line(pts, fill=INK, width=3)
        for j, (x, y) in enumerate(pts[1:-1]):
            on = (j + int(t * 4) + row) % 3
            col = [(255, 220, 90), (255, 120, 140), (120, 220, 255)][on]
            d.ellipse([x - 10, y + 4, x + 10, y + 24], fill=col, outline=INK, width=2)
    for x in range(60, W, 180):
        for k in range(6): d.ellipse([x - 16, 20 + k * 30, x + 16, 52 + k * 30], fill=(250, 150, 30) if k % 2 else (250, 200, 40), outline=INK, width=2)

def sc_hook60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("eve")); lights60(img, t)
    (h0,) = L("hook60")
    k = t - h0["start"]
    draw_char(img, "S", 820, 1150, t, "shock" if t > 1.6 else "happy", 0.72, arms=(-20, 20))
    draw_char(img, "H", 300, 1130, t, "shock" if t > 1.6 else "happy", 0.8, arms=(-20, -120), hold=hold_callphone60)
    dt = word_t(h0, "dubai", h0["start"] + 1.5)
    if t > HOOK_LEN - 0.1 and t < dt - 0.1:
        paste_c(img, pill("SHAADI KE 3 DIN BAAD…", 52, WHITE, INK), W / 2, 330, eob((t - HOOK_LEN + 0.1) / 0.2), rot=-3)
    if t > dt - 0.15:
        q = t - dt + 0.15
        paste_c(img, callscreen60(), W / 2 + 10 * math.sin(q * 50), 820, eob(q / 0.2) * 0.75, rot=-4 + 4 * math.sin(q * 40))
        paste_c(img, pill("BZZZ!", 56, YEL), W / 2 + 230, 480, eob((q - 0.1) / 0.15), rot=8)
        paste_c(img, glow_text("DUBAI SE CALL!", "Anton-Regular.ttf", 120, YEL, (230, 60, 70)), W / 2, 300, eob(q / 0.2), rot=-3)

def sc_deal60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_dubai60())
    (h1,) = L("deal60")
    ct = word_t(h1, "company", h1["start"] + 0.3); pt = word_t(h1, "pachaas", h1["start"] + 1.0); bt = word_t(h1, "bees", h1["start"] + 2.7)
    paste_c(img, pill("EK COMPANY", 60, WHITE, INK), W / 2, 230, eob((t - ct + 0.1) / 0.2), rot=-3)
    if t > pt - 0.1:
        n = int(min(50, 50 * eio((t - pt + 0.1) / 0.8)))
        for j in range(n):
            px = 90 + (j % 10) * 100; py = 420 + (j // 10) * 90
            paste_c(img, pin57(), px, py, 0.55)
        paste_c(img, glow_text(f"{n} DUKAANEIN", "Anton-Regular.ttf", 110, YEL, (40, 160, 90)), W / 2, 950, 1.0, rot=-2)
    if t > bt - 0.1:
        q = t - bt + 0.1
        img.alpha_composite(Image.new("RGBA", (W, H), (10, 8, 20, int(110 * eo(q / 0.2)))))
        paste_c(img, glow_text("Rs 20 CRORE", "Anton-Regular.ttf", 170, YEL, (230, 60, 70)), W / 2, 700, eob(q / 0.25) * (1 + 0.04 * math.sin(t * 10)), rot=-4)
        for j in range(8):
            r = (q * 0.7 + j / 8) % 1.0
            paste_c(img, emoji("💰" if j % 2 else "💸", 80), 100 + j * 125, lerp(1300, 500, r), (1 - r) * eob(q / 0.2))
    draw_char(img, "H", 860, 1420, t, "shock", 0.55, arms=(-150, -150) if t > bt else (-20, 20))

def sc_shart60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(grad((120, 190, 250), (220, 240, 255)))
    (h2,) = L("shart60")
    shop57(img, t, W / 2, 720, 1.0)
    st = word_t(h2, "shart", h2["start"] + 0.6); nt = word_t(h2, "naam", h2["start"] + 2.4)
    draw_char(img, "H", 320, 1300, t, "det" if t < nt else "shock", 0.82, arms=(-20, 20))
    if t < nt - 0.1:
        paste_c(img, glow_text("BAS EK SHART…", "Anton-Regular.ttf", 120, WHITE, (230, 60, 70)), W / 2, 220, eob((t - st + 0.3) / 0.2), rot=-3)
        paste_c(img, emoji("☝️", 110), 860, 1000, eob((t - st) / 0.2))
    else:
        q = t - nt + 0.1
        d = ImageDraw.Draw(img); r = eo(q / 0.3)
        d.line([(200, 380), (lerp(200, 880, r), lerp(380, 640, r))], fill=RED, width=30)
        if q > 0.15: d.line([(880, 380), (lerp(880, 200, eo((q - 0.15) / 0.3)), lerp(380, 640, eo((q - 0.15) / 0.3)))], fill=RED, width=30)
        paste_c(img, glow_text("\"HAMID CHAI\"", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 200, eob(q / 0.2), rot=-3)
        if q > 0.5: stamp(img, "NAAM NAHI RAHEGA", W / 2, 1050, q - 0.5, RED, -6, 86)
        paste_c(img, emoji("😨", 100), 140, 900, eob((q - 0.3) / 0.25))

def sc_bilal60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    (l3,) = L("bilal60")
    k = t - l3["start"]; mt = word_t(l3, "mera", l3["start"] + 1.2)
    jump = abs(math.sin(t * 7)) * 30
    draw_char(img, "L", 700, 1110 - jump, t, "happy", 0.86, arms=(-150, -150), hold=hold_tie_ulta57)
    draw_char(img, "H", 240, 1130, t, "n", 0.78, arms=(-20, 20))
    paste_c(img, bubble([("BEES CRORE MEIN", INK), ("MERA NAAM BHI", RED), ("BADAL DO!", RED)], 56, tail="right"), 560, 360, eob(k / 0.2))
    if t > mt - 0.1:
        q = t - mt + 0.1
        paste_c(img, pill("BILAL", 64, WHITE, INK), 760, 700, eob(q / 0.2), rot=-4)
        if q > 0.3:
            d = ImageDraw.Draw(img); d.line([(660, 700), (lerp(660, 860, eo((q - 0.3) / 0.2)), 700)], fill=RED, width=14)
            paste_c(img, pill("CRORE PATI!", 52, YEL, INK), 760, 800, eob((q - 0.5) / 0.2), rot=4)
    paste_c(img, emoji("🤑", 100), 940, 560, eob((k - 0.3) / 0.25))
    if k > 1.0: paste_c(img, emoji("😑", 90), 240, 640, eob((k - 1.0) / 0.25))

def sc_sadia60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("eve")); lights60(img, t)
    (s4,) = L("sadia60")
    k = t - s4["start"]; so = word_t(s4, "soch", s4["end"] - 0.8); th = word_t(s4, "thele", s4["start"] + 0.9)
    draw_char(img, "S", 640, 1120, t, "det", 0.84, arms=(-20, -130), hold=hold_photo60)
    draw_char(img, "H", 240, 1140, t, "sad", 0.78, arms=(-20, 20))
    paste_c(img, bubble([("YEH NAAM", INK), ("THELE SE AAYA HAI.", (200, 40, 60))], 54, tail="right"), 560, 300, eob(k / 0.2))
    if t > th: paste_c(img, emoji("🥹", 90), 120, 620, eob((t - th) / 0.25))
    if t > so - 0.1:
        paste_c(img, glow_text("SOCH LO…", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 560, eob((t - so + 0.1) / 0.2), rot=-3)

def sc_night60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("night"))
    (h5,) = L("night60")
    k = t - h5["start"]
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(lay).ellipse([180, 700, 760, 1400], fill=(255, 200, 120, 60))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(60)))
    draw_char(img, "H", 440, 1130, t, "sad", 0.86, arms=(-20, 20))
    clock(img, 830, 560, 12.0 + k * 2.4)
    paste_c(img, glow_text("RAAT BHAR…", "Anton-Regular.ttf", 130, WHITE, (90, 160, 255)), W / 2, 240, eob(k / 0.2), rot=-3)
    if k > 0.9:
        paste_c(img, pill("NEEND NAHI AAYI", 58, RED, WHITE), W / 2, 400, eob((k - 0.9) / 0.2), rot=2)
        paste_c(img, emoji("💤", 90), 200, 600, 1.0); d = ImageDraw.Draw(img); d.line([(140, 540), (260, 660)], fill=RED, width=12)
    paste_c(img, emoji("🌙", 100), 160, 1500, 1.0)

def sc_apron60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    (h6,) = L("apron60")
    k = t - h6["start"]; kt = word_t(h6, "kadha", h6["start"] + 3.3); ht = word_t(h6, "hamid", h6["end"] - 1.2, exact=True)
    if t < kt - 0.1:
        draw_char(img, "A", 720, 1140, t, "happy", 0.78, arms=(-20, -130), hold=hold_apron_new60)
        draw_char(img, "H", 260, 1140, t, "sad", 0.8, arms=(-20, 20))
        paste_c(img, pill("SUBAH…", 56, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        paste_c(img, glow_text("NAYA APRON", "Anton-Regular.ttf", 120, YEL, (230, 60, 140)), W / 2, 380, eob((k - 0.8) / 0.2), rot=-2)
    else:
        q = t - kt + 0.1
        draw_char(img, "A", 820, 1220, t, "happy", 0.6, arms=(-20, 20))
        draw_char(img, "H", 200, 1240, t, "sad", 0.62, arms=(-20, 20))
        paste_c(img, apron_new60(), W / 2, 820, lerp(1.0, 2.6, eo(q / 0.4)), rot=lerp(6, 0, eo(q / 0.4)))
        paste_c(img, pill("HAATH SE KADHA", 56, WHITE, INK), W / 2, 230, eob(q / 0.2), rot=-3)
        paste_c(img, emoji("🧵", 100), 180, 520, eob((q - 0.2) / 0.25))
        if t > ht - 0.1: paste_c(img, emoji("🥹", 100), 900, 520, eob((t - ht + 0.1) / 0.25))

def sc_call60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_room("day"))
    (h7,) = L("call60")
    k = t - h7["start"]; dt = word_t(h7, "dukaan", h7["start"] + 1.2); nt = word_t(h7, "naam", h7["end"] - 1.5)
    draw_char(img, "H", 360, 1130, t, "det", 0.88, arms=(-20, -120), hold=hold_callphone60)
    paste_c(img, apron_new60(), 360, 1260, 0.8)
    if t < dt - 0.1:
        paste_c(img, pill("MAINE PHONE KIYA", 56, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("📞", 110), 820, 600, eob((k - 0.2) / 0.2))
    elif t < nt - 0.1:
        paste_c(img, bubble([("DUKAAN DUBAI", INK), ("MEIN KHULEGI.", (30, 110, 70))], 58, tail="left"), 600, 330, eob((t - dt + 0.1) / 0.2))
    else:
        q = t - nt + 0.1
        paste_c(img, bubble([("DUKAAN DUBAI", INK), ("MEIN KHULEGI.", (30, 110, 70))], 58, tail="left"), 600, 330, 1.0)
        paste_c(img, glow_text("NAAM YAHI RAHEGA!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 600, eob(q / 0.2) * (1 + 0.03 * math.sin(t * 9)), rot=-3)
        paste_c(img, emoji("💪", 100), 880, 820, eob((q - 0.2) / 0.25))

def sc_reply60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_dubai60(True))
    (h8,) = L("reply60")
    k = t - h8["start"]; tt = word_t(h8, "theek", h8["start"] + 2.6); kt = word_t(h8, "ticket", tt + 0.8)
    if t < tt - 0.1:
        paste_c(img, callscreen60("DUBAI", "CALL • 00:4" + str(int(k) % 10), dots=1 + int(k * 2) % 3), W / 2, 820, 0.85)
        paste_c(img, pill("KAAFI DER…", 60, WHITE, INK), W / 2, 230, eob(k / 0.2), rot=-3)
        paste_c(img, emoji("😬", 100), 160, 1350, 1.0)
        draw_char(img, "H", 880, 1450, t, "shock", 0.5, arms=(-20, -120), hold=hold_callphone60)
    else:
        q = t - tt + 0.1
        draw_char(img, "H", 360, 1200 - abs(math.sin(t * 6)) * (30 if t > kt else 0), t, "happy" if t > kt else "shock", 0.82,
                  arms=(-150, -150) if t > kt else (-20, -120), hold=None if t > kt else hold_callphone60)
        paste_c(img, apron_new60(), 360 + 0, 1330 - abs(math.sin(t * 6)) * (30 if t > kt else 0), 0.75)
        paste_c(img, bubble([("THEEK HAI.", (30, 110, 70))], 64, tail="left"), 640, 300, eob(q / 0.2))
        if t > kt - 0.1:
            r = t - kt + 0.1
            paste_c(img, ticket60(), lerp(1200, 680, eo(r / 0.6)), lerp(200, 640, eo(r / 0.6)), lerp(0.4, 1.0, eo(r / 0.6)), rot=lerp(30, -6, eo(r / 0.6)))
            paste_c(img, pill("TICKET BHEJ RAHE HAIN!", 52, YEL, INK), W / 2, 900, eob((r - 0.4) / 0.2), rot=2)
            for j in range(6): paste_c(img, emoji("🎉" if j % 2 else "✈️", 80), 120 + j * 170, 1500 + 40 * math.sin(t * 5 + j), eob((r - 0.5 - j * 0.05) / 0.2))

def sc_cliff60(img, t, lt):
    T_NOW[0] = t
    img.alpha_composite(bg_dubai60(True))
    h9, h10, h11 = L("cliff60")
    draw_char(img, "H", 300, 1240, t, "det", 0.8, arms=(-20, 20))
    paste_c(img, apron_new60(), 300, 1370, 0.73)
    k = t - h9["start"]
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(130 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP HOTE TOH?", "Anton-Regular.ttf", 120, WHITE, (90, 160, 255)), W / 2, 300, eob(k / 0.2), rot=-3)
    a_ = word_t(h10, "bees", h10["start"] + 0.3); b_ = word_t(h10, "apna", h10["start"] + 1.6)
    if t > a_ - 0.1: paste_c(img, pill("1  BEES CRORE LETE", 64, (40, 60, 120), WHITE), W / 2, 520, eob((t - a_ + 0.1) / 0.2), rot=-2)
    if t > b_ - 0.1: paste_c(img, pill("2  APNA NAAM RAKHTE", 64, RED, WHITE), W / 2, 690, eob((t - b_ + 0.1) / 0.2), rot=2)
    if t > h11["start"] - 0.1:
        paste_c(img, pill("1 YA 2? COMMENT KARO!", 54, YEL, INK), W / 2, 870, eob((t - h11["start"] + 0.1) / 0.2) * (1 + 0.05 * math.sin(t * 8)))
        paste_c(img, emoji("👇", 100), 780, 1010, eob((t - h11["start"] - 0.2) / 0.25) * (1 + 0.08 * math.sin(t * 10)))

SC.update({"hook60": sc_hook60, "deal60": sc_deal60, "shart60": sc_shart60, "bilal60": sc_bilal60, "sadia60": sc_sadia60, "night60": sc_night60,
           "apron60": sc_apron60, "call60": sc_call60, "reply60": sc_reply60, "cliff60": sc_cliff60})

# ======================= COLD-OPEN HOOK (owner, 2026-11-19: "add an eye / ear catching hook in the start so people won't skip")
# Day 15+: meta.json "hook": {"text": "<2-4 BIG Roman words: the problem>", "emoji": "<object at stake>", "sub": "<optional small red line>"}.
# First ~1.5 s: white flash, screen shake, rotating burst behind a slammed-in headline (+ boom/whoosh sting in hamid_audio.py).
HOOK_LEN = 1.5
def hook_on(): return META.get("day", 0) >= 15 or "hook" in META
def hook_fx(img, t):
    hk = META.get("hook")
    if not hk or t >= HOOK_LEN: return img
    out = 1 - eio((t - (HOOK_LEN - 0.3)) / 0.3)
    if t < 0.55:   # shake
        a = 26 * (1 - t / 0.55); dx, dy = int(a * math.sin(t * 95)), int(a * math.cos(t * 71))
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 255)); sh.alpha_composite(img, (max(dx, 0), max(dy, 0)), (max(-dx, 0), max(-dy, 0))); img = sh
    img.alpha_composite(Image.new("RGBA", (W, H), (10, 6, 20, int(110 * out))))   # dim the scene so the headline pops
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, cy = W / 2, 820
    for k in range(16):   # rotating burst
        a0 = k / 16 * 2 * math.pi + t * 0.9; a1 = a0 + math.pi / 16
        col = (255, 210, 40, int(150 * out)) if k % 2 else (230, 50, 60, int(150 * out))
        d.polygon([(cx, cy), (cx + math.cos(a0) * 1500, cy + math.sin(a0) * 1500), (cx + math.cos(a1) * 1500, cy + math.sin(a1) * 1500)], fill=col)
    img.alpha_composite(lay)
    k = min(1, t / 0.18); sc = (2.4 - 1.4 * eo(k)) * (1 + 0.03 * math.sin(t * 14))
    if hk.get("emoji"): paste_c(img, emoji(hk["emoji"], 220), W / 2, 560, eob((t - 0.1) / 0.2) * out, rot=-10 + 6 * math.sin(t * 9))
    paste_c(img, fit_text(hk["text"], 190, YEL, (230, 60, 70), 980), cx, cy, sc * out, rot=-4, alpha=max(0.0, min(1.0, out)))
    if hk.get("sub"): paste_c(img, pill(hk["sub"], 58, RED, WHITE), cx, cy + 190, eob((t - 0.3) / 0.2) * out, rot=3)
    if hk.get("face"):   # meta hook "face": true - Hamid's big shocked face under the headline
        hd = head("H", "wide", 3, "up"); paste_c(img, hd, W / 2, cy + 470, 1.15 * (0.9 + 0.1 * eob(t / 0.2)), rot=-4 + 3 * math.sin(t * 9))
    if t < 0.09: img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(255 * (1 - t / 0.09)))))
    return img

def frame(t, plain=False):
    if V2: return frame2(t, plain)
    s = next((x for x in SCENES if x["vstart"] <= t < x["vend"]), SCENES[-1])
    lt = t - s["vstart"]
    img = Image.new("RGBA", (W, H), (0, 0, 0, 255))
    SC[s["scene"]](img, t, lt)
    # slow push-in per scene
    z = 1 + 0.045 * eio(lt / max(1.0, s["vend"] - s["vstart"]))
    if z > 1.001:
        cw, ch = W / z, H / z
        img = img.resize((W, H), Image.BILINEAR, box=((W - cw) / 2, (H - ch) / 2 * 0.6, (W + cw) / 2, (H - ch) / 2 * 0.6 + ch))
    # scene fade from black
    if lt < 0.25 and s is not SCENES[0]:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(255 * (1 - lt / 0.25)))))
    if plain: return img.convert("RGB")
    if hook_on(): img = hook_fx(img, t)
    outro(img, t); hud(img, t); caption(img, t)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([80, 1868, W - 80, 1878], radius=5, fill=(70, 70, 90)); d.rounded_rectangle([80, 1868, 80 + (W - 160) * t / TOTAL, 1878], radius=5, fill=YEL)
    return img.convert("RGB")

# ======================= THUMBNAIL / COVER (owner, 2026-11-18: an eye-catching suspense thumbnail on every reel)
# meta.json "thumb": {"t": <seconds: the scene behind it>, "l1": "<white line>", "l2": "<big yellow line>",
#                     "emoji": "<the object of the suspense>", "tag": "<short red label, e.g. Rs 1,000>", "mood": "shock"}
# Writes thumb.png (1080x1920) + thumb.jpg, and the full render starts with THUMB_FRAMES frames of it, so the
# platforms' cover frame (Buffer thumbnailOffset ~0 ms on Instagram + TikTok) shows the thumbnail.
THUMB_FRAMES = 2
def fit_text(txt, size, color, glow, maxw=1000):
    while size > 60:
        im = glow_text(txt, "Anton-Regular.ttf", size, color, glow)
        if im.width - 80 <= maxw: return im
        size -= 8
    return glow_text(txt, "Anton-Regular.ttf", size, color, glow)
def make_thumb():
    th = META.get("thumb", {})
    t = float(th.get("t", LINES[0]["start"] + 0.8))
    bg = frame(t, plain=True).convert("RGBA").filter(ImageFilter.GaussianBlur(4))
    img = Image.new("RGBA", (W, H)); img.alpha_composite(bg)
    img.alpha_composite(Image.new("RGBA", (W, H), (10, 6, 20, 120)))
    vg = Image.new("L", (W, H), 0); ImageDraw.Draw(vg).ellipse([-260, 140, W + 260, H - 140], fill=255)
    vg = vg.filter(ImageFilter.GaussianBlur(160)); red = Image.new("RGBA", (W, H), (150, 10, 30, 230)); red.putalpha(vg.point(lambda v: 230 - int(v * 0.9)))
    img.alpha_composite(red)
    # series + day badge (inside the 4:5 / 3:4 grid-crop safe zone)
    paste_c(img, pill(f"DAY {META['day']}", 64, YEL), W / 2, 330, 1.0, rot=-3)
    paste_c(img, text_img("HAMID: ZERO SE SHURU", "Poppins-Black.ttf", 40, WHITE, 5, INK), W / 2, 430, 1.0)
    # the object of the suspense, ringed in red
    ex, ey = 790, 790
    ring = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); rd = ImageDraw.Draw(ring)
    rd.ellipse([10, 10, 410, 410], fill=(255, 255, 255, 40), outline=RED, width=18)
    paste_c(img, ring, ex, ey, 1.0)
    if th.get("emoji"): paste_c(img, emoji(th["emoji"], 230), ex, ey, 1.0, rot=-8)
    if th.get("tag"): paste_c(img, pill(th["tag"], 58, RED, WHITE), ex, ey + 250, 1.0, rot=4)
    paste_c(img, glow_text("?", "Anton-Regular.ttf", 200, YEL, (230, 60, 70)), ex + 200, ey - 190, 1.0, rot=12)
    # Hamid's big shocked face with a white rim
    mood = th.get("mood", "shock")
    hd = head("H", {"shock": "wide", "sad": "down", "happy": "happy", "det": "open"}.get(mood, "wide"),
              {"shock": 3, "sad": "sad", "happy": 0, "det": 1}.get(mood, 3), {"shock": "up", "sad": "sad", "happy": "up", "det": "angry"}.get(mood, "up"))
    hd = hd.resize((hd.width * 2, hd.height * 2), Image.LANCZOS)
    rim = Image.new("RGBA", (hd.width + 60, hd.height + 60), (0, 0, 0, 0)); a = hd.getchannel("A").point(lambda v: 255 if v > 20 else 0)
    big = Image.new("L", rim.size, 0); big.paste(a, (30, 30)); big = big.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(3))
    rim.paste(Image.new("RGBA", rim.size, WHITE), (0, 0), big)
    sk = Image.new("RGBA", hd.size, SKIN["H"] + (255,)); sk.putalpha(hd.getchannel("A").point(lambda v: 255 if v > 100 else 0))
    rim.alpha_composite(sk, (30, 30)); rim.alpha_composite(hd, (30, 30))   # opaque skin under the semi-transparent stubble
    paste_c(img, rim, 330, 900, 1.0, rot=6)
    # sweat drops / shock lines
    d = ImageDraw.Draw(img)
    for k, (x1, y1, x2, y2) in enumerate(((90, 560, 150, 620), (60, 700, 140, 720), (560, 560, 510, 620))):
        d.line([(x1, y1), (x2, y2)], fill=YEL, width=14)
    # headline
    if th.get("l1"): paste_c(img, fit_text(th["l1"], 150, WHITE, (90, 160, 255)), W / 2, 1300, 1.0, rot=-3)
    paste_c(img, fit_text(th.get("l2", META.get("title", "").upper() + "?"), 200, YEL, (230, 60, 70)), W / 2, 1480, 1.0, rot=-3)
    paste_c(img, pill("POORI KAHANI DEKHO", 44, WHITE, INK), W / 2, 1690, 1.0)
    out = img.convert("RGB"); out.save(f"{D}/thumb.png"); out.save(f"{D}/thumb.jpg", quality=92)
    return out

if V2:   # depth of field: backgrounds slightly soft, characters + props stay sharp
    import inspect
    def _dof(fn):
        memo = {}; cached = hasattr(fn, "cache_info")
        def g(*a, **k):
            key = (a, tuple(sorted(k.items())))
            if cached and key in memo: return memo[key]
            im = fn(*a, **k)
            if not isinstance(im, Image.Image) or im.size != (W, H): return im
            out = im.reduce(2).filter(ImageFilter.GaussianBlur(1.8)).resize(im.size, Image.BILINEAR)
            if cached: memo[key] = out
            return out
        return g
    for _nm in [n for n in list(globals()) if n.startswith("bg_")]:
        _fn = globals()[_nm]
        if callable(_fn) and "img" not in inspect.signature(_fn).parameters: globals()[_nm] = _dof(_fn)
if ONLY == "thumb":
    make_thumb(); print("thumb written:", f"{D}/thumb.png"); sys.exit()
if ONLY and ONLY.startswith("still:"):
    for tt in ONLY[6:].split(","):
        if V2: frame(max(0, float(tt) - 1 / FPS))   # previous frame: eye-lines + springs
        frame(float(tt)).save(f"{D}/still_{tt}.png")
    sys.exit()
THUMB = make_thumb()
n = int(TOTAL * FPS)
p = subprocess.Popen(["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                      "-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p", f"{D}/video.tmp.mp4"], stdin=subprocess.PIPE)
for k in range(THUMB_FRAMES): p.stdin.write(THUMB.tobytes())   # cover frames (audio is delayed to match at mux)
for k in range(n):
    p.stdin.write(frame(k / FPS).tobytes())
    if k % 300 == 0: print("frame", k, "/", n, flush=True)
p.stdin.close(); p.wait(); print("rc", p.returncode)
