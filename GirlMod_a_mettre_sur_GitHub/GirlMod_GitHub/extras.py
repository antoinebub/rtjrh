"""Objets 'cute' : coiffures, accessoires à tenir, gourmandises, coussins, miroir. Appelé par generate.py."""
import os, math, json
import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from realistic import hair_tex, hair_icon

HAIR_STYLES = [("long", "Longs", "Long"), ("bob", "Carré", "Bob"), ("short", "Courts", "Short"), ("ponytail", "Queue de cheval", "Ponytail"),
               ("twintails", "Couettes", "Pigtails"), ("bun", "Chignon", "Bun"), ("braid", "Tresse", "Braid")]
HAIR_COLORS = [("black", "Noir", "Black", (30, 26, 32)), ("brown", "Brun", "Brown", (80, 52, 36)), ("chestnut", "Châtain", "Chestnut", (120, 82, 52)),
               ("blond", "Blond", "Blond", (226, 190, 110)), ("platinum", "Platine", "Platinum", (240, 232, 210)), ("red", "Roux", "Red", (180, 70, 30)),
               ("pink", "Rose", "Pink", (255, 130, 185)), ("blue", "Bleu", "Blue", (70, 120, 220)), ("violet", "Violet", "Violet", (130, 80, 190)),
               ("silver", "Argent", "Silver", (190, 195, 210)), ("mint", "Menthe", "Mint", (120, 210, 170))]

# id, fr, en, couleur, wool, [(effet, niveau)]
HELD = [
 ("handbag_pink", "Sac à main rose", "Pink Handbag", (255, 150, 200), "pink", [("girlmod:charm", 0)]),
 ("handbag_black", "Sac à main noir", "Black Handbag", (45, 40, 55), "black", [("minecraft:luck", 0)]),
 ("tote_bag", "Tote bag", "Tote Bag", (240, 225, 190), "white", [("minecraft:speed", 0)]),
 ("parasol", "Ombrelle", "Parasol", (250, 170, 190), "magenta", [("girlmod:lightness", 0)]),
 ("fan", "Éventail", "Folding Fan", (220, 90, 120), "red", [("girlmod:grace", 0)]),
 ("hand_mirror", "Miroir à main", "Hand Mirror", (240, 200, 90), "yellow", [("girlmod:charm", 1)]),
 ("magic_wand", "Baguette magique", "Magic Wand", (200, 130, 255), "purple", [("girlmod:fairy_vigor", 0), ("minecraft:luck", 0)]),
 ("plush_bear", "Ours en peluche", "Teddy Bear", (185, 130, 85), "brown", [("minecraft:regeneration", 0)]),
 ("plush_bunny", "Peluche lapin", "Bunny Plush", (250, 235, 240), "white", [("girlmod:bloom", 0)]),
 ("bouquet", "Bouquet de fleurs", "Flower Bouquet", (255, 130, 160), "green", [("girlmod:bloom", 0), ("girlmod:charm", 0)]),
 ("lipstick", "Rouge à lèvres", "Lipstick", (210, 40, 80), "red", [("girlmod:charm", 0)]),
 ("perfume", "Flacon de parfum", "Perfume Bottle", (255, 190, 225), "pink", [("girlmod:charm", 1)]),
 ("hairbrush", "Brosse à cheveux", "Hairbrush", (240, 150, 190), "pink", [("minecraft:haste", 0)]),
 ("heating_pad", "Bouillotte", "Heating Pad", (250, 150, 170), "pink", [("girlmod:comfort", 0)]),
]
# id, fr, en, boisson?, faim, satiété, [(effet, niveau, secondes)], ingrédients de base, couleur, forme
TREATS = [
 ("bubble_tea_pink", "Bubble tea fraise", "Strawberry Bubble Tea", True, 4, .3, [("girlmod:charm", 0, 60)], ["minecraft:milk_bucket", "minecraft:sweet_berries", "minecraft:sugar"], (255, 170, 200), "cup"),
 ("bubble_tea_matcha", "Bubble tea matcha", "Matcha Bubble Tea", True, 4, .3, [("minecraft:speed", 0, 60)], ["minecraft:milk_bucket", "minecraft:dried_kelp", "minecraft:sugar"], (150, 200, 120), "cup"),
 ("strawberry_smoothie", "Smoothie fraise", "Strawberry Smoothie", True, 5, .4, [("minecraft:regeneration", 0, 8)], ["minecraft:sweet_berries", "minecraft:sweet_berries", "minecraft:snowball"], (250, 120, 150), "cup"),
 ("hot_chocolate", "Chocolat chaud", "Hot Chocolate", True, 5, .5, [("minecraft:haste", 0, 60), ("girlmod:comfort", 0, 300)], ["minecraft:milk_bucket", "minecraft:cocoa_beans", "minecraft:sugar"], (130, 80, 55), "mug"),
 ("lemonade", "Limonade", "Lemonade", True, 4, .3, [("minecraft:speed", 0, 45)], ["minecraft:sugar", "minecraft:melon_slice", "minecraft:snowball"], (255, 240, 130), "cup"),
 ("rose_latte", "Latte à la rose", "Rose Latte", True, 5, .4, [("girlmod:charm", 1, 45)], ["minecraft:milk_bucket", "minecraft:rose_bush", "minecraft:sugar"], (245, 190, 205), "mug"),
 ("cupcake_pink", "Cupcake rose", "Pink Cupcake", False, 5, .5, [("girlmod:charm", 0, 45)], ["minecraft:wheat", "minecraft:sugar", "minecraft:sweet_berries", "minecraft:egg"], (255, 160, 200), "cupcake"),
 ("macaron_pink", "Macaron rose", "Pink Macaron", False, 3, .4, [("girlmod:grace", 0, 45)], ["minecraft:sugar", "minecraft:egg", "minecraft:sweet_berries"], (255, 170, 200), "macaron"),
 ("macaron_mint", "Macaron menthe", "Mint Macaron", False, 3, .4, [("girlmod:lightness", 0, 30)], ["minecraft:sugar", "minecraft:egg", "minecraft:kelp"], (170, 235, 200), "macaron"),
 ("donut_strawberry", "Donut fraise", "Strawberry Donut", False, 5, .5, [("minecraft:jump_boost", 0, 45)], ["minecraft:wheat", "minecraft:sugar", "minecraft:sweet_berries", "minecraft:egg"], (255, 150, 190), "donut"),
 ("strawberry_cake", "Part de gâteau fraise", "Strawberry Cake Slice", False, 7, .6, [("girlmod:bloom", 0, 20)], ["minecraft:wheat", "minecraft:sugar", "minecraft:egg", "minecraft:sweet_berries", "minecraft:milk_bucket"], (255, 190, 210), "cake"),
 ("heart_cookie", "Cookie cœur", "Heart Cookie", False, 3, .4, [("minecraft:luck", 0, 60)], ["minecraft:wheat", "minecraft:cocoa_beans", "minecraft:sugar"], (210, 150, 90), "cookie"),
 ("cotton_candy", "Barbe à papa", "Cotton Candy", False, 3, .3, [("minecraft:speed", 1, 20)], ["minecraft:sugar", "minecraft:sugar", "minecraft:string"], (255, 175, 220), "cotton"),
 ("ice_cream_pink", "Glace fraise", "Strawberry Ice Cream", False, 4, .4, [("minecraft:fire_resistance", 0, 60)], ["minecraft:snowball", "minecraft:sweet_berries", "minecraft:milk_bucket"], (255, 170, 200), "icecream"),
 ("pancakes", "Pancakes au miel", "Honey Pancakes", False, 7, .7, [("minecraft:haste", 1, 30)], ["minecraft:wheat", "minecraft:egg", "minecraft:milk_bucket", "minecraft:honey_bottle"], (235, 190, 120), "pancakes"),
 ("candy_apple", "Pomme d'amour", "Candy Apple", False, 5, .5, [("minecraft:night_vision", 0, 60)], ["minecraft:apple", "minecraft:sugar", "minecraft:red_dye"], (230, 40, 70), "apple"),
 ("herbal_tea", "Tisane apaisante", "Soothing Herbal Tea", True, 2, .2, [("girlmod:comfort", 0, 300)], ["minecraft:dandelion", "minecraft:azure_bluet", "minecraft:sweet_berries"], (170, 215, 140), "mug"),
 ("pain_pill", "Antidouleur", "Painkiller", False, 0, 0.0, [("girlmod:comfort", 0, 480)], ["minecraft:bone_meal", "minecraft:sugar", "minecraft:paper"], (250, 250, 252), "pill"),
 ("vitamins", "Vitamines", "Vitamins", False, 1, .1, [("girlmod:comfort", 0, 600)], ["minecraft:golden_carrot", "minecraft:sweet_berries", "minecraft:milk_bucket"], (255, 190, 90), "vitamins"),
]
# id, fr, en, couleur pastel, laine
CUSHIONS = [("pink", "rose", "Pink", (255, 182, 208), "pink"), ("lavender", "lavande", "Lavender", (214, 190, 245), "purple"),
            ("mint", "menthe", "Mint", (184, 240, 205), "lime"), ("sky", "ciel", "Sky", (180, 220, 255), "light_blue"),
            ("peach", "pêche", "Peach", (255, 210, 175), "orange"), ("lemon", "citron", "Lemon", (255, 245, 175), "yellow"),
            ("cream", "crème", "Cream", (255, 245, 230), "white"), ("rose", "bonbon", "Candy", (240, 140, 175), "magenta"),
            ("coral", "corail", "Coral", (255, 170, 160), "red"), ("aqua", "lagon", "Lagoon", (170, 235, 235), "cyan"),
            ("sage", "sauge", "Sage", (190, 215, 180), "green"), ("dove", "colombe", "Dove", (230, 225, 235), "light_gray")]

# ------------------------------------------------------------------ dessin d'icônes
N = 256
def sh(c, f): return tuple(max(0, min(255, int(v * f))) for v in c)

def finish(im, path):
    """contour sombre + léger relief, puis réduction en 64x64."""
    a = im.split()[3]
    ol = a.filter(ImageFilter.MaxFilter(9))
    out = Image.new("RGBA", im.size, (0, 0, 0, 0))
    out.paste((45, 32, 55, 255), mask=ol)
    out.alpha_composite(im)
    arr = np.asarray(out, float)
    yy = np.linspace(1.12, .9, N)[:, None]
    arr[..., :3] = np.clip(arr[..., :3] * yy[..., None], 0, 255)
    out = Image.fromarray(arr.astype(np.uint8), "RGBA").resize((64, 64), Image.LANCZOS)
    os.makedirs(os.path.dirname(path), exist_ok=True); out.save(path)

def canvas(): 
    im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); return im, ImageDraw.Draw(im)
def P(*v): return [x * N for x in v]
def circ(d, cx, cy, r, fill, outline=None, w=0): d.ellipse(P(cx - r, cy - r, cx + r, cy + r), fill=fill, outline=outline, width=w)
def poly(d, pts, fill): d.polygon([(x * N, y * N) for x, y in pts], fill=fill)
GOLD = (240, 200, 90); WHITE = (252, 250, 252); PINK = (255, 150, 200)

def draw_cup(d, c, boba=True):
    poly(d, [(.28, .30), (.72, .30), (.65, .93), (.35, .93)], c)
    poly(d, [(.31, .38), (.69, .38), (.67, .5), (.33, .5)], sh(c, 1.15))
    d.ellipse(P(.25, .22, .75, .36), fill=WHITE)
    poly(d, [(.55, .03), (.62, .03), (.60, .28), (.54, .28)], (255, 120, 160))
    if boba:
        for x, y in [(.40, .86), (.50, .84), (.60, .86), (.45, .78), (.56, .78), (.50, .88)]: circ(d, x, y, .035, (60, 40, 45))
    poly(d, [(.33, .40), (.37, .40), (.40, .88), (.37, .88)], (255, 255, 255, 140))
def draw_mug(d, c):
    d.rounded_rectangle(P(.22, .32, .70, .86), 14, fill=c)
    d.arc(P(.58, .40, .90, .76), 270, 90, fill=sh(c, .8), width=22)
    d.ellipse(P(.22, .26, .70, .40), fill=sh(c, .7)); d.ellipse(P(.26, .28, .66, .38), fill=sh(c, 1.1))
    circ(d, .46, .62, .07, WHITE)
def draw_cupcake(d, c):
    poly(d, [(.26, .56), (.74, .56), (.66, .92), (.34, .92)], (240, 200, 170))
    for x in (.34, .44, .54, .64): d.line(P(x, .58, x - .02 + (x - .5) * .15, .90), fill=(215, 170, 140), width=5)
    for cy, r in ((.50, .26), (.36, .20), (.24, .14)): circ(d, .5, cy, r, c)
    circ(d, .5, .12, .06, (220, 30, 60))
def draw_macaron(d, c):
    d.ellipse(P(.12, .26, .88, .54), fill=c); d.rectangle(P(.16, .48, .84, .58), fill=WHITE); d.ellipse(P(.12, .52, .88, .80), fill=sh(c, .95))
    for x in (.2, .3, .7, .8): d.line(P(x, .53, x, .58), fill=sh(c, .8), width=3)
def draw_donut(d, c):
    d.ellipse(P(.08, .24, .92, .82), fill=(225, 170, 110)); d.ellipse(P(.10, .22, .90, .74), fill=c)
    d.ellipse(P(.36, .40, .64, .60), fill=(0, 0, 0, 0))
    ImageDraw.Draw(Image.new("RGBA", (1, 1)))  # noop
    for x, y, col in [(.2, .4, WHITE), (.7, .34, (255, 230, 90)), (.3, .6, (120, 200, 255)), (.78, .55, WHITE), (.5, .3, (255, 90, 120))]:
        d.line(P(x, y, x + .04, y + .02), fill=col, width=6)
def draw_cake(d, c):
    poly(d, [(.10, .80), (.10, .46), (.90, .62), (.90, .80)], (250, 220, 170))
    poly(d, [(.10, .56), (.10, .46), (.90, .62), (.90, .68)], c)
    poly(d, [(.10, .70), (.10, .64), (.90, .72), (.90, .76)], WHITE)
    circ(d, .66, .40, .09, (225, 35, 70)); poly(d, [(.60, .33), (.66, .26), (.72, .33)], (70, 170, 80))
def draw_cookie(d, c):
    circ(d, .34, .38, .22, c); circ(d, .66, .38, .22, c); poly(d, [(.14, .50), (.86, .50), (.50, .90)], c)
    for x, y in [(.34, .36), (.62, .30), (.5, .56), (.7, .46), (.42, .68)]: circ(d, x, y, .035, (80, 50, 35))
def draw_cotton(d, c):
    d.line(P(.5, .5, .5, .96), fill=(235, 215, 180), width=14)
    for x, y, r in [(.38, .34, .18), (.62, .34, .18), (.5, .22, .18), (.5, .42, .2), (.30, .46, .12), (.70, .46, .12)]: circ(d, x, y, r, c)
    for x, y in [(.42, .28), (.58, .40)]: circ(d, x, y, .05, sh(c, 1.15))
def draw_icecream(d, c):
    poly(d, [(.32, .54), (.68, .54), (.50, .96)], (235, 190, 120))
    for t in range(4): d.line(P(.36 + t * .08, .56, .5, .94), fill=(205, 160, 90), width=3)
    circ(d, .5, .42, .22, c); circ(d, .5, .24, .17, WHITE)
    circ(d, .5, .09, .05, (220, 30, 60))
def draw_pancakes(d, c):
    for i, y in enumerate((.70, .56, .42)): d.ellipse(P(.14, y, .86, y + .22), fill=sh(c, .9 + i * .08), outline=sh(c, .6), width=4)
    d.ellipse(P(.32, .36, .68, .52), fill=(210, 120, 40)); circ(d, .5, .28, .07, (230, 40, 70))
def draw_apple(d, c):
    circ(d, .5, .56, .32, c); circ(d, .40, .46, .08, (255, 255, 255, 170))
    d.line(P(.5, .02, .5, .30), fill=(200, 160, 100), width=14); poly(d, [(.54, .22), (.74, .14), (.64, .30)], (70, 170, 80))
def draw_bag(d, c, tote=False):
    if tote:
        d.arc(P(.30, .04, .70, .76), 180, 360, fill=sh(c, .7), width=14)
        poly(d, [(.16, .40), (.84, .40), (.78, .94), (.22, .94)], c)
        circ(d, .5, .66, .10, sh(c, .8)); circ(d, .5, .66, .05, (240, 90, 120))
    else:
        d.arc(P(.30, .10, .70, .66), 180, 360, fill=sh(c, .6), width=16)
        d.rounded_rectangle(P(.14, .40, .86, .92), 26, fill=c)
        d.rounded_rectangle(P(.14, .40, .86, .56), 20, fill=sh(c, 1.12))
        circ(d, .5, .56, .06, GOLD)
def draw_parasol(d, c):
    d.pieslice(P(.06, .10, .94, .90), 180, 360, fill=c)
    for x in (.28, .5, .72): d.line(P(x, .50, .5, .12), fill=sh(c, .8), width=5)
    for i in range(4): d.ellipse(P(.06 + i * .22, .44, .06 + (i + 1) * .22, .58), fill=c)
    d.line(P(.5, .48, .5, .92), fill=(190, 140, 90), width=10); d.arc(P(.50, .84, .66, 1.0), 0, 180, fill=(190, 140, 90), width=10)
def draw_fan(d, c):
    for i in range(6):
        a0 = 205 + i * 22; d.pieslice(P(.02, .30, .98, 1.26), a0, a0 + 22, fill=sh(c, .85 + (i % 2) * .25), outline=sh(c, .6), width=3)
    circ(d, .5, .78, .04, GOLD)
def draw_mirror(d, c):
    circ(d, .5, .34, .30, c); circ(d, .5, .34, .23, (200, 235, 255)); poly(d, [(.36, .26), (.46, .18), (.40, .30)], WHITE)
    d.rounded_rectangle(P(.44, .62, .56, .96), 10, fill=sh(c, .85)); circ(d, .5, .08, .04, (255, 120, 170))
def draw_wand(d, c):
    d.line(P(.22, .90, .66, .30), fill=(240, 215, 235), width=16)
    pts = []
    for i in range(10):
        r = .22 if i % 2 == 0 else .10; ang = -math.pi / 2 + i * math.pi / 5
        pts.append((.66 + r * math.cos(ang), .26 + r * math.sin(ang)))
    poly(d, pts, c); circ(d, .66, .26, .05, WHITE)
    for x, y in [(.2, .2), (.86, .6), (.30, .56)]: poly(d, [(x, y - .06), (x + .02, y), (x, y + .06), (x - .02, y)], (255, 240, 160))
def draw_bear(d, c):
    circ(d, .26, .26, .13, c); circ(d, .74, .26, .13, c); circ(d, .26, .26, .06, sh(c, 1.25)); circ(d, .74, .26, .06, sh(c, 1.25))
    circ(d, .5, .54, .34, c); circ(d, .5, .64, .15, sh(c, 1.3))
    circ(d, .39, .48, .035, (40, 30, 30)); circ(d, .61, .48, .035, (40, 30, 30)); circ(d, .5, .60, .035, (50, 35, 35))
    poly(d, [(.5, .86), (.34, .80), (.34, .94)], PINK); poly(d, [(.5, .86), (.66, .80), (.66, .94)], PINK); circ(d, .5, .87, .03, (230, 90, 140))
def draw_bunny(d, c):
    d.ellipse(P(.26, .00, .42, .46), fill=c); d.ellipse(P(.58, .00, .74, .46), fill=c)
    d.ellipse(P(.31, .08, .38, .40), fill=(255, 190, 210)); d.ellipse(P(.62, .08, .69, .40), fill=(255, 190, 210))
    circ(d, .5, .62, .32, c); circ(d, .39, .58, .035, (40, 30, 40)); circ(d, .61, .58, .035, (40, 30, 40)); circ(d, .5, .68, .035, (240, 120, 150))
    circ(d, .30, .70, .05, (255, 170, 190, 150)); circ(d, .70, .70, .05, (255, 170, 190, 150))
def draw_bouquet(d, c):
    for x in (.38, .5, .62): d.line(P(x, .50, .5, .80), fill=(70, 150, 80), width=8)
    poly(d, [(.20, .56), (.80, .56), (.54, .98), (.46, .98)], (250, 235, 215)); poly(d, [(.20, .56), (.80, .56), (.74, .66), (.26, .66)], (250, 170, 200))
    for x, y, col in [(.34, .38, c), (.5, .28, (255, 235, 120)), (.66, .38, (200, 150, 255)), (.42, .50, (255, 255, 255)), (.60, .50, c)]:
        for k in range(5):
            a = k * 2 * math.pi / 5; circ(d, x + .06 * math.cos(a), y + .06 * math.sin(a), .045, col)
        circ(d, x, y, .035, (255, 210, 80))
def draw_lipstick(d, c):
    d.rounded_rectangle(P(.34, .56, .66, .94), 8, fill=(40, 35, 50)); d.rectangle(P(.34, .62, .66, .70), fill=GOLD)
    d.rectangle(P(.38, .34, .62, .58), fill=GOLD); poly(d, [(.40, .36), (.60, .36), (.60, .10), (.46, .04), (.40, .14)], c)
def draw_perfume(d, c):
    d.rounded_rectangle(P(.22, .38, .78, .94), 20, fill=c); d.rounded_rectangle(P(.30, .46, .70, .86), 12, fill=sh(c, 1.15))
    d.rectangle(P(.42, .24, .58, .38), fill=GOLD); d.rounded_rectangle(P(.34, .08, .66, .26), 10, fill=(250, 120, 170))
    poly(d, [(.76, .12), (.78, .20), (.86, .22), (.78, .24), (.76, .32), (.74, .24), (.66, .22), (.74, .20)], (255, 245, 170))
def draw_brush(d, c):
    d.rounded_rectangle(P(.30, .50, .70, .96), 18, fill=sh(c, .85)) if False else None
    d.ellipse(P(.22, .04, .78, .56), fill=c); d.ellipse(P(.30, .12, .70, .48), fill=sh(c, 1.15))
    for ix in range(5):
        for iy in range(3): circ(d, .34 + ix * .08, .20 + iy * .09, .018, WHITE)
    d.rounded_rectangle(P(.42, .52, .58, .96), 10, fill=sh(c, .8))
def draw_ring(d, c):
    d.ellipse(P(.20, .34, .80, .94), outline=GOLD, width=26)
    d.ellipse(P(.26, .40, .74, .88), outline=sh(GOLD, .85), width=6)
    poly(d, [(.50, .02), (.66, .16), (.58, .32), (.42, .32), (.34, .16)], (170, 230, 255))
    poly(d, [(.50, .02), (.58, .32), (.42, .32)], (225, 248, 255)); poly(d, [(.34, .16), (.66, .16), (.50, .30)], (120, 200, 240))
def draw_pad(d, c):
    d.rounded_rectangle(P(.22, .30, .78, .92), 40, fill=c)
    for y in (.42, .54, .66, .78): d.line(P(.28, y, .72, y), fill=sh(c, .8), width=6)
    d.rounded_rectangle(P(.40, .12, .60, .32), 8, fill=sh(c, .7)); circ(d, .5, .12, .05, GOLD)
    circ(d, .42, .50, .05, (255, 255, 255, 160))
def draw_pill(d, c):
    d.rounded_rectangle(P(.14, .36, .86, .66), 40, fill=(255, 150, 190)); d.rounded_rectangle(P(.14, .36, .50, .66), 40, fill=WHITE)
    d.rectangle(P(.40, .36, .52, .66), fill=WHITE); d.line(P(.50, .38, .50, .64), fill=(220, 190, 210), width=4)
def draw_vitamins(d, c):
    d.rounded_rectangle(P(.28, .28, .72, .94), 22, fill=c); d.rounded_rectangle(P(.34, .50, .66, .80), 8, fill=WHITE)
    d.rounded_rectangle(P(.32, .10, .68, .30), 10, fill=(255, 140, 180)); circ(d, .5, .65, .07, (255, 140, 180))
def draw_pack(d, c):
    d.rounded_rectangle(P(.16, .22, .84, .84), 18, fill=(255, 190, 215)); d.rounded_rectangle(P(.16, .22, .84, .40), 18, fill=(255, 150, 190))
    for x in (.22, .78): d.line(P(x, .22, x, .84), fill=(235, 130, 170), width=5)
    poly(d, [(.5, .64), (.40, .52), (.46, .46), (.5, .52), (.54, .46), (.60, .52)], WHITE)
HELD_DRAW = {"heating_pad": draw_pad, "handbag_pink": lambda d, c: draw_bag(d, c), "handbag_black": lambda d, c: draw_bag(d, c), "tote_bag": lambda d, c: draw_bag(d, c, True),
             "parasol": draw_parasol, "fan": draw_fan, "hand_mirror": draw_mirror, "magic_wand": draw_wand, "plush_bear": draw_bear, "plush_bunny": draw_bunny,
             "bouquet": draw_bouquet, "lipstick": draw_lipstick, "perfume": draw_perfume, "hairbrush": draw_brush, "mirror": draw_mirror}
TREAT_DRAW = {"pill": draw_pill, "vitamins": draw_vitamins, "cup": draw_cup, "mug": draw_mug, "cupcake": draw_cupcake, "macaron": draw_macaron, "donut": draw_donut, "cake": draw_cake,
              "cookie": draw_cookie, "cotton": draw_cotton, "icecream": draw_icecream, "pancakes": draw_pancakes, "apple": draw_apple}

def cushion_tex(path, c, seed):
    S_ = 32; rng = np.random.default_rng(seed)
    Y, X = np.mgrid[0:S_, 0:S_]
    base = np.array(c, float)[None, None, :] * np.ones((S_, S_, 1))
    stitch = (((X + Y) % 8 == 0) | (((X - Y) % 8) == 0))
    v = .97 + .05 * rng.random((S_, S_))
    col = base * v[..., None]
    col[stitch] *= .86
    # coussinage : plus clair au centre de chaque losange
    cx = ((X % 8) - 3.5); cy = ((Y % 8) - 3.5); col *= (1.06 - .012 * (cx ** 2 + cy ** 2) ** .5)[..., None]
    for bx in range(0, S_, 8):
        for by in range(0, S_, 8):
            for dx in (0, 1):
                for dy in (0, 1): col[(by + dy) % S_, (bx + dx) % S_] = np.array(c) * .62
    edge = (X == 0) | (Y == 0) | (X == S_ - 1) | (Y == S_ - 1)
    col[edge] *= .88
    os.makedirs(os.path.dirname(path), exist_ok=True)
    Image.fromarray(np.clip(col, 0, 255).astype(np.uint8), "RGB").save(path)

# ------------------------------------------------------------------ génération
def run(ctx):
    w, ASSETS, DATA, MOD = ctx["w"], ctx["ASSETS"], ctx["DATA"], ctx["MOD"]
    lf, le, EFFECTS, build_recipe = ctx["lang_fr"], ctx["lang_en"], ctx["EFFECTS"], ctx["build_recipe"]
    out = {"hair": [], "held": [], "treats": [], "cushions": []}
    def item_assets(iid, tex_name=None, parent_block=False):
        w(f"{ASSETS}/items/{iid}.json", {"model": {"type": "minecraft:model", "model": f"{MOD}:{'block' if parent_block else 'item'}/{tex_name or iid}"}})
        if not parent_block:
            w(f"{ASSETS}/models/item/{tex_name or iid}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{MOD}:item/{tex_name or iid}"}})

    # coiffures
    for si, (sid, sfr, sen) in enumerate(HAIR_STYLES):
        lf[f"girlmod.hairstyle.{sid}"] = sfr; le[f"girlmod.hairstyle.{sid}"] = sen
        for ci, (cid, cfr, cen, rgb) in enumerate(HAIR_COLORS):
            iid = f"hair_{sid}_{cid}"; seed = si * 100 + ci
            _hp = f"{ASSETS}/textures/entity/equipment/humanoid/{iid}.png"
            if not (os.environ.get('RESUME') == '1' and os.path.exists(_hp)):
                hair_tex(_hp, sid, rgb, seed)
                hair_icon(f"{ASSETS}/textures/item/{iid}.png", sid, rgb, seed)
            w(f"{ASSETS}/equipment/{iid}.json", {"layers": {"humanoid": [{"texture": f"{MOD}:{iid}"}]}})
            item_assets(iid)
            lf[f"item.{MOD}.{iid}"] = f"Cheveux {sfr} · {cfr}"; le[f"item.{MOD}.{iid}"] = f"{sen} Hair · {cen}"
            out["hair"].append({"id": iid})
    for cid, cfr, cen, rgb in HAIR_COLORS:
        lf[f"girlmod.haircolor.{cid}"] = cfr; le[f"girlmod.haircolor.{cid}"] = cen

    # accessoires à tenir
    for hid, fr, en, col, wool, effs in HELD:
        finish_im, dd = canvas(); HELD_DRAW[hid](dd, col); finish(finish_im, f"{ASSETS}/textures/item/{hid}.png")
        item_assets(hid)
        recipe, _ = build_recipe(hid, wool, 2, effs, None)
        w(f"{DATA}/recipe/{hid}.json", recipe)
        lf[f"item.{MOD}.{hid}"] = fr; le[f"item.{MOD}.{hid}"] = en
        out["held"].append({"id": hid, "effects": [{"id": e, "amp": a} for e, a in effs]})

    # miroir de poche (ouvre le menu)
    im, dd = canvas(); draw_mirror(dd, (255, 140, 190)); finish(im, f"{ASSETS}/textures/item/mirror.png"); item_assets("mirror")
    w(f"{DATA}/recipe/mirror.json", {"type": "minecraft:crafting_shaped", "category": "equipment", "pattern": [" G ", "GPG", " S "],
       "key": {"G": "minecraft:gold_ingot", "P": "minecraft:glass_pane", "S": "minecraft:stick"}, "result": {"id": f"{MOD}:mirror", "count": 1}})
    lf[f"item.{MOD}.mirror"] = "Miroir de poche"; le[f"item.{MOD}.mirror"] = "Pocket Mirror"

    # objets divers
    out["misc"] = []
    im, dd = canvas(); draw_pack(dd, None); finish(im, f"{ASSETS}/textures/item/hygiene_pack.png"); item_assets("hygiene_pack")
    w(f"{DATA}/recipe/hygiene_pack.json", {"type": "minecraft:crafting_shapeless", "category": "misc",
       "ingredients": ["minecraft:white_wool", "minecraft:paper", "minecraft:paper"], "result": {"id": f"{MOD}:hygiene_pack", "count": 4}})
    lf[f"item.{MOD}.hygiene_pack"] = "Protections hygiéniques"; le[f"item.{MOD}.hygiene_pack"] = "Hygiene Pads"
    out["misc"].append({"id": "hygiene_pack"})

    # bague de mariage
    im, dd = canvas(); draw_ring(dd, None); finish(im, f"{ASSETS}/textures/item/ring.png"); item_assets("ring")
    w(f"{DATA}/recipe/ring.json", {"type": "minecraft:crafting_shaped", "category": "equipment", "pattern": ["GGG", "G G", "GDG"],
       "key": {"G": "minecraft:gold_ingot", "D": "minecraft:diamond"}, "result": {"id": f"{MOD}:ring", "count": 1}})
    lf[f"item.{MOD}.ring"] = "Bague de fiançailles"; le[f"item.{MOD}.ring"] = "Engagement Ring"

    # gourmandises
    for tid, fr, en, drink, nut, sat, effs, base, col, shape in TREATS:
        im, dd = canvas(); TREAT_DRAW[shape](dd, col); finish(im, f"{ASSETS}/textures/item/{tid}.png"); item_assets(tid)
        recipe, _ = build_recipe(tid, None, 0, [(e, a) for e, a, s in effs], None, base_ing=base)
        w(f"{DATA}/recipe/{tid}.json", recipe)
        lf[f"item.{MOD}.{tid}"] = fr; le[f"item.{MOD}.{tid}"] = en
        out["treats"].append({"id": tid, "drink": drink, "nutrition": nut, "saturation": sat,
                              "effects": [{"id": e, "amp": a, "seconds": s} for e, a, s in effs]})

    # coussins (blocs décoratifs)
    for cid, cfr, cen, rgb, wool in CUSHIONS:
        bid = f"cushion_{cid}"
        cushion_tex(f"{ASSETS}/textures/block/{bid}.png", rgb, hash(cid) & 0xffff)
        w(f"{ASSETS}/blockstates/{bid}.json", {"variants": {"": {"model": f"{MOD}:block/{bid}"}}})
        w(f"{ASSETS}/models/block/{bid}.json", {"parent": "minecraft:block/cube_all", "textures": {"all": f"{MOD}:block/{bid}"}})
        item_assets(bid, bid, parent_block=True)
        w(f"{DATA}/loot_table/blocks/{bid}.json", {"type": "minecraft:block", "pools": [{"rolls": 1, "entries": [{"type": "minecraft:item", "name": f"{MOD}:{bid}"}],
            "conditions": [{"condition": "minecraft:survives_explosion"}]}]})
        w(f"{DATA}/recipe/{bid}.json", {"type": "minecraft:crafting_shaped", "category": "building", "pattern": ["WWW", "WFW", "WWW"],
            "key": {"W": f"minecraft:{wool}_wool", "F": "minecraft:feather"}, "result": {"id": f"{MOD}:{bid}", "count": 2}})
        lf[f"block.{MOD}.{bid}"] = f"Coussin {cfr}"; le[f"block.{MOD}.{bid}"] = f"{cen} Cushion"
        out["cushions"].append({"id": bid})
    return out
