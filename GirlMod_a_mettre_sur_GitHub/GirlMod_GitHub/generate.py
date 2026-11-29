import json, os, zlib, struct, shutil
import anime

MOD = "girlmod"
_here = os.path.dirname(os.path.abspath(__file__))
ROOT = _here if os.path.exists(os.path.join(_here, "build.gradle")) else "girlmod_project"
RES = f"{ROOT}/src/main/resources"
ASSETS = f"{RES}/assets/{MOD}"
DATA = f"{RES}/data/{MOD}"
# on ne supprime QUE ce qui est généré (jamais le code Java ni les fichiers Gradle)
RESUME = os.environ.get("RESUME") == "1"   # RESUME=1 : on garde les textures déjà générées
for d in (f"{RES}/assets", f"{RES}/data"):
    if os.path.exists(d) and not RESUME: shutil.rmtree(d)

def w(path, content):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        f.write(content if isinstance(content, str) else json.dumps(content, ensure_ascii=False, indent=1))

def png(path, W, H, fn):
    rows = []
    for y in range(H):
        rows.append(b"\x00" + b"".join(bytes(fn(x, y)) for x in range(W)))
    def ch(t, d):
        c = struct.pack(">I", len(d)) + t + d
        return c + struct.pack(">I", zlib.crc32(t + d) & 0xffffffff)
    data = b"\x89PNG\r\n\x1a\n" + ch(b"IHDR", struct.pack(">IIBBBBB", W, H, 8, 6, 0, 0, 0)) \
        + ch(b"IDAT", zlib.compress(b"".join(rows))) + ch(b"IEND", b"")
    os.makedirs(os.path.dirname(path), exist_ok=True)
    open(path, "wb").write(data)

# ---------------- EFFETS : (nom fr, nom en, coût par niveau, ingrédient thématique, valeur ingrédient)
EFFECTS = {
 "minecraft:speed":          ("Vitesse", "Speed", 3, "minecraft:sugar", 1),
 "minecraft:jump_boost":     ("Saut", "Jump Boost", 3, "minecraft:rabbit_foot", 3),
 "minecraft:haste":          ("Célérité", "Haste", 3, "minecraft:glowstone_dust", 1),
 "minecraft:night_vision":   ("Vision nocturne", "Night Vision", 2, "minecraft:golden_carrot", 2),
 "minecraft:water_breathing":("Respiration aquatique", "Water Breathing", 3, "minecraft:pufferfish", 2),
 "minecraft:fire_resistance":("Résistance au feu", "Fire Resistance", 4, "minecraft:magma_cream", 3),
 "minecraft:resistance":     ("Résistance", "Resistance", 5, "minecraft:turtle_scute", 4),
 "minecraft:regeneration":   ("Régénération", "Regeneration", 6, "minecraft:ghast_tear", 5),
 "minecraft:strength":       ("Force", "Strength", 6, "minecraft:blaze_powder", 2),
 "minecraft:luck":           ("Chance", "Luck", 2, "minecraft:lapis_lazuli", 1),
 "minecraft:slow_falling":   ("Chute lente", "Slow Falling", 2, "minecraft:phantom_membrane", 2),
 "minecraft:dolphins_grace": ("Grâce du dauphin", "Dolphin's Grace", 3, "minecraft:prismarine_shard", 2),
 "minecraft:conduit_power":  ("Puissance de l'aqueduc", "Conduit Power", 5, "minecraft:nautilus_shell", 5),
 "minecraft:health_boost":   ("Vie bonus", "Health Boost", 4, "minecraft:glistering_melon_slice", 3),
 "girlmod:grace":            ("Grâce", "Grace", 3, "minecraft:feather", 1),
 "girlmod:charm":            ("Charme", "Charm", 2, "minecraft:pink_petals", 1),
 "girlmod:fairy_vigor":      ("Vigueur féerique", "Fairy Vigor", 4, "minecraft:amethyst_shard", 1),
 "girlmod:lightness":        ("Légèreté", "Lightness", 3, "minecraft:ender_pearl", 3),
 "girlmod:bloom":            ("Floraison", "Bloom", 5, "minecraft:honeycomb", 1),
 "girlmod:comfort":          ("Réconfort", "Comfort", 2, "minecraft:honey_bottle", 3),
}
CURRENCY = [("minecraft:netherite_ingot", 10), ("minecraft:heart_of_the_sea", 8), ("minecraft:ghast_tear", 5),
            ("minecraft:diamond", 4), ("minecraft:emerald", 3), ("minecraft:gold_ingot", 2), ("minecraft:iron_ingot", 1)]

# ---------------- STYLES
# id, fr, en, primaire, secondaire, laine, [3 effets], bonus d'ensemble (effet, amp)
STYLES = [
 ("casual","Décontracté","Casual",(80,120,190),(240,240,240),"light_blue",["minecraft:speed","minecraft:haste","minecraft:luck"],("minecraft:speed",1)),
 ("gothic","Gothique","Gothic",(30,25,40),(150,30,60),"black",["minecraft:night_vision","minecraft:strength","minecraft:resistance"],("minecraft:strength",0)),
 ("kawaii","Kawaii","Kawaii",(255,150,200),(255,255,255),"pink",["girlmod:charm","girlmod:grace","minecraft:regeneration"],("girlmod:charm",1)),
 ("sport","Sportif","Sporty",(230,80,60),(255,255,255),"red",["minecraft:speed","minecraft:jump_boost","minecraft:haste"],("minecraft:jump_boost",1)),
 ("elegant","Élégant","Elegant",(110,50,140),(230,200,90),"purple",["girlmod:charm","girlmod:grace","minecraft:luck"],("minecraft:luck",1)),
 ("royal","Royal","Royal",(240,200,60),(120,20,40),"yellow",["minecraft:health_boost","minecraft:resistance","minecraft:luck"],("minecraft:health_boost",1)),
 ("punk","Punk","Punk",(60,60,60),(120,220,60),"gray",["minecraft:strength","minecraft:haste","minecraft:fire_resistance"],("minecraft:strength",1)),
 ("cottage","Campagnard","Cottagecore",(110,170,90),(250,240,200),"green",["girlmod:bloom","minecraft:regeneration","minecraft:luck"],("girlmod:bloom",1)),
 ("mage","Mage","Mage",(50,70,170),(200,120,255),"blue",["minecraft:night_vision","girlmod:lightness","minecraft:luck"],("girlmod:fairy_vigor",1)),
 ("pirate","Pirate","Pirate",(120,80,50),(220,190,120),"brown",["minecraft:dolphins_grace","minecraft:water_breathing","minecraft:strength"],("minecraft:dolphins_grace",1)),
 ("sakura","Sakura","Sakura",(255,200,215),(190,90,120),"magenta",["girlmod:bloom","girlmod:lightness","girlmod:grace"],("girlmod:lightness",1)),
 ("aquatic","Aquatique","Aquatic",(40,170,190),(240,250,255),"cyan",["minecraft:water_breathing","minecraft:dolphins_grace","minecraft:conduit_power"],("minecraft:conduit_power",0)),
 ("fairy","Féerique","Fairy",(170,220,255),(255,240,160),"white",["girlmod:fairy_vigor","girlmod:lightness","minecraft:slow_falling"],("girlmod:lightness",2)),
 ("volcanic","Volcanique","Volcanic",(200,70,30),(40,20,20),"orange",["minecraft:fire_resistance","minecraft:strength","minecraft:haste"],("minecraft:fire_resistance",0)),
 ("glamour","Glamour","Glamour",(190,20,50),(240,215,150),"red",["girlmod:charm","minecraft:luck","minecraft:regeneration"],("girlmod:charm",2)),
 ("rock","Rock","Rock",(25,25,30),(190,195,205),"black",["minecraft:strength","minecraft:speed","minecraft:resistance"],("minecraft:strength",1)),
 ("summer","Été","Summer",(255,190,60),(255,120,140),"yellow",["minecraft:speed","minecraft:jump_boost","minecraft:luck"],("girlmod:grace",1)),
]

# id, fr, en, slot, nb laine
GARMENTS = [
 ("tshirt","T-shirt","T-shirt","chest",3),("blouse","Blouse","Blouse","chest",3),("dress","Robe","Dress","chest",4),
 ("sweater","Pull","Sweater","chest",4),("jacket","Veste","Jacket","chest",4),("swimsuit","Maillot de bain","Swimsuit","chest",2),
 ("kimono","Kimono","Kimono","chest",4),("tank","Débardeur","Tank Top","chest",2),("hoodie","Sweat à capuche","Hoodie","chest",4),
 ("crop","Brassière de sport","Sports Top","chest",2),
 ("skirt","Jupe","Skirt","legs",3),("shorts","Short","Shorts","legs",2),("pants","Pantalon","Pants","legs",3),
 ("leggings","Legging","Leggings","legs",2),("cycling","Cuissard","Bike Shorts","legs",2),
 ("boots","Bottes","Boots","feet",2),("sneakers","Baskets","Sneakers","feet",2),("ballerinas","Ballerines","Ballet Flats","feet",2),
 ("sandals","Sandales","Sandals","feet",2),
 ("ribbon","Ruban","Ribbon","head",1),("hat","Chapeau","Hat","head",2),("headband","Serre-tête","Headband","head",1),("crown","Couronne","Crown","head",2),
 ("gown","Robe de soirée","Evening Gown","chest",4),("cardigan","Cardigan","Cardigan","chest",4),("sundress","Robe d'été","Sundress","chest",3),
 ("heels","Escarpins","Heels","feet",2),("beret","Béret","Beret","head",2),("tiara","Diadème","Tiara","head",2),
]
GARMENTS = anime.GARMENTS   # catalogue de vêtements style animé (voir anime.py)
SLOT_MC = {"chest":"CHEST","legs":"LEGS","feet":"FEET","head":"HEAD"}
TIER_SUFFIX = ["", " ✦", " ✦✦"]
TIER_KEY = ["", "_rare", "_legendary"]

def effects_for(si, gi, tier):
    th = STYLES[si][6]
    order = [th[(gi + si + k) % 3] for k in range(3)]
    if tier == 0: return [(order[0], 0)]
    if tier == 1: return [(order[0], 0), (order[1], 0)]
    return [(order[0], 1), (order[1], 0), (order[2], 0)]

def power(effs): return sum(EFFECTS[e][2] * (a + 1) for e, a in effs)

def build_recipe(rid, wool, nwool, effs, prev, base_ing=None):
    ing = []
    if prev: ing.append(f"{MOD}:{prev}")
    elif base_ing: ing += list(base_ing)
    else: ing += [f"minecraft:{wool}_wool"] * nwool
    thematic = []
    val = 0
    for e, a in effs:
        thematic.append(EFFECTS[e][3]); val += EFFECTS[e][4]
    ing += thematic
    need = power(effs) - val
    slots = 9 - len(ing)
    while need > 0 and slots > 0:
        pick = next((c for c in CURRENCY if c[1] <= need), CURRENCY[-1])
        ing.append(pick[0]); need -= pick[1]; slots -= 1
    return {"type": "minecraft:crafting_shapeless", "category": "equipment", "ingredients": ing,
            "result": {"id": f"{MOD}:{rid}", "count": 1}}, max(0, need)

# ---------------- TEXTURES
def shade(c, f): return tuple(max(0, min(255, int(v * f))) for v in c)
PATTERNS = [lambda x,y: y % 4 == 0, lambda x,y: x % 4 == 0, lambda x,y: (x//2 + y//2) % 2 == 0,
            lambda x,y: x % 4 == 1 and y % 4 == 1, lambda x,y: (x + y) % 5 == 0, lambda x,y: False]
REGIONS = {"head": [(0,0,32,16)], "chest": [(16,16,40,32),(40,16,56,32)],
           "legs": [(16,16,40,32),(0,16,16,32)], "feet": [(0,28,16,32),(8,16,12,20)]}

# ---------------- GENERATION
clothes, lang_fr, lang_en = [], {}, {}
worst_gap = 0
count = 0
ASSET_INFO = []
for si, (sid, sfr, sen, prim, sec, wool, th, setb) in enumerate(STYLES):
    lang_fr[f"girlmod.style.{sid}"] = sfr; lang_en[f"girlmod.style.{sid}"] = sen
    for gi, (gid, gfr, gen, slot, nw) in enumerate(GARMENTS):
        asset = f"{sid}_{gid}"
        spc = anime.SPEC[gid]
        ASSET_INFO.append((asset, sid, gid, slot))
        _dir = 'humanoid_leggings' if slot == 'legs' else 'humanoid'
        _ep = f"{ASSETS}/textures/entity/equipment/{_dir}/{asset}.png"; _wp = f"{ASSETS}/textures/entity/equipment/wings/{asset}.png"
        _ip = f"{ASSETS}/textures/item/{asset}.png"
        if not (RESUME and os.path.exists(_ip)):
            main_img = anime.build(sid, gid); wing_img = anime.build_wings(sid, spc["wings"]) if spc["wings"] else None
            if main_img is not None:
                os.makedirs(os.path.dirname(_ep), exist_ok=True); main_img.save(_ep, optimize=True)
            if wing_img is not None:
                os.makedirs(os.path.dirname(_wp), exist_ok=True); wing_img.save(_wp, optimize=True)
            os.makedirs(os.path.dirname(_ip), exist_ok=True); anime.icon_from(main_img, wing_img, sid, gid).save(_ip, optimize=True)
        _layers = {}
        if spc["hum"]: _layers[_dir] = [{"texture": f"{MOD}:{asset}"}]
        if spc["wings"]: _layers["wings"] = [{"texture": f"{MOD}:{asset}"}]
        w(f"{ASSETS}/equipment/{asset}.json", {"layers": _layers})
        _pal = anime.PAL[sid]; _c = [(_pal[0][k] + _pal[1][k]) / 2 for k in range(3)]
        _color = (int(_c[0]) << 16) | (int(_c[1]) << 8) | int(_c[2])
        w(f"{ASSETS}/models/item/{asset}.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{MOD}:item/{asset}"}})
        prev = None
        for tier in range(3):
            rid = asset + TIER_KEY[tier]
            effs = effects_for(si, gi, tier)
            recipe, gap = build_recipe(rid, wool, nw, effs, prev)
            worst_gap = max(worst_gap, gap)
            w(f"{DATA}/recipe/{rid}.json", recipe)
            w(f"{ASSETS}/items/{rid}.json", {"model": {"type": "minecraft:model", "model": f"{MOD}:item/{asset}"}})
            lang_fr[f"item.{MOD}.{rid}"] = f"{gfr} {sfr}{TIER_SUFFIX[tier]}"
            lang_en[f"item.{MOD}.{rid}"] = f"{sen} {gen}{TIER_SUFFIX[tier]}"
            clothes.append({"id": rid, "asset": asset, "slot": slot, "tier": tier, "style": sid, "flow": spc["flow"], "color": _color,
                            "effects": [{"id": e, "amp": a} for e, a in effs]})
            prev = rid; count += 1

styles_json = [{"id": s[0], "set_bonus": {"id": s[7][0], "amp": s[7][1]}} for s in STYLES]
CLOTHES_PAYLOAD = {"styles": styles_json, "clothes": clothes}


# ---------------- GARDE-ROBE (item + recette + textes)
from PIL import Image, ImageDraw
def wardrobe_icon(path):
    N = 256; im = Image.new("RGBA", (N, N), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    wood, dark, light = (150, 100, 60), (95, 60, 35), (190, 140, 90)
    d.rounded_rectangle([40, 20, 216, 236], 10, fill=wood, outline=dark, width=7)
    d.rectangle([40, 20, 216, 44], fill=light, outline=dark, width=5)
    for x0, x1 in ((54, 124), (132, 202)):
        d.rounded_rectangle([x0, 58, x1, 214], 6, fill=(170, 118, 72), outline=dark, width=5)
        d.rounded_rectangle([x0 + 10, 70, x1 - 10, 202], 4, outline=light, width=3)
    d.ellipse([112, 128, 124, 140], fill=(235, 200, 90), outline=dark, width=2)
    d.ellipse([132, 128, 144, 140], fill=(235, 200, 90), outline=dark, width=2)
    d.rectangle([52, 226, 76, 244], fill=dark); d.rectangle([180, 226, 204, 244], fill=dark)
    # cintre rose sur la porte
    d.line([(89, 100), (89, 94)], fill=(255, 150, 200), width=4)
    d.polygon([(70, 120), (89, 104), (108, 120)], outline=(255, 150, 200))
    im = im.resize((64, 64), Image.LANCZOS); os.makedirs(os.path.dirname(path), exist_ok=True); im.save(path)
wardrobe_icon(f"{ASSETS}/textures/item/wardrobe.png")
w(f"{ASSETS}/models/item/wardrobe.json", {"parent": "minecraft:item/generated", "textures": {"layer0": f"{MOD}:item/wardrobe"}})
w(f"{ASSETS}/items/wardrobe.json", {"model": {"type": "minecraft:model", "model": f"{MOD}:item/wardrobe"}})
w(f"{DATA}/recipe/wardrobe.json", {"type": "minecraft:crafting_shaped", "category": "equipment",
   "pattern": ["PPP", "PCP", "PWP"],
   "key": {"P": "minecraft:oak_planks", "C": "minecraft:chest", "W": "minecraft:white_wool"},
   "result": {"id": f"{MOD}:wardrobe", "count": 1}})
lang_fr["item.girlmod.wardrobe"] = "Garde-robe de poche"; lang_en["item.girlmod.wardrobe"] = "Pocket Wardrobe"
lang_fr["girlmod.wardrobe"] = "Garde-robe"; lang_en["girlmod.wardrobe"] = "Wardrobe"

# ---------------- OBJETS CUTE + COIFFURES + MENU
import extras
ex = extras.run({"w": w, "ASSETS": ASSETS, "DATA": DATA, "MOD": MOD, "lang_fr": lang_fr, "lang_en": lang_en,
                 "EFFECTS": EFFECTS, "build_recipe": build_recipe})
CLOTHES_PAYLOAD.update(ex)

# ---------------- TISSU PHYSIQUE : textures des panneaux animés + configuration
from PIL import Image as _Im
CL = {}
def _save_cloth(name, img):
    os.makedirs(f"{ASSETS}/textures/cloth", exist_ok=True); img.save(f"{ASSETS}/textures/cloth/{name}.png")
    w(f"{ASSETS}/models/item/cloth/{name}.json", {"textures": {"0": f"{MOD}:cloth/{name}", "particle": f"{MOD}:cloth/{name}"},
      "elements": [{"from": [0, -8, 8], "to": [16, 8, 8], "faces": {"north": {"texture": "#0"}, "south": {"texture": "#0"}}}]})
    w(f"{ASSETS}/items/cloth/{name}.json", {"model": {"type": "minecraft:model", "model": f"{MOD}:item/cloth/{name}"}})
_S = anime.S
for (asset, sid, gid, slot) in ASSET_INFO:
    cfg = anime.CLOTH.get(gid)
    if not cfg: continue
    spc = anime.SPEC[gid]
    if cfg["kind"] == "skirt":
        img = _Im.open(f"{ASSETS}/textures/entity/equipment/humanoid_leggings/{asset}.png").crop((4 * _S, 20 * _S, 8 * _S, int((20 + 12 * spc["L"]) * _S)))
    elif cfg["kind"] == "cape":
        img = _Im.open(f"{ASSETS}/textures/entity/equipment/wings/{asset}.png").crop((24 * _S, 2 * _S, 34 * _S, 22 * _S))
    else:
        img = anime.ribbon_tex(sid)
    _save_cloth(asset, img); CL[asset] = dict(cfg, tex=f"cloth/{asset}")
_HLIM = {"long": 8, "braid": 8, "bob": 6, "short": 5, "ponytail": 6, "twintails": 5, "bun": 5}
for hh in ex["hair"]:
    hid = hh["id"]; st = hid.split("_")[1]
    if st in ("short", "bun"): continue
    img = _Im.open(f"{ASSETS}/textures/entity/equipment/humanoid/{hid}.png").crop((24 * _S, 8 * _S, 32 * _S, (8 + _HLIM[st]) * _S))
    _save_cloth(hid, img); CL[hid] = {"kind": "hair", "tex": f"cloth/{hid}", "style": st}
CLOTHES_PAYLOAD["cloth"] = CL
w(f"{RES}/clothes.json", CLOTHES_PAYLOAD)
MENU_FR = {"girlmod.menu.title": "Personnalisation", "girlmod.menu.size": "Taille : %s", "girlmod.menu.aura": "Aura : %s",
  "girlmod.menu.hair": "Coiffures", "girlmod.menu.wardrobe": "Garde-robe", "girlmod.menu.close": "Fermer", "girlmod.menu.back": "Retour",
  "girlmod.menu.take": "Prendre cette coiffure", "girlmod.menu.info": "Ton skin",
  "girlmod.menu.info1": "Pour changer ton apparence, utilise le", "girlmod.menu.info2": "créateur de personnage (fichier HTML)",
  "girlmod.menu.info3": "puis importe le skin dans le launcher.", "girlmod.menu.left": "Clic gauche : suivant", "girlmod.menu.right": "Clic droit : précédent",
  "girlmod.menu.hair_hint": "Choisis un style puis une couleur.", "girlmod.menu.style": "Style : %s", "girlmod.menu.color": "Couleur : %s",
  "girlmod.menu.size_hint": "Visible par tous les joueurs.", "girlmod.menu.hair_info": "Se porte sur la tête (slot casque).",
  "girlmod.held": "À tenir en main (main ou main secondaire)", "itemGroup.girlmod.cute": "Girl Mod : Cute & déco", "itemGroup.girlmod.hair": "Girl Mod : Coiffures",
  "girlmod.aura.0": "Aucune", "girlmod.aura.1": "Cœurs", "girlmod.aura.2": "Pétales de cerisier", "girlmod.aura.3": "Étincelles",
  "girlmod.aura.4": "Notes de musique", "girlmod.aura.5": "Runes magiques", "girlmod.aura.6": "Étoiles de joie", "girlmod.aura.7": "Flocons", "girlmod.aura.8": "Flammèches"}
MENU_EN = {"girlmod.menu.title": "Customize", "girlmod.menu.size": "Size: %s", "girlmod.menu.aura": "Aura: %s",
  "girlmod.menu.hair": "Hairstyles", "girlmod.menu.wardrobe": "Wardrobe", "girlmod.menu.close": "Close", "girlmod.menu.back": "Back",
  "girlmod.menu.take": "Take this hairstyle", "girlmod.menu.info": "Your skin",
  "girlmod.menu.info1": "To change your look, use the", "girlmod.menu.info2": "character creator (HTML file)",
  "girlmod.menu.info3": "then import the skin in the launcher.", "girlmod.menu.left": "Left click: next", "girlmod.menu.right": "Right click: previous",
  "girlmod.menu.hair_hint": "Pick a style, then a color.", "girlmod.menu.style": "Style: %s", "girlmod.menu.color": "Color: %s",
  "girlmod.menu.size_hint": "Visible to all players.", "girlmod.menu.hair_info": "Worn on the head (helmet slot).",
  "girlmod.held": "Hold in hand (main or off hand)", "itemGroup.girlmod.cute": "Girl Mod: Cute & decor", "itemGroup.girlmod.hair": "Girl Mod: Hairstyles",
  "girlmod.aura.0": "None", "girlmod.aura.1": "Hearts", "girlmod.aura.2": "Cherry petals", "girlmod.aura.3": "Sparkles",
  "girlmod.aura.4": "Music notes", "girlmod.aura.5": "Magic runes", "girlmod.aura.6": "Joy stars", "girlmod.aura.7": "Snowflakes", "girlmod.aura.8": "Embers"}
lang_fr.update(MENU_FR); lang_en.update(MENU_EN)

# effets custom : textures + lang
CUSTOM = {"grace": (255,182,227), "charm": (255,90,150), "fairy_vigor": (150,230,255), "lightness": (230,230,255), "bloom": (130,230,110), "comfort": (255,200,220)}
for n, col in CUSTOM.items():
    def fn(x, y, col=col):
        d = (x-8.5)**2 + (y-8.5)**2
        if d > 60: return (0,0,0,0)
        if d > 45: return (*shade(col,.6), 255)
        return (*(col if d > 12 else shade(col,1.25)), 255)
    png(f"{ASSETS}/textures/mob_effect/{n}.png", 18, 18, fn)
for e, (fr, en, *_ ) in EFFECTS.items():
    if e.startswith(MOD):
        lang_fr["effect." + e.replace(":", ".")] = fr; lang_en["effect." + e.replace(":", ".")] = en
for L, d in (("fr_fr", lang_fr), ("en_us", lang_en)):
    d["itemGroup.girlmod.clothes"] = "Girl Mod : Vêtements" if L=="fr_fr" else "Girl Mod: Clothing"
    d["girlmod.set_bonus"] = "Ensemble 4 pièces : %s" if L=="fr_fr" else "4-piece set: %s"
    w(f"{ASSETS}/lang/{L}.json", d)

print("Vêtements:", count, "| coiffures:", len(ex["hair"]), "| tenus:", len(ex["held"]), "| gourmandises:", len(ex["treats"]), "| coussins:", len(ex["cushions"]), "| recette: écart max de puissance non couvert:", worst_gap)
