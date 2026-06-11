#!/usr/bin/env python3
"""
Build script for CRW — produces a lean standalone executable via PyInstaller.
Run:  python build.py
Output: dist/CRW.exe  (Windows) or dist/CRW (Linux/macOS)

Tested with: Python 3.9–3.13, PyInstaller 6.x, Anaconda environments
"""
import subprocess, sys, os

APP_NAME = "CRW"

cmd = [
    sys.executable, "-m", "PyInstaller",
    "--noconfirm",
    "--onefile",       # single self-contained executable
    "--windowed",      # no console window on launch
    "--name", APP_NAME,

    # ── Safe exclusions: unused heavy packages only ──────────────────────
    # NOTE: do NOT exclude distutils, csv, logging, multiprocessing, ssl —
    # they are required internally by pandas / PyInstaller itself.
    "--exclude-module", "tkinter",
    "--exclude-module", "unittest",
    "--exclude-module", "pydoc",
    "--exclude-module", "doctest",
    "--exclude-module", "difflib",
    "--exclude-module", "ftplib",
    "--exclude-module", "xmlrpc",
    "--exclude-module", "scipy",
    "--exclude-module", "IPython",
    "--exclude-module", "PIL",
    "--exclude-module", "cv2",
    "--exclude-module", "numba",
    "--exclude-module", "llvmlite",
    "--exclude-module", "sphinx",
    "--exclude-module", "docutils",
    "--exclude-module", "babel",

    # ── Bundle the sample CSV ────────────────────────────────────────────
    f"--add-data=sample_reactions.csv{os.pathsep}.",

    "main.py",
]

print("=" * 60)
print("  CRW — PyInstaller build")
print(f"  Python  : {sys.version.split()[0]}")
print(f"  Platform: {sys.platform}")
print("  Mode    : --onefile (single executable)")
print("  Est. time: 60–120 s")
print("=" * 60)

result = subprocess.run(cmd)

if result.returncode == 0:
    suffix = ".exe" if sys.platform == "win32" else ""
    exe = os.path.join("dist", APP_NAME + suffix)
    if os.path.exists(exe):
        size_mb = os.path.getsize(exe) / 1_048_576
        print(f"\n  Build successful!")
        print(f"  Output : {exe}")
        print(f"  Size   : {size_mb:.1f} MB")
        print(f"\n  Copy {os.path.basename(exe)} to any machine and run it directly.")
    else:
        print("\n  Build completed — check the dist/ folder.")
else:
    print(f"\n  Build FAILED (exit code {result.returncode})")
    print("  See the error above. Common fixes:")
    print("  1. Delete build/ and dist/ folders, then retry")
    print("  2. Run:  pip install --upgrade pyinstaller")
    print("  3. Check that python main.py runs without errors first")
