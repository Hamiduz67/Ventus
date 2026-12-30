import bpy, bmesh, math, json, os, blf, random
from mathutils import Vector
D = r"D:\Claude Videos\Road Layers\ep014"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TEMPO = 1.12; FPS = 24; DUR = 26.3
Wd = json.load(open(D + r"\words14.json"))
words = [(w_, a_, b_, i_) for i_, w_, a_, b_ in Wd["words"]]; ss = Wd["sent_start"]; se = Wd["sent_end"]
def F(t): return int(round(t / TEMPO * FPS)) + 1
def lin(c): 
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def C(r, g, b): return (lin(r), lin(g), lin(b))
# ---------- purge my own previous data
old = bpy.data.scenes.get("EP014")
if old: bpy.data.scenes.remove(old)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds, bpy.data.actions):
    for d in [x for x in coll if x.name.startswith("EP14_")]: coll.remove(d)
sc = bpy.data.scenes.new("EP014")
ref = None
r = sc.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100; r.fps = FPS
sc.frame_start = 1; sc.frame_end = int(DUR * FPS)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("EP14_World"); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.015, 0.03, 0.09, 1); sc.world = w
vf = bpy.data.fonts.load(FONT, check_existing=True)
fid = blf.load(FONT)
def tw(txt, size):  # width in world units of text at curve size
    blf.size(fid, 100); return blf.dimensions(fid, txt)[0] / 100.0 * size * 1.0
def link(o): sc.collection.objects.link(o); return o
# ---------- materials
def mat(name, rgb, emit=False, rough=0.75, alpha=1.0):
    m = bpy.data.materials.new("EP14_" + name); m.use_nodes = True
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
    m = bpy.data.meshes.new("EP14_cube"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free(); return m
def mk_sphere():
    m = bpy.data.meshes.new("EP14_sph"); bm = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.5)
    except TypeError: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, diameter=.5)
    bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mk_cyl():
    m = bpy.data.meshes.new("EP14_cyl"); bm = bmesh.new()
    try: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.5, radius2=.5, depth=1.0)
    except TypeError: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, diameter1=1.0, diameter2=1.0, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
CUBE, SPH, CYL = mk_cube(), mk_sphere(), mk_cyl()
def ob(name, base, m, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), parent=None):
    d = base.copy(); d.materials.append(m)
    o = bpy.data.objects.new("EP14_" + name, d); link(o)
    o.location = loc; o.scale = sc_; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("EP14_" + name, None); link(o); o.location = loc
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
    cu = bpy.data.curves.new("EP14_" + name, 'FONT'); cu.body = body; cu.size = size; cu.font = vf
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0
    cu.materials.append(mat(name + "m", rgb, emit=True))
    o = bpy.data.objects.new("EP14_" + name, cu); link(o); o.location = loc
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
cam_d = bpy.data.cameras.new("EP14_Cam"); cam_d.lens = 70; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam = bpy.data.objects.new("EP14_Cam", cam_d); link(cam); sc.camera = cam
cam.location = (14.5, -17.0, 10.4)
tgt = Vector((0.0, -0.3, -0.8)); cam.location = tgt + (cam.location - tgt) * 0.8; d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); CROT = tuple(cam.rotation_euler)
for nm, en, rot in (("EP14_k", 0.9, (0.8377, 0, -0.349)), ("EP14_f", 0.5, (1.134, 0, 0.96))):
    ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = en; lo = bpy.data.objects.new(nm, ld); link(lo); lo.rotation_euler = rot
ST = ss; EN = se
# ---------- world props (waterproofing a roof slab)
mGrey2 = mat("slab2", C(170, 172, 178)); mPillar = mat("pil", PILL); mFloor = mat("floor", C(40, 52, 78))
mCrk = mat("crk", C(25, 20, 20)); mFill = mat("fill", C(235, 200, 90)); mFillet = mat("fillet", C(255, 130, 20))
mMemb = mat("memb", C(30, 70, 150)); mScreed = mat("screed", C(205, 190, 160)); mOut = mat("outlet", C(20, 20, 20))
mPond = mat("pond", C(70, 150, 230), alpha=0.45, rough=0.1); mDrop = mat("drop", C(90, 170, 255), emit=True)
mPar = mat("par", C(140, 146, 160))
floor_ = ob("floor", CUBE, mFloor, (0, 0, -2.4), (12, 12, 0.4)); 
SL = 2.0  # half size of slab
slab = ob("slab", CUBE, mGrey2, (0, 0, -0.4), (2 * SL, 2 * SL, 0.4))
for sx in (-1, 1):
    for sy in (-1, 1):
        ob("pil", CUBE, mPillar, (sx * (SL - .25), sy * (SL - .25), -2.0), (0.4, 0.4, 1.6))
ob("pwB", CUBE, mPar, (0, SL - 0.1, 0), (2 * SL, 0.2, 0.7)); ob("pwL", CUBE, mPar, (-SL + 0.1, 0, 0), (0.2, 2 * SL, 0.7))
ob("pwR", CUBE, mPar, (SL - 0.1, 0, 0), (0.2, 2 * SL, 0.7))
# cracks (dark), filled later
crk = []
for (x, y, l, rz) in ((-0.6, 0.3, 1.4, 0.5), (0.7, -0.5, 1.1, -0.7), (0.1, 0.9, 0.9, 1.4)):
    o = ob("crack", CUBE, mCrk, (x, y, 0.005), (l, 0.07, 0.02), rot=(0, 0, rz)); crk.append(o)
# s0: leak drops under the slab, repeating
for k, (dx, dy) in enumerate(((-0.6, 0.3), (0.7, -0.5), (0.1, 0.9))):
    dr = ob("drop", SPH, mDrop, (dx, dy, -0.45), (0.14, 0.14, 0.2))
    t = ST[0] + 0.3 + k * 0.35; K(dr, 1, s=(0, 0, 0))
    for rep in range(4):
        f0 = F(t + rep * 0.6)
        if f0 + 12 >= F(EN[0]) + 1: break
        K(dr, f0 - 1, loc=(dx, dy, -0.45), s=(0, 0, 0)); K(dr, f0, loc=(dx, dy, -0.45), s=(0.14, 0.14, 0.2)); K(dr, f0 + 12, loc=(dx, dy, -2.0), s=(0.14, 0.14, 0.2)); K(dr, f0 + 13, loc=(dx, dy, -2.0), s=(0, 0, 0))
    K(dr, F(EN[0]) + 1, s=(0, 0, 0))
# s1: fill cracks (colour flips to filler)
for o in crk:
    o.data.materials.clear(); m_ = mat("crkm", C(25, 20, 20)); o.data.materials.append(m_)
    colkey(m_, 1, C(25, 20, 20)); colkey(m_, F(ST[1] + 1.6) - 1, C(25, 20, 20)); colkey(m_, F(ST[1] + 1.6), C(235, 200, 90))
# s2: fillet along the parapet corners (45 deg prisms)
fl = []
for (x, y, lx, ly) in ((0, SL - 0.2 - 0.09, 2 * SL - 0.4, 0.18), (-SL + 0.2 + 0.09, 0, 0.18, 2 * SL - 0.4), (SL - 0.2 - 0.09, 0, 0.18, 2 * SL - 0.4)):
    o = ob("fillet", CUBE, mFillet, (x, y, 0.0), (lx, ly, 0.18)); o.rotation_euler = (0, 0, 0); fl.append(o)
    pop(o, ST[2] + 0.4 + 0.3 * len(fl), (lx, ly, 0.18))
# s3: membrane sheet on top + upturn up the walls
memb = ob("memb", CUBE, mMemb, (0, 0, 0.0), (2 * SL - 0.4, 2 * SL - 0.4, 0.04)); pop(memb, ST[3] + 0.5, (2 * SL - 0.4, 2 * SL - 0.4, 0.04))
up = []
for (x, y, lx, ly) in ((0, SL - 0.2 - 0.02, 2 * SL - 0.4, 0.04), (-SL + 0.2 + 0.02, 0, 0.04, 2 * SL - 0.4), (SL - 0.2 - 0.02, 0, 0.04, 2 * SL - 0.4)):
    o = ob("upturn", CUBE, mMemb, (x, y, 0.0), (lx, ly, 0.55)); up.append(o); pop(o, ST[3] + 2.2 + 0.25 * len(up), (lx, ly, 0.55))
# s4: slope screed + outlet + rolling drops
scr = ob("screed", CUBE, mScreed, (0, 0, 0.05), (2 * SL - 0.5, 2 * SL - 0.5, 0.1)); pop(scr, ST[4] + 0.4, (2 * SL - 0.5, 2 * SL - 0.5, 0.1))
outl = ob("outlet", CYL, mOut, (-SL + 0.55, -SL + 0.55, 0.10), (0.4, 0.4, 0.04)); pop(outl, ST[4] + 0.9, (0.4, 0.4, 0.04))
for k in range(5):
    dr = ob("rd", SPH, mDrop, (0, 0, 0.2), (0.14, 0.14, 0.14)); t0 = ST[4] + 1.8 + k * 0.45
    xs = 1.2 - 0.1 * k; ys = 1.0 - 0.35 * k
    K(dr, 1, s=(0, 0, 0)); K(dr, F(t0) - 1, loc=(xs, ys, 0.2), s=(0, 0, 0)); K(dr, F(t0), loc=(xs, ys, 0.2), s=(0.14, 0.14, 0.14))
    K(dr, F(t0) + 24, loc=(-SL + 0.55, -SL + 0.55, 0.2), s=(0.14, 0.14, 0.14)); K(dr, F(t0) + 25, s=(0, 0, 0))
# s5: flood test, water over the roof, ceiling below checked
pond = ob("pond", CUBE, mPond, (0, 0, 0.1), (2 * SL - 0.5, 2 * SL - 0.5, 0.01))
K(pond, 1, s=(0, 0, 0)); K(pond, F(ST[5] + 1.0) - 1, s=(0, 0, 0)); K(pond, F(ST[5] + 1.0), s=(2 * SL - 0.5, 2 * SL - 0.5, 0.01))
K(pond, F(ST[5] + 3.0), s=(2 * SL - 0.5, 2 * SL - 0.5, 0.22)); K(pond, F(ST[6] + 0.2), s=(2 * SL - 0.5, 2 * SL - 0.5, 0.22)); K(pond, F(ST[6] + 0.5), s=(0, 0, 0))
R = empty("Rahim", (1.0, -2.4, -1.4)); R.scale = (0.9, 0.9, 0.9)
mOr = mat("or", C(255, 130, 20)); mSkin = mat("skin", C(210, 150, 110)); mBlk = mat("blk", C(20, 20, 20)); mBlue = mat("blu", C(40, 60, 120))
ob("legL", CYL, mBlue, (-.15, 0, 0), (.22, .22, .55), parent=R); ob("legR", CYL, mBlue, (.15, 0, 0), (.22, .22, .55), parent=R)
ob("body", CYL, mOr, (0, 0, .5), (.55, .42, .75), parent=R)
ob("armL", CYL, mOr, (-.36, 0, 1.0), (.17, .17, .55), rot=(0, 0.35, 0), parent=R); ob("armR", CYL, mOr, (.36, 0, 1.0), (.17, .17, .55), rot=(0, -0.35, 0), parent=R)
ob("head", SPH, mSkin, (0, 0, 1.55), (.62, .62, .62), parent=R)
ob("helm", SPH, mYel, (0, 0, 1.68), (.7, .7, .5), parent=R); ob("brim", CYL, mYel, (0, 0, 1.62), (.82, .82, .05), parent=R)
ob("eyeL", SPH, mBlk, (-.12, -.27, 1.58), (.09, .09, .09), parent=R); ob("eyeR", SPH, mBlk, (.12, -.27, 1.58), (.09, .09, .09), parent=R)
ob("smile", CUBE, mBlk, (0, -.29, 1.42), (.2, .03, .03), parent=R)
for t in (0.4, 3.4, 6.8, 9.8, 14.3, 19.2, 24.4): hop(R, t, 0.4)
# ---------- camera-space overlays
def cs(o, x, y): o.parent = cam; o.location = (x, y, -DEPTH); return o
# title plate
tp = ob("titleplate", CUBE, mDark, (0, 0, 0), (2.55, 0.56, 0.001)); centre_plate(tp); tp.parent = cam; tp.location = (0, 1.95, -DEPTH)
t1 = text("t1", "ROOF WATERPROOFING", 0.2, WHITE, (0, 2.07, -DEPTH + 0.01), parent=cam)
t2 = text("t2", "CHHAT KYUN TAPAKTI HAI?", 0.2, YEL, (0, 1.83, -DEPTH + 0.01), parent=cam)
cp = ob("capplate", CUBE, mDark, (0, 0, 0), (2.55, 0.34, 0.001)); centre_plate(cp); cp.parent = cam; cp.location = (0, -1.2, -DEPTH)
def label(body, t0, t1, y=1.5, size=0.15):
    wd = tw(body, size) + 0.28
    e = empty("lab_" + body[:6], (0, y, -DEPTH), parent=cam)
    pl = ob("labp", CUBE, mDark, (0, 0, 0), (wd, size * 2.0, 0.001), parent=e); centre_plate(pl); pl.location = (0, 0, 0.0)
    tx = text("labt", body, size, YEL, (0, 0, 0.01), parent=e)
    pop(e, t0, (1, 1, 1), t1=t1); return e
label("CHHAT SE PAANI TAPAK RAHA HAI", ST[0] + .3, EN[0] + .2, size=0.13)
label("SAAF KARO, DARAAR BHARO", ST[1] + .2, EN[1])
label("DEEWAR PAR FILLET", ST[2] + .2, EN[2])
label("WATERPROOF JHILLI + UPTURN", ST[3] + .2, EN[3], size=0.13)
label("1:100 DHALAAN", ST[4] + .2, EN[4])
label("PAANI BHAR KE NEECHE DEKHO", ST[5] + .2, EN[5], size=0.13)
fc = empty("follow", (0, 0.2, -DEPTH), parent=cam)
bp = ob("fcp", CUBE, mDark, (0, 0, 0), (2.4, 1.5, 0.001), parent=fc); centre_plate(bp)
text("fc1", "FOLLOW", 0.46, YEL, (0, 0.38, 0.01), parent=fc); text("fc2", "ROAD SE ROOF TAK", 0.2, WHITE, (0, -0.05, 0.01), parent=fc)
text("fc3", "roz ek naya civil topic", 0.15, WHITE, (0, -0.4, 0.01), parent=fc)
pop(fc, ST[6] - 0.2, (1, 1, 1))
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
