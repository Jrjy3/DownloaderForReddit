"""PyInstaller runtime hook for build_windows.spec -- runs before main.py in the frozen exe."""

import os
import sys

app_dir = os.path.dirname(sys.executable)

# Resources/ and alembic/ are resolved relative to the working directory, which a shortcut or
# command line launch doesn't guarantee is the exe's folder.
os.chdir(app_dir)

# A bundled Chromium lives inside the playwright package; "0" tells the driver to look there
# instead of %LOCALAPPDATA%\ms-playwright.
if os.path.isdir(
    os.path.join(app_dir, "playwright", "driver", "package", ".local-browsers")
):
    os.environ.setdefault("PLAYWRIGHT_BROWSERS_PATH", "0")
