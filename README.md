# generate_bg

Générateur de fonds géométriques abstraits (bruit Simplex + formes multi-calques), au format
LinkedIn par défaut (`1200×628`). En CLI ou via une petite interface web.

| `--palette orange` | `--palette violet` | `--palette vert --vignette 0.4` | `--palette cyan` |
|---|---|---|---|
| ![orange](examples/ex_orange_s42.png) | ![violet](examples/ex_violet_s1337.png) | ![vert](examples/ex_vert_s7.png) | ![cyan](examples/ex_cyan_s2024.png) |

## Installation

```bash
pip install Pillow      # CLI
pip install flask       # en plus, pour l'interface web
```

## CLI

```bash
python generate_bg.py --palette orange --seed 42
python generate_bg.py --color "#1E90FF" --vignette 0.5 --contrast 1.3 --blur 2 --grain 0.15
python generate_bg.py --palette orange --count 20      # 20 variantes + galerie index.html
python generate_bg.py --help-fx                        # liste des effets
```

Options : `--color HEX`, `--palette NOM`, `--size WxH`, `--seed N`, `--count N`, `--layers 2-6`,
`--output PREFIX`, `--outdir DOSSIER` (défaut `backgrounds/`).

Palettes : `orange`, `bleu`, `violet`, `sombre`, `vert`, `rouge`, `rose`, `jaune`, `cyan`.

Effets (appliqués dans l'ordre des arguments, cumulables) : `blur`, `sharpen`, `contrast`,
`saturation`, `brightness`, `grain`, `vignette`, `pixelize`, `posterize`, `invert`, `emboss`, `edge`.

## Interface web

```bash
python app.py           # → http://localhost:5001
```

Ajuste palette, seed, calques et effets en direct avec preview, puis sauvegarde dans `backgrounds/`.
