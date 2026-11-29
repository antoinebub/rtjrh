import numpy as np, zlib, os
from PIL import Image, ImageDraw, ImageFilter

PI2 = 2 * np.pi
def shade(c, f): return tuple(max(0, min(255, int(v * f))) for v in c)

# ------------------------------------------------------------------ bruit
def vnoise(H, W, scale, rng):
    scale = max(float(scale), 1.0)
    gh, gw = int(H / scale) + 3, int(W / scale) + 3
    g = rng.random((gh, gw))
    ys = np.arange(H) / scale; xs = np.arange(W) / scale
    y0 = ys.astype(int); x0 = xs.astype(int)
    fy = (ys - y0)[:, None]; fx = (xs - x0)[None, :]
    fy = fy * fy * (3 - 2 * fy); fx = fx * fx * (3 - 2 * fx)
    a = g[y0][:, x0]; b = g[y0][:, x0 + 1]; c = g[y0 + 1][:, x0]; d = g[y0 + 1][:, x0 + 1]
    return a * (1 - fx) * (1 - fy) + b * fx * (1 - fy) + c * (1 - fx) * fy + d * fx * fy

def fbm(H, W, rng, s0, octs=3):
    out = np.zeros((H, W)); amp = 1.0; tot = 0.0; s = s0
    for _ in range(octs):
        out += amp * vnoise(H, W, s, rng); tot += amp; amp *= .5; s /= 2
    return out / tot

def tint(base, v): return base[None, None, :] * v[..., None]

# ------------------------------------------------------------------ tissus
def f_plain(X, Y, base, acc, rng, u, H, W):
    n = fbm(H, W, rng, 6 * u); g = rng.random((H, W))
    return tint(base, 0.92 + 0.12 * (n - .5) + 0.05 * (g - .5))

def f_denim(X, Y, base, acc, rng, u, H, W):
    tw = np.sin((X + Y) * PI2 / (0.75 * u)) * .5 + .5
    n = fbm(H, W, rng, 5 * u); streak = vnoise(H, W, 1.2 * u, rng)
    v = 0.84 + 0.14 * tw + 0.3 * (n - .5) + 0.10 * (streak - .5)
    col = tint(base, v)
    wh = ((rng.random((H, W)) > 0.9) * 0.22)[..., None]
    return col * (1 - wh) + 235 * wh

def f_velvet(X, Y, base, acc, rng, u, H, W):
    n = fbm(H, W, rng, 8 * u); g = rng.random((H, W))
    col = tint(base, 0.62 + 0.55 * n + 0.10 * (g - .5))
    return col

def f_stars(X, Y, base, acc, rng, u, H, W):
    col = f_velvet(X, Y, base, acc, rng, u, H, W)
    st = rng.random((H, W)) > 0.994
    st = np.maximum(st, np.roll(st, 1, 0) * (rng.random((H, W)) > .5))
    col[st] = np.array(acc) * 1.1
    return np.clip(col, 0, 255)

def f_gothic(X, Y, base, acc, rng, u, H, W):
    col = f_velvet(X, Y, base, acc, rng, u, H, W)
    lace = (np.sin(X * PI2 / (2.2 * u)) * np.sin(Y * PI2 / (2.2 * u)) > 0.55) & (np.sin((X + Y) * PI2 / (9 * u)) > .2)
    col[lace] = col[lace] * .45 + np.array(acc) * .35
    return col

def f_satin(X, Y, base, acc, rng, u, H, W):
    n = fbm(H, W, rng, 14 * u)
    sheen = .5 + .5 * np.sin((X * .5 + Y) * PI2 / (26 * u) + 3 * n)
    col = tint(base, 0.62 + 0.55 * sheen ** 2)
    return col + (255 * 0.30 * sheen ** 7)[..., None]

def f_petals(X, Y, base, acc, rng, u, H, W):
    col = f_satin(X, Y, base, acc, rng, u, H, W)
    cell = 6.0 * u; K = 64; R = rng.random((K, K, 3))
    ix = np.floor(X / cell).astype(int); iy = np.floor(Y / cell).astype(int)
    r = R[iy % K, ix % K]
    lx = X - (ix + r[..., 0]) * cell; ly = Y - (iy + r[..., 1]) * cell
    ang = r[..., 2] * 3.14
    xr = lx * np.cos(ang) + ly * np.sin(ang); yr = -lx * np.sin(ang) + ly * np.cos(ang)
    petal = (xr / (1.5 * u)) ** 2 + (yr / (0.8 * u)) ** 2 < 1
    col[petal] = col[petal] * .35 + np.array(acc) * .75
    return np.clip(col, 0, 255)

def f_brocade(X, Y, base, acc, rng, u, H, W):
    col = f_satin(X, Y, base, acc, rng, u, H, W) * .9
    d = np.abs(((X / (3 * u)) % 1) - .5) + np.abs(((Y / (3 * u)) % 1) - .5)
    motif = (d < .28) | ((d > .42) & (d < .5))
    col[motif] = col[motif] * .4 + np.array(acc)[None, :] * .62
    return np.clip(col, 0, 255)

def _leather(X, Y, base, rng, u, H, W):
    g = fbm(H, W, rng, 1.6 * u, 3); m = fbm(H, W, rng, 5 * u, 3)
    col = tint(base, 0.70 + 0.45 * g)
    col += (np.clip(g - .72, 0, 1) * 220)[..., None]
    crack = np.abs(m - .5) < 0.008
    col[crack] *= .4
    return col, m

def f_leather(X, Y, base, acc, rng, u, H, W):
    return _leather(X, Y, base, rng, u, H, W)[0]

def f_ember(X, Y, base, acc, rng, u, H, W):
    col, m = _leather(X, Y, base, rng, u, H, W)
    crack = np.abs(m - .5) < 0.011
    glow = np.array([255., 120., 25.])[None, :] * (0.8 + 0.5 * rng.random((H, W)))[..., None]
    col[crack] = glow[crack]
    return np.clip(col, 0, 255)

def f_plaid(X, Y, base, acc, rng, u, H, W):
    col = f_plain(X, Y, base, acc, rng, u, H, W)
    pv = ((X // (3 * u)) % 4 == 0); ph = ((Y // (3 * u)) % 4 == 0)
    tw = (np.sin((X + Y) * PI2 / (.7 * u)) * .5 + .5) * .12 + .9
    col[pv | ph] = (col[pv | ph] * .45 + np.array(acc) * .6)
    col[pv & ph] *= .75
    return np.clip(col * tw[..., None], 0, 255)

def f_gingham(X, Y, base, acc, rng, u, H, W):
    cx = (X // (2.4 * u)) % 2; cy = (Y // (2.4 * u)) % 2
    k = (cx + cy)[..., None]
    col = np.where(k == 0, np.array(acc), np.where(k == 1, (np.array(base) + np.array(acc)) / 2, np.array(base))).astype(float)
    w_ = (np.sin(X * PI2 / (.7 * u)) * np.sin(Y * PI2 / (.7 * u))) * .07 + .93
    n = fbm(H, W, rng, 4 * u)
    return col * (w_ + .12 * (n - .5))[..., None]

def f_canvas(X, Y, base, acc, rng, u, H, W):
    w_ = (np.sin(X * PI2 / (.9 * u)) * np.sin(Y * PI2 / (.9 * u))) * .10
    n = fbm(H, W, rng, 7 * u); st = np.clip(fbm(H, W, rng, 3 * u) - .6, 0, 1)
    return tint(base, 0.85 + w_ + .38 * (n - .5) - .6 * st)

def f_mesh(X, Y, base, acc, rng, u, H, W):
    cell = np.sin(X * PI2 / (.8 * u)) * np.sin(Y * PI2 / (.8 * u))
    holes = (np.sin(X * PI2 / (2.4 * u)) * np.sin(Y * PI2 / (2.4 * u))) > .82
    v = (.86 + .14 * cell) * (1 - .30 * holes)
    return tint(base, v + .08 * (fbm(H, W, rng, 6 * u) - .5))

def f_scales(X, Y, base, acc, rng, u, H, W):
    s = 2.4 * u; rh = .6 * s
    row = np.floor(Y / rh); lx = ((X + (row % 2) * s / 2) % s) - s / 2; ly = (Y % rh)
    dist = np.sqrt(lx ** 2 + (ly * 1.25) ** 2)
    k = np.clip(1 - dist / (.62 * s), 0, 1)
    col = tint(base, 0.55 + 0.7 * k)
    col += (np.clip(k - .72, 0, 1) * 300)[..., None] * (np.array(acc) / 255)[None, None, :]
    return col

def f_tulle(X, Y, base, acc, rng, u, H, W):
    m = np.sin(X * PI2 / (.7 * u)) * np.sin(Y * PI2 / (.7 * u)) * .07
    n = fbm(H, W, rng, 6 * u)
    col = tint(base, 0.95 + m + .16 * (n - .5))
    sp = rng.random((H, W)) > 0.992
    col[sp] = np.array(acc) * 1.1
    return np.clip(col, 0, 255)

def f_sequins(X, Y, base, acc, rng, u, H, W):
    col = f_satin(X, Y, base, acc, rng, u, H, W) * .85
    sq = (np.sin(X * PI2 / (.9 * u)) * np.sin(Y * PI2 / (.9 * u))) > .25
    col[sq] *= 1.25
    g = rng.random((H, W)) > .985
    col[g] = np.array(acc) * 1.1
    return np.clip(col, 0, 255)

def f_rock(X, Y, base, acc, rng, u, H, W):
    col = _leather(X, Y, base, rng, u, H, W)[0]
    cx = (X % (4 * u)) - 2 * u; cy = (Y % (4 * u)) - 2 * u
    stud = cx ** 2 + cy ** 2 < (.42 * u) ** 2
    hl = (cx + .15 * u) ** 2 + (cy + .15 * u) ** 2 < (.16 * u) ** 2
    col[stud] = np.array(acc) * .8; col[stud & hl] = (250, 250, 255)
    return np.clip(col, 0, 255)

FABRICS = {"glamour": f_sequins, "rock": f_rock, "summer": f_mesh, "casual": f_denim, "gothic": f_gothic, "kawaii": f_plain, "sport": f_mesh, "elegant": f_satin,
           "royal": f_brocade, "punk": f_plaid, "cottage": f_gingham, "mage": f_stars, "pirate": f_canvas,
           "sakura": f_petals, "aquatic": f_scales, "fairy": f_tulle, "volcanic": f_ember}
SOFT = {"summer", "casual", "kawaii", "cottage", "pirate", "punk", "sport"}

def overlay(gi, col, X, Y, acc, u):
    k = gi % 6
    a = np.array(acc, float)
    if k == 1:
        m = (Y // (2.4 * u)) % 2 == 0
        col[m] = col[m] * .8 + a * .2
    elif k == 3:
        d = ((X % (4 * u)) - 2 * u) ** 2 + ((Y % (4 * u)) - 2 * u) ** 2 < (.65 * u) ** 2
        col[d] = col[d] * .35 + a * .65
    elif k == 5:
        m = ((X + Y) // (2.2 * u)) % 4 == 0
        col[m] = col[m] * .75 + a * .25
    return col

# ------------------------------------------------------------------ équipement
S = 4
FACE = {
 "b_front": (20,20,28,32), "b_back": (32,20,40,32), "b_r": (16,20,20,32), "b_l": (28,20,32,32), "b_top": (20,16,28,20),
 "a_out": (40,20,44,32), "a_front": (44,20,48,32), "a_in": (48,20,52,32), "a_back": (52,20,56,32), "a_top": (44,16,48,20), "a_bot": (48,16,52,20),
 "l_out": (0,20,4,32), "l_front": (4,20,8,32), "l_in": (8,20,12,32), "l_back": (12,20,16,32), "l_bot": (8,16,12,20),
 "h_top": (8,0,16,8), "h_r": (0,8,8,16), "h_front": (8,8,16,16), "h_l": (16,8,24,16), "h_back": (24,8,32,16),
}
def part(name, f0=0.0, f1=1.0):
    x0, y0, x1, y1 = FACE[name]; h = y1 - y0
    return (x0, y0 + h * f0, x1, y0 + h * f1)

# gid -> (fin corps, longueur manches, col roulé, col V, ourlet)
CHEST = {"tshirt": (1.0, .4, False, "v", True), "blouse": (1.0, 1.0, False, "v", True), "dress": (1.0, .3, False, "scoop", True),
         "sweater": (1.0, 1.0, True, None, True), "jacket": (1.0, 1.0, False, "v", True), "swimsuit": (.85, 0, False, "deep", True),
         "kimono": (1.0, 1.0, False, "deep", True), "tank": (1.0, 0, False, "scoop", True), "hoodie": (1.0, 1.0, True, None, True),
         "crop": (.5, 0, False, None, False),
         "gown": (1.0, .25, False, "scoop", True), "cardigan": (1.0, 1.0, False, "v", True), "sundress": (1.0, 0, False, "scoop", True)}
LEGS = {"skirt": .5, "shorts": .4, "pants": 1.0, "leggings": 1.0, "cycling": .7}
FEET = {"boots": .58, "sneakers": .33, "ballerinas": .2, "sandals": .14, "heels": .2}
HEAD = {"ribbon": .25, "hat": .45, "headband": .22, "crown": .38, "beret": .35, "tiara": .3}

def equip_tex(path, sid, gid, slot, prim, sec, gi):
    rng = np.random.default_rng(zlib.crc32(f"{sid}_{gid}".encode()))
    W, H, u = 64 * S, 32 * S, float(S)
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    tx, ty = X / u, Y / u
    base = np.array(shade(prim, .88 + .05 * (gi % 5)), float); acc = np.array(sec, float)
    if gid in ("crown", "tiara"): base = np.array([226, 184, 60.]); fab = f_satin
    else: fab = FABRICS[sid]
    col = fab(X, Y, base, acc, rng, u, H, W)
    col = overlay(gi, col, X, Y, acc, u)
    trim = f_plain(X, Y, acc, acc, rng, u, H, W)
    alpha = np.zeros((H, W), bool)
    faces, sides, hem = [], [], []   # sides : faces avec bas d'ourlet

    def add(face, side=False):
        faces.append(face)
        if side: sides.append(face)
    def sel(f):
        x0, y0, x1, y1 = f
        return (slice(int(round(y0 * S)), int(round(y1 * S))), slice(int(round(x0 * S)), int(round(x1 * S))))
    def mask(f):
        m = np.zeros((H, W), bool); m[sel(f)] = True; return m
    def circle(cx, cy, r, color):
        m = ((tx - cx) ** 2 + (ty - cy) ** 2 < r ** 2) & alpha
        col[m] = color

    if slot == "chest":
        bend, aend, turtle, neck, hasHem = CHEST[gid]
        for n in ("b_front", "b_back", "b_r", "b_l"): add(part(n, 0, bend), True)
        if gid != "crop": add(FACE["b_top"])
        if aend > 0:
            for n in ("a_out", "a_front", "a_in", "a_back"): add(part(n, 0, aend), True)
            add(FACE["a_top"])
            if aend >= 1.0: add(FACE["a_bot"])
        for f in faces: alpha[sel(f)] = True
    elif slot == "legs":
        for n in ("b_front", "b_back", "b_r", "b_l"): add(part(n, .62, 1.0))
        lend = LEGS[gid]
        for n in ("l_out", "l_front", "l_in", "l_back"): add(part(n, 0, lend), True)
        for f in faces: alpha[sel(f)] = True
    elif slot == "feet":
        fr = FEET[gid]
        for n in ("l_out", "l_front", "l_in", "l_back"): add(part(n, 1 - fr, 1.0), True)
        add(FACE["l_bot"])
        for f in faces: alpha[sel(f)] = True
        if gid == "sandals":  # seulement des lanières
            keep = np.zeros((H, W), bool)
            for n in ("l_out", "l_front", "l_in", "l_back"):
                x0, y0, x1, y1 = FACE[n]
                keep |= mask((x0, y1 - 2.6, x1, y1 - 1.9)) | mask((x0, y1 - 1.0, x1, y1))
            keep |= mask(FACE["l_bot"]); alpha &= keep
    else:  # head : on laisse le visage libre
        fr = HEAD[gid]
        for n in ("h_r", "h_front", "h_l", "h_back"): add(part(n, 0, fr), True)
        if gid in ("hat", "beret"): add(FACE["h_top"])
        if gid in ("crown", "tiara"):
            x0, y0, x1, y1 = FACE["h_top"]
            alpha |= mask((x0, y0, x1, y1)) & ~mask((x0 + 1, y0 + 1, x1 - 1, y1 - 1))
        for f in faces: alpha[sel(f)] = True
        if gid in ("ribbon", "headband"): pass

    # ---- ombrage par face : occlusion aux bords + plis
    for f in faces:
        sl = sel(f); h_, w_ = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        yy, xx = np.mgrid[0:h_, 0:w_].astype(float)
        d = np.minimum.reduce([xx, w_ - 1 - xx, yy, h_ - 1 - yy]) / u
        ao = 1 - .30 * np.exp(-d * 2.2)
        fold = 1 + (.07 if sid in SOFT else .035) * np.sin(xx * PI2 / (2.6 * u) + 2.5 * vnoise(h_, w_, 3 * u, rng))
        grad = 1.06 - .16 * (yy / max(h_, 1))
        col[sl] *= (ao * fold * grad)[..., None]
        # couture pointillée
        seam = (np.abs(d - .85) < .09) & (((xx + yy) // (.55 * u)) % 2 == 0) & (d > .5)
        if gid not in ("crown",):
            col[sl][seam] = col[sl][seam] * .62 + np.array(acc) * .22

    # ---- ourlets / manchettes / détails par pièce
    if slot == "chest":
        bend, aend, turtle, neck, hasHem = CHEST[gid]
        if hasHem:
            for n in ("b_front", "b_back", "b_r", "b_l"):
                x0, y0, x1, y1 = part(n, 0, bend)
                m = mask((x0, y1 - 1.7, x1, y1)); col[m] = trim[m] * .9
            if aend > 0:
                for n in ("a_out", "a_front", "a_in", "a_back"):
                    x0, y0, x1, y1 = part(n, 0, aend)
                    m = mask((x0, y1 - 1.5, x1, y1)); col[m] = trim[m] * .9
        if turtle:
            m = mask(FACE["b_top"]); col[m] = trim[m] * .85
        # encolure (partie transparente = on voit la peau)
        r = ty - 20; dx = np.abs(tx - 24)
        front = (tx >= 20) & (tx < 28) & (ty >= 20) & (ty < 24)
        if neck == "v": alpha[front & (dx < (2.6 - r) * 0.95) & (r < 2.6)] = False
        elif neck == "scoop": alpha[front & (((tx - 24) / 2.7) ** 2 + (r / 3.2) ** 2 < 1)] = False
        elif neck == "deep": alpha[front & (dx < (5.0 - r) * 0.75) & (r < 5.0)] = False
        if gid in ("blouse", "cardigan"):
            for k in range(4): circle(24, 23.2 + k * 2.4, .42, (240, 240, 235)); circle(23.85, 23.05 + k * 2.4, .13, (255, 255, 255))
        if gid == "jacket":
            m = (np.abs(tx - 24) < .22) & (ty >= 22) & (ty < 32) & alpha
            col[m] = (175, 175, 185)
            m = m & (((ty * 2.2) % 1) < .5); col[m] = (110, 110, 120)
        if gid == "kimono":
            diag = (np.abs((tx - 24) - (ty - 20) * .55) < .5) & (tx >= 20) & (tx < 28) & (ty >= 22) & (ty < 32) & alpha
            col[diag] = trim[diag]
            for n in ("b_front", "b_back", "b_r", "b_l"):
                x0, y0, x1, y1 = part(n, 0, 1.0); m = mask((x0, y0 + (y1 - y0) * .62, x1, y0 + (y1 - y0) * .85)); col[m] = trim[m] * .8
        if gid == "hoodie":
            m = mask((21, 27, 27, 31)) & alpha; col[m] *= .82
            for xs in (22.8, 25.2): col[(np.abs(tx - xs) < .18) & (ty >= 21) & (ty < 25) & alpha] = (235, 235, 230)
        if gid == "swimsuit":
            m = mask((20, 29.8, 28, 32)) & alpha; col[m] = trim[m] * .8
        if gid == "tank" or gid == "crop":
            m = mask((20, 21.0 + (0 if gid == "tank" else 0), 28, 22)) & alpha; col[m] = trim[m] * .8 if gid == "crop" else col[m]
    elif slot == "legs":
        for n in ("b_front", "b_back", "b_r", "b_l"):
            x0, y0, x1, y1 = part(n, .62, 1.0); m = mask((x0, y0, x1, y0 + 1.5)); col[m] = trim[m] * .85
        circle(24, 28.7, .55, (215, 190, 80))
        lend = LEGS[gid]
        for n in ("l_out", "l_front", "l_in", "l_back"):
            x0, y0, x1, y1 = part(n, 0, lend)
            m = mask((x0, y1 - (1.9 if gid in ("skirt", "shorts") else 1.2), x1, y1)); col[m] = trim[m] * .88
        if gid == "skirt":
            pleat = (np.sin(tx * PI2 / 2.0) > .45) & alpha & (ty >= 20); col[pleat] *= .78
        if gid in ("pants", "leggings"):
            col[mask((4, 20, 4.35, 32)) & alpha] *= .72
        if gid == "leggings":
            sh = np.clip(np.sin((tx * 1.0) * PI2 / 4) * .5 + .5, 0, 1); col[alpha] *= (0.9 + .22 * sh)[alpha][:, None]
    elif slot == "feet":
        fr = FEET[gid]
        sole = (30, 28, 28) if gid != "sneakers" else (238, 238, 235)
        for n in ("l_out", "l_front", "l_in", "l_back"):
            x0, y0, x1, y1 = FACE[n]
            if gid == "sandals": continue
            m = mask((x0, y1 - 1.9, x1, y1)) & alpha; col[m] = sole
            col[mask((x0, y1 - 2.0, x1, y1 - 1.8)) & alpha] = (150, 150, 150) if gid != "sneakers" else (200, 60, 60)
        m = mask(FACE["l_bot"]) & alpha; col[m] = sole
        if gid in ("boots", "sneakers"):
            x0, y0, x1, y1 = FACE["l_front"]
            lace = (tx >= 5) & (tx < 7) & (ty >= y1 - 1.9 - (4.6 if gid == "boots" else 2.4)) & (ty < y1 - 2.2) & ((ty * 2.0) % 1 < .45) & alpha
            col[lace] = (235, 235, 230)
        if gid == "boots":
            for n in ("l_out", "l_front", "l_in", "l_back"):
                x0, y0, x1, y1 = part(n, 1 - fr, 1.0); m = mask((x0, y0, x1, y0 + 1.2)) & alpha; col[m] = trim[m] * .95
        if gid in ("ballerinas", "heels"):
            m = mask((5, 29.2, 7, 29.8)) & alpha; col[m] = trim[m]
        if gid == "sandals":
            col[alpha] = (np.array([150, 105, 60.]) * (.85 + .3 * rng.random((H, W))[..., None]))[alpha] if False else col[alpha]
    else:
        if gid == "ribbon":
            for n in ("h_r", "h_front", "h_l", "h_back"):
                x0, y0, x1, y1 = part(n, 0, HEAD[gid]); m = mask((x0, y0, x1, y1)); col[m] = trim[m] * .95
            cx, cy = 10.0, 9.1
            alpha |= ((((tx - (cx - 1.2)) / 1.2) ** 2 + ((ty - cy) / 1.0) ** 2) < 1) | ((((tx - (cx + 1.2)) / 1.2) ** 2 + ((ty - cy) / 1.0) ** 2) < 1)
            col[alpha & (tx > cx - 2.6) & (tx < cx + 2.6) & (ty > 8) & (ty < 10.2)] = np.array(prim) * 1.05
            circle(cx, cy, .55, tuple(int(v * .8) for v in prim))
        if gid == "headband":
            for n in ("h_r", "h_front", "h_l", "h_back"):
                x0, y0, x1, y1 = part(n, 0, HEAD[gid]); m = mask((x0, y0, x1, y1)); col[m] = col[m] * .9
        if gid in ("hat", "beret"):
            for n in ("h_r", "h_front", "h_l", "h_back"):
                x0, y0, x1, y1 = part(n, 0, 1.0); m = mask((x0, y0 + 2.6, x1, y0 + 3.6)) & alpha; col[m] = trim[m] * .9
        if gid in ("crown", "tiara"):
            for k, cx in enumerate((9.0, 12.0, 15.0)):
                circle(cx, 9.6, .5, [(220, 40, 60), (60, 120, 230), (60, 200, 110)][k])
            for cx in (1.5, 4.5, 6.5, 17.5, 20.5, 22.5, 25.5, 28.5, 30.5):
                circle(cx, 9.6, .42, (255, 240, 170))

    col = np.clip(col, 0, 255)
    img = np.dstack([col, alpha * 255]).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img, "RGBA").save(path, optimize=True)

# ------------------------------------------------------------------ icônes
POLY = {
 "tshirt": [[(.30,.14),(.40,.12),(.50,.22),(.60,.12),(.70,.14),(.92,.30),(.82,.46),(.70,.38),(.70,.88),(.30,.88),(.30,.38),(.18,.46),(.08,.30)]],
 "blouse": [[(.32,.12),(.42,.10),(.50,.20),(.58,.10),(.68,.12),(.84,.22),(.94,.78),(.82,.80),(.70,.40),(.70,.90),(.30,.90),(.30,.40),(.18,.80),(.06,.78),(.16,.22)]],
 "dress": [[(.37,.06),(.42,.06),(.50,.17),(.58,.06),(.63,.06),(.66,.30),(.62,.42),(.86,.92),(.14,.92),(.38,.42),(.34,.30)]],
 "sweater": [[(.30,.14),(.42,.10),(.50,.17),(.58,.10),(.70,.14),(.88,.24),(.96,.80),(.82,.82),(.70,.42),(.70,.90),(.30,.90),(.30,.42),(.18,.82),(.04,.80),(.12,.24)]],
 "jacket": [[(.30,.12),(.42,.08),(.50,.20),(.58,.08),(.70,.12),(.88,.22),(.96,.82),(.82,.84),(.70,.42),(.70,.90),(.30,.90),(.30,.42),(.18,.84),(.04,.82),(.12,.22)]],
 "swimsuit": [[(.36,.10),(.42,.10),(.50,.24),(.58,.10),(.64,.10),(.66,.45),(.70,.70),(.62,.82),(.50,.76),(.38,.82),(.30,.70),(.34,.45)]],
 "kimono": [[(.36,.08),(.50,.26),(.64,.08),(.74,.14),(.96,.30),(.96,.74),(.78,.74),(.72,.40),(.78,.94),(.22,.94),(.28,.40),(.22,.74),(.04,.74),(.04,.30),(.26,.14)]],
 "tank": [[(.34,.10),(.42,.10),(.50,.24),(.58,.10),(.66,.10),(.68,.30),(.70,.88),(.30,.88),(.32,.30)]],
 "hoodie": [[(.30,.16),(.40,.10),(.50,.20),(.60,.10),(.70,.16),(.88,.26),(.96,.80),(.82,.82),(.70,.44),(.70,.90),(.30,.90),(.30,.44),(.18,.82),(.04,.80),(.12,.26)]],
 "crop": [[(.30,.30),(.40,.26),(.50,.36),(.60,.26),(.70,.30),(.68,.64),(.32,.64)]],
 "skirt": [[(.28,.16),(.72,.16),(.90,.86),(.10,.86)]],
 "shorts": [[(.26,.20),(.74,.20),(.82,.74),(.54,.74),(.50,.46),(.46,.74),(.18,.74)]],
 "pants": [[(.28,.10),(.72,.10),(.80,.94),(.54,.94),(.50,.38),(.46,.94),(.20,.94)]],
 "leggings": [[(.32,.10),(.68,.10),(.64,.94),(.52,.94),(.50,.40),(.48,.94),(.36,.94)]],
 "cycling": [[(.28,.14),(.72,.14),(.74,.76),(.52,.76),(.50,.40),(.48,.76),(.26,.76)]],
 "boots": [[(.34,.08),(.62,.08),(.62,.56),(.90,.66),(.92,.90),(.30,.90),(.34,.70)]],
 "sneakers": [[(.12,.46),(.38,.44),(.52,.60),(.86,.64),(.92,.82),(.10,.84)]],
 "ballerinas": [[(.12,.58),(.40,.56),(.54,.64),(.86,.68),(.90,.78),(.60,.86),(.14,.80)]],
 "sandals": [[(.14,.62),(.84,.64),(.92,.76),(.22,.84)]],
 "ribbon": [[(.50,.50),(.12,.28),(.12,.72)], [(.50,.50),(.88,.28),(.88,.72)], [(.45,.55),(.34,.92),(.50,.78)], [(.55,.55),(.66,.92),(.50,.78)]],
 "hat": [[(.30,.66),(.34,.22),(.66,.22),(.70,.66)]],
 "beret": [[(.46,.18),(.54,.18),(.54,.30),(.46,.30)]],
 "tiara": [[(.12,.80),(.12,.52),(.30,.64),(.50,.30),(.70,.64),(.88,.52),(.88,.80)]],
 "gown": [[(.34,.06),(.40,.06),(.50,.16),(.60,.06),(.66,.06),(.64,.30),(.60,.42),(.92,.95),(.08,.95),(.40,.42),(.36,.30)]],
 "cardigan": [[(.30,.12),(.42,.08),(.50,.20),(.58,.08),(.70,.12),(.88,.22),(.96,.82),(.82,.84),(.70,.42),(.70,.90),(.30,.90),(.30,.42),(.18,.84),(.04,.82),(.12,.22)]],
 "sundress": [[(.38,.08),(.42,.08),(.44,.26),(.56,.26),(.58,.08),(.62,.08),(.64,.34),(.60,.44),(.86,.92),(.14,.92),(.40,.44),(.36,.34)]],
 "heels": [[(.14,.52),(.36,.50),(.52,.62),(.88,.68),(.90,.78),(.50,.78),(.44,.94),(.36,.94),(.34,.80),(.14,.76)]],
 "headband": [],
 "crown": [[(.10,.82),(.10,.28),(.30,.52),(.50,.16),(.70,.52),(.90,.28),(.90,.82)]],
}

def icon_tex(path, sid, gid, slot, prim, sec, gi):
    N = 256
    rng = np.random.default_rng(zlib.crc32(f"i_{sid}_{gid}".encode()))
    big = Image.new("L", (N * 4, N * 4), 0); dr = ImageDraw.Draw(big); B = N * 4
    for poly in POLY[gid]: dr.polygon([(x * B, y * B) for x, y in poly], fill=255)
    if gid == "hat": dr.ellipse([.06 * B, .56 * B, .94 * B, .78 * B], fill=255); dr.ellipse([.30 * B, .14 * B, .70 * B, .34 * B], fill=255)
    if gid == "beret": dr.ellipse([.10 * B, .34 * B, .90 * B, .74 * B], fill=255)
    if gid == "headband": dr.arc([.10 * B, .20 * B, .90 * B, 1.0 * B], 195, 345, fill=255, width=int(.09 * B))
    if gid == "ribbon": dr.ellipse([.40 * B, .40 * B, .60 * B, .62 * B], fill=255)
    if gid == "sandals":
        for x in (.38, .56): dr.line([(x * B, .66 * B), (x * B, .48 * B)], fill=255, width=int(.05 * B))
    m = np.asarray(big.resize((N, N), Image.LANCZOS), float) / 255
    Y, X = np.mgrid[0:N, 0:N].astype(float); u = 12.0
    base = np.array(shade(prim, .88 + .05 * (gi % 5)), float); acc = np.array(sec, float)
    if gid in ("crown", "tiara"): base = np.array([226, 184, 60.]); fab = f_satin
    else: fab = FABRICS[sid]
    col = fab(X, Y, base, acc, rng, u, N, N)
    col = overlay(gi, col, X, Y, acc, u)
    trim = f_plain(X, Y, acc, acc, rng, u, N, N)
    # relief
    blur = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(9)), float) / 255
    gy, gx = np.gradient(blur)
    light = np.clip(-(gx * .6 + gy) * 14, -.35, .35)
    folds = 1 + .07 * np.sin(X * PI2 / 38 + 4 * vnoise(N, N, 30, rng))
    col = col * (.62 + .55 * np.clip(blur * 1.5, 0, 1) + light)[..., None] * folds[..., None]
    mi = Image.fromarray((m > .5).astype(np.uint8) * 255)
    er = np.asarray(mi.filter(ImageFilter.MinFilter(9)), float) / 255
    rim = (m > .5) & (er < .5); col[rim] *= .52

    def rect(x0, y0, x1, y1): 
        r = np.zeros((N, N), bool); r[int(y0 * N):int(y1 * N), int(x0 * N):int(x1 * N)] = True; return r & (m > .5)
    if slot == "chest" and gid not in ("crop",):
        r = rect(0, .82, 1, .92) if gid != "dress" else rect(0, .84, 1, .93)
        if gid in ("swimsuit",): r = rect(0, 0, 0, 0)
        col[r] = trim[r] * .9
    if slot == "legs":
        r = rect(0, .10 if gid != "skirt" else .16, 1, .20 if gid != "skirt" else .24); col[r] = trim[r] * .9
        r = rect(0, .80, 1, .88) if gid == "skirt" else rect(0, .70, 1, .78) if gid in ("shorts", "cycling") else rect(0, .88, 1, .94)
        col[r] = trim[r] * .9
    if slot == "feet":
        r = rect(0, .84, 1, .93) if gid in ("boots",) else rect(0, .78, 1, .86)
        col[r] = (238, 238, 235) if gid == "sneakers" else (35, 30, 30)
    if gid == "hat": r = rect(.30, .50, .70, .60); col[r] = trim[r] * .9
    if gid == "boots": r = rect(.30, .08, .66, .16); col[r] = trim[r]
    im = Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB"); d = ImageDraw.Draw(im)
    def dot(cx, cy, r, c): d.ellipse([(cx - r) * N, (cy - r) * N, (cx + r) * N, (cy + r) * N], fill=c)
    if gid in ("blouse", "cardigan"):
        for k in range(4): dot(.5, .28 + k * .15, .022, (240, 240, 235)); dot(.495, .272 + k * .15, .007, (255, 255, 255))
    if gid == "jacket": d.rectangle([.485 * N, .22 * N, .515 * N, .90 * N], fill=(170, 170, 180)); dot(.5, .26, .02, (220, 220, 225))
    if gid == "kimono": d.rectangle([.22 * N, .58 * N, .78 * N, .70 * N], fill=tuple(int(v * .8) for v in sec))
    if gid == "hoodie": d.rounded_rectangle([.36 * N, .66 * N, .64 * N, .82 * N], 8, outline=tuple(int(v * .6) for v in prim), width=4)
    if gid == "ribbon": dot(.5, .5, .045, tuple(int(v * .75) for v in prim))
    if gid in ("crown", "tiara"):
        for k, c in enumerate([(220, 40, 60), (60, 120, 230), (60, 200, 110)]): dot(.3 + k * .2, .70, .035, c)
    if gid == "sandals":
        for x in (.38, .56): d.line([(x * N, .66 * N), (x * N, .48 * N)], fill=tuple(int(v * .9) for v in sec), width=8)
    arr = np.asarray(im, float)
    # redimensionnement 256 -> 64 avec alpha pré-multiplié
    a64 = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((64, 64), Image.LANCZOS), float) / 255
    pm = Image.fromarray(np.clip(arr * m[..., None], 0, 255).astype(np.uint8)).resize((64, 64), Image.LANCZOS)
    rgb = np.asarray(pm, float) / np.maximum(a64[..., None], 1e-3)
    out = np.dstack([np.clip(rgb, 0, 255), (a64 > .08) * np.clip(a64 * 255 * 1.2, 0, 255)]).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path, optimize=True)


# ------------------------------------------------------------------ COIFFURES
HLIM = {"long": 8, "braid": 8, "bob": 6, "short": 5, "ponytail": 6, "twintails": 5, "bun": 5}
def _hair_mask(style, f, lx, ly):
    lim = HLIM[style]; locks = style in ("long", "bob", "braid", "twintails")
    if f == "top": return True
    if f == "front":
        if ly < 2: return True
        if ly == 2: return (lx == 0 or lx == 7) if style == "short" else (lx <= 1 or lx >= 6)
        return locks and lx in (0, 7) and ly <= 5
    if f == "right": return ly < 3 or (lx <= 3 and ly < lim) or (locks and lx == 7 and ly <= 5)
    if f == "left": return ly < 3 or (lx >= 4 and ly < lim) or (locks and lx == 0 and ly <= 5)
    if f == "back": return ly < lim
    return False

def hair_tex(path, style, color, seed):
    S_ = 4; W, H = 64 * S_, 32 * S_
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:H, 0:W].astype(float)
    strand = vnoise(1, W, .55 * S_, rng)[0][None, :] * np.ones((H, 1))
    fine = rng.random((H, W)); n = fbm(H, W, rng, 6 * S_)
    sheen = .5 + .5 * np.sin(X * PI2 / (26 * S_) + 2 * n)
    v = .72 + .42 * strand + .08 * (fine - .5) + .16 * sheen ** 3
    col = np.array(color, float)[None, None, :] * v[..., None]
    alpha = np.zeros((H, W), bool)
    faces = {"top": (8, 0), "right": (0, 8), "front": (8, 8), "left": (16, 8), "back": (24, 8)}
    for f, (x0, y0) in faces.items():
        for ly in range(8):
            for lx in range(8):
                if _hair_mask(style, f, lx, ly):
                    alpha[(y0 + ly) * S_:(y0 + ly + 1) * S_, (x0 + lx) * S_:(x0 + lx + 1) * S_] = True
        # ombre de racine en haut des faces latérales
        if f != "top":
            sl = (slice(y0 * S_, (y0 + 8) * S_), slice(x0 * S_, (x0 + 8) * S_))
            yy = (Y[sl] - y0 * S_) / (8 * S_)
            col[sl] *= (1.0 - .18 * (1 - yy))[..., None]
    col = np.clip(col, 0, 255)
    img = np.dstack([col, alpha * 255]).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(img, "RGBA").save(path, optimize=True)

def hair_icon(path, style, color, seed):
    N = 256; B = N * 4
    big = Image.new("L", (B, B), 0); d = ImageDraw.Draw(big)
    def el(x0, y0, x1, y1): d.ellipse([x0 * B, y0 * B, x1 * B, y1 * B], fill=255)
    def rc(x0, y0, x1, y1): d.rounded_rectangle([x0 * B, y0 * B, x1 * B, y1 * B], int(.06 * B), fill=255)
    el(.18, .08, .82, .62)
    if style in ("long", "braid"): rc(.18, .30, .36, .94); rc(.64, .30, .82, .94)
    if style == "bob": rc(.18, .30, .36, .72); rc(.64, .30, .82, .72)
    if style == "short": rc(.18, .30, .30, .52); rc(.70, .30, .82, .52)
    if style == "ponytail": rc(.18, .30, .30, .52); el(.70, .34, .94, .92)
    if style == "twintails": el(.02, .40, .24, .94); el(.76, .40, .98, .94); rc(.18, .30, .28, .5); rc(.72, .30, .82, .5)
    if style == "bun": el(.36, .00, .64, .24); rc(.18, .30, .30, .52); rc(.70, .30, .82, .52)
    if style == "braid":
        for k in range(4): el(.64, .62 + k * .09, .82, .72 + k * .09)
    face = Image.new("L", (B, B), 0); fd = ImageDraw.Draw(face)
    fd.ellipse([.30 * B, .34 * B, .70 * B, .82 * B], fill=255)
    m = np.asarray(big.resize((N, N), Image.LANCZOS), float) / 255
    fm = np.asarray(face.resize((N, N), Image.LANCZOS), float) / 255
    m = np.clip(m - fm, 0, 1)
    rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:N, 0:N].astype(float)
    strand = vnoise(1, N, 4, rng)[0][None, :] * np.ones((N, 1))
    blur = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(7)), float) / 255
    gy, gx = np.gradient(blur)
    v = .7 + .4 * strand + np.clip(-(gx * .6 + gy) * 10, -.25, .25) + .45 * np.clip(blur, 0, 1) * .5
    col = np.array(color, float)[None, None, :] * v[..., None]
    er = np.asarray(Image.fromarray((m > .5).astype(np.uint8) * 255).filter(ImageFilter.MinFilter(9)), float) / 255
    col[(m > .5) & (er < .5)] *= .55
    a64 = np.asarray(Image.fromarray((m * 255).astype(np.uint8)).resize((64, 64), Image.LANCZOS), float) / 255
    pm = Image.fromarray(np.clip(col * m[..., None], 0, 255).astype(np.uint8)).resize((64, 64), Image.LANCZOS)
    rgb = np.asarray(pm, float) / np.maximum(a64[..., None], 1e-3)
    out = np.dstack([np.clip(rgb, 0, 255), (a64 > .08) * np.clip(a64 * 255 * 1.2, 0, 255)]).astype(np.uint8)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(out, "RGBA").save(path, optimize=True)
