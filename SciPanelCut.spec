# SPDX-License-Identifier: GPL-3.0-only
from pathlib import Path
base = Path(SPECPATH)
a = Analysis([str(base/'src/app.py')], pathex=[str(base/'src')],
             excludes=['tkinter','matplotlib','cv2','scipy','pandas','torch',
                       'IPython','pytest','PySide6','PyQt5','PyQt6.QtSvg',
                       'PyQt6.QtNetwork','PyQt6.QtPdf','PyQt6.QtQml','PyQt6.QtQuick',
                       'win32api','win32evtlog','win32pdh','win32evtlogutil','pywintypes', 'readline','pyreadline3','yaml','charset_normalizer','defusedxml','olefile','threadpoolctl','typing_extensions','pythoncom','psutil','win32com'],
             noarchive=False)

# The editor uses QtBase only. PIL decodes the user's images.
def wanted(entry):
    name=entry[0].replace('\\','/').lower()
    if name.startswith('pyqt6/qt6/plugins/'):
        return name.split('/plugins/')[1] in ('imageformats/qico.dll',
            'platforms/qwindows.dll','platforms/qoffscreen.dll')
    if name.startswith('pyqt6/qt6/translations/'):
        return False
    if name.endswith(('/qt6pdf.dll','/qt6svg.dll','/opengl32sw.dll')):
        return False
    return True

a.binaries = [e for e in a.binaries if wanted(e)]
a.datas = [e for e in a.datas if wanted(e)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='SciPanelCut',
          debug=False, strip=False, upx=False, console=False,
          icon=str(base/'assets/SciPanelCut.ico'), version=str(base/'tools/version_info.txt'))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='SciPanelCut')
