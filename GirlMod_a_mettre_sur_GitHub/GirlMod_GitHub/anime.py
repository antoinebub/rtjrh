"""Moteur de vêtements style animé : aplats ombrés (cel-shading), contours, volants, nœuds, motifs.
Dessine la texture portée (256x128, 4 px par texel) et l'icône (poupée vue de face)."""
import math, zlib
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

S = 4; W, H = 64 * S, 32 * S
SS = 16                      # pixels par texel pour le calque de détails (anti-aliasing)

def mixc(a, b, t): return tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
def lite(c, t=.3): return mixc(c, (255, 255, 255), t)
def shadow_of(c): return (c[0] * .74, c[1] * .70, c[2] * .86)
def line_of(c): return (c[0] * .30 + 14, c[1] * .24 + 8, c[2] * .38 + 20)
def Ci(c, a=255): return (int(max(0, min(255, c[0]))), int(max(0, min(255, c[1]))), int(max(0, min(255, c[2]))), a)

# style : (haut, bas, liseré, motif, couleur 2)
PAL = {
 "casual":  ((100,155,220),(70,115,185),(245,245,250),"stitch",(255,255,255)),
 "gothic":  ((52,40,70),(24,20,36),(190,40,80),"lace",(232,210,238)),
 "kawaii":  ((255,170,212),(255,214,234),(255,255,255),"hearts",(255,120,170)),
 "sport":   ((236,92,72),(206,58,50),(255,255,255),"stripes",(255,255,255)),
 "elegant": ((134,74,176),(90,45,130),(238,208,112),"filigree",(238,208,112)),
 "royal":   ((246,206,84),(222,172,52),(152,30,52),"diamonds",(152,30,52)),
 "punk":    ((62,62,70),(36,36,42),(130,232,72),"tartan",(130,232,72)),
 "cottage": ((126,186,102),(104,164,84),(250,242,215),"gingham",(250,242,215)),
 "mage":    ((58,78,192),(112,60,172),(246,216,112),"stars",(246,216,112)),
 "pirate":  ((136,92,58),(100,66,42),(236,206,142),"stripes",(236,206,142)),
 "sakura":  ((255,212,228),(255,236,244),(216,100,142),"petals",(240,150,185)),
 "aquatic": ((72,202,218),(40,122,192),(240,252,255),"waves",(240,252,255)),
 "fairy":   ((186,226,255),(255,226,246),(255,238,150),"sparkles",(255,238,150)),
 "volcanic":((46,26,32),(232,96,32),(255,192,72),"flames",(255,192,72)),
 "glamour": ((208,26,62),(142,10,42),(246,216,142),"sequins",(246,216,142)),
 "rock":    ((32,32,38),(18,18,24),(202,207,217),"studs",(202,207,217)),
 "summer":  ((255,206,84),(255,172,62),(255,112,132),"flowers",(255,112,132)),
}

FACE = {
 "b_front": (20,20,28,32), "b_back": (32,20,40,32), "b_r": (16,20,20,32), "b_l": (28,20,32,32), "b_top": (20,16,28,20),
 "a_out": (40,20,44,32), "a_front": (44,20,48,32), "a_in": (48,20,52,32), "a_back": (52,20,56,32), "a_top": (44,16,48,20), "a_bot": (48,16,52,20),
 "l_out": (0,20,4,32), "l_front": (4,20,8,32), "l_in": (8,20,12,32), "l_back": (12,20,16,32), "l_bot": (8,16,12,20),
 "h_top": (8,0,16,8), "h_r": (0,8,8,16), "h_front": (8,8,16,16), "h_l": (16,8,24,16), "h_back": (24,8,32,16),
}
def part(name, f0=0.0, f1=1.0):
    x0, y0, x1, y1 = FACE[name]; h = y1 - y0
    return (x0, y0 + h * f0, x1, y0 + h * f1)
BODY = ("b_front", "b_back", "b_r", "b_l"); ARMS = ("a_out", "a_front", "a_in", "a_back"); LEGS = ("l_out", "l_front", "l_in", "l_back")
HEADS = ("h_r", "h_front", "h_l", "h_back")

# ------------------------------------------------------------------ calque de dessin (coordonnées en texels)
class Ctx:
    def __init__(self, pal):
        self.top, self.bot, self.trim, self.motif, self.acc2 = pal
        self.main = mixc(self.top, self.bot, .5); self.shadow = shadow_of(self.main); self.light = lite(self.main, .35)
        self.ink = line_of(self.main); self.trim_line = line_of(self.trim)
        self.im = Image.new("RGBA", (64 * SS, 32 * SS), (0, 0, 0, 0)); self.d = ImageDraw.Draw(self.im)
        self.cuts = []
    def P(self, pts): return [(x * SS, y * SS) for x, y in pts]
    def poly(self, pts, fill, outline=None, w=.13):
        self.d.polygon(self.P(pts), fill=Ci(fill))
        if outline: self.d.line(self.P(list(pts) + [pts[0]]), fill=Ci(outline), width=max(1, int(w * SS)), joint="curve")
    def ell(self, x0, y0, x1, y1, fill, outline=None, w=.13):
        self.d.ellipse([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=Ci(fill), outline=Ci(outline) if outline else None, width=max(1, int(w * SS)))
    def circ(self, cx, cy, r, fill, outline=None): self.ell(cx - r, cy - r, cx + r, cy + r, fill, outline)
    def rect(self, x0, y0, x1, y1, fill, outline=None, w=.1):
        self.d.rectangle([x0 * SS, y0 * SS, x1 * SS, y1 * SS], fill=Ci(fill), outline=Ci(outline) if outline else None, width=max(1, int(w * SS)))
    def line(self, pts, fill, w=.2): self.d.line(self.P(pts), fill=Ci(fill), width=max(1, int(w * SS)), joint="curve")
    def star(self, cx, cy, r, fill, outline=None):
        pts = []
        for i in range(10):
            rr = r if i % 2 == 0 else r * .45; a = -math.pi / 2 + i * math.pi / 5
            pts.append((cx + rr * math.cos(a), cy + rr * math.sin(a)))
        self.poly(pts, fill, outline, .08)
    def heart(self, cx, cy, r, fill):
        self.circ(cx - r * .5, cy - r * .3, r * .55, fill); self.circ(cx + r * .5, cy - r * .3, r * .55, fill)
        self.poly([(cx - r * 1.02, cy - r * .1), (cx + r * 1.02, cy - r * .1), (cx, cy + r * 1.05)], fill)
    def sparkle(self, cx, cy, r, fill):
        self.poly([(cx, cy - r), (cx + r * .22, cy - r * .22), (cx + r, cy), (cx + r * .22, cy + r * .22), (cx, cy + r),
                   (cx - r * .22, cy + r * .22), (cx - r, cy), (cx - r * .22, cy - r * .22)], fill)
    def bow(self, cx, cy, s, fill, outline=None, gem=None):
        o = outline or line_of(fill); sh_ = shadow_of(fill)
        self.poly([(cx, cy), (cx - s, cy - .58 * s), (cx - .95 * s, cy + .58 * s)], fill, o)
        self.poly([(cx, cy), (cx + s, cy - .58 * s), (cx + .95 * s, cy + .58 * s)], fill, o)
        self.poly([(cx, cy), (cx - s * .8, cy - .1 * s), (cx - .78 * s, cy + .3 * s)], sh_)
        self.poly([(cx, cy), (cx + s * .8, cy - .1 * s), (cx + .78 * s, cy + .3 * s)], sh_)
        self.poly([(cx - .1 * s, cy + .2 * s), (cx - .55 * s, cy + 1.15 * s), (cx - .12 * s, cy + .95 * s)], fill, o)
        self.poly([(cx + .1 * s, cy + .2 * s), (cx + .55 * s, cy + 1.15 * s), (cx + .12 * s, cy + .95 * s)], fill, o)
        self.ell(cx - .24 * s, cy - .3 * s, cx + .24 * s, cy + .3 * s, lite(fill, .2), o)
        if gem: self.circ(cx, cy, .17 * s, gem, line_of(gem))
    def frill(self, x0, x1, yb, h, fill, line=None, period=1.0):
        line = line or line_of(fill)
        self.rect(x0, yb - h, x1, yb - period / 2, fill)
        x = x0
        while x < x1 - .01:
            xe = min(x + period, x1)
            self.d.pieslice([x * SS, (yb - period) * SS, (x + period) * SS, yb * SS], 0, 180, fill=Ci(fill), outline=Ci(line), width=max(1, int(.1 * SS)))
            x += period
        self.line([(x0, yb - h), (x1, yb - h)], line, .1)
    def pleats(self, x0, x1, y0, y1, step=1.0, col=None, w=.16):
        col = col or self.shadow; x = x0 + step / 2
        while x < x1: self.rect(x, y0, x + w, y1, col); x += step
    def cut_poly(self, pts): self.cuts.append(("poly", pts))
    def cut_ell(self, x0, y0, x1, y1): self.cuts.append(("ell", (x0, y0, x1, y1)))
    def cut_rect(self, x0, y0, x1, y1): self.cuts.append(("rect", (x0, y0, x1, y1)))

def motif_draw(c, rects, kind, rng):
    """Motif de style, répété sur les zones couvertes."""
    for (x0, y0, x1, y1) in rects:
        w, h = x1 - x0, y1 - y0
        if w < 1 or h < 1: continue
        n = max(1, int(w * h / 6))
        for i in range(n):
            cx = x0 + rng.random() * w; cy = y0 + rng.random() * h
            if kind == "hearts": c.heart(cx, cy, .38, c.acc2)
            elif kind == "stars": c.star(cx, cy, .42, c.trim)
            elif kind == "sparkles": c.sparkle(cx, cy, .5, c.trim)
            elif kind == "petals":
                a = rng.random() * 3.14; c.poly([(cx, cy), (cx + .5 * math.cos(a - .5), cy + .5 * math.sin(a - .5)), (cx + .65 * math.cos(a), cy + .65 * math.sin(a)), (cx + .5 * math.cos(a + .5), cy + .5 * math.sin(a + .5))], c.acc2)
            elif kind == "flowers":
                for k in range(5):
                    a = k * 1.2566; c.circ(cx + .3 * math.cos(a), cy + .3 * math.sin(a), .2, (255, 250, 245))
                c.circ(cx, cy, .17, c.acc2)
            elif kind == "sequins": c.circ(cx, cy, .22, lite(c.trim, .2)) if rng.random() > .5 else c.sparkle(cx, cy, .35, c.trim)
            elif kind == "flames": c.poly([(cx - .3, cy + .4), (cx, cy - .6), (cx + .3, cy + .4)], c.trim)
            elif kind == "lace": c.circ(cx, cy, .22, c.acc2); c.circ(cx, cy, .1, c.main)
            elif kind == "waves": c.line([(cx - .6, cy), (cx - .3, cy - .25), (cx, cy), (cx + .3, cy + .25), (cx + .6, cy)], c.acc2, .12)
            elif kind == "diamonds": c.poly([(cx, cy - .45), (cx + .3, cy), (cx, cy + .45), (cx - .3, cy)], c.acc2)
            elif kind == "filigree": c.circ(cx, cy, .13, c.trim); c.line([(cx - .5, cy + .3), (cx, cy + .55), (cx + .5, cy + .3)], c.trim, .08)
            elif kind == "studs": c.circ(cx, cy, .22, c.trim, line_of(c.trim))
        if kind == "stripes":
            yy = y0 + .6
            while yy < y1: c.rect(x0, yy, x1, yy + .35, c.trim); yy += 2.2
        if kind == "tartan":
            xx = x0 + .5
            while xx < x1: c.rect(xx, y0, xx + .22, y1, mixc(c.acc2, c.main, .35)); xx += 2.0
            yy = y0 + .5
            while yy < y1: c.rect(x0, yy, x1, yy + .22, mixc(c.acc2, c.main, .35)); yy += 2.0
        if kind == "gingham":
            xx = x0
            while xx < x1:
                yy = y0
                while yy < y1:
                    if (int(xx - x0) // 1 + int(yy - y0) // 1) % 2 == 0: c.rect(xx, yy, xx + 1, yy + 1, mixc(c.main, c.trim, .55))
                    yy += 1
                xx += 1
        if kind == "stitch":
            yy = y0 + 1.1
            while yy < y1: c.line([(x0, yy), (x1, yy)], mixc(c.trim, c.main, .35), .06); yy += 3.0

# ------------------------------------------------------------------ zones couvertes
def R_chest(bend=1.0, aend=1.0, top=True):
    r = [part(n, 0, bend) for n in BODY]
    if aend > 0:
        r += [part(n, 0, aend) for n in ARMS]; r.append(FACE["a_top"])
        if aend >= 1.0: r.append(FACE["a_bot"])
    if top: r.append(FACE["b_top"])
    return r
def R_legs(L, waist=None):
    r = [part(n, 0 if waist is None else waist, 1.0) for n in BODY]
    r += [part(n, 0, L) for n in LEGS]
    return r
def R_feet(frac): return [part(n, 1 - frac, 1.0) for n in LEGS] + [FACE["l_bot"]]
def R_head(frac, top=False): return [part(n, 0, frac) for n in HEADS] + ([FACE["h_top"]] if top else [])

WHITE = (250, 248, 252)
def yend(L): return 20 + 12 * L

# ------------------------------------------------------------------ décors par vêtement (c = Ctx, L = longueur des jambes)
def d_blouse(c, L):
    wc = lite(c.main, .92)
    c.poly([(21.2, 20), (24, 20), (24, 23.2)], wc, c.ink); c.poly([(24, 20), (26.8, 20), (24, 23.2)], wc, c.ink)
    c.bow(24, 23.5, 1.25, c.trim)
    for y in (25.8, 27.8, 29.8): c.circ(24, y, .26, (250, 248, 240), c.ink)
    c.rect(40, 29.6, 56, 32, c.trim); c.frill(40, 56, 32, 1.0, wc)
    c.rect(40, 20, 56, 21.2, lite(c.main, .95)); c.cut_ell(22.6, 19.5, 25.4, 20.9)
def d_sweater(c, L):
    for y in np.arange(21, 30, 1.4):
        for x in range(16, 40, 2): c.line([(x, y), (x + 1, y + .5), (x + 2, y)], shadow_of(c.main), .1)
        for x in range(40, 56, 2): c.line([(x, y), (x + 1, y + .5), (x + 2, y)], shadow_of(c.main), .1)
    for (x0, x1, y0) in ((16, 40, 30.4), (40, 56, 30.4)):
        c.rect(x0, y0, x1, 32, lite(c.main, .15)); c.pleats(x0, x1, y0, 32, .5, c.shadow, .1)
    c.rect(16, 20, 40, 21.6, lite(c.main, .22)); c.rect(20, 16, 28, 20, lite(c.main, .22))
def d_hoodie(c, L):
    c.rect(16, 20, 40, 22, c.shadow)
    for x in (22.7, 25.3): c.line([(x, 21.5), (x, 25.5)], WHITE, .14); c.circ(x, 25.7, .22, WHITE, c.ink)
    c.poly([(21, 27.5), (27, 27.5), (27.8, 31), (20.2, 31)], shadow_of(c.main), c.ink)
    for (x0, x1) in ((16, 40), (40, 56)): c.rect(x0, 30.6, x1, 32, lite(c.main, .12)); c.pleats(x0, x1, 30.6, 32, .5, c.shadow, .1)
def d_jacket(c, L):
    c.rect(23.82, 20.6, 24.18, 32, (190, 190, 200))
    for y in np.arange(21, 32, .6): c.rect(23.7, y, 24.3, y + .25, (120, 120, 130))
    c.poly([(21, 20), (24, 20), (23.5, 22)], lite(c.main, .3), c.ink); c.poly([(24, 20), (27, 20), (24.5, 22)], lite(c.main, .3), c.ink)
    c.line([(21, 28.5), (23, 28.5)], c.ink, .15); c.line([(25, 28.5), (27, 28.5)], c.ink, .15)
    c.rect(16, 31, 40, 32, c.trim); c.rect(40, 31, 56, 32, c.trim); c.rect(40, 23, 56, 23.7, c.trim); c.star(21.7, 24.3, .6, c.trim)
def d_cardigan(c, L):
    c.line([(23.7, 20), (23.7, 32)], c.trim, .12); c.line([(24.3, 20), (24.3, 32)], c.trim, .12)
    for y in (23, 26, 29): c.circ(24, y, .3, lite(c.main, .6), c.ink)
    c.rect(16, 31, 40, 32, c.trim); c.rect(40, 31, 56, 32, c.trim); c.cut_poly([(22, 19.8), (26, 19.8), (24, 22.6)])
def d_bolero(c, L):
    c.rect(16, 25.8, 40, 26.6, c.trim); c.rect(40, 28.8, 56, 29.6, c.trim); c.rect(16, 20, 40, 20.9, lite(c.main, .3))
    c.bow(24, 21.8, 1.0, c.trim)
def d_cape(c, L):
    c.rect(16, 20, 40, 21.2, c.trim); c.circ(24, 22.3, .75, c.trim, c.trim_line); c.circ(24, 22.3, .38, (230, 60, 100), c.ink)
    c.frill(16, 40, 26, .9, lite(c.trim, .2)); c.rect(40, 24.5, 56, 25.3, c.trim)

def d_pleated(c, L):
    y = yend(L)
    c.rect(16, 27.4, 40, 29.0, c.trim); c.pleats(16, 40, 29.0, 32, 1.0); c.pleats(0, 16, 20, y, 1.0)
    c.rect(0, y - 1.1, 16, y - .85, c.trim); c.rect(0, y - .5, 16, y - .25, c.trim); c.star(24, 28.2, .5, WHITE)
def d_frill_skirt(c, L):
    y = yend(L)
    c.rect(16, 27.4, 40, 28.6, c.trim); c.bow(36, 28.2, 1.1, c.trim)
    c.frill(0, 16, y, 1.2, lite(c.main, .55)); c.frill(0, 16, 20 + (y - 20) * .5, .9, lite(c.main, .3)); c.frill(16, 40, 31.8, .8, lite(c.main, .3))
def d_tulle(c, L):
    y = yend(L)
    c.rect(16, 27.4, 40, 28.8, c.trim); c.bow(36, 28.2, 1.2, c.trim)
    for k in range(3): c.frill(0, 16, 20 + (y - 20) * (.4 + .3 * k), .9, lite(c.main, .4 + .15 * k))
    for i in range(10): c.sparkle(.8 + (i * 1.6) % 15, 21 + (i * 2.3) % (y - 21), .35, WHITE)
def d_shorts(c, L):
    y = yend(L)
    c.rect(16, 27.4, 40, 28.6, c.shadow); c.circ(24, 28, .45, c.trim, c.trim_line)
    c.line([(4.4, 20.4), (5.6, 22.6)], c.ink, .12); c.line([(7.6, 20.4), (6.4, 22.6)], c.ink, .12); c.rect(0, y - 1, 16, y, c.trim)
def d_pants(c, L):
    c.rect(5.9, 20, 6.1, 32, c.shadow); c.rect(16, 27.4, 40, 28.4, c.trim); c.circ(24, 27.9, .4, lite(c.trim, .3), c.trim_line); c.rect(0, 31, 16, 32, lite(c.main, .2))
def d_leggings(c, L):
    c.rect(1.6, 20, 2.4, 32, c.trim); c.rect(9.6, 20, 10.4, 32, c.trim); c.rect(16, 27.4, 40, 29, c.shadow)
    c.rect(4.8, 20, 5.2, 32, lite(c.main, .4)); c.rect(6.8, 20, 7.2, 32, lite(c.main, .4))

def d_seifuku(c, L):
    y = yend(L)
    c.rect(16, 20, 40, 27.4, WHITE)
    c.poly([(20.3, 20), (27.7, 20), (24, 26.2)], c.main, c.ink); c.line([(20.8, 20.7), (24, 25.2)], WHITE, .13); c.line([(27.2, 20.7), (24, 25.2)], WHITE, .13)
    c.rect(32, 20, 40, 24.2, c.main); c.line([(32, 22.7), (40, 22.7)], WHITE, .14); c.line([(32, 23.5), (40, 23.5)], WHITE, .14)
    c.rect(16, 20, 20, 21.5, c.main); c.rect(28, 20, 32, 21.5, c.main)
    c.bow(24, 25.4, 1.2, c.trim)
    c.rect(16, 27.4, 40, 27.8, c.shadow); c.pleats(16, 40, 27.8, 32, 1.0); c.pleats(0, 16, 20, y, 1.0)
    c.rect(0, y - 1.1, 16, y - .85, WHITE); c.rect(0, y - .5, 16, y - .25, WHITE); c.cut_ell(22.5, 19.5, 25.5, 20.7)
def d_maid(c, L):
    y = yend(L)
    c.poly([(21.3, 20.5), (26.7, 20.5), (27.4, 27.6), (20.6, 27.6)], WHITE, c.ink)
    c.rect(20.5, 20, 22, 21, WHITE); c.rect(26, 20, 27.5, 21, WHITE)
    c.rect(20, 27.4, 28, 32, WHITE, c.ink); c.rect(4, 20, 8, y, WHITE, c.ink); c.frill(4, 8, y, 1.0, WHITE, c.ink)
    c.frill(0, 16, y, 1.1, WHITE, c.ink); c.bow(36, 28, 1.5, WHITE, c.ink); c.frill(16, 40, 21.2, .8, WHITE, c.ink)
def d_magical(c, L):
    y = yend(L)
    c.bow(24, 22.8, 2.0, c.trim, None, gem=(120, 200, 255)); c.rect(16, 27, 40, 28.4, c.trim); c.star(24, 27.7, .6, WHITE)
    c.frill(0, 16, y, 1.2, lite(c.main, .45)); c.frill(0, 16, 20 + (y - 20) * .5, .9, lite(c.main, .25)); c.frill(16, 40, 21.2, .8, WHITE)
    for x in (1.5, 4.5, 7.5, 10.5, 13.5): c.star(x, y - 1.9, .3, c.trim)
def d_lolita(c, L):
    y = yend(L)
    for k in range(5):
        c.line([(22.6, 22.2 + k * 1.1), (25.4, 23.3 + k * 1.1)], c.trim, .12); c.line([(25.4, 22.2 + k * 1.1), (22.6, 23.3 + k * 1.1)], c.trim, .12)
    c.bow(24, 28.3, 1.4, WHITE, c.ink); c.frill(16, 40, 21.4, .9, WHITE, c.ink)
    for f in (.25, .55, 1.0): c.frill(0, 16, 20 + (y - 20) * f, 1.0, WHITE if f > .9 else lite(c.main, .5))
    c.rect(0, y - 2.2, 16, y - 1.9, c.trim)
def d_idol(c, L):
    y = yend(L)
    c.star(24, 23.6, 1.1, c.trim, c.trim_line); c.rect(16, 27.2, 40, 28.4, c.trim); c.star(24, 27.8, .55, WHITE)
    for x in (1.0, 9.0): c.poly([(x, 20.5), (x + 2, 20.5), (x + 1.4, 26), (x + .8, 24.5), (x + .2, 26)], c.trim, c.trim_line)
    c.frill(0, 16, y, 1.1, lite(c.trim, .4))
    for i in range(9): c.sparkle(16.8 + (i * 2.7) % 22, 21 + (i * 1.9) % 6, .3, WHITE)
def d_gown(c, L):
    y = yend(L)
    for k in range(6):
        c.line([(35.2, 21 + k * 1.5), (36.8, 22.2 + k * 1.5)], c.trim, .1); c.line([(36.8, 21 + k * 1.5), (35.2, 22.2 + k * 1.5)], c.trim, .1)
    c.rect(16, 27.4, 40, 28.2, c.trim)
    for x in np.arange(21.5, 27.1, 1.5): c.circ(x, 27.8, .25, lite(c.trim, .5))
    for x in (2, 6, 10, 14): c.line([(x, 20), (x, y)], c.trim, .08)
    c.frill(0, 16, y, 1.5, lite(c.main, .5), None, 1.2); c.frill(0, 16, 20 + (y - 20) * .6, 1.0, lite(c.main, .3), None, 1.2)
    c.cut_ell(21.5, 19.5, 26.5, 22.4)
def d_sundress(c, L):
    y = yend(L)
    c.rect(16, 27, 40, 27.9, c.trim); c.bow(36, 27.5, 1.2, c.trim); c.frill(0, 16, y, 1.0, lite(c.trim, .5)); c.cut_ell(21.2, 19.4, 26.8, 22.8)
def d_qipao(c, L):
    y = yend(L)
    c.rect(16, 20, 40, 21.4, c.trim)
    c.line([(24.2, 21.2), (25, 22), (26.6, 23.2), (27.4, 25)], c.trim, .12)
    for (x, yy) in ((24.9, 21.9), (26.4, 23), (27.1, 24.6)): c.circ(x, yy, .22, c.trim, c.trim_line)
    c.line([(27.4, 25), (27.8, 32)], c.trim, .1); c.rect(0, y - .8, 16, y, c.trim); c.line([(.4, 20 + .55 * (y - 20)), (.4, y)], c.trim, .12)
def d_kimono(c, L):
    y = yend(L)
    wc = lite(c.main, .88)
    c.poly([(21.6, 20), (24.2, 20), (27.2, 26.4), (25.4, 26.4)], wc, c.ink); c.poly([(24.2, 20), (26.4, 20), (22.6, 26.4), (24.4, 26.4)], lite(c.main, .78), c.ink)
    c.rect(16, 26.6, 40, 30.2, c.trim)
    for yy in (27.5, 28.4, 29.3): c.line([(16, yy), (40, yy)], lite(c.trim, .35), .08)
    c.bow(36, 27.6, 2.3, lite(c.trim, .15)); c.rect(0, y - 1.2, 16, y - .8, c.trim); c.pleats(0, 16, 20, y, 2.0, c.shadow, .12)
def d_witch(c, L):
    y = yend(L)
    c.rect(16, 20, 40, 21.4, c.shadow); c.star(24, 23, .5, c.trim); c.star(24, 25.4, .5, c.trim)
    c.circ(24, 29.6, .8, c.trim); c.circ(24.4, 29.4, .7, shadow_of(c.main))
    c.rect(16, 27.2, 40, 28.2, (90, 60, 40)); c.circ(24, 27.7, .5, c.trim, c.trim_line)
    c.frill(0, 16, y, 1.0, lite(c.trim, .2)); c.pleats(0, 16, 20, y, 1.5, c.shadow, .16)

def d_mary(c, L):
    shoe = shadow_of(c.main); shoe = (shoe[0] * .7, shoe[1] * .7, shoe[2] * .7)
    c.rect(0, 26.6, 16, 29.6, WHITE); c.frill(0, 16, 27.8, .9, WHITE, c.ink)
    c.rect(0, 29.6, 16, 32, shoe); c.rect(0, 30.2, 16, 30.7, lite(shoe, .25)); c.circ(6, 30.45, .3, c.trim); c.rect(0, 31.5, 16, 32, (30, 25, 30))
def d_loafer(c, L):
    c.rect(0, 26.6, 16, 29.4, (42, 42, 66)); c.rect(0, 26.6, 16, 27.0, WHITE)
    c.rect(0, 29.4, 16, 32, (112, 72, 52)); c.rect(5.2, 30.3, 6.8, 30.8, (70, 40, 30)); c.rect(0, 31.5, 16, 32, (30, 25, 30))
def d_boots(c, L):
    boot = shadow_of(c.main); boot = (boot[0] * .8, boot[1] * .8, boot[2] * .8)
    c.rect(0, 24.8, 16, 32, boot); c.rect(0, 24.8, 16, 26, c.trim)
    for k in range(5):
        c.line([(4.8, 26.4 + k * .9), (7.2, 27.2 + k * .9)], WHITE, .12); c.line([(7.2, 26.4 + k * .9), (4.8, 27.2 + k * .9)], WHITE, .12)
    c.rect(0, 29.6, 16, 30.1, c.trim); c.rect(0, 31.4, 16, 32, (30, 25, 30))
def d_heels(c, L):
    col = shadow_of(c.main)
    c.rect(0, 29.6, 16, 32, col); c.rect(0, 29.9, 16, 30.3, c.trim); c.circ(6, 30.1, .3, lite(c.trim, .4)); c.rect(12.4, 30.6, 14, 32, (40, 30, 35))
def d_sneakers(c, L):
    c.rect(0, 28.4, 16, 32, WHITE); c.rect(4, 30.4, 8, 32, c.main); c.rect(0, 29.4, 16, 29.8, c.main)
    c.line([(4.8, 28.8), (7.2, 29.3)], (200, 200, 210), .1); c.line([(7.2, 28.8), (4.8, 29.3)], (200, 200, 210), .1); c.rect(0, 31.4, 16, 32, (238, 238, 242))
def d_ballet(c, L):
    c.rect(0, 29.6, 16, 32, lite(c.main, .3))
    for k in range(3):
        c.line([(4.8, 28.2 + k * .5), (7.2, 29.4 + k * .3)], c.trim, .14); c.line([(7.2, 28.2 + k * .5), (4.8, 29.4 + k * .3)], c.trim, .14)
    c.bow(6, 30.6, .6, c.trim); c.rect(0, 31.6, 16, 32, (60, 50, 60))

def d_bigbow(c, L):
    c.rect(0, 8, 32, 10.2, c.trim); c.bow(10.5, 5.2, 2.2, c.trim, None, gem=(120, 200, 255)); c.bow(12.6, 9.1, .9, lite(c.trim, .15))
def d_witchhat(c, L):
    c.rect(0, 8, 32, 10.4, c.shadow); c.rect(0, 9.2, 32, 9.8, c.trim); c.rect(11.2, 8.9, 12.8, 10.1, c.trim, c.trim_line)
    c.circ(12, 4, 3.4, c.shadow); c.circ(12, 4, 2.2, c.main); c.star(12, 4, 1.0, c.trim)
def d_maidhead(c, L):
    c.rect(0, 8, 32, 10.4, WHITE); c.frill(0, 32, 10.6, .9, WHITE, c.ink, .8); c.bow(12, 9.2, .8, c.trim)
    c.rect(10.5, 0, 13.5, 8, WHITE, c.ink); 
    for y in np.arange(.8, 8, 1.2): c.circ(12, y, .18, lite(c.main, .5))
def d_catears(c, L):
    c.rect(0, 8, 32, 9.6, c.main); c.poly([(9, 6.1), (9.2, 3.4), (11, 5.2)], (255, 170, 200)); c.poly([(15, 6.1), (14.8, 3.4), (13, 5.2)], (255, 170, 200))
def d_beret(c, L):
    c.rect(0, 10.2, 32, 10.8, c.shadow); c.circ(12, 4, .55, c.shadow); c.circ(12, 4, .3, lite(c.main, .3)); c.rect(0, 8, 32, 8.6, lite(c.main, .2))
def d_tiara(c, L):
    for (x, col) in ((3, (230, 50, 70)), (12, (60, 130, 240)), (21, (60, 200, 110)), (28, (230, 50, 70))): c.circ(x, 9.2, .45, col, line_of(col))
    c.circ(12, 9.2, .65, (120, 200, 255), c.trim_line); c.rect(0, 8, 32, 8.5, lite(c.trim, .3))
    for i in range(8): c.circ(8.7 + i, 0.6, .28, (120, 200, 255)); c.circ(8.7 + i, 7.4, .28, (120, 200, 255))
def d_headband(c, L):
    c.rect(0, 8.4, 32, 9.3, c.trim); c.bow(13.4, 9.0, 1.0, c.trim); c.rect(0, 8.4, 32, 8.7, lite(c.trim, .3))

# ------------------------------------------------------------------ catalogue
SPEC = {}; ORDER = []
def spec(gid, fr, en, slot, nwool, rects, deco, tint=0.0, flare=0.0, motif=True, flow=0, wings=None, L=0.0, full=False,
         base=None, poly=None, hum=True, gradient=True):
    SPEC[gid] = dict(fr=fr, en=en, slot=slot, nwool=nwool, rects=rects, deco=deco, tint=tint, flare=flare, motif=motif, flow=flow,
                     wings=wings, L=L, full=full, base=base, poly=poly, hum=hum, gradient=gradient)
    ORDER.append(gid)

# hauts (emplacement torse)
spec("blouse", "Chemisier à nœud", "Bow Blouse", "chest", 3, lambda: R_chest(1.0, 1.0), d_blouse, tint=.82, motif=False, flow=1)
spec("sweater", "Pull oversize", "Oversized Sweater", "chest", 4, lambda: R_chest(1.0, 1.0), d_sweater)
spec("hoodie", "Sweat à capuche", "Hoodie", "chest", 4, lambda: R_chest(1.0, 1.0), d_hoodie)
spec("jacket", "Blouson", "Jacket", "chest", 4, lambda: R_chest(1.0, 1.0), d_jacket)
spec("cardigan", "Cardigan", "Cardigan", "chest", 4, lambda: R_chest(1.0, 1.0), d_cardigan, tint=.25)
spec("bolero", "Boléro", "Bolero", "chest", 3, lambda: R_chest(.55, .8), d_bolero, flow=1)
spec("cape", "Cape", "Cape", "chest", 4, lambda: R_chest(.5, .22), d_cape, wings="cape", flow=2)
spec("fairy_wings", "Ailes de fée", "Fairy Wings", "chest", 3, lambda: [], lambda c, L: None, wings="fairy", flow=2, hum=False)
spec("angel_wings", "Ailes d'ange", "Angel Wings", "chest", 3, lambda: [], lambda c, L: None, wings="angel", flow=2, hum=False)
# robes et tenues complètes (emplacement jambes : couvrent le torse ET les jambes)
spec("seifuku", "Uniforme marin", "Sailor Uniform", "legs", 4, lambda: R_legs(.4, None) if False else [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .4) for n in LEGS], d_seifuku, flare=.25, motif=False, flow=1, L=.4, full=True)
spec("maid_dress", "Robe de soubrette", "Maid Dress", "legs", 4, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .55) for n in LEGS], d_maid, flare=.3, motif=False, flow=1, L=.55, full=True)
spec("magical_dress", "Robe magical girl", "Magical Girl Dress", "legs", 5, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .5) for n in LEGS], d_magical, flare=.5, flow=2, L=.5, full=True)
spec("lolita_dress", "Robe lolita", "Lolita Dress", "legs", 5, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .6) for n in LEGS], d_lolita, flare=.55, flow=2, L=.6, full=True)
spec("idol_dress", "Tenue d'idole", "Idol Outfit", "legs", 4, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .45) for n in LEGS], d_idol, flare=.4, flow=2, L=.45, full=True)
spec("gown", "Robe de bal", "Ball Gown", "legs", 6, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, 1.0) for n in LEGS], d_gown, flare=.8, flow=2, L=1.0, full=True)
spec("sundress", "Robe d'été", "Sundress", "legs", 3, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .65) for n in LEGS], d_sundress, flare=.35, flow=1, L=.65, full=True)
spec("qipao", "Robe chinoise", "Qipao", "legs", 4, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .8) for n in LEGS], d_qipao, flare=.1, flow=1, L=.8, full=True)
spec("kimono", "Kimono", "Kimono", "legs", 5, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, 1.0) for n in LEGS], d_kimono, flare=.25, flow=2, L=1.0, full=True)
spec("witch_robe", "Robe de sorcière", "Witch Robe", "legs", 5, lambda: [part(n, 0, 1.0) for n in BODY] + [part(n, 0, .9) for n in LEGS], d_witch, flare=.5, flow=2, L=.9, full=True)
# bas
spec("pleated_skirt", "Jupe plissée", "Pleated Skirt", "legs", 3, lambda: R_legs(.5, .62), d_pleated, flare=.35, flow=1, L=.5)
spec("frill_skirt", "Jupe à volants", "Frilled Skirt", "legs", 3, lambda: R_legs(.55, .62), d_frill_skirt, flare=.4, flow=1, L=.55)
spec("tulle_skirt", "Tutu", "Tulle Skirt", "legs", 4, lambda: R_legs(.45, .62), d_tulle, flare=.7, flow=2, L=.45)
spec("shorts", "Short", "Shorts", "legs", 2, lambda: R_legs(.35, .62), d_shorts, L=.35)
spec("pants", "Pantalon", "Pants", "legs", 3, lambda: R_legs(1.0, .62), d_pants, L=1.0)
spec("leggings", "Legging", "Leggings", "legs", 2, lambda: R_legs(1.0, .62), d_leggings, L=1.0)
# chaussures
spec("mary_janes", "Mary Jane", "Mary Janes", "feet", 2, lambda: R_feet(.45), d_mary, motif=False)
spec("loafers", "Mocassins", "Loafers", "feet", 2, lambda: R_feet(.45), d_loafer, motif=False)
spec("boots", "Bottes lacées", "Lace-up Boots", "feet", 2, lambda: R_feet(.6), d_boots, motif=False)
spec("heels", "Escarpins", "Heels", "feet", 2, lambda: R_feet(.2), d_heels, motif=False)
spec("sneakers", "Baskets", "Sneakers", "feet", 2, lambda: R_feet(.3), d_sneakers, motif=False)
spec("ballerinas", "Ballerines", "Ballet Flats", "feet", 2, lambda: R_feet(.2), d_ballet, motif=False)
# couvre-chefs
spec("big_bow", "Gros ruban", "Big Bow", "head", 2, lambda: R_head(.28, True), d_bigbow, flow=2, motif=False)
spec("witch_hat", "Chapeau de sorcière", "Witch Hat", "head", 3, lambda: R_head(.3, True), d_witchhat, flow=1, motif=False)
spec("maid_headdress", "Coiffe de soubrette", "Maid Headdress", "head", 2, lambda: R_head(.3, False) + [(10.5, 0, 13.5, 8)], d_maidhead, motif=False)
spec("cat_ears", "Oreilles de chat", "Cat Ears", "head", 2, lambda: R_head(.2, False), d_catears, motif=False, poly=[[(8.5, 6.6), (8.8, 2.8), (11.4, 5.2)], [(15.5, 6.6), (15.2, 2.8), (12.6, 5.2)]])
spec("beret", "Béret", "Beret", "head", 2, lambda: R_head(.32, True), d_beret, motif=False)
spec("tiara", "Diadème", "Tiara", "head", 3, lambda: R_head(.25, False) + [(8, 0, 16, 1), (8, 7, 16, 8), (8, 0, 9, 8), (15, 0, 16, 8)], d_tiara, motif=False, base=((240, 200, 90), (222, 172, 52)))
spec("headband", "Serre-tête à nœud", "Bow Headband", "head", 2, lambda: [part(n, .06, .18) for n in HEADS], d_headband, flow=1, motif=False)
GARMENTS = [(g, SPEC[g]["fr"], SPEC[g]["en"], SPEC[g]["slot"], SPEC[g]["nwool"]) for g in ORDER]

# ------------------------------------------------------------------ texture portée
SIDE = {"b_r", "b_l", "a_out", "a_in", "l_out", "l_in", "h_r", "h_l"}
def _px(r):
    x0, y0, x1, y1 = r
    return slice(int(round(y0 * S)), int(round(y1 * S))), slice(int(round(x0 * S)), int(round(x1 * S)))

def build(sid, gid):
    sp = SPEC[gid]; pal = PAL[sid]
    if not sp["hum"]: return None
    top, bot = sp["base"] if sp["base"] else (pal[0], pal[1])
    if sp["tint"]: top, bot = lite(top, sp["tint"]), lite(bot, sp["tint"])
    c = Ctx((top, bot, pal[2], pal[3], pal[4]))
    rng = np.random.default_rng(zlib.crc32(f"{sid}{gid}".encode()))
    rects = sp["rects"]()
    alpha = np.zeros((H, W), bool)
    for r in rects: alpha[_px(r)] = True
    if sp["poly"]:
        mk = Image.new("L", (64 * SS, 32 * SS), 0); md = ImageDraw.Draw(mk)
        for pg in sp["poly"]: md.polygon([(x * SS, y * SS) for x, y in pg], fill=255)
        alpha |= np.asarray(mk.resize((W, H), Image.LANCZOS)) > 127
    Y, X = np.mgrid[0:H, 0:W].astype(float); ty = Y / S; tx = X / S
    T = np.clip((ty - 20) / 12, 0, 1)
    if sp["full"]:
        T = np.where((tx >= 16) & (tx < 40) & (ty >= 16), np.clip((ty - 20) / 24, 0, 1), T)
        T = np.where((tx < 16) & (ty >= 16), np.clip(.5 + (ty - 20) / 24, 0, 1), T)
    if sp["slot"] == "head": T = np.clip(ty / 16, 0, 1)
    col = np.array(top, float)[None, None, :] * (1 - T)[..., None] + np.array(bot, float)[None, None, :] * T[..., None]
    # aplats ombrés par face
    for name, (x0, y0, x1, y1) in FACE.items():
        sl = (slice(y0 * S, y1 * S), slice(x0 * S, x1 * S))
        if not alpha[sl].any(): continue
        f = .93 if name in SIDE else .96 if name.endswith("back") else .85 if name.endswith("bot") else 1.06 if name.endswith("top") else 1.0
        fac = np.full(alpha[sl].shape, f)
        if y1 - y0 >= 8:
            yy = (np.arange(y0 * S, y1 * S)[:, None] / S) * np.ones((1, (x1 - x0) * S))
            fac = np.where(yy > y1 - 1.3, fac * .9, fac)
        col[sl] = col[sl] * fac[..., None]
    if sp["motif"]:
        big = [r for r in rects if (r[2] - r[0]) >= 3 and (r[3] - r[1]) >= 3]
        motif_draw(c, big, pal[3], rng)
    sp["deco"](c, sp["L"])
    ov = np.asarray(c.im.resize((W, H), Image.LANCZOS), float); a = ov[..., 3:4] / 255
    col = col * (1 - a) + ov[..., :3] * a
    for kind, data in c.cuts:
        mk = Image.new("L", (64 * SS, 32 * SS), 0); md = ImageDraw.Draw(mk)
        if kind == "poly": md.polygon([(x * SS, y * SS) for x, y in data], fill=255)
        elif kind == "ell": md.ellipse([data[0] * SS, data[1] * SS, data[2] * SS, data[3] * SS], fill=255)
        else: md.rectangle([data[0] * SS, data[1] * SS, data[2] * SS, data[3] * SS], fill=255)
        alpha &= ~(np.asarray(mk.resize((W, H), Image.LANCZOS)) > 127)
    # bordures de faces (léger) puis contour extérieur (trait d'encre)
    for r in rects:
        sl = _px(r)
        if not alpha[sl].any(): continue
        y0, y1, x0, x1 = sl[0].start, sl[0].stop, sl[1].start, sl[1].stop
        for (ys, xs) in ((slice(y0, y0 + 1), slice(x0, x1)), (slice(y1 - 1, y1), slice(x0, x1)), (slice(y0, y1), slice(x0, x0 + 1)), (slice(y0, y1), slice(x1 - 1, x1))):
            m = alpha[ys, xs]; col[ys, xs][m] *= .82
    edge = alpha & ~(np.roll(alpha, 1, 0) & np.roll(alpha, -1, 0) & np.roll(alpha, 1, 1) & np.roll(alpha, -1, 1))
    col[edge] = col[edge] * .22 + np.array(c.ink)[None, :] * .78
    img = np.dstack([np.clip(col, 0, 255), alpha * 255]).astype(np.uint8)
    return Image.fromarray(img, "RGBA")

# ------------------------------------------------------------------ capes et ailes (couche "wings")
def build_wings(sid, kind):
    pal = PAL[sid]; c = Ctx(pal)
    for mirror in (False, True):
        ox = 36 if mirror else 24; oy = 2
        def m(x, y): return (ox + (10 - x if mirror else x), oy + y)
        def mp(pts): return [m(x, y) for x, y in pts]
        if kind == "cape":
            for i in range(78):
                y = i * .25; c.poly(mp([(0, y), (10, y), (10, y + .27), (0, y + .27)]), mixc(pal[0], pal[1], i / 78))
            for k in range(5):
                cx, cy = m(1 + 2 * k, 19.4); c.circ(cx, cy, 1.0, pal[1], line_of(pal[1]))
            c.poly(mp([(0, 0), (.9, 0), (.9, 20), (0, 20)]), pal[2])
            c.line(mp([(0, 0), (0, 20)]), line_of(pal[1]), .15); c.line(mp([(10, 0), (10, 19.4)]), line_of(pal[1]), .15)
            for (x, y) in ((3, 4), (7, 8), (4, 12), (7.5, 16)): cx, cy = m(x, y); c.star(cx, cy, .55, pal[2])
            c.line(mp([(0, 18.4), (10, 18.4)]), pal[2], .22)
        elif kind == "fairy":
            shape = [(5, 0), (8.3, 1.2), (10, 4.5), (9.4, 9), (7.4, 14.5), (5, 20), (2.6, 14.5), (.6, 9), (0, 4.5), (1.7, 1.2)]
            c.poly(mp(shape), lite(pal[0], .45), line_of(pal[0]), .18)
            for i in range(40):
                y = 1 + i * .45; w_ = max(0, 5 - abs(y - 7) * .26)
                if y < 19: c.poly(mp([(5 - w_, y), (5 + w_, y), (5 + w_, y + .46), (5 - w_, y + .46)]), mixc(lite(pal[0], .5), lite(pal[1], .5), (y / 20)))
            for pts in ([(5, 0), (5, 20)], [(5, 6), (1.5, 2)], [(5, 6), (8.5, 2)], [(5, 11), (1.2, 8.5)], [(5, 11), (8.8, 8.5)]): c.line(mp(pts), mixc(pal[2], (255, 255, 255), .4), .12)
            for (x, y, r) in ((2.6, 4.4, .6), (7.4, 4.4, .6), (3.4, 9.6, .45), (6.6, 9.6, .45)): cx, cy = m(x, y); c.circ(cx, cy, r, pal[2], line_of(pal[2]))
            cx, cy = m(5, 5); c.sparkle(cx, cy, .9, (255, 255, 255))
        else:  # angel
            for r in range(7):
                y = r * 2.75; w_ = 2.2 + r * .45
                col = WHITE if r % 2 == 0 else (236, 240, 252)
                c.ell(*mp([(5 - w_, y), (5 + w_, y + 4)])[0], *mp([(5 - w_, y), (5 + w_, y + 4)])[1], col, (190, 200, 225), .12) if False else None
                p0, p1 = m(5 - w_, y), m(5 + w_, y + 4)
                c.ell(min(p0[0], p1[0]), p0[1], max(p0[0], p1[0]), p1[1], col, (190, 200, 225), .12)
            for k in range(4):
                p = m(2.2 + k * 1.9, 18.6); c.poly([(p[0] - .5, p[1] - .6), (p[0] + .5, p[1] - .6), (p[0], p[1] + 1.3)], (240, 205, 100), (200, 150, 60))
    return c.im.resize((W, H), Image.LANCZOS)

# ------------------------------------------------------------------ icône (poupée de face)
def _flare(arr, start, factor):
    h, w = arr.shape[:2]
    Wc = int(w * (1 + factor)) + 2
    out = np.zeros((h, Wc, 4), np.uint8)
    for r in range(h):
        k = 1 + factor * max(0, (r - start)) / max(1, h - start)
        nw = max(1, int(round(w * k)))
        row = Image.fromarray(arr[r:r + 1].astype(np.uint8), "RGBA").resize((nw, 1), Image.BILINEAR)
        x0 = (Wc - nw) // 2
        out[r, x0:x0 + nw] = np.asarray(row)[0]
    return out

def icon_from(main, wings, sid, gid):
    sp = SPEC[gid]; slot = sp["slot"]
    a = np.asarray(main).astype(np.uint8) if main is not None else None
    def crop(arr, x0, y0, x1, y1): return arr[int(y0 * S):int(y1 * S), int(x0 * S):int(x1 * S)]
    if main is None or (wings is not None and slot == "chest"):
        wa = np.asarray(wings).astype(np.uint8); pl = crop(wa, 24, 2, 34, 22)
        wing_pair = np.concatenate([pl[:, ::-1], pl], axis=1)
        if main is None: doll = wing_pair
        else:
            body = np.concatenate([crop(a, 44, 20, 48, 26), crop(a, 20, 20, 28, 26), crop(a, 44, 20, 48, 26)], axis=1)
            h, w = wing_pair.shape[:2]; doll = wing_pair.copy()
            x0 = (w - body.shape[1]) // 2
            sub = doll[0:body.shape[0], x0:x0 + body.shape[1]]; m = body[..., 3:4] > 0
            doll[0:body.shape[0], x0:x0 + body.shape[1]] = np.where(m, body, sub)
    elif slot == "chest":
        arm = crop(a, 44, 20, 48, 32); body = crop(a, 20, 20, 28, 32)
        doll = np.concatenate([arm, body, arm], axis=1)
    elif slot == "legs":
        body = crop(a, 20, 20, 28, 32); leg = crop(a, 4, 20, 8, 32); legs = np.concatenate([leg, leg], axis=1)[:int(round(sp["L"] * 12 * S))]
        if not sp["full"]: body = body[int(.62 * 12 * S):]
        doll = np.concatenate([body, legs], axis=0)
        if sp["flare"] > 0: doll = _flare(doll, body.shape[0], sp["flare"])
    elif slot == "feet":
        leg = crop(a, 4, 20, 8, 32); doll = np.concatenate([leg, np.zeros((leg.shape[0], 2 * S, 4), np.uint8), leg], axis=1)
    else:
        front = crop(a, 8, 8, 16, 16); topf = Image.fromarray(crop(a, 8, 0, 16, 8)).resize((8 * S, 4 * S), Image.BILINEAR)
        doll = np.concatenate([np.asarray(topf), front], axis=0)
    im = Image.fromarray(doll.astype(np.uint8), "RGBA")
    bb = im.getbbox()
    if bb: im = im.crop(bb)
    sc = min(54 / im.width, 54 / im.height); im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
    out = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
    al = im.split()[3]; ol = al.filter(ImageFilter.MaxFilter(3))
    x0, y0 = (64 - im.width) // 2, (64 - im.height) // 2
    dark = Image.new("RGBA", im.size, (60, 42, 70, 255)); out.paste(dark, (x0, y0), ol)
    out.alpha_composite(im, (x0, y0))
    return out

# ------------------------------------------------------------------ icônes dessinées pour les couvre-chefs
def icon_head(sid, gid):
    pal = PAL[sid]; sp = SPEC[gid]
    top, bot = sp["base"] if sp["base"] else (pal[0], pal[1])
    c = Ctx((top, bot, pal[2], pal[3], pal[4])); main = c.main
    if gid == "big_bow":
        c.bow(8, 7, 5.2, c.trim, None, gem=(120, 200, 255))
    elif gid == "witch_hat":
        c.ell(.8, 10.6, 15.2, 14, c.shadow, c.ink); c.poly([(4.2, 11.6), (9.6, 1.2), (11.8, 11.6)], main, c.ink)
        c.poly([(8.6, 3), (9.6, 1.2), (11.8, 11.6), (10.6, 11.6)], lite(main, .15)); c.rect(4.6, 9.2, 11.6, 10.8, c.trim, c.trim_line); c.rect(7.2, 8.9, 9, 11.1, lite(c.trim, .3), c.trim_line); c.star(8.6, 6, .8, c.trim)
    elif gid == "maid_headdress":
        c.rect(2.6, 5.6, 13.4, 10, WHITE, c.ink); c.frill(2.6, 13.4, 10.6, 1.4, WHITE, c.ink, .9); c.bow(8, 8.4, 1.8, c.trim)
    elif gid == "cat_ears":
        c.poly([(2.5, 11), (3.5, 2.4), (8, 8.6)], main, c.ink); c.poly([(13.5, 11), (12.5, 2.4), (8, 8.6)], main, c.ink)
        c.poly([(4, 9), (4.4, 4.6), (6.6, 8)], (255, 170, 200)); c.poly([(12, 9), (11.6, 4.6), (9.4, 8)], (255, 170, 200))
        c.d.arc([2.2 * SS, 5 * SS, 13.8 * SS, 15 * SS], 200, 340, fill=Ci(c.trim), width=int(1.2 * SS))
    elif gid == "beret":
        c.ell(1.5, 4.5, 14.5, 12, main, c.ink); c.ell(2.6, 5.4, 9, 9, lite(main, .2)); c.circ(8, 4.3, .7, c.shadow, c.ink); c.rect(2.4, 11, 13.6, 11.8, c.shadow)
    elif gid == "tiara":
        c.poly([(1.5, 11.5), (1.5, 6), (4.8, 8.2), (8, 2.4), (11.2, 8.2), (14.5, 6), (14.5, 11.5)], main, c.ink)
        for (x, y, col) in ((8, 4.6, (230, 50, 70)), (4.4, 9, (60, 130, 240)), (11.6, 9, (60, 200, 110))): c.circ(x, y, .7, col, line_of(col))
        c.rect(1.5, 10.6, 14.5, 11.5, lite(main, .3))
    else:  # headband
        c.d.arc([1.5 * SS, 3 * SS, 14.5 * SS, 17 * SS], 195, 345, fill=Ci(c.trim), width=int(1.3 * SS)); c.bow(11.6, 6.6, 2.4, c.trim)
    im = c.im.crop((0, 0, 16 * SS, 16 * SS)).resize((256, 256), Image.LANCZOS)
    bb = im.getbbox()
    if bb: im = im.crop(bb)
    sc = min(54 / im.width, 54 / im.height); im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
    out = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); x0, y0 = (64 - im.width) // 2, (64 - im.height) // 2
    ol = im.split()[3].filter(ImageFilter.MaxFilter(3)); out.paste(Image.new("RGBA", im.size, (60, 42, 70, 255)), (x0, y0), ol)
    out.alpha_composite(im, (x0, y0)); return out

_icon_from_old = icon_from
def icon_from(main, wings, sid, gid):
    sp = SPEC[gid]
    if sp["slot"] == "head": return icon_head(sid, gid)
    if gid == "cape":
        wa = np.asarray(wings).astype(np.uint8); pl = wa[int(2 * S):int(22 * S), int(24 * S):int(34 * S)]
        pair = np.concatenate([pl[:, ::-1], pl], axis=1)
        fl = _flare(pair, 0, .55)
        a = np.asarray(main).astype(np.uint8)
        body = np.concatenate([a[int(20 * S):int(26 * S), int(44 * S):int(48 * S)], a[int(20 * S):int(26 * S), int(20 * S):int(28 * S)], a[int(20 * S):int(26 * S), int(44 * S):int(48 * S)]], axis=1)
        x0 = (fl.shape[1] - body.shape[1]) // 2
        sub = fl[0:body.shape[0], x0:x0 + body.shape[1]]; m = body[..., 3:4] > 0
        fl[0:body.shape[0], x0:x0 + body.shape[1]] = np.where(m, body, sub)
        im = Image.fromarray(fl, "RGBA"); bb = im.getbbox(); im = im.crop(bb)
        sc = min(54 / im.width, 54 / im.height); im = im.resize((max(1, int(im.width * sc)), max(1, int(im.height * sc))), Image.LANCZOS)
        out = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); x0, y0 = (64 - im.width) // 2, (64 - im.height) // 2
        ol = im.split()[3].filter(ImageFilter.MaxFilter(3)); out.paste(Image.new("RGBA", im.size, (60, 42, 70, 255)), (x0, y0), ol)
        out.alpha_composite(im, (x0, y0)); return out
    return _icon_from_old(main, wings, sid, gid)

# ------------------------------------------------------------------ tissu physique (panneaux animés côté serveur)
CLOTH = {}
for _g in ORDER:
    _sp = SPEC[_g]
    if _sp["slot"] == "legs" and _sp["flare"] > 0:
        _k, _c = {"tulle_skirt": (.45, .12), "gown": (.20, .25), "kimono": (.20, .25), "qipao": (.50, .30), "witch_robe": (.24, .22)}.get(_g, (.30, .20))
        CLOTH[_g] = dict(kind="skirt", len=round(.70 * _sp["L"] + .05, 3), rest=round(.06 + .35 * _sp["flare"], 3), k=_k, c=_c)
CLOTH["cape"] = dict(kind="cape", len=.95, rest=.10, k=.18, c=.16)
CLOTH["big_bow"] = dict(kind="ribbon", len=.42, rest=.25, k=.20, c=.10, ro=.20, fo=.0, y=1.82, w=.14)
CLOTH["headband"] = dict(kind="ribbon", len=.36, rest=.25, k=.20, c=.10, ro=.27, fo=.0, y=1.74, w=.12)

def ribbon_tex(sid):
    pal = PAL[sid]; w_, h_ = 16, 48
    base = pal[4] if sum(pal[2]) > 690 else pal[2]
    a = np.zeros((h_, w_, 4), np.uint8)
    for y in range(h_):
        t = y / h_; col = mixc(base, lite(base, .35), t)
        for x in range(w_):
            notch = 7 * (1 - abs(x - 7.5) / 8.0) if y > h_ - 8 else -1
            if y > h_ - 8 and y > h_ - 1 - notch + 0: continue
            edge = x in (0, w_ - 1) or y == 0
            a[y, x] = (*[int(v * (.45 if edge else 1)) for v in col], 255)
    return Image.fromarray(a, "RGBA")
