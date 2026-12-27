# SPDX-License-Identifier: GPL-3.0-only
# SciPanelCut contributors, 2026. Public edition, 2026-12-27.
"""SciPanelCut local Windows editor."""

import os, sys
from copy import deepcopy
from pathlib import Path
from datetime import datetime
from PyQt6.QtCore import Qt, QRectF, QPointF, QUrl, QTimer, QSize
from PyQt6.QtGui import (
    QFontDatabase,
    QPainter,
    QColor,
    QPen,
    QPixmap,
    QImage,
    QDesktopServices,
    QShortcut,
    QKeySequence,
    QIcon,
    QFont,
)
from PyQt6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QLineEdit,
    QListWidget,
    QFileDialog,
    QMessageBox,
    QInputDialog,
    QSpinBox,
    QFrame,
    QDialog,
    QProgressDialog,
    QScrollArea,
)
from detect import ABC
from engine import (
    new_job,
    read,
    save_layout,
    load_layout,
    validate,
    crop,
    export,
    make_folder,
    EXT,
    suggest,
)

BASE = (
    Path(sys.executable).parent
    if getattr(sys, "frozen", False)
    else Path(__file__).resolve().parents[1]
)


def pixmap(im):
    rgba = im.convert("RGBA")
    raw = rgba.tobytes()
    return QPixmap.fromImage(
        QImage(raw, im.width, im.height, im.width * 4, QImage.Format.Format_RGBA8888)
    )


def box(layout, *widgets):
    for w in widgets:
        if isinstance(w, int):
            layout.addStretch(w)
        else:
            layout.addWidget(w)
    return layout


def row(parent, *widgets):
    layout = QHBoxLayout()
    layout.setSpacing(6)
    parent.addLayout(box(layout, *widgets))
    return layout


def btn(text, func, name="", tip=""):
    w = QPushButton(text)
    w.setObjectName(name)
    w.clicked.connect(lambda _checked=False: func())
    w.setCursor(Qt.CursorShape.PointingHandCursor)
    if tip:
        w.setToolTip(tip)
    return w


def label(text, name=""):
    w = QLabel(text)
    w.setObjectName(name)
    w.setWordWrap(name not in ("brand", "title"))
    return w


def frame(width=0):
    w = QFrame()
    if width:
        w.setFixedWidth(width)
    layout = QVBoxLayout(w)
    layout.setContentsMargins(14, 15, 14, 15)
    layout.setSpacing(10)
    return w, layout


def free_label(parts):
    used = {p["label"].upper() for p in parts}
    for i in range(len(parts) + 1):
        name = ABC[i] if i < 26 else "P" + str(i + 1)
        if name not in used:
            return name


def bounded_holes(p):
    l, t, r, b = p["box"]
    p["exclude"] = [
        [max(l, x), max(t, y), min(r, u), min(b, v)]
        for x, y, u, v in p["exclude"]
        if x < r and u > l and y < b and v > t
    ]


class Canvas(QWidget):
    def __init__(self, app):
        super().__init__()
        self.app = app
        self.setMinimumSize(310, 300)
        self.setMouseTracking(True)
        self.pic = None
        self.zoom = 1
        self.origin = QPointF()
        self.drag = None
        self.temp = None
        self.fitted = True
        self.mode = "edit"

    def fit(self):
        self.fitted = True
        if self.pic:
            self.zoom = min(
                (self.width() - 36) / self.pic.width(), (self.height() - 36) / self.pic.height()
            )
            self.origin = QPointF(
                (self.width() - self.pic.width() * self.zoom) / 2,
                (self.height() - self.pic.height() * self.zoom) / 2,
            )
        self.update()

    def resizeEvent(self, event):
        if self.fitted:
            self.fit()

    def scale_view(self, factor, pos=None):
        if not self.pic:
            return
        pos = pos or QPointF(self.width() / 2, self.height() / 2)
        z = max(0.015, min(10.0, self.zoom * factor))
        self.origin = pos - (pos - self.origin) * (z / self.zoom)
        self.zoom = z
        self.fitted = False
        self.update()

    def wheelEvent(self, e):
        self.scale_view(1.22 ** (e.angleDelta().y() / 120), e.position())

    def rect(self, coords):
        x, y, r, b = coords
        return QRectF(
            self.origin + QPointF(x, y) * self.zoom, self.origin + QPointF(r, b) * self.zoom
        )

    def paintEvent(self, e):
        p = QPainter(self)
        p.fillRect(self.rect_area(), QColor("#e7edf3"))
        if not self.pic:
            p.setPen(QColor("#203d57"))
            p.setFont(QFont("Microsoft YaHei UI", 16, 600))
            p.drawText(
                self.rect_area().adjusted(0, -46, 0, 0),
                Qt.AlignmentFlag.AlignCenter,
                "拖入论文组图或文件夹",
            )
            p.setFont(QFont("Microsoft YaHei UI", 10))
            p.setPen(QColor("#59718a"))
            p.drawText(
                self.rect_area().adjusted(0, 46, 0, 0),
                Qt.AlignmentFlag.AlignCenter,
                "PNG   /   JPG   /   TIFF   /   BMP   /   WebP",
            )
            return
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, self.zoom < 1)
        area = self.rect([0, 0, self.pic.width(), self.pic.height()])
        p.fillRect(area, QColor("white"))
        p.drawPixmap(area, self.pic, QRectF(self.pic.rect()))
        sel = self.app.selected
        parts = self.app.parts
        for i in sorted(range(len(parts)), key=lambda i: i == sel):
            part = parts[i]
            rect = self.rect(part["box"])
            active = i == sel
            color = QColor("#007e70" if active else "#3877bd")
            if active:
                p.fillRect(rect, QColor(0, 161, 141, 16))
                for cut in part["exclude"]:
                    p.fillRect(self.rect(cut), QColor(239, 100, 34, 106))
            p.setPen(QPen(color, 2.5 if active else 1.3))
            p.drawRect(rect)
            if active:
                for point in (
                    rect.topLeft(),
                    rect.topRight(),
                    rect.bottomLeft(),
                    rect.bottomRight(),
                ):
                    p.fillRect(QRectF(point.x() - 4, point.y() - 4, 8, 8), color)
            p.setFont(QFont("Segoe UI", 9, 700))
            w = p.fontMetrics().horizontalAdvance(part["label"]) + 14
            badge = QRectF(rect.right() - w - 2, rect.top() + 2, w, 20)
            p.fillRect(badge, color)
            p.setPen(QColor("white"))
            p.drawText(badge, Qt.AlignmentFlag.AlignCenter, part["label"])
        if self.temp:
            p.setPen(QPen(QColor("#d67427"), 2, Qt.PenStyle.DashLine))
            p.drawRect(self.rect(self.temp))

    def rect_area(self):
        return super().rect()

    def point(self, e):
        pt = (e.position() - self.origin) / self.zoom
        return (
            max(0, min(self.pic.width(), round(pt.x()))),
            max(0, min(self.pic.height(), round(pt.y()))),
        )

    def hit(self, pos):
        parts = self.app.parts
        order = sorted(range(len(parts)), key=lambda i: i != self.app.selected)
        for i in order:
            r = self.rect(parts[i]["box"])
            if not r.adjusted(-5, -5, 5, 5).contains(pos):
                continue
            edges = [
                k
                for k, v in enumerate([r.left(), r.top(), r.right(), r.bottom()])
                if abs((pos.y() if k % 2 else pos.x()) - v) <= 5
            ]
            if edges or r.contains(pos):
                return i, edges
        return -1, []

    def mousePressEvent(self, e):
        if not self.pic:
            return
        if e.button() != Qt.MouseButton.LeftButton:
            self.drag = ("pan", e.position(), self.origin)
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            return
        pt = self.point(e)
        if self.mode != "edit":
            if self.mode == "exclude" and self.app.selected < 0:
                return
            self.drag = (self.mode, pt, None)
            return
        i, edges = self.hit(e.position())
        self.app.select(i)
        if i >= 0:
            self.drag = ("edit", pt, (i, edges, deepcopy(self.app.parts)))

    def mouseMoveEvent(self, e):
        if not self.pic:
            return
        if not self.drag:
            i, edges = self.hit(e.position())
            C = Qt.CursorShape
            cur = C.CrossCursor if self.mode != "edit" else C.ArrowCursor
            if self.mode == "edit" and i >= 0:
                cur = C.SizeAllCursor
                if len(edges) == 1:
                    cur = C.SizeVerCursor if edges[0] % 2 else C.SizeHorCursor
                if len(edges) >= 2:
                    cur = C.SizeFDiagCursor if sum(edges) in (1, 5) else C.SizeBDiagCursor
            self.setCursor(cur)
            return
        mode, pt, data = self.drag
        if mode == "pan":
            self.origin = data + e.position() - pt
            self.fitted = False
        else:
            x, y = pt
            u, v = self.point(e)
            if mode != "edit":
                self.temp = [min(x, u), min(y, v), max(x, u), max(y, v)]
            else:
                i, edges, before = data
                p = deepcopy(before[i])
                l, t, r, b = p["box"]
                if edges:
                    if 0 in edges:
                        l = min(r - 1, u)
                    if 1 in edges:
                        t = min(b - 1, v)
                    if 2 in edges:
                        r = max(l + 1, u)
                    if 3 in edges:
                        b = max(t + 1, v)
                    p["box"] = [l, t, r, b]
                    bounded_holes(p)
                else:
                    dx = max(-l, min(self.pic.width() - r, u - x))
                    dy = max(-t, min(self.pic.height() - b, v - y))
                    for q in [p["box"], *p["exclude"]]:
                        q[:] = [val + d for val, d in zip(q, [dx, dy] * 2)]
                self.app.parts[i] = p
        self.update()

    def mouseReleaseEvent(self, e):
        if not self.drag:
            return
        mode, pt, data = self.drag
        self.drag = None
        self.unsetCursor()
        if mode == "edit" and self.app.parts != data[2]:
            self.app.commit(self.app.parts, data[0], data[2])
        if self.temp:
            l, t, r, b = self.temp
            parts = deepcopy(self.app.parts)
            i = self.app.selected
            if r - l >= 3 and b - t >= 3:
                if mode == "draw":
                    parts.append(dict(label=free_label(parts), box=self.temp, exclude=[]))
                    i = len(parts) - 1
                elif mode == "exclude" and i >= 0:
                    parts[i]["exclude"].append(self.temp)
                    bounded_holes(parts[i])
                self.app.commit(parts, i)
            self.temp = None
        self.update()


class Editor(QMainWindow):
    def __init__(self):
        super().__init__()
        self.jobs = []
        self.job = None
        self.im = None
        self.selected = -1
        self.setWindowTitle("SciPanelCut   ·   SCI 分图助手   1.1.0")
        icon = QIcon(str(BASE / "assets" / "SciPanelCut.ico"))
        self.setWindowIcon(icon)
        QApplication.setWindowIcon(icon)
        self.setAcceptDrops(True)
        self.resize(1300, 838)
        self.setMinimumSize(980, 650)
        center = QWidget()
        self.setCentralWidget(center)
        layout = QVBoxLayout(center)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(1)
        bar = QFrame()
        bar.setObjectName("top")
        header = QHBoxLayout(bar)
        header.setContentsMargins(16, 12, 16, 12)
        mark = QLabel()
        mark.setObjectName("brand")
        mark.setPixmap(icon.pixmap(QSize(34, 34), self.devicePixelRatioF()))
        box(
            header,
            mark,
            label("SciPanelCut    /    SCI 分图助手", "brand"),
            1,
            btn("打开图片", self.open_files),
            btn("添加文件夹", self.open_dir),
            btn("识别未处理图片", self.detect_all, "em"),
            btn("批量导出", lambda: self.output(True), "go"),
        )
        layout.addWidget(bar)
        body = QHBoxLayout()
        body.setSpacing(1)
        layout.addLayout(body, 1)
        left, ll = frame(216)
        self.files = QListWidget()
        self.files.currentRowChanged.connect(self.switch)
        self.files.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.files.setTextElideMode(Qt.TextElideMode.ElideMiddle)
        self.total = label("组图  ·  0", "title")
        box(ll, self.total, self.files)
        row(ll, btn("移出列表", self.remove), btn("清空", self.clear))
        ll.addSpacing(10)
        box(ll, label("裁剪模板", "title"))
        row(ll, btn("保存模板", self.save), btn("载入模板", self.load))
        box(ll, label("导出时也会保存模板。载入后请核对字母、坐标轴和比例尺。", "hint"))
        ll.addWidget(btn("关于与许可", self.about))
        mid = QVBoxLayout()
        mid.setSpacing(0)
        body.addWidget(left)
        body.addLayout(mid, 1)
        self.view = Canvas(self)
        self.info = label("等待导入", "hint")
        controls = QHBoxLayout()
        controls.setContentsMargins(10, 7, 10, 7)
        self.modes = {}
        for key, title in [("edit", "调整"), ("draw", "画框"), ("exclude", "排除")]:
            button = btn(title, lambda k=key: self.mode(k))
            self.modes[key] = button
            button.setCheckable(True)
            controls.addWidget(button)
        self.modes["edit"].setChecked(True)
        box(
            controls,
            btn("撤销", self.undo, "", "Ctrl+Z"),
            1,
            btn("−", lambda: self.view.scale_view(0.8)),
            btn("适应", self.view.fit),
            btn("＋", lambda: self.view.scale_view(1.25)),
        )
        mid.addLayout(controls)
        mid.addWidget(self.view, 1)
        self.help = label("滚轮缩放，右键拖动画布。拖动框边调整大小。", "status")
        mid.addWidget(self.help)
        right, rl = frame(252)
        body.addWidget(right)
        self.prefix = QLineEdit()
        self.prefix.setMaxLength(24)
        self.prefix.textEdited.connect(self.change_prefix)
        self.prefix.setFixedWidth(78)
        row(rl, label("图号", "title"), self.prefix, 1, btn("重新识别", self.detect_one, "em"))
        rl.addWidget(self.info)
        self.panels = QListWidget()
        self.panels.currentRowChanged.connect(self.select)
        self.panels.itemDoubleClicked.connect(lambda _: self.preview())
        self.panels.setMinimumHeight(68)
        rl.addWidget(self.panels, 1)
        row(rl, btn("改名", self.rename), btn("删除框", self.delete), btn("清除排除", self.unmask))
        self.thumb = label("选中分图可预览", "thumb")
        self.thumb.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.thumb.setFixedSize(224, 128)
        self.thumb.setCursor(Qt.CursorShape.PointingHandCursor)
        self.thumb.mousePressEvent = lambda _: self.preview()
        rl.addWidget(self.thumb)
        self.pad = QSpinBox()
        self.pad.setRange(0, 200)
        self.pad.setValue(12)
        self.pad.setSuffix(" px")
        self.pad.valueChanged.connect(lambda: self.select(self.selected))
        row(rl, label("额外白边"), 1, self.pad)
        box(
            rl, btn("放大预览", self.preview), btn("导出当前组图", lambda: self.output(False), "go")
        )
        self.shortcuts = []
        for key, func in [
            ("Ctrl+Z", self.undo),
            ("Ctrl+O", self.open_files),
            ("Esc", lambda: self.mode("edit")),
            ("Delete", self.delete),
            ("Ctrl+S", self.save),
        ]:
            sc = QShortcut(QKeySequence(key), self)
            sc.activated.connect(func)
            self.shortcuts.append(sc)

    @property
    def parts(self):
        return self.job["parts"] if self.job else []

    def mode(self, key):
        if key == "exclude" and self.selected < 0:
            key = "edit"
        for k, w in self.modes.items():
            w.setChecked(k == key)
        self.view.mode = key
        self.help.setText(
            {
                "draw": "左键拖出新框，按字母顺序命名。按 Esc 返回调整。",
                "edit": "滚轮缩放，右键平移。拖动框边调整大小，双击右侧列表预览。",
                "exclude": "在选中框内拖出橙色区域，导出时该区填白。按 Esc 返回调整。",
            }[key]
        )

    def about(self):
        box = QMessageBox(self)
        box.setWindowTitle("关于 SciPanelCut")
        box.setText("SciPanelCut 1.1.0  ·  SCI 分图助手")
        box.setInformativeText(
            "© 2026 SciPanelCut contributors. GPL-3.0-only.\n"
            "在 GPLv3 条件下可自由使用、修改和再分发。法律允许的范围内不提供担保。\n\n"
            "使用 PyQt6（GPLv3）及动态链接的 Qt 6（LGPLv3）。允许替换兼容的 Qt 库并为调试修改而进行逆向工程。\n"
            "详见 LICENSE 和 THIRD_PARTY_NOTICES.md。\n\n"
            "所有图像均在本地处理。请复核边界与排除区，不得遮盖或篡改科研数据。"
        )
        show = box.addButton("查看许可文件夹", QMessageBox.ButtonRole.ActionRole)
        box.addButton(QMessageBox.StandardButton.Close)
        box.exec()
        if box.clickedButton() == show:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(BASE)))

    def open_files(self):
        files, _ = QFileDialog.getOpenFileNames(
            self, "选择组图", "", "图片 (*.png *.jpg *.jpeg *.bmp *.tif *.tiff *.webp)"
        )
        self.add(files)

    def open_dir(self):
        folder = QFileDialog.getExistingDirectory(self, "添加文件夹")
        if folder:
            self.add([folder])

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            e.acceptProposedAction()

    def dropEvent(self, e):
        self.add([u.toLocalFile() for u in e.mimeData().urls() if u.isLocalFile()])

    def add(self, paths):
        if not paths:
            return
        start = len(self.jobs)
        old = {j["path"] for j in self.jobs}
        errors = []
        for path in map(Path, paths):
            try:
                files = sorted(path.iterdir()) if path.is_dir() else [path]
                for file in files:
                    if not file.is_file() or file.suffix.lower() not in EXT or file in old:
                        continue
                    j = new_job(file)
                    self.jobs.append(j)
                    old.add(file)
                    self.files.addItem(file.name)
            except Exception as exc:
                errors.append(str(exc))
        if len(self.jobs) > start:
            self.files.setCurrentRow(start)
            self.detect_all()
        elif not errors:
            errors.append("没有新图片。请确认文件类型和列表中已有的图片。")
        if errors:
            QMessageBox.warning(self, "导入提示", "\n".join(errors))

    def remove(self):
        i = self.files.currentRow()
        if i < 0:
            return
        self.jobs.pop(i)
        self.files.blockSignals(True)
        self.files.takeItem(i)
        self.files.blockSignals(False)
        self.switch(self.files.currentRow())

    def clear(self):
        if (
            self.jobs
            and QMessageBox.question(
                self, "清空列表", "移出所有图片及未保存的裁剪框？源文件保持不变。"
            )
            == QMessageBox.StandardButton.Yes
        ):
            self.jobs.clear()
            self.files.clear()
            self.switch(-1)

    def switch(self, i):
        self.job = self.jobs[i] if 0 <= i < len(self.jobs) else None
        self.view.pic = self.im = None
        self.view.drag = self.view.temp = None
        self.mode("edit")
        self.prefix.setText(self.job["prefix"] if self.job else "")
        self.info.setText("等待导入")
        if self.job:
            try:
                self.im = read(self.job["path"])
                self.view.pic = pixmap(self.im)
                dpi = self.im.info.get("dpi")
                self.info.setText(
                    f"{self.im.width} × {self.im.height} px    "
                    + (f"{dpi[0]:.0f} DPI" if dpi else "无 DPI 标记")
                )
            except Exception as exc:
                self.job["status"] = "读取失败"
                self.info.setText(str(exc)[:70])
        self.view.fit()
        self.refresh()

    def refresh(self, idx=0):
        self.total.setText(
            f"组图  ·  {len(self.jobs)}      分图  ·  {sum(len(j['parts']) for j in self.jobs)}"
        )
        for i, j in enumerate(self.jobs):
            it = self.files.item(i)
            it.setText(f"{j['path'].name}\n{j['status']}   {len(j['parts'])} 张")
            it.setToolTip(str(j["path"]))
        self.panels.blockSignals(True)
        self.panels.clear()
        for p in self.parts:
            l, t, r, b = p["box"]
            s = f"{self.prefix.text()}{p['label']}.png      {r - l} × {b - t}"
            if p["exclude"]:
                s += "   *"
            self.panels.addItem(s)
            self.panels.item(self.panels.count() - 1).setToolTip(
                "含排除区，点击查看橙色位置" if p["exclude"] else s
            )
        self.panels.blockSignals(False)
        self.select(min(idx, len(self.parts) - 1))

    def select(self, i):
        self.selected = i if 0 <= i < len(self.parts) else -1
        self.panels.blockSignals(True)
        self.panels.setCurrentRow(self.selected)
        self.panels.blockSignals(False)
        if self.im and self.selected >= 0:
            tile = crop(self.im, self.parts[self.selected], self.pad.value())
            tile.thumbnail((214, 120))
            self.thumb.setPixmap(pixmap(tile))
        else:
            self.thumb.setText("画框后可预览")
        self.view.update()

    def change_prefix(self, text):
        if self.job:
            self.job["prefix"] = text
            self.refresh(self.selected)

    def commit(self, parts, i=0, before=None, status="已调整"):
        if not self.job:
            return
        j = self.job
        j["undo"].append(deepcopy(before if before is not None else self.parts))
        j["undo"] = j["undo"][-60:]
        j["parts"] = parts
        j["status"] = status
        self.refresh(i)

    def undo(self):
        if self.job and self.job["undo"]:
            self.job["parts"] = self.job["undo"].pop()
            self.job["status"] = "已撤销"
            self.refresh(max(0, self.selected))

    def edit(self, action):
        if self.selected < 0:
            return
        parts = deepcopy(self.parts)
        action(parts, self.selected)
        self.commit(parts, self.selected)

    def delete(self):
        if not self.prefix.hasFocus():
            self.edit(lambda ps, i: ps.pop(i))

    def unmask(self):
        self.edit(lambda ps, i: ps[i]["exclude"].clear())

    def rename(self):
        if self.selected < 0:
            return
        s, ok = QInputDialog.getText(
            self,
            "修改文件名",
            "分图标签（不改动图中原字母）",
            text=self.parts[self.selected]["label"],
        )
        if ok:
            parts = deepcopy(self.parts)
            parts[self.selected]["label"] = s.strip()
            validate(parts, self.im.size)
            self.commit(parts, self.selected)

    def detect_one(self):
        if self.im:
            parts = suggest(self.im)
            if parts:
                self.commit(parts, status="待核对")
            else:
                QMessageBox.information(
                    self, "未识别", "未找到连续字母。可切换到画框模式，原有裁剪框已保留。"
                )

    def progress(self, title, n):
        dlg = QProgressDialog(title, "停止", 0, n, self)
        dlg.setWindowModality(Qt.WindowModality.ApplicationModal)
        dlg.setMinimumDuration(0)
        dlg.setWindowTitle("SciPanelCut")
        dlg.setMinimumWidth(330)
        return dlg

    def detect_all(self):
        jobs = [j for j in self.jobs if not j["parts"]]
        if not jobs:
            return
        dlg = self.progress("正在识别", len(jobs))
        errors = []
        for i, j in enumerate(jobs):
            dlg.setLabelText("识别中  " + j["path"].name)
            dlg.setValue(i)
            QApplication.processEvents()
            if dlg.wasCanceled():
                break
            try:
                j["parts"] = suggest(read(j["path"]))
                j["status"] = "待核对" if j["parts"] else "请手动画框"
            except Exception as exc:
                j["status"] = "识别失败"
                errors.append(j["path"].name + "   " + str(exc))
        dlg.close()
        self.refresh()
        if errors:
            QMessageBox.warning(self, "部分图片未识别", "\n".join(errors[:6]))

    def save(self):
        if not self.parts:
            return
        name, _ = QFileDialog.getSaveFileName(
            self, "保存当前裁剪模板", "Fig" + self.prefix.text() + ".json", "模板 (*.json)"
        )
        if name:
            save_layout(name, self.im.size, self.parts)

    def load(self):
        if not self.im:
            return
        name, _ = QFileDialog.getOpenFileName(self, "选择裁剪模板", "", "模板 (*.json)")
        if name:
            self.commit(load_layout(name, self.im.size), status="模板待核对")

    def preview(self):
        if not self.im or self.selected < 0:
            return
        dlg = QDialog(self)
        dlg.setWindowTitle("导出预览  ·  " + self.panels.currentItem().text())
        lay = QVBoxLayout(dlg)
        pic = pixmap(crop(self.im, self.parts[self.selected], self.pad.value()))
        scr = QScrollArea()
        tile = QLabel()
        scr.setAlignment(Qt.AlignmentFlag.AlignCenter)
        scr.setWidget(tile)
        lay.addWidget(scr)

        def showpic(one):
            tile.setPixmap(
                pic
                if one
                else pic.scaled(
                    scr.viewport().size() - QSize(8, 8),
                    Qt.AspectRatioMode.KeepAspectRatio,
                    Qt.TransformationMode.SmoothTransformation,
                )
            )
            tile.adjustSize()

        row(
            lay,
            btn("适应窗口", lambda: showpic(False)),
            btn("100%", lambda: showpic(True)),
            1,
            btn("关闭", dlg.accept),
        )
        dlg.resize(min(1000, self.width() - 70), min(780, self.height() - 50))
        QTimer.singleShot(0, lambda: showpic(False))
        dlg.exec()

    def output(self, all_jobs):
        jobs = self.jobs if all_jobs else ([self.job] if self.job else [])
        items = [j for j in jobs if j["parts"]]
        if not items:
            QMessageBox.information(self, "没有裁剪框", "请导入组图并识别，或使用画框模式。")
            return
        folder = QFileDialog.getExistingDirectory(
            self, "选择输出位置，将新建分图文件夹", str(items[0]["path"].parent)
        )
        if not folder:
            return
        root = make_folder(folder, "分图_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
        dlg = self.progress("正在导出", len(items))
        count = 0
        completed = 0
        errors = []
        for i, j in enumerate(items):
            dlg.setLabelText("导出并校验  " + j["path"].name)
            dlg.setValue(i)
            QApplication.processEvents()
            if dlg.wasCanceled():
                break
            try:
                export(j, root, self.pad.value())
                j["status"] = "已导出"
                count += len(j["parts"])
                completed += 1
            except Exception as exc:
                errors.append(j["path"].name + "   " + str(exc))
        dlg.close()
        self.refresh(self.selected)
        msg = f"已校验 {count} 张 PNG，未完成或无框 {len(jobs) - completed} 组。\n{root}\n"
        if errors:
            msg += "部分组可能仅写入部分文件。\n" + "\n".join(errors[:5])
        if (
            QMessageBox.question(self, "导出结果", msg + "\n打开输出目录？")
            == QMessageBox.StandardButton.Yes
        ):
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(root)))


STYLE = """
QWidget {font-family:"Microsoft YaHei UI";font-size:13px;color:#213953;background:#f6f8fa}
QFrame,QLabel {background:#ffffff;border:none}
QFrame#top, QLabel#brand {background:#122f47;color:#f5ffff}
QLabel#brand {font-size:18px;font-weight:700}
QLabel#title {font-size:14px;font-weight:700}
QLabel#hint,QLabel#status {color:#60738b;font-size:12px}
QLabel#status {padding:8px 12px}
QLabel#thumb {border:1px solid #d8e2ec;border-radius:6px;color:#728497}
QPushButton {border:1px solid #d4dfe7;padding:6px 9px;background:#fff;border-radius:5px;font-weight:500}
QPushButton:hover {background:#eef6fb;border-color:#709db9}
QPushButton#em,QPushButton:checked {color:#006c62;background:#e1f5ef;border-color:#a9ddd2}
QPushButton#go {background:#00816f;color:white;border-color:#00816f;font-weight:700}
QPushButton#go:hover {background:#006e60}
QLineEdit,QSpinBox {padding:6px;background:white;border:1px solid #d6dfe6;border-radius:5px}
QListWidget {border:none;outline:none;background:#f7f9fb;border-radius:6px}
QListWidget::item {padding:7px 6px;border-bottom:1px solid #e3e9ed}
QListWidget::item:hover {background:#edf4fb}
QListWidget::item:selected {color:#02685f;background:#d7f1eb;border-left:3px solid #078775}
QDialog QLabel {background:transparent}
"""


def main():
    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("SciPanelCut.SCI.Desktop")
    batch = len(sys.argv) == 4 and sys.argv[1] == "--batch"
    if batch:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
    app = QApplication(sys.argv)
    if not QFontDatabase.families():
        QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    win = Editor()
    if batch:
        from engine import run_batch

        if not Path(sys.argv[2]).is_dir():
            raise ValueError("请指定有效的输入文件夹。")
        win.show()
        app.processEvents()
        run_batch(sys.argv[2], sys.argv[3])
        return 0

    def error(kind, exc, tb):
        QMessageBox.warning(win, "SciPanelCut 操作提示", str(exc)[:700])

    sys.excepthook = error
    screen = app.primaryScreen().availableGeometry()
    win.resize(min(1300, screen.width() - 30), min(838, screen.height() - 60))
    win.show()
    args = [v for v in sys.argv[1:] if Path(v).exists()]
    if args:
        QTimer.singleShot(50, lambda: win.add(args))
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
