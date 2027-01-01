"""Write the app icon (.ico) for PyInstaller. Run by packaging/build_exe.ps1.

    python packaging/make_icon.py build/poopwatch.ico
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from poopwatch.icon import render  # noqa: E402

out = Path(sys.argv[1])
out.parent.mkdir(parents=True, exist_ok=True)
render(256).save(
    out, sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)])
print("wrote", out)
