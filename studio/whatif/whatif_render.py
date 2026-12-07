"""Kya Hoga Agar? — daily What If reel renderer (Instagram Reels, 1080x1920).
Reuses the Hamid 2D engine (studio/hamid/hamid_render.py: characters, backgrounds, props, captions, cold-open hook fx)
WITHOUT changing it: the engine's code is loaded up to its render/main block, then this file overrides the HUD,
the ending card and the thumbnail, adds What If scenes to SC, and runs the same main block.
Usage: whatif_render.py <episode dir> [still:t1,t2,... | thumb]

Script line fields (script.json): who, mode (vo/talk/beat), scene (key in SC), dev (Urdu), rom (Roman caption),
optional "stamp" (timeline label shown top-right from this line on, e.g. "1 GHANTA BAAD"), "sfx" (see whatif_audio.py),
"pop": {"big": "...", "pill": "...", "emoji": "..."} (auto overlay at the top for that line), "final": true on the last line
(question to the viewer -> ending card "AAP KYA KAROGE? COMMENT KARO").
Add new scenes for each episode below (sc_<name>(img, t, lt)) and register them in WI_SC. Keep the flat 2D look."""
import os, sys
HR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "hamid", "hamid_render.py")
_src = open(HR).read()
_MAIN = 'if ONLY == "thumb":'
assert _MAIN in _src, "hamid_render.py changed: main-block marker not found"
_eng, _main = _src.split(_MAIN, 1)
__file__ = os.path.abspath(HR)   # the engine finds its fonts/ next to itself
exec(compile(_eng, HR, "exec"), globals())

NAMES["N"] = ("NARRATOR", (90, 90, 120)); NAMES["H"] = ("HAMID", (60, 150, 255))
WI_BLUE = (60, 120, 255)

# ======================= HUD: series badge + timeline stamp
def hud(img, t):
    if t < HOOK_LEN + 0.2: return
    paste_c(img, pill(f"KYA HOGA AGAR? #{META['n']}", 36, YEL), 230, 110, 1.0)
    st = None; st0 = 0
    for l in LINES:
        if l.get("stamp") and l["start"] - 0.1 <= t: st, st0 = l["stamp"], l["start"]
    if st:
        k = t - st0 + 0.1
        paste_c(img, pill("⏱ " + st if False else st, 40, WHITE, RED), W - 220, 110, eob(k / 0.25) * (1 + 0.08 * max(0, 1 - k / 0.4)))

def pops(img, t):
    for l in LINES:
        p = l.get("pop")
        if not p or not (l["start"] - 0.05 <= t < l["end"] + 0.15): continue
        k = t - l["start"] + 0.05
        if p.get("big"): paste_c(img, fit_text(p["big"], 120, YEL, (230, 60, 70), 980), W / 2, 300, eob(k / 0.25), rot=-3)
        if p.get("pill"): paste_c(img, pill(p["pill"], 48, WHITE, INK), W / 2, 440, eob((k - 0.2) / 0.25), rot=2)
        if p.get("emoji"): paste_c(img, emoji(p["emoji"], 120), 900, 620, eob((k - 0.3) / 0.25))

# captions: same look as the Hamid engine, but long lines (4 rows) start higher so nothing hits the progress bar
def caption(img, t):
    cur = next((l for l in LINES if l.get("mode") != "beat" and l["start"] - 0.05 <= t < l["end"] + 0.2), None)
    if not cur: return
    ws = cur["words"]; hl = max([i for i, w in enumerate(ws) if w["t"] <= t] or [0])
    band = Image.new("RGBA", (W, 460), (0, 0, 0, 0)); bd = ImageDraw.Draw(band)
    for y in range(460): bd.line([(0, y), (W, y)], fill=(10, 8, 20, int(min(200, y * 1.2))))
    img.alpha_composite(band, (0, 1380))
    parts = [text_img(w["w"].replace('"', "").upper(), "Poppins-Black.ttf", 60, YEL if i == hl else WHITE, 6, INK) for i, w in enumerate(ws)]
    rows, row, rw = [], [], 0
    for p in parts:
        if row and rw + p.width > 980: rows.append(row); row, rw = [], 0
        row.append(p); rw += p.width - 10
    if row: rows.append(row)
    y = 1580 - 76 * max(0, len(rows) - 3)
    if cur["mode"] == "talk":
        nm, col = NAMES[cur["who"]]; paste_c(img, pill(nm, 34, col, WHITE), W / 2, y - 60, eob((t - cur["start"]) / 0.2))
    for r in rows[:5]:
        x = (W - sum(p.width - 10 for p in r)) / 2
        for p in r: img.alpha_composite(p, (int(x), int(y))); x += p.width - 10
        y += 76

# ======================= ending card: the question to the viewer
def outro(img, t):
    pops(img, t)
    fl = next((l for l in LINES if l.get("final")), None)
    if not fl or t < fl["start"] - 0.1: return
    k = t - fl["start"] + 0.1
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 6, 20, int(190 * eo(k / 0.3)))))
    paste_c(img, glow_text("AAP KYA", "Anton-Regular.ttf", 150, WHITE, (90, 160, 255)), W / 2, 520, eob(k / 0.3), rot=-3)
    paste_c(img, glow_text("KAROGE?", "Anton-Regular.ttf", 170, YEL, (255, 120, 40)), W / 2, 690, eob((k - 0.2) / 0.3), rot=-3)
    if META.get("question"): paste_c(img, pill(META["question"].upper(), 40, WHITE, INK), W / 2, 870, eob((k - 0.5) / 0.3))
    paste_c(img, pill("COMMENT KARO • FOLLOW KARO", 46, RED, WHITE), W / 2, 980, eob((k - 0.8) / 0.35) * (1 + 0.05 * math.sin(t * 8)))
    paste_c(img, emoji("💬", 110), W / 2 - 120, 1140, eob((k - 1.0) / 0.3)); paste_c(img, emoji("👉", 110), W / 2 + 120, 1140, eob((k - 1.1) / 0.3) * (1 + 0.08 * math.sin(t * 10)))

# ======================= thumbnail / cover (first 2 frames of the video)
def make_thumb():
    th = META.get("thumb", {})
    t = float(th.get("t", LINES[0]["start"] + 0.8))
    bg = frame(t, plain=True).convert("RGBA").filter(ImageFilter.GaussianBlur(5))
    img = Image.new("RGBA", (W, H)); img.alpha_composite(bg)
    img.alpha_composite(Image.new("RGBA", (W, H), (8, 10, 40, 140)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); cx, cy = W / 2, 820
    for k in range(16):
        a0 = k / 16 * 2 * math.pi; a1 = a0 + math.pi / 16
        d.polygon([(cx, cy), (cx + math.cos(a0) * 1500, cy + math.sin(a0) * 1500), (cx + math.cos(a1) * 1500, cy + math.sin(a1) * 1500)],
                  fill=(255, 210, 40, 60) if k % 2 else (60, 120, 255, 60))
    img.alpha_composite(lay)
    paste_c(img, pill(f"KYA HOGA AGAR? #{META['n']}", 56, YEL), W / 2, 330, 1.0, rot=-3)
    ex, ey = 790, 800
    ring = Image.new("RGBA", (420, 420), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse([10, 10, 410, 410], fill=(255, 255, 255, 50), outline=YEL, width=18)
    paste_c(img, ring, ex, ey, 1.0)
    if th.get("emoji"): paste_c(img, emoji(th["emoji"], 230), ex, ey, 1.0, rot=-8)
    if th.get("tag"): paste_c(img, pill(th["tag"], 58, RED, WHITE), ex, ey + 250, 1.0, rot=4)
    paste_c(img, glow_text("?", "Anton-Regular.ttf", 200, YEL, (230, 60, 70)), ex + 200, ey - 190, 1.0, rot=12)
    mood = th.get("mood", "shock")
    hd = head("H", {"shock": "wide", "sad": "down", "happy": "happy", "det": "open"}.get(mood, "wide"),
              {"shock": 3, "sad": "sad", "happy": 0, "det": 1}.get(mood, 3), {"shock": "up", "sad": "sad", "happy": "up", "det": "angry"}.get(mood, "up"))
    hd = hd.resize((hd.width * 2, hd.height * 2), Image.LANCZOS)
    rim = Image.new("RGBA", (hd.width + 60, hd.height + 60), (0, 0, 0, 0)); a = hd.getchannel("A").point(lambda v: 255 if v > 20 else 0)
    big = Image.new("L", rim.size, 0); big.paste(a, (30, 30)); big = big.filter(ImageFilter.MaxFilter(25)).filter(ImageFilter.GaussianBlur(3))
    rim.paste(Image.new("RGBA", rim.size, WHITE), (0, 0), big)
    sk = Image.new("RGBA", hd.size, SKIN["H"] + (255,)); sk.putalpha(hd.getchannel("A").point(lambda v: 255 if v > 100 else 0))
    rim.alpha_composite(sk, (30, 30)); rim.alpha_composite(hd, (30, 30))
    paste_c(img, rim, 330, 900, 1.0, rot=6)
    if th.get("l1"): paste_c(img, fit_text(th["l1"], 150, WHITE, WI_BLUE), W / 2, 1300, 1.0, rot=-3)
    paste_c(img, fit_text(th.get("l2", META.get("title", "").upper() + "?"), 190, YEL, (230, 60, 70)), W / 2, 1480, 1.0, rot=-3)
    paste_c(img, pill("END TAK DEKHO 👀" if False else "END TAK DEKHO", 44, WHITE, INK), W / 2, 1690, 1.0)
    out = img.convert("RGB"); out.save(f"{D}/thumb.png"); out.save(f"{D}/thumb.jpg", quality=92)
    return out

# ======================= shared What If helpers
def sky_stars(img, t, n=60, seed=3, y1=900):
    rs = np.random.default_rng(seed); d = ImageDraw.Draw(img)
    for j in range(n):
        x, y, r = rs.uniform(0, W), rs.uniform(150, y1), rs.uniform(2, 6)
        a = 0.5 + 0.5 * math.sin(t * rs.uniform(2, 5) + j)
        d.ellipse([x - r, y - r, x + r, y + r], fill=mixc((80, 90, 140), (255, 250, 220), a))
def globe(img, cx, cy, r, t, dark=0.0):
    g = Image.new("RGBA", (2 * r + 20, 2 * r + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(g)
    d.ellipse([10, 10, 2 * r + 10, 2 * r + 10], fill=mixc((60, 140, 230), (20, 30, 60), dark), outline=INK, width=8)
    off = (t * 40) % (2 * r)
    for k, (bx, by, bw, bh) in enumerate(((0.2, 0.3, 0.35, 0.25), (0.55, 0.2, 0.3, 0.4), (0.3, 0.62, 0.25, 0.2), (0.75, 0.65, 0.2, 0.15))):
        x = 10 + ((bx * 2 * r + off) % (2 * r + 80)) - 40
        d.ellipse([x, 10 + by * 2 * r, x + bw * 2 * r, 10 + (by + bh) * 2 * r], fill=mixc((70, 190, 110), (25, 50, 40), dark))
    m = Image.new("L", g.size, 0); ImageDraw.Draw(m).ellipse([10, 10, 2 * r + 10, 2 * r + 10], fill=255)
    out = Image.new("RGBA", g.size, (0, 0, 0, 0)); out.paste(g, (0, 0), m)
    ImageDraw.Draw(out).ellipse([10, 10, 2 * r + 10, 2 * r + 10], outline=INK, width=8)
    paste_c(img, out, cx, cy, 1.0)
@lru_cache(None)
def nosignal_phone():
    im = phone_img(True).copy(); d = ImageDraw.Draw(im); w, h = im.size
    d.rectangle([w * 0.15, h * 0.2, w * 0.85, h * 0.8], fill=(30, 30, 40))
    d.text((w / 2, h * 0.42), "NO", font=fnt("Anton-Regular.ttf", int(w * 0.22)), fill=RED, anchor="mm")
    d.text((w / 2, h * 0.6), "SIGNAL", font=fnt("Anton-Regular.ttf", int(w * 0.16)), fill=WHITE, anchor="mm")
    return im
def hold_nosig(img, x, y, sc): paste_c(img, nosignal_phone(), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)
@lru_cache(None)
def card_machine(dead=True):
    im = Image.new("RGBA", (220, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([10, 10, 210, 330], radius=26, fill=(60, 60, 75), outline=INK, width=6)
    d.rounded_rectangle([34, 34, 186, 130], radius=10, fill=(30, 30, 40) if dead else (160, 230, 180))
    d.text((110, 82), "ERROR", font=fnt("Anton-Regular.ttf", 40), fill=RED, anchor="mm")
    for r in range(3):
        for c in range(3): d.rounded_rectangle([40 + c * 50, 160 + r * 50, 80 + c * 50, 196 + r * 50], radius=8, fill=(200, 200, 210), outline=INK, width=3)
    return im

# ======================= EPISODE 1: Internet Band (24 ghante bina internet)
def sc_hook_net(img, t, lt):
    img.alpha_composite(bg_room("night")); bulb_glow(img, 40)
    (v0,) = L("hook_net")
    globe(img, 540, 520, 230, t, dark=eo((t - 1.2) / 1.0))
    draw_char(img, "H", 300, 1010, t, "shock", 0.95, arms=(-20, 110), hold=hold_nosig)
    bt = word_t(v0, "band", v0["end"] - 0.5)
    if t > bt - 0.1:
        stamp(img, "BAND!", 760, 900, t - bt + 0.1, RED, -8, 130)
        for j in range(6):
            a = j / 6 * 2 * math.pi + t
            paste_c(img, emoji("📵", 70), 540 + math.cos(a) * 300, 520 + math.sin(a) * 300, eob((t - bt - j * 0.05) / 0.2))

def sc_title(img, t, lt):
    img.alpha_composite(grad((15, 20, 60), (60, 40, 120))); sky_stars(img, t, 50)
    globe(img, 540, 1150, 330, t, dark=0.5)
    paste_c(img, glow_text("KYA HOGA", "Anton-Regular.ttf", 170, WHITE, WI_BLUE), W / 2, 420, eob(lt / 0.3), rot=-3)
    paste_c(img, glow_text("AGAR…", "Anton-Regular.ttf", 190, YEL, (255, 120, 40)), W / 2, 600, eob((lt - 0.3) / 0.3), rot=-3)
    paste_c(img, pill(META.get("title_pill", "24 GHANTE • NO INTERNET"), 54, RED, WHITE), W / 2, 780, eob((lt - 1.0) / 0.3) * (1 + 0.04 * math.sin(t * 8)), rot=2)

def sc_room_net(img, t, lt):
    img.alpha_composite(bg_room("night")); bulb_glow(img, 50)
    vh, vn = L("room_net")
    if t < vn["start"]:
        k = t - vh["start"]
        draw_char(img, "H", 330, 1010, t, "shock", 0.95, arms=(-130, 110), hold=hold_nosig)
        paste_c(img, pill("WiFi ❌" if False else "WIFI: GAYA", 52, RED, WHITE), 780, 420, eob(k / 0.3), rot=4)
        dt_ = word_t(vh, "data", vh["start"] + 1.2)
        if t > dt_ - 0.1: paste_c(img, pill("DATA: 0", 52, RED, WHITE), 780, 540, eob((t - dt_ + 0.1) / 0.3), rot=-3); paste_c(img, emoji("😱", 100), 860, 700, eob((t - dt_) / 0.3))
        paste_c(img, emoji("📶", 110), 780, 290, eob(k / 0.3) * (0.6 + 0.4 * abs(math.sin(t * 6))))
    else:
        k = t - vn["start"]
        img.alpha_composite(grad((10, 12, 30), (30, 30, 60)))
        for r in range(4):
            for c in range(5):
                x, y = 140 + c * 200, 450 + r * 260
                q = eob((k - (r * 5 + c) * 0.04) / 0.25)
                paste_c(img, nosignal_phone(), x, y, 0.75 * q, rot=(r + c) % 3 * 6 - 6)
        paste_c(img, glow_text("ARBON PHONE…", "Anton-Regular.ttf", 110, WHITE, WI_BLUE), W / 2, 260, eob(k / 0.3), rot=-3)
        kt = word_t(vn, "khamosh", vn["end"] - 0.6)
        if t > kt - 0.1: stamp(img, "KHAMOSH", W / 2, 1300, t - kt + 0.1, RED, -6, 120)

def sc_shop_net(img, t, lt):
    img.alpha_composite(bg_bazaar())
    v1, vh, v2, b = L("shop_net")
    draw_char(img, "C", 800, 990, t, "n" if t < v2["start"] else "happy", 0.9, arms=(-20, 20) if t < v2["start"] else (-140, 20), laugh=v2["start"] < t < b["end"])
    draw_char(img, "H", 280, 1010, t, "det" if t < v2["start"] else "shock", 0.88, arms=(-20, 110), hold=hold_phone if t < v2["start"] else hold_notes)
    if t < vh["start"]:
        k = t - v1["start"]
        paste_c(img, card_machine(), 560, 620, eob(k / 0.3) * 0.9, rot=-6)
        at = word_t(v1, "atm", v1["start"] + 1.6)
        if t > at - 0.1: paste_c(img, pill("ATM: OUT OF SERVICE", 46, RED, WHITE), W / 2, 420, eob((t - at + 0.1) / 0.3), rot=-3)
        st = word_t(v1, "sab", v1["end"] - 0.5)
        if t > st - 0.1: stamp(img, "SAB BAND!", W / 2, 230, t - st + 0.1, RED, -6, 110)
    elif t < v2["start"]:
        k = t - vh["start"]
        paste_c(img, bubble([("ONLINE", INK), ("PAYMENT?", WI_BLUE)], 50, tail="left"), 330, 520, eob(k / 0.3))
        paste_c(img, emoji("🥺", 90), 560, 700, eob((k - 0.3) / 0.3))
    else:
        k = t - v2["start"]
        paste_c(img, glow_text("SIRF CASH!", "Anton-Regular.ttf", 150, YEL, (40, 150, 90)), W / 2, 330, eob((k - 0.6) / 0.25) * (1 + 0.04 * math.sin(t * 12)), rot=-4)
        paste_c(img, text_img("HA HA HA!", "Anton-Regular.ttf", 80, WHITE, 8, INK), 820, 560, eob(k / 0.25), rot=6)
        if t > b["start"] - 0.05:
            for j in range(8):
                q = ((t - b["start"]) * 1.2 + j * 0.13) % 1
                paste_c(img, emoji("💵", 60), 120 + j * 120, 200 + q * 700, 0.9, rot=q * 200)

def sc_city_net(img, t, lt):
    img.alpha_composite(bg_street("day"))
    v1, v2, vh = L("city_net")
    if t < v2["start"]:
        k = t - v1["start"]
        rows = [("ORDER #4471", INK), ("PENDING…", (230, 130, 40)), ("PENDING…", (230, 130, 40)), ("FAILED ✕" if False else "FAILED", RED)]
        paste_c(img, phone_card("ONLINE ORDER", rows, v1["start"] + 0.2, t, (230, 60, 70), 600), 300, 700, eob(k / 0.3) * 0.85, rot=-4)
        dt_ = word_t(v1, "daftar", v1["start"] + 1.8)
        if t > dt_ - 0.1:
            paste_c(img, pill("DAFTAR: KHAALI", 50, WHITE, INK), 780, 1100, eob((t - dt_ + 0.1) / 0.3), rot=4)
            paste_c(img, emoji("🏢", 150), 780, 900, eob((t - dt_) / 0.3)); paste_c(img, emoji("🦗", 70), 900, 980, eob((t - dt_ - 0.3) / 0.3))
    elif t < vh["start"]:
        k = t - v2["start"]
        draw_char(img, "K", 300, 1000, t, "shock", 0.82, arms=(-130, 20)); draw_char(img, "Z", 760, 1060, t, "n", 0.7, arms=(-130, 20))
        paste_c(img, pill("MAP: LOADING…", 48, RED, WHITE), W / 2, 300, eob(k / 0.3), rot=-3)
        paste_c(img, emoji("🗺️" if False else "🧭", 110), 540, 520, eob((k - 0.2) / 0.3) * (1 + 0.1 * math.sin(t * 10)), rot=20 * math.sin(t * 7))
        paste_c(img, bubble([("RAASTA?", INK)], 46, tail="right"), 760, 680, eob((k - 0.6) / 0.3))
    else:
        k = t - vh["start"]
        draw_char(img, "H", 300, 1010, t, "det", 0.88, arms=(-20, -100)); draw_char(img, "O" if False else "C", 790, 1000, t, "happy", 0.88, arms=(-140, 20))
        paste_c(img, bubble([("CHACHA, SADDAR", INK), ("KIDHAR HAI?", WI_BLUE)], 44, tail="left"), 330, 470, eob(k / 0.3))
        if k > 1.0: paste_c(img, text_img("SEEDHA… PHIR ULTA… PHIR SEEDHA!", "Poppins-Black.ttf", 40, YEL, 6, INK), W / 2, 330, eob((k - 1.0) / 0.3), rot=-3); paste_c(img, emoji("😵‍💫" if False else "😵", 90), 560, 720, eob((k - 1.2) / 0.3))

def sc_roof_net(img, t, lt):
    v1, v2, vh, b = L("roof_net")
    img.alpha_composite(bg_street("night")); sky_stars(img, t, 40 if t < vh["start"] else 160, y1=1000)
    if t < v2["start"]:
        k = t - v1["start"]
        draw_char(img, "H", W / 2, 1010, t, "n", 0.9, arms=(-20, 20))
        paste_c(img, glow_text("KUCH AISA HUA…", "Anton-Regular.ttf", 120, WHITE, (150, 90, 255)), W / 2, 320, eob((k - 0.8) / 0.3), rot=-3)
        paste_c(img, emoji("🤔", 100), 820, 620, eob((k - 1.0) / 0.3))
    elif t < vh["start"]:
        k = t - v2["start"]
        draw_char(img, "Z", 230, 1060, t, "happy", 0.7, arms=(-140, 60), laugh=True)
        draw_char(img, "K", 820, 1000, t, "happy", 0.8, arms=(-20, -120), laugh=True)
        paste_c(img, emoji("🏏", 120), 330, 860, eob(k / 0.3), rot=-30 + 20 * math.sin(t * 8))
        q = (k * 1.5) % 1; paste_c(img, emoji("⚾" if False else "🔴", 40), lerp(380, 900, q), 700 - 300 * 4 * q * (1 - q), 1.0)
        ct = word_t(v2, "cricket", v2["start"] + 1.4)
        if t > ct - 0.1: paste_c(img, pill("GALI CRICKET!", 52, GRN, WHITE), W / 2, 300, eob((t - ct + 0.1) / 0.3), rot=-3)
        pt = word_t(v2, "padosiyon", v2["end"] - 1.0)
        if t > pt - 0.1: paste_c(img, pill("PADOSI = DOST", 48, YEL), W / 2, 420, eob((t - pt + 0.1) / 0.3), rot=3)
    else:
        k = t - vh["start"]
        draw_char(img, "H", W / 2, 1010, t, "happy", 0.9, arms=(-150, 150))
        paste_c(img, bubble([("ITNE TAARE?!", INK)], 52, tail="left"), 380, 450, eob(k / 0.3))
        if t > b["start"] - 0.05: paste_c(img, emoji("✨", 120), 800, 400, eob((t - b["start"]) / 0.2) * (1 + 0.1 * math.sin(t * 9)))

def sc_back_net(img, t, lt):
    vw, b, v2, vh, fq = L("back_net")
    img.alpha_composite(bg_room("day"))
    draw_char(img, "H", 300, 1010, t, "shock" if t < vh["start"] else "happy", 0.9, arms=(-20, 110), hold=hold_phone)
    if t < b["start"]:
        k = t - vw["start"]
        globe(img, 760, 560, 200, t, dark=1 - eo((k - 0.8) / 0.6))
        wt = word_t(vw, "wapis", vw["end"] - 0.6)
        if t > wt - 0.1: paste_c(img, glow_text("WAPIS!", "Anton-Regular.ttf", 160, YEL, (40, 190, 110)), W / 2, 260, eob((t - wt + 0.1) / 0.25), rot=-4); paste_c(img, emoji("📶", 110), 900, 860, eob((t - wt) / 0.3))
    elif t < vh["start"]:
        k = t - b["start"]
        n_ = int(min(14, k * 9))
        for j in range(n_):
            rs = np.random.default_rng(j); x, y = rs.uniform(560, 960), rs.uniform(250, 1150)
            paste_c(img, pill(["🔔 99+", "💬 NEW", "❤️ LIKE", "📩 MSG"][j % 4] if False else ["99+", "NEW MSG", "LIKE", "TAG"][j % 4], 34, [RED, WI_BLUE, (230, 90, 140), GRN][j % 4], WHITE), x, y, eob((k - j / 9) / 0.15), rot=rs.uniform(-10, 10))
        if t > v2["start"]:
            st = word_t(v2, "scroll", v2["end"] - 0.6)
            paste_c(img, pill("HAZAAROn NOTIFICATIONS" if False else "HAZAARON NOTIFICATIONS", 46, RED, WHITE), W / 2, 230, eob((t - v2["start"]) / 0.3), rot=-3)
            if t > st - 0.1: stamp(img, "SCROLL…", 680, 1200, t - st + 0.1, WI_BLUE, -6, 110)
    else:
        k = t - vh["start"]
        sky_stars(img, t, 0)
        paste_c(img, bubble([("PAR WOH RAAT…", INK), ("YAAD RAHEGI", (150, 90, 255))], 48, tail="left"), 380, 470, eob(k / 0.3))
        paste_c(img, emoji("🌌", 120), 800, 700, eob((k - 0.4) / 0.3))


# ======================= EPISODE 2: Gravity Gayab (7 second bina gravity; the 12 August 2026 hoax)
def drift(t, t0, amp, dur=2.0, seed=0): return -amp * eio((t - t0) / dur) + 10 * math.sin(t * 2.3 + seed)
def floaters(img, t, t0, items, amp=520, y0=1330, spin=60):
    for j, (e, x, sz) in enumerate(items):
        y = y0 + drift(t, t0 + j * 0.12, amp * (0.6 + 0.4 * ((j * 37) % 10) / 10), 2.2, j)
        paste_c(img, emoji(e, int(sz * 1.7)), x, y, eob((t - t0 + 0.3) / 0.3), rot=math.sin(t * 1.5 + j) * spin)
def shake(img, t, t0, a=22, dur=0.5):
    k = t - t0
    if 0 <= k < dur:
        a = a * (1 - k / dur); dx, dy = int(a * math.sin(k * 90)), int(a * math.cos(k * 70))
        sh = img.copy(); img.paste((0, 0, 0, 255), [0, 0, W, H]); img.alpha_composite(sh, (max(dx, 0), max(dy, 0)), (max(-dx, 0), max(-dy, 0)))
def drops(img, x, y, t, n=6):
    d = ImageDraw.Draw(img)
    for j in range(n):
        a = j / n * 2 * math.pi + t * 0.8; r = 70 + 20 * math.sin(t * 2 + j); q = 10 + 6 * (j % 3)
        cx, cy = x + math.cos(a) * r, y + math.sin(a) * r * 0.7
        d.ellipse([cx - q, cy - q, cx + q, cy + q], fill=(150, 90, 50), outline=INK, width=3)
def ruler(img, x, y_floor, h_px, k):
    d = ImageDraw.Draw(img); top = y_floor - h_px * eo(k / 0.4)
    d.line([(x, y_floor), (x, top)], fill=YEL, width=10)
    for yy in (y_floor, top): d.line([(x - 40, yy), (x + 40, yy)], fill=YEL, width=10)

def sc_hook_grav(img, t, lt):
    img.alpha_composite(bg_room("day"))
    floaters(img, t, 0.0, [("☕", 180, 70), ("📱", 880, 64), ("👟", 300, 80), ("📚", 760, 80), ("🍎", 520, 60), ("🧢", 960, 70)], amp=700)
    draw_char(img, "H", 540, 1000 + drift(t, 0.3, 120, 2.5), t, "shock", 0.92, arms=(-150, 150))
    (v0,) = L("hook_grav")
    st = word_t(v0, "sirf", v0["end"] - 1.0)
    if t > st - 0.1: stamp(img, "7 SECOND!", W / 2, 300, t - st + 0.1, RED, -6, 120)

def sc_room_grav(img, t, lt):
    vh, vn, b = L("room_grav")
    img.alpha_composite(bg_room("day"))
    if t < vn["start"]:
        k = t - vh["start"]
        draw_char(img, "H", 330, 1010, t, "shock", 0.95, arms=(-20, -120))
        cy = 1060 + drift(t, vh["start"], 520, 1.8)
        paste_c(img, emoji("☕", 170), 540, cy, 1.0, rot=k * 40)
        drops(img, 520, cy - 40, t, int(min(6, k * 6)))
        paste_c(img, pill("CUP: UD GAYA!", 52, RED, WHITE), 780, 300, eob((k - 0.6) / 0.3), rot=4)
    else:
        k = t - vn["start"]
        lift = 260 * eio(k / 2.5) + 12 * math.sin(t * 2)
        floaters(img, t, vn["start"] - 0.5, [("☕", 820, 90), ("📱", 160, 70), ("🧸", 900, 80)], amp=500, y0=1200)
        d = ImageDraw.Draw(img); sw = 200 * (1 - 0.3 * eio(k / 2.5))
        d.ellipse([330 - sw, 1395, 330 + sw, 1430], fill=(60, 40, 30, 120))
        draw_char(img, "H", 330, 1010 - lift, t, "shock" if t < b["start"] else "happy", 0.95, arms=(-160, 160))
        ht = word_t(vn, "hawa", vn["end"] - 0.6)
        if t > ht - 0.1: stamp(img, "HAWA MEIN!", 760, 300, t - ht + 0.1, WI_BLUE, -6, 110)
        if t > b["start"] - 0.05: paste_c(img, emoji("😵", 110), 760, 560, eob((t - b["start"]) / 0.25), rot=10 * math.sin(t * 6))

def sc_street_grav(img, t, lt):
    v1, vh = L("street_grav")
    img.alpha_composite(bg_street("day"))
    if t < vh["start"]:
        k = t - v1["start"]
        floaters(img, t, v1["start"], [("🩴", 150, 80), ("🐈", 420, 110), ("🩴", 650, 70), ("🐈", 900, 100), ("⚽", 280, 70), ("🪣", 780, 80)], amp=650, y0=1380)
        draw_char(img, "Z", 560, 1060 + drift(t, v1["start"] + 0.4, 220, 2.0), t, "happy", 0.7, arms=(-160, 160), laugh=True)
        st = word_t(v1, "sab", v1["end"] - 0.6)
        if t > st - 0.1: stamp(img, "SAB UPAR!", W / 2, 300, t - st + 0.1, RED, -5, 120)
    else:
        k = t - vh["start"]
        cyc = 1000 + drift(t, vh["start"] - 1.0, 280, 1.5, 2)
        draw_char(img, "C", 780, cyc, t, "shock", 0.85, arms=(-160, 160))
        paste_c(img, emoji("🪁", 120), 930, cyc - 330, 1.0, rot=15 * math.sin(t * 3))
        draw_char(img, "H", 300, 1010 + drift(t, vh["start"] - 1.0, 160, 1.5), t, "happy", 0.88, arms=(-20, -130))
        paste_c(img, bubble([("CHACHA! PATANG NAHI…", INK), ("AAP UD RAHE HO!", WI_BLUE)], 44, tail="left"), 420, 380, eob(k / 0.3))
        if k > 1.2: paste_c(img, emoji("😂", 100), 560, 640, eob((k - 1.2) / 0.3))

def sc_sky_grav(img, t, lt):
    vn, vh, b = L("sky_grav")
    img.alpha_composite(bg_street("day"))
    lift = 230 + 14 * math.sin(t * 2)
    d = ImageDraw.Draw(img); d.ellipse([340, 1395, 740, 1430], fill=(60, 40, 30, 110))
    draw_char(img, "H", 540, 1000 - lift, t, "shock" if t < vh["start"] else "happy", 0.9, arms=(-160, 160), laugh=t > vh["start"])
    floaters(img, t, vn["start"] - 3, [("🩴", 160, 70), ("🐈", 900, 100), ("🪁", 820, 90)], amp=420, y0=1300)
    if t < vh["start"]:
        k = t - vn["start"]
        ruler(img, 880, 1410, 300, k - 1.2)
        ft = word_t(vn, "foot", vn["end"] - 1.2)
        if t > ft - 0.1: paste_c(img, pill("SIRF 1-2 FOOT", 58, YEL), W / 2, 300, eob((t - ft + 0.1) / 0.3), rot=-3)
        paste_c(img, pill("ZAMEEN GOL HAI • NEECHE MUDTI HAI", 36, WHITE, INK), W / 2, 420, eob((k - 2.4) / 0.3))
    else:
        k = t - vh["start"]
        paste_c(img, bubble([("MAZAA AA", INK), ("RAHA HAI!", GRN)], 50, tail="left"), 300, 380, eob(k / 0.3))
        if t > b["start"] - 0.05:
            for j in range(5): paste_c(img, emoji("✨", 70), 300 + j * 130, 250 + 60 * math.sin(t * 4 + j), eob((t - b["start"] - j * 0.05) / 0.2))

def sc_fall_grav(img, t, lt):
    v1, b, vh = L("fall_grav")
    img.alpha_composite(bg_room("day"))
    dt_ = word_t(v1, "dharaam", v1["end"] - 0.7)
    if t < dt_:
        k = t - v1["start"]
        floaters(img, t, v1["start"] - 4, [("☕", 820, 90), ("📱", 160, 70), ("👟", 900, 80), ("📚", 260, 80)], amp=520, y0=1200)
        draw_char(img, "H", 540, 760 + 12 * math.sin(t * 2), t, "shock", 0.9, arms=(-160, 160))
        n = 5 + min(2, int(k / 0.7))
        paste_c(img, glow_text(str(n), "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), 850, 330, eob(((k % 0.7)) / 0.2), rot=-6)
    else:
        k = t - dt_
        fall = eio(k / 0.18)
        draw_char(img, "H", 540, lerp(760, 1080, fall), t, "shock" if t < vh["start"] else "sad", 0.9, arms=(-40, 40) if k > 0.2 else (-160, 160))
        for j, (e, x) in enumerate((("📱", 160), ("👟", 900), ("📚", 260))):
            paste_c(img, emoji(e, 130), x, lerp(800, 1340, fall), 1.0, rot=20 * j)
        stamp(img, "DHARAAM!", W / 2, 300, k, RED, -6, 140)
        if t > vh["start"] - 0.3:
            kk = t - vh["start"] + 0.3
            hy = 1080 - 70 * 0.9 - 150
            paste_c(img, emoji("☕", 150), 540, lerp(400, hy, eio(kk / 0.25)), 1.0, rot=180)
            if kk > 0.25:
                d = ImageDraw.Draw(img)
                for j in range(5): x = 470 + j * 35; d.line([(x, hy + 40), (x, hy + 80 + 30 * ((j * 7) % 3) * min(1, kk - 0.25))], fill=(150, 90, 50), width=10)
            paste_c(img, pill("CHAI… SAR PAR!", 52, (150, 90, 50), WHITE), W / 2, 480, eob((kk - 0.6) / 0.3), rot=3)
        shake(img, t, dt_, 28, 0.6)

def sc_truth_grav(img, t, lt):
    v1, fq = L("truth_grav")
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    k = t - v1["start"]
    draw_char(img, "H", 300, 1010, t, "shock", 0.9, arms=(-20, 110), hold=hold_phone)
    paste_c(img, pill("12 AUGUST 2026: KUCH NAHI HUA", 44, WHITE, INK), W / 2, 260, eob((k - 0.8) / 0.3), rot=-2)
    at = word_t(v1, "afwah", v1["start"] + 3.0)
    if t > at - 0.1: stamp(img, "AFWAH!", 760, 560, t - at + 0.1, RED, -8, 150)
    gt = word_t(v1, "scientists", v1["start"] + 4.0)
    if t > gt - 0.1:
        paste_c(img, pill("GRAVITY BAND NAHI HO SAKTI", 44, GRN, WHITE), W / 2, 400, eob((t - gt + 0.1) / 0.3), rot=2)
        paste_c(img, emoji("🌍", 160), 780, 850, eob((t - gt) / 0.3))

# ======================= EPISODE 3: Future Se Message (a message from yourself, 1 saal baad; the "Remember November 2026" AI meme)
def chat_card(sender, rows, col=(30, 90, 170), w=520):
    """Phone chat card: header with sender, then message bubbles (list of (text, colour))."""
    ts = [text_img(x, "Poppins-Black.ttf", 34, c) for x, c in rows]
    h = 150 + sum(t_.height + 34 for t_ in ts) + 40
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=44, fill=(25, 25, 30), outline=INK, width=7)
    d.rounded_rectangle([16, 16, w - 17, h - 17], radius=32, fill=(236, 240, 232))
    d.rounded_rectangle([16, 16, w - 17, 120], radius=32, fill=col); d.rectangle([16, 80, w - 17, 120], fill=col)
    d.text((w / 2, 68), sender, font=fnt("Poppins-Black.ttf", 36), fill=WHITE, anchor="mm")
    y = 150
    for t_ in ts:
        d.rounded_rectangle([36, y - 12, 36 + t_.width + 40, y + t_.height + 12], radius=20, fill=(215, 250, 200), outline=INK, width=3)
        im.alpha_composite(t_, (56, int(y))); y += t_.height + 34
    return im
@lru_cache(None)
def card_future(): return chat_card("HAMID (1 SAAL BAAD)", [("MAIN TUM HOON…", INK), ("FUTURE SE! ⏳" if False else "FUTURE SE!", (150, 50, 200))], (120, 50, 180))
@lru_cache(None)
def card_q3(): return chat_card("HAMID (1 SAAL BAAD)", [("KAL KE PAPER MEIN…", INK), ("SAWAAL NO. 3 AAYEGA!", RED)], (120, 50, 180))
@lru_cache(None)
def card_bilal(): return chat_card("BILAL", [("HAHA! PRANK THA 😂" if False else "HAHA! PRANK THA!", INK), ("Q3 HAR SAAL AATA HAI", RED)], (255, 130, 40))
def hold_fphone(img, x, y, sc): paste_c(img, phone_img(True), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)
@lru_cache(None)
def meme_post(seed):
    w, h = 300, 360; im = Image.new("RGBA", (w, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, h - 1], radius=26, fill=(250, 250, 255), outline=INK, width=6)
    d.rounded_rectangle([18, 18, w - 19, 230], radius=16, fill=[(40, 50, 90), (70, 40, 110), (30, 70, 90)][seed % 3])
    d.text((w / 2, 95), "REMEMBER", font=fnt("Anton-Regular.ttf", 50), fill=WHITE, anchor="mm")
    d.text((w / 2, 165), "NOVEMBER", font=fnt("Anton-Regular.ttf", 50), fill=YEL, anchor="mm")
    d.text((w / 2, 280), "♥ 2.1M  💬" if False else "♥ 2.1M   ↻ 90K", font=fnt("Poppins-Black.ttf", 28), fill=RED, anchor="mm")
    return im
@lru_cache(None)
def cal_page(day=23):
    im = Image.new("RGBA", (420, 460), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 419, 459], radius=30, fill=(255, 250, 235), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 419, 120], radius=30, fill=RED); d.rectangle([0, 80, 419, 120], fill=RED)
    d.text((210, 62), "NOVEMBER 2026", font=fnt("Anton-Regular.ttf", 54), fill=WHITE, anchor="mm")
    d.text((210, 290), str(day), font=fnt("Anton-Regular.ttf", 220), fill=INK, anchor="mm")
    return im
@lru_cache(None)
def paper_q3(tick=False):
    im = Image.new("RGBA", (640, 620), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 639, 619], radius=16, fill=(252, 250, 240), outline=INK, width=7)
    d.text((320, 60), "PAPER • 9:00 AM", font=fnt("Anton-Regular.ttf", 54), fill=(150, 50, 70), anchor="mm")
    d.line([(36, 104), (604, 104)], fill=(150, 50, 70), width=5)
    for j, q in enumerate(("Q1.  ___________", "Q2.  ___________", "Q3.  SAWAAL NO. 3", "Q4.  ___________")):
        y = 170 + j * 110
        if j == 2: d.rounded_rectangle([24, y - 44, 616, y + 44], radius=14, fill=(255, 240, 150), outline=RED, width=5)
        d.text((60, y), q, font=fnt("Poppins-Black.ttf", 40), fill=INK, anchor="lm")
    if tick: d.text((560, 390), "✓" if False else "OK", font=fnt("Anton-Regular.ttf", 60), fill=GRN, anchor="mm")
    return im

def sc_hook_fut(img, t, lt):
    img.alpha_composite(bg_room("night")); bulb_glow(img, 40)
    (v0,) = L("hook_fut")
    clock(img, 880, 330, 0.0)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([520, 520, 1060, 1180], fill=(160, 120, 255, int(70 + 40 * math.sin(t * 6))))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    draw_char(img, "H", 300, 1010, t, "shock", 0.95, arms=(-20, 110), hold=hold_fphone)
    paste_c(img, card_future(), 760, 850, eob((t - 0.15) / 0.3), rot=4 + 2 * math.sin(t * 3))
    st = word_t(v0, "saal", v0["end"] - 1.2)
    if t > st - 0.1: stamp(img, "1 SAAL BAAD SE!", W / 2, 1240, t - st + 0.1, (120, 50, 180), -5, 100)
    if t > 0.2: paste_c(img, emoji("😳", 100), 520, 640, eob((t - 0.3) / 0.25))

def sc_meme_fut(img, t, lt):
    (v1,) = L("meme_fut"); k = t - v1["start"]
    img.alpha_composite(grad((25, 20, 60), (80, 40, 130))); sky_stars(img, t, 40)
    for j, (x, y, r) in enumerate(((190, 420, -8), (540, 380, 4), (890, 440, 9), (190, 790, 6), (890, 800, -6))):
        paste_c(img, meme_post(j), x, y + 8 * math.sin(t * 2 + j), 0.85 * eob((k - j * 0.18) / 0.25), rot=r)
    nt = word_t(v1, "november", v1["start"] + 2.6, exact=False)
    nt2 = [w["t"] for w in v1["words"] if w["w"].lower().strip(".,…!?'") .startswith("november")]
    at = nt2[-1] if len(nt2) > 1 else v1["end"] - 1.2
    draw_char(img, "H", 470, 1110, t, "shock" if t > at else "n", 0.8, arms=(-20, 110), hold=hold_fphone)
    if t > at - 0.1:
        paste_c(img, cal_page(23), 820, 1120, eob((t - at + 0.1) / 0.3), rot=-5)
        paste_c(img, emoji("😨", 110), 940, 880, eob((t - at - 0.2) / 0.25))
    paste_c(img, pill("SAB KEH RAHE THE…", 46, YEL), W / 2, 240, eob(k / 0.3), rot=-2)

def sc_room_fut(img, t, lt):
    vh, vn, b = L("room_fut")
    img.alpha_composite(bg_room("night")); bulb_glow(img, 50)
    if t < vn["start"]:
        k = t - vh["start"]
        draw_char(img, "H", 300, 1010, t, "shock", 0.95, arms=(-20, 110), hold=hold_fphone)
        paste_c(img, card_q3(), 770, 760, eob(k / 0.3), rot=3)
        qt = word_t(vh, "3", vh["end"] - 1.0)
        if t > qt - 0.1: stamp(img, "Q3!", 800, 1220, t - qt + 0.1, RED, -8, 140)
    else:
        k = t - vn["start"]
        hrs = 0.0 + 8.0 * eio(min(1, k / (b["end"] - vn["start"])))
        clock(img, 880, 330, hrs)
        d = ImageDraw.Draw(img); d.rectangle([140, 1180, 940, 1220], fill=(120, 80, 50), outline=INK, width=5)
        sleepy = t > b["start"]
        draw_char(img, "H", 540, 1000 + (40 if sleepy else 0), t, "sleep" if sleepy else "det", 0.9, arms=(-60, 60), hold=hold_book)
        for j in range(min(6, int(k * 1.6))):
            paste_c(img, pill("SAWAAL 3", 34, WHITE, INK), 230 + (j % 2) * 620, 620 + (j // 2) * 120, eob((k - j / 1.6) / 0.2), rot=(-6, 6)[j % 2])
        if k > 1.0: paste_c(img, emoji("☕", 90), 260, 1130, 1.0)
        if k > 2.0: paste_c(img, emoji("☕", 90), 340, 1130, 1.0, rot=8)
        if sleepy: zzz(img, 660, 760, t); paste_c(img, pill("RAAT 3 BAJE…", 44, YEL), W / 2, 260, eob((t - b["start"]) / 0.2), rot=-3)

def sc_exam_fut(img, t, lt):
    v1, vh = L("exam_fut")
    img.alpha_composite(bg_hall()); d = ImageDraw.Draw(img)
    d.rectangle([300, 230, 1000, 560], fill=(40, 70, 55), outline=(120, 80, 50), width=14)
    d.text((650, 340), "IMTIHAAN", font=fnt("Anton-Regular.ttf", 80), fill=WHITE, anchor="mm")
    d.text((650, 450), "9:00 AM", font=fnt("Poppins-Black.ttf", 44), fill=YEL, anchor="mm")
    gt = word_t(v1, "gaya", v1["end"] - 0.6)
    happy = t > gt
    if t < vh["start"]:
        k = t - v1["start"]
        paste_c(img, paper_q3(False), W / 2, 1010, eob((k - 0.3) / 0.3) * 0.95, rot=-2)
        draw_char(img, "H", 170, 1250, t, "happy" if happy else "shock", 0.6, arms=(-20, 20))
        if happy:
            stamp(img, "AA GAYA!", W / 2, 680, t - gt, GRN, -6, 130); shake(img, t, gt, 18, 0.4)
    else:
        k = t - vh["start"]
        draw_char(img, "H", 540, 1000 + 25 * abs(math.sin(t * 6)), t, "happy", 0.95, arms=(-160, 160), laugh=True)
        paste_c(img, bubble([("FUTURE WALA HAMID…", INK), ("ZINDABAD!", GRN)], 46, tail="left"), 430, 690, eob(k / 0.3))
        for j in range(5): paste_c(img, emoji("✨", 70), 220 + j * 160, 620 + 50 * math.sin(t * 4 + j), eob((k - j * 0.08) / 0.2))

def sc_twist_fut(img, t, lt):
    v1, vl, b = L("twist_fut")
    img.alpha_composite(bg_street("day"))
    if t < vl["start"]:
        k = t - v1["start"]
        draw_char(img, "H", 300, 1010, t, "happy" if k < 1.2 else "shock", 0.92, arms=(-20, 110), hold=hold_fphone)
        bt = word_t(v1, "bilal", v1["end"] - 1.2)
        if t > bt - 0.1:
            paste_c(img, card_bilal(), 770, 760, eob((t - bt + 0.1) / 0.3), rot=-3)
            stamp(img, "BILAL?!", 760, 1260, t - bt + 0.1, (255, 130, 40), 6, 110)
        else:
            paste_c(img, pill("NAYA MESSAGE…", 50, WHITE, INK), 760, 520, eob(k / 0.3) * (1 + 0.05 * math.sin(t * 9)), rot=3)
    else:
        k = t - vl["start"]
        draw_char(img, "L", 780, 1010, t, "happy", 0.92, arms=(-150, 20), hold=hold_fphone, laugh=t < b["start"])
        draw_char(img, "H", 290, 1010, t, "shock" if t < b["start"] else "sad", 0.92, arms=(-20, 20))
        paste_c(img, pill("HAR SAAL AATA HAI! 😂" if False else "HAR SAAL AATA HAI!", 48, YEL), W / 2, 300, eob(k / 0.3), rot=-3)
        if k > 0.8: paste_c(img, emoji("😂", 110), 900, 560, eob((k - 0.8) / 0.25), rot=10 * math.sin(t * 6))
        if t > b["start"] - 0.05:
            stamp(img, "PRANK!", 300, 560, t - b["start"] + 0.05, RED, -8, 140); shake(img, t, b["start"], 20, 0.4)
            paste_c(img, emoji("😑", 110), 300, 760, eob((t - b["start"]) / 0.25))

def sc_truth_fut(img, t, lt):
    v1, fq = L("truth_fut")
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    k = t - v1["start"]
    draw_char(img, "H", 300, 1010, t, "n", 0.9, arms=(-20, 110), hold=hold_fphone)
    paste_c(img, meme_post(1), 780, 760, eob((k - 0.2) / 0.3) * 0.9, rot=5)
    mt = word_t(v1, "meme", v1["start"] + 2.5)
    if t > mt - 0.1:
        stamp(img, "SIRF AI MEME!", W / 2, 300, t - mt + 0.1, RED, -5, 110)
        paste_c(img, pill("KUCH NAHI HONE WALA", 46, GRN, WHITE), W / 2, 470, eob((t - mt - 0.6) / 0.3), rot=2)

# ======================= EPISODE 4: Smog Ghayab (ek din bilkul saaf hawa; Lahore AQI 500+ in November 2026)
def smog(img, a, t=0.0):
    if a <= 0.01: return
    lay = Image.new("RGBA", (W, H), (150, 140, 120, int(200 * min(a, 1)))); d = ImageDraw.Draw(lay)
    rs = np.random.default_rng(7)
    for j in range(14):
        x, y, r = rs.uniform(-100, W + 100) + 40 * math.sin(t * 0.7 + j), rs.uniform(100, 1400), rs.uniform(160, 320)
        d.ellipse([x - r, y - r * 0.6, x + r, y + r * 0.6], fill=(185, 175, 150, int(110 * min(a, 1))))
    img.alpha_composite(lay.filter(ImageFilter.GaussianBlur(40)))
@lru_cache(None)
def minar_img():
    im = Image.new("RGBA", (260, 900), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c, sh = (236, 232, 222), (200, 196, 186)
    d.polygon([(70, 890), (190, 890), (160, 240), (100, 240)], fill=c, outline=INK, width=6)
    for y in (700, 520, 330):
        d.rounded_rectangle([60, y - 18, 200, y + 14], radius=8, fill=sh, outline=INK, width=5)
    d.rectangle([108, 150, 152, 240], fill=c, outline=INK, width=5)
    d.ellipse([86, 70, 174, 170], fill=c, outline=INK, width=6); d.line([(130, 20), (130, 72)], fill=INK, width=6)
    d.rounded_rectangle([20, 870, 240, 900], radius=8, fill=sh, outline=INK, width=5)
    return im
@lru_cache(None)
def aqi_card(v):
    col = GRN if v < 100 else ((230, 160, 40) if v < 200 else ((200, 60, 60) if v < 300 else (120, 30, 70)))
    im = Image.new("RGBA", (520, 400), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 519, 399], radius=40, fill=(250, 248, 240), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 519, 110], radius=40, fill=INK); d.rectangle([0, 70, 519, 110], fill=INK)
    d.text((260, 58), "LAHORE • AQI", font=fnt("Anton-Regular.ttf", 58), fill=WHITE, anchor="mm")
    d.text((260, 240), str(v), font=fnt("Anton-Regular.ttf", 170), fill=col, anchor="mm")
    d.text((260, 360), "HAZARDOUS" if v >= 300 else ("GOOD" if v < 100 else "UNHEALTHY"), font=fnt("Poppins-Black.ttf", 36), fill=col, anchor="mm")
    return im
@lru_cache(None)
def air_bottle():
    im = Image.new("RGBA", (200, 380), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([70, 0, 130, 50], radius=10, fill=(60, 120, 255), outline=INK, width=5)
    d.rounded_rectangle([20, 46, 180, 370], radius=40, fill=(210, 235, 255), outline=INK, width=7)
    d.rounded_rectangle([20, 150, 180, 270], radius=6, fill=YEL, outline=INK, width=5)
    d.text((100, 185), "TAAZA", font=fnt("Anton-Regular.ttf", 40), fill=INK, anchor="mm")
    d.text((100, 235), "HAWA", font=fnt("Anton-Regular.ttf", 40), fill=RED, anchor="mm")
    return im
def hold_air(img, x, y, sc): paste_c(img, air_bottle(), x + 150 * sc, y + 150 * sc, sc * 0.75, rot=-10)

def sc_hook_smog(img, t, lt):
    (v0,) = L("hook_smog")
    img.alpha_composite(bg_street("day"))
    gt = word_t(v0, "ghayab", v0["end"] - 0.8)
    paste_c(img, minar_img(), 900, 700, 0.7)
    smog(img, 0.95 * (1 - eo((t - gt + 0.4) / 0.7)), t)
    draw_char(img, "H", 330, 1010, t, "shock" if t > gt - 0.3 else "n", 0.95, arms=(-150, 150) if t > gt else (-20, 20))
    if t < gt: paste_c(img, emoji("😷", 120), 740, 1000, eob((t - 0.1) / 0.25))
    if t > gt - 0.1:
        stamp(img, "GHAYAB!", 720, 1180, t - gt + 0.1, GRN, -8, 140)
        for j in range(6): paste_c(img, emoji("✨", 70), 160 + j * 160, 480 + 40 * math.sin(t * 5 + j), eob((t - gt - j * 0.05) / 0.2))

def sc_fact_smog(img, t, lt):
    (v1,) = L("fact_smog"); k = t - v1["start"]
    img.alpha_composite(bg_street("day")); smog(img, 1.0, t)
    v = int(535 * eio(min(1, k / 2.2)))
    paste_c(img, aqi_card(min(535, max(20, v // 5 * 5))), W / 2, 610, eob(k / 0.3), rot=-3)
    draw_char(img, "H", 300, 1060, t, "sad", 0.85, arms=(-20, 20))
    paste_c(img, emoji("😷", 120), 720, 1060, eob((k - 0.3) / 0.3))
    if k > 1.0: paste_c(img, text_img("KHAANS… KHAANS…", "Poppins-Black.ttf", 44, WHITE, 6, INK), 700, 900, eob((k - 1.0) / 0.3), rot=4)
    dt_ = word_t(v1, "duniya", v1["end"] - 1.6)
    if t > dt_ - 0.1: stamp(img, "DUNIYA MEIN #1", W / 2, 260, t - dt_ + 0.1, RED, -4, 100)

def sc_roof_smog(img, t, lt):
    (vh,) = L("roof_smog"); k = t - vh["start"]
    img.alpha_composite(bg_street("day")); smog(img, 0.5 * (1 - eo(k / 0.8)), t)
    paste_c(img, minar_img(), 840, 650, 0.85 * eob((k - 0.1) / 0.4))
    draw_char(img, "H", 300, 1010, t, "happy", 0.95, arms=(-20, -120))
    mt = word_t(vh, "minar", vh["start"] + 1.4)
    if t > mt - 0.1:
        paste_c(img, pill("SAAF NAZAR AA RAHA HAI!", 48, GRN, WHITE), W / 2, 250, eob((t - mt + 0.1) / 0.3), rot=-3)
        paste_c(img, emoji("😍", 100), 560, 600, eob((t - mt) / 0.3))

def sc_street_smog(img, t, lt):
    v1, vl, b = L("street_smog")
    img.alpha_composite(bg_street("day"))
    if t < vl["start"]:
        k = t - v1["start"]
        draw_char(img, "K", 280, 1010, t, "happy", 0.85, arms=(-150, 150)); draw_char(img, "Z", 790, 1060, t, "happy", 0.72, arms=(-150, 150))
        for j, x in enumerate((200, 380, 700, 880)):
            q = max(0, k - 0.4 - j * 0.15)
            if q > 0: paste_c(img, emoji("😷", 80), x, 700 - q * 260, 1.0, rot=q * 160)
        paste_c(img, pill("LAMBI SAANS…", 50, WHITE, INK), W / 2, 280, eob((k - 1.2) / 0.3), rot=-2)
        kt = word_t(v1, "ghayab", v1["end"] - 0.6)
        if t > kt - 0.1: stamp(img, "KHAANSI: 0", W / 2, 430, t - kt + 0.1, GRN, -5, 110)
    else:
        k = t - vl["start"]
        draw_char(img, "L", 760, 1010, t, "happy", 0.92, arms=(-150, 20), hold=None, laugh=t < b["start"])
        for j in range(3): paste_c(img, air_bottle(), 620 + j * 150, 1300, 0.55, rot=(-6, 3, 8)[j])
        draw_char(img, "H", 290, 1010, t, "shock" if t < b["start"] else "sad", 0.92, arms=(-20, 20))
        paste_c(img, air_bottle(), 760, 560, eob(k / 0.3) * 0.8, rot=8 * math.sin(t * 4))
        rt = word_t(vl, "100", vl["end"] - 1.0)
        if t > rt - 0.1: paste_c(img, pill("Rs 100 KI EK!", 52, YEL), 760, 300, eob((t - rt + 0.1) / 0.3) * (1 + 0.05 * math.sin(t * 9)), rot=4)
        if t > b["start"] - 0.05:
            stamp(img, "BILAL!!", 300, 560, t - b["start"] + 0.05, RED, -8, 130); shake(img, t, b["start"], 20, 0.4)
            paste_c(img, emoji("🤦", 110), 540, 700, eob((t - b["start"]) / 0.25))

def sc_night_smog(img, t, lt):
    v1, vh, b = L("night_smog")
    img.alpha_composite(bg_street("night"))
    n = int(40 + 160 * eio((t - v1["start"] - 1.0) / 2.5))
    sky_stars(img, t, n, seed=11, y1=1000)
    if t < vh["start"]:
        k = t - v1["start"]
        draw_char(img, "H", W / 2, 1010, t, "n", 0.9, arms=(-20, 20))
        paste_c(img, glow_text("UPAR DEKHO…", "Anton-Regular.ttf", 110, WHITE, (150, 90, 255)), W / 2, 280, eob((k - 1.4) / 0.3), rot=-3)
    else:
        k = t - vh["start"]
        draw_char(img, "H", W / 2, 1010, t, "happy", 0.92, arms=(-150, 150), laugh=t > b["start"])
        paste_c(img, bubble([("ITNE SAARE", INK), ("TAARE?!", (150, 90, 255))], 50, tail="left"), 380, 460, eob(k / 0.3))
        if t > b["start"] - 0.05:
            q = eo((t - b["start"]) / 0.6)
            for j in range(8): paste_c(img, emoji("✨", 60), 600 + (j % 4) * 120, 360 + (j // 4) * 200 + 60 * math.sin(j * 1.3) * q, eob((t - b["start"] - j * 0.03) / 0.2))
            paste_c(img, pill("YEH LAHORE HAI?!", 52, YEL), W / 2, 230, eob((t - b["start"]) / 0.25), rot=-3)

def sc_twist_smog(img, t, lt):
    v1, v2 = L("twist_smog")
    img.alpha_composite(bg_street("day"))
    wt = word_t(v1, "wapis", v1["end"] - 0.6)
    smog(img, eo((t - wt + 0.5) / 0.6) if t < v2["start"] else 1.0, t)
    if t < v2["start"]:
        draw_char(img, "H", 330, 1010, t, "happy" if t < wt else "shock", 0.95, arms=(-20, 20) if t < wt else (-150, 150))
        if t < wt: paste_c(img, pill("AGLI SUBAH…", 50, WHITE, INK), W / 2, 300, eob((t - v1["start"]) / 0.3), rot=-2)
        else:
            stamp(img, "SMOG WAPIS!", W / 2, 300, t - wt + 0.1, RED, -5, 120); shake(img, t, wt, 24, 0.5)
            paste_c(img, emoji("😩", 110), 760, 760, eob((t - wt) / 0.25))
    else:
        k = t - v2["start"]
        draw_char(img, "H", 300, 1010, t, "det", 0.92, arms=(-20, -110))
        for j, (e, txt) in enumerate((("🚗", "GAARI KA DHUAAN"), ("🔥", "FASAL KI AAG"), ("🏭", "FACTORY"))):
            y = 470 + j * 190; q = eob((k - 0.8 - j * 0.35) / 0.25)
            paste_c(img, emoji(e, 90), 600, y, q); paste_c(img, pill(txt, 42, WHITE, INK), 830, y, q, rot=(-3, 2, -2)[j])
        paste_c(img, glow_text("JAADU NAHI!", "Anton-Regular.ttf", 110, YEL, (230, 60, 70)), W / 2, 260, eob(k / 0.3), rot=-3)

def sc_end_smog(img, t, lt):
    img.alpha_composite(bg_street("day")); smog(img, 0.4, t)
    paste_c(img, minar_img(), 860, 700, 0.7)
    draw_char(img, "H", 330, 1010, t, "det", 0.92, arms=(-20, 20))

# ======================= EPISODE 5: Reels Band (1 hafta bina reels; 5 Nov 2026 viral "ban" notification - PTA: fake)
def reel_phone(state, t=0.0, k=0.0):
    """Big phone. state: feed (a reel playing) | band (error) | load (spinner) | back (notification 'REELS WAPIS!')"""
    ph = Image.new("RGBA", (440, 760), (0, 0, 0, 0)); d = ImageDraw.Draw(ph)
    d.rounded_rectangle([0, 0, 439, 759], radius=52, fill=(25, 25, 30), outline=INK, width=7)
    f = lambda n: fnt("Poppins-Black.ttf", n)
    if state == "feed":
        d.rounded_rectangle([18, 18, 421, 741], radius=38, fill=(60, 40, 110))
        off = (t * 300) % 360
        for j in range(3):
            y = 60 + j * 360 - off
            d.rounded_rectangle([40, y, 400, y + 330], radius=26, fill=[(230, 90, 120), (60, 150, 230), (250, 180, 50)][j % 3], outline=INK, width=5)
            d.ellipse([170, y + 120, 270, y + 220], fill=(255, 255, 255)); d.polygon([(205, y + 145), (205, y + 195), (245, y + 170)], fill=INK)
        d.text((380, 600), "♥", font=f(60), fill=WHITE, anchor="mm")
    elif state == "band":
        d.rounded_rectangle([18, 18, 421, 741], radius=38, fill=(20, 20, 28))
        d.ellipse([120, 170, 320, 370], outline=RED, width=18); d.line([(150, 200), (290, 340)], fill=RED, width=18)
        d.text((220, 450), "REELS", font=fnt("Anton-Regular.ttf", 90), fill=WHITE, anchor="mm")
        d.text((220, 560), "BAND", font=fnt("Anton-Regular.ttf", 90), fill=RED, anchor="mm")
        d.text((220, 650), "7 DIN KE LIYE", font=f(30), fill=(200, 200, 210), anchor="mm")
    elif state == "load":
        d.rounded_rectangle([18, 18, 421, 741], radius=38, fill=(20, 20, 28))
        for j in range(8):
            a = j / 8 * 2 * math.pi + t * 5; c = int(80 + 170 * (j / 8))
            d.ellipse([220 + math.cos(a) * 70 - 14, 330 + math.sin(a) * 70 - 14, 220 + math.cos(a) * 70 + 14, 330 + math.sin(a) * 70 + 14], fill=(c, c, c))
        d.text((220, 500), "KUCH NAHI", font=fnt("Anton-Regular.ttf", 70), fill=WHITE, anchor="mm")
        d.text((220, 580), "0 REELS", font=f(40), fill=RED, anchor="mm")
    elif state == "back":
        d.rounded_rectangle([18, 18, 421, 741], radius=38, fill=(30, 60, 110))
        d.text((220, 120), "7:00", font=fnt("Anton-Regular.ttf", 120), fill=WHITE, anchor="mm")
        d.rounded_rectangle([40, 260, 400, 420], radius=26, fill=(245, 245, 250), outline=INK, width=5)
        d.text((220, 310), "🔔" if False else "NOTIFICATION", font=f(30), fill=(120, 120, 130), anchor="mm")
        d.text((220, 370), "REELS WAPIS!", font=fnt("Anton-Regular.ttf", 64), fill=RED, anchor="mm")
    return ph
def hold_rphone(img, x, y, sc): paste_c(img, phone_img(True), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)
@lru_cache(None)
def fake_notice():
    im = Image.new("RGBA", (620, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 619, 519], radius=20, fill=(252, 250, 240), outline=INK, width=7)
    d.rectangle([0, 0, 619, 110], fill=(60, 90, 70), outline=INK, width=7)
    d.text((310, 56), "NOTIFICATION", font=fnt("Anton-Regular.ttf", 64), fill=WHITE, anchor="mm")
    for j in range(5): d.rounded_rectangle([50, 160 + j * 52, 570 - (j % 2) * 120, 184 + j * 52], radius=8, fill=(190, 190, 195))
    d.text((310, 455), "REELS APP BAN!", font=fnt("Anton-Regular.ttf", 64), fill=INK, anchor="mm")
    return im

def sc_hook_reel(img, t, lt):
    (v0,) = L("hook_reel")
    img.alpha_composite(bg_room("night")); bulb_glow(img, 40)
    bt = word_t(v0, "band", v0["end"] - 0.6)
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([520, 420, 1060, 1180], fill=(120, 90, 255, 70) if t < bt else (230, 60, 70, int(60 + 40 * math.sin(t * 9))))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    draw_char(img, "H", 290, 1010, t, "shock" if t > bt - 0.2 else "happy", 0.92, arms=(-20, 110), hold=hold_rphone)
    paste_c(img, reel_phone("band" if t > bt - 0.1 else "feed", t), 780, 800, 0.95 * eob((t + 0.2) / 0.3), rot=4)
    if t > bt - 0.1:
        stamp(img, "BAND!", 780, 1300, t - bt + 0.1, RED, -8, 130); shake(img, t, bt, 20, 0.4)
        for j in range(6):
            a = j / 6 * 2 * math.pi + t
            paste_c(img, emoji("📵", 70), 780 + math.cos(a) * 330, 800 + math.sin(a) * 420, eob((t - bt - j * 0.05) / 0.2))

def sc_scroll_reel(img, t, lt):
    (vh,) = L("scroll_reel"); k = t - vh["start"]
    img.alpha_composite(bg_room("night")); bulb_glow(img, 45)
    draw_char(img, "H", 280, 1010, t, "shock", 0.92, arms=(-20, 110), hold=hold_rphone)
    paste_c(img, reel_phone("load", t), 770, 760, 0.95 * eob(k / 0.3), rot=3)
    sw = (t * 2.2) % 1
    paste_c(img, emoji("👆", 120), 975, 1130 - 380 * eo(sw), 1.0, alpha=1.0 if sw < 0.8 else (1 - sw) * 5)
    paste_c(img, pill("SCROLL… SCROLL…", 50, YEL), 770, 300, eob((k - 0.4) / 0.3) * (1 + 0.04 * math.sin(t * 9)), rot=-3)
    nt = word_t(vh, "kuch", vh["end"] - 1.0)
    if t > nt - 0.1: paste_c(img, emoji("😩", 110), 300, 560, eob((t - nt + 0.1) / 0.25))

def sc_street_reel(img, t, lt):
    v1, vl, b = L("street_reel")
    img.alpha_composite(bg_street("day"))
    if t < vl["start"]:
        k = t - v1["start"]
        draw_char(img, "K", 270, 1030, t, "shock" if k < 1.6 else "happy", 0.85, arms=(-20, 20) if k < 1.6 else (-20, -140))
        draw_char(img, "Z", 800, 1080, t, "shock" if k < 1.6 else "happy", 0.72, arms=(-20, 20) if k < 1.6 else (140, 20))
        if k > 0.2:
            for j in range(3): paste_c(img, emoji("👀", 70), 440 + j * 90, 640 + 20 * math.sin(t * 6 + j), eob((k - 0.3 - j * 0.1) / 0.2))
        pt = word_t(v1, "pehli", v1["end"] - 1.2)
        if t > pt - 0.1:
            paste_c(img, pill("ASSALAM-O-ALAIKUM!", 50, GRN, WHITE), W / 2, 300, eob((t - pt + 0.1) / 0.3), rot=-3)
            paste_c(img, emoji("👋", 100), 540, 480, eob((t - pt) / 0.25), rot=15 * math.sin(t * 10))
    else:
        k = t - vl["start"]; fall = t > b["start"] - 0.05
        draw_char(img, "H", 260, 1010, t, "happy" if fall else "n", 0.88, arms=(-20, 20), laugh=fall)
        bx = 770; by = 1010 + (180 * eo((t - b["start"]) / 0.25) if fall else -30 * abs(math.sin(t * 7)))
        draw_char(img, "L", bx, by, t, "shock" if fall else "happy", 0.9, arms=(-150, 150) if not fall else (-60, 60))
        paste_c(img, pill("LIVE", 52, RED, WHITE), 800, 300, eob(k / 0.3) * (1 + 0.05 * math.sin(t * 9)), rot=3); paste_c(img, emoji("🔴", 56), 690, 300, eob(k / 0.3) * (0.7 + 0.3 * abs(math.sin(t * 5))))
        if not fall and k > 1.0:
            for j in range(3): paste_c(img, emoji("🕺" if j == 1 else "🎵", 80), 600 + j * 150, 560 + 30 * math.sin(t * 6 + j), eob((k - 1.0 - j * 0.1) / 0.2))
        if fall:
            q = t - b["start"] + 0.05
            stamp(img, "0 VIEWS!", 760, 560, q, RED, -8, 120); shake(img, t, b["start"], 22, 0.45)
            paste_c(img, emoji("💥", 120), 830, 1220, eob(q / 0.2)); paste_c(img, emoji("😂", 100), 260, 600, eob((q - 0.1) / 0.25))

def sc_home_reel(img, t, lt):
    v1, vh = L("home_reel")
    if t < vh["start"]:
        k = t - v1["start"]
        img.alpha_composite(bg_room("eve")); charpai(img)
        draw_char(img, "A", 230, 1000, t, "happy", 0.8, arms=(-20, -100))
        draw_char(img, "B", 560, 1000, t, "happy", 0.8, arms=(-20, 140))
        draw_char(img, "H", 870, 1060, t, "happy", 0.75, arms=(-20, 20), laugh=k > 3.5)
        at = word_t(v1, "ammi", v1["start"] + 0.8)
        if t > at - 0.1: paste_c(img, pill("AMMI KI BAAT: POORI SUNI ✓" if False else "AMMI KI BAAT: POORI SUNI!", 42, (230, 90, 140), WHITE), W / 2, 300, eob((t - at + 0.1) / 0.3), rot=-2)
        qt = word_t(v1, "abbu", v1["end"] - 2.0)
        if t > qt - 0.1:
            paste_c(img, bubble([("1985 MEIN…", INK), ("MAIN BHI HERO THA!", (150, 120, 90))], 40, tail="left"), 620, 560, eob((t - qt + 0.1) / 0.3))
    else:
        k = t - vh["start"]
        img.alpha_composite(bg_room("night")); bulb_glow(img, 20)
        clock(img, 300, 330, 11.0)
        d = ImageDraw.Draw(img); d.rectangle([140, 1180, 940, 1220], fill=(120, 80, 50), outline=INK, width=5)
        draw_char(img, "H", 540, 1040, t, "sleep", 0.9, arms=(-30, 30))
        zzz(img, 680, 780, t)
        paste_c(img, pill("RAAT 11 BAJE", 50, YEL), 760, 300, eob(k / 0.3), rot=3)
        pt = word_t(vh, "pehli", vh["end"] - 1.0)
        if t > pt - 0.1: stamp(img, "PEHLI BAAR!", W / 2, 1340, t - pt + 0.1, GRN, -5, 110)

def sc_twist_reel(img, t, lt):
    v1, b = L("twist_reel")
    img.alpha_composite(bg_room("day"))
    rt = word_t(v1, "rakh", v1["end"] - 0.6)
    if t < rt - 0.1:
        k = t - v1["start"]
        draw_char(img, "H", 290, 1010, t, "shock" if k > 0.5 else "n", 0.92, arms=(-20, 110), hold=hold_rphone)
        paste_c(img, reel_phone("back", t), 780, 780, 0.9 * eob(k / 0.3), rot=4 + 2 * math.sin(t * 3))
        tw = word_t(v1, "twist", v1["start"] + 2.6)
        if t > tw - 0.1: paste_c(img, glow_text("PAR…", "Anton-Regular.ttf", 130, YEL, (230, 60, 70)), W / 2, 300, eob((t - tw + 0.1) / 0.25), rot=-3)
    else:
        q = t - rt + 0.1
        d = ImageDraw.Draw(img); d.rectangle([600, 1200, 1000, 1240], fill=(120, 80, 50), outline=INK, width=5)
        paste_c(img, phone_img(False), 800, 1170, 0.9 * eob(q / 0.25), rot=90)
        bk = t > b["start"] - 0.05
        draw_char(img, "H", 330, 1010, t, "happy", 0.92, arms=(-20, 110) if bk else (-20, 20), hold=hold_book if bk else None)
        stamp(img, "PHONE RAKH DIYA!", W / 2, 300, q, GRN, -5, 100)
        if q > 0.1: shake(img, t, rt, 18, 0.35)
        if bk:
            for j in range(5): paste_c(img, emoji("✨", 70), 200 + j * 170, 620 + 50 * math.sin(t * 4 + j), eob((t - b["start"] - j * 0.06) / 0.2))

def sc_truth_reel(img, t, lt):
    (v1,) = L("truth_reel"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, fake_notice(), 600, 760, 0.95 * eob(k / 0.3), rot=-3)
    draw_char(img, "H", 200, 1150, t, "n", 0.75, arms=(-20, 110), hold=hold_rphone)
    jt = word_t(v1, "jhooti", v1["start"] + 2.2)
    if t > jt - 0.1:
        stamp(img, "FAKE!", 640, 760, t - jt + 0.1, RED, -14, 170)
        pt = word_t(v1, "pta", v1["end"] - 1.0)
        if t > pt - 0.1: paste_c(img, pill("PTA: JHOOTI KHABAR (5 NOV)", 44, GRN, WHITE), W / 2, 300, eob((t - pt + 0.1) / 0.3), rot=2)

def sc_end_reel(img, t, lt):
    img.alpha_composite(bg_street("day"))
    draw_char(img, "H", 330, 1010, t, "happy", 0.92, arms=(-20, 110), hold=hold_book)


# ======================= EPISODE 6: Gas 24 Ghante (sardi mein ek din bina load-shedding ke gas; Nov 2026: Punjab/KP gas sirf khaane ke waqt)
def soft_steam(img, x, y, t, n=3, sc=1.0):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); steam(lay, x, y, t, n, sc); img.alpha_composite(lay)
def flame(img, x, y, t, sc=1.0, a=1.0):
    if a <= 0.02: return
    d = ImageDraw.Draw(img)
    for j in range(5):
        fx = x + (j - 2) * 26 * sc; h = (46 + 14 * math.sin(t * 17 + j * 1.7)) * sc * a
        d.polygon([(fx - 13 * sc, y), (fx + 13 * sc, y), (fx, y - h)], fill=(60, 120, 255))
        d.polygon([(fx - 6 * sc, y), (fx + 6 * sc, y), (fx, y - h * 0.55)], fill=(170, 220, 255))
def gas_stove(img, x, y, t, on=1.0, burners=2):
    d = ImageDraw.Draw(img); w = 190 * burners
    d.rounded_rectangle([x - w, y, x + w, y + 90], radius=14, fill=(200, 200, 210), outline=INK, width=7)
    for k in range(3): d.ellipse([x - w + 40 + k * 60, y + 50, x - w + 76 + k * 60, y + 82], fill=INK)
    for b in range(burners):
        bx = x - w + 190 + b * 380
        d.ellipse([bx - 90, y - 16, bx + 90, y + 16], fill=(60, 60, 70), outline=INK, width=6)
        flame(img, bx, y - 6, t + b, 1.2, on)
@lru_cache(None)
def geyser_img(hot=True):
    im = Image.new("RGBA", (260, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([20, 10, 240, 430], radius=60, fill=(245, 245, 240), outline=INK, width=8)
    d.ellipse([80, 110, 180, 210], fill=WHITE, outline=INK, width=6)
    d.line([(130, 160), (165 if hot else 95, 130)], fill=RED if hot else INK, width=8)
    d.text((130, 280), "HOT" if hot else "COLD", font=fnt("Anton-Regular.ttf", 60), fill=RED if hot else (60, 120, 255), anchor="mm")
    d.rectangle([70, 430, 90, 510], fill=(150, 150, 160), outline=INK, width=4); d.rectangle([170, 430, 190, 510], fill=(150, 150, 160), outline=INK, width=4)
    return im
@lru_cache(None)
def bucket_img():
    im = Image.new("RGBA", (220, 220), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.arc([30, 0, 190, 110], 180, 360, fill=INK, width=8)
    d.polygon([(20, 60), (200, 60), (175, 210), (45, 210)], fill=(60, 140, 230), outline=INK)
    d.ellipse([20, 40, 200, 80], fill=(150, 210, 255), outline=INK, width=6)
    return im
def hold_bucket(img, x, y, sc): paste_c(img, bucket_img(), x + 160 * sc, y + 230 * sc, sc * 0.6)
@lru_cache(None)
def gas_bill():
    im = Image.new("RGBA", (520, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 519, 639], radius=18, fill=(252, 250, 240), outline=INK, width=8)
    d.rectangle([0, 0, 519, 120], fill=(40, 110, 70), outline=INK, width=8)
    d.text((260, 62), "GAS BILL", font=fnt("Anton-Regular.ttf", 76), fill=WHITE, anchor="mm")
    for j in range(4): d.rounded_rectangle([40, 160 + j * 50, 470 - (j % 2) * 140, 184 + j * 50], radius=8, fill=(200, 200, 205))
    d.text((260, 420), "TOTAL", font=fnt("Poppins-Black.ttf", 44), fill=INK, anchor="mm")
    d.text((260, 530), "Rs 48,500", font=fnt("Anton-Regular.ttf", 110), fill=RED, anchor="mm")
    return im
def hold_bill(img, x, y, sc): paste_c(img, gas_bill(), x + 170 * sc, y + 120 * sc, sc * 0.45, rot=-8)
@lru_cache(None)
def timing_card():
    im = Image.new("RGBA", (760, 560), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 759, 559], radius=36, fill=(250, 248, 240), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 759, 130], radius=36, fill=INK); d.rectangle([0, 90, 759, 130], fill=INK)
    d.text((380, 66), "SARDI 2026 • PUNJAB", font=fnt("Anton-Regular.ttf", 64), fill=WHITE, anchor="mm")
    for j, (e, txt) in enumerate((("🍳", "NAASHTA"), ("🍛", "DOPAHAR"), ("🍲", "RAAT KA KHAANA"))):
        y = 210 + j * 110
        im.alpha_composite(emoji(e, 70), (70, y - 35)); d.text((170, y), txt, font=fnt("Poppins-Black.ttf", 50), fill=INK, anchor="lm")
    d.text((380, 520), "BAAQI WAQT: GAS NAHI", font=fnt("Poppins-Black.ttf", 40), fill=RED, anchor="mm")
    return im
def heater_glow(img, x, y, t, a=1.0):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); ImageDraw.Draw(g).ellipse([x - 300, y - 300, x + 300, y + 300], fill=(255, 140, 40, int((70 + 15 * math.sin(t * 5)) * a)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - 110, y - 120, x + 110, y + 120], radius=16, fill=(90, 90, 100), outline=INK, width=7)
    for k in range(4): d.rounded_rectangle([x - 80, y - 90 + k * 50, x + 80, y - 60 + k * 50], radius=10, fill=mixc((255, 120, 40), (255, 210, 80), 0.5 + 0.5 * math.sin(t * 6 + k)))

def sc_hook_gas(img, t, lt):
    (v0,) = L("hook_gas")
    img.alpha_composite(bg_room("day"))
    gt = word_t(v0, "24", v0["end"] - 0.9)
    on = eob((t - gt + 0.2) / 0.3) if t > gt - 0.2 else 0.0
    if on > 0: heater_glow(img, 540, 760, t, on * 0.6)
    gas_stove(img, 700, 1250, t, on, 2)
    draw_char(img, "H", 300, 1000, t, "shock" if t > gt - 0.2 else "sad", 0.92, arms=(-150, 150) if t > gt else (-60, 60))
    if t < gt - 0.2:
        paste_c(img, emoji("🥶", 120), 700, 760, eob((t - 0.1) / 0.25), rot=10 * math.sin(t * 20))
        paste_c(img, pill("BRRR…", 56, WHITE, (60, 120, 255)), 700, 560, eob((t - 0.3) / 0.25), rot=-4)
    else:
        stamp(img, "24 GHANTE!", 700, 640, t - gt + 0.2, RED, -8, 120); shake(img, t, gt, 20, 0.4)
        for j in range(6):
            a = j / 6 * 2 * math.pi + t
            paste_c(img, emoji("🔥", 70), 700 + math.cos(a) * 330, 700 + math.sin(a) * 300, eob((t - gt - j * 0.05) / 0.2))

def sc_bath_gas(img, t, lt):
    (vh,) = L("bath_gas"); k = t - vh["start"]
    img.alpha_composite(bg_room("day"))
    paste_c(img, geyser_img(True), 820, 560, 0.95 * eob(k / 0.3))
    for j in range(3): soft_steam(img, 180 + j * 150, 900, t + j * 0.4, 3, 1.3)
    draw_char(img, "H", 330, 1010, t, "happy", 0.92, arms=(-150, -110), laugh=k > 3.4)
    paste_c(img, emoji("🧼", 90), 150, 720, eob((k - 0.5) / 0.25), rot=15 * math.sin(t * 6))
    gt = word_t(vh, "garam", vh["end"] - 1.2)
    if t > gt - 0.1:
        stamp(img, "GARAM PAANI!", W / 2, 300, t - gt + 0.1, (230, 90, 40), -5, 110)
        paste_c(img, emoji("😌", 110), 600, 560, eob((t - gt) / 0.25))
    else: paste_c(img, pill("GEYSER: ON", 50, GRN, WHITE), 820, 240, eob((k - 0.2) / 0.3), rot=3)

def sc_kitchen_gas(img, t, lt):
    va, b = L("kitchen_gas")
    img.alpha_composite(bg_room("eve"))
    gas_stove(img, W / 2, 1260, t, 1.0, 2)
    if t < b["start"]:
        k = t - va["start"]
        draw_char(img, "A", 330, 1000, t, "happy", 0.9, arms=(-20, -130))
        draw_char(img, "H", 820, 1050, t, "happy", 0.78, arms=(-20, 20))
        for j, (w_, e) in enumerate((("parathe", "🫓"), ("halwa", "🍮"), ("nihari", "🍲"))):
            wt = word_t(va, w_, va["start"] + 0.6 * j)
            if t > wt - 0.1: paste_c(img, emoji(e, 120), 260 + j * 280, 380 + 20 * math.sin(t * 5 + j), eob((t - wt + 0.1) / 0.25))
        st = word_t(va, "sab", va["end"] - 1.0)
        if t > st - 0.1: paste_c(img, pill("AAJ SAB KUCH!", 54, YEL), W / 2, 580, eob((t - st + 0.1) / 0.3), rot=-3)
    else:
        q = t - b["start"]
        draw_char(img, "A", 260, 1000, t, "happy", 0.85, arms=(-20, -130), laugh=True)
        draw_char(img, "H", 760, 1000, t, "shock", 0.92, arms=(-120, 120))
        for j in range(5): paste_c(img, emoji(("🫓", "🍮", "🍲", "🫓", "🍛")[j], 90), 760 + (j % 2) * 30 - 15, 820 - j * 75, eob((q - j * 0.05) / 0.15))
        stamp(img, "PET FULL!", W / 2, 300, q, RED, -6, 120); shake(img, t, b["start"], 18, 0.35)

def gas_cart(img, t):
    d = ImageDraw.Draw(img)
    d.ellipse([600, 1010, 920, 1110], fill=(80, 80, 90), outline=INK, width=7)
    d.rectangle([520, 1080, 1000, 1190], fill=(170, 110, 60), outline=INK, width=7)
    for wx in (600, 920): d.ellipse([wx - 40, 1160, wx + 40, 1240], fill=INK)
    soft_steam(img, 680, 1010, t, 3, 1.0)
    paste_c(img, pill("GARAM PAANI • Rs 10 BALTI", 38, YEL), 760, 1135, 1.0, rot=-2)
def sc_street_gas(img, t, lt):
    vl, b = L("street_gas")
    img.alpha_composite(bg_street("day"))
    if t < b["start"]:
        k = t - vl["start"]
        draw_char(img, "L", 890, 760, t, "happy", 0.85, arms=(-150, 20))
        gas_cart(img, t)
        draw_char(img, "H", 230, 1010, t, "shock", 0.85, arms=(-20, 20))
        rt = word_t(vl, "10", vl["end"] - 1.0)
        if t > rt - 0.1: stamp(img, "Rs 10!", 760, 300, t - rt + 0.1, GRN, -6, 120)
    else:
        q = t - b["start"]
        draw_char(img, "L", 890, 760, t, "shock", 0.85, arms=(-150, 150))
        gas_cart(img, t)
        for j, (who, x) in enumerate((("K", 90), ("Z", 250), ("K", 410))):
            draw_char(img, who, x - 120 * (1 - eo(q / 0.4)), 1080, t, "happy", 0.6, arms=(-20, 110), hold=hold_bucket)
        stamp(img, "LAMBI LINE!", W / 2, 300, q, RED, -6, 110); shake(img, t, b["start"], 18, 0.35)
        paste_c(img, emoji("😂", 100), 300, 600, eob((q - 0.1) / 0.25))

def sc_night_gas(img, t, lt):
    (v1,) = L("night_gas"); k = t - v1["start"]
    img.alpha_composite(bg_room("night"))
    heater_glow(img, 860, 980, t, 1.0)
    d = ImageDraw.Draw(img); d.rectangle([80, 1150, 700, 1200], fill=(120, 80, 50), outline=INK, width=5)
    draw_char(img, "H", 390, 1030, t, "sleep", 0.88, arms=(-30, 30))
    d = ImageDraw.Draw(img); d.rounded_rectangle([170, 1080, 640, 1180], radius=30, fill=(200, 80, 90), outline=INK, width=6)
    zzz(img, 520, 780, t)
    paste_c(img, pill("SAB SUKOON SE…", 50, WHITE, INK), W / 2, 300, eob((k - 0.6) / 0.3), rot=-2)
    lt_ = word_t(v1, "lekin", v1["end"] - 1.8)
    if t > lt_ - 0.1:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * eo((t - lt_) / 0.4)))))
        paste_c(img, glow_text("LEKIN…", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), W / 2, 560, eob((t - lt_ + 0.1) / 0.25), rot=-3)

def sc_twist_gas(img, t, lt):
    v1, b = L("twist_gas")
    img.alpha_composite(bg_room("day"))
    bt = word_t(v1, "behosh", v1["end"] - 0.7)
    if t < bt - 0.1:
        k = t - v1["start"]
        draw_char(img, "B", 680, 1000, t, "shock" if k > 1.6 else "n", 0.92, arms=(-20, 110))
        draw_char(img, "H", 250, 1050, t, "n", 0.78, arms=(-20, 20))
        paste_c(img, gas_bill(), 680, 620, 0.75 * eob((k - 0.1) / 0.3), rot=-4 + 2 * math.sin(t * 3))
        if k > 1.6: paste_c(img, emoji("😱", 110), 940, 380, eob((k - 1.6) / 0.25))
    else:
        q = t - bt + 0.1
        lying(img, "B", 640, 1230, t, "sad", 0.7, arms=(-150, 150))
        draw_char(img, "H", 250, 1010, t, "shock", 0.88, arms=(-150, 150))
        paste_c(img, gas_bill(), 860, 900, 0.45, rot=24)
        stamp(img, "BEHOSH!", W / 2, 300, q, RED, -6, 130); shake(img, t, bt, 24, 0.5)
        for j in range(5): paste_c(img, emoji("💸", 70), 300 + j * 140, 520 + 40 * math.sin(t * 5 + j), eob((q - 0.1 - j * 0.05) / 0.2))
        if t > b["start"] - 0.05: paste_c(img, emoji("😵", 100), 760, 1040, eob((t - b["start"]) / 0.25))

def sc_truth_gas(img, t, lt):
    (v1,) = L("truth_gas"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, timing_card(), W / 2, 700, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1180, t, "n", 0.7, arms=(-20, 20))
    st = word_t(v1, "sirf", v1["start"] + 1.6)
    if t > st - 0.1: paste_c(img, pill("SIRF KHAANE KE WAQT", 48, RED, WHITE), W / 2, 300, eob((t - st + 0.1) / 0.3), rot=2)
    kt = word_t(v1, "kahani", v1["end"] - 0.6)
    if t > kt - 0.1: stamp(img, "SIRF KAHANI!", 680, 1150, t - kt + 0.1, GRN, -8, 100)

def sc_end_gas(img, t, lt):
    img.alpha_composite(bg_room("eve"))
    gas_stove(img, W / 2, 1260, t, 1.0, 2)
    draw_char(img, "H", 330, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)

# ======================= EPISODE 7: Duniya Khatam Kal (sirf 24 ghante baaqi; the viral "13 Nov 2026 doomsday" = von Foerster's 1960 population formula, not a prophecy)
@lru_cache(None)
def news_card():
    im = Image.new("RGBA", (620, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 619, 299], radius=26, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 619, 100], radius=26, fill=RED); d.rectangle([0, 60, 619, 100], fill=RED)
    d.text((310, 52), "BREAKING NEWS", font=fnt("Anton-Regular.ttf", 64), fill=WHITE, anchor="mm")
    d.text((310, 165), "KAL DUNIYA", font=fnt("Anton-Regular.ttf", 70), fill=INK, anchor="mm")
    d.text((310, 245), "KHATAM?!", font=fnt("Anton-Regular.ttf", 70), fill=RED, anchor="mm")
    return im
@lru_cache(None)
def paper1960():
    im = Image.new("RGBA", (760, 620), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 759, 619], radius=30, fill=(245, 235, 205), outline=INK, width=8)
    d.text((380, 80), "SCIENCE • 1960", font=fnt("Anton-Regular.ttf", 72), fill=(120, 80, 40), anchor="mm")
    d.text((380, 175), "ABAADI KA FORMULA", font=fnt("Poppins-Black.ttf", 50), fill=INK, anchor="mm")
    d.text((380, 290), "N = C / (T - t)", font=fnt("Poppins-Black.ttf", 62), fill=(40, 90, 170), anchor="mm")
    for j in range(3): d.rounded_rectangle([70, 370 + j * 46, 690 - (j % 2) * 160, 392 + j * 46], radius=8, fill=(215, 200, 165))
    d.text((380, 555), "13 NOV 2026 = SIRF HISAAB", font=fnt("Poppins-Black.ttf", 40), fill=RED, anchor="mm")
    return im
def countdown(img, t, txt, col=RED):
    paste_c(img, pill(txt, 46, WHITE, col), W / 2, 250, 1.0 + 0.04 * math.sin(t * 8))
def hold_news(img, x, y, sc): paste_c(img, phone_img(True), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)
def hold_cash(img, x, y, sc): paste_c(img, notes_img(5000, 240), x + 160 * sc, y + 120 * sc, sc * 0.8, rot=-8)

def sc_hook_end(img, t, lt):
    (v0,) = L("hook_end")
    img.alpha_composite(bg_room("night")); bulb_glow(img, 40)
    kt = word_t(v0, "duniya", v0["end"] - 1.0)
    red = eo((t - kt) / 0.4) if t > kt else 0.0
    globe(img, 540, 560, 220, t, dark=0.2)
    if red > 0:
        img.alpha_composite(Image.new("RGBA", (W, H), (200, 30, 40, int(70 * red))))
        d = ImageDraw.Draw(img)
        for a, l_ in ((0.3, 200), (1.9, 170), (3.6, 190), (5.0, 150)):
            d.line([(540, 560), (540 + math.cos(a) * l_ * red, 560 + math.sin(a) * l_ * red)], fill=INK, width=10)
    paste_c(img, news_card(), 720, 980, 0.8 * eob((t - 0.1) / 0.25), rot=4)
    draw_char(img, "H", 260, 1010, t, "shock", 0.92, arms=(-20, 110), hold=hold_news)
    if t > kt - 0.1:
        shake(img, t, kt, 22, 0.5)
        for j in range(6):
            a = j / 6 * 2 * math.pi + t
            paste_c(img, emoji("💥", 70), 540 + math.cos(a) * 320, 560 + math.sin(a) * 290, eob((t - kt - j * 0.05) / 0.2))

def sc_ammi_end(img, t, lt):
    vh, b = L("ammi_end")
    img.alpha_composite(bg_room("eve"))
    if t < b["start"]:
        k = t - vh["start"]
        draw_char(img, "A", 300, 1000, t, "shock" if k > 0.6 else "n", 0.9, arms=(-20, 20))
        draw_char(img, "H", 780, 1010, t, "sad", 0.92, arms=(-120, -20))
        st = word_t(vh, "sorry", vh["start"] + 0.4)
        if t > st - 0.1: stamp(img, "SORRY AMMI!", W / 2, 470, t - st + 0.1, (60, 120, 255), -5, 100)
        ht = word_t(vh, "har", vh["end"] - 1.2)
        if t > ht - 0.1: paste_c(img, pill("HAR BAAT MAANUNGA!", 50, YEL), W / 2, 640, eob((t - ht + 0.1) / 0.3), rot=3)
    else:
        q = t - b["start"]
        draw_char(img, "A", 420, 1000, t, "happy", 0.9, arms=(-20, -110), laugh=True)
        draw_char(img, "H", 650, 1010, t, "happy", 0.92, arms=(110, 20))
        tears(img, 412, 975, q, 30)
        for j in range(5): paste_c(img, emoji("❤️", 80), 300 + j * 120, 560 - 30 * math.sin(t * 4 + j) - q * 60, eob((q - j * 0.06) / 0.2))
        stamp(img, "AMMI KHUSH!", W / 2, 420, q, GRN, -6, 110)

def sc_bilal_end(img, t, lt):
    vl, b = L("bilal_end")
    img.alpha_composite(bg_street("day"))
    if t < b["start"]:
        k = t - vl["start"]
        draw_char(img, "L", 760, 1000, t, "sad" if k < 1.2 else "happy", 0.92, arms=(-20, 110), hold=hold_samosa)
        draw_char(img, "H", 280, 1010, t, "n", 0.9, arms=(-20, 20))
        stt = word_t(vl, "samosa", vl["start"] + 1.9)
        if t > stt - 0.1:
            for j in range(4): paste_c(img, emoji("🥟", 90), 200 + j * 230, 520 + 25 * math.sin(t * 5 + j), eob((t - stt + 0.1 - j * 0.06) / 0.25))
        mt = word_t(vl, "main", vl["end"] - 1.2)
        if t > mt - 0.1: paste_c(img, pill("MAIN HI KHATA THA!", 50, (255, 130, 40), WHITE), W / 2, 700, eob((t - mt + 0.1) / 0.3), rot=-3)
    else:
        q = t - b["start"]
        draw_char(img, "L", 760, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_samosa, laugh=True)
        draw_char(img, "H", 280, 1010, t, "det", 0.9, arms=(-150, 150))
        stamp(img, "SAMOSA CHOR!", W / 2, 470, q, RED, -6, 110); shake(img, t, b["start"], 20, 0.4)
        paste_c(img, emoji("😤", 110), 280, 560, eob((q - 0.1) / 0.25))

def sc_spend_end(img, t, lt):
    (vh,) = L("spend_end"); k = t - vh["start"]
    img.alpha_composite(bg_street("day"))
    bt = word_t(vh, "biryani", vh["start"] + 2.2)
    paste_c(img, biryani_box(4), 860, 1020, 0.9, rot=-3)
    draw_char(img, "H", 470, 1000, t, "happy", 0.92, arms=(-150, 110) if k > 0.4 else (-20, 20), hold=hold_cash, laugh=t > bt)
    if k > 0.6:
        for j in range(6):
            q = (t * 0.7 + j / 6) % 1
            paste_c(img, emoji("💸", 70), 200 + j * 130 + 30 * math.sin(t * 3 + j), 380 + q * 500, 1.0, alpha=1 - q)
    if t > bt - 0.1:
        kids(img, t, t - bt, 0.8, True)
        stamp(img, "MUFT BIRYANI!", W / 2, 470, t - bt + 0.1, (230, 120, 30), -5, 110)

def sc_night_end(img, t, lt):
    (v1,) = L("night_end"); k = t - v1["start"]
    img.alpha_composite(bg_room("night")); sky_stars(img, t, 20, 5, 500)
    tk = 11 + 59 / 60 + min(k, 4) / 240
    clock(img, W / 2, 520, tk)
    paste_c(img, pill("11:59", 60, WHITE, RED), W / 2, 700, eob(k / 0.3))
    for who, x, sc_ in (("A", 230, 0.8), ("H", 540, 0.86), ("B", 850, 0.8)):
        draw_char(img, who, x, 1060, t, "sleep" if k > 2.0 else "shock", sc_, arms=(-20, 20))
    at = word_t(v1, "aur", v1["end"] - 0.9)
    if t > at - 0.1:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(150 * eo((t - at) / 0.4)))))
        paste_c(img, glow_text("AUR PHIR…", "Anton-Regular.ttf", 150, YEL, (230, 60, 70)), W / 2, 420, eob((t - at + 0.1) / 0.25), rot=-3)

def sc_twist_end(img, t, lt):
    v1, b = L("twist_end")
    img.alpha_composite(bg_street("day"))
    d = ImageDraw.Draw(img); d.ellipse([800, 200, 960, 360], fill=(255, 220, 80), outline=INK, width=6)
    jt = word_t(v1, "jeb", v1["end"] - 1.0)
    if t < jt - 0.1:
        k = t - v1["start"]
        draw_char(img, "H", 400, 1010, t, "happy" if k < 2.2 else "n", 0.95, arms=(-150, 150) if k < 2.2 else (-20, 20))
        tt = word_t(v1, "theek", v1["start"] + 2.0)
        if t > tt - 0.2: paste_c(img, pill("DUNIYA BILKUL THEEK!", 52, GRN, WHITE), W / 2, 470, eob((t - tt + 0.2) / 0.3), rot=-3)
        paste_c(img, emoji("🌞", 110), 880, 280, eob(k / 0.3))
    elif t < b["start"]:
        q = t - jt + 0.1
        draw_char(img, "H", 400, 1010, t, "shock", 0.95, arms=(-60, 60))
        d = ImageDraw.Draw(img)
        for sx in (-1, 1): d.polygon([(400 + sx * 105, 1150), (400 + sx * 185, 1150), (400 + sx * 150, 1270)], fill=(250, 250, 245), outline=INK)
        paste_c(img, emoji("🪰", 60), 400 + 160 * math.sin(t * 3), 1080 - 40 * math.cos(t * 4), 1.0)
        stamp(img, "JEB KHAALI!", W / 2, 470, q, RED, -6, 120)
        paste_c(img, pill("Rs 0", 70, WHITE, RED), 800, 700, eob((q - 0.2) / 0.25), rot=8)
    else:
        q = t - b["start"]
        draw_char(img, "H", 330, 1010, t, "sad", 0.9, arms=(-20, 20))
        draw_char(img, "L", 790, 1000, t, "happy", 0.9, arms=(-20, 110), hold=hold_samosa, laugh=True)
        stamp(img, "AB KYA?!", W / 2, 470, q, RED, -6, 120); shake(img, t, b["start"], 24, 0.5)
        paste_c(img, emoji("😂", 110), 790, 600, eob((q - 0.1) / 0.25)); paste_c(img, emoji("😭", 110), 330, 600, eob((q - 0.15) / 0.25))

def sc_truth_end(img, t, lt):
    (v1,) = L("truth_end"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, paper1960(), W / 2, 760, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "n", 0.7, arms=(-20, 20))
    nt = word_t(v1, "13", v1["start"] + 0.4)
    if t > nt - 0.1: paste_c(img, pill("13 NOV GUZAR GAYA ✓" if False else "13 NOV: GUZAR GAYA", 48, GRN, WHITE), W / 2, 330, eob((t - nt + 0.1) / 0.3), rot=2)
    pt = word_t(v1, "peshgoi", v1["end"] - 0.9)
    if t > pt - 0.1: stamp(img, "PESHGOI NAHI!", 650, 1170, t - pt + 0.1, RED, -8, 96)

def sc_end_end(img, t, lt):
    img.alpha_composite(bg_room("eve"))
    draw_char(img, "A", 300, 1000, t, "happy", 0.88, arms=(-20, 20))
    draw_char(img, "H", 720, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)


# ======================= EPISODE 8: Bijli 90 Din Band (the viral "17 Nov 2026 90-day blackout" = a hoax; in the US it was only an emergency alert test)
def dark(img, a): img.alpha_composite(Image.new("RGBA", (W, H), (5, 5, 20, int(a))))
def hold_phone8(img, x, y, sc): paste_c(img, phone_img(True), x + 140 * sc, y + 150 * sc, sc * 0.9, rot=-10)
@lru_cache(None)
def charge_board(n=4):
    im = Image.new("RGBA", (560, 300), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 559, 299], radius=20, fill=(90, 70, 50), outline=INK, width=7)
    for j in range(n):
        x = 40 + j * 130; d.rounded_rectangle([x, 40, x + 90, 200], radius=14, fill=(25, 25, 30), outline=INK, width=5)
        d.rectangle([x + 12, 52, x + 78, 188], fill=(30, 60, 40)); d.text((x + 45, 120), "⚡" if False else "+", font=fnt("Anton-Regular.ttf", 60), fill=GRN, anchor="mm")
    d.text((280, 252), "Rs 10 / MINUT", font=fnt("Anton-Regular.ttf", 54), fill=YEL, anchor="mm")
    return im
@lru_cache(None)
def hoax_card():
    im = Image.new("RGBA", (780, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 779, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 779, 120], radius=32, fill=INK); d.rectangle([0, 80, 779, 120], fill=INK)
    d.text((390, 62), "VIRAL POST • 17 NOV 2026", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((390, 210), "90 DIN KA", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((390, 310), "BLACKOUT!", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.line([(90, 150), (690, 350)], fill=(230, 60, 70, 200), width=9); d.line([(90, 350), (690, 150)], fill=(230, 60, 70, 200), width=9)
    d.text((390, 440), "ASAL MEIN:", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((390, 520), "SIRF EK ALERT TEST", font=fnt("Poppins-Black.ttf", 52), fill=GRN, anchor="mm")
    return im
def roof_floor(img):
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, 1300], fill=(110, 90, 90), outline=INK, width=5); d.rectangle([0, 1300, W, H], fill=(70, 60, 70))

def sc_hook_bij(img, t, lt):
    (v0,) = L("hook_bij")
    img.alpha_composite(bg_room("night"))
    bt = word_t(v0, "bijli", v0["start"] + 0.8)
    off = t > bt
    if not off: bulb_glow(img, 90); fan(img, W / 2, 250, t)
    else: fan(img, W / 2, 250, bt)
    d = ImageDraw.Draw(img); d.line([(W / 2, 0), (W / 2, 120)], fill=(100, 100, 110), width=6)
    draw_char(img, "H", 330, 1010, t, "shock" if off else "happy", 0.95, arms=(-20, 110), hold=hold_phone8)
    if off:
        dark(img, 150 * eo((t - bt) / 0.2))
        shake(img, t, bt, 22, 0.45)
        paste_c(img, emoji("💡", 120), 760, 560, 1.0, rot=20 * math.sin(t * 9))
        nt = word_t(v0, "90", v0["end"] - 1.2)
        if t > nt - 0.1:
            stamp(img, "90 DIN!", 760, 820, t - nt + 0.1, RED, -8, 140)
            for j in range(6):
                a = j / 6 * 2 * math.pi + t
                paste_c(img, emoji("⚡", 70), 760 + math.cos(a) * 300, 820 + math.sin(a) * 260, eob((t - nt - j * 0.05) / 0.2))

def sc_phone_bij(img, t, lt):
    vh, b = L("phone_bij")
    img.alpha_composite(bg_room("night")); candle(img, 160, 1180, t); dark(img, 40)
    socket(img, 930, 900)
    d = ImageDraw.Draw(img); d.line([(930, 900), (880, 1000), (760, 1040)], fill=INK, width=8)
    if t < b["start"]:
        k = t - vh["start"]
        draw_char(img, "H", 430, 1010, t, "sad", 0.92, arms=(-20, 110), hold=hold_phone8)
        paste_c(img, phone_big("charging", t, 2), 770, 500, 0.6 * eob(k / 0.3), rot=4)
        if k > 0.3: paste_c(img, pill("2% 🔋" if False else "BATTERY 2%", 50, WHITE, RED), 770, 210, eob((k - 0.3) / 0.25) * (1 + 0.05 * math.sin(t * 9)))
        bt = word_t(vh, "bekaar", vh["end"] - 0.6)
        if t > bt - 0.1: stamp(img, "CHARGER BEKAAR!", W / 2, 360 + 420, t - bt + 0.1, RED, -6, 90)
    else:
        q = t - b["start"]
        draw_char(img, "H", 430, 1010, t, "shock", 0.92, arms=(-150, 150))
        paste_c(img, phone_big("dead"), 770, 500, 0.6, rot=4 + 6 * math.sin(q * 20) * max(0, 1 - q * 2))
        stamp(img, "PHONE MAR GAYA!", W / 2, 820, q, RED, -6, 100); shake(img, t, b["start"], 20, 0.4)
        paste_c(img, emoji("😭", 110), 430, 600, eob((q - 0.1) / 0.25))

def pedal(img, t, x=560, y=1000, mood="det", sc=1.0):
    bob = abs(math.sin(t * 9)) * 14
    draw_char(img, "H", x, y - 60 - bob, t, mood, 0.85 * sc, arms=(60, 40))
    paste_c(img, cycle_img(), x, y + 120, 1.0 * sc)
    d = ImageDraw.Draw(img)
    for j in range(3):
        a = t * 12 + j * 2.1; d.line([(x + 20 * sc, y + 150), (x + 20 * sc + math.cos(a) * 40, y + 150 + math.sin(a) * 40)], fill=INK, width=6)
def sc_cycle_bij(img, t, lt):
    vl, b = L("cycle_bij")
    img.alpha_composite(bg_street("day"))
    paste_c(img, charge_board(), 540, 560, 0.95)
    d = ImageDraw.Draw(img); d.line([(540, 710), (560, 960)], fill=INK, width=8)
    if t < b["start"]:
        k = t - vl["start"]
        pedal(img, t, 470, 1000, "det")
        draw_char(img, "L", 870, 1010, t, "happy", 0.82, arms=(-150, 20))
        rt = word_t(vl, "10", vl["end"] - 1.2)
        if t > rt - 0.1: stamp(img, "Rs 10!", 220, 820, t - rt + 0.1, GRN, -8, 120)
        if k > 0.5: paste_c(img, pill("BILAL CHARGING CO.", 46, YEL), 540, 260, eob((k - 0.5) / 0.3), rot=-3)
    else:
        q = t - b["start"]
        pedal(img, t * 1.6, 470, 1000, "sad")
        draw_char(img, "L", 870, 1010, t, "happy", 0.82, arms=(-20, 110), hold=hold_notes, laugh=True)
        for j, (who, x) in enumerate((("K", 90), ("Z", 230))):
            draw_char(img, who, x - 100 * (1 - eo(q / 0.4)), 1120, t, "happy", 0.55, arms=(-20, 110), hold=hold_phone8)
        stamp(img, "LAMBI LINE!", 540, 300, q, RED, -6, 110); shake(img, t, b["start"], 16, 0.35)
        paste_c(img, emoji("🥵", 100), 640, 760, eob((q - 0.1) / 0.25))

def sc_roof_bij(img, t, lt):
    vn, vh = L("roof_bij")
    img.alpha_composite(grad((10, 14, 45), (40, 40, 100)))
    k = t - vn["start"]
    ht = word_t(vn, "hazaaron", vn["end"] - 1.4)
    n = 30 if t < ht - 0.1 else int(30 + 170 * eo((t - ht + 0.1) / 0.8))
    sky_stars(img, t, n, 8, 1050)
    roof_floor(img)
    if t < vh["start"]:
        for who, x, sc_ in (("B", 160, 0.7), ("A", 370, 0.7), ("H", 600, 0.8), ("L", 860, 0.72)):
            draw_char(img, who, x, 1080, t, "happy", sc_, arms=(-20, 20))
        mt = word_t(vn, "mohalla", vn["start"] + 1.6)
        if t > mt - 0.1: paste_c(img, pill("POORA MOHALLA CHHAT PE", 46, WHITE, INK), W / 2, 260, eob((t - mt + 0.1) / 0.3), rot=-2)
        if t > ht - 0.1: stamp(img, "HAZAARON TAARE!", W / 2, 520, t - ht + 0.1, YEL, -5, 100); paste_c(img, emoji("✨", 100), 900, 680, eob((t - ht) / 0.3))
    else:
        q = t - vh["start"]
        draw_char(img, "B", 260, 1060, t, "happy", 0.82, arms=(-150, 20), laugh=True)
        draw_char(img, "A", 500, 1080, t, "happy", 0.72, arms=(-20, 110), hold=hold_cup)
        draw_char(img, "H", 780, 1060, t, "happy", 0.85, arms=(-20, 110), hold=hold_cup, laugh=q > 3.0)
        kt = word_t(vh, "kahaniyan", vh["start"] + 1.2)
        if t > kt - 0.1: paste_c(img, pill("ABBU KI KAHANIYAN", 46, (255, 130, 40), WHITE), 360, 300, eob((t - kt + 0.1) / 0.3), rot=-4)
        ct = word_t(vh, "chai", vh["start"] + 2.6)
        if t > ct - 0.1: paste_c(img, emoji("☕", 110), 820, 330, eob((t - ct + 0.1) / 0.25))
        zt = word_t(vh, "maza", vh["end"] - 1.0)
        if t > zt - 0.1: stamp(img, "MAZA AA GAYA!", W / 2, 520, t - zt + 0.1, GRN, -5, 110)

def sc_twist_bij(img, t, lt):
    vn, vl, b = L("twist_bij")
    img.alpha_composite(bg_room("day"))
    bt = word_t(vn, "bijli", vn["start"] + 0.9)
    lit = t > bt - 0.1
    fan(img, W / 2, 250, t if lit else 0); ImageDraw.Draw(img).line([(W / 2, 0), (W / 2, 120)], fill=(100, 100, 110), width=6)
    if not lit: dark(img, 150)
    else: bulb_glow(img, 70)
    if t < vl["start"]:
        st = word_t(vn, "siwaye", vn["end"] - 1.4)
        if t < st - 0.1:
            for who, x, sc_ in (("A", 230, 0.85), ("H", 540, 0.92), ("B", 850, 0.85)):
                draw_char(img, who, x, 1010, t, "happy" if lit else "shock", sc_, arms=(-150, 150) if lit else (-20, 20), laugh=lit)
            if lit:
                stamp(img, "BIJLI WAPIS!", W / 2, 470, t - bt + 0.1, GRN, -5, 120); shake(img, t, bt, 18, 0.35)
                for j in range(5): paste_c(img, emoji("🎉", 80), 200 + j * 170, 650 + 30 * math.sin(t * 5 + j), eob((t - bt - j * 0.05) / 0.2))
        else:
            q = t - st + 0.1
            draw_char(img, "H", 300, 1010, t, "n", 0.9, arms=(-20, 20))
            draw_char(img, "L", 760, 1010, t, "sad", 0.92, arms=(-20, 20))
            paste_c(img, emoji("❓", 110), 760, 560, eob(q / 0.25), rot=10 * math.sin(t * 4))
    else:
        q = t - vl["start"]
        paste_c(img, cycle_img(True), 760, 1200, 0.9)
        draw_char(img, "L", 760, 1000, t, "sad", 0.92, arms=(-150, 150) if t > b["start"] else (-120, -20))
        tears(img, 752, 975, q, 30)
        draw_char(img, "H", 280, 1010, t, "happy" if t > b["start"] else "n", 0.9, arms=(-20, 20), laugh=t > b["start"])
        ct = word_t(vl, "band", vl["end"] - 0.5)
        if t > ct - 0.1: stamp(img, "COMPANY BAND!", W / 2, 470, t - ct + 0.1, RED, -6, 110)
        if t > b["start"]:
            shake(img, t, b["start"], 22, 0.45)
            paste_c(img, emoji("😂", 110), 280, 640, eob((t - b["start"]) / 0.25)); paste_c(img, emoji("😭", 110), 760, 640, eob((t - b["start"] - 0.05) / 0.25))

def sc_truth_bij(img, t, lt):
    (v1,) = L("truth_bij"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, hoax_card(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "n", 0.7, arms=(-20, 20))
    at = word_t(v1, "afwah", v1["start"] + 2.6)
    if t > at - 0.1: stamp(img, "AFWAH!", 700, 330, t - at + 0.1, RED, -8, 130)
    tt = word_t(v1, "test", v1["end"] - 0.5)
    if t > tt - 0.1: paste_c(img, pill("SIRF KAHANI HAI", 48, GRN, WHITE), 680, 1150, eob((t - tt + 0.1) / 0.3), rot=3)

def sc_end_bij(img, t, lt):
    img.alpha_composite(bg_room("night")); candle(img, 860, 1180, t); dark(img, 30)
    draw_char(img, "H", 360, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)

# ======================= EPISODE 9: Suraj Gayab (the "NASA: 3 days of darkness" message = an old recurring hoax; NASA never said it)
def window9(img, t, sky=(8, 10, 30), sun=0.0):
    d = ImageDraw.Draw(img); wx = 640
    d.rectangle([wx, 330, wx + 330, 700], fill=mixc(sky, (150, 210, 250), sun), outline=INK, width=10)
    if sun < 0.5:
        rs = np.random.default_rng(9)
        for j in range(14):
            x, y, r = rs.uniform(wx + 15, wx + 315), rs.uniform(345, 690), rs.uniform(2, 4)
            d.ellipse([x - r, y - r, x + r, y + r], fill=mixc((60, 70, 110), (230, 230, 255), 0.5 + 0.5 * math.sin(t * 3 + j)))
    else:
        d.ellipse([wx + 200, 360, wx + 300, 460], fill=(255, 220, 80), outline=(255, 170, 40), width=6)
    for k in range(1, 6): d.line([(wx + k * 55, 330), (wx + k * 55, 700)], fill=(60, 60, 70), width=5)
    d.line([(wx, 515), (wx + 330, 515)], fill=(60, 60, 70), width=5)
def nomoon_street(img):
    img.alpha_composite(bg_street("night"))
    d = ImageDraw.Draw(img); d.ellipse([770, 190, 890, 310], fill=mixc((10, 14, 35), (45, 45, 85), 0.25))
def sun_disc(img, cx, cy, r, t, a=1.0):
    g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
    gd.ellipse([cx - r * 2.2, cy - r * 2.2, cx + r * 2.2, cy + r * 2.2], fill=(255, 210, 90, int(110 * a)))
    img.alpha_composite(g.filter(ImageFilter.GaussianBlur(60)))
    d = ImageDraw.Draw(img)
    for k in range(12):
        an = k / 12 * 2 * math.pi + t * 0.6
        d.line([(cx + math.cos(an) * r * 1.15, cy + math.sin(an) * r * 1.15), (cx + math.cos(an) * r * 1.55, cy + math.sin(an) * r * 1.55)], fill=(255, 200, 50), width=16)
    d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(255, 215, 70), outline=(240, 150, 30), width=8)
def razai(img, x, y, n=3, t=0.0):
    d = ImageDraw.Draw(img); cols = [(200, 60, 80), (60, 140, 90), (230, 170, 50)]
    for j in range(n):
        w = 400 - j * 40; yy = y - j * 70 + math.sin(t * 30 + j) * 3
        d.rounded_rectangle([x - w / 2, yy, x + w / 2, yy + 300], radius=60, fill=cols[j % 3], outline=INK, width=7)
        for k in range(3): d.line([(x - w / 2 + 40, yy + 60 + k * 80), (x + w / 2 - 40, yy + 60 + k * 80)], fill=mixc(cols[j % 3], (255, 255, 255), 0.3), width=5)
def laundry(img, x, y, k):
    d = ImageDraw.Draw(img); rs = np.random.default_rng(4)
    n = int(26 * min(1, k))
    for j in range(n):
        cx, cy = x + rs.uniform(-230, 230) * (1 - j / 40), y - j * 16 + rs.uniform(-20, 20)
        col = tuple(int(c) for c in rs.choice([(230, 80, 90), (80, 150, 230), (250, 210, 70), (120, 200, 120), (240, 240, 240), (170, 110, 200)]))
        d.rounded_rectangle([cx - 90, cy - 30, cx + 90, cy + 30], radius=24, fill=col, outline=INK, width=5)
@lru_cache(None)
def hoax9():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "VIRAL MESSAGE • FORWARDED", font=fnt("Anton-Regular.ttf", 56), fill=WHITE, anchor="mm")
    d.text((400, 210), "3 DIN TAK", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((400, 310), "ANDHERA!", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.line([(100, 150), (700, 350)], fill=(230, 60, 70, 200), width=9); d.line([(100, 350), (700, 150)], fill=(230, 60, 70, 200), width=9)
    d.text((400, 440), "ASAL MEIN:", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "PURANI AFWAH", font=fnt("Poppins-Black.ttf", 56), fill=GRN, anchor="mm")
    return im

def sc_hook_sun(img, t, lt):
    (v0,) = L("hook_sun")
    img.alpha_composite(bg_room("day")); window9(img, t); clock(img, 220, 700, 7.0)
    dark(img, 130)
    draw_char(img, "H", 420, 1010, t, "shock", 0.95, arms=(-150, 150))
    paste_c(img, pill("SUBAH 7:00", 50, WHITE, RED), 220, 860, eob((t - 0.2) / 0.25))
    shake(img, t, 0.0, 18, 0.5)
    at = word_t(v0, "ghup", v0["start"] + 1.6)
    if t > at - 0.1: paste_c(img, pill("GHUP ANDHERA!", 50, YEL, INK), 805, 760, eob((t - at + 0.1) / 0.25), rot=4)
    st = word_t(v0, "suraj", v0["end"] - 1.2)
    if t > st - 0.1:
        stamp(img, "SURAJ NAHI NIKLA!", W / 2, 260, t - st + 0.1, RED, -6, 100)
        paste_c(img, emoji("🌑", 130), 805, 515, eob((t - st) / 0.25), rot=10 * math.sin(t * 4))

def sc_bed_sun(img, t, lt):
    vh, va, b = L("bed_sun")
    img.alpha_composite(bg_room("night")); window9(img, t); dark(img, 60)
    charpai(img); clock(img, 220, 700, 8.0)
    paste_c(img, pill("SUBAH 8 BAJE… RAAT?!", 46, WHITE, INK), W / 2, 250, eob((t - vh["start"]) / 0.3), rot=-2)
    if t < b["start"]:
        draw_char(img, "H", 330, 1000, t, "sleep" if t > vh["end"] else "n", 0.85, arms=(-20, 20))
        razai(img, 330, 1110, 1)
        if t > vh["end"] - 0.2: zzz(img, 420, 760, t)
        if t >= va["start"]:
            k = t - va["start"]
            draw_char(img, "A", 1180 - 380 * eo(k / 0.4), 1000, t, "det", 0.9, arms=(-150, 20))
            ct = word_t(va, "college", va["end"] - 0.8)
            if t > ct - 0.1: stamp(img, "COLLEGE JAO!", W / 2, 420, t - ct + 0.1, RED, -5, 110)
    else:
        q = t - b["start"]
        draw_char(img, "H", 330, 1000 - 120 * eob(q / 0.25), t, "shock", 0.85, arms=(-150, 150))
        draw_char(img, "A", 800, 1000, t, "det", 0.9, arms=(-150, 20))
        shake(img, t, b["start"], 22, 0.45)
        stamp(img, "AMMI KA ALARM!", W / 2, 420, q, RED, -5, 110)
        paste_c(img, emoji("😂", 110), 560, 620, eob((q - 0.1) / 0.25))

def sc_street_sun(img, t, lt):
    (vl,) = L("street_sun"); k = t - vl["start"]
    nomoon_street(img); dark(img, 40)
    torch_beam(img, 900, 760, 420, 420, 120)
    draw_char(img, "L", 760, 1010, t, "happy", 0.88, arms=(-20, -140))
    paste_c(img, emoji("🔦", 110), 930, 770, 1.0, rot=-150)
    draw_char(img, "H", 260, 1030, t, "shock", 0.8, arms=(-20, 20))
    paste_c(img, pill("BILAL TORCH CENTER", 46, YEL), 540, 250, eob((k - 0.2) / 0.3), rot=-3)
    rt = word_t(vl, "50", vl["end"] - 1.0)
    if t > rt - 0.1:
        stamp(img, "SIRF Rs 50!", 540, 420, t - rt + 0.1, GRN, -6, 110)
        paste_c(img, emoji("🤑", 110), 980, 560, eob((t - rt) / 0.25))

def sc_cold_sun(img, t, lt):
    vn, vh, b = L("cold_sun")
    img.alpha_composite(bg_room("night")); window9(img, t, sky=(5, 8, 28)); dark(img, 70)
    d = ImageDraw.Draw(img)
    rs = np.random.default_rng(2)
    for j in range(18):
        x = rs.uniform(0, W); y = (rs.uniform(0, H) + t * 120 * rs.uniform(0.6, 1.4)) % 1300
        d.ellipse([x - 6, y - 6, x + 6, y + 6], fill=(220, 235, 255))
    if t < vh["start"]:
        k = t - vn["start"]
        draw_char(img, "H", 330, 1010, t, "sad", 0.85, arms=(-20, 20))
        stt = word_t(vn, "sardi", vn["start"] + 0.9)
        if t > stt - 0.1: paste_c(img, pill("THAND BADHTI GAYI ❄" if False else "THAND BADHTI GAYI", 46, WHITE, (60, 120, 220)), W / 2, 250, eob((t - stt + 0.1) / 0.3), rot=-2); paste_c(img, emoji("❄️", 100), 140, 420, eob((t - stt) / 0.25))
        mt = word_t(vn, "murghe", vn["start"] + 2.4)
        if t > mt - 0.1:
            q = t - mt + 0.1
            paste_c(img, emoji("🐓", 170), 800, 1050, eob(q / 0.3), rot=8 * math.sin(t * 6))
            paste_c(img, emoji("❓", 90), 880, 880, eob((q - 0.2) / 0.25), rot=10 * math.sin(t * 4))
            paste_c(img, pill("KUKDOO…? SUBAH KAB?", 42, YEL), 780, 760, eob((q - 0.3) / 0.25), rot=3)
    else:
        q = t - vh["start"]; chat = 6 * math.sin(t * 60)
        draw_char(img, "H", 540 + chat, 940, t, "shock", 0.85, arms=(-20, 20))
        razai(img, 540, 1140, 3, t)
        rt = word_t(vh, "teen", vh["start"] + 0.3)
        if t > rt - 0.1: stamp(img, "3 RAZAIYAN!", W / 2, 300, t - rt + 0.1, (60, 120, 220), -5, 110)
        if t > b["start"]:
            shake(img, t, b["start"], 14, 0.6)
            paste_c(img, emoji("🥶", 120), 820, 560, eob((t - b["start"]) / 0.25))
            paste_c(img, pill("KAT-KAT-KAT!", 46, WHITE, INK), 820, 720, eob((t - b["start"] - 0.1) / 0.25), rot=4)

def sc_twist_sun(img, t, lt):
    vn, va, b = L("twist_sun")
    st = word_t(vn, "suraj", vn["start"] + 0.9)
    up = eo((t - st + 0.1) / 1.2) if t > st - 0.1 else 0.0
    img.alpha_composite(grad(mixc((10, 14, 45), (120, 190, 240), up), mixc((40, 40, 100), (255, 200, 140), up)))
    if up < 1: sky_stars(img, t, int(40 * (1 - up)), 8, 1050)
    sun_disc(img, 820, 1250 - 820 * up, 110, t, up)
    roof_floor(img)
    if t < va["start"]:
        for who, x, sc_ in (("B", 160, 0.7), ("A", 370, 0.7), ("H", 600, 0.8), ("L", 860, 0.72)):
            draw_char(img, who, x, 1080, t, "happy" if up > 0.3 else "n", sc_, arms=(-150, 150) if up > 0.3 else (-20, 20), laugh=up > 0.5)
        if up > 0: stamp(img, "SURAJ WAPIS!", W / 2, 300, t - st + 0.1, (240, 150, 30), -5, 120); shake(img, t, st, 16, 0.35)
        tt = word_t(vn, "taaliyan", vn["end"] - 0.6)
        if t > tt - 0.1:
            for j in range(5): paste_c(img, emoji("👏", 80), 160 + j * 190, 560 + 30 * math.sin(t * 6 + j), eob((t - tt - j * 0.05) / 0.2))
    else:
        q = t - va["start"]
        laundry(img, 760, 1220, q / 2.0 + (0.6 if t > b["start"] else 0))
        draw_char(img, "A", 250, 1040, t, "happy", 0.85, arms=(-150, 20))
        draw_char(img, "H", 540, 1050, t, "shock" if t > b["start"] else "n", 0.85, arms=(-150, 150) if t > b["start"] else (-20, 20))
        kt = word_t(va, "kapde", va["start"] + 2.0)
        if t > kt - 0.1: stamp(img, "3 DIN KE KAPDE!", W / 2, 320, t - kt + 0.1, RED, -5, 110)
        if t > b["start"]:
            shake(img, t, b["start"], 22, 0.45)
            paste_c(img, emoji("😭", 120), 540, 640, eob((t - b["start"]) / 0.25))
            paste_c(img, emoji("🧺", 110), 900, 760, eob((t - b["start"] - 0.1) / 0.25))

def sc_truth_sun(img, t, lt):
    (v1,) = L("truth_sun"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, hoax9(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "n", 0.7, arms=(-20, 20))
    at = word_t(v1, "afwah", v1["end"] - 0.6)
    if t > at - 0.1: stamp(img, "AFWAH!", 700, 330, t - at + 0.1, RED, -8, 130)
    if k > 2.0: paste_c(img, pill("SIRF KAHANI HAI", 48, GRN, WHITE), 680, 1150, eob((k - 2.0) / 0.3), rot=3)

def sc_end_sun(img, t, lt):
    img.alpha_composite(bg_room("day")); window9(img, t, sun=1.0)
    draw_char(img, "H", 360, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)

# ======================= EPISODE 10: Oxygen Gayab (5 second bina oxygen; the viral "Earth loses oxygen for 5 seconds" what-if is only a hypothetical)
def o2_bubbles(img, t, k, up=True, n=14, seed=10):
    """O2 bubbles: k 0..1 = how far they have flown away (up=True) or come back (up=False)."""
    rs = np.random.default_rng(seed)
    for j in range(n):
        x0, y0 = rs.uniform(80, W - 80), rs.uniform(500, 1300); sp = rs.uniform(0.7, 1.3)
        q = min(1, k * sp)
        y = y0 - (q if up else (1 - q)) * 1300
        a = (1 - q) if up else q
        if a < 0.05 or y < -60: continue
        b = Image.new("RGBA", (130, 130), (0, 0, 0, 0)); bd = ImageDraw.Draw(b)
        bd.ellipse([6, 6, 124, 124], fill=(170, 220, 255, int(170 * a)), outline=(40, 110, 200, int(255 * a)), width=6)
        bd.text((65, 66), "O2", font=fnt("Anton-Regular.ttf", 54), fill=(20, 70, 160, int(255 * a)), anchor="mm")
        paste_c(img, b, x0 + 25 * math.sin(t * 2 + j), y, 0.9 + 0.2 * math.sin(j))
def red_face(img, x, y, sc, a=1.0, t=0.0):
    """Hamid holding his breath: red face + puffed cheeks."""
    if a <= 0.02: return
    cx, cy = x, y - 56 * sc
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.ellipse([cx - 104 * sc, cy - 70 * sc, cx + 104 * sc, cy + 104 * sc], fill=(230, 40, 50, int(95 * a)))
    p = 1 + 0.06 * math.sin(t * 7)
    for sx in (-1, 1):
        ccx = cx + sx * 70 * sc
        d.ellipse([ccx - 34 * sc * p, cy + 20 * sc, ccx + 34 * sc * p, cy + 80 * sc], fill=(235, 90, 90, int(220 * a)), outline=(30, 20, 30, int(200 * a)), width=4)
    img.alpha_composite(lay)

def sc_hook_oxy(img, t, lt):
    (v0,) = L("hook_oxy")
    img.alpha_composite(bg_street("day"))
    ot = word_t(v0, "oxygen", v0["start"] + 1.4)
    o2_bubbles(img, t, max(0, (t - ot + 0.1) / 1.6), up=True)
    draw_char(img, "H", 360, 1010, t, "shock", 0.95, arms=(-150, 150))
    if t < ot - 0.1: paste_c(img, pill("SAANS…?", 54, WHITE, INK), 760, 640, eob((t - 0.1) / 0.25), rot=4)
    shake(img, t, 0.0, 18, 0.5)
    if t > ot - 0.1:
        stamp(img, "OXYGEN GAYAB!", W / 2, 280, t - ot + 0.1, RED, -6, 110); shake(img, t, ot, 20, 0.4)
        paste_c(img, emoji("😱", 120), 820, 620, eob((t - ot) / 0.25), rot=10 * math.sin(t * 4))
    ft = word_t(v0, "5", v0["end"] - 1.0)
    if t > ft - 0.1: paste_c(img, pill("SIRF 5 SECOND!", 56, YEL, INK), 760, 860, eob((t - ft + 0.1) / 0.25), rot=-3)

def sc_kitchen_oxy(img, t, lt):
    vn, va = L("kitchen_oxy")
    img.alpha_composite(bg_room("eve"))
    bt = word_t(vn, "bujh", vn["start"] + 2.0)
    on = 1.0 - eo((t - bt + 0.15) / 0.35) if t > bt - 0.15 else 1.0
    d = ImageDraw.Draw(img); d.rectangle([400, 1060, 720, 1300], fill=(150, 100, 70), outline=INK, width=7)
    gas_stove(img, 560, 1000, t, on, 1)
    if on < 0.5: soft_steam(img, 560, 960, t, 2, 0.8)
    if t < va["start"]:
        draw_char(img, "A", 230, 1000, t, "shock" if on < 0.5 else "happy", 0.9, arms=(-150, 150) if on < 0.5 else (-20, -130))
        draw_char(img, "H", 880, 1050, t, "n", 0.78, arms=(-20, 20))
        if t > bt - 0.1: stamp(img, "CHULHA BUJH GAYA!", W / 2, 300, t - bt + 0.1, RED, -5, 100)
        at = word_t(vn, "aag", vn["end"] - 2.0)
        if t > at - 0.1: paste_c(img, pill("AAG KO BHI OXYGEN CHAHIYE 🔥" if False else "AAG KO BHI OXYGEN CHAHIYE", 42, YEL, INK), W / 2, 470, eob((t - at + 0.1) / 0.3), rot=2)
        if t > at: paste_c(img, emoji("🔥", 100), 900, 600, eob((t - at) / 0.25)); paste_c(img, emoji("❌", 90), 960, 650, eob((t - at - 0.2) / 0.25))
    else:
        q = t - va["start"]
        draw_char(img, "A", 230, 1000, t, "det", 0.9, arms=(-20, -150))
        draw_char(img, "H", 880, 1050, t, "shock", 0.78, arms=(-150, 150))
        gt = word_t(va, "gas", va["start"] + 0.6)
        if t > gt - 0.1: stamp(img, "PHIR GAS BAND?!", W / 2, 300, t - gt + 0.1, RED, -5, 100)
        if q > 1.0: paste_c(img, emoji("🤷", 110), 900, 620, eob((q - 1.0) / 0.25), rot=6 * math.sin(t * 3))

def sc_street_oxy(img, t, lt):
    vn, vl, b = L("street_oxy")
    img.alpha_composite(bg_street("day"))
    rt = word_t(vn, "ruk", vn["end"] - 0.6)
    k = t - vn["start"]
    bx = -300 + 820 * eo(min(1, k / max(0.3, rt - vn["start"])))
    draw_char(img, "H", 900, 1030, t, "shock" if t > rt else "n", 0.7, arms=(-20, 20))
    if t < b["start"]:
        paste_c(img, bike_img(), bx, 1220, 0.72)
        draw_char(img, "L", bx - 10, 960, t, "shock" if t > rt - 0.1 else "happy", 0.78, arms=(-150, 150) if t > vl["start"] else (-40, 40))
        if t > rt - 0.1:
            stamp(img, "BIKE BAND!", W / 2, 300, t - rt + 0.1, RED, -5, 110)
            paste_c(img, emoji("💨", 100), bx - 300, 1170, eob((t - rt) / 0.25))
        pt = word_t(vl, "petrol", vl["end"] - 1.0)
        if t > pt - 0.1: paste_c(img, pill("PETROL FULL… PHIR BHI BAND!", 40, YEL, INK), W / 2, 460, eob((t - pt + 0.1) / 0.3), rot=-2)
    else:
        q = t - b["start"]
        paste_c(img, bike_img(True), bx + 40, 1240, 0.7, rot=-14 * eo(q / 0.2))
        lying(img, "L", bx - 40, 1230, t, "shock", 0.65, arms=(-150, 150))
        stamp(img, "DHARAAM!", W / 2, 300, q, RED, -6, 120); shake(img, t, b["start"], 22, 0.45)
        paste_c(img, emoji("😂", 110), 900, 620, eob((q - 0.1) / 0.25))

def sc_ears_oxy(img, t, lt):
    (vn,) = L("ears_oxy"); k = t - vn["start"]
    img.alpha_composite(bg_street("day")); dark(img, 40)
    pt = word_t(vn, "pop", vn["start"] + 1.6)
    pop = t > pt - 0.1
    for who, x, sc_ in (("A", 190, 0.7), ("L", 890, 0.7)):
        draw_char(img, who, x, 1080, t, "shock" if pop else "n", sc_, arms=(-150, 150) if pop else (-20, 20))
    draw_char(img, "H", 540, 1010, t, "shock" if pop else "n", 0.92, arms=(-160, 160) if pop else (-20, 20))
    paste_c(img, pill("SANNATA…", 50, WHITE, INK), W / 2, 260, eob((k - 0.1) / 0.3), rot=-2)
    if pop:
        q = t - pt + 0.1
        stamp(img, "POP!", W / 2, 420, q, RED, -8, 150); shake(img, t, pt, 24, 0.45)
        paste_c(img, emoji("👂", 100), 330, 860, eob((q - 0.05) / 0.2), rot=-15); paste_c(img, emoji("👂", 100), 750, 860, eob((q - 0.1) / 0.2), rot=15)
    ht = word_t(vn, "hawa", vn["end"] - 1.6)
    if t > ht - 0.1: paste_c(img, pill("HAWA ACHANAK HALKI!", 46, YEL, INK), W / 2, 600, eob((t - ht + 0.1) / 0.3), rot=3)

def sc_twist_oxy(img, t, lt):
    vn, va, vh, b = L("twist_oxy")
    img.alpha_composite(bg_street("day"))
    if t < va["start"]:
        k = t - vn["start"]
        wt = word_t(vn, "oxygen", vn["start"] + 0.6)
        o2_bubbles(img, t, max(0, (t - wt + 0.1) / 1.2), up=False, seed=11)
        back = t > wt - 0.1
        for who, x, sc_ in (("A", 170, 0.7), ("L", 900, 0.7)):
            draw_char(img, who, x, 1080, t, "happy" if back else "n", sc_, arms=(-150, 150) if back else (-20, 20), laugh=back)
        draw_char(img, "H", 540, 1010, t, "n", 0.92, arms=(-20, 20))
        if back: stamp(img, "OXYGEN WAPIS!", W / 2, 300, t - wt + 0.1, GRN, -5, 110)
        lt_ = word_t(vn, "lekin", vn["end"] - 1.6)
        if t > lt_ - 0.1:
            img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(110 * eo((t - lt_) / 0.4)))))
            paste_c(img, glow_text("LEKIN…", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), W / 2, 560, eob((t - lt_ + 0.1) / 0.25), rot=-3)
    elif t < b["start"]:
        held = t < vh["start"]
        draw_char(img, "A", 230, 1040, t, "shock", 0.85, arms=(-150, 150))
        draw_char(img, "H", 650, 1010, t, "det" if held else "shock", 0.92, arms=(-20, 20))
        red_face(img, 650, 1010, 0.92, 1.0 if held else max(0, 1 - (t - vh["start"]) / 1.0), t)
        if held:
            paste_c(img, pill("SAANS ROKI HUI HAI!", 46, RED, WHITE), 650, 640, eob((t - va["start"]) / 0.3), rot=3)
            st = word_t(va, "saans", va["start"] + 0.5)
            if t > st - 0.1: stamp(img, "SAANS LO!", W / 2, 300, t - st + 0.1, RED, -5, 110)
        else:
            q = t - vh["start"]
            paste_c(img, emoji("😮‍💨", 120), 900, 760, eob(q / 0.25))
            bt = word_t(vh, "bataya", vh["start"] + 0.5)
            if t > bt - 0.1: paste_c(img, pill("KISI NE BATAYA HI NAHI!", 46, YEL, INK), W / 2, 300, eob((t - bt + 0.1) / 0.3), rot=-2)
    else:
        q = t - b["start"]
        for who, x, sc_ in (("A", 170, 0.72), ("H", 540, 0.9), ("L", 900, 0.72)):
            draw_char(img, who, x, 1040, t, "happy", sc_, arms=(-150, 150), laugh=True)
        stamp(img, "HAHAHA!", W / 2, 300, q, (240, 150, 30), -6, 120); shake(img, t, b["start"], 18, 0.35)
        for j in range(4): paste_c(img, emoji("😂", 90), 200 + j * 230, 560 + 30 * math.sin(t * 6 + j), eob((q - j * 0.06) / 0.2))

@lru_cache(None)
def card10():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "VIRAL 'WHAT IF' VIDEO", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "5 SECOND", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((400, 310), "NO OXYGEN?", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((400, 440), "ASAL MEIN:", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "SIRF KAHANI", font=fnt("Poppins-Black.ttf", 56), fill=GRN, anchor="mm")
    return im

def sc_truth_oxy(img, t, lt):
    (v1,) = L("truth_oxy"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, card10(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    nt = word_t(v1, "aisa", v1["end"] - 1.0)
    if t > nt - 0.1: stamp(img, "AISA NAHI HOGA!", W / 2, 300, t - nt + 0.1, GRN, -6, 100)

def sc_end_oxy(img, t, lt):
    img.alpha_composite(bg_street("day"))
    draw_char(img, "H", 360, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)

# ======================= EPISODE 11: Chand Gayab (one night without the moon; the moon isn't going anywhere - supermoon on 24 Dec 2026)
def moon_disc(img, cx, cy, r, a=1.0, glow=True):
    if a <= 0.02 or r < 2: return
    if glow:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.ellipse([cx - r * 2, cy - r * 2, cx + r * 2, cy + r * 2], fill=(230, 235, 255, int(90 * a)))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(50)))
    m = Image.new("RGBA", (int(2 * r) + 20, int(2 * r) + 20), (0, 0, 0, 0)); d = ImageDraw.Draw(m); o = 10
    d.ellipse([o, o, o + 2 * r, o + 2 * r], fill=(245, 242, 220, int(255 * a)), outline=(200, 195, 170, int(255 * a)), width=max(2, int(r / 25)))
    for fx, fy, fr in ((0.35, 0.4, 0.16), (0.65, 0.3, 0.1), (0.6, 0.65, 0.18), (0.3, 0.72, 0.08)):
        d.ellipse([o + 2 * r * fx - r * fr, o + 2 * r * fy - r * fr, o + 2 * r * fx + r * fr, o + 2 * r * fy + r * fr], fill=(215, 210, 185, int(255 * a)))
    img.alpha_composite(m, (int(cx - r - o), int(cy - r - o)))
def ghost_ring(img, cx, cy, r, t):
    d = ImageDraw.Draw(img)
    for k in range(24):
        a0 = k / 24 * 360 + t * 20
        d.arc([cx - r, cy - r, cx + r, cy + r], a0, a0 + 8, fill=(150, 160, 210), width=6)
def night_sky(img, t, n=70, seed=5):
    img.alpha_composite(grad((6, 8, 30), (30, 30, 80))); sky_stars(img, t, n, seed, 1100)
def bulb_pole(img, x, y, t, on=1.0):
    d = ImageDraw.Draw(img)
    d.rectangle([x - 14, y, x + 14, 1300], fill=(200, 170, 90), outline=INK, width=5)
    for k in range(1, 6): d.line([(x - 14, y + k * 140), (x + 14, y + k * 140)], fill=(140, 110, 50), width=5)
    d.line([(x, y), (x, y + 40)], fill=INK, width=6)
    if on > 0.05:
        g = Image.new("RGBA", (W, H), (0, 0, 0, 0)); gd = ImageDraw.Draw(g)
        gd.ellipse([x - 220, y - 80, x + 220, y + 360], fill=(255, 240, 170, int(110 * on)))
        img.alpha_composite(g.filter(ImageFilter.GaussianBlur(45)))
    d.ellipse([x - 95, y + 40, x + 95, y + 230], fill=mixc((120, 120, 110), (255, 248, 200), on), outline=INK, width=7)
    d.arc([x - 60, y + 70, x + 20, y + 150], 180, 270, fill=WHITE, width=8)
@lru_cache(None)
def chand_sign():
    im = Image.new("RGBA", (460, 200), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 459, 199], radius=20, fill=(255, 210, 60), outline=INK, width=7)
    d.text((230, 70), "BILAL KA CHAND", font=fnt("Anton-Regular.ttf", 58), fill=INK, anchor="mm")
    d.text((230, 148), "PHOTO Rs 10", font=fnt("Anton-Regular.ttf", 54), fill=RED, anchor="mm")
    return im
def post_card(kind, likes, w=440):
    """phone post: kind 'bulb' (Bilal's bulb 'moon') or 'moon' (the real moon)."""
    im = Image.new("RGBA", (w, 640), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, w - 1, 639], radius=34, fill=(25, 25, 32), outline=INK, width=8)
    d.rectangle([24, 70, w - 24, 450], fill=(10, 12, 40))
    d.text((w / 2, 40), "#SUPERMOON" if kind == "bulb" else "ASLI CHAND", font=fnt("Poppins-Black.ttf", 34), fill=WHITE, anchor="mm")
    if kind == "bulb":
        d.rectangle([w / 2 - 8, 330, w / 2 + 8, 450], fill=(200, 170, 90))
        d.ellipse([w / 2 - 110, 120, w / 2 + 110, 340], fill=(255, 250, 200)); d.ellipse([w / 2 - 70, 150, w / 2 - 20, 200], fill=WHITE)
    else:
        d.ellipse([w / 2 + 70, 190, w / 2 + 92, 212], fill=(245, 242, 220))   # tiny dot: phone camera photo of the moon
    d.text((40, 520), "❤", font=fnt("Poppins-Black.ttf", 60), fill=RED, anchor="lm") if False else d.ellipse([40, 495, 90, 545], fill=RED)
    d.text((110, 520), f"{likes:,}", font=fnt("Anton-Regular.ttf", 70), fill=WHITE, anchor="lm")
    d.text((w / 2, 600), "LIKES", font=fnt("Poppins-Black.ttf", 30), fill=(170, 170, 180), anchor="mm")
    return im
@lru_cache(None)
def card11():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "SACH KYA HAI?", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "CHAND GAYAB?", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((400, 310), "SIRF KAHANI!", font=fnt("Anton-Regular.ttf", 90), fill=GRN, anchor="mm")
    d.text((400, 440), "AGLA SUPERMOON:", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "24 DECEMBER 2026", font=fnt("Poppins-Black.ttf", 56), fill=(60, 120, 255), anchor="mm")
    return im

def sc_hook_moon(img, t, lt):
    (v0,) = L("hook_moon")
    night_sky(img, t); roof_floor(img)
    ct = word_t(v0, "chand", v0["start"] + 1.6)
    if t < ct - 0.1: moon_disc(img, 760, 430, 150)
    else:
        q = (t - ct + 0.1) / 0.4
        moon_disc(img, 760, 430, 150 * max(0, 1 - eo(q)), max(0, 1 - q))
        if q > 0.6: ghost_ring(img, 760, 430, 150, t)
        stamp(img, "CHAND GAYAB!", W / 2, 760, t - ct + 0.1, RED, -6, 110); shake(img, t, ct, 20, 0.4)
        paste_c(img, emoji("😱", 120), 870, 960, eob((t - ct) / 0.25), rot=10 * math.sin(t * 4))
    draw_char(img, "H", 330, 1060, t, "shock", 0.92, arms=(-150, 150))
    shake(img, t, 0.0, 18, 0.5)
    pt = word_t(v0, "poori", v0["end"] - 1.2)
    if t > pt - 0.1: paste_c(img, pill("POORI RAAT!", 56, YEL, INK), 780, 1180, eob((t - pt + 0.1) / 0.25), rot=-3)

def sc_roof_moon(img, t, lt):
    vn, vh = L("roof_moon")
    night_sky(img, t, 60, 6); roof_floor(img)
    ghost_ring(img, 760, 400, 140, t)
    paste_c(img, pill("?", 70, WHITE, INK), 760, 400, 0.9 + 0.08 * math.sin(t * 5))
    if t < vh["start"]:
        draw_char(img, "H", 360, 1060, t, "happy" if t < word_t(vn, "lekin", vn["end"] - 1.2) else "shock", 0.92, arms=(-20, -140), hold=hold_phone8)
        st = word_t(vn, "supermoon", vn["start"] + 0.5)
        if t > st - 0.1: paste_c(img, pill("SUPERMOON PHOTO 📸" if False else "SUPERMOON KI PHOTO", 46, WHITE, (60, 120, 255)), W / 2, 260, eob((t - st + 0.1) / 0.3), rot=-2)
        nt = word_t(vn, "nahi", vn["end"] - 0.4)
        if t > nt - 0.1: stamp(img, "CHAND HI NAHI!", W / 2, 640, t - nt + 0.1, RED, -5, 100); shake(img, t, nt, 16, 0.35)
    else:
        q = t - vh["start"]
        draw_char(img, "H", 360, 1060, t, "shock", 0.92, arms=(-150, 150))
        for j in range(3): paste_c(img, emoji("❓", 90), 600 + j * 150, 700 + 20 * math.sin(t * 4 + j), eob((q - j * 0.15) / 0.25), rot=10 * math.sin(t * 3 + j))
        kt = word_t(vh, "kis", vh["start"] + 1.2)
        if t > kt - 0.1: paste_c(img, pill("KIS NE UTHA LIYA?!", 52, YEL, INK), W / 2, 260, eob((t - kt + 0.1) / 0.3), rot=2)

def sc_beach_moon(img, t, lt):
    (vn,) = L("beach_moon"); k = t - vn["start"]
    night_sky(img, t, 50, 7)
    d = ImageDraw.Draw(img)
    pt = word_t(vn, "paani", vn["start"] + 1.4)
    rise = 120 if t < pt else 120 - 95 * eo((t - pt) / 1.2)   # how high the water climbs: almost nothing without the moon
    lvl = 1060 - rise * (0.5 + 0.5 * math.sin(k * 1.6))
    d.rectangle([0, lvl, W, 1300], fill=(25, 60, 110))
    for x in range(-40, W, 120): d.arc([x + 30 * math.sin(t * 2), lvl - 10, x + 80 + 30 * math.sin(t * 2), lvl + 25], 200, 340, fill=(150, 190, 230), width=5)
    d.rectangle([0, 1300, W, H], fill=(150, 130, 100))
    # level pole
    d.rectangle([800, 760, 830, 1300], fill=(230, 230, 230), outline=INK, width=4)
    for j in range(8): d.line([(800, 800 + j * 60), (850, 800 + j * 60)], fill=RED if j < 3 else INK, width=6)
    draw_char(img, "H", 330, 1140, t, "shock" if t > pt else "n", 0.8, arms=(-20, 20))
    paste_c(img, pill("SAMANDAR", 48, WHITE, INK), W / 2, 260, eob(k / 0.3), rot=-2)
    if t > pt - 0.1:
        stamp(img, "PAANI BOHAT KAM CHADHA!", W / 2, 440, t - pt + 0.1, RED, -4, 80)
        paste_c(img, emoji("🌊", 100), 900, 640, eob((t - pt) / 0.25))
    ct = word_t(vn, "chand", vn["end"] - 1.4)
    if t > ct - 0.1:
        q = t - ct + 0.1
        paste_c(img, pill("PAANI KO CHAND KHEENCHTA HAI", 40, YEL, INK), W / 2, 620, eob(q / 0.3), rot=2)
        ghost_ring(img, 560, 800, 70, t); paste_c(img, emoji("❌", 80), 560, 800, eob((q - 0.2) / 0.25))

def sc_bulb_moon(img, t, lt):
    vn, vl, b = L("bulb_moon")
    night_sky(img, t, 40, 8); dark(img, 20)
    d = ImageDraw.Draw(img); d.rectangle([0, 1250, W, H], fill=(70, 60, 70))
    bt = word_t(vn, "bulb", vn["end"] - 1.2)
    up = 0 if t < bt - 0.3 else eo((t - bt + 0.3) / 0.6)
    bulb_pole(img, 700, int(1150 - 750 * up), t, up)
    if t < vl["start"]:
        draw_char(img, "L", 480, 1060, t, "det", 0.9, arms=(-150, -60))
        draw_char(img, "H", 160, 1100, t, "n", 0.72, arms=(-20, 20))
        if up > 0.9: stamp(img, "BULB = CHAND?!", W / 2, 260, t - bt - 0.4, YEL, -5, 100)
    else:
        q = t - vl["start"]
        paste_c(img, chand_sign(), 430, 760, eob(q / 0.3), rot=-4)
        draw_char(img, "L", 430, 1060, t, "happy", 0.9, arms=(-150, 30), laugh=True)
        for j, (who, x) in enumerate((("A", 880), ("B", 1010))):
            draw_char(img, who, x, 1110, t, "happy", 0.62, arms=(-20, 20))
        if t > b["start"]:
            k = t - b["start"]
            stamp(img, "Rs 10!", W / 2, 260, k, GRN, -6, 120); shake(img, t, b["start"], 16, 0.35)
            for j in range(3): paste_c(img, notes_img(10, 200), 200 + j * 200, 560 - 120 * eo((k - j * 0.1) / 0.5), eob((k - j * 0.1) / 0.2), rot=-10 + j * 10)

def sc_twist_moon(img, t, lt):
    (vn,) = L("twist_moon")
    night_sky(img, t, 70, 5); roof_floor(img)
    wt = word_t(vn, "chand", vn["start"] + 1.2)
    back = t > wt - 0.1
    if back:
        q = (t - wt + 0.1) / 0.5
        moon_disc(img, 760, 420, 150 * min(1, eob(q)), min(1, q))
    for who, x, sc_ in (("A", 170, 0.7), ("H", 470, 0.9), ("L", 900, 0.72)):
        draw_char(img, who, x, 1080 if who != "H" else 1060, t, "happy" if back else "n", sc_, arms=(-150, 150) if back else (-20, 20), laugh=back)
    if back: stamp(img, "CHAND WAPIS!", W / 2, 260, t - wt + 0.1, GRN, -5, 110)
    lt_ = word_t(vn, "lekin", vn["end"] - 1.6)
    if t > lt_ - 0.1:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(120 * eo((t - lt_) / 0.4)))))
        paste_c(img, glow_text("LEKIN…", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), W / 2, 640, eob((t - lt_ + 0.1) / 0.25), rot=-3)

def sc_likes_moon(img, t, lt):
    vn, vh, b = L("likes_moon")
    img.alpha_composite(grad((20, 20, 50), (60, 40, 110))); sky_stars(img, t, 30)
    k = t - vn["start"]
    ht = word_t(vn, "hazaar", vn["end"] - 0.8)
    n = int(10000 * eo(max(0, (t - vn["start"] - 0.6) / max(0.5, ht - vn["start"] - 0.6))))
    paste_c(img, post_card("bulb", n), 290, 640, 0.85 * eob(k / 0.3), rot=-4)
    if t > ht - 0.1: stamp(img, "10,000 LIKES!", 290, 275, t - ht + 0.1, RED, -6, 66)
    if t >= vh["start"]:
        q = t - vh["start"]
        paste_c(img, post_card("moon", 2), 790, 660, 0.85 * eob(q / 0.3), rot=4)
        st = word_t(vh, "sirf", vh["end"] - 1.0)
        if t > st - 0.1: stamp(img, "SIRF 2!", 790, 285, t - st + 0.1, RED, 6, 72)
    if t < b["start"]:
        draw_char(img, "H", 540, 1230, t, "shock" if t > ht else "n", 0.7, arms=(-20, 20))
    else:
        q = t - b["start"]
        draw_char(img, "L", 280, 1230, t, "happy", 0.68, arms=(-150, 150), laugh=True)
        draw_char(img, "H", 780, 1230, t, "sad", 0.7, arms=(-20, 20)); tears(img, 772, 1200, q, 30)
        shake(img, t, b["start"], 20, 0.4)
        paste_c(img, emoji("😂", 100), 540, 1000, eob(q / 0.25)); paste_c(img, emoji("😭", 100), 1000, 1000, eob((q - 0.05) / 0.25))

def sc_truth_moon(img, t, lt):
    (v1,) = L("truth_moon"); k = t - v1["start"]
    night_sky(img, t, 50, 9); moon_disc(img, 860, 300, 90)
    paste_c(img, card11(), W / 2, 760, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    dt = word_t(v1, "24", v1["end"] - 1.4)
    if t > dt - 0.1: paste_c(img, pill("CHHAT PE ZAROOR DEKHNA!", 44, GRN, WHITE), 680, 1150, eob((t - dt + 0.1) / 0.3), rot=3)

def sc_end_moon(img, t, lt):
    night_sky(img, t, 60, 5); roof_floor(img); moon_disc(img, 780, 400, 130)
    draw_char(img, "H", 360, 1060, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)


# ======================= EPISODE 12: Friction Gayab (10 second bina ragad; the classic "what if friction disappeared" - only a story)
def char_rot(img, who, x, y, t, mood="shock", sc=0.9, arms=(-150, 150), rot=0.0, hold=None, laugh=False):
    """draw_char, tilted by rot degrees around the feet (for slipping / sliding)."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_char(lay, who, x, y, t, mood, sc, arms=arms, hold=hold, laugh=laugh)
    if abs(rot) > 0.1: lay = lay.rotate(rot, Image.BICUBIC, center=(x, y + 380 * sc))
    img.alpha_composite(lay)
def ice_shine(img, y0, t, a=1.0):
    """slippery shiny floor: white streaks sliding sideways."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    d.rectangle([0, y0, W, H], fill=(190, 230, 255, int(80 * a)))
    for j in range(9):
        x = ((j * 173 + t * 420) % (W + 400)) - 200; y = y0 + 40 + (j * 61) % (H - y0 - 80)
        d.line([(x, y), (x + 160 + 40 * (j % 3), y)], fill=(255, 255, 255, int(200 * a)), width=8)
    img.alpha_composite(lay)
def speed_lines(img, y, t, n=6, col=(255, 255, 255), x0=0, x1=W):
    d = ImageDraw.Draw(img)
    for j in range(n):
        x = x0 + ((j * 211 + t * 900) % max(1, (x1 - x0))); yy = y + (j - n / 2) * 34
        d.line([(x, yy), (x - 140, yy)], fill=col, width=7)
def belan_img():
    im = Image.new("RGBA", (380, 70), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([60, 8, 320, 62], radius=26, fill=(215, 170, 110), outline=INK, width=6)
    for x0 in (4, 316): d.rounded_rectangle([x0, 22, x0 + 60, 48], radius=12, fill=(180, 130, 80), outline=INK, width=5)
    return im
def stars_dizzy(img, x, y, t, n=4):
    for j in range(n):
        a = t * 5 + j / n * 2 * math.pi
        paste_c(img, emoji("⭐", 54), x + math.cos(a) * 90, y + math.sin(a) * 26, 1.0)
@lru_cache(None)
def card12():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "SACH KYA HAI?", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "FRICTION GAYAB?", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((400, 310), "SIRF KAHANI!", font=fnt("Anton-Regular.ttf", 90), fill=GRN, anchor="mm")
    d.text((400, 440), "ISI RAGAD SE:", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "HUM CHALTE HAIN • BRAKE LAGTI HAI", font=fnt("Poppins-Black.ttf", 36), fill=(60, 120, 255), anchor="mm")
    return im

def sc_hook_fric(img, t, lt):
    (v0,) = L("hook_fric")
    img.alpha_composite(bg_street("day")); ice_shine(img, 1300, t)
    ft = word_t(v0, "friction", v0["start"] + 1.4)
    k = max(0.0, t - ft + 0.2)
    x = 300 + 420 * eio(k / 2.4)
    speed_lines(img, 1150, t, 5, WHITE, 0, max(1, int(x) - 150)) if k > 0 else None
    char_rot(img, "H", x, 1010, t, "shock", 0.92, (-160, 160), rot=-18 * eo(k / 0.4) + 4 * math.sin(t * 6) * (k > 0))
    for j, (e, y0) in enumerate((("🩴", 1360), ("⚽", 1420), ("🧃", 1480))):
        paste_c(img, emoji(e, 100), (120 + j * 300 + 600 * k) % (W + 200) - 100, y0, 1.0, rot=k * 200 * (j % 2))
    shake(img, t, 0.0, 18, 0.5)
    if t > ft - 0.1:
        stamp(img, "FRICTION GAYAB!", W / 2, 300, t - ft + 0.1, RED, -6, 104); shake(img, t, ft, 20, 0.4)
        paste_c(img, emoji("😱", 120), 860, 620, eob((t - ft) / 0.25), rot=10 * math.sin(t * 4))
    st = word_t(v0, "10", v0["end"] - 1.3)
    if t > st - 0.1: paste_c(img, pill("SIRF 10 SECOND!", 56, YEL, INK), W / 2, 460, eob((t - st + 0.1) / 0.25), rot=-3)

def sc_slip_fric(img, t, lt):
    vn, vh = L("slip_fric")
    img.alpha_composite(bg_room("day")); ice_shine(img, 1250, t, 0.8)
    pt = word_t(vn, "phisal", vn["start"] + 2.0)
    paste_c(img, pill("FRICTION = RAGAD", 48, WHITE, (60, 120, 255)), W / 2, 260, eob((t - vn["start"]) / 0.3), rot=-2)
    if t < pt - 0.15:
        k = t - vn["start"]
        char_rot(img, "H", 330 + 40 * eo(k / 1.0), 1010, t, "happy", 0.92, (-30, 40), rot=0)
    elif t < vh["start"]:
        q = t - pt + 0.15
        x = 370 + 360 * eo(q / 1.6)
        char_rot(img, "H", x, 1010, t, "shock", 0.92, (-160, 160), rot=28 * eo(q / 0.3) + 4 * math.sin(t * 7))
        speed_lines(img, 1200, t, 4, WHITE, 0, max(1, int(x) - 200))
        stamp(img, "PHISAL GAYA!", W / 2, 420, q, RED, -5, 110); shake(img, t, pt, 18, 0.4)
        nt = word_t(vn, "naamumkin", vn["end"] - 0.8)
        if t > nt - 0.1: paste_c(img, pill("CHALNA NAAMUMKIN!", 48, YEL, INK), W / 2, 580, eob((t - nt + 0.1) / 0.3), rot=3)
    else:
        q = t - vh["start"]
        lying(img, "H", 700 - 300 * eo(q / 1.6) * 0 + 40 * math.sin(t * 2), 1330, t, "shock", 0.62, arms=(-150, 150))
        paste_c(img, emoji("🧊", 120), 220, 900, eob(q / 0.25), rot=8 * math.sin(t * 3))
        paste_c(img, pill("FARSH YA BARAF?!", 54, WHITE, INK), W / 2, 440, eob((q - 0.2) / 0.3), rot=-2)

def sc_kitchen_fric(img, t, lt):
    vn, va = L("kitchen_fric")
    img.alpha_composite(bg_room("eve"))
    d = ImageDraw.Draw(img); d.rectangle([60, 1080, 460, 1300], fill=(150, 100, 70), outline=INK, width=7)
    pt = word_t(vn, "phisla", vn["start"] + 2.2); ht = word_t(vn, "sar", vn["end"] - 0.5)
    hit = t > ht - 0.05
    if t < va["start"]:
        draw_char(img, "A", 260, 1000, t, "shock" if t > pt else "det", 0.9, arms=(-20, -150) if t < pt else (-150, 150))
        draw_char(img, "H", 820, 1010, t, "sad" if hit else "n", 0.88, arms=(-20, 20))
        if t < pt - 0.1: paste_c(img, belan_img(), 340, 760, 0.8, rot=10)
        elif not hit:
            q = (t - pt + 0.1) / max(0.4, ht - pt)
            paste_c(img, belan_img(), lerp(340, 820, q), lerp(760, 700, q) - 220 * math.sin(math.pi * q), 0.8, rot=q * 720)
            if t > pt - 0.1: stamp(img, "BELAN PHISLA!", W / 2, 300, t - pt + 0.1, RED, -5, 100)
        else:
            q = t - ht + 0.05
            paste_c(img, belan_img(), 820, 720 + 520 * eo(q / 0.4), 0.8, rot=40 + q * 300)
            stamp(img, "TUNNN!", W / 2, 300, q, RED, -6, 140); shake(img, t, ht, 24, 0.45)
            stars_dizzy(img, 820, 700, t)
    else:
        q = t - va["start"]
        draw_char(img, "A", 260, 1000, t, "happy", 0.9, arms=(-150, 150), laugh=True)
        draw_char(img, "H", 820, 1010, t, "sad", 0.88, arms=(-20, -160))
        paste_c(img, belan_img(), 720, 1380, 0.8, rot=8)
        stars_dizzy(img, 820, 700, t)
        paste_c(img, emoji("🤷‍♀️", 110), 470, 620, eob(q / 0.25), rot=6 * math.sin(t * 3))
        paste_c(img, pill("ASAL MUJRIM: NO RAGAD", 44, YEL, INK), W / 2, 300, eob((q - 0.6) / 0.3), rot=-2)

def sc_bike_fric(img, t, lt):
    vn, vl, b = L("bike_fric")
    img.alpha_composite(bg_street("day")); ice_shine(img, 1300, t, 0.7)
    k = t - vn["start"]
    bk = word_t(vn, "brake", vn["start"] + 2.0); rt = word_t(vn, "ruki", vn["end"] - 0.8)
    draw_char(img, "H", 900, 1030, t, "shock" if t > rt else "n", 0.7, arms=(-150, 150) if t > rt else (-20, 20))
    if t < b["start"]:
        bx = -250 + 700 * eo(min(1, k / 2.0)) + 90 * max(0, t - bk)   # keeps sliding after the brake
        bx = min(bx, 640)
        paste_c(img, bike_img(), bx, 1220, 0.72, rot=-3 * (t > bk))
        draw_char(img, "L", bx - 10, 960, t, "shock" if t > bk else "happy", 0.78, arms=(-150, 150) if t > vl["start"] else (-40, 40))
        if t > bk: speed_lines(img, 1160, t, 5, WHITE, 0, max(1, int(bx) - 300))
        if t > bk - 0.1: paste_c(img, pill("BRAKE BHI RAGAD SE LAGTI HAI", 40, WHITE, (60, 120, 255)), W / 2, 460, eob((t - bk + 0.1) / 0.3), rot=2)
        if t > rt - 0.1: stamp(img, "RUKI HI NAHI!", W / 2, 300, t - rt + 0.1, RED, -5, 110)
    else:
        q = t - b["start"]
        bx = 640 + 1100 * eio(q / 0.7)
        paste_c(img, bike_img(), bx, 1220, 0.72, rot=-5)
        draw_char(img, "L", bx - 10, 960, t, "shock", 0.78, arms=(-160, 160))
        speed_lines(img, 1160, t, 7, WHITE, 0, max(1, min(W, int(bx) - 300)))
        stamp(img, "WHOOOSH!", W / 2, 300, q, (240, 150, 30), -6, 130)
        paste_c(img, emoji("💨", 130), max(120, bx - 420), 1180, eob(q / 0.2))

def sc_twist_fric(img, t, lt):
    (vn,) = L("twist_fric")
    img.alpha_composite(bg_street("day"))
    wt = word_t(vn, "ragad", vn["start"] + 1.2)
    back = t > wt - 0.1
    if not back:
        ice_shine(img, 1300, t)
        paste_c(img, glow_text("10", "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), 820, 640, eob((t - vn["start"]) / 0.25), rot=-6)
    for who, x, sc_ in (("A", 170, 0.7), ("H", 480, 0.9), ("L", 880, 0.72)):
        char_rot(img, who, x, 1080 if who != "H" else 1010, t, "happy" if back else "shock", sc_,
                 (-150, 150), rot=0 if back else 10 * math.sin(t * 5 + x), laugh=back)
    if back: stamp(img, "RAGAD WAPIS!", W / 2, 300, t - wt + 0.1, GRN, -5, 110)
    lt_ = word_t(vn, "lekin", vn["end"] - 1.6)
    if t > lt_ - 0.1:
        img.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, int(120 * eo((t - lt_) / 0.4)))))
        paste_c(img, glow_text("LEKIN…", "Anton-Regular.ttf", 160, YEL, (230, 60, 70)), W / 2, 640, eob((t - lt_ + 0.1) / 0.25), rot=-3)

def sc_naara_fric(img, t, lt):
    vn, vh, b = L("naara_fric")
    img.alpha_composite(bg_room("day"))
    nt = word_t(vn, "naara", vn["start"] + 0.6); kt = word_t(vn, "khul", vn["end"] - 1.0)
    if t < vh["start"]:
        draw_char(img, "H", 540, 1010, t, "shock" if t > kt else "n", 0.95, arms=(25, -25) if t > kt else (-20, 20))
        if t > nt - 0.1: paste_c(img, pill("HAMID KA NAARA…", 50, WHITE, INK), W / 2, 280, eob((t - nt + 0.1) / 0.3), rot=-2)
        if t > kt - 0.1:
            stamp(img, "KHUL GAYA!", W / 2, 440, t - kt + 0.1, RED, -6, 120); shake(img, t, kt, 18, 0.4)
            paste_c(img, emoji("😳", 120), 880, 760, eob((t - kt) / 0.25), rot=8 * math.sin(t * 4))
            paste_c(img, pill("GAANTH BHI RAGAD SE BANDHTI HAI", 38, YEL, INK), W / 2, 600, eob((t - kt - 0.4) / 0.3), rot=2)
    elif t < b["start"]:
        q = t - vh["start"]
        draw_char(img, "H", 600, 1010, t, "shock", 0.95, arms=(25, -25))
        paste_c(img, emoji("🙈", 110), 330, 620, eob(q / 0.25), rot=6 * math.sin(t * 3))
        paste_c(img, pill("AMMI! RASSI DO!", 56, RED, WHITE), W / 2, 300, eob((q - 0.1) / 0.3), rot=2)
    else:
        q = t - b["start"]
        for who, x, sc_ in (("A", 170, 0.72), ("L", 900, 0.72)):
            draw_char(img, who, x, 1060, t, "happy", sc_, arms=(-150, 150), laugh=True)
        draw_char(img, "H", 540, 1010, t, "sad", 0.92, arms=(25, -25))
        stamp(img, "HAHAHA!", W / 2, 300, q, (240, 150, 30), -6, 120); shake(img, t, b["start"], 18, 0.35)
        for j in range(4): paste_c(img, emoji("😂", 90), 200 + j * 230, 560 + 30 * math.sin(t * 6 + j), eob((q - j * 0.06) / 0.2))

def sc_truth_fric(img, t, lt):
    (v1,) = L("truth_fric"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, card12(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    st = word_t(v1, "kahani", v1["end"] - 0.8)
    if t > st - 0.1: stamp(img, "AISA NAHI HOGA!", W / 2, 300, t - st + 0.1, GRN, -6, 100)

def sc_end_fric(img, t, lt):
    img.alpha_composite(bg_street("day"))
    draw_char(img, "H", 360, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)

# ======================= EPISODE 13: Awaaz Gayab (10 second bina awaaz; sound travels as waves in air - in space there is no sound; only a story)
def waves(img, x, y, t, a=1.0, col=(255, 255, 255), side=1, n=3, sc=1.0):
    """sound waves: arcs going out from (x, y) towards side (+1 right / -1 left)."""
    if a <= 0.02: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j in range(n):
        q = (t * 1.6 + j / n) % 1; r = (40 + q * 150) * sc
        box = [x - r, y - r, x + r, y + r]
        d.arc(box, -40 if side > 0 else 140, 40 if side > 0 else 220, fill=col + (int(255 * a * (1 - q)),), width=int(12 * sc))
    img.alpha_composite(lay)
def mute_badge(img, x, y, k, size=150):
    paste_c(img, emoji("🔇", size), x, y, eob(k / 0.25) * (1 + 0.05 * math.sin(k * 9)), rot=-6)
def dots_bubble(img, x, y, t, k, tail="left"):
    """speech bubble with only '. . .' - words without sound."""
    n = 1 + int(t * 4) % 3
    paste_c(img, bubble([(" • " * n + "   " * (3 - n), INK), ("(KOI AWAAZ NAHI)", (150, 150, 160))], 40, tail=tail), x, y, eob(k / 0.25))
def burst_ring(img, x, y, q, col=(255, 210, 40)):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j in range(3):
        r = 80 + (q * 900 + j * 160) % 700
        d.ellipse([x - r, y - r, x + r, y + r], outline=col + (int(200 * max(0, 1 - r / 800)),), width=14)
    img.alpha_composite(lay)
@lru_cache(None)
def card13():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "SACH KYA HAI?", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "AWAAZ = HAWA KI", font=fnt("Anton-Regular.ttf", 84), fill=INK, anchor="mm")
    d.text((400, 310), "LEHREIN", font=fnt("Anton-Regular.ttf", 90), fill=(60, 120, 255), anchor="mm")
    d.text((400, 440), "SPACE MEIN HAWA NAHI…", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "ISI LIYE AWAAZ BHI NAHI", font=fnt("Poppins-Black.ttf", 46), fill=GRN, anchor="mm")
    return im

def sc_hook_snd(img, t, lt):
    (v0,) = L("hook_snd")
    img.alpha_composite(bg_street("day"))
    gt = word_t(v0, "awaaz", v0["start"] + 1.3)
    gone = t > gt - 0.1
    draw_char(img, "L", 830, 1060, t, "shock" if gone else "happy", 0.72, arms=(-150, 150) if gone else (-40, 40), laugh=True)
    draw_char(img, "H", 330, 1010, t, "shock", 0.95, arms=(-160, 160) if gone else (-20, 20))
    if not gone:
        waves(img, 720, 860, t, 1.0, (255, 210, 40), -1, 3, 1.2)
        paste_c(img, pill("SHOR… SHOR… SHOR!", 52, WHITE, INK), W / 2, 460, eob((t - 0.05) / 0.2), rot=3)
        shake(img, t, 0.0, 18, 0.5)
    else:
        q = t - gt + 0.1
        img.alpha_composite(Image.new("RGBA", (W, H), (10, 10, 30, int(70 * eo(q / 0.3)))))
        stamp(img, "AWAAZ GAYAB!", W / 2, 300, q, RED, -6, 110); shake(img, t, gt, 20, 0.4)
        mute_badge(img, 820, 640, q - 0.1)
        dots_bubble(img, 700, 820, t, q - 0.2, "right")
    st = word_t(v0, "10", v0["end"] - 1.3)
    if t > st - 0.1: paste_c(img, pill("SIRF 10 SECOND!", 56, YEL, INK), W / 2, 470, eob((t - st + 0.1) / 0.25), rot=-3)

def sc_scold_snd(img, t, lt):
    (vn,) = L("scold_snd"); k = t - vn["start"]
    img.alpha_composite(bg_room("day"))
    draw_char(img, "A", 270, 1000, t, "det", 0.9, arms=(-150, -40 + 30 * math.sin(t * 6)), laugh=True)   # mouth moving: daant, without sound
    lt_ = word_t(vn, "lekin", vn["start"] + 1.8)
    happy = t > lt_ - 0.1
    draw_char(img, "H", 800, 1020, t, "happy" if happy else "sad", 0.88, arms=(-20, 20))
    dots_bubble(img, 400, 640, t, k, "left")
    if happy:
        q = t - lt_ + 0.1
        mute_badge(img, 880, 620, q, 120)
        stamp(img, "EK LAFZ BHI NAHI!", W / 2, 300, q, RED, -5, 96)
        paste_c(img, emoji("😌", 110), 950, 820, eob((q - 0.5) / 0.25), rot=6 * math.sin(t * 3))
    else:
        paste_c(img, pill("AMMI KI DAANT…", 52, WHITE, INK), W / 2, 300, eob(k / 0.3), rot=-2)

def sc_cooker_snd(img, t, lt):
    (vn,) = L("cooker_snd"); k = t - vn["start"]
    img.alpha_composite(bg_room("eve"))
    d = ImageDraw.Draw(img); d.rectangle([300, 1080, 780, 1300], fill=(150, 100, 70), outline=INK, width=7)
    gas_stove(img, 540, 1020, t, 1.0, 1)
    jig = 6 * math.sin(t * 30)
    paste_c(img, cooker_img(), 540 + jig, 930, 0.9, rot=jig * 0.4)
    st = word_t(vn, "seeti", vn["start"] + 1.8)
    if t > st - 0.1:
        for j in range(5): steam(img, 540 + jig, 820 - j * 20, t + j * 0.3, 3, 1.3)
        paste_c(img, pill("SEETI… BINA AWAAZ!", 48, YEL, INK), W / 2, 470, eob((t - st + 0.1) / 0.3), rot=2)
        mute_badge(img, 800, 700, t - st, 110)
    draw_char(img, "H", 900, 1030, t, "n", 0.72, arms=(-20, 20))
    pt = word_t(vn, "pata", vn["end"] - 1.0)
    if t > pt - 0.1:
        stamp(img, "PATA HI NAHI CHALA!", W / 2, 300, t - pt + 0.1, RED, -5, 92)
        paste_c(img, emoji("🤷", 100), 960, 760, eob((t - pt) / 0.25))
    else:
        paste_c(img, pill("KITCHEN", 48, WHITE, INK), W / 2, 300, eob(k / 0.3), rot=-2)

def sc_bike_snd(img, t, lt):
    vn, b = L("bike_snd"); k = t - vn["start"]
    img.alpha_composite(bg_street("day"))
    ht = word_t(vn, "horn", vn["start"] + 1.8); kt = word_t(vn, "khamosh", vn["end"] - 0.6)
    bx = -250 + 650 * eo(min(1, k / 1.8))
    if t < b["start"]:
        draw_char(img, "H", 860, 1030, t, "n", 0.72, arms=(-20, 20))          # walking on, doesn't hear a thing
        paste_c(img, bike_img(), bx, 1220, 0.72)
        pressing = t > ht - 0.1
        draw_char(img, "L", bx - 10, 960, t, "det" if pressing else "happy", 0.78, arms=(-60, -120) if pressing else (-40, 40))
        if pressing:
            q = t - ht + 0.1
            paste_c(img, pill("PEEP PEEP!!", 54, YEL, INK), bx + 120, 640, eob(q / 0.25), rot=-4 + 3 * math.sin(t * 20))
            waves(img, bx + 200, 900, t, 0.25, (255, 210, 40), 1, 3, 1.1)
            mute_badge(img, bx + 340, 820, q - 0.3, 110)
        if t > kt - 0.1: stamp(img, "SAB KHAMOSH!", W / 2, 300, t - kt + 0.1, RED, -5, 110)
    else:
        q = t - b["start"]
        draw_char(img, "H", 860, 1030, t, "n", 0.72, arms=(-20, 20))
        paste_c(img, bike_img(), bx, 1220, 0.72)
        draw_char(img, "L", bx - 10, 960, t, "sad", 0.78, arms=(-160, 160))
        paste_c(img, emoji("🤐", 130), W / 2, 560, eob(q / 0.25), rot=8 * math.sin(t * 4))
        paste_c(img, pill("HORN BHI CHUP!", 54, WHITE, INK), W / 2, 300, eob((q - 0.1) / 0.25), rot=-2)

def sc_twist_snd(img, t, lt):
    vn, va, vh, b = L("twist_snd")
    img.alpha_composite(bg_room("day"))
    wt = word_t(vn, "awaaz", vn["start"] + 1.2); et = word_t(vn, "ek", vn["end"] - 0.6)
    if t < va["start"]:
        back = t > wt - 0.1
        if not back:
            paste_c(img, glow_text("10", "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), 820, 640, eob((t - vn["start"]) / 0.25), rot=-6)
        draw_char(img, "A", 250, 1010, t, "det", 0.85, arms=(-150, -40), laugh=True)
        draw_char(img, "H", 800, 1020, t, "shock" if t > et else "happy", 0.88, arms=(-160, 160) if t > et else (-20, 20))
        if back: stamp(img, "AWAAZ WAPIS!", W / 2, 300, t - wt + 0.1, GRN, -5, 110)
        if t > et - 0.1:
            q = t - et + 0.1
            burst_ring(img, W / 2, 900, q); shake(img, t, et, 26, 0.6)
            for j, (e, x, y) in enumerate((("📢", 170, 560), ("💨", 900, 520), ("🔔", 540, 640), ("📯", 300, 760), ("😱", 900, 760))):
                paste_c(img, emoji(e, 110), x, y + 15 * math.sin(t * 9 + j), eob((q - j * 0.08) / 0.2), rot=12 * math.sin(t * 7 + j))
            paste_c(img, pill("SAB EK SAATH!", 56, RED, WHITE), W / 2, 460, eob((q - 0.2) / 0.25), rot=-3)
    elif t < vh["start"]:
        q = t - va["start"]
        draw_char(img, "A", 270, 1000, t, "det", 0.92, arms=(-150, -30))
        draw_char(img, "H", 800, 1020, t, "shock", 0.88, arms=(-160, 160))
        waves(img, 470, 760, t, 1.0, (230, 60, 70), 1, 3, 1.3)
        stamp(img, "10 SECOND SE!", W / 2, 300, q, RED, -5, 110); shake(img, t, va["start"], 16, 0.4)
    elif t < b["start"]:
        q = t - vh["start"]
        draw_char(img, "A", 270, 1000, t, "det", 0.92, arms=(-20, 20))
        draw_char(img, "H", 800, 1020, t, "happy", 0.88, arms=(-20, 110))
        paste_c(img, emoji("😌", 120), 960, 760, eob(q / 0.25))
        paste_c(img, pill("BOHAT SUKOON THA!", 54, YEL, INK), W / 2, 300, eob((q - 0.2) / 0.3), rot=2)
        paste_c(img, emoji("😡", 120), 250, 620, eob((q - 0.6) / 0.25), rot=6 * math.sin(t * 5))
    else:
        q = t - b["start"]
        draw_char(img, "A", 420, 1000, t, "det", 0.92, arms=(-150, 120))
        draw_char(img, "H", 760, 1040, t, "sad", 0.86, arms=(-160, -20))
        stamp(img, "KAAN PAKDA!", W / 2, 300, q, (240, 150, 30), -6, 120); shake(img, t, b["start"], 20, 0.4)
        paste_c(img, emoji("👂", 110), 680, 760, eob((q - 0.05) / 0.2), rot=-15)
        paste_c(img, emoji("😂", 100), 950, 560, eob((q - 0.2) / 0.2))

def sc_truth_snd(img, t, lt):
    (v1,) = L("truth_snd"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, card13(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    waves(img, 380, 1100, t, 0.8, (120, 200, 255), 1, 3, 0.9)
    st = word_t(v1, "kahani", v1["end"] - 0.8)
    if t > st - 0.1: stamp(img, "SIRF KAHANI!", W / 2, 300, t - st + 0.1, GRN, -6, 100)

def sc_end_snd(img, t, lt):
    img.alpha_composite(bg_street("day"))
    draw_char(img, "H", 360, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)


# ======================= EPISODE 14: Paani Gayab (10 second bina paani; ~70% of Earth's surface is covered by water - only a story)
WAT = (60, 150, 230)
def tap_img(on=0.0):
    """wall tap (nal) with an optional water stream (on 0..1)."""
    im = Image.new("RGBA", (260, 520), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle([0, 30, 150, 80], fill=(170, 175, 185), outline=INK, width=6)
    d.rounded_rectangle([120, 20, 200, 120], radius=16, fill=(190, 195, 205), outline=INK, width=6)
    d.rectangle([140, 0, 180, 30], fill=(230, 60, 70), outline=INK, width=5)
    if on > 0.02:
        a = int(230 * on); d.rectangle([146, 120, 174, 120 + int(400 * on)], fill=WAT + (a,))
        for j in range(4): d.line([(150 + j * 6, 130), (150 + j * 6, 110 + int(390 * on))], fill=(200, 235, 255, a), width=2)
    return im
def foam(img, x, y, sc, t, a=1.0):
    """soap foam on the head (x, y = draw_char anchor)."""
    if a <= 0.02: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j in range(9):
        fx = x + (j - 4) * 30 * sc; fy = y - 150 * sc - 25 * sc * math.cos((j - 4) / 4 * 1.4) + 4 * math.sin(t * 3 + j)
        r = (34 + 8 * (j % 3)) * sc
        d.ellipse([fx - r, fy - r, fx + r, fy + r], fill=(255, 255, 255, int(240 * a)), outline=(170, 200, 230, int(255 * a)), width=4)
    img.alpha_composite(lay)
def drops(img, x0, x1, y0, t, n=10, a=1.0, fall=1.0, seed=4):
    rs = np.random.default_rng(seed)
    for j in range(n):
        x = rs.uniform(x0, x1); sp = rs.uniform(500, 900)
        y = y0 + ((t * sp * fall + rs.uniform(0, 600)) % 600)
        paste_c(img, emoji("💧", 60), x, y, 0.8 * a)
def splash(img, x, y, q):
    """big water dump from above: column + splash ring."""
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    top = -200 + 1400 * eo(q / 0.35)
    d.rectangle([x - 230, -10, x + 230, min(y, top)], fill=WAT + (int(210 * max(0, 1 - q / 1.6)),))
    if q > 0.3:
        r = 120 + 500 * eo((q - 0.3) / 0.8); al = int(220 * max(0, 1 - (q - 0.3) / 1.2))
        d.ellipse([x - r, y - r * 0.35, x + r, y + r * 0.35], outline=(180, 225, 255, al), width=22)
    img.alpha_composite(lay)
    if q > 0.3:
        for j in range(7):
            a_ = -math.pi * (0.1 + 0.8 * j / 6); s = 420 * eo((q - 0.3) / 0.6)
            paste_c(img, emoji("💦", 80), x + math.cos(a_) * s, y + math.sin(a_) * s * 0.7, max(0, 1 - (q - 0.3) / 1.4))
def boat_img():
    im = Image.new("RGBA", (520, 360), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.polygon([(10, 230), (510, 230), (430, 340), (80, 340)], fill=(200, 90, 60), outline=INK)
    d.line([(10, 230), (510, 230)], fill=INK, width=8); d.rectangle([80, 262, 440, 278], fill=(250, 220, 120))
    d.rectangle([250, 10, 266, 232], fill=(120, 80, 50), outline=INK, width=4)
    d.polygon([(270, 20), (270, 200), (430, 200)], fill=(250, 250, 245), outline=INK)
    return im
@lru_cache(None)
def card14():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "SACH KYA HAI?", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "ZAMEEN KA ~70%", font=fnt("Anton-Regular.ttf", 90), fill=INK, anchor="mm")
    d.text((400, 310), "PAANI SE DHAKA", font=fnt("Anton-Regular.ttf", 84), fill=(60, 120, 255), anchor="mm")
    d.text((400, 440), "PAANI GAYAB NAHI HOTA…", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "YEH SIRF KAHANI HAI!", font=fnt("Poppins-Black.ttf", 50), fill=GRN, anchor="mm")
    return im

def sc_hook_wat(img, t, lt):
    (v0,) = L("hook_wat")
    img.alpha_composite(bg_street("day"))
    gt = word_t(v0, "paani", v0["start"] + 1.3)
    gone = t > gt - 0.1
    paste_c(img, cup_img(), 700, 980, 1.6)
    if not gone:
        drops(img, 0, W, 300, t, 12, 1.0)
        paste_c(img, pill("BARISH… NAL… SAMANDAR…", 46, WHITE, WAT), W / 2, 470, eob((t - 0.05) / 0.2), rot=3)
        shake(img, t, 0.0, 18, 0.5)
    else:
        q = t - gt + 0.1
        img.alpha_composite(Image.new("RGBA", (W, H), (60, 40, 10, int(60 * eo(q / 0.3)))))
        stamp(img, "PAANI GAYAB!", W / 2, 300, q, RED, -6, 110); shake(img, t, gt, 20, 0.4)
        paste_c(img, emoji("💧", 130), 830, 640, eob(q / 0.2) * max(0, 1 - q / 0.6)); paste_c(img, emoji("❌", 120), 830, 640, eob((q - 0.3) / 0.25))
        paste_c(img, pill("CUP KHAALI!", 48, YEL, INK), 720, 820, eob((q - 0.3) / 0.25), rot=4)
    draw_char(img, "H", 320, 1010, t, "shock", 0.95, arms=(-160, 160) if gone else (-20, 20))
    st = word_t(v0, "10", v0["end"] - 1.3)
    if t > st - 0.1: paste_c(img, pill("SIRF 10 SECOND!", 56, YEL, INK), W / 2, 470, eob((t - st + 0.1) / 0.25), rot=-3)

def sc_bath_wat(img, t, lt):
    (vn,) = L("bath_wat"); k = t - vn["start"]
    img.alpha_composite(bg_room("day"))
    d = ImageDraw.Draw(img)
    for yy in range(300, 1300, 120):
        for xx in range(0, W, 120): d.rectangle([xx, yy, xx + 116, yy + 116], outline=(90, 170, 165), width=3)   # tiles
    paste_c(img, tap_img(0), 900, 960, 1.0)
    kt = word_t(vn, "khola", vn["start"] + 2.6); ht = word_t(vn, "hawa", vn["end"] - 0.7)
    sat = word_t(vn, "saabun", vn["start"] + 1.0)
    draw_char(img, "H", 420, 1010, t, "shock" if t > ht - 0.1 else ("happy" if t < kt else "n"), 0.92,
              arms=(-150, -120) if t < kt else (-20, 120))
    foam(img, 420, 1010, 0.92, t, eo((t - sat + 0.2) / 0.4) if t > sat - 0.2 else 0)
    paste_c(img, emoji("🧼", 90), 200, 720, eob((k - 0.2) / 0.25), rot=15 * math.sin(t * 6))
    if t > kt - 0.1:
        q = t - kt + 0.1
        paste_c(img, pill("NAL KHOLA…", 48, WHITE, INK), W / 2, 300, eob(q / 0.25) * (t < ht - 0.1), rot=-2)
        for j in range(3): paste_c(img, emoji("💨", 80), 955, 1100 + j * 60 + 50 * ((t * 2 + j / 3) % 1), 0.9)
    if t > ht - 0.1:
        q = t - ht + 0.1
        stamp(img, "SIRF HAWA!", W / 2, 300, q, RED, -5, 120); shake(img, t, ht, 18, 0.4)
        paste_c(img, emoji("😳", 110), 640, 560, eob((q - 0.1) / 0.25), rot=8 * math.sin(t * 4))

def sc_chai_wat(img, t, lt):
    (vn,) = L("chai_wat"); k = t - vn["start"]
    img.alpha_composite(bg_room("eve"))
    d = ImageDraw.Draw(img); d.rectangle([60, 1080, 520, 1300], fill=(150, 100, 70), outline=INK, width=7)
    gt = word_t(vn, "gayab", vn["start"] + 2.6); pt = word_t(vn, "patti", vn["end"] - 0.8)
    gone = t > gt - 0.1
    draw_char(img, "A", 280, 1000, t, "shock" if gone else "happy", 0.9, arms=(-150, 150) if gone else (-20, -120))
    draw_char(img, "H", 840, 1020, t, "shock" if gone else "happy", 0.86, arms=(-20, 110), hold=None)
    cx, cy = 540, 1030
    paste_c(img, cup_img(), cx, cy, 1.5)
    if not gone:
        steam(img, cx, cy - 90, t, 3, 1.0)
        paste_c(img, pill("AMMI KI CHAI", 50, WHITE, INK), W / 2, 300, eob(k / 0.3), rot=-2)
    else:
        q = t - gt + 0.1
        stamp(img, "CHAI GAYAB!", W / 2, 300, q, RED, -5, 110); shake(img, t, gt, 16, 0.4)
        paste_c(img, emoji("😱", 110), 280, 600, eob((q - 0.1) / 0.25))
    if t > pt - 0.1:
        q = t - pt + 0.1
        dd = ImageDraw.Draw(img)
        for j in range(14):
            px = cx - 60 + (j * 37) % 120; py = cy - 40 + (j * 23) % 30
            dd.ellipse([px - 7, py - 5, px + 7, py + 5], fill=(60, 35, 20))
        paste_c(img, pill("SIRF PATTI BACHI!", 50, YEL, INK), W / 2, 470, eob(q / 0.3), rot=3)
        paste_c(img, emoji("🍃", 90), cx + 160, cy - 140, eob((q - 0.2) / 0.25), rot=10 * math.sin(t * 3))

def sc_sea_wat(img, t, lt):
    vn, b = L("sea_wat"); k = t - vn["start"]
    img.alpha_composite(bg_street("day"))
    d = ImageDraw.Draw(img)
    st = word_t(vn, "samandar", vn["start"] + 2.0); rt = word_t(vn, "ret", vn["end"] - 1.2)
    drain = eo((t - st) / 1.0) if t > st else 0.0
    lvl = 900 + 400 * drain
    d.rectangle([0, 900, W, H], fill=(215, 185, 130))                          # sand (sea bed)
    for j in range(10): d.ellipse([60 + j * 105, 1350 + 30 * (j % 3), 100 + j * 105, 1370 + 30 * (j % 3)], fill=(190, 160, 110))
    if lvl < 1300:
        d.rectangle([0, lvl, W, 1300], fill=(35, 110, 190))
        for x in range(-40, W, 120): d.arc([x + 30 * math.sin(t * 2), lvl - 10, x + 80 + 30 * math.sin(t * 2), lvl + 25], 200, 340, fill=(170, 210, 240), width=5)
    by = lvl - 150 if lvl < 1150 else 1150 - 150
    bob = 8 * math.sin(t * 3) * (1 - drain)
    paste_c(img, boat_img(), 560, by + bob, 0.95, rot=(-6 * drain if t < b["start"] else -10))
    draw_char(img, "L", 560, by - 190 + bob, t, "shock" if t > rt - 0.1 else "happy", 0.62, arms=(-150, 150) if t > rt - 0.1 else (-40, 40))
    paste_c(img, pill("SAMANDAR", 48, WHITE, INK), W / 2, 260, eob(k / 0.3) * (t < rt - 0.1), rot=-2)
    if t > rt - 0.1:
        q = t - rt + 0.1
        stamp(img, "RET PE KASHTI!", W / 2, 300, q, RED, -5, 110); shake(img, t, rt, 16, 0.4)
        paste_c(img, emoji("🐟", 100), 230, 1330, eob((q - 0.2) / 0.25), rot=20 * math.sin(t * 8))
        paste_c(img, emoji("❓", 70), 280, 1230, eob((q - 0.4) / 0.25))
    if t > b["start"]:
        q = t - b["start"]
        paste_c(img, emoji("🤦", 130), 880, 640, eob(q / 0.25), rot=6 * math.sin(t * 3))
        paste_c(img, pill("AB PEDAL MAARON?!", 50, YEL, INK), W / 2, 470, eob((q - 0.15) / 0.3), rot=3)

def sc_twist_wat(img, t, lt):
    vn, va, vh, b = L("twist_wat")
    img.alpha_composite(bg_room("day"))
    wt = word_t(vn, "paani", vn["start"] + 1.2); lt_ = word_t(vn, "lekin", vn["start"] + 2.0); st = word_t(vn, "seedha", vn["end"] - 1.4)
    hx, hy, hs = 560, 1010, 0.92
    wet = t > st + 0.25
    if t < va["start"]:
        back = t > wt - 0.1
        if not back:
            paste_c(img, glow_text("10", "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), 820, 640, eob((t - vn["start"]) / 0.25), rot=-6)
        draw_char(img, "H", hx, hy, t, "shock" if t > st else "happy", hs, arms=(-160, 160) if t > st else (-150, -120))
        foam(img, hx, hy, hs, t, 1.0 if not wet else max(0, 1 - (t - st - 0.25) / 0.3))
        if back and t < st - 0.1: stamp(img, "PAANI WAPIS!", W / 2, 300, t - wt + 0.1, GRN, -5, 110)
        if lt_ - 0.1 < t < st - 0.1:
            paste_c(img, pill("SAARA… EK SAATH!", 56, RED, WHITE), W / 2, 470, eob((t - lt_ + 0.1) / 0.25), rot=-3)
            paste_c(img, emoji("⬆️", 110), hx, 420, eob((t - lt_) / 0.25) * (1 + 0.1 * math.sin(t * 12)))
        if t > st - 0.1:
            q = t - st + 0.1
            splash(img, hx, hy + 330, q); shake(img, t, st, 28, 0.6)
            stamp(img, "SHARAAP!", W / 2, 300, q, (40, 120, 230), -6, 140)
            if q > 0.5:
                d = ImageDraw.Draw(img); d.rectangle([0, 1330, W, H], fill=WAT + (int(255 * eo((q - 0.5) / 0.4)),))
                drops(img, hx - 120, hx + 120, 700, t, 5, 1.0, 0.6)
    elif t < vh["start"]:
        q = t - va["start"]
        d = ImageDraw.Draw(img); d.rectangle([0, 1330, W, H], fill=WAT + (255,))
        draw_char(img, "A", 250, 1000, t, "det", 0.92, arms=(-150, -30))
        draw_char(img, "H", 760, 1010, t, "shock", 0.88, arms=(-160, 160))
        drops(img, 640, 880, 700, t, 5, 1.0, 0.6)
        stamp(img, "GHAR GEELA!", W / 2, 300, q, RED, -5, 110); shake(img, t, va["start"], 16, 0.4)
        paste_c(img, emoji("😡", 110), 250, 600, eob((q - 0.2) / 0.25))
    elif t < b["start"]:
        q = t - vh["start"]
        d = ImageDraw.Draw(img); d.rectangle([0, 1330, W, H], fill=WAT + (255,))
        draw_char(img, "A", 250, 1000, t, "det", 0.92, arms=(-20, 20))
        draw_char(img, "H", 760, 1010, t, "happy", 0.88, arms=(-20, 120))
        drops(img, 640, 880, 700, t, 4, 1.0, 0.6)
        paste_c(img, pill("SAABUN TOH UTAR GAYA!", 48, YEL, INK), W / 2, 300, eob((q - 0.2) / 0.3), rot=2)
        paste_c(img, emoji("😁", 110), 950, 600, eob(q / 0.25))
    else:
        q = t - b["start"]
        d = ImageDraw.Draw(img); d.rectangle([0, 1330, W, H], fill=WAT + (255,))
        draw_char(img, "A", 420, 1000, t, "det", 0.92, arms=(-150, 120))
        draw_char(img, "H", 760, 1040, t, "sad", 0.86, arms=(-160, -20))
        paste_c(img, emoji("🧹", 150), 900, 1180, eob(q / 0.25), rot=-20)
        stamp(img, "AB POOCHA LAGAO!", W / 2, 300, q, (240, 150, 30), -6, 100); shake(img, t, b["start"], 18, 0.4)
        paste_c(img, emoji("😂", 100), 950, 560, eob((q - 0.2) / 0.2))

def sc_truth_wat(img, t, lt):
    (v1,) = L("truth_wat"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    globe(img, 860, 1260, 180, t, dark=0.2)
    paste_c(img, card14(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    st = word_t(v1, "kahani", v1["end"] - 0.8)
    if t > st - 0.1: stamp(img, "SIRF KAHANI!", W / 2, 300, t - st + 0.1, GRN, -6, 100)

def sc_end_wat(img, t, lt):
    img.alpha_composite(bg_street("day"))
    draw_char(img, "H", 360, 1000, t, "happy", 0.92, arms=(-20, 110), hold=hold_cup)


# ======================= EPISODE 15: Rang Gayab (10 second bina rang)
PINK = (255, 95, 170)
def gray(img, a=1.0):
    """drain the colour from everything drawn so far (captions/HUD are drawn later, so they stay readable)."""
    if a <= 0.01: return
    g = ImageOps.grayscale(img.convert("RGB")).convert("RGBA")
    img.paste(Image.blend(img, g, min(1.0, a)) if a < 1 else g)
def dupatta(img, x, y, sc, t, a=1.0, col=PINK):
    """Ammi's dupatta draped over a draw_char head (x, y = draw_char anchor)."""
    if a <= 0.02: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay); sw = 3 * math.sin(t * 2.5)
    c = col + (int(255 * a),); o = INK + (int(255 * a),)
    for side in (-1, 1):
        d.polygon([(x + side * 100 * sc, y - 150 * sc), (x + side * 150 * sc, y - 40 * sc), (x + side * (185 * sc) + sw, y + 400 * sc),
                   (x + side * (95 * sc) + sw, y + 410 * sc), (x + side * 112 * sc, y - 20 * sc)], fill=c, outline=o)
        for j in range(5): d.ellipse([x + side * (100 + j * 18) * sc + sw - 7, y + 395 * sc - 7, x + side * (100 + j * 18) * sc + sw + 7, y + 395 * sc + 7], fill=(255, 210, 40, int(255 * a)))
    d.arc([x - 140 * sc, y - 245 * sc, x + 140 * sc, y + 40 * sc], 180, 360, fill=c, width=int(60 * sc))
    d.arc([x - 170 * sc, y - 275 * sc, x + 170 * sc, y + 70 * sc], 195, 345, fill=o, width=5)
    img.alpha_composite(lay)
def jar(img, x, y, label, col):
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([x - 70, y - 90, x + 70, y + 90], radius=22, fill=(235, 240, 245), outline=INK, width=6)
    d.rectangle([x - 60, y - 20, x + 60, y + 80], fill=col)
    d.rounded_rectangle([x - 78, y - 115, x + 78, y - 85], radius=8, fill=(150, 100, 70), outline=INK, width=5)
    paste_c(img, pill(label, 30, WHITE, INK), x, y - 150, 1.0)
def rainbow(img, cx, cy, r, a=1.0, w=34):
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j, c in enumerate(((230, 50, 60), (250, 140, 30), (250, 220, 40), (60, 190, 90), (50, 130, 240), (140, 70, 210))):
        rr = r - j * w
        d.arc([cx - rr, cy - rr, cx + rr, cy + rr], 180, 360, fill=c + (int(255 * a),), width=w + 2)
    img.alpha_composite(lay)
@lru_cache(None)
def card15():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "SACH KYA HAI?", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "RANG = ROSHNI", font=fnt("Anton-Regular.ttf", 96), fill=INK, anchor="mm")
    x = 70
    for ch, c in zip("SAFED ROSHNI MEIN SAARE RANG", [(230, 50, 60), (250, 140, 30), (220, 180, 20), (60, 170, 90), (50, 130, 240), (140, 70, 210)] * 6):
        f = fnt("Anton-Regular.ttf", 54); d.text((x, 320), ch, font=f, fill=c, anchor="lm"); x += d.textlength(ch, font=f)
    d.text((400, 440), "RANG GAYAB NAHI HOTE…", font=fnt("Poppins-Black.ttf", 44), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "YEH SIRF KAHANI HAI!", font=fnt("Poppins-Black.ttf", 50), fill=GRN, anchor="mm")
    return im

def sc_hook_rang(img, t, lt):
    (v0,) = L("hook_rang")
    img.alpha_composite(bg_street("day"))
    rainbow(img, W / 2, 900, 470, 1.0)
    gt = word_t(v0, "rang", v0["start"] + 1.6)
    draw_char(img, "H", 540, 1010, t, "shock" if t > gt else "happy", 0.95, arms=(-160, 160) if t > gt else (-20, 20))
    paste_c(img, emoji("🌸", 110), 180, 1240, 1.0); paste_c(img, emoji("🍎", 100), 900, 1240, 1.0)
    if t < gt - 0.1:
        paste_c(img, pill("LAAL • HARA • NEELA", 50, WHITE, INK), W / 2, 470, eob((t - 0.05) / 0.2), rot=3)
    gray(img, eo((t - gt + 0.1) / 0.3) if t > gt - 0.1 else 0)
    if t > gt - 0.1:
        q = t - gt + 0.1
        stamp(img, "RANG GAYAB!", W / 2, 300, q, RED, -6, 110); shake(img, t, gt, 20, 0.4)
        paste_c(img, emoji("🎨", 130), 860, 640, eob(q / 0.2) * max(0, 1 - q / 0.6)); paste_c(img, emoji("❌", 120), 860, 640, eob((q - 0.3) / 0.25))
    st = word_t(v0, "10", v0["end"] - 1.0)
    if t > st - 0.1: paste_c(img, pill("SIRF 10 SECOND!", 56, YEL, INK), W / 2, 470, eob((t - st + 0.1) / 0.25), rot=-3)

def sc_title_rang(img, t, lt):
    sc_title(img, t, lt); gray(img, 1.0)
    paste_c(img, pill(META.get("title_pill"), 54, RED, WHITE), W / 2, 780, eob((lt - 1.0) / 0.3) * (1 + 0.04 * math.sin(t * 8)), rot=2)
    paste_c(img, pill("BLACK & WHITE!", 50, WHITE, INK), W / 2, 300, eob((lt - 0.4) / 0.3), rot=-3)

def sc_kitchen_rang(img, t, lt):
    (vn,) = L("kitchen_rang"); k = t - vn["start"]
    img.alpha_composite(bg_room("eve"))
    d = ImageDraw.Draw(img); d.rectangle([330, 1060, 750, 1300], fill=(150, 100, 70), outline=INK, width=7)
    gas_stove(img, 540, 1000, t, 1.0, 1)
    ht = word_t(vn, "haldi", vn["start"] + 0.8); mt = word_t(vn, "mirch", vn["end"] - 1.0)
    jar(img, 420, 760, "HALDI?", (240, 190, 30)); jar(img, 660, 760, "MIRCH?", (210, 40, 40))
    draw_char(img, "A", 210, 1000, t, "happy" if t < mt else "n", 0.9, arms=(-20, -130))
    draw_char(img, "H", 890, 1040, t, "shock" if t > mt + 0.4 else "happy", 0.8, arms=(-20, 20) if t < mt else (-150, 150))
    gray(img, 1.0)
    if t > ht - 0.1 and t < mt - 0.1:
        paste_c(img, pill("DONO EK JAISE!", 50, WHITE, INK), W / 2, 300, eob((t - ht + 0.1) / 0.25), rot=-2)
        paste_c(img, emoji("🤔", 100), 210, 600, eob((t - ht) / 0.25))
    if t > mt - 0.1:
        q = t - mt + 0.1
        stamp(img, "LAAL MIRCH!", W / 2, 300, q, RED, -5, 110); shake(img, t, mt, 14, 0.4)
        paste_c(img, pill("HALWE MEIN!", 50, YEL, INK), W / 2, 450, eob((q - 0.2) / 0.25), rot=3)
        paste_c(img, emoji("🥵", 120), 890, 640, eob((q - 0.4) / 0.25), rot=8 * math.sin(t * 6))
        paste_c(img, emoji("🔥", 80), 960, 820, eob((q - 0.6) / 0.25))

def sc_signal_rang(img, t, lt):
    (vn,) = L("signal_rang"); k = t - vn["start"]
    img.alpha_composite(bg_street("day"))
    signal(img, 880, 560, red=True)
    qt = word_t(vn, "laal", vn["start"] + 1.4); dt_ = word_t(vn, "dharaam", vn["end"] - 0.7)
    crash = t > dt_ - 0.05
    bx = -200 + 640 * eo(min(1, k / 2.0)) if not crash else 440 + 150 * eo((t - dt_) / 0.25)
    ride_who(img, "L", bx, 1250, t, "happy" if t < qt else ("shock" if crash else "det"), 0.9, tilt=(-35 * eo((t - dt_) / 0.2) if crash else 0), bounce=not crash)
    gray(img, 1.0)
    if qt - 0.1 < t < dt_ - 0.1:
        paste_c(img, pill("LAAL? YA HARA?", 56, WHITE, INK), W / 2, 300, eob((t - qt + 0.1) / 0.25), rot=-3)
        paste_c(img, emoji("❓", 90), 880, 330, eob((t - qt) / 0.25) * (1 + 0.1 * math.sin(t * 10)))
        paste_c(img, emoji("🤷", 110), 300, 640, eob((t - qt - 0.6) / 0.25))
    if crash:
        q = t - dt_ + 0.05
        stamp(img, "DHARAAM!", W / 2, 300, q, RED, -6, 130); shake(img, t, dt_, 28, 0.5)
        paste_c(img, emoji("💥", 160), 700, 1060, eob(q / 0.15))
        stars_dizzy(img, bx - 60, 860, t)

def sc_twist_rang(img, t, lt):
    vn, vl, vh = L("twist_rang")
    img.alpha_composite(bg_street("day"))
    wt = word_t(vn, "rang", vn["start"] + 1.4); gt = word_t(vn, "gulabi", vn["end"] - 2.0)
    back = t > wt - 0.1
    hx, hy, hs = 380, 1010, 0.92
    if back: rainbow(img, W / 2, 700, 420, eo((t - wt + 0.1) / 0.4), 30)
    if t < vl["start"]:
        draw_char(img, "H", hx, hy, t, "happy" if t < gt else "shock", hs, arms=(-20, 20) if t < gt else (-160, 160))
        dupatta(img, hx, hy, hs, t)
        draw_char(img, "L", 830, 1020, t, "happy" if t < gt else "shock", 0.85, arms=(-20, 20))
        gray(img, 1.0 - eo((t - wt + 0.1) / 0.35) if back else 1.0)
        if not back:
            paste_c(img, glow_text("10", "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), 820, 640, eob((t - vn["start"]) / 0.25), rot=-6)
        elif t < gt - 0.1:
            stamp(img, "RANG WAPIS!", W / 2, 300, t - wt + 0.1, GRN, -5, 110)
            paste_c(img, emoji("🌈", 110), 860, 560, eob((t - wt) / 0.25))
        if t > gt - 0.1:
            q = t - gt + 0.1
            stamp(img, "GULABI DUPATTA!", W / 2, 300, q, PINK, -5, 100); shake(img, t, gt, 22, 0.5)
            paste_c(img, emoji("😳", 110), hx + 200, 640, eob((q - 0.2) / 0.25))
            paste_c(img, emoji("🤣", 110), 830, 640, eob((q - 0.4) / 0.25), rot=8 * math.sin(t * 6))
    elif t < vh["start"]:
        q = t - vl["start"]; ct = vl["start"] + 1.0
        draw_char(img, "H", hx, hy, t, "shock", hs, arms=(-160, 160)); dupatta(img, hx, hy, hs, t)
        draw_char(img, "L", 830, 1020, t, "happy", 0.85, arms=(-20, 110), hold=hold_phone, laugh=True)
        if t > ct - 0.05:
            fq = t - ct + 0.05
            img.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(230 * max(0, 1 - fq / 0.25)))))
            stamp(img, "KLIK!", W / 2, 300, fq, YEL, -5, 120)
            paste_c(img, pill("MOHALLA GROUP MEIN! 📲" if False else "SEEDHA MOHALLA GROUP MEIN!", 44, WHITE, INK), W / 2, 450, eob((fq - 0.4) / 0.3), rot=2)
            for j in range(3): paste_c(img, emoji("😂", 80), 700 + j * 110, 640 - 30 * j, eob((fq - 0.7 - j * 0.15) / 0.2))
        else:
            paste_c(img, pill("FOTO TOH BANTI HAI!", 50, YEL, INK), W / 2, 300, eob(q / 0.25), rot=-2)
    else:
        q = t - vh["start"]
        draw_char(img, "H", hx, hy, t, "det", hs, arms=(-150, 120)); dupatta(img, hx, hy, hs, t)
        draw_char(img, "L", 830, 1020, t, "happy", 0.85, arms=(-20, 110), hold=hold_phone, laugh=True)
        stamp(img, "DELETE KAR!", W / 2, 300, q, RED, -5, 120); shake(img, t, vh["start"], 16, 0.4)
        paste_c(img, emoji("😤", 110), hx + 200, 640, eob((q - 0.1) / 0.25))

def sc_truth_rang(img, t, lt):
    (v1,) = L("truth_rang"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    rainbow(img, 860, 1330, 220, 1.0, 22)
    paste_c(img, card15(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    st = word_t(v1, "kahani", v1["end"] - 0.8)
    if t > st - 0.1: stamp(img, "SIRF KAHANI!", W / 2, 300, t - st + 0.1, GRN, -6, 100)

def sc_end_rang(img, t, lt):
    img.alpha_composite(bg_street("day")); rainbow(img, W / 2, 700, 420, 1.0, 30)
    draw_char(img, "H", 360, 1000, t, "sad", 0.92, arms=(-20, 20)); dupatta(img, 360, 1000, 0.92, t)


# ======================= EPISODE 16: Waqt Ruk Gaya (10 second ka freeze)
FT = 0.37   # frozen characters are drawn at this fixed time (no breathing, no blinking)
ICE = (120, 180, 255)
def freeze_tint(img, a=1.0):
    if a <= 0.01: return
    img.alpha_composite(Image.new("RGBA", (W, H), ICE + (int(55 * a),)))
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    for j in range(26):
        e = int(150 * a * (1 - j / 26)); d.rectangle([j * 6, j * 6, W - j * 6, H - j * 6], outline=(200, 230, 255, e), width=6)
    img.alpha_composite(lay)
def pause_icon(img, x, y, a=1.0, size=150):
    if a <= 0.02: return
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.ellipse([4, 4, size - 4, size - 4], fill=(255, 255, 255, 230), outline=INK, width=8)
    bw = size * 0.13; d.rectangle([size * 0.32, size * 0.27, size * 0.32 + bw, size * 0.73], fill=INK)
    d.rectangle([size * 0.68 - bw, size * 0.27, size * 0.68, size * 0.73], fill=INK)
    paste_c(img, im, x, y, a)
@lru_cache(None)
def samosa16():
    s = Image.new("RGBA", (130, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.polygon([(6, 112), (65, 6), (124, 112)], fill=(220, 160, 70)); d.line([(6, 112), (65, 6), (124, 112), (6, 112)], fill=INK, width=6)
    return s
@lru_cache(None)
def half_samosa16():
    s = Image.new("RGBA", (130, 120), (0, 0, 0, 0)); d = ImageDraw.Draw(s)
    d.polygon([(6, 112), (65, 6), (95, 60), (80, 75), (100, 90), (88, 112)], fill=(220, 160, 70))
    d.line([(88, 112), (6, 112), (65, 6), (95, 60)], fill=INK, width=6)
    return s
@lru_cache(None)
def marker16():
    im = Image.new("RGBA", (60, 240), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([8, 40, 52, 230], radius=10, fill=(30, 30, 40), outline=INK, width=5)
    d.rectangle([12, 110, 48, 150], fill=WHITE); d.polygon([(16, 40), (44, 40), (34, 6), (26, 6)], fill=(20, 20, 20), outline=INK)
    return im
def hold_marker(img, x, y, sc): paste_c(img, marker16(), x + 160 * sc, y + 130 * sc, sc * 0.8, rot=-35)
def hold_half16(img, x, y, sc): paste_c(img, half_samosa16(), x - 150 * sc, y + 150 * sc, sc * 1.1, rot=10)
def samosa_mouth(img, x, y, sc): paste_c(img, samosa16(), x + 125 * sc, y - 10 * sc, sc * 1.0, rot=-25)
def mooch(img, x, y, sc, prog=1.0):
    """handlebar moustache drawn on a face (x, y = draw_char anchor), revealed left -> right."""
    if prog <= 0.02: return
    lay = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(lay)
    cx, cy = x, y - 70 * sc + 34 * sc; w = 88 * sc
    for side in (-1, 1):
        d.arc([cx + (side - 1) * w / 2 * 1.0 - (0 if side < 0 else 0), cy - 20 * sc, cx + (side + 1) * w / 2, cy + 30 * sc], 180, 360, fill=INK, width=int(22 * sc))
        d.ellipse([cx + side * w - 14 * sc, cy - 22 * sc, cx + side * w + 14 * sc, cy + 6 * sc], outline=INK, width=int(9 * sc))
    m = Image.new("L", (W, H), 0); ImageDraw.Draw(m).rectangle([0, 0, cx - w * 1.3 + 2.6 * w * prog, H], fill=255)
    out = Image.new("RGBA", (W, H), (0, 0, 0, 0)); out.paste(lay, (0, 0), m); img.alpha_composite(out)
def frozen_props(img, t, a=1.0):
    """things stopped mid-air: birds, a cricket ball, a water drop."""
    paste_c(img, emoji("🐦", 90), 200, 380, a, rot=-10); paste_c(img, emoji("🐦", 70), 330, 330, a, rot=8)
    paste_c(img, emoji("🏏", 90), 900, 760, a, rot=30); d = ImageDraw.Draw(img)
    d.ellipse([820, 640, 860, 680], fill=(220, 40, 50), outline=INK, width=4)
@lru_cache(None)
def card16():
    im = Image.new("RGBA", (800, 600), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([0, 0, 799, 599], radius=32, fill=(252, 250, 245), outline=INK, width=8)
    d.rounded_rectangle([0, 0, 799, 120], radius=32, fill=INK); d.rectangle([0, 80, 799, 120], fill=INK)
    d.text((400, 62), "SACH KYA HAI?", font=fnt("Anton-Regular.ttf", 60), fill=WHITE, anchor="mm")
    d.text((400, 210), "WAQT KABHI", font=fnt("Anton-Regular.ttf", 96), fill=INK, anchor="mm")
    d.text((400, 320), "NAHI RUKTA", font=fnt("Anton-Regular.ttf", 96), fill=(60, 120, 255), anchor="mm")
    d.text((400, 440), "PAUSE BUTTON SIRF PHONE MEIN…", font=fnt("Poppins-Black.ttf", 38), fill=(120, 120, 130), anchor="mm")
    d.text((400, 520), "YEH SIRF KAHANI HAI!", font=fnt("Poppins-Black.ttf", 50), fill=GRN, anchor="mm")
    return im

def sc_hook_time(img, t, lt):
    (v0,) = L("hook_time")
    img.alpha_composite(bg_street("day"))
    ft = word_t(v0, "ruk", v0["start"] + 1.4); frozen = t > ft - 0.1
    te = min(t, ft - 0.1)
    # before the freeze: birds fly, the ball flies, Bilal jumps
    bxo = 120 * ((te * 0.6) % 1)
    paste_c(img, emoji("🐦", 90), 120 + 300 * ((te * 0.3) % 1), 380 - 30 * math.sin(te * 6), 1.0, rot=-10)
    d = ImageDraw.Draw(img); bx = 700 + 160 * math.sin(te * 3); by = 600 - 120 * abs(math.sin(te * 3))
    d.ellipse([bx - 20, by - 20, bx + 20, by + 20], fill=(220, 40, 50), outline=INK, width=4)
    jy = 1020 - 140 * abs(math.sin(te * 3.2))
    draw_char(img, "L", 790, jy, te if not frozen else ft, "happy", 0.85, arms=(-150, 150)); samosa_mouth(img, 790, jy, 0.85)
    draw_char(img, "H", 300, 1010, t, "shock" if frozen else "happy", 0.92, arms=(-160, 160) if frozen else (-20, 20))
    if not frozen:
        paste_c(img, pill("SAB CHAL RAHA THA…", 48, WHITE, INK), W / 2, 470, eob((t - 0.05) / 0.2), rot=3)
    else:
        q = t - ft + 0.1
        freeze_tint(img, eo(q / 0.25)); shake(img, t, ft, 20, 0.4)
        stamp(img, "WAQT RUK GAYA!", W / 2, 300, q, (40, 110, 230), -6, 104)
        pause_icon(img, 790, 560, eob((q - 0.1) / 0.25))
    st = word_t(v0, "10", v0["end"] - 0.8)
    if t > st - 0.1: paste_c(img, pill("SIRF 10 SECOND!", 56, YEL, INK), W / 2, 470, eob((t - st + 0.1) / 0.25), rot=-3)

def sc_title_time(img, t, lt):
    sc_title(img, t, lt); freeze_tint(img, 1.0)
    paste_c(img, pill(META.get("title_pill"), 54, RED, WHITE), W / 2, 780, eob((lt - 1.0) / 0.3) * (1 + 0.04 * math.sin(t * 8)), rot=2)
    paste_c(img, pill("SAB FREEZE… SIRF HAMID NAHI!", 44, WHITE, INK), W / 2, 300, eob((lt - 0.4) / 0.3), rot=-3)
    pause_icon(img, 900, 1300, 1.0, 130)

def sc_samosa_time(img, t, lt):
    (vn,) = L("samosa_time"); k = t - vn["start"]
    img.alpha_composite(bg_street("day")); frozen_props(img, t)
    kt = word_t(vn, "kha", vn["end"] - 0.8); mt = word_t(vn, "munh", vn["start"] + 1.2)
    eaten = t > kt - 0.1
    lx, ly = 760, 1000
    draw_char(img, "L", lx, ly, FT, "happy", 0.88, arms=(-20, -150))
    if not eaten: samosa_mouth(img, lx, ly, 0.88)
    hx = 160 + 330 * eo(min(1, k / 2.2))
    draw_char(img, "H", hx, 1010, t, "happy", 0.9, arms=(-20, 20) if not eaten else (-20, 20), hold=hold_half16 if eaten else None)
    freeze_tint(img, 1.0)
    if mt - 0.1 < t < kt - 0.1:
        paste_c(img, pill("1 INCH DOOR!", 50, YEL, INK), W / 2, 300, eob((t - mt + 0.1) / 0.25), rot=-2)
        paste_c(img, emoji("👀", 100), hx, 640, eob((t - mt) / 0.25))
    if eaten:
        q = t - kt + 0.1
        stamp(img, "GAP!", W / 2, 300, q, (240, 150, 30), -6, 140); shake(img, t, kt, 14, 0.35)
        paste_c(img, emoji("😋", 120), hx + 10, 620, eob((q - 0.2) / 0.25), rot=6 * math.sin(t * 5))

def sc_mooch_time(img, t, lt):
    (vn,) = L("mooch_time"); k = t - vn["start"]
    img.alpha_composite(bg_street("day")); frozen_props(img, t)
    mt = word_t(vn, "marker", vn["start"] + 0.3); dt_ = word_t(vn, "moonchh", vn["start"] + 1.5)
    lx, ly, ls = 700, 1000, 0.95
    draw_char(img, "L", lx, ly, FT, "happy", ls, arms=(-20, -150))
    prog = eo((t - dt_ + 0.2) / 1.0) if t > dt_ - 0.2 else 0
    mooch(img, lx, ly, ls, prog)
    draw_char(img, "H", 330, 1010, t, "happy", 0.9, arms=(-20, -95 + 25 * math.sin(t * 14) * (0 < prog < 1)), hold=hold_marker if t > mt - 0.1 else None)
    freeze_tint(img, 1.0)
    if t > mt - 0.1 and t < dt_ - 0.1:
        paste_c(img, pill("MARKER NIKALA…", 50, WHITE, INK), W / 2, 300, eob((t - mt + 0.1) / 0.25), rot=-2)
        paste_c(img, emoji("😈", 100), 330, 640, eob((t - mt) / 0.25))
    if t > dt_ - 0.1:
        q = t - dt_ + 0.1
        stamp(img, "MOONCHHEIN!", W / 2, 300, q, INK, -5, 116); shake(img, t, dt_, 12, 0.3)
        paste_c(img, pill("APNE BILAL KO TAG KARO!", 46, YEL, INK), W / 2, 450, eob((q - 0.5) / 0.3), rot=3)
        paste_c(img, emoji("🥸", 110), 960, 620, eob((q - 0.3) / 0.25), rot=8 * math.sin(t * 4))

def sc_twist_time(img, t, lt):
    vn, vl, vh = L("twist_time")
    img.alpha_composite(bg_street("day"))
    wt = word_t(vn, "waqt", vn["start"] + 1.0); mt = word_t(vn, "marker", vn["start"] + 2.2)
    back = t > wt - 0.1
    lx, ly, ls = 720, 1000, 0.95; hx = 330
    if t < vl["start"]:
        draw_char(img, "L", lx, ly, t if back else FT, "shock" if t > mt else ("happy" if back else "happy"), ls,
                  arms=(-20, -150) if not back else ((-160, 160) if t > mt else (-20, 20)))
        mooch(img, lx, ly, ls)
        draw_char(img, "H", hx, 1010, t, "shock" if t > mt - 0.1 else "happy", 0.9, arms=(-20, -95), hold=hold_marker)
        if not back:
            freeze_tint(img, 1.0)
            paste_c(img, glow_text("10", "Anton-Regular.ttf", 260, YEL, (230, 60, 70)), 820, 600, eob((t - vn["start"]) / 0.25), rot=-6)
        else:
            freeze_tint(img, 1 - eo((t - wt + 0.1) / 0.3))
            if t < mt - 0.1:
                stamp(img, "WAQT WAPIS!", W / 2, 300, t - wt + 0.1, GRN, -5, 110)
                paste_c(img, emoji("▶️", 110), 900, 560, eob((t - wt) / 0.25))
        if t > mt - 0.1:
            q = t - mt + 0.1
            stamp(img, "PAKDA GAYA!", W / 2, 300, q, RED, -5, 116); shake(img, t, mt + 0.3, 18, 0.4)
            ring = Image.new("RGBA", (260, 260), (0, 0, 0, 0)); ImageDraw.Draw(ring).ellipse([8, 8, 252, 252], outline=RED, width=14)
            paste_c(img, ring, hx + 150, 1130, eob((q - 0.2) / 0.25))
            paste_c(img, emoji("😳", 110), hx, 620, eob((q - 0.4) / 0.25))
    elif t < vh["start"]:
        q = t - vl["start"]
        draw_char(img, "L", lx, ly, t, "det", ls, arms=(-150, 120)); mooch(img, lx, ly, ls)
        draw_char(img, "H", hx, 1010, t, "shock", 0.9, arms=(-20, -95), hold=hold_marker)
        stamp(img, "MERA SAMOSA?!", W / 2, 300, q, RED, -5, 110); shake(img, t, vl["start"], 16, 0.4)
        paste_c(img, emoji("😡", 110), lx + 190, 620, eob((q - 0.1) / 0.25))
        if t > vl["start"] + 0.8: paste_c(img, emoji("🥸", 100), lx - 190, 640, eob((q - 0.8) / 0.25))
    else:
        q = t - vh["start"]
        draw_char(img, "L", lx, ly, t, "det", ls, arms=(-20, 20)); mooch(img, lx, ly, ls)
        draw_char(img, "H", hx, 1010, t, "happy", 0.9, arms=(-20, -95), hold=hold_marker)
        paste_c(img, pill("MAIN TOH YAHAN THA HI NAHI!", 46, YEL, INK), W / 2, 300, eob(q / 0.25), rot=-2)
        paste_c(img, emoji("😇", 120), hx, 620, eob((q - 0.1) / 0.25), rot=6 * math.sin(t * 4))
        paste_c(img, emoji("🤨", 100), lx + 190, 640, eob((q - 0.4) / 0.25))

def sc_truth_time(img, t, lt):
    (v1,) = L("truth_time"); k = t - v1["start"]
    img.alpha_composite(grad((20, 20, 50), (70, 40, 110))); sky_stars(img, t, 40)
    paste_c(img, emoji("⏰", 200), 860, 1290, 1.0, rot=8 * math.sin(t * 6))
    paste_c(img, card16(), W / 2, 740, 0.95 * eob(k / 0.3), rot=-2)
    draw_char(img, "H", 230, 1190, t, "happy", 0.7, arms=(-20, 20))
    st = word_t(v1, "kahani", v1["end"] - 0.8)
    if t > st - 0.1: stamp(img, "SIRF KAHANI!", W / 2, 300, t - st + 0.1, GRN, -6, 100)

def sc_end_time(img, t, lt):
    img.alpha_composite(bg_street("day"))
    draw_char(img, "L", 760, 1000, t, "det", 0.9, arms=(-20, 20)); mooch(img, 760, 1000, 0.9)
    draw_char(img, "H", 330, 1010, t, "happy", 0.9, arms=(-20, -95), hold=hold_marker)


WI_SC = {"hook_net": sc_hook_net, "title": sc_title, "room_net": sc_room_net, "shop_net": sc_shop_net, "city_net": sc_city_net,
         "roof_net": sc_roof_net, "back_net": sc_back_net,
         "hook_grav": sc_hook_grav, "room_grav": sc_room_grav, "street_grav": sc_street_grav, "sky_grav": sc_sky_grav,
         "fall_grav": sc_fall_grav, "truth_grav": sc_truth_grav,
         "hook_fut": sc_hook_fut, "meme_fut": sc_meme_fut, "room_fut": sc_room_fut, "exam_fut": sc_exam_fut, "twist_fut": sc_twist_fut,
         "truth_fut": sc_truth_fut,
         "hook_smog": sc_hook_smog, "fact_smog": sc_fact_smog, "roof_smog": sc_roof_smog, "street_smog": sc_street_smog,
         "night_smog": sc_night_smog, "twist_smog": sc_twist_smog, "end_smog": sc_end_smog,
         "hook_reel": sc_hook_reel, "scroll_reel": sc_scroll_reel, "street_reel": sc_street_reel, "home_reel": sc_home_reel,
         "twist_reel": sc_twist_reel, "truth_reel": sc_truth_reel, "end_reel": sc_end_reel,
         "hook_gas": sc_hook_gas, "bath_gas": sc_bath_gas, "kitchen_gas": sc_kitchen_gas, "street_gas": sc_street_gas,
         "night_gas": sc_night_gas, "twist_gas": sc_twist_gas, "truth_gas": sc_truth_gas, "end_gas": sc_end_gas,
         "hook_end": sc_hook_end, "ammi_end": sc_ammi_end, "bilal_end": sc_bilal_end, "spend_end": sc_spend_end,
         "night_end": sc_night_end, "twist_end": sc_twist_end, "truth_end": sc_truth_end, "end_end": sc_end_end,
         "hook_bij": sc_hook_bij, "phone_bij": sc_phone_bij, "cycle_bij": sc_cycle_bij, "roof_bij": sc_roof_bij,
         "twist_bij": sc_twist_bij, "truth_bij": sc_truth_bij, "end_bij": sc_end_bij,
         "hook_sun": sc_hook_sun, "bed_sun": sc_bed_sun, "street_sun": sc_street_sun, "cold_sun": sc_cold_sun,
         "twist_sun": sc_twist_sun, "truth_sun": sc_truth_sun, "end_sun": sc_end_sun,
         "hook_oxy": sc_hook_oxy, "kitchen_oxy": sc_kitchen_oxy, "street_oxy": sc_street_oxy, "ears_oxy": sc_ears_oxy,
         "twist_oxy": sc_twist_oxy, "truth_oxy": sc_truth_oxy, "end_oxy": sc_end_oxy,
         "hook_moon": sc_hook_moon, "roof_moon": sc_roof_moon, "beach_moon": sc_beach_moon, "bulb_moon": sc_bulb_moon,
         "twist_moon": sc_twist_moon, "likes_moon": sc_likes_moon, "truth_moon": sc_truth_moon, "end_moon": sc_end_moon,
         "hook_fric": sc_hook_fric, "slip_fric": sc_slip_fric, "kitchen_fric": sc_kitchen_fric, "bike_fric": sc_bike_fric,
         "twist_fric": sc_twist_fric, "naara_fric": sc_naara_fric, "truth_fric": sc_truth_fric, "end_fric": sc_end_fric,
         "hook_snd": sc_hook_snd, "scold_snd": sc_scold_snd, "cooker_snd": sc_cooker_snd, "bike_snd": sc_bike_snd,
         "twist_snd": sc_twist_snd, "truth_snd": sc_truth_snd, "end_snd": sc_end_snd,
         "hook_wat": sc_hook_wat, "bath_wat": sc_bath_wat, "chai_wat": sc_chai_wat, "sea_wat": sc_sea_wat,
         "twist_wat": sc_twist_wat, "truth_wat": sc_truth_wat, "end_wat": sc_end_wat,
         "hook_rang": sc_hook_rang, "title_rang": sc_title_rang, "kitchen_rang": sc_kitchen_rang, "signal_rang": sc_signal_rang,
         "twist_rang": sc_twist_rang, "truth_rang": sc_truth_rang, "end_rang": sc_end_rang,
         "hook_time": sc_hook_time, "title_time": sc_title_time, "samosa_time": sc_samosa_time, "mooch_time": sc_mooch_time,
         "twist_time": sc_twist_time, "truth_time": sc_truth_time, "end_time": sc_end_time}
SC.update(WI_SC)

exec(compile(_MAIN + _main, HR, "exec"), globals())
