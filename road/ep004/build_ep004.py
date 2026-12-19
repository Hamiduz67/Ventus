import bpy, bmesh, math, json, os, blf, random
from mathutils import Vector
D = r"D:\Claude Videos\Road Layers\ep004"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TEMPO = 1.04; FPS = 24; DUR = 61.0
Wd = json.load(open(D + r"\words2.json"))
words = [(w_, a_, b_, i_) for i_, w_, a_, b_ in Wd["words"]]; ss = Wd["sent_start"]; se = Wd["sent_end"]
def F(t): return int(round(t / TEMPO * FPS)) + 1
def lin(c): 
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def C(r, g, b): return (lin(r), lin(g), lin(b))
# ---------- purge my own previous data
old = bpy.data.scenes.get("EP004")
if old: bpy.data.scenes.remove(old)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds, bpy.data.actions):
    for d in [x for x in coll if x.name.startswith("EP4_")]: coll.remove(d)
sc = bpy.data.scenes.new("EP004")
ref = bpy.data.scenes['Road_Layers']
r = sc.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100; r.fps = FPS
sc.frame_start = 1; sc.frame_end = int(DUR * FPS)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("EP4_World"); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.23, 0.5, 0.75, 1); sc.world = w
vf = bpy.data.fonts.load(FONT, check_existing=True)
fid = blf.load(FONT)
def tw(txt, size):  # width in world units of text at curve size
    blf.size(fid, 100); return blf.dimensions(fid, txt)[0] / 100.0 * size * 1.0
def link(o): sc.collection.objects.link(o); return o
# ---------- materials
def mat(name, rgb, emit=False, rough=0.75, alpha=1.0):
    m = bpy.data.materials.new("EP4_" + name); m.use_nodes = True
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
    m = bpy.data.meshes.new("EP4_cube"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free(); return m
def mk_sphere():
    m = bpy.data.meshes.new("EP4_sph"); bm = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.5)
    except TypeError: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, diameter=.5)
    bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mk_cyl():
    m = bpy.data.meshes.new("EP4_cyl"); bm = bmesh.new()
    try: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.5, radius2=.5, depth=1.0)
    except TypeError: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, diameter1=1.0, diameter2=1.0, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
CUBE, SPH, CYL = mk_cube(), mk_sphere(), mk_cyl()
def ob(name, base, m, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), parent=None):
    d = base.copy(); d.materials.append(m)
    o = bpy.data.objects.new("EP4_" + name, d); link(o)
    o.location = loc; o.scale = sc_; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("EP4_" + name, None); link(o); o.location = loc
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
    cu = bpy.data.curves.new("EP4_" + name, 'FONT'); cu.body = body; cu.size = size; cu.font = vf
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0
    cu.materials.append(mat(name + "m", rgb, emit=True))
    o = bpy.data.objects.new("EP4_" + name, cu); link(o); o.location = loc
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
mWater = mat("water", C(70, 150, 235), alpha=0.65, rough=0.1); mVap = mat("vap", C(235, 245, 255), emit=True)
mMud = mat("mud", C(96, 64, 40)); mSun = mat("sun", C(255, 214, 60), emit=True)
# ---------- camera + lights
cam_d = bpy.data.cameras.new("EP4_Cam"); cam_d.lens = 70; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam = bpy.data.objects.new("EP4_Cam", cam_d); link(cam); sc.camera = cam
cam.location = (6.6, -22.4, 10.4)
tgt = Vector((0.2, 0, 1.0)); d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); CROT = tuple(cam.rotation_euler)
for nm, en, rot in (("EP4_k", 2.8, (0.8377, 0, -0.349)), ("EP4_f", 1.2, (1.134, 0, 0.96))):
    ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = en; lo = bpy.data.objects.new(nm, ld); link(lo); lo.rotation_euler = rot
# ---------- world props
ground = ob("ground", CUBE, mGreen, (0, 0, -0.5), (14, 9, 0.5))
P = [ob("pill%d" % i, CUBE, mPill, (x, y, 0), (0.55, 0.55, 2.4)) for i, (x, y) in enumerate(((-2.2, -1.2), (2.2, -1.2), (-2.2, 1.2), (2.2, 1.2)))]
slab = ob("slab", CUBE, mGrey, (0, 0, 2.4), (5.4, 3.0, 0.35))
ZT = 2.75  # slab top
# Rahim
R = empty("Rahim", (3.0, -3.1, 0)); R.scale = (1.5, 1.5, 1.5)
mOr = mat("or", C(255, 130, 20)); mSkin = mat("skin", C(210, 150, 110)); mBlk = mat("blk", C(20, 20, 20)); mBlue = mat("blu", C(40, 60, 120))
ob("legL", CYL, mBlue, (-.15, 0, 0), (.22, .22, .55), parent=R); ob("legR", CYL, mBlue, (.15, 0, 0), (.22, .22, .55), parent=R)
ob("body", CYL, mOr, (0, 0, .5), (.55, .42, .75), parent=R)
ob("armL", CYL, mOr, (-.36, 0, 1.0), (.17, .17, .55), rot=(0, 0.35, 0), parent=R); ob("armR", CYL, mOr, (.36, 0, 1.0), (.17, .17, .55), rot=(0, -0.35, 0), parent=R)
ob("head", SPH, mSkin, (0, 0, 1.55), (.62, .62, .62), parent=R)
ob("helm", SPH, mYel, (0, 0, 1.68), (.7, .7, .5), parent=R); ob("brim", CYL, mYel, (0, 0, 1.62), (.82, .82, .05), parent=R)
ob("eyeL", SPH, mBlk, (-.12, -.27, 1.58), (.09, .09, .09), parent=R); ob("eyeR", SPH, mBlk, (.12, -.27, 1.58), (.09, .09, .09), parent=R)
ob("smile", CUBE, mBlk, (0, -.29, 1.42), (.2, .03, .03), parent=R)
# ---------- timeline
T = {i: (ss[i], se[i]) for i in range(15)}
# s0 hook: finished slab + load box
slab.scale = (5.4, 3.0, 0.35)
K(slab, 1, s=(5.4, 3.0, 0.35))
for i, p in enumerate(P): K(p, 1, s=p.scale[:])
load = ob("load", CUBE, mYel, (0, 0, 7), (1.4, 1.2, 0.9))
f = F(2.57); K(load, 1, s=(0, 0, 0)); K(load, f - 1, s=(0, 0, 0)); K(load, f, s=(1.4, 1.2, 0.9)); K(load, 1, loc=(0, 0, 7)); K(load, f, loc=(0, 0, 7)); K(load, f + 8, loc=(0, 0, ZT)); K(load, f + 11, loc=(0, 0, ZT + 0.12)); K(load, f + 14, loc=(0, 0, ZT))
f = F(se[0] - 0.4); K(load, f, loc=(0, 0, ZT)); K(load, f + 8, loc=(0, 0, 9))
for t in (0.2, 3.3, 5.0): hop(R, t, 0.35)
# s1 pour: slab resets thin then grows with wet colour
fa = F(se[0] - 0.3); K(slab, fa, s=(5.4, 3.0, 0.35)); K(slab, fa + 10, s=(5.4, 3.0, 0.06))
fb = F(ss[1]); K(slab, fb, s=(5.4, 3.0, 0.06)); K(slab, F(se[1]), s=(5.4, 3.0, 0.35))
slabm = slab.data.materials[0]; colkey(slabm, 1, GREY); colkey(slabm, fa + 10, GREY); colkey(slabm, F(ss[1]) + 12, WET)
hop(R, ss[1], 0.4)
# s2 sun + vapor
sun = ob("sun", SPH, mSun, (-4.2, 1.5, 8.2), (1.5, 1.5, 1.5)); pop(sun, ss[2], (1.5, 1.5, 1.5), t1=se[6] + 0.5)
f = F(ss[2]);
for k in range(1, 4): pass
def pulse(t0, t1):
    f0, f1 = F(t0), F(t1); n = max(1, (f1 - f0) // 12)
    for k in range(n + 1):
        sv = 1.5 * (1.0 + (0.12 if k % 2 else 0)); K(sun, f0 + k * 12, s=(sv, sv, sv))
vap = []
VX = [(-1.8, -0.8), (-0.6, 0.6), (0.8, -0.4), (1.9, 0.5), (0.2, -1.1), (-1.2, 0.9), (2.3, -0.9), (-2.3, -0.2)]
def vapor(t0, t1, n=8):
    f0, f1 = F(t0), F(t1)
    for i in range(n):
        x, y = VX[i % len(VX)]; o = ob("vap%d_%d" % (f0, i), SPH, mVap, (x, y, ZT + .1), (.0, .0, .0))
        t = f0 + i * 7
        while t + 36 < f1:
            K(o, t, loc=(x, y, ZT + .1), s=(0, 0, 0)); K(o, t + 8, loc=(x + .1, y, ZT + 0.8), s=(.38, .38, .38)); K(o, t + 36, loc=(x - .1, y, ZT + 3.4), s=(0, 0, 0))
            t += 36 + 20
vapor(ss[2] + 0.5, se[3]); 
# s4 cracks
cracks = []
CR = [(-1.8, -0.7, 0.5), (-0.6, 0.5, -0.4), (0.9, -0.5, 0.9), (1.8, 0.6, -0.7), (0.0, -0.9, 1.4), (-1.5, 0.9, 0.2)]
for i, (x, y, a) in enumerate(CR):
    c = ob("crack%d" % i, CUBE, mCrack, (x, y, ZT - 0.005), (1.3, .13, .06), rot=(0, 0, a)); cracks.append(c)
    f0 = F(ss[4] + 0.25 * i)
    K(c, 1, s=(0, 0, 0)); K(c, f0, s=(0, 0, 0)); K(c, f0 + 8, s=(1.3 + 0.2 * (i % 3), .13, .06))
# s5 sacks
sacks = []; SK = [(-1.6, -0.7), (0.0, -0.7), (1.6, -0.7), (-1.6, 0.7), (0.0, 0.7), (1.6, 0.7)]
mSack2 = mSack
for i, (x, y) in enumerate(SK):
    s_ = ob("sack%d" % i, CUBE, mSack, (x, y, 9), (1.45, 1.2, 0.10)); sacks.append(s_)
    f0 = F(ss[5] + 0.18 * i); K(s_, 1, loc=(x, y, 9)); K(s_, f0, loc=(x, y, 9)); K(s_, f0 + 7, loc=(x, y, ZT + 0.05 + 0.02 * i)); K(s_, f0 + 9, loc=(x, y, ZT + 0.08))
hop(R, ss[5] + 0.1, 0.4)
# s6 dry
sm = sacks[0].data.materials[0]; colkey(sm, 1, C(116, 78, 48)); colkey(sm, F(ss[6]), C(116, 78, 48)); colkey(sm, F(ss[6]) + 24, TAN)
# NOTE: all sacks share the one material mSack -> one colour key set
pulse(ss[6], se[6]); vapor(ss[6] + 0.3, se[6], 5)
for s_ in sacks:
    f1 = F(ss[7]); fl = tuple(s_.location); K(s_, f1 - 1, loc=fl, s=tuple(s_.scale)); K(s_, f1 + 8, loc=(fl[0], fl[1], fl[2] + 4), s=(0, 0, 0))
# s7 bunds + water
BN = [((0, -1.45, ZT + .15), (5.5, .35, .3)), ((0, 1.45, ZT + .15), (5.5, .35, .3)), ((-2.6, 0, ZT + .15), (.35, 3.0, .3)), ((2.6, 0, ZT + .15), (.35, 3.0, .3))]
for i, (l, s_) in enumerate(BN):
    b = ob("bund%d" % i, CUBE, mMud, l, s_); f0 = F(ss[7] + 1.0 + .25 * i); K(b, f0 - 1, s=(0, 0, 0)); K(b, f0 + 6, s=s_)
water = ob("water", CUBE, mWater, (0, 0, ZT), (4.9, 2.6, .01)); fw = F(ss[7] + 3.4); K(water, 1, s=(0, 0, 0)); K(water, fw - 1, s=(0, 0, 0)); K(water, fw, s=(4.9, 2.6, .01)); K(water, fw + 20, s=(4.9, 2.6, .24))
# slab colour in curing: cooler
for c in cracks:
    f1 = F(ss[11]); K(c, f1 - 1, s=tuple(c.scale)); K(c, f1 + 6, s=(0, 0, 0))
# s8 calendar (7 + 3 boxes) along front
cal = []
for i in range(10):
    col = C(255, 205, 40) if i < 7 else C(255, 120, 40)
    b = ob("day%d" % i, CUBE, mat("day%d" % i, col, emit=True), (-1.1 + i * 0.245, -0.72, -DEPTH), (0.2, 0.2, 0.001), parent=cam); centre_plate(b); cal.append(b)
    t0 = (ss[8] + 0.2 + i * 0.2) if i < 7 else (ss[10] + 1.2 + (i - 7) * 0.25)
    K(b, 1, s=(0, 0, 0)); K(b, F(t0), s=(0, 0, 0)); K(b, F(t0) + 6, s=(.23, .23, .001)); K(b, F(t0) + 9, s=(.2, .2, .001))
# s9 strength bar (world, left)
frame_ = ob("barF", CUBE, mDark, (-1.17, 0.15, -DEPTH), (0.22, 1.5, 0.001), parent=cam); centre_plate(frame_)
fill = ob("barfill", CUBE, mat("barfm", C(255, 205, 40), emit=True), (-1.17, -0.62, -DEPTH + 0.01), (0.14, 0.0, 0.001), parent=cam); base_y(fill)
pop(frame_, ss[9], (0.22, 1.5, 0.001), t1=se[10] + 0.5)
fa = F(ss[9] + 1.8); K(fill, 1, s=(0, 0, 0)); K(fill, fa - 1, s=(0.14, 0.0, 0.001)); K(fill, fa + 20, s=(0.14, 1.4 * 0.66, 0.001))
fb = F(ss[9] + 4.9); K(fill, fb, s=(0.14, 1.4 * 0.66, 0.001)); K(fill, fb + 20, s=(0.14, 1.4, 0.001))
fo = F(se[10] + 0.5); K(fill, fo, s=(0.14, 1.4, 0.001)); K(fill, fo + 5, s=(0, 0, 0))
# cal tidy after s11
for b in cal:
    f1 = F(se[11]); K(b, f1, s=tuple(b.scale)); K(b, f1 + 6, s=(0, 0, 0))
# s11 water leaves, slab back to light grey
f1 = F(ss[11] + 1.5); K(water, f1, s=(4.9, 2.6, .24)); K(water, f1 + 10, s=(4.9, 2.6, .01))
colkey(slabm, F(ss[11]), WET); colkey(slabm, F(ss[11]) + 30, GREY)
for i in range(4):
    pass
hop(R, ss[11], 0.45); hop(R, ss[11] + 2.5, 0.45)
# s12 next day: slab wet again, load box tries
colkey(slabm, F(ss[12]) - 1, GREY); colkey(slabm, F(ss[12]) + 6, WET)
load2 = ob("load2", CUBE, mYel, (0, 0, 8), (1.4, 1.2, 0.9)); K(load2, 1, loc=(0, 0, 8))
f = F(ss[12] + 0.6); K(load2, 1, s=(0, 0, 0)); K(load2, f - 1, s=(0, 0, 0)); K(load2, f, s=(1.4, 1.2, 0.9)); K(load2, f, loc=(0, 0, 8)); K(load2, f + 8, loc=(0, 0, ZT + 0.05))
fn = F(se[12] - 0.8); K(load2, fn, loc=(0, 0, ZT + 0.05)); K(load2, fn + 8, loc=(0, 0, 10))
# s13 weak: cracks pop back + wobble
for i, c in enumerate(cracks):
    f0 = F(ss[13] + 0.3 + 0.18 * i); K(c, f0 - 1, s=(0, 0, 0)); K(c, f0 + 7, s=(1.3 + 0.2 * (i % 3), .13, .06))
for k in range(8):
    K(slab, F(ss[13] + .3) + k * 5, rot=(0, 0, 0.012 * (1 if k % 2 else -1)), s=(5.4, 3.0, 0.35))
K(slab, F(ss[13] + .3) + 40, rot=(0, 0, 0), s=(5.4, 3.0, 0.35))
# ---------- camera-space overlays
def cs(o, x, y): o.parent = cam; o.location = (x, y, -DEPTH); return o
# title plate
tp = ob("titleplate", CUBE, mDark, (0, 0, 0), (2.55, 0.74, 0.001)); tp.parent = cam; tp.location = (0, 1.82 - 0.37, -DEPTH)
tp.location = (0, 1.82, -DEPTH - 0.0); tp.location.z = -DEPTH
tp.data.transform(__import__('mathutils').Matrix.Translation((0, 0, -0.0005))) if False else None
t1 = text("t1", "CURING KYUN", 0.30, WHITE, (0, 2.0, -DEPTH + 0.01), parent=cam)
t2 = text("t2", "ZAROORI?", 0.34, YEL, (0, 1.66, -DEPTH + 0.01), parent=cam)
# plate geometry: cube origin is at base, so shift down by half height
tp.location = (0, 1.82, -DEPTH); tp.scale = (2.55, 0.80, 1.0)
tp.data.transform(__import__('mathutils').Matrix.Translation((0, 0, 0)))
# make plates centred: use data offset
centre_plate(tp); tp.scale = (2.55, 0.80, 0.001)
cp = ob("capplate", CUBE, mDark, (0, 0, 0), (2.55, 0.50, 0.001)); centre_plate(cp); cp.parent = cam; cp.location = (0, -1.16, -DEPTH)
# labels
def label(body, t0, t1, y=1.12, size=0.17):
    wd = tw(body, size) + 0.28
    e = empty("lab_" + body[:6], (0, y, -DEPTH), parent=cam)
    pl = ob("labp", CUBE, mDark, (0, 0, 0), (wd, size * 2.0, 0.001), parent=e); centre_plate(pl); pl.location = (0, 0, 0.0)
    tx = text("labt", body, size, YEL, (0, 0, 0.01), parent=e)
    pop(e, t0, (1, 1, 1), t1=t1)
    return e
label("DHOOP TEZ HAI", ss[2] + .2, se[2])
label("CEMENT KO PAANI CHAHIYE", ss[3] + 2.2, se[3] + .2)
label("SATAH PAR DARAREN", ss[4] + .2, se[4])
label("GEELI BORIYAN", ss[5] + .2, se[5])
label("BORIYAN SOOKH GAYIN", ss[6] + .2, se[6])
label("PONDING", ss[7] + 3.0, se[7] + .3)
label("7 DIN ROZ PAANI", ss[8] + .1, se[8])
label("7 DIN = 65-70% TAQAT", ss[9] + 1.6, ss[9] + 4.8)
label("28 DIN = POORI TAQAT", ss[9] + 4.9, se[9] + .2)
label("PPC CEMENT = 10 DIN", ss[10] + .1, se[10] + .3)
label("DIN 1: ABHI KAMZOR", ss[12] + .1, se[12])
label("BINA CURING = KAMZOR", ss[13] + .1, se[13] + .4)
label("KYA YEH THEEK HAI?", 3.3, se[0] + .2)
# check + X overlays
mGr = mat("grn", C(40, 180, 90), emit=True); mRd = mat("red", C(235, 50, 50), emit=True)
chk = empty("chk", (0, 0.15, -DEPTH), parent=cam)
a = ob("ck1", CUBE, mGr, (-0.2, -0.12, 0), (0.2, 0.7, 0.01), rot=(0, 0, math.radians(-45)), parent=chk); b = ob("ck2", CUBE, mGr, (0.0, -0.3, 0), (0.2, 1.2, 0.01), rot=(0, 0, math.radians(40)), parent=chk)
a.location = (-0.38, -0.14, 0); b.location = (-0.06, -0.38, 0)
pop(chk, ss[11] + 3.1, (1, 1, 1), t1=se[11] + 0.1)
xx = empty("xx", (0, 0.15, -DEPTH), parent=cam)
ob("x1", CUBE, mRd, (0, 0, 0), (0.22, 1.3, 0.01), rot=(0, 0, math.radians(45)), parent=xx); ob("x2", CUBE, mRd, (0, 0, 0), (0.22, 1.3, 0.01), rot=(0, 0, math.radians(-45)), parent=xx)
for o in xx.children: centre_plate(o)
pop(xx, se[12] - 1.9, (1, 1, 1), t1=se[12] + 0.2)
# follow card
fc = empty("follow", (0, 0.2, -DEPTH), parent=cam)
bp = ob("fcp", CUBE, mDark, (0, 0, 0), (2.4, 1.5, 0.001), parent=fc); centre_plate(bp)
text("fc1", "FOLLOW", 0.46, YEL, (0, 0.38, 0.01), parent=fc); text("fc2", "ROAD SE ROOF TAK", 0.2, WHITE, (0, -0.05, 0.01), parent=fc)
text("fc3", "roz ek naya civil topic", 0.15, WHITE, (0, -0.4, 0.01), parent=fc)
pop(fc, ss[14] - 0.2, (1, 1, 1))
# ---------- captions (word-by-word)
pref = bpy.context.preferences.edit
oldi = pref.keyframe_new_interpolation_type; pref.keyframe_new_interpolation_type = 'CONSTANT'
mW = mat("capw", WHITE, emit=True); mY = mat("capy", YEL, emit=True)
chunks = []; cur = []
for wd_ in words:
    cur.append(wd_); chars = sum(len(x[0]) + 1 for x in cur)
    if wd_[0][-1] in ".?!," or chars > 15 or len(cur) >= 4: chunks.append(cur); cur = []
if cur: chunks.append(cur)
CAPY = -1.16; CSIZE = 0.30; MAXW = 2.35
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
