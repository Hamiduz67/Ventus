import bpy, bmesh, math, json, os, blf, random
from mathutils import Vector
D = r"D:\Claude Videos\Road Layers\ep008"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TEMPO = 1.12; FPS = 24; DUR = 29.9
Wd = json.load(open(D + r"\words8.json"))
words = [(w_, a_, b_, i_) for i_, w_, a_, b_ in Wd["words"]]; ss = Wd["sent_start"]; se = Wd["sent_end"]
def F(t): return int(round(t / TEMPO * FPS)) + 1
def lin(c): 
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def C(r, g, b): return (lin(r), lin(g), lin(b))
# ---------- purge my own previous data
old = bpy.data.scenes.get("EP008")
if old: bpy.data.scenes.remove(old)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds, bpy.data.actions):
    for d in [x for x in coll if x.name.startswith("EP8_")]: coll.remove(d)
sc = bpy.data.scenes.new("EP008")
ref = None
r = sc.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100; r.fps = FPS
sc.frame_start = 1; sc.frame_end = int(DUR * FPS)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("EP8_World"); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.23, 0.5, 0.75, 1); sc.world = w
vf = bpy.data.fonts.load(FONT, check_existing=True)
fid = blf.load(FONT)
def tw(txt, size):  # width in world units of text at curve size
    blf.size(fid, 100); return blf.dimensions(fid, txt)[0] / 100.0 * size * 1.0
def link(o): sc.collection.objects.link(o); return o
# ---------- materials
def mat(name, rgb, emit=False, rough=0.75, alpha=1.0):
    m = bpy.data.materials.new("EP8_" + name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    if emit:
        n = nt.nodes.new('ShaderNodeEmission'); n.inputs['Color'].default_value = (*rgb, 1)
    else:
        n = nt.nodes.new('ShaderNodeBsdfPrincipled'); n.inputs['Base Color'].default_value = (*rgb, 1)
        n.inputs['Roughness'].default_value = rough
        if alpha < 1:
            n.inputs['Alpha'].default_value = alpha
            try: m.surface_render_method = 'BLENDED'
            except Exception: pass
    n.name = 'main'; nt.links.new(n.outputs[0], out.inputs[0]); return m
def colkey(m, f, rgb):
    s = m.node_tree.nodes['main'].inputs[0]; s.default_value = (*rgb, 1); s.keyframe_insert('default_value', frame=f)
# ---------- meshes
def mk_cube():
    m = bpy.data.meshes.new("EP8_cube"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free(); return m
def mk_sphere():
    m = bpy.data.meshes.new("EP8_sph"); bm = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.5)
    except TypeError: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, diameter=.5)
    bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mk_cyl():
    m = bpy.data.meshes.new("EP8_cyl"); bm = bmesh.new()
    try: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.5, radius2=.5, depth=1.0)
    except TypeError: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, diameter1=1.0, diameter2=1.0, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
CUBE, SPH, CYL = mk_cube(), mk_sphere(), mk_cyl()
def ob(name, base, m, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), parent=None):
    d = base.copy(); d.materials.append(m)
    o = bpy.data.objects.new("EP8_" + name, d); link(o)
    o.location = loc; o.scale = sc_; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("EP8_" + name, None); link(o); o.location = loc
    if parent: o.parent = parent
    return o
def K(o, f, loc=None, s=None, rot=None):
    if loc is not None: o.location = loc; o.keyframe_insert('location', frame=f)
    if s is not None: o.scale = s; o.keyframe_insert('scale', frame=f)
    if rot is not None: o.rotation_euler = rot; o.keyframe_insert('rotation_euler', frame=f)
def S3(v): return (v, v, v) if not isinstance(v, tuple) else v
def pop(o, t0, final, t1=None):
    f0 = F(t0); fin = S3(final)
    K(o, f0 - 1, s=(0, 0, 0)); K(o, f0 + 5, s=tuple(x * 1.15 for x in fin)); K(o, f0 + 9, s=fin)
    if t1 is not None:
        f1 = F(t1); K(o, f1, s=fin); K(o, f1 + 5, s=(0, 0, 0))
def hop(o, t, h=0.5):
    f = F(t); z = o.location.z
    K(o, f - 1, loc=tuple(o.location)); 
    o.location.z = z + h; K(o, f + 6, loc=tuple(o.location)); o.location.z = z; K(o, f + 13, loc=tuple(o.location))
def text(name, body, size, rgb, loc, parent=None, align='CENTER'):
    cu = bpy.data.curves.new("EP8_" + name, 'FONT'); cu.body = body; cu.size = size; cu.font = vf
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0
    cu.materials.append(mat(name + "m", rgb, emit=True))
    o = bpy.data.objects.new("EP8_" + name, cu); link(o); o.location = loc
    if parent: o.parent = parent
    return o
DEPTH = 10.0
import mathutils
def centre_plate(o): o.data.transform(mathutils.Matrix.Translation((0, 0, -0.5)))
def base_y(o): o.data.transform(mathutils.Matrix.Translation((0, 0.5, -0.5)))
# ---------- palette
GREY = C(158, 162, 170); WET = C(96, 100, 108); GREEN = C(111, 178, 96); PILL = C(150, 168, 196)
YEL = C(255, 205, 40); DARK = C(10, 16, 28); WHITE = C(255, 255, 255); BROWN = C(116, 78, 48); TAN = C(205, 170, 110)
mGrey = mat("slab", GREY); mPill = mat("pill", PILL); mGreen = mat("ground", GREEN); mYel = mat("yel", YEL)
mDark = mat("dark", DARK, emit=True); mCrack = mat("crack", C(30, 24, 22)); mSack = mat("sack", BROWN)
mWater = None; mVap = mat("vap", C(235, 245, 255), emit=True)
mMud = mat("mud", C(96, 64, 40)); mSun = mat("sun", C(255, 214, 60), emit=True)
# ---------- camera + lights
cam_d = bpy.data.cameras.new("EP8_Cam"); cam_d.lens = 70; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam = bpy.data.objects.new("EP8_Cam", cam_d); link(cam); sc.camera = cam
cam.location = (14.5, -17.0, 10.4)
tgt = Vector((0.0, 0.6, 2.0)); cam.location = tgt + (cam.location - tgt) * 1.0; d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); CROT = tuple(cam.rotation_euler)
for nm, en, rot in (("EP8_k", 2.8, (0.8377, 0, -0.349)), ("EP8_f", 1.2, (1.134, 0, 0.96))):
    ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = en; lo = bpy.data.objects.new(nm, ld); link(lo); lo.rotation_euler = rot
# ---------- world props
mSteel = mat("steel", C(120, 126, 136)); mConc = mat("conc", C(178, 168, 152)); mWood = mat("wood", C(205, 160, 90), alpha=0.3, rough=0.4)
mWat = mat("wat", C(70, 150, 235), alpha=0.28, rough=0.1); mVib = mat("vib", C(255, 205, 40)); mRing = mat("ring", C(70, 76, 88))

ground = ob("ground", CUBE, mGreen, (0, 0, -0.5), (14, 9, 0.5))
BZ = 0.35
R = empty("Rahim", (2.7, -2.3, 0)); R.scale = (1.3, 1.3, 1.3)
mOr = mat("or", C(255, 130, 20)); mSkin = mat("skin", C(210, 150, 110)); mBlk = mat("blk", C(20, 20, 20)); mBlue = mat("blu", C(40, 60, 120))
ob("legL", CYL, mBlue, (-.15, 0, 0), (.22, .22, .55), parent=R); ob("legR", CYL, mBlue, (.15, 0, 0), (.22, .22, .55), parent=R)
ob("body", CYL, mOr, (0, 0, .5), (.55, .42, .75), parent=R)
ob("armL", CYL, mOr, (-.36, 0, 1.0), (.17, .17, .55), rot=(0, 0.35, 0), parent=R); ob("armR", CYL, mOr, (.36, 0, 1.0), (.17, .17, .55), rot=(0, -0.35, 0), parent=R)
ob("head", SPH, mSkin, (0, 0, 1.55), (.62, .62, .62), parent=R)
ob("helm", SPH, mYel, (0, 0, 1.68), (.7, .7, .5), parent=R); ob("brim", CYL, mYel, (0, 0, 1.62), (.82, .82, .05), parent=R)
ob("eyeL", SPH, mBlk, (-.12, -.27, 1.58), (.09, .09, .09), parent=R); ob("eyeR", SPH, mBlk, (.12, -.27, 1.58), (.09, .09, .09), parent=R)
ob("smile", CUBE, mBlk, (0, -.29, 1.42), (.2, .03, .03), parent=R)

ST = ss; EN = se
mGrav = mat("grav", C(176, 176, 184)); mSoil = mMud; mTan2 = mat("tan2", C(168, 120, 72)); mHole = mat("hole", C(15, 15, 20), emit=True)
BASEH = 0.35; SH = 3.2; SW = 4.0; SY = -0.6; YF = SY - 0.225; YB = SY + 0.225   # stem front/back faces
footing = ob("base", CUBE, mConc, (0, 0.2, 0), (4.4, 3.0, BASEH))
for o_ in (ground,): o_.location.z = -0.5
# group pivot at stem front-bottom edge so the wall can tilt
G = empty("wallgrp", (0, YF, BASEH))
def gob(name, base, m, loc, sc_): return ob(name, base, m, (loc[0], loc[1] - YF, loc[2] - BASEH), sc_, parent=G)
# s0 finished wall shown first then removed
fin = ob("finwall", CUBE, mConc, (0, SY, BASEH), (SW, 0.45, SH)); pop(fin, 0.05, (SW, 0.45, SH), t1=ST[1] - 0.1)
finbase = ob("finbase", CUBE, mConc, (0, 0.2, 0), (4.4, 3.0, BASEH)); pop(finbase, 0.05, (4.4, 3.0, BASEH), t1=ST[1] - 0.1)
pop(footing, ST[1] + 0.3, (4.4, 3.0, BASEH))
# s1 base grows (already popped above); keep visible. s2 bars then stem
bars = []
for bx in (-1.6, -0.8, 0, 0.8, 1.6):
    o_ = gob("bar", CYL, mSteel, (bx, SY, BASEH), (0.07, 0.07, 0.0)); bars.append(o_)
    t0 = ST[2] + 0.4 + len(bars) * 0.15
    K(o_, 1, s=(0, 0, 0)); K(o_, F(t0) - 1, s=(0, 0, 0)); K(o_, F(t0), s=(0.07, 0.07, 0.001)); K(o_, F(t0) + 10, s=(0.07, 0.07, SH + 0.2))
stem = gob("stem", CUBE, mConc, (0, SY, BASEH), (SW, 0.45, 0.0))
K(stem, 1, s=(0, 0, 0)); fs = F(ST[2] + 2.2)
K(stem, fs - 1, s=(0, 0, 0)); K(stem, fs, s=(SW, 0.45, 0.001)); K(stem, fs + 24, s=(SW, 0.45, SH))
for o_ in bars: K(o_, fs + 26, s=(0.07, 0.07, SH + 0.2)); K(o_, fs + 27, s=(0, 0, 0))
# heel soil (back part carries soil weight)
heel = ob("heelsoil", CUBE, mSoil, (0, 1.0, BASEH), (4.4, 1.5, 0.0))
K(heel, 1, s=(0, 0, 0)); fh = F(ST[2] + 4.4); K(heel, fh - 1, s=(0, 0, 0)); K(heel, fh, s=(4.4, 1.5, 0.001)); K(heel, fh + 14, s=(4.4, 1.5, 0.5))
# s3 gravel strip behind wall (full height)
grav = ob("gravel", CUBE, mGrav, (0, YB + 0.3, BASEH), (SW, 0.6, 0.0))
K(grav, 1, s=(0, 0, 0)); fg = F(ST[3] + 0.5); K(grav, fg - 1, s=(0, 0, 0)); K(grav, fg, s=(SW, 0.6, 0.001)); K(grav, F(EN[3]) - 2, s=(SW, 0.6, SH))
# s4 weep holes on front face
holes = []
for hx in (-1.4, 0, 1.4):
    o_ = gob("hole", CYL, mHole, (hx, YF - 0.01, BASEH + 0.5), (0.2, 0.2, 0.05)); o_.rotation_euler = (math.pi / 2, 0, 0); holes.append(o_)
    t0 = ST[4] + 0.8 + len(holes) * 0.35; fs_ = o_.scale[:]
    K(o_, 1, s=(0, 0, 0)); K(o_, F(t0) - 1, s=(0, 0, 0)); K(o_, F(t0) + 6, s=fs_)
# s5 backfill soil in 4 layers
cur = None
for k in range(4):
    c_ = ob("soil%d" % k, CUBE, mSoil if k % 2 == 0 else mTan2, (0, YB + 0.6 + 1.35, BASEH + k * 0.75), (4.4, 2.7, 0.0))
    t0 = ST[5] + 0.3 + k * (EN[5] - ST[5] - 0.9) / 4
    K(c_, 1, s=(0, 0, 0)); K(c_, F(t0) - 1, s=(0, 0, 0)); K(c_, F(t0), s=(4.4, 2.7, 0.001)); K(c_, F(t0) + 8, s=(4.4, 2.7, 0.75))
# s6 water pressure builds, wall tilts
wat = ob("water", CUBE, mWat, (0, YB + 1.5, BASEH), (4.2, 3.0, 0.0))
f6 = F(ST[6] + 0.4)
K(wat, 1, s=(0, 0, 0)); K(wat, f6 - 1, s=(0, 0, 0)); K(wat, f6, s=(4.2, 3.0, 0.001)); K(wat, f6 + 20, s=(4.2, 3.0, 2.2))
G.rotation_euler = (0, 0, 0); G.keyframe_insert('rotation_euler', frame=1); G.keyframe_insert('rotation_euler', frame=f6 + 6)
G.rotation_euler = (0.24, 0, 0); G.keyframe_insert('rotation_euler', frame=F(EN[6]) - 8)
for t in (0.4, 2.4, 5.4, 12.4, 18.0, 23.0): hop(R, t, 0.4)
# ---------- camera-space overlays
def cs(o, x, y): o.parent = cam; o.location = (x, y, -DEPTH); return o
# title plate
tp = ob("titleplate", CUBE, mDark, (0, 0, 0), (2.55, 0.56, 0.001)); centre_plate(tp); tp.parent = cam; tp.location = (0, 1.95, -DEPTH)
t1 = text("t1", "RETAINING WALL", 0.2, WHITE, (0, 2.07, -DEPTH + 0.01), parent=cam)
t2 = text("t2", "KAISE ROKTI HAI?", 0.2, YEL, (0, 1.83, -DEPTH + 0.01), parent=cam)
cp = ob("capplate", CUBE, mDark, (0, 0, 0), (2.55, 0.34, 0.001)); centre_plate(cp); cp.parent = cam; cp.location = (0, -1.2, -DEPTH)
def label(body, t0, t1, y=1.5, size=0.15):
    wd = tw(body, size) + 0.28
    e = empty("lab_" + body[:6], (0, y, -DEPTH), parent=cam)
    pl = ob("labp", CUBE, mDark, (0, 0, 0), (wd, size * 2.0, 0.001), parent=e); centre_plate(pl); pl.location = (0, 0, 0.0)
    tx = text("labt", body, size, YEL, (0, 0, 0.01), parent=e)
    pop(e, t0, (1, 1, 1), t1=t1); return e
label("PEHLE FINISHED WALL", ST[0] + .3, EN[0] + .2)
label("CHAUDI FOUNDATION", ST[1] + .3, EN[1])
label("SARIYA + HEEL KA WAZAN", ST[2] + .2, EN[2])
label("BAJRI KI DRAINAGE", ST[3] + .2, EN[3])
label("WEEP HOLES", ST[4] + .2, EN[4])
label("MITTI TEH DAR TEH", ST[5] + .2, EN[5])
label("PAANI RUKA = DEEWAR GIRI", ST[6] + .2, EN[6])
fc = empty("follow", (0, 0.2, -DEPTH), parent=cam)
bp = ob("fcp", CUBE, mDark, (0, 0, 0), (2.4, 1.5, 0.001), parent=fc); centre_plate(bp)
text("fc1", "FOLLOW", 0.46, YEL, (0, 0.38, 0.01), parent=fc); text("fc2", "ROAD SE ROOF TAK", 0.2, WHITE, (0, -0.05, 0.01), parent=fc)
text("fc3", "roz ek naya civil topic", 0.15, WHITE, (0, -0.4, 0.01), parent=fc)
pop(fc, ST[7] - 0.2, (1, 1, 1))
# ---------- captions (word-by-word)
pref = bpy.context.preferences.edit
oldi = pref.keyframe_new_interpolation_type; pref.keyframe_new_interpolation_type = 'CONSTANT'
mW = mat("capw", WHITE, emit=True); mY = mat("capy", YEL, emit=True)
chunks = []; cur = []
for wd_ in words:
    cur.append(wd_); chars = sum(len(x[0]) + 1 for x in cur)
    if wd_[0][-1] in ".?!," or chars > 15 or len(cur) >= 4: chunks.append(cur); cur = []
if cur: chunks.append(cur)
CAPY = -1.2; CSIZE = 0.2; MAXW = 2.35
def vis(o, f0, f1):
    f1 = max(f1, f0 + 1)
    o.hide_render = True; o.hide_viewport = True
    o.keyframe_insert('hide_render', frame=1)
    o.keyframe_insert('hide_render', frame=f0)
    o.keyframe_insert('hide_render', frame=f1)
    fc = o.animation_data.action.layers[0].strips[0].channelbags[0].fcurves[0]
    want = {1: 1.0}; want[f0] = 0.0; want[f1] = 1.0
    for kp in fc.keyframe_points: kp.co[1] = want.get(int(round(kp.co[0])), kp.co[1]); kp.interpolation = 'CONSTANT'
    fc.update()
sp = tw("a a", CSIZE) - tw("aa", CSIZE)
for ci, ch in enumerate(chunks):
    ws = [x[0] for x in ch]; widths = [tw(x, CSIZE) for x in ws]
    total = sum(widths) + sp * (len(ws) - 1); k = min(1.0, MAXW / total); size = CSIZE * k
    widths = [x * k for x in widths]; total *= k; spk = sp * k
    f0 = F(ch[0][1]); nxt = chunks[ci + 1][0][1] if ci + 1 < len(chunks) else None
    endt = ch[-1][2]
    f1 = F(endt + 0.2) if nxt is None else (F(nxt) if (nxt - endt) < 0.35 else F(endt + 0.2))
    x = -total / 2
    for (wd_, a_, b_, si), wdt in zip(ch, widths):
        for mm, zoff in ((mW, 0.01), (mY, 0.012)):
            o = text("cw", wd_, size, (1, 1, 1), (x, CAPY, -DEPTH + zoff), parent=cam, align='LEFT')
            o.data.materials.clear(); o.data.materials.append(mm)
            if mm is mW: vis(o, f0, f1)
            else: vis(o, F(a_), F(b_) if F(b_) > F(a_) else F(a_) + 1)
        x += wdt + spk
pref.keyframe_new_interpolation_type = oldi
result = {"objects": len(sc.objects), "chunks": len(chunks), "frames": sc.frame_end}
