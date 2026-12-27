<img align="right" src="assets/SciPanelCut.png" width="92" alt="SciPanelCut">

# SciPanelCut · SCI 分图助手

把论文组图中的 A、B、C 分别裁成独立 PNG。识别后可以逐框校正，保留原图像素和已有的 DPI 信息。全程在 Windows 本机处理。

**[下载 Windows 64 位便携版](https://github.com/canvas-stardust/SciPanelCut/releases/download/v1.1.0/SciPanelCut-1.1.0-Windows-x64.zip)**　·　[所有版本及校验值](https://github.com/canvas-stardust/SciPanelCut/releases)　·　[English](README_EN.md)

![SciPanelCut 识别模拟组图的四个区域，选中 B 图](docs/editor.png)

## 第一次使用

1. 完整解压上面的 ZIP，保留 `_internal` 和 `assets`。双击 `SciPanelCut.exe`，不需要另装 Python。发行版未进行代码签名。
2. 拖入自己的图片或自带的 [模拟组图 Fig1.png](examples/Fig1.png)。核对每个字母及其对应区域。点击右下角缩略图查看导出预览。
3. 用滚轮放大，右键平移。拖边调整范围，漏识别就点「画框」。按 Esc 回到调整模式，Ctrl+Z 撤销。
4. 点「导出当前组图」或「批量导出」，选择保存位置。模拟图会生成 `Fig1/1A.png` 到 `1D.png`，另有 `_裁剪记录/Fig1.json` 可作模板。

默认每边增加 12 px 白边，设为 0 可以取消。排版相同的修订稿可以载入旧模板，软件会按尺寸换算坐标。文件夹只扫描一层，无裁剪框的图片不会导出。

## 适用范围

支持常见 8 位 PNG、JPEG、单页 TIFF、BMP、WebP。白底、靠近左上角起始的连续深色英文字母最容易识别。遇到深色背景、跳号、跨行排版或紧邻的标题，请手动核对。自动识别使用本机字体匹配、连通区域和留白分析，不需要在线模型。

**标星的框含排除区。** 橙色区域导出时会填白，用来避开邻图内容。发表前请检查字母、比例尺、坐标轴和图例，勿遮盖实验信息。程序不会恢复拼图前的原始实验数据。像素回读校验不能判断分图的语义是否正确。

## 隐私和反馈

程序不会主动上传图片。导出记录会包含源文件名、SHA-256、尺寸、坐标与排除区。提交 [问题报告](https://github.com/canvas-stardust/SciPanelCut/issues) 时请使用模拟数据，不要附带个人信息、未公开论文、患者图像或原始记录。示例和截图均为模拟数据。

[中文操作说明](使用说明.txt) · [源码运行与构建](docs/BUILD.md) · [更新记录](CHANGELOG.md)

## 许可与致谢

SciPanelCut 采用 [GNU GPL 第 3 版](LICENSE)（GPL-3.0-only）。用户可按许可使用、修改和再分发。法律允许的范围内不提供担保。请仅处理有权使用的材料。程序许可不改变输入和输出图片本身的权属。

本程序使用 PyQt6 与动态链接的 Qt 6。详见 [第三方许可、对应源码和库替换说明](THIRD_PARTY_NOTICES.md)。分图思路参考 [FigSplit](https://github.com/pengyuanli/FigSplit) 的留白分割和 [ImageJ](https://imagej.net/ij/developer/macro/functions.html) 的区域管理方式，未打包这两个项目。
