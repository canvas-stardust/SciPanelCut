# SPDX-License-Identifier: GPL-3.0-only
"""Collect upstream QtBase attributions from the pinned, unmodified source archive."""

from pathlib import Path, PurePosixPath
from hashlib import sha256
import tarfile, json, re, posixpath

root = Path(__file__).resolve().parents[1]
expected, url = (root / "tools/upstream.sha256").read_text().splitlines()[0].split()
archive = root / "build" / url.split("/")[-1]
if sha256(archive.read_bytes()).hexdigest() != expected:
    raise ValueError("Unexpected Qt Base source archive")
texts = {}
with tarfile.open(archive, "r|xz") as tar:
    for f in tar:
        name = f.name.partition("/")[2]
        if f.isfile() and (name.startswith("src/") or name.startswith("LICENSES/")):
            if re.search(
                r"(?i)(licen[cs]e|qt_attribution.json|/copying|/ftl.txt|/copyright)", name
            ):
                if f.size < 500_000:
                    texts[name] = tar.extractfile(f).read().decode("utf8", errors="replace")
out = [
    "Qt Base 6.11.1 | upstream attributions and license texts",
    "Includes optional components. Some entries may not apply to the Windows build.",
    "Original paths refer to " + url,
    "",
]
used = set()
for path, raw in sorted(texts.items()):
    if not path.endswith("/qt_attribution.json"):
        continue
    if any(
        "/" + part + "/" in path
        for part in (
            "wayland",
            "android",
            "testlib",
            "testinternal",
            "plugins",
            "gradle",
            "wasm",
            "dbus",
            "xcb",
        )
    ):
        continue
    items = json.loads(raw, strict=False)
    for item in items if isinstance(items, list) else [items]:
        copyright = item.get("Copyright", "")
        if isinstance(copyright, list):
            copyright = "\n".join(copyright)
        out.extend(
            [
                "-" * 72,
                path,
                item["Name"],
                item.get("Homepage", ""),
                item["License"],
                item.get("LicenseId", ""),
                copyright,
            ]
        )
        if "LicenseFile" in item:
            file = posixpath.normpath(str(PurePosixPath(path).parent / item["LicenseFile"]))
            if file not in texts:
                raise KeyError(file)
            used.add(file)
            out.append("See " + file)
        for key in re.findall(r"[a-zA-Z0-9.-]+", item.get("LicenseId", "")):
            file = f"LICENSES/{key}.txt"
            if file in texts:
                used.add(file)
        out.append("")
for path in sorted(used):
    out.extend(["=" * 72, path, "", texts[path], ""])
(root / "licenses/QtBase-attributions.txt").write_text("\n".join(out), encoding="utf8")
print("Qt Base notices collected:", len(used))
