import bpy, bmesh, math, json, os, blf, random
from mathutils import Vector
D = r"D:\Claude Videos\Road Layers\ep012"
FONT = r"C:\Windows\Fonts\arialbd.ttf"
TEMPO = 1.12; FPS = 24; DUR = 32.72
Wd = json.load(open(D + r"\words12.json"))
words = [(w_, a_, b_, i_) for i_, w_, a_, b_ in Wd["words"]]; ss = Wd["sent_start"]; se = Wd["sent_end"]
def F(t): return int(round(t / TEMPO * FPS)) + 1
def lin(c): 
    c = c / 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
def C(r, g, b): return (lin(r), lin(g), lin(b))
# ---------- purge my own previous data
old = bpy.data.scenes.get("EP012")
if old: bpy.data.scenes.remove(old)
for coll in (bpy.data.objects, bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights, bpy.data.worlds, bpy.data.actions):
    for d in [x for x in coll if x.name.startswith("EP12_")]: coll.remove(d)
sc = bpy.data.scenes.new("EP012")
ref = None
r = sc.render
r.engine = 'BLENDER_EEVEE'; r.resolution_x = 720; r.resolution_y = 1280; r.resolution_percentage = 100; r.fps = FPS
sc.frame_start = 1; sc.frame_end = int(DUR * FPS)
sc.view_settings.view_transform = 'Standard'; sc.view_settings.look = 'None'
sc.eevee.taa_render_samples = 16
w = bpy.data.worlds.new("EP12_World"); w.use_nodes = True
w.node_tree.nodes['Background'].inputs[0].default_value = (0.015, 0.03, 0.09, 1); sc.world = w
vf = bpy.data.fonts.load(FONT, check_existing=True)
fid = blf.load(FONT)
def tw(txt, size):  # width in world units of text at curve size
    blf.size(fid, 100); return blf.dimensions(fid, txt)[0] / 100.0 * size * 1.0
def link(o): sc.collection.objects.link(o); return o
# ---------- materials
def mat(name, rgb, emit=False, rough=0.75, alpha=1.0):
    m = bpy.data.materials.new("EP12_" + name); m.use_nodes = True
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
    m = bpy.data.meshes.new("EP12_cube"); bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free(); return m
def mk_sphere():
    m = bpy.data.meshes.new("EP12_sph"); bm = bmesh.new()
    try: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, radius=.5)
    except TypeError: bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=14, diameter=.5)
    bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
def mk_cyl():
    m = bpy.data.meshes.new("EP12_cyl"); bm = bmesh.new()
    try: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, radius1=.5, radius2=.5, depth=1.0)
    except TypeError: bmesh.ops.create_cone(bm, cap_ends=True, segments=28, diameter1=1.0, diameter2=1.0, depth=1.0)
    bmesh.ops.translate(bm, vec=(0, 0, .5), verts=bm.verts); bm.to_mesh(m); bm.free()
    for p in m.polygons: p.use_smooth = True
    return m
CUBE, SPH, CYL = mk_cube(), mk_sphere(), mk_cyl()
def ob(name, base, m, loc=(0, 0, 0), sc_=(1, 1, 1), rot=(0, 0, 0), parent=None):
    d = base.copy(); d.materials.append(m)
    o = bpy.data.objects.new("EP12_" + name, d); link(o)
    o.location = loc; o.scale = sc_; o.rotation_euler = rot
    if parent: o.parent = parent
    return o
def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new("EP12_" + name, None); link(o); o.location = loc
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
    cu = bpy.data.curves.new("EP12_" + name, 'FONT'); cu.body = body; cu.size = size; cu.font = vf
    cu.align_x = align; cu.align_y = 'CENTER'; cu.extrude = 0
    cu.materials.append(mat(name + "m", rgb, emit=True))
    o = bpy.data.objects.new("EP12_" + name, cu); link(o); o.location = loc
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
cam_d = bpy.data.cameras.new("EP12_Cam"); cam_d.lens = 70; cam_d.sensor_fit = 'VERTICAL'; cam_d.sensor_width = 36; cam_d.sensor_height = 36
cam = bpy.data.objects.new("EP12_Cam", cam_d); link(cam); sc.camera = cam
cam.location = (14.5, -17.0, 10.4)
tgt = Vector((0.0, -0.5, -0.3)); cam.location = tgt + (cam.location - tgt) * 0.8; d = tgt - cam.location
cam.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); CROT = tuple(cam.rotation_euler)
for nm, en, rot in (("EP12_k", 0.9, (0.8377, 0, -0.349)), ("EP12_f", 0.5, (1.134, 0, 0.96))):
    ld = bpy.data.lights.new(nm, 'SUN'); ld.energy = en; lo = bpy.data.objects.new(nm, ld); link(lo); lo.rotation_euler = rot
# ---------- world props (flyover: precast girder, yard to site)
mPill2 = mat("pillar", PILL); mGird = mat("gird", C(190, 194, 202)); mDeck = mat("deck", C(120, 124, 132))
mGreenT = mat("groundT", C(40, 70, 40), alpha=0.18, rough=0.9); mRoad = mat("road", C(60, 64, 74), alpha=0.5, rough=0.9)
mCar = mat("car", C(220, 50, 50)); mGlass = mat("glass", C(170, 210, 240)); mTyre = mat("tyre", C(25, 25, 28))
mStr = mat("strand", C(255, 205, 40), emit=True); mTrl = mat("trailer", C(50, 54, 64)); mRebar = mat("rebar", C(150, 90, 50))
mMold = mat("mold", C(205, 170, 110)); mCrane = mat("crane", YEL); mHook = mat("hook", C(240, 240, 240))
ground = ob("ground", CUBE, mGreenT, (0, 0, -2.2), (14, 12, 2.2))
road = ob("road", CUBE, mRoad, (0, 0.3, 0), (2.0, 14, 0.12)); RZ = 0.12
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
PX = (-1.3, 1.3); GY = (0.6, 1.8); PH = 1.7; GL = 3.4
def make_car(name):
    car = empty(name, (0.0, -5.0, RZ)); car.rotation_euler = (0, 0, math.pi); car.scale = (0.7, 0.7, 0.7)
    ob(name + "cb", CUBE, mCar, (0, 0, 0.12), (0.8, 1.5, 0.36), parent=car); ob(name + "cc", CUBE, mGlass, (0, 0.1, 0.46), (0.6, 0.7, 0.3), parent=car)
    for wx in (-0.4, 0.4):
        for wy in (-0.5, 0.5): ob(name + "w", CYL, mTyre, (wx, wy, 0.12), (0.26, 0.26, 0.1), rot=(0, math.pi / 2, 0), parent=car)
    return car
# s0: finished flyover shown first
FIN = empty("fin", (0, 0, 0))
for x in PX:
    for y in GY: ob("fp", CUBE, mPill2, (x, y, 0), (0.45, 0.45, PH), parent=FIN)
for y in GY: ob("fg", CUBE, mGird, (0, y, PH), (GL, 0.35, 0.3), parent=FIN)
ob("fd", CUBE, mDeck, (0, 1.2, PH + 0.3), (3.6, 2.4, 0.2), parent=FIN)
K(FIN, 1, s=(1, 1, 1)); K(FIN, F(EN[0] + 0.1), s=(1, 1, 1)); K(FIN, F(EN[0] + 0.1) + 3, s=(0, 0, 0))
# s1: casting yard: mould then girder
mold = ob("mold", CUBE, mMold, (0, -3.0, 0), (3.7, 0.75, 0.12)); pop(mold, ST[1] + 0.3, (3.7, 0.75, 0.12), t1=ST[2] + 0.3)
G = empty("G", (0, -3.0, 0.15))
body = ob("gbody", CUBE, mGird, (0, 0, 0), (GL, 0.35, 0.3), parent=G)
K(G, 1, s=(0, 0, 0)); K(G, F(ST[1] + 1.0) - 1, s=(0, 0, 0)); K(G, F(ST[1] + 1.0) + 5, s=(1.1, 1.1, 1.1)); K(G, F(ST[1] + 1.0) + 9, s=(1, 1, 1))
# s2: steel strands tensioned (bright yellow bars on the front face)
strands = []
for i, z in enumerate((0.07, 0.15, 0.23)):
    s_ = ob("str", CUBE, mStr, (0, -0.19, z), (GL + 0.5, 0.03, 0.03), parent=G); strands.append(s_)
    K(s_, 1, s=(0, 0, 0)); K(s_, F(ST[2] + 0.3 + i * 0.4), s=(0, 0, 0)); K(s_, F(ST[2] + 0.5 + i * 0.4), s=(GL + 0.5, 0.03, 0.03) if False else (1, 1, 1))
    s_.scale = (1, 1, 1)
# rebuild strands with proper scale keys (mesh scale equals size)
for i, s_ in enumerate(strands):
    s_.animation_data_clear()
    fin = (GL + 0.5, 0.03, 0.03)
    K(s_, 1, s=(0, 0, 0)); K(s_, F(ST[2] + 0.3 + i * 0.4), s=(0, 0, 0)); K(s_, F(ST[2] + 0.55 + i * 0.4), s=fin)
    K(s_, F(ST[2] + 1.8), s=fin); K(s_, F(ST[2] + 2.0), s=(fin[0], 0.05, 0.05)); K(s_, F(ST[2] + 2.3), s=fin)
    K(s_, F(ST[4] + 1.5), s=fin); K(s_, F(ST[4] + 1.7), s=(0, 0, 0))
# s3: trailer carries it to site, pillars appear
trl = ob("trl", CUBE, mTrl, (0, 0, -0.1), (3.0, 0.6, 0.1), parent=G)
for wx in (-1.1, 1.1):
    for wy in (-0.22, 0.22): ob("tw", CYL, mTyre, (wx, wy, -0.1), (0.2, 0.2, 0.08), rot=(math.pi / 2, 0, 0), parent=G)
K(trl, 1, s=(0, 0, 0)); K(trl, F(ST[3] - 0.2), s=(0, 0, 0)); K(trl, F(ST[3] + 0.1), s=(3.0, 0.6, 0.1))
K(trl, F(ST[4] + 0.3), s=(3.0, 0.6, 0.1)); K(trl, F(ST[4] + 0.6), s=(0, 0, 0))
for x in PX:
    for y in GY:
        p_ = ob("pillar", CUBE, mPill2, (x, y, 0), (0.45, 0.45, PH)); pop(p_, ST[3] + 0.2, (0.45, 0.45, PH))
g2 = ob("g2", CUBE, mGird, (0, GY[1], PH), (GL, 0.35, 0.3)); pop(g2, ST[3] + 1.0, (GL, 0.35, 0.3))
YS = -3.0; YW = -0.6
K(G, F(ST[3] + 0.2), loc=(0, YS, 0.15)); K(G, F(EN[3]), loc=(0, YW, 0.15))
# s4: crane lifts it over the pillars and lowers it onto them
mast = ob("mast", CYL, mCrane, (2.5, 0.0, 0), (0.22, 0.22, 3.4)); pop(mast, ST[4] - 0.1, (0.22, 0.22, 3.4))
boom = ob("boom", CUBE, mCrane, (1.2, 0.0, 3.3), (2.7, 0.14, 0.14)); pop(boom, ST[4] - 0.1, (2.7, 0.14, 0.14))
hook = ob("hook", CUBE, mHook, (0, YW, 0.45), (0.03, 0.03, 2.85))
def hookk(f, gy, gz):
    hook.location = (0, gy, gz + 0.3); hook.scale = (0.03, 0.03, 3.3 - (gz + 0.3)); hook.keyframe_insert('location', frame=f); hook.keyframe_insert('scale', frame=f)
hook.scale = (0, 0, 0); hook.keyframe_insert('scale', frame=1); hook.keyframe_insert('scale', frame=F(ST[4]) )
hookk(F(ST[4] + 0.3), YW, 0.15); hookk(F(ST[4] + 1.5), YW, 2.4); hookk(F(ST[4] + 2.4), GY[0], 2.4); hookk(F(EN[4] - 0.1), GY[0], PH)
K(G, F(ST[4] + 0.3), loc=(0, YW, 0.15)); K(G, F(ST[4] + 1.5), loc=(0, YW, 2.4)); K(G, F(ST[4] + 2.4), loc=(0, GY[0], 2.4)); K(G, F(EN[4] - 0.1), loc=(0, GY[0], PH))
for o in (mast, boom): K(o, F(ST[5] + 0.3), s=tuple(o.scale)); K(o, F(ST[5] + 0.6), s=(0, 0, 0))
K(hook, F(ST[5] + 0.3), s=tuple(hook.scale)); K(hook, F(ST[5] + 0.6), s=(0, 0, 0))
# s5: rebar over the girders, then the deck concrete
bars = []
for i in range(6):
    br = ob("rb", CUBE, mRebar, (0, 0.2 + i * 0.4, PH + 0.3), (3.6, 0.05, 0.05)); pop(br, ST[5] + 0.3 + i * 0.25, (3.6, 0.05, 0.05)); bars.append(br)
deck = ob("deck", CUBE, mDeck, (0, 1.2, PH + 0.3), (3.6, 2.4, 0.2))
K(deck, 1, s=(0, 0, 0)); K(deck, F(ST[5] + 2.6) - 1, s=(0, 0, 0)); K(deck, F(ST[5] + 2.6), s=(3.6, 2.4, 0.02)); K(deck, F(ST[5] + 3.8), s=(3.6, 2.4, 0.2))
for b_ in bars: K(b_, F(ST[5] + 3.8), s=(3.6, 0.05, 0.05)); K(b_, F(ST[5] + 3.85), s=(0, 0, 0))
K(deck, F(EN[6] + 0.2), s=(3.6, 2.4, 0.2)); K(deck, F(EN[6] + 0.4), s=(0, 0, 0))
# s6: traffic keeps flowing under the flyover
car = make_car("car")
K(car, 1, s=(0, 0, 0)); K(car, F(ST[6]) - 1, s=(0, 0, 0), loc=(0.0, -5.0, RZ)); K(car, F(ST[6]), s=(0.7, 0.7, 0.7), loc=(0.0, -5.0, RZ)); K(car, F(EN[6]), loc=(0.0, 5.0, RZ))
K(car, F(EN[6]) + 1, s=(0, 0, 0))
for t in (0.4, 2.4, 6.0, 12.4, 18.0, 23.0, 28.0): hop(R, t, 0.4)
# ---------- camera-space overlays
def cs(o, x, y): o.parent = cam; o.location = (x, y, -DEPTH); return o
# title plate
tp = ob("titleplate", CUBE, mDark, (0, 0, 0), (2.55, 0.56, 0.001)); centre_plate(tp); tp.parent = cam; tp.location = (0, 1.95, -DEPTH)
t1 = text("t1", "FLYOVER GIRDER", 0.2, WHITE, (0, 2.07, -DEPTH + 0.01), parent=cam)
t2 = text("t2", "YARD MEIN KYUN BANTE?", 0.2, YEL, (0, 1.83, -DEPTH + 0.01), parent=cam)
cp = ob("capplate", CUBE, mDark, (0, 0, 0), (2.55, 0.34, 0.001)); centre_plate(cp); cp.parent = cam; cp.location = (0, -1.2, -DEPTH)
def label(body, t0, t1, y=1.5, size=0.15):
    wd = tw(body, size) + 0.28
    e = empty("lab_" + body[:6], (0, y, -DEPTH), parent=cam)
    pl = ob("labp", CUBE, mDark, (0, 0, 0), (wd, size * 2.0, 0.001), parent=e); centre_plate(pl); pl.location = (0, 0, 0.0)
    tx = text("labt", body, size, YEL, (0, 0, 0.01), parent=e)
    pop(e, t0, (1, 1, 1), t1=t1); return e
label("GIRDER YARD MEIN KYUN?", ST[0] + .3, EN[0] + .2)
label("PEHLE SE YARD MEIN", ST[1] + .2, EN[1])
label("PRESTRESSING: TAREIN KASI", ST[2] + .2, EN[2], size=0.13)
label("PHIR SITE TAK", ST[3] + .2, EN[3])
label("CRANE PILLARS PAR RAKHTI", ST[4] + .2, EN[4], size=0.13)
label("UPAR DECK KA CONCRETE", ST[5] + .2, EN[5])
label("KAAM TEZ, TRAFFIC KAM RUKI", ST[6] + .2, EN[6], size=0.13)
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
