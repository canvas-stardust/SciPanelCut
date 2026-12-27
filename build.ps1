# SPDX-License-Identifier: GPL-3.0-only
$ErrorActionPreference='Stop'
Set-Location -LiteralPath $PSScriptRoot
python tools/make_icon.py
if ($LASTEXITCODE -ne 0) { throw 'Icon generation failed' }
python tests/test_engine.py
if ($LASTEXITCODE -ne 0) { throw 'Engine test failed' }
python tests/test_ui.py
if ($LASTEXITCODE -ne 0) { throw 'UI test failed' }
python -m PyInstaller --distpath build/windows SciPanelCut.spec
if ($LASTEXITCODE -ne 0) { throw 'Build failed' }
python tools/package_release.py
if ($LASTEXITCODE -ne 0) { throw 'Packaging failed' }
python tests/test_archive.py
if ($LASTEXITCODE -ne 0) { throw 'Archive test failed' }
