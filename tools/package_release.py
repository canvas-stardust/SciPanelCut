# SPDX-License-Identifier: GPL-3.0-only
"""Create the portable ZIP from the frozen app and an explicit list of public files."""

from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile, ZIP_DEFLATED
from importlib.metadata import version
import sys, shutil

root = Path(__file__).resolve().parents[1]
target = root / "build/windows/SciPanelCut"
out = root / "release"
out.mkdir(exist_ok=True)
if sys.version_info[:2] != (3, 12):
    raise RuntimeError("Release profile requires Python 3.12")
for line in (root / "requirements-build.txt").read_text().splitlines():
    if line.strip():
        name, expected = line.split("==")
        if version(name) != expected:
            raise RuntimeError(f"Install {line}")
if not (target / "SciPanelCut.exe").is_file():
    raise FileNotFoundError("Build first")
files = [
    "LICENSE",
    "README.md",
    "README_EN.md",
    "THIRD_PARTY_NOTICES.md",
    "使用说明.txt",
    "CHANGELOG.md",
    "examples/Fig1.png",
    "docs/editor.png",
    "docs/BUILD.md",
    "assets/SciPanelCut.ico",
    "assets/SciPanelCut.png",
    "assets/SciPanelCut.svg",
    "src/app.py",
    "src/detect.py",
    "src/engine.py",
    "SciPanelCut.spec",
    "build.ps1",
    "requirements-build.txt",
    "tools/upstream.sha256",
    "tools/make_icon.py",
    "tools/version_info.txt",
    "tools/package_release.py",
    "tools/qt_notices.py",
    "tools/demo.py",
    "tests/test_engine.py",
    "tests/test_ui.py",
    "tests/test_archive.py",
    "licenses/LGPL-3.0.txt",
    "licenses/NumPy.txt",
    "licenses/Pillow.txt",
    "licenses/PyInstaller.txt",
    "licenses/PyQt6-sip.txt",
    "licenses/Python.txt",
    "licenses/QtBase-attributions.txt",
]
items = {}
for name in files:
    p = root / name
    if not p.is_file() or p.is_symlink():
        raise ValueError(name)
    items[name] = p
for p in sorted(target.rglob("*")):
    if not p.is_file():
        continue
    name = p.relative_to(target).as_posix()
    if name != "SciPanelCut.exe" and not name.startswith("_internal/"):
        raise ValueError(name)
    if (
        p.suffix.lower() not in (".exe", ".dll", ".pyd", ".zip", ".txt", ".md", "")
        and ".dist-info/" not in name
    ):
        raise ValueError("Unexpected runtime file " + name)
    items[name] = p
archive = out / "SciPanelCut-1.1.0-Windows-x64.zip"
with ZipFile(archive, "w", ZIP_DEFLATED, compresslevel=7) as z:
    for name, p in sorted(items.items()):
        data = p.read_bytes()
        for secret in [str(Path.home()), str(root)]:
            for enc in ("utf8", "utf-16le"):
                if secret.lower().encode(enc) in data.lower():
                    raise ValueError("Local path " + name)
        z.writestr("SciPanelCut/" + name, data)
artifacts = [archive]
for line in (root / "tools/upstream.sha256").read_text().splitlines()[:2]:
    expected, url = line.split()
    source = root / "build" / url.split("/")[-1]
    if source.is_file():
        if sha256(source.read_bytes()).hexdigest() != expected:
            raise ValueError(source.name)
        artifacts.append(Path(shutil.copyfile(source, out / source.name)))
(out / "SHA256SUMS.txt").write_text(
    "".join(f"{sha256(p.read_bytes()).hexdigest()}  {p.name}\n" for p in artifacts),
    encoding="ascii",
    newline="\n",
)
print(archive.name, archive.stat().st_size)
