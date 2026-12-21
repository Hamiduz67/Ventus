import bpy, bmesh, math, json, os, blf, random
from mathutils import Vector
D = r"D:\Claude Videos\Road Layers\ep006"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TEMPO = 1.12; FPS = 24; DUR = 29.0
Wd = json.load(open(D + r"\words6.json"))
words = [(w_, a_, b_, i_) for i_, w_, a_, b_ in Wd["words"]]; ss = Wd["sent_start"]; se = Wd["sent_end"]
def F(t): return int(round(t / TEMPO * FPS)) + 1
def lin(c): 
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def C(r, g, b): return (lin(r), lin(g), lin(b))
# ---------- purge my own previous data
old = bpy.data.scenes.get("EP006")
if old: bpy.data.scenes.remove(old)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds, bpy.data.actions):
    for d in [x for x in coll if x.name.startswith("EP6_")]: coll.remove(d)
sc = bpy.data.scenes.new("EP006")
ref = None
r = sc.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100; r.fps = FPS
sc.frame_start = 1; sc.frame_end = int(DUR * FPS)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("EP6_World"); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.23, 0.5, 0.75, 1); sc.world = w
vf = bpy.data.fonts.load(FONT, check_existing=True)
fid = blf.load(FONT)
def tw(txt, size):  # width in world units of text at curve size
    blf.size(fid, 100); return blf.dimensions(fid, txt)[0] / 100.0 * size * 1.0
def link(o): sc.collection.objects.link(o); return o
# ---------- materials
def mat(name, rgb, emit=False, rough=0.75, alpha=1.0):
    m = bpy.data.materials.new("EP6_" + name); m.use_nodes = True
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
    m = bpy.data.meshes.new("EP6_cube"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free(); return m
def mk_sphere():
    m = bpy.data.meshes.new("EP6_sph"); bm = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.5)
    except TypeError: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, diameter=.5)
    bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mk_cyl():
    m = bpy.data.meshes.new("EP6_cyl"); bm = bmesh.new()
    try: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.5, radius2=.5, depth=1.0)
    except TypeError: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, diameter1=1.0, diameter2=1.0, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
CUBE, SPH, CYL = mk_cube(), mk_sphere(), mk_cyl()
def ob(name, base, m, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), parent=None):
    d = base.copy(); d.materials.append(m)
    o = bpy.data.objects.new("EP6_" + name, d); link(o)
    o.location = loc; o.scale = sc_; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("EP6_" + name, None); link(o); o.location = loc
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
    cu = bpy.data.curves.new("EP6_" + name, 'FONT'); cu.body = body; cu.size = size; cu.font = vf
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0
    cu.materials.append(mat(name + "m", rgb, emit=True))
    o = bpy.data.objects.new("EP6_" + name, cu); link(o); o.location = loc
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
cam_d = bpy.data.cameras.new("EP6_Cam"); cam_d.lens = 70; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam = bpy.data.objects.new("EP6_Cam", cam_d); link(cam); sc.camera = cam
cam.location = (6.6, -22.4, 10.4)
tgt = Vector((0.2, 0, 2.9)); cam.location = tgt + (cam.location - tgt) * 0.74; d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); CROT = tuple(cam.rotation_euler)
for nm, en, rot in (("EP6_k", 2.8, (0.8377, 0, -0.349)), ("EP6_f", 1.2, (1.134, 0, 0.96))):
    ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = en; lo = bpy.data.objects.new(nm, ld); link(lo); lo.rotation_euler = rot
# ---------- world props
mSteel = mat("steel", C(120, 126, 136)); mConc = mat("conc", C(178, 168, 152)); mWood = mat("wood", C(205, 160, 90), alpha=0.3, rough=0.4)
mWat = mat("wat", C(70, 150, 235), alpha=0.28, rough=0.1); mVib = mat("vib", C(255, 205, 40)); mRing = mat("ring", C(70, 76, 88))
ground = ob("ground", CUBE, mGreen, (0, 0, -0.5), (14, 9, 0.5))
footing = ob("footing", CUBE, mConc, (0, 0, 0), (3.4, 3.4, 0.35))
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
H = 4.4; HW = 0.5
# s0: finished pillar shown first, then removed
fin = ob("finished", CUBE, mConc, (0, 0, BZ), (1.2, 1.2, H)); cap = ob("fincap", CUBE, mConc, (0, 0, BZ + H), (2.0, 2.0, 0.3))
for o_, f_ in ((fin, (1.2, 1.2, H)), (cap, (2.0, 2.0, 0.3))): pop(o_, 0.05, f_, t1=ST[1] - 0.1)
# s1 rebar: 4 vertical bars grow
bars = []
for bx in (-HW, HW):
    for by in (-HW, HW):
        o_ = ob("bar", CYL, mSteel, (bx, by, BZ), (0.09, 0.09, H + 0.3)); bars.append(o_)
        K(o_, 1, s=(0, 0, 0)); K(o_, F(ST[1] + 0.2), s=(0.09, 0.09, 0.0)); K(o_, F(EN[1]) - 4, s=(0.09, 0.09, H + 0.3))
# s2 stirrup rings pop one by one
nr = 7
rings = []
for k in range(nr):
    z = BZ + 0.35 + k * (H - 0.5) / (nr - 1)
    e = empty("ring%d" % k, (0, 0, z)); 
    for (rx, ry, sx, sy) in ((0, -HW, 2 * HW + 0.1, 0.07), (0, HW, 2 * HW + 0.1, 0.07), (-HW, 0, 0.07, 2 * HW + 0.1), (HW, 0, 0.07, 2 * HW + 0.1)):
        ob("rp", CUBE, mRing, (rx, ry, 0), (sx, sy, 0.07), parent=e)
    t0 = ST[2] + 1.3 + k * (EN[2] - ST[2] - 1.8) / nr
    pop(e, t0, (1, 1, 1), t1=ST[5] + 0.1)
# bars vanish with concrete swap handled by keeping them (concrete is translucent-free: bars hidden inside conc)
# s3 shuttering box (translucent)
form = ob("form", CUBE, mWood, (0, 0, BZ), (1.45, 1.45, 0.0))
K(form, 1, s=(0, 0, 0)); K(form, F(ST[3] + 0.2), s=(1.45, 1.45, 0.0)); K(form, F(EN[3]) - 2, s=(1.45, 1.45, H + 0.4))
# s4 concrete rises in 3 layers
conc = ob("pour", CUBE, mConc, (0, 0, BZ), (1.3, 1.3, 0.0))
K(conc, 1, s=(1.3, 1.3, 0.0)); f4 = F(ST[4]); seg3 = (F(EN[4]) - f4 - 8) // 3
for k in range(3):
    t0 = f4 + 4 + k * seg3; K(conc, t0, s=(1.3, 1.3, k * H / 3 + 0.001)); K(conc, t0 + seg3 - 8, s=(1.3, 1.3, (k + 1) * H / 3))
K(conc, F(EN[4]) + 2, s=(1.3, 1.3, H))
vib = ob("vib", CYL, mVib, (0, 0, H + 1.0), (0.18, 0.18, 3.2))
K(vib, 1, s=(0, 0, 0)); K(vib, f4 + 3, s=(0, 0, 0), loc=(0, 0, H + 1.0)); K(vib, f4 + 4, s=(0.18, 0.18, 3.2), loc=(0, 0, H + 1.0))
nvb = 12; span = F(EN[4]) - f4
for k in range(nvb):
    zz = (H + 1.0) - (k % 3) * (H / 3) * 0.5
    K(vib, f4 + 6 + int(k * span / nvb), loc=(0.12 * ((k % 2) * 2 - 1), 0, H + 1.0 - (k % 4) * 0.7))
K(vib, F(EN[4]) + 2, loc=(0, 0, H + 1.0), s=(0.18, 0.18, 3.2)); K(vib, F(EN[4]) + 8, s=(0, 0, 0))
# s5 formwork removed: slides away
K(form, F(ST[5] + 1.2), loc=(0, 0, BZ), s=(1.45, 1.45, H + 0.4)); K(form, F(ST[5] + 1.2) + 14, loc=(0, -6.0, BZ + 1.0), s=(1.45, 1.45, H + 0.4)); K(form, F(ST[5] + 1.2) + 15, s=(0, 0, 0))
# s6 water film pops over the pillar
wat = ob("water", CUBE, mWat, (0, 0, BZ), (1.38, 1.38, H + 0.05)); pop(wat, ST[6] + 0.4, (1.38, 1.38, H + 0.05), t1=EN[6] + 0.3)
for t in (0.4, 2.4, 5.0, 13.5, 20.0, 24.0): hop(R, t, 0.4)
# ---------- camera-space overlays
def cs(o, x, y): o.parent = cam; o.location = (x, y, -DEPTH); return o
# title plate
tp = ob("titleplate", CUBE, mDark, (0, 0, 0), (2.55, 0.56, 0.001)); centre_plate(tp); tp.parent = cam; tp.location = (0, 1.95, -DEPTH)
t1 = text("t1", "PILLAR", 0.21, WHITE, (0, 2.07, -DEPTH + 0.01), parent=cam)
t2 = text("t2", "KAISE BANTA HAI?", 0.2, YEL, (0, 1.83, -DEPTH + 0.01), parent=cam)
cp = ob("capplate", CUBE, mDark, (0, 0, 0), (2.55, 0.34, 0.001)); centre_plate(cp); cp.parent = cam; cp.location = (0, -1.2, -DEPTH)
def label(body, t0, t1, y=1.5, size=0.15):
    wd = tw(body, size) + 0.28
    e = empty("lab_" + body[:6], (0, y, -DEPTH), parent=cam)
    pl = ob("labp", CUBE, mDark, (0, 0, 0), (wd, size * 2.0, 0.001), parent=e); centre_plate(pl); pl.location = (0, 0, 0.0)
    tx = text("labt", body, size, YEL, (0, 0, 0.01), parent=e)
    pop(e, t0, (1, 1, 1), t1=t1); return e
label("PEHLE FINISHED PILLAR", ST[0] + .3, EN[0] + .2)
label("SARIYE KA PINJRA", ST[1] + .3, EN[1])
label("CHALLE = PAKAD", ST[2] + .2, EN[2])
label("SHUTTERING KA DABBA", ST[3] + .2, EN[3])
label("TEH DAR TEH + VIBRATOR", ST[4] + .2, EN[4])
label("16-24 GHANTE BAAD KHOLO", ST[5] + .2, EN[5])
label("KAM SE KAM 7 DIN PAANI", ST[6] + .2, EN[6])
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
