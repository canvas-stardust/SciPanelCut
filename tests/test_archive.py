# SPDX-License-Identifier: GPL-3.0-only
"""Unpack and run the locally built Windows release on a synthetic image."""

from pathlib import Path
import json, tempfile, subprocess, sys, zipfile, hashlib
from PIL import Image

root = Path(__file__).resolve().parents[1]
archive = (
    Path(sys.argv[1]) if len(sys.argv) > 1 else root / "release/SciPanelCut-1.1.0-Windows-x64.zip"
)
with tempfile.TemporaryDirectory() as tmp:
    base = Path(tmp) / "测试路径 with spaces"
    with zipfile.ZipFile(archive) as z:
        assert z.testzip() is None
        assert all(n.startswith("SciPanelCut/") and ".." not in Path(n).parts for n in z.namelist())
        z.extractall(base)
    app = base / "SciPanelCut"
    for n in [
        "assets/SciPanelCut.ico",
        "LICENSE",
        "THIRD_PARTY_NOTICES.md",
        "src/app.py",
        "licenses/LGPL-3.0.txt",
        "_internal/PyQt6/Qt6/bin/Qt6Core.dll",
    ]:
        assert (app / n).is_file()
    assert not list(app.rglob("Qt6Pdf.dll"))
    result = base / "output"
    subprocess.run(
        [str(app / "SciPanelCut.exe"), "--batch", str(app / "examples"), str(result)],
        cwd=base,
        check=True,
        timeout=45,
        creationflags=subprocess.CREATE_NO_WINDOW,
    )
    records = list(result.rglob("*.json"))
    assert len(records) == 1
    meta = json.loads(records[0].read_text(encoding="utf8"))
    assert meta["format"] == "SciPanelCut/1"
    assert [p["label"] for p in meta["panels"]] == list("ABCD")
    src = app / "examples/Fig1.png"
    assert hashlib.sha256(src.read_bytes()).hexdigest() == meta["sha256"]
    with Image.open(src) as im:
        for p in meta["panels"]:
            original = im.crop(p["box"])
            assert not p["exclude"]
            with Image.open(records[0].parents[1] / "Fig1" / ("1" + p["label"] + ".png")) as out:
                m = meta["padding"]
                assert abs(out.info["dpi"][0] - 600) < 0.01
                assert (
                    out.crop((m, m, out.width - m, out.height - m)).tobytes() == original.tobytes()
                )
print("Release OK. 4 PNGs verified.")
