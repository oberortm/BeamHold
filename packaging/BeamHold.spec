# Windows bundle. Use Windows' system ICU, not an unrelated ICU from PATH.
from pathlib import Path
import re
import sys

root = Path(SPECPATH).parent
a = Analysis(
    [str(root / 'packaging' / 'launch.py')],
    pathex=[str(root)],
    binaries=[], datas=[(str(root / 'beamhold' / 'fonts'), 'beamhold/fonts')], hiddenimports=[], hookspath=[], hooksconfig={},
    runtime_hooks=[],
    excludes=['PySide6.QtWebEngineCore', 'PySide6.QtWebEngineWidgets',
              'PySide6.QtPdf', 'PySide6.QtPdfWidgets'],
    noarchive=False, optimize=0,
)
if sys.platform == 'win32':
    # Qt on Windows uses the OS ICU ABI. Poppler/Conda ICU DLLs can have
    # version-suffixed exports and must not shadow the system libraries.
    a.binaries = [entry for entry in a.binaries
                  if not re.fullmatch(r'icu(?:uc|in|dt)\d*\.dll', Path(entry[0]).name, re.I)]
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name='BeamHold',
          debug=False, bootloader_ignore_signals=False, strip=False,
          upx=False, console=False, disable_windowed_traceback=False,
          icon=str(root / 'packaging' / 'beamhold.ico'))
coll = COLLECT(exe, a.binaries, a.datas, strip=False, upx=False, name='BeamHold')
