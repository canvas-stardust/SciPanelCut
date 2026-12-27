# SPDX-License-Identifier: GPL-3.0-only
# SciPanelCut contributors, 2026. Public edition, 2026-12-27.
"""Render source SVG at each Windows icon size. No screen or external fonts needed."""

from pathlib import Path
import struct
from PyQt6.QtCore import QBuffer, QIODevice, Qt
from PyQt6.QtGui import QImage, QPainter
from PyQt6.QtSvg import QSvgRenderer

root = Path(__file__).resolve().parents[1] / "assets"
renderer = QSvgRenderer(str(root / "SciPanelCut.svg"))
assert renderer.isValid()
sizes = (16, 20, 24, 32, 40, 48, 64, 96, 128, 256)
entries, payload = bytearray(), bytearray()
for size in (*sizes, 512):
    img = QImage(size * 4, size * 4, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    painter = QPainter(img)
    renderer.render(painter)
    painter.end()
    img = img.scaled(
        size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
    )
    if size == 512:
        assert img.save(str(root / "SciPanelCut.png"))
        continue
    buf = QBuffer()
    buf.open(QIODevice.OpenModeFlag.WriteOnly)
    assert img.save(buf, "PNG")
    data = bytes(buf.data())
    entries += struct.pack(
        "<BBBBHHII",
        size % 256,
        size % 256,
        0,
        0,
        1,
        32,
        len(data),
        6 + len(sizes) * 16 + len(payload),
    )
    payload += data
(root / "SciPanelCut.ico").write_bytes(struct.pack("<HHH", 0, 1, len(sizes)) + entries + payload)
