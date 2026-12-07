import sys, numpy as np, cv2
from PIL import Image

def key(path, out):
    im = np.array(Image.open(path).convert('RGB')).astype(np.float32)
    r, g, b = im[..., 0], im[..., 1], im[..., 2]
    greenness = g - np.maximum(r, b)
    # soft alpha: strong green -> 0, no green -> 1
    a = np.clip(1.0 - (greenness - 35.0) / 75.0, 0, 1)
    hard = (a > 0.5).astype(np.uint8)
    # keep the largest foreground blob (kills stray specks), fill holes
    n, lab, st, _ = cv2.connectedComponentsWithStats(hard)
    k = 1 + np.argmax(st[1:, cv2.CC_STAT_AREA])
    blob = (lab == k).astype(np.uint8)
    blob = cv2.morphologyEx(blob, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    # fill interior holes that are not background-coloured (e.g. between arm and body stays transparent if green)
    near = cv2.dilate(blob, np.ones((7, 7), np.uint8))
    a = a * near
    # background colour estimate: median of pure-background pixels near the figure
    ring = (cv2.dilate(blob, np.ones((61, 61), np.uint8)) > 0) & (cv2.dilate(blob, np.ones((15, 15), np.uint8)) == 0) & (greenness > 90)
    B = np.median(im[ring], axis=0) if ring.sum() > 100 else np.array([40, 220, 30.0])
    # decontaminate: F = (C - (1-a)B)/a on partially transparent pixels
    aa = np.maximum(a, 0.08)[..., None]
    F = (im - (1 - aa) * B) / aa
    F = np.where(a[..., None] > 0.97, im, F)
    # despill remaining green tint
    Fg = F[..., 1]; mx = np.maximum(F[..., 0], F[..., 2])
    F[..., 1] = np.minimum(Fg, mx + 4)
    F = np.clip(F, 0, 255)
    # tighten the edge by ~1px and soften slightly
    a8 = (np.clip((a - 0.12) / 0.88, 0, 1) * 255).astype(np.uint8)
    a8 = cv2.erode(a8, np.ones((3, 3), np.uint8))
    a8 = cv2.GaussianBlur(a8, (0, 0), 0.9)
    rgba = np.dstack([F.astype(np.uint8), a8])
    ys, xs = np.where(a8 > 10)
    rgba = rgba[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Image.fromarray(rgba, 'RGBA').save(out)
    return rgba.shape

U = "/mnt/user-data/uploads/New for Storage/ZainPoses/"
for n in ['walkA', 'walkB', 'sit', 'shock', 'phone', 'stare']:
    print(n, key(U + n + '.jpg', f'spr/{n}.png'))
