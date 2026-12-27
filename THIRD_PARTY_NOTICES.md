# 许可、对应源码与库替换说明 / Licenses and corresponding source

SciPanelCut 1.1.0 © 2026 SciPanelCut contributors. Released under [GNU GPL version 3 only](LICENSE). You may use, modify and redistribute this program under those terms. No warranty is provided to the extent permitted by law. Third-party components retain their respective licenses.

程序按 GPL 第 3 版发布。Windows 压缩包内附本程序的可编辑源码、构建脚本及许可文本。第三方组件各自的版权声明和许可继续适用。示例图为模拟数据。

## 对应源码 / Source downloads

[Release v1.1.0](https://github.com/canvas-stardust/SciPanelCut/releases/tag/v1.1.0) includes these unmodified upstream source archives next to the binary download, at no additional charge. The archives need not be downloaded to use the software.

- [SciPanelCut source at v1.1.0](https://github.com/canvas-stardust/SciPanelCut/archive/refs/tags/v1.1.0.zip) · [Build instructions](docs/BUILD.md)
- [PyQt6 6.11.0 source](https://github.com/canvas-stardust/SciPanelCut/releases/download/v1.1.0/pyqt6-6.11.0.tar.gz) · [Upstream](https://pypi.org/project/PyQt6/6.11.0/#files)
- [Qt Base 6.11.1 source](https://github.com/canvas-stardust/SciPanelCut/releases/download/v1.1.0/qtbase-everywhere-src-6.11.1.tar.xz) · [Upstream](https://download.qt.io/archive/qt/6.11/6.11.1/submodules/qtbase-everywhere-src-6.11.1.tar.xz)

See [upstream SHA-256 digests and direct download URLs](tools/upstream.sha256) for the exact releases. These are third-party projects. No upstream endorsement is implied.

## Qt and PyQt

- PyQt6 6.11.0, Riverbank Computing Limited. GNU GPL v3, see [LICENSE](LICENSE). The Windows package uses the QtCore, QtGui and QtWidgets Python bindings.
- Qt 6.11.1, The Qt Company Ltd. and other contributors, supplied through PyQt6-Qt6 6.11.1. Qt Base DLLs and plugins are dynamically linked and distributed under the [GNU LGPL v3](licenses/LGPL-3.0.txt) with the [GPL v3](LICENSE). See [Qt Base attributions](licenses/QtBase-attributions.txt) for component copyrights, optional components and additional license texts. Portions are based on the work of the Independent JPEG Group. FreeType is copyright © The FreeType Project (www.freetype.org). All rights reserved.
- PyQt6-sip 13.11.1, Phil Thompson. [License](licenses/PyQt6-sip.txt) · [Source](https://pypi.org/project/PyQt6-sip/13.11.1/#files).

You may modify the Qt libraries and reverse engineer the application to debug such modifications. Exit the program and make a copy of the extracted directory. In the copy, replace compatible x64 DLLs in `_internal/PyQt6/Qt6/bin` and matching plugins in `_internal/PyQt6/Qt6/plugins`. Keep their filenames and directory structure. Run the copied executable. If the ABI changes, rebuild the bindings and application using compatible tools. No signature check or key is required to run a modified build.

允许修改 Qt 库并为调试这些修改进行逆向工程。关闭程序，复制整个解压目录，在副本的上述路径内替换同名、二进制兼容的 64 位 DLL 和插件。保留目录结构后重新运行。若更改了二进制接口，请使用匹配的绑定和工具重新构建。

## Other runtime components

- CPython 3.12.2, Python Software Foundation and contributors. [Python and bundled notices](licenses/Python.txt) · [Source](https://www.python.org/ftp/python/3.12.2/Python-3.12.2.tar.xz). Includes libffi, bzip2 and other runtime components. OpenSSL 3.0.13, copyright 1998–2024 The OpenSSL Authors, Apache License 2.0, see the Apache text in the Python notices and [OpenSSL source](https://github.com/openssl/openssl/tree/openssl-3.0.13).
- [NumPy 2.3.5](https://pypi.org/project/numpy/2.3.5/), NumPy Developers. [BSD license and bundled notices](licenses/NumPy.txt) include OpenBLAS, LAPACK and the GCC runtime library exception.
- [Pillow 12.2.0](https://pypi.org/project/pillow/12.2.0/), Secret Labs AB, Fredrik Lundh, Jeffrey A. Clark and contributors. [Pillow and image codec notices](licenses/Pillow.txt).
- [PyInstaller 6.20.0](https://pypi.org/project/pyinstaller/6.20.0/). Unmodified bootloader, [license and bundling exception](licenses/PyInstaller.txt).
- Microsoft Visual C++ and Universal CRT runtime files retain their applicable Microsoft redistribution terms. They are not covered by the application's GPL grant. Windows fonts are used from the local system and are not redistributed.
