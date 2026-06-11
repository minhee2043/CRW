"""
Chemical Reactivity Worksheet (CRW) — Compatibility Matrix Viewer
Academic Edition  |  Semiconductor Process Chemicals
"""
import sys
import os
import pandas as pd
import numpy as np
import matplotlib
matplotlib.use("Qt5Agg")
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
import matplotlib.ticker as ticker

from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QFileDialog, QFrame, QSplitter,
    QScrollArea, QStatusBar, QSizePolicy, QMessageBox,
    QGridLayout, QAbstractItemView, QTableWidget, QTableWidgetItem,
    QHeaderView, QGroupBox, QTabWidget, QComboBox
)
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QColor, QFont, QPainter, QBrush, QPen, QFontMetrics

# ── Palette (neutral academic) ──────────────────────────────────────────────
BG           = "#F7F7F5"
PANEL_BG     = "#FFFFFF"
HEADER_BG    = "#1C2B3A"
HEADER_FG    = "#FFFFFF"
BORDER       = "#D0D0C8"
ACCENT       = "#1A4A7A"

# Hazard cell colours (lower-left triangle)
C_DIAGONAL   = "#A0A098"
C_RED        = "#C0392B"
C_ORANGE     = "#D4651A"
C_YELLOW     = "#C8A800"
C_GREEN      = "#1F7A4A"
C_EMPTY      = "#E0E0D8"

C_RED_TXT    = "#FFFFFF"
C_ORANGE_TXT = "#FFFFFF"
C_YELLOW_TXT = "#FFFFFF"
C_GREEN_TXT  = "#FFFFFF"
C_DIAG_TXT   = "#FFFFFF"
C_EMPTY_TXT  = "#909088"

TEXT_PRIMARY = "#1A1A1A"
TEXT_SEC     = "#505050"
TEXT_MUTED   = "#909090"

# ── Semiconductor process chemicals ─────────────────────────────────────────
PROCESS_CHEMICALS = [
    "N2", "SiH2Cl2", "NH3", "Air", "H2O", "F2", "HF", "BCl3", "O2", "H2",
    "C2H2Cl2", "He", "Si(OH)4", "N2O", "SiH4", "SiH3(N(iPr)2)", "Si2H6", "Ar",
    "NF3", "SiH2(NEt2)2", "[C3F6O]n", "N(C4F8)3", "PH3", "AsH3", "BF3", "Xe",
    "CO", "GeF4", "C8H18", "CpHf(NMe2)3", "AlMe3", "O3", "C2H4(OH)2",
    "Cp*Ti(OMe)3", "Si2Cl6", "C5H5N", "SiH2(NHtBu)2", "HCl", "CpZr(NMe2)3",
    "C2H4", "HBr", "Cl2", "HfCl4", "SiCl4", "La((iPr)fAMD)3", "C4H8O",
    "SiH(C4H8N)3", "((nPr)Cp)Zr(NMe2)3", "TiCl4", "InI", "SiH(NMe2)3",
    "ClF3", "NO", "NEt3", "GeH4", "SiF4", "SiH3Cl", "C5H9OMe",
    "((SiMe3)Cp)Zr(NMe2)3", "HCOOH", "SiH2I2", "SiMe(NMe2)3", "D2", "CH4",
    "C3H2F4", "SF6", "CO2", "(CpEt(k)NMe)Zr(NMe2)2", "SiH3(N(iPr)2)"
]

# ── Alias resolution ─────────────────────────────────────────────────────────
ALIAS = {
    "delta_H":         ["delta_H","DeltaH","dH","enthalpy","Enthalpy","delta H","delta_h","deltaH","ΔH"],
    "delta_G":         ["delta_G","DeltaG","dG","gibbs","Gibbs","delta G","delta_g","deltaG","ΔG"],
    "Ea":              ["Ea","ea","activation_energy","ActivationEnergy","Ea (kJ/mol)","EA"],
    "reactant1":       ["reactant1","Reactant1","REACTANT1","reactant_1","Reactant 1","chemical1","Chemical1"],
    "reactant2":       ["reactant2","Reactant2","REACTANT2","reactant_2","Reactant 2","chemical2","Chemical2"],
    "product":         ["product","Product","PRODUCT","products","Products"],
    "formula1":        ["formula1","Formula1","formula_1","Formula 1"],
    "formula2":        ["formula2","Formula2","formula_2","Formula 2"],
    "formula_product": ["formula_product","FormulaProduct","formula product"],
    "reaction_id":     ["reaction_id","ReactionID","rxn_id","id","ID"],
    "notes":           ["notes","Notes","comment","Comment","remarks"],
}

def resolve(row, key):
    for alias in ALIAS.get(key, [key]):
        if alias in row and pd.notna(row[alias]) and str(row[alias]).strip() != "":
            return row[alias]
    return None

def safe_float(v):
    try:
        f = float(v)
        return None if np.isnan(f) else f
    except:
        return None

# ── Hazard classification ────────────────────────────────────────────────────
def classify(dH, dG, Ea):
    """Return (bg_colour, fg_colour, hazard_label, short_symbol)."""
    if dH is not None and dG is not None and Ea is not None:
        if dH < -200 and dG < 0 and Ea < 80:
            return C_RED,    C_RED_TXT,    "High hazard — highly exothermic, spontaneous, low activation barrier", "H"
        if dH < -50 and dG < 0 and Ea < 150:
            return C_ORANGE, C_ORANGE_TXT, "Moderate hazard — exothermic, spontaneous reaction", "M"
        if dG < 0 and dH < 0:
            return C_YELLOW, C_YELLOW_TXT, "Low concern — mildly exothermic, spontaneous", "L"
        if dG >= 0:
            return C_GREEN,  C_GREEN_TXT,  "Compatible — thermodynamically non-spontaneous (ΔG ≥ 0)", "C"
    if dH is not None and dG is not None:
        if dH < -200 and dG < 0:
            return C_RED,    C_RED_TXT,    "High hazard — highly exothermic, spontaneous reaction", "H"
        if dH < -50 and dG < 0:
            return C_ORANGE, C_ORANGE_TXT, "Moderate hazard — exothermic, spontaneous reaction", "M"
        if dG >= 0:
            return C_GREEN,  C_GREEN_TXT,  "Compatible — thermodynamically non-spontaneous (ΔG ≥ 0)", "C"
        return C_YELLOW, C_YELLOW_TXT, "Low concern — mildly exothermic, spontaneous", "L"
    return C_EMPTY, C_EMPTY_TXT, "No thermodynamic data available", "–"

def worst_classify(rows):
    """For multiple reactions at a pair, return the most hazardous classification."""
    priority = {C_RED: 4, C_ORANGE: 3, C_YELLOW: 2, C_GREEN: 1, C_EMPTY: 0}
    best = None
    best_p = -1
    for row in rows:
        dH = safe_float(resolve(row, "delta_H"))
        dG = safe_float(resolve(row, "delta_G"))
        Ea = safe_float(resolve(row, "Ea"))
        cls = classify(dH, dG, Ea)
        p = priority.get(cls[0], 0)
        if p > best_p:
            best_p = p
            best = cls
    return best

def fmt_value(v, unit=""):
    """Format a float for matrix cell display."""
    if v is None:
        return "–"
    return f"{v:+.0f}" if unit == "" else f"{v:+.0f} {unit}"


# ── Sample data (representative semiconductor process reactions) ─────────────
SAMPLE_DATA = [
    # SiH4 reactions
    {"reactant1":"SiH4",   "formula1":"SiH4",   "reactant2":"O2",   "formula2":"O2",
     "product":"SiO2 + H2O",  "formula_product":"SiO2 + 2H2O",
     "delta_H":-1429.0, "delta_G":-1350.0, "Ea":50,
     "notes":"CVD oxidation; pyrophoric in air"},
    {"reactant1":"SiH4",   "formula1":"SiH4",   "reactant2":"F2",   "formula2":"F2",
     "product":"SiF4 + HF", "formula_product":"SiF4 + 4HF",
     "delta_H":-2200.0, "delta_G":-2100.0, "Ea":10,
     "notes":"Extremely exothermic; explosive at room temperature"},
    {"reactant1":"SiH4",   "formula1":"SiH4",   "reactant2":"NH3",  "formula2":"NH3",
     "product":"Si3N4 + H2","formula_product":"Si3N4 + 6H2",
     "delta_H":-680.0,  "delta_G":-610.0,  "Ea":180,
     "notes":"LPCVD silicon nitride deposition"},
    {"reactant1":"SiH4",   "formula1":"SiH4",   "reactant2":"N2O",  "formula2":"N2O",
     "product":"SiO2 + N2 + H2","formula_product":"SiO2 + N2 + 2H2",
     "delta_H":-1100.0, "delta_G":-1050.0, "Ea":90,
     "notes":"PECVD oxide; second reaction pathway with SiH4"},
    # HF reactions
    {"reactant1":"HF",     "formula1":"HF",     "reactant2":"SiO2", "formula2":"SiO2",
     "product":"SiF4 + H2O","formula_product":"SiF4 + 2H2O",
     "delta_H":-120.0,  "delta_G":-100.0,  "Ea":30,
     "notes":"Wet etch process; SiO2 dissolution"},
    {"reactant1":"HF",     "formula1":"HF",     "reactant2":"H2O",  "formula2":"H2O",
     "product":"HF·H2O azeotrope","formula_product":"HF·H2O",
     "delta_H":-61.0,   "delta_G":-48.0,   "Ea":5,
     "notes":"Highly exothermic dilution; azeotrope formation at 38.2% HF"},
    # NF3 reactions
    {"reactant1":"NF3",    "formula1":"NF3",    "reactant2":"H2",   "formula2":"H2",
     "product":"NH3 + HF",  "formula_product":"NH3 + 3HF",
     "delta_H":-630.0,  "delta_G":-590.0,  "Ea":120,
     "notes":"NF3 plasma cleaning reaction product"},
    {"reactant1":"NF3",    "formula1":"NF3",    "reactant2":"SiH4", "formula2":"SiH4",
     "product":"SiF4 + N2 + H2","formula_product":"SiF4 + ½N2 + 2H2",
     "delta_H":-980.0,  "delta_G":-910.0,  "Ea":45,
     "notes":"Hazardous — second NF3 pathway with silane"},
    # Cl2 / HCl
    {"reactant1":"Cl2",    "formula1":"Cl2",    "reactant2":"H2",   "formula2":"H2",
     "product":"HCl",       "formula_product":"2HCl",
     "delta_H":-184.6,  "delta_G":-190.7,  "Ea":20,
     "notes":"Chain reaction; photoinitiated"},
    {"reactant1":"HCl",    "formula1":"HCl",    "reactant2":"NH3",  "formula2":"NH3",
     "product":"NH4Cl",     "formula_product":"NH4Cl",
     "delta_H":-176.0,  "delta_G":-91.0,   "Ea":8,
     "notes":"Particle generation hazard in process tools"},
    # O3
    {"reactant1":"O3",     "formula1":"O3",     "reactant2":"SiH4", "formula2":"SiH4",
     "product":"SiO2 + H2O","formula_product":"SiO2 + 2H2O",
     "delta_H":-1620.0, "delta_G":-1560.0, "Ea":25,
     "notes":"SACVD ozone-TEOS; very reactive"},
    {"reactant1":"O3",     "formula1":"O3",     "reactant2":"H2O",  "formula2":"H2O",
     "product":"O2 + H2O2", "formula_product":"O2 + H2O2",
     "delta_H":-143.0,  "delta_G":-160.0,  "Ea":35,
     "notes":"Ozone dissolution in water coolant lines"},
    # TiCl4
    {"reactant1":"TiCl4",  "formula1":"TiCl4",  "reactant2":"NH3",  "formula2":"NH3",
     "product":"TiN + HCl", "formula_product":"TiN + 4HCl",
     "delta_H":-310.0,  "delta_G":-285.0,  "Ea":160,
     "notes":"ALD/CVD TiN barrier; HCl byproduct corrosive"},
    {"reactant1":"TiCl4",  "formula1":"TiCl4",  "reactant2":"H2O",  "formula2":"H2O",
     "product":"TiO2 + HCl","formula_product":"TiO2 + 4HCl",
     "delta_H":-630.0,  "delta_G":-580.0,  "Ea":40,
     "notes":"Moisture hydrolysis; exothermic, generates HCl fumes"},
    # AlMe3
    {"reactant1":"AlMe3",  "formula1":"Al(CH3)3","reactant2":"H2O",  "formula2":"H2O",
     "product":"Al(OH)3 + CH4","formula_product":"Al(OH)3 + 3CH4",
     "delta_H":-419.0,  "delta_G":-380.0,  "Ea":5,
     "notes":"TMA hydrolysis — extremely violent; pyrophoric precursor"},
    {"reactant1":"AlMe3",  "formula1":"Al(CH3)3","reactant2":"O2",   "formula2":"O2",
     "product":"Al2O3 + CO2 + H2O","formula_product":"Al2O3 + 3CO2 + 3H2O",
     "delta_H":-2510.0, "delta_G":-2430.0, "Ea":5,
     "notes":"Spontaneous ignition in air; pyrophoric"},
    # F2
    {"reactant1":"F2",     "formula1":"F2",     "reactant2":"H2O",  "formula2":"H2O",
     "product":"HF + O2",   "formula_product":"2HF + ½O2",
     "delta_H":-293.0,  "delta_G":-270.0,  "Ea":5,
     "notes":"Violent reaction; severe oxidizer"},
    {"reactant1":"F2",     "formula1":"F2",     "reactant2":"H2",   "formula2":"H2",
     "product":"HF",         "formula_product":"2HF",
     "delta_H":-542.0,  "delta_G":-524.0,  "Ea":3,
     "notes":"Explosive at room temperature"},
    # PH3 / AsH3
    {"reactant1":"PH3",    "formula1":"PH3",    "reactant2":"O2",   "formula2":"O2",
     "product":"P2O5 + H2O","formula_product":"P2O5 + 3H2O",
     "delta_H":-1288.0, "delta_G":-1220.0, "Ea":40,
     "notes":"Pyrophoric; spontaneous ignition; toxic"},
    {"reactant1":"AsH3",   "formula1":"AsH3",   "reactant2":"O2",   "formula2":"O2",
     "product":"As2O3 + H2O","formula_product":"As2O3 + 3H2O",
     "delta_H":-1235.0, "delta_G":-1180.0, "Ea":35,
     "notes":"Pyrophoric; extremely toxic (TLV 0.005 ppm)"},
    # N2 / Ar / He — inert
    {"reactant1":"N2",     "formula1":"N2",     "reactant2":"H2",   "formula2":"H2",
     "product":"NH3",        "formula_product":"2NH3",
     "delta_H":-92.0,   "delta_G":-33.3,   "Ea":230,
     "notes":"High activation barrier; requires catalyst (Haber process)"},
    {"reactant1":"Ar",     "formula1":"Ar",     "reactant2":"SiH4", "formula2":"SiH4",
     "product":"No reaction","formula_product":"—",
     "delta_H": None,   "delta_G": 999.0,  "Ea": None,
     "notes":"Noble gas — chemically inert under all process conditions"},
    {"reactant1":"He",     "formula1":"He",     "reactant2":"F2",   "formula2":"F2",
     "product":"No reaction","formula_product":"—",
     "delta_H": None,   "delta_G": 999.0,  "Ea": None,
     "notes":"Noble gas — chemically inert"},
    # BCl3
    {"reactant1":"BCl3",   "formula1":"BCl3",   "reactant2":"H2O",  "formula2":"H2O",
     "product":"B(OH)3 + HCl","formula_product":"B(OH)3 + 3HCl",
     "delta_H":-390.0,  "delta_G":-350.0,  "Ea":20,
     "notes":"Rapid hydrolysis; HCl release; severe irritant"},
    {"reactant1":"BCl3",   "formula1":"BCl3",   "reactant2":"NH3",  "formula2":"NH3",
     "product":"BN + HCl",  "formula_product":"BN + 3HCl",
     "delta_H":-140.0,  "delta_G":-120.0,  "Ea":90,
     "notes":"CVD boron nitride; two-step via Cl3B·NH3 adduct"},
    # ClF3
    {"reactant1":"ClF3",   "formula1":"ClF3",   "reactant2":"H2O",  "formula2":"H2O",
     "product":"HF + HCl + O2","formula_product":"3HF + HCl + ½O2",
     "delta_H":-330.0,  "delta_G":-300.0,  "Ea":5,
     "notes":"Extremely aggressive fluorinating agent; burns concrete"},
    {"reactant1":"ClF3",   "formula1":"ClF3",   "reactant2":"SiO2", "formula2":"SiO2",
     "product":"SiF4 + Cl2 + O2","formula_product":"SiF4 + Cl2 + O2",
     "delta_H":-220.0,  "delta_G":-190.0,  "Ea":15,
     "notes":"Chamber clean; etches quartz at room temperature"},
    # HfCl4 / SiCl4
    {"reactant1":"HfCl4",  "formula1":"HfCl4",  "reactant2":"H2O",  "formula2":"H2O",
     "product":"HfO2 + HCl","formula_product":"HfO2 + 4HCl",
     "delta_H":-490.0,  "delta_G":-440.0,  "Ea":35,
     "notes":"ALD HfO2 gate dielectric; moisture sensitivity"},
    {"reactant1":"SiCl4",  "formula1":"SiCl4",  "reactant2":"H2O",  "formula2":"H2O",
     "product":"SiO2 + HCl","formula_product":"SiO2 + 4HCl",
     "delta_H":-370.0,  "delta_G":-340.0,  "Ea":25,
     "notes":"Fumed silica synthesis route; HCl release"},
    # SiH2Cl2
    {"reactant1":"SiH2Cl2","formula1":"SiH2Cl2","reactant2":"NH3",  "formula2":"NH3",
     "product":"Si3N4 + HCl + H2","formula_product":"Si3N4 + 6HCl + 6H2",
     "delta_H":-580.0,  "delta_G":-530.0,  "Ea":200,
     "notes":"LPCVD Si3N4 (DCS route); standard 780°C process"},
    # CO
    {"reactant1":"CO",     "formula1":"CO",     "reactant2":"O2",   "formula2":"O2",
     "product":"CO2",        "formula_product":"2CO2",
     "delta_H":-283.0,  "delta_G":-257.0,  "Ea":70,
     "notes":"Combustion; toxic asphyxiant"},
    # SF6
    {"reactant1":"SF6",    "formula1":"SF6",    "reactant2":"H2O",  "formula2":"H2O",
     "product":"SO2 + HF",  "formula_product":"SO2 + 6HF",
     "delta_H":  42.0,  "delta_G":  55.0,  "Ea":350,
     "notes":"Hydrolysis only at very high T; effectively inert at RT"},
]


# ── Matrix cell display mode ─────────────────────────────────────────────────
DISPLAY_MODES = ["ΔH (kJ/mol)", "ΔG (kJ/mol)", "Ea (kJ/mol)", "Symbol"]


# ── Matrix Widget ─────────────────────────────────────────────────────────────
class MatrixWidget(QWidget):
    """
    CRW compatibility matrix.
    Lower-left triangle  → hazard colour + symbol
    Upper-right triangle → numeric value (ΔH, ΔG, or Ea) with hazard colour
    Diagonal             → grey (self-pair)
    """
    CELL  = 52
    LABEL = 128
    PAD   = 8

    def __init__(self, parent=None):
        super().__init__(parent)
        self.chemicals   = []
        self.data        = {}   # {(i,j): [row, ...]}  i < j
        self.cell_info   = {}   # {(i,j): (bg, fg, label, short)}
        self.cell_values = {}   # {(i,j): str}  — what to show in upper-right
        self.hovered     = None
        self.selected    = None
        self.on_cell_click = None
        self.display_mode  = "ΔG (kJ/mol)"   # upper-right content
        self.setMouseTracking(True)
        self.setMinimumSize(200, 200)

    def set_display_mode(self, mode):
        self.display_mode = mode
        self._rebuild_values()
        self.update()

    def load(self, chemicals, data_lookup):
        """chemicals: list of names.  data_lookup: {(i,j): [row_dict, ...]}."""
        self.chemicals = chemicals
        self.data      = data_lookup
        self.cell_info = {}
        for (i, j), rows in data_lookup.items():
            self.cell_info[(i, j)] = worst_classify(rows)
        self._rebuild_values()
        self.selected = None
        self.hovered  = None
        n = len(chemicals)
        total = self.LABEL + n * self.CELL + self.PAD * 2
        self.setMinimumSize(total, total)
        self.update()

    def _rebuild_values(self):
        """Compute upper-right display strings based on current mode."""
        self.cell_values = {}
        key_map = {"ΔH (kJ/mol)": "delta_H", "ΔG (kJ/mol)": "delta_G", "Ea (kJ/mol)": "Ea"}
        field = key_map.get(self.display_mode)
        for (i, j), rows in self.data.items():
            if field is None:
                # Symbol mode — use hazard symbol
                _, _, _, sym = self.cell_info.get((i, j), (None, None, None, "–"))
                self.cell_values[(i, j)] = sym
            else:
                # Use worst-case (most negative dH / dG, or lowest Ea)
                vals = [safe_float(resolve(r, field)) for r in rows]
                vals = [v for v in vals if v is not None]
                if not vals:
                    self.cell_values[(i, j)] = "N/A"
                else:
                    if field == "Ea":
                        v = min(vals)     # lowest barrier = worst case
                    else:
                        v = min(vals)     # most negative = most exothermic / spontaneous
                    self.cell_values[(i, j)] = f"{v:+.0f}"

    # ── hit test / events ─────────────────────────────────────────────────────
    def _cell_rect(self, i, j):
        x = self.PAD + self.LABEL + j * self.CELL
        y = self.PAD + self.LABEL + i * self.CELL
        return x, y, self.CELL, self.CELL

    def _hit_test(self, px, py):
        n = len(self.chemicals)
        for i in range(n):
            for j in range(n):
                x, y, w, h = self._cell_rect(i, j)
                if x <= px < x+w and y <= py < y+h:
                    return (i, j)
        return None

    def mouseMoveEvent(self, e):
        hit = self._hit_test(e.x(), e.y())
        if hit != self.hovered:
            self.hovered = hit
            self.update()

    def mousePressEvent(self, e):
        hit = self._hit_test(e.x(), e.y())
        if hit:
            i, j = hit
            key = (min(i,j), max(i,j))
            if i != j and key in self.data:
                self.selected = key
                self.update()
                if self.on_cell_click:
                    self.on_cell_click(key[0], key[1])

    def leaveEvent(self, e):
        self.hovered = None
        self.update()

    # ── paint ─────────────────────────────────────────────────────────────────
    def paintEvent(self, e):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setRenderHint(QPainter.TextAntialiasing)

        n = len(self.chemicals)
        if n == 0:
            painter.fillRect(self.rect(), QColor(BG))
            painter.setPen(QColor(TEXT_MUTED))
            painter.drawText(self.rect(), Qt.AlignCenter, "No data loaded")
            painter.end()
            return

        painter.fillRect(self.rect(), QColor(BG))

        C = self.CELL
        L = self.LABEL
        P = self.PAD
        font_value = QFont("Segoe UI", 7)
        font_sym   = QFont("Segoe UI", 9, QFont.Bold)
        font_label = QFont("Segoe UI", 7)

        # column headers
        painter.setFont(font_label)
        for j, name in enumerate(self.chemicals):
            x = P + L + j * C
            painter.save()
            painter.translate(x + C//2, P + L - 4)
            painter.rotate(-55)
            painter.setPen(QColor(TEXT_PRIMARY))
            painter.drawText(0, 0, name)
            painter.restore()

        # row headers
        painter.setFont(font_label)
        fm = QFontMetrics(font_label)
        for i, name in enumerate(self.chemicals):
            y    = P + L + i * C
            rect_w = L - 4
            tw   = fm.horizontalAdvance(name)
            tx   = P + rect_w - tw - 2
            ty   = y + (C + fm.ascent() - fm.descent()) // 2
            painter.setPen(QColor(TEXT_PRIMARY))
            painter.drawText(tx, ty, name)

        # cells
        for i in range(n):
            for j in range(n):
                x, y, w, h = self._cell_rect(i, j)
                key_norm    = (min(i,j), max(i,j))
                is_hover    = self.hovered == (i, j)
                is_selected = self.selected == key_norm and i != j

                if i == j:
                    bg  = QColor(C_DIAGONAL)
                    fg  = QColor(C_DIAG_TXT)
                    txt = "—"
                    is_upper = False
                elif i > j:
                    # lower-left → hazard colour + symbol
                    is_upper = False
                    if key_norm in self.cell_info:
                        c_bg, c_fg, _, sym = self.cell_info[key_norm]
                        bg  = QColor(c_bg)
                        fg  = QColor(c_fg)
                        txt = sym
                    else:
                        bg  = QColor(C_EMPTY)
                        fg  = QColor(C_EMPTY_TXT)
                        txt = "–"
                else:
                    # upper-right (i < j) → value display
                    is_upper = True
                    if key_norm in self.cell_info:
                        c_bg, c_fg, _, _ = self.cell_info[key_norm]
                        # use a lighter tint for the upper triangle
                        bg_q = QColor(c_bg)
                        bg   = bg_q.lighter(155)
                        fg   = QColor(c_bg).darker(130)
                        txt  = self.cell_values.get(key_norm, "–")
                    else:
                        bg  = QColor(C_EMPTY).lighter(110)
                        fg  = QColor(C_EMPTY_TXT)
                        txt = "–"

                if is_selected:
                    bg = bg.darker(120)
                elif is_hover and i != j:
                    bg = bg.lighter(110)

                painter.fillRect(x, y, w, h, bg)
                painter.setPen(QPen(QColor(BORDER), 0.5))
                painter.drawRect(x, y, w, h)

                # text
                if is_selected:
                    painter.setPen(QColor("#FFFFFF"))
                else:
                    painter.setPen(fg)

                if is_upper:
                    painter.setFont(font_value)
                else:
                    painter.setFont(font_sym)
                painter.drawText(x, y, w, h, Qt.AlignCenter, txt)

                if is_selected:
                    painter.setPen(QPen(QColor("#000000"), 2))
                    painter.setBrush(Qt.NoBrush)
                    painter.drawRect(x+1, y+1, w-2, h-2)

        painter.end()


# ── Energy Profile Diagram ────────────────────────────────────────────────────
class EnergyCanvas(FigureCanvas):
    def __init__(self):
        fig = Figure(figsize=(5.0, 2.8), facecolor=PANEL_BG, tight_layout=True)
        super().__init__(fig)
        self.ax = fig.add_subplot(111, facecolor="#FAFAF8")
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

    def plot(self, dH, Ea, reactant_label, product_label):
        self.ax.clear()
        self.ax.set_facecolor("#FAFAF8")
        ax = self.ax

        has_dH = dH is not None
        has_Ea = Ea is not None
        r_E  = 0.0
        p_E  = float(dH) if has_dH else 0.0
        peak = float(Ea) if has_Ea else max(30.0, abs(p_E)*0.4 + 25)

        x    = np.linspace(0, 10, 500)
        bump = peak * np.exp(-((x-5)**2)/2.2)
        base = r_E + (p_E - r_E)*(x/10)
        y    = base + bump

        line_color = "#B03030" if (has_dH and p_E < 0) else "#2060A0"
        ax.plot(x, y, color=line_color, linewidth=2.0, zorder=3, solid_capstyle='round')
        ax.fill_between(x, y, min(r_E, p_E)-20, alpha=0.08, color=line_color)

        ax.axhline(y=r_E, color="#999", linewidth=0.7, linestyle="--", xmin=0.01, xmax=0.20)
        ax.axhline(y=p_E, color="#999", linewidth=0.7, linestyle="--", xmin=0.80, xmax=0.99)

        if has_Ea:
            ax.annotate("", xy=(5, peak), xytext=(5, r_E),
                        arrowprops=dict(arrowstyle="<->", color="#6A0DAD", lw=1.2))
            ax.text(5.25, (peak+r_E)/2, f"$E_a$ = {Ea:.1f} kJ/mol",
                    color="#6A0DAD", fontsize=7.5, va="center")

        if has_dH:
            ax.annotate("", xy=(9.3, p_E), xytext=(9.3, r_E),
                        arrowprops=dict(arrowstyle="<->", color=line_color, lw=1.2))
            ax.text(9.4, (p_E+r_E)/2, r"$\Delta H$" + f" = {dH:+.0f}",
                    color=line_color, fontsize=7.5, va="center",
                    rotation=90 if abs(p_E) > 80 else 0)

        ax.text(0.3, r_E + peak*0.06, reactant_label,
                color="#333", fontsize=7.5, ha='left')
        ax.text(9.7, p_E + peak*0.06, product_label,
                color=line_color, fontsize=7.5, ha='right')

        ax.set_xlabel("Reaction coordinate", fontsize=8, color="#555", labelpad=2)
        ax.set_ylabel("Potential energy (kJ mol$^{-1}$)", fontsize=8, color="#555", labelpad=2)
        ax.tick_params(colors="#888", labelsize=7)
        for sp in ax.spines.values():
            sp.set_color("#CCC")
        self.draw()


# ── Main Application Window ──────────────────────────────────────────────────
class CRWApp(QMainWindow):
    def __init__(self):
        super().__init__()
        self.df          = None
        self.chemicals   = []
        self.data_lookup = {}   # {(i,j): [row, ...]}
        self.setWindowTitle("Chemical Reactivity Worksheet — Compatibility Matrix")
        self.setMinimumSize(1100, 700)
        self.resize(1400, 860)
        self._apply_style()
        self._build_ui()
        self._load_sample()

    def _apply_style(self):
        self.setStyleSheet(f"""
            QMainWindow, QWidget {{
                background:{BG}; color:{TEXT_PRIMARY};
                font-family:'Segoe UI','DejaVu Sans',sans-serif; font-size:13px;
            }}
            QScrollArea {{ border:none; background:{BG}; }}
            QStatusBar  {{ background:{HEADER_BG}; color:#AAAAAA;
                           font-size:11px; padding:2px 8px; }}
            QGroupBox   {{ font-size:11px; font-weight:600; color:{ACCENT};
                           border:1px solid {BORDER}; border-radius:4px;
                           margin-top:8px; padding-top:8px; background:{PANEL_BG}; }}
            QGroupBox::title {{ subcontrol-origin:margin; left:8px; padding:0 4px; }}
            QTabWidget::pane  {{ border:1px solid {BORDER}; border-radius:4px;
                                 background:{PANEL_BG}; }}
            QTabBar::tab      {{ background:#E8E8E0; color:{TEXT_SEC};
                                 padding:5px 14px; font-size:11px; }}
            QTabBar::tab:selected {{ background:{PANEL_BG}; color:{ACCENT};
                                     font-weight:600; }}
            QComboBox {{ background:{PANEL_BG}; border:1px solid {BORDER};
                         border-radius:3px; padding:3px 8px; font-size:11px; }}
        """)

    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # ── Header ────────────────────────────────────────────────────────────
        header = QWidget()
        header.setFixedHeight(52)
        header.setStyleSheet(f"background:{HEADER_BG};")
        hl = QHBoxLayout(header)
        hl.setContentsMargins(16, 0, 16, 0)

        logo = QLabel("CRW")
        logo.setStyleSheet(f"font-size:14px; font-weight:700; color:{HEADER_FG}; "
                           f"background:#1A4A7A; border-radius:4px; padding:3px 8px;")
        t1 = QLabel("Chemical Reactivity Worksheet")
        t1.setStyleSheet(f"font-size:15px; font-weight:600; color:{HEADER_FG}; margin-left:8px;")
        t2 = QLabel("Semiconductor Process Chemicals Edition")
        t2.setStyleSheet(f"font-size:11px; color:#8AACC8; margin-left:10px; padding-top:3px;")

        hl.addWidget(logo); hl.addWidget(t1); hl.addWidget(t2); hl.addStretch()

        btn_sample = QPushButton("Sample Data")
        btn_sample.setStyleSheet(self._btn_style(secondary=True))
        btn_sample.clicked.connect(self._load_sample)

        btn_load = QPushButton("Load CSV / Excel…")
        btn_load.setStyleSheet(self._btn_style())
        btn_load.clicked.connect(self._open_file)

        hl.addWidget(btn_sample); hl.addSpacing(8); hl.addWidget(btn_load)
        root.addWidget(header)

        # ── Legend + mode bar ─────────────────────────────────────────────────
        legend_bar = QWidget()
        legend_bar.setFixedHeight(38)
        legend_bar.setStyleSheet(f"background:{PANEL_BG}; border-bottom:1px solid {BORDER};")
        ll = QHBoxLayout(legend_bar)
        ll.setContentsMargins(16, 0, 16, 0)
        ll.setSpacing(10)

        legend_lbl = QLabel("Hazard level:")
        legend_lbl.setStyleSheet(f"font-size:11px; font-weight:600; color:{TEXT_SEC};")
        ll.addWidget(legend_lbl)

        for color, fg, txt in [
            (C_RED,    C_RED_TXT,    "H — High"),
            (C_ORANGE, C_ORANGE_TXT, "M — Moderate"),
            (C_YELLOW, C_YELLOW_TXT, "L — Low"),
            (C_GREEN,  C_GREEN_TXT,  "C — Compatible"),
            (C_EMPTY,  C_EMPTY_TXT,  "– — No data"),
        ]:
            sw = QLabel(txt)
            sw.setStyleSheet(f"background:{color}; color:{fg}; padding:2px 9px; "
                             f"border-radius:3px; font-size:11px; font-weight:600;")
            ll.addWidget(sw)

        ll.addStretch()

        ll.addWidget(QLabel("Upper triangle:").setStyleSheet if False else
                     self._mk_lbl("Upper triangle:", 11, TEXT_MUTED))
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(DISPLAY_MODES)
        self.mode_combo.setCurrentText("ΔG (kJ/mol)")
        self.mode_combo.currentTextChanged.connect(self._change_display_mode)
        ll.addWidget(self.mode_combo)

        root.addWidget(legend_bar)

        # ── Splitter: matrix (left) | detail (right) ──────────────────────────
        splitter = QSplitter(Qt.Horizontal)
        splitter.setHandleWidth(1)
        splitter.setStyleSheet(f"QSplitter::handle {{ background:{BORDER}; }}")

        left_scroll = QScrollArea()
        left_scroll.setWidgetResizable(True)
        left_scroll.setStyleSheet(f"background:{BG};")

        matrix_container = QWidget()
        matrix_container.setStyleSheet(f"background:{BG};")
        mcl = QVBoxLayout(matrix_container)
        mcl.setContentsMargins(16, 12, 8, 12)
        mcl.setSpacing(6)

        hdr_row = QWidget()
        hdr_l = QHBoxLayout(hdr_row)
        hdr_l.setContentsMargins(0,0,0,0)
        matrix_title = QLabel("COMPATIBILITY MATRIX")
        matrix_title.setStyleSheet(f"font-size:11px; font-weight:700; color:{ACCENT}; letter-spacing:1px;")
        hdr_l.addWidget(matrix_title)
        hdr_l.addStretch()

        tri_note = QLabel("Lower-left: hazard colour  ·  Upper-right: thermodynamic value")
        tri_note.setStyleSheet(f"font-size:10px; color:{TEXT_MUTED};")
        hdr_l.addWidget(tri_note)
        mcl.addWidget(hdr_row)

        hint = QLabel("Click any cell to view detailed reaction data")
        hint.setStyleSheet(f"font-size:11px; color:{TEXT_MUTED};")
        mcl.addWidget(hint)

        self.matrix = MatrixWidget()
        self.matrix.on_cell_click = self._on_cell_click
        mcl.addWidget(self.matrix)
        mcl.addStretch()

        left_scroll.setWidget(matrix_container)
        splitter.addWidget(left_scroll)

        # detail panel
        right_scroll = QScrollArea()
        right_scroll.setWidgetResizable(True)
        right_scroll.setStyleSheet(f"background:{BG};")

        self.detail_widget = QWidget()
        self.detail_widget.setStyleSheet(f"background:{BG};")
        self.detail_layout = QVBoxLayout(self.detail_widget)
        self.detail_layout.setContentsMargins(8, 12, 16, 12)
        self.detail_layout.setSpacing(10)
        self.detail_layout.setAlignment(Qt.AlignTop)

        self._show_placeholder()
        right_scroll.setWidget(self.detail_widget)
        splitter.addWidget(right_scroll)
        splitter.setSizes([720, 460])
        root.addWidget(splitter)

        self.status = QStatusBar()
        self.setStatusBar(self.status)
        self.status.showMessage("Ready")

    # ── Data loading ──────────────────────────────────────────────────────────
    def _open_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Open Reaction Data", "",
            "Data files (*.csv *.xlsx *.xls);;CSV (*.csv);;Excel (*.xlsx *.xls)")
        if not path:
            return
        try:
            df = pd.read_csv(path) if path.endswith(".csv") else pd.read_excel(path)
            self.df = df
            self._build_matrix()
            self.status.showMessage(f"Loaded {len(df)} reaction entries — {os.path.basename(path)}")
        except Exception as ex:
            QMessageBox.critical(self, "Error loading file", str(ex))

    def _load_sample(self):
        self.df = pd.DataFrame(SAMPLE_DATA)
        self._build_matrix()
        self.status.showMessage(f"Sample data loaded — {len(SAMPLE_DATA)} reactions")

    def _build_matrix(self):
        """
        Build chemical list and lookup table from the dataframe.
        Supports multiple reactions per chemical pair (stored as a list).
        """
        df = self.df
        names_set = {}
        for _, row in df.iterrows():
            r1 = str(resolve(row, "reactant1") or "").strip()
            r2 = str(resolve(row, "reactant2") or "").strip()
            if r1 and r1 not in names_set:
                names_set[r1] = len(names_set)
            if r2 and r2 not in names_set:
                names_set[r2] = len(names_set)

        self.chemicals = list(names_set.keys())
        idx = names_set
        lookup = {}   # {(i,j): [row, ...]}

        for _, row in df.iterrows():
            r1 = str(resolve(row, "reactant1") or "").strip()
            r2 = str(resolve(row, "reactant2") or "").strip()
            if r1 in idx and r2 in idx:
                i, j = idx[r1], idx[r2]
                key  = (min(i,j), max(i,j))
                if key not in lookup:
                    lookup[key] = []
                lookup[key].append(row)

        self.data_lookup = lookup
        self.matrix.load(self.chemicals, lookup)
        self._show_placeholder()
        n_pairs = len(lookup)
        multi   = sum(1 for v in lookup.values() if len(v) > 1)
        self.status.showMessage(
            f"{len(df)} reaction entries · {n_pairs} unique chemical pairs"
            + (f" · {multi} pairs with multiple pathways" if multi else ""))

    def _change_display_mode(self, mode):
        self.matrix.set_display_mode(mode)

    # ── Cell click → detail panel ─────────────────────────────────────────────
    def _on_cell_click(self, i, j):
        rows = self.data_lookup.get((i, j))
        if not rows:
            return
        name1 = self.chemicals[i]
        name2 = self.chemicals[j]
        self._show_detail(rows, name1, name2)
        self.status.showMessage(
            f"Selected: {name1}  +  {name2}"
            + (f"  ({len(rows)} reaction pathways)" if len(rows) > 1 else ""))

    def _show_detail(self, rows, name1, name2):
        self._clear_detail()

        # representative row for worst-case classification
        worst_cls = worst_classify(rows)
        bg_c, fg_c, hazard_label, sym = worst_cls

        ins = 0

        # ── Hazard banner ─────────────────────────────────────────────────────
        banner = QFrame()
        banner.setStyleSheet(f"background:{bg_c}; border-radius:5px;")
        bl = QHBoxLayout(banner)
        bl.setContentsMargins(14, 10, 14, 10)
        sym_lbl = QLabel(sym)
        sym_lbl.setStyleSheet(f"font-size:26px; font-weight:700; color:{fg_c}; margin-right:12px;")
        bl.addWidget(sym_lbl)
        vl = QVBoxLayout()
        vl.addWidget(self._mk_lbl(hazard_label, 12, fg_c, bold=True))
        pathway_note = (f"{len(rows)} reaction pathway(s) identified"
                        if len(rows) > 1 else "Single reaction pathway")
        vl.addWidget(self._mk_lbl(f"{name1}  +  {name2}    |    {pathway_note}", 11, fg_c))
        bl.addLayout(vl); bl.addStretch()
        self.detail_layout.insertWidget(ins, banner); ins += 1

        # ── Reaction tabs (one tab per pathway) ───────────────────────────────
        if len(rows) > 1:
            tabs = QTabWidget()
            for k, row in enumerate(rows):
                tab_w = QWidget()
                tab_l = QVBoxLayout(tab_w)
                tab_l.setContentsMargins(8, 8, 8, 8)
                tab_l.setSpacing(8)
                self._fill_reaction_tab(tab_l, row, name1, name2, k)
                rxn_id = str(resolve(row, "reaction_id") or f"Pathway {k+1}")
                tabs.addTab(tab_w, rxn_id)
            self.detail_layout.insertWidget(ins, tabs); ins += 1
        else:
            row = rows[0]
            single_w = QWidget()
            single_l = QVBoxLayout(single_w)
            single_l.setContentsMargins(0, 0, 0, 0)
            single_l.setSpacing(8)
            self._fill_reaction_tab(single_l, row, name1, name2, 0)
            self.detail_layout.insertWidget(ins, single_w); ins += 1

    def _fill_reaction_tab(self, layout, row, name1, name2, idx):
        """Populate a layout with equation, metrics, diagram, and notes for one reaction."""
        prod = str(resolve(row, "product") or "—")
        f1   = str(resolve(row, "formula1") or name1)
        f2   = str(resolve(row, "formula2") or name2)
        fp   = str(resolve(row, "formula_product") or prod)
        dH   = safe_float(resolve(row, "delta_H"))
        dG   = safe_float(resolve(row, "delta_G"))
        Ea   = safe_float(resolve(row, "Ea"))
        note = str(resolve(row, "notes") or "")

        is_exo  = dH is not None and dH < 0
        is_spon = dG is not None and dG < 0

        # ── Equation card ─────────────────────────────────────────────────────
        eq_card = self._card()
        el = QVBoxLayout(eq_card)
        el.setContentsMargins(14, 10, 14, 10); el.setSpacing(4)
        el.addWidget(self._mk_lbl("REACTION", 9, TEXT_MUTED, bold=True))
        el.addWidget(self._mk_lbl(f"{f1}  +  {f2}  →  {fp}", 16, TEXT_PRIMARY, bold=True))
        el.addWidget(self._mk_lbl(f"{name1}  +  {name2}  →  {prod}", 11, TEXT_SEC))
        if note:
            el.addSpacing(4)
            el.addWidget(self._mk_lbl(f"Note: {note}", 10, TEXT_MUTED))
        layout.addWidget(eq_card)

        # ── Metric row ────────────────────────────────────────────────────────
        dH_color = "#A02020" if is_exo  else "#1A5FA0"
        dG_color = "#1A6A40" if is_spon else "#A02020"

        row_w = QWidget(); row_w.setStyleSheet(f"background:{BG};")
        rhl = QHBoxLayout(row_w); rhl.setContentsMargins(0,0,0,0); rhl.setSpacing(8)

        rhl.addWidget(self._metric_box(
            "Enthalpy of Reaction",
            "ΔH° (kJ mol⁻¹)",
            f"{dH:+.2f}" if dH is not None else "N/A",
            "Exothermic" if is_exo else "Endothermic" if dH is not None else "",
            dH_color))
        rhl.addWidget(self._metric_box(
            "Gibbs Free Energy",
            "ΔG° (kJ mol⁻¹)",
            f"{dG:+.2f}" if dG is not None else "N/A",
            "Spontaneous (ΔG < 0)" if is_spon else "Non-spontaneous" if dG is not None else "",
            dG_color))
        rhl.addWidget(self._metric_box(
            "Activation Energy",
            "Eₐ (kJ mol⁻¹)",
            f"{Ea:.2f}" if Ea is not None else "N/A",
            ("Very low" if Ea and Ea < 50 else "Moderate" if Ea and Ea < 100
             else "High" if Ea and Ea < 200 else "Very high") if Ea is not None else "",
            "#5A2080"))
        layout.addWidget(row_w)

        # ── Thermodynamic summary table ────────────────────────────────────────
        sum_card = self._card()
        scl = QVBoxLayout(sum_card)
        scl.setContentsMargins(14, 10, 14, 10); scl.setSpacing(0)
        scl.addWidget(self._mk_lbl("THERMODYNAMIC SUMMARY", 9, TEXT_MUTED, bold=True))
        scl.addSpacing(4)

        tbl_rows = [
            ("Reaction type",
             ("Exothermic" if is_exo else "Endothermic") if dH is not None else "—",
             dH_color),
            ("Spontaneity",
             ("Spontaneous (ΔG° < 0)" if is_spon else "Non-spontaneous (ΔG° ≥ 0)") if dG is not None else "—",
             dG_color),
            ("ΔH° (kJ mol⁻¹)",   f"{dH:+.3f}" if dH is not None else "—",  dH_color),
            ("ΔG° (kJ mol⁻¹)",   f"{dG:+.3f}" if dG is not None else "—",  dG_color),
            ("Eₐ (kJ mol⁻¹)",    f"{Ea:.3f}"  if Ea is not None else "—",  "#5A2080"),
        ]
        for k, v, c in tbl_rows:
            rw = QWidget(); rw.setStyleSheet(f"background:{PANEL_BG};")
            rl = QHBoxLayout(rw); rl.setContentsMargins(0, 4, 0, 4)
            rl.addWidget(self._mk_lbl(k, 11, TEXT_SEC))
            rl.addStretch()
            rl.addWidget(self._mk_lbl(v, 11, c, bold=True))
            sep = QFrame(); sep.setFrameShape(QFrame.HLine)
            sep.setStyleSheet(f"background:{BORDER}; max-height:1px;")
            scl.addWidget(rw); scl.addWidget(sep)
        layout.addWidget(sum_card)

        # ── Energy profile diagram ─────────────────────────────────────────────
        diag_card = self._card()
        dcl = QVBoxLayout(diag_card)
        dcl.setContentsMargins(10, 8, 10, 8)
        dcl.addWidget(self._mk_lbl("POTENTIAL ENERGY PROFILE", 9, TEXT_MUTED, bold=True))
        canvas = EnergyCanvas()
        canvas.plot(dH, Ea, f"{f1} + {f2}", fp)
        dcl.addWidget(canvas)
        layout.addWidget(diag_card)

    # ── Detail helpers ────────────────────────────────────────────────────────
    def _show_placeholder(self):
        self._clear_detail()
        ph = QLabel("Select a cell in the compatibility matrix\nto view reaction details.")
        ph.setAlignment(Qt.AlignCenter)
        ph.setStyleSheet(f"color:{TEXT_MUTED}; font-size:13px; padding:60px 20px; "
                         f"font-style:italic;")
        self.detail_layout.addWidget(ph)

    def _clear_detail(self):
        while self.detail_layout.count():
            item = self.detail_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

    def _card(self):
        f = QFrame()
        f.setStyleSheet(f"background:{PANEL_BG}; border:1px solid {BORDER}; border-radius:5px;")
        return f

    def _mk_lbl(self, text, size=13, color=TEXT_PRIMARY, bold=False):
        l = QLabel(text)
        w = "600" if bold else "400"
        l.setStyleSheet(f"font-size:{size}px; font-weight:{w}; color:{color};")
        l.setWordWrap(True)
        return l

    def _metric_box(self, title, subtitle, value, note, color):
        f = QFrame()
        f.setStyleSheet(f"background:{PANEL_BG}; border:1px solid {BORDER}; border-radius:5px;")
        l = QVBoxLayout(f)
        l.setContentsMargins(12, 10, 12, 10); l.setSpacing(2)
        l.addWidget(self._mk_lbl(title,    10, TEXT_SEC, bold=True))
        l.addWidget(self._mk_lbl(subtitle, 9,  TEXT_MUTED))
        l.addWidget(self._mk_lbl(value,    20, color, bold=True))
        if note:
            l.addWidget(self._mk_lbl(note, 9, color))
        return f

    def _btn_style(self, secondary=False):
        if secondary:
            return (f"QPushButton{{background:#2C3E50;color:#CCCCCC;border:1px solid #3A4F63;"
                    f"border-radius:4px;padding:6px 14px;font-size:12px;}}"
                    f"QPushButton:hover{{background:#34495E;color:white;}}")
        return (f"QPushButton{{background:{ACCENT};color:white;border:none;"
                f"border-radius:4px;padding:6px 16px;font-size:12px;font-weight:600;}}"
                f"QPushButton:hover{{background:#1E5A9A;}}"
                f"QPushButton:pressed{{background:#163E6C;}}")


def main():
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    w = CRWApp()
    w.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
