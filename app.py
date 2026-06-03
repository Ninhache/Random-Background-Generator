"""
Interface web pour generate_bg.py
pip install flask
python app.py  →  http://localhost:5001
"""
from flask import Flask, request, jsonify, render_template
import base64, io, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from generate_bg import generate_background, apply_pipeline, PALETTE_BASES

app = Flask(__name__)
OUTDIR = "backgrounds"
os.makedirs(OUTDIR, exist_ok=True)


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/generate", methods=["POST"])
def generate():
    d = request.json
    w, h    = map(int, d.get("size", "1200x628").split("x"))
    color   = d.get("color") or None
    palette = d.get("palette") or None
    seed    = int(d["seed"]) if d.get("seed") is not None else None
    layers  = int(d.get("layers", 5))
    save    = bool(d.get("save", False))

    pipeline = [
        (fx["name"], float(fx["value"]) if fx.get("value") is not None else None)
        for fx in d.get("effects", [])
    ]

    img, used_seed, rng = generate_background(w, h, color, palette, seed, layers)
    img = apply_pipeline(img, pipeline, rng)

    # Preview redimensionné
    preview = img.copy()
    preview.thumbnail((960, 504))
    buf = io.BytesIO()
    preview.save(buf, "PNG")
    b64 = base64.b64encode(buf.getvalue()).decode()

    filename = None
    if save:
        label    = color.replace("#", "") if color else (palette or "custom")
        filename = f"bg_{label}_s{used_seed}.png"
        img.save(os.path.join(OUTDIR, filename), "PNG")

    return jsonify({"seed": used_seed, "preview": b64, "filename": filename})


if __name__ == "__main__":
    import webbrowser, threading
    threading.Timer(0.6, lambda: webbrowser.open("http://localhost:5001")).start()
    app.run(debug=False, port=5001, use_reloader=False)
