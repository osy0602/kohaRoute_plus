# PyInstaller spec for KohaRoute.exe
import os
import sys

from PyInstaller.utils.hooks import collect_data_files, collect_submodules

BACKEND = os.path.abspath(os.path.join(SPECPATH, "..", "backend"))
FRONTEND_DIST = os.path.abspath(os.path.join(SPECPATH, "..", "frontend", "dist"))
sys.path.insert(0, BACKEND)
if not os.path.isfile(os.path.join(FRONTEND_DIST, "index.html")):
    raise SystemExit("frontend/dist is missing. Run `npm run build` in frontend first.")

block_cipher = None

hiddenimports = (
    collect_submodules("app")
    + collect_submodules("uvicorn")
    + collect_submodules("tzdata")
    + ["multipart", "python_multipart", "bcrypt", "PIL"]
)
datas = [(FRONTEND_DIST, "frontend_dist")] + collect_data_files("tzdata")

a = Analysis(
    [os.path.join(SPECPATH, "koharoute_launcher.py")],
    pathex=[BACKEND],
    binaries=[],
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=["pytest", "tkinter"],
    cipher=block_cipher,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    name="KohaRoute",
    console=True,
    upx=False,
    runtime_tmpdir=None,
)