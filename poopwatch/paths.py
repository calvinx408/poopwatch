"""Where PoopWatch finds its bundled files and where it keeps its data.

From source, both live in the project folder, as before. In the packaged
PoopWatch.exe (see packaging/build_exe.ps1), the bundled dashboard is unpacked
next to the program, and the data (.env, evidence, event database) goes to a
per-user folder so it survives updating the exe. Set POOPWATCH_HOME to pick a
different data folder.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

FROZEN = bool(getattr(sys, "frozen", False))

if FROZEN:
    # PyInstaller unpacks bundled files under _MEIPASS, a temp folder in the one-file exe.
    BUNDLE = Path(getattr(sys, "_MEIPASS", Path(sys.executable).parent))
    _home = os.getenv("POOPWATCH_HOME", "").strip()
    if _home:
        DATA = Path(_home).expanduser()
    else:
        local = os.getenv("LOCALAPPDATA") or str(Path.home())
        DATA = Path(local) / "PoopWatch"
else:
    BUNDLE = Path(__file__).resolve().parent.parent
    DATA = BUNDLE
