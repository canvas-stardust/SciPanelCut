# SPDX-License-Identifier: GPL-3.0-only
"""Headless UI smoke test using only a fictional sample."""

from pathlib import Path
import os, sys, tempfile
from copy import deepcopy

root = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(root / "src"))
os.environ["QT_QPA_PLATFORM"] = "offscreen"
from app import Editor, STYLE
from PyQt6.QtWidgets import QApplication, QFileDialog, QMessageBox
from PyQt6.QtGui import QFontDatabase
from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtTest import QTest

app = QApplication([])
for font in ["msyh.ttc", "msyhbd.ttc", "segoeui.ttf"]:
    QFontDatabase.addApplicationFont("C:/Windows/Fonts/" + font)
app.setStyle("Fusion")
app.setStyleSheet(STYLE)
win = Editor()
win.show()
app.processEvents()
win.add([root / "examples/Fig1.png"])
app.processEvents()
assert [p["label"] for p in win.parts] == list("ABCD")
assert not win.windowIcon().isNull()
win.select(1)
app.processEvents()
if "--screenshot" in sys.argv:
    assert win.grab().save(str(root / "docs/editor.png"))
win.resize(990, 655)
app.processEvents()
for dialog in (win.about, win.preview):
    QTimer.singleShot(120, lambda: QApplication.activeModalWidget().accept())
    dialog()
v = win.view


def gesture(coords):
    r = v.rect(coords)
    b = Qt.MouseButton.LeftButton
    QTest.mousePress(v, b, pos=r.topLeft().toPoint())
    QTest.mouseMove(v, r.bottomRight().toPoint())
    QTest.mouseRelease(v, b, pos=r.bottomRight().toPoint())


win.mode("draw")
gesture([25, 60, 640, 460])
assert len(win.parts) == 5
win.mode("exclude")
gesture([50, 85, 200, 160])
assert len(win.parts[4]["exclude"]) == 1
win.mode("edit")
old = deepcopy(win.parts)
gesture([280, 310, 365, 390])
assert win.parts != old
win.undo()
assert win.parts == old
win.delete()
assert len(win.parts) == 4
with tempfile.TemporaryDirectory() as tmp:
    QFileDialog.getExistingDirectory = lambda *args: tmp
    QMessageBox.question = lambda *args: QMessageBox.StandardButton.No
    win.output(True)
    assert len(list(Path(tmp).rglob("*.png"))) == 4
print("UI OK")
