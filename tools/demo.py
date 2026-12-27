# SPDX-License-Identifier: GPL-3.0-only
"""Generate a fictional figure to test label detection. No measurements."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from math import exp, cos

root = Path(__file__).resolve().parents[1]
img = Image.new("RGB", (1600, 1190), "white")
d = ImageDraw.Draw(img)
dark, blue, teal, coral = "#18374d", "#346ca8", "#078778", "#df704d"


def text(x, y, s, size=24, bold=False, anchor="mm", color=dark):
    f = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
    d.text((x, y), s, font=f, fill=color, anchor=anchor)


for i in range(4):
    x, y = i % 2 * 800, i // 2 * 595
    text(x + 26, y + 20, "ABCD"[i], 56, True, "lt", "black")
    text(
        x + 103,
        y + 44,
        ("Step response", "Relative intensity", "Oscillation", "Signal distribution")[i],
        31,
        True,
        "lm",
    )
    text(x + 745, y + 45, "SIMULATED", 18, True, "rm", teal)
    l, r, t, b = x + 105, x + 746, y + 110, y + 488
    for k in range(5):
        v = b - (b - t) * k / 4
        d.line((l, v, r, v), "#dce8eb", 2)
        text(l - 20, v, f"{k / 4:.2f}", 22, anchor="rm")
    d.line([(l, t), (l, b), (r, b)], dark, 3)
    if i == 1:
        for j in range(5):
            u = l + (j + 0.5) * (r - l) / 5
            for shift, value, color in [
                (-20, [0.2, 0.38, 0.54, 0.64, 0.8][j], teal),
                (20, [0.16, 0.23, 0.37, 0.44, 0.59][j], blue),
            ]:
                d.rectangle((u + shift - 17, b - (b - t) * value, u + shift + 17, b - 2), color)
            text(u, b + 28, str(j + 1))
    else:
        for j in range(6):
            text(l + j * (r - l) / 5, b + 28, str(j * 2))
        for j, color in enumerate([teal, coral]):
            points = []
            for k in range(301):
                u = k / 300
                if i == 0:
                    f = 0.08 + (0.86 - j * 0.23) * (1 - exp(-(5 - j * 2) * u))
                if i == 2:
                    f = 0.5 + (0.43 - 0.11 * j) * cos(24 * u + j * 1.7) * exp(-1.3 * u)
                if i == 3:
                    f = 0.03 + (0.90 - j * 0.18) * exp(
                        -(((u - 0.36 - 0.25 * j) / (0.16 + j * 0.04)) ** 2)
                    )
                points.append((l + u * (r - l), b - f * (b - t)))
            d.line(points, color, 7, joint="curve")
            if i == 0:
                for u, v in points[::25]:
                    d.ellipse((u - 7, v - 7, u + 7, v + 7), fill="white", outline=color, width=4)
    text((l + r) / 2, b + 68, ("Time (s)", "Group", "Time (s)", "Amplitude (a.u.)")[i], 26)
img.save(root / "examples/Fig1.png", dpi=(600, 600))
