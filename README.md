# CRW — Chemical Reactivity Worksheet
## Semiconductor Process Chemicals Edition

---

## Building the .exe (Windows)

### Requirements
- Python 3.9–3.12 (3.11 recommended)
- Windows 10 / 11

### Steps

**1. Install dependencies**
```
pip install -r requirements.txt
```

**2. Run the build script**
```
python build.py
```

**3. Find your executable**
```
dist\CRW.exe
```
Copy `CRW.exe` to any Windows machine and run it — no Python needed.

---

## Expected file size
| Condition | Approx. size |
|-----------|-------------|
| Default build | ~60–90 MB |
| With UPX compression (see below) | ~35–55 MB |

### Optional: UPX compression (reduces size by ~40%)
1. Download UPX from https://github.com/upx/upx/releases
2. Place `upx.exe` in the same folder as `build.py` **or** add it to your PATH
3. Add `--upx-dir .` to the PyInstaller command in `build.py`

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `ModuleNotFoundError: PyQt5` | `pip install PyQt5` |
| `ModuleNotFoundError: matplotlib` | `pip install matplotlib` |
| Antivirus flags the .exe | This is a known false-positive with PyInstaller. Add an exclusion or use a code-signing certificate. |
| Blank window on launch | Run `python main.py` first to check for errors |
| .exe crashes immediately | Run `pyinstaller --onefile --windowed --name CRW main.py` manually and check the output for missing modules |

---

## Loading your own reaction data
The app accepts CSV or Excel files with these columns:

| Column | Required | Description |
|--------|----------|-------------|
| `reactant1` | ✓ | Name of first chemical |
| `reactant2` | ✓ | Name of second chemical |
| `formula1` | | Molecular formula of reactant 1 |
| `formula2` | | Molecular formula of reactant 2 |
| `product` | | Product name(s) |
| `formula_product` | | Product formula(s) |
| `delta_H` | | ΔH° in kJ/mol |
| `delta_G` | | ΔG° in kJ/mol |
| `Ea` | | Activation energy in kJ/mol |
| `notes` | | Free-text notes |

Multiple rows with the same reactant pair are treated as **separate reaction pathways** and displayed in tabs.

