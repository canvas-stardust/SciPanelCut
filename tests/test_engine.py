# SPDX-License-Identifier: GPL-3.0-only
# SciPanelCut contributors, 2026. Public edition, 2026-12-27.
from pathlib import Path
import sys, tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from engine import *
from PIL import ImageDraw, ImageFont


def sample(text, font):
    img = Image.new("RGB", (1100, 800), "white")
    d = ImageDraw.Draw(img)
    for index, c in enumerate(text):
        l = index % 2 * 550
        t = index // 2 * 400
        d.text((l + 16, t + 15), c, "black", font=ImageFont.truetype(font, 45))
        d.rectangle((l + 75, t + 75, l + 512, t + 362), outline="#004699", width=3)
    return img


for letters in ["ABCD", "abcd"]:
    for font in ["arialbd.ttf", "arial.ttf", "timesbd.ttf", "calibrib.ttf"]:
        im = sample(letters, font)
        parts = suggest(im)
        print(letters, font, len(parts), [p["box"] for p in parts])
        assert len(parts) == 4
with tempfile.TemporaryDirectory() as tmp:
    tmp = Path(tmp)
    save_layout(tmp / "a.json", im.size, parts)
    assert load_layout(tmp / "a.json", im.size) == parts
    double = load_layout(tmp / "a.json", (2200, 1600))
    assert double[1]["box"] == [2 * v for v in parts[1]["box"]]
    file = tmp / "Figure S12.png"
    im.save(file, dpi=(600, 600))
    j = new_job(file)
    assert j["prefix"] == "S12"
    j["parts"] = parts
    for i in range(2):
        export(j, tmp, 0)
    assert (tmp / "FigS12_2" / "S12A.png").exists()
    file.write_bytes(b"changed")
    try:
        export(j, tmp, 0)
    except ValueError:
        pass
    else:
        raise AssertionError
    assert suggest(Image.new("RGB", (600, 500), "white")) == []
    for name in ("../x", "*", ""):
        parts[0]["label"] = name
        try:
            validate(parts, im.size)
        except ValueError:
            pass
        else:
            raise AssertionError
print("OK")
