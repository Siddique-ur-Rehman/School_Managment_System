from pathlib import Path

from PyInstaller.utils.hooks import collect_submodules

ROOT = Path(SPECPATH).parent

a = Analysis(
    [str(ROOT / "main.py")],
    pathex=[str(ROOT)],
    datas=[(str(ROOT / "app/database/migrations"), "app/database/migrations"),
           (str(ROOT / "assets"), "assets")],
    hiddenimports=collect_submodules("alembic") + ["logging.config"],
    excludes=["pytest", "tkinter"],
)
pyz = PYZ(a.pure)
exe = EXE(pyz, a.scripts, [], exclude_binaries=True, name="SchoolManagement",
          console=False, upx=False)
COLLECT(exe, a.binaries, a.datas, name="SchoolManagement")