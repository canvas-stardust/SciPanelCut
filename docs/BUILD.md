# 源码运行与构建 / Building from source

Windows x64 · CPython 3.12.2 · PowerShell. Use a fresh environment. The pinned release profile is in [requirements-build.txt](../requirements-build.txt).

在仓库或解压目录的根目录执行以下命令。前三步准备环境，第四步直接从源码启动。

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-build.txt
python src/app.py
```

To build the portable ZIP, close the application and run the following from the root. All tests use simulated data. Keep build and release directories separate from your own data.

```powershell
.\build.ps1
```

构建会运行算法和界面测试、生成图标、调用 PyInstaller，再将压缩包解压到临时目录测试。产物位于 `release/`。如果以前构建过，请先确认 `build/windows/SciPanelCut` 只包含可重新生成的文件，再按 PyInstaller 的提示操作。

Batch mode uses automatic proposals with no interactive review. Review every result.

```powershell
.\SciPanelCut.exe --batch ".\examples" ".\output"
```

## Maintainer notes

The editable icon is in `assets/SciPanelCut.svg`. To regenerate the demo and screenshot on Windows, run `python tools/demo.py` and `python tests/test_ui.py --screenshot`. Only use the bundled synthetic demo for public captures.

For a redistribution matching this release, download the first two entries of [tools/upstream.sha256](../tools/upstream.sha256) into `build/` with their original filenames. Run `python tools/qt_notices.py` to regenerate the checked-in Qt notices. Then run the build. The packaging tool verifies the upstream digests and stages any supplied archives in `release/`. When distributing binaries, make corresponding sources available alongside them. Review notices again if changing dependencies. The script does not publish anything.

可执行程序使用独立的动态库。库的替换与对应源代码见 [第三方说明](../THIRD_PARTY_NOTICES.md)。本地运行不需要下载上游源码压缩包。
