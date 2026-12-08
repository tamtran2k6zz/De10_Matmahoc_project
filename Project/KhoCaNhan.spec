from pathlib import Path

root = Path(SPECPATH)
art = root / "art"
a = Analysis(
    [str(root / "app.py")],
    datas=[(str(art / name), "art") for name in ("vault.bundle.js", "THREE-LICENSE.txt")],
)
exe = EXE(
    PYZ(a.pure), a.scripts, a.binaries, a.datas, [],
    name="KhoCaNhan", console=False,
)
