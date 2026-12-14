"""Hamid series: timeline + lip-sync envelopes + free synthesized score/SFX mix.
Usage: hamid_audio.py <episode dir>"""
import json, subprocess, sys
import numpy as np

D = sys.argv[1]
SR = 48000; FPS = 30
lines = json.load(open(f"{D}/script.json"))
rng = np.random.default_rng(11)
import os
EARTH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sfx") + "/"  # free reusable SFX

def load(p, tempo=1.0):
    af = ["-af", f"atempo={tempo}"] if abs(tempo - 1) > 1e-3 else []
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", p] + af + ["-f", "f32le", "-ac", "1", "-ar", str(SR), "-"])
    return np.frombuffer(raw, dtype=np.float32).copy()

def trim(x, th=0.02):
    k = int(0.02 * SR); e = np.convolve(np.abs(x), np.ones(k) / k, mode="same")
    idx = np.where(e > th * e.max())[0] if e.max() > 0 else []
    if len(idx) == 0: return x
    return x[max(0, idx[0] - int(0.03 * SR)): min(len(x), idx[-1] + int(0.08 * SR))]

INTRO = 0.2
# Pacing (owner, 2026-11-14 + 2026-11-15 "reel sounds a bit slow, make it a little bit fast"):
# voices are sped up a little, gaps are tight and wordless beats are shortened + capped.
VOICE_TEMPO = 1.12 # speech speed-up (pitch kept) - applied to every voice line
GAP = 0.06         # silence after every line
SCENE_GAP = 0.1    # extra breath at a scene cut
BEAT_SCALE = 0.85  # every wordless beat is shortened by this factor ...
BEAT_MAX = 1.3     # ... and capped (s)
# Owner, 2026-11-18: "reels are getting slow and sloppy, some things are left without a voice - make it shorter but
# entertaining, no gaps". From Day 13 on: voice-led reels, 45-60 s, at most 4 wordless beats (never two in a row),
# each capped at 0.6 s, tighter scene cuts. The checks below stop the run if a script breaks these rules.
_DAY = json.load(open(f"{D}/meta.json")).get("day", 0) if os.path.exists(f"{D}/meta.json") else 0
VOICE_LED = _DAY >= 13
if VOICE_LED:
    BEAT_MAX = 0.6; SCENE_GAP = 0.04
# Story-telling pace (owner, 2026-12-14: "tell it like a story, sound human"): meta.json may set "voice_tempo", "gap" (s after
# every line) and "tail" (s held on the last frame) so a relaxed, personal narration isn't rushed. Defaults keep the old pace.
_M0 = json.load(open(f"{D}/meta.json")) if os.path.exists(f"{D}/meta.json") else {}
VOICE_TEMPO = float(_M0.get("voice_tempo", VOICE_TEMPO)); GAP = float(_M0.get("gap", GAP))
t = INTRO; tl = []; clips = []
prev_scene = None
for i, l in enumerate(lines):
    if l.get("mode") == "beat":   # wordless visual beat: silence of fixed length (music + SFX carry it)
        v = np.zeros(int(min(float(l.get("dur", 1.2)) * BEAT_SCALE, BEAT_MAX) * SR), np.float32)
    else:
        v = trim(load(f"{D}/v{i:02d}.wav", VOICE_TEMPO)); v = v / (np.abs(v).max() + 1e-9) * 0.9
    if prev_scene is not None and l["scene"] != prev_scene: t += SCENE_GAP   # breath between scenes
    d = len(v) / SR
    words = l["rom"].split() if l.get("mode") != "beat" else []
    wts = np.array([max(2, len(w.strip(".,!?…\""))) + 1.5 for w in words] or [1.0], float)
    cum = np.concatenate([[0], np.cumsum(wts)]) / wts.sum()
    rw = [{"w": w, "t": t + 0.03 + cum[k] * (d - 0.12)} for k, w in enumerate(words)]
    tl.append({**l, "start": t, "end": t + d, "words": rw})
    clips.append((t, v, l["who"], l.get("mode")))
    t += d + GAP; prev_scene = l["scene"]
TOTAL = t + float(_M0.get("tail", 0.8 if VOICE_LED else 1.2))
if VOICE_LED:
    _beats = [i for i, l in enumerate(lines) if l.get("mode") == "beat"]
    _errs = []
    if len(_beats) > 4: _errs.append(f"{len(_beats)} wordless beats (max 4)")
    if any(b + 1 in _beats for b in _beats): _errs.append("two wordless beats in a row")
    _mx = float(json.load(open(f"{D}/meta.json")).get("max_len", 62))   # longer reels (owner, 2026-12-05 sample): meta "max_len"
    _mn = float(json.load(open(f"{D}/meta.json")).get("min_len", 45))   # shorter reels (owner, 2026-12-05 growth: 30-45 s): meta "min_len"
    if not _mn <= TOTAL <= _mx: _errs.append(f"length {TOTAL:.1f} s (want {_mn:.0f}-{_mx:.0f} s)")
    _meta = json.load(open(f"{D}/meta.json"))
    if _DAY >= 15 and not (_meta.get("hook") or {}).get("text"):
        _errs.append('meta.json needs "hook": {"text", "emoji"} (cold-open hook, owner 2026-11-19)')
    if _errs: print("REEL RULES BROKEN (owner 2026-11-18):", "; ".join(_errs), "- rewrite script.json"); sys.exit(3)
# scene spans
scenes = []
for l in tl:
    if not scenes or scenes[-1]["scene"] != l["scene"]:
        scenes.append({"scene": l["scene"], "start": l["start"], "end": l["end"]})
    else:
        scenes[-1]["end"] = l["end"]
for k in range(len(scenes)):
    scenes[k]["vstart"] = 0 if k == 0 else (scenes[k - 1]["end"] + scenes[k]["start"]) / 2
    scenes[k]["vend"] = TOTAL if k == len(scenes) - 1 else (scenes[k]["end"] + scenes[k + 1]["start"]) / 2
json.dump({"total": TOTAL, "lines": tl, "scenes": scenes}, open(f"{D}/timeline.json", "w"), ensure_ascii=False, indent=1)

N = int(TOTAL * SR)
voice = np.zeros(N, np.float32); tracks = {}
for st, v, who, mode in clips:
    a = int(st * SR); m = min(len(v), N - a)
    voice[a:a + m] += v[:m]
    if mode == "talk":
        tracks.setdefault(who, np.zeros(N, np.float32))[a:a + m] += v[:m]
nf = int(TOTAL * FPS) + 1; hop = SR // FPS; envs = {}
for who, tr in tracks.items():
    e = np.array([np.sqrt(np.mean(tr[k * hop:(k + 1) * hop] ** 2)) if k * hop < N else 0 for k in range(nf)])
    nz = e[e > 0]
    envs[who] = np.clip(e / (np.percentile(nz, 95) + 1e-9), 0, 1.2) if len(nz) else e
np.savez(f"{D}/lipsync.npz", **envs)

def env(n, a=0.005, dcy=0.3):
    x = np.arange(n) / SR
    return (np.minimum(x / a, 1) * np.exp(-x / dcy)).astype(np.float32)
def add(buf, sig, at, g=1.0):
    st = int(at * SR)
    if st < 0: sig = sig[-st:]; st = 0
    if st >= len(buf): return
    m = min(len(sig), len(buf) - st); buf[st:st + m] += sig[:m] * g
def hz(m): return 440 * 2 ** ((m - 69) / 12)
def piano(f, length, dcy=1.2):
    n = int(length * SR); x = np.arange(n) / SR
    s = sum(a * np.sin(2 * np.pi * f * h * x + h) for h, a in [(1, 1), (2, 0.45), (3, 0.2), (4, 0.1), (5, 0.05)])
    return (s * env(n, 0.003, dcy) * np.exp(-x * 0.4)).astype(np.float32)
def pad(f, length):
    n = int(length * SR); x = np.arange(n) / SR
    s = sum(np.sin(2 * np.pi * f * dt * x) for dt in (0.997, 1.0, 1.004)) / 3
    a = np.minimum(x / 0.8, 1) * np.minimum((length - x) / 0.8, 1)
    return (s * np.clip(a, 0, 1)).astype(np.float32)
def kick():
    n = int(0.3 * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * np.cumsum(55 + 90 * np.exp(-x * 30)) / SR) * np.exp(-x * 10)).astype(np.float32)

# ---- score: A minor, 72 BPM; last scene lifts to C major with a soft beat
BPM = 72; beat = 60 / BPM; music = np.zeros(N, np.float32)
end_scene = next((s for s in scenes if s["scene"].startswith("end")), None)
lift_t = end_scene["vstart"] if end_scene else TOTAL
sad = [[57, 60, 64], [53, 57, 60], [48, 52, 55], [55, 59, 62]]       # Am F C G
hope = [[48, 52, 55], [55, 59, 62], [57, 60, 64], [53, 57, 60]]      # C G Am F
bars = int(TOTAL / (4 * beat)) + 1
for b in range(bars):
    t0 = INTRO * 0.5 + b * 4 * beat
    lifted = t0 >= lift_t - 0.1
    ch = (hope if lifted else sad)[b % 4]
    for m in ch: add(music, pad(hz(m - 12), 4 * beat), t0, 0.05)
    add(music, piano(hz(ch[0] - 12), 4 * beat, 2.0), t0, 0.22)
    arp = [ch[0], ch[1], ch[2], ch[1] + 12 if lifted else ch[1]]
    for k in range(8 if lifted else 4):
        step = beat / 2 if lifted else beat
        add(music, piano(hz(arp[k % 4] + 12), 1.4, 0.8), t0 + k * step, 0.12 if lifted else 0.10)
    if lifted:
        for k in range(4):
            add(music, kick(), t0 + k * beat, 0.35)

# ---- SFX
sfx = np.zeros(N, np.float32)
def noise(n_s, dcy):
    n = int(n_s * SR); s = rng.standard_normal(n).astype(np.float32)
    return s * env(n, 0.002, dcy)
def tear():
    n = int(0.9 * SR); s = rng.standard_normal(n).astype(np.float32)
    s = np.diff(s, prepend=0) * (0.5 + 0.5 * np.abs(np.sin(np.arange(n) / SR * 90)))
    return s * env(n, 0.01, 0.35) * 0.7
def crickets(len_s):
    n = int(len_s * SR); x = np.arange(n) / SR
    chirp = np.sin(2 * np.pi * 4400 * x) * (np.sin(2 * np.pi * 28 * x) > 0.3) * (np.sin(2 * np.pi * 0.9 * x) > 0.2)
    return (chirp * 0.035).astype(np.float32)
def try_load(p):
    try: return load(p)
    except Exception: return np.zeros(1, np.float32)
WHOOSH = try_load(EARTH + "sfx_whoosh.mp3"); CHIME = try_load(EARTH + "sfx_chime.mp3"); TICK = try_load(EARTH + "sfx_tick.mp3")
for s in scenes[1:]:
    add(sfx, WHOOSH, s["vstart"] - 0.2, 0.35)
for l in tl:
    if l["scene"] == "night" and "PLAN" in l["rom"]:
        add(sfx, tear(), l["start"] + 0.9, 0.8)
        pw = [w for w in l["words"] if w["w"].startswith("PLAN")]
        if pw: add(sfx, CHIME, pw[0]["t"], 0.6)
    if l["scene"] == "fees":
        for k in range(6): add(sfx, TICK, l["start"] + k * 0.5, 0.25)
    if l["scene"] == "burn":   # kettle sizzle + cup smash
        sz = rng.standard_normal(int(1.2 * SR)).astype(np.float32); sz = np.diff(sz, prepend=0) * env(len(sz), 0.02, 0.6) * 0.35
        add(sfx, sz, l["start"] + 0.5, 0.8)
        cw = [w for w in l["words"] if w["w"].lower().startswith("cup")]
        if cw: add(sfx, noise(0.5, 0.08), cw[0]["t"] + 0.1, 0.9); add(sfx, CHIME, cw[0]["t"] + 0.15, 0.25)
    if l["scene"] == "market" and l["who"] == "H":   # notes handed over
        for k in range(3): add(sfx, TICK, l["start"] + 0.4 + k * 1.2, 0.3)
    if l["scene"] == "dummy" and l["who"] == "H":   # box opens, phones tumble
        add(sfx, noise(0.25, 0.05), l["start"] + 0.8, 0.5)
        nw = [w for w in l["words"] if w["w"].lower().startswith("naqli")]
        if nw: add(sfx, kick(), nw[0]["t"], 0.7)
    if l["scene"] == "pay":   # coins counted
        for k in range(5): add(sfx, TICK, l["start"] + 0.3 + k * 0.22, 0.35)
def beep(f, n_s, g=1.0):
    n = int(n_s * SR); x = np.arange(n) / SR
    return (np.sin(2 * np.pi * f * x) * np.minimum(1, (n_s - x) / 0.01) * np.minimum(1, x / 0.005) * g).astype(np.float32)
def bark():
    n = int(0.22 * SR); x = np.arange(n) / SR; f = 520 - 900 * x
    s_ = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5 + rng.standard_normal(n) * 0.3
    return (s_ * env(n, 0.004, 0.08)).astype(np.float32)
def bell():
    n = int(0.9 * SR); x = np.arange(n) / SR
    return ((np.sin(2 * np.pi * 2350 * x) + 0.6 * np.sin(2 * np.pi * 3530 * x)) * np.exp(-x * 5)).astype(np.float32) * 0.5
def buzz(n_s):
    n = int(n_s * SR); x = np.arange(n) / SR
    return (np.sign(np.sin(2 * np.pi * 150 * x)) * ((x % 0.8) < 0.45) * 0.25).astype(np.float32)
def snore(n_s):
    n = int(n_s * SR); x = np.arange(n) / SR; s_ = rng.standard_normal(n).astype(np.float32)
    s_ = np.convolve(s_, np.ones(60) / 60, mode="same") * 4
    return (s_ * np.clip(np.sin(2 * np.pi * x / 2.2), 0, 1) ** 2 * 0.5).astype(np.float32)
SPN = {x["scene"]: x for x in scenes}
if "alarm" in SPN:
    a0 = SPN["alarm"]["vstart"]
    for k in range(10): add(sfx, beep(1900, 0.09, 0.5), a0 + 0.2 + k * 0.17)
    add(sfx, kick(), a0 + 2.0, 0.6)          # hand slaps the alarm
if "paper" in SPN:
    p0 = SPN["paper"]["vstart"]; add(sfx, bell(), p0 + 0.3, 0.7)
    for k in range(7): add(sfx, noise(0.12, 0.03), p0 + 0.9 + k * 0.55, 0.5)   # papers land
if "chain" in SPN:
    c0 = SPN["chain"]["vstart"]; add(sfx, noise(0.3, 0.06), c0 + 0.5, 0.9); add(sfx, kick(), c0 + 0.5, 0.8)
    run = [l for l in tl if l["scene"] == "chain"][-1]
    for k in range(5): add(sfx, bark(), run["start"] + 0.5 + k * 0.45, 0.6)
    add(sfx, CHIME, run["end"] - 0.9, 0.5)
if "late" in SPN:
    l0 = SPN["late"]["vstart"]
    for k in range(4): add(sfx, TICK, l0 + 0.2 + k * 0.35, 0.4)
    add(sfx, kick(), l0 + 1.4, 0.6)
    mont = [l for l in tl if l["scene"] == "late"][-1]
    for k in range(12): add(sfx, TICK, mont["start"] + k * 0.25, 0.3)
    add(sfx, CHIME, mont["end"] - 1.0, 0.5)
if "asleep" in SPN:
    s0 = SPN["asleep"]; add(sfx, snore(2.6), s0["vstart"] + 0.1, 0.7)
    sl = [l for l in tl if l["scene"] == "asleep"]
    add(sfx, kick(), sl[1]["start"] + 0.3, 0.8)
if "tuition" in SPN:
    tb = [l for l in tl if l["scene"] == "tuition"][-1]; add(sfx, snore(1.8), tb["start"] + 2.0, 0.4)
if "wake" in SPN:
    wb = [l for l in tl if l["scene"] == "wake"][-1]
    add(sfx, CHIME, wb["start"] + 0.3, 0.6)
    for k in range(3): add(sfx, TICK, wb["start"] + 1.6 + k * 0.2, 0.4)
if "end_call" in SPN:
    e0 = SPN["end_call"]["vstart"]; add(sfx, buzz(2.4), e0 + 0.3, 0.6)
    vl = [l for l in tl if l["scene"] == "end_call" and l.get("mode") != "beat"][0]
    add(sfx, beep(880, 0.12, 0.4), vl["end"] - 0.3); add(sfx, beep(440, 0.5, 0.4), vl["end"] - 0.1)
# ---- Day 5+: dead phone, loadshedding, run, shop generator, no balance, offer, Ammi
def hum(n_s, f=55):
    n = int(n_s * SR); x = np.arange(n) / SR
    return ((np.sin(2 * np.pi * f * x) + 0.5 * np.sin(2 * np.pi * 2 * f * x)) * (1 + 0.3 * np.sin(2 * np.pi * 7 * x)) * 0.25).astype(np.float32)
def sad_trombone():
    out = [beep(f, 0.32, 0.5) for f in (392, 370, 349)] + [beep(330, 0.9, 0.5)]
    return np.concatenate(out)
if "hook_dead" in SPN:
    h0 = SPN["hook_dead"]["vstart"]; add(sfx, buzz(1.4), h0 + 0.1, 0.5); add(sfx, beep(440, 0.5, 0.4), h0 + 1.6)
if "bijli" in SPN:
    bl = [l for l in tl if l["scene"] == "bijli"]; v = [l for l in bl if l.get("mode") != "beat"][0]
    add(sfx, kick(), bl[0]["start"] + 0.4, 0.4); add(sfx, CHIME, bl[0]["start"] + 0.7, 0.4)
    w = [x for x in v["words"] if x["w"].lower().startswith("bijli")]; off = w[0]["t"] if w else v["start"] + 1.2
    add(sfx, hum(off - bl[0]["start"] + 0.0, 50) * 0.6, bl[0]["start"], 0.5); add(sfx, kick(), off, 0.9); add(sfx, noise(0.2, 0.04), off, 0.6)
if "run" in SPN:
    r0 = SPN["run"]["vstart"]
    for k in range(int((SPN["run"]["vend"] - r0) / 0.3)): add(sfx, noise(0.05, 0.01), r0 + 0.1 + k * 0.3, 0.5)
if "bilal_door" in SPN:
    bd = [l for l in tl if l["scene"] == "bilal_door"]; add(sfx, kick(), SPN["bilal_door"]["vstart"] + 0.3, 0.5)
    add(sfx, sad_trombone(), bd[-1]["start"] + 0.1, 0.5)
if "shop" in SPN:
    s0 = SPN["shop"]; add(sfx, hum(s0["vend"] - s0["vstart"], 70), s0["vstart"], 0.35)
    mont = [l for l in tl if l["scene"] == "shop"][-1]
    for k in range(3): add(sfx, TICK, mont["start"] + 0.2 + k * 0.2, 0.4)
    for k in range(10): add(sfx, TICK, mont["start"] + 1.0 + k * 0.22, 0.25)
if "balance" in SPN:
    bv = [l for l in tl if l["scene"] == "balance"][0]
    add(sfx, CHIME, bv["start"] + 0.6, 0.5)
    for k in range(3): add(sfx, beep(425, 0.35, 0.35), bv["start"] + 1.2 + k * 0.6)
    w = [x for x in bv["words"] if x["w"].lower().startswith("balance")]; nb = w[0]["t"] if w else bv["end"] - 0.8
    add(sfx, sad_trombone(), nb + 0.2, 0.55)
if "stranger" in SPN:
    st = [l for l in tl if l["scene"] == "stranger"]; add(sfx, hum(SPN["stranger"]["vend"] - SPN["stranger"]["vstart"], 70), SPN["stranger"]["vstart"], 0.3)
    for k in range(2): add(sfx, TICK, st[0]["start"] + 0.6 + k * 0.25, 0.5)
    add(sfx, CHIME, st[1]["start"] + 1.0, 0.5)
if "callback" in SPN:
    cv = [l for l in tl if l["scene"] == "callback"][0]; add(sfx, CHIME, cv["start"] + 0.1, 0.7)
    w = [x for x in cv["words"] if x["w"].lower().startswith("karachi")]
    if w: add(sfx, kick(), w[0]["t"], 0.8); add(sfx, noise(0.4, 0.1), w[0]["t"], 0.4)
if "ticket" in SPN:
    tk = [l for l in tl if l["scene"] == "ticket"]
    for k in range(4): add(sfx, TICK, tk[0]["start"] + 0.3 + k * 0.3, 0.4)
    add(sfx, kick(), tk[2]["start"] - 0.2, 0.8); add(sfx, kick(), tk[3]["start"] + 0.1, 0.6)
# ---- Day 6+: Ammi, kabadi, potli, bus, station, guard whistle, mosquitoes, 8:40 alarm
def whistle(n_s=0.8):
    n = int(n_s * SR); x = np.arange(n) / SR; f = 2800 + 120 * np.sin(2 * np.pi * 30 * x)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, (n_s - x) / 0.05) * np.minimum(1, x / 0.01) * 0.4).astype(np.float32)
def mozzie(n_s):
    n = int(n_s * SR); x = np.arange(n) / SR; f = 600 + 40 * np.sin(2 * np.pi * 3 * x)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.7 * x)) * 0.06).astype(np.float32)
def engine(n_s):
    n = int(n_s * SR); x = np.arange(n) / SR; s_ = rng.standard_normal(n).astype(np.float32)
    s_ = np.convolve(s_, np.ones(200) / 200, mode="same") * 6
    return ((s_ + 0.4 * np.sin(2 * np.pi * 42 * x)) * 0.3).astype(np.float32)
for nm in ("hook_station", "floor"):
    if nm in SPN: add(sfx, mozzie(SPN[nm]["vend"] - SPN[nm]["vstart"]), SPN[nm]["vstart"], 0.8)
if "ammi" in SPN:
    am = [l for l in tl if l["scene"] == "ammi"]; add(sfx, kick(), am[0]["start"] + 0.1, 0.7); add(sfx, noise(0.3, 0.08), am[-1]["start"] + 0.6, 0.5)
if "kabadi" in SPN:
    kb = [l for l in tl if l["scene"] == "kabadi"]
    for k in range(4): add(sfx, TICK, kb[0]["start"] + 0.2 + k * 0.3, 0.35)
    add(sfx, sad_trombone(), kb[-1]["start"] + 0.2, 0.4)
if "potli" in SPN:
    pt = [l for l in tl if l["scene"] == "potli"]; add(sfx, noise(0.3, 0.1), pt[0]["start"] + 0.3, 0.4); add(sfx, CHIME, pt[-1]["start"] + 0.05, 0.7)
if "abbu_door" in SPN: add(sfx, CHIME, SPN["abbu_door"]["vstart"] + 1.0, 0.4)
if "bus" in SPN:
    b_ = SPN["bus"]; add(sfx, engine(b_["vend"] - b_["vstart"]), b_["vstart"], 0.7)
    for k in range(3): add(sfx, beep(330, 0.25, 0.4), b_["vstart"] + 0.3 + k * 0.32)
if "station" in SPN:
    st_ = [l for l in tl if l["scene"] == "station"]
    for k in range(5): add(sfx, TICK, st_[1]["start"] + 1.4 + k * 0.15, 0.4)
if "guard" in SPN:
    gv = [l for l in tl if l["scene"] == "guard" and l.get("mode") != "beat"][0]
    add(sfx, snore(1.6), SPN["guard"]["vstart"] + 0.1, 0.5); add(sfx, whistle(), gv["start"] + 0.1, 0.7); add(sfx, kick(), gv["end"] - 0.6, 0.7)
if "floor" in SPN:
    fl = [l for l in tl if l["scene"] == "floor"]; add(sfx, CHIME, fl[-1]["start"] + 0.1, 0.5)
if "morning" in SPN:
    mv = [l for l in tl if l["scene"] == "morning" and l.get("mode") != "beat"][0]
    for k in range(8): add(sfx, beep(1900, 0.09, 0.5), mv["start"] - 0.2 + k * 0.17)
    ml = [l for l in tl if l["scene"] == "morning"]
    for k in range(4): add(sfx, kick(), ml[-2]["start"] + k * 0.35, 0.5)
    add(sfx, kick(), ml[-1]["start"], 0.8)
# ---- Day 7+: rickshaw, kick-start, bike engine, traffic horns, buffalo, brake fail, crash, stairs, door, rating, dent
def moo():
    n = int(1.1 * SR); x = np.arange(n) / SR; f = 125 - 35 * x
    s_ = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3 + np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.5
    return (s_ * np.minimum(1, x / 0.15) * np.minimum(1, (1.1 - x) / 0.3) * 0.5).astype(np.float32)
def scrape(n_s):
    n = int(n_s * SR); s_ = rng.standard_normal(n).astype(np.float32); s_ = np.diff(s_, prepend=0)
    return (s_ * (0.5 + 0.5 * np.abs(np.sin(np.arange(n) / SR * 40))) * 0.25).astype(np.float32)
def LS_(nm): return [l for l in tl if l["scene"] == nm]
for nm, g in (("hook_bike", 0.8), ("traffic", 0.4), ("gali", 0.5), ("downhill", 0.9), ("delivery", 0.7)):
    if nm in SPN: add(sfx, engine(SPN[nm]["vend"] - SPN[nm]["vstart"]), SPN[nm]["vstart"], g)
if "hook_bike" in SPN: add(sfx, beep(2600, 0.3, 0.3), SPN["hook_bike"]["vstart"] + 1.7)
if "rickshaw" in SPN:
    rk = LS_("rickshaw"); add(sfx, beep(520, 0.18, 0.4), rk[0]["start"] + 0.5); add(sfx, beep(520, 0.18, 0.4), rk[0]["start"] + 0.75)
    add(sfx, engine(1.4), rk[-1]["start"] + 0.2, 0.6); add(sfx, sad_trombone(), rk[-1]["start"] + 0.5, 0.35)
if "ghafoor" in SPN:
    gf = LS_("ghafoor")
    for k in range(3): add(sfx, TICK, gf[-1]["start"] + 0.1 + k * 0.2, 0.4)
    for k in range(2): add(sfx, kick(), gf[-1]["start"] + 0.6 + k * 0.35, 0.7)
    add(sfx, engine(1.0), gf[-1]["start"] + 1.3, 0.6)
if "traffic" in SPN:
    tr = SPN["traffic"]
    for k in range(int((tr["vend"] - tr["vstart"]) / 0.43)): add(sfx, beep([440, 520, 380][k % 3], 0.2, 0.35), tr["vstart"] + 0.2 + k * 0.43)
if "gali" in SPN:
    gl = LS_("gali"); add(sfx, moo(), gl[0]["start"] + 1.3, 0.8); add(sfx, moo(), gl[1]["start"] + 0.3, 0.6)
if "downhill" in SPN:
    dh = LS_("downhill"); dv = [l for l in dh if l.get("mode") != "beat"][0]
    w = [x for x in dv["words"] if x["w"].lower().startswith("brake")]; bt = w[0]["t"] if w else dv["start"] + 1.0
    add(sfx, beep(2400, 0.15, 0.25), bt); add(sfx, TICK, bt + 0.3, 0.5); add(sfx, TICK, bt + 0.5, 0.5)
    add(sfx, noise(1.6, 0.9) * 0.4, dh[-1]["start"], 0.6)
if "crash" in SPN:
    cr = LS_("crash"); hit = cr[0]["start"] + 0.75
    add(sfx, kick(), hit, 1.0); add(sfx, noise(0.6, 0.15), hit, 0.9)
    for k in range(5): add(sfx, TICK, hit + 0.2 + k * 0.12, 0.5)
    add(sfx, CHIME, cr[1]["start"] + 1.4, 0.5)
if "manager" in SPN:
    mg = LS_("manager"); add(sfx, CHIME, mg[-1]["start"], 0.5)
if "delivery" in SPN:
    dl = SPN["delivery"]; add(sfx, scrape(dl["vend"] - dl["vstart"]), dl["vstart"], 0.5)
    av = [l for l in LS_("delivery") if l.get("mode") != "beat"][0]; add(sfx, beep(1200, 0.08, 0.4), av["start"] - 0.25); add(sfx, beep(1600, 0.08, 0.4), av["start"] - 0.12)
if "stairs" in SPN:
    st2 = SPN["stairs"]
    for k in range(int((st2["vend"] - st2["vstart"]) / 0.19)): add(sfx, TICK, st2["vstart"] + 0.1 + k * 0.19, 0.45)
if "door" in SPN:
    dr = LS_("door")
    for k in range(3): add(sfx, kick(), dr[0]["start"] + k * 0.15, 0.35)
    add(sfx, CHIME, dr[0]["start"] + 0.9, 0.6)
    for k in range(5): add(sfx, TICK, dr[1]["start"] - 0.2 + k * 0.22, 0.5)
    add(sfx, CHIME, dr[-1]["start"], 0.7)
if "dent" in SPN:
    dn = LS_("dent"); add(sfx, kick(), dn[1]["start"] + 0.5, 0.8); add(sfx, sad_trombone(), dn[2]["start"] + 0.1, 0.5)
# ---- Day 8+: rain, thunder, flood splash, doorbell, tip, deal handshake
def rainfx(n_s):
    n = int(n_s * SR); s_ = rng.standard_normal(n).astype(np.float32)
    s_ = np.convolve(s_, np.ones(6) / 6, mode="same"); a = np.minimum(1, np.arange(n) / SR / 0.4) * np.minimum(1, (n_s - np.arange(n) / SR) / 0.4)
    return (s_ * a * 0.35).astype(np.float32)
def thunder():
    n = int(2.2 * SR); x = np.arange(n) / SR; s_ = rng.standard_normal(n).astype(np.float32)
    s_ = np.convolve(s_, np.ones(60) / 60, mode="same")
    return (s_ * np.exp(-x * 1.6) * 6 * (0.6 + 0.4 * np.sin(x * 9) ** 2)).astype(np.float32)
for nm, g in (("hook_rain", 0.8), ("rain", 0.9), ("flood", 0.9), ("vnote", 0.6), ("cake", 0.45), ("tdoor", 0.25)):
    if nm in SPN: add(sfx, rainfx(SPN[nm]["vend"] - SPN[nm]["vstart"]), SPN[nm]["vstart"], g)
if "hook_rain" in SPN:
    add(sfx, engine(SPN["hook_rain"]["vend"] - SPN["hook_rain"]["vstart"]), SPN["hook_rain"]["vstart"], 0.5); add(sfx, thunder(), SPN["hook_rain"]["vstart"] + 0.05, 0.9)
if "deal" in SPN:
    dl_ = LS_("deal"); add(sfx, CHIME, dl_[-1]["start"] + 0.3, 0.6); add(sfx, kick(), dl_[-1]["start"] + 0.1, 0.4)
if "order" in SPN:
    od = LS_("order"); add(sfx, beep(1200, 0.08, 0.5), od[0]["start"] + 0.1); add(sfx, beep(1600, 0.1, 0.5), od[0]["start"] + 0.25)
    add(sfx, thunder(), od[-1]["start"] + 0.3, 0.5)
if "rain" in SPN:
    rn = LS_("rain"); add(sfx, engine(SPN["rain"]["vend"] - SPN["rain"]["vstart"]), SPN["rain"]["vstart"], 0.5)
    add(sfx, kick(), rn[0]["start"] + 0.5, 1.0); add(sfx, thunder(), rn[0]["start"] + 0.5, 1.0)
if "flood" in SPN:
    fd = LS_("flood"); fv = fd[0]; w = [x for x in fv["words"] if x["w"].lower().startswith("engine")]
    et = w[0]["t"] if w else fv["start"] + 1.4
    add(sfx, engine(max(0.3, et - SPN["flood"]["vstart"])), SPN["flood"]["vstart"], 0.6)
    for k in range(3): add(sfx, kick(), et + 0.2 + k * 0.35, 0.5)
    add(sfx, sad_trombone(), fd[1]["start"] + 0.2, 0.5)
    for k in range(int((fd[-1]["end"] - fd[-1]["start"]) / 0.4)): add(sfx, noise(0.15, 0.04), fd[-1]["start"] + k * 0.4, 0.45)
if "vnote" in SPN:
    vq = LS_("vnote"); add(sfx, beep(1200, 0.08, 0.4), vq[0]["start"] - 0.25); add(sfx, beep(1600, 0.08, 0.4), vq[0]["start"] - 0.12)
if "cake" in SPN:
    ck = LS_("cake"); add(sfx, noise(0.3, 0.06), ck[0]["start"] + 0.6, 0.6); add(sfx, sad_trombone(), ck[-1]["start"] + 0.1, 0.4)
if "tdoor" in SPN:
    td = LS_("tdoor"); add(sfx, beep(880, 0.35, 0.5), td[0]["start"] + 0.05); add(sfx, beep(700, 0.45, 0.5), td[0]["start"] + 0.4)
if "troom" in SPN:
    trm = LS_("troom"); tv = [l for l in trm if l.get("mode") != "beat"][-1]
    for k in range(5): add(sfx, TICK, tv["start"] - 0.1 + k * 0.2, 0.5)
    add(sfx, CHIME, tv["start"] + 1.0, 0.7)
if "cliff" in SPN:
    cf = LS_("cliff"); add(sfx, kick(), cf[2]["start"] + 0.05, 0.8)
    for k in range(6): add(sfx, TICK, cf[2]["start"] + 0.2 + k * 0.2, 0.4)
# ---- Day 9+: kick-start, signpost tick, stomach growl, doorbell, pen scratch, stamp, dizzy, biscuit crinkle, message
def growl(n_s=0.9):
    n = int(n_s * SR); x = np.arange(n) / SR; f = 70 + 25 * np.sin(x * 23) + 15 * np.sin(x * 7)
    s_ = np.sin(2 * np.pi * np.cumsum(f) / SR) * (0.6 + 0.4 * np.sin(x * 31) ** 2)
    return (s_ * np.minimum(1, x / 0.1) * np.minimum(1, (n_s - x) / 0.25) * 0.8).astype(np.float32)
def scratch(n_s):
    n = int(n_s * SR); s_ = np.diff(rng.standard_normal(n).astype(np.float32), prepend=0)
    return (s_ * (np.sin(np.arange(n) / SR * 2 * np.pi * 6) > 0) * 0.18).astype(np.float32)
if "hook_fork" in SPN:
    hf = SPN["hook_fork"]
    for k in range(int((hf["vend"] - hf["vstart"]) / 0.5)): add(sfx, TICK, hf["vstart"] + 0.1 + k * 0.5, 0.45)
    add(sfx, kick(), LS_("hook_fork")[0]["start"] + 1.5, 0.6)
if "kick" in SPN:
    kk = LS_("kick")
    for k in range(5): add(sfx, kick(), kk[0]["start"] + k * 0.42, 0.7); add(sfx, noise(0.15, 0.04), kk[0]["start"] + 0.08 + k * 0.42, 0.4)
    add(sfx, sad_trombone(), kk[1]["start"] + 0.3, 0.45)
    add(sfx, noise(0.8, 0.5) * 0.4, kk[3]["start"] + 0.6, 0.5)   # petrol glug
    add(sfx, engine(SPN["kick"]["vend"] - kk[4]["start"]), kk[4]["start"], 0.7)
if "fork" in SPN:
    fk = LS_("fork")
    for k in range(4): add(sfx, TICK, fk[0]["start"] + 0.1 + k * 0.3, 0.45)
    add(sfx, engine(SPN["fork"]["vend"] - fk[-1]["start"]), fk[-1]["start"], 0.7); add(sfx, CHIME, fk[-1]["start"] + 0.1, 0.5)
if "briefing" in SPN:
    bf = LS_("briefing"); add(sfx, kick(), bf[0]["start"] + 0.1, 0.4); add(sfx, beep(330, 0.3, 0.4), bf[1]["start"] + 0.05)
    add(sfx, growl(1.0), bf[2]["start"] + 0.05, 1.0); add(sfx, CHIME, bf[-1]["start"] + 0.1, 0.4)
for nm, g in (("montage", 0.7), ("rush", 0.7)):
    if nm in SPN: add(sfx, engine(SPN[nm]["vend"] - SPN[nm]["vstart"]), SPN[nm]["vstart"], g)
if "montage" in SPN:
    for b_ in LS_("montage"): add(sfx, CHIME, b_["start"] + 0.45, 0.5)
if "order3" in SPN:
    o3 = LS_("order3"); add(sfx, beep(1200, 0.08, 0.5), o3[0]["start"] + 0.1); add(sfx, beep(1600, 0.1, 0.5), o3[0]["start"] + 0.25)
    add(sfx, kick(), o3[1]["start"] + 1.6, 0.6)
if "exam" in SPN:
    ex = LS_("exam"); add(sfx, beep(880, 0.35, 0.5), ex[0]["start"] + 0.02); add(sfx, beep(700, 0.45, 0.5), ex[0]["start"] + 0.37)
    add(sfx, kick(), ex[-1]["start"] + 0.05, 0.6)
if "paper" in SPN:
    pp = LS_("paper"); sp_ = SPN["paper"]
    for k in range(int((sp_["vend"] - sp_["vstart"]) / 0.5)): add(sfx, TICK, sp_["vstart"] + k * 0.5, 0.35)
    add(sfx, scratch(0.8), pp[0]["start"] + 0.1, 0.8); add(sfx, sad_trombone(), pp[1]["start"] + 0.2, 0.4)
    add(sfx, scratch(0.9), pp[2]["start"] + 0.3, 0.8); add(sfx, kick(), pp[3]["start"] + 0.1, 1.0); add(sfx, CHIME, pp[3]["start"] + 0.2, 0.7)
if "result" in SPN:
    rs = LS_("result"); add(sfx, CHIME, rs[0]["start"] + 1.2, 0.5)
    for k in range(3): add(sfx, beep(1500, 0.1, 0.45), rs[-1]["start"] + k * 0.2)
if "rush" in SPN:
    ru = LS_("rush"); add(sfx, growl(0.9), ru[2]["start"] + 0.05, 0.8); add(sfx, CHIME, ru[3]["start"] + 0.3, 0.7)
if "end_kid" in SPN:
    ek = LS_("end_kid"); add(sfx, TICK, ek[0]["start"] + 0.2, 0.5); add(sfx, TICK, ek[0]["start"] + 0.4, 0.5)
    add(sfx, noise(0.35, 0.08), ek[2]["start"] + 1.0, 0.4); add(sfx, CHIME, ek[3]["start"] - 0.3, 0.6)
if "cliff9" in SPN:
    c9 = LS_("cliff9"); add(sfx, beep(1200, 0.08, 0.5), c9[0]["start"] + 0.05); add(sfx, beep(1600, 0.1, 0.5), c9[0]["start"] + 0.2)
    add(sfx, kick(), c9[2]["start"] + 0.05, 0.8)
    for k in range(6): add(sfx, TICK, c9[2]["start"] + 0.2 + k * 0.2, 0.4)
# ---- Day 10+: phone rings, NO stamp, call cut, tips, Seth Rauf's hotel, cup flip, payment sent, form closed
def ring(n_s):
    n = int(n_s * SR); x = np.arange(n) / SR
    return ((np.sin(2 * np.pi * 1300 * x) + np.sin(2 * np.pi * 1650 * x)) * ((x % 0.5) < 0.3) * 0.25).astype(np.float32)
if "hook10" in SPN:
    h10 = LS_("hook10"); add(sfx, kick(), h10[0]["start"] + 0.1, 0.6)
    for k in range(4): add(sfx, TICK, h10[1]["start"] + k * 0.25, 0.4)
if "advance10" in SPN:
    a10 = LS_("advance10"); add(sfx, sad_trombone(), a10[2]["start"] + 0.2, 0.4); add(sfx, kick(), a10[3]["start"] + 0.2, 1.0)
if "bilal10" in SPN:
    b10 = LS_("bilal10"); add(sfx, ring(1.0), b10[0]["start"], 0.6)
    add(sfx, beep(500, 0.12, 0.5), b10[3]["start"] + 0.15); add(sfx, beep(400, 0.18, 0.5), b10[3]["start"] + 0.3)
if "tips10" in SPN:
    add(sfx, engine(SPN["tips10"]["vend"] - SPN["tips10"]["vstart"]), SPN["tips10"]["vstart"], 0.6)
    for b_ in LS_("tips10"): add(sfx, CHIME, b_["start"] + 0.2, 0.5)
if "call10" in SPN:
    c10 = LS_("call10"); add(sfx, ring(1.0), c10[0]["start"], 0.6)
    for k in range(3): add(sfx, TICK, c10[3]["start"] + 0.1 + k * 0.25, 0.45)
    add(sfx, kick(), c10[4]["start"] + 1.2, 0.6)
if "rauf10" in SPN:
    r10 = LS_("rauf10"); add(sfx, kick(), r10[1]["start"] + 0.05, 0.5); add(sfx, CHIME, r10[2]["start"] + 0.4, 0.5)
if "shift10" in SPN:
    s10 = LS_("shift10")
    for k in range(6): add(sfx, TICK, s10[0]["start"] + k * 0.4, 0.35)
    add(sfx, WHOOSH, s10[2]["start"], 0.8); add(sfx, sad_trombone(), s10[2]["start"] + 0.3, 0.3)
    add(sfx, bell(), s10[3]["start"] + 0.35, 0.6); add(sfx, CHIME, s10[3]["start"] + 0.4, 0.6)
    for k in range(6): add(sfx, noise(0.08, 0.02), s10[4]["start"] + k * 0.15, 0.4)   # claps
    for k in range(4): add(sfx, TICK, s10[5]["start"] + 1.0 + k * 0.2, 0.4)
if "choice10" in SPN:
    ch10 = LS_("choice10")
    for k in range(int((SPN["choice10"]["vend"] - SPN["choice10"]["vstart"]) / 0.5)): add(sfx, TICK, SPN["choice10"]["vstart"] + k * 0.5, 0.3)
    add(sfx, beep(1200, 0.08, 0.5), ch10[2]["start"] + 0.45); add(sfx, CHIME, ch10[2]["start"] + 0.55, 0.6)
    add(sfx, kick(), ch10[3]["start"] + 0.4, 1.0); add(sfx, sad_trombone(), ch10[3]["start"] + 0.5, 0.35)
if "end10" in SPN:
    e10 = LS_("end10"); add(sfx, beep(1200, 0.08, 0.4), e10[0]["start"] + 0.9); add(sfx, beep(1600, 0.08, 0.4), e10[0]["start"] + 1.0)
    add(sfx, CHIME, e10[1]["start"] - 0.4, 0.6)
if "cliff10" in SPN:
    cl10 = LS_("cliff10"); add(sfx, beep(1200, 0.08, 0.5), cl10[0]["start"] + 0.05); add(sfx, beep(1600, 0.1, 0.5), cl10[0]["start"] + 0.2)
    add(sfx, kick(), cl10[2]["start"] + 0.05, 0.8)
    for k in range(5): add(sfx, TICK, cl10[2]["start"] + 0.2 + k * 0.2, 0.4)
# ---- Day 11+: shart text, snooze + shout, no bike, city bus + jam honks, run, gate whistle, coin, exam hall blackout, bell, result
def honk(n_s=0.35):
    n = int(n_s * SR); x = np.arange(n) / SR
    return (np.sign(np.sin(2 * np.pi * 420 * x)) * 0.18 * np.exp(-x * 2)).astype(np.float32)
if "hook11" in SPN:
    h11 = LS_("hook11"); add(sfx, kick(), h11[0]["start"] + 0.1, 0.6); add(sfx, kick(), h11[1]["start"] + 0.05, 1.0)
if "shart11" in SPN:
    s11 = LS_("shart11"); add(sfx, beep(1200, 0.08, 0.5), s11[0]["start"] + 0.05); add(sfx, beep(1600, 0.1, 0.5), s11[0]["start"] + 0.2)
    add(sfx, kick(), s11[1]["start"] + 0.05, 0.7); add(sfx, CHIME, s11[2]["end"] - 0.2, 0.5)
if "sleep11" in SPN:
    z11 = LS_("sleep11"); add(sfx, snore(2.4), z11[0]["start"] + 0.1, 0.6)
    for k in range(10): add(sfx, TICK, z11[1]["start"] + k * 0.11, 0.4)
    add(sfx, kick(), z11[2]["start"], 0.8); add(sfx, WHOOSH, z11[3]["start"] + 0.5, 0.7)
if "ghafoor11" in SPN:
    g11 = LS_("ghafoor11")
    for k in range(4): add(sfx, noise(0.05, 0.01), g11[0]["start"] + k * 0.15, 0.5)
    add(sfx, kick(), g11[2]["start"] + 0.45, 1.0); add(sfx, sad_trombone(), g11[2]["start"] + 0.55, 0.35)
if "bus11" in SPN:
    u11 = LS_("bus11"); sp_ = SPN["bus11"]
    add(sfx, engine(u11[3]["start"] - sp_["vstart"]), sp_["vstart"], 0.6)
    for k in range(3): add(sfx, TICK, u11[0]["start"] + 0.5 + k * 0.15, 0.45)
    add(sfx, beep(1200, 0.08, 0.4), u11[2]["start"] - 0.2)
    for k in range(3): add(sfx, honk(), u11[3]["start"] + k * 0.35, 0.8)
    for k in range(int((sp_["vend"] - u11[5]["start"]) / 0.18)): add(sfx, noise(0.04, 0.01), u11[5]["start"] + k * 0.18, 0.45)
if "gate11" in SPN:
    q11 = LS_("gate11"); add(sfx, whistle(0.6), q11[0]["start"] + 0.2, 0.6)
    for k in range(6): add(sfx, TICK, q11[3]["start"] + k * 0.2, 0.45)
if "kid11" in SPN:
    k11 = LS_("kid11"); add(sfx, bell(), k11[1]["start"] + 0.5, 0.5); add(sfx, CHIME, k11[2]["start"] + 1.2, 0.5)
    add(sfx, kick(), k11[3]["start"] + 0.3, 0.6); add(sfx, CHIME, k11[3]["start"] + 0.35, 0.6)
if "hall11" in SPN:
    l11 = LS_("hall11"); sp_ = SPN["hall11"]
    add(sfx, hum(l11[2]["start"] - sp_["vstart"], 60) * 0.5, sp_["vstart"], 0.4)
    for k in range(int((sp_["vend"] - sp_["vstart"]) / 0.5)): add(sfx, TICK, sp_["vstart"] + k * 0.5, 0.25)
    for k in range(5): add(sfx, scratch(0.2), l11[1]["start"] + k * 0.25, 0.4)
    add(sfx, kick(), l11[2]["start"], 1.0); add(sfx, sad_trombone(), l11[2]["start"] + 0.15, 0.35)
    add(sfx, bell(), l11[5]["start"] + 0.05, 0.8)
if "end11" in SPN:
    e11 = LS_("end11"); add(sfx, CHIME, e11[3]["start"] - 0.2, 0.6)
if "cliff11" in SPN:
    c11 = LS_("cliff11"); add(sfx, noise(0.25, 0.06), c11[0]["start"] + 0.1, 0.4)
    add(sfx, kick(), c11[1]["start"] + 0.05, 1.0)
    for k in range(5): add(sfx, TICK, c11[1]["start"] + 0.2 + k * 0.2, 0.4)
# ---- Day 12: result shock, two texts, lunch rush, runaway customer + chase (goat, chappal), paid, deal, keys, recheck call
if "hook12" in SPN:
    h12 = LS_("hook12"); add(sfx, kick(), h12[0]["start"] + 0.1, 0.6); add(sfx, kick(), h12[1]["start"] + 0.05, 1.0)
if "msg12" in SPN:
    m12 = LS_("msg12")
    for j in (0, 1): add(sfx, beep(1200, 0.08, 0.5), m12[j]["start"] + 0.05); add(sfx, beep(1600, 0.1, 0.5), m12[j]["start"] + 0.2)
    for k in range(3): add(sfx, TICK, m12[3]["start"] + 0.1 + k * 0.25, 0.45)
    add(sfx, kick(), m12[3]["start"] + 0.55, 0.7)
if "rauf12" in SPN:
    r12 = LS_("rauf12"); add(sfx, kick(), r12[2]["start"], 0.6)
    for k in range(6): add(sfx, noise(0.04, 0.01), r12[3]["start"] + k * 0.18, 0.4)
    add(sfx, CHIME, r12[4]["start"] + 0.1, 0.4)
if "chase12" in SPN:
    c12 = LS_("chase12"); sp_ = SPN["chase12"]
    add(sfx, WHOOSH, c12[0]["start"] + 0.5, 0.7); add(sfx, kick(), c12[2]["start"], 0.8)
    for k in range(int((c12[6]["start"] - c12[2]["start"]) / 0.18)): add(sfx, noise(0.04, 0.01), c12[2]["start"] + k * 0.18, 0.45)
    add(sfx, WHOOSH, c12[4]["start"] + 0.35, 0.8); add(sfx, WHOOSH, c12[5]["start"], 0.6); add(sfx, sad_trombone(), c12[5]["start"] + 0.3, 0.3)
    add(sfx, CHIME, c12[7]["start"] + 0.3, 0.6)
if "paid12" in SPN:
    p12 = LS_("paid12"); add(sfx, CHIME, p12[0]["start"] + 0.1, 0.5)
if "saleem12" in SPN:
    s12 = LS_("saleem12"); add(sfx, kick(), s12[3]["start"], 0.6); add(sfx, CHIME, s12[3]["start"] + 0.3, 0.6)
if "ghafoor12" in SPN:
    g12 = LS_("ghafoor12"); add(sfx, kick(), g12[0]["start"] + 0.9, 0.7); add(sfx, bell(), g12[1]["start"] + 0.3, 0.4)
    add(sfx, engine(g12[3]["start"] - g12[2]["start"]), g12[2]["start"], 0.5); add(sfx, CHIME, g12[3]["start"] - 0.2, 0.6)
if "cliff12" in SPN:
    q12 = LS_("cliff12"); add(sfx, beep(1200, 0.08, 0.4), q12[1]["start"] - 0.2); add(sfx, kick(), q12[2]["start"] + 0.6, 0.5)
    add(sfx, ring(1.2), q12[3]["start"], 0.6); add(sfx, kick(), q12[4]["start"] + 0.05, 1.0)
    for k in range(5): add(sfx, TICK, q12[4]["start"] + 0.2 + k * 0.2, 0.4)
# ---- Day 13: 90% chime, deadline stamp + ticks, tuition chaos + paper plane, video call, bus horn, ride, dummy phone reveal
if "hook13" in SPN:
    h13 = LS_("hook13"); add(sfx, beep(1200, 0.08, 0.5), h13[0]["start"] + 0.02); add(sfx, CHIME, h13[0]["start"] + 0.3, 0.6)
    add(sfx, kick(), h13[0]["start"] + 2.3, 0.9)
if "office13" in SPN:
    o13 = LS_("office13"); add(sfx, CHIME, o13[0]["start"] + 0.1, 0.4); add(sfx, kick(), o13[1]["start"] + 0.05, 0.7)
    add(sfx, kick(), o13[2]["start"], 1.0)
    for k in range(4): add(sfx, TICK, o13[2]["start"] + 0.1 + k * 0.15, 0.45)
if "tuition13" in SPN:
    u13 = LS_("tuition13"); sp_ = SPN["tuition13"]
    for k in range(int((u13[1]["start"] - sp_["vstart"]) / 0.22)): add(sfx, noise(0.05, 0.015), sp_["vstart"] + k * 0.22, 0.35)
    add(sfx, ring(0.6), u13[1]["start"] - 0.3, 0.4)
    add(sfx, WHOOSH, u13[3]["start"], 0.6); add(sfx, kick(), u13[3]["start"] + 0.35, 0.8)
if "bilal13" in SPN:
    b13 = LS_("bilal13"); add(sfx, beep(1000, 0.1, 0.4), b13[0]["start"] - 0.15); add(sfx, kick(), b13[1]["start"] + 1.0, 0.6)
    add(sfx, CHIME, b13[2]["start"] + 1.3, 0.4)
if "adda13" in SPN:
    a13 = LS_("adda13")
    for k in range(6): add(sfx, TICK, a13[0]["start"] + 0.2 + k * 0.35, 0.35)
    add(sfx, honk(0.5), a13[1]["start"], 0.9); add(sfx, honk(0.3), a13[1]["start"] + 0.35, 0.8)
    add(sfx, CHIME, a13[2]["start"] + 0.1, 0.5); add(sfx, engine(a13[2]["end"] - a13[2]["start"] + 0.2), a13[2]["start"] + 0.6, 0.6)
if "cliff13" in SPN:
    c13 = LS_("cliff13"); add(sfx, bell(), c13[0]["start"] + 0.1, 0.5); add(sfx, noise(0.3, 0.08), c13[1]["start"] + 0.5, 0.5)
    add(sfx, kick(), c13[2]["start"], 1.0); add(sfx, sad_trombone(), c13[2]["start"] + 0.15, 0.35)
    for k in range(5): add(sfx, TICK, c13[3]["end"] - 0.2 + k * 0.2, 0.4)
# ---- Day 14: dummy phone sting, ticking deadline, video call, facepalm, ride + red light + engine dies, samosa laugh, rickshaw, stamp, two clocks
if "hook14" in SPN:
    h14 = LS_("hook14"); add(sfx, kick(), h14[0]["start"] + 1.3, 0.9); add(sfx, sad_trombone(), h14[0]["start"] + 1.5, 0.3)
    for k in range(8): add(sfx, TICK, h14[1]["start"] + k * 0.25, 0.4)
if "call14" in SPN:
    c14 = LS_("call14"); add(sfx, ring(0.6), c14[0]["start"] - 0.3, 0.4); add(sfx, kick(), c14[3]["start"], 0.9)
    add(sfx, WHOOSH, c14[4]["start"] + 1.6, 0.7)
if "race14" in SPN:
    r14 = LS_("race14"); add(sfx, engine(r14[1]["start"] + 1.4 - SPN["race14"]["vstart"]), SPN["race14"]["vstart"], 0.6)
    add(sfx, honk(0.4), r14[1]["start"] + 0.2, 0.7); add(sfx, kick(), r14[2]["start"], 0.8); add(sfx, sad_trombone(), r14[2]["start"] + 0.1, 0.35)
if "adda14" in SPN:
    a14 = LS_("adda14")
    for k in range(5): add(sfx, noise(0.04, 0.01), a14[0]["start"] + k * 0.18, 0.45)
    add(sfx, kick(), a14[2]["start"], 0.7); add(sfx, honk(0.3), a14[3]["start"] + 0.1, 0.8); add(sfx, honk(0.3), a14[3]["start"] + 0.45, 0.7)
if "back14" in SPN:
    b14 = LS_("back14")
    for k in range(4): add(sfx, TICK, b14[0]["start"] + k * 0.3, 0.4)
    add(sfx, CHIME, b14[1]["start"] + 0.1, 0.6); add(sfx, kick(), b14[2]["start"], 1.0); add(sfx, CHIME, b14[2]["start"] + 0.1, 0.6)
if "cliff14" in SPN:
    q14 = LS_("cliff14"); add(sfx, beep(1200, 0.08, 0.5), q14[1]["start"] + 0.02); add(sfx, beep(1600, 0.1, 0.5), q14[1]["start"] + 0.17)
    add(sfx, kick(), q14[1]["end"] - 1.2, 1.0)
    for k in range(5): add(sfx, TICK, q14[1]["end"] - 1.0 + k * 0.2, 0.4)
# ---- Day 15: two clocks tick, helmet drop, bike zooms off, class bell, phone buzz, confiscation stamp, missed-call beeps, office stamp, Ammi ring
if "hook15" in SPN:
    h15 = LS_("hook15")
    for k in range(6): add(sfx, TICK, h15[0]["start"] + 1.4 + k * 0.22, 0.4)
if "plan15" in SPN:
    p15 = LS_("plan15"); add(sfx, kick(), p15[2]["start"] + 0.75, 0.6); add(sfx, sad_trombone(), p15[3]["start"] - 0.3, 0.0)
    add(sfx, engine(0.8), p15[3]["start"], 0.7); add(sfx, honk(0.3), p15[3]["start"] + 0.1, 0.6)
if "class15" in SPN:
    c15 = LS_("class15"); add(sfx, bell(), c15[0]["start"], 0.5); add(sfx, buzz(1.2), c15[1]["start"] - 0.4, 0.5)
    add(sfx, kick(), c15[3]["start"] + 0.4, 0.9); add(sfx, kick(), c15[4]["start"], 0.6)
if "msg15" in SPN:
    m15 = LS_("msg15")
    for k in range(4): add(sfx, beep(1200, 0.07, 0.4), m15[0]["start"] + 0.2 + k * 0.18)
    add(sfx, beep(1600, 0.1, 0.5), m15[1]["start"] + 0.05); add(sfx, kick(), m15[2]["start"], 1.0); add(sfx, sad_trombone(), m15[2]["start"] + 0.1, 0.3)
if "office15" in SPN:
    o15 = LS_("office15")
    for k in range(5): add(sfx, noise(0.04, 0.01), o15[0]["start"] + k * 0.15, 0.45)
    add(sfx, CHIME, o15[3]["start"] + 0.1, 0.5); add(sfx, kick(), o15[4]["start"], 1.0); add(sfx, CHIME, o15[4]["start"] + 0.1, 0.6)
if "cliff15" in SPN:
    q15 = LS_("cliff15"); add(sfx, ring(0.8), q15[0]["start"] - 0.5, 0.5); add(sfx, kick(), q15[0]["start"] + 1.0, 0.8)
    for k in range(5): add(sfx, TICK, q15[1]["start"] + 0.5 + k * 0.25, 0.4)
# ---- Day 16: hospital beeps, Ammi ring, message pings + REJECTED stamp, dummy-phone toss + trombone, Rauf's table slam, notes, payment chime, packet whisper ticks
if "hook16" in SPN:
    h16 = LS_("hook16")
    for k in range(4): add(sfx, beep(1000, 0.08, 0.35), h16[0]["start"] + 1.4 + k * 0.45)
    add(sfx, kick(), h16[0]["end"] - 0.6, 0.8)
if "call16" in SPN:
    c16 = LS_("call16"); add(sfx, ring(0.8), c16[0]["start"] - 0.5, 0.5); add(sfx, kick(), c16[0]["start"] + 1.6, 0.7)
if "office16" in SPN:
    o16 = LS_("office16"); add(sfx, beep(1600, 0.1, 0.5), o16[0]["start"] + 0.3); add(sfx, beep(1200, 0.08, 0.5), o16[1]["start"] + 0.2)
    add(sfx, kick(), o16[2]["start"], 1.0); add(sfx, sad_trombone(), o16[2]["start"] + 0.1, 0.3)
if "bilal16" in SPN:
    b16 = LS_("bilal16"); add(sfx, CHIME, b16[0]["start"] + 1.0, 0.4); add(sfx, WHOOSH, b16[1]["start"], 0.7)
    add(sfx, kick(), b16[1]["start"] + 0.5, 0.8); add(sfx, sad_trombone(), b16[1]["start"] + 0.7, 0.35)
if "rauf16" in SPN:
    r16 = LS_("rauf16"); add(sfx, kick(), r16[1]["start"] + 0.05, 0.9); add(sfx, kick(), r16[1]["start"] + 1.0, 0.6)
    for k in range(3): add(sfx, TICK, r16[3]["start"] + k * 0.18, 0.45)
    for k in range(5): add(sfx, noise(0.05, 0.012), r16[4]["start"] + 0.2 + k * 0.12, 0.45)
    add(sfx, CHIME, r16[4]["start"] + 0.5, 0.6)
if "send16" in SPN:
    s16 = LS_("send16"); add(sfx, beep(1400, 0.08, 0.5), s16[0]["start"] + 0.4); add(sfx, CHIME, s16[0]["start"] + 1.2, 0.7)
    add(sfx, ring(0.6), s16[1]["start"] - 0.4, 0.4); add(sfx, kick(), s16[2]["start"], 0.8); add(sfx, CHIME, s16[2]["start"] + 0.1, 0.6)
if "cliff16" in SPN:
    q16 = LS_("cliff16"); add(sfx, kick(), q16[0]["start"] + 0.3, 0.7); add(sfx, kick(), q16[1]["start"] + 0.1, 1.0)
    for k in range(6): add(sfx, TICK, q16[2]["start"] + 0.2 + k * 0.25, 0.4)
# ---- Day 17: packet stamp, sneeze, puncture hiss + barks, door creak, chit chime, notes, police siren blips
if "hook17" in SPN:
    h17 = LS_("hook17"); add(sfx, kick(), h17[0]["end"] - 1.0, 0.9)
if "bilal17" in SPN:
    b17 = LS_("bilal17"); add(sfx, CHIME, b17[0]["start"] + 1.0, 0.4); add(sfx, kick(), b17[1]["start"] + 0.1, 0.7)
    add(sfx, noise(0.35, 0.08), b17[3]["start"], 0.8); add(sfx, kick(), b17[3]["start"] + 0.05, 0.8); add(sfx, WHOOSH, b17[3]["start"] + 0.1, 0.6)
if "ride17" in SPN:
    r17 = LS_("ride17"); add(sfx, engine(r17[1]["end"] - r17[0]["start"]), r17[0]["start"], 0.35)
    add(sfx, kick(), r17[1]["end"] - 0.5, 0.8); add(sfx, noise(0.7, 0.3), r17[2]["start"], 0.5)
    for k in range(5): add(sfx, bark(), r17[3]["start"] + 0.3 + k * 0.5, 0.6)
    for k in range(4): add(sfx, bark(), r17[4]["start"] + 0.2 + k * 0.6, 0.45)
    add(sfx, CHIME, r17[4]["end"] - 0.4, 0.5)
if "haveli17" in SPN:
    v17 = LS_("haveli17"); add(sfx, scrape(1.0), v17[0]["start"] + 1.0, 0.6); add(sfx, kick(), v17[1]["start"], 0.8)
    add(sfx, hum(1.6, 45), v17[1]["start"], 0.5)
if "inside17" in SPN:
    i17 = LS_("inside17"); add(sfx, WHOOSH, i17[0]["start"], 0.5); add(sfx, CHIME, i17[1]["start"] + 0.2, 0.5)
    for k in range(5): add(sfx, noise(0.05, 0.012), i17[3]["start"] + 1.0 + k * 0.12, 0.45)
    add(sfx, CHIME, i17[3]["start"] + 1.4, 0.6); add(sfx, kick(), i17[4]["start"], 0.8); add(sfx, CHIME, i17[4]["start"] + 0.1, 0.6)
if "cliff17" in SPN:
    q17 = LS_("cliff17")
    for k in range(6): add(sfx, beep(900 if k % 2 else 1250, 0.18, 0.35), q17[0]["start"] + k * 0.22)
    add(sfx, kick(), q17[0]["start"] + 0.9, 0.9); add(sfx, whistle(0.6), q17[1]["start"], 0.5); add(sfx, kick(), q17[1]["start"] + 1.5, 0.8)
# ---- Day 20: Abbu falls (thud), rickshaw honk + notes, hospital beeps + stamp, garland chime + trombone, Abbu's notes chime, operation hits + ticks
if "hook20" in SPN:
    h20 = LS_("hook20"); add(sfx, kick(), h20[0]["end"] - 0.7, 1.0); add(sfx, noise(0.3, 0.08), h20[0]["end"] - 0.7, 0.6)
if "adda20" in SPN:
    a20 = LS_("adda20"); add(sfx, honk(0.3), a20[1]["start"] + 0.1, 0.7); add(sfx, honk(0.3), a20[1]["start"] + 0.45, 0.6)
    for k in range(4): add(sfx, noise(0.05, 0.012), a20[2]["start"] + 0.1 + k * 0.12, 0.45)
if "hosp20" in SPN:
    p20 = LS_("hosp20")
    for k in range(3): add(sfx, beep(1000, 0.08, 0.3), p20[0]["start"] + 0.4 + k * 0.5)
    add(sfx, kick(), p20[2]["start"], 1.0); add(sfx, sad_trombone(), p20[3]["start"] + 0.1, 0.3)
if "bilal20" in SPN:
    b20 = LS_("bilal20"); add(sfx, WHOOSH, b20[0]["start"] - 0.1, 0.6); add(sfx, CHIME, b20[1]["start"] + 1.2, 0.5)
    add(sfx, sad_trombone(), b20[2]["end"] - 0.4, 0.4)
if "abbu20" in SPN:
    q20 = LS_("abbu20"); add(sfx, CHIME, q20[0]["end"] - 0.4, 0.5); add(sfx, CHIME, q20[3]["start"] + 0.1, 0.4)
    add(sfx, kick(), q20[4]["start"], 0.8); add(sfx, CHIME, q20[4]["start"] + 0.1, 0.6)
if "cliff20" in SPN:
    c20 = LS_("cliff20"); add(sfx, kick(), c20[0]["start"] + 1.5, 0.9); add(sfx, kick(), c20[1]["start"] + 0.1, 1.0)
    for k in range(6): add(sfx, TICK, c20[2]["start"] + 0.2 + k * 0.25, 0.4)
# ---- Day 21: calendar ticks, lottery chime + rip + trombone, guard whistle, Rauf's entrance hit + key chime, notes dropping into the dabba, hospital message + ticks
if "hook21" in SPN:
    h21 = LS_("hook21"); add(sfx, kick(), h21[0]["end"] - 0.6, 0.9)
    for k in range(4): add(sfx, TICK, h21[0]["start"] + 1.6 + k * 0.2, 0.4)
if "plan21" in SPN:
    p21 = LS_("plan21"); add(sfx, CHIME, p21[1]["start"] + 1.2, 0.5); add(sfx, noise(0.35, 0.08), p21[3]["start"], 0.8)
    add(sfx, kick(), p21[3]["start"], 0.7); add(sfx, sad_trombone(), p21[4]["start"] + 0.3, 0.35)
if "ward21" in SPN:
    w21 = LS_("ward21"); add(sfx, whistle(0.6), w21[0]["start"] + 1.5, 0.5); add(sfx, kick(), w21[1]["start"], 0.7)
    add(sfx, kick(), w21[2]["start"] + 0.9, 0.6); add(sfx, kick(), w21[4]["start"], 0.6)
if "rauf21" in SPN:
    r21 = LS_("rauf21"); add(sfx, WHOOSH, r21[0]["start"] - 0.2, 0.6); add(sfx, kick(), r21[0]["start"] + 0.1, 0.9)
    add(sfx, CHIME, r21[2]["start"] + 0.4, 0.6)
if "hotel21" in SPN:
    o21 = LS_("hotel21"); add(sfx, kick(), o21[0]["start"] + 0.2, 0.6)
    for k in range(10): add(sfx, noise(0.05, 0.012), o21[1]["start"] + 0.2 + k * 0.2, 0.45)
    add(sfx, CHIME, o21[1]["end"] - 0.5, 0.7); add(sfx, CHIME, o21[2]["start"] + 1.2, 0.5)
if "cliff21" in SPN:
    c21 = LS_("cliff21"); add(sfx, beep(1200, 0.08, 0.5), c21[0]["start"] + 0.6); add(sfx, beep(1600, 0.1, 0.5), c21[0]["start"] + 0.75)
    add(sfx, kick(), c21[1]["start"] + 0.1, 1.0); add(sfx, kick(), c21[2]["start"] + 0.2, 1.0)
    for k in range(6): add(sfx, TICK, c21[2]["start"] + 0.4 + k * 0.25, 0.4)
# ---- Day 24: heartbeat-ish kicks + ticks, blood bank stamp + trombone, test beeps, megaphone honks, silence, reveal chimes, success chimes, message ping
if "hook24" in SPN:
    h24 = LS_("hook24")
    for k in range(5): add(sfx, TICK, h24[0]["start"] + 1.5 + k * 0.25, 0.4)
if "bank24" in SPN:
    b24 = LS_("bank24"); add(sfx, WHOOSH, b24[0]["start"], 0.5)
    for k in range(4): add(sfx, kick(), b24[0]["start"] + 0.2 + k * 0.3, 0.35)
    add(sfx, kick(), b24[2]["start"], 1.0); add(sfx, sad_trombone(), b24[2]["start"] + 0.1, 0.3)
if "test24" in SPN:
    t24 = LS_("test24")
    for k in range(3): add(sfx, beep(1000, 0.08, 0.3), t24[0]["start"] + 0.3 + k * 0.4)
    add(sfx, kick(), t24[2]["start"] + 1.6, 0.8); add(sfx, sad_trombone(), t24[2]["start"] + 1.8, 0.3)
    for k in range(6): add(sfx, TICK, t24[3]["start"] + 0.2 + k * 0.25, 0.4)
if "scheme24" in SPN:
    s24 = LS_("scheme24"); add(sfx, CHIME, s24[0]["start"] + 0.3, 0.5)
    add(sfx, honk(0.3), s24[1]["start"] + 0.2, 0.6); add(sfx, engine(2.0), s24[1]["start"], 0.35)
    add(sfx, honk(0.25), s24[2]["end"] - 0.1, 0.4)
if "jadu24" in SPN:
    j24 = LS_("jadu24"); add(sfx, WHOOSH, j24[0]["start"] + 0.8, 0.5); add(sfx, kick(), j24[1]["start"] + 0.1, 0.8)
    add(sfx, CHIME, j24[1]["start"] + 0.2, 0.6); add(sfx, CHIME, j24[2]["start"] + 1.0, 0.7)
if "give24" in SPN:
    g24 = LS_("give24"); add(sfx, CHIME, g24[0]["start"] + 0.3, 0.5)
    add(sfx, kick(), g24[1]["start"], 0.8); add(sfx, CHIME, g24[1]["start"] + 0.1, 0.7)
if "cliff24" in SPN:
    c24 = LS_("cliff24"); add(sfx, beep(1200, 0.08, 0.5), c24[0]["start"] + 1.0); add(sfx, beep(1600, 0.1, 0.5), c24[0]["start"] + 1.15)
    add(sfx, kick(), c24[1]["start"] + 0.1, 1.0); add(sfx, kick(), c24[1]["start"] + 1.6, 1.0)
# ---- Day 25: door slam, key toss, phone ping, rickshaw engine + honk, speed-breaker thud + whoosh, catch chime, success chimes, message pings
if "office25" in SPN:
    o25 = LS_("office25"); add(sfx, kick(), o25[2]["start"], 1.0); add(sfx, kick(), o25[2]["start"] + 0.12, 0.7)
if "ghafoor25" in SPN:
    g25 = LS_("ghafoor25"); add(sfx, kick(), g25[0]["start"] + 0.1, 0.5); add(sfx, CHIME, g25[1]["start"] + 0.3, 0.3)
    add(sfx, sad_trombone(), g25[1]["end"] - 0.9, 0.25)
if "turn25" in SPN:
    u25 = LS_("turn25"); add(sfx, WHOOSH, u25[0]["start"], 0.5)
    add(sfx, ring(0.8), u25[1]["start"], 0.35); add(sfx, kick(), u25[2]["start"], 0.6)
if "scheme25" in SPN:
    s25 = LS_("scheme25"); add(sfx, engine(2.0), s25[0]["start"], 0.35); add(sfx, honk(0.3), s25[0]["start"] + 0.5, 0.6)
    for k in range(6): add(sfx, kick(), s25[1]["start"] + 0.1 + k * 0.35, 0.3)
if "ride25" in SPN:
    r25 = LS_("ride25"); add(sfx, engine(3.0), r25[0]["start"], 0.3)
    add(sfx, kick(), r25[1]["start"] - 0.1, 1.0); add(sfx, WHOOSH, r25[1]["start"], 0.6); add(sfx, CHIME, r25[2]["start"] + 0.1, 0.6)
if "hall25" in SPN:
    h25 = LS_("hall25"); add(sfx, CHIME, h25[0]["start"] + 1.2, 0.6); add(sfx, kick(), h25[1]["start"], 0.6)
    add(sfx, CHIME, h25[1]["start"] + 1.0, 0.6); add(sfx, CHIME, h25[2]["start"], 0.7)
if "cliff25" in SPN:
    c25 = LS_("cliff25"); add(sfx, beep(1200, 0.08, 0.5), c25[0]["start"] + 0.7); add(sfx, beep(1600, 0.1, 0.5), c25[0]["start"] + 0.85)
    add(sfx, kick(), c25[1]["start"] + 0.2, 1.0); add(sfx, kick(), c25[2]["start"] + 1.6, 1.0); add(sfx, sad_trombone(), c25[2]["start"] + 1.8, 0.3)

# ---- Day 26: knocks on the shutter, window light chime, sizzle, paper flutter, tape rips, quiz stamp + ticks, reveal chime, success chimes, message pings
if "raddi26" in SPN:
    r26 = LS_("raddi26"); add(sfx, kick(), r26[0]["start"] + 1.3, 0.9)
    for k in range(6): add(sfx, kick(), r26[1]["start"] + 0.2 + k * 0.28, 0.45)
    add(sfx, CHIME, r26[2]["start"] + 0.05, 0.5); add(sfx, sad_trombone(), r26[3]["end"] - 0.8, 0.25)
if "pakora26" in SPN:
    p26 = LS_("pakora26"); add(sfx, noise(2.4, 0.05), p26[0]["start"], 0.35)
    for k in range(6): add(sfx, WHOOSH, p26[2]["start"] + 0.3 + k * 0.12, 0.15)
    add(sfx, CHIME, p26[2]["start"] + 1.1, 0.4)
if "night26" in SPN:
    n26 = LS_("night26")
    for k in range(4): add(sfx, noise(0.18, 0.03), n26[0]["start"] + 0.4 + k * 0.6, 0.5)
    add(sfx, kick(), n26[1]["start"] + 1.0, 1.0); add(sfx, sad_trombone(), n26[1]["start"] + 1.2, 0.3)
    add(sfx, CHIME, n26[3]["start"] + 0.2, 0.5)
if "quiz26" in SPN:
    q26 = LS_("quiz26"); add(sfx, kick(), q26[0]["start"] + 1.2, 1.0)
    for k in range(5): add(sfx, TICK, q26[1]["start"] + 0.2 + k * 0.25, 0.4)
    add(sfx, kick(), q26[2]["start"], 0.9); add(sfx, WHOOSH, q26[3]["start"], 0.5); add(sfx, CHIME, q26[3]["start"] + 1.6, 0.7)
if "result26" in SPN:
    s26 = LS_("result26"); add(sfx, kick(), s26[0]["start"] + 0.6, 0.7); add(sfx, CHIME, s26[0]["start"] + 0.7, 0.7); add(sfx, CHIME, s26[1]["start"], 0.7)
if "cliff26" in SPN:
    c26 = LS_("cliff26"); add(sfx, beep(1200, 0.08, 0.5), c26[0]["start"] + 0.8); add(sfx, beep(1600, 0.1, 0.5), c26[0]["start"] + 0.95)
    add(sfx, kick(), c26[1]["start"] + 0.1, 1.0); add(sfx, kick(), c26[1]["start"] + 1.5, 1.0)
    for k in range(5): add(sfx, TICK, c26[1]["start"] + 1.7 + k * 0.25, 0.4)

# ---- Day 27: ticks, chain rattle, angry thud, key toss chime, engine sputter + stop, trombone, glug, name chime, success chimes, order ping
if "hook27" in SPN:
    h27 = LS_("hook27")
    for k in range(5): add(sfx, TICK, h27[0]["start"] + 1.5 + k * 0.25, 0.4)
if "ghafoor27" in SPN:
    g27 = LS_("ghafoor27"); add(sfx, WHOOSH, g27[0]["start"], 0.5); add(sfx, kick(), g27[1]["start"] + 0.1, 0.7)
    add(sfx, sad_trombone(), g27[2]["end"] - 0.8, 0.25); add(sfx, WHOOSH, g27[3]["start"], 0.5)
    add(sfx, noise(0.6, 0.05), g27[4]["start"] + 0.7, 0.3)
    add(sfx, WHOOSH, g27[5]["start"], 0.5); add(sfx, CHIME, g27[5]["start"] + 0.4, 0.7)
if "road27" in SPN:
    r27 = LS_("road27"); add(sfx, engine(1.3), r27[0]["start"], 0.4)
    for k in range(3): add(sfx, kick(), r27[0]["start"] + 1.2 + k * 0.18, 0.5)
    add(sfx, sad_trombone(), r27[0]["start"] + 1.8, 0.3); add(sfx, kick(), r27[1]["start"] + 1.6, 0.8)
if "shop27" in SPN:
    s27 = LS_("shop27"); add(sfx, CHIME, s27[1]["start"], 0.4); add(sfx, kick(), s27[2]["start"] + 0.9, 0.6)
    add(sfx, CHIME, s27[3]["start"] + 1.5, 0.6)
    for k in range(4): add(sfx, beep(300 - k * 30, 0.09, 0.4), s27[4]["start"] + k * 0.14)
    add(sfx, CHIME, s27[5]["start"] + 1.2, 0.7); add(sfx, CHIME, s27[5]["start"] + 1.4, 0.5)
if "office27" in SPN:
    o27 = LS_("office27"); add(sfx, WHOOSH, o27[0]["start"], 0.5); add(sfx, kick(), o27[0]["start"] + 1.4, 0.8)
    add(sfx, CHIME, o27[0]["start"] + 1.5, 0.6); add(sfx, CHIME, o27[1]["start"], 0.7)
if "cliff27" in SPN:
    c27 = LS_("cliff27"); add(sfx, beep(1200, 0.08, 0.5), c27[0]["start"] + 0.5); add(sfx, beep(1600, 0.1, 0.5), c27[0]["start"] + 0.65)
    add(sfx, kick(), c27[0]["start"] + 1.5, 0.8); add(sfx, kick(), c27[1]["start"] + 0.1, 1.0); add(sfx, kick(), c27[1]["start"] + 1.4, 1.0)
    for k in range(5): add(sfx, TICK, c27[1]["start"] + 1.6 + k * 0.25, 0.4)

# ---- Day 28: ticks, teasing chime, engine + pothole thud, ball whoosh + catch chime, count ticks + trombone, egg reveal chime, coin chimes, voice-note ping + plate crash
if "hook28" in SPN:
    h28 = LS_("hook28")
    for k in range(5): add(sfx, TICK, h28[0]["start"] + 1.5 + k * 0.25, 0.4)
if "shop28" in SPN:
    s28 = LS_("shop28"); add(sfx, CHIME, s28[0]["start"] + 0.2, 0.4); add(sfx, sad_trombone(), s28[1]["start"] + 0.6, 0.2)
    add(sfx, kick(), s28[2]["start"] + 1.0, 0.5); add(sfx, kick(), s28[3]["start"] + 0.3, 0.7)
if "ride28" in SPN:
    r28 = LS_("ride28"); add(sfx, engine(4.0), r28[0]["start"], 0.35)
    add(sfx, kick(), r28[0]["start"] + 0.7, 1.0); add(sfx, kick(), r28[1]["start"], 0.8); add(sfx, noise(0.25, 0.05), r28[1]["start"] + 0.05, 0.4)
    add(sfx, WHOOSH, r28[2]["start"] + 0.9, 0.7); add(sfx, kick(), r28[3]["start"] + 0.2, 0.6); add(sfx, CHIME, r28[3]["start"] + 0.3, 0.6)
if "door28" in SPN:
    d28 = LS_("door28"); add(sfx, bell(), d28[0]["start"] - 0.1, 0.4)
    for k in range(6): add(sfx, TICK, d28[0]["start"] + 0.8 + k * 0.18, 0.4)
    add(sfx, kick(), d28[1]["start"] + 0.2, 0.9); add(sfx, sad_trombone(), d28[1]["start"] + 0.9, 0.25)
    add(sfx, WHOOSH, d28[3]["start"], 0.6); add(sfx, CHIME, d28[4]["start"] + 0.8, 0.7)
    add(sfx, CHIME, d28[5]["start"] + 1.2, 0.6); add(sfx, CHIME, d28[6]["start"], 0.7)
if "cliff28" in SPN:
    c28 = LS_("cliff28"); add(sfx, beep(1200, 0.08, 0.5), c28[0]["start"] + 0.5); add(sfx, beep(1600, 0.1, 0.5), c28[0]["start"] + 0.65)
    add(sfx, noise(0.5, 0.08), c28[1]["start"] + 0.5, 0.9); add(sfx, kick(), c28[1]["start"] + 0.5, 0.8)
    add(sfx, kick(), c28[1]["end"] - 0.8, 1.0)
    for k in range(4): add(sfx, TICK, c28[1]["end"] - 0.6 + k * 0.25, 0.4)

# ---- Day 29: plate crash, soap squeak, laugh thud, glue squelch, door chime, steel plate TANNN (metal ring), chimes, voice-note ping + bus horn
def clang(n_s=1.6):
    n = int(n_s * SR); x = np.arange(n) / SR
    return (sum(a * np.sin(2 * np.pi * f * x) * np.exp(-x * dk) for f, a, dk in ((1180, 1.0, 2.2), (2730, 0.6, 3.0), (4410, 0.4, 4.5), (6020, 0.25, 6.0))) * 0.4).astype(np.float32)
if "hook29" in SPN:
    h29 = LS_("hook29"); add(sfx, noise(0.5, 0.08), h29[0]["start"] + 1.5, 0.8)
    for k in range(4): add(sfx, TICK, h29[0]["start"] + 1.8 + k * 0.25, 0.35)
if "ghafoor29" in SPN:
    g29 = LS_("ghafoor29"); add(sfx, kick(), g29[0]["start"] + 0.1, 0.7); add(sfx, noise(0.4, 0.06), g29[0]["start"] + 0.2, 0.5)
    add(sfx, beep(900, 0.12, 0.3), g29[1]["start"] + 0.4); add(sfx, beep(1300, 0.1, 0.3), g29[1]["start"] + 0.55)
    add(sfx, sad_trombone(), g29[2]["end"] - 0.7, 0.2); add(sfx, kick(), g29[3]["start"] + 0.1, 0.6)
    add(sfx, WHOOSH, g29[4]["start"], 0.5); add(sfx, noise(0.3, 0.1), g29[5]["start"] + 0.1, 0.4); add(sfx, kick(), g29[5]["start"] + 0.15, 0.7)
    add(sfx, sad_trombone(), g29[6]["start"] + 1.4, 0.25)
if "store29" in SPN:
    s29 = LS_("store29"); add(sfx, bell(), s29[0]["start"] + 0.5, 0.3); add(sfx, CHIME, s29[1]["start"] + 0.2, 0.4)
    add(sfx, WHOOSH, s29[3]["start"] + 0.3, 0.5); add(sfx, clang(0.5), s29[3]["start"] + 0.7, 0.3)
    add(sfx, CHIME, s29[3]["start"] + 1.3, 0.5); add(sfx, kick(), s29[3]["end"] - 0.9, 0.7)
if "test29" in SPN:
    t29 = LS_("test29"); add(sfx, WHOOSH, t29[1]["start"], 0.6); add(sfx, kick(), t29[1]["start"] + 0.28, 0.9); add(sfx, clang(), t29[1]["start"] + 0.28, 1.0)
    add(sfx, clang(0.6), t29[1]["start"] + 0.55, 0.4); add(sfx, kick(), t29[2]["start"], 0.7); add(sfx, CHIME, t29[2]["start"] + 0.1, 0.7)
    add(sfx, CHIME, t29[3]["start"] + 0.3, 0.5); add(sfx, CHIME, t29[4]["start"], 0.7)
if "cliff29" in SPN:
    c29 = LS_("cliff29"); add(sfx, beep(1200, 0.08, 0.5), c29[0]["start"] + 0.5); add(sfx, beep(1600, 0.1, 0.5), c29[0]["start"] + 0.65)
    add(sfx, kick(), c29[1]["start"] + 0.1, 0.8); add(sfx, honk(0.5), c29[1]["end"] - 1.2, 0.6); add(sfx, kick(), c29[1]["end"] - 1.2, 1.0)
    for k in range(4): add(sfx, TICK, c29[1]["end"] - 0.6 + k * 0.25, 0.4)

# ---- Day 30: bus horn + stamp, ticket whooshes, angry thuds, phone buzz + alert, bag thud, door + Rauf entry, three-word chimes, laugh, ticket tear, success chimes, bus engine
def buzz30(n_s=0.5):
    n = int(n_s * SR); x = np.arange(n) / SR
    return (np.sign(np.sin(2 * np.pi * 150 * x)) * 0.25 * (np.sin(2 * np.pi * 9 * x) > 0)).astype(np.float32)
if "hook30" in SPN:
    h30 = LS_("hook30"); add(sfx, honk(0.5), h30[0]["start"] + 1.5, 0.6); add(sfx, kick(), h30[0]["start"] + 1.75, 0.9)
if "ward30" in SPN:
    w30 = LS_("ward30"); add(sfx, kick(), w30[0]["start"] + 0.1, 0.7)
    for k in range(3): add(sfx, WHOOSH, w30[0]["start"] + 0.6 + k * 0.12, 0.3)
    add(sfx, CHIME, w30[1]["start"] + 0.2, 0.3); add(sfx, kick(), w30[2]["start"] + 0.1, 0.8)
    add(sfx, buzz30(0.55), w30[3]["start"], 0.8); add(sfx, beep(1200, 0.08, 0.5), w30[4]["start"] + 0.3); add(sfx, kick(), w30[4]["end"] - 0.9, 0.8)
    for k in range(4): add(sfx, TICK, w30[4]["end"] - 0.7 + k * 0.2, 0.35)
    add(sfx, kick(), w30[5]["start"] + 0.1, 0.9); add(sfx, kick(), w30[5]["start"] + 0.4, 0.6)
    add(sfx, sad_trombone(), w30[6]["start"] + 0.6, 0.15)
if "rauf30" in SPN:
    r30 = LS_("rauf30"); add(sfx, bell(), r30[0]["start"] + 0.2, 0.3); add(sfx, WHOOSH, r30[0]["start"] + 0.4, 0.5); add(sfx, kick(), r30[0]["start"] + 1.1, 0.8)
    add(sfx, kick(), r30[1]["start"] + 0.1, 0.6)
    for k in range(3): add(sfx, CHIME, r30[2]["start"] + 0.2 + k * 1.0, 0.5)
    add(sfx, kick(), r30[3]["start"] + 0.2, 0.5); add(sfx, sad_trombone(), r30[3]["end"] - 0.6, 0.2)
if "tear30" in SPN:
    t30 = LS_("tear30")
    for k in range(3): add(sfx, TICK, t30[0]["start"] + k * 0.2, 0.4)
    add(sfx, CHIME, t30[1]["start"] + 0.6, 0.3)
    add(sfx, tear(), t30[2]["start"] + 1.2, 0.9); add(sfx, kick(), t30[2]["start"] + 1.3, 0.8); add(sfx, CHIME, t30[3]["start"], 0.7); add(sfx, CHIME, t30[3]["start"] + 0.2, 0.5)
if "cliff30" in SPN:
    c30 = LS_("cliff30"); add(sfx, engine(2.0), c30[0]["start"], 0.3); add(sfx, honk(0.4), c30[0]["start"] + 0.4, 0.4)
    add(sfx, kick(), c30[1]["start"] + 0.1, 0.8); add(sfx, kick(), c30[1]["end"] - 1.1, 1.0)
    for k in range(4): add(sfx, TICK, c30[1]["end"] - 0.6 + k * 0.25, 0.4)
    add(sfx, engine(2.5), c30[2]["start"], 0.35)

# ---- Day 31: calendar ticks + stamp, money chime, idea chime, Rauf laugh beat, milk thud, guard whistle, cart roll, cold shiver,
# Bilal's shout + crowd rush whooshes, cup ticks, cash chimes, success chimes, phone buzz + alert, three ticks
if "hook31" in SPN:
    h31 = LS_("hook31")
    for k in range(6): add(sfx, TICK, h31[0]["start"] + 1.5 + k * 0.2, 0.4)
    add(sfx, kick(), h31[0]["start"] + 1.75, 0.9); add(sfx, kick(), h31[0]["end"] - 0.5, 0.7)
if "plan31" in SPN:
    p31 = LS_("plan31"); add(sfx, kick(), p31[0]["start"] + 0.9, 0.7); add(sfx, CHIME, p31[0]["start"] + 1.0, 0.4); add(sfx, kick(), p31[0]["end"] - 1.0, 0.6)
    add(sfx, CHIME, p31[1]["start"] + 0.2, 0.6); add(sfx, WHOOSH, p31[2]["start"] - 0.3, 0.5); add(sfx, bell(), p31[2]["start"] - 0.2, 0.25)
    add(sfx, kick(), p31[3]["start"] + 0.3, 0.6); add(sfx, kick(), p31[3]["end"] - 0.9, 0.9)
if "gate31" in SPN:
    g31 = LS_("gate31"); add(sfx, whistle(0.9), g31[0]["start"], 0.8); add(sfx, kick(), g31[0]["start"] + 0.05, 0.7)
    add(sfx, scrape(0.6), g31[1]["end"] - 0.3, 0.4); add(sfx, engine(1.5), g31[2]["start"], 0.2)
    add(sfx, sad_trombone(), g31[2]["end"] - 0.5, 0.15)
    for k in range(4): add(sfx, TICK, g31[3]["start"] + k * 0.25, 0.35)
if "sell31" in SPN:
    s31 = LS_("sell31"); add(sfx, WHOOSH, s31[0]["start"], 0.6); add(sfx, kick(), s31[0]["start"] + 0.3, 0.7)
    add(sfx, CHIME, s31[1]["start"] + 0.1, 0.4); add(sfx, kick(), s31[2]["start"] + 0.05, 1.0)
    for k in range(3): add(sfx, WHOOSH, s31[2]["start"] + k * 0.15, 0.4)
    for k in range(6): add(sfx, TICK, s31[3]["start"] + 0.2 + k * 0.28, 0.3)
    add(sfx, kick(), s31[4]["start"] + 1.4, 0.4)
    for k in range(5): add(sfx, beep(900 + k * 120, 0.06, 0.35), s31[5]["start"] + 0.1 + k * 0.22)
    add(sfx, kick(), s31[5]["end"] - 0.9, 0.8); add(sfx, CHIME, s31[5]["end"] - 0.8, 0.6)
    add(sfx, CHIME, s31[6]["start"], 0.7); add(sfx, CHIME, s31[6]["start"] + 0.2, 0.5)
if "cliff31" in SPN:
    c31 = LS_("cliff31"); add(sfx, buzz30(0.5), c31[0]["start"] + 1.1, 0.8); add(sfx, beep(1200, 0.08, 0.5), c31[0]["start"] + 1.4)
    add(sfx, kick(), c31[1]["start"] + 0.1, 0.9)
    for k in range(3): add(sfx, kick(), c31[1]["start"] + 2.0 + k * 0.6, 0.5)
    for k in range(4): add(sfx, TICK, c31[1]["end"] - 0.6 + k * 0.25, 0.4)

# ---- Day 32: clock ticks, cricket chirp-tick + sad trombone (empty college), Bilal whoosh, vroom, phone beep, class laugh, tip chime, heartbeat-kick
if "hook32" in SPN:
    h32 = LS_("hook32")
    for k in range(6): add(sfx, TICK, h32[0]["start"] + 1.4 + k * 0.25, 0.4)
    add(sfx, kick(), h32[0]["end"] - 0.6, 0.8)
if "chai32" in SPN:
    c32 = LS_("chai32"); add(sfx, CHIME, c32[0]["start"] + 0.2, 0.4)
    add(sfx, sad_trombone(), c32[1]["end"] - 0.9, 0.15); add(sfx, kick(), c32[1]["start"] + 1.6, 0.6)
    add(sfx, WHOOSH, c32[2]["start"] - 0.3, 0.6); add(sfx, kick(), c32[3]["start"] + 0.8, 0.8)
if "office32" in SPN:
    o32 = LS_("office32"); add(sfx, engine(0.9), o32[0]["start"], 0.35); add(sfx, kick(), o32[0]["start"] + 0.1, 0.8)
    for k in range(3): add(sfx, beep(1200, 0.08, 0.5), o32[1]["start"] + 1.5 + k * 0.18)
    add(sfx, kick(), o32[2]["end"] - 1.0, 0.9)
if "class32" in SPN:
    k32 = LS_("class32"); add(sfx, WHOOSH, k32[0]["start"], 0.5); add(sfx, kick(), k32[0]["start"] + 1.3, 0.7)
    add(sfx, kick(), k32[2]["end"] - 0.3, 0.6); add(sfx, kick(), k32[3]["start"], 1.0)
    for k in range(5): add(sfx, TICK, k32[3]["start"] + k * 0.1, 0.3)
    add(sfx, kick(), k32[4]["end"] - 1.0, 0.7)
if "sir32" in SPN:
    r32 = LS_("sir32"); add(sfx, CHIME, r32[1]["start"] + 1.2, 0.5)
    add(sfx, kick(), r32[2]["start"] + 0.1, 0.8); add(sfx, CHIME, r32[2]["start"] + 1.4, 0.7); add(sfx, CHIME, r32[2]["start"] + 1.6, 0.5)
if "cliff32" in SPN:
    f32 = LS_("cliff32"); add(sfx, WHOOSH, f32[0]["start"], 0.4)
    for k in range(3): add(sfx, kick(), f32[1]["start"] + k * 0.5, 0.6)

# ---- Day 33: sputter (phat phat) + engine die, sad trombone, Bilal whoosh, water glug/cough, push scrape, pump ticks + chime, buzz call
def sputter33(n=3):
    out = np.zeros(int(1.2 * SR), np.float32)
    for k in range(n):
        seg = noise(0.12, 25) * 0.9; i0 = int((0.05 + k * 0.33) * SR); out[i0:i0 + len(seg)] += seg[:len(out) - i0]
    return out
if "hook33" in SPN:
    h33 = LS_("hook33"); add(sfx, sputter33(2), h33[0]["start"] + 0.2, 0.6); add(sfx, kick(), h33[0]["end"] - 0.6, 0.8)
if "class33" in SPN:
    c33 = LS_("class33"); add(sfx, CHIME, c33[0]["start"] + 0.2, 0.3); add(sfx, kick(), c33[0]["end"] - 0.6, 0.7); add(sfx, WHOOSH, c33[1]["start"], 0.4)
if "ride33" in SPN:
    r33 = LS_("ride33"); add(sfx, engine(1.4), r33[0]["start"], 0.35); add(sfx, sputter33(3), r33[0]["start"] + 1.1, 0.7)
    add(sfx, kick(), r33[1]["start"], 1.0); add(sfx, sad_trombone(), r33[1]["start"] + 0.05, 0.2)
if "bilal33" in SPN:
    b33 = LS_("bilal33"); add(sfx, WHOOSH, b33[0]["start"] + 0.2, 0.6); add(sfx, kick(), b33[1]["end"] - 0.6, 0.6)
    add(sfx, sputter33(3), b33[2]["start"] + 1.1, 0.7); add(sfx, kick(), b33[2]["end"] - 0.7, 0.9)
    add(sfx, sad_trombone(), b33[3]["end"] - 1.0, 0.15)
if "push33" in SPN:
    p33 = LS_("push33"); add(sfx, scrape(1.0), p33[0]["start"] + 0.4, 0.35); add(sfx, kick(), p33[1]["start"] + 0.9, 0.6)
    add(sfx, CHIME, p33[2]["end"] - 1.0, 0.4)
if "pump33" in SPN:
    q33 = LS_("pump33")
    for k in range(8): add(sfx, TICK, q33[0]["start"] + 0.3 + k * 0.22, 0.35)
    add(sfx, CHIME, q33[0]["start"] + 2.2, 0.5); add(sfx, kick(), q33[1]["start"] + 0.1, 0.8); add(sfx, sad_trombone(), q33[1]["end"] - 1.0, 0.12)
    add(sfx, CHIME, q33[3]["start"], 0.7); add(sfx, CHIME, q33[3]["start"] + 0.2, 0.5)
if "cliff33" in SPN:
    f33 = LS_("cliff33"); add(sfx, buzz30(0.5), f33[0]["start"] + 0.1, 0.8); add(sfx, beep(1200, 0.08, 0.5), f33[0]["start"] + 0.7)
    for k in range(3): add(sfx, kick(), f33[1]["start"] + k * 0.5, 0.7)

# ---- Day 34: video-call buzz, angry kick, Sadia chime, Bilal whoosh + laugh-kicks, morning chime, rival whoosh + sad trombone, crunch, till beeps, voice note
if "hook34" in SPN:
    h34 = LS_("hook34"); add(sfx, buzz30(0.5), h34[0]["start"] + 0.9, 0.7); add(sfx, kick(), h34[0]["end"] - 0.8, 0.8)
if "call34" in SPN:
    c34 = LS_("call34"); add(sfx, kick(), c34[0]["start"] + 0.05, 0.9); add(sfx, CHIME, c34[1]["start"] + 0.1, 0.35)
    add(sfx, kick(), c34[2]["start"] + 1.2, 0.7); add(sfx, WHOOSH, c34[3]["start"] - 0.2, 0.6)
    add(sfx, kick(), c34[4]["start"] + 1.6, 0.9); add(sfx, sad_trombone(), c34[4]["end"] - 1.0, 0.12)
if "gate34" in SPN:
    g34 = LS_("gate34"); add(sfx, CHIME, g34[0]["start"] + 0.2, 0.4); add(sfx, WHOOSH, g34[0]["start"] + 0.6, 0.4)
    add(sfx, kick(), g34[1]["end"] - 0.6, 0.8)
if "rival34" in SPN:
    r34 = LS_("rival34"); add(sfx, WHOOSH, r34[0]["start"] + 0.3, 0.6); add(sfx, kick(), r34[0]["end"] - 0.8, 0.8)
    add(sfx, kick(), r34[1]["start"] + 0.02, 1.0); add(sfx, sad_trombone(), r34[1]["start"] + 0.05, 0.18)
    add(sfx, WHOOSH, r34[2]["start"] - 0.2, 0.5); add(sfx, kick(), r34[3]["start"] + 0.8, 0.7)
if "combo34" in SPN:
    m34 = LS_("combo34"); add(sfx, CHIME, m34[0]["start"] + 1.3, 0.5); add(sfx, kick(), m34[0]["end"] - 0.9, 0.9)
    add(sfx, scrape(0.25), m34[1]["start"] + 0.5, 0.4)
    for k in range(3): add(sfx, WHOOSH, m34[1]["end"] - 1.0 + k * 0.15, 0.35)
if "win34" in SPN:
    w34 = LS_("win34"); add(sfx, kick(), w34[0]["start"] + 1.3, 0.7)
    for k in range(5): add(sfx, beep(900 + k * 120, 0.06, 0.35), w34[1]["start"] + 0.1 + k * 0.25)
    add(sfx, kick(), w34[1]["end"] - 0.9, 0.8); add(sfx, CHIME, w34[1]["end"] - 0.8, 0.6)
    add(sfx, CHIME, w34[2]["start"], 0.7); add(sfx, CHIME, w34[2]["start"] + 0.2, 0.5)
if "cliff34" in SPN:
    f34 = LS_("cliff34"); add(sfx, beep(1200, 0.08, 0.5), f34[0]["start"] + 0.5); add(sfx, beep(1500, 0.06, 0.4), f34[0]["start"] + 0.62)
    for k in range(3): add(sfx, kick(), f34[1]["start"] + 0.8 + k * 0.5, 0.7)

# ---- Cold-open hook sting (owner, 2026-11-19: ear-catching start so people don't skip): boom + crack + brass stab + whoosh at 0 s
# ---- Day 35: bus horn + kick (Ammi arrives), stamp kicks, slurp, sad trombone (cheeni zyada), Ghafoor whoosh, till beeps, laugh kicks, phone ring
if "hook35" in SPN:
    h35 = LS_("hook35"); add(sfx, honk(0.45), h35[0]["start"] + 0.5, 0.6); add(sfx, kick(), h35[0]["end"] - 1.0, 0.8)
if "adda35" in SPN:
    a35 = LS_("adda35"); add(sfx, kick(), a35[0]["end"] - 1.3, 0.9); add(sfx, CHIME, a35[1]["start"] + 0.3, 0.35)
if "test35" in SPN:
    t35 = LS_("test35"); add(sfx, WHOOSH, t35[0]["start"] + 0.1, 0.4); add(sfx, kick(), t35[0]["end"] - 1.0, 0.7)
    add(sfx, scrape(0.35), t35[2]["start"] + 0.05, 0.35)
    add(sfx, kick(), t35[3]["start"] + 0.6, 0.9); add(sfx, sad_trombone(), t35[3]["start"] + 0.7, 0.14)
if "ghafoor35" in SPN:
    g35 = LS_("ghafoor35"); add(sfx, WHOOSH, g35[0]["start"] + 0.2, 0.6)
    add(sfx, kick(), g35[1]["end"] - 1.0, 0.9); add(sfx, kick(), g35[2]["start"] + 0.05, 1.0)
if "hisaab35" in SPN:
    s35 = LS_("hisaab35")
    for k in range(4): add(sfx, beep(900 + k * 120, 0.06, 0.35), s35[0]["start"] + 0.3 + k * 0.25)
    add(sfx, WHOOSH, s35[1]["start"] + 0.2, 0.5); add(sfx, kick(), s35[1]["start"] + 0.9, 0.8); add(sfx, CHIME, s35[2]["start"] + 0.5, 0.4)
    for k in range(3): add(sfx, kick(), s35[3]["start"] + 1.3 + k * 0.3, 0.5)
if "win35" in SPN:
    w35 = LS_("win35"); add(sfx, kick(), w35[0]["end"] - 1.2, 0.9); add(sfx, CHIME, w35[0]["end"] - 1.1, 0.6)
    add(sfx, CHIME, w35[2]["start"], 0.7); add(sfx, CHIME, w35[2]["start"] + 0.2, 0.5)
if "cliff35" in SPN:
    f35 = LS_("cliff35"); add(sfx, ring(1.2), f35[0]["start"] + 0.4, 0.5)
    for k in range(3): add(sfx, kick(), f35[1]["start"] + 0.6 + k * 0.5, 0.7)

# ---- Day 36: angry stomp kicks (Sadia's Abbu), finger-point whoosh, face-off thunder kicks, Bilal whoosh + "fraud" kick, page flips, till beeps, siren blips
if "hook36" in SPN:
    h36 = LS_("hook36"); add(sfx, kick(), h36[0]["start"] + 0.3, 0.6); add(sfx, kick(), h36[0]["start"] + 0.7, 0.6); add(sfx, kick(), h36[0]["end"] - 0.8, 0.8)
if "gate36" in SPN:
    g36 = LS_("gate36"); add(sfx, kick(), g36[0]["start"] + 0.1, 0.8); add(sfx, WHOOSH, g36[1]["start"] + 0.1, 0.5); add(sfx, kick(), g36[2]["start"] + 0.05, 0.9)
if "face36" in SPN:
    f36 = LS_("face36"); add(sfx, WHOOSH, f36[0]["start"], 0.6)
    for k in range(3): add(sfx, kick(), f36[0]["start"] + 0.4 + k * 0.25, 0.6)
    add(sfx, kick(), f36[2]["start"], 1.0); add(sfx, noise(0.5, 0.2), f36[2]["start"], 0.5); add(sfx, sad_trombone(), f36[2]["start"] + 0.05, 0.12)
if "bilal36" in SPN:
    b36 = LS_("bilal36"); add(sfx, WHOOSH, b36[0]["start"] + 0.2, 0.7); add(sfx, CHIME, b36[1]["start"] + 0.2, 0.4)
    add(sfx, kick(), b36[2]["start"] + 0.05, 1.0); add(sfx, sad_trombone(), b36[2]["end"] - 0.3, 0.14)
if "register36" in SPN:
    r36 = LS_("register36"); add(sfx, WHOOSH, r36[1]["start"] + 0.1, 0.4)
    for k in range(3): add(sfx, noise(0.08, 0.02), r36[2]["start"] + k * 0.18, 0.5)
    add(sfx, kick(), r36[3]["start"] + 0.9, 0.8); add(sfx, CHIME, r36[3]["start"] + 1.0, 0.6); add(sfx, CHIME, r36[4]["start"] + 1.2, 0.4)
if "win36" in SPN:
    w36 = LS_("win36"); add(sfx, kick(), w36[0]["start"] + 1.2, 0.8); add(sfx, CHIME, w36[0]["start"] + 1.3, 0.5)
    for k in range(4): add(sfx, beep(900 + k * 120, 0.06, 0.35), w36[1]["start"] + 0.2 + k * 0.25)
    add(sfx, CHIME, w36[2]["start"], 0.7); add(sfx, CHIME, w36[2]["start"] + 0.2, 0.5)
if "cliff36" in SPN:
    c36 = LS_("cliff36"); add(sfx, engine(1.6), c36[0]["start"] + 0.1, 0.5)
    for k in range(4): add(sfx, beep([880, 660][k % 2], 0.22, 0.4), c36[0]["start"] + 0.8 + k * 0.26)
    for k in range(3): add(sfx, kick(), c36[1]["start"] + 0.4 + k * 0.5, 0.7)
    add(sfx, scrape(0.8), c36[1]["start"] + 0.5, 0.4)

# ---- Day 37: truck engine + siren blips, running footsteps, padlock clank, challan stamp, bars slam gag, notes whoosh, clock ticks, notice sting
if "hook37" in SPN:
    h37 = LS_("hook37"); add(sfx, engine(1.6), h37[0]["start"], 0.5)
    for k in range(3): add(sfx, beep([880, 660][k % 2], 0.2, 0.35), h37[0]["start"] + 0.5 + k * 0.26)
if "chase37" in SPN:
    c37 = LS_("chase37"); add(sfx, engine(2.0), c37[0]["start"], 0.5)
    for k in range(8): add(sfx, noise(0.05, 0.015), c37[0]["start"] + k * 0.3, 0.5)
    add(sfx, sad_trombone(), c37[1]["start"] + 1.6, 0.18); add(sfx, WHOOSH, c37[2]["start"], 0.5)
    for k in range(5): add(sfx, TICK, c37[2]["start"] + 0.3 + k * 0.35, 0.35)
if "godown37" in SPN:
    g37 = LS_("godown37"); add(sfx, kick(), g37[0]["end"] - 0.5, 0.8); add(sfx, noise(0.2, 0.05), g37[0]["end"] - 0.5, 0.4)
    add(sfx, kick(), g37[1]["start"], 1.0); add(sfx, kick(), g37[2]["start"] + 0.9, 0.8)
    add(sfx, sad_trombone(), g37[3]["start"] + 1.0, 0.2)
if "bilal37" in SPN:
    b37 = LS_("bilal37"); add(sfx, WHOOSH, b37[0]["start"], 0.6); add(sfx, CHIME, b37[0]["start"] + 0.3, 0.3)
    add(sfx, kick(), b37[1]["end"] - 0.55, 1.0); add(sfx, scrape(0.4), b37[1]["end"] - 0.55, 0.4)
if "split37" in SPN:
    s37 = LS_("split37"); add(sfx, kick(), s37[0]["start"] + 1.5, 0.7)
    add(sfx, WHOOSH, s37[1]["start"] + 0.6, 0.5); add(sfx, WHOOSH, s37[1]["start"] + 0.9, 0.5)
    add(sfx, CHIME, s37[1]["end"] - 0.8, 0.7); add(sfx, scrape(0.6), s37[1]["end"] - 0.7, 0.3)
if "office37" in SPN:
    o37 = LS_("office37")
    for k in range(9): add(sfx, noise(0.05, 0.015), o37[0]["start"] + k * 0.28, 0.5)
    add(sfx, TICK, o37[1]["start"], 0.8); add(sfx, kick(), o37[1]["start"] + 0.05, 0.8); add(sfx, CHIME, o37[1]["start"] + 0.1, 0.5)
    add(sfx, kick(), o37[2]["start"] + 2.0, 0.8); add(sfx, CHIME, o37[2]["start"] + 2.1, 0.5)
if "win37" in SPN:
    w37 = LS_("win37")
    for k in range(4): add(sfx, beep(900 + k * 120, 0.06, 0.35), w37[0]["start"] + 0.2 + k * 0.25)
    add(sfx, CHIME, w37[1]["start"], 0.7); add(sfx, CHIME, w37[1]["start"] + 0.2, 0.5)
if "cliff37" in SPN:
    c37b = LS_("cliff37"); add(sfx, WHOOSH, c37b[0]["start"] + 0.8, 0.6)
    add(sfx, kick(), c37b[1]["start"] + 0.8, 1.0); add(sfx, noise(0.5, 0.2), c37b[1]["start"] + 0.8, 0.4)
    for k in range(3): add(sfx, kick(), c37b[1]["start"] + 1.2 + k * 0.45, 0.6)

# ---- Day 38: notice sting, clock ticks, queue murmur, price-drop stamp, sparkle + bars-slam gag, crowd cheer + bat crack, cash beeps, shutter, stamp thud
def cheer38(n_s):
    m = int(n_s * SR); xx = np.arange(m) / SR
    w = np.convolve(rng.standard_normal(m), np.ones(6) / 6, mode="same") * (0.8 + 0.2 * np.sin(xx * 23))   # soft crowd roar
    return (w * 0.6 * np.minimum(1, xx / 0.15) * np.minimum(1, (n_s - xx) / 0.4)).astype(np.float32)
if "hook38" in SPN:
    h38 = LS_("hook38"); add(sfx, kick(), h38[0]["start"] + 1.6, 0.6)
if "office38" in SPN:
    o38 = LS_("office38"); add(sfx, kick(), o38[0]["end"] - 1.2, 0.9)
    for k in range(4): add(sfx, TICK, o38[0]["end"] - 1.0 + k * 0.3, 0.35)
    add(sfx, CHIME, o38[1]["start"] + 0.4, 0.4); add(sfx, sad_trombone(), o38[2]["end"] - 0.9, 0.18)
if "rival38" in SPN:
    r38 = LS_("rival38"); add(sfx, kick(), r38[0]["end"] - 0.6, 0.9); add(sfx, kick(), r38[1]["start"], 1.0)
    for k in range(6): add(sfx, noise(0.05, 0.015), r38[1]["start"] + k * 0.22, 0.45)
if "bilal38" in SPN:
    b38 = LS_("bilal38"); add(sfx, WHOOSH, b38[0]["start"], 0.6); add(sfx, CHIME, b38[0]["start"] + 1.6, 0.4)
    add(sfx, kick(), b38[1]["end"] - 0.5, 1.0); add(sfx, scrape(0.4), b38[1]["end"] - 0.5, 0.4)
    for k in range(3): add(sfx, beep([880, 660][k % 2], 0.18, 0.3), b38[1]["end"] - 0.3 + k * 0.22)
if "ground38" in SPN:
    g38 = LS_("ground38"); add(sfx, cheer38(1.6), g38[0]["start"], 0.25); add(sfx, cheer38(2.0), g38[1]["start"] + 1.0, 0.3)
    add(sfx, noise(0.04, 0.008), g38[2]["start"], 1.0); add(sfx, kick(), g38[2]["start"], 0.7); add(sfx, cheer38(1.4), g38[2]["start"] + 0.1, 0.45)
    for k in range(4): add(sfx, beep(900 + k * 120, 0.06, 0.35), g38[3]["start"] + 1.0 + k * 0.22)
if "ammi38" in SPN:
    a38 = LS_("ammi38"); add(sfx, kick(), a38[0]["start"] + 0.9, 0.8); add(sfx, WHOOSH, a38[1]["start"] - 0.2, 0.5)
    add(sfx, CHIME, a38[2]["start"], 0.6); add(sfx, CHIME, a38[2]["start"] + 0.25, 0.4)
if "permit38" in SPN:
    p38 = LS_("permit38")
    for k in range(7): add(sfx, noise(0.05, 0.015), p38[0]["start"] + k * 0.13, 0.5)
    add(sfx, scrape(1.8), p38[0]["start"] + 0.2, 0.25); add(sfx, TICK, p38[0]["start"], 0.6)
    add(sfx, kick(), p38[0]["end"] - 0.5, 1.0); add(sfx, kick(), p38[1]["start"], 1.0); add(sfx, CHIME, p38[1]["start"] + 0.1, 0.6)
if "win38" in SPN:
    w38 = LS_("win38"); add(sfx, CHIME, w38[0]["start"] + 1.4, 0.5)
    add(sfx, CHIME, w38[1]["start"], 0.7); add(sfx, CHIME, w38[1]["start"] + 0.2, 0.5)
if "cliff38" in SPN:
    c38 = LS_("cliff38"); add(sfx, WHOOSH, c38[0]["start"], 0.6)
    add(sfx, kick(), c38[0]["start"] + 0.9, 1.0); add(sfx, noise(0.5, 0.2), c38[0]["start"] + 0.9, 0.4)
    for k in range(3): add(sfx, kick(), c38[0]["start"] + 1.4 + k * 0.45, 0.6)

# ---- Day 39: Seth's anger stings, kettle snatch, cooker seeti + chai splash/rain gag, slurp, deal chimes, free-chai sting
if "hook39" in SPN:
    h39 = LS_("hook39"); add(sfx, kick(), h39[0]["start"] + 2.0, 0.6)
if "rauf39" in SPN:
    r39 = LS_("rauf39"); add(sfx, WHOOSH, r39[0]["start"], 0.5); add(sfx, kick(), r39[0]["end"] - 0.6, 0.8)
    add(sfx, kick(), r39[2]["end"] - 0.9, 1.0); add(sfx, noise(0.3, 0.12), r39[2]["end"] - 0.9, 0.35)
if "ketli39" in SPN:
    k39 = LS_("ketli39"); add(sfx, scrape(0.4), k39[0]["start"] + 1.0, 0.5); add(sfx, WHOOSH, k39[0]["start"] + 1.0, 0.5)
    add(sfx, sad_trombone(), k39[1]["start"] - 0.2, 0.22)
    for k in range(4): add(sfx, TICK, k39[2]["start"] + 0.3 + k * 0.4, 0.4)
if "bilal39" in SPN:
    b39 = LS_("bilal39"); add(sfx, WHOOSH, b39[0]["start"], 0.6); add(sfx, CHIME, b39[0]["start"] + 1.2, 0.4)
    add(sfx, whistle(1.2), b39[1]["start"] + 0.05, 0.35); add(sfx, kick(), b39[2]["start"] - 0.2, 1.0); add(sfx, noise(0.5, 0.2), b39[2]["start"] - 0.2, 0.5)
    add(sfx, rainfx(2.6), b39[2]["start"], 0.3)
if "hotel39" in SPN:
    o39 = LS_("hotel39"); add(sfx, WHOOSH, o39[0]["start"], 0.4); add(sfx, noise(0.45, 0.25), o39[2]["start"], 0.3)
    add(sfx, CHIME, o39[3]["start"], 0.6); add(sfx, CHIME, o39[3]["start"] + 0.2, 0.4)
if "deal39" in SPN:
    d39 = LS_("deal39")
    for k in range(3): add(sfx, beep(900 + k * 120, 0.06, 0.35), d39[0]["start"] + 1.6 + k * 0.25)
    add(sfx, kick(), d39[1]["start"] + 0.9, 0.9); add(sfx, CHIME, d39[1]["start"] + 1.0, 0.5); add(sfx, scrape(0.3), d39[2]["start"] + 0.6, 0.4)
if "win39" in SPN:
    w39 = LS_("win39"); add(sfx, kick(), w39[0]["start"], 0.8); add(sfx, CHIME, w39[0]["start"] + 1.0, 0.5)
    add(sfx, CHIME, w39[1]["start"], 0.7); add(sfx, CHIME, w39[1]["start"] + 0.2, 0.5)
if "cliff39" in SPN:
    c39 = LS_("cliff39"); add(sfx, WHOOSH, c39[0]["start"], 0.6)
    add(sfx, kick(), c39[0]["start"] + 1.8, 1.0); add(sfx, noise(0.5, 0.2), c39[0]["start"] + 1.8, 0.4)
    for k in range(3): add(sfx, kick(), c39[0]["start"] + 2.3 + k * 0.45, 0.6)

# ---- Day 47: scam reveal stamp, office laugh beat, proof chime, "rishta khatam" stamp, threat message buzz
if "photo47" in SPN:
    p47 = LS_("photo47"); add(sfx, kick(), p47[3]["start"] + 0.02, 1.0); add(sfx, noise(0.3, 0.1), p47[3]["start"] + 0.02, 0.5)
if "daftar47" in SPN:
    d47 = LS_("daftar47"); add(sfx, kick(), d47[2]["start"] + 0.1, 0.7)
    add(sfx, kick(), d47[3]["start"] + 0.02, 0.9); add(sfx, sad_trombone(), d47[3]["start"] + 0.05, 0.4)
if "proof47" in SPN:
    q47 = LS_("proof47"); add(sfx, WHOOSH, q47[0]["start"] - 0.2, 0.6); add(sfx, CHIME, q47[1]["start"] + 0.3, 0.5)
    add(sfx, kick(), q47[2]["start"] + 0.1, 0.9); add(sfx, CHIME, q47[2]["start"] + 0.2, 0.6)
if "cliff47" in SPN:
    c47 = LS_("cliff47")
    for k in range(3): add(sfx, beep(880, 0.08, 0.5), c47[0]["start"] + 0.1 + k * 0.18)
    add(sfx, kick(), c47[0]["start"] + 2.4, 1.0)
# ---- Day 48: truck engine, "bik gaya" stamp, Bilal's sheepish trombone, sticker rip + "naqli" stamp, run-away whoosh, gullak chime, thana call
if "hook48" in SPN:
    add(sfx, engine(2.4), 0.3, 0.35)
if "truck48" in SPN:
    t48 = LS_("truck48"); add(sfx, kick(), t48[2]["start"] + 0.02, 1.0); add(sfx, noise(0.3, 0.1), t48[2]["start"] + 0.02, 0.5)
if "bilal48" in SPN:
    b48 = LS_("bilal48"); add(sfx, kick(), b48[1]["start"] + 0.05, 0.7); add(sfx, sad_trombone(), b48[2]["start"] + 1.2, 0.35)
if "reveal48" in SPN:
    r48 = LS_("reveal48"); add(sfx, scrape(0.4), r48[1]["start"] - 0.7, 0.6)
    add(sfx, kick(), r48[1]["start"] + 0.02, 1.0); add(sfx, WHOOSH, r48[2]["start"] + 0.9, 0.6)
if "win48" in SPN:
    w48 = LS_("win48"); add(sfx, WHOOSH, w48[0]["start"], 0.6); add(sfx, CHIME, w48[1]["start"] + 1.2, 0.7)
if "cliff48" in SPN:
    c48 = LS_("cliff48")
    for k in range(3): add(sfx, beep(880, 0.08, 0.5), c48[0]["start"] + 0.1 + k * 0.18)
    add(sfx, kick(), c48[0]["start"] + 2.4, 1.0)
# ---- Style 2 (owner, 2026-12-05: "more like the famous reels"): whoosh on every camera cut, a punch on wordless beats,
# and a quiet ambience bed per scene (street murmur by day, crickets + fan hum at night) so the reel never sounds empty.
_M2 = json.load(open(f"{D}/meta.json")) if os.path.exists(f"{D}/meta.json") else {}
if _M2.get("style", 1) >= 2:
    for k_, sc_ in enumerate(scenes):
        if k_ > 0: add(sfx, WHOOSH, max(0, sc_["vstart"] - 0.12), 0.35)
    for l_ in tl:
        if l_.get("mode") == "beat": add(sfx, kick(), l_["start"] + 0.02, 0.7); add(sfx, noise(0.25, 0.08), l_["start"] + 0.02, 0.25)
    amb = _M2.get("ambience", {})
    for sc_ in scenes:
        kind = amb.get(sc_["scene"], "")
        n_s = sc_["vend"] - sc_["vstart"]
        if n_s <= 0.2 or not kind: continue
        m_ = int(n_s * SR); xx = np.arange(m_) / SR
        if kind == "street":
            bed = np.convolve(rng.standard_normal(m_), np.ones(40) / 40, mode="same") * (0.6 + 0.4 * np.sin(xx * 0.9))
            bed = bed.astype(np.float32) * 0.9
            for j in range(int(n_s / 2.5)): add(sfx, honk(0.18), sc_["vstart"] + 0.8 + j * 2.5 + (j % 3) * 0.4, 0.08)
        elif kind == "night":
            bed = (crickets(n_s)[:m_] * 0.5 + np.sin(2 * np.pi * 50 * xx).astype(np.float32) * 0.02)
        elif kind == "hospital":
            bed = np.convolve(rng.standard_normal(m_), np.ones(80) / 80, mode="same").astype(np.float32) * 0.6
            for j in range(int(n_s / 1.0)): add(sfx, beep(1050, 0.08, 0.3), sc_["vstart"] + 0.3 + j * 1.0, 0.25)
        else: continue
        bed = np.pad(bed[:m_], (0, max(0, m_ - len(bed))))
        fd = np.minimum(1, np.minimum(xx / 0.3, (n_s - xx) / 0.3)).astype(np.float32)
        add(sfx, (bed[:m_] * fd).astype(np.float32), sc_["vstart"], 0.5)
HOOK = _DAY >= 15 or "hook" in (json.load(open(f"{D}/meta.json")) if os.path.exists(f"{D}/meta.json") else {})
if HOOK:
    n_ = int(0.9 * SR); x_ = np.arange(n_) / SR
    boom = (np.sin(2 * np.pi * (48 + 60 * np.exp(-x_ * 18)) * x_) * np.exp(-x_ * 4.5)).astype(np.float32)
    crack = (rng.standard_normal(int(0.12 * SR)) * np.exp(-np.arange(int(0.12 * SR)) / SR * 40)).astype(np.float32)
    def stab(f0, n_s=0.32):
        m = int(n_s * SR); xx = np.arange(m) / SR
        return (sum(((xx * f) % 1 * 2 - 1) for f in (f0, f0 * 1.26, f0 * 1.5, f0 * 2)) * 0.18 * np.minimum(1, xx / 0.006) * np.exp(-xx * 7)).astype(np.float32)
    add(sfx, boom, 0.0, 1.0); add(sfx, kick(), 0.0, 1.0); add(sfx, crack, 0.0, 0.7)
    add(sfx, stab(220), 0.02, 0.9); add(sfx, stab(277), 0.55, 0.8)
    add(sfx, WHOOSH, 1.15, 0.6)   # out of the cold open into the story
night = next((s for s in scenes if s["scene"] == "night"), None)
if night: add(sfx, crickets(night["vend"] - night["vstart"]), night["vstart"])

venv = np.convolve(np.abs(voice), np.ones(int(0.12 * SR)) / int(0.12 * SR), mode="same")
duck = 1 - 0.5 * np.clip(venv / (venv.max() * 0.25 + 1e-9), 0, 1)
fade = np.ones(N, np.float32)
if not HOOK: fade[:int(0.4 * SR)] = np.linspace(0, 1, int(0.4 * SR))
fade[-int(1.4 * SR):] = np.linspace(1, 0, int(1.4 * SR)); 
mix = voice + music * 0.55 * duck * fade + sfx * 0.6
mix = mix / (np.abs(mix).max() + 1e-9) * 0.95
mix.astype(np.float32).tofile(f"{D}/mix.f32")
subprocess.check_call(["ffmpeg", "-y", "-v", "error", "-f", "f32le", "-ar", str(SR), "-ac", "1", "-i", f"{D}/mix.f32",
                       "-af", "highpass=f=60,acompressor=threshold=-18dB:ratio=3:attack=5:release=120,loudnorm=I=-14:TP=-1.5:LRA=9",
                       "-ar", str(SR), "-ac", "2", f"{D}/mix.wav"])
print("total", round(TOTAL, 2), [(s["scene"], round(s["vstart"], 1)) for s in scenes])
