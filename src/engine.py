# SPDX-License-Identifier: GPL-3.0-only
# SciPanelCut contributors, 2026. Public edition, 2026-12-27.
"""SciPanelCut. Export original-resolution PNG crops and reproducible layouts."""

from pathlib import Path
from PIL import Image, ImageOps, PngImagePlugin
from detect import suggest
import json, re, struct, hashlib
from datetime import datetime

EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".webp"}


def read(path):
    with Image.open(path) as im:
        if getattr(im, "n_frames", 1) != 1:
            raise ValueError("多页或动态图请先另存单页。")
        if im.format == "PNG":
            with open(path, "rb") as fh:
                if fh.read(25)[24] > 8:
                    raise ValueError("不支持高位深 PNG，请提供 8 位排版图。")
        if im.format == "TIFF" and max(im.tag_v2.get(258, (8,))) > 8:
            raise ValueError("不支持高位深 TIFF，请提供 8 位排版图。")
        if im.mode not in ["1", "P", "L", "LA", "RGB", "RGBA"]:
            raise ValueError(f"不支持 {im.mode} 模式，请先转换为 RGB 排版图。")
        out = ImageOps.exif_transpose(im)
        if out.mode in ("1", "P") or "transparency" in out.info:
            out = out.convert("RGBA" if "transparency" in out.info else "RGB")
        if im.format == "TIFF" and 282 not in im.tag_v2:
            out.info.pop("dpi", None)
        return out


def digest(path):
    with open(path, "rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def default_prefix(path):
    stem = Path(path).stem
    m = re.search(r"(?i)(?:fig(?:ure)?[. _-]*)?(s?\d+)", stem)
    return m[1].upper() if m else "1"


def validate(parts, size):
    if not parts:
        raise ValueError("请先识别或画框。")
    seen = set()
    for p in parts:
        label = p["label"]
        if not re.fullmatch("[a-zA-Z0-9_-]{1,20}", label) or label.upper() in seen:
            raise ValueError("分图标签只能用英文、数字、下划线、短横线，且不能重复。")
        seen.add(label.upper())
        for rect in [p["box"], *p["exclude"]]:
            l, t, r, b = rect
            if not all(type(i) == int for i in rect) or not (
                0 <= l < r <= size[0] and 0 <= t < b <= size[1]
            ):
                raise ValueError("坐标超出图片范围。")
        l, t, r, b = p["box"]
        for x, y, u, v in p["exclude"]:
            if not (l <= x < u <= r and t <= y < v <= b):
                raise ValueError("排除区超出分图。")


def save_layout(file, size, parts, **meta):
    validate(parts, size)
    data = dict(format="SciPanelCut/1", size=size, panels=parts, **meta)
    Path(file).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def load_layout(file, size):
    data = json.loads(Path(file).read_text(encoding="utf-8-sig"))
    if data["format"] not in ("SciPanelCut/1", "PanelCut/1"):
        raise ValueError("请选择 SciPanelCut 模板。")
    w, h = data["size"]
    parts = data["panels"]
    validate(parts, (w, h))
    for p in parts:
        for rect in [p["box"], *p["exclude"]]:
            rect[:] = [round(q * s / n) for q, s, n in zip(rect, size * 2, (w, h) * 2)]
    validate(parts, size)
    return parts


def crop(im, part, pad=0):
    l, t, r, b = part["box"]
    out = im.crop((l, t, r, b))
    for x, y, u, v in part["exclude"]:
        out.paste("white", (x - l, y - t, u - l, v - t))
    return ImageOps.expand(out, pad, "white") if pad else out


def metadata(im):
    info = im.info
    settings = {k: info[k] for k in ("dpi", "icc_profile") if info.get(k)}
    chunks = PngImagePlugin.PngInfo()
    if "srgb" in info and not info.get("icc_profile"):
        chunks.add(b"sRGB", bytes([info["srgb"]]))
    for k, tag in [("chromaticity", b"cHRM"), ("gamma", b"gAMA")]:
        if k in info:
            vals = info[k] if k == "chromaticity" else (info[k],)
            chunks.add(tag, struct.pack(">" + "I" * len(vals), *(round(x * 100000) for x in vals)))
    return dict(pnginfo=chunks, **settings)


def make_folder(base, name):
    for i in range(1, 10000):
        folder = Path(base) / (name if i == 1 else f"{name}_{i}")
        try:
            folder.mkdir(parents=True)
            return folder
        except FileExistsError:
            pass
    raise ValueError("同名目录过多。")


def export(job, root, pad=12):
    path, parts, prefix = job["path"], job["parts"], job["prefix"]
    if not re.fullmatch("[a-zA-Z0-9_-]{1,24}", prefix):
        raise ValueError("图号请使用英文、数字、短横线或下划线。")
    if digest(path) != job["hash"]:
        raise ValueError("源图已更新，请重新打开后确认。")
    im = read(path)
    validate(parts, im.size)
    if not 0 <= pad <= 200:
        raise ValueError("白边范围 0 到 200 px。")
    folder = make_folder(root, "Fig" + prefix)
    for p in parts:
        dest = folder / (prefix + p["label"] + ".png")
        if dest.is_reserved():
            raise ValueError("文件名是系统保留名，请修改图号。")
        pic = crop(im, p, pad)
        pic.save(dest, **metadata(im))
        with Image.open(dest) as verify:
            if (
                pic.size != verify.size
                or pic.mode != verify.mode
                or pic.tobytes() != verify.tobytes()
            ):
                raise ValueError(f"像素校验失败 {dest.name}")
            if "dpi" in im.info and any(
                abs(a - b) > 0.02 for a, b in zip(im.info["dpi"], verify.info["dpi"])
            ):
                raise ValueError("DPI 校验失败。")
    logs = Path(root) / "_裁剪记录"
    logs.mkdir(exist_ok=True)
    save_layout(
        logs / (folder.name + ".json"),
        im.size,
        parts,
        source=path.name,
        sha256=job["hash"],
        prefix=prefix,
        padding=pad,
        dpi=im.info.get("dpi"),
        folder=folder.name,
    )
    return folder


def new_job(path):
    path = Path(path)
    return dict(
        path=path,
        hash=digest(path),
        prefix=default_prefix(path),
        parts=[],
        undo=[],
        status="未处理",
    )


def run_batch(directory, base):
    root = make_folder(base, "分图_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
    for path in sorted(Path(directory).iterdir()):
        if path.suffix.lower() not in EXT or not path.is_file():
            continue
        job = new_job(path)
        job["parts"] = suggest(read(path))
        if job["parts"]:
            folder = export(job, root)
            print(path.name, folder.name, len(job["parts"]))
        else:
            print("未检测到连续字母，跳过", path.name)
    return root
