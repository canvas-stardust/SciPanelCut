# SPDX-License-Identifier: GPL-3.0-only
# SciPanelCut contributors, 2026. Public edition, 2026-12-27.
"""Local panel detection for white-page figures. Coordinates are half-open."""

from functools import lru_cache

from string import ascii_uppercase as ABC

import numpy as np
from PIL import Image, ImageDraw, ImageFont


def components(ink, small, large):
    """8-connected dark runs. Track only active boxes, no full label plane."""
    active = []
    for y, row in enumerate(ink):
        cuts = (np.flatnonzero(row[1:] != row[:-1]) + 1).tolist()
        if row[0]:
            cuts.insert(0, 0)
        if row[-1]:
            cuts.append(len(row))
        fresh, j = [], 0
        for x, r in zip(cuts[::2], cuts[1::2]):
            while j < len(active) and active[j][1] < x:
                j += 1
            k, group = j, None
            while k < len(active) and active[k][0] <= r:
                q = active[k][2]
                while q[4] is not None:
                    q = q[4]
                if group is None:
                    group = q
                elif group is not q:
                    q[4] = group
                    group[:3] = min(group[0], q[0]), min(group[1], q[1]), max(group[2], q[2])
                k += 1
            if group is None:
                group = [x, y, r, y, None]
            else:
                group[0], group[2], group[3] = min(x, group[0]), max(r, group[2]), y
            fresh.append((x, r, group))
        for _, _, q in active:
            if q[4] is None and q[3] < y:
                q[3] = y + 1
                if small <= y - q[1] <= large and 2 <= q[2] - q[0] < large * 1.6:
                    yield q[0], q[1], q[2], y
        active = fresh


def norm(arr):
    im = Image.fromarray(arr.astype("uint8") * 255)
    return np.asarray(im.resize((24, 28), Image.Resampling.BILINEAR), np.float32).ravel() / 255


@lru_cache(maxsize=1)
def templates():
    result = []
    for font in ["arialbd", "arial", "timesbd", "times", "calibrib", "calibri", "DejaVuSans-Bold"]:
        try:
            face = ImageFont.truetype(font + ".ttf", 90)
        except OSError:
            continue
        for char in ABC + ABC.lower():
            m = Image.new("L", (160, 160))
            ImageDraw.Draw(m).text((8, 0), char, 255, font=face)
            a = np.asarray(m)
            yy, xx = np.where(a >= 128)
            w, h = int(np.ptp(xx)) + 1, int(np.ptp(yy)) + 1
            result.append(
                (
                    char,
                    w / h,
                    h / (face.getbbox("A")[3] - face.getbbox("A")[1]),
                    norm(a[yy.min() : yy.max() + 1, xx.min() : xx.max() + 1] >= 128),
                )
            )
    if not result:
        raise ValueError("没有可用的字母匹配字体，请使用手动框选。")
    chars, ratios, heights, masks = zip(*result)
    return chars, np.array(ratios), np.array(heights), np.array(masks)


def labels(gray):
    scale = min(1, 2350 / max(gray.size))
    if scale < 1:
        gray = gray.resize(tuple(round(x * scale) for x in gray.size), Image.Resampling.LANCZOS)
    ink = np.array(gray) < 130
    H, W = ink.shape
    chars, ratios, heights, masks = templates()
    candidates = []
    for x, y, r, b in components(
        np.pad(ink, ((0, 1), (0, 0))), max(10, min(H, W) * 0.006), min(H, W) * 0.13
    ):
        w, h = r - x, b - y
        if w > h * 1.6 or w < h * 0.08:
            continue
        pad = max(2, round(0.15 * h))
        inner = ink[y:b, x:r]
        outer = ink[max(y - pad, 0) : b + pad, max(x - pad, 0) : r + pad]
        if outer.sum() - inner.sum() > 0.055 * h * h or not 0.08 < inner.mean() <= 1:
            continue
        diff = np.abs(masks - norm(inner)).mean(1) + 0.23 * np.abs(np.log((w / h) / ratios))
        for i in np.argsort(diff)[:9]:
            score, c = float(diff[i]), chars[i]
            if score > 0.205:
                break
            candidates.append((c, score, x, y, w, h, h / heights[i]))
    best, merit = [], 0
    for c, err, x, y, w, h, unit in candidates:
        if c not in "Aa" or err > 0.18 or x > W * 0.13 or y > H * 0.13:
            continue
        chain, cost = [(x, y, w, h)], err
        for char in (ABC if c == "A" else ABC.lower())[1:]:
            opts = []
            for ch, d, u, v, a, b, est in candidates:
                if ch != char or not 0.76 < est / unit < 1.29:
                    continue
                if v < chain[-1][1] - unit * 2 or (
                    abs(v - chain[-1][1]) < unit * 1.4 and u <= chain[-1][0] + unit * 1.5
                ):
                    continue
                if min(max(abs(u - p), abs(v - q)) for p, q, *_ in chain) < unit * 2.3:
                    continue
                align = min(min(abs(u - p), abs(v - q)) for p, q, *_ in chain) / unit
                val = d + 0.35 * abs(est / unit - 1) + 0.018 * min(3, align)
                if val < 0.248:
                    opts.append((val, u, v, a, b))
            if not opts:
                break
            val, u, v, a, b = min(opts)
            chain.append((u, v, a, b))
            cost += val
        quality = len(chain) - cost * 2 + unit / min(W, H) * 3
        if len(chain) >= 2 and quality > merit:
            best, merit = chain, quality
    return [tuple(round(v / scale) for v in q) for q in best]


def grayscale(im):
    if "A" in im.getbands() or "transparency" in im.info:
        rgba = im.convert("RGBA")
        bg = Image.new("RGB", im.size, "white")
        bg.paste(rgba, mask=rgba.getchannel("A"))
        return bg.convert("L")
    return im.convert("L")


def split(gray, anchors):
    """Choose a slicing tree by whitespace, label alignment and proximity.
    A stepped horizontal boundary can preserve a protruding title."""
    a = np.asarray(gray)
    H, W = a.shape
    unit = int(np.median([p[3] for p in anchors]))
    result = {}

    def recurse(group, bounds, holes):
        l, t, r, b = bounds
        if len(group) == 1:
            key = group[0]
            clips = [
                [max(l, x), max(t, y), min(r, u), min(b, v)]
                for x, y, u, v in holes
                if x < r and u > l and y < b and v > t
            ]
            # If a notch only borders blank space, use an ordinary rectangle.
            if len(clips) == 1:
                x, y, u, v = clips[0]
                if x == l and v == b and a[y:b, u:r].min(initial=255) == 255:
                    bounds = [l, t, r, y]
                    clips = []
            result[key] = dict(label=ABC[key], box=list(bounds), exclude=clips)
            return
        opts = []
        for axis in [1, 0]:
            seq = sorted(group, key=lambda i: anchors[i][axis])
            lo, hi = bounds[axis], bounds[axis + 2]
            mat = a[t:b, l:r]
            if axis == 0:
                mat = mat.T
            for j in range(1, len(seq)):
                left, right = seq[:j], seq[j:]
                pos = anchors[right[0]][axis]
                prev = anchors[left[-1]][axis]
                if pos - prev < 1.7 * unit or hi - pos < unit:
                    continue
                local = pos - lo
                radius = max(4, round(unit * 0.68))
                band = mat[local - radius : local + 1]
                blank = np.flatnonzero(band.min(1) == 255)
                cost, step = 0, None
                if len(blank) and blank[-1] >= radius - unit * 0.58:
                    last = int(blank[-1])
                    first = last
                    while first and band[first - 1].min() == 255:
                        first -= 1
                    cut = pos - radius + (first + last + 1) // 2
                    cost = (radius - last) * 1.1 / unit + 0.12 / (last - first + 1)
                else:
                    near = mat[local - 2 : local + 2] < 250
                    cross = int((near[:2].any(0) & near[2:].any(0)).sum())
                    cut = pos
                    cost = 0.25 + min(3, cross / unit * 3)
                    # A letter on the left can start slightly above a title on the right.
                    if axis == 1 and cross and anchors[right[0]][0] - l < unit * 1.6:
                        mid = anchors[right[0]][0] - l + 2 * unit
                        slab = mat[local - radius // 2 : local + radius]
                        if (
                            mid < mat.shape[1]
                            and slab[:, mid].min() == 255
                            and slab[: radius // 2, :mid].min() == 255
                        ):
                            after = np.flatnonzero(slab[radius // 2 :, mid:].min(1) == 255)
                            if len(after):
                                upper = pos - radius // 3
                                lower = pos + int(after[0]) + 1
                                if np.all(mat[upper - lo : lower - lo, mid - 1 : mid + 2] == 255):
                                    step = (l + mid, upper, lower)
                                    cost = 0.35
                align = sum(anchors[i][axis] - pos < unit * 1.8 for i in right)
                start = sum(anchors[i][axis] - lo < unit * 2 for i in left)
                score = cost + (1 - align / len(right)) * 0.24 + (1 - start / len(left)) * 0.16
                score -= 0.06 * min(align, start) + 0.04 * min(j, len(seq) - j)
                corner = min(
                    anchors[i][1 - axis] for i in right if anchors[i][axis] - pos < unit * 1.8
                )
                score += min(1.2, max(0, (corner - bounds[1 - axis]) / unit - 2.5) * 0.15)
                opts.append((score, axis, cut, left, right, step))
        if not opts:
            raise ValueError("标记太近，请手动框选。")
        _, axis, cut, left, right, step = min(opts, key=lambda q: q[0])
        first, second = list(bounds), list(bounds)
        first[axis + 2] = second[axis] = cut
        h1, h2 = list(holes), list(holes)
        if step:
            x, upper, lower = step
            first[3], second[1] = lower, upper
            h1.append((l, upper, x, lower))
            h2.append((x, upper, r, lower))
        recurse(left, first, h1)
        recurse(right, second, h2)

    recurse(list(range(len(anchors))), (0, 0, W, H), [])
    return [result[k] for k in sorted(result)]


def suggest(im):
    g = grayscale(im)
    marks = labels(g)
    return recover_titles(g, split(g, marks), marks) if marks else []


def recover_titles(gray, panels, marks):
    """Restore short centered x-axis titles beside the next row's letter."""
    a = np.asarray(gray)
    for lower, mark in zip(panels, marks):
        l, t, r, b = lower["box"]
        h = mark[3]
        if lower["exclude"] or t < h * 3 or b - t < 4 * h or r - l < 6 * h:
            continue
        for upper in panels:
            x, y, u, v = upper["box"]
            if v != t or upper["exclude"] or abs(l - x) > 2 * h or abs(r - u) > 2 * h:
                continue
            base = (a[t - 2 * h : t - h // 2, x:u] < 220).sum(1)
            if base.max() < 0.52 * (u - x):
                continue
            offset = max(l, x) + 2 * h
            slab = a[t : t + 2 * h, offset : min(u, r)]
            yy, xx = np.where(slab < 255)
            if not len(xx):
                continue
            start, end = int(xx.min()) + offset, int(xx.max()) + offset + 1
            tail = int(yy.max()) + t + 1
            if (
                start < x + 0.23 * (u - x)
                or end > x + 0.86 * (u - x)
                or not 0.40 < ((start + end) / 2 - x) / (u - x) < 0.70
                or tail > t + 1.55 * h
                or yy.min() > 0.8 * h
                or end - start < h
            ):
                continue
            stop = tail + h // 5
            edge = max(x, l) + 2 * h
            if (
                a[t:stop, edge:start].min(initial=255) < 255
                or a[t:stop, end:u].min(initial=255) < 255
            ):
                continue
            upper["box"][3] = stop
            upper["exclude"] = [[x, t, edge, stop]]
            lower["exclude"] = [[edge, t, min(r, u), stop]]
            break
    return panels
