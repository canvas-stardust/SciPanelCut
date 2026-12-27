# SciPanelCut

Split a composite scientific figure into separate PNG panels. Review every proposed crop, adjust the edges and reuse the layout on a revised figure. The desktop interface is in Simplified Chinese.

**[Download the Windows x64 portable ZIP](https://github.com/canvas-stardust/SciPanelCut/releases/download/v1.1.0/SciPanelCut-1.1.0-Windows-x64.zip)** · [Checksums and releases](https://github.com/canvas-stardust/SciPanelCut/releases) · [中文](README.md)

![Four simulated charts in the editor](docs/editor.png)

1. Extract the entire ZIP, keeping `_internal` and `assets` next to `SciPanelCut.exe`. Run the executable. The build is unsigned. No Python installation or online service is required.
2. Drop [the simulated figure](examples/Fig1.png), a file or a folder onto the window. Folder scans are non-recursive.
3. Select a region and drag its edge. Use the wheel to zoom and right-drag to pan. **画框** draws a missing region, **调整** returns to editing and **撤销** undoes an edit. Click the thumbnail to preview.
4. Choose **导出当前组图** for one figure or **批量导出** for all figures with regions. Look for `Fig1/1A.png` through `1D.png`. Use **载入模板** to reload a JSON layout from `_裁剪记录`.

Designed for 8-bit PNG, JPEG, single-page TIFF, BMP and WebP figures with dark sequential letters on white. The detector matches installed fonts and whitespace. Dark backgrounds, mixed layouts and nearby titles can confuse it. Crops retain the source pixel scale and available DPI. Set **额外白边** to 0 to disable the default 12-pixel white border.

An asterisk marks regions with exclusions. **排除** fills selected areas white on export. Use it only to separate adjacent panels. Check scales, axes, legends and labels before publication. Keep original research files. Pixel verification does not validate scientific meaning.

All processing is local. JSON logs include filenames, checksums and coordinates. Use synthetic examples in public issue reports. Only process materials you have rights to use.

[Build instructions](docs/BUILD.md) · [Change log](CHANGELOG.md) · [GPL-3.0-only](LICENSE) · [Dependency licenses and source](THIRD_PARTY_NOTICES.md)

No warranty to the extent permitted by law. The license on this software does not change ownership of your figures. The workflow draws on whitespace segmentation in [FigSplit](https://github.com/pengyuanli/FigSplit) and region management in [ImageJ](https://imagej.net/ij/developer/macro/functions.html). Neither application is bundled.
