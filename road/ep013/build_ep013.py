import bpy, bmesh, math, json, os, blf, random
from mathutils import Vector
D = r"D:\Claude Videos\Road Layers\ep013"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TEMPO = 1.12; FPS = 24; DUR = 33.6
Wd = json.load(open(D + r"\words13.json"))
words = [(w_, a_, b_, i_) for i_, w_, a_, b_ in Wd["words"]]; ss = Wd["sent_start"]; se = Wd["sent_end"]
def F(t): return int(round(t / TEMPO * FPS)) + 1
def lin(c): 
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def C(r, g, b): return (lin(r), lin(g), lin(b))
# ---------- purge my own previous data
old = bpy.data.scenes.get("EP013")
if old: bpy.data.scenes.remove(old)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds, bpy.data.actions):
    for d in [x for x in coll if x.name.startswith("EP13_")]: coll.remove(d)
sc = bpy.data.scenes.new("EP013")
ref = None
r = sc.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100; r.fps = FPS
sc.frame_start = 1; sc.frame_end = int(DUR * FPS)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("EP13_World"); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.015, 0.03, 0.09, 1); sc.world = w
vf = bpy.data.fonts.load(FONT, check_existing=True)
fid = blf.load(FONT)
def tw(txt, size):  # width in world units of text at curve size
    blf.size(fid, 100); return blf.dimensions(fid, txt)[0] / 100.0 * size * 1.0
def link(o): sc.collection.objects.link(o); return o
# ---------- materials
def mat(name, rgb, emit=False, rough=0.75, alpha=1.0):
    m = bpy.data.materials.new("EP13_" + name); m.use_nodes = True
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
    m = bpy.data.meshes.new("EP13_cube"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free(); return m
def mk_sphere():
    m = bpy.data.meshes.new("EP13_sph"); bm = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.5)
    except TypeError: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, diameter=.5)
    bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mk_cyl():
    m = bpy.data.meshes.new("EP13_cyl"); bm = bmesh.new()
    try: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.5, radius2=.5, depth=1.0)
    except TypeError: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, diameter1=1.0, diameter2=1.0, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
CUBE, SPH, CYL = mk_cube(), mk_sphere(), mk_cyl()
def ob(name, base, m, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), parent=None):
    d = base.copy(); d.materials.append(m)
    o = bpy.data.objects.new("EP13_" + name, d); link(o)
    o.location = loc; o.scale = sc_; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("EP13_" + name, None); link(o); o.location = loc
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
    cu = bpy.data.curves.new("EP13_" + name, 'FONT'); cu.body = body; cu.size = size; cu.font = vf
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0
    cu.materials.append(mat(name + "m", rgb, emit=True))
    o = bpy.data.objects.new("EP13_" + name, cu); link(o); o.location = loc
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
cam_d = bpy.data.cameras.new("EP13_Cam"); cam_d.lens = 70; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam = bpy.data.objects.new("EP13_Cam", cam_d); link(cam); sc.camera = cam
cam.location = (14.5, -17.0, 10.4)
tgt = Vector((0.0, -0.5, -0.3)); cam.location = tgt + (cam.location - tgt) * 0.8; d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); CROT = tuple(cam.rotation_euler)
for nm, en, rot in (("EP13_k", 0.9, (0.8377, 0, -0.349)), ("EP13_f", 0.5, (1.134, 0, 0.96))):
    ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = en; lo = bpy.data.objects.new(nm, ld); link(lo); lo.rotation_euler = rot
# ---------- world props (bored pile)
mGreenT = mat("groundT", C(90, 150, 75), alpha=0.38, rough=0.9)
mHole = mat("hole", C(25, 16, 10), alpha=0.5, rough=0.9); mBent = mat("bent", C(150, 100, 60), alpha=0.5, rough=0.9)
mConc = mat("conc", C(170, 174, 182)); mCase = mat("case", C(120, 135, 160)); mRod = mat("rod", C(90, 94, 104))
mCrane = mat("crane", YEL); mRebar = mat("rebar", C(190, 110, 60)); mPipe = mat("pipe", C(255, 130, 20)); mPill2 = mat("pillar", PILL)
ground = ob("ground", CUBE, mGreenT, (0, 0, -2.2), (14, 12, 2.2))
ST = ss; EN = se
R = empty("Rahim", (3.0, -4.7, 0)); R.scale = (1.0, 1.0, 1.0)
mOr = mat("or", C(255, 130, 20)); mSkin = mat("skin", C(210, 150, 110)); mBlk = mat("blk", C(20, 20, 20)); mBlue = mat("blu", C(40, 60, 120))
ob("legL", CYL, mBlue, (-.15, 0, 0), (.22, .22, .55), parent=R); ob("legR", CYL, mBlue, (.15, 0, 0), (.22, .22, .55), parent=R)
ob("body", CYL, mOr, (0, 0, .5), (.55, .42, .75), parent=R)
ob("armL", CYL, mOr, (-.36, 0, 1.0), (.17, .17, .55), rot=(0, 0.35, 0), parent=R); ob("armR", CYL, mOr, (.36, 0, 1.0), (.17, .17, .55), rot=(0, -0.35, 0), parent=R)
ob("head", SPH, mSkin, (0, 0, 1.55), (.62, .62, .62), parent=R)
ob("helm", SPH, mYel, (0, 0, 1.68), (.7, .7, .5), parent=R); ob("brim", CYL, mYel, (0, 0, 1.62), (.82, .82, .05), parent=R)
ob("eyeL", SPH, mBlk, (-.12, -.27, 1.58), (.09, .09, .09), parent=R); ob("eyeR", SPH, mBlk, (.12, -.27, 1.58), (.09, .09, .09), parent=R)
ob("smile", CUBE, mBlk, (0, -.29, 1.42), (.2, .03, .03), parent=R)
PD = 2.0   # pile depth below ground
# s0: finished pile + cap + column shown first
FIN = empty("fin", (0, 0, 0))
ob("fpile", CYL, mConc, (0, 0, -PD), (0.68, 0.68, PD), parent=FIN)
ob("fcap", CUBE, mGrey, (0, 0, 0), (1.5, 1.5, 0.4), parent=FIN)
ob("fcol", CUBE, mPill2, (0, 0, 0.4), (0.5, 0.5, 1.5), parent=FIN)
K(FIN, 1, s=(1, 1, 1)); K(FIN, F(EN[0] + 0.1), s=(1, 1, 1)); K(FIN, F(EN[0] + 0.1) + 3, s=(0, 0, 0))
# s1: rig drills the hole
mast = ob("mast", CYL, mCrane, (1.3, 0.0, 0), (0.24, 0.24, 3.4)); pop(mast, ST[1] - 0.1, (0.24, 0.24, 3.4))
boom = ob("boom", CUBE, mCrane, (0.65, 0.0, 3.3), (1.4, 0.16, 0.16)); pop(boom, ST[1] - 0.1, (1.4, 0.16, 0.16))
hole = ob("hole", CYL, mHole, (0, 0, 0), (0.72, 0.72, 0.01))
rod = ob("rod", CYL, mRod, (0, 0, 0), (0.18, 0.18, 0.01))
K(hole, 1, loc=(0, 0, -0.01), s=(0, 0, 0)); K(hole, F(ST[1]) - 1, loc=(0, 0, -0.01), s=(0, 0, 0)); K(hole, F(ST[1]) , loc=(0, 0, -0.01), s=(0.72, 0.72, 0.01))
K(hole, F(EN[1]) - 2, loc=(0, 0, -PD), s=(0.72, 0.72, PD))
K(rod, 1, loc=(0, 0, 2.6), s=(0, 0, 0)); K(rod, F(ST[1]) - 1, loc=(0, 0, 2.6), s=(0, 0, 0)); K(rod, F(ST[1]), loc=(0, 0, 2.6), s=(0.18, 0.18, 0.01))
K(rod, F(EN[1]) - 2, loc=(0, 0, -PD), s=(0.18, 0.18, PD + 2.6)); K(rod, F(ST[2] + 0.4), loc=(0, 0, -PD), s=(0.18, 0.18, PD + 2.6)); K(rod, F(ST[2] + 0.8), loc=(0, 0, -PD), s=(0, 0, 0))
for o in (mast, boom): K(o, F(ST[2] + 0.4), s=tuple(o.scale)); K(o, F(ST[2] + 0.8), s=(0, 0, 0))
# s2: steel casing at the top and bentonite in the hole
casing = ob("casing", CYL, mCase, (0, 0, -0.5), (0.84, 0.84, 1.0)); pop(casing, ST[2] + 0.2, (0.84, 0.84, 1.0))
bent = ob("bent", CYL, mBent, (0, 0, -PD), (0.70, 0.70, PD))
K(bent, 1, s=(0, 0, 0)); K(bent, F(ST[2] + 1.6) - 1, s=(0, 0, 0)); K(bent, F(ST[2] + 1.6), loc=(0, 0, -PD), s=(0.70, 0.70, 0.01)); K(bent, F(ST[2] + 3.4), loc=(0, 0, -PD), s=(0.70, 0.70, PD))
# s3: reinforcement cage lowered
CG = empty("CG", (0, 0, 3.0))
for i in range(8):
    a = i * math.pi / 4; ob("cb", CYL, mRebar, (math.cos(a) * 0.24, math.sin(a) * 0.24, 0), (0.04, 0.04, 1.9), parent=CG)
for z in (0.1, 0.8, 1.5):
    for dx, dy, sx, sy in ((0.25, 0, 0.03, 0.5), (-0.25, 0, 0.03, 0.5), (0, 0.25, 0.5, 0.03), (0, -0.25, 0.5, 0.03)):
        ob("cr", CUBE, mRebar, (dx, dy, z), (sx, sy, 0.03), parent=CG)
K(CG, 1, s=(0, 0, 0)); K(CG, F(ST[3] + 0.1) - 1, s=(0, 0, 0)); K(CG, F(ST[3] + 0.1), loc=(0, 0, 3.0), s=(1, 1, 1))
K(CG, F(ST[3] + 0.8), loc=(0, 0, 3.0), s=(1, 1, 1)); K(CG, F(EN[3]) - 2, loc=(0, 0, -PD + 0.1), s=(1, 1, 1))
K(CG, F(EN[5] + 0.1), loc=(0, 0, -PD + 0.1), s=(1, 1, 1)); K(CG, F(EN[5] + 0.2), loc=(0, 0, -PD + 0.1), s=(0, 0, 0))
# s4-5: tremie pipe, concrete rises from the bottom, bentonite pushed out
TP = empty("TP", (0, 0, 0.8))
ob("tpipe", CYL, mPipe, (0, 0, 0), (0.12, 0.12, 3.0), parent=TP); ob("thop", CYL, mPipe, (0, 0, 3.0), (0.4, 0.4, 0.3), parent=TP)
K(TP, 1, loc=(0, 0, 0.8), s=(0, 0, 0)); K(TP, F(ST[4]) - 1, loc=(0, 0, 0.8), s=(0, 0, 0)); K(TP, F(ST[4] + 0.4), loc=(0, 0, -PD + 0.1), s=(1, 1, 1))
K(TP, F(ST[4] + 1.2), loc=(0, 0, -PD + 0.1), s=(1, 1, 1)); K(TP, F(EN[5]), loc=(0, 0, -0.9), s=(1, 1, 1)); K(TP, F(ST[6] + 0.3), loc=(0, 0, -0.9), s=(1, 1, 1)); K(TP, F(ST[6] + 0.6), loc=(0, 0, -0.9), s=(0, 0, 0))
conc = ob("conc", CYL, mConc, (0, 0, -PD), (0.66, 0.66, 0.01))
K(conc, 1, loc=(0, 0, -PD), s=(0, 0, 0)); K(conc, F(ST[4] + 0.8) - 1, loc=(0, 0, -PD), s=(0, 0, 0)); K(conc, F(ST[4] + 0.8), loc=(0, 0, -PD), s=(0.66, 0.66, 0.01))
K(conc, F(EN[5]), loc=(0, 0, -PD), s=(0.66, 0.66, PD + 0.05))
K(bent, F(ST[4] + 0.8), loc=(0, 0, -PD), s=(0.70, 0.70, PD)); K(bent, F(EN[5]), loc=(0, 0, 0.0), s=(0.70, 0.70, 0.001)); K(bent, F(EN[5]) + 1, loc=(0, 0, 0.0), s=(0, 0, 0))
K(hole, F(EN[5]), loc=(0, 0, -PD), s=(0.72, 0.72, PD)); K(hole, F(EN[5]) + 1, s=(0, 0, 0))
K(casing, F(ST[6] + 0.1), s=(0.84, 0.84, 1.0)); K(casing, F(ST[6] + 0.3), s=(0, 0, 0))
# s6: pile cap and column on top
cap = ob("cap", CUBE, mGrey, (0, 0, 0), (1.5, 1.5, 0.4)); pop(cap, ST[6] + 0.5, (1.5, 1.5, 0.4))
col = ob("col", CUBE, mPill2, (0, 0, 0.4), (0.5, 0.5, 1.5)); pop(col, ST[6] + 1.4, (0.5, 0.5, 1.5))
for t in (0.4, 2.4, 6.0, 12.4, 18.0, 23.0, 28.0): hop(R, t, 0.4)
# ---------- camera-space overlays
def cs(o, x, y): o.parent = cam; o.location = (x, y, -DEPTH); return o
# title plate
tp = ob("titleplate", CUBE, mDark, (0, 0, 0), (2.55, 0.56, 0.001)); centre_plate(tp); tp.parent = cam; tp.location = (0, 1.95, -DEPTH)
t1 = text("t1", "PILE FOUNDATION", 0.2, WHITE, (0, 2.07, -DEPTH + 0.01), parent=cam)
t2 = text("t2", "ZAMEEN KE ANDAR KAISE?", 0.2, YEL, (0, 1.83, -DEPTH + 0.01), parent=cam)
cp = ob("capplate", CUBE, mDark, (0, 0, 0), (2.55, 0.34, 0.001)); centre_plate(cp); cp.parent = cam; cp.location = (0, -1.2, -DEPTH)
def label(body, t0, t1, y=1.5, size=0.15):
    wd = tw(body, size) + 0.28
    e = empty("lab_" + body[:6], (0, y, -DEPTH), parent=cam)
    pl = ob("labp", CUBE, mDark, (0, 0, 0), (wd, size * 2.0, 0.001), parent=e); centre_plate(pl); pl.location = (0, 0, 0.0)
    tx = text("labt", body, size, YEL, (0, 0, 0.01), parent=e)
    pop(e, t0, (1, 1, 1), t1=t1); return e
label("PILE KAISE BANTI HAI?", ST[0] + .3, EN[0] + .2)
label("PEHLE RIG SE BORING", ST[1] + .2, EN[1])
label("CASING + BENTONITE", ST[2] + .2, EN[2])
label("SARIYE KA PINJRA", ST[3] + .2, EN[3])
label("CONCRETE NEECHE SE UPAR", ST[4] + .2, EN[4], size=0.13)
label("TREMIE PIPE 2 M DOOBA", ST[5] + .2, EN[5], size=0.13)
label("UPAR PILE CAP", ST[6] + .2, EN[6])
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
