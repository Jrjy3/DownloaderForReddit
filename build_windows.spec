# -*- mode: python -*-
# Built by build_windows.ps1 -- run that rather than invoking pyinstaller directly.
import os

from PyInstaller.utils.hooks import collect_data_files

dir_path = os.path.abspath(SPECPATH)

import playwright

playwright_dir = os.path.dirname(playwright.__file__)
local_browsers = os.path.join(playwright_dir, 'driver', 'package', '.local-browsers')
bundle_chromium = os.environ.get('DFR_BUNDLE_CHROMIUM') == '1'

added_files = [
    (dir_path + '/Resources/images', 'Resources/images'),
    (dir_path + '/Resources/supported_video_sites.txt', 'Resources'),
    (dir_path + '/alembic', 'alembic'),
    (dir_path + '/README.md', '.'),
    (dir_path + '/LICENSE', '.'),
]
# Playwright's node driver (node.exe + its JS package) is plain data to PyInstaller.
added_files += [
    d for d in collect_data_files('playwright') if '.local-browsers' not in d[0]
]
if bundle_chromium:
    if not os.path.isdir(local_browsers):
        raise SystemExit(f'DFR_BUNDLE_CHROMIUM=1 but {local_browsers} does not exist')
    added_files.append((local_browsers, 'playwright/driver/package/.local-browsers'))

a = Analysis(
    [dir_path + '/main.py'],
    pathex=[dir_path],
    binaries=[],
    datas=added_files,
    hiddenimports=['sqlalchemy.ext.baked', 'alembic.op', 'alembic.context'],
    hookspath=[],
    runtime_hooks=[dir_path + '/Tools/pyi_rthook.py'],
    excludes=[],
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    exclude_binaries=True,
    name='DownloaderForReddit',
    debug=False,
    strip=False,
    upx=False,
    console=False,
    icon=dir_path + '/Resources/images/RedditDownloaderIcon_48x48.ico',
    # Keep everything beside the exe (not in _internal/): the app resolves Resources/ and
    # alembic/ relative to the working directory, which the runtime hook sets to the exe's folder.
    contents_directory='.',
)
coll = COLLECT(
    exe,
    a.binaries,
    a.datas,
    strip=False,
    upx=False,
    name='DownloaderForReddit',
)
