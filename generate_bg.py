"""
Générateur de fonds géométriques — Multi-calques Perlin
=======================================================
Pipeline d'effets ordonnée : l'ordre des arguments compte,
et les effets identiques se cumulent.

pip install Pillow

Usage :
    python generate_bg.py --palette orange --seed 42
    python generate_bg.py --color "#E8640C" --blur 1 --grain 0.2 --blur 1
    python generate_bg.py --palette bleu --vignette 0.5 --contrast 1.3 --blur 2 --grain 0.15
    python generate_bg.py --help-fx   # liste des effets disponibles
"""

import random
import math
import colorsys
import sys
import os

try:
    from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops
except ImportError:
    print("Pillow requis : pip install Pillow --break-system-packages")
    exit(1)


# ── Simplex Noise ─────────────────────────────────────────────────────

class SimplexNoise:
    GRAD2 = [(1,1),(-1,1),(1,-1),(-1,-1),(1,0),(-1,0),(0,1),(0,-1)]
    F2 = 0.5 * (math.sqrt(3.0) - 1.0)
    G2 = (3.0 - math.sqrt(3.0)) / 6.0

    def __init__(self, seed=0):
        self.perm = list(range(256))
        random.Random(seed).shuffle(self.perm)
        self.perm *= 2

    def noise2(self, x, y):
        s = (x + y) * self.F2
        i, j = math.floor(x + s), math.floor(y + s)
        t = (i + j) * self.G2
        x0, y0 = x - (i - t), y - (j - t)
        i1, j1 = (1, 0) if x0 > y0 else (0, 1)
        x1, y1 = x0 - i1 + self.G2, y0 - j1 + self.G2
        x2, y2 = x0 - 1 + 2*self.G2, y0 - 1 + 2*self.G2
        ii, jj = i & 255, j & 255
        n = 0.0
        for dx, dy, di, dj in [(x0,y0,0,0),(x1,y1,i1,j1),(x2,y2,1,1)]:
            t0 = 0.5 - dx*dx - dy*dy
            if t0 > 0:
                gi = self.perm[ii+di+self.perm[jj+dj]] % 8
                n += t0**4 * (self.GRAD2[gi][0]*dx + self.GRAD2[gi][1]*dy)
        return 70.0 * n

    def fbm(self, x, y, octaves=3, persistence=0.5):
        total = mx = 0.0
        amp = freq = 1.0
        for _ in range(octaves):
            total += self.noise2(x*freq, y*freq) * amp
            mx += amp; amp *= persistence; freq *= 2
        return total / mx


# ── Couleurs ──────────────────────────────────────────────────────────

def hex_to_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

def rgb_to_hsl(r, g, b):
    h, l, s = colorsys.rgb_to_hls(r/255, g/255, b/255)
    return h*360, s, l

def hsl_to_rgb(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h/360, l, s)
    return tuple(int(max(0, min(255, c*255))) for c in (r, g, b))

def make_shades(base_rgb, n=12):
    h, s, l = rgb_to_hsl(*base_rgb)
    shades = []
    for i in range(n):
        t = i / (n - 1)
        new_l = max(0.05, min(0.93, l + (t - 0.5) * 0.6))
        new_s = max(0.05, min(1.0, s + (0.5 - t) * 0.08))
        shades.append(hsl_to_rgb(h, new_s, new_l))
    return shades

PALETTE_BASES = {
    "orange": "#E8640C", "bleu": "#1A3CA0", "violet": "#6B22A8",
    "sombre": "#3A3A45", "vert": "#0E7A50", "rouge": "#C0392B",
    "rose": "#D63384", "jaune": "#D4A017", "cyan": "#0891B2",
}


# ── Formes ────────────────────────────────────────────────────────────

def _rot(pts, cx, cy, angle):
    rad = math.radians(angle)
    c, s = math.cos(rad), math.sin(rad)
    return [(cx + x*c - y*s, cy + x*s + y*c) for x, y in pts]

def draw_rect(draw, cx, cy, size, color, angle, rng):
    w = size * rng.uniform(0.45, 1.3)
    h = size * rng.uniform(0.45, 1.3)
    pts = [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
    draw.polygon(_rot(pts, cx, cy, angle), fill=color)

def draw_square(draw, cx, cy, size, color, angle, rng):
    s = size * rng.uniform(0.5, 1.0)
    pts = [(-s/2,-s/2),(s/2,-s/2),(s/2,s/2),(-s/2,s/2)]
    draw.polygon(_rot(pts, cx, cy, angle), fill=color)

def draw_triangle(draw, cx, cy, size, color, angle, rng):
    r = size * 0.5
    pts = [(cx + r*math.cos(math.radians(angle + i*120 - 90)),
            cy + r*math.sin(math.radians(angle + i*120 - 90))) for i in range(3)]
    draw.polygon(pts, fill=color)

def draw_semicircle(draw, cx, cy, size, color, angle, rng):
    r = size * 0.45
    draw.pieslice([cx-r,cy-r,cx+r,cy+r], start=angle, end=angle+180, fill=color)

def draw_quarter(draw, cx, cy, size, color, angle, rng):
    r = size * 0.55
    draw.pieslice([cx-r,cy-r,cx+r,cy+r], start=angle, end=angle+90, fill=color)

def draw_circle(draw, cx, cy, size, color, angle, rng):
    r = size * 0.35
    draw.ellipse([cx-r,cy-r,cx+r,cy+r], fill=color)

SHAPES_DEEP = [(draw_rect, 5), (draw_square, 3), (draw_semicircle, 1)]
SHAPES_MID  = [(draw_rect, 4), (draw_square, 2), (draw_triangle, 2), (draw_semicircle, 1), (draw_quarter, 1)]
SHAPES_TOP  = [(draw_rect, 3), (draw_square, 2), (draw_triangle, 2), (draw_quarter, 2), (draw_circle, 1)]

def pick_shape(shape_weights, rng):
    total = sum(w for _, w in shape_weights)
    r = rng.uniform(0, total)
    cumul = 0
    for func, w in shape_weights:
        cumul += w
        if r <= cumul:
            return func
    return shape_weights[-1][0]


# ── Calque ────────────────────────────────────────────────────────────

class Layer:
    def __init__(self, noise, noise_freq, shape_size_range, count_factor,
                 shade_range, opacity, shapes, fill_rate=0.5):
        self.noise = noise
        self.noise_freq = noise_freq
        self.shape_size_range = shape_size_range
        self.count_factor = count_factor
        self.shade_range = shade_range
        self.opacity = opacity
        self.shapes = shapes
        self.fill_rate = fill_rate


# ── Pipeline d'effets ─────────────────────────────────────────────────

def apply_blur(img, radius, rng):
    return img.filter(ImageFilter.GaussianBlur(radius=radius))

def apply_sharpen(img, factor, rng):
    return ImageEnhance.Sharpness(img).enhance(factor)

def apply_contrast(img, factor, rng):
    return ImageEnhance.Contrast(img).enhance(factor)

def apply_saturation(img, factor, rng):
    return ImageEnhance.Color(img).enhance(factor)

def apply_brightness(img, factor, rng):
    return ImageEnhance.Brightness(img).enhance(factor)

def apply_grain(img, strength, rng):
    w, h = img.size
    grain_pixels = []
    for _ in range(w * h):
        v = int(rng.gauss(128, strength * 60))
        v = max(0, min(255, v))
        grain_pixels.append((v, v, v))
    grain = Image.new("RGB", (w, h))
    grain.putdata(grain_pixels)
    return ImageChops.add(img, grain, scale=2, offset=0)

def apply_vignette(img, strength, rng):
    w, h = img.size
    vig = Image.new("L", (w, h), 0)
    vig_draw = ImageDraw.Draw(vig)
    cx, cy = w / 2, h / 2
    max_r = math.sqrt(cx**2 + cy**2)
    steps = 80
    for i in range(steps, 0, -1):
        t = i / steps
        r = max_r * t
        bv = int(255 * (1 - (t ** 1.5) * strength))
        bv = max(0, min(255, bv))
        vig_draw.ellipse([cx-r, cy-r, cx+r, cy+r], fill=bv)
    vig_rgb = Image.merge("RGB", (vig, vig, vig))
    return ImageChops.multiply(img, vig_rgb)

def apply_pixelize(img, block_size, rng):
    """Pixelisation rétro."""
    bs = max(2, int(block_size))
    w, h = img.size
    small = img.resize((w // bs, h // bs), Image.NEAREST)
    return small.resize((w, h), Image.NEAREST)

def apply_posterize(img, levels, rng):
    """Réduit le nombre de niveaux de couleur."""
    bits = max(1, min(8, int(levels)))
    from PIL import ImageOps
    return ImageOps.posterize(img, bits)

def apply_invert(img, _unused, rng):
    from PIL import ImageOps
    return ImageOps.invert(img)

def apply_emboss(img, _unused, rng):
    return img.filter(ImageFilter.EMBOSS)

def apply_edge(img, _unused, rng):
    return img.filter(ImageFilter.FIND_EDGES)

FX_MAP = {
    "blur":       (apply_blur,       float, "Flou gaussien (rayon px). Ex: --blur 2"),
    "sharpen":    (apply_sharpen,    float, "Netteté (1=normal, 2=fort). Ex: --sharpen 1.5"),
    "contrast":   (apply_contrast,   float, "Contraste (1=normal). Ex: --contrast 1.3"),
    "saturation": (apply_saturation, float, "Saturation (1=normal, 0=N&B). Ex: --saturation 1.4"),
    "brightness": (apply_brightness, float, "Luminosité (1=normal). Ex: --brightness 0.9"),
    "grain":      (apply_grain,      float, "Grain film (0.2=subtil, 1=fort). Ex: --grain 0.3"),
    "vignette":   (apply_vignette,   float, "Vignettage (0.3=léger, 0.8=fort). Ex: --vignette 0.5"),
    "pixelize":   (apply_pixelize,   float, "Pixelisation (taille bloc px). Ex: --pixelize 4"),
    "posterize":  (apply_posterize,  float, "Postérisation (bits 1-8). Ex: --posterize 4"),
    "invert":     (apply_invert,     None,  "Inverser les couleurs. Ex: --invert"),
    "emboss":     (apply_emboss,     None,  "Relief / emboss. Ex: --emboss"),
    "edge":       (apply_edge,       None,  "Détection de contours. Ex: --edge"),
}


def parse_pipeline(argv):
    """
    Parse argv à la main pour capturer l'ORDRE des arguments.
    Retourne (options_dict, fx_pipeline).
    fx_pipeline = [(nom_effet, valeur), ...] dans l'ordre d'apparition.
    """
    opts = {
        "color": None, "palette": None, "size": "1200x628",
        "seed": None, "count": 1, "layers": 5, "output": "bg",
        "outdir": "backgrounds",
    }
    pipeline = []
    i = 1  # skip argv[0]

    while i < len(argv):
        arg = argv[i]

        if arg == "--help" or arg == "-h":
            print_help()
            sys.exit(0)

        if arg == "--help-fx":
            print_fx_help()
            sys.exit(0)

        # Options de génération
        if arg in ("--color", "--palette", "--size", "--output", "--outdir"):
            key = arg[2:]
            i += 1
            opts[key] = argv[i]
        elif arg == "--seed":
            i += 1
            opts["seed"] = int(argv[i])
        elif arg == "--count":
            i += 1
            opts["count"] = int(argv[i])
        elif arg == "--layers":
            i += 1
            opts["layers"] = int(argv[i])

        # Effets (pipeline ordonné)
        elif arg.startswith("--") and arg[2:] in FX_MAP:
            fx_name = arg[2:]
            func, val_type, _ = FX_MAP[fx_name]
            if val_type is not None:
                i += 1
                val = val_type(argv[i])
            else:
                val = None
            pipeline.append((fx_name, val))
        else:
            print(f"Argument inconnu : {arg}")
            print("Utilisez --help ou --help-fx")
            sys.exit(1)

        i += 1

    return opts, pipeline


def print_help():
    print("""
Générateur de fonds géométriques — Multi-calques Perlin

Options de génération :
  --color HEX        Couleur hex de base, ex: "#E8640C"
  --palette NOM      Palette prédéfinie : """ + ", ".join(PALETTE_BASES.keys()) + """
  --size WxH         Dimensions (défaut: 1200x628)
  --seed N           Seed reproductible
  --count N          Nombre de variantes
  --layers N         Calques (2-6, défaut: 5)
  --output PREFIX    Préfixe fichier (défaut: bg)
  --outdir DOSSIER   Dossier de sortie (défaut: backgrounds/)

Effets (pipeline ordonné — l'ordre compte, les doublons se cumulent) :
  Utilisez --help-fx pour la liste complète

Exemples :
  python generate_bg.py --palette orange --seed 42
  python generate_bg.py --color "#1E90FF" --blur 1 --grain 0.2 --blur 1
  python generate_bg.py --palette bleu --vignette 0.5 --contrast 1.3 --blur 2
""")


def print_fx_help():
    print("\nEffets disponibles (pipeline ordonné) :\n")
    for name, (_, val_type, desc) in FX_MAP.items():
        takes = "VALEUR" if val_type else "(pas de valeur)"
        print(f"  --{name:12s} {takes:10s}  {desc}")
    print("""
L'ordre des arguments définit l'ordre d'application.
Un même effet peut apparaître plusieurs fois :

  --blur 1 --grain 0.3 --blur 1
  → flou, puis grain, puis re-flou (le grain est adouci)

  --grain 0.3 --blur 1.5
  → grain puis flou (grain fondu)

  --blur 1.5 --grain 0.3
  → flou puis grain (grain net par-dessus)
""")


# ── Génération ────────────────────────────────────────────────────────

def generate_background(width, height, base_color, palette_name, seed, num_layers):
    if seed is None:
        seed = random.randint(0, 999999)
    rng = random.Random(seed)

    if base_color:
        base_rgb = hex_to_rgb(base_color)
    elif palette_name and palette_name in PALETTE_BASES:
        base_rgb = hex_to_rgb(PALETTE_BASES[palette_name])
    else:
        base_rgb = hex_to_rgb(PALETTE_BASES["orange"])

    shades = make_shades(base_rgb, 12)
    bg_color = shades[5]
    min_dim = min(width, height)

    layer_configs = [
        {"noise_freq": 0.0006, "size_range": (0.30, 0.65), "count_factor": 0.5,
         "shade_range": (3, 7), "opacity": 0.85, "shapes": SHAPES_DEEP, "fill_rate": 0.7},
        {"noise_freq": 0.0009, "size_range": (0.18, 0.40), "count_factor": 0.9,
         "shade_range": (2, 8), "opacity": 0.75, "shapes": SHAPES_DEEP, "fill_rate": 0.55},
        {"noise_freq": 0.0013, "size_range": (0.10, 0.25), "count_factor": 1.4,
         "shade_range": (1, 9), "opacity": 0.7, "shapes": SHAPES_MID, "fill_rate": 0.45},
        {"noise_freq": 0.0018, "size_range": (0.06, 0.16), "count_factor": 1.8,
         "shade_range": (0, 10), "opacity": 0.65, "shapes": SHAPES_MID, "fill_rate": 0.40},
        {"noise_freq": 0.0025, "size_range": (0.03, 0.10), "count_factor": 2.0,
         "shade_range": (0, 11), "opacity": 0.6, "shapes": SHAPES_TOP, "fill_rate": 0.35},
        {"noise_freq": 0.003, "size_range": (0.02, 0.06), "count_factor": 2.5,
         "shade_range": (0, 11), "opacity": 0.55, "shapes": SHAPES_TOP, "fill_rate": 0.25},
    ]

    configs = layer_configs[:num_layers]
    layers = []
    for i, cfg in enumerate(configs):
        noise = SimplexNoise(seed + i * 100)
        layers.append(Layer(
            noise=noise, noise_freq=cfg["noise_freq"],
            shape_size_range=cfg["size_range"], count_factor=cfg["count_factor"],
            shade_range=cfg["shade_range"], opacity=cfg["opacity"],
            shapes=cfg["shapes"], fill_rate=cfg["fill_rate"],
        ))

    img = Image.new("RGB", (width, height), bg_color)

    for layer in layers:
        layer_img = Image.new("RGBA", (width, height), (0, 0, 0, 0))
        layer_draw = ImageDraw.Draw(layer_img)
        avg_size = min_dim * sum(layer.shape_size_range) / 2
        cell = max(20, int(avg_size * 0.8))
        cols = width // cell + 3
        rows = height // cell + 3

        for row in range(-1, rows):
            for col in range(-1, cols):
                cx = col * cell + rng.uniform(-cell*0.5, cell*0.5)
                cy = row * cell + rng.uniform(-cell*0.5, cell*0.5)

                n = (layer.noise.fbm(cx*layer.noise_freq, cy*layer.noise_freq) + 1) / 2
                if n < (1 - layer.fill_rate):
                    continue

                size_t = (layer.noise.fbm(cx*layer.noise_freq*1.5, cy*layer.noise_freq*1.5) + 1) / 2
                s_min, s_max = layer.shape_size_range
                size = min_dim * (s_min + size_t * (s_max - s_min))

                shade_n = (layer.noise.fbm(cx*layer.noise_freq*0.6, cy*layer.noise_freq*0.6) + 1) / 2
                lo, hi = layer.shade_range
                shade_idx = max(lo, min(hi, int(lo + shade_n * (hi - lo))))
                if shade_idx >= len(shades):
                    shade_idx = len(shades) - 1
                color = shades[shade_idx]

                alpha = int(layer.opacity * 255)
                color_a = color + (alpha,)

                angle_n = layer.noise.fbm(cx*layer.noise_freq*0.8, cy*layer.noise_freq*0.8)
                angle = round(angle_n * 180 / 45) * 45

                func = pick_shape(layer.shapes, rng)
                func(layer_draw, cx, cy, size, color_a, angle, rng)

        img = Image.alpha_composite(img.convert("RGBA"), layer_img).convert("RGB")

    return img, seed, rng


def apply_pipeline(img, pipeline, rng):
    """Applique les effets dans l'ordre donné."""
    for fx_name, val in pipeline:
        func, _, _ = FX_MAP[fx_name]
        img = func(img, val, rng)
    return img


# ── CLI ───────────────────────────────────────────────────────────────

def write_gallery(outdir, filenames, w, h):
    """Génère un fichier index.html pour visualiser les images."""
    items = "\n".join(
        f'    <div class="card"><img src="{os.path.basename(fn)}" loading="lazy"><p>{os.path.basename(fn)}</p></div>'
        for fn in filenames
    )
    html = f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="UTF-8">
<title>Backgrounds — {len(filenames)} images</title>
<style>
  body {{ margin: 0; background: #111; color: #eee; font-family: sans-serif; }}
  h1 {{ padding: 1rem 1.5rem; font-size: 1.1rem; opacity: .7; }}
  .grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(360px, 1fr)); gap: 12px; padding: 0 1rem 2rem; }}
  .card img {{ width: 100%; border-radius: 6px; display: block; }}
  .card p {{ margin: 4px 0 0; font-size: 0.72rem; opacity: .5; word-break: break-all; }}
</style>
</head>
<body>
<h1>🖼 {len(filenames)} image(s) · {w}×{h}</h1>
<div class="grid">
{items}
</div>
</body>
</html>"""
    index_path = os.path.join(outdir, "index.html")
    with open(index_path, "w", encoding="utf-8") as f:
        f.write(html)
    return index_path


def main():
    opts, pipeline = parse_pipeline(sys.argv)
    w, h = map(int, opts["size"].split("x"))
    label = opts["color"].replace("#","") if opts["color"] else (opts["palette"] or "orange")

    outdir = opts["outdir"]
    os.makedirs(outdir, exist_ok=True)

    # Résumé pipeline
    if pipeline:
        fx_str = " → ".join(
            f"{name}({val})" if val is not None else name
            for name, val in pipeline
        )
        print(f"Pipeline : {fx_str}")

    generated = []
    for i in range(opts["count"]):
        s = (opts["seed"] + i) if opts["seed"] is not None else None
        img, used, rng = generate_background(
            w, h, opts["color"], opts["palette"], s, opts["layers"]
        )
        img = apply_pipeline(img, pipeline, rng)

        fn = os.path.join(outdir, f"{opts['output']}_{label}_s{used}.png")
        img.save(fn, "PNG")
        generated.append(fn)
        print(f"✓ {fn}  ({w}x{h}, seed={used}, {opts['layers']} calques)")

    if opts["count"] > 1:
        print(f"\n{opts['count']} images générées.")

    index = write_gallery(outdir, generated, w, h)
    print(f"🌐 Galerie : {index}")


if __name__ == "__main__":
    main()
