#!/usr/bin/env python3
# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Required Notice: Copyright (c) 2026 wuvshroom
# Required Notice: Official repository: https://github.com/wuvshroom/Sony-F-828-RGBE-RAW-Color-Converter
# Free for noncommercial use. See LICENSE. Selling this software, a modified version of it, or paid
# support for it is not permitted. Modified versions must link to the official repository above in
# their documentation.
"""
Sony DSC-F828 RGBE RAW converter  -  v21

  pip install -r requirements.txt     (PySide6 numpy scipy rawpy tifffile Pillow numba)
  (optional)  pip install imagecodecs      -> JPEG XL, LZW / Zstandard TIFF, more JPEG 2000 / AVIF
              pip install pillow-heif      -> HEIF / HEIC (source only: GPL, so not in the .exe)
              pip install OpenEXR          -> OpenEXR
  The two Lightroom camera profiles (Sony DSC-F828 IDC Real / Standard.dcp) go
  next to this file or in a "profiles" folder beside it, for the DNG "Sony look".

The sensor maths (black levels, RGBE white balance, ForwardMatrix, bilinear
RGBE demosaic, highlight roll-off, IR false colour) is unchanged from v15.
Everything new is layered around it:

  * white balance expressed as Kelvin + tint (as-shot / auto / presets / picker)
  * crop, straighten, 90-degree rotation, flip, zoom + drag-to-pan viewer
  * live RGB histogram and clipping overlay
  * file library with thumbnails, drag & drop, check-to-batch
  * per-image edits, "sync edits to checked images"
  * TIFF / JPEG / PNG / WebP / AVIF export with per-format quality controls
  * selectable output colour space with a matching embedded ICC profile
  * EXIF + GPS copied from the .SRF into every exported file
  * preview resolution / compression-simulation panel

New in v17:

  * DNG export (linear or mosaic) carrying your colour matrices, so Lightroom
    treats the file as a raw
  * optional edge-aware RGBE demosaic (per image)
  * optional highlight reconstruction from the channels that did not clip
  * thumbnails, the sharpened preview and exports run on background threads

New in v18:

  * "Sony colour (Image Data Converter)" rendering, switchable per image next
    to the default rendering. Reproduces Image Data Converter SR's 'Real'
    (or 'Standard') output: Sony's own 4x3 RGBE matrix followed by the tone
    curve the camera writes into the .SRF. Measured against IDC SR exports:
    about 1-4 / 255 mean difference in sRGB.
  * "As shot" white balance now comes from the camera's embedded preview.
    The WB values stored in the .SRF (which LibRaw reports) are the same in
    every file, so they were not the real as-shot setting.
  * Fixed black level is 492. The masked-border measurement ignores the junk
    values some files carry at the far end of the masked strip.

New in v19:

  * "Sony colour" is now exact. Image Data Converter SR turned out to run a
    software copy of the camera's own colour processor, set up from a block of
    camera registers stored (encrypted) in every .SRF. v19 reads those registers
    and runs the same steps: Sony's 4x3 RGBE matrix, white balance applied after
    the matrix, the camera tone curve, then the camera's luma / colour-difference
    stage with its per-shot 'Real' hue and saturation coefficients. Against IDC
    SR's own 16-bit exports of 11 test shots (natural scenes and a colour chart
    under five WB settings) it is within about 0.3 / 255 RMS, 1 / 255 at the
    99th percentile, where v18 was off by up to 30 / 255 on saturated colours.
  * "As shot" white balance is read from the camera registers (exact, instant).
    The preview-based estimate is kept only as a fallback.
  * New black level source "Camera (stored in the file)", now the default: the
    per-file black level the camera recorded, which is what IDC SR uses.

New in v20:

  * Image Data Converter's own demosaic, recreated and now the
    default: smooth colour planes with a sharp brightness from the green and
    emerald photosites, and IDC's colour kill on the hardest edges. In the
    default rendering it gives about 40 % less colour noise in the shadows than
    the edge-aware demosaic and no colour fringes on fine lines.
  * Sony colour in IDC's own arithmetic: full-size exports and their export
    preview run IDC's colour processor bit for bit (its integer steps, 8-bit
    luma and chroma, 4:2:2 chroma, luma noise filter and 16-bit output step).
    With IDC's demosaic they match IDC SR's own TIFFs to 0.64 / 255 RMS over
    every pixel of the 11 test shots and 0.10 / 255 on flat colour (v19: 5.3
    and 0.24, because only smooth areas matched). The 0.9945 output factor v19
    measured is IDC's 255.5 / 257, and IDC moves four of the processor's
    thresholds on every render, which v20 now does too (deeper shadow colour).
    The preview keeps the faster floating-point version (0.2 / 255 on flat
    colour).
  * IDC's own white-balance presets with Sony colour: daylight, cloudy, shade,
    tungsten, fluorescent and flash use the gains IDC applies (the camera
    records the same numbers for its own presets).
  * The edge-aware demosaic works again: v19 fell back to bilinear on every
    F828 file (the frame is 2460 x 3287, an odd width). Now 2.5x faster too.
  * Export preview: the viewer can show the picture exactly as the export file
    will hold it (format, quality or target size, bit depth, colour space,
    resize, output sharpening), with its file size and what the compression
    changed.
  * New export dialog with presets, JPEG XL, HEIF, JPEG 2000, OpenEXR and BMP
    beside TIFF / DNG / PNG / JPEG / WebP / AVIF, resizing (long or short edge,
    width, height, percent), output sharpening for screen / glossy / matte,
    file-size targets and metadata choices.
  * Lightroom / Camera Raw camera profiles fitted to IDC's 'Real' and
    'Standard' (in the "profiles" folder). A DNG can embed one with the shot's
    exposure, so Lightroom renders it as IDC does (within about 0.4 / 255 on
    smooth areas, as the DNG SDK's renderer shows it).
  * Lens corrections: lateral chromatic aberration (automatic or by hand) and
    purple / green fringe removal; colour noise reduction; hot / dead pixel
    removal.
  * The slow tools now run on every core.

New in v20.1:

  * About 4x faster full-size exports with Sony colour, and faster opening and
    previews, with output identical to v20 bit for bit. IDC's colour processor,
    its output step and its demosaic are compiled with Numba (optional: without
    it the same steps run in numpy, slower); black subtraction, curve encoding
    and the preview's downsizing run on every core. The first launch compiles
    the fast paths in the background (about 15 s) and keeps them on disk.

New in v21:

  * A new interface: the picture fills the window edge to edge and clear
    glass panels float over it (library on the left, Develop on the right,
    the tools along the top). The glass bends the picture at its rim like a
    drop of water and lays a light smoke tint over the middle; the accent
    colour, tint, blur, rim strength and motion are in the Appearance menu
    (the gear at the top right, or Ctrl+,).
  * Every control moves on springs: switches, sliders, section cards, menus,
    panels and the scope. Motion in the Appearance menu is Calm (things ease
    into place, nothing overshoots), Lively (jelly springs, a droplet knob
    that stretches as you drag it) or Off; the system's reduced-motion
    setting also turns it off. F1 lists every keyboard shortcut.
  * New starting settings: Sony Real colour, As shot white balance, the
    edge-aware demosaic, the camera's black level, everything else off or
    neutral (highlight roll-off off). "..." in the Develop panel saves your
    current settings as the starting settings for new images, or goes back
    to the built-in ones.
  * The preview opens at 100 % resolution with "draft while adjusting" on.
  * The histogram floats over the picture: drag it anywhere and it snaps to
    the nearest corner. Right-click it for its size, channels, linear or log
    scale, resolution and clipping markers, or switch it to a waveform, RGB
    parade or vectorscope.
  * Each Develop section has its own on / off switch and reset, undo / redo
    per image (Ctrl+Z / Ctrl+Y), and Before shows the starting settings.
  * Sliders never wait for the picture: the quick draft and the scope are
    worked out on threads of their own, so the window keeps up with the mouse
    and the picture follows as fast as the computer can make it.

Run:   python f828_converter.py            (or pass .SRF files / folders as arguments)
Build: pyinstaller f828_converter.spec      (one .exe, with the profiles and the codecs installed)

The file is split in two halves: PART 1 is pure processing (no Qt), PART 2 is
the interface.
"""

import collections
import concurrent.futures
import datetime
import functools
import gc
import io
import json
import math
import os
import re
import struct
import sys
import tempfile
import threading
import time
import traceback
import zlib
from dataclasses import asdict, dataclass, replace
from typing import Optional

import numpy as np
import rawpy
import tifffile as tiff
from PIL import Image
from PIL import features as pil_features
from scipy.ndimage import (affine_transform, convolve, convolve1d, correlate1d, gaussian_filter,
                           map_coordinates, maximum_filter, median_filter, minimum_filter,
                           uniform_filter)

# Numba (optional) compiles the slow integer steps of IDC's processor and demosaic to
# machine code. Without it the same steps run in numpy with identical results, only
# slower. F828_NO_NUMBA=1 turns it off (for comparing the two).
try:
    if os.environ.get("F828_NO_NUMBA"):
        raise ImportError("turned off by F828_NO_NUMBA")
    import numba
    HAVE_NUMBA = True
except Exception:
    numba = None
    HAVE_NUMBA = False


# The compiled code is cached on disk (beside this file, or for the .exe in the user's
# cache folder), so only the first run compiles. Only the app itself (this file run as
# the main program, or the .exe) uses the cache: a cache entry names the module that
# compiled it, and this file imported or exec'd by a tool or test runs under another
# name, so it compiles afresh instead of reading entries it could not use.
_NUMBA_CACHE = __name__ == "__main__"


def _kernel(fn):
    """Compiled with Numba when it is installed (releases the GIL, so the develop threads
    run in parallel); otherwise the plain function, which is then never called."""
    return numba.njit(nogil=True, cache=_NUMBA_CACHE)(fn) if HAVE_NUMBA else fn
from PySide6.QtCore import (QByteArray, QElapsedTimer, QEvent, QObject, QPoint, QPointF, QRect,
                          QRectF, QSettings, QSize, QStandardPaths, Qt, QThread, QTimer, QUrl, Signal, qVersion)
from PySide6.QtGui import (QBrush, QColor, QCursor, QDesktopServices, QFont, QFontMetricsF, QIcon,
                         QImage, QKeySequence, QLinearGradient, QPainter, QPainterPath, QPalette,
                         QPen, QPixmap, QPolygonF, QRegion, QShortcut, QTransform)
from PySide6.QtWidgets import (QAbstractButton, QAbstractItemView, QAbstractSpinBox, QApplication,
                             QComboBox, QDialog, QFileDialog, QFrame, QGraphicsOpacityEffect,
                             QHBoxLayout, QLabel, QLineEdit, QListWidget, QListWidgetItem,
                             QMessageBox, QScrollArea, QSizePolicy, QSpinBox, QStackedWidget,
                             QStyle, QStyledItemDelegate, QToolTip, QVBoxLayout, QWidget)
try:                                     # icons are drawn from SVG when QtSvg is there
    from PySide6.QtSvg import QSvgRenderer
except Exception:
    QSvgRenderer = None

APP_NAME = "F828 RGBE Converter"
APP_VERSION = "21.1.4"
SOFTWARE_TAG = f"{APP_NAME} v{APP_VERSION}"
RAW_EXTENSIONS = (".srf",)

# =====================================================================
# PART 1  -  PROCESSING (no Qt below until PART 2)
# =====================================================================

# ==========================================
# --- BLACK / WHITE LEVEL SETTINGS ---
# ==========================================

# Typical F828 black level (masked border at ISO 64, normal exposure times). Used by
# "Fixed" mode. Long exposures read a little higher (about 496 at 4 s), which the
# per-file "border" mode picks up; Image Data Converter follows the per-file value.
FIXED_BLACK_RGBE = np.array([492.0, 492.0, 492.0, 492.0], dtype=np.float32)
FALLBACK_WHITE = 16368.0     # 0x3FF0, the F828's 14-bit clipping point

# "Masked border" mode: median of the light-shielded strip right of the image,
# skipping the columns nearest the image (they can catch scene light) and the
# last 17 sensor columns (LibRaw skips those for the F828 as well).
OB_SKIP_NEAR = 8
OB_SKIP_FAR = 17

BLACK_MODES = [
    ("Camera (stored in the file, as Image Data Converter)", "camera"),
    ("Masked border, robust (measured per file)", "border"),
    ("Fixed value (492)", "fixed"),
    ("LibRaw per-file value (old behaviour)", "libraw"),
]

# ==========================================
# --- COLOUR CONSTANTS ---
# ==========================================

WB_DAYLIGHT_RGBE = np.array([2.094020, 0.917032, 1.222377, 1.203671], dtype=np.float32)

# ForwardMatrix2: white-balanced camera RGBE -> XYZ D50
RGBE_TO_XYZ_D50 = np.array([
    [ 0.7280,  0.2722,  0.0204, -0.0563],
    [ 0.3960,  0.6731, -0.2624,  0.1933],
    [ 0.0327, -0.2171,  0.9509,  0.0586]
], dtype=np.float32)

# XYZ D50 -> linear sRGB D65, Bradford-adapted
XYZD50_TO_SRGB = np.array([
    [ 3.1338561, -1.6168667, -0.4906146],
    [-0.9787684,  1.9161415,  0.0334540],
    [ 0.0719453, -0.2289914,  1.4052427]
], dtype=np.float32)

RGBE_TO_SRGB = XYZD50_TO_SRGB @ RGBE_TO_XYZ_D50      # 3x4

# ColorMatrix2 (XYZ D65 -> un-balanced camera RGBE), the Adobe / dcraw table
# for the DSC-F828.  WB_DAYLIGHT_RGBE above is exactly 1 / (this @ D65), so the
# Kelvin model below and the v15 daylight multipliers agree.  It is used ONLY
# to translate Kelvin + tint <-> channel multipliers, never for colour rendering.
XYZ_TO_RGBE = np.array([
    [ 0.7924, -0.1910, -0.0777],
    [-0.8226,  1.5459,  0.2998],
    [-0.1517,  0.2199,  0.6818],
    [-0.7242,  1.1401,  0.3481]
], dtype=np.float64)

BILINEAR_KERNEL = np.array([[1, 2, 1],
                            [2, 4, 2],
                            [1, 2, 1]], dtype=np.float32)

XYZ_D50 = np.array([0.96422, 1.0, 0.82521])
XYZ_D65 = np.array([0.95047, 1.0, 1.08883])

# ==========================================
# --- WHITE BALANCE: KELVIN + TINT ---
# ==========================================
# Same convention as Lightroom / the DNG SDK: the pair describes the LIGHT.
# Temperature is the nearest point on the black-body locus; tint is the distance
# from the locus in CIE 1960 uv, x3000, positive = greener light (so the image
# is pushed towards magenta to compensate).

TEMP_MIN, TEMP_MAX = 2000.0, 20000.0
TINT_MIN, TINT_MAX = -150.0, 150.0
TINT_SCALE = 3000.0


def planck_uv(t):
    """CIE 1960 uv of a black body at t Kelvin (Krystek 1985 rational fit)."""
    u = ((0.860117757 + 1.54118254e-4 * t + 1.28641212e-7 * t * t)
         / (1.0 + 8.42420235e-4 * t + 7.08145163e-7 * t * t))
    v = ((0.317398726 + 4.22806245e-5 * t + 4.20481691e-8 * t * t)
         / (1.0 - 2.89741816e-5 * t + 1.61456053e-7 * t * t))
    return u, v


def _locus_normal(t):
    """Unit vector perpendicular to the locus at t, pointing to the green (+v) side."""
    d = t * 1e-3
    u1, v1 = planck_uv(t - d)
    u2, v2 = planck_uv(t + d)
    tu, tv = u2 - u1, v2 - v1
    n = math.hypot(tu, tv)
    nu, nv = tv / n, -tu / n
    if nv < 0:
        nu, nv = -nu, -nv
    return nu, nv


def temp_tint_to_xy(temp, tint):
    u, v = planck_uv(temp)
    nu, nv = _locus_normal(temp)
    u += nu * tint / TINT_SCALE
    v += nv * tint / TINT_SCALE
    d = 2.0 * u - 8.0 * v + 4.0
    return 3.0 * u / d, 2.0 * v / d


def xy_to_temp_tint(x, y):
    d = -2.0 * x + 12.0 * y + 3.0
    u, v = 4.0 * x / d, 6.0 * y / d

    def dist2(mired):
        pu, pv = planck_uv(1e6 / mired)
        return (pu - u) ** 2 + (pv - v) ** 2

    # golden-section search in mired (the locus is close to uniform there)
    lo, hi = 1e6 / 60000.0, 1e6 / 1000.0
    g = (math.sqrt(5.0) - 1.0) / 2.0
    a, b = hi - g * (hi - lo), lo + g * (hi - lo)
    fa, fb = dist2(a), dist2(b)
    for _ in range(70):
        if fa < fb:
            hi, b, fb = b, a, fa
            a = hi - g * (hi - lo)
            fa = dist2(a)
        else:
            lo, a, fa = a, b, fb
            b = lo + g * (hi - lo)
            fb = dist2(b)
    temp = 1e6 / (0.5 * (lo + hi))
    pu, pv = planck_uv(temp)
    nu, nv = _locus_normal(temp)
    tint = ((u - pu) * nu + (v - pv) * nv) * TINT_SCALE
    return temp, tint


def wb_from_temp_tint(temp, tint):
    """RGBE channel multipliers for a light of the given Kelvin + tint.
    Smallest multiplier is 1.0, so clipped highlights stay neutral (as in v15)."""
    x, y = temp_tint_to_xy(float(temp), float(tint))
    xyz = np.array([x / y, 1.0, (1.0 - x - y) / y])
    neutral = XYZ_TO_RGBE @ xyz
    # Extreme settings (e.g. 2000 K with a strong green tint) describe a light the
    # sensor would see no blue from at all; cap the gain ratio at 50x instead.
    neutral = np.maximum(neutral, 0.02 * neutral.max())
    m = 1.0 / neutral
    return (m / m.min()).astype(np.float32)


def temp_tint_from_wb(mult, rgb_only=False):
    """Inverse of wb_from_temp_tint. `mult` are R,G,B(,E) multipliers. Returns
    (temp, tint) or None if the multipliers do not describe a plausible light."""
    m = np.asarray(mult, dtype=np.float64)
    if m.size < 3 or not np.all(np.isfinite(m)) or np.any(m[:3] <= 0):
        return None
    try:
        if rgb_only or m.size < 4 or m[3] <= 0:
            xyz = np.linalg.solve(XYZ_TO_RGBE[:3], 1.0 / m[:3])
        else:
            xyz = np.linalg.lstsq(XYZ_TO_RGBE, 1.0 / m[:4], rcond=None)[0]
    except np.linalg.LinAlgError:
        return None
    s = float(xyz.sum())
    if s <= 0 or xyz[1] <= 0:
        return None
    temp, tint = xy_to_temp_tint(xyz[0] / s, xyz[1] / s)
    if not (math.isfinite(temp) and math.isfinite(tint)):
        return None
    return temp, tint


def clamp_temp_tint(tt):
    return (float(min(max(tt[0], TEMP_MIN), TEMP_MAX)),
            float(min(max(tt[1], TINT_MIN), TINT_MAX)))


# What v15 always used: the light for which the colour matrix is neutral (D65).
D65_TEMP_TINT = clamp_temp_tint(temp_tint_from_wb(WB_DAYLIGHT_RGBE))

# (label, key, (kelvin, tint) or None when it is computed per file)
WB_PRESETS = [
    ("As shot", "asshot", None),
    ("Auto", "auto", None),
    ("Daylight", "daylight", (5500.0, 10.0)),
    ("Cloudy", "cloudy", (6500.0, 10.0)),
    ("Shade", "shade", (7500.0, 10.0)),
    ("Tungsten", "tungsten", (2850.0, 0.0)),
    ("Fluorescent", "fluorescent", (3800.0, 21.0)),
    ("Flash", "flash", (5500.0, 0.0)),
    ("D65 neutral (v15 look)", "d65", D65_TEMP_TINT),
    ("Custom", "custom", None),
]
WB_PRESET_VALUES = {key: tt for _, key, tt in WB_PRESETS}

# Image Data Converter SR's own white-balance presets for the F828, as the gains its
# colour processor applies after the matrix: (R, B) x 256 with G = 256 (the camera's
# daylight, fluorescent and incandescent settings give the same numbers). With Sony
# colour these presets match IDC's exactly.
IDC_WB_PRESETS = {"daylight": (565, 539), "cloudy": (705, 439), "shade": (775, 389),
                  "tungsten": (291, 1100), "fluorescent": (419, 835), "flash": (628, 504)}


def idc_preset_wb(key):
    """IDC's after-matrix gains (R, G, B) for one of its presets."""
    r, b = IDC_WB_PRESETS[key]
    return np.array([r / 256.0, 1.0, b / 256.0], dtype=np.float32)


def uses_idc_preset(edit, sensor):
    """Sony colour with camera registers and one of IDC's presets: the preset's own gains."""
    return (edit.wb_preset in IDC_WB_PRESETS and getattr(edit, "render", "default") == "sony"
            and not edit.ir and sensor.get("camera") is not None)


def auto_white_balance(rgbe):
    """Robust grey-world estimate on black-subtracted, normalised, UN-balanced
    RGBE data. Ignores clipped and near-black pixels, then iterates towards the
    pixels that are closest to neutral. Returns (temp, tint) or None."""
    px = np.asarray(rgbe, dtype=np.float32).reshape(-1, 4)
    if px.shape[0] > 400_000:
        px = px[:: px.shape[0] // 400_000 + 1]
    ok = (px.max(axis=1) < 0.90) & (px.min(axis=1) > 0.004)
    px = px[ok]
    if px.shape[0] < 64:
        return None
    mean = px.mean(axis=0).astype(np.float64)
    for _ in range(4):
        bal = px / mean
        lum = bal.mean(axis=1, keepdims=True)
        dev = np.abs(bal - lum).max(axis=1) / np.maximum(lum[:, 0], 1e-6)
        near = dev < 0.20
        if near.sum() < max(64, px.shape[0] // 50):
            break
        mean = px[near].mean(axis=0).astype(np.float64)
    tt = temp_tint_from_wb(1.0 / np.maximum(mean, 1e-6))
    return None if tt is None else clamp_temp_tint(tt)


def picked_white_balance(rgbe_patch):
    """Kelvin + tint that makes the given patch of un-balanced RGBE neutral."""
    px = np.asarray(rgbe_patch, dtype=np.float64).reshape(-1, 4)
    mean = px.mean(axis=0)
    if px.size == 0 or np.any(mean <= 1e-5) or mean.max() >= 0.98:
        return None                      # too dark or clipped to be trusted
    tt = temp_tint_from_wb(1.0 / mean)
    return None if tt is None else clamp_temp_tint(tt)


# ==========================================
# --- OUTPUT COLOUR SPACES + ICC PROFILES ---
# ==========================================

BRADFORD = np.array([[ 0.8951,  0.2664, -0.1614],
                     [-0.7502,  1.7135,  0.0367],
                     [ 0.0389, -0.0685,  1.0296]])


def bradford_adapt(src_white, dst_white):
    gain = (BRADFORD @ dst_white) / (BRADFORD @ src_white)
    return np.linalg.inv(BRADFORD) @ np.diag(gain) @ BRADFORD


def rgb_to_xyz_matrix(primaries, white_xyz):
    p = np.array([[x / y for x, y in primaries],
                  [1.0, 1.0, 1.0],
                  [(1.0 - x - y) / y for x, y in primaries]])
    return p * (np.linalg.inv(p) @ white_xyz)


_PRIM_SRGB = ((0.640, 0.330), (0.300, 0.600), (0.150, 0.060))
_PRIM_P3 = ((0.680, 0.320), (0.265, 0.690), (0.150, 0.060))
_PRIM_ADOBE = ((0.640, 0.330), (0.210, 0.710), (0.150, 0.060))
_PRIM_PROPHOTO = ((0.7347, 0.2653), (0.1596, 0.8404), (0.0366, 0.0001))
_PRIM_REC2020 = ((0.708, 0.292), (0.170, 0.797), (0.131, 0.046))

# key -> definition.  trc: ("srgb",) | ("rec709",) | ("gamma", g) | ("linear",)
COLOR_SPACES = {
    "srgb": dict(label="sRGB", icc_name="sRGB IEC61966-2.1 (F828 Converter)",
                 primaries=_PRIM_SRGB, white=XYZ_D65, trc=("srgb",),
                 note="Safest choice. Web, email, most printers and screens."),
    "p3": dict(label="Display P3", icc_name="Display P3 (F828 Converter)",
               primaries=_PRIM_P3, white=XYZ_D65, trc=("srgb",),
               note="Wider reds and greens. Recent Apple / wide-gamut screens."),
    "adobergb": dict(label="Adobe RGB (1998)", icc_name="Adobe RGB (1998) compatible (F828 Converter)",
                     primaries=_PRIM_ADOBE, white=XYZ_D65, trc=("gamma", 563.0 / 256.0),
                     note="Wider greens and cyans. Common for print workflows."),
    "prophoto": dict(label="ProPhoto RGB", icc_name="ProPhoto RGB compatible (F828 Converter)",
                     primaries=_PRIM_PROPHOTO, white=XYZ_D50, trc=("gamma", 461.0 / 256.0),
                     note="Largest gamut; what Lightroom works in internally. Use 16-bit."),
    "rec2020": dict(label="Rec. 2020", icc_name="Rec. 2020 (F828 Converter)",
                    primaries=_PRIM_REC2020, white=XYZ_D65, trc=("rec709",),
                    note="Very wide gamut, video / HDR pipelines. Use 16-bit."),
    "linsrgb": dict(label="Linear sRGB (gamma 1.0)", icc_name="Linear sRGB (F828 Converter)",
                    primaries=_PRIM_SRGB, white=XYZ_D65, trc=("linear",),
                    note="Scene-linear, sRGB primaries. For compositing / measurement. Use 16-bit."),
    "linprophoto": dict(label="Linear ProPhoto (gamma 1.0)", icc_name="Linear ProPhoto (F828 Converter)",
                        primaries=_PRIM_PROPHOTO, white=XYZ_D50, trc=("linear",),
                        note="Scene-linear, widest gamut. Closest to an untouched raw. Use 16-bit."),
}
COLOR_SPACE_ORDER = ["srgb", "p3", "adobergb", "prophoto", "rec2020", "linsrgb", "linprophoto"]


def xyz_d50_to_rgb(space):
    """3x3 matrix: XYZ (D50) -> linear RGB of the given output space."""
    if space == "srgb":
        return XYZD50_TO_SRGB.astype(np.float64)       # v15's exact constants
    cs = COLOR_SPACES[space]
    native = rgb_to_xyz_matrix(cs["primaries"], cs["white"])
    return np.linalg.inv(native) @ bradford_adapt(XYZ_D50, cs["white"])


def camera_to_rgb(space):
    """3x4 matrix: white-balanced camera RGBE -> linear RGB of the output space."""
    return (xyz_d50_to_rgb(space) @ RGBE_TO_XYZ_D50.astype(np.float64)).astype(np.float32)


def encode_trc(lin, space):
    """Linear [0,1] -> encoded [0,1] with the output space's transfer curve."""
    trc = COLOR_SPACES[space]["trc"]
    if trc[0] == "linear":
        return lin
    if trc[0] == "srgb":
        return np.where(lin <= 0.0031308, 12.92 * lin,
                        1.055 * np.power(lin, 1.0 / 2.4) - 0.055).astype(np.float32)
    if trc[0] == "rec709":
        return np.where(lin < 0.018, 4.5 * lin,
                        1.099 * np.power(lin, 0.45) - 0.099).astype(np.float32)
    return np.power(lin, np.float32(1.0 / trc[1])).astype(np.float32)


def _decode_trc_samples(space, n):
    """Encoded -> linear, sampled on n points (for the ICC tone curve)."""
    v = np.linspace(0.0, 1.0, n)
    kind = COLOR_SPACES[space]["trc"][0]
    if kind == "srgb":
        return np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4)
    return np.where(v < 0.081, v / 4.5, ((v + 0.099) / 1.099) ** (1.0 / 0.45))


def _s15f16(x):
    return struct.pack(">i", int(round(float(x) * 65536.0)))


def _icc_xyz(xyz):
    return b"XYZ \0\0\0\0" + b"".join(_s15f16(c) for c in xyz)


def _icc_text_desc(text):
    a = text.encode("ascii", "replace") + b"\0"
    return (b"desc\0\0\0\0" + struct.pack(">I", len(a)) + a
            + b"\0" * 4 + b"\0" * 4          # unicode language + count
            + b"\0" * 2 + b"\0" + b"\0" * 67)  # scriptcode block


_ICC_CACHE = {}


def build_icc_profile(space):
    """A small ICC v2 matrix/TRC display profile describing the output space, so
    Lightroom / Photoshop / browsers interpret the exported numbers correctly."""
    if space in _ICC_CACHE:
        return _ICC_CACHE[space]
    cs = COLOR_SPACES[space]
    to_d50 = bradford_adapt(cs["white"], XYZ_D50)
    colorants = to_d50 @ rgb_to_xyz_matrix(cs["primaries"], cs["white"])   # columns = R,G,B in PCS

    trc = cs["trc"]
    if trc[0] == "linear":
        curve = b"curv\0\0\0\0" + struct.pack(">I", 0)
    elif trc[0] == "gamma":
        curve = b"curv\0\0\0\0" + struct.pack(">IH", 1, int(round(trc[1] * 256.0)))
    else:
        samples = np.round(_decode_trc_samples(space, 4096) * 65535.0).astype(">u2")
        curve = b"curv\0\0\0\0" + struct.pack(">I", samples.size) + samples.tobytes()

    chad = b"sf32\0\0\0\0" + b"".join(_s15f16(c) for c in to_d50.ravel())
    blocks = [                                   # (signature, data); identical data is shared
        (b"desc", _icc_text_desc(cs["icc_name"])),
        (b"cprt", b"text\0\0\0\0" + b"Public domain. Generated by " + SOFTWARE_TAG.encode() + b"\0"),
        (b"wtpt", _icc_xyz(cs["white"])),
        (b"chad", chad),
        (b"rXYZ", _icc_xyz(colorants[:, 0])),
        (b"gXYZ", _icc_xyz(colorants[:, 1])),
        (b"bXYZ", _icc_xyz(colorants[:, 2])),
        (b"rTRC", curve), (b"gTRC", curve), (b"bTRC", curve),
    ]
    table, body, placed = [], b"", {}
    offset = 128 + 4 + 12 * len(blocks)
    for sig, data in blocks:
        if data not in placed:
            pad = (-len(body)) % 4
            body += b"\0" * pad
            placed[data] = (offset + len(body), len(data))
            body += data
        table.append(sig + struct.pack(">II", *placed[data]))
    body += b"\0" * ((-len(body)) % 4)

    size = offset + len(body)
    now = datetime.datetime(2025, 1, 1)          # fixed date: identical bytes every run
    header = (struct.pack(">I", size) + b"\0\0\0\0" + struct.pack(">I", 0x02400000)
              + b"mntrRGB XYZ "
              + struct.pack(">6H", now.year, now.month, now.day, 0, 0, 0)
              + b"acsp" + b"MSFT" + struct.pack(">I", 0) + b"\0" * 4 + b"\0" * 4
              + b"\0" * 8 + struct.pack(">I", 0)
              + _s15f16(0.9642) + _s15f16(1.0) + _s15f16(0.8249)
              + b"\0" * 4)
    header += b"\0" * (128 - len(header))
    profile = header + struct.pack(">I", len(blocks)) + b"".join(table) + body
    _ICC_CACHE[space] = profile
    return profile


# ==========================================
# --- SONY "REAL" / "STANDARD" RENDERING (Image Data Converter SR) ---
# ==========================================
# Measured against Image Data Converter SR 16-bit TIFF exports. IDC does:
#   balanced RGBE (same white balance + normalisation as this converter)
#     -> SONY_RGBE_TO_CURVE (one matrix for both colour modes; rows sum to 1, so
#        balanced sensor white lands exactly on the top of the curve)
#     -> the tone curve the camera writes into the .SRF (SRF2 tag 0x0022 against
#        0x0020). 'Real' and 'Standard' differ ONLY in this curve.
#     -> the result is treated as sRGB-encoded. Other output spaces are made from
#        linear sRGB, which is also how IDC makes its Adobe RGB export.

RENDER_MODES = [("Default (v17 rendering)", "default"),
                ("Sony colour (Image Data Converter)", "sony")]
SONY_CURVE_MODES = [("Real", "real"), ("Standard", "standard")]

SONY_RGBE_TO_CURVE = np.array([
    [ 1.542599,  0.061028,  0.205498, -0.809125],
    [-0.152736,  0.944303, -0.273623,  0.482057],
    [-0.042805, -0.543895,  1.507271,  0.079429],
], dtype=np.float32)

_SONY_CURVE_X = [
    0, 8, 16, 24, 32, 40, 48, 56, 64, 72, 80, 88, 96, 104, 112, 120, 128, 136, 144, 152, 160, 168, 176, 184, 192,
    200, 208, 216, 224, 232, 240, 248, 256, 272, 288, 304, 320, 336, 352, 368, 384, 400, 416, 432, 448, 464, 480,
    496, 512, 544, 576, 608, 640, 672, 704, 736, 768, 800, 832, 864, 896, 928, 960, 992, 1024, 1088, 1152, 1216,
    1280, 1344, 1408, 1472, 1536, 1600, 1664, 1728, 1792, 1856, 1920, 1984, 2048, 2176, 2304, 2432, 2560, 2688,
    2816, 2944, 3072, 3200, 3328, 3456, 3584, 3712, 3840, 3968, 4095]
_SONY_CURVE_Y = {
    "real": [
        0, 13, 26, 39, 53, 66, 79, 92, 108, 122, 136, 149, 161, 172, 183, 193, 203, 212, 222, 230, 239, 247, 255,
        263, 271, 278, 285, 292, 299, 306, 312, 319, 325, 337, 349, 360, 371, 382, 392, 402, 412, 421, 430, 439,
        448, 456, 465, 473, 481, 497, 512, 526, 540, 554, 567, 580, 592, 604, 616, 627, 639, 650, 660, 671, 681,
        701, 720, 739, 757, 774, 791, 807, 823, 838, 850, 861, 871, 880, 888, 896, 903, 916, 927, 937, 946, 955,
        963, 970, 977, 983, 990, 995, 1001, 1006, 1011, 1016, 1020],
    "standard": [
        0, 9, 19, 28, 37, 46, 56, 65, 74, 84, 93, 102, 112, 121, 130, 139, 149, 158, 167, 177, 186, 195, 205, 215,
        225, 235, 245, 254, 263, 272, 280, 289, 297, 312, 327, 340, 354, 366, 378, 390, 401, 412, 423, 433, 442,
        452, 461, 470, 479, 495, 511, 526, 540, 554, 567, 580, 592, 604, 615, 626, 636, 647, 656, 666, 675, 693,
        710, 727, 742, 757, 771, 785, 798, 810, 823, 834, 846, 857, 867, 878, 888, 906, 921, 933, 944, 954, 962,
        970, 977, 984, 990, 996, 1002, 1007, 1012, 1016, 1021],
}
SONY_CURVE_X = np.array(_SONY_CURVE_X, dtype=np.float32) / 4095.0
SONY_CURVE = {k: np.array(v, dtype=np.float32) / 1023.0 for k, v in _SONY_CURVE_Y.items()}

# linear sRGB (D65) -> XYZ D50, Bradford-adapted
SRGB_LINEAR_TO_XYZ_D50 = np.array([
    [0.4360747, 0.3850649, 0.1430804],
    [0.2225045, 0.7168786, 0.0606169],
    [0.0139322, 0.0971045, 0.7141733],
], dtype=np.float64)

# R, G, B, E multipliers (G = 1) of the light SONY_RGBE_TO_CURVE was calibrated
# under: about 4400 K, tint +19 in this converter's Kelvin model.
_SONY_REF_MULT = np.array([1.824277, 1.0, 1.817585, 1.415528])


def sony_curve(x, mode="real"):
    """Sony tone curve: curve input (0..1, 1 = balanced sensor white) -> sRGB-encoded 0..1."""
    return np.interp(x, SONY_CURVE_X, SONY_CURVE[mode]).astype(np.float32)


def srgb_decode(v):
    v = np.asarray(v, dtype=np.float32)
    return np.where(v <= 0.04045, v / np.float32(12.92),
                    ((np.maximum(v, 0.0) + np.float32(0.055)) / np.float32(1.055)) ** np.float32(2.4)
                    ).astype(np.float32)


def render_sony(balanced, mode="real", gain=1.0):
    """(..., 4) balanced, normalised RGBE -> LINEAR sRGB (D65), as IDC renders it.
    `gain` is exposure as a linear factor, applied before the curve."""
    shp = balanced.shape[:-1]
    x = balanced.reshape(-1, 4) @ SONY_RGBE_TO_CURVE.T
    if gain != 1.0:
        x *= np.float32(gain)
    return srgb_decode(sony_curve(x, mode)).reshape(*shp, 3)


# ==========================================
# --- EXACT SONY COLOUR: THE CAMERA'S OWN COLOUR PROCESSOR (v19) ---
# ==========================================
# Image Data Converter SR has no colour science of its own for the F828. It runs a
# bit-exact software copy of the camera's colour processor, set up from a block of
# camera registers that every .SRF carries (encrypted, SRF2 tag 0x0003). Those hold
# the per-file black level, a digital gain, Sony's 4x3 RGBE matrix, the real as-shot
# white balance (applied AFTER the matrix) and the per-shot coefficients of the
# 'Real' colour-difference stage, which is not a matrix but a different linear map
# in each quadrant of the colour plane. IDC keeps those coefficients as shot when the
# white balance is changed; only the curve changes between Real and Standard.
# Everything below recreates that processor's behaviour, in floating point.

SRF_MASTER_KEY_PTR = 200896          # the master key sits at this offset + 4 * byte[this offset]
SRF_SRF1 = 164600                    # SRF1 directory: tag 0 = key for SRF2
SRF_REGISTER_BYTES = 7458
DSP_INPUT_SCALE = 0.25               # 14-bit sensor numbers -> the processor's 12-bit range
# IDC's export turns 8-bit luma into 255.5 / 65535 per step and 8-bit chroma into 256 C8 - C8 / 2,
# so its output is 255.5 / 257 = 0.99416 of the plain conversion (v19 measured 0.9945).
# The C8 / 2 also lowers chroma by 64 / 65535, but the stage rounds
# its chroma bytes half up, which raises them by as much on average, so the floating-point
# version takes the scale alone (on IDC's TIFFs the 64 moves its flat colour further from IDC).
DSP_OUTPUT_SCALE = 255.5 / 65535.0     # per 8-bit step
# Input positions of the processor's 97-point segmented tone-curve table (12-bit in).
DSP_CURVE_X = np.array([0] + [8 * i for i in range(1, 33)] + [256 + 16 * i for i in range(1, 17)] +
                       [512 + 32 * i for i in range(1, 17)] + [1024 + 64 * i for i in range(1, 17)] +
                       [2048 + 128 * i for i in range(1, 17)], dtype=np.float32)


def _srf_keystream(key, n):
    pad = [0] * 128
    for p in range(4):
        key = (key * 48828125 + 1) & 0xffffffff
        pad[p] = key
    pad[3] = ((pad[3] << 1) | ((pad[0] ^ pad[2]) >> 31)) & 0xffffffff
    for p in range(4, 127):
        pad[p] = (((pad[p - 4] ^ pad[p - 2]) << 1) | ((pad[p - 3] ^ pad[p - 1]) >> 31)) & 0xffffffff
    out, p = [], 127
    for _ in range(n):
        p += 1
        pad[(p - 1) & 127] = pad[p & 127] ^ pad[(p + 64) & 127]
        out.append(pad[(p - 1) & 127])
    return out


def _srf_decrypt(buf, off, nwords, key):
    words = struct.unpack_from(">%dI" % nwords, buf, off)
    struct.pack_into(">%dI" % nwords, buf, off, *[w ^ k for w, k in zip(words, _srf_keystream(key, nwords))])


def _srf_ifd(buf, off):
    n = struct.unpack_from("<H", buf, off)[0]
    ents = {}
    for i in range(n):
        tag, typ, cnt, val = struct.unpack_from("<HHI4s", buf, off + 2 + 12 * i)
        ents[tag] = (typ, cnt, val)
    return ents


def read_srf_camera(path):
    """The camera registers IDC SR develops from, decoded. Raises if the file does
    not carry them (not an F828 .SRF, or damaged)."""
    with open(path, "rb") as fh:
        buf = bytearray(fh.read(SRF_MASTER_KEY_PTR + 1024 + 4))
    if len(buf) < SRF_MASTER_KEY_PTR + 4:
        raise ValueError("file too short for an F828 .SRF")
    master = struct.unpack_from(">I", buf, SRF_MASTER_KEY_PTR + buf[SRF_MASTER_KEY_PTR] * 4)[0]
    _srf_decrypt(buf, SRF_SRF1, (SRF_MASTER_KEY_PTR - SRF_SRF1) // 4, master)
    e1 = _srf_ifd(buf, SRF_SRF1)
    srf2 = struct.unpack_from("<I", buf, SRF_SRF1 + 2 + 12 * len(e1))[0]
    _srf_decrypt(buf, srf2, (SRF_MASTER_KEY_PTR - srf2) // 4, struct.unpack("<I", e1[0][2])[0])
    e2 = _srf_ifd(buf, srf2)
    base = struct.unpack("<I", e2[3][2])[0]
    d = bytes(buf[base:base + SRF_REGISTER_BYTES])
    if len(d) < SRF_REGISTER_BYTES:
        raise ValueError("camera registers missing")

    def r16(a):
        return (d[a] << 8) | d[a + 1]

    def s15(v):
        v &= 0x7fff
        return v - 0x8000 if v > 0x3fff else v

    def s8(v):
        return v - 0x100 if v > 0x7f else v

    def tag_words(t):
        typ, cnt, v = e2[t]
        off = struct.unpack("<I", v)[0]
        return [(buf[off + 2 * i] << 8) | buf[off + 2 * i + 1] for i in range(cnt)]

    cam = {
        "black": np.array([r16(a) for a in (0x424, 0x426, 0x428, 0x42a)], dtype=np.float32),     # R G B E
        "gain": (r16(0x42c) & 0x1ff) / 128.0,                                                  # digital gain
        "pregain": np.array([r16(a) & 0xfff for a in (0x434, 0x436, 0x438, 0x43a)], dtype=np.float32) / 256.0,
        "matrix": np.array([s15(r16(0x634 + 2 * i)) for i in range(12)], dtype=np.float32).reshape(3, 4) / 1024.0,
        "wb": np.array([r16(0x64c) & 0xfff, 256, r16(0x650) & 0xfff], dtype=np.float32) / 256.0,  # after the matrix
        "luma": np.array([r16(a) for a in (0x664, 0x666, 0x668)], dtype=np.float32) / 64.0,
        # colour-difference stage: cross terms by sign of the other difference, gains by sign of the result
        "cr_cross": (s8(d[0x688]), s8(d[0x68a])), "cb_cross": (s8(d[0x689]), s8(d[0x68b])),
        "cb_gain": (d[0x68c], d[0x68e]), "cr_gain": (d[0x68d], d[0x68f]),
        "cb_offset": s8(d[0x690]), "cr_offset": s8(d[0x691]),
        "contrast": d[0x679] / 128.0,
        "curve": np.array([0] + [w & 0xfff for w in tag_words(0x22)], dtype=np.float32),
        "mode": "real" if struct.unpack("<H", e2[0xfe][2][:2])[0] else "standard",
        "regs": d,                                         # the whole dump: IDC's demosaic reads it too
    }
    # IDC's luminance detail goes through its own curve (tag 0x24); in every file seen it equals the tone curve
    detail = np.array([0] + [w & 0xfff for w in tag_words(0x24)], dtype=np.float32) if 0x24 in e2 else None
    cam["detail_curve"] = detail if detail is not None and detail.size == DSP_CURVE_X.size else cam["curve"]
    if cam["curve"].size != DSP_CURVE_X.size or not 0.5 < cam["gain"] < 2.0 or cam["wb"].min() <= 0:
        raise ValueError("unexpected camera register values")
    try:                                                   # what the bit-exact processor needs
        cam["stage"] = idc_stage_registers(d, {t: tag_words(t) for t in (0x22, 0x24, 0x26) if t in e2})
        cam["post"] = idc_output_registers(d)
    except Exception:
        cam["stage"] = cam["post"] = None
    return cam


def dsp_white_balance(mult, cam):
    """White balance after the matrix (R, G, B gains, G = 1) that makes the light
    described by RGBE multipliers `mult` neutral, as the camera / IDC apply it."""
    neutral = cam["matrix"].astype(np.float64) @ (cam["pregain"] / np.asarray(mult, dtype=np.float64))
    neutral = np.maximum(neutral, 1e-6 * neutral.max())
    return (neutral[1] / neutral).astype(np.float32)


def dsp_temp_tint(cam):
    """The camera's as-shot white balance (registers) as Kelvin + tint in this
    converter's model, so the sliders show it. Exact round trip with
    dsp_white_balance(wb_from_temp_tint(...))."""
    target = np.log(cam["wb"][[0, 2]].astype(np.float64))

    def f(p):
        t = 1e6 / p[0]
        return np.log(dsp_white_balance(wb_from_temp_tint(t, p[1]), cam)[[0, 2]].astype(np.float64)) - target

    p = np.array([1e6 / 5000.0, 0.0])
    for _ in range(40):
        r = f(p)
        if np.abs(r).max() < 1e-6:
            break
        J = np.stack([(f(p + h) - r) / h[i] for i, h in enumerate((np.array([0.5, 0.0]), np.array([0.0, 0.5])))], 1)
        try:
            step = np.linalg.solve(J, -r)
        except np.linalg.LinAlgError:
            return None
        p = p + np.clip(step, -40.0, 40.0)
    if np.abs(f(p)).max() > 1e-3:
        return None
    return clamp_temp_tint((1e6 / p[0], p[1]))


def _dsp_curve(v, table):
    a = np.minimum(np.abs(v), np.float32(4095.0))
    return np.copysign(np.interp(a, DSP_CURVE_X, table).astype(np.float32), v)


def idc_thresholds(cam, mode=None, exposure=0.0):
    """The four colour-stage thresholds IDC renders with, in the stage's units: the high
    and low chroma-suppression knees, the detail-kill level and the raw-clip kill level.
    On every render (not only after an exposure change) IDC takes each register value
    through the inverse tone curve, times the exposure gain, truncates it and takes it
    through the curve again. So the values move a little
    even at 0 EV: the low knee 16 -> 14 with the Real curve and 15 with Standard, the kill
    level 160 -> 159. (11 shots: flat colour 0.115 -> 0.095 / 255 from IDC, DSC00673's dark
    areas 0.40 -> 0.23.)"""
    st = cam.get("stage")
    if st is None:
        return 3840, 256, 160, 1023
    table = cam["curve"] if mode in (None, cam["mode"]) or mode not in _SONY_CURVE_Y else _SONY_CURVE_Y[mode]
    vals = [float(v) / 4.0 for v in list(table)[:97]]               # the curve, 8-bit
    knots = [float(v) / 4.0 for v in DSP_CURVE_X]                    # its inputs, 10-bit
    r = 2.0 ** float(exposure)                                       # gain now / gain as shot

    def inverse(a):
        if a <= 0.0:
            return 0.0
        i = 0
        while i < 97 and not a <= vals[i]:
            i += 1
        i = min(max(i, 1), 96)
        lo, hi = vals[i - 1], vals[i]
        return (knots[i] - knots[i - 1]) * ((a - lo) / (hi - lo)) + knots[i - 1]

    def forward(n):
        x = float(n)
        j = 1
        while j < 96 and x > knots[j]:
            j += 1
        return int(((vals[j] - vals[j - 1]) / (knots[j] - knots[j - 1])) * (x - knots[j - 1]) + vals[j - 1])

    out = []
    for n, t in enumerate((min(st["sup_hi"] >> 4, 0xff), st["sup_lo"] >> 4, st["det_thr"], st["clip_thr"] >> 2)):
        v = inverse(float(t)) * r
        if n == 2 and r < 1.0:                   # the kill level falls 5/6 as fast as the gain
            v *= 1.0 - (1.0 - r) * 5.0 / 6.0
        out.append(forward(int(min(v, 1024.0))))
    return (out[0] & 0x1ff) << 4, out[1] << 4, out[2], (out[3] << 2) | 3


# The camera fades colour out of the deepest shadows (below luma 16, 14 in IDC) to hide
# colour noise, and IDC moves that cut-off up with the exposure gain, so brightened shadows
# turned grey (all of the picture below luma 154 at +5 EV). Since v21.0.6 there is no shadow
# cut-off at all, at any exposure, in the preview and in the exact export alike; the
# highlight fade and the edge colour kill still work as IDC's do.
SHADOW_COLOUR_CUTOFF = False


def dsp_suppression(cam, mode=None, exposure=0.0):
    """The colour stage's chroma suppression in deep shadows and highlights: (high knee, low
    knee, high slope, low slope), the knees in units of 4 x the 10-bit luma. The low slope
    is 0 (no shadow fade) unless SHADOW_COLOUR_CUTOFF is set."""
    st = cam.get("stage")
    if st is None:
        return 3840.0, 256.0, 0.5, 0.5 if SHADOW_COLOUR_CUTOFF else 0.0
    if not st["sup_en"]:
        return 1e9, -1e9, 0.0, 0.0
    hi, lo = idc_thresholds(cam, mode, exposure)[:2]
    sh = st["sup_hi_sh"]
    lo_s = st["sup_lo_g"] / 8.0 if SHADOW_COLOUR_CUTOFF else 0.0
    return float(hi), float(lo), (2.0 ** (sh - 7) if 1 <= sh <= 7 else 0.0), lo_s


def render_sony_dsp(raw12, cam, wb_post, mode="real", detail=None, kill=None, exposure=0.0):
    """(..., 4) un-balanced RGBE in the processor's 12-bit units -> LINEAR sRGB.
    The camera / IDC chain: matrix, white balance after the matrix (both clipped
    at the 12-bit top), tone curve, luma (19 R + 38 G + 7 B) / 64 with the luma
    contrast register, colour differences with the camera's chroma suppression
    in deep shadows and highlights, then the quadrant 'Real' chroma coefficients.
    `detail` and `kill` come from IDC's demosaic (demosaic_idc_frame): its
    luminance detail Yhigh - (G + E) / 2 in 12-bit units (scaled like raw12)
    and its chroma-kill factor, applied where IDC's colour stage applies them.
    `exposure` (EV, already in raw12) moves the suppression knees as IDC does.
    IDC's integer rounding, 4:2:2 chroma and output filters are in
    render_sony_exact(), which full-size exports use."""
    shp = raw12.shape[:-1]
    x = raw12.reshape(-1, 4) @ cam["matrix"].T
    np.clip(x, -2048.0, 4092.0, out=x)
    x *= np.asarray(wb_post, dtype=np.float32)
    np.clip(x, -2048.0, 4092.0, out=x)
    table = cam["curve"] if mode == cam["mode"] else np.asarray(_SONY_CURVE_Y[mode], dtype=np.float32)
    c = _dsp_curve(x, table)                      # R' G' B' on the curve's 10-bit scale
    del x
    r, g, b = c[:, 0], c[:, 1], c[:, 2]
    lw = cam["luma"]
    y = np.clip(lw[0] * r + lw[1] * g + lw[2] * b, -2048.0, 2047.0)
    if detail is not None:                        # IDC: + LUT(Yhigh) - LUT((G + E) / 2), after the luma clip
        dtable = cam.get("detail_curve", table) if mode == cam["mode"] else table
        flat = raw12.reshape(-1, 4)
        ylow = np.float32(0.5) * (flat[:, 1] + flat[:, 3])
        y += _dsp_curve(ylow + detail.reshape(-1), dtable) - _dsp_curve(ylow, dtable)
        np.clip(y, -2048.0, 2047.0, out=y)
        del flat, ylow
    st = cam.get("stage")
    ytab = idc_luma_table(cam.get("lut_y", st["lut_y"] if st else IDC_LUT_Y_IDENTITY))
    if ytab is not None:                          # the luma table (IDC's contrast), before the contrast register
        y10 = np.interp(y, IDC_LUT_Y_X, ytab).astype(np.float32)
        y10 *= np.float32(cam["contrast"])
        np.clip(y10, 0.0, 1020.0, out=y10)
    else:
        y10 = np.clip(y * np.float32(cam["contrast"]), 0.0, 1020.0)
    hi_k, lo_k, hi_s, lo_s = dsp_suppression(cam, mode, exposure)
    y4 = 4.0 * y                                  # chroma suppression in deep shadows and highlights
    sup = np.minimum(np.clip(255.0 - np.maximum(y4 - hi_k, 0.0) * hi_s, 0.0, 255.0),
                     np.clip(255.0 - np.maximum(lo_k - y4, 0.0) * lo_s, 0.0, 255.0)) / np.float32(256.0)
    if kill is not None:                          # IDC: colour differences x 1, 1/2, 1/4 or 0 at hard edges
        sup *= kill.reshape(-1)
    dr = (r - g) * sup
    db = (b - g) * sup
    t = dr + np.where(db >= 0, cam["cr_cross"][0], cam["cr_cross"][1]).astype(np.float32) / 128.0 * db
    cr = np.clip(np.where(t >= 0, cam["cr_gain"][0], cam["cr_gain"][1]).astype(np.float32) / 128.0 * t
                 + 4 * cam["cr_offset"], -508.0, 508.0)
    t = db + np.where(dr >= 0, cam["cb_cross"][0], cam["cb_cross"][1]).astype(np.float32) / 128.0 * dr
    cb = np.clip(np.where(t >= 0, cam["cb_gain"][0], cam["cb_gain"][1]).astype(np.float32) / 128.0 * t
                 + 4 * cam["cb_offset"], -508.0, 508.0)
    del c, r, g, b, dr, db, t, sup
    # Y / Cb / Cr in 8-bit units -> RGB with IDC's own coefficients (0x59c, 0x160, 0x2db, 0x717 / 1024)
    yy = y10 * np.float32(0.25)
    cb *= np.float32(0.25)
    cr *= np.float32(0.25)
    luts = cam.get("tone_luts")
    if luts is not None:                          # IDC's tone curve: the Y table on the 16-bit luma
        s16 = np.float32(255.5 * 511.0 / 512.0)   # (IDC's Y16 = 255.5 Y8, less 1 / 512)
        yy = _lut_lerp(luts[3], yy * s16) / s16
    k = np.float32(DSP_OUTPUT_SCALE)
    out = np.empty((yy.size, 3), dtype=np.float32)
    out[:, 0] = (yy + np.float32(1436 / 1024) * cr) * k
    out[:, 1] = (yy - np.float32(352 / 1024) * cb - np.float32(731 / 1024) * cr) * k
    out[:, 2] = (yy + np.float32(1815 / 1024) * cb) * k
    np.clip(out, 0.0, 1.0, out=out)
    if luts is not None:                          # ... and the R, G and B tables after YCbCr -> RGB
        for c in range(3):
            out[:, c] = _lut_lerp(luts[c], out[:, c] * np.float32(65535.0)) / np.float32(65535.0)
    return srgb_decode(out).reshape(*shp, 3)


# ---- IDC's colour processor, bit for bit ------------------------------------------
# render_sony_dsp() above is the processor in floating point (about 0.2 / 255 from
# IDC on flat colour). This is the same processor in IDC's own integer arithmetic,
# with the steps the float version leaves out, so a full-size render comes out as
# IDC's TIFF does (0.64 / 255 over all pixels, 0.10 / 255 on flat colour, from
# 0.83 and 0.22 over 11 shots). It covers the colour stage, IDC's output step and its
# YCbCr -> RGB conversion:
#  - every multiply, shift, rounding and clip of the colour stage, and its 8-bit
#    luma and chroma bytes;
#  - chroma suppression from a [1 3 3 1] / 2 filtered luma, the chroma kill, a
#    [1 1] average of R-G and B-G, and 4:2:2 chroma: both pixels of a pair get the
#    pair's Cb and Cr, and pairs start at odd sensor columns;
#  - IDC's 3x3 sigma filter on the luma, as its exported TIFFs show it
#    (thresholds 0: only neighbours equal to the centre are averaged, otherwise the
#    4 direct ones, centre weight 12; no aperture sharpening);
#  - 8 -> 16 bits as C16 = 256 C8 - C8 / 2 and Y16 = 255.5 Y8: the 0.9945 output
#    factor v19 measured is 255.5 / 257 = 0.99416, and the chroma sits 64 / 65535 low.
# The stage streams along each sensor row; every state it keeps (rings, delays,
# FIR filters) is a fixed delay, so here each one is a shift along the row, and
# the result is identical to running the stage pixel by pixel. A render needs
# whole sensor rows (it starts each row at column 0) and 2 rows above and below
# for the sigma filter.

IDC_KILL_LEVEL = np.array((0, 1, 2, 2, 3, 3, 3, 3), dtype=np.int32)
IDC_KILL_MASKS = (0x80, 0x1c0, 0x3e0, 0x7f0, 0xff8, 0x1ffc, 0x3ffe, 0x7fff)
IDC_PREROLL = 8                           # columns streamed before column 0 (edge repeated)
IDC_LUMA_DELAY = 13                       # stream steps from a pixel's input to its luma byte
IDC_LUT_Y_IDENTITY = [16 * (i + 1) for i in range(80)]      # SRF2 tag 0x26: the luma output LUT


def idc_stage_registers(d, tags):
    """The colour stage's settings from the 7458-byte register dump `d` and the SRF2
    tables {0x22: tone curve, 0x24: detail curve, 0x26: luma LUT}. All of them are the same in every F828 file seen except the white balance, the digital gain
    and the eight chroma coefficients."""
    b = lambda a: d[a]
    w = lambda a: (d[a] << 8) | d[a + 1]
    s15 = lambda v: v - 0x8000 if (v & 0x7fff) > 0x3fff else (v & 0x7fff)
    s8 = lambda v: v - 0x100 if v > 0x7f else v
    p = {}
    p["m"] = [[s15(w(0x634 + 2 * (4 * i + j)) & 0x7fff) for j in range(4)] for i in range(3)]
    p["wb"] = (w(0x64c) & 0xfff, 0x100, w(0x650) & 0xfff)
    p["cap"] = (w(0x652) << 6) | 0xc3c
    p["lsel"] = b(0x626) & 7                                              # detail: low input
    p["hsel"] = b(0x627) & 7                                              # detail: high input
    p["det_thr"] = b(0x6a4)                                               # kill: edge threshold
    p["clip_thr"] = (b(0x6a5) << 2) | 3                                   # kill: clip threshold
    p["ext_en"] = b(0x6a9) & 1                                            # kill from the demosaic
    p["clip_en"] = (b(0x6a9) >> 1) & 1
    p["det_en"] = (b(0x6a9) >> 2) & 1
    p["mask0"] = IDC_KILL_MASKS[b(0x6a7) & 7]                             # kill spread
    p["mask1"] = IDC_KILL_MASKS[(b(0x6a7) >> 4) & 7]
    p["mask2"] = IDC_KILL_MASKS[b(0x6a6) & 7]
    p["lw"] = (w(0x664), w(0x666), w(0x668))                              # luma weights /64
    p["ymode"] = b(0x66b) & 7                                             # 1: + luma detail
    p["pivot"] = (b(0x678) & 0xf) << 4                                    # luma out
    yo = (b(0x676) & 0x3f) << 1
    p["yoff"] = yo - 0x80 if yo & 0x40 else yo
    p["ycon"] = b(0x679)                                                  # contrast /128
    p["knee"] = b(0x677) << 2
    p["knee_s"] = b(0x678) >> 4
    p["posterize"] = (b(0x67b) >> 1) & 1
    p["neg_y"] = b(0x67b) & 1
    p["ymax"] = (b(0x675) >> 4) * 16 + 0x30f
    p["ymin"] = (b(0x675) & 0xf) << 4
    p["ydel"] = b(0x674) & 3
    p["sup_en"] = w(0x694)                                                # chroma suppression
    p["sup_lo"] = b(0x699) << 4
    p["sup_lo_g"] = (b(0x698) >> 4) & 7
    p["sup_hi"] = (w(0x696) & 0x1ff) << 4
    p["sup_hi_sh"] = (b(0x696) >> 4) & 7
    cm = b(0x693) & 3                                                     # chroma filters
    p["cmode"] = cm
    p["f2tap"], p["f121"], p["f323"] = {2: (1, 0, 0), 3: (0, 1, 1), 4: (0, 0, 1), 5: (0, 1, 0),
                                        6: (0, 0, 0)}.get(cm, (1, 1, 1))
    p["ck_hi"] = (b(0x685) & 0x7f) << 4                                   # chroma knees
    p["ck_hi_m"] = b(0x684) & 3
    p["ck_lo"] = (b(0x687) & 0x7f) << 4
    p["ck_lo_m"] = b(0x686) & 3
    p["k688"], p["k689"], p["k68a"], p["k68b"] = (s8(b(a)) for a in (0x688, 0x689, 0x68a, 0x68b))
    p["g68c"], p["g68d"], p["g68e"], p["g68f"] = (b(a) for a in (0x68c, 0x68d, 0x68e, 0x68f))
    p["off_cb"], p["off_cr"] = s8(b(0x690)), s8(b(0x691))
    p["neg_c"] = (b(0x693) >> 2) & 1
    curve = [0] + [v & 0xfff for v in tags[0x22]][:96]
    detail = [0] + [v & 0xfff for v in tags.get(0x24, [])][:96]
    lut = list(tags.get(0x26, []))[:80]
    p["curve"] = curve
    p["curve_d"] = detail if len(detail) == len(curve) else curve
    p["lut_y"] = lut if len(lut) == 80 else list(IDC_LUT_Y_IDENTITY)
    return p


def idc_output_registers(d):
    """IDC's output-stage settings ('w(n)' is 16-bit register word n). The same in every F828 file seen, except the aperture and region
    settings, which differ between Real and Standard files and do not reach IDC's exports."""
    w = lambda n: (int(d[2 * n]) << 8) | int(d[2 * n + 1])
    s8 = lambda v: v - 0x100 if v > 0x7f else v
    p = {}
    # chroma
    p["c_neg"] = (w(1108) >> 3) & 1
    p["c_fix"] = w(1108) & 1
    p["c_fix_cb"], p["c_fix_cr"] = w(1109) >> 8, w(1109) & 0xff
    p["c_thr_cb"] = s8(w(1085) >> 8)                 # colour-region quadrants
    p["c_thr_cr"] = s8(w(1085) & 0xff)
    p["c_cen_cb"] = tuple(s8(w(n) >> 8) for n in (1087, 1089, 1091, 1093))
    p["c_cen_cr"] = tuple(s8(w(n) & 0xff) for n in (1087, 1089, 1091, 1093))
    p["c_scale"] = tuple(w(n) & 0xff for n in (1086, 1088, 1090, 1092))
    p["c_pass"] = (w(1094) >> 8) & 1                 # 1: chroma passed unchanged
    p["c_qmask"] = w(1094) >> 12                     # quadrants that set the level
    # luma and the sigma filter
    p["y_post"] = (w(1108) >> 2) & 1
    p["y_neg"] = (w(1108) >> 1) & 1
    p["s_lev_hi"] = (w(1058) >> 8) & 1
    p["s_en"] = (w(1058) >> 3) & 1
    p["s_pair_off"] = (w(1058) >> 2) & 1
    p["s_alt"] = (w(1058) >> 1) & 1
    p["s_w0"] = (w(1059) >> 8) & 0x1f                # centre weight when no neighbour passes
    p["s_w"] = w(1059) & 0x1f                        # centre weight
    p["s_fixed"] = w(1062) & 1
    p["s_adapt"] = (w(1063) >> 12) & 1
    p["s_adapt_sh"] = (w(1063) >> 8) & 3
    p["s_pattern"] = w(1063) & 0xff
    return p


def _idc_stage_params(cam, wb_post, mode, exposure=0.0):
    """The stage settings for one render: the file's, with this render's white balance
    (after the matrix, G = 1), tone curve (Real / Standard) and thresholds (idc_thresholds)."""
    p = dict(cam["stage"])
    wbp = np.asarray(wb_post, dtype=np.float64)
    p["wb"] = (int(round(wbp[0] * 256)), 0x100, int(round(wbp[2] * 256)))
    if mode != cam["mode"] and mode in _SONY_CURVE_Y:
        p["curve"] = p["curve_d"] = [int(v) for v in _SONY_CURVE_Y[mode]]
    p["sup_hi"], p["sup_lo"], p["det_thr"], p["clip_thr"] = idc_thresholds(cam, mode, exposure)
    if not SHADOW_COLOUR_CUTOFF:                   # no shadow colour fade (see dsp_suppression)
        p["sup_lo_g"] = 0
    return p


def _lag(a, k):
    """a delayed by k steps along each row, zeros before the row starts."""
    if k <= 0:
        return a
    out = np.zeros_like(a)
    out[:, k:] = a[:, :-k]
    return out


def _idc_curve(x, table):
    """The stage's segmented curve lookup, sign mirrored."""
    neg = x < 0
    a = np.where(neg, (-x) & 0xfff, x)
    s = a >> 8
    idx = np.where(s == 0, (a >> 3) & 0x1f,
          np.where(s == 1, ((a & 0xf0) | 0x200) >> 4,
          np.where(s <= 3, ((a & 0x1e0) | 0x600) >> 5,
          np.where(s <= 7, ((a & 0x3c0) | 0x1000) >> 6, ((a & 0x780) | 0x2800) >> 7))))
    fr = np.where(s == 0, (a & 7) << 4,
         np.where(s == 1, (a & 0xf) << 3,
         np.where(s <= 3, (a & 0x1f) << 2,
         np.where(s <= 7, (a & 0x3f) << 1, a & 0x7f))))
    lo = table[idx]
    v = ((((table[idx + 1] - lo) * fr) >> 6) + 1 + lo * 2) >> 1
    v = np.minimum(v, 0xfff)
    return np.where(neg, -v, v)


def idc_colour_stage(R, G, B, E, p, phase=1, H=None, K=None):
    """IDC's colour stage on whole rows of demosaiced 12-bit R, G, B, E (integer arrays)
    -> (Y8, C8, P): luma and chroma bytes at each stream step (step 0 = column -8),
    and P[step] = 1 where the chroma byte is a Cb, 0 where it is a Cr.
    H: the demosaic's sharp luminance Yhigh (12-bit units), K: its chroma-kill level 0..3."""
    i4 = np.int32
    rows, W = R.shape
    N = W + IDC_PREROLL + 16
    xs = np.clip(np.arange(N) - IDC_PREROLL, 0, W - 1)
    r, g, b, e = (np.asarray(a)[:, xs].astype(i4) for a in (R, G, B, E))
    P = ((np.arange(N) + phase) & 1).astype(np.uint8)
    ph0 = (P == 0)[None, :]
    curve = np.asarray(list(p["curve"]) + [p["curve"][-1]] * 32, dtype=i4)
    curve_d = np.asarray(list(p["curve_d"]) + [p["curve_d"][-1]] * 32, dtype=i4)
    lut = np.asarray([0] + list(p["lut_y"])[:80], dtype=i4)
    m = p["m"]
    cap = int(p["cap"])

    def matrix_wb(row, k):                       # 1-2: matrix /1024, WB after it, both clipped
        v = (((row[0] * r) >> 7) + ((row[1] * g) >> 7) + ((row[2] * b) >> 7) + ((row[3] * e) >> 7) + 4) >> 3
        np.clip(v, -0x800, 0xffc, out=v)
        v = (int(k) * v + 0x80) >> 8
        np.clip(v, -0x800, 0xffc, out=v)
        return np.minimum(v, cap, out=v)

    Rc = _idc_curve(matrix_wb(m[0], p["wb"][0]), curve)          # 3: tone curve
    Gc = _idc_curve(matrix_wb(m[1], p["wb"][1]), curve)
    Bc = _idc_curve(matrix_wb(m[2], p["wb"][2]), curve)

    # chroma kill: the clip detector's flags spread by the masks, and the demosaic's level
    kill = np.zeros((rows, N), dtype=i4)
    if p["clip_en"]:
        flag = np.zeros((rows, N), dtype=bool)
        for v in (r, g, b, e):
            flag |= np.maximum(v >> 2, 0) > p["clip_thr"]
        if flag.any():
            kidx = np.zeros((rows, N), dtype=i4)
            for bit, mask in ((1, p["mask0"]), (2, p["mask1"]), (4, p["mask2"])):
                hit = np.zeros((rows, N), dtype=bool)
                for k in range(32):
                    if (mask >> k) & 1:
                        hit |= _lag(flag, k)
                kidx += bit * hit
            kill = IDC_KILL_LEVEL[kidx]
            del kidx
        del flag
    if p["ext_en"] and K is not None:
        kill = np.maximum(kill, _lag(np.asarray(K)[:, xs].astype(i4), 7))

    # 4: luma, plus the luminance detail LUT(high) - LUT(low)
    hs, ls = p["hsel"], p["lsel"]
    if hs == 1:
        hv = ((g + e + 1) >> 1) if H is None else np.asarray(H)[:, xs].astype(i4)
    elif hs in (5, 6, 7):
        hv = {5: r, 6: g, 7: b}[hs]
    else:
        hv = np.zeros_like(r)
    if ls in (4, 6):
        lv = (e + 1 + g) >> 1
    elif ls in (5, 7):
        lv = {5: r, 7: b}[ls]
    elif ls == 1:
        lv = ((((e + b + g + r) >> 1) & 0x3fff) + 1) >> 1
    else:
        lv = np.zeros_like(r)
    hc, lc = _idc_curve(hv, curve_d), _idc_curve(lv, curve_d)
    del hv, lv, r, g, b, e
    lw0, lw1, lw2 = (int(v) for v in p["lw"])
    y = (((((lw2 * Bc) >> 3) + ((lw1 * Gc) >> 3) + ((lw0 * Rc) >> 3)) >> 2) + 1) >> 1
    y = np.where(y >= 0x7ff, 0x7ff, np.maximum(y, -0x800))
    ym = p["ymode"]
    if ym == 1:
        y = y - lc + hc
        y = np.where(y >= 0x7ff, 0x7ff, np.where(y < -0x7ff, -0x800, y))
    elif ym == 2:
        y = hc
    elif ym == 3:
        y = lc
    elif ym != 0:
        y = np.zeros_like(y)
    del hc, lc
    # (the stage's own aperture sharpening works on the demosaic's edge-detail input, which
    # this demosaic does not provide, and it is off in every F828 file: it adds nothing)
    yd = _lag(y, 1)

    # 5: luma out: output LUT, contrast, knee, clip, delay, 10 -> 8 bits
    yv = np.where(yd >= 0x7ff, 0x7ff, np.maximum(yd, -0x800))
    del yd
    ya = np.minimum(np.abs(yv), 0x4f0)
    k = ya >> 4
    lo = lut[k]
    yo = ((((lut[k + 1] - lo) * (ya & 0xf)) >> 3) + 1 + lo * 2) >> 1
    del ya, k, lo
    yo = np.where(yo > 0x7fe, 0x7ff, yo)
    yo = np.where(yv < 0, -yo, yo)
    del yv
    u = yo - p["pivot"] * 4
    u = np.where(u < -0x800, u & 0xfff, u)
    u = (((p["ycon"] * u) >> 6) + 1 + (p["yoff"] + p["pivot"]) * 8) >> 1
    u = np.where(u >= 0x7ff, 0x7ff, np.where(u < 1, 0, u))
    t = u - p["knee"]
    t = np.where(t < 0, t * 16, (16 - p["knee_s"]) * t)
    u = (((t >> 3) + 1) >> 1) + p["knee"]
    u = np.where(u >= 0x3fd, 0x3fc, np.where(u < 0, 0, u))
    if p["posterize"] == 1:
        u = u & ~0x7f
    if p["neg_y"] == 1:
        u = u ^ 0x3ff
    u = np.where(u >= p["ymax"], p["ymax"], np.where(u <= p["ymin"], p["ymin"], u))
    Y8 = _lag(np.minimum(((u >> 1) + 1) >> 1, 0xff), 10 + int(p["ydel"])).astype(np.uint8)
    del u, t, yo

    # 6: chroma suppression in deep shadows and highlights, from the [1 3 3 1] / 2 luma
    yprev = _lag(y, 1)
    a = (yprev if p["cmode"] == 3 else y) + yprev
    del y, yprev
    ysup = (_lag(a, 3) + _lag(a, 2) * 2 + 1 + _lag(a, 1)) >> 1
    del a
    if not p["sup_en"]:
        sup = np.full((rows, N), 0xff, dtype=i4)
    else:
        hi = np.maximum(ysup - p["sup_hi"], 0)
        sh = p["sup_hi_sh"]
        hi = (hi >> (7 - sh)) if 1 <= sh <= 6 else (hi if sh == 7 else np.zeros_like(hi))
        sup = np.minimum(np.clip(0xff - hi, 0, 0xff),
                         np.clip(0xff - ((np.maximum(p["sup_lo"] - ysup, 0) * p["sup_lo_g"]) >> 3), 0, 0xff))
        del hi
    del ysup
    supd = _lag(sup, 7)
    del sup

    # 7: colour differences (knees), kill, [1 1] average, suppression
    ck_hi, ck_lo, hm, lm = p["ck_hi"], p["ck_lo"], p["ck_hi_m"], p["ck_lo_m"]

    def knee_hi(v):
        t = v - ck_hi
        t2 = {1: lambda: t + (t >> 1), 2: lambda: t, 3: lambda: t >> 1}.get(hm, lambda: t * 2)()
        return np.where(t < 1, t * 2, t2)

    def low_alt(t):
        if lm == 0:
            return (t * 2 + 1 + ck_lo * 2) >> 1
        if lm == 1:
            return (t + (t >> 1) + 1 + ck_lo * 2) >> 1
        if lm == 3:
            return ((t >> 1) + 1 + ck_lo * 2) >> 1
        return (t + 1 + ck_lo * 2) >> 1

    def half_knee(v):
        t = v - ck_lo
        return np.where(t < 0, low_alt(t), (knee_hi(v) + 1 + ck_hi * 2) >> 1)

    l18 = half_knee(Bc)
    g17 = half_knee(Gc)
    t = Rc - ck_lo
    ralt = {0: lambda: t * 2, 1: lambda: t + (t >> 1), 3: lambda: t >> 1}.get(lm, lambda: t)()
    r16 = np.where(t < 0, ralt + 1 + ck_lo * 2, knee_hi(Rc) + 1 + ck_hi * 2)
    del Rc, Gc, Bc, t, ralt

    def chroma_filter(val):
        v = _lag(val, 7)
        v = np.where(kill == 1, v >> 1, np.where(kill == 2, v >> 2, v))
        v = np.where(kill == 3, 0, np.where(v >= 0x800, 0x7ff, np.maximum(v, -0x800)))
        prev = _lag(v, 1)
        v2 = (v if p["f2tap"] else prev) + prev
        del v, prev
        tq = _lag(v2, 1) * 4 if not p["f121"] else _lag(v2, 2) + _lag(v2, 1) * 2 + v2
        del v2
        q = ((tq + _lag(tq, 2)) * 3 + _lag(tq, 1) * 2) >> 3 if p["f323"] else _lag(tq, 1)
        return (((q * supd) >> 10) + 1) >> 1

    drf = chroma_filter((r16 >> 1) - g17)
    dbf = chroma_filter(l18 - g17)
    del r16, g17, l18, kill, supd

    # 8: 'Real' chroma, Cb on P = 1 steps, Cr on P = 0 steps, by the signs of the differences
    iv2 = np.where(ph0, _lag(dbf, 2), _lag(drf, 1))
    del drf, dbf
    neg = iv2 < 0
    coef = np.where(ph0, np.where(neg, p["k68a"], p["k688"]), np.where(neg, p["k68b"], p["k689"]))
    xd = _lag(np.clip((coef * iv2) >> 6, -0x1000, 0xfff), 2)
    tt = (xd + 1 + np.where(ph0, _lag(iv2, 3), _lag(iv2, 1)) * 2) >> 1
    del iv2, neg, coef, xd
    tn = tt < 0
    gg2 = np.where(ph0, np.where(tn, p["g68f"], p["g68d"]), np.where(tn, p["g68e"], p["g68c"]))
    c = ((((gg2 * tt) >> 6) + 1) >> 1) + np.where(ph0, p["off_cr"], p["off_cb"]) * 4
    c = np.where(c >= 0x1fc, 0x1fc, np.where(c < -0x1fb, -0x1fc, c))
    c8 = ((((c >> 1) + 1) ^ -0xff) >> 1) & 0xff
    if p["neg_c"] == 1:
        c8 = c8 ^ 0xff
    return Y8, c8.astype(np.uint8), P


def _idc_pixels(Y8, C8, P, W):
    """Stream bytes -> per-pixel Y8, Cb8, Cr8 (rows, W) and the parity of the columns that
    start a 4:2:2 pair. IDC's output loop gives both pixels of a pair the Cb at the pair's
    first and the Cr at its second stream step."""
    n0 = IDC_PREROLL + IDC_LUMA_DELAY
    nn = np.arange(W) + n0
    first = P[nn] == 1
    ncb = np.where(first, nn, nn - 1)
    return Y8[:, n0:n0 + W], C8[:, ncb], C8[:, ncb + 1], int(np.argmax(first)) % 2


_IDC_RECIP = np.array([0, 0x1fff, 0x1000, 0xaab, 0x800, 0x666, 0x555, 0x492, 0x400, 0x38e, 0x333, 0x2e9,
                       0x2ab, 0x276, 0x249, 0x222, 0x200, 0x1e2, 0x1c7, 0x1af, 0x19a, 0x186, 0x174, 0x164,
                       0x155, 0x148, 0x13b, 0x12f, 0x125, 0x11a, 0x111, 0x108] + [0] * 32, dtype=np.int32)
_IDC_FOUR = (0, 1, 0, 1, 1, 0, 1, 0)     # the sigma filter's fallback: the 4 direct neighbours


def _abs1(t):
    """IDC's |t| in its chroma step: -t - 1 for negative t."""
    return np.where(t < 0, -t - 1, t)


def _shift_rows(a, k):
    return a[np.clip(np.arange(a.shape[0]) + k, 0, a.shape[0] - 1)]


def _shift_cols(a, k):
    return a[:, np.clip(np.arange(a.shape[1]) + k, 0, a.shape[1] - 1)]


def idc_output16(y8, cb8, cr8, p, first, luts=None):
    """IDC's 16-bit RGB from the per-pixel stage bytes (whole rows; the frame's edge rows
    and columns repeat): the chroma's 8 -> 16 bits and colour-region levels, the 3x3
    sigma filter on the luma as IDC's exports show it, then YCbCr -> RGB. p: idc_output_registers(); first: pair parity.
    luts: IDC's tone curve tables (idc_tone_luts: R, G, B, Y) or None: the Y table on the
    16-bit luma before YCbCr -> RGB, the others on R, G and B after it, as IDC renders."""
    i4 = np.int32
    cb = cb8.astype(i4)
    cr = cr8.astype(i4)
    if p["c_fix"] == 1:
        cb = np.full_like(cb, p["c_fix_cb"])
        cr = np.full_like(cr, p["c_fix_cr"])
    if p["c_neg"] == 1:
        cb, cr = cb ^ 0xff, cr ^ 0xff
    # colour-region level (0..3) of each pair; it lowers the sigma filter's centre weight
    u0, v0 = cb - 0x80, cr - 0x80
    q = np.where(v0 < p["c_thr_cr"], (u0 < p["c_thr_cb"]).astype(i4) + 2, (u0 < p["c_thr_cb"]).astype(i4))
    u = u0 - np.asarray(p["c_cen_cb"], i4)[q]
    v = v0 - np.asarray(p["c_cen_cr"], i4)[q]
    au, av = _abs1(u), _abs1(v)
    s = (((_abs1(au - 2 * av) + _abs1(2 * au - av) + ((_abs1(au - av) * 3) >> 1)) >> 2) + 1) >> 1
    dd = (np.asarray(p["c_scale"], i4)[q] * (av + s + au)) >> 5
    lev = np.where(dd >= 64, 0, np.where(dd >= 32, 1, np.where(dd >= 16, 2, 3))).astype(i4)
    lev = np.where(((int(p["c_qmask"]) >> q) & 1) == 1, lev, 0)
    del u0, v0, q, u, v, au, av, s, dd
    cb16 = cb * 256 - (cb >> 1)
    cr16 = cr * 256 - (cr >> 1)
    del cb, cr
    y = y8.astype(i4)
    if p["y_post"] == 1:
        y = y & 0xe0
    if p["y_neg"] == 1:
        y = y ^ 0xff
    # per pair: the levels summed over 5 rows x 3 pairs
    W = y.shape[1]
    qi = (np.arange(W) + first) // 2
    lp = lev[:, np.maximum(2 * np.arange(qi[-1] + 1) - first, 0)]
    acc = _shift_rows(lp, -2) + _shift_rows(lp, -1) + lp + _shift_rows(lp, 1) + _shift_rows(lp, 2)
    S = (_shift_cols(acc, -1) + acc + _shift_cols(acc, 1))[:, qi]
    del lev, lp, acc
    # 3x3 sigma filter, thresholds 0 (IDC's exports; the registers' 12 are not what they show)
    up, dn = _shift_rows(y, -1), _shift_rows(y, 1)
    nb = [_shift_cols(up, -1), up, _shift_cols(up, 1), _shift_cols(y, -1), _shift_cols(y, 1),
          _shift_cols(dn, -1), dn, _shift_cols(dn, 1)]
    del up, dn
    f = [y == n for n in nb]
    count = f[0].astype(i4)
    for fi in f[1:]:
        count += fi
    if not p["s_en"]:
        f = [np.zeros_like(f[0])] * 8
    elif p["s_fixed"] == 1:
        f = [np.full(y.shape, bool((p["s_pattern"] >> i) & 1)) for i in range(8)]
    elif p["s_pair_off"] != 0 or p["s_alt"] != 0:
        u3 = p["s_alt"]
        b10 = p["s_pair_off"] == 0
        enter = (u3 & ((count != 0) & b10)) == 0
        inner = (u3 & (count == 0)) == 0
        pairs = [f[0] & f[7], f[1] & f[6], f[2] & f[5], f[3] & f[4]]
        sym = [pairs[0], pairs[1], pairs[2], pairs[3], pairs[3], pairs[2], pairs[1], pairs[0]]
        ei, en = enter & inner, enter & ~inner
        f = [np.where(ei, sym[i], np.where(en, bool(_IDC_FOUR[i]), f[i])) for i in range(8)]
    adapt = np.maximum(p["s_w"] - ((S & 0xff) >> ((4 - p["s_adapt_sh"]) & 0x1f)), 1) if p["s_adapt"] else None
    if p["s_en"] == 1 and p["s_alt"] == 1:
        wgt = np.where(count == 0, p["s_w0"], adapt if adapt is not None else p["s_w"]).astype(i4)
    elif adapt is None:
        wgt = np.full(y.shape, p["s_w"], i4)
    else:
        wgt = adapt.astype(i4)
    del S, count, adapt
    tot = y * wgt
    n = wgt
    for fi, nv in zip(f, nb):
        tot += fi * nv
        n = n + fi
    del f, nb, wgt
    y16 = (tot * _IDC_RECIP[np.minimum(n, 63)]) >> 5
    del tot, n
    np.clip(y16, 0, 0xffff, out=y16)
    y16 -= y16 >> 9
    if luts is not None:                         # IDC's tone curve: Y on the 16-bit luma
        y16 = luts[3][y16].astype(i4)
    # YCbCr -> RGB16: ((C - 0x8000) k + 1024 Y) >> 10, < 1 -> 0, > 0xfffe -> 0xffff
    y16 <<= 10
    cb16 -= 0x8000
    cr16 -= 0x8000
    out = np.empty(y8.shape + (3,), np.uint16)
    for k, v in enumerate(((cr16 * 0x59c + y16) >> 10, (cb16 * -0x160 + cr16 * -0x2db + y16) >> 10,
                           (cb16 * 0x717 + y16) >> 10)):
        v = np.where(v < 1, 0, np.minimum(v, 0xffff))
        out[..., k] = v if luts is None else luts[k][v]       # ... then R, G and B
    return out


# ---- the same steps compiled (Numba) ----------------------------------------------
# Line-for-line translations of idc_colour_stage + _idc_pixels, idc_output16 and the input
# step of render_sony_exact, run one sensor row at a time so everything stays in the
# cache. They give the numpy functions' results bit for bit (checked on random inputs
# and register settings); the numpy functions stay as the reference and the fallback.

_IDC_STAGE_KEYS = ("cap", "clip_en", "clip_thr", "mask0", "mask1", "mask2", "ext_en", "hsel", "lsel",
                   "ymode", "pivot", "ycon", "yoff", "knee", "knee_s", "posterize", "neg_y", "ymax", "ymin",
                   "ydel", "cmode", "sup_en", "sup_hi", "sup_hi_sh", "sup_lo", "sup_lo_g", "ck_hi", "ck_lo",
                   "ck_hi_m", "ck_lo_m", "f2tap", "f121", "f323", "k688", "k689", "k68a", "k68b",
                   "g68c", "g68d", "g68e", "g68f", "off_cb", "off_cr", "neg_c")


def _idc_stage_vector(p):
    """idc_colour_stage's settings as one integer array for the kernel."""
    v = [int(x) for row in p["m"] for x in row] + [int(x) for x in p["wb"]] + [int(x) for x in p["lw"]]
    v += [int(p[k]) for k in _IDC_STAGE_KEYS]
    return np.array(v, dtype=np.int64)


@_kernel
def _nb_curve(a0, table):
    neg = a0 < 0
    a = ((-a0) & 0xfff) if neg else a0
    s = a >> 8
    if s == 0:
        idx = (a >> 3) & 0x1f
        fr = (a & 7) << 4
    elif s == 1:
        idx = ((a & 0xf0) | 0x200) >> 4
        fr = (a & 0xf) << 3
    elif s <= 3:
        idx = ((a & 0x1e0) | 0x600) >> 5
        fr = (a & 0x1f) << 2
    elif s <= 7:
        idx = ((a & 0x3c0) | 0x1000) >> 6
        fr = (a & 0x3f) << 1
    else:
        idx = ((a & 0x780) | 0x2800) >> 7
        fr = a & 0x7f
    lo = table[idx]
    v = ((((table[idx + 1] - lo) * fr) >> 6) + 1 + lo * 2) >> 1
    if v > 0xfff:
        v = 0xfff
    return -v if neg else v


@_kernel
def _nb_lag(a, n, k):
    return a[n - k] if n >= k else 0


@_kernel
def _nb_knee_hi(v, ck_hi, hm):
    t = v - ck_hi
    if t < 1:
        return t * 2
    if hm == 1:
        return t + (t >> 1)
    if hm == 2:
        return t
    if hm == 3:
        return t >> 1
    return t * 2


@_kernel
def _nb_half_knee(v, ck_lo, ck_hi, lm, hm):
    t = v - ck_lo
    if t < 0:
        if lm == 0:
            return (t * 2 + 1 + ck_lo * 2) >> 1
        if lm == 1:
            return (t + (t >> 1) + 1 + ck_lo * 2) >> 1
        if lm == 3:
            return ((t >> 1) + 1 + ck_lo * 2) >> 1
        return (t + 1 + ck_lo * 2) >> 1
    return (_nb_knee_hi(v, ck_hi, hm) + 1 + ck_hi * 2) >> 1


@_kernel
def _nb_chroma_filter(val, kill, supd, f2tap, f121, f323, N, out):
    v = np.zeros(N, np.int64)
    for n in range(N):
        x = val[n - 7] if n >= 7 else 0
        kl = kill[n]
        if kl == 1:
            x = x >> 1
        elif kl == 2:
            x = x >> 2
        if kl == 3:
            x = 0
        elif x >= 0x800:
            x = 0x7ff
        elif x < -0x800:
            x = -0x800
        v[n] = x
    v2 = np.zeros(N, np.int64)
    for n in range(N):
        prev = v[n - 1] if n >= 1 else 0
        v2[n] = (v[n] if f2tap else prev) + prev
    tq = np.zeros(N, np.int64)
    for n in range(N):
        if f121:
            tq[n] = _nb_lag(v2, n, 2) + _nb_lag(v2, n, 1) * 2 + v2[n]
        else:
            tq[n] = _nb_lag(v2, n, 1) * 4
    for n in range(N):
        if f323:
            q = ((tq[n] + _nb_lag(tq, n, 2)) * 3 + _nb_lag(tq, n, 1) * 2) >> 3
        else:
            q = _nb_lag(tq, n, 1)
        out[n] = (((q * supd[n]) >> 10) + 1) >> 1


@_kernel
def _nb_stage_row(r, g, b, e, hrow, krow, has_h, has_k, pv, curve, curve_d, lut, phase, N):
    """One row of idc_colour_stage: stream arrays of length N -> (Y8, C8) per stream step."""
    m = pv[0:12]
    wb = pv[12:15]
    lw0, lw1, lw2 = pv[15], pv[16], pv[17]
    q = pv[18:]
    cap, clip_en, clip_thr, mask0, mask1, mask2, ext_en = q[0], q[1], q[2], q[3], q[4], q[5], q[6]
    hsel, lsel, ymode, pivot, ycon, yoff, knee, knee_s = q[7], q[8], q[9], q[10], q[11], q[12], q[13], q[14]
    posterize, neg_y, ymax, ymin, ydel, cmode = q[15], q[16], q[17], q[18], q[19], q[20]
    sup_en, sup_hi, sup_hi_sh, sup_lo, sup_lo_g = q[21], q[22], q[23], q[24], q[25]
    ck_hi, ck_lo, hm, lm, f2tap, f121, f323 = q[26], q[27], q[28], q[29], q[30], q[31], q[32]
    k688, k689, k68a, k68b, g68c, g68d, g68e, g68f = q[33], q[34], q[35], q[36], q[37], q[38], q[39], q[40]
    off_cb, off_cr, neg_c = q[41], q[42], q[43]

    Rc = np.empty(N, np.int64)
    Gc = np.empty(N, np.int64)
    Bc = np.empty(N, np.int64)
    y = np.empty(N, np.int64)
    kill = np.zeros(N, np.int64)
    flag = np.zeros(N, np.bool_)
    for n in range(N):
        rr, gg, bb, ee = r[n], g[n], b[n], e[n]
        for c in range(3):
            v = (((m[4 * c] * rr) >> 7) + ((m[4 * c + 1] * gg) >> 7) + ((m[4 * c + 2] * bb) >> 7)
                 + ((m[4 * c + 3] * ee) >> 7) + 4) >> 3
            v = min(max(v, -0x800), 0xffc)
            v = (wb[c] * v + 0x80) >> 8
            v = min(max(v, -0x800), 0xffc)
            v = min(v, cap)
            cv = _nb_curve(v, curve)
            if c == 0:
                Rc[n] = cv
            elif c == 1:
                Gc[n] = cv
            else:
                Bc[n] = cv
        if clip_en:
            flag[n] = (max(rr >> 2, 0) > clip_thr or max(gg >> 2, 0) > clip_thr
                       or max(bb >> 2, 0) > clip_thr or max(ee >> 2, 0) > clip_thr)
        # luma with the detail LUT(high) - LUT(low)
        if hsel == 1:
            hv = hrow[n] if has_h else (gg + ee + 1) >> 1
        elif hsel == 5:
            hv = rr
        elif hsel == 6:
            hv = gg
        elif hsel == 7:
            hv = bb
        else:
            hv = 0
        if lsel == 4 or lsel == 6:
            lv = (ee + 1 + gg) >> 1
        elif lsel == 5:
            lv = rr
        elif lsel == 7:
            lv = bb
        elif lsel == 1:
            lv = ((((ee + bb + gg + rr) >> 1) & 0x3fff) + 1) >> 1
        else:
            lv = 0
        hc = _nb_curve(hv, curve_d)
        lc = _nb_curve(lv, curve_d)
        yy = (((((lw2 * Bc[n]) >> 3) + ((lw1 * Gc[n]) >> 3) + ((lw0 * Rc[n]) >> 3)) >> 2) + 1) >> 1
        yy = 0x7ff if yy >= 0x7ff else max(yy, -0x800)
        if ymode == 1:
            yy = yy - lc + hc
            yy = 0x7ff if yy >= 0x7ff else (-0x800 if yy < -0x7ff else yy)
        elif ymode == 2:
            yy = hc
        elif ymode == 3:
            yy = lc
        elif ymode != 0:
            yy = 0
        y[n] = yy
    if clip_en:
        for n in range(N):
            kidx = 0
            for bit in range(3):
                mask = mask0 if bit == 0 else (mask1 if bit == 1 else mask2)
                hit = False
                for k in range(32):
                    if (mask >> k) & 1 and n >= k and flag[n - k]:
                        hit = True
                        break
                if hit:
                    kidx += 1 << bit
            kill[n] = (0, 1, 2, 2, 3, 3, 3, 3)[kidx]
    if ext_en and has_k:
        for n in range(N):
            kv = krow[n - 7] if n >= 7 else 0
            if kv > kill[n]:
                kill[n] = kv

    Y8 = np.zeros(N, np.uint8)
    yl = 10 + ydel
    for n in range(yl, N):
        yd = y[n - yl - 1] if n - yl >= 1 else 0
        yv = 0x7ff if yd >= 0x7ff else max(yd, -0x800)
        ya = min(abs(yv), 0x4f0)
        k = ya >> 4
        lo = lut[k]
        yo = ((((lut[k + 1] - lo) * (ya & 0xf)) >> 3) + 1 + lo * 2) >> 1
        if yo > 0x7fe:
            yo = 0x7ff
        if yv < 0:
            yo = -yo
        u = yo - pivot * 4
        if u < -0x800:
            u = u & 0xfff
        u = (((ycon * u) >> 6) + 1 + (yoff + pivot) * 8) >> 1
        u = 0x7ff if u >= 0x7ff else (0 if u < 1 else u)
        t = u - knee
        t = t * 16 if t < 0 else (16 - knee_s) * t
        u = (((t >> 3) + 1) >> 1) + knee
        u = 0x3fc if u >= 0x3fd else (0 if u < 0 else u)
        if posterize == 1:
            u = u & ~0x7f
        if neg_y == 1:
            u = u ^ 0x3ff
        u = ymax if u >= ymax else (ymin if u <= ymin else u)
        Y8[n] = min(((u >> 1) + 1) >> 1, 0xff)

    # chroma suppression from the [1 3 3 1] / 2 luma
    a = np.empty(N, np.int64)
    for n in range(N):
        yprev = y[n - 1] if n >= 1 else 0
        a[n] = (yprev if cmode == 3 else y[n]) + yprev
    supd = np.zeros(N, np.int64)
    for n in range(7, N):
        j = n - 7
        ysup = (_nb_lag(a, j, 3) + _nb_lag(a, j, 2) * 2 + 1 + _nb_lag(a, j, 1)) >> 1
        if not sup_en:
            s = 0xff
        else:
            hi = max(ysup - sup_hi, 0)
            if 1 <= sup_hi_sh <= 6:
                hi = hi >> (7 - sup_hi_sh)
            elif sup_hi_sh != 7:
                hi = 0
            s1 = min(max(0xff - hi, 0), 0xff)
            s2 = min(max(0xff - ((max(sup_lo - ysup, 0) * sup_lo_g) >> 3), 0), 0xff)
            s = min(s1, s2)
        supd[n] = s

    dr_in = np.empty(N, np.int64)
    db_in = np.empty(N, np.int64)
    for n in range(N):
        l18 = _nb_half_knee(Bc[n], ck_lo, ck_hi, lm, hm)
        g17 = _nb_half_knee(Gc[n], ck_lo, ck_hi, lm, hm)
        t = Rc[n] - ck_lo
        if t < 0:
            if lm == 0:
                ralt = t * 2
            elif lm == 1:
                ralt = t + (t >> 1)
            elif lm == 3:
                ralt = t >> 1
            else:
                ralt = t
            r16 = ralt + 1 + ck_lo * 2
        else:
            r16 = _nb_knee_hi(Rc[n], ck_hi, hm) + 1 + ck_hi * 2
        dr_in[n] = (r16 >> 1) - g17
        db_in[n] = l18 - g17
    drf = np.empty(N, np.int64)
    dbf = np.empty(N, np.int64)
    _nb_chroma_filter(dr_in, kill, supd, f2tap, f121, f323, N, drf)
    _nb_chroma_filter(db_in, kill, supd, f2tap, f121, f323, N, dbf)

    iv2 = np.empty(N, np.int64)
    xc = np.empty(N, np.int64)
    for n in range(N):
        ph0 = ((n + phase) & 1) == 0
        iv = _nb_lag(dbf, n, 2) if ph0 else _nb_lag(drf, n, 1)
        iv2[n] = iv
        neg = iv < 0
        if ph0:
            coef = k68a if neg else k688
        else:
            coef = k68b if neg else k689
        xc[n] = min(max((coef * iv) >> 6, -0x1000), 0xfff)
    C8 = np.empty(N, np.uint8)
    for n in range(N):
        ph0 = ((n + phase) & 1) == 0
        xd = _nb_lag(xc, n, 2)
        tt = (xd + 1 + (_nb_lag(iv2, n, 3) if ph0 else _nb_lag(iv2, n, 1)) * 2) >> 1
        tn = tt < 0
        if ph0:
            gg2 = g68f if tn else g68d
        else:
            gg2 = g68e if tn else g68c
        c = ((((gg2 * tt) >> 6) + 1) >> 1) + (off_cr if ph0 else off_cb) * 4
        c = 0x1fc if c >= 0x1fc else (-0x1fc if c < -0x1fb else c)
        c8 = ((((c >> 1) + 1) ^ -0xff) >> 1) & 0xff
        if neg_c == 1:
            c8 = c8 ^ 0xff
        C8[n] = c8
    return Y8, C8


@_kernel
def _nb_stage_pixels(xi, H, K, has_h, has_k, pv, curve, curve_d, lut, preroll, luma_delay, y8, cb8, cr8):
    """Rows of int R G B E (rows, W, 4) -> per-pixel Y8, Cb8, Cr8 (as idc_colour_stage + _idc_pixels,
    phase 1). Returns the parity of the columns that start a 4:2:2 pair."""
    rows, W = xi.shape[0], xi.shape[1]
    N = W + preroll + 16
    r = np.empty(N, np.int64)
    g = np.empty(N, np.int64)
    b = np.empty(N, np.int64)
    e = np.empty(N, np.int64)
    hr = np.zeros(N, np.int64)
    kr = np.zeros(N, np.int64)
    n0 = preroll + luma_delay
    first = 0
    for x in range(W):
        if ((x + n0 + 1) & 1) == 1:
            first = x % 2
            break
    for i in range(rows):
        for n in range(N):
            x = min(max(n - preroll, 0), W - 1)
            r[n] = xi[i, x, 0]
            g[n] = xi[i, x, 1]
            b[n] = xi[i, x, 2]
            e[n] = xi[i, x, 3]
            if has_h:
                hr[n] = H[i, x]
            if has_k:
                kr[n] = K[i, x]
        Y8, C8 = _nb_stage_row(r, g, b, e, hr, kr, has_h, has_k, pv, curve, curve_d, lut, 1, N)
        for x in range(W):
            nn = x + n0
            ncb = nn if ((nn + 1) & 1) == 1 else nn - 1
            y8[i, x] = Y8[nn]
            cb8[i, x] = C8[ncb]
            cr8[i, x] = C8[ncb + 1]
    return first


_IDC_POST_KEYS = ("c_neg", "c_fix", "c_fix_cb", "c_fix_cr", "c_thr_cb", "c_thr_cr", "c_pass", "c_qmask",
                  "y_post", "y_neg", "s_lev_hi", "s_en", "s_pair_off", "s_alt", "s_w0", "s_w", "s_fixed",
                  "s_adapt", "s_adapt_sh", "s_pattern")


def _idc_post_vector(p):
    """idc_output16's settings as one integer array for the kernel."""
    v = [int(p[k]) for k in _IDC_POST_KEYS]
    v += [int(x) for x in p["c_cen_cb"]] + [int(x) for x in p["c_cen_cr"]] + [int(x) for x in p["c_scale"]]
    return np.array(v, dtype=np.int64)


@_kernel
def _nb_abs1(t):
    return -t - 1 if t < 0 else t


@_kernel
def _nb_output16(y8, cb8, cr8, pv, first, recip, tc, use_tc, out):
    """idc_output16 -> out (rows, W, 3) uint16; tc: the (4, 65536) tone curve tables, used
    when use_tc."""
    c_neg, c_fix, c_fix_cb, c_fix_cr, c_thr_cb, c_thr_cr = pv[0], pv[1], pv[2], pv[3], pv[4], pv[5]
    c_qmask, y_post, y_neg = pv[7], pv[8], pv[9]
    s_en, s_pair_off, s_alt, s_w0, s_w, s_fixed, s_adapt, s_adapt_sh, s_pattern = (
        pv[11], pv[12], pv[13], pv[14], pv[15], pv[16], pv[17], pv[18], pv[19])
    cen_cb = pv[20:24]
    cen_cr = pv[24:28]
    cscale = pv[28:32]
    rows, W = y8.shape
    J = (W - 1 + first) // 2 + 1
    lp = np.empty((rows, J), np.int64)
    for i in range(rows):
        for j in range(J):
            x = max(2 * j - first, 0)
            cb = c_fix_cb if c_fix == 1 else np.int64(cb8[i, x])
            cr = c_fix_cr if c_fix == 1 else np.int64(cr8[i, x])
            if c_neg == 1:
                cb, cr = cb ^ 0xff, cr ^ 0xff
            u0, v0 = cb - 0x80, cr - 0x80
            q = (1 if u0 < c_thr_cb else 0) + (2 if v0 < c_thr_cr else 0)
            u = u0 - cen_cb[q]
            v = v0 - cen_cr[q]
            au, av = _nb_abs1(u), _nb_abs1(v)
            s = (((_nb_abs1(au - 2 * av) + _nb_abs1(2 * au - av) + ((_nb_abs1(au - av) * 3) >> 1)) >> 2) + 1) >> 1
            dd = (cscale[q] * (av + s + au)) >> 5
            lev = 0 if dd >= 64 else (1 if dd >= 32 else (2 if dd >= 16 else 3))
            if ((c_qmask >> q) & 1) != 1:
                lev = 0
            lp[i, j] = lev
    acc = np.empty((rows, J), np.int64)
    for i in range(rows):
        for j in range(J):
            t = 0
            for d in range(-2, 3):
                t += lp[min(max(i + d, 0), rows - 1), j]
            acc[i, j] = t
    four = (0, 1, 0, 1, 1, 0, 1, 0)
    nb = np.empty(8, np.int64)
    f = np.empty(8, np.bool_)
    for i in range(rows):
        iu, idn = max(i - 1, 0), min(i + 1, rows - 1)
        for x in range(W):
            xl, xr = max(x - 1, 0), min(x + 1, W - 1)
            y = np.int64(y8[i, x])
            if y_post == 1:
                y = y & 0xe0
            if y_neg == 1:
                y = y ^ 0xff
            for k in range(8):
                ii = iu if k < 3 else (i if k < 5 else idn)
                xx = (xl, x, xr, xl, xr, xl, x, xr)[k]
                v = np.int64(y8[ii, xx])
                if y_post == 1:
                    v = v & 0xe0
                if y_neg == 1:
                    v = v ^ 0xff
                nb[k] = v
            count = 0
            for k in range(8):
                f[k] = y == nb[k]
                count += 1 if f[k] else 0
            if not s_en:
                for k in range(8):
                    f[k] = False
            elif s_fixed == 1:
                for k in range(8):
                    f[k] = ((s_pattern >> k) & 1) == 1
            elif s_pair_off != 0 or s_alt != 0:
                b10 = s_pair_off == 0
                enter = (s_alt & (1 if (count != 0 and b10) else 0)) == 0
                inner = (s_alt & (1 if count == 0 else 0)) == 0
                p0, p1, p2, p3 = f[0] and f[7], f[1] and f[6], f[2] and f[5], f[3] and f[4]
                if enter and inner:
                    f[0], f[1], f[2], f[3], f[4], f[5], f[6], f[7] = p0, p1, p2, p3, p3, p2, p1, p0
                elif enter:
                    for k in range(8):
                        f[k] = four[k] == 1
            qi = (x + first) // 2
            if s_adapt:
                S = acc[i, max(qi - 1, 0)] + acc[i, qi] + acc[i, min(qi + 1, J - 1)]
                adapt = max(s_w - ((S & 0xff) >> ((4 - s_adapt_sh) & 0x1f)), 1)
            else:
                adapt = s_w
            if s_en == 1 and s_alt == 1:
                wgt = s_w0 if count == 0 else adapt
            else:
                wgt = adapt
            tot = y * wgt
            n = wgt
            for k in range(8):
                if f[k]:
                    tot += nb[k]
                    n += 1
            y16 = (tot * recip[min(n, 63)]) >> 5
            y16 = min(max(y16, 0), 0xffff)
            y16 -= y16 >> 9
            if use_tc:
                y16 = np.int64(tc[3, y16])
            y16 <<= 10
            cb = c_fix_cb if c_fix == 1 else np.int64(cb8[i, x])
            cr = c_fix_cr if c_fix == 1 else np.int64(cr8[i, x])
            if c_neg == 1:
                cb, cr = cb ^ 0xff, cr ^ 0xff
            cb16 = cb * 256 - (cb >> 1) - 0x8000
            cr16 = cr * 256 - (cr >> 1) - 0x8000
            for k in range(3):
                if k == 0:
                    v = (cr16 * 0x59c + y16) >> 10
                elif k == 1:
                    v = (cb16 * -0x160 + cr16 * -0x2db + y16) >> 10
                else:
                    v = (cb16 * 0x717 + y16) >> 10
                v = 0 if v < 1 else min(v, 0xffff)
                out[i, x, k] = tc[k, v] if use_tc else v


@_kernel
def _nb_exact_input(src, scale, gain, use_gain, det, has_det, kill, has_kill, xi, H, K):
    """render_sony_exact's integer inputs from rows of un-balanced RGBE (any float32 array with
    4+ planes): xi = rint(clip(src * scale [* gain])), H = rint(clip(detail + (G + E) / 2)), K."""
    rows, W = src.shape[0], src.shape[1]
    lo, hi = np.float32(-8192.0), np.float32(65535.0)
    half = np.float32(0.5)
    for i in range(rows):
        for x in range(W):
            xg = np.float32(0.0)
            xe = np.float32(0.0)
            for c in range(4):
                v = np.float32(src[i, x, c] * scale[c])
                if use_gain:
                    v = np.float32(v * gain)
                v = min(max(v, lo), hi)
                if c == 1:
                    xg = v
                elif c == 3:
                    xe = v
                xi[i, x, c] = np.int32(np.rint(v))
            if has_det:
                d = det[i, x]
                if use_gain:
                    d = np.float32(d * gain)
                hv = np.float32(d + np.float32(half * np.float32(xg + xe)))
                H[i, x] = np.int32(np.rint(min(max(hv, lo), hi)))
            if has_kill:
                k = kill[i, x]
                K[i, x] = 0 if k >= 0.75 else (1 if k >= 0.375 else (2 if k >= 0.125 else 3))



_SRGB16_LINEAR = None
_NO_TONE_LUTS = np.zeros((4, 1), np.uint16)      # the kernel's tables argument when there is no tone curve


def srgb16_linear():
    """srgb_decode of every 16-bit code, as a lookup table (the same numbers, computed once)."""
    global _SRGB16_LINEAR
    if _SRGB16_LINEAR is None:
        _SRGB16_LINEAR = srgb_decode(np.arange(65536, dtype=np.float32) * np.float32(1.0 / 65535.0))
    return _SRGB16_LINEAR


def _idc_render16_fast(src, scale, gain, detail, kill, cam, p):
    """The compiled render_sony_exact, up to IDC's 16-bit RGB: src (rows, W, 4+) un-balanced
    RGBE, times `scale` and, if `gain` is not None, `gain` (and so is `detail`)."""
    rows, W = src.shape[:2]
    xi = np.empty((rows, W, 4), np.int32)
    has_h, has_k = detail is not None, kill is not None
    H = np.empty((rows, W) if has_h else (1, 1), np.int32)
    K = np.empty((rows, W) if has_k else (1, 1), np.int32)
    dummy = np.zeros((1, 1), np.float32)
    _nb_exact_input(src, np.asarray(scale, np.float32), np.float32(1.0 if gain is None else gain), gain is not None,
                    detail if has_h else dummy, has_h, kill if has_k else dummy, has_k, xi, H, K)
    y8 = np.empty((rows, W), np.uint8)
    cb8 = np.empty_like(y8)
    cr8 = np.empty_like(y8)
    curve = np.asarray(list(p["curve"]) + [p["curve"][-1]] * 32, dtype=np.int64)
    curve_d = np.asarray(list(p["curve_d"]) + [p["curve_d"][-1]] * 32, dtype=np.int64)
    lut = np.asarray([0] + list(p["lut_y"])[:80], dtype=np.int64)
    first = _nb_stage_pixels(xi, H, K, has_h, has_k, _idc_stage_vector(p), curve, curve_d, lut,
                             IDC_PREROLL, IDC_LUMA_DELAY, y8, cb8, cr8)
    del xi, H, K
    out = np.empty((rows, W, 3), np.uint16)
    luts = cam.get("tone_luts")
    _nb_output16(y8, cb8, cr8, _idc_post_vector(cam["post"]), first, _IDC_RECIP.astype(np.int64),
                 _NO_TONE_LUTS if luts is None else luts, luts is not None, out)
    return out


def render_sony_exact_rows(src, scale, gain, detail, kill, cam, wb_post, mode="real", context=(0, 0),
                           exposure=0.0):
    """render_sony_exact straight from frame rows (compiled; needs HAVE_NUMBA): `src` holds
    un-balanced RGBE in its first four planes, which become the processor's input as
    src * scale (* gain when `gain` is not None, the exposure; `detail` gets it too)."""
    if cam.get("stage") is None:
        raise ValueError("no colour-stage registers")
    p = _idc_stage_params(cam, wb_post, mode, exposure)
    rgb16 = _idc_render16_fast(src, scale, gain, detail, kill, cam, p)
    t, b = context
    if t or b:
        rgb16 = rgb16[t:rgb16.shape[0] - b]
    return srgb16_linear()[rgb16]


def render_sony_exact(raw12, cam, wb_post, mode="real", detail=None, kill=None, context=(0, 0),
                      exposure=0.0):
    """render_sony_dsp in IDC's own arithmetic, with its 4:2:2 chroma and output filters:
    (rows, cols, 4) un-balanced RGBE in the processor's 12-bit units, WHOLE sensor rows
    (column 0 = the frame's column 0) -> LINEAR sRGB float32, exactly IDC's 16-bit output.
    `context` = (rows above, rows below) included only for the output filters (2 each
    is enough); they are not returned. detail / kill / exposure: as render_sony_dsp."""
    if cam.get("stage") is None:
        raise ValueError("no colour-stage registers")
    if HAVE_NUMBA and all(a is None or np.asarray(a).dtype == np.float32 for a in (raw12, detail, kill)):
        return render_sony_exact_rows(np.asarray(raw12), np.ones(4, np.float32), None,
                                      None if detail is None else np.asarray(detail),
                                      None if kill is None else np.asarray(kill),
                                      cam, wb_post, mode, context, exposure)
    p = _idc_stage_params(cam, wb_post, mode, exposure)
    x = np.clip(raw12, -8192.0, 65535.0)
    xi = np.rint(x).astype(np.int32)
    H = K = None
    if detail is not None:                       # the stage's sharp-luminance input, Yhigh
        H = np.rint(np.clip(detail + np.float32(0.5) * (x[..., 1] + x[..., 3]), -8192.0, 65535.0)).astype(np.int32)
    if kill is not None:
        K = np.select([kill >= 0.75, kill >= 0.375, kill >= 0.125], [0, 1, 2], 3).astype(np.int32)
    del x
    Y8, C8, P = idc_colour_stage(xi[..., 0], xi[..., 1], xi[..., 2], xi[..., 3], p, 1, H, K)
    del xi, H, K
    y8, cb8, cr8, first = _idc_pixels(Y8, C8, P, raw12.shape[1])
    del Y8, C8
    rgb16 = idc_output16(y8, cb8, cr8, cam["post"], first, cam.get("tone_luts"))
    t, b = context
    if t or b:
        rgb16 = rgb16[t:rgb16.shape[0] - b]
    return srgb16_linear()[rgb16]


def srgb_to_rgb(space):
    """3x3 matrix: linear sRGB (D65) -> linear RGB of the given output space."""
    if space in ("srgb", "linsrgb"):
        return np.eye(3, dtype=np.float32)
    return (xyz_d50_to_rgb(space) @ SRGB_LINEAR_TO_XYZ_D50).astype(np.float32)


def output_matrix(edit, space):
    """The matrix develop() needs for this edit: camera RGBE -> output RGB (3x4)
    for the default rendering, linear sRGB -> output RGB (3x3) for Sony's."""
    if getattr(edit, "render", "default") == "sony" and not edit.ir:
        return srgb_to_rgb(space)
    return camera_to_rgb(space)


def srf_preview_jpeg(path):
    """Bytes of the camera's own 640x480 JPEG preview (IFD1 of the .SRF), or None."""
    try:
        with open(path, "rb") as fh:
            f = fh.read(1 << 20)
        bo = "<" if f[:2] == b"II" else ">"
        ifd0 = struct.unpack(bo + "I", f[4:8])[0]
        n0 = struct.unpack(bo + "H", f[ifd0:ifd0 + 2])[0]
        ifd1 = struct.unpack(bo + "I", f[ifd0 + 2 + 12 * n0:ifd0 + 6 + 12 * n0])[0]
        tags = {}
        for i in range(struct.unpack(bo + "H", f[ifd1:ifd1 + 2])[0]):
            t, _, _, v = struct.unpack(bo + "HHII", f[ifd1 + 2 + 12 * i:ifd1 + 14 + 12 * i])
            tags[t] = v
        start, length = tags[0x201], tags[0x202]
        if start + length > len(f):
            with open(path, "rb") as fh:
                fh.seek(start)
                return fh.read(length)
        return f[start:start + length]
    except Exception:
        return None


def asshot_from_preview(path, superpixel_norm):
    """The camera's real as-shot white balance as (kelvin, tint), or None.

    The camera rendered its embedded preview with the as-shot white balance, so
    we look for the raw R and B gains that make our rendering line up with the
    preview, letting the camera's own preview tone curve be any monotonic curve.
    (Fitting Kelvin + tint directly is badly conditioned because the camera's
    preview treats the emerald channel a little differently.)
    superpixel_norm: half-size black-subtracted, normalised, UN-balanced RGBE.
    """
    from scipy.ndimage import zoom
    from scipy.optimize import least_squares
    jpg = srf_preview_jpeg(path)
    if not jpg:
        return None
    try:
        th = np.asarray(Image.open(io.BytesIO(jpg)).convert("RGB"), dtype=np.float32) / 255.0
    except Exception:
        return None
    if th.shape[:2] != (480, 640):
        return None
    sp = superpixel_norm
    h, w = sp.shape[:2]
    if (h, w) == (1230, 1644):                     # where the camera's 3264x2448 frame sits
        sp = sp[2:1226, 5:1637]
    else:                                          # unexpected margins: centred 4:3 crop
        ch, cw = min(h, w * 3 // 4), min(w, h * 4 // 3)
        y0, x0 = (h - ch) // 2, (w - cw) // 2
        sp = sp[y0:y0 + ch, x0:x0 + cw]
    sh, sw = sp.shape[:2]
    small = np.stack([zoom(sp[..., c].astype(np.float64), (480.0 / sh, 640.0 / sw), order=1)
                      for c in range(4)], -1)[:480, :640]
    if small.shape[:2] != (480, 640):
        return None
    x = small.reshape(120, 4, 160, 4, 4).mean(axis=(1, 3)).reshape(-1, 4)
    yb = th.reshape(120, 4, 160, 4, 3)
    y, ys = yb.mean(axis=(1, 3)).reshape(-1, 3), yb.std(axis=(1, 3)).reshape(-1, 3)
    ok = (ys.max(1) < 0.03) & (y.max(1) < 0.97) & (y.min(1) > 0.03) & (x.max(1) < 0.85)
    X, Y = x[ok], y[ok].astype(np.float64)
    if len(X) < 200:
        return None
    if len(X) > 2500:                              # plenty for 2 gains; keeps this well under a second
        pick = np.linspace(0, len(X) - 1, 2500).astype(int)
        X, Y = X[pick], Y[pick]
    M = SONY_RGBE_TO_CURVE.T.astype(np.float64)
    knots = (np.arange(13) / 12.0) ** 2
    ref = _SONY_REF_MULT
    s = max(float(np.percentile((X * ref) @ M, 99.5)), 1e-6)

    def resid(p):
        g = ref * np.array([p[0], 1.0, p[1], 1.0])
        v = np.concatenate([[p[2]], p[2] + np.cumsum(np.exp(p[3:]))])
        return (np.interp((X * g) @ M / s, knots, v) - Y).ravel()

    p0 = np.concatenate([[1.0, 1.0, 0.0], np.log(np.diff(np.sqrt(knots)) + 1e-3)])
    try:
        r = least_squares(resid, p0, max_nfev=400, ftol=1e-7, xtol=1e-7)
    except Exception:
        return None
    if not (r.x[0] > 0 and r.x[1] > 0):
        return None
    tt = temp_tint_from_wb(ref * np.array([r.x[0], 1.0, r.x[1], 1.0]), rgb_only=True)
    return None if tt is None else clamp_temp_tint(tt)


# ==========================================
# --- SENSOR DATA HELPERS ---
# ==========================================

# Raw files are decoded on several threads (thumbnails, export, opening). LibRaw
# is only guaranteed re-entrant in some builds, and decoding is quick, so every
# use of rawpy takes this lock.
RAW_LOCK = threading.Lock()


def read_sensor(path):
    """Unsubtracted CFA in DN (float32), colour map (0=R 1=G 2=B 3=E),
    candidate black levels, the white level, and the camera's as-shot WB."""
    with RAW_LOCK, rawpy.imread(path) as raw:
        if raw.color_desc != b'RGBE':
            raise ValueError(f"Unexpected CFA colours {raw.color_desc!r}, expected b'RGBE'")
        full = raw.raw_image.astype(np.float32)      # whole sensor incl. masked borders (a copy)
        cmap_full = raw.raw_colors.astype(np.uint8)
        s = raw.sizes
        libraw_black = np.array(raw.black_level_per_channel, dtype=np.float32)
        white = float(raw.white_level) or FALLBACK_WHITE
        t, l, h, w = s.top_margin, s.left_margin, s.height, s.width
        raw_width = s.raw_width
        try:
            flip = int(getattr(s, "flip", 0) or 0)
        except Exception:
            flip = 0
        try:
            cam_wb = [float(x) for x in raw.camera_whitebalance]
        except Exception:
            cam_wb = None

    # Robust per-file black: median of the masked strip, away from the image edge
    border_black = None
    x0, x1 = l + w + OB_SKIP_NEAR, raw_width - OB_SKIP_FAR
    if x1 - x0 >= 4:
        strip = full[t:t + h, x0:x1]
        smap = cmap_full[t:t + h, x0:x1]
        # Some files carry zeros / stray values at the far end of the masked strip;
        # only plausible black readings take part in the median.
        sane = (strip > 100.0) & (strip < 2000.0)
        vals = [strip[(smap == c) & sane] for c in range(4)]
        if all(v.size >= 100 for v in vals):
            border_black = np.array([np.median(v) for v in vals], dtype=np.float32)

    cfa = full[t:t + h, l:l + w].copy()
    cmap = cmap_full[t:t + h, l:l + w].copy()
    del full, cmap_full

    if sorted(cmap[:2, :2].ravel().tolist()) != [0, 1, 2, 3]:
        raise ValueError("Expected every 2x2 tile to hold one R, G, B and E sample")

    # What LibRaw reports as the camera WB comes from the .SRF's stored WB tags,
    # which hold the same numbers (404 / 256 / 751) in every F828 file, whatever
    # the light. It is kept only as a fallback; the real as-shot white balance is
    # recovered from the embedded preview by sensor_asshot() when first needed.
    tag_wb = None
    if cam_wb:
        tt = temp_tint_from_wb(cam_wb[:3], rgb_only=True)
        if tt and 1500.0 <= tt[0] <= 40000.0 and abs(tt[1]) <= 200.0:
            tag_wb = clamp_temp_tint(tt)

    try:
        camera = read_srf_camera(path)
    except Exception:
        camera = None

    return {"path": path, "cfa": cfa, "cmap": cmap, "white": white, "camera": camera,
            "black": {"camera": None if camera is None else camera["black"].copy(),
                      "border": border_black,
                      "fixed": FIXED_BLACK_RGBE.copy(),
                      "libraw": libraw_black},
            "camera_wb": cam_wb, "tag_wb": tag_wb,
            "asshot": None, "asshot_source": None,       # filled in by sensor_asshot()
            # LibRaw flip code -> number of clockwise quarter turns
            "quarter_turns": {3: 2, 5: 3, 6: 1}.get(flip, 0)}


def sensor_asshot(sensor):
    """The camera's as-shot white balance as (kelvin, tint), worked out once per
    file: from the camera registers when the file has them (exact), else from the
    embedded preview (about a second), else the stored WB tags, else None.
    sensor["asshot_source"] says which one was used."""
    if sensor.get("asshot_source") is None:
        tt, source = None, "none"
        if sensor.get("camera") is not None:
            try:
                tt = dsp_temp_tint(sensor["camera"])
                source = "camera" if tt else source
            except Exception:
                tt = None
        if tt is None and sensor.get("path"):
            try:
                black = sensor["black"]["border"]
                if black is None:
                    black = sensor["black"]["fixed"]
                sp = normalise_rgbe(cfa_to_superpixel(sensor["cfa"], sensor["cmap"]), black, sensor["white"])
                tt = asshot_from_preview(sensor["path"], sp)
                source = "preview" if tt else source
            except Exception:
                tt = None
        if tt is None and sensor.get("tag_wb"):
            tt, source = sensor["tag_wb"], "tags"
        sensor["asshot"], sensor["asshot_source"] = tt, source
    return sensor["asshot"]


def cfa_to_superpixel(cfa, cmap):
    """One R, G, B and E sample per 2x2 tile -> half-size 4-channel image, no interpolation."""
    h, w = cfa.shape
    h, w = h - h % 2, w - w % 2
    out = np.empty((h // 2, w // 2, 4), dtype=np.float32)
    for dy in (0, 1):
        for dx in (0, 1):
            out[..., int(cmap[dy, dx])] = cfa[dy:h:2, dx:w:2]
    return out


def block_mean(img, k):
    h, w, c = img.shape
    h, w = h - h % k, w - w % k
    if h * w < 1 << 20:
        return img[:h, :w].reshape(h // k, k, w // k, k, c).mean(axis=(1, 3))

    # Large frames in strips of output rows on the develop threads; numpy averages each
    # block in the same order whatever the strip, so the result is the same to the bit.
    def part(a, b, out):
        out[a:b] = img[a * k:b * k, :w].reshape(b - a, k, w // k, k, c).mean(axis=(1, 3))

    dtype = np.mean(img[:k, :k], axis=(0, 1)).dtype
    return _in_strips(part, (h // k, w // k, c), dtype, strip=64)


def demosaic_bilinear(cfa, cmap):
    """Normalised-convolution bilinear demosaic. Linear, so zero-mean noise stays zero-mean."""
    h, w = cfa.shape
    out = np.empty((h, w, 4), dtype=np.float32)

    def one(c):
        m = (cmap == c).astype(np.float32)
        num = convolve(cfa * m, BILINEAR_KERNEL, mode='mirror')
        den = convolve(m, BILINEAR_KERNEL, mode='mirror')
        out[..., c] = num / np.maximum(den, 1e-6)

    list(_develop_pool().map(one, range(4)))
    return out


# ---- edge-aware demosaic -----------------------------------------------------
# "Guided residual interpolation".  A sharp luminance image is taken from the
# mosaic itself, then every colour is fitted to that luminance over small
# neighbourhoods (colour = a * luminance + b).  Edges in the luminance therefore
# carry over to all four colours instead of being blurred, and neighbourhoods
# where the straight-line fit is poor are given little say.  Whatever the fit
# still misses at the real samples is spread bilinearly, so measured pixels are
# reproduced exactly.  Three passes, each using the previous result as a better
# luminance.

LUMA_TAPS = np.array([-1.0, 2.0, 6.0, 2.0, -1.0], dtype=np.float32) / 8.0   # zero response at the mosaic frequency
DEMOSAIC_MODES = [("IDC  (Sony's own)", "idc"), ("Gradient  (sharpest)", "gradient"), ("Edge-aware", "guided"),
                  ("Bilinear  (v15)", "bilinear")]
DEMOSAIC_NOTES = {
    "idc": "Image Data Converter's own method: clean colour, low noise and no colour fringes on fine "
           "lines. With Sony colour, exports match IDC's own files.",
    "gradient": "Fills each colour along edges, judged from the green and emerald pixels together: the most "
                "fine detail of the four. Slower (several seconds at 100 %), and Sony colour no longer "
                "matches IDC's files exactly.",
    "guided": "Follows edges in every colour: a little more fine detail than IDC, but more colour noise "
              "and some fringing on fine lines.",
    "bilinear": "v15's method: the softest, strictly linear.",
}


def _box(x, r):
    return uniform_filter(x, size=2 * r + 1, mode="mirror")


def _fill_lattice(sub, oy, ox, shape):
    """Bilinear fill of a plane known on the pixels (oy::2, ox::2) to the full grid."""
    h, w = shape
    p = np.pad(sub, 1, mode="edge")
    rows = np.empty((sub.shape[0], w), dtype=np.float32)
    rows[:, ox::2] = sub
    if ox == 0:
        rows[:, 1::2] = 0.5 * (p[1:-1, 1:-1] + p[1:-1, 2:])
    else:
        rows[:, 0::2] = 0.5 * (p[1:-1, :-2] + p[1:-1, 1:-1])
    out = np.empty(shape, dtype=np.float32)
    out[oy::2] = rows
    rp = np.pad(rows, ((1, 1), (0, 0)), mode="edge")
    if oy == 0:
        out[1::2] = 0.5 * (rp[1:-1] + rp[2:])
    else:
        out[0::2] = 0.5 * (rp[:-2] + rp[1:-1])
    return out


def demosaic_guided(cfa, cmap, black, white, passes=3):
    """Edge-aware demosaic of the 2x2 RGBE mosaic. Input and output are in DN.
    `black` / `white` only set the working scale; nothing is clipped. A mosaic
    with an odd side (the F828's is 2460 x 3287) is mirrored out by one row or
    column, which keeps the colour pattern, and cut back afterwards. (v19 fell
    back to bilinear here, so its "edge-aware" was bilinear on every F828 file.)"""
    h0, w0 = cfa.shape
    if h0 % 2 or w0 % 2:
        pad = ((0, h0 % 2), (0, w0 % 2))
        cfa, cmap = np.pad(cfa, pad, mode="reflect"), np.pad(cmap, pad, mode="reflect")
    h, w = cfa.shape
    black, scale = float(black), max(float(white) - float(black), 1.0)
    x = (cfa - np.float32(black)) / np.float32(scale)          # ~0..1, keeps float32 products accurate
    eps = np.float32(1e-5)
    lum = convolve1d(convolve1d(x, LUMA_TAPS, axis=0, mode="mirror"), LUMA_TAPS, axis=1, mode="mirror")
    where = {int(cmap[dy, dx]): (dy, dx) for dy in (0, 1) for dx in (0, 1)}
    out = np.empty((h, w, 4), dtype=np.float32)

    def one(c):
        oy, ox = where[c]
        ls, cs = lum[oy::2, ox::2], x[oy::2, ox::2]              # this colour's own half-size lattice
        ml, mc = _box(ls, 1), _box(cs, 1)
        cov = _box(ls * cs, 1) - ml * mc
        a = cov / (_box(ls * ls, 1) - ml * ml + eps)
        misfit = np.maximum(_box(cs * cs, 1) - mc * mc - a * cov, 0.0)
        trust = 1.0 / (misfit + eps)
        a = _box(a * trust, 1) / _box(trust, 1)
        # colour = a * lum + b, plus the misfit at the samples spread bilinearly; the b terms cancel:
        # fill(b) + fill(cs - (a ls + b)) = fill(cs - a ls)
        out[..., c] = _fill_lattice(a, oy, ox, (h, w)) * lum + _fill_lattice(cs - a * ls, oy, ox, (h, w))

    for _ in range(passes):
        list(_develop_pool().map(one, range(4)))
        lum = out.mean(axis=2)
    out *= np.float32(scale)
    out += np.float32(black)
    return np.ascontiguousarray(out[:h0, :w0]) if (h, w) != (h0, w0) else out


# ---- gradient demosaic ---------------------------------------------------------
# Gradient-directed residual interpolation for the 2x2 RGBE mosaic (new in v21.0.7).
#  1. The mosaic is balanced so the four colours are alike on grey (gains from the
#     picture's own medians; they only steer the interpolation and are taken out again).
#  2. A first estimate: every colour fitted to a luminance (colour = a * lum + b over
#     small neighbourhoods, as the edge-aware demosaic does), but whatever the fit
#     misses is filled in along the flatter direction (diagonal first, then horizontal
#     or vertical), with weights 1 / gradient^2 from the luminance.
#  3. G and E sit diagonally in every 2x2 cell, so together they cover a checkerboard
#     like green on a Bayer sensor. With the (smooth) difference G - E from step 2 taken
#     out (median-filtered, so the first estimate's spikes along hard edges stay out),
#     that checkerboard is one sharp luminance; it is filled in at the R and B pixels
#     along the flatter of horizontal and vertical (Hamilton-Adams with gradient weights),
#     kept within the range of the four neighbours.
#  4. Step 2 again, guided by that luminance and with larger neighbourhoods.
# On nine F828 scenes with known true colour (real raws averaged down 4x and mosaicked
# again) it is about 1.9 dB closer than the edge-aware demosaic and 6.9 dB closer than
# bilinear, and better on every scene. Measured pixels are kept exactly.

GRAD_EPS = np.float32(1e-3)             # gradient floor for the residual fill (balanced, 1 = white)
GRAD_EPS_GUIDE = np.float32(1e-4)       # ... and for the G / E luminance
GRAD_PASSES = (2, 2)                    # passes of step 2 and step 4
GRAD_RADIUS = (1, 3)                    # neighbourhood radius (on one colour's half-size lattice) in 2 and 4
GRAD_GE_MEDIAN = 5                      # G - E before it is taken out of the checkerboard: median over
GRAD_GE_SIGMA = 1.0                     # 5 x 5 cells, then a blur (sigma in cells)


def _gd_shifter(a, p):
    P = np.pad(a, p, mode="reflect")
    h, w = a.shape
    return lambda dy, dx: P[p + dy:p + dy + h, p + dx:p + dx + w]


def _gd_share(ga, gb, eps):
    """Weight of direction a against direction b: 1 / (gradient + eps)^2, normalised."""
    wa = np.float32(1.0) / (ga + eps) ** 2
    wb = np.float32(1.0) / (gb + eps) ** 2
    return (wa / (wa + wb)).astype(np.float32)


def _gd_weights(lum, eps):
    """Share of the NW-SE diagonal against NE-SW, and of horizontal against vertical,
    from the guide's gradients summed over 3 x 3 pixels."""
    S = _gd_shifter(lum, 1)
    g = [np.abs(S(-1, -1) - S(1, 1)), np.abs(S(-1, 1) - S(1, -1)),
         np.abs(S(0, -1) - S(0, 1)), np.abs(S(-1, 0) - S(1, 0))]
    g = list(_develop_pool().map(lambda a: uniform_filter(a, 3, mode="mirror"), g))
    return _gd_share(g[0], g[1], eps), _gd_share(g[2], g[3], eps)


def _gd_fill(sub, oy, ox, wdiag, waxis):
    """A plane known on the pixels (oy::2, ox::2) -> the full (even-sized) grid: the
    diagonal sites from their four diagonal neighbours, then the rest from the
    horizontal and vertical ones, each weighted towards the flatter direction.
    Worked on the half-size lattices (edges repeated at the border)."""
    hh, ww = sub.shape
    F = np.empty((2 * hh, 2 * ww), dtype=np.float32)
    K = np.pad(sub, 1, mode="edge")

    def k(P, dr, dc):                       # lattice shifted by (dr, dc) of its own rows / columns
        return P[1 + dr:1 + dr + hh, 1 + dc:1 + dc + ww]

    py, px = 1 - oy, 1 - ox                 # diagonal sites
    W = wdiag[py::2, px::2]
    half = np.float32(0.5)
    dg = half * (W * (k(K, -oy, -ox) + k(K, 1 - oy, 1 - ox)) + (1 - W) * (k(K, -oy, 1 - ox) + k(K, 1 - oy, -ox)))
    D = np.pad(dg, 1, mode="edge")
    F[oy::2, ox::2] = sub
    F[py::2, px::2] = dg
    W = waxis[oy::2, 1 - ox::2]             # same rows as the known lattice: known left / right
    F[oy::2, 1 - ox::2] = half * (W * (k(K, 0, -ox) + k(K, 0, 1 - ox)) + (1 - W) * (k(D, oy - 1, 0) + k(D, oy, 0)))
    W = waxis[1 - oy::2, ox::2]             # same columns: known above / below
    F[1 - oy::2, ox::2] = half * (W * (k(D, 0, ox - 1) + k(D, 0, ox)) + (1 - W) * (k(K, -oy, 0) + k(K, 1 - oy, 0)))
    return F


def _gd_passes(xb, where, lum, passes, r, eps):
    """Residual interpolation of the four colours, guided by `lum`, `passes` times
    (each pass guided by the mean of the last one's colours)."""
    h, w = xb.shape
    out = np.empty((h, w, 4), dtype=np.float32)
    e = np.float32(1e-5)
    for _ in range(passes):
        wdiag, waxis = _gd_weights(lum, eps)

        def one(c):
            oy, ox = where[c]
            ls, cs = lum[oy::2, ox::2], xb[oy::2, ox::2]
            ml, mc = _box(ls, r), _box(cs, r)
            cov = _box(ls * cs, r) - ml * mc
            a = cov / (_box(ls * ls, r) - ml * ml + e)
            misfit = np.maximum(_box(cs * cs, r) - mc * mc - a * cov, 0.0)
            trust = np.float32(1.0) / (misfit + e)
            a = _box(a * trust, r) / _box(trust, r)
            out[..., c] = _gd_fill(a, oy, ox, wdiag, waxis) * lum + _gd_fill(cs - a * ls, oy, ox, wdiag, waxis)

        list(_develop_pool().map(one, range(4)))
        lum = out.mean(axis=2)
    return out


def _gd_ge_luminance(xb, tile, ge, eps):
    """The G / E checkerboard as one luminance, with G - E (`ge`) taken out, filled in
    at the R and B pixels from horizontal and vertical estimates (Hamilton-Adams:
    neighbours' mean plus the own colour's curvature), weighted by their gradients.
    The result stays within the four neighbours' range: where R or B has fine texture
    of its own (red brick), the curvature would otherwise print dark dots."""
    h, w = xb.shape
    sign = np.zeros((2, 2), dtype=np.float32)
    for dy in (0, 1):
        for dx in (0, 1):
            sign[dy, dx] = {1: 1.0, 3: -1.0}.get(int(tile[dy, dx]), 0.0)
    sign = np.tile(sign, (h // 2, w // 2))
    y = xb - np.float32(0.5) * sign * ge
    S = _gd_shifter(y, 2)
    lt, rt, up, dn = S(0, -1), S(0, 1), S(-1, 0), S(1, 0)
    lap_h, lap_v = 2 * y - S(0, -2) - S(0, 2), 2 * y - S(-2, 0) - S(2, 0)
    est_h = np.float32(0.5) * (lt + rt) + np.float32(0.25) * lap_h
    est_v = np.float32(0.5) * (up + dn) + np.float32(0.25) * lap_v
    gh = uniform_filter(np.abs(lt - rt) + np.abs(lap_h), 3, mode="mirror")
    gv = uniform_filter(np.abs(up - dn) + np.abs(lap_v), 3, mode="mirror")
    wh = _gd_share(gh, gv, eps)
    lo = np.minimum(np.minimum(lt, rt), np.minimum(up, dn))
    hi = np.maximum(np.maximum(lt, rt), np.maximum(up, dn))
    fill = np.clip(wh * est_h + (1 - wh) * est_v, lo, hi)
    return np.where(sign != 0, y, fill).astype(np.float32)


def _gd_ge_estimate(ge):
    """G - E from the first estimate, cleaned: per 2x2 cell, a median takes out the spikes the
    first estimate leaves along hard edges (on grey they would print the G / E checkerboard
    into the luminance), then a light blur, back at full size."""
    h, w = ge.shape
    cells = ge.reshape(h // 2, 2, w // 2, 2).mean(axis=(1, 3))
    med = _strip_map(lambda part: median_filter(part, GRAD_GE_MEDIAN, mode="mirror"), cells, GRAD_GE_MEDIAN // 2 + 1)
    return _enlarge(gaussian_filter(med, GRAD_GE_SIGMA, mode="mirror"), w, h)


def gradient_layout_ok(cmap):
    """The gradient demosaic needs G and E on one diagonal of each 2x2 cell (the F828's E R / B G)."""
    t = cmap[:2, :2]
    return {int(t[0, 0]), int(t[1, 1])} == {1, 3} or {int(t[0, 1]), int(t[1, 0])} == {1, 3}


def demosaic_gradient(cfa, cmap, black, white):
    """Gradient demosaic of the 2x2 RGBE mosaic (see above). Input and output in DN;
    `black` per channel (R G B E) or one number. Nothing is clipped. An odd side is
    mirrored out by one row or column, which keeps the colour pattern, and cut back."""
    if not gradient_layout_ok(cmap):
        return demosaic_guided(cfa, cmap, float(np.mean(black)), white)
    h0, w0 = cfa.shape
    if h0 % 2 or w0 % 2:
        pad = ((0, h0 % 2), (0, w0 % 2))
        cfa, cmap = np.pad(cfa, pad, mode="reflect"), np.pad(cmap, pad, mode="reflect")
    h, w = cfa.shape
    black = np.broadcast_to(np.asarray(black, dtype=np.float32), (4,)).astype(np.float32)
    scale = np.maximum(np.float32(white) - black, np.float32(1.0))
    tile = cmap[:2, :2]
    where = {int(tile[dy, dx]): (dy, dx) for dy in (0, 1) for dx in (0, 1)}
    # balance (grey world on the brighter half): over the 2x2 cells with nothing clipped and
    # green above its median, each colour's sum made equal to green's
    cells = np.stack([(cfa[oy::2, ox::2][::2, ::2] - black[c]) / scale[c]
                      for c, (oy, ox) in sorted(where.items())], axis=-1).reshape(-1, 4)
    sel = cells[(cells.max(axis=1) < 0.9) & (cells[:, 1] > np.median(cells[:, 1]))]
    sums = sel.sum(axis=0, dtype=np.float64) if len(sel) > 100 else np.ones(4)
    gains = np.clip(sums[1] / np.maximum(sums, 1e-9), 0.25, 4.0).astype(np.float32)
    k = gains / scale                                      # DN above black -> balanced, 1 = white
    xb = np.empty((h, w), dtype=np.float32)
    for c, (oy, ox) in where.items():
        xb[oy::2, ox::2] = (cfa[oy::2, ox::2] - black[c]) * k[c]
    lum = convolve1d(convolve1d(xb, LUMA_TAPS, axis=0, mode="mirror"), LUMA_TAPS, axis=1, mode="mirror")
    first = _gd_passes(xb, where, lum, GRAD_PASSES[0], GRAD_RADIUS[0], GRAD_EPS)
    ge = _gd_ge_estimate(first[..., 1] - first[..., 3])
    del first
    lum = _gd_ge_luminance(xb, tile, ge, GRAD_EPS_GUIDE)
    del ge
    out = _gd_passes(xb, where, lum, GRAD_PASSES[1], GRAD_RADIUS[1], GRAD_EPS)
    del xb, lum
    for c in range(4):
        out[..., c] = out[..., c] / k[c] + black[c]
    return np.ascontiguousarray(out[:h0, :w0]) if (h, w) != (h0, w0) else out


# ---- Image Data Converter's own demosaic --------------------------------------
# Recreated to match IDC SR 1.1's output. All of its settings come from the camera registers in the .SRF, and they are the same
# in every F828 file examined.
#  - Colour: R, G, B and E are each a separable low-pass of their own lattice,
#    taps [5 15 26 38 44 44 38 26 15 5] / 128 (each lattice parity sums to 128),
#    evaluated at the centre of every 2x2 cell. On its own this is soft.
#  - Luminance: a sharp "Yhigh" from the G / E checkerboard, (-1 5 5 -1) / 8 along
#    each cell's G / E diagonal. IDC adds LUT(Yhigh) - LUT((G + E) / 2) to the
#    luma right after its luma clip (LUT = the tone curve), so the picture has the
#    soft colour planes' colour and the G / E checkerboard's sharpness.
#  - Chroma kill: where the G / E samples step very steeply from left to right
#    (|A| / 8 > 160, register 0x6a4) IDC scales the colour differences by 0 on
#    that pixel, 1/4 one pixel either side and 1/2 two pixels either side.
#    IDC's false-colour detector (registers 0x764..0x76b) can never trigger with
#    the F828's settings, and no aperture sharpening is added (0x66a = 1).
# The frame carries two planes after R G B E: the luminance detail
# Yhigh - (G + E) / 2 in the processor's 12-bit units, and the chroma-kill
# factor. develop() uses them: exactly as IDC does for the Sony rendering, and
# for everything else as one factor on all four colours (the sharp luminance at
# the same colour), with the same chroma kill.

IDC_TAPS_A = np.array([5, 26, 44, 38, 15], dtype=np.float32) / np.float32(128.0)
IDC_TAPS_B = IDC_TAPS_A[::-1].copy()
IDC_V12_MIN, IDC_V12_MAX = -128.0, 4092.0 - 128.0     # the processor's clip, without its +128 pedestal
IDC_KILL_SCALE = np.array([1.0, 0.5, 0.25, 0.0], dtype=np.float32)
IDC_DETAIL_EPS = np.float32(4.0)        # 12-bit units (~0.1 % of white): keeps the detail factor finite at black
IDC_DETAIL_MAX = np.float32(8.0)
IDC_PLANES = 6                          # R G B E + luminance detail + chroma kill


def idc_demosaic_available():
    """This build has IDC's demosaic. A file without camera registers (not an
    F828 .SRF, or damaged) falls back to the edge-aware one."""
    return True


def idc_settings(cam):
    """The demosaic settings IDC reads from the camera registers."""
    d = cam["regs"]
    return {"luma_detail": (d[0x66b] & 7) == 1,               # colour stage adds the luminance detail
            "kill": bool((d[0x6a9] >> 2) & 1),                  # aperture edge flag drives the chroma kill
            "kill_threshold": idc_thresholds(cam)[2] if cam.get("stage") else int(d[0x6a4])}


def _idc_interp(sub, o, n, axis):
    """Values at positions i + 1/2 (i = 0 .. n-1) along `axis`, from a lattice
    of samples at o, o + 2, o + 4, ... (the rows or columns of `sub`)."""
    fa = correlate1d(sub, IDC_TAPS_A, axis=axis, mode="mirror")
    fb = correlate1d(sub, IDC_TAPS_B, axis=axis, mode="mirror")
    i = np.arange(n)
    q = (i - o) % 2
    m = (i - o - q) // 2
    last = sub.shape[axis] - 1
    ia, ib = np.nonzero(q == 0)[0], np.nonzero(q == 1)[0]
    ja, jb = np.clip(m[ia], 0, last), np.clip(m[ib] + 1, 0, last)
    shape = list(sub.shape)
    shape[axis] = n
    out = np.empty(shape, dtype=np.float32)
    if axis == 0:
        out[ia], out[ib] = fa[ja], fb[jb]
    else:
        out[:, ia], out[:, ib] = fa[:, ja], fb[:, jb]
    return out


def _idc_yhigh(v, ge):
    """IDC's sharp luminance: (-1 5 5 -1) / 8 along the G / E diagonal of the 2x2
    cell whose top-left sample is (i, j), in 12-bit units."""
    h, w = v.shape
    vp = np.pad(v, 3, mode="reflect")
    at = lambda dy, dx: vp[3 + dy:3 + dy + h, 3 + dx:3 + dx + w]
    back = 5.0 * (at(0, 0) + at(1, 1)) - at(-1, -1) - at(2, 2)      # "\" diagonal through the cell
    fwd = 5.0 * (at(0, 1) + at(1, 0)) - at(-1, 2) - at(2, -1)       # "/" diagonal
    y = np.where(ge, back, fwd)
    y *= np.float32(0.125)
    np.clip(y, IDC_V12_MIN, IDC_V12_MAX, out=y)
    return y


def _idc_kill(v, ge, threshold):
    """IDC's chroma-kill factor (1, 1/2, 1/4, 0) from its aperture signal: the
    G / E samples of each column interpolated to the cell centre, (3 near + far) / 4,
    differenced two columns apart (the same colour)."""
    h, w = v.shape
    vp = np.pad(v, ((2, 2), (0, 0)), mode="reflect")
    near = np.where(ge, vp[2:2 + h], vp[3:3 + h])
    far = np.where(ge, vp[4:4 + h], vp[1:1 + h])
    f = np.float32(0.75) * near + np.float32(0.25) * far
    del near, far, vp
    fp = np.pad(f, ((0, 0), (0, 2)), mode="reflect")
    a = (fp[:, :-2] - fp[:, 2:]) * np.float32(0.5)
    flag = (np.abs(np.floor(a / np.float32(8.0))) > threshold).astype(np.uint8)
    if not flag.any():
        return np.ones((h, w), dtype=np.float32)
    fz = np.pad(flag, ((0, 0), (2, 2)))
    n1 = np.maximum(fz[:, 1:1 + w], fz[:, 3:3 + w])
    n2 = np.maximum(fz[:, 0:w], fz[:, 4:4 + w])
    return IDC_KILL_SCALE[np.maximum(3 * flag, np.maximum(2 * n1, n2))]


# Compiled forms of the steps above (identical results; see the colour stage's).

@_kernel
def _nb_mirror(i, n):
    if i < 0:
        i = -i
    if i > n - 1:
        i = 2 * (n - 1) - i
    return i


@_kernel
def _nb_idc_input(cfa, cmap, black, k, v, lo, hi):
    h, w = cfa.shape
    for i in range(h):
        for j in range(w):
            c = cmap[i, j]
            x = np.float32(np.float32(cfa[i, j] - black[c]) * k[c])
            v[i, j] = min(max(x, lo), hi)


@_kernel
def _nb_interp_rows(sub, o, n, ta, tb, out):
    L, W = sub.shape
    for i in range(n):
        q = (i - o) % 2
        m = (i - o - q) // 2
        if q == 0:
            j = min(max(m, 0), L - 1)
            t = ta
        else:
            j = min(max(m + 1, 0), L - 1)
            t = tb
        r0, r1, r2, r3, r4 = (_nb_mirror(j - 2, L), _nb_mirror(j - 1, L), j, _nb_mirror(j + 1, L),
                              _nb_mirror(j + 2, L))
        for x in range(W):
            out[i, x] = np.float32(t[0] * np.float64(sub[r0, x]) + t[1] * np.float64(sub[r1, x])
                                   + t[2] * np.float64(sub[r2, x]) + t[3] * np.float64(sub[r3, x])
                                   + t[4] * np.float64(sub[r4, x]))


@_kernel
def _nb_idc_colour(v, oy, ox, ta, tb, kc, bc, lo, hi, out, c, full):
    """IDC's interpolation of one colour lattice to every cell centre: writes plane c of
    `out` in DN and the 12-bit plane to `full`."""
    h, w = v.shape
    sub = v[oy::2, ox::2]
    tmp = np.empty((h, sub.shape[1]), np.float32)
    _nb_interp_rows(sub, oy, h, ta, tb, tmp)
    L = tmp.shape[1]
    cols = np.empty((w, 5), np.int64)
    sel = np.empty(w, np.bool_)
    for j in range(w):
        q = (j - ox) % 2
        m = (j - ox - q) // 2
        jj = min(max(m if q == 0 else m + 1, 0), L - 1)
        sel[j] = q == 0
        for d in range(5):
            cols[j, d] = _nb_mirror(jj + d - 2, L)
    for i in range(h):
        for j in range(w):
            t = ta if sel[j] else tb
            x = np.float32(t[0] * np.float64(tmp[i, cols[j, 0]]) + t[1] * np.float64(tmp[i, cols[j, 1]])
                           + t[2] * np.float64(tmp[i, cols[j, 2]]) + t[3] * np.float64(tmp[i, cols[j, 3]])
                           + t[4] * np.float64(tmp[i, cols[j, 4]]))
            x = min(max(x, lo), hi)
            full[i, j] = x
            out[i, j, c] = np.float32(x / kc) + bc


@_kernel
def _nb_idc_kill(v, cmap, threshold, scale, out, plane):
    """_idc_kill -> plane `plane` of out. Returns whether any pixel was flagged."""
    h, w = v.shape
    f = np.empty((h, w), np.float32)
    q75, q25 = np.float32(0.75), np.float32(0.25)
    for i in range(h):
        for j in range(w):
            c = cmap[i, j]
            if c == 1 or c == 3:
                near, far = v[i, j], v[_nb_mirror(i + 2, h), j]
            else:
                near, far = v[_nb_mirror(i + 1, h), j], v[_nb_mirror(i - 1, h), j]
            f[i, j] = np.float32(q75 * near) + np.float32(q25 * far)
    flag = np.zeros((h, w), np.uint8)
    anyf = False
    for i in range(h):
        for j in range(w):
            a = np.float32(f[i, j] - f[i, _nb_mirror(j + 2, w)]) * np.float32(0.5)
            if abs(np.floor(np.float32(a / np.float32(8.0)))) > threshold:
                flag[i, j] = 1
                anyf = True
    for i in range(h):
        for j in range(w):
            if not anyf:
                out[i, j, plane] = 1.0
                continue
            n1 = 0
            if j >= 1:
                n1 = max(n1, flag[i, j - 1])
            if j + 1 < w:
                n1 = max(n1, flag[i, j + 1])
            n2 = 0
            if j >= 2:
                n2 = max(n2, flag[i, j - 2])
            if j + 2 < w:
                n2 = max(n2, flag[i, j + 2])
            out[i, j, plane] = scale[max(3 * flag[i, j], max(2 * n1, n2))]
    return anyf


@_kernel
def _nb_idc_detail(v, cmap, G, E, lo, hi, out, plane):
    """_idc_yhigh minus (G + E) / 2 -> plane `plane` of out."""
    h, w = v.shape
    five, eighth, half = np.float32(5.0), np.float32(0.125), np.float32(0.5)
    for i in range(h):
        im1, i1, i2 = _nb_mirror(i - 1, h), _nb_mirror(i + 1, h), _nb_mirror(i + 2, h)
        for j in range(w):
            c = cmap[i, j]
            if c == 1 or c == 3:
                y = np.float32(np.float32(five * np.float32(v[i, j] + v[i1, _nb_mirror(j + 1, w)]))
                               - v[im1, _nb_mirror(j - 1, w)]) - v[i2, _nb_mirror(j + 2, w)]
            else:
                y = np.float32(np.float32(five * np.float32(v[i, _nb_mirror(j + 1, w)] + v[i1, j]))
                               - v[im1, _nb_mirror(j + 2, w)]) - v[i2, _nb_mirror(j - 1, w)]
            y = np.float32(y * eighth)
            y = min(max(y, lo), hi)
            out[i, j, plane] = y - np.float32(half * np.float32(G[i, j] + E[i, j]))
def demosaic_idc_frame(cfa, sensor):
    """IDC's demosaic of a mosaic (DN, black not subtracted) -> (h, w, 6) frame:
    R G B E in DN (black not subtracted), IDC's luminance detail in 12-bit units,
    and its chroma-kill factor. Pixel (i, j) is IDC's value at the cell centre
    (i + 1/2, j + 1/2)."""
    cam = sensor["camera"]
    cmap = sensor["cmap"]
    st = idc_settings(cam)
    h, w = cfa.shape
    black = cam["black"]
    k = (np.float32(DSP_INPUT_SCALE * cam["gain"]) * cam["pregain"]).astype(np.float32)
    if HAVE_NUMBA:
        return _demosaic_idc_fast(np.asarray(cfa, np.float32), cmap, np.asarray(black, np.float32), k, st)
    v = (cfa - black[cmap]) * k[cmap]                     # the processor's 12-bit numbers
    np.clip(v, IDC_V12_MIN, IDC_V12_MAX, out=v)
    where = {int(cmap[dy, dx]): (dy, dx) for dy in (0, 1) for dx in (0, 1)}
    out = np.empty((h, w, IDC_PLANES), dtype=np.float32)

    def colour(c):
        oy, ox = where[c]
        full = _idc_interp(_idc_interp(v[oy::2, ox::2], oy, h, 0), ox, w, 1)
        np.clip(full, IDC_V12_MIN, IDC_V12_MAX, out=full)
        out[..., c] = full / k[c] + black[c]
        return full if c in (1, 3) else None

    ge = (cmap == 1) | (cmap == 3)
    pool = _develop_pool()
    jobs = [pool.submit(colour, c) for c in range(4)]
    kill = pool.submit(_idc_kill, v, ge, st["kill_threshold"]) if st["kill"] else None
    planes = [j.result() for j in jobs]
    if st["luma_detail"]:
        detail = _idc_yhigh(v, ge)
        detail -= np.float32(0.5) * (planes[1] + planes[3])
        out[..., 4] = detail
        del detail
    else:
        out[..., 4] = 0.0
    del planes
    out[..., 5] = kill.result() if kill is not None else 1.0
    return out


def _demosaic_idc_fast(cfa, cmap, black, k, st):
    """demosaic_idc_frame with the compiled steps, the colours and the kill on the develop threads."""
    h, w = cfa.shape
    lo, hi = np.float32(IDC_V12_MIN), np.float32(IDC_V12_MAX)
    v = np.empty((h, w), np.float32)
    _nb_idc_input(cfa, cmap, black, k, v, lo, hi)
    where = {int(cmap[dy, dx]): (dy, dx) for dy in (0, 1) for dx in (0, 1)}
    out = np.empty((h, w, IDC_PLANES), dtype=np.float32)
    ta, tb = IDC_TAPS_A.astype(np.float64), IDC_TAPS_B.astype(np.float64)

    def colour(c):
        oy, ox = where[c]
        full = np.empty((h, w), np.float32)
        _nb_idc_colour(v, oy, ox, ta, tb, k[c], black[c], lo, hi, out, c, full)
        return full if c in (1, 3) else None

    pool = _develop_pool()
    jobs = [pool.submit(colour, c) for c in range(4)]
    kill = (pool.submit(_nb_idc_kill, v, cmap, int(st["kill_threshold"]), IDC_KILL_SCALE, out, 5)
            if st["kill"] else None)
    planes = [j.result() for j in jobs]
    if st["luma_detail"]:
        _nb_idc_detail(v, cmap, planes[1], planes[3], lo, hi, out, 4)
    else:
        out[..., 4] = 0.0
    if kill is None:
        out[..., 5] = 1.0
    else:
        kill.result()
    return out


def warm_up_kernels():
    """Compile (or load from the cache) every Numba kernel with the argument types the
    develop code passes, on tiny arrays, so the first export does not wait for it. Run
    on a background thread at start-up; harmless to call again."""
    if not HAVE_NUMBA:
        return
    _warm_up_glass()                     # first: the interface uses these as soon as they are ready
    h, w = 12, 16
    cmap = np.zeros((h, w), np.uint8)
    cmap[0::2, 1::2], cmap[1::2, 0::2], cmap[1::2, 1::2] = 1, 3, 2
    cfa = np.full((h, w), 600.0, np.float32)
    k4, b4 = np.full(4, 0.25, np.float32), np.zeros(4, np.float32)
    st = {"kill": True, "kill_threshold": 159, "luma_detail": True}
    frame = _demosaic_idc_fast(cfa, cmap, b4, k4, st)
    st.update(kill=False, luma_detail=False)
    _demosaic_idc_fast(cfa, cmap, b4, k4, st)
    flat = [0] + [8 * i for i in range(1, 97)]
    p = {"m": [[1024, 0, 0, 0], [0, 1024, 0, 0], [0, 0, 1024, 0]], "wb": (256, 256, 256), "lw": (19, 38, 7),
         "curve": flat, "curve_d": flat, "lut_y": list(IDC_LUT_Y_IDENTITY), "mask0": 0x80, "mask1": 0x80, "mask2": 0x80}
    p.update({key: 0 for key in _IDC_STAGE_KEYS if key not in p})
    post = {key: 0 for key in _IDC_POST_KEYS}
    post.update(c_cen_cb=(0, 0, 0, 0), c_cen_cr=(0, 0, 0, 0), c_scale=(0, 0, 0, 0))
    cam = {"post": post}
    rows = frame[2:10]
    for gain in (None, np.float32(1.5)):
        _idc_render16_fast(rows, k4, gain, rows[..., 4], rows[..., 5], cam, p)
        _idc_render16_fast(frame[2:10, :, :4], k4, gain, None, None, cam, p)
    _idc_render16_fast(np.ascontiguousarray(rows[..., :4]), np.ones(4, np.float32), None,
                       np.ascontiguousarray(rows[..., 4]), np.ascontiguousarray(rows[..., 5]), cam, p)


def _warm_up_or_fall_back():
    """warm_up_kernels; if Numba cannot compile on this machine, use the numpy steps instead
    (identical results, slower) rather than fail later in an export."""
    global HAVE_NUMBA
    try:
        warm_up_kernels()
    except Exception:
        HAVE_NUMBA = False
        sys.stderr.write("Numba could not compile the fast paths; using numpy instead.\n"
                         + traceback.format_exc())


def idc_detail_factor(part, scale12):
    """The default rendering's form of IDC's luminance detail: a factor for all
    four colours, (Yhigh + e) / ((G + E) / 2 + e), from a normalised frame strip
    with the IDC planes. scale12: normalised RGBE -> the processor's 12-bit units."""
    ylow = np.float32(0.5) * (part[..., 1] * scale12[1] + part[..., 3] * scale12[3])
    np.maximum(ylow, 0.0, out=ylow)
    r = np.maximum(ylow + part[..., 4], 0.0)
    r += IDC_DETAIL_EPS
    r /= ylow + IDC_DETAIL_EPS
    return np.minimum(r, IDC_DETAIL_MAX, out=r)


def idc_finish_rgbe(img, part, scale12):
    """Balanced RGBE strip `img` with IDC's luminance detail and chroma kill
    (towards the G / E brightness) applied; `part` is the matching frame strip."""
    img = img * idc_detail_factor(part, scale12)[..., None]
    kill = part[..., 5]
    if kill.min() < 1.0:
        lum = np.float32(0.5) * (img[..., 1] + img[..., 3])
        img = lum[..., None] + kill[..., None] * (img - lum[..., None])
    return img


def idc_frame_to_dn(frame, sensor, black):
    """An IDC frame -> plain 4-channel DN with the luminance detail applied (the
    linear DNG, which has nowhere to carry the extra planes)."""
    cam = sensor["camera"]
    black = np.asarray(black, dtype=np.float32)
    white = np.float32(sensor["white"])
    scale12 = (white - black) * np.float32(DSP_INPUT_SCALE * cam["gain"]) * cam["pregain"]
    out = np.empty(frame.shape[:2] + (4,), dtype=np.float32)
    for y in range(0, frame.shape[0], 256):
        part = normalise_rgbe(frame[y:y + 256], black, white)
        r = idc_detail_factor(part, scale12)
        out[y:y + 256] = part[..., :4] * r[..., None] * (white - black) + black
    return out


def black_for(sensor, mode):
    """Black level for the chosen source; a source this file does not have falls
    back to the masked border, then to the fixed value."""
    for key in (mode, "border", "fixed"):
        black = sensor["black"].get(key)
        if black is not None:
            return black
    return FIXED_BLACK_RGBE


# Preview / export resolutions.  key -> (label, linear scale relative to the sensor)
RESOLUTIONS = [
    ("quarter", "25%  (fastest)", 0.25),
    ("half", "50%  (averaged down from the full demosaic)", 0.5),
    ("full", "100%  (every pixel, as a full-size export)", 1.0),
]
RESOLUTION_SCALE = {key: scale for key, _, scale in RESOLUTIONS}


# ---- hot and dead photosites ---------------------------------------------------
# A hot photosite reads far above all eight nearest photosites of its own colour
# while the photosites of the other colours right next to it do not. Real points
# of light (stars, glints) are spread by the lens over photosites of every
# colour, so they are kept. Dead photosites are the same thing, darker.

def remove_hot_pixels(cfa, cmap, black):
    """Copy of the mosaic with hot and dead photosites replaced by the median of
    their same-colour neighbours. Returns (mosaic, number replaced)."""
    h, w = cfa.shape
    h2, w2 = h - h % 2, w - w % 2
    black = np.asarray(black, dtype=np.float32)
    ring = np.ones((3, 3), dtype=bool)
    ring[1, 1] = False
    excess = np.zeros((h, w), dtype=np.float32)
    median = np.zeros((h, w), dtype=np.float32)
    limit = np.zeros((h, w), dtype=np.float32)
    ratio_hi = np.zeros((h, w), dtype=np.float32)
    ratio_lo = np.full((h, w), np.inf, dtype=np.float32)
    for dy in (0, 1):
        for dx in (0, 1):
            c = int(cmap[dy, dx])
            x = cfa[dy:h2:2, dx:w2:2] - black[c]
            med = median_filter(x, footprint=ring, mode="mirror")
            e = x - med
            sigma = 1.4826 * float(np.median(np.abs(e[::3, ::3]))) + 1.0     # noise, robustly
            excess[dy:h2:2, dx:w2:2] = e
            median[dy:h2:2, dx:w2:2] = med + black[c]
            limit[dy:h2:2, dx:w2:2] = max(8.0 * sigma, 64.0)
            # against the brightest / darkest same-colour neighbour
            ratio_hi[dy:h2:2, dx:w2:2] = x / np.maximum(maximum_filter(x, footprint=ring, mode="mirror"), 16.0)
            ratio_lo[dy:h2:2, dx:w2:2] = np.maximum(x, 1.0) / np.maximum(
                minimum_filter(x, footprint=ring, mode="mirror"), 1.0)
    nb_hi = maximum_filter(excess, footprint=ring, mode="mirror")      # the other colours, next door
    nb_lo = minimum_filter(excess, footprint=ring, mode="mirror")
    hot = ((excess > limit) & (ratio_hi > 3.0)
           & (excess > 4.0 * np.maximum(nb_hi, 0.0) + 0.25 * limit))
    dead = ((excess < -limit) & (ratio_lo < 1.0 / 3.0)
            & (-excess > 4.0 * np.maximum(-nb_lo, 0.0) + 0.25 * limit))
    bad = hot | dead
    out = cfa.copy()
    out[bad] = median[bad]
    return out, int(bad.sum())


def sensor_mosaic(sensor, hot_pixels=False):
    """The mosaic the demosaic works from: as recorded, or with hot pixels removed
    (worked out once per file)."""
    if not hot_pixels:
        return sensor["cfa"]
    cached = sensor.get("cfa_clean")
    if cached is None:
        cached, n = remove_hot_pixels(sensor["cfa"], sensor["cmap"], black_for(sensor, "camera"))
        sensor["cfa_clean"], sensor["hot_pixels_found"] = cached, n
    return cached


# ---- lateral chromatic aberration ----------------------------------------------
# The lens images red and blue at slightly different sizes from green, which
# shows as colour fringes that grow towards the corners. Each plane is scaled
# about the frame centre by (1 + amount / 10000). Emerald sits between green and
# blue in wavelength, so it moves by part of the blue amount.

CA_EMERALD_SHARE = 0.375


def _cubic_taps(n, s):
    """Source indices and weights (Keys cubic, a = -0.5) that resample a line of
    n samples scaled by s about its centre: output i reads input c + s * (i - c).
    Positions past the ends take the edge sample."""
    c = (n - 1) / 2.0
    x = c + s * (np.arange(n, dtype=np.float64) - c)
    i0 = np.floor(x).astype(np.int64)
    k = np.arange(-1, 3)[:, None]                        # taps at i0-1 .. i0+2
    d = np.abs((x - i0)[None, :] - k)
    a = -0.5
    wgt = np.where(d <= 1.0, ((a + 2.0) * d - (a + 3.0)) * d * d + 1.0,
                   np.where(d < 2.0, ((a * d - 5.0 * a) * d + 8.0 * a) * d - 4.0 * a, 0.0))
    return np.clip(i0[None, :] + k, 0, n - 1), wgt.astype(np.float32)


def scale_plane(plane, s, strip=256):
    """One image plane magnified by s about its centre (cubic), on the develop threads."""
    h, w = plane.shape
    ix, wx = _cubic_taps(w, s)
    iy, wy = _cubic_taps(h, s)

    def one(y0):
        y1 = min(h, y0 + strip)
        rows = iy[:, y0:y1]
        r0, r1 = int(rows.min()), int(rows.max()) + 1
        part = plane[r0:r1]
        across = part[:, ix[0]] * wx[0]
        for t in (1, 2, 3):
            across += part[:, ix[t]] * wx[t]
        res = across[rows[0] - r0] * wy[0, y0:y1, None]
        for t in (1, 2, 3):
            res += across[rows[t] - r0] * wy[t, y0:y1, None]
        return res

    return np.concatenate(list(_develop_pool().map(one, range(0, h, strip))), axis=0)


def correct_lateral_ca(dn, ca_red, ca_blue):
    """RGBE frame (any units) with the red, blue and emerald planes rescaled. In place."""
    for ch, k in ((0, ca_red), (2, ca_blue), (3, CA_EMERALD_SHARE * ca_blue)):
        if abs(k) >= 1e-3:
            dn[..., ch] = scale_plane(dn[..., ch], 1.0 + k / 10000.0)
    return dn


def estimate_lateral_ca(sensor):
    """(red, blue) lateral-CA amounts (1/10000 of the radius) measured from the
    image itself: local shifts of red and blue against green across the frame,
    fitted with one magnification each. None when the picture has too little detail."""
    sp = cfa_to_superpixel(sensor["cfa"], sensor["cmap"])
    black = np.asarray(black_for(sensor, "camera"), dtype=np.float32)
    sp = np.maximum(sp - black, 0.0)
    h, w = sp.shape[:2]
    cy, cx = (h - 1) / 2.0, (w - 1) / 2.0
    hp = lambda z: gaussian_filter(z, 1.0) - gaussian_filter(z, 4.0)     # detail only, no shading
    g = hp(np.sqrt(sp[..., 1]))
    gy_, gx_ = np.gradient(g)
    tile = 64
    result = []
    for ch in (0, 2):
        c = hp(np.sqrt(sp[..., ch]))
        rows = []
        for y0 in range(tile, h - 2 * tile, tile):
            for x0 in range(tile, w - 2 * tile, tile):
                sl = (slice(y0, y0 + tile), slice(x0, x0 + tile))
                a, b = g[sl], c[sl]
                sa, sb = a.std(), b.std()
                if sa < 1e-3 or sb < 1e-3:
                    continue
                b = b * (sa / sb)
                ix, iy, it = gx_[sl], gy_[sl], b - a
                sxx, syy, sxy = (ix * ix).sum(), (iy * iy).sum(), (ix * iy).sum()
                det = sxx * syy - sxy * sxy
                lam = 0.5 * (sxx + syy - math.sqrt(max((sxx - syy) ** 2 + 4 * sxy * sxy, 0.0)))
                if det <= 1e-9 or lam < 0.05 * tile * tile * sa * sa:
                    continue
                bx, by = (ix * it).sum(), (iy * it).sum()
                dx = -(syy * bx - sxy * by) / det             # how far this colour sits from green
                dy = -(sxx * by - sxy * bx) / det
                if abs(dx) > 3 or abs(dy) > 3:
                    continue
                rows.append((x0 + tile / 2 - cx, y0 + tile / 2 - cy, dx, dy, lam))
        if len(rows) < 12:
            return None
        r = np.array(rows)
        wgt = np.sqrt(r[:, 4])
        keep = np.ones(len(r), dtype=bool)
        for _ in range(3):                                   # fit d = m * (position - centre) + shift
            A = np.zeros((2 * keep.sum(), 3))
            A[0::2, 0], A[0::2, 1] = r[keep, 0], 1.0
            A[1::2, 0], A[1::2, 2] = r[keep, 1], 1.0
            d = np.empty(2 * keep.sum())
            d[0::2], d[1::2] = r[keep, 2], r[keep, 3]
            ww = np.repeat(wgt[keep], 2)
            sol = np.linalg.lstsq(A * ww[:, None], d * ww, rcond=None)[0]
            res = np.hypot(r[:, 2] - (sol[0] * r[:, 0] + sol[1]), r[:, 3] - (sol[0] * r[:, 1] + sol[2]))
            keep = res < max(3.0 * np.median(res[keep]), 0.05)
        result.append(float(np.clip(sol[0] * 10000.0, -60.0, 60.0)))
    return tuple(result)


def demosaic_full(cfa, sensor, mode):
    """Full-resolution frame in DN from a mosaic with the chosen demosaic: RGBE,
    and for "idc" IDC's two extra planes after them (see demosaic_idc_frame).
    A file without camera registers gets the edge-aware demosaic for "idc"."""
    if mode == "idc" and sensor.get("camera") is not None:
        return demosaic_idc_frame(cfa, sensor)
    if mode == "gradient":
        return demosaic_gradient(cfa, sensor["cmap"], black_for(sensor, "camera"), sensor["white"])
    if mode in ("guided", "idc"):
        return demosaic_guided(cfa, sensor["cmap"], float(np.mean(sensor["black"]["fixed"])),
                               sensor["white"])
    return demosaic_bilinear(cfa, sensor["cmap"])


def sensor_rgbe_dn(sensor, level, demosaic="bilinear", hot_pixels=False, ca=(0.0, 0.0)):
    """4-channel RGBE image in raw DN (black NOT subtracted) at the given level
    (6 planes for IDC's demosaic at "full": see demosaic_idc_frame).
    Black subtraction is per-channel and every step here is per-channel linear,
    so subtracting afterwards gives the same numbers as v15's build_rgbe().
    "full" runs the chosen demosaic; "half" and "quarter" are 2x2 superpixels
    (no interpolation), averaged once more for "quarter". Lateral-CA correction
    applies to "full" only (the preview averages the full frame down instead)."""
    cfa = sensor_mosaic(sensor, hot_pixels)
    if level == "full":
        dn = demosaic_full(cfa, sensor, demosaic)
        if ca and (abs(ca[0]) >= 1e-3 or abs(ca[1]) >= 1e-3):
            dn = correct_lateral_ca(dn, ca[0], ca[1])
        return dn
    sp = cfa_to_superpixel(cfa, sensor["cmap"])
    if level == "half":
        return sp
    return block_mean(sp, 2).astype(np.float32)


def frame_from_full(full_dn, level):
    """A 50 % / 25 % frame averaged down from the full-resolution demosaic, so
    every preview size shows the demosaic (and CA correction) the export uses."""
    k = {"full": 1, "half": 2, "quarter": 4}[level]
    return full_dn if k == 1 else block_mean(full_dn, k).astype(np.float32)


def normalise_rgbe(dn, black, white):
    """Black-subtracted, normalised 4-channel image. No lower clip anywhere.
    Planes after the fourth (IDC's demosaic) are passed through unchanged."""
    black = np.asarray(black, dtype=np.float32)
    if dn.dtype == np.float32 and dn.ndim == 3 and dn.shape[0] * dn.shape[1] >= 1 << 20:
        return _in_strips(lambda a, b, o: _normalise_part(dn[a:b], black, white, o[a:b]), dn.shape, np.float32)
    if dn.shape[-1] == 4:
        return (dn - black) / (np.float32(white) - black)
    out = np.empty(dn.shape, dtype=np.float32)
    out[..., :4] = (dn[..., :4] - black) / (np.float32(white) - black)
    out[..., 4:] = dn[..., 4:]
    return out


def _normalise_part(dn, black, white, out):
    np.divide(dn[..., :4] - black, np.float32(white) - black, out=out[..., :4])
    if dn.shape[-1] > 4:
        out[..., 4:] = dn[..., 4:]


def _in_strips(fn, shape, dtype, strip=256):
    """out = new array; fn(a, b, out) fills rows a..b of it, on the develop threads (on the
    calling thread when that is already one of them, which must not wait for the others)."""
    out = np.empty(shape, dtype=dtype)
    h = shape[0]
    if threading.current_thread().name.startswith("develop") or getattr(_ON_ONE_THREAD, "on", False):
        for y in range(0, h, strip):
            fn(y, min(h, y + strip), out)
    else:
        list(_develop_pool().map(lambda y: fn(y, min(h, y + strip), out), range(0, h, strip)))
    return out


# ==========================================
# --- PER-IMAGE EDIT SETTINGS ---
# ==========================================

@dataclass
class Edit:
    black_mode: str = "camera"
    wb_preset: str = "asshot"
    temp: Optional[float] = None        # None = not resolved for this file yet
    tint: Optional[float] = None
    exposure: float = 0.0               # EV
    black_point: int = 0                # 0..500  (x 1/10000 of full scale)
    rolloff: bool = True
    highlights: bool = False            # rebuild clipped channels from the ones that did not clip
    ir: bool = False
    render: str = "default"             # "default" (v17 rendering) | "sony" (Image Data Converter colour)
    sony_curve: str = "real"            # "real" | "standard": which of the camera's tone curves
    demosaic: str = "idc"               # "idc" | "gradient" | "guided" | "bilinear"  (preview and full-size export)
    hot_pixels: bool = False            # replace hot / dead photosites before the demosaic
    ca_red: float = 0.0                 # lateral chromatic aberration: red plane scale, 1/10000
    ca_blue: float = 0.0                # ... blue plane scale (emerald follows by a share)
    chroma_nr: int = 0                  # colour noise reduction, 0..100
    # Lightroom-style basic sliders, -100..100 (v21.0.7): tone ...
    contrast: int = 0                   # Image Data Converter's contrast: luma pulled towards its S / flat curve
    tone_highlights: int = 0            # brightness of the bright areas (local)
    tone_shadows: int = 0               # brightness of the dark areas (local)
    whites: int = 0                     # the white end of the tone range
    blacks: int = 0                     # the black end of the tone range
    # ... and presence
    texture: int = 0                    # fine detail (not edges)
    clarity: int = 0                    # local contrast of the mid-tones
    dehaze: int = 0                     # haze removed (+) or added (-)
    saturation: int = 0                 # Image Data Converter's saturation: the colour-difference gains
    tone_curve: tuple = ()              # IDC's tone curve (v21.0.13): () or four point tuples, Y R G B (clean_tone_curve)
    defringe: int = 0                   # purple / green fringe removal, 0..100
    rot_k: Optional[int] = None         # clockwise quarter turns; None = use camera orientation
    flip: bool = False                  # mirror left-right (applied before the turns)
    straighten: float = 0.0             # degrees, positive = clockwise
    crop: tuple = (0.0, 0.0, 1.0, 1.0)  # x0, y0, x1, y1 as fractions of the oriented frame
    masks: tuple = ()                   # local adjustments (v21.0.11): dicts, see new_mask(); never changed in place

    def copy(self):
        return replace(self)


SYNC_GROUPS = [
    ("Colour: rendering, contrast, saturation", ("render", "sony_curve", "contrast", "saturation")),
    ("Tone curve", ("tone_curve",)),
    ("White balance", ("wb_preset", "temp", "tint")),
    ("Exposure, tone, black point, highlights", ("exposure", "tone_highlights", "tone_shadows",
                                                  "whites", "blacks", "black_point", "rolloff", "highlights")),
    ("Presence: texture, clarity, dehaze", ("texture", "clarity", "dehaze")),
    ("IR false colour", ("ir",)),
    ("Black level source, demosaic, hot pixels", ("black_mode", "demosaic", "hot_pixels")),
    ("Lens: chromatic aberration, fringes", ("ca_red", "ca_blue", "defringe")),
    ("Colour noise reduction", ("chroma_nr",)),
    ("Crop, rotation, straighten", ("rot_k", "flip", "straighten", "crop")),
    ("Masks (local adjustments)", ("masks",)),
]


# v21.0.13 moved contrast and saturation into the colour group: older presets and the remembered
# Copy settings choice name the groups as they were.
SYNC_GROUPS_RENAMED = {"Colour rendering (default / Sony)": "Colour: rendering, contrast, saturation",
                       "Presence: texture, clarity, dehaze, saturation": "Presence: texture, clarity, dehaze"}


def sync_group_labels(groups):
    """Stored group names -> today's SYNC_GROUPS labels (renamed ones mapped, unknown ones left out)."""
    labels = {label for label, _f in SYNC_GROUPS}
    out = []
    for g in groups if isinstance(groups, (list, tuple, set)) else []:
        g = SYNC_GROUPS_RENAMED.get(g, g) if isinstance(g, str) else None
        if g in labels and g not in out:
            out.append(g)
    return out


def sync_edit(source, target, groups, only=None):
    """Copy the named groups from source into a copy of target (with `only`, just those
    fields of them). Per-file white balance modes (as shot / auto) are left unresolved
    so each file gets its own."""
    out = target.copy()
    for label, fields in SYNC_GROUPS:
        if label in groups:
            for f in fields:
                if only is None or f in only:
                    setattr(out, f, getattr(source, f))
    if "White balance" in groups and source.wb_preset != "custom":
        out.temp = out.tint = None
    return out


def edit_groups_values(edit, groups):
    """The fields of these SYNC_GROUPS as plain JSON values (a preset's contents)."""
    out = {}
    for label, fields in SYNC_GROUPS:
        if label in groups:
            for f in fields:
                v = getattr(edit, f)
                out[f] = ([float(x) for x in v] if f == "crop" else list(v) if f == "masks"
                          else [[list(pt) for pt in c] for c in v] if f == "tone_curve" else v)
    if out.get("wb_preset", "custom") != "custom":     # as shot / auto / presets: measured per image
        out["temp"] = out["tint"] = None
    return out


def clean_presets(data):
    """Develop presets as stored: [{"name", "groups", "edit"}], anything broken left out."""
    labels = {label for label, _f in SYNC_GROUPS}
    out, seen = [], set()
    for p in data if isinstance(data, list) else []:
        if not isinstance(p, dict) or not isinstance(p.get("name"), str) or not p["name"].strip():
            continue
        groups = sync_group_labels(p.get("groups"))
        values = p.get("edit") if isinstance(p.get("edit"), dict) else None
        if groups and values is not None:        # a preset from before v21.0.13 may hold contrast or saturation
            groups += [label for label, fields in SYNC_GROUPS            # under a group that no longer has them
                       if label not in groups and any(f in values for f in fields)]
        name = p["name"].strip()[:60]
        if groups and values is not None and name.casefold() not in seen:
            seen.add(name.casefold())
            out.append({"name": name, "groups": groups, "edit": values})
    return out


def section_of_field(field):
    for key, fields in SECTION_FIELDS.items():
        if field in fields:
            return key
    return None


def resolve_edit(edit, sensor, proxy_dn=None):
    """Fill in the per-file values (camera orientation, as-shot / auto WB) in place."""
    if edit.rot_k is None:
        edit.rot_k = int(sensor.get("quarter_turns", 0))
    if edit.temp is None or edit.tint is None:
        tt = None
        if edit.wb_preset == "auto":
            if proxy_dn is None:
                proxy_dn = sensor_rgbe_dn(sensor, "quarter")
            tt = auto_white_balance(normalise_rgbe(
                proxy_dn, black_for(sensor, edit.black_mode), sensor["white"]))
        elif edit.wb_preset == "asshot":
            tt = sensor_asshot(sensor)
        elif uses_idc_preset(edit, sensor):
            tt = dsp_temp_tint(dict(sensor["camera"], wb=idc_preset_wb(edit.wb_preset)))
            tt = tt or WB_PRESET_VALUES[edit.wb_preset]
        elif WB_PRESET_VALUES.get(edit.wb_preset):
            tt = WB_PRESET_VALUES[edit.wb_preset]
        edit.temp, edit.tint = tt if tt else D65_TEMP_TINT
    return edit


# ==========================================
# --- DEVELOP (the v15 render, strip by strip) ---
# ==========================================

# ---- highlight reconstruction --------------------------------------------------
# A sensor channel that reaches the white level stops recording, but the others
# usually have not: for neutral light green clips first and red last, more than a
# stop later.  Without reconstruction every white-balanced channel is cut at 1.0
# (v15 behaviour: clean, neutral, but everything above is lost).  With it, the
# clipped channels are rebuilt from the surviving ones using the colour of the
# nearest unclipped surroundings, and nothing is cut at 1.0, so the roll-off (or
# a negative exposure) has real detail to work with.

HL_KNEE, HL_CLIP = 0.90, 0.98      # fraction of the white level where a channel starts / is fully distrusted
HL_MAX_GAIN = 4.0                  # a rebuilt channel may reach at most this multiple of its clipped value


def reconstruct_highlights(rgbe, wb):
    """rgbe: black-subtracted, normalised, UN-balanced camera data (1.0 = white
    level). Returns the white-balanced image with clipped channels rebuilt and
    the top left unclipped. A channel is only ever raised, never lowered."""
    wb = np.asarray(wb, dtype=np.float32)
    bal = rgbe * wb
    peak = rgbe.max(axis=2)
    hit = peak > HL_KNEE
    if not hit.any():
        return bal
    h, w = peak.shape

    # 1. Colour (channel / channel-average) of trustworthy, reasonably bright
    #    pixels, spread into the clipped areas on a small grid. Far from any
    #    good pixel it fades to neutral.
    mean = bal.mean(axis=2)
    trust = np.clip((HL_CLIP - peak) / (HL_CLIP - HL_KNEE), 0.0, 1.0) * np.clip(mean / 0.25, 0.0, 1.0)
    colour = bal / np.maximum(mean, 1e-4)[..., None] * trust[..., None]
    k = max(1, min(h, w) // 256)
    hh, ww = (h // k) * k, (w // k) * k
    num = colour[:hh, :ww].reshape(hh // k, k, ww // k, k, 4).mean(axis=(1, 3))
    den = trust[:hh, :ww].reshape(hh // k, k, ww // k, k).mean(axis=(1, 3))
    del colour, trust, mean
    sigma = max(1.5, 0.02 * min(num.shape[:2]))
    num = gaussian_filter(num, (sigma, sigma, 0), mode="nearest")
    den = gaussian_filter(den, sigma, mode="nearest")
    prior = 0.02
    local = (num + prior) / (den[..., None] + prior)

    # 2. For every pixel with a clipped channel: fit the brightness to the
    #    channels that can still be trusted, rebuild the others from the colour.
    ys, xs = np.nonzero(hit)
    at = np.array([(ys + 0.5) / k - 0.5, (xs + 0.5) / k - 0.5])
    q = np.stack([map_coordinates(local[..., c], at, order=1, mode="nearest") for c in range(4)], axis=1)
    q = np.maximum(q, 1e-3).astype(np.float32)
    b = bal[ys, xs]
    gone = np.clip((rgbe[ys, xs] - HL_KNEE) / (HL_CLIP - HL_KNEE), 0.0, 1.0)     # 0 = trusted, 1 = clipped
    kept = 1.0 - gone
    fit = (kept * b * q).sum(axis=1) / np.maximum((kept * q * q).sum(axis=1), 1e-6)   # least-squares brightness
    # How far to believe the borrowed colour: it needs at least two surviving
    # channels to be checked against, and they have to agree with it. Otherwise
    # lean towards neutral, which is what bright highlights mostly are.
    miss = np.sqrt((kept * (b - fit[:, None] * q) ** 2).sum(axis=1)) / np.maximum((kept * b).sum(axis=1), 1e-6)
    belief = np.clip((kept.sum(axis=1) - 1.0) / 1.5, 0.0, 1.0) * np.exp(-(miss / 0.08) ** 2)
    q = 1.0 + belief[:, None] * (q - 1.0)
    fit = (kept * b * q).sum(axis=1) / np.maximum((kept * q * q).sum(axis=1), 1e-6)
    rebuilt = np.clip(fit[:, None] * q, b, HL_MAX_GAIN * b)          # never lower a channel, never invent > 2 stops
    # When nothing at all survives there is no brightness to fit: plain white at
    # the level of the last channel to clip.
    some = np.clip(kept.sum(axis=1) / 0.5, 0.0, 1.0)[:, None]
    rebuilt = some * rebuilt + (1.0 - some) * b.max(axis=1, keepdims=True)
    bal[ys, xs] = b + gone * (rebuilt - b)
    return bal


def dsp_input_scale(sensor, edit):
    """Per channel: normalised RGBE -> the camera processor's 12-bit units, with
    this edit's black level. None for a file without camera registers."""
    cam = sensor.get("camera")
    if cam is None:
        return None
    black = np.asarray(black_for(sensor, edit.black_mode), dtype=np.float32)
    scale = (np.float32(sensor["white"]) - black) * np.float32(DSP_INPUT_SCALE * cam["gain"]) * cam["pregain"]
    return scale.astype(np.float32)


def sony_dsp_setup(sensor, edit):
    """What develop() needs for the exact Sony rendering of this image, or None
    when the image is not rendered that way (or the file has no camera registers):
    (camera registers, white balance after the matrix, scale from normalised
    RGBE to the processor's 12-bit units). The registers carry this edit's
    contrast and saturation (idc_adjusted_camera) and the camera its tone curve tables
    ("tone_luts"), so apply_basic leaves those out."""
    cam = sensor.get("camera")
    if cam is None or getattr(edit, "render", "default") != "sony" or edit.ir:
        return None
    if edit.wb_preset == "asshot":
        wb_post = cam["wb"]
    elif uses_idc_preset(edit, sensor):
        wb_post = idc_preset_wb(edit.wb_preset)
    else:
        wb_post = dsp_white_balance(wb_from_temp_tint(edit.temp, edit.tint), cam)
    scale = dsp_input_scale(sensor, edit)
    # IDC's contrast and saturation are register changes, and its tone curve is part of its
    # renderer: the processor does all three itself
    cam = idc_adjusted_camera(cam, edit.contrast, edit.saturation)
    luts = idc_tone_luts(getattr(edit, "tone_curve", ()))
    if luts is not None:
        cam = dict(cam, tone_luts=luts)
    return cam, wb_post, scale


_DEVELOP_POOL = None
_ON_ONE_THREAD = threading.local()      # .on set: this thread does all its strips itself


def _develop_pool():
    """Worker threads for develop(): numpy releases the GIL in the heavy steps, so
    strips run in parallel on all cores."""
    global _DEVELOP_POOL
    if _DEVELOP_POOL is None:
        _DEVELOP_POOL = concurrent.futures.ThreadPoolExecutor(
            max_workers=max(1, min(8, os.cpu_count() or 2)), thread_name_prefix="develop")
    return _DEVELOP_POOL


def develop(rgbe, edit, wb, cam_to_rgb, strip=256, dsp=None, oog=None, parallel=True, scale12=None,
            exact=False):
    """rgbe: (h, w, 4) linear camera data, black-subtracted, negatives allowed.
    Returns LINEAR float32 RGB in [0, 1] in the output space of `cam_to_rgb`.
    `dsp` (from sony_dsp_setup) switches the Sony rendering to the exact camera
    colour processor; without it the Sony rendering is v18's approximation.
    `cam_to_rgb` comes from output_matrix(edit, space): 3x4 camera -> RGB for the
    default rendering, 3x3 linear sRGB -> RGB for the Sony rendering.
    With highlight reconstruction off and the default rendering this is the
    identical sequence of operations, in the identical order, to v15's render().
    `oog`: optional (h, w) bool array, set where the colour lies outside the
    output space (default rendering only). Strips run on several threads.
    A frame from IDC's demosaic carries two planes after R G B E; `scale12`
    (dsp_input_scale) puts them in proportion for the default rendering.
    `exact`: the Sony rendering in IDC's own arithmetic (render_sony_exact), for a
    whole full-resolution sensor frame (not cropped, turned or binned)."""
    h, w, planes = rgbe.shape
    idc = planes >= IDC_PLANES
    if idc and scale12 is None:
        scale12 = dsp[2] if dsp is not None else np.full(4, 4000.0, dtype=np.float32)
    rebuilt = reconstruct_highlights(rgbe[..., :4], wb) if edit.highlights else None
    out = np.empty((h, w, 3), dtype=np.float32)
    wb = np.asarray(wb, dtype=np.float32)
    m_t = np.ascontiguousarray(cam_to_rgb.T, dtype=np.float32)
    gain = np.float32(2.0 ** edit.exposure)
    bp = np.float32(edit.black_point / 10000.0)
    sony = getattr(edit, "render", "default") == "sony" and not edit.ir

    def finish_sony(y, n, srgb):
        """Linear sRGB from the Sony rendering -> the output space, black point, clip."""
        if m_t.shape == (3, 3) and not np.allclose(m_t, np.eye(3)):
            lin = (srgb.reshape(-1, 3) @ m_t).reshape(n, w, 3)
        else:                                        #    sRGB output (or a 3x4 matrix passed by mistake)
            lin = srgb
        if bp:                                       #    neutral black point, on the finished picture
            lin = (lin - bp) / (np.float32(1.0) - bp)
        np.clip(lin, 0.0, 1.0, out=lin)              #    (no roll-off: Sony's curve has its own shoulder)
        out[y:y + n] = lin

    exact = exact and sony and dsp is not None and dsp[0].get("stage") is not None

    def sony_input(a, b):
        """Rows a..b of the frame as the camera processor's input: un-balanced RGBE in its
        12-bit units with the exposure, and IDC's luminance detail and chroma kill."""
        cam, wb_post, scale = dsp
        part = rgbe[a:b]
        raw12 = part[..., :4] * scale if rebuilt is None else rebuilt[a:b] / wb * scale
        if edit.exposure:
            raw12 *= gain
        detail = kill = None
        if idc:
            detail = part[..., 4] * gain if edit.exposure else part[..., 4]
            kill = part[..., 5]
        return raw12, detail, kill

    def one(y):
        part = rgbe[y:y + strip]
        if exact:                                    # 3-6 (Sony, bit for bit): whole rows, 2 rows of context
            n = part.shape[0]
            a, b = max(0, y - 2), min(h, y + n + 2)
            if HAVE_NUMBA and rebuilt is None:       #    compiled: straight from the frame rows
                rows = rgbe[a:b]
                srgb = render_sony_exact_rows(rows, dsp[2], gain if edit.exposure else None,
                                              rows[..., 4] if idc else None, rows[..., 5] if idc else None,
                                              dsp[0], dsp[1], edit.sony_curve, context=(y - a, b - y - n),
                                              exposure=edit.exposure)
                finish_sony(y, n, srgb)
                return
            raw12, detail, kill = sony_input(a, b)
            srgb = render_sony_exact(raw12, dsp[0], dsp[1], edit.sony_curve, detail, kill,
                                     context=(y - a, b - y - n), exposure=edit.exposure)
            del raw12, detail, kill
            finish_sony(y, n, srgb)
            return
        if rebuilt is None:
            img = part[..., :4] * wb                 # 1. white balance (new array)
            np.minimum(img, 1.0, out=img)            # 2. clip the TOP only
        else:
            img = rebuilt[y:y + strip]               # 1+2. balanced, clipped channels rebuilt, top kept
        n = img.shape[0]
        if sony:                                     # 3-6 (Sony): matrix, exposure, Sony tone curve
            if dsp is not None:                      #    the camera's colour processor (floating point)
                raw12, detail, kill = sony_input(y, y + n)
                srgb = render_sony_dsp(raw12, dsp[0], dsp[1], edit.sony_curve, detail, kill, edit.exposure)
                del raw12, detail, kill
            else:
                if idc:
                    img = idc_finish_rgbe(img, part, scale12)
                srgb = render_sony(img, edit.sony_curve, gain)
            finish_sony(y, n, srgb)
            return
        if idc:                                      # 2b. IDC's demosaic: sharp luminance, chroma kill
            img = idc_finish_rgbe(img, part, scale12)
        if edit.ir:                                  # 3a. false colour (original mapping)
            lin = np.empty((n, w, 3), dtype=np.float32)
            lin[..., 0] = img[..., 2]
            lin[..., 1] = 0.5 * (img[..., 1] + img[..., 3])
            lin[..., 2] = img[..., 0]
        else:                                        # 3b. RGBE -> XYZ D50 -> linear RGB
            lin = (img.reshape(-1, 4) @ m_t).reshape(n, w, 3)
        if edit.exposure:                            # 4. exposure
            lin *= gain
        if bp:                                       # 5. neutral black point
            lin = (lin - bp) / (np.float32(1.0) - bp)
        if edit.rolloff:                             # 6. highlight roll-off
            t = np.float32(0.8)
            m = lin > t
            lin[m] = t + (1.0 - t) * (1.0 - np.exp(-(lin[m] - t) / (1.0 - t)))
        if oog is not None and not edit.ir:          #    colours the output space cannot hold
            lo, hi = lin.min(axis=2), lin.max(axis=2)
            oog[y:y + strip] = lo < -np.maximum(0.004, 0.03 * hi)
        np.clip(lin, 0.0, 1.0, out=lin)              # 7. the ONLY lower clip
        out[y:y + strip] = lin

    if parallel:
        list(_develop_pool().map(one, range(0, h, strip)))
    else:
        for y in range(0, h, strip):
            one(y)
    return out


# ---- whole-picture finishing: fringes and colour noise ---------------------------
# These need neighbourhoods, so they run on the finished picture rather than
# strip by strip. Radii are given at full resolution; `scale` shrinks them for
# a smaller preview so the effect looks the same at every size.

def _to_opponent(lin):
    g = np.power(np.clip(lin, 0.0, 1.0), np.float32(1.0 / 2.2))
    y = g @ np.array([0.299, 0.587, 0.114], dtype=np.float32)
    return y, g[..., 2] - y, g[..., 0] - y               # luma, blue-difference, red-difference


def _from_opponent(y, cb, cr):
    r = y + cr
    b = y + cb
    g = (y - 0.299 * r - 0.114 * b) / 0.587
    out = np.stack([r, g, b], axis=-1)
    # (the floor keeps x ** 2.2 from underflowing, which is ~30x slower in numpy; 1e-12 ** 2.2 is 0 in effect)
    np.clip(out, 1e-12, 1.0, out=out)
    return np.power(out, np.float32(2.2)).astype(np.float32)


def _guided(guide, sources, r, eps):
    """He et al.'s guided filter: smooths each of `sources` except where `guide`
    has edges. Output depends on input up to 2r rows away."""
    box = lambda z: uniform_filter(z, size=2 * r + 1, mode="mirror")
    mg = box(guide)
    var = box(guide * guide) - mg * mg + eps
    out = []
    for src in sources:
        ms = box(src)
        a = (box(guide * src) - mg * ms) / var
        b = ms - a * mg
        out.append(box(a) * guide + box(b))
    return out


def _strip_map(fn, img, halo, strip=256, parallel=True):
    """fn applied to horizontal strips of img, on the develop threads. Each strip
    carries `halo` extra rows above and below, so a filter that reaches at most
    `halo` rows gives the same result as on the whole picture."""
    h = img.shape[0]
    starts = list(range(0, h, strip))
    if not parallel or len(starts) == 1:
        return fn(img)

    def one(y0):
        y1 = min(h, y0 + strip)
        a, b = max(0, y0 - halo), min(h, y1 + halo)
        return fn(img[a:b])[y0 - a:y1 - a]

    return np.concatenate(list(_develop_pool().map(one, starts)), axis=0)


def reduce_chroma_noise(lin, amount, scale=1.0, parallel=True):
    """Colour noise reduction: the colour-difference planes are smoothed over a
    radius that grows with `amount` (0..100), following the brightness edges so
    colours do not bleed across them. Brightness detail is untouched."""
    a = float(np.clip(amount, 0, 100)) / 100.0
    if a <= 0:
        return lin
    r = max(1, int(round((1.0 + 7.0 * a) * scale)))
    eps = np.float32((0.004 + 0.03 * a) ** 2)
    mix = np.float32(min(1.0, 0.35 + a))

    def run(part):
        y, cb, cr = _to_opponent(part)
        cb2, cr2 = _guided(y, (cb, cr), r, eps)
        return _from_opponent(y, cb + mix * (cb2 - cb), cr + mix * (cr2 - cr))

    return _strip_map(run, lin, 2 * r, parallel=parallel)


def remove_fringes(lin, amount, scale=1.0, parallel=True):
    """Purple (and green) fringe removal: colours in those hue ranges are
    desaturated where they sit within a few pixels of a high-contrast edge,
    which is where the F828's lens and sensor produce them. Blue sky has no red
    in it and is left alone."""
    a = float(np.clip(amount, 0, 100)) / 100.0
    if a <= 0:
        return lin
    half = max(1, int(round(6 * scale)))
    ramp = lambda v, lo, hi: np.clip((v - lo) / (hi - lo), 0.0, 1.0)

    def run(part):
        y, cb, cr = _to_opponent(part)
        size = 2 * half + 1
        contrast = (maximum_filter(y, size=size, mode="nearest")
                    - minimum_filter(y, size=size, mode="nearest"))
        near_edge = ramp(contrast, 0.15, 0.40)
        hue = np.degrees(np.arctan2(cr, cb))             # 0 = blue-violet, 90 = red, -135 = green
        sat = np.hypot(cb, cr)
        purple = ramp(hue, -14.0, -2.0) * ramp(-hue, -80.0, -62.0)     # sky (about -20 to -40) is spared
        green = 0.6 * ramp(hue, -170.0, -150.0) * ramp(-hue, 100.0, 120.0)
        w = (a * near_edge * np.maximum(purple, green) * ramp(sat, 0.04, 0.10)).astype(np.float32)
        keep = np.float32(1.0) - w
        return _from_opponent(y, cb * keep, cr * keep)

    return _strip_map(run, lin, half, parallel=parallel)


# ---- tone and presence: the Lightroom-style basic sliders (v21.0.7) -----------------
# They work on the finished picture (after noise reduction), in this order: dehaze
# (on linear light), contrast, highlights / shadows, whites / blacks, clarity,
# texture, saturation. Contrast and saturation are Image Data Converter's own, with
# IDC's own arithmetic (v21.0.12): IDC pulls the colour stage's luma table towards a
# built-in S curve (+100) or flat curve (-100) and leaves the colour differences
# alone, and it moves the four colour-difference gains towards 255 (+) or towards 0
# (-). With the Sony rendering of a file that has the camera's registers, the
# processor itself runs with IDC's changed registers (idc_adjusted_camera), so the
# full-size export is IDC's, bit for bit; everywhere else (the Adobe-style
# rendering, masks) the same tables and gains act on the finished picture as IDC's
# processor would on its own output (sRGB-encoded YCbCr). The others are local: they
# follow an edge-preserving (guided-filter) blur of the brightness, so they change
# areas rather than single pixels and leave no halos along strong edges. Radii are
# full-resolution pixels times `scale`, so every preview size looks like the export.

BASIC_FIELDS = ("contrast", "tone_highlights", "tone_shadows", "whites", "blacks", "texture", "clarity",
                "dehaze", "saturation")
# IDC SR's contrast targets for the 80-entry luma table, at luma 16 (i + 1) (exe 0x549dc0 / 0x549e60).
IDC_CONTRAST_T_PLUS = (
    0, 1, 3, 7, 11, 15, 21, 28, 35, 45, 54, 64, 75, 87, 100, 113, 128, 143, 160, 177, 195, 214, 234, 255,
    276, 299, 322, 346, 372, 398, 425, 452, 480, 511, 551, 593, 635, 675, 713, 736, 760, 779, 796, 812, 827,
    841, 854, 867, 879, 890, 901, 912, 923, 933, 943, 952, 961, 971, 980, 988, 998, 1006, 1016, 1027, 1041,
    1056, 1072, 1088, 1104, 1120, 1136, 1152, 1168, 1184, 1200, 1216, 1232, 1248, 1264, 1280)
IDC_CONTRAST_T_MINUS = (
    96, 135, 166, 192, 214, 235, 253, 271, 288, 303, 317, 331, 345, 358, 371, 383, 395, 406, 418, 429, 439,
    450, 460, 470, 479, 489, 498, 507, 516, 525, 534, 542, 551, 559, 566, 571, 576, 579, 582, 586, 591, 597,
    605, 614, 623, 634, 646, 660, 674, 690, 706, 724, 743, 763, 785, 807, 831, 856, 882, 909, 937, 966, 993,
    1017, 1038, 1056, 1072, 1088, 1104, 1120, 1136, 1152, 1168, 1184, 1200, 1216, 1232, 1248, 1264, 1280)
# The luma table's inputs as the colour stage reads it: entry k at 16 k (entry 0 = 0), inputs above
# 0x4f0 held there.
IDC_LUT_Y_X = np.arange(80, dtype=np.float32) * np.float32(16.0)
# The colour-difference gains of the 'Real' mode (registers 0x68c..0x68f: Cb+, Cr+, Cb-, Cr-), used when a
# file has no camera registers.
IDC_CHROMA_GAINS_REAL = {"cb_gain": (72, 77), "cr_gain": (57, 65)}
# Finished sRGB-encoded luma (0..1) -> the luma the colour stage's table reads: Y8 = y * 131 / 128 / 4,
# encoded = Y8 * DSP_OUTPUT_SCALE.
IDC_LUMA_IN = 4.0 / DSP_OUTPUT_SCALE * 128.0 / 131.0
LUMA_601 = np.array([0.299, 0.587, 0.114], dtype=np.float32)


def basic_active(edit):
    return any(getattr(edit, f, 0) for f in BASIC_FIELDS) or bool(getattr(edit, "tone_curve", ()))


def _smoothstep(lo, hi, x):
    t = np.clip((x - np.float32(lo)) / np.float32(hi - lo), 0.0, 1.0)
    return t * t * (np.float32(3.0) - np.float32(2.0) * t)


def _f32(x):
    """A value IDC stores as a single-precision float."""
    return float(np.float32(x))


def idc_slider(v):
    """A -100..100 slider value -> IDC's slider unit: its 0..200 position, (pos - 100) * 0.01 as a float."""
    return _f32(int(round(float(np.clip(v, -100, 100)))) * 0.01)


def idc_toward_limit(g, f, bits):
    """IDC's register move (exe 0x401f40): an unsigned `bits`-wide value g towards its maximum
    (f > 0) or towards 0 (f <= 0) by the fraction |f|, in single precision, truncated."""
    mx, g32, f = _f32((1 << bits) - 1), _f32(g), _f32(f)
    r = _f32((mx - g32) * f + g32) if f > 0.0 else _f32(g32 - (0.0 - g32) * f)
    return int(r)


def idc_contrast_lut(f, lut=None):
    """IDC's contrast (exe 0x4045b0): the colour stage's 80-entry luma table pulled towards
    the S curve (f > 0) or the flat curve (f < 0): new = (x + (T - x) |f|) * old / x at
    x = 16 (i + 1), each step in single precision, truncated."""
    lut = IDC_LUT_Y_IDENTITY if lut is None else lut
    f = _f32(f)
    out = []
    for i in range(80):
        x = _f32(_f32(i + 1) * 16.0)
        if f > 0.0:
            d = _f32((_f32(IDC_CONTRAST_T_PLUS[i]) - x) * f)
        else:
            d = _f32(-((_f32(IDC_CONTRAST_T_MINUS[i]) - x) * f))
        out.append(int(_f32((d + x) * _f32(lut[i]) / x)))
    return out


def idc_luma_table(lut):
    """An 80-entry luma table as the colour stage reads it, for np.interp on IDC_LUT_Y_X;
    None for the identity table (nothing to do)."""
    lut = [int(v) for v in list(lut)[:79]]
    if lut == IDC_LUT_Y_IDENTITY[:79]:
        return None
    return np.asarray([0] + lut, dtype=np.float32)


def _cam_gains(cam):
    """(Cb+, Cr+, Cb-, Cr-) chroma gains of a camera dict (the Real defaults without one)."""
    g = cam if cam is not None and "cb_gain" in cam else IDC_CHROMA_GAINS_REAL
    return (int(g["cb_gain"][0]), int(g["cr_gain"][0]), int(g["cb_gain"][1]), int(g["cr_gain"][1]))


def idc_adjusted_camera(cam, contrast=0, saturation=0):
    """The camera registers IDC's colour stage renders with for these contrast and
    saturation values (-100..100): the luma table through idc_contrast_lut and the four
    chroma gains through idc_toward_limit (8 bits), as IDC's develop object sets them
    (exe 0x404560; contrast first, saturation after the picture effect, which the
    converter leaves at normal). A copy; `cam` itself is returned when both are 0."""
    if cam is None or not (contrast or saturation):
        return cam
    out = dict(cam)
    st = cam.get("stage")
    lut = list(st["lut_y"]) if st else list(IDC_LUT_Y_IDENTITY)
    if contrast:
        lut = idc_contrast_lut(idc_slider(contrast), lut)
    gains = _cam_gains(cam)
    if saturation:
        f = idc_slider(saturation)
        gains = tuple(idc_toward_limit(g, f, 8) for g in gains)
    out["lut_y"] = lut
    out["cb_gain"], out["cr_gain"] = (gains[0], gains[2]), (gains[1], gains[3])
    if st:
        out["stage"] = dict(st, lut_y=lut, g68c=gains[0], g68d=gains[1], g68e=gains[2], g68f=gains[3])
    return out


def idc_chroma_factors(amount, cam=None):
    """IDC's saturation slider as factors on (Cb+, Cb-, Cr+, Cr-): the new gain over the
    old one (+ moves each gain towards 255, - towards 0; -100 = black and white)."""
    f = idc_slider(amount)
    cb_p, cr_p, cb_m, cr_m = _cam_gains(cam)
    return np.array([idc_toward_limit(g, f, 8) / max(g, 1) for g in (cb_p, cb_m, cr_p, cr_m)],
                    dtype=np.float32)


# ---- IDC's tone curve palette (v21.0.13) --------------------------------------------
# Four point curves, Y (brightness), R, G and B, each 2 to 7 points on IDC's 0..511
# grid. IDC (exe 0x48a0a0) turns each point into doubles as v * (1 / 511), runs a
# smooth cubic through them (0x489860: each inner point's direction from its two
# neighbours weighted by chord length, handles a third of the chord and never past
# the next point's x), samples every segment 32 times into a 65536-entry 16-bit
# table (0x4890a0) and, when it renders (0x502250 and the export writers from 0x5031c0
# on), looks the 16-bit luma up in the Y table before YCbCr -> RGB, and then each of
# R, G and B in its own table. Every step below is IDC's, in the same double
# arithmetic and order, so the tables are IDC's bit for bit.

TONE_CURVE_CHANNELS = (("y", "Brightness"), ("r", "Red"), ("g", "Green"), ("b", "Blue"))
TONE_CURVE_MAX = 511                     # IDC's grid: 0..511
TONE_CURVE_POINTS = 7                    # points per curve, ends included
TONE_CURVE_LINE = ((0, 0), (511, 511))   # a curve that changes nothing
IDC_CURVE_UNIT = 0.0019569471624266144   # 1 / 511, as IDC multiplies by it
_IDC_CURVE_ORDER = (1, 2, 3, 0)          # IDC's curve slots 0..3 are R, G, B, Y; ours are Y, R, G, B


def clean_tone_curve(v):
    """A stored tone curve -> the Edit field: () when nothing changes, else four tuples of
    (x, y) points (Y, R, G, B), x strictly rising, 2..7 points on 0..511. None if v is no curve."""
    if v is None or v == () or v == []:
        return ()
    if not isinstance(v, (list, tuple)) or len(v) != 4:
        return None
    out = []
    for c in v:
        if not isinstance(c, (list, tuple)) or not 2 <= len(c) <= TONE_CURVE_POINTS:
            return None
        pts = []
        for p in c:
            if (not isinstance(p, (list, tuple)) or len(p) != 2
                    or not all(isinstance(t, (int, float)) and not isinstance(t, bool) for t in p)):
                return None
            pts.append((int(min(max(round(p[0]), 0), TONE_CURVE_MAX)), int(min(max(round(p[1]), 0), TONE_CURVE_MAX))))
        if any(b[0] <= a[0] for a, b in zip(pts, pts[1:])):
            return None
        out.append(tuple(pts))
    out = tuple(out)
    return () if all(c == TONE_CURVE_LINE for c in out) else out


def tone_curve_points(curves, i):
    """Curve i (0 = Y, 1 = R, 2 = G, 3 = B) of an Edit's tone_curve field."""
    return tuple(curves[i]) if curves else TONE_CURVE_LINE


def idc_curve_controls(pts):
    """IDC's Bezier control list (exe 0x489860) for points [(x, y), ...] on 0..1:
    P0, P0, in1, P1, out1, ..., Pn, Pn (the two ends have no handles)."""
    n = len(pts)
    if n < 2:
        return []
    out = [pts[0], pts[0]]
    third = 0.3333333333333333
    for i in range(1, n - 1):
        (ax, ay), (px, py), (cx, cy) = pts[i - 1], pts[i], pts[i + 1]
        d5, d30, d6, d3 = ax - px, ay - py, cx - px, cy - py
        d4 = math.sqrt(d30 * d30 + d5 * d5)
        d2 = math.sqrt(d3 * d3 + d6 * d6)
        r21, r12 = d2 / d4, d4 / d2
        tx = d6 * r12 - d5 * r21
        ty = r12 * d3 - r21 * d30
        k = 1.0 / math.sqrt(ty * ty + tx * tx)
        inx, iny = k * d4 * -third * tx, k * d4 * -third * ty
        ox, oy = k * d2 * third * tx, k * d2 * third * ty
        a = abs(inx)
        if 1e-10 < a and abs(d5) < a:
            s = abs(d5) / a
            inx, iny = s * inx, s * iny
        a = abs(ox)
        if 1e-10 < a and abs(d6) < a:
            s = abs(d6) / a
            ox, oy = ox * s, oy * s
        out += [(px + inx, py + iny), (px, py), (px + ox, py + oy)]
    out += [pts[-1], pts[-1]]
    return out


def _idc_round16(v):
    """IDC's (uint)(longlong)ROUND(v) as an int: round half to even; NaN, infinities and
    values beyond 64 bits give the x87's 'integer indefinite', whose low word is 0."""
    v = np.asarray(v, dtype=np.float64)
    ok = np.isfinite(v) & (np.abs(v) < 9.2e18)
    r = np.where(ok, np.rint(np.where(ok, v, 0.0)), 0.0).astype(np.int64)
    return (r & 0xffffffff).astype(np.uint32).view(np.int32).astype(np.int64)


def idc_curve_lut(points, n=65536):
    """IDC's 16-bit table for one curve (exe 0x4890a0): points [(x, y), ...] on IDC's
    0..511 grid -> n uint16 entries. Each segment is sampled at t = k / 32 and the
    table filled with straight lines between the samples, in IDC's double arithmetic."""
    pts = [(float(x) * IDC_CURVE_UNIT, float(y) * IDC_CURVE_UNIT) for x, y in points]
    ctl = idc_curve_controls(pts)
    lut = np.zeros(n, dtype=np.uint16)
    d8 = float(n - 1)
    x_prev, y_prev = 0.0, ctl[0][1]
    x = x_prev
    for s in range(len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = ctl[3 * s:3 * s + 4]
        for k in range(1, 33):
            t = k * 0.03125
            u = 1.0 - t
            b0 = u * u * u
            b1 = u * u * t * 3.0
            b2 = t * t * u * 3.0
            b3 = t * t * t
            x = b0 * x0 + b2 * x2 + b1 * x1 + b3 * x3
            y = b0 * y0 + b1 * y1 + b2 * y2 + b3 * y3
            i0 = int(_idc_round16(d8 * x_prev))
            cnt = int(_idc_round16(d8 * x)) - i0
            if cnt >= 0:
                j = np.arange(cnt + 1, dtype=np.float64)
                with np.errstate(divide="ignore", invalid="ignore"):
                    v = _idc_round16((j * ((y - y_prev) / (x - x_prev)) / d8 + y_prev) * 65535.0)
                v = np.minimum(np.maximum(v, 0), 0xffff)
                a, b = max(i0, 0), min(i0 + cnt + 1, n)          # (IDC's points never leave 0..1)
                if b > a:
                    lut[a:b] = v[a - i0:b - i0]
            x_prev, y_prev = x, y
    if x < 1.0:
        i0 = max(int(_idc_round16(d8 * x_prev)), 0)
        v = int(_idc_round16(y_prev * 65535.0))
        lut[i0:] = 0 if v < 0 else min(v, 0xffff)
    return lut


@functools.lru_cache(maxsize=64)
def _curve_lut_cached(points):
    lut = idc_curve_lut(points)
    lut.setflags(write=False)
    return lut


def idc_tone_luts(curves):
    """The four tables IDC renders with, in IDC's slot order (R, G, B, Y), as a (4, 65536)
    uint16 array; None when the curves change nothing."""
    if not curves:
        return None
    luts = [_curve_lut_cached(tuple(tuple(p) for p in tone_curve_points(curves, i))) for i in range(4)]
    out = np.stack([luts[k] for k in _IDC_CURVE_ORDER])
    ident = np.arange(65536, dtype=np.uint16)
    if all(np.array_equal(t, ident) for t in out):
        return None
    return out


def _lut_lerp(lut, x):
    """lut (65536 entries, 16-bit units) at float positions x (16-bit units), straight
    lines between entries; float32, 16-bit units."""
    x = np.clip(x, 0.0, 65535.0)
    i = np.minimum(x.astype(np.int32), 65534)
    f = (x - i).astype(np.float32)
    lo = lut[i].astype(np.float32)
    return lo + (lut[i + 1].astype(np.float32) - lo) * f


def apply_tone_luts_encoded(enc, luts):
    """IDC's tone curve on a finished sRGB-encoded picture (..., 3), 0..1, as IDC's renderer
    has it: the Y table on the Rec.601 luma (R, G and B move together, so the colour
    differences stay), clipped as its YCbCr -> RGB clips, then the R, G and B tables."""
    k = np.float32(65535.0)
    y = enc @ LUMA_601
    enc = enc + ((_lut_lerp(luts[3], y * k) / k) - y)[..., None]
    np.clip(enc, 0.0, 1.0, out=enc)
    out = np.empty_like(enc)
    for c in range(3):
        out[..., c] = _lut_lerp(luts[c], enc[..., c] * k) / k
    return out


def _fast_guided(guide, src, r, eps, sub=1):
    """Guided filter, worked out on a copy shrunk `sub` times (He's fast guided filter):
    the coefficients are smooth, so they are enlarged again and applied at full size."""
    if sub > 1 and min(guide.shape) >= 8 * sub:
        h, w = guide.shape
        hh, ww = h // sub * sub, w // sub * sub
        g_s = block_mean(guide[:hh, :ww, None], sub)[..., 0]
        s_s = block_mean(src[:hh, :ww, None], sub)[..., 0]
        rr = max(1, int(round(r / sub)))
    else:
        g_s, s_s, rr, sub = guide, src, max(1, int(round(r))), 1
    box = lambda z: uniform_filter(z, size=2 * rr + 1, mode="mirror")
    mg, ms = box(g_s), box(s_s)
    a = (box(g_s * s_s) - mg * ms) / (box(g_s * g_s) - mg * mg + np.float32(eps))
    b = ms - a * mg
    a, b = box(a), box(b)
    if sub > 1:
        h, w = guide.shape
        a, b = _enlarge(a, w, h), _enlarge(b, w, h)
    return (a * guide + b).astype(np.float32)


def _enlarge(a, w, h):
    """A smooth float plane enlarged to w x h (bilinear, pixel centres aligned)."""
    return np.asarray(Image.fromarray(np.ascontiguousarray(a, dtype=np.float32), mode="F")
                      .resize((w, h), Image.Resampling.BILINEAR), dtype=np.float32)


def dehaze(lin, amount, scale=1.0):
    """Haze removal by the dark-channel prior (He, Sun and Tang 2009) on linear light:
    the haze's colour comes from the haziest part of the picture, and how much of it
    lies over each area from the darkest colour nearby. + takes that much away (at
    +100 nearly all of it), - lays an even veil of it over the picture."""
    a = float(np.clip(amount, -100, 100)) / 100.0
    if not a:
        return lin
    h, w = lin.shape[:2]
    k = max(1, min(h, w) // 400)                       # haze is smooth: estimate it on a small copy
    small = block_mean(lin[:h // k * k, :w // k * k], k) if k > 1 else lin
    dark = small.min(axis=2)
    r = max(1, int(round(min(small.shape[:2]) * 0.02)))
    dark_min = minimum_filter(dark, size=2 * r + 1, mode="nearest")
    top = dark_min >= np.quantile(dark_min, 0.999)
    air = small[top].mean(axis=0) if top.any() else np.ones(3, np.float32)
    air = np.clip(air, 0.25, 1.0).astype(np.float32)
    if a < 0:                                          # add haze: an even veil of the haze colour
        v = np.float32(0.5 * -a)
        return (lin * (1 - v) + air * v).astype(np.float32)
    omega = np.float32(0.95 * a)
    t = 1.0 - omega * minimum_filter((small / air).min(axis=2), size=2 * r + 1, mode="nearest")
    y = small @ LUMA_601
    t = _fast_guided(y.astype(np.float32), t.astype(np.float32), 2 * r, 1e-3)
    if k > 1:                                          # back to full size
        t = _enlarge(t, w, h)
    t = np.maximum(t, np.float32(0.1))[..., None]
    out = (lin - air) / t + air
    return np.clip(out, 0.0, 1.0).astype(np.float32)


def _strips_run(fn, h, parallel=True, strip=256):
    """fn(a, b) for horizontal strips of rows a..b, on the develop threads."""
    starts = list(range(0, h, strip))
    if not parallel or len(starts) == 1 or getattr(_ON_ONE_THREAD, "on", False):
        for y0 in starts:
            fn(y0, min(h, y0 + strip))
        return
    list(_develop_pool().map(lambda y0: fn(y0, min(h, y0 + strip)), starts))


def apply_basic(lin, edit, scale=1.0, cam=None, parallel=True, processor=False):
    """The tone and presence sliders on a finished linear picture (h, w, 3), 0..1.
    processor=True: the camera's colour processor rendered the picture with IDC's
    contrast and saturation registers and its tone curve already (sony_dsp_setup), so
    those three are left out here. Otherwise IDC's tone curve comes last, after the
    saturation, on the sRGB-encoded picture as IDC's renderer has it."""
    contrast = 0 if processor else getattr(edit, "contrast", 0)
    saturation = 0 if processor else getattr(edit, "saturation", 0)
    luts = None if processor else idc_tone_luts(getattr(edit, "tone_curve", ()))
    if not (contrast or saturation or luts is not None
            or any(getattr(edit, f, 0) for f in BASIC_FIELDS if f not in ("contrast", "saturation"))):
        return lin
    scale = max(float(scale), 0.05)
    if edit.dehaze:
        lin = dehaze(lin, edit.dehaze, scale)
    h, w = lin.shape[:2]
    g = np.empty((h, w, 3), dtype=np.float32)
    y = np.empty((h, w), dtype=np.float32)
    ytab = idc_luma_table(idc_contrast_lut(idc_slider(contrast))) if contrast else None
    k_in = np.float32(IDC_LUMA_IN)

    def to_gamma(a, b):                                 # gamma-2.2 picture and its luma, after IDC's contrast
        part = np.clip(lin[a:b], 0.0, 1.0)
        if ytab is not None:                            # IDC's luma table on the sRGB-encoded luma, as its
            enc = encode_trc(part, "srgb")              # processor has it: R, G and B move together, so the
            ye = enc @ LUMA_601                         # colour differences stay
            enc += (np.interp(ye * k_in, IDC_LUT_Y_X, ytab).astype(np.float32) / k_in - ye)[..., None]
            part = srgb_decode(np.clip(enc, 0.0, 1.0))
        part = np.power(part, np.float32(1.0 / 2.2))
        g[a:b], y[a:b] = part, part @ LUMA_601

    _strips_run(to_gamma, h, parallel)
    tonal = bool(edit.tone_highlights or edit.tone_shadows or edit.whites or edit.blacks or edit.clarity
                 or edit.texture)
    # the areas' brightness: edge-preserving blurs, worked out on small copies
    base_hs = (_fast_guided(y, y, 64.0 * scale, 0.02, sub=max(1, int(round(8 * scale))))
               if edit.tone_highlights or edit.tone_shadows else None)
    base_cl = (_fast_guided(y, y, 24.0 * scale, 0.004, sub=max(1, int(round(4 * scale))))
               if edit.clarity else None)
    s1, s2 = max(0.35, 0.8 * scale), max(0.7, 3.0 * scale)
    halo = int(4 * s2) + 1
    sh, hh = np.float32(edit.tone_shadows / 100.0), np.float32(edit.tone_highlights / 100.0)
    wh, bl = np.float32(0.25 * edit.whites / 100.0), np.float32(0.15 * edit.blacks / 100.0)
    cl, tx = np.float32(0.8 * edit.clarity / 100.0), np.float32(edit.texture / 100.0)
    sat = idc_chroma_factors(saturation, cam) if saturation else None
    out = np.empty((h, w, 3), dtype=np.float32)

    def finish(a, b):
        gg, yy = g[a:b], y[a:b]
        if tonal:
            yn = yy.copy()
            if base_hs is not None:                     # highlights / shadows: by the area's brightness
                bb = base_hs[a:b]
                if sh:
                    yn += np.float32(0.35) * sh * _smoothstep(0.0, 0.15, bb) * (1 - _smoothstep(0.15, 0.65, bb))
                if hh:
                    yn += np.float32(0.25) * hh * _smoothstep(0.35, 0.85, bb)
            if wh:                                      # whites / blacks: the ends of the tone range
                yn += wh * np.clip((yn - np.float32(0.3)) / np.float32(0.7), 0.0, 1.0) ** 2
            if bl:
                yn += bl * np.clip((np.float32(0.5) - yn) / np.float32(0.5), 0.0, 1.0) ** 2
            if cl:                                      # clarity: mid-tone local contrast, edges kept
                bc = base_cl[a:b]
                d = yy - bc
                if cl > 0:                              # the faintest ripples are noise: leave them
                    d = d * (d * d / (d * d + np.float32(0.008 ** 2)))
                yn += cl * d * (1.0 - (2.0 * np.clip(bc, 0.0, 1.0) - 1.0) ** 2)
            if tx:                                      # texture: fine detail between noise and edges
                a2, b2 = max(0, a - halo), min(h, b + halo)
                ys = y[a2:b2]
                band = (gaussian_filter(ys, s1, mode="mirror") - gaussian_filter(ys, s2, mode="mirror"))[a - a2:b - a2]
                if tx > 0:
                    band = band / (1.0 + (band / np.float32(0.04)) ** 2)   # strong edges are left alone
                yn += tx * band
            # brightness changes keep hue and saturation (R, G and B scaled together; added
            # instead in the deepest shadows, where a ratio would only amplify noise)
            wr = _smoothstep(0.0, 0.03, yy)
            ratio = yn / np.maximum(yy, np.float32(1e-4))
            gg = gg * (1 + (ratio - 1) * wr)[..., None] + ((yn - yy) * (1 - wr))[..., None]
            m = gg.max(axis=2)
            over = m > 1.0
            if over.any():                              # too bright for one channel: towards white
                yc = np.clip(yn, 0.0, 1.0)
                k = np.where(over, np.clip((1.0 - yc) / np.maximum(m - yc, 1e-6), 0.0, 1.0), 1.0)
                gg = yc[..., None] + (gg - yc[..., None]) * k[..., None]
        gg = np.power(np.clip(gg, 0.0, 1.0), np.float32(2.2))
        if sat is not None:                             # saturation: IDC's new colour-difference gains over
            enc = encode_trc(gg, "srgb")                # the old ones, on the sRGB-encoded YCbCr its
            yy = enc @ LUMA_601                         # processor puts out
            cb = enc[..., 2] - yy
            cr = enc[..., 0] - yy
            cb *= np.where(cb >= 0, sat[0], sat[1])
            cr *= np.where(cr >= 0, sat[2], sat[3])
            r_, b_ = yy + cr, yy + cb
            enc = np.stack([r_, (yy - LUMA_601[0] * r_ - LUMA_601[2] * b_) / LUMA_601[1], b_], axis=-1)
            gg = srgb_decode(np.clip(enc, 0.0, 1.0))
        if luts is not None:                            # IDC's tone curve, last, as its renderer has it
            gg = srgb_decode(apply_tone_luts_encoded(encode_trc(gg, "srgb"), luts))
        out[a:b] = gg

    _strips_run(finish, h, parallel)
    return out


# ---- local adjustments: brush, linear and radial masks (v21.0.11) ----------------
# A mask is a plain dict, never changed in place (edits share them with their undo
# history). Positions are fractions of the sensor frame as the camera recorded it
# (before any turn, flip or straighten), so a mask stays on its subject when the
# picture is turned; lengths are fractions of that frame's long edge.
#   {"kind": "linear", "a": [s, t], "b": [s, t]}        full effect at a, none from b on
#   {"kind": "radial", "c": [s, t], "rx": r, "ry": r, "angle": degrees, "feather": 0..100}
#   {"kind": "brush", "strokes": [{"pts": [[s, t], ...], "size": r, "feather": 0..100, "erase": bool}]}
# plus "name", "on", "invert" and "adj" (MASK_ADJ values).
MASK_KINDS = ("brush", "linear", "radial")
MASK_ADJ = (("exposure", "Exposure", -4.0, 4.0), ("contrast", "Contrast", -100, 100),
            ("highlights", "Highlights", -100, 100), ("shadows", "Shadows", -100, 100),
            ("whites", "Whites", -100, 100), ("blacks", "Blacks", -100, 100),
            ("temp", "Temperature", -100, 100), ("tint", "Tint", -100, 100),
            ("saturation", "Saturation", -100, 100), ("texture", "Texture", -100, 100),
            ("clarity", "Clarity", -100, 100), ("dehaze", "Dehaze", -100, 100))
_MASK_BASIC = {"contrast": "contrast", "highlights": "tone_highlights", "shadows": "tone_shadows",
               "whites": "whites", "blacks": "blacks", "texture": "texture", "clarity": "clarity",
               "dehaze": "dehaze", "saturation": "saturation"}


def new_mask(kind, name, **geometry):
    m = {"kind": kind, "name": name, "on": True, "invert": False,
         "adj": {k: (0.0 if k == "exposure" else 0) for k, _l, _lo, _hi in MASK_ADJ}}
    if kind == "linear":
        m.update(a=[0.5, 0.25], b=[0.5, 0.6])
    elif kind == "radial":
        m.update(c=[0.5, 0.5], rx=0.2, ry=0.15, angle=0.0, feather=50)
    else:
        m.update(strokes=[])
    m.update(geometry)
    return m


def clean_masks(data):
    """Masks as stored (edits file, presets): anything malformed is left out, numbers clamped."""
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)  # noqa: E731

    def point(v):
        if isinstance(v, (list, tuple)) and len(v) == 2 and all(num(x) for x in v):
            return [float(min(max(v[0], -2.0), 3.0)), float(min(max(v[1], -2.0), 3.0))]
        return None
    out = []
    for m in data if isinstance(data, (list, tuple)) else []:
        if not isinstance(m, dict) or m.get("kind") not in MASK_KINDS:
            continue
        kind = m["kind"]
        c = new_mask(kind, str(m.get("name", kind.capitalize()))[:40])
        c["on"] = m.get("on") is not False
        c["invert"] = m.get("invert") is True
        adj = m.get("adj") if isinstance(m.get("adj"), dict) else {}
        for k, _l, lo, hi in MASK_ADJ:
            v = adj.get(k)
            if num(v):
                c["adj"][k] = float(min(max(v, lo), hi)) if k == "exposure" else int(round(min(max(v, lo), hi)))
        if kind == "linear":
            a, b = point(m.get("a")), point(m.get("b"))
            if a is None or b is None or (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2 < 1e-10:
                continue
            c["a"], c["b"] = a, b
        elif kind == "radial":
            ctr = point(m.get("c"))
            if ctr is None or not all(num(m.get(k)) for k in ("rx", "ry")):
                continue
            c["c"] = ctr
            c["rx"], c["ry"] = (float(min(max(m[k], 1e-3), 4.0)) for k in ("rx", "ry"))
            c["angle"] = float(m["angle"]) % 360.0 if num(m.get("angle")) else 0.0
            c["feather"] = int(min(max(m["feather"], 0), 100)) if num(m.get("feather")) else 50
        else:
            strokes = []
            for st in m.get("strokes", []) if isinstance(m.get("strokes"), list) else []:
                if not isinstance(st, dict) or not num(st.get("size")):
                    continue
                pts = [q for q in (point(v) for v in st.get("pts", [])) if q is not None] \
                    if isinstance(st.get("pts"), list) else []
                if pts:
                    strokes.append({"pts": pts[:20000], "size": float(min(max(st["size"], 1e-4), 1.0)),
                                    "feather": int(min(max(st.get("feather", 50), 0), 100))
                                    if num(st.get("feather")) else 50,
                                    "erase": st.get("erase") is True})
            c["strokes"] = strokes[:2000]
        out.append(c)
    return tuple(out[:64])


def mask_active(m):
    return bool(m.get("on", True)) and any(v for v in m.get("adj", {}).values())


def masks_key(masks):
    """Something hashable that changes whenever the masks do (for the preview's caches)."""
    return json.dumps(masks, sort_keys=True, separators=(",", ":")) if masks else ""


def _ramp(x, lo, hi):
    """1 below lo, 0 above hi, smooth in between (float32)."""
    if hi - lo < 1e-6:
        return (x < hi).astype(np.float32)
    t = np.clip((x - lo) / np.float32(hi - lo), 0.0, 1.0)
    return (1.0 - t * t * (3.0 - 2.0 * t)).astype(np.float32)


def _brush_raster(strokes, h, w):
    """Painted strokes as weights 0..1 on an h x w sensor frame: each stroke adds (its
    soft-edged line, at its size and feather) or, with erase, takes away."""
    acc = np.zeros((h, w), dtype=np.float32)
    L = float(max(h, w))
    for st in strokes:
        r = max(0.5, st["size"] * L)
        inner = r * (1.0 - st["feather"] / 100.0)
        pts = [(p[0] * w, p[1] * h) for p in st["pts"]]
        keep = [pts[0]]                       # points closer than a quarter of the radius add nothing
        for q in pts[1:]:
            if (q[0] - keep[-1][0]) ** 2 + (q[1] - keep[-1][1]) ** 2 >= (0.25 * r) ** 2:
                keep.append(q)
        if len(pts) > 1 and keep[-1] != pts[-1]:
            keep.append(pts[-1])
        segs = list(zip(keep, keep[1:])) if len(keep) > 1 else [(keep[0], keep[0])]
        xs, ys = [q[0] for q in keep], [q[1] for q in keep]
        x0, x1 = max(0, int(min(xs) - r - 1)), min(w, int(max(xs) + r + 2))
        y0, y1 = max(0, int(min(ys) - r - 1)), min(h, int(max(ys) + r + 2))
        if x0 >= x1 or y0 >= y1:
            continue
        stroke = np.zeros((y1 - y0, x1 - x0), dtype=np.float32)
        for (ax, ay), (bx, by) in segs:
            sx0, sx1 = max(x0, int(min(ax, bx) - r - 1)), min(x1, int(max(ax, bx) + r + 2))
            sy0, sy1 = max(y0, int(min(ay, by) - r - 1)), min(y1, int(max(ay, by) + r + 2))
            if sx0 >= sx1 or sy0 >= sy1:
                continue
            X = np.arange(sx0, sx1, dtype=np.float32)[None, :] + np.float32(0.5)
            Y = np.arange(sy0, sy1, dtype=np.float32)[:, None] + np.float32(0.5)
            dx, dy = bx - ax, by - ay
            n = dx * dx + dy * dy
            if n > 1e-9:
                t = np.clip(((X - ax) * dx + (Y - ay) * dy) / np.float32(n), 0.0, 1.0)
                d = np.hypot(X - (ax + t * dx), Y - (ay + t * dy))
            else:
                d = np.hypot(X - ax, Y - ay)
            sub = stroke[sy0 - y0:sy1 - y0, sx0 - x0:sx1 - x0]
            np.maximum(sub, _ramp(d, inner, r), out=sub)
        tgt = acc[y0:y1, x0:x1]
        if st["erase"]:
            tgt *= 1.0 - stroke
        else:
            np.maximum(tgt, stroke, out=tgt)
    return acc


def mask_raster(m, h, w):
    """A mask's weights 0..1 on an h x w sensor frame (as the camera recorded it)."""
    L = float(max(h, w))
    if m["kind"] == "brush":
        out = _brush_raster(m["strokes"], h, w)
    else:
        X = np.arange(w, dtype=np.float32)[None, :] + np.float32(0.5)
        Y = np.arange(h, dtype=np.float32)[:, None] + np.float32(0.5)
        if m["kind"] == "linear":
            ax, ay, bx, by = m["a"][0] * w, m["a"][1] * h, m["b"][0] * w, m["b"][1] * h
            dx, dy = bx - ax, by - ay
            n = max(dx * dx + dy * dy, 1e-9)
            t = (X - ax) * np.float32(dx / n) + (Y - ay) * np.float32(dy / n)
            out = _ramp(t, 0.0, 1.0)
        else:
            cx, cy = m["c"][0] * w, m["c"][1] * h
            rx, ry = max(m["rx"] * L, 0.5), max(m["ry"] * L, 0.5)
            a = math.radians(m["angle"])
            ca, sa = np.float32(math.cos(a)), np.float32(math.sin(a))
            u = ((X - cx) * ca + (Y - cy) * sa) / np.float32(rx)
            v = (-(X - cx) * sa + (Y - cy) * ca) / np.float32(ry)
            d = np.sqrt(u * u + v * v)
            f = m["feather"] / 100.0
            out = _ramp(d, 1.0 - f, 1.0)
    if m.get("invert"):
        out = 1.0 - out
    return out.astype(np.float32, copy=False)


_MASK_CACHE = collections.OrderedDict()
_MASK_LOCK = threading.Lock()


def mask_weights(m, shape, place=None):
    """A mask's weights for a picture of `shape` (h, w). place None: the picture is the
    sensor frame as it lies. Otherwise (rot_k, flip, (x0, y0, ow, oh)): the picture is
    the window at x0, y0 of the frame turned and flipped to size ow x oh."""
    h, w = shape
    if place is None:
        rot, flip, win = 0, False, None
        sh, sw = h, w
    else:
        rot, flip, win = int(place[0] or 0) % 4, bool(place[1]), place[2]
        ow, oh = win[2], win[3]
        sw, sh = (oh, ow) if rot % 2 else (ow, oh)
    key = (masks_key([m]), h, w, rot, flip, tuple(win) if win else None)
    with _MASK_LOCK:
        hit = _MASK_CACHE.get(key)
        if hit is not None:
            _MASK_CACHE.move_to_end(key)
            return hit
    raster = mask_raster(m, sh, sw)
    if place is not None:
        x0, y0 = win[0], win[1]
        raster = np.ascontiguousarray(apply_orientation(raster, rot, flip)[y0:y0 + h, x0:x0 + w])
    with _MASK_LOCK:
        _MASK_CACHE[key] = raster
        while len(_MASK_CACHE) > 12:
            _MASK_CACHE.popitem(last=False)
    return raster


def _local_gains(temp, tint):
    """Per-channel gains for a mask's temperature / tint (-100..100), brightness kept."""
    k = 0.45 / 100.0
    g = np.array([2.0 ** (k * temp), 2.0 ** (-k * tint * 0.8), 2.0 ** (-k * temp)], dtype=np.float32)
    return g / np.float32(float(g @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)))


def _soft_gain(lin, gains):
    """Multiply linear RGB, easing whatever would pass white into it (hue kept) rather than clipping."""
    out = lin * gains
    m = out.max(axis=2)
    t = np.float32(0.8)
    over = m > t
    if over.any():
        mo = m[over]
        k = (t + (1.0 - t) * (1.0 - np.exp(-(mo - t) / (1.0 - t)))) / mo
        out[over] *= k[:, None]
    return out


def local_adjust(lin, adj, scale=1.0, cam=None, parallel=True):
    """One mask's adjustments on (a part of) the finished linear picture."""
    out = lin
    ev, temp, tint = float(adj.get("exposure", 0.0)), adj.get("temp", 0), adj.get("tint", 0)
    if temp or tint or ev:
        gains = _local_gains(temp, tint) * np.float32(2.0 ** ev)
        out = _soft_gain(out, gains) if (ev > 0 or temp or tint) else out * gains
    e = Edit()
    for k, f in _MASK_BASIC.items():
        setattr(e, f, int(adj.get(k, 0)))
    if basic_active(e):
        out = apply_basic(np.clip(out, 0.0, 1.0), e, scale, cam, parallel=parallel)
    return np.clip(out, 0.0, 1.0)


def apply_masks(lin, masks, scale=1.0, cam=None, place=None, parallel=True):
    """Every switched-on mask with adjustments, in order, on the finished picture: its
    adjustments are worked out where the mask reaches (with room around it for the
    local-contrast filters) and blended in by the mask's weights."""
    h, w = lin.shape[:2]
    for m in masks:
        if not mask_active(m):
            continue
        wt = mask_weights(m, (h, w), place)
        rows = np.flatnonzero(wt.max(axis=1) > 1.0 / 1024)
        if rows.size == 0:
            continue
        cols = np.flatnonzero(wt[rows[0]:rows[-1] + 1].max(axis=0) > 1.0 / 1024)
        pad = int(96 * max(scale, 0.05)) + 4
        y0, y1 = max(0, rows[0] - pad), min(h, rows[-1] + 1 + pad)
        x0, x1 = max(0, cols[0] - pad), min(w, cols[-1] + 1 + pad)
        sub = lin[y0:y1, x0:x1]
        adj = local_adjust(sub, m["adj"], scale, cam, parallel)
        k = wt[y0:y1, x0:x1, None]
        lin[y0:y1, x0:x1] = sub + k * (adj - sub)
    return lin


def develop_finished(rgbe, edit, wb, cam_to_rgb, dsp=None, scale=1.0, oog=None, parallel=True,
                     scale12=None, exact=False, place=None, masks=True):
    """develop() plus the whole-picture steps: fringe removal, colour noise
    reduction, the tone and presence sliders, then the masks. `scale` = this
    picture's size relative to the full-resolution frame. `oog`: optional list that
    receives the out-of-gamut mask. `parallel` False keeps everything on the calling
    thread. `place`: where the picture lies in the sensor frame, for the masks (see
    mask_weights); None for the frame as the camera recorded it. masks=False stops
    before the masks."""
    mask = np.zeros(rgbe.shape[:2], dtype=bool) if oog is not None else None
    lin = develop(rgbe, edit, wb, cam_to_rgb, dsp=dsp, oog=mask, parallel=parallel, scale12=scale12,
                  exact=exact)
    if oog is not None:
        oog[:] = [mask]
    if getattr(edit, "defringe", 0):
        lin = remove_fringes(lin, edit.defringe, scale, parallel=parallel)
    if getattr(edit, "chroma_nr", 0):
        lin = reduce_chroma_noise(lin, edit.chroma_nr, scale, parallel=parallel)
    if basic_active(edit):
        lin = apply_basic(lin, edit, scale, dsp[0] if dsp is not None else None, parallel=parallel,
                          processor=dsp is not None)
    if masks and any(mask_active(m) for m in getattr(edit, "masks", ())):
        if not lin.flags.writeable:
            lin = lin.copy()
        lin = apply_masks(lin, edit.masks, scale, dsp[0] if dsp is not None else None, place, parallel)
    return lin


def encode_quantise(lin, space, bits, strip=256):
    """Linear RGB -> transfer curve -> uint8 / uint16."""
    top = 255.0 if bits == 8 else 65535.0
    dtype = np.uint8 if bits == 8 else np.uint16

    def part(a, b, out):
        out[a:b] = (encode_trc(lin[a:b], space) * top + 0.5).astype(dtype)

    return _in_strips(part, lin.shape, dtype, strip)


# ==========================================
# --- GEOMETRY: ORIENTATION, STRAIGHTEN, CROP ---
# ==========================================

def apply_orientation(arr, rot_k, flip):
    """Mirror left-right if `flip`, then turn clockwise `rot_k` quarter turns (views, no copy)."""
    if flip:
        arr = arr[:, ::-1]
    k = int(rot_k or 0) % 4
    return np.rot90(arr, -k) if k else arr


def oriented_size(w, h, rot_k):
    return (h, w) if int(rot_k or 0) % 2 else (w, h)


# How the stored orientation / crop change when the user presses a button.  All
# of these act on what is currently on screen.
def op_rotate(edit, clockwise=True):
    x0, y0, x1, y1 = edit.crop
    k = int(edit.rot_k or 0)
    if clockwise:
        edit.rot_k, edit.crop = (k + 1) % 4, (1.0 - y1, x0, 1.0 - y0, x1)
    else:
        edit.rot_k, edit.crop = (k - 1) % 4, (y0, 1.0 - x1, y1, 1.0 - x0)


def op_flip(edit, horizontal=True):
    x0, y0, x1, y1 = edit.crop
    k = int(edit.rot_k or 0)
    if horizontal:
        edit.rot_k, edit.crop = (-k) % 4, (1.0 - x1, y0, 1.0 - x0, y1)
    else:
        edit.rot_k, edit.crop = (2 - k) % 4, (x0, 1.0 - y1, x1, 1.0 - y0)
    edit.flip = not edit.flip
    edit.straighten = -edit.straighten


def _rot_matrix_rc(angle_deg):
    """Output (row, col) offset from the centre -> source offset, for content
    turned clockwise by angle_deg."""
    a = math.radians(angle_deg)
    c, s = math.cos(a), math.sin(a)
    return np.array([[c, -s], [s, c]])


def _corners_inside(crop, angle_deg, w, h, scale=1.0):
    x0, y0, x1, y1 = crop
    cx, cy = 0.5 * (x0 + x1) * w, 0.5 * (y0 + y1) * h
    hw, hh = 0.5 * (x1 - x0) * w * scale, 0.5 * (y1 - y0) * h * scale
    m = _rot_matrix_rc(angle_deg)
    eps = 1e-6
    for sx, sy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        d = m @ np.array([cy + sy * hh - h / 2.0, cx + sx * hw - w / 2.0])
        r, c = d[0] + h / 2.0, d[1] + w / 2.0
        if r < -eps or r > h + eps or c < -eps or c > w + eps:
            return False
    return True


def normalise_crop(crop):
    x0, y0, x1, y1 = (min(max(float(v), 0.0), 1.0) for v in crop)
    x0, x1 = min(x0, x1), max(x0, x1)
    y0, y1 = min(y0, y1), max(y0, y1)
    if x1 - x0 < 0.02:
        x0, x1 = max(0.0, x0 - 0.01), min(1.0, x0 + 0.01)
    if y1 - y0 < 0.02:
        y0, y1 = max(0.0, y0 - 0.01), min(1.0, y0 + 0.01)
    return (x0, y0, x1, y1)


def effective_crop(crop, angle_deg, w, h):
    """The crop actually used: the requested one, shrunk about its centre just
    enough that a straightened image never shows empty corners."""
    crop = normalise_crop(crop)
    if abs(angle_deg) < 1e-3 or _corners_inside(crop, angle_deg, w, h):
        return crop
    lo, hi = 0.0, 1.0
    for _ in range(30):
        mid = 0.5 * (lo + hi)
        if _corners_inside(crop, angle_deg, w, h, mid):
            lo = mid
        else:
            hi = mid
    if lo < 0.05 and crop != (0.0, 0.0, 1.0, 1.0):
        return effective_crop((0.0, 0.0, 1.0, 1.0), angle_deg, w, h)
    x0, y0, x1, y1 = crop
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    hw, hh = 0.5 * (x1 - x0) * lo, 0.5 * (y1 - y0) * lo
    return (cx - hw, cy - hh, cx + hw, cy + hh)


def crop_to_pixels(crop, w, h):
    x0, y0, x1, y1 = normalise_crop(crop)
    px0, py0 = int(round(x0 * w)), int(round(y0 * h))
    px1, py1 = int(round(x1 * w)), int(round(y1 * h))
    px0, py0 = min(px0, w - 2), min(py0, h - 2)
    return px0, py0, max(px1, px0 + 2), max(py1, py0 + 2)


def fit_aspect(crop, ratio, w, h):
    """Largest rectangle of the given width:height ratio (in pixels) that fits
    inside `crop`, sharing its centre."""
    x0, y0, x1, y1 = normalise_crop(crop)
    bw, bh = (x1 - x0) * w, (y1 - y0) * h
    if bw / bh > ratio:
        bw = bh * ratio
    else:
        bh = bw / ratio
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    return (cx - 0.5 * bw / w, cy - 0.5 * bh / h, cx + 0.5 * bw / w, cy + 0.5 * bh / h)


def constrain_aspect(rect, handle, k):
    """Force a crop rectangle being dragged by `handle` ('l','r','t','b' or a
    corner such as 'tl') to the shape  height = k * width  (both as fractions of
    the frame), keeping the opposite edge / corner fixed and staying inside 0..1."""
    x0, y0, x1, y1 = rect
    if handle in ("l", "r"):
        cy = 0.5 * (y0 + y1)
        nw = x1 - x0
        nh = min(nw * k, 2.0 * min(cy, 1.0 - cy))
        nw = nh / k
        x0, x1 = (x1 - nw, x1) if handle == "l" else (x0, x0 + nw)
        return (x0, cy - nh / 2.0, x1, cy + nh / 2.0)
    if handle in ("t", "b"):
        cx = 0.5 * (x0 + x1)
        nh = y1 - y0
        nw = min(nh / k, 2.0 * min(cx, 1.0 - cx))
        nh = nw * k
        y0, y1 = (y1 - nh, y1) if handle == "t" else (y0, y0 + nh)
        return (cx - nw / 2.0, y0, cx + nw / 2.0, y1)
    room_w = x1 if "l" in handle else 1.0 - x0
    room_h = y1 if "t" in handle else 1.0 - y0
    nw = min(max(x1 - x0, (y1 - y0) / k), room_w, room_h / k)
    nh = nw * k
    x0, x1 = (x1 - nw, x1) if "l" in handle else (x0, x0 + nw)
    y0, y1 = (y1 - nh, y1) if "t" in handle else (y0, y0 + nh)
    return (x0, y0, x1, y1)


def frame_point_to_source(fx, fy, angle_deg, w, h):
    """A point given as fractions of the straightened frame -> (column, row) in
    the un-straightened image of size w x h (used by the white-balance picker)."""
    centre = np.array([(h - 1) / 2.0, (w - 1) / 2.0])
    r, c = _rot_matrix_rc(angle_deg) @ (np.array([fy * h - 0.5, fx * w - 0.5]) - centre) + centre
    return float(c), float(r)


def rotate_crop(img, angle_deg, rect, order=1, edge="nearest"):
    """Turn the content of `img` (h, w, c) clockwise by angle_deg about the frame
    centre and return only the pixel rectangle rect = (x0, y0, x1, y1).
    edge="nearest" repeats the border for the half-pixel overshoot a valid crop
    can have; edge="constant" leaves everything outside the frame black."""
    x0, y0, x1, y1 = rect
    if abs(angle_deg) < 1e-3:
        return img[y0:y1, x0:x1]
    if img.ndim == 2:                                  # a single plane (e.g. a mask)
        return rotate_crop(img[..., None], angle_deg, rect, order, edge)[..., 0]
    h, w = img.shape[:2]
    m = _rot_matrix_rc(angle_deg)
    centre = np.array([(h - 1) / 2.0, (w - 1) / 2.0])
    offset = m @ (np.array([y0, x0], dtype=np.float64) - centre) + centre
    out = np.empty((y1 - y0, x1 - x0, img.shape[2]), dtype=img.dtype)
    for c in range(img.shape[2]):
        affine_transform(img[..., c], m, offset=offset, output_shape=out.shape[:2],
                         output=out[..., c], order=order, mode=edge, cval=0)
    return out


_RESAMPLE_FILTERS = {"lanczos": Image.Resampling.LANCZOS, "bicubic": Image.Resampling.BICUBIC,
                     "area": Image.Resampling.BOX, "bilinear": Image.Resampling.BILINEAR}


def resize_linear(lin, new_w, new_h, method="lanczos"):
    """Anti-aliased resize of float RGB, done in linear light. method: lanczos
    (sharpest), bicubic, area (plain averaging: softest, never rings)."""
    flt = _RESAMPLE_FILTERS.get(method, Image.Resampling.LANCZOS)
    out = np.empty((new_h, new_w, lin.shape[2]), dtype=np.float32)
    for c in range(lin.shape[2]):
        ch = Image.fromarray(np.ascontiguousarray(lin[..., c], dtype=np.float32))     # 32-bit float image
        out[..., c] = np.asarray(ch.resize((new_w, new_h), flt))
    np.clip(out, 0.0, 1.0, out=out)
    return out


# ==========================================
# --- METADATA: READ EXIF FROM THE .SRF ---
# ==========================================
# An .SRF is a TIFF container, so the standard IFD0 / EXIF / GPS directories
# can be read directly.  Values are kept with their TIFF type so they can be
# written back losslessly.

_TIFF_FMT = {1: ("B", 1), 2: ("c", 1), 3: ("H", 2), 4: ("I", 4), 5: ("I", 8), 6: ("b", 1),
             7: ("B", 1), 8: ("h", 2), 9: ("i", 4), 10: ("i", 8), 11: ("f", 4), 12: ("d", 8),
             13: ("I", 4)}
_TAG_EXIF_IFD, _TAG_GPS_IFD = 34665, 34853
_MAX_TAG_BYTES = 65536


def _decode_value(typ, count, data, bo):
    if typ in (1, 2, 6, 7):
        return bytes(data[:count])
    fmt, _ = _TIFF_FMT[typ]
    if typ in (5, 10):
        flat = struct.unpack(bo + fmt * (2 * count), data[:8 * count])
        return tuple((flat[i], flat[i + 1]) for i in range(0, len(flat), 2))
    return struct.unpack(bo + fmt * count, data[:struct.calcsize(fmt) * count])


def _read_ifd(f, bo, offset, file_size, max_bytes=_MAX_TAG_BYTES):
    """-> {tag: (type, value)} for one TIFF directory. Oversized or broken entries are skipped."""
    out = {}
    if offset <= 0 or offset + 2 > file_size:
        return out
    f.seek(offset)
    (n,) = struct.unpack(bo + "H", f.read(2))
    raw = f.read(12 * n)
    for i in range(len(raw) // 12):
        tag, typ, count = struct.unpack(bo + "HHI", raw[12 * i:12 * i + 8])
        if typ not in _TIFF_FMT or count == 0:
            continue
        size = _TIFF_FMT[typ][1] * count
        if size > max_bytes:
            continue
        if size <= 4:
            data = raw[12 * i + 8:12 * i + 12]
        else:
            (pos,) = struct.unpack(bo + "I", raw[12 * i + 8:12 * i + 12])
            if pos + size > file_size:
                continue
            f.seek(pos)
            data = f.read(size)
        try:
            out[tag] = (typ, _decode_value(typ, count, data, bo))
        except struct.error:
            continue
    return out


def read_metadata(path):
    """-> {"ifd0": {...}, "exif": {...}, "gps": {...}}; empty dicts if nothing readable."""
    meta = {"ifd0": {}, "exif": {}, "gps": {}}
    try:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(8)
            bo = {b"II": "<", b"MM": ">"}.get(head[:2])
            if bo is None or struct.unpack(bo + "H", head[2:4])[0] != 42:
                return meta
            meta["ifd0"] = _read_ifd(f, bo, struct.unpack(bo + "I", head[4:8])[0], size)
            for key, tag in (("exif", _TAG_EXIF_IFD), ("gps", _TAG_GPS_IFD)):
                ptr = meta["ifd0"].get(tag)
                if ptr and ptr[0] in (4, 13) and ptr[1]:
                    meta[key] = _read_ifd(f, bo, int(ptr[1][0]), size)
    except (OSError, struct.error, IndexError):
        pass
    return meta


def _ascii(entry):
    if not entry or entry[0] != 2:
        return ""
    return entry[1].split(b"\0")[0].decode("latin-1", "replace").strip()


def _ratio(entry):
    try:
        if entry[0] in (5, 10):
            n, d = entry[1][0]
            return n / d if d else None
        return float(entry[1][0])
    except (TypeError, IndexError, ValueError):
        return None


def describe_metadata(meta):
    """Human-readable (label, value) pairs for the Info panel."""
    ifd0, exif = meta.get("ifd0", {}), meta.get("exif", {})
    rows = []
    camera = " ".join(x for x in (_ascii(ifd0.get(271)), _ascii(ifd0.get(272))) if x)
    if camera:
        rows.append(("Camera", camera))
    date = _ascii(exif.get(36867)) or _ascii(ifd0.get(306))
    if date:
        rows.append(("Taken", date))
    t = _ratio(exif.get(33434)) if exif.get(33434) else None
    if t:
        rows.append(("Shutter", f"1/{round(1.0 / t)} s" if t < 0.5 else f"{t:.1f} s"))
    fnum = _ratio(exif.get(33437)) if exif.get(33437) else None
    if fnum:
        rows.append(("Aperture", f"f/{fnum:.1f}"))
    iso = exif.get(34855)
    if iso and iso[0] in (3, 4) and iso[1]:
        rows.append(("ISO", str(iso[1][0])))
    fl = _ratio(exif.get(37386)) if exif.get(37386) else None
    if fl:
        rows.append(("Focal length", f"{fl:.1f} mm"))
    return rows


# ==========================================
# --- METADATA: WRITE EXIF INTO EXPORTS ---
# ==========================================

# IFD0 tags worth carrying over.  Everything structural (sizes, strips,
# compression ...) describes the raw container, not the exported picture.
_IFD0_KEEP = (270, 271, 272, 282, 283, 296, 306, 315, 33432)
# EXIF tags that would be wrong in the export: MakerNote (its internal offsets
# point into the .SRF), the interoperability pointer, compressed-bits-per-pixel.
_EXIF_DROP = (37500, 40965, 37122)


def output_metadata(meta, width, height, space, copy=True, gps=True, dpi=0):
    """Metadata for an exported file: the camera's EXIF/GPS plus corrected
    dimensions, orientation, colour-space flag and software name.
    gps=False leaves the location out; dpi > 0 sets the print resolution."""
    out = {"ifd0": {}, "exif": {}, "gps": {}}
    if copy and meta:
        out["ifd0"] = {t: v for t, v in meta.get("ifd0", {}).items() if t in _IFD0_KEEP}
        out["exif"] = {t: v for t, v in meta.get("exif", {}).items() if t not in _EXIF_DROP}
        if gps:
            out["gps"] = dict(meta.get("gps", {}))
    out["ifd0"][274] = (3, (1,))                                   # pixels are already upright
    out["ifd0"][305] = (2, SOFTWARE_TAG.encode("ascii") + b"\0")
    if dpi:
        out["ifd0"][282] = out["ifd0"][283] = (5, ((int(dpi), 1),))
        out["ifd0"][296] = (3, (2,))
    out["ifd0"].setdefault(282, (5, ((300, 1),)))
    out["ifd0"].setdefault(283, (5, ((300, 1),)))
    out["ifd0"].setdefault(296, (3, (2,)))
    out["exif"].setdefault(36864, (7, b"0230"))                    # ExifVersion
    out["exif"][40961] = (3, (1 if space == "srgb" else 65535,))   # ColorSpace
    out["exif"][40962] = (4, (int(width),))                        # PixelXDimension
    out["exif"][40963] = (4, (int(height),))                       # PixelYDimension
    return out


def _encode_value(typ, value, bo):
    if typ in (1, 2, 6, 7):
        data = bytes(value)
        return len(data), data
    fmt, _ = _TIFF_FMT[typ]
    if typ in (5, 10):
        flat = [int(x) for pair in value for x in pair]
        return len(value), struct.pack(bo + fmt * len(flat), *flat)
    cast = float if typ in (11, 12) else int
    return len(value), struct.pack(bo + fmt * len(value), *[cast(x) for x in value])


def serialise_ifd(entries, base, bo="<"):
    """entries {tag: (type, value)} -> bytes of one TIFF directory that will sit
    at absolute file offset `base` (out-of-line values follow it directly)."""
    tags = sorted(entries)
    data_start = base + 2 + 12 * len(tags) + 4
    head, tail = struct.pack(bo + "H", len(tags)), b""
    for tag in tags:
        typ, value = entries[tag]
        count, data = _encode_value(typ, value, bo)
        if len(data) <= 4:
            field = data + b"\0" * (4 - len(data))
        else:
            tail += b"\0" * (len(tail) % 2)
            field = struct.pack(bo + "I", data_start + len(tail))
            tail += data
        head += struct.pack(bo + "HHI", tag, typ, count) + field
    return head + struct.pack(bo + "I", 0) + tail


def build_exif_blob(out_meta):
    """A stand-alone little-endian EXIF block (TIFF header + IFD0 + EXIF + GPS),
    as embedded in JPEG APP1, PNG eXIf, WebP and AVIF."""
    ifd0 = dict(out_meta["ifd0"])
    subs = [(tag, out_meta[key]) for key, tag in (("exif", _TAG_EXIF_IFD), ("gps", _TAG_GPS_IFD))
            if out_meta.get(key)]
    for tag, _ in subs:
        ifd0[tag] = (4, (0,))
    pos = 8 + len(serialise_ifd(ifd0, 8))
    pos += pos % 2
    chunks = []
    for tag, entries in subs:
        ifd0[tag] = (4, (pos,))
        block = serialise_ifd(entries, pos)
        block += b"\0" * (len(block) % 2)
        chunks.append(block)
        pos += len(block)
    first = serialise_ifd(ifd0, 8)
    first += b"\0" * (len(first) % 2)
    return b"II*\0" + struct.pack("<I", 8) + first + b"".join(chunks)


def _tiff_add_sub_ifds(f, out_meta):
    """tifffile cannot write an EXIF or GPS directory, so they are appended here:
    the sub-directories go at the end of the file, and a copy of the first
    directory that points at them replaces the original."""
    subs = [(tag, out_meta[key]) for key, tag in (("exif", _TAG_EXIF_IFD), ("gps", _TAG_GPS_IFD))
            if out_meta.get(key)]
    if not subs:
        return
    f.seek(0)
    head = f.read(8)
    if head[:4] != b"II*\0":
        return                                           # BigTIFF / big-endian: leave untouched
    (ifd_pos,) = struct.unpack("<I", head[4:8])
    f.seek(ifd_pos)
    (n,) = struct.unpack("<H", f.read(2))
    raw = f.read(12 * n)
    next_ifd = f.read(4)
    entries = {struct.unpack("<H", raw[12 * i:12 * i + 2])[0]: raw[12 * i:12 * i + 12]
               for i in range(n)}
    f.seek(0, os.SEEK_END)
    pos = f.tell()
    if pos % 2:
        f.write(b"\0")
        pos += 1
    for tag, sub in subs:
        block = serialise_ifd(sub, pos)
        block += b"\0" * (len(block) % 2)
        f.write(block)
        entries[tag] = struct.pack("<HHII", tag, 4, 1, pos)
        pos += len(block)
    f.write(struct.pack("<H", len(entries)) + b"".join(entries[t] for t in sorted(entries)) + next_ifd)
    f.seek(4)
    f.write(struct.pack("<I", pos))


# ==========================================
# --- EXPORT FORMATS ---
# ==========================================
# JPEG, PNG, TIFF, WebP and BMP always work (Pillow + tifffile). The other
# formats appear in the export dialog only when the library that writes them
# is installed:
#     pip install imagecodecs    JPEG XL, 16-bit JPEG 2000, 10/12-bit AVIF, LZW and ZSTD TIFF
#     pip install pillow-heif    HEIF / HEIC
#     pip install OpenEXR        OpenEXR
# AVIF also works through Pillow's own AVIF support (Pillow 11.3 or newer).

_OPTIONAL_MODULES = {}


def _optional(name):
    """An optional module, imported once; None when it is not installed."""
    if name not in _OPTIONAL_MODULES:
        try:
            mod = __import__(name)
            if name == "pillow_heif":
                mod.register_heif_opener()
            if name == "OpenEXR" and not hasattr(mod, "File"):
                mod = None                      # the old (pre-3.0) bindings have a different API
            _OPTIONAL_MODULES[name] = mod
        except Exception:
            _OPTIONAL_MODULES[name] = None
    return _OPTIONAL_MODULES[name]


def _ic_has(codec):
    ic = _optional("imagecodecs")
    try:
        return bool(ic is not None and getattr(ic, codec).available)
    except Exception:
        return False


def _pil_has(feature):
    try:
        return bool(pil_features.check(feature))
    except Exception:
        return False


def lzw_available():
    return _ic_has("LZW")


def zstd_available():
    return _ic_has("ZSTD")


def avif_available():
    return _pil_has("avif") or _ic_has("AVIF")


# key -> (label, file extension, bit depths it can hold (first = default))
EXPORT_FORMATS = {
    "tiff": ("TIFF", ".tiff", (16, 8, 32)),
    "dng": ("DNG  (raw, for Lightroom)", ".dng", (16,)),
    "png": ("PNG", ".png", (16, 8)),
    "jpeg": ("JPEG", ".jpg", (8,)),
    "jxl": ("JPEG XL", ".jxl", (16, 8)),
    "avif": ("AVIF", ".avif", (8, 10, 12)),
    "heif": ("HEIF / HEIC", ".heic", (8, 10)),
    "webp": ("WebP", ".webp", (8,)),
    "jp2": ("JPEG 2000", ".jp2", (16, 8)),
    "exr": ("OpenEXR  (linear, floating point)", ".exr", (16, 32)),
    "bmp": ("BMP", ".bmp", (8,)),
}

# What each format needs installed (shown in the dialog when it is missing).
FORMAT_NEEDS = {"jxl": "imagecodecs", "heif": "pillow-heif", "exr": "OpenEXR"}

# Settings that change the pixels (quality) for the lossy formats.
QUALITY_FIELD = {"jpeg": "jpeg_quality", "webp": "webp_quality", "avif": "avif_quality",
                 "jxl": "jxl_quality", "heif": "heif_quality", "jp2": "jp2_quality"}
QUALITY_RANGE = {"jp2": (20, 70)}               # JPEG 2000 quality is a target PSNR in dB

BIT_LABELS = {8: "8-bit", 10: "10-bit", 12: "12-bit", 16: "16-bit", 32: "32-bit float"}


def format_available(fmt):
    if fmt == "avif":
        return avif_available()
    if fmt == "jxl":
        return _ic_has("JPEGXL")
    if fmt == "heif":
        return _optional("pillow_heif") is not None
    if fmt == "jp2":
        return _pil_has("jpg_2000") or _ic_has("JPEG2K")
    if fmt == "exr":
        return _optional("OpenEXR") is not None
    return fmt in EXPORT_FORMATS


def available_formats():
    return [k for k in EXPORT_FORMATS if format_available(k)]


def format_bits(fmt):
    """Bit depths this installation can write in `fmt` (first = default)."""
    bits = EXPORT_FORMATS[fmt][2]
    if fmt == "avif" and not _ic_has("AVIF"):
        bits = (8,)                          # Pillow's AVIF writer is 8-bit only
    if fmt == "jp2" and not _ic_has("JPEG2K"):
        bits = (8,)
    return bits


# Formats that cannot embed an ICC profile describe their colours with a short
# code instead (CICP), which exists for these spaces only. None = any space.
_CICP_SPACES = ("srgb", "p3", "rec2020", "linsrgb")


def format_spaces(fmt, bits=8):
    """Output colour spaces `fmt` can label correctly, or None for all of them."""
    if fmt in ("jp2", "bmp"):
        return ("srgb",)                     # no colour profile in these files: readers assume sRGB
    if fmt == "jxl" or (fmt == "avif" and (bits > 8 or not _pil_has("avif"))):
        return _CICP_SPACES
    return None


def format_lossy(opts):
    """True when the chosen format and settings throw image detail away."""
    fmt = opts.fmt
    if fmt == "webp":
        return not opts.webp_lossless
    if fmt == "jxl":
        return not opts.jxl_lossless
    if fmt == "jp2":
        return not opts.jp2_lossless
    if fmt == "exr":
        return opts.exr_compression == "dwaa"
    return fmt in ("jpeg", "avif", "heif")


SIZE_MODES = [("long", "Long edge"), ("short", "Short edge"), ("width", "Width"),
              ("height", "Height"), ("percent", "Percent")]
RESAMPLE_MODES = [("lanczos", "Lanczos  (sharpest)"), ("bicubic", "Bicubic  (smooth)"),
                  ("area", "Area average  (softest, no ringing)")]
SHARPEN_MODES = [("none", "None"), ("screen", "Screen"), ("matte", "Matte paper"),
                 ("glossy", "Glossy paper")]
SHARPEN_AMOUNTS = [("low", "Low"), ("standard", "Standard"), ("high", "High")]
EXR_COMPRESSIONS = [("zip", "ZIP  (lossless)"), ("piz", "PIZ  (lossless, good for grain)"),
                    ("dwaa", "DWAA  (lossy, small)")]


@dataclass
class ExportOptions:
    fmt: str = "tiff"
    bits: int = 16
    space: str = "srgb"
    embed_icc: bool = True
    copy_metadata: bool = True
    strip_gps: bool = False             # leave the location out even when copying metadata
    dpi: int = 0                        # 0 = keep the raw file's value (300 when it has none)
    resolution: str = "full"            # "full" = the image's demosaic, "half" = 2x2 superpixel binning
    size_mode: str = "long"             # what `long_edge` measures: long | short | width | height | percent
    long_edge: int = 0                  # 0 = keep size, otherwise shrink to this (pixels, or percent)
    resample: str = "lanczos"           # lanczos | bicubic | area
    sharpen: str = "none"               # output sharpening: none | screen | matte | glossy
    sharpen_amount: str = "standard"    # low | standard | high
    tiff_compression: str = "none"      # none | deflate | lzw | zstd
    jpeg_quality: int = 92
    jpeg_subsampling: str = "4:4:4"     # 4:4:4 | 4:2:2 | 4:2:0
    jpeg_progressive: bool = False
    png_level: int = 6                  # zlib level 1..9
    webp_quality: int = 90
    webp_lossless: bool = False
    webp_effort: int = 4                # 0..6
    avif_quality: int = 80
    avif_speed: int = 6                 # 0 (slowest, smallest) .. 10
    avif_subsampling: str = "4:4:4"     # 4:4:4 | 4:2:0
    jxl_quality: int = 90
    jxl_effort: int = 7                 # 1..9
    jxl_lossless: bool = False
    heif_quality: int = 85
    heif_subsampling: str = "4:2:0"     # 4:4:4 | 4:2:0
    jp2_quality: int = 45               # target PSNR in dB
    jp2_lossless: bool = False
    exr_compression: str = "zip"        # zip | piz | dwaa
    target_kb: int = 0                  # lossy formats: highest quality that fits in this many KB (0 = off)
    dng_kind: str = "linear"            # "linear" = demosaiced here (4 planes) | "mosaic" = untouched sensor data
    dng_own_profile: bool = True        # name the camera so that Lightroom must use the embedded matrices
    dng_linear_curve: bool = False      # embed a straight tone curve (render like this app, no added contrast)
    dng_look: str = "none"              # embed a Sony look profile: none | real | standard
    name_template: str = "{name}"       # the file name, see NAME_TOKENS (v21.0.10)
    suffix: str = ""                    # older versions' name suffix: folded into name_template when loaded
    out_dir: str = ""                   # "" = next to the source file
    overwrite: bool = False

    def effective_bits(self):
        allowed = format_bits(self.fmt)
        return self.bits if self.bits in allowed else allowed[0]

    def effective_space(self):
        allowed = format_spaces(self.fmt, self.effective_bits())
        return self.space if not allowed or self.space in allowed else allowed[0]

    def copy(self):
        return replace(self)


# Sony looks a DNG can carry as its embedded camera profile (see export_dng).
DNG_LOOKS = [("none", "None  (the raw converter's own profiles)"),
             ("real", "Sony 'Real'  (Image Data Converter's colour and tone)"),
             ("standard", "Sony 'Standard'  (Image Data Converter's)")]


# The looks are two DNG camera profiles (.dcp) fitted to IDC SR's "Real" and
# "Standard" colour and tone (made by f828_dcp.py; see its README). They are
# looked for next to this program, in a "profiles" folder beside it, and in
# Adobe's own camera-profile folder.
DCP_FILES = {"real": "Sony DSC-F828 IDC Real.dcp", "standard": "Sony DSC-F828 IDC Standard.dcp"}
# The exposure the profiles are fitted at (f828_dcp.exposure_offset): G output of
# IDC's matrix for the neutral of the profiles' reference white (5000 K, tint 15
# in their model), and the 12-bit scale at black 494.
DCP_REF_G = 0.994350287629
DCP_REF_K = (16368.0 - 494.0) * 0.25
_DCP_FOUND = {}
_DCP_TAGS = {}


def _dcp_folders():
    out = []
    bases = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.abspath(sys.argv[0] or "."))]
    if getattr(sys, "frozen", False):                  # a PyInstaller build: beside the .exe, and bundled in it
        bases.append(os.path.dirname(os.path.abspath(sys.executable)))
        if getattr(sys, "_MEIPASS", None):
            bases.append(sys._MEIPASS)
    for base in bases:
        for d in (base, os.path.join(base, "profiles"), os.path.join(base, "lightroom-profile")):
            if d not in out:
                out.append(d)
    if os.environ.get("APPDATA"):
        out.append(os.path.join(os.environ["APPDATA"], "Adobe", "CameraRaw", "CameraProfiles"))
    out.append(os.path.expanduser("~/Library/Application Support/Adobe/CameraRaw/CameraProfiles"))
    return out


def dcp_path(look):
    """Where the camera profile of a Sony look is, or None (looked up once)."""
    if look not in _DCP_FOUND:
        name = DCP_FILES.get(look)
        _DCP_FOUND[look] = next((p for p in (os.path.join(d, name) for d in _dcp_folders())
                                 if os.path.isfile(p)), None) if name else None
    return _DCP_FOUND[look]


def dng_looks_available():
    return all(dcp_path(k) is not None for k in DCP_FILES)


def read_dcp_tags(path):
    """A .dcp camera profile's tags as {tag: (type, value)}, the form serialise_ifd() writes."""
    key = (path, os.path.getmtime(path))
    if key not in _DCP_TAGS:
        size = os.path.getsize(path)
        with open(path, "rb") as f:
            head = f.read(8)
            if head[:4] != b"IIRC":
                raise ValueError(f"{os.path.basename(path)} is not a DNG camera profile")
            tags = _read_ifd(f, "<", struct.unpack("<I", head[4:8])[0], size, max_bytes=size)
        _DCP_TAGS.clear()
        _DCP_TAGS[key] = tags
    return _DCP_TAGS[key]


def dng_look_exposure(sensor, black, white, neutral):
    """The shot's exposure relative to the Sony looks' profiles, in EV: IDC's digital gain
    and the G output of its matrix for this white. 0 for a file without camera registers."""
    cam = sensor.get("camera")
    if cam is None:
        return 0.0
    n = np.asarray(neutral, dtype=np.float64)
    n = n / n.max()
    g = float((cam["matrix"].astype(np.float64) @ (n * cam["pregain"].astype(np.float64)))[1])
    k = (float(white) - float(np.mean(black))) * DSP_INPUT_SCALE
    return math.log2(float(cam["gain"]) * g * k / (DCP_REF_G * DCP_REF_K))


def dng_look_tags(look, sensor, black, white, neutral, ev_in_data=0.0):
    """Tags that embed a Sony look in a DNG: everything in its camera profile
    except the camera name, the white balance as AsShotNeutral, and the shot's
    exposure relative to the profile (dng_look_exposure) as BaselineExposure, in the
    0.01 EV steps the DNG SDK keeps, less `ev_in_data`, the part the caller has already
    applied to the pixel values. Applied last, they replace the converter's own matrices."""
    tags = dict(read_dcp_tags(dcp_path(look)))
    tags.pop(50708, None)                                    # UniqueCameraModel: the DNG names its camera
    n = np.asarray(neutral, dtype=np.float64)
    n = n / n.max()
    tags[50728] = _rationals(n, 1000000)                     # AsShotNeutral
    if sensor.get("camera") is not None:
        ev = dng_look_exposure(sensor, black, white, neutral) - float(ev_in_data)
        tags[50730] = _rationals([round(ev, 2)], 100, signed=True)      # BaselineExposure
    return tags


EXPORT_PRESETS = [
    ("Archive / further editing: 16-bit TIFF, ProPhoto, ZIP",
     dict(fmt="tiff", bits=16, space="prophoto", tiff_compression="deflate", long_edge=0,
          sharpen="none", resolution="full")),
    ("Print: 16-bit TIFF, Adobe RGB, 300 dpi, matte sharpening",
     dict(fmt="tiff", bits=16, space="adobergb", tiff_compression="deflate", long_edge=0, dpi=300,
          sharpen="matte", sharpen_amount="standard", resolution="full")),
    ("Web: JPEG, sRGB, 2048 px, screen sharpening",
     dict(fmt="jpeg", bits=8, space="srgb", jpeg_quality=88, jpeg_subsampling="4:4:4",
          size_mode="long", long_edge=2048, resample="lanczos", sharpen="screen",
          sharpen_amount="standard", strip_gps=True, resolution="full")),
    ("Share small: JPEG, sRGB, 1600 px, under 500 KB",
     dict(fmt="jpeg", bits=8, space="srgb", jpeg_subsampling="4:2:0", size_mode="long",
          long_edge=1600, sharpen="screen", target_kb=500, strip_gps=True, resolution="full")),
    ("Modern web: AVIF, sRGB, 2560 px",
     dict(fmt="avif", bits=8, space="srgb", avif_quality=70, size_mode="long", long_edge=2560,
          sharpen="screen", resolution="full")),
    ("Lightroom: linear DNG with the Sony look",
     dict(fmt="dng", dng_kind="linear", dng_own_profile=True, dng_look="real")),
]


def export_summary(opts):
    """One line describing the export settings (for the export preview panel)."""
    fmt = opts.fmt
    name = EXPORT_FORMATS[fmt][0].split("  (")[0]
    if fmt == "dng":
        return f"DNG, {'linear' if opts.dng_kind == 'linear' else 'mosaic'}, stays raw"
    parts = [f"{name} {BIT_LABELS[opts.effective_bits()]}", COLOR_SPACES[opts.effective_space()]["label"]]
    field = QUALITY_FIELD.get(fmt)
    if fmt == "exr":
        parts.append(dict(EXR_COMPRESSIONS)[opts.exr_compression].split("  (")[0])
    elif field and format_lossy(opts):
        parts.append(f"quality {getattr(opts, field)}{' dB' if fmt == 'jp2' else ''}")
        if opts.target_kb:
            parts.append(f"at most {opts.target_kb} KB")
    else:
        parts.append("lossless")
    if opts.resolution == "half":
        parts.append("half size (binned)")
    if opts.long_edge:
        if opts.size_mode == "percent":
            parts.append(f"{opts.long_edge}% size")
        else:
            parts.append(f"{dict(SIZE_MODES)[opts.size_mode].lower()} {opts.long_edge} px")
    if opts.sharpen != "none":
        parts.append(f"{dict(SHARPEN_MODES)[opts.sharpen].lower()} sharpening")
    return ", ".join(parts)


def _png_chunk(kind, data):
    return (struct.pack(">I", len(data)) + kind + data
            + struct.pack(">I", zlib.crc32(kind + data) & 0xFFFFFFFF))


def encode_png16(arr, level=6, icc=None, exif=None, icc_name="ICC profile", dpi=None):
    """Pillow cannot write 16-bit RGB PNG, so this is a minimal writer for it
    (colour type 2, 'Sub' row filter, optional iCCP, pHYs and eXIf chunks)."""
    h, w, _ = arr.shape
    rows = np.ascontiguousarray(arr.astype(">u2")).view(np.uint8).reshape(h, w * 6)
    filt = np.empty((h, w * 6 + 1), dtype=np.uint8)
    filt[:, 0] = 1
    filt[:, 1:7] = rows[:, :6]
    np.subtract(rows[:, 6:], rows[:, :-6], out=filt[:, 7:])
    out = [b"\x89PNG\r\n\x1a\n", _png_chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 16, 2, 0, 0, 0))]
    if icc:
        out.append(_png_chunk(b"iCCP", icc_name.encode("latin-1")[:79] + b"\0\0" + zlib.compress(icc, 9)))
    if dpi:
        ppm = int(round(dpi / 0.0254))
        out.append(_png_chunk(b"pHYs", struct.pack(">IIB", ppm, ppm, 1)))
    if exif:
        out.append(_png_chunk(b"eXIf", exif))
    comp = zlib.compressobj(int(level))
    step = max(1, (4 << 20) // filt.shape[1])
    for y in range(0, h, step):
        data = comp.compress(filt[y:y + step].tobytes())
        if data:
            out.append(_png_chunk(b"IDAT", data))
    out.append(_png_chunk(b"IDAT", comp.flush()))
    out.append(_png_chunk(b"IEND", b""))
    return b"".join(out)


def _jxl_distance(quality):
    """cjxl's mapping from a 0-100 quality to the Butteraugli distance it encodes at."""
    q = float(quality)
    return 0.1 + (100.0 - q) * 0.09 if q >= 30 else 6.4 + (2.5 ** ((30.0 - q) / 5.0)) / 6.25


def _cicp(space):
    """(primaries, transfer) codes of an output space for formats without ICC profiles."""
    prim = {"srgb": 1, "linsrgb": 1, "p3": 12, "rec2020": 9}[space]
    trc = {"srgb": 13, "p3": 13, "linsrgb": 8, "rec2020": 1}[space]
    return prim, trc


def _resolution(out_meta, opts):
    """(dots per inch, unit) for the file."""
    if opts.dpi:
        return float(opts.dpi), "INCH"
    ifd0 = out_meta["ifd0"] if out_meta else {}
    res = (_ratio(ifd0[282]) if ifd0.get(282) else None) or 300.0
    unit = {2: "INCH", 3: "CENTIMETER"}.get(ifd0[296][1][0] if ifd0.get(296) else 2, "INCH")
    return res, unit


def _encode_tiff(arr, opts, out_meta, icc):
    ifd0 = out_meta["ifd0"] if out_meta else {}
    extratags = [(tag, "s", 0, _ascii(ifd0[tag]), True)
                 for tag in (271, 272, 306, 315, 33432) if _ascii(ifd0.get(tag))]
    extratags.append((274, "H", 1, 1, True))                    # Orientation: upright
    res, unit = _resolution(out_meta, opts)
    kw = dict(photometric="rgb", metadata=None, byteorder="<", bigtiff=False,
              software=SOFTWARE_TAG, resolution=(res, res), resolutionunit=unit,
              extratags=extratags)
    if _ascii(ifd0.get(270)):
        kw["description"] = _ascii(ifd0.get(270))
    comp = opts.tiff_compression
    if comp == "lzw" and not lzw_available() or comp == "zstd" and not zstd_available():
        comp = "deflate"
    if comp != "none":
        kw.update(compression={"deflate": "zlib", "lzw": "lzw", "zstd": "zstd"}[comp], predictor=True)
    if icc:
        kw["iccprofile"] = icc
    buf = io.BytesIO()
    try:
        tiff.imwrite(buf, arr, **kw)
    except TypeError:
        # older tifffile releases have no `iccprofile` argument: write the
        # profile as a plain tag (34675 = InterColorProfile) instead
        kw.pop("iccprofile", None)
        if icc:
            kw["extratags"] = extratags + [(34675, "B", len(icc), icc, True)]
        buf = io.BytesIO()
        tiff.imwrite(buf, arr, **kw)
    if out_meta:
        _tiff_add_sub_ifds(buf, out_meta)
    return buf.getvalue()


def _encode_exr(arr, opts):
    """OpenEXR: linear light, half or full float, labelled with the space's primaries."""
    exr = _optional("OpenEXR")
    cs = COLOR_SPACES[opts.space]
    white = cs["white"]
    wx, wy = white[0] / sum(white), white[1] / sum(white)
    (rx, ry), (gx, gy), (bx, by) = cs["primaries"]
    header = {"compression": {"zip": exr.ZIP_COMPRESSION, "piz": exr.PIZ_COMPRESSION,
                              "dwaa": exr.DWAA_COMPRESSION}[opts.exr_compression],
              "type": exr.scanlineimage,
              "chromaticities": (rx, ry, gx, gy, bx, by, wx, wy)}
    data = np.ascontiguousarray(arr, dtype=np.float16 if opts.effective_bits() == 16 else np.float32)
    fd, tmp = tempfile.mkstemp(suffix=".exr")
    os.close(fd)
    try:
        exr.File(header, {"RGB": data}).write(tmp)
        with open(tmp, "rb") as f:
            return f.read()
    finally:
        try:
            os.remove(tmp)
        except OSError:
            pass


def encode_image(arr, opts, out_meta, quality=None):
    """The complete file `opts` describes, as bytes.
    arr: uint8 / uint16 holding the encoded values of `opts.space` (10 and 12-bit
    AVIF / HEIF take uint16 too), float32 for 32-bit TIFF, linear float32 for
    OpenEXR. `quality` overrides the format's quality setting."""
    fmt, bits = opts.fmt, opts.effective_bits()
    space = opts.effective_space()
    icc = build_icc_profile(space) if opts.embed_icc else None
    exif = build_exif_blob(out_meta) if out_meta else None
    dpi, unit = _resolution(out_meta, opts)
    if unit != "INCH":
        dpi = dpi * 2.54
    q = int(quality if quality is not None else getattr(opts, QUALITY_FIELD.get(fmt, "jpeg_quality")))

    if fmt == "tiff":
        return _encode_tiff(arr, opts, out_meta, icc)
    if fmt == "exr":
        return _encode_exr(arr, opts)
    if fmt == "png" and arr.dtype == np.uint16:
        return encode_png16(arr, opts.png_level, icc, exif, COLOR_SPACES[space]["label"], dpi)

    ic = _optional("imagecodecs")
    if fmt == "jxl":
        prim, trc = _cicp(space)
        return bytes(ic.jpegxl_encode(np.ascontiguousarray(arr), effort=int(opts.jxl_effort),
                                      distance=None if opts.jxl_lossless else _jxl_distance(q),
                                      lossless=bool(opts.jxl_lossless), bitspersample=bits,
                                      primaries=prim if prim != 12 else 11, transfer=trc))
    if fmt == "avif" and (bits > 8 or not _pil_has("avif")):
        prim, trc = _cicp(space)
        data = arr if bits == 8 else (arr.astype(np.uint32) * ((1 << bits) - 1) // 65535).astype(np.uint16)
        return bytes(ic.avif_encode(np.ascontiguousarray(data), level=q, speed=int(opts.avif_speed),
                                    bitspersample=bits, primaries=prim, transfer=trc, matrix=1,
                                    pixelformat="yuv444" if opts.avif_subsampling == "4:4:4" else "yuv420"))
    if fmt == "jp2" and bits == 16:
        return bytes(ic.jpeg2k_encode(np.ascontiguousarray(arr), level=None if opts.jp2_lossless else q,
                                      reversible=bool(opts.jp2_lossless), codecformat="JP2"))
    if fmt == "heif" and bits > 8:
        heif = _optional("pillow_heif")
        hf = heif.from_bytes(mode="RGB;16", size=(arr.shape[1], arr.shape[0]),
                             data=np.ascontiguousarray(arr, dtype="<u2").tobytes())
        buf = io.BytesIO()
        kw = {"quality": q, "chroma": 444 if opts.heif_subsampling == "4:4:4" else 420}
        if icc:
            kw["icc_profile"] = icc
        if exif:
            kw["exif"] = exif
        hf.save(buf, **kw)
        return buf.getvalue()

    img = Image.fromarray(np.ascontiguousarray(arr))
    kw = {}
    if icc and fmt != "bmp":
        kw["icc_profile"] = icc
    buf = io.BytesIO()
    if fmt == "png":
        if exif:
            kw["exif"] = exif
        img.save(buf, format="PNG", compress_level=int(opts.png_level), dpi=(dpi, dpi), **kw)
    elif fmt == "jpeg":
        if exif:
            kw["exif"] = b"Exif\0\0" + exif
        img.save(buf, format="JPEG", quality=q, dpi=(round(dpi), round(dpi)),
                 subsampling={"4:4:4": 0, "4:2:2": 1, "4:2:0": 2}[opts.jpeg_subsampling],
                 progressive=bool(opts.jpeg_progressive), optimize=True, **kw)
    elif fmt == "webp":
        if exif:
            kw["exif"] = exif
        img.save(buf, format="WEBP", quality=q, lossless=bool(opts.webp_lossless),
                 method=int(opts.webp_effort), exact=bool(opts.webp_lossless), **kw)
    elif fmt == "avif":
        if exif:
            kw["exif"] = exif
        img.save(buf, format="AVIF", quality=q, speed=int(opts.avif_speed),
                 subsampling=opts.avif_subsampling, **kw)
    elif fmt == "heif":
        if exif:
            kw["exif"] = exif
        img.save(buf, format="HEIF", quality=q, chroma=444 if opts.heif_subsampling == "4:4:4" else 420, **kw)
    elif fmt == "jp2":
        if opts.jp2_lossless:
            img.save(buf, format="JPEG2000", irreversible=False)
        else:
            img.save(buf, format="JPEG2000", irreversible=True, quality_mode="dB", quality_layers=[q])
    elif fmt == "bmp":
        img.save(buf, format="BMP", dpi=(dpi, dpi))
    else:
        raise ValueError(f"Unknown export format {fmt!r}")
    return buf.getvalue()


def decode_image(data, opts, like):
    """Pixels back out of a file encode_image wrote, in the same layout and scale
    as the array that went in (`like`)."""
    fmt, bits = opts.fmt, opts.effective_bits()
    ic = _optional("imagecodecs")
    if fmt == "exr":
        exr = _optional("OpenEXR")
        f = exr.File(io.BytesIO(data))
        return np.asarray(f.channels()["RGB"].pixels, dtype=np.float32)
    if fmt == "jxl":
        out = ic.jpegxl_decode(data)
    elif fmt == "avif" and (bits > 8 or not _pil_has("avif")):
        out = ic.avif_decode(data)
        if bits > 8:
            out = (out.astype(np.uint32) * 65535 // ((1 << bits) - 1)).astype(np.uint16)
    elif fmt == "jp2" and bits == 16:
        out = ic.jpeg2k_decode(data)
    elif fmt == "heif" and bits > 8:
        heif = _optional("pillow_heif")
        hf = heif.open_heif(io.BytesIO(data), convert_hdr_to_8bit=False)
        out = np.asarray(hf)
        if out.dtype == np.uint16 and int(out.max(initial=0)) <= 1023:
            out = (out.astype(np.uint32) * 65535 // 1023).astype(np.uint16)
    else:
        out = np.asarray(Image.open(io.BytesIO(data)).convert("RGB"))
    out = np.asarray(out)[..., :3]
    return out.astype(like.dtype) if out.dtype != like.dtype else out


def encode_fitting(arr, opts, out_meta):
    """encode_image, choosing the highest quality whose file fits opts.target_kb
    for the lossy formats. Returns (bytes, quality used or None)."""
    field = QUALITY_FIELD.get(opts.fmt)
    if not opts.target_kb or field is None or not format_lossy(opts):
        return encode_image(arr, opts, out_meta), None
    limit = int(opts.target_kb) * 1024
    lo, hi = QUALITY_RANGE.get(opts.fmt, (1, 100))
    hi = min(hi, int(getattr(opts, field)))          # never above the quality the user set
    best = None
    while lo <= hi:                                   # binary search, about 7 encodes
        mid = (lo + hi) // 2
        data = encode_image(arr, opts, out_meta, quality=mid)
        if len(data) <= limit:
            best, lo = (data, mid), mid + 1
        else:
            hi = mid - 1
    if best is None:                                  # even the lowest quality is too big
        q = QUALITY_RANGE.get(opts.fmt, (1, 100))[0]
        return encode_image(arr, opts, out_meta, quality=q), q
    return best


def save_image(dst, arr, opts, out_meta):
    """Write `arr` to `dst` (a path or a binary file object) as `opts` describes.
    Returns the quality used when a target file size chose it, else None."""
    data, used = encode_fitting(arr, opts, out_meta)
    if isinstance(dst, (str, os.PathLike)):
        with open(dst, "wb") as f:
            f.write(data)
    else:
        dst.write(data)
    return used


# ==========================================
# --- DNG EXPORT ---
# ==========================================
# A DNG is a TIFF whose pixels are still camera data, plus tags that tell the
# raw converter how to interpret them.  The tags written here are this app's own
# colour description of the F828:
#
#   ColorMatrix1   XYZ -> camera RGBE (D65). Only used for Kelvin <-> neutral.
#   ForwardMatrix1 white-balanced camera RGBE -> XYZ D50: the colour rendering,
#                  i.e. the same matrix this app develops with.
#   AsShotNeutral  the white balance chosen in the app.
#
# "linear": demosaiced here and written as four colour planes (R, G, B, E).
# "mosaic": the untouched sensor mosaic; the raw converter demosaics it.
# Exposure, black point, roll-off and IR mode are not applied: it is a raw.

DNG_PROFILE_NAME = "F828 Converter matrix"
DNG_CAMERA_PLAIN = "Sony DSC-F828"
DNG_CAMERA_OWN = "Sony DSC-F828 RGBE (F828 Converter)"


def _rationals(values, den=10000, signed=False):
    return (10 if signed else 5, tuple((int(round(float(v) * den)), den) for v in np.ravel(values)))


def _ascii_tag(text):
    return (2, str(text).encode("ascii", "replace") + b"\0")


def tiff_orientation(rot_k, flip):
    """TIFF / EXIF orientation code for 'mirror left-right if flip, then turn
    clockwise rot_k quarter turns'."""
    k = int(rot_k or 0) % 4
    return ((1, 6, 3, 8), (2, 7, 4, 5))[1 if flip else 0][k]


def write_raw_tiff(dst, data, tags, sub_ifds):
    """Minimal little-endian TIFF: header, uncompressed pixel strips, the
    sub-directories (EXIF, GPS), then the main directory.
    data: uint16, (h, w) or (h, w, planes).  tags: {tag: (type, value)}.
    sub_ifds: {pointer tag: {tag: (type, value)}}."""
    data = np.ascontiguousarray(data, dtype="<u2")
    h, w = data.shape[:2]
    planes = data.shape[2] if data.ndim == 3 else 1
    row_bytes = w * planes * 2
    rows_per_strip = max(1, min(h, (2 << 20) // row_bytes))
    counts = [min(rows_per_strip, h - y) * row_bytes for y in range(0, h, rows_per_strip)]
    offsets, pos = [], 8
    for n in counts:
        offsets.append(pos)
        pos += n
    tags = dict(tags)
    tags.update({256: (4, (w,)), 257: (4, (h,)), 258: (3, (16,) * planes), 259: (3, (1,)),
                 273: (4, tuple(offsets)), 277: (3, (planes,)), 278: (4, (rows_per_strip,)),
                 279: (4, tuple(counts)), 284: (3, (1,))})
    close = isinstance(dst, (str, os.PathLike))
    f = open(dst, "wb") if close else dst
    try:
        f.write(b"II*\0" + struct.pack("<I", 0))
        f.write(data.tobytes())
        pos += pos % 2
        f.write(b"\0" * (pos - (8 + sum(counts))))
        for pointer, entries in sub_ifds.items():
            if not entries:
                continue
            block = serialise_ifd(entries, pos)
            block += b"\0" * (len(block) % 2)
            f.write(block)
            tags[pointer] = (4, (pos,))
            pos += len(block)
        f.write(serialise_ifd(tags, pos))
        f.seek(4)
        f.write(struct.pack("<I", pos))
        f.seek(0, os.SEEK_END)
    finally:
        if close:
            f.close()


def export_dng(sensor, edit, opts, dst, meta=None):
    """Write one image as a DNG. Returns (width, height) as it will be displayed."""
    e = resolve_edit(edit.copy(), sensor)
    black = np.asarray(black_for(sensor, e.black_mode), dtype=np.float64)
    white = float(sensor["white"])
    neutral = 1.0 / np.asarray(wb_from_temp_tint(e.temp, e.tint), dtype=np.float64)     # largest = 1
    cmap = sensor["cmap"]
    look = opts.dng_look if opts.dng_look in DCP_FILES and dcp_path(opts.dng_look) else None
    ev_in_data = 0.0

    if opts.dng_kind == "mosaic":
        data = np.clip(np.rint(sensor_mosaic(sensor, e.hot_pixels)), 0, 65535).astype(np.uint16)
        h, w = data.shape
        order = [int(c) for c in cmap[:2, :2].ravel()]
        shape_tags = {
            262: (3, (32803,)),                              # PhotometricInterpretation = CFA
            274: (3, (tiff_orientation(e.rot_k, e.flip),)),
            33421: (3, (2, 2)), 33422: (1, bytes(order)),    # CFARepeatPatternDim, CFAPattern
            50710: (1, bytes([0, 1, 2, 3])),                 # CFAPlaneColor: R, G, B, 4th (emerald)
            50711: (3, (1,)),                                # CFALayout: rectangular
            50713: (3, (2, 2)),                              # BlackLevelRepeatDim
            50714: _rationals([black[c] for c in order], 1000),
            50717: (4, (int(round(white)),)),
        }
        margin = 4                      # raw converters need a few spare pixels round a mosaic to interpolate
        crop_origin, crop_size = (margin, margin), (w - 2 * margin, h - 2 * margin)
        shown = oriented_size(crop_size[0], crop_size[1], e.rot_k)
    else:
        dn = sensor_rgbe_dn(sensor, "full", e.demosaic, e.hot_pixels, (e.ca_red, e.ca_blue))
        if dn.shape[2] > 4:                                  # IDC's demosaic: its sharp luminance into the data
            dn = idc_frame_to_dn(dn, sensor, black)
        dn = apply_orientation(dn, e.rot_k, e.flip)
        fh, fw = dn.shape[:2]
        rect = crop_to_pixels(effective_crop(e.crop, e.straighten, fw, fh), fw, fh)
        dn = rotate_crop(dn, e.straighten, rect, order=3)
        if look is not None:
            # A shot that IDC renders darker than the profile's reference (digital gain under
            # 1, as on DSC00675) is darkened in the pixel values, as IDC does, not through a
            # negative BaselineExposure: raw converters keep white at white for negative
            # exposure, which brightened such a shot's highlights by about 1/255.
            ev_in_data = min(0.0, dng_look_exposure(sensor, black, white, neutral))
            if ev_in_data < 0.0:
                b = black.astype(np.float32)
                dn = (dn - b) * np.float32(2.0 ** ev_in_data) + b
        gain = max(1, min(4, int(65535 // white)))           # keep fractions of a DN from the interpolation
        data = np.clip(np.rint(dn * gain), 0, 65535).astype(np.uint16)
        del dn
        h, w = data.shape[:2]
        shape_tags = {
            262: (3, (34892,)),                              # PhotometricInterpretation = LinearRaw
            274: (3, (1,)),
            50714: _rationals(black * gain, 1000),
            50717: (4, (int(round(white * gain)),) * 4),
        }
        crop_origin, crop_size = (0, 0), (w, h)
        shown = (w, h)

    if meta is None:
        meta = read_metadata(sensor["path"]) if opts.copy_metadata and sensor.get("path") else None
    out_meta = output_metadata(meta, shown[0], shown[1], "raw", opts.copy_metadata)
    out_meta["exif"].pop(40961, None)                        # ColorSpace does not apply to raw data
    tags = {t: v for t, v in out_meta["ifd0"].items() if t in (270, 306, 315, 33432)}
    tags.update(shape_tags)
    tags.update({
        254: (4, (0,)),                                      # NewSubFileType: the main image
        271: out_meta["ifd0"].get(271) or _ascii_tag("SONY"),
        272: out_meta["ifd0"].get(272) or _ascii_tag("DSC-F828"),
        305: _ascii_tag(SOFTWARE_TAG),
        50706: (1, bytes([1, 4, 0, 0])),                     # DNGVersion
        50707: (1, bytes([1, 2, 0, 0])),                     # DNGBackwardVersion
        50708: _ascii_tag(DNG_CAMERA_OWN if opts.dng_own_profile else DNG_CAMERA_PLAIN),
        50718: _rationals([1, 1], 1),                        # DefaultScale
        50719: (4, crop_origin), 50720: (4, crop_size),      # DefaultCropOrigin, DefaultCropSize
        50721: _rationals(XYZ_TO_RGBE, signed=True),         # ColorMatrix1
        50728: _rationals(neutral, 1000000),                 # AsShotNeutral
        50730: _rationals([0], 100, signed=True),            # BaselineExposure
        50731: _rationals([1], 1), 50732: _rationals([1], 1),    # BaselineNoise, BaselineSharpness
        50734: _rationals([1], 1),                           # LinearResponseLimit
        50778: (3, (21,)),                                   # CalibrationIlluminant1 = D65
        50936: _ascii_tag(DNG_PROFILE_NAME),
        50941: (4, (3,)),                                    # ProfileEmbedPolicy: no restrictions
        50964: _rationals(RGBE_TO_XYZ_D50, signed=True),     # ForwardMatrix1
    })
    if sensor.get("path"):
        tags[50827] = _ascii_tag(os.path.basename(sensor["path"]))      # OriginalRawFileName
    if opts.dng_linear_curve and look is None:
        tags[50940] = (11, (0.0, 0.0, 1.0, 1.0))             # ProfileToneCurve: straight line
        tags[51110] = (4, (1,))                              # DefaultBlackRender: none
    if look is not None:                                     # the Sony look's camera profile
        tags.update(dng_look_tags(look, sensor, black, white, neutral, ev_in_data))
    write_raw_tiff(dst, data, tags, {_TAG_EXIF_IFD: out_meta["exif"], _TAG_GPS_IFD: out_meta["gps"]})
    return shown


# ==========================================
# --- EXPORT PIPELINE ---
# ==========================================

def export_size(w, h, opts):
    """Output size in pixels for a picture of w x h under the resize settings.
    Never enlarges, except by an explicit percentage (up to 200 %)."""
    v = int(opts.long_edge or 0)
    if v <= 0 or opts.fmt == "dng":
        return w, h
    mode = opts.size_mode
    if mode == "percent":
        s = min(max(v, 1), 200) / 100.0
    else:
        ref = {"long": max(w, h), "short": min(w, h), "width": w, "height": h}.get(mode, max(w, h))
        s = min(1.0, v / float(ref))
    if abs(s - 1.0) < 1e-9:
        return w, h
    return max(1, int(round(w * s))), max(1, int(round(h * s)))


# Output sharpening: (gaussian radius in output pixels, amount for low / standard / high).
# It runs after any resize, on brightness only (no colour fringes), in a
# gamma-2.2 domain so that shadows and highlights are sharpened alike.
OUTPUT_SHARPENING = {"screen": (0.6, (0.35, 0.6, 0.9)),
                     "glossy": (0.9, (0.6, 0.9, 1.25)),
                     "matte": (1.2, (0.8, 1.2, 1.6))}


def output_sharpen(lin, kind, amount="standard", scale=1.0):
    """Unsharp mask on luminance for the output medium. `scale` shrinks the
    radius for a preview shown smaller than the export."""
    if kind not in OUTPUT_SHARPENING:
        return lin
    radius, amounts = OUTPUT_SHARPENING[kind]
    a = np.float32(amounts[{"low": 0, "standard": 1, "high": 2}.get(amount, 1)])
    g = np.power(np.clip(lin, 0.0, 1.0), np.float32(1.0 / 2.2))
    y = g @ np.array([0.2126, 0.7152, 0.0722], dtype=np.float32)
    detail = y - gaussian_filter(y, sigma=max(0.3, radius * scale), mode="mirror")
    t = np.float32(0.002)                                   # leave the finest noise alone
    detail = np.sign(detail) * np.maximum(np.abs(detail) - t, 0.0)
    np.clip(detail, -0.12, 0.12, out=detail)                # no bright / dark halos
    g += (a * detail)[..., None]
    np.clip(g, 0.0, 1.0, out=g)
    return np.power(g, np.float32(2.2)).astype(np.float32)


def develop_export(sensor, edit, opts, oog=None):
    """The picture an export holds, before encoding: linear float32 RGB in the
    export colour space, oriented, straightened, cropped, resized and output-sharpened.
    `oog` (optional list) receives a mask of colours outside the export space."""
    edit = resolve_edit(edit.copy(), sensor)
    space = opts.effective_space()
    if opts.resolution == "half":
        dn = sensor_rgbe_dn(sensor, "half", hot_pixels=edit.hot_pixels)
    else:
        dn = sensor_rgbe_dn(sensor, "full", edit.demosaic, edit.hot_pixels, (edit.ca_red, edit.ca_blue))
    rgbe = normalise_rgbe(dn, black_for(sensor, edit.black_mode), sensor["white"])
    del dn
    wb = wb_from_temp_tint(edit.temp, edit.tint)
    matrix = output_matrix(edit, space)
    dsp = sony_dsp_setup(sensor, edit)
    s12 = dsp_input_scale(sensor, edit)
    scale = 1.0 if opts.resolution != "half" else 0.5
    exact = dsp is not None and scale == 1.0 and dsp[0].get("stage") is not None

    if exact:                   # IDC's processor runs along the sensor's rows: the frame as it lies,
        full = develop_finished(rgbe, edit, wb, matrix, dsp=dsp, scale=scale, oog=oog, scale12=s12,
                                exact=True)
        del rgbe                # then turned and cropped
        full = apply_orientation(full, edit.rot_k, edit.flip)
        if oog:
            oog[0] = apply_orientation(oog[0], edit.rot_k, edit.flip)
        h, w = full.shape[:2]
        rect = crop_to_pixels(effective_crop(edit.crop, edit.straighten, w, h), w, h)
        if abs(edit.straighten) < 1e-3:
            x0, y0, x1, y1 = rect
            lin = np.ascontiguousarray(full[y0:y1, x0:x1])
            if oog:
                oog[0] = np.ascontiguousarray(oog[0][y0:y1, x0:x1])
        else:
            lin = rotate_crop(full, edit.straighten, rect, order=3)
            np.clip(lin, 0.0, 1.0, out=lin)
            if oog:
                oog[0] = rotate_crop(oog[0].astype(np.float32), edit.straighten, rect, order=0) > 0.5
        del full
    else:
        rgbe = apply_orientation(rgbe, edit.rot_k, edit.flip)
        h, w = rgbe.shape[:2]
        rect = crop_to_pixels(effective_crop(edit.crop, edit.straighten, w, h), w, h)
        if abs(edit.straighten) < 1e-3 and not edit.highlights:
            x0, y0, x1, y1 = rect
            lin = develop_finished(rgbe[y0:y1, x0:x1], edit, wb, matrix, dsp=dsp, scale=scale, oog=oog,
                                   scale12=s12, place=(edit.rot_k, edit.flip, (x0, y0, w, h)))
        else:                   # (highlight reconstruction looks at the whole frame, like the preview)
            full = develop_finished(rgbe, edit, wb, matrix, dsp=dsp, scale=scale, oog=oog, scale12=s12,
                                    place=(edit.rot_k, edit.flip, (0, 0, w, h)))
            lin = rotate_crop(full, edit.straighten, rect, order=3)
            del full
            np.clip(lin, 0.0, 1.0, out=lin)
            if oog:
                oog[0] = rotate_crop(oog[0].astype(np.float32), edit.straighten, rect, order=0) > 0.5
        del rgbe

    nw, nh = export_size(lin.shape[1], lin.shape[0], opts)
    if (nw, nh) != (lin.shape[1], lin.shape[0]):
        lin = resize_linear(lin, nw, nh, opts.resample)
        if oog:
            oog[0] = np.asarray(Image.fromarray(oog[0]).resize((nw, nh), Image.Resampling.NEAREST))
    if opts.sharpen != "none":
        lin = output_sharpen(lin, opts.sharpen, opts.sharpen_amount)
    return lin


def finish_export(lin, opts, strip=256):
    """develop_export's picture -> the array the file stores: encoded integers,
    encoded 32-bit float (TIFF), or linear float (OpenEXR)."""
    if opts.fmt == "exr":
        return lin
    bits = opts.effective_bits()
    space = opts.effective_space()
    if bits == 32:
        out = np.empty(lin.shape, dtype=np.float32)
        for y in range(0, lin.shape[0], strip):
            out[y:y + strip] = encode_trc(lin[y:y + strip], space)
        return out
    if bits in (10, 12):              # stored as 16-bit; the encoder rescales to 10 / 12 bits
        bits = 16
    return encode_quantise(lin, space, bits)


def render_export(sensor, edit, opts):
    """Full-quality render of one image with its edits -> the array the file stores."""
    return finish_export(develop_export(sensor, edit, opts), opts)


def export_metadata(sensor, opts, meta, w, h):
    if meta is None:
        meta = read_metadata(sensor["path"]) if opts.copy_metadata and sensor.get("path") else None
    return output_metadata(meta, w, h, opts.effective_space(), opts.copy_metadata,
                           gps=not opts.strip_gps, dpi=opts.dpi)


def export_image(sensor, edit, opts, dst, meta=None):
    """Render and write one image. `dst` is a path or a binary file object.
    Returns (width, height, quality chosen by a target file size or None)."""
    if opts.fmt == "dng":
        return export_dng(sensor, edit, opts, dst, meta) + (None,)
    arr = render_export(sensor, edit, opts)
    h, w = arr.shape[:2]
    used = save_image(dst, arr, opts, export_metadata(sensor, opts, meta, w, h))
    return w, h, used


def capture_time(path):
    """When the picture was taken (EXIF DateTimeOriginal, else IFD0 DateTime) as a
    datetime, or None. Reads the file's header, so it belongs on a background thread."""
    meta = read_metadata(path)
    text = _ascii(meta["exif"].get(36867)) or _ascii(meta["ifd0"].get(306))
    try:
        return datetime.datetime.strptime(text[:19], "%Y:%m:%d %H:%M:%S")
    except ValueError:
        return None


# Export file names (v21.0.10): a template with these tokens, as (token, button label, what it becomes).
NAME_TOKENS = (("{name}", "Name", "the raw file's name"), ("{date}", "Date", "the date taken, 2026-10-13"),
               ("{time}", "Time", "the time taken, 10-58-54"), ("{num}", "Number", "001, 002 … in this export"),
               ("{folder}", "Folder", "the raw file's folder"))
_BAD_NAME_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f]')


def export_stem(src_path, opts, index=1, taken=None):
    """The exported file's name without extension: opts.name_template with its tokens
    filled in. taken: the capture time when the caller knows it (otherwise it is read
    from the raw, or the file's date is used, but only when the template needs it)."""
    template = (opts.name_template or "{name}") + (opts.suffix or "")
    name = os.path.splitext(os.path.basename(src_path))[0]
    if taken is None and re.search(r"\{(date|time)\}", template, re.IGNORECASE):
        taken = capture_time(src_path) if os.path.isfile(src_path) else None
        if taken is None:
            try:
                taken = datetime.datetime.fromtimestamp(os.path.getmtime(src_path))
            except OSError:
                taken = datetime.datetime.now()
    values = {"name": name, "num": f"{max(0, int(index)):03d}",
              "folder": os.path.basename(os.path.dirname(os.path.abspath(src_path))) or "raw"}
    if taken is not None:
        values["date"] = taken.strftime("%Y-%m-%d")
        values["time"] = taken.strftime("%H-%M-%S")
    out = re.sub(r"\{(\w+)\}", lambda m: values.get(m.group(1).lower(), m.group(0)), template)
    out = _BAD_NAME_CHARS.sub("-", out).strip().rstrip(". ")
    return out or name


def export_path_for(src_path, opts, index=1, taken=None, reserved=()):
    """Destination file name for a source raw, never silently overwriting unless asked.
    index: the image's number in this export ({num}). reserved: paths (normcase) this
    export has already written, which are never reused even when replacing files."""
    folder = opts.out_dir or os.path.dirname(src_path)
    stem = export_stem(src_path, opts, index, taken)
    ext = EXPORT_FORMATS[opts.fmt][1]
    path = os.path.join(folder, stem + ext)
    n = 1
    while (not opts.overwrite and os.path.exists(path)) or os.path.normcase(path) in reserved:
        path = os.path.join(folder, f"{stem}_{n}{ext}")
        n += 1
    return path


def estimate_export_size(sensor, edit, opts, meta=None):
    """Exact size in bytes of the file this export would produce (encodes in memory).
    Returns (bytes, width, height, quality chosen by a target size or None)."""
    buf = io.BytesIO()
    w, h, used = export_image(sensor, edit, opts, buf, meta)
    return buf.getbuffer().nbytes, w, h, used


def human_size(n):
    for unit in ("bytes", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "bytes" else f"{n:.1f} {unit}"
        n /= 1024.0


def find_raw_files(paths, recursive=False):
    """Expand a mix of files and folders into a sorted, de-duplicated list of raws."""
    found = []
    for p in paths:
        if os.path.isdir(p):
            if recursive:
                for root, _, names in os.walk(p):
                    found += [os.path.join(root, n) for n in names]
            else:
                found += [os.path.join(p, n) for n in os.listdir(p)]
        else:
            found.append(p)
    seen, out = set(), []
    for p in sorted(found, key=lambda s: (os.path.dirname(s).lower(), os.path.basename(s).lower())):
        key = os.path.normcase(os.path.abspath(p))
        if p.lower().endswith(RAW_EXTENSIONS) and key not in seen and os.path.isfile(p):
            seen.add(key)
            out.append(p)
    return out


def embedded_thumbnail(path, size=160):
    """Small RGB uint8 thumbnail: the camera's embedded preview when there is
    one, otherwise None (the caller falls back to a quick develop)."""
    try:
        with RAW_LOCK, rawpy.imread(path) as raw:
            thumb = raw.extract_thumb()
            kind = thumb.format
            data = bytes(thumb.data) if kind == rawpy.ThumbFormat.JPEG else np.array(thumb.data)
        if kind == rawpy.ThumbFormat.JPEG:
            img = Image.open(io.BytesIO(data))
        else:
            img = Image.fromarray(data)
        img = img.convert("RGB")
        img.thumbnail((size, size))
        return np.ascontiguousarray(np.asarray(img))
    except Exception:
        return None


def make_thumbnail(path, edit, use_embedded=True, size=160, want_date=False):
    """Thumbnail for the library (runs on the thumbnail thread); with want_date also
    the capture time, for sorting by date."""
    arr = embedded_thumbnail(path, size) if use_embedded else None
    if arr is None:
        arr = developed_thumbnail(read_sensor(path), edit, size)
    out = {"path": path, "thumb": arr}
    if want_date:
        out["taken"] = capture_time(path)
    return out


def developed_thumbnail(sensor, edit, size=160):
    """Thumbnail rendered through the real pipeline with the image's own edits."""
    sp = cfa_to_superpixel(sensor["cfa"], sensor["cmap"])
    k = max(1, min(sp.shape[0], sp.shape[1]) // size)
    dn = block_mean(sp, k).astype(np.float32) if k > 1 else sp
    e = resolve_edit(edit.copy(), sensor)
    scale = dn.shape[1] / float(sensor["cfa"].shape[1])
    rgbe = normalise_rgbe(dn, black_for(sensor, e.black_mode), sensor["white"])
    rgbe = apply_orientation(rgbe, e.rot_k, e.flip)
    h, w = rgbe.shape[:2]
    lin = develop_finished(rgbe, e, wb_from_temp_tint(e.temp, e.tint), output_matrix(e, "srgb"),
                           dsp=sony_dsp_setup(sensor, e), scale=scale, place=(e.rot_k, e.flip, (0, 0, w, h)))
    img = encode_quantise(lin, "srgb", 8)
    h, w = img.shape[:2]
    rect = crop_to_pixels(effective_crop(e.crop, e.straighten, w, h), w, h)
    return np.ascontiguousarray(rotate_crop(img, e.straighten, rect, order=1))


# ==========================================
# --- PREVIEW RENDERING (pure numpy; runs on the preview thread) ---
# ==========================================

def clipping_overlay(img, oog=None):
    """Blown highlights red, crushed blacks blue and, when a mask is given,
    colours outside the export colour space magenta."""
    out = img.copy()
    if oog is not None and oog.shape == img.shape[:2]:
        out[oog] = (230, 60, 230)
    out[(img >= 255).any(axis=2)] = (255, 45, 45)
    out[(img <= 0).all(axis=2)] = (45, 110, 255)
    return out


def decode_trc(enc, space):
    """Inverse of encode_trc: encoded [0,1] -> linear."""
    trc = COLOR_SPACES[space]["trc"]
    v = np.clip(enc, 0.0, 1.0).astype(np.float32)
    if trc[0] == "linear":
        return v
    if trc[0] == "srgb":
        return np.where(v <= 0.04045, v / 12.92, np.power((v + 0.055) / 1.055, 2.4)).astype(np.float32)
    if trc[0] == "rec709":
        return np.where(v < 0.081, v / 4.5, np.power((v + 0.099) / 1.099, 1.0 / 0.45)).astype(np.float32)
    return np.power(v, np.float32(trc[1])).astype(np.float32)


def export_to_display(arr, opts):
    """What a screen shows for an exported picture: the stored values decoded
    with the export space's curve, converted to sRGB, 8-bit."""
    space = opts.effective_space()
    if opts.fmt == "exr":
        lin = np.asarray(arr, dtype=np.float32)
    elif arr.dtype == np.float32:
        lin = decode_trc(arr, space)
    else:
        lin = decode_trc(arr.astype(np.float32) / (255.0 if arr.dtype == np.uint8 else 65535.0), space)
    if space not in ("srgb", "linsrgb"):
        to_srgb = np.linalg.inv(srgb_to_rgb(space).astype(np.float64)).astype(np.float32)
        lin = (lin.reshape(-1, 3) @ to_srgb.T).reshape(lin.shape)
    return encode_quantise(np.clip(lin, 0.0, 1.0), "srgb", 8)


def proof_export(lin, opts):
    """Run a developed picture (linear, export space, already at the export's
    size) through the export's encoding: bit depth, colour space, and the real
    encoder at its settings, then back. Returns the picture as the file will
    show it (8-bit sRGB), the same without the compression, the encoded size in
    bytes (lossy formats; None for lossless ones) and any quality a target file
    size chose."""
    enc = finish_export(lin, opts)
    clean = export_to_display(enc, opts)
    if not format_lossy(opts):
        return clean, clean, None, None
    data, used = encode_fitting(enc, opts, None)
    shown = export_to_display(decode_image(data, opts, enc), opts)
    return shown, clean, len(data), used


def develop_preview(dn, sensor, edit, parallel=True, linear=False):
    """RGBE frame in DN -> developed 8-bit sRGB picture, before rotation and crop.
    linear=True: the linear picture before the masks instead, for finish_preview
    (the preview keeps it, so changing a mask does not develop the picture again)."""
    rgbe = normalise_rgbe(dn, black_for(sensor, edit.black_mode), sensor["white"])
    scale = dn.shape[1] / float(sensor["cfa"].shape[1])
    lin = develop_finished(rgbe, edit, wb_from_temp_tint(edit.temp, edit.tint), output_matrix(edit, "srgb"),
                           dsp=sony_dsp_setup(sensor, edit), scale=scale, parallel=parallel,
                           scale12=dsp_input_scale(sensor, edit), masks=not linear)
    if linear:
        lin.flags.writeable = False
        return lin
    return encode_quantise(lin, "srgb", 8)


def finish_preview(lin, dn, sensor, edit, parallel=True):
    """develop_preview(linear=True)'s picture with the masks, as 8-bit sRGB."""
    if any(mask_active(m) for m in edit.masks):
        dsp = sony_dsp_setup(sensor, edit)
        lin = apply_masks(lin.copy(), edit.masks, dn.shape[1] / float(sensor["cfa"].shape[1]),
                          dsp[0] if dsp is not None else None, None, parallel)
    return encode_quantise(lin, "srgb", 8)


MASK_OVERLAY = (255, 48, 48)          # where the selected mask reaches: tinted red, as in Lightroom


def compose_view(base8, edit, frame, cropping=False, clip=False, mask=None):
    """Orientation, straighten, crop and overlays on a developed picture.
    frame = (width, height) of the oriented picture at full resolution.
    mask: a mask whose reach is shown tinted red (half strength where it is full).
    Returns what the viewer needs: 'img' (the picture), 'view' (the picture with
    any overlay), its full-resolution size, and the crop that was applied."""
    weights = mask_weights(mask, base8.shape[:2]) if mask is not None else None
    img = apply_orientation(base8, edit.rot_k, edit.flip)
    h, w = img.shape[:2]
    fw, fh = frame
    eff = effective_crop(edit.crop, edit.straighten, fw, fh)
    crop_size = (max(1, round((eff[2] - eff[0]) * fw)), max(1, round((eff[3] - eff[1]) * fh)))
    if cropping:                                   # whole frame, the crop is drawn on top by the viewer
        rect, edge = (0, 0, w, h), "constant"
        shown = (fw, fh)
    else:
        rect, edge = crop_to_pixels(eff, w, h), "nearest"
        shown = crop_size
    img = np.ascontiguousarray(rotate_crop(img, edit.straighten, rect, order=1, edge=edge))
    view = clipping_overlay(img) if clip else img
    if weights is not None:
        k = rotate_crop(apply_orientation(weights, edit.rot_k, edit.flip), edit.straighten, rect, order=1,
                        edge="constant")
        k = (np.clip(k, 0.0, 1.0) * np.float32(0.5))[..., None]
        view = (view + k * (np.array(MASK_OVERLAY, np.float32) - view) + 0.5).astype(np.uint8)
    return {"img": img, "view": view, "frame": shown,
            "crop_size": crop_size, "crop": eff, "cropping": cropping, "proof": None}


class ViewMap:
    """Where a point of the sensor frame (fractions s, t of the frame as the camera
    recorded it, which is where masks live) shows in the picture as displayed
    (fractions u, v), and back: orientation, straighten and crop, as compose_view
    applies them. Lengths and angles carry over unchanged in pixels, so a mask's
    shape can be worked out in sensor pixels (sensor_px / from_sensor_px)."""

    def __init__(self, edit, sensor_size, cropping=False):
        sw, sh = sensor_size
        self.sw, self.sh = float(sw), float(sh)
        self.long = max(self.sw, self.sh)
        self.rot = int(edit.rot_k or 0) % 4
        self.flip = bool(edit.flip)
        fw, fh = oriented_size(int(sw), int(sh), self.rot)
        self.fw, self.fh = float(fw), float(fh)
        a = math.radians(float(edit.straighten))
        self._c, self._s = math.cos(a), math.sin(a)
        self.crop = (0.0, 0.0, 1.0, 1.0) if cropping else effective_crop(edit.crop, edit.straighten, fw, fh)

    def _oriented(self, s, t):
        if self.flip:
            s = 1.0 - s
        for _ in range(self.rot):
            s, t = 1.0 - t, s
        return s, t

    def _unoriented(self, s, t):
        for _ in range(self.rot):
            s, t = t, 1.0 - s
        if self.flip:
            s = 1.0 - s
        return s, t

    def to_view(self, s, t):
        fx, fy = self._oriented(s, t)
        cy, cx = (self.fh - 1.0) / 2.0, (self.fw - 1.0) / 2.0
        dy, dx = fy * self.fh - 0.5 - cy, fx * self.fw - 0.5 - cx     # (row, col) in the turned frame
        r = self._c * dy + self._s * dx + cy                           # the straighten turn, undone
        c = -self._s * dy + self._c * dx + cx
        x0, y0, x1, y1 = self.crop
        return ((c + 0.5) / self.fw - x0) / (x1 - x0), ((r + 0.5) / self.fh - y0) / (y1 - y0)

    def to_sensor(self, u, v):
        x0, y0, x1, y1 = self.crop
        cy, cx = (self.fh - 1.0) / 2.0, (self.fw - 1.0) / 2.0
        dy = (y0 + v * (y1 - y0)) * self.fh - 0.5 - cy
        dx = (x0 + u * (x1 - x0)) * self.fw - 0.5 - cx
        r = self._c * dy - self._s * dx + cy                           # as frame_point_to_source
        c = self._s * dy + self._c * dx + cx
        return self._unoriented((c + 0.5) / self.fw, (r + 0.5) / self.fh)

    def sensor_px(self, s, t):
        return s * self.sw, t * self.sh

    def from_sensor_px(self, x, y):
        return x / self.sw, y / self.sh

    def view_scale(self, view_width):
        """Displayed pixels per sensor pixel, when the picture is view_width pixels wide."""
        return view_width / max(1e-9, (self.crop[2] - self.crop[0]) * self.fw)


def proof_level(edit, frame, opts):
    """The preview level an export preview renders at, and the export's size:
    (level, width, height). It is the export's own resolution, so that resizing,
    sharpening and compression act on exactly the pixels the file will hold."""
    fw, fh = frame
    if opts.resolution == "half":                   # the export crops the 2x2-binned frame
        fw, fh = fw // 2, fh // 2
    x0, y0, x1, y1 = crop_to_pixels(effective_crop(edit.crop, edit.straighten, fw, fh), fw, fh)
    cw, ch = max(1, x1 - x0), max(1, y1 - y0)
    if opts.resolution == "half":
        ow, oh = export_size(cw, ch, opts)
        return "half", ow, oh
    ow, oh = export_size(cw, ch, opts)
    return "full", ow, oh


PROOF_VIEWS = [("export", "The export"), ("difference", "What the compression changed (x8)")]


def render_draft(job):
    """The quick 25% picture shown while a slider moves, made on the draft thread alone:
    it is small, and one thread leaves the window (which needs Python's lock to draw)
    more room than several would. It never waits behind the strips of a full-size
    render either. Brings back the 25% frame too, so the window can keep it."""
    before = getattr(_ON_ONE_THREAD, "on", False)
    _ON_ONE_THREAD.on = True
    try:
        dn = job["dn"]
        if dn is None:
            dn = sensor_rgbe_dn(job["sensor"], "quarter")
        base = develop_preview(dn, job["sensor"], job["edit"], parallel=False)
    finally:
        _ON_ONE_THREAD.on = before
    out = compose_view(base, job["edit"], job["frame"], **job["options"])
    if job["proof_frame"] is not None:            # keep the zoom in export pixels while the draft shows
        out["frame"] = job["proof_frame"]
    out.update(gen=job["gen"], token=job["token"], level="quarter", final=job["final"], quarter=dn,
               scope=scope_data(out["img"], job["scope"]))
    return out


def render_preview(renderer, job):
    """The preview thread's job: the picture, and the scope's data for it."""
    out = renderer.render(job)
    if out is not None:
        out["scope"] = scope_data(out["img"], job.get("scope"))
    return out


class PreviewRenderer:
    """Does the heavy preview work for the preview thread and remembers what is
    expensive to rebuild between jobs: the demosaiced frame of the open image
    (full size, and the smaller preview frames averaged down from it) and the
    developed picture. Only ever used from that one thread."""

    def __init__(self):
        self.forget()

    def forget(self):
        self._dem_key = self._dem = None
        self._full_key = self._full = None
        self._frame_key = self._frame = None
        self._base_key = self._base = None
        self._lin_key = self._lin = None
        self._proof_key = self._proof = None

    def _full_frame(self, sensor, token, e):
        """The full-size RGBE frame (DN). The demosaic is kept on its own, so
        moving the chromatic aberration sliders only redoes the CA fix."""
        key = (token, e.demosaic, e.hot_pixels, e.ca_red, e.ca_blue)
        if key != self._full_key:
            self._full = self._frame = self._base = self._proof = self._lin = None   # free the old image first
            self._full_key = self._frame_key = self._base_key = self._proof_key = self._lin_key = None
            if key[:3] != self._dem_key:
                self._dem = None
                self._dem = sensor_rgbe_dn(sensor, "full", e.demosaic, e.hot_pixels)
                self._dem_key = key[:3]
            if abs(e.ca_red) >= 1e-3 or abs(e.ca_blue) >= 1e-3:
                self._full = correct_lateral_ca(self._dem.copy(), e.ca_red, e.ca_blue)
            else:
                self._full = self._dem
            self._full_key = key
        return self._full

    def _frame_dn(self, sensor, token, level, e, binning=False):
        """The RGBE frame (DN) at `level`. Previews average the full demosaic
        down; a 'half resolution' export is previewed with its own 2x2 binning."""
        key = (token, level, binning, e.demosaic, e.hot_pixels, e.ca_red, e.ca_blue)
        if key != self._frame_key:
            self._frame = self._base = self._proof = self._lin = None
            self._base_key = self._proof_key = self._lin_key = None
            if binning:
                self._frame = sensor_rgbe_dn(sensor, "half", hot_pixels=e.hot_pixels)
            else:
                self._frame = frame_from_full(self._full_frame(sensor, token, e), level)
            self._frame_key = key
        return self._frame

    @staticmethod
    def _develop_key(e):
        return (e.black_mode, e.wb_preset, e.temp, e.tint, e.exposure, e.black_point, e.rolloff,
                e.highlights, e.ir, e.render, e.sony_curve, e.chroma_nr, e.defringe,
                tuple(getattr(e, f) for f in BASIC_FIELDS))

    def render(self, job):
        sensor, e, level = job["sensor"], job["edit"], job["level"]
        opts = job.get("proof")
        if opts is not None and opts.fmt != "dng" and not job["options"].get("cropping"):
            return self._render_proof(job)
        frame = self._frame_dn(sensor, job["token"], level, e)
        lin_key = (self._frame_key, self._develop_key(e))
        base_key = (lin_key, masks_key(e.masks))
        if base_key != self._base_key:
            self._base = None
            if any(mask_active(m) for m in e.masks):
                # with masks, the picture before them is kept: a change to a mask only redoes the masks
                if lin_key != self._lin_key:
                    self._lin = None
                    self._lin = develop_preview(frame, sensor, e, linear=True)
                    self._lin_key = lin_key
                self._base = finish_preview(self._lin, frame, sensor, e)
            else:
                self._lin = self._lin_key = None
                self._base = develop_preview(frame, sensor, e)
            self._base_key = base_key
        out = compose_view(self._base, e, job["frame"], **job["options"])
        out.update(gen=job["gen"], token=job["token"], level=level)
        return out

    def _render_proof(self, job):
        """The export preview: the picture as the export file will show it."""
        sensor, e, opts = job["sensor"], job["edit"], job["proof"]
        level, ow, oh = proof_level(e, job["frame"], opts)
        frame = self._frame_dn(sensor, job["token"], level, e, binning=opts.resolution == "half")
        space = opts.effective_space()
        key = (self._frame_key, self._develop_key(e), masks_key(e.masks), space)
        if key != self._proof_key:
            rgbe = normalise_rgbe(frame, black_for(sensor, e.black_mode), sensor["white"])
            oog = []
            scale = frame.shape[1] / float(sensor["cfa"].shape[1])
            lin = develop_finished(rgbe, e, wb_from_temp_tint(e.temp, e.tint), output_matrix(e, space),
                                   dsp=sony_dsp_setup(sensor, e), scale=scale, oog=oog,
                                   scale12=dsp_input_scale(sensor, e), exact=level == "full")
            self._proof = (lin, oog[0] if oog else None)
            self._proof_key = key
        lin, oog = self._proof

        # orientation, straighten and crop, as the export does them
        img = apply_orientation(lin, e.rot_k, e.flip)
        mask = apply_orientation(oog, e.rot_k, e.flip) if oog is not None else None
        h, w = img.shape[:2]
        fw, fh = job["frame"]
        eff = effective_crop(e.crop, e.straighten, fw, fh)
        rect = crop_to_pixels(eff, w, h)
        img = np.ascontiguousarray(rotate_crop(img, e.straighten, rect, order=3 if level == "full" else 1))
        np.clip(img, 0.0, 1.0, out=img)
        if mask is not None:
            mask = rotate_crop(mask.astype(np.float32), e.straighten, rect, order=0) > 0.5
        if (img.shape[1], img.shape[0]) != (ow, oh):
            img = resize_linear(img, ow, oh, opts.resample)
            if mask is not None:
                mask = np.asarray(Image.fromarray(mask).resize((ow, oh), Image.Resampling.NEAREST))
        if opts.sharpen != "none":
            img = output_sharpen(img, opts.sharpen, opts.sharpen_amount)

        shown, clean, nbytes, used = proof_export(img, opts)
        if job.get("proof_view") == "difference":
            diff = np.abs(shown.astype(np.int16) - clean.astype(np.int16)) * 8
            shown = np.clip(diff, 0, 255).astype(np.uint8)
        crop_size = (max(1, round((eff[2] - eff[0]) * fw)), max(1, round((eff[3] - eff[1]) * fh)))
        clip = job["options"].get("clip")
        compare = None
        if job.get("compare"):                    # the compare slider's other side: the same pixels uncompressed
            compare = clipping_overlay(clean, mask) if clip else clean
        return {"img": shown, "view": clipping_overlay(shown, mask) if clip else shown, "compare": compare,
                "frame": (ow, oh), "crop_size": crop_size, "crop": eff, "cropping": False,
                "proof": {"bytes": nbytes, "quality": used, "size": (ow, oh), "level": level,
                          "fmt": opts.fmt, "space": space, "target_kb": opts.target_kb,
                          "out_of_gamut": float(mask.mean()) if mask is not None else 0.0},
                "gen": job["gen"], "token": job["token"], "level": level}


# =====================================================================
# PART 2  -  INTERFACE
# =====================================================================
# v21: the picture fills the window edge to edge and clear glass panels float
# over it. The glass is drawn here rather than by the system, so it looks the
# same everywhere: each panel takes the part of the picture behind it, blurs it
# a little, bends it at a rounded rim the way thick glass bends light (red, green
# and blue each by a slightly different amount, so edges fringe with colour),
# lets the outer rim reflect what lies around it, and lays a thin smoke tint over
# the middle that thins out toward the rim. There is no drawn border or sheen:
# everything comes from the picture. Every control moves on springs: calm
# (critically damped) by default, lively (jelly) or off from the Appearance menu
# (the gear at the top right, Ctrl+, or "F828 Converter"); the system's reduced-motion
# setting turns them off.

APPEARANCE_DEFAULTS = {
    "accent": "#7394ff",      # buttons that are on, sliders, the primary button
    "panel_tint": 16,         # smoke tint of the library and Develop panels, %
    "bar_tint": 1,            # ... of the top bar groups and the filmstrip, %
    "card_shade": 8,          # shade of the cards inside the panels, %
    "blur": 3,                # how much the glass blurs what is behind it, px
    "refraction": 55,         # how strongly the rim bends the picture (and splits its colours), %
    "ambient": True,          # the picture's colours glow softly around it
    "filmstrip": True,        # thumbnails along the bottom while the library is hidden
    "motion": "calm",         # "calm" (eases in, never overshoots), "lively" (jelly springs) or "off"
    "native_frame": False,    # the standard Windows title bar instead of the built-in one
    "corners": 75,            # corner radius, % of the design's (v21.0.12's) radii
    "ratings": True,          # star ratings and pick / reject flags (shown, and the keys work)
    "rate_clicks": True,      # ... and clicking the open image's stars or flag in the library sets them
}
ACCENT_CHOICES = ["#7394ff", "#4cc2ff", "#ffb454", "#d6d6dc"]
APPEARANCE = dict(APPEARANCE_DEFAULTS)
APPEARANCE_VERSION = [0]               # bumped whenever the appearance changes (glass caches key on it)
TEXT = "#f4f4f6"                       # three text roles: primary,
MUTED = "#c6c6cc"                      # secondary (idle quiet buttons, notes, summaries)
FAINT = "#94949c"                      # and faint (placeholders, a switched-off section's title)
SMOKE = (18, 18, 21)                   # colour of the glass tint
FONT_FAMILIES = ["Segoe UI Variable Text", "Segoe UI Variable", "Segoe UI", "SF Pro Text", "Inter",
                 "Helvetica Neue", "Arial"]
MONO_FAMILIES = ["Cascadia Mono", "Consolas", "SF Mono", "Menlo", "DejaVu Sans Mono", "Courier New"]


def accent(alpha=None):
    c = QColor(APPEARANCE["accent"])
    if not c.isValid():
        c = QColor(APPEARANCE_DEFAULTS["accent"])
    if alpha is not None:
        c.setAlphaF(float(alpha))
    return c


def rgba(r, g, b, a=1.0):
    c = QColor(int(r), int(g), int(b))
    c.setAlphaF(max(0.0, min(1.0, float(a))))
    return c


def white(a):
    return rgba(255, 255, 255, a)


def black(a):
    return rgba(0, 0, 0, a)


def ui_font(px=13.0, weight=None, tabular=True, mono=False):
    f = QFont()
    f.setFamilies(MONO_FAMILIES if mono else FONT_FAMILIES)
    f.setPixelSize(max(1, int(round(px))))
    if weight is not None:
        f.setWeight(QFont.Weight(int(weight)))
    if tabular and not mono:
        try:
            f.setFeature(QFont.Tag("tnum"), 1)
        except Exception:
            pass
    return f


def ratings_on():
    return bool(APPEARANCE.get("ratings", True))


def rad(r):
    """A corner radius as the design draws it (the radii of v21.0.12), scaled by Appearance >
    Corner radius: 75 % unless the person changes it. Round things (switch tracks, knobs,
    pills) do not go through this."""
    return r * APPEARANCE.get("corners", 75) / 100.0


def apply_corners():
    """Set the glass kinds' radii from the corner setting (call after it changes)."""
    for spec in GLASS_KINDS.values():
        spec["r"] = rad(spec["r0"])


def rounded(rect, r):
    path = QPainterPath()
    r = max(0.0, min(float(r), rect.width() / 2.0, rect.height() / 2.0))
    path.addRoundedRect(rect, r, r)
    return path


def array_to_pixmap(arr):
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    h, w = arr.shape[:2]
    buf = arr.tobytes()                      # must stay alive until the pixmap has copied it
    return QPixmap.fromImage(QImage(buf, w, h, 3 * w, QImage.Format.Format_RGB888))


def array_to_image(arr):
    """uint8 RGB array -> QImage that owns its pixels."""
    arr = np.ascontiguousarray(arr, dtype=np.uint8)
    h, w = arr.shape[:2]
    return QImage(arr.data, w, h, 3 * w, QImage.Format.Format_RGB888).copy()


def dark_palette():
    pal = QPalette()
    role = QPalette.ColorRole
    for r, col in ((role.Window, "#161618"), (role.WindowText, TEXT), (role.Base, "#1b1b1f"),
                   (role.AlternateBase, "#202024"), (role.ToolTipBase, "#1c1c20"),
                   (role.ToolTipText, TEXT), (role.Text, TEXT), (role.Button, "#26262b"),
                   (role.ButtonText, TEXT), (role.BrightText, "#FFFFFF"),
                   (role.Highlight, APPEARANCE["accent"]), (role.HighlightedText, "#FFFFFF"),
                   (role.Link, "#8fd3ff"), (role.PlaceholderText, FAINT)):
        pal.setColor(r, QColor(col))
    for r in (role.Text, role.ButtonText, role.WindowText):
        pal.setColor(QPalette.ColorGroup.Disabled, r, QColor("#76767e"))
    return pal


# ---------------------------------------------------------------------
# Motion: one timer drives every animation; springs do the moving
# ---------------------------------------------------------------------

def _system_reduces_motion():
    """Windows' 'Animation effects' setting (Settings > Accessibility > Visual effects)."""
    if sys.platform != "win32":
        return False
    try:
        import ctypes
        on = ctypes.c_int(1)
        if ctypes.windll.user32.SystemParametersInfoW(0x1042, 0, ctypes.byref(on), 0):   # SPI_GETCLIENTAREAANIMATION
            return not bool(on.value)
    except Exception:
        pass
    return False


_REDUCED_MOTION = [None]


def motion_style(value=None):
    """'calm', 'lively' or 'off' (older settings stored True / False)."""
    v = APPEARANCE.get("motion", "calm") if value is None else value
    if v is True or v == "true":
        return "calm"
    if v is False or v in ("false", "off", "0", 0, None):
        return "off"
    return "lively" if v == "lively" else "calm"


def motion_on():
    if _REDUCED_MOTION[0] is None:
        _REDUCED_MOTION[0] = _system_reduces_motion()
    return motion_style() != "off" and not _REDUCED_MOTION[0]


def motion_lively():
    """Jelly extras (squash, wobble, stretch, overshoot) only with Motion set to Lively."""
    return motion_on() and motion_style() == "lively"


_CALM = [True]                     # mirrors motion_style() != "lively" for the springs' inner loop


class Animator(QObject):
    """Steps every running animation about 60 times a second, then stops."""

    def __init__(self):
        super().__init__()
        self._items = {}
        self._clock = QElapsedTimer()
        self._last = 0
        self._timer = QTimer(self)
        self._timer.setInterval(15)
        self._timer.setTimerType(Qt.TimerType.PreciseTimer)
        self._timer.timeout.connect(self._tick)

    def add(self, key, fn):
        self._items[key] = fn
        if not self._timer.isActive():
            self._clock.start()
            self._last = 0
            self._timer.start()

    def remove(self, key):
        self._items.pop(key, None)

    def running(self, key):
        return key in self._items

    def _tick(self):
        now = self._clock.elapsed()
        dt = min(0.034, max(0.001, (now - self._last) / 1000.0))
        self._last = now
        for key, fn in list(self._items.items()):
            try:
                keep = fn(dt)
            except RuntimeError:                 # the widget it belonged to is gone
                keep = False
            except Exception:
                sys.stderr.write(traceback.format_exc())
                keep = False
            if not keep and self._items.get(key) is fn:
                del self._items[key]
        if not self._items:
            self._timer.stop()


_ANIMATOR = [None]


def animator():
    if _ANIMATOR[0] is None:
        _ANIMATOR[0] = Animator()
    return _ANIMATOR[0]


class Spring:
    """A damped spring (unit mass): x is pulled toward target with stiffness k and damping c."""
    __slots__ = ("x", "v", "target", "k", "c", "eps", "own")

    def __init__(self, x=0.0, k=400.0, c=26.0, eps=0.002):
        self.x = self.target = float(x)
        self.v = 0.0
        self.k, self.c, self.eps = float(k), float(c), float(eps)
        self.own = False             # True: k and c are the person's own (calm motion leaves them)

    def step(self, dt):
        h = dt / 4.0
        k, c = self.k, self.c
        if _CALM[0] and not self.own:    # calm motion: quicker and critically damped, so it eases out
            k *= 2.0                 # and comes to rest without overshooting
            c = max(c, 2.0 * math.sqrt(k))
        for _ in range(4):
            self.v += (-k * (self.x - self.target) - c * self.v) * h
            self.x += self.v * h

    def settled(self):
        return abs(self.x - self.target) < self.eps and abs(self.v) < self.eps * 20.0

    def snap(self, value=None):
        if value is not None:
            self.target = float(value)
        self.x = self.target
        self.v = 0.0

    def set(self, target, k=None, c=None):
        self.target = float(target)
        if k is not None:
            self.k = float(k)
        if c is not None:
            self.c = float(c)


class SpringDriver:
    """Runs a set of springs on the shared timer and calls `on_frame` after each
    step until they all rest (with motion off they jump straight to rest)."""

    def __init__(self, on_frame, on_step=None, on_done=None):
        self.on_frame = on_frame
        self.on_step = on_step                   # optional: called with dt before each frame
        self.on_done = on_done                   # optional: called once everything has come to rest
        self.springs = []
        self._key = object()
        self.hold = None                         # optional callable: keep running while it returns True

    def spring(self, x=0.0, k=400.0, c=26.0, eps=0.002):
        s = Spring(x, k, c, eps)
        self.springs.append(s)
        return s

    def kick(self):
        if not motion_on():
            for s in self.springs:
                s.snap()
            if self.on_step:
                self.on_step(10.0)
            self.on_frame()
            if self.on_done:
                self.on_done()
            return
        animator().add(self._key, self._frame)

    def running(self):
        return animator().running(self._key)

    def stop(self):
        animator().remove(self._key)

    def _frame(self, dt):
        if self.on_step:
            self.on_step(dt)
        for s in self.springs:
            s.step(dt)
        done = all(s.settled() for s in self.springs) and not (self.hold and self.hold())
        if done:
            for s in self.springs:
                s.snap()
        self.on_frame()
        if done and self.on_done:
            self.on_done()
        return not done


def jello_scale(t):
    """The 'blob' squash used when a switch knob lands: (sx, sy) over t in 0..1."""
    keys = ((0.0, 1.0, 1.0), (0.22, 1.38, 0.7), (0.5, 0.88, 1.12), (0.74, 1.06, 0.96), (1.0, 1.0, 1.0))
    t = min(max(t, 0.0), 1.0)
    for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
        if t <= t1:
            f = (t - t0) / (t1 - t0)
            f = f * f * (3 - 2 * f)
            return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
    return 1.0, 1.0


# ---------------------------------------------------------------------
# Icons (drawn from small SVGs in the text colour)
# ---------------------------------------------------------------------

_SVG = {
    "sidebar_l": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16"/>',
    "sidebar_r": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M15 4v16"/>',
    "settings": '<path d="M12.22 2h-.44a2 2 0 0 0-2 2v.18a2 2 0 0 1-1 1.73l-.43.25a2 2 0 0 1-2 0l-.15-.08a2 2 0 '
                '0 0-2.73.73l-.22.38a2 2 0 0 0 .73 2.73l.15.1a2 2 0 0 1 1 1.72v.51a2 2 0 0 1-1 1.74l-.15.09a2 2 0 0 0'
                '-.73 2.73l.22.38a2 2 0 0 0 2.73.73l.15-.08a2 2 0 0 1 2 0l.43.25a2 2 0 0 1 1 1.73V20a2 2 0 0 0 2 2h.44'
                'a2 2 0 0 0 2-2v-.18a2 2 0 0 1 1-1.73l.43-.25a2 2 0 0 1 2 0l.15.08a2 2 0 0 0 2.73-.73l.22-.39a2 2 0 0 '
                '0-.73-2.73l-.15-.08a2 2 0 0 1-1-1.74v-.5a2 2 0 0 1 1-1.74l.15-.09a2 2 0 0 0 .73-2.73l-.22-.38a2 2 0 0 '
                '0-2.73-.73l-.15.08a2 2 0 0 1-2 0l-.43-.25a2 2 0 0 1-1-1.73V4a2 2 0 0 0-2-2z"/>'
                '<circle cx="12" cy="12" r="3"/>',
    "quality": '<path d="M12 14l4-4"/><path d="M3.34 19a10 10 0 1 1 17.32 0"/>',
    "move": '<path d="M12 3v18M3 12h18M12 3l-3 3M12 3l3 3M12 21l-3-3M12 21l3-3M3 12l3-3M3 12l3 3M21 12l-3-3M21 12l-3 3"/>',
    "crop": '<path d="M6 2v16h16M2 6h16v16"/>',
    "pick": '<path d="M16 4a2.8 2.8 0 0 1 4 4l-3 3-4-4zM13 7l-9 9v4h4l9-9"/>',
    "undo": '<path d="M8 5L3 10l5 5M3 10h11a5.5 5.5 0 0 1 0 11h-3"/>',
    "redo": '<path d="M16 5l5 5-5 5M21 10H10a5.5 5.5 0 0 0 0 11h3"/>',
    "before": '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M12 2v20"/>',
    "clipping": '<path d="M12 4l9 16H3zM12 10v5M12 17.5v.5"/>',
    "eye": '<path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>',
    "scope": '<path d="M3 20h18M4 20c2-1 3-9 5-9s2 5 4 5 2-11 4-11 2 12 3 15"/>',
    "reset": '<path d="M4.5 12a7.5 7.5 0 1 0 2.4-5.5M4 4.5v4.5h4.5"/>',
    "more": '<circle cx="5" cy="12" r="1.9" fill="currentColor" stroke="none"/><circle cx="12" cy="12" r="1.9" '
            'fill="currentColor" stroke="none"/><circle cx="19" cy="12" r="1.9" fill="currentColor" stroke="none"/>',
    "plus": '<path d="M12 5v14M5 12h14"/>',
    "minus": '<path d="M5 12h14"/>',
    "rot_l": '<rect x="10" y="10" width="11" height="11" rx="2"/><path d="M14 4H9a4 4 0 0 0-4 4v5"/>'
             '<path d="M2.5 10.5L5 13l2.5-2.5"/>',
    "rot_r": '<rect x="3" y="10" width="11" height="11" rx="2"/><path d="M10 4h5a4 4 0 0 1 4 4v5"/>'
             '<path d="M16.5 10.5L19 13l2.5-2.5"/>',
    "flip_h": '<path d="M12 3v18" stroke-dasharray="2 2.2"/><path d="M9 7L3 17h6zM15 7l6 10h-6z"/>',
    "flip_v": '<path d="M3 12h18" stroke-dasharray="2 2.2"/><path d="M7 9L17 3v6zM7 15l10 6v-6z"/>',
    "close": '<path d="M6 6l12 12M18 6L6 18"/>',
    "folder": '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v8a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    "image": '<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 16l5-5 4 4 3-3 6 6"/>',
    # ratings and flags (v21.0.10)
    "star": '<path d="M12 3.2l2.6 5.5 6 .8-4.4 4.1 1.1 5.9L12 16.6l-5.3 2.9 1.1-5.9L3.4 9.5l6-.8z"/>',
    "star_f": '<path d="M12 3.2l2.6 5.5 6 .8-4.4 4.1 1.1 5.9L12 16.6l-5.3 2.9 1.1-5.9L3.4 9.5l6-.8z" '
              'fill="currentColor"/>',
    "flag": '<path d="M5.5 21V3.5"/><path d="M5.5 4h12l-2.6 4.5L17.5 13h-12"/>',
    "flag_f": '<path d="M5.5 21V3.5"/><path d="M5.5 4h12l-2.6 4.5L17.5 13h-12z" fill="currentColor"/>',
    "reject": '<circle cx="12" cy="12" r="8.5"/><path d="M6 6l12 12"/>',
    "edited": '<path d="M4 7h9M17.5 7H20M4 17h2.5M11 17h9"/><circle cx="15.2" cy="7" r="2.2"/>'
              '<circle cx="8.8" cy="17" r="2.2"/>',
    "sort": '<path d="M7.5 20V4M4 7.5L7.5 4 11 7.5M16.5 4v16M13 16.5l3.5 3.5 3.5-3.5"/>',
    # masks (v21.0.11)
    "mask": '<circle cx="9.5" cy="12" r="6.5"/><circle cx="14.5" cy="12" r="6.5" stroke-dasharray="2 2.2"/>',
    "brush": '<path d="M19 3.5a1.9 1.9 0 0 1 2.7 2.7l-7.6 8.4-3.3-3.3z"/>'
             '<path d="M10 12.8c-2.4.1-3.9 1.7-3.9 3.8 0 1.4-.9 2.3-2.6 2.9 1.4.9 3 1.3 4.6 1.3 2.9 0 4.9-1.9 '
             '4.9-4.5z"/>',
    "linear": '<path d="M4 5h16M4 19h16"/><path d="M4 12h16" stroke-dasharray="2.2 2.4"/>'
              '<circle cx="12" cy="12" r="2.2" fill="currentColor"/>',
    "radial": '<ellipse cx="12" cy="12" rx="9" ry="7"/><ellipse cx="12" cy="12" rx="5" ry="3.6" '
              'stroke-dasharray="2 2"/><circle cx="12" cy="12" r="1.4" fill="currentColor" stroke="none"/>',
}
_SVG_SMALL = {      # 10 x 10 view box
    "chev_d": '<path d="M1.5 3.5L5 7l3.5-3.5"/>',
    "chev_r": '<path d="M3 1l4 4-4 4"/>',
}
_ICON_CACHE = {}


def icon_pixmap(name, size, color, dpr=1.0, stroke=None):
    """The named icon as a pixmap of size x size logical pixels."""
    key = (name, int(size), QColor(color).rgba(), round(float(dpr), 2), stroke)
    pix = _ICON_CACHE.get(key)
    if pix is not None:
        return pix
    small = name in _SVG_SMALL
    body = _SVG_SMALL[name] if small else _SVG.get(name, "")
    col = QColor(color)
    hexcol = col.name(QColor.NameFormat.HexRgb)
    sw = stroke if stroke is not None else (1.6 if small else 1.8)
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {10 if small else 24} {10 if small else 24}" '
           f'fill="none" stroke="{hexcol}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round">'
           f'{body.replace("currentColor", hexcol)}</svg>')
    px = max(1, int(round(size * dpr)))
    img = QImage(px, px, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    if QSvgRenderer is not None:
        r = QSvgRenderer(QByteArray(svg.encode("utf-8")))
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(col.alphaF())
        r.render(p, QRectF(0, 0, px, px))
        p.end()
    pix = QPixmap.fromImage(img)
    pix.setDevicePixelRatio(dpr)
    if len(_ICON_CACHE) > 600:
        _ICON_CACHE.clear()
    _ICON_CACHE[key] = pix
    return pix


def draw_icon(p, name, rect, color, shadow=False, stroke=None):
    """Draw an icon centred in rect (QRectF), optionally with a soft drop shadow."""
    size = min(rect.width(), rect.height())
    dpr = max(1.0, p.device().devicePixelRatioF()) if p.device() is not None else 1.0
    x = rect.x() + (rect.width() - size) / 2.0
    y = rect.y() + (rect.height() - size) / 2.0
    if shadow:
        sh = icon_pixmap(name, size, QColor(0, 0, 0, 150), dpr, stroke)
        p.drawPixmap(QPointF(x, y + 1.0), sh)
    p.drawPixmap(QPointF(x, y), icon_pixmap(name, size, color, dpr, stroke))


def draw_text(p, rect, flags, text, color, shadow=0.0, font=None):
    """Text with an optional 1 px drop shadow (for text that sits on clear glass)."""
    if font is not None:
        p.setFont(font)
    if shadow > 0:
        p.setPen(black(shadow))
        p.drawText(rect.translated(0, 1), flags, text)
    p.setPen(QColor(color))
    p.drawText(rect, flags, text)


# ---------------------------------------------------------------------
# Glass
# ---------------------------------------------------------------------
# Liquid glass: the picture behind is softened, bent at a rounded rim (with red,
# green and blue bending by slightly different amounts, so edges in the picture
# split into colour fringes there), and the outer rim reflects what lies just
# outside the glass. Everything is taken from the picture, so it changes with it.
#
# r: corner radius; tint: alpha of the smoke tint (or the appearance key that
# holds it, in %); fe: how far in from the rim the tint starts; band / depth: the
# width of the rounded rim and how far it bends the picture at 55 % refraction;
# shadow: (y offset, blur, spread, alpha) of the one soft shadow.

GLASS_KINDS = {
    "panel": dict(r0=20.0, r=20.0, tint="panel_tint", fe=9.0, band=44.0, depth=50.0, shadow=(26.0, 50.0, -22.0, 0.5)),
    "grp": dict(r0=12.0, r=12.0, tint="bar_tint", fe=3.0, band=15.0, depth=17.0, shadow=(26.0, 50.0, -22.0, 0.5)),
    "hud": dict(r0=14.0, r=14.0, tint=0.44, fe=5.0, band=24.0, depth=28.0, shadow=(26.0, 50.0, -22.0, 0.5)),
    "strip": dict(r0=16.0, r=16.0, tint="bar_tint", fe=5.0, band=28.0, depth=32.0, shadow=(26.0, 50.0, -22.0, 0.5)),
    # menus, sheets and toasts sit over text, so they blur at least this much (px); menus and sheets
    # follow the panels' glass tint (Appearance), a little darker so their text reads over the panels
    "pop": dict(r0=14.0, r=14.0, tint=("panel_tint", 0.36), fe=7.0, band=26.0, depth=30.0, shadow=(28.0, 56.0, -18.0, 0.6), blur=14.0),
    "sheet": dict(r0=20.0, r=20.0, tint=("panel_tint", 0.44), fe=10.0, band=40.0, depth=44.0, shadow=(40.0, 90.0, -20.0, 0.7),
                  blur=20.0),
    "toast": dict(r0=14.0, r=14.0, tint=0.62, fe=5.0, band=18.0, depth=20.0, shadow=(20.0, 40.0, -16.0, 0.5), blur=10.0),
}
apply_corners()
GLASS_MARGIN = 10.0        # how much of the picture around the glass its rim can reflect (px)
GLASS_RIM = 3.0            # width of the reflecting outer rim (px)
GLASS_DISPERSION = 0.12    # blue bends this much more than green at the rim, red this much less
GLASS_REFLECT = 0.8        # strength of the rim reflection


def glass_tint(kind):
    t = GLASS_KINDS[kind]["tint"]
    extra = 0.0
    if isinstance(t, tuple):                    # (appearance key, added on top)
        t, extra = t
    if isinstance(t, str):
        return max(0.0, min(0.95, float(APPEARANCE.get(t, 0)) / 100.0 + extra))
    return float(t)


@functools.lru_cache(maxsize=1)
def _bevel_curve(n=1025):
    """How far sideways (0..1 of the most) a ray looking straight down is bent by a
    glass rim whose cross-section is a superellipse (power 3: between a quarter
    circle and a squircle), from u = 0 (the very rim) to 1 (where the flat top
    starts); refractive index 1.5."""
    u = np.linspace(0.0, 1.0, n)
    hgt = np.clip(1.0 - (1.0 - u) ** 3, 0.0, 1.0) ** (1.0 / 3.0)
    slope = np.gradient(hgt, u)
    ti = np.arctan(slope)
    tt = np.arcsin(np.sin(ti) / 1.5)
    d = (0.3 + hgt) * np.tan(ti - tt)
    d[~np.isfinite(d)] = 0.0
    return (d / d.max()).astype(np.float32)


def _rrect_normal(px, py, hw, hh, r):
    """Outward normal of the rounded rectangle (half sizes hw, hh, radius r) nearest
    to each point (px, py measured from its centre)."""
    qx, qy = np.abs(px) - (hw - r), np.abs(py) - (hh - r)
    ox, oy = np.maximum(qx, 0.0), np.maximum(qy, 0.0)
    out = np.hypot(ox, oy)
    corner = (qx > 0) & (qy > 0)
    inv = 1.0 / np.maximum(out, 1e-6)
    nx = np.where(corner, ox * inv, (qx >= qy).astype(np.float32)) * np.sign(px)
    ny = np.where(corner, oy * inv, (qy > qx).astype(np.float32)) * np.sign(py)
    return nx, ny, qx, qy, out


@functools.lru_cache(maxsize=64)
def _glass_maps(w, h, r, band, depth10, m, sw, sh, rim10):
    """How to bend glass w x h (device pixels, corner radius r) that sits in the
    middle of a buffer padded by m on every side, once that buffer has been shrunk
    to sw x sh for blurring. Within `band` of the rim each shrunk pixel shows the
    picture from up to depth10 / 10 device pixels further in, red, green and blue
    each a little differently. The outer rim10 / 10 pixels of the full-size glass
    also reflect what lies just outside. Returns index arrays, or None."""
    band = int(min(band, w // 2, h // 2))
    if band < 2 or w < 4 or h < 4:
        return None
    W, H = w + 2 * m, h + 2 * m
    fx, fy = sw / float(W), sh / float(H)
    r = float(min(r, w / 2.0, h / 2.0))
    depth = depth10 / 10.0
    rimw = max(1.0, rim10 / 10.0)
    beyond = 1.5 / min(fx, fy)             # shrunk pixels just outside the rim are bent too (the rim stays clean when enlarged)
    xs = ((np.arange(sw) + 0.5) / fx - m).astype(np.float32)     # centres of the shrunk pixels, in device
    ys = ((np.arange(sh) + 0.5) / fy - m).astype(np.float32)     # pixels from the glass's top left corner
    cols_in = (xs > -beyond) & (xs < w + beyond)
    rows_in = (ys > -beyond) & (ys < h + beyond)
    cols_near = cols_in & ((xs < band) | (xs > w - band))
    rows_near = rows_in & ((ys < band) | (ys > h - band))
    j1, i1 = np.meshgrid(np.nonzero(rows_near)[0], np.nonzero(cols_in)[0], indexing="ij")
    j2, i2 = np.meshgrid(np.nonzero(rows_in & ~rows_near)[0], np.nonzero(cols_near)[0], indexing="ij")
    I = np.concatenate([i1.ravel(), i2.ravel()])
    J = np.concatenate([j1.ravel(), j2.ravel()])
    X, Y = xs[I], ys[J]
    px, py = X - w / 2.0, Y - h / 2.0
    nx, ny, qx, qy, out = _rrect_normal(px, py, w / 2.0, h / 2.0, r)
    e = -(out + np.minimum(np.maximum(qx, qy), 0.0) - r)      # distance in from the rim
    keep = (e > -beyond) & (e < band)
    I, J, X, Y, px, py, nx, ny, e = (a[keep] for a in (I, J, X, Y, px, py, nx, ny, e))
    e = np.maximum(e, 0.0)
    u = e / float(band)
    # deeper in, turn the normals as if the corners were rounder, so the bend has no seams
    sx_, sy_ = _rrect_normal(px, py, w / 2.0, h / 2.0, max(r, float(band)))[:2]
    nx, ny = nx * (1.0 - u) + sx_ * u, ny * (1.0 - u) + sy_ * u
    inv = 1.0 / np.maximum(np.hypot(nx, ny), 1e-6)
    nx, ny = nx * inv, ny * inv
    curve = _bevel_curve()
    D = depth * np.interp(u, np.linspace(0.0, 1.0, len(curve)), curve).astype(np.float32)
    here = J.astype(np.int64) * sw + I
    moved = D * min(fx, fy) > 0.02                           # (shrunk pixels)
    split = D * (GLASS_DISPERSION * min(fx, fy)) > 0.08       # where red and blue part from green

    def taps(k, sel):
        """Four neighbours and their weights (out of 256) for bilinear sampling."""
        sx = np.clip(X[sel] - nx[sel] * D[sel] * k, 0.0, w - 0.001)
        sy = np.clip(Y[sel] - ny[sel] * D[sel] * k, 0.0, h - 0.001)
        fxs = np.clip((sx + m) * fx - 0.5, 0.0, sw - 1.001)
        fys = np.clip((sy + m) * fy - 0.5, 0.0, sh - 1.001)
        i0, j0 = fxs.astype(np.int64), fys.astype(np.int64)
        ax, ay = fxs - i0, fys - j0
        i1, j1 = np.minimum(i0 + 1, sw - 1), np.minimum(j0 + 1, sh - 1)
        idx = np.stack([j0 * sw + i0, j0 * sw + i1, j1 * sw + i0, j1 * sw + i1], 1)
        wt = np.rint(np.stack([(1 - ax) * (1 - ay), ax * (1 - ay), (1 - ax) * ay], 1) * 256).astype(np.int64)
        wt = np.concatenate([wt, 256 - wt.sum(1, keepdims=True)], 1)
        return idx, np.clip(wt, 0, 256).astype(np.uint32)

    t_g = taps(1.0, moved)
    t_r = taps(1.0 - GLASS_DISPERSION, split)
    t_b = taps(1.0 + GLASS_DISPERSION, split)
    # the outer rim (full size) reflects the picture just outside, brightest where
    # it faces the light (top left) and, more faintly, the opposite corner
    rb = int(math.ceil(rimw)) + 1
    rows = np.concatenate([np.arange(rb), np.arange(h - rb, h)])
    y1, x1 = np.meshgrid(rows, np.arange(w), indexing="ij")
    cols = np.concatenate([np.arange(rb), np.arange(w - rb, w)])
    y2, x2 = np.meshgrid(np.arange(rb, h - rb), cols, indexing="ij")
    Xr = np.concatenate([x1.ravel(), x2.ravel()])
    Yr = np.concatenate([y1.ravel(), y2.ravel()])
    px, py = Xr + 0.5 - w / 2.0, Yr + 0.5 - h / 2.0
    nx, ny, qx, qy, out = _rrect_normal(px, py, w / 2.0, h / 2.0, r)
    e = -(out + np.minimum(np.maximum(qx, qy), 0.0) - r)
    keep = (e > -1.0) & (e < rimw)
    Xr, Yr, nx, ny, e = (a[keep] for a in (Xr, Yr, nx, ny, e))
    e = np.maximum(e, 0.0)
    reach = e * 3.0 + 1.0 + 0.4 * m
    ri = np.clip(((Xr + 0.5 + nx * reach + m) * fx).astype(np.int64), 0, sw - 1)
    rj = np.clip(((Yr + 0.5 + ny * reach + m) * fy).astype(np.int64), 0, sh - 1)
    facing = nx * -0.62 + ny * -0.78
    light = 0.15 + 0.85 * np.maximum(facing, 0.0) ** 3 + 0.55 * np.maximum(-facing, 0.0) ** 3
    weight = np.rint(light * np.clip(1.0 - e / rimw, 0.0, 1.0) ** 1.5 * GLASS_REFLECT * 256).astype(np.uint16)
    rim = Yr.astype(np.int64) * w + Xr                       # (in the finished w x h glass)
    return here[moved], t_g, here[split], t_r, t_b, rim, rj * sw + ri, weight


def _bilinear(pixels, taps):
    """Premultiplied ARGB pixels sampled between pixels (two 8 bit channels at a time)."""
    idx, wt = taps
    p = pixels[idx]
    rb = ((p & np.uint32(0x00FF00FF)) * wt).sum(1, dtype=np.uint32)
    ag = (((p >> np.uint32(8)) & np.uint32(0x00FF00FF)) * wt).sum(1, dtype=np.uint32)
    return ((rb >> np.uint32(8)) & np.uint32(0x00FF00FF)) | (ag & np.uint32(0xFF00FF00))


def _bend(pixels, here, t_g, split, t_r, t_b):
    """Bend the shrunk glass in place: pixels at `here` take the picture from t_g;
    at `split`, red and blue come from t_r and t_b instead."""
    if HAVE_NUMBA and _GLASS_FAST[0]:
        _nb_glass_bend(pixels, here, t_g[0], t_g[1], split, t_r[0], t_r[1], t_b[0], t_b[1])
        return
    red, blue = _bilinear(pixels, t_r), _bilinear(pixels, t_b)      # read everything before writing
    pixels[here] = _bilinear(pixels, t_g)
    pixels[split] = ((red & np.uint32(0xFFFF0000)) | (pixels[split] & np.uint32(0x0000FF00))
                     | (blue & np.uint32(0x000000FF)))


def _screen_rim(pixels, rim, refl, weight):
    """Screen refl (scaled by weight / 256) over the pixels at rim, in place."""
    if HAVE_NUMBA and _GLASS_FAST[0]:
        _nb_glass_rim(pixels, rim, refl, weight)
        return
    base = pixels[rim].view(np.uint8).reshape(-1, 4).astype(np.uint16)          # B, G, R, A
    f = (refl.view(np.uint8).reshape(-1, 4).astype(np.uint16) * weight[:, None]) >> 8
    o = base + f - (base * f + 127) // 255
    o[:, 3] = base[:, 3]
    np.minimum(o, base[:, 3:4], out=o)                                            # stay premultiplied
    pixels[rim] = o.astype(np.uint8).view(np.uint32).ravel()


# The same two steps compiled (used once _warm_up_glass has compiled them; until then,
# or without Numba, the numpy steps above run, with identical results).
_GLASS_FAST = [False]


@_kernel
def _nb_glass_sample(pixels, idx, wt, n):
    rb = 0
    ag = 0
    for k in range(4):
        p = np.int64(pixels[idx[n, k]])
        wk = np.int64(wt[n, k])
        rb += (p & 0x00FF00FF) * wk
        ag += ((p >> 8) & 0x00FF00FF) * wk
    return ((rb >> 8) & 0x00FF00FF) | (ag & 0xFF00FF00)


@_kernel
def _nb_glass_bend(pixels, here, g_idx, g_wt, split, r_idx, r_wt, b_idx, b_wt):
    ns = split.shape[0]
    red = np.empty(ns, np.int64)
    blue = np.empty(ns, np.int64)
    for n in range(ns):
        red[n] = _nb_glass_sample(pixels, r_idx, r_wt, n)
        blue[n] = _nb_glass_sample(pixels, b_idx, b_wt, n)
    green = np.empty(here.shape[0], np.int64)
    for n in range(here.shape[0]):
        green[n] = _nb_glass_sample(pixels, g_idx, g_wt, n)
    for n in range(here.shape[0]):
        pixels[here[n]] = green[n]
    for n in range(ns):
        pixels[split[n]] = (red[n] & 0xFFFF0000) | (np.int64(pixels[split[n]]) & 0x0000FF00) | (blue[n] & 0x000000FF)


@_kernel
def _nb_glass_rim(pixels, rim, refl, weight):
    for n in range(rim.shape[0]):
        base = np.int64(pixels[rim[n]])
        src = np.int64(refl[n])
        wgt = np.int64(weight[n])
        a = (base >> 24) & 255
        res = base & 0xFF000000
        for sh in (0, 8, 16):
            b = (base >> sh) & 255
            f = (((src >> sh) & 255) * wgt) >> 8
            o = b + f - (b * f + 127) // 255
            if o > a:
                o = a
            res |= o << sh
        pixels[rim[n]] = res


def _warm_up_glass():
    """Compile the glass kernels with exactly the argument types make_glass passes, then
    let make_glass use them (so painting never waits for a compile)."""
    if not HAVE_NUMBA:
        return
    premul = QImage.Format.Format_ARGB32_Premultiplied
    small = QImage(32, 22, premul)
    small.fill(0xFF808080)
    pixels = _pixels(small)
    here, t_g, split, t_r, t_b, rim, s_rim, weight = _glass_maps(24, 14, 4, 6, 50, 4, 32, 22, 30)
    _nb_glass_bend(pixels, here, t_g[0], t_g[1], split, t_r[0], t_r[1], t_b[0], t_b[1])
    _nb_glass_rim(pixels, rim, pixels[s_rim], weight)
    _GLASS_FAST[0] = True


def _pixels(img):
    """The pixels of img (ARGB32 premultiplied, which we own) as a writable uint32 array."""
    return np.frombuffer(img.bits(), np.uint32, img.height() * img.bytesPerLine() // 4)


def _padded_copy(source, rect):
    """source.copy(rect) as ARGB32 premultiplied, with any part outside the source
    filled by repeating its edge pixels (so blurring does not pull in black)."""
    img = source.copy(rect)
    if img.format() != QImage.Format.Format_ARGB32_Premultiplied:
        img = img.convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
    inside = rect.intersected(source.rect())
    if inside == rect or inside.isEmpty():
        return img
    a = _pixels(img).reshape(rect.height(), -1)
    x0, y0 = inside.x() - rect.x(), inside.y() - rect.y()
    x1, y1 = x0 + inside.width(), y0 + inside.height()
    if y0 > 0:
        a[:y0, x0:x1] = a[y0, x0:x1]
    if y1 < rect.height():
        a[y1:, x0:x1] = a[y1 - 1, x0:x1]
    if x0 > 0:
        a[:, :x0] = a[:, x0:x0 + 1]
    if x1 < rect.width():
        a[:, x1:] = a[:, x1 - 1:x1]
    return img


def make_glass(source, rect_dev, kind, dpr):
    """The glass fill for a rounded rectangle: the part of `source` (a QImage)
    under rect_dev (device pixels), softened, bent and split into colours at the
    rim, with the rim reflecting what is around it. Returns a QImage with the
    device pixel ratio set, or None."""
    w, h = int(rect_dev.width()), int(rect_dev.height())
    if w < 2 or h < 2 or source is None or source.isNull():
        return None
    spec = GLASS_KINDS[kind]
    premul = QImage.Format.Format_ARGB32_Premultiplied
    ignore, smooth = Qt.AspectRatioMode.IgnoreAspectRatio, Qt.TransformationMode.SmoothTransformation
    m = int(round(GLASS_MARGIN * dpr))
    W, H = w + 2 * m, h + 2 * m
    img = _padded_copy(source, rect_dev.adjusted(-m, -m, m, m))
    # blur by shrinking (the bend is worked out on the shrunk copy, then the glass part is enlarged)
    blur = max(float(APPEARANCE.get("blur", 3)), spec.get("blur", 0.0)) * dpr
    if blur < 1.0:
        small = img
    elif blur <= 8.0:
        small = img.scaled(max(1, int(round(W / blur))), max(1, int(round(H / blur))), ignore, smooth)
    else:                                # strong blur: shrink, then soften the small copy
        f = blur / 3.0
        small = img.scaled(max(2, int(round(W / f))), max(2, int(round(H / f))), ignore, smooth)
        small = small.convertToFormat(premul)
        sw, sh, bpl = small.width(), small.height(), small.bytesPerLine()
        a = np.frombuffer(small.constBits(), np.uint8, sh * bpl).reshape(sh, bpl)[:, :sw * 4]
        a = gaussian_filter(a.reshape(sh, sw, 4).astype(np.float32), sigma=(1.3, 1.3, 0), mode="nearest")
        a = np.ascontiguousarray(np.clip(a + 0.5, 0, 255).astype(np.uint8))
        small = QImage(a.data, sw, sh, 4 * sw, premul).copy()
    if small.format() != premul:
        small = small.convertToFormat(premul)
    sw, sh = small.width(), small.height()
    refr = float(APPEARANCE.get("refraction", 55)) / 55.0
    maps = _glass_maps(w, h, int(round(spec["r"] * dpr)), int(round(spec["band"] * dpr)),
                       int(round(spec["depth"] * refr * dpr * 10)), m, sw, sh, int(round(GLASS_RIM * dpr * 10)))
    refl = None
    if maps is not None:
        here, t_g, split, t_r, t_b, rim, s_rim, weight = maps
        pixels = _pixels(small)
        refl = pixels[s_rim]                         # the reflection is read before the bend
        _bend(pixels, here, t_g, split, t_r, t_b)
    out = QImage(w, h, premul)
    p = QPainter(out)
    p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    fx, fy = sw / float(W), sh / float(H)
    p.drawImage(QRectF(0.0, 0.0, w, h), small, QRectF(m * fx, m * fy, w * fx, h * fy))
    p.end()
    if refl is not None and len(rim):                # screen the reflection over the outer rim
        _screen_rim(_pixels(out), rim, refl, weight)
    out.setDevicePixelRatio(dpr)
    return out


def paint_tint(p, rect, r, alpha, fe, color=SMOKE):
    """A smoke tint that is full strength in the middle and fades out toward the rim."""
    if alpha <= 0.001:
        return
    n = 4
    a = 1.0 - (1.0 - min(alpha, 0.98)) ** (1.0 / n)
    col = rgba(color[0], color[1], color[2], a)
    for i in range(n):
        inset = fe * (0.5 + i / float(n - 1))
        rr = rect.adjusted(inset, inset, -inset, -inset)
        if rr.width() <= 1 or rr.height() <= 1:
            break
        p.fillPath(rounded(rr, max(0.0, r - inset)), col)


@functools.lru_cache(maxsize=48)
def _tint_image(w, h, dpr, r, fe, alpha1000):
    """The smoke tint on its own (it does not depend on the picture), w x h device pixels."""
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.setDevicePixelRatio(dpr)
    img.fill(Qt.GlobalColor.transparent)
    q = QPainter(img)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    paint_tint(q, QRectF(0.0, 0.0, w / dpr, h / dpr), r, alpha1000 / 1000.0, fe)
    q.end()
    return img


@functools.lru_cache(maxsize=48)
def _shape_mask(w, h, dpr, r, rw, rh):
    """An opaque rounded rectangle rw x rh (logical) on a clear w x h image (device pixels)."""
    img = QImage(w, h, QImage.Format.Format_ARGB32_Premultiplied)
    img.setDevicePixelRatio(dpr)
    img.fill(Qt.GlobalColor.transparent)
    q = QPainter(img)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.fillPath(rounded(QRectF(0.0, 0.0, rw, rh), r), QColor(0, 0, 0, 255))
    q.end()
    return img


@functools.lru_cache(maxsize=96)
def _shadow_image(w, h, r, blur, spread, alpha100):
    """A blurred rounded-rectangle shadow (quarter resolution), padded by `blur`."""
    s = 0.25
    pad = blur
    W, H = max(2, int((w + 2 * pad) * s) + 2), max(2, int((h + 2 * pad) * s) + 2)
    img = QImage(W, H, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.scale(s, s)
    body = QRectF(pad - spread, pad - spread, w + 2 * spread, h + 2 * spread)
    if body.width() > 1 and body.height() > 1:
        p.fillPath(rounded(body, max(0.0, r + spread)), QColor(0, 0, 0, 255))
    p.end()
    a = np.frombuffer(img.constBits(), np.uint8, W * H * 4).reshape(H, W, 4)[:, :, 3].astype(np.float32)
    a = gaussian_filter(a, sigma=max(0.5, blur * s / 2.0)) * (alpha100 / 100.0)
    out = np.zeros((H, W, 4), np.uint8)
    out[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)          # black, premultiplied: only alpha
    res = QImage(out.data, W, H, 4 * W, QImage.Format.Format_ARGB32_Premultiplied).copy()
    return res


@functools.lru_cache(maxsize=64)
def _shadow_cutout(w, h, r, blur, spread, dy, alpha100, dpr100):
    """The shadow of a w x h rounded rectangle at device resolution, with the
    rectangle itself cut out. It covers the rectangle grown by `blur` and moved
    down by `dy`, like the target in paint_shadow."""
    dpr = dpr100 / 100.0
    s = 0.25
    W, H = w + 2 * blur, h + 2 * blur
    wq, hq = max(2, int(math.ceil(W * s))), max(2, int(math.ceil(H * s)))
    small = QImage(wq, hq, QImage.Format.Format_ARGB32_Premultiplied)
    small.fill(Qt.GlobalColor.transparent)
    q = QPainter(small)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.scale(s, s)
    body = QRectF(blur - spread, blur - spread, w + 2 * spread, h + 2 * spread)
    if body.width() > 1 and body.height() > 1:
        q.fillPath(rounded(body, max(0.0, r + spread)), QColor(0, 0, 0, 255))
    q.end()
    a = np.frombuffer(small.constBits(), np.uint8, wq * hq * 4).reshape(hq, wq, 4)[:, :, 3].astype(np.float32)
    a = gaussian_filter(a, sigma=max(0.5, blur * s / 2.0)) * (alpha100 / 100.0)
    out = np.zeros((hq, wq, 4), np.uint8)
    out[:, :, 3] = np.clip(a, 0, 255).astype(np.uint8)          # black, premultiplied: only alpha
    small = QImage(out.data, wq, hq, 4 * wq, QImage.Format.Format_ARGB32_Premultiplied).copy()
    dw, dh = max(1, int(round(W * dpr))), max(1, int(round(H * dpr)))
    img = QImage(dw, dh, QImage.Format.Format_ARGB32_Premultiplied)
    img.fill(Qt.GlobalColor.transparent)
    q = QPainter(img)
    q.setRenderHint(QPainter.RenderHint.Antialiasing)
    q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    q.scale(dw / float(W), dh / float(H))
    q.drawImage(QRectF(0.0, 0.0, wq / s, hq / s), small)
    q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationOut)
    q.fillPath(rounded(QRectF(blur, blur - dy, w, h).adjusted(0.5, 0.5, -0.5, -0.5), r), QColor(0, 0, 0, 255))
    q.end()
    return img


def _shadow_reach(r, shadow):
    """How far from a corner the corner still changes the shadow (logical px)."""
    dy, blur, spread, _alpha = shadow
    return int(math.ceil(max(r, r + spread, 0.0) + 1.5 * blur + abs(dy) + 2.0))


def shadow_area(rect, shadow):
    """The whole-pixel rectangle a paint_shadow() call can touch."""
    dy, blur, _spread, _alpha = shadow
    return QRectF(rect).adjusted(-blur - 2.0, -blur + min(0.0, dy) - 2.0, blur + 2.0,
                                 blur + max(0.0, dy) + 2.0).toAlignedRect()


def paint_shadow(p, rect, r, shadow, exclude=True):
    """One soft drop shadow under rect, like CSS box-shadow: 0 dy blur spread.
    The shadow is cut out where rect is. It is drawn from a cached picture at
    device resolution: whole for small rectangles, and for large ones as a frame
    of pieces around the shape (the middle of each side stretched), so a new
    size costs nothing and the empty inside is never touched."""
    dy, blur, spread, alpha = shadow
    w, h = int(round(rect.width())), int(round(rect.height()))
    if w < 2 or h < 2 or alpha <= 0 or w + 2 * spread <= 1 or h + 2 * spread <= 1:
        return                                          # (a negative spread can swallow a small shape whole)
    t = p.worldTransform()
    if not exclude or not t.isAffine() or t.m11() != 1.0 or t.m22() != 1.0 or t.m12() != 0.0 or t.m21() != 0.0:
        _paint_shadow_scaled(p, rect, r, shadow, exclude)
        return
    try:
        dpr = max(1.0, float(p.device().devicePixelRatio()))
    except Exception:
        dpr = 1.0
    key = (int(r), int(blur), int(spread), int(round(dy)), int(round(alpha * 100)), int(round(dpr * 100)))
    x, y = rect.x() + t.dx(), rect.y() + t.dy()
    X0, X3 = int(round((x - blur) * dpr)), int(round((x + rect.width() + blur) * dpr))
    Y0, Y3 = int(round((y - blur + dy) * dpr)), int(round((y + rect.height() + blur + dy) * dpr))
    c = _shadow_reach(r, shadow)
    pieces = []
    if w > 2 * c + 8 and h > 2 * c + 8 and blur - dy >= 2:
        ref = 2 * c + 4
        img = _shadow_cutout(ref, ref, *key)
        SW, SH = img.width(), img.height()

        def sx(v):
            return int(round(v * dpr))

        bx0, bx1 = blur, blur + ref                     # where the shape is in the picture (logical)
        by0, by1 = blur - dy, blur - dy + ref

        def col(v0, v1):                                # source span -> (dest start, dest end, src start, src end)
            a, b = sx(v0), sx(v1)
            da = X0 + a if v0 <= bx0 + c else X3 - (SW - a)
            db = X0 + b if v1 <= bx0 + c else X3 - (SW - b)
            return da, db, a, b

        def row(v0, v1):
            a, b = sx(v0), sx(v1)
            da = Y0 + a if v0 <= by0 + c else Y3 - (SH - a)
            db = Y0 + b if v1 <= by0 + c else Y3 - (SH - b)
            return da, db, a, b

        e = max(float(r), 1.0)                          # (plus the rim pixel the cut-out leaves half covered)
        cols = (col(0, bx0 + c), col(bx0 + c, bx1 - c), col(bx1 - c, ref + 2 * blur))
        for rr in (row(0, by0 + e), row(by1 - e, ref + 2 * blur)):           # above and below the shape
            for cc in cols:
                pieces.append((cc[0], rr[0], cc[1], rr[1], cc[2], rr[2], cc[3], rr[3]))
        for cc in (col(0, bx0 + 1), col(bx1 - 1, ref + 2 * blur)):          # left and right of it
            for rr in (row(by0 + e, by0 + c), row(by0 + c, by1 - c), row(by1 - c, by1 - e)):
                pieces.append((cc[0], rr[0], cc[1], rr[1], cc[2], rr[2], cc[3], rr[3]))
    if not pieces:
        img = _shadow_cutout(w, h, *key)
        pieces.append((X0, Y0, X0 + img.width(), Y0 + img.height(), 0, 0, img.width(), img.height()))
    p.save()
    p.setWorldTransform(QTransform())
    p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, False)
    for dx0, dy0, dx1, dy1, sx0, sy0, sx1, sy1 in pieces:
        if dx1 > dx0 and dy1 > dy0 and sx1 > sx0 and sy1 > sy0:
            p.drawImage(QRectF(dx0 / dpr, dy0 / dpr, (dx1 - dx0) / dpr, (dy1 - dy0) / dpr), img,
                        QRectF(sx0, sy0, sx1 - sx0, sy1 - sy0))
    p.restore()


def _paint_shadow_scaled(p, rect, r, shadow, exclude=True):
    """paint_shadow for a painter that is scaled or rotated (or with nothing cut out)."""
    dy, blur, spread, alpha = shadow
    w, h = int(round(rect.width())), int(round(rect.height()))
    img = _shadow_image(w, h, int(r), int(blur), int(spread), int(round(alpha * 100)))
    target = QRectF(rect.x() - blur, rect.y() - blur + dy, w + 2 * blur, h + 2 * blur)
    p.save()
    if exclude:
        clip = QPainterPath()
        clip.setFillRule(Qt.FillRule.OddEvenFill)
        clip.addRect(target.adjusted(-2, -2, 2, 2))
        clip.addPath(rounded(rect.adjusted(0.5, 0.5, -0.5, -0.5), r))
        p.setClipPath(clip, Qt.ClipOperation.IntersectClip)
    p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
    p.drawImage(target, img)
    p.restore()


def paint_small_shadow(p, path, dy=1.0, alpha=0.4, spread=1.0, steps=2):
    """A cheap small shadow for buttons and knobs: a few offset fills."""
    for i in range(steps, 0, -1):
        p.save()
        p.translate(0, dy * i / steps + 0.0)
        p.fillPath(path, black(alpha / (steps + 1.0)))
        p.restore()


class StaticSource:
    """A glass source made from a still picture of the window (for menus and sheets)."""

    def __init__(self, image, origin_widget, offset=None):
        self.image = image                       # QImage, device pixels, with its pixel ratio set
        self.origin = origin_widget              # coordinates are taken in this widget ...
        self.offset = offset or QPoint(0, 0)     # ... and this point of it is the image's (0, 0)
        self._version = id(image)

    def version(self):
        return self._version

    def scene(self):
        return self.image


class GlassMixin:
    """Paints a glass body. The widget sets self.glass_kind and, unless it sits
    directly on the canvas, self.glass_source (a StaticSource)."""

    glass_kind = "panel"
    glass_source = None

    def _glass_host(self):
        if self.glass_source is not None:
            return self.glass_source
        win = self.window()
        return getattr(win, "canvas", None)

    def paint_glass(self, p, rect, kind=None, tint=None):
        kind = kind or self.glass_kind
        spec = GLASS_KINDS[kind]
        host = self._glass_host()
        path = rounded(rect, spec["r"])
        alpha = glass_tint(kind) if tint is None else tint
        img = None
        if host is not None:
            dpr = max(1.0, self.devicePixelRatioF())
            origin = getattr(host, "origin", None) or self.window()
            top_left = self.mapTo(origin, rect.topLeft().toPoint()) if origin is not self else rect.topLeft().toPoint()
            top_left -= getattr(host, "offset", QPoint(0, 0))
            dev = QRect(int(round(top_left.x() * dpr)), int(round(top_left.y() * dpr)),
                        int(round(rect.width() * dpr)), int(round(rect.height() * dpr)))
            key = (host.version(), dev.x(), dev.y(), dev.width(), dev.height(), kind, APPEARANCE_VERSION[0],
                   round(alpha, 4))
            if getattr(self, "_glass_key", None) != key:
                img = make_glass(host.scene(), dev, kind, dpr)
                if img is not None:              # the tint and the rounded shape are baked in: one plain copy per paint
                    q = QPainter(img)
                    q.drawImage(0, 0, _tint_image(img.width(), img.height(), dpr, spec["r"], spec["fe"],
                                                  int(round(alpha * 1000))))
                    q.setCompositionMode(QPainter.CompositionMode.CompositionMode_DestinationIn)
                    q.drawImage(0, 0, _shape_mask(img.width(), img.height(), dpr, spec["r"],
                                                  rect.width(), rect.height()))
                    q.end()
                self._glass_img = img
                self._glass_key = key
            img = self._glass_img
        if img is not None:
            p.drawImage(rect.topLeft(), img)
        else:
            p.fillPath(path, rgba(30, 30, 34, 0.9))
            paint_tint(p, rect, spec["r"], alpha, spec["fe"])
        return path


class GlassPanel(GlassMixin, QFrame):
    """A floating glass surface: the side panels, the top bar groups, the filmstrip."""

    def __init__(self, kind="panel", parent=None):
        super().__init__(parent)
        self.glass_kind = kind
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    def glass_rect(self):
        return QRectF(self.rect())

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_glass(p, self.glass_rect())
        p.end()


# ---------------------------------------------------------------------
# Small reusable widgets
# ---------------------------------------------------------------------

_KEYBOARD_FOCUS = [False]                # did the focus last move by keyboard (not by a click)?


def note_focus_change(_old, _new):
    """Connected to QApplication.focusChanged: a focus change while a mouse button is down came from a click."""
    _KEYBOARD_FOCUS[0] = QApplication.mouseButtons() == Qt.MouseButton.NoButton


def focus_visible(widget):
    """Focus rings show for keyboard focus only, never after a click."""
    return _KEYBOARD_FOCUS[0] and widget.hasFocus()


class SLabel(QLabel):
    """A label for glass: plain text with a faint 1 px shadow so it reads over
    bright parts of the picture. Style: 'text', 'muted', 'note', 'cap', 'title',
    'hud', 'dim', 'mono'."""

    STYLES = {
        "text": (13.0, None, TEXT, 0.4),
        "muted": (12.0, None, MUTED, 0.4),
        "note": (12.0, None, MUTED, 0.35),
        "cap": (13.0, 500, TEXT, 0.4),
        "title": (14.0, 500, TEXT, 0.4),
        "h1": (16.0, 500, TEXT, 0.4),
        "hud": (13.0, 500, "#ffffff", 0.6),
        "hudb": (13.0, 500, "#ffffff", 0.6),
        "dim": (12.0, 400, "#bdffffff", 0.6),          # Qt reads 8 hex digits as #AARRGGBB
        "app": (13.0, 500, "#b3ffffff", 0.6),
        "mono": (12.0, None, MUTED, 0.35),
        "accent": (12.0, 500, None, 0.6),
    }

    def __init__(self, text="", style="text", wrap=None, parent=None):
        super().__init__(text, parent)
        self._style = style
        size, weight, colour, shadow = self.STYLES[style]
        self.setFont(ui_font(size, weight, mono=style == "mono"))
        self._colour = colour
        self._shadow = shadow
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(style in ("note", "muted") if wrap is None else wrap)
        self.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Preferred)
        if style == "note":
            self.setContentsMargins(0, 2, 0, 4)
        self.hide_when_empty = False
        self.keep_colour = False             # True: stays readable inside a disabled row (it explains why)

    def setText(self, text):
        super().setText(text)
        if self.hide_when_empty:
            self.setVisible(bool(text))

    def set_colour(self, colour):
        self._colour = colour
        self.update()

    def colour(self):
        if self._colour is None:
            return accent()
        c = QColor(self._colour)
        if not self.isEnabled() and not self.keep_colour:
            c.setAlphaF(c.alphaF() * 0.45)
        return c

    def paintEvent(self, _event):
        text = self.text()
        if not text:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        r = QRectF(self.contentsRect())
        flags = int(self.alignment())
        if self.wordWrap():
            flags |= int(Qt.TextFlag.TextWordWrap)
        elif not (self.alignment() & Qt.AlignmentFlag.AlignRight) and "\n" not in text:
            key = (text, r.width(), self.font().key())           # labels repaint on every frame of a drag
            memo = getattr(self, "_elided", None)
            if memo is None or memo[0] != key:
                memo = (key, QFontMetricsF(self.font()).elidedText(text, Qt.TextElideMode.ElideRight, r.width()))
                self._elided = memo
            text = memo[1]
        if self._style == "mono":
            flags |= int(Qt.TextFlag.TextExpandTabs)
        p.setFont(self.font())
        if self._shadow:
            p.setPen(black(self._shadow))
            p.drawText(r.translated(0, 1), flags, text)
        p.setPen(self.colour())
        p.drawText(r, flags, text)
        p.end()


class PressMixin:
    """Press feedback: shrink a touch on press and ease back on release (with
    Lively motion: squash and wobble back)."""

    press_scale = (0.84, 0.84)
    calm_press = 0.97

    def _init_press(self):
        self._sd = SpringDriver(self.update)
        self._sx = self._sd.spring(1.0, 440, 13, 0.001)
        self._sy = self._sd.spring(1.0, 440, 13, 0.001)
        self._hover = False

    def _press(self, down):
        if down:
            sx, sy = self.press_scale if motion_lively() else (self.calm_press, self.calm_press)
            self._sx.set(sx, 2600, 95)
            self._sy.set(sy, 2600, 95)
        else:
            self._sx.set(1.0, 440, 13)
            self._sy.set(1.0, 440, 13)
        self._sd.kick()

    def _apply_press(self, p, rect):
        sx, sy = self._sx.x, self._sy.x
        if abs(sx - 1) > 1e-3 or abs(sy - 1) > 1e-3:
            c = rect.center()
            p.translate(c)
            p.scale(sx, sy)
            p.translate(-c)


class GlassButton(PressMixin, QAbstractButton):
    """Every push button. kind: 'tb' (top bar), 'btn' (raised), 'flat', 'pri'
    (accent), 'ib' (small icon button), 'cap' / 'capx' (window caption), 'pre'
    (preset list), 'seg' is drawn by SegmentedControl instead."""

    def __init__(self, text="", icon=None, kind="btn", tip="", checkable=False, parent=None):
        super().__init__(parent)
        self.kind = kind
        self._icon = icon
        self.idle = False                   # 'ib' only: dimmed while there is nothing to do
        self.setText(text)
        self.setCheckable(checkable)
        if tip:
            self.setToolTip(tip)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMouseTracking(True)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.press_scale = {"btn": (0.95, 0.88), "pri": (0.975, 0.9), "pre": (0.94, 0.94),
                            "flat": (0.95, 0.88)}.get(kind, (0.84, 0.84))
        self._init_press()
        size = 13.0 if kind in ("pri", "app", "tb", "btn", "flat", "pre") else 12.0
        self.setFont(ui_font(size, 500))
        self.icon_size = None               # overrides the kind's icon size
        self.pressed.connect(lambda: self._press(True))
        self.released.connect(lambda: self._press(False))
        self.label_visible = True
        self.updateGeometry()

    def set_icon(self, name):
        self._icon = name
        self.updateGeometry()
        self.update()

    def set_idle(self, idle):
        if self.idle != bool(idle):
            self.idle = bool(idle)
            self.update()

    def set_label_visible(self, on):
        if self.label_visible != bool(on):
            self.label_visible = bool(on)
            self.updateGeometry()
            self.update()

    def _metrics(self):
        h, pad, icon = self._kind_metrics()
        return h, pad, (self.icon_size or icon)

    def _kind_metrics(self):
        k = self.kind
        if k in ("tb", "app"):
            return 32, 8, 16
        if k == "ib":
            return 24, 0, 13
        if k in ("cap", "capx"):
            return 32, 0, 10
        if k == "pri":
            return 36, 14, 16
        if k == "pre":
            return 30, 10, 14
        return 28, 11, 14

    def sizeHint(self):
        h, pad, icon = self._metrics()
        if self.kind in ("cap", "capx"):
            return QSize(46, 32)
        if self.kind == "ib":
            return QSize(24, 24)
        fm = QFontMetricsF(self.font())
        text = self.text() if self.label_visible else ""
        if self.kind == "tb":
            if not text:
                return QSize(32 if self._icon else 26, h)
            if not self._icon and len(text) <= 1:
                return QSize(26, h)
        w = pad * 2
        if self._icon:
            w += icon
        if text:
            w += fm.horizontalAdvance(text) + (6 if self._icon else 0)
        return QSize(int(math.ceil(w)), h)

    def minimumSizeHint(self):
        if self.kind in ("btn", "flat", "pre"):
            return QSize(28, self._metrics()[0])
        return self.sizeHint()

    def enterEvent(self, e):
        self._hover = True
        self.update()
        super().enterEvent(e)

    def leaveEvent(self, e):
        self._hover = False
        self.update()
        super().leaveEvent(e)

    def _paint_body(self, p, body, radius, state):
        """Everything under the label and icon. Returns (label colour, text shadow, opacity for the label)."""
        on, enabled, hover, down = state
        k = self.kind
        path = rounded(body, radius)
        fg = QColor("#ffffff")
        shadow_text = 0.0
        opacity = 1.0
        if k == "app":
            shadow_text = 0.6
            if hover or down:
                p.fillPath(path, white(0.14))
        elif k == "tb":
            shadow_text = 0.6
            if on:
                paint_small_shadow(p, path, 2.0, 0.4)
                g = QLinearGradient(body.topLeft(), body.bottomLeft())
                g.setColorAt(0, white(0.36))
                g.setColorAt(1, white(0.18))
                p.fillPath(path, QBrush(g))
            elif hover:
                p.fillPath(path, white(0.14))
        elif k == "btn":
            fg = QColor("#f4f4f6")
            if enabled:
                paint_small_shadow(p, path, 1.0, 0.4)
            g = QLinearGradient(body.topLeft(), body.bottomLeft())
            hi = 0.22 if hover else 0.15
            g.setColorAt(0, white(hi if enabled else 0.08))
            g.setColorAt(1, white(hi - 0.08 if enabled else 0.04))
            p.fillPath(path, QBrush(g))
            if on:
                p.fillPath(path, accent(0.35))
            p.save()
            p.setClipPath(path)
            p.setPen(QPen(white(0.14 if not down else 0.0), 1.0))
            p.drawLine(QPointF(body.x() + radius, body.y() + 0.5), QPointF(body.right() - radius, body.y() + 0.5))
            p.restore()
        elif k == "flat":
            fg = QColor("#ffffff" if hover else MUTED)
            if on:
                p.fillPath(path, white(0.14))
            elif hover:
                p.fillPath(path, white(0.09))
        elif k == "pri" and not enabled:
            # a primary that cannot act drops its colour: it reads as unavailable, not as a faded call to action
            fg = QColor(255, 255, 255, 107)
            g = QLinearGradient(body.topLeft(), body.bottomLeft())
            g.setColorAt(0, white(0.08))
            g.setColorAt(1, white(0.04))
            p.fillPath(path, QBrush(g))
        elif k == "pri":
            # the accent, raised by one neutral shadow and a faint top light: no coloured glow, no gloss
            fg = QColor("#06131c")
            a = accent()
            if enabled and not down:
                paint_small_shadow(p, path, 1.5, 0.45)
            if hover:
                a = a.lighter(106)
            p.fillPath(path, a)
            g = QLinearGradient(body.topLeft(), body.bottomLeft())
            g.setColorAt(0, white(0.10))
            g.setColorAt(1, black(0.06))
            p.fillPath(path, QBrush(g))
            p.save()
            p.setClipPath(path)
            p.setPen(QPen(white(0.22 if not down else 0.0), 1.0))
            p.drawLine(QPointF(body.x() + radius, body.y() + 0.5), QPointF(body.right() - radius, body.y() + 0.5))
            p.restore()
        elif k == "ib":
            fg = QColor("#ffffff" if hover or on else MUTED)
            if on:
                p.fillPath(path, white(0.16))
            elif hover:
                p.fillPath(path, white(0.12))
            if self.idle and not hover:
                opacity = 0.34
        elif k in ("cap", "capx"):
            shadow_text = 0.7
            if hover:
                p.fillRect(body, QColor("#c42b1c") if k == "capx" else white(0.14))
        elif k == "pre":
            fg = QColor("#ffffff" if on else TEXT)
            if on:
                paint_small_shadow(p, path, 2.0, 0.4)
                g = QLinearGradient(body.topLeft(), body.bottomLeft())
                g.setColorAt(0, white(0.22))
                g.setColorAt(1, white(0.12))
                p.fillPath(path, QBrush(g))
            elif hover:
                p.fillPath(path, white(0.08))
        return fg, shadow_text, opacity

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        k = self.kind
        r = QRectF(self.rect())
        h, pad, isz = self._metrics()
        body = QRectF(r.x(), (r.height() - h) / 2.0, r.width(), h) if k not in ("cap", "capx") else r
        on = self.isChecked()
        enabled = self.isEnabled()
        hover = self._hover and enabled
        down = self.isDown()
        radius = rad({"tb": 8.0, "app": 8.0, "ib": 6.0, "pri": 10.0, "pre": 8.0, "cap": 0.0, "capx": 0.0}.get(k, 8.0))
        state = (on, enabled, hover, down)
        if abs(self._sx.x - 1) > 1e-3 or abs(self._sy.x - 1) > 1e-3:
            self._apply_press(p, body)                   # squashing: draw it as it is now
            fg, shadow_text, opacity = self._paint_body(p, body, radius, state)
        else:                                            # at rest: the body comes from a picture made once
            dpr = max(1.0, self.devicePixelRatioF())     # per look (the glass under it repaints far more often)
            key = (self.width(), self.height(), dpr, state, self.idle, accent().rgba(), APPEARANCE_VERSION[0])
            cached = getattr(self, "_body_cache", None)
            if cached is None or cached[0] != key:
                pix = QPixmap(max(1, int(math.ceil(self.width() * dpr))), max(1, int(math.ceil(self.height() * dpr))))
                pix.setDevicePixelRatio(dpr)
                pix.fill(Qt.GlobalColor.transparent)
                q = QPainter(pix)
                q.setRenderHint(QPainter.RenderHint.Antialiasing)
                fg, shadow_text, opacity = self._paint_body(q, body, radius, state)
                q.end()
                cached = (key, pix, QColor(fg), shadow_text, opacity)
                self._body_cache = cached
            p.drawPixmap(0, 0, cached[1])
            fg, shadow_text, opacity = QColor(cached[2]), cached[3], cached[4]
        if opacity < 1.0:
            p.setOpacity(opacity)
        if not enabled and k not in ("pri",):
            fg.setAlphaF(0.42)
        text = self.text() if self.label_visible else ""
        if k in ("cap", "capx"):
            self._paint_caption(p, body, fg)
        else:
            fkey = self.font().key()
            m = getattr(self, "_tw_memo", None)
            if m is None or m[0] != (text, fkey):
                fm = QFontMetricsF(self.font())
                m = ((text, fkey), fm, fm.horizontalAdvance(text) if text else 0.0)
                self._tw_memo = m
            fm, tw = m[1], m[2]
            iw = isz if self._icon else 0.0
            gap = 6.0 if (text and self._icon) else 0.0
            if k == "pre":
                x = body.x() + pad
            else:
                x = body.x() + (body.width() - (tw + iw + gap)) / 2.0
            if self._icon:
                draw_icon(p, self._icon, QRectF(x, body.center().y() - iw / 2.0, iw, iw), fg,
                          shadow=k in ("tb", "app"))
                x += iw + gap
            if text:
                if k == "pre" and on:
                    p.setFont(ui_font(13.0, 500))
                else:
                    p.setFont(self.font())
                tr = QRectF(x, body.y(), body.right() - x - (pad if k == "pre" else 0), body.height())
                al = Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft
                shown = fm.elidedText(text, Qt.TextElideMode.ElideRight, max(10.0, tr.width() + 1))
                draw_text(p, tr, int(al), shown, fg, shadow_text or (0.4 if k in ("btn", "flat", "pre") else 0))
        if focus_visible(self) and k not in ("cap", "capx"):
            p.setOpacity(1.0)
            if k == "pri" and enabled:           # an accent ring would vanish into the accent fill
                p.setPen(QPen(QColor("#ffffff"), 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(rounded(body.adjusted(2, 2, -2, -2), max(1.0, radius - 1.5)))
            else:
                p.setPen(QPen(accent(), 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(rounded(body.adjusted(1, 1, -1, -1), radius))
        p.end()

    def _paint_caption(self, p, r, fg):
        """Windows caption glyphs: 10 px, 1 px lines."""
        dpr = max(1.0, self.devicePixelRatioF())
        c = r.center()
        s = 5.0
        pen = QPen(black(0.55), 1.0 / dpr * max(1.0, round(dpr)))
        p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
        for off, col in ((1.0, black(0.55)), (0.0, fg)):
            pen.setColor(col)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            cx, cy = c.x(), c.y() + off
            if self._icon == "min":
                p.drawLine(QPointF(cx - s, cy), QPointF(cx + s, cy))
            elif self._icon == "max":
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.drawRoundedRect(QRectF(cx - s + 0.5, cy - s + 0.5, 2 * s - 1, 2 * s - 1), 1.5, 1.5)
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            elif self._icon == "restore":
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.drawRoundedRect(QRectF(cx - s + 0.5, cy - s + 2.5, 2 * s - 3, 2 * s - 3), 1.2, 1.2)
                p.drawLine(QPointF(cx - s + 2.5, cy - s + 0.5), QPointF(cx + s - 1.5, cy - s + 0.5))
                p.drawLine(QPointF(cx + s - 0.5, cy - s + 1.5), QPointF(cx + s - 0.5, cy + s - 2.5))
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            else:
                p.setRenderHint(QPainter.RenderHint.Antialiasing, True)
                p.drawLine(QPointF(cx - s, cy - s), QPointF(cx + s, cy + s))
                p.drawLine(QPointF(cx + s, cy - s), QPointF(cx - s, cy + s))
                p.setRenderHint(QPainter.RenderHint.Antialiasing, False)


class Switch(PressMixin, QAbstractButton):
    """An on/off switch whose knob lands like a drop of water. small=True is the
    neutral 26 x 15 switch that turns a Develop section on and off."""

    def __init__(self, checked=False, parent=None, small=False):
        super().__init__(parent)
        self.small = small
        self.setCheckable(True)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._init_press()
        self._drv = SpringDriver(self.update, on_step=self._step_blob)
        self._pos = self._drv.spring(1.0 if checked else 0.0, 300, 20, 0.002)
        self._blob = 1.0                         # 0..1 progress of the landing wobble
        self.setChecked(bool(checked))
        self._pos.snap(1.0 if checked else 0.0)
        w, h = (26, 15) if small else (36, 20)
        self.setFixedSize(w, h)
        self.pressed.connect(lambda: self.update())
        self.released.connect(lambda: self.update())

    def sizeHint(self):
        return QSize(26, 15) if self.small else QSize(36, 20)

    # Qt does not call checkStateSet() for a click (only for setChecked() from code),
    # so a click moves the knob from nextCheckState() and code moves it from checkStateSet().
    def nextCheckState(self):
        super().nextCheckState()
        self._move_knob(animate=True)

    def checkStateSet(self):
        super().checkStateSet()
        self._move_knob(animate=False)

    def _move_knob(self, animate):
        target = 1.0 if self.isChecked() else 0.0
        if animate and motion_on():
            self._pos.set(target)
            self._blob = 0.0 if motion_lively() else 1.0
            self._drv.hold = self._blob_running
            self._drv.kick()
        else:
            self._drv.stop()
            self._pos.snap(target)
            self._blob = 1.0
            self.update()

    def _blob_running(self):
        return self._blob < 1.0

    def _step_blob(self, dt):
        if self._blob < 1.0:
            self._blob = min(1.0, self._blob + dt / 0.6)

    def paintEvent(self, _event):
        if self._drv.running() or self._blob < 1.0:
            p = QPainter(self)                           # moving: draw each frame as it is
            self._paint(p)
            p.resetTransform()
            p.setOpacity(1.0)
            self._paint_focus(p)
            p.end()
            return
        dpr = max(1.0, self.devicePixelRatioF())         # at rest: one picture per look, reused while the
        key = (self.width(), self.height(), dpr, self._pos.x, self.isDown(), self.isChecked(),   # glass under
               self.isEnabled(), self.small, accent().rgba(), APPEARANCE_VERSION[0])            # it repaints
        cached = getattr(self, "_cache", None)
        if cached is None or cached[0] != key:
            pix = QPixmap(max(1, int(math.ceil(self.width() * dpr))), max(1, int(math.ceil(self.height() * dpr))))
            pix.setDevicePixelRatio(dpr)
            pix.fill(Qt.GlobalColor.transparent)
            q = QPainter(pix)
            self._paint(q)
            q.end()
            cached = (key, pix)
            self._cache = cached
        p = QPainter(self)
        p.drawPixmap(0, 0, cached[1])
        self._paint_focus(p)
        p.end()

    def _paint(self, p):
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = float(self.width()), float(self.height())
        track = QRectF(0, 0, W, H)
        path = rounded(track, H / 2.0)
        t = min(1.2, max(-0.2, self._pos.x))
        tf = min(1.0, max(0.0, t))
        enabled = self.isEnabled()
        off_col = black(0.42)
        on_col = white(0.46) if self.small else accent()
        col = QColor(
            int(off_col.red() + (on_col.red() - off_col.red()) * tf),
            int(off_col.green() + (on_col.green() - off_col.green()) * tf),
            int(off_col.blue() + (on_col.blue() - off_col.blue()) * tf))
        col.setAlphaF(off_col.alphaF() + (on_col.alphaF() - off_col.alphaF()) * tf)
        if not enabled:
            p.setOpacity(0.45)
        p.fillPath(path, col)
        p.save()
        p.setClipPath(path)
        p.setPen(QPen(black(0.45 - 0.2 * tf), 2.0))
        p.drawLine(QPointF(H / 2, 0.6), QPointF(W - H / 2, 0.6))
        p.restore()
        k = H - 4.0
        down = self.isDown()
        kw = k + (4.0 if not self.small else 2.0) * (1.0 if down else 0.0)
        travel = W - 4.0 - kw
        x = 2.0 + travel * t
        if down and self.isChecked():
            x = 2.0 + travel * t
        sx, sy = jello_scale(self._blob) if self._blob < 1.0 and motion_lively() else (1.0, 1.0)
        kr = QRectF(x, 2.0, kw, k)
        c = kr.center()
        p.translate(c)
        p.scale(sx, sy)
        p.translate(-c)
        knob = rounded(kr, k / 2.0)
        paint_small_shadow(p, knob, 1.0, 0.6)
        p.fillPath(knob, QColor("#f6f6f8"))

    def _paint_focus(self, p):
        """Keyboard focus: a ring just inside the track, white on the accent switch (an accent ring would
        vanish into an 'on' track) and accent on the neutral section switch."""
        if focus_visible(self):
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            H = float(self.height())
            p.setPen(QPen(accent() if self.small else QColor("#ffffff"), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(QRectF(0.75, 0.75, self.width() - 1.5, H - 1.5), H / 2.0 - 0.75))


class SwitchRow(QWidget):
    """A label with a switch on the right; clicking the label toggles it too.
    off_note: shown in place of the switch while the row is disabled, saying why."""
    toggled = Signal(bool)

    def __init__(self, text, checked=False, tip="", style="text", off_note=""):
        super().__init__()
        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.label = SLabel(text, style, wrap=True)
        self.switch = Switch(checked)
        lay.addWidget(self.label, 1)
        self.off_note = None
        if off_note:
            self.off_note = SLabel(off_note, "note", wrap=False)
            self.off_note.setContentsMargins(0, 0, 0, 0)
            self.off_note.keep_colour = True
            self.off_note.hide()
            lay.addWidget(self.off_note, 0, Qt.AlignmentFlag.AlignVCenter)
        lay.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignVCenter)
        self.setMinimumHeight(32)
        self.switch.toggled.connect(self.toggled.emit)
        if tip:
            self.setToolTip(tip)

    def show_off_note(self, show):
        """Swap the switch for the note (the row is unavailable for the reason it gives) or back."""
        if self.off_note is not None:
            self.off_note.setVisible(bool(show))
            self.switch.setVisible(not show)

    def isChecked(self):
        return self.switch.isChecked()

    def setChecked(self, value):
        self.switch.setChecked(bool(value))

    def mouseReleaseEvent(self, _event):
        if self.isEnabled():
            self.switch.click()


class MicroSlider(QWidget):
    """The 3 px slider with a droplet knob. The knob is driven by a spring, so it
    lags, overshoots and settles; it stretches with speed, swells while held and
    trails a small bead that merges back into it. Positions are 0..n like QSlider.
    style: '' (accent fill from the left), 'centered' (fill from a notch at zero),
    'temp' / 'tint' (colour tracks), 'zoom' (white fill)."""
    valueChanged = Signal(int)
    sliderPressed = Signal()
    sliderReleased = Signal()

    def __init__(self, n=100, style="", parent=None):
        super().__init__(parent)
        self._n = max(1, int(n))
        self._pos = 0
        self._style = style
        self._down = False
        self._hover = False
        self.setMinimumHeight(20)
        self.setMinimumWidth(40)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self._drv = SpringDriver(self.update)
        self._kx = self._drv.spring(0.0, 560, 19, 0.05)
        self._tx = self._drv.spring(0.0, 150, 13, 0.05)
        self._q = self._drv.spring(1.0, 430, 11, 0.003)
        self._placed = False

    def sizeHint(self):
        return QSize(120, 20)

    def setRange(self, lo, hi):
        self._n = max(1, int(hi) - int(lo))
        self._pos = min(self._pos, self._n)
        self._place(animate=False)

    def maximum(self):
        return self._n

    def value(self):
        return self._pos

    def isSliderDown(self):
        return self._down

    def set_style(self, style):
        self._style = style
        self.update()

    def _x_for(self, pos):
        return 5.5 + (pos / float(self._n)) * max(1.0, self.width() - 11.0)

    def _place(self, animate=True):
        target = self._x_for(self._pos)
        self._kx.target = target
        self._tx.target = target
        if not animate or not self._placed or not motion_on() or not self.isVisible():
            self._kx.snap()
            self._tx.snap()
            self._placed = self.width() > 20
            self.update()
        else:
            self._drv.kick()

    def setValue(self, pos, animate=False):
        pos = int(min(max(int(pos), 0), self._n))
        changed = pos != self._pos
        self._pos = pos
        self._place(animate=animate)
        if changed:
            self.valueChanged.emit(pos)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._placed = False
        self._place(animate=False)

    def showEvent(self, e):
        super().showEvent(e)
        self._placed = False
        self._place(animate=False)

    def _pos_at(self, x):
        f = (x - 5.5) / max(1.0, self.width() - 11.0)
        return int(round(min(max(f, 0.0), 1.0) * self._n))

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton or not self.isEnabled():
            return
        self._down = True
        self._q.set(1.22 if motion_lively() else 1.12)
        self.sliderPressed.emit()
        self.setValue(self._pos_at(e.position().x()), animate=True)
        self._drv.hold = lambda: self._down
        self._drv.kick()

    def mouseMoveEvent(self, e):
        if self._down:
            self.setValue(self._pos_at(e.position().x()), animate=True)

    def mouseReleaseEvent(self, e):
        if self._down:
            self._down = False
            self._q.set(1.0)
            self._drv.hold = None
            self._drv.kick()
            self.sliderReleased.emit()

    def mouseDoubleClickEvent(self, e):
        parent = self.parent()
        handler = getattr(parent, "reset_to_default", None)
        if handler is not None and self.isEnabled():
            handler()

    def wheelEvent(self, e):
        e.ignore()                               # scrolling the panel must never move a slider

    def keyPressEvent(self, e):
        key = e.key()
        step = max(1, self._n // 100)
        moves = {Qt.Key.Key_Left: -step, Qt.Key.Key_Down: -step, Qt.Key.Key_Right: step, Qt.Key.Key_Up: step,
                 Qt.Key.Key_PageDown: -max(1, self._n // 10), Qt.Key.Key_PageUp: max(1, self._n // 10)}
        if key in moves:
            self.setValue(self._pos + moves[key], animate=True)
        elif key == Qt.Key.Key_Home:
            self.setValue(0, animate=True)
        elif key == Qt.Key.Key_End:
            self.setValue(self._n, animate=True)
        else:
            super().keyPressEvent(e)

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = float(self.width()), float(self.height())
        cy = H / 2.0
        if not self.isEnabled():
            p.setOpacity(0.45)
        track = QRectF(0.0, cy - 1.5, W, 3.0)
        tpath = rounded(track, 1.5)
        st = self._style
        kx = self._kx.x
        if st in ("temp", "tint"):
            g = QLinearGradient(track.topLeft(), track.topRight())
            stops = (("#3F86FF", "#EDEDED", "#FFB13B") if st == "temp" else ("#34C759", "#EDEDED", "#E24FD8"))
            for i, s in enumerate(stops):
                g.setColorAt(i / 2.0, QColor(s))
            p.fillPath(tpath, QBrush(g))
        else:
            p.fillPath(tpath, white(0.36) if st == "zoom" else white(0.2))
            fill = QColor("#ffffff") if st == "zoom" else accent()
            if st == "centered":
                mid = W / 2.0
                a, b = sorted((mid, kx))
                if b - a > 0.5:
                    p.fillRect(QRectF(a, cy - 1.5, b - a, 3.0), fill)
            else:
                if kx > 0.5:
                    p.save()
                    p.setClipRect(QRectF(0, 0, kx, H))
                    p.fillPath(tpath, fill)
                    p.restore()
        if st in ("centered", "temp", "tint"):
            p.fillRect(QRectF(W / 2.0 - 0.5, cy - 4.5, 1.0, 9.0), white(0.5))
        # the droplet and its trailing bead
        q = self._q.x
        stretch = min(0.42, abs(self._kx.v) / 1000.0) if motion_lively() else 0.0
        sx, sy = q * (1.0 + stretch), q / (1.0 + stretch * 0.7)
        tx = self._tx.x
        kr, br = 5.5, 4.0
        if self._hover or self._down:
            halo = white(0.14 if not self._down else 0.18)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(halo)
            p.drawEllipse(QPointF(kx, cy), kr * sx + 4.0, kr * sy + 4.0)
        drop = QPainterPath()
        drop.addEllipse(QPointF(kx, cy), kr * sx, kr * sy)
        gap = abs(kx - tx)
        if gap > 0.6:
            bead = QPainterPath()
            bead.addEllipse(QPointF(tx, cy), br, br)
            drop = drop.united(bead)
            if gap < 15.0:                           # the bridge that makes them one drop
                neck = max(0.6, br * (1.0 - gap / 15.0) * 1.2)
                a, b = (tx, kx) if tx < kx else (kx, tx)
                bridge = QPainterPath()
                bridge.moveTo(a, cy - br * 0.95)
                bridge.quadTo((a + b) / 2.0, cy - neck, b, cy - kr * sy * 0.95)
                bridge.lineTo(b, cy + kr * sy * 0.95)
                bridge.quadTo((a + b) / 2.0, cy + neck, a, cy + br * 0.95)
                bridge.closeSubpath()
                drop = drop.united(bridge)
        paint_small_shadow(p, drop, 1.0, 0.65)
        p.fillPath(drop, QColor("#f6f6f8"))
        if focus_visible(self):
            p.setPen(QPen(accent(), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(QPointF(kx, cy), kr * sx + 2.5, kr * sy + 2.5)
        p.end()


class ValueEdit(QLineEdit):
    """The number at the end of a slider row: plain text until clicked, then a box to type in."""
    edited = Signal(float)

    def __init__(self, decimals=0, suffix="", width=56):
        super().__init__()
        self._decimals = int(decimals)
        self._suffix = suffix
        self._value = 0.0
        self._special = None
        self.setObjectName("val")
        self.setFixedWidth(width)
        self.setFixedHeight(24)
        self.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.setFont(ui_font(13.0))
        self.setToolTip("Click to type a value")
        self.editingFinished.connect(self._finish)

    def set_suffix(self, suffix):
        self._suffix = suffix
        self.set_value(self._value)

    def text_for(self, v):
        if self._special is not None and abs(v - self._special[0]) < 1e-9:
            return self._special[1]
        s = f"{v:.{self._decimals}f}"
        if s.startswith("-") and float(s) == 0:
            s = s[1:]
        return s + self._suffix

    def set_value(self, v):
        self._value = float(v)
        if not self.hasFocus():
            self.setText(self.text_for(self._value))

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.setText(f"{self._value:.{self._decimals}f}".rstrip("0").rstrip(".") if self._decimals else
                     f"{self._value:.0f}")
        QTimer.singleShot(0, self.selectAll)

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.setText(self.text_for(self._value))

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.setText(self.text_for(self._value))
            self.clearFocus()
            return
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self._finish()
            self.clearFocus()
            return
        super().keyPressEvent(e)

    def _finish(self):
        raw = self.text().strip().replace(",", ".")
        for s in (self._suffix.strip(), "%", "K", "EV", "°", "dB", "px"):
            if s and raw.endswith(s):
                raw = raw[: -len(s)].strip()
        try:
            v = float(raw)
        except ValueError:
            self.setText(self.text_for(self._value) if not self.hasFocus() else self.text())
            return
        # the box shows the value rounded: leaving it unchanged (Tab, Esc, a click away) must not
        # write the rounded number back (5509.7 K would become 5510 K and white balance 'Custom')
        if abs(v - round(self._value, self._decimals)) > 1e-9:
            self.edited.emit(v)


class ParamSlider(QWidget):
    """One row: name, micro slider, number. Double-click the name (or the
    slider) to return to the default; click the number to type one."""
    changed = Signal(float)

    def __init__(self, title, lo, hi, default, step=1.0, decimals=0, suffix="", style="",
                 to_value=None, to_frac=None, positions=None, tip="", label_width=96, value_width=62):
        super().__init__()
        self._lo, self._hi, self._default, self._step = float(lo), float(hi), float(default), float(step)
        self._to_value, self._to_frac = to_value, to_frac
        self._n = int(positions or round((hi - lo) / step))
        self._value = float(default)
        self._busy = False

        lay = QHBoxLayout(self)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)
        self.title = SLabel(title, "text", wrap=False)
        self.title.setFixedWidth(label_width)
        self.title.setToolTip("Double-click to reset")
        self.slider = MicroSlider(self._n, style)
        self.slider.setParent(self)
        self.spin = ValueEdit(decimals, suffix, value_width)
        lay.addWidget(self.title, 0)
        lay.addWidget(self.slider, 1)
        lay.addWidget(self.spin, 0)
        self.setMinimumHeight(32)
        if tip:
            self.slider.setToolTip(tip)
            self.title.setToolTip(tip + "\nDouble-click to reset.")

        self.set_value(default)
        self.slider.valueChanged.connect(self._slider_moved)
        self.spin.edited.connect(self._typed)

    def value(self):
        return self._value

    def is_dragging(self):
        return self.slider.isSliderDown()

    def set_special(self, value, text):
        """Show `text` instead of the number at `value` (e.g. 'Off')."""
        self.spin._special = (float(value), text)
        self.spin.set_value(self._value)

    def set_range(self, lo, hi, suffix=None):
        """New limits (for a linear slider) without emitting `changed`."""
        self._lo, self._hi = float(lo), float(hi)
        self._default = min(max(self._default, self._lo), self._hi)
        self._n = max(1, int(round((self._hi - self._lo) / self._step)))
        self._busy = True
        try:
            self.slider.setRange(0, self._n)
            if suffix is not None:
                self.spin.set_suffix(suffix)
        finally:
            self._busy = False
        self.set_value(self._value)

    def _frac(self, v):
        if self._to_frac:
            return self._to_frac(v)
        return (v - self._lo) / (self._hi - self._lo)

    def _from_frac(self, f):
        v = self._to_value(f) if self._to_value else self._lo + (self._hi - self._lo) * f
        v = round(v / self._step) * self._step
        return min(max(v, self._lo), self._hi)

    def set_value(self, v, emit=False):
        v = self._default if v is None else float(v)
        v = min(max(v, self._lo), self._hi)
        self._value = v
        self._busy = True
        try:
            self.slider.setValue(int(round(self._frac(v) * self._n)), animate=self.isVisible())
            self.spin.set_value(v)
        finally:
            self._busy = False
        if emit:
            self.changed.emit(v)

    def reset_to_default(self):
        if self.isEnabled():
            self.set_value(self._default, emit=True)

    def _slider_moved(self, pos):
        if self._busy:
            return
        self._value = self._from_frac(pos / float(self._n))
        self.spin.set_value(self._value)
        self.changed.emit(self._value)

    def _typed(self, v):
        self.set_value(round(v / self._step) * self._step if self._step else v, emit=True)

    def mouseDoubleClickEvent(self, event):
        if self.title.geometry().contains(event.position().toPoint()):
            self.reset_to_default()


class SegmentedControl(QWidget):
    """A row of choices with one highlight that slides (and wobbles) to the chosen one."""
    changed = Signal(object)

    def __init__(self, items, current=None, parent=None):
        super().__init__(parent)
        self._items = list(items)                     # [(label, key)]
        self._i = 0
        if current is not None:
            self._i = max(0, [k for _, k in self._items].index(current)) if current in [k for _, k in self._items] else 0
        self._hover = -1
        self._down = -1
        self.setFixedHeight(28)
        self.setMinimumWidth(60)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setMouseTracking(True)
        self._drv = SpringDriver(self.update)
        self._x = self._drv.spring(float(self._i), 200, 17, 0.002)
        self._sq = self._drv.spring(1.0, 440, 13, 0.001)
        self.setFont(ui_font(12.0))

    def key(self):
        return self._items[self._i][1] if self._items else None

    def index(self):
        return self._i

    def set_key(self, key, emit=False, animate=None):
        keys = [k for _, k in self._items]
        if key not in keys:
            return
        i = keys.index(key)
        self._select(i, emit, animate)

    def _select(self, i, emit, animate=None):
        changed = i != self._i
        self._i = i
        self._x.target = float(i)
        if animate is None:
            animate = self.isVisible()
        if animate and motion_on():
            self._drv.kick()
        else:
            self._x.snap()
            self.update()
        if changed and emit:
            self.changed.emit(self.key())

    def sizeHint(self):
        fm = QFontMetricsF(ui_font(12.0, 500))
        w = sum(fm.horizontalAdvance(t) + 14 for t, _ in self._items) + 4
        return QSize(int(w), 28)

    def _seg_at(self, x):
        n = max(1, len(self._items))
        seg = (self.width() - 4.0) / n
        return int(min(n - 1, max(0, (x - 2.0) // seg)))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton and self.isEnabled():
            self._down = self._seg_at(e.position().x())
            self._sq.set(0.94 if motion_lively() else 0.98, 2600, 95)
            self._drv.kick()

    def mouseReleaseEvent(self, e):
        if self._down >= 0:
            i = self._seg_at(e.position().x())
            self._down = -1
            self._sq.set(1.0, 440, 13)
            if i == self._seg_at(e.position().x()):
                self._select(i, True)
            self._drv.kick()

    def mouseMoveEvent(self, e):
        h = self._seg_at(e.position().x())
        if h != self._hover:
            self._hover = h
            self.update()

    def leaveEvent(self, e):
        self._hover = -1
        self.update()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Left, Qt.Key.Key_Right):
            i = self._i + (1 if e.key() == Qt.Key.Key_Right else -1)
            if 0 <= i < len(self._items):
                self._select(i, True)
        else:
            super().keyPressEvent(e)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        W, H = float(self.width()), float(self.height())
        if not self.isEnabled():
            p.setOpacity(0.45)
        outer = rounded(QRectF(0, 0, W, H), rad(9.0))
        p.fillPath(outer, black(0.36))
        p.save()
        p.setClipPath(outer)
        p.setPen(QPen(black(0.5), 2.0))
        p.drawLine(QPointF(8, 0.5), QPointF(W - 8, 0.5))
        p.restore()
        n = max(1, len(self._items))
        seg = (W - 4.0) / n
        th = QRectF(2.0 + self._x.x * seg, 2.0, seg, H - 4.0)
        c = th.center()
        p.save()
        if abs(self._sq.x - 1.0) > 1e-3:
            p.translate(c)
            p.scale(self._sq.x, self._sq.x)
            p.translate(-c)
        tp = rounded(th, rad(7.0))
        paint_small_shadow(p, tp, 2.0, 0.5)
        g = QLinearGradient(th.topLeft(), th.bottomLeft())
        g.setColorAt(0, white(0.30))
        g.setColorAt(1, white(0.16))
        p.fillPath(tp, QBrush(g))
        p.restore()
        for i, (label, _key) in enumerate(self._items):
            r = QRectF(2.0 + i * seg, 2.0, seg, H - 4.0)
            on = i == self._i
            col = QColor("#ffffff" if on or i == self._hover else MUTED)
            f = ui_font(12.0, 500 if on else 400)
            fm = QFontMetricsF(f)
            text = fm.elidedText(label, Qt.TextElideMode.ElideRight, r.width() - 8)
            draw_text(p, r, int(Qt.AlignmentFlag.AlignCenter), text, col, 0.4, f)
        if focus_visible(self):
            p.setPen(QPen(accent(), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(QRectF(0.75, 0.75, W - 1.5, H - 1.5), rad(9.0)))
        p.end()


def compact(combo):
    """Let a combo box be narrower than its longest entry (otherwise one long
    entry forces the whole side panel wider than the window allows)."""
    combo.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
    combo.setMinimumContentsLength(8)
    combo.setFixedHeight(28)
    combo.setFont(ui_font(13.0))
    combo.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
    return combo


class CurveEditor(QWidget):
    """IDC's tone curve palette: four point curves (Y, R, G, B) on IDC's 0..511 grid, the
    picture's histogram behind them. Click the line to add a point (7 at most, ends
    included), drag a point to move it, drag it off the graph or double-click it to take
    it out. With the keyboard: arrows move the selected point (Shift: 8 times as far),
    [ and ] select the previous or next point, Delete takes it out."""
    changed = Signal()
    picked = Signal()                            # the selected point changed or moved
    PAD = 7.0                                    # room around the graph for the points
    COLOURS = {0: (244, 244, 246), 1: (255, 104, 98), 2: (92, 214, 120), 3: (96, 156, 255)}

    def __init__(self, parent=None):
        super().__init__(parent)
        self._curves = [list(TONE_CURVE_LINE) for _ in range(4)]
        self._ch = 0
        self._sel = None                         # index of the selected point on this channel
        self._hover = None
        self._drag = None                        # (index, removing) while a point is dragged
        self._hist = None
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMinimumHeight(140)
        self.setToolTip("Click the line to add a point (up to 7), drag a point to move it, and drag it off the "
                        "graph or double-click it to take it out. Arrow keys move the selected point, [ and ] "
                        "pick the previous or next one, Delete takes it out.")

    # ---- the model
    def set_curves(self, curves):
        """An Edit's tone_curve field: () or four point tuples (Y, R, G, B)."""
        self._curves = [list(tone_curve_points(curves, i)) for i in range(4)]
        if self._drag is None and (self._sel is None or self._sel >= len(self._curves[self._ch])):
            self._set_sel(None)
        self.picked.emit()
        self.update()

    def curves(self):
        """The Edit field for what the graph shows: () when every curve is a straight line."""
        out = tuple(tuple((int(x), int(y)) for x, y in c) for c in self._curves)
        return () if all(c == TONE_CURVE_LINE for c in out) else out

    def channel(self):
        return self._ch

    def selected(self):
        """(input, output) of the selected point on IDC's 0..511 grid, or None."""
        pts = self._curves[self._ch]
        return tuple(pts[self._sel]) if self._sel is not None and self._sel < len(pts) else None

    def _set_sel(self, i):
        if i != self._sel:
            self._sel = i
            self.picked.emit()

    def set_channel(self, i):
        self._ch = int(i)
        self._hover = self._drag = None
        self._set_sel(None)
        self.update()

    def reset_channel(self):
        if self._curves[self._ch] != list(TONE_CURVE_LINE):
            self._curves[self._ch] = list(TONE_CURVE_LINE)
            self._set_sel(None)
            self.update()
            self.changed.emit()

    def set_histogram(self, hist):
        self._hist = hist
        self.update()

    # ---- geometry
    def heightForWidth(self, w):
        return int(min(260, max(140, w * 0.82)))

    def hasHeightForWidth(self):
        return True

    def sizeHint(self):
        return QSize(280, self.heightForWidth(280))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        h = self.heightForWidth(self.width())
        if self.height() != h:
            self.setFixedHeight(h)

    def _plot(self):
        p = self.PAD
        return QRectF(p, p, max(10.0, self.width() - 2 * p), max(10.0, self.height() - 2 * p))

    def _to_px(self, x, y):
        r = self._plot()
        return QPointF(r.left() + x / TONE_CURVE_MAX * r.width(), r.bottom() - y / TONE_CURVE_MAX * r.height())

    def _from_px(self, pos):
        r = self._plot()
        x = (pos.x() - r.left()) / r.width() * TONE_CURVE_MAX
        y = (r.bottom() - pos.y()) / r.height() * TONE_CURVE_MAX
        return x, y

    def _hit(self, pos):
        best, bd = None, 9.0
        for i, (x, y) in enumerate(self._curves[self._ch]):
            q = self._to_px(x, y)
            d = math.hypot(q.x() - pos.x(), q.y() - pos.y())
            if d <= bd:
                best, bd = i, d
        return best

    def _curve_y(self, x):
        """The curve's output (0..511) at input x (0..511), as IDC's table has it."""
        lut = _curve_lut_cached(tuple(self._curves[self._ch]))
        return float(lut[int(round(min(max(x, 0.0), TONE_CURVE_MAX) / TONE_CURVE_MAX * 65535))]) / 65535 * TONE_CURVE_MAX

    # ---- editing
    def _move(self, i, x, y):
        pts = self._curves[self._ch]
        lo = pts[i - 1][0] + 1 if i > 0 else 0
        hi = pts[i + 1][0] - 1 if i < len(pts) - 1 else TONE_CURVE_MAX
        nx = int(round(min(max(x, lo), hi)))
        ny = int(round(min(max(y, 0), TONE_CURVE_MAX)))
        if (nx, ny) != tuple(pts[i]):
            pts[i] = (nx, ny)
            self.changed.emit()
            self.picked.emit()
        self.update()

    def _remove(self, i):
        pts = self._curves[self._ch]
        if 0 < i < len(pts) - 1:
            del pts[i]
            self._sel = None
            self._set_sel(min(i, len(pts) - 2) if len(pts) > 2 else None)
            self.changed.emit()
            self.update()

    def _add(self, x):
        """A new point on the line at input x; its index, or None (full, or too close to another)."""
        pts = self._curves[self._ch]
        x = int(round(x))
        if len(pts) >= TONE_CURVE_POINTS or not pts[0][0] < x < pts[-1][0] or any(p[0] == x for p in pts):
            return None
        y = int(round(self._curve_y(x)))
        i = next(k for k, p in enumerate(pts) if p[0] > x)
        pts.insert(i, (x, y))
        self.changed.emit()
        return i

    def mousePressEvent(self, e):
        if e.button() != Qt.MouseButton.LeftButton:
            return super().mousePressEvent(e)
        pos = e.position()
        i = self._hit(pos)
        if i is None:
            x, _y = self._from_px(pos)
            i = self._add(x)
        if i is not None:
            self._set_sel(i)
            self._drag = (i, False)
        self.update()

    def mouseMoveEvent(self, e):
        pos = e.position()
        if self._drag is not None:
            i = self._drag[0]
            r = self._plot()
            pts = self._curves[self._ch]
            inner = 0 < i < len(pts) - 1
            away = (pos.y() < r.top() - 24 or pos.y() > r.bottom() + 24 or pos.x() < r.left() - 24
                    or pos.x() > r.right() + 24)
            self._drag = (i, inner and away)
            x, y = self._from_px(pos)
            self._move(i, x, y)
            return
        h = self._hit(pos)
        if h != self._hover:
            self._hover = h
            self.update()

    def mouseReleaseEvent(self, e):
        if self._drag is not None:
            i, removing = self._drag
            self._drag = None
            if removing:
                self._remove(i)
            self.update()

    def mouseDoubleClickEvent(self, e):
        i = self._hit(e.position())
        if i is not None:
            self._remove(i)

    def leaveEvent(self, e):
        self._hover = None
        self.update()
        super().leaveEvent(e)

    _KEYS = (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_BracketLeft,
             Qt.Key.Key_BracketRight, Qt.Key.Key_Delete, Qt.Key.Key_Backspace)

    def event(self, ev):
        if ev.type() == QEvent.Type.ShortcutOverride and ev.key() in self._KEYS:
            ev.accept()                          # these keys work the curve while it has focus
            return True
        return super().event(ev)

    def keyPressEvent(self, e):
        pts = self._curves[self._ch]
        k = e.key()
        if k in (Qt.Key.Key_BracketLeft, Qt.Key.Key_BracketRight):
            n = len(pts)
            s = self._sel if self._sel is not None else (n - 1 if k == Qt.Key.Key_BracketRight else 0)
            self._set_sel((s + (1 if k == Qt.Key.Key_BracketRight else -1)) % n)
            self.update()
        elif k in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace):
            if self._sel is not None:
                self._remove(self._sel)
        elif k in (Qt.Key.Key_Left, Qt.Key.Key_Right, Qt.Key.Key_Up, Qt.Key.Key_Down):
            if self._sel is None:
                self._set_sel(0)
            step = 16 if e.modifiers() & Qt.KeyboardModifier.ShiftModifier else 2
            dx = {Qt.Key.Key_Left: -step, Qt.Key.Key_Right: step}.get(k, 0)
            dy = {Qt.Key.Key_Down: -step, Qt.Key.Key_Up: step}.get(k, 0)
            x, y = pts[self._sel]
            self._move(self._sel, x + dx, y + dy)
        else:
            super().keyPressEvent(e)

    def focusInEvent(self, e):
        super().focusInEvent(e)
        self.update()

    def focusOutEvent(self, e):
        super().focusOutEvent(e)
        self.update()

    # ---- drawing
    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = self._plot()
        on = self.isEnabled()
        p.fillPath(rounded(r, rad(6.0)), black(0.24))
        if focus_visible(self):
            p.setPen(QPen(accent(), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(r.adjusted(-2.5, -2.5, 2.5, 2.5), rad(6.0) + 2.5))
        p.save()
        p.setClipPath(rounded(r, rad(6.0)))
        h = self._hist
        if h is not None and on:                 # the picture's histogram, behind the curve
            vals = np.asarray(h[("l", "r", "g", "b")[self._ch]], dtype=np.float64)
            top = float(np.sort(vals)[-3]) if vals.size > 3 else float(vals.max(initial=0.0))
            if top > 0:
                v = np.minimum(vals / top, 1.0)
                path = QPainterPath(QPointF(r.left(), r.bottom()))
                n = len(v)
                for k in range(n):
                    path.lineTo(r.left() + (k + 0.5) / n * r.width(), r.bottom() - v[k] * r.height() * 0.9)
                path.lineTo(r.right(), r.bottom())
                path.closeSubpath()
                c = self.COLOURS[self._ch]
                p.fillPath(path, rgba(c[0], c[1], c[2], 0.14 if self._ch else 0.10))
        p.setPen(QPen(white(0.07), 1.0))
        for k in (1, 2, 3):                      # quarters
            x = r.left() + r.width() * k / 4.0
            y = r.top() + r.height() * k / 4.0
            p.drawLine(QPointF(x, r.top()), QPointF(x, r.bottom()))
            p.drawLine(QPointF(r.left(), y), QPointF(r.right(), y))
        pen = QPen(white(0.16), 1.0)
        pen.setStyle(Qt.PenStyle.DashLine)
        p.setPen(pen)
        p.drawLine(r.bottomLeft(), r.topRight())
        # the other channels' curves, faintly, when they bend
        for ch in range(4):
            if ch != self._ch and self._curves[ch] != list(TONE_CURVE_LINE):
                c = self.COLOURS[ch]
                self._draw_curve(p, ch, QPen(rgba(c[0], c[1], c[2], 0.35 if on else 0.15), 1.2))
        p.restore()
        c = self.COLOURS[self._ch]
        self._draw_curve(p, self._ch, QPen(rgba(c[0], c[1], c[2], 0.95 if on else 0.35), 2.0))
        if not on:
            p.end()
            return
        for i, (x, y) in enumerate(self._curves[self._ch]):
            q = self._to_px(x, y)
            removing = self._drag is not None and self._drag[0] == i and self._drag[1]
            if i == self._hover or (self._drag is not None and self._drag[0] == i):
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(white(0.16))
                p.drawEllipse(q, 9.0, 9.0)
            p.setPen(QPen(black(0.55), 1.5))
            if removing:
                p.setPen(QPen(white(0.8), 1.5))
                p.setBrush(Qt.BrushStyle.NoBrush)
            else:
                p.setBrush(accent() if i == self._sel else QColor(244, 244, 246))
            p.drawEllipse(q, 4.5, 4.5)
        p.end()

    def _draw_curve(self, p, ch, pen):
        lut = _curve_lut_cached(tuple(self._curves[ch]))
        r = self._plot()
        n = max(2, int(r.width()))
        xs = np.linspace(0.0, 1.0, n)
        ys = lut[np.round(xs * 65535).astype(np.int64)].astype(np.float64) / 65535.0
        poly = QPolygonF([QPointF(r.left() + x * r.width(), r.bottom() - y * r.height()) for x, y in zip(xs, ys)])
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPolyline(poly)


class NoWheelCombo(QComboBox):
    """A combo box that leaves the mouse wheel to the panel it sits in, and drops
    down a glass menu (ComboMenu) instead of the system's list."""

    _menu = None

    def wheelEvent(self, e):
        e.ignore()

    def showPopup(self):
        win = self.window()
        if self._menu is not None or not self.isEnabled() or self.count() == 0 or not hasattr(win, "layer_grab"):
            if self._menu is None and not hasattr(win, "layer_grab"):
                super().showPopup()              # a box outside the app's windows keeps the plain list
            return
        self._menu = ComboMenu(self)
        self._menu.open_under()

    def hidePopup(self):
        if self._menu is not None:
            self._menu.close_menu()
        super().hidePopup()

    def popup_open(self):
        return self._menu is not None and self._menu.is_open()


def combo_box(items=(), tip=""):
    c = compact(NoWheelCombo())
    for key, label in items:
        c.addItem(label, key)
    if tip:
        c.setToolTip(tip)
    return c


def muted_label(text="", mono=False):
    return SLabel(text, "mono" if mono else "note", wrap=not mono)


def labelled_row(text, widget, label_width=96):
    row = QHBoxLayout()
    row.setSpacing(10)
    label = SLabel(text, "text", wrap=False)
    label.setFixedWidth(label_width)
    row.addWidget(label, 0)
    row.addWidget(widget, 1)
    return row


def hrow(*widgets, spacing=6, stretch=None):
    row = QHBoxLayout()
    row.setContentsMargins(0, 0, 0, 0)
    row.setSpacing(spacing)
    for i, w in enumerate(widgets):
        if w is None:
            row.addStretch(1)
        else:
            row.addWidget(w, (stretch or {}).get(i, 0))
    return row


class Card(QFrame):
    """A shaded card inside a glass panel. Its own bottom 8 px hold its shadow,
    so cards stacked with no spacing sit 8 px apart."""
    SHADOW = 8

    def __init__(self, parent=None, radius=12.0):
        super().__init__(parent)
        self._r0 = radius
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, False)

    @property
    def radius(self):
        return rad(self._r0)

    def body_rect(self):
        return QRectF(0.0, 0.0, float(self.width()), float(self.height() - self.SHADOW))

    def paintEvent(self, _event):
        dpr = max(1.0, self.devicePixelRatioF())
        shade = float(APPEARANCE.get("card_shade", 8)) / 100.0
        key = (self.width(), self.height(), dpr, shade, self.radius)
        if getattr(self, "_bg_key", None) != key:       # drawn once per size, then reused
            pix = QPixmap(max(1, int(math.ceil(self.width() * dpr))), max(1, int(math.ceil(self.height() * dpr))))
            pix.setDevicePixelRatio(dpr)
            pix.fill(Qt.GlobalColor.transparent)
            q = QPainter(pix)
            q.setRenderHint(QPainter.RenderHint.Antialiasing)
            r = self.body_rect()
            path = rounded(r, self.radius)
            for i, a in ((4.0, 0.06), (2.5, 0.09), (1.2, 0.12)):
                q.fillPath(rounded(r.adjusted(1.5, i, -1.5, i), self.radius), black(a))
            q.fillPath(path, rgba(36, 36, 42, shade))
            q.setClipPath(path)
            q.setPen(QPen(white(0.07), 1.0))
            q.drawLine(QPointF(r.x() + self.radius * 0.6, 0.5), QPointF(r.right() - self.radius * 0.6, 0.5))
            q.end()
            self._bg, self._bg_key = pix, key
        p = QPainter(self)
        p.drawPixmap(0, 0, self._bg)
        p.end()


def make_card(title="", spacing=0, margins=(12, 8, 12, 8)):
    """A card with an optional caption; returns (card, its layout)."""
    card = Card()
    lay = QVBoxLayout(card)
    l, t, r, b = margins
    lay.setContentsMargins(l, t, r, b + Card.SHADOW)
    lay.setSpacing(spacing)
    if title:
        cap = SLabel(title, "cap")
        cap.setContentsMargins(0, 0, 0, 4)
        lay.addWidget(cap)
    return card, lay


class FoldHeader(PressMixin, QWidget):
    """The clickable part of a section header: chevron, title, summary."""
    clicked = Signal()

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.title = title
        self.summary = ""
        self.open_amount = 1.0                    # 0 = closed .. 1 = open (the chevron turns)
        self.off = False
        self.press_scale = (0.97, 0.92)
        self._init_press()
        self.setFixedHeight(28)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setAttribute(Qt.WidgetAttribute.WA_Hover, True)
        self.setFocusPolicy(Qt.FocusPolicy.TabFocus)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self._drv = SpringDriver(self.update)
        self._rot = self._drv.spring(1.0, 440, 13, 0.002)

    def set_open(self, on, animate=True):
        self._rot.target = 1.0 if on else 0.0
        if animate:
            self._drv.kick()
        else:
            self._rot.snap()
            self.update()

    def enterEvent(self, e):
        self._hover = True
        self.update()

    def leaveEvent(self, e):
        self._hover = False
        self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._press(True)

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._press(False)
            if self.rect().contains(e.position().toPoint()):
                self.clicked.emit()

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Space, Qt.Key.Key_Return, Qt.Key.Key_Enter):
            self.clicked.emit()
        else:
            super().keyPressEvent(e)

    _FONTS = None

    @classmethod
    def _fonts(cls):
        if cls._FONTS is None:
            cls._FONTS = (ui_font(13.0, 500), ui_font(12.0))
        return cls._FONTS

    def _measure(self, key, fn):
        """Text measurements are remembered: headers repaint on every frame of a zoom or drag."""
        memo = self.__dict__.setdefault("_memo", {})
        if key not in memo:
            if len(memo) > 32:
                memo.clear()
            memo[key] = fn()
        return memo[key]

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        self._apply_press(p, r)
        if self._hover:
            p.fillPath(rounded(r, rad(8.0)), white(0.07))
        # chevron, turning from right (closed) to down (open)
        c = QPointF(r.x() + 13.0, r.center().y())
        p.save()
        p.translate(c)
        p.rotate(90.0 * self._rot.x)
        draw_icon(p, "chev_r", QRectF(-5, -5, 10, 10), QColor(MUTED))
        p.restore()
        x = r.x() + 26.0
        f, sf = self._fonts()
        tw = self._measure(("w", self.title), lambda: QFontMetricsF(f).horizontalAdvance(self.title))
        draw_text(p, QRectF(x, r.y(), tw + 2, r.height()), int(Qt.AlignmentFlag.AlignVCenter),
                  self.title, FAINT if self.off else TEXT, 0.4, f)
        if self.summary and self._rot.target < 0.5:
            sx = x + tw + 10.0
            avail = r.right() - 8.0 - sx
            if avail > 20:
                text = self._measure(("e", self.summary, avail), lambda: QFontMetricsF(sf).elidedText(
                    self.summary, Qt.TextElideMode.ElideRight, avail))
                p.setOpacity(min(1.0, max(0.0, 1.0 - self._rot.x * 2.0)))
                draw_text(p, QRectF(sx, r.y(), avail, r.height()),
                          int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignRight), text, MUTED, 0.35, sf)
        if focus_visible(self):
            p.setOpacity(1.0)
            p.setPen(QPen(accent(), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(r.adjusted(1, 1, -1, -1), rad(8.0)))
        p.end()


class FoldCard(Card):
    """A Develop section: a header that folds the body open and shut (on a
    spring, with the body wobbling into place), a reset arrow and an on/off
    switch that bypasses the section while keeping its values."""
    toggled_open = Signal(bool)
    reset_clicked = Signal()
    enabled_changed = Signal(bool)

    def __init__(self, title, key, open_=True, switchable=True, resettable=True, tip=""):
        super().__init__()
        self.key = key
        self._open = bool(open_)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 2, 0, Card.SHADOW)
        outer.setSpacing(0)
        head = QHBoxLayout()
        head.setContentsMargins(4, 0, 12, 0)
        head.setSpacing(5)
        self.header = FoldHeader(title)
        head.addWidget(self.header, 1)
        self.btn_reset = GlassButton("", "reset", "ib", "Reset this section")
        self.btn_reset.setVisible(resettable)
        head.addWidget(self.btn_reset, 0)
        self.switch = Switch(True, small=True)
        self.switch.setToolTip(tip or "Turn this section off without losing its settings")
        self.switch.setVisible(switchable)
        head.addWidget(self.switch, 0, Qt.AlignmentFlag.AlignVCenter)
        hw = QWidget()
        hw.setLayout(head)
        hw.setFixedHeight(36)
        outer.addWidget(hw)
        self.clip = QWidget()                      # its height animates; the body inside keeps its size
        self.clip.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Fixed)
        self.body = QWidget(self.clip)
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(12, 0, 12, 8)
        self.body_layout.setSpacing(0)
        outer.addWidget(self.clip)
        self._drv = SpringDriver(self._frame)
        self._h = self._drv.spring(1.0 if open_ else 0.0, 300, 26, 0.002)
        self._reveal = self._drv.spring(1.0, 300, 11, 0.003)       # the body's wobble as it opens
        self._fade = 1.0
        self._effect = None
        self.header.clicked.connect(self.toggle)
        self.header.set_open(self._open, animate=False)
        self.btn_reset.clicked.connect(self.reset_clicked.emit)
        self.switch.toggled.connect(self._switched)
        self.body.installEventFilter(self)
        self._apply_height()

    def addWidget(self, w, stretch=0):
        self.body_layout.addWidget(w, stretch)
        return w

    def addLayout(self, lay):
        self.body_layout.addLayout(lay)
        return lay

    def is_open(self):
        return self._open

    def is_on(self):
        return self.switch.isChecked()

    def set_on(self, on):
        self.switch.blockSignals(True)
        self.switch.setChecked(bool(on))
        self.switch.blockSignals(False)
        self._apply_off()

    def set_dirty(self, dirty):
        self.btn_reset.set_idle(not dirty)

    def set_summary(self, text):
        if text != self.header.summary:
            self.header.summary = text
            self.header.update()

    def _switched(self, on):
        self._apply_off()
        self.enabled_changed.emit(bool(on))

    def _apply_off(self):
        off = not self.switch.isChecked()
        self.header.off = off
        self.header.update()
        if off and self._effect is None:
            self._effect = QGraphicsOpacityEffect(self.body)
            self._effect.setOpacity(0.36)
            self.body.setGraphicsEffect(self._effect)
        elif not off and self._effect is not None:
            self.body.setGraphicsEffect(None)
            self._effect = None

    def set_open(self, on, animate=True):
        on = bool(on)
        if on == self._open:
            return
        self._open = on
        self.header.set_open(on, animate)
        self._h.target = 1.0 if on else 0.0
        if on:
            self._reveal.snap(0.0)
            self._reveal.target = 1.0
        if animate and motion_on() and self.isVisible():
            self._drv.kick()
        else:
            self._h.snap()
            self._reveal.snap(1.0)
            self._apply_height()
        self.toggled_open.emit(on)

    def toggle(self):
        self.set_open(not self._open)

    def eventFilter(self, obj, ev):
        if obj is self.body and ev.type() == QEvent.Type.LayoutRequest:
            QTimer.singleShot(0, self._apply_height)
        return False

    def _body_height(self):
        width = max(1, self.clip.width())
        self.body.setFixedWidth(width)
        lay = self.body_layout
        if lay.hasHeightForWidth():
            return max(0, lay.heightForWidth(width))
        return max(0, lay.sizeHint().height())

    def _apply_height(self):
        try:
            bh = self._body_height()
        except RuntimeError:
            return
        self.body.setFixedHeight(bh)
        f = max(0.0, self._h.x)
        h = int(round(bh * f))
        self.clip.setFixedHeight(max(0, h))
        # the body drops in from slightly above and squashed, then wobbles into place
        rv = self._reveal.x
        self.body.move(0, int(round(-10.0 * (1.0 - min(1.0, rv)))))
        self.body.setVisible(h > 0)

    def _frame(self):
        self._apply_height()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._apply_height()


class Veil(QWidget):
    """Invisible layer under an open menu: a click anywhere else closes the menu. It
    also draws the menu's shadow, over the panels and the picture alike."""
    clicked = Signal()

    def __init__(self, parent, owner=None):
        super().__init__(parent)
        self.owner = owner
        self._shadow_rect = None
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self.hide()

    def shadow_moved(self):
        """The menu moved, showed or faded: repaint where its shadow was and where it is now."""
        o = self.owner
        spec = GLASS_KINDS[o.glass_kind] if o is not None else None
        new = shadow_area(QRectF(o.geometry()), spec["shadow"]) if o is not None and o.isVisible() else None
        for r in (self._shadow_rect, new):
            if r is not None:
                self.update(r)
        self._shadow_rect = new

    def mousePressEvent(self, e):
        self.clicked.emit()
        e.accept()

    def wheelEvent(self, e):
        self.clicked.emit()

    def paintEvent(self, _e):
        o = self.owner
        if o is None or not o.isVisible():
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setOpacity(o.reveal.live_amount(o))
        spec = GLASS_KINDS[o.glass_kind]
        paint_shadow(p, QRectF(o.geometry()), spec["r"], spec["shadow"])
        p.end()


class GlassSlide:
    """Slides a live glass panel in from beyond the window's edge. Its glass keeps
    rendering whatever is behind it on every frame and its shadow moves with it
    (a still picture of the panel showed a stale backdrop and square dark corners)."""

    def __init__(self, widget, on_move):
        self.w = widget
        self.on_move = on_move                   # called after each step (the canvas redraws the shadow)
        self.final = None
        self.dx = self.dy = 0.0
        self._drv = SpringDriver(self._frame, on_done=self._done)
        self._t = self._drv.spring(1.0, 260, 30, 0.002)

    def busy(self):
        return self._drv.running()

    def place(self, rect):
        """Where the panel belongs. While it slides it keeps heading for the new place."""
        self.final = QRect(rect)
        if self.busy():
            if self.w.size() != rect.size():
                self.w.resize(rect.size())
            self._apply()
        else:
            self.w.setGeometry(rect)

    def slide_in(self, dx, dy):
        if self.final is None:
            self.final = self.w.geometry()
        self.dx, self.dy = float(dx), float(dy)
        if not motion_on() or not self.w.window().isVisible():
            self.w.setGeometry(self.final)
            self.w.show()
            self.on_move()
            return
        self._t.snap(0.0)
        self._t.target = 1.0
        self.w.resize(self.final.size())
        self._apply()
        self.w.show()
        self._drv.kick()

    def stop(self):
        if self.busy():
            self._drv.stop()
            if self.final is not None:
                self.w.setGeometry(self.final)

    def _apply(self):
        f = 1.0 - min(1.0, max(0.0, self._t.x))
        self.w.move(self.final.x() + int(round(self.dx * f)), self.final.y() + int(round(self.dy * f)))

    def _frame(self):
        self._apply()
        self.on_move()

    def _done(self):
        if self.final is not None:
            self.w.setGeometry(self.final)
        self.on_move()


class Reveal(QWidget):
    """Plays a widget's entrance. Calm motion: the live widget fades in and rises a
    few pixels, so its glass shows what is behind it all the way. Lively motion: a
    still picture of it grows from one corner (or slides in) with a jelly wobble,
    then the live widget takes over."""

    def __init__(self, parent):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)
        self._drv = SpringDriver(self._frame, on_done=self._done)
        self._s = self._drv.spring(1.0, 360, 12, 0.002)
        self._o = self._drv.spring(1.0, 420, 34, 0.004)
        self._d = self._drv.spring(0.0, 300, 22, 0.05)
        self._target = None
        self._pix = None
        self._live = None                # [final position, opacity effect, position last set] while a live entrance plays
        self.hide()

    def busy_with(self, target):
        return self._target is target and (self.isVisible() or self._live is not None)

    def live_amount(self, target):
        """How far a live entrance of target has faded in (1 when none is playing)."""
        if self._live is None or self._target is not target:
            return 1.0
        return max(0.0, min(1.0, self._o.x))

    def _play_live(self, target, offset):
        self._target = target
        self._off0 = offset
        effect = QGraphicsOpacityEffect(target)
        effect.setOpacity(0.0)
        target.setGraphicsEffect(effect)
        self._live = [target.pos(), effect, None]
        self._s.snap(0.0)
        self._s.target = 1.0
        self._o.snap(0.0)
        self._o.target = 1.0
        self._apply_live()
        target.show()
        target.raise_()
        self._drv.kick()

    def _final_pos(self, target):
        """Where the live widget ends up, following it if its owner moved it meanwhile."""
        live = self._live
        if live[2] is not None and target.pos() != live[2]:
            live[0] = target.pos() - (live[2] - live[0])
        return live[0]

    def _apply_live(self):
        pos, effect = self._final_pos(self._target), self._live[1]
        f = 1.0 - min(1.0, max(0.0, self._s.x))
        at = QPoint(pos.x() + int(round(self._off0[0] * f)), pos.y() + int(round(self._off0[1] * f)))
        self._target.move(at)
        self._live[2] = at
        effect.setOpacity(max(0.0, min(1.0, self._o.x)))
        self._shadow_follows(self._target)

    @staticmethod
    def _shadow_follows(target):
        """Its shadow is drawn by what lies under it: the canvas, a sheet's backdrop, or a menu's veil."""
        veil = getattr(target, "veil", None)
        if veil is not None:
            veil.shadow_moved()
            return
        win = target.window()
        if hasattr(win, "canvas"):
            win.canvas.refresh_shadows()
        elif target.parentWidget() is not None:
            target.parentWidget().update()

    def _frame(self):
        if self._live is not None:
            self._apply_live()
        else:
            self.update()

    def play(self, target, origin="tl", scale=(0.72, 0.72), offset=(0.0, 0.0), fade=True,
             k=360.0, c=12.0):
        """target must be laid out at its final geometry and hidden."""
        if not motion_on() or target.width() < 2 or target.height() < 2:
            target.show()
            target.raise_()
            return
        self.finish()
        if not motion_lively():      # calm: a short fade and rise of the live widget, no pop
            self._play_live(target, tuple(max(-8.0, min(8.0, o * 0.5)) for o in offset))
            return
        dpr = max(1.0, target.devicePixelRatioF())
        pix = QPixmap(max(1, int(math.ceil(target.width() * dpr))), max(1, int(math.ceil(target.height() * dpr))))
        pix.setDevicePixelRatio(dpr)
        pix.fill(Qt.GlobalColor.transparent)
        target.render(pix, QPoint(0, 0), QRegion(), QWidget.RenderFlag.DrawChildren)
        self._pix = pix
        geo = target.geometry()
        m = int(max(geo.width(), geo.height()) * 0.1 + max(abs(offset[0]), abs(offset[1])) + 6)
        self.setGeometry(geo.adjusted(-m, -m, m, m))
        self._m = m
        self._target = target
        self._origin = origin
        self._scale0 = scale
        self._off0 = offset
        self._fade = fade
        self._s.set(1.0, k, c)
        self._s.snap(0.0)
        self._s.target = 1.0
        self._o.snap(0.0 if fade else 1.0)
        self._o.target = 1.0
        self.show()
        self.raise_()
        self._drv.kick()

    def finish(self):
        if self._target is not None:
            self._drv.stop()
            self._done()

    def _done(self):
        target, self._target = self._target, None
        self._pix = None
        self.hide()
        if target is not None and self._live is not None:
            try:
                target.move(self._final_pos(target))
                target.setGraphicsEffect(None)
                self._shadow_follows(target)
            except RuntimeError:
                pass
        self._live = None
        if target is not None:
            try:
                target.show()
                target.raise_()
                if hasattr(target, "after_reveal"):
                    target.after_reveal()
            except RuntimeError:
                pass

    def paintEvent(self, _event):
        if self._pix is None:
            return
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        t = self._s.x                                # 0 -> 1 with overshoot
        sx = self._scale0[0] + (1.0 - self._scale0[0]) * t
        sy = self._scale0[1] + (1.0 - self._scale0[1]) * t
        dx = self._off0[0] * (1.0 - t)
        dy = self._off0[1] * (1.0 - t)
        m = self._m
        w = self._pix.width() / self._pix.devicePixelRatio()
        h = self._pix.height() / self._pix.devicePixelRatio()
        o = self._origin
        ox = m + (0.0 if o[-1] == "l" else w if o[-1] == "r" else w / 2.0)
        oy = m + (0.0 if o[0] == "t" else h if o[0] == "b" else h / 2.0)
        p.setOpacity(max(0.0, min(1.0, self._o.x)))
        p.translate(ox + dx, oy + dy)
        p.scale(max(0.05, sx), max(0.05, sy))
        p.translate(-ox, -oy)
        p.drawPixmap(QPointF(m, m), self._pix)
        p.end()


def render_part(p, widget, geo, rect):
    """Paint the part of `widget` (at geo, in the same coordinates as rect) that lies inside
    rect, into p, whose (0, 0) is rect's top left. (QWidget.render puts the top left of
    the region it renders at the offset it is given, not the widget's own top left.)"""
    inter = geo.intersected(rect)
    if inter.isEmpty():
        return
    widget.render(p, inter.topLeft() - rect.topLeft(), QRegion(inter.translated(-geo.x(), -geo.y())),
                  QWidget.RenderFlag.DrawChildren)


def paint_open_menus(p, host, rect, menu=None):
    """Paint the menus open in host, other than `menu`, with their shadows, into p
    (whose (0, 0) is rect's top left): the ones a newer menu sits on."""
    for pop in host.findChildren(Popover):
        if pop is not menu and pop.isVisible() and pop.parentWidget() is host and not getattr(pop, "_gone", False):
            spec = GLASS_KINDS[pop.glass_kind]
            if not shadow_area(QRectF(pop.geometry()), spec["shadow"]).intersects(QRect(rect)):
                continue
            p.save()
            p.translate(-rect.x(), -rect.y())
            paint_shadow(p, QRectF(pop.geometry()), spec["r"], spec["shadow"])
            p.restore()
            render_part(p, pop, pop.geometry(), rect)


class Popover(GlassMixin, QFrame):
    """A glass menu that pops open from its button with a jelly wobble.
    origin: the corner it grows from ('tl', 'tr', 'bl', 'br' or 'c')."""
    closed = Signal()

    def __init__(self, window, width=304, title=""):
        super().__init__(window)
        self.glass_kind = "pop"
        self._win = window
        self.setFixedWidth(width)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(12, 12, 12, 12)
        self.lay.setSpacing(6)
        if title:
            self.lay.addWidget(SLabel(title, "cap"))
        self.veil = Veil(window, self)
        self.veil.clicked.connect(self.close_menu)
        self.reveal = Reveal(window)
        self._origin = "tl"
        self._anchor = QPoint(0, 0)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.hide()

    def is_open(self):
        return self.isVisible() or self.reveal.busy_with(self)

    def open_at(self, pos, origin="tl"):
        """Open with its `origin` corner at pos (window coordinates)."""
        self._anchor = QPoint(pos)
        self._origin = origin
        self._place()
        win = self._win
        self.veil.setGeometry(0, 0, win.width(), win.height())
        self.veil.show()
        self.veil.raise_()
        self.refresh_backdrop()
        self.reveal.play(self, origin, (0.72, 0.72), k=300.0, c=11.0)
        fw = QApplication.focusWidget()
        self._return_focus = (fw, _KEYBOARD_FOCUS[0]) if fw is not None and not self.isAncestorOf(fw) else None
        QTimer.singleShot(0, self.setFocus)

    def move_to(self, pos, origin=None):
        """Move an open menu to a new anchor without replaying its entrance."""
        self._anchor = QPoint(pos)
        if origin:
            self._origin = origin
        if self.reveal.busy_with(self):
            self.reveal.finish()
        old = self.geometry()
        self._place()
        if self.geometry() != old:
            self.refresh_backdrop()

    def _place(self):
        win = self._win
        lay = self.layout()
        lay.activate()
        w = self.width()
        h = lay.totalHeightForWidth(w) if lay.hasHeightForWidth() else lay.sizeHint().height()
        h = max(h, lay.totalMinimumSize().height())
        self.resize(w, h)
        x, y = self._anchor.x(), self._anchor.y()
        o = self._origin
        if o[-1] == "r":
            x -= w
        elif o == "c":
            x -= w // 2
        if o[0] == "b":
            y -= h
        elif o == "c":
            y -= h // 2
        x = max(6, min(x, win.width() - w - 6))
        y = max(6, min(y, win.height() - h - 6))
        self.move(x, y)

    def refresh_backdrop(self):
        grab = getattr(self._win, "layer_grab", None)
        if grab is not None:
            mg = int(math.ceil(GLASS_MARGIN)) + 1        # the rim reflects a little of what is around the menu
            geo = self.geometry().adjusted(-mg, -mg, mg, mg)
            self.glass_source = StaticSource(grab(geo, self), self._win, geo.topLeft())
        self._glass_key = None
        self.update()

    def close_menu(self):
        self.reveal.finish()
        if not self.isVisible():
            return
        self.veil.hide()
        back = getattr(self, "_return_focus", None)
        self._return_focus = None
        fw = QApplication.focusWidget()
        had_focus = fw is not None and (fw is self or self.isAncestorOf(fw))
        self.hide()
        try:
            ok = back is not None and back[0].isVisible() and back[0].isEnabled()
        except RuntimeError:                     # that control has gone
            ok = False
        if ok:
            back[0].setFocus(Qt.FocusReason.PopupFocusReason)     # the focus goes back where it came from
            _KEYBOARD_FOCUS[0] = back[1]
            back[0].update()
        elif had_focus and getattr(self._win, "canvas", None) is not None:
            self._win.canvas.setFocus(Qt.FocusReason.PopupFocusReason)
            _KEYBOARD_FOCUS[0] = False
        self.closed.emit()

    def keyPressEvent(self, e):
        if e.key() == Qt.Key.Key_Escape:
            self.close_menu()
        else:
            super().keyPressEvent(e)

    def showEvent(self, e):
        super().showEvent(e)
        self.veil.shadow_moved()

    def moveEvent(self, e):
        super().moveEvent(e)
        self.veil.shadow_moved()

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.veil.shadow_moved()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_glass(p, QRectF(self.rect()))
        # a hairline of light along the top edge, as on the panels' cards
        r = self.rect()
        rad = GLASS_KINDS[self.glass_kind]["r"]
        p.setPen(QPen(white(0.10), 1.0))
        p.drawLine(QPointF(rad, 0.5), QPointF(r.width() - rad, 0.5))
        p.end()

    def event(self, ev):
        if ev.type() == QEvent.Type.LayoutRequest and self.isVisible():
            QTimer.singleShot(0, self._relayout)
        return super().event(ev)

    def _relayout(self):
        if not self.isVisible():
            return
        old = self.geometry()
        self._place()
        if self.geometry() != old:
            self.refresh_backdrop()


class ComboRows(QWidget):
    """The rows of a ComboMenu: the mouse and the keyboard move one highlight; the
    current entry carries the accent bar; a long list scrolls."""
    ROW = 28
    MAX_ROWS = 12

    def __init__(self, menu, rows, current):
        super().__init__(menu)
        self.menu = menu
        self.rows = rows                         # [(text, enabled)]
        self.current = current
        self.active = current if 0 <= current < len(rows) else self._step(-1, +1)
        self.top = 0                             # first row shown
        self._pressed = -1
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFixedHeight(self.ROW * max(1, min(len(rows), self.MAX_ROWS)))
        self._show(self.active, centre=True)

    def visible_rows(self):
        return max(1, min(len(self.rows), self.MAX_ROWS))

    def _scroll_max(self):
        return max(0, len(self.rows) - self.visible_rows())

    def _show(self, i, centre=False):
        """Scroll so row i is in view."""
        if i < 0:
            return
        n = self.visible_rows()
        if centre:
            self.top = i - n // 2
        elif i < self.top:
            self.top = i
        elif i >= self.top + n:
            self.top = i - n + 1
        self.top = max(0, min(self.top, self._scroll_max()))
        self.update()

    def _step(self, start, d):
        """The next enabled row from start in direction d (-1 when there is none)."""
        i = start + d
        while 0 <= i < len(self.rows):
            if self.rows[i][1]:
                return i
            i += d
        return -1

    def move_active(self, d, page=False):
        if not self.rows:
            return
        if page:
            target = max(0, min(len(self.rows) - 1, max(self.active, 0) + d * (self.visible_rows() - 1)))
            j = target if self.rows[target][1] else self._step(target, d)
            if j < 0:
                j = self._step(target, -d)
        else:
            j = self._step(self.active, d)
        if j >= 0:
            self.active = j
            self._show(j)

    def jump(self, where):
        j = self._step(-1, +1) if where == "first" else self._step(len(self.rows), -1)
        if j >= 0:
            self.active = j
            self._show(j)

    def type_ahead(self, ch):
        """A letter: the next entry that starts with it."""
        ch = ch.lower()
        n = len(self.rows)
        for k in range(1, n + 1):
            i = (max(self.active, -1) + k) % n
            text, enabled = self.rows[i]
            if enabled and text.lstrip().lower().startswith(ch):
                self.active = i
                self._show(i)
                return True
        return False

    def row_at(self, pos):
        i = self.top + int(pos.y() // self.ROW)
        return i if 0 <= i < len(self.rows) and 0 <= pos.x() < self.width() else -1

    def mouseMoveEvent(self, e):
        i = self.row_at(e.position())
        if i >= 0 and self.rows[i][1] and i != self.active:
            self.active = i
            self.update()

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self._pressed = self.row_at(e.position())
        e.accept()

    def mouseReleaseEvent(self, e):
        i = self.row_at(e.position())
        if e.button() == Qt.MouseButton.LeftButton and i >= 0 and i == self._pressed and self.rows[i][1]:
            self.menu.choose(i)
        self._pressed = -1
        e.accept()

    def wheelEvent(self, e):
        steps = -e.angleDelta().y() / 120.0
        if steps and self._scroll_max():
            self.top = max(0, min(self._scroll_max(), self.top + int(math.copysign(max(1, round(abs(steps))), steps))))
            self.update()
        e.accept()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        font = ui_font(13.0)
        p.setFont(font)
        R = self.ROW
        scroll = self._scroll_max() > 0
        right = self.width() - (8 if scroll else 0)
        for k in range(self.visible_rows()):
            i = self.top + k
            if i >= len(self.rows):
                break
            text, enabled = self.rows[i]
            body = QRectF(0, k * R, right, R)
            if i == self.active and enabled:
                p.fillPath(rounded(body.adjusted(0, 1, 0, -1), rad(8.0)), white(0.12))
            elif i == self.current:
                p.fillPath(rounded(body.adjusted(0, 1, 0, -1), rad(8.0)), white(0.07))
            if i == self.current:                # the chosen entry: a short accent bar, as in Windows' lists
                p.fillPath(rounded(QRectF(body.left() + 2, body.center().y() - 7, 3, 14), 1.5), accent())
            col = TEXT if enabled else FAINT
            draw_text(p, body.adjusted(14, 0, -10, 0), int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft),
                      QFontMetricsF(font).elidedText(text, Qt.TextElideMode.ElideRight, body.width() - 24),
                      col, 0.25)
        if scroll:                               # where in the list the rows are
            H = float(self.height())
            n = len(self.rows)
            h = max(18.0, H * self.visible_rows() / n)
            y = (H - h) * self.top / max(1, self._scroll_max())
            p.fillPath(rounded(QRectF(self.width() - 4, y + 2, 3, h - 4), 1.5), white(0.28))
        p.end()


class ComboMenu(Popover):
    """The list a combo box drops down, as a glass menu like the others (the system's
    plain list still looked like the app before its redesign). It opens under the box,
    or over it when there is no room below, and is thrown away when it closes."""
    PAD = 4

    def __init__(self, combo):
        win = combo.window()
        model = combo.model()
        rows = []
        for i in range(combo.count()):
            idx = model.index(i, combo.modelColumn(), combo.rootModelIndex())
            rows.append((combo.itemText(i), bool(model.flags(idx) & Qt.ItemFlag.ItemIsEnabled)))
        fm = QFontMetricsF(ui_font(13.0))
        want = max([fm.horizontalAdvance(t) for t, _e in rows] + [0.0]) + 24 + 2 * self.PAD + 12
        width = int(max(combo.width(), min(want, max(160, win.width() - 12))))
        super().__init__(win, width)
        self.combo = combo
        self.lay.setContentsMargins(self.PAD, self.PAD, self.PAD, self.PAD)
        self.lay.setSpacing(0)
        self.list = ComboRows(self, rows, combo.currentIndex())
        self.lay.addWidget(self.list)
        self.closed.connect(self._dispose)
        combo.installEventFilter(self)

    def open_under(self):
        combo, win = self.combo, self._win
        self.layout().activate()
        h = self.layout().sizeHint().height()
        below = combo.mapTo(win, QPoint(0, combo.height() + 4))
        if below.y() + h > win.height() - 6 and combo.mapTo(win, QPoint(0, 0)).y() - 4 - h >= 6:
            self.open_at(combo.mapTo(win, QPoint(0, -4)), "bl")
        else:
            self.open_at(below, "tl")

    def choose(self, i):
        combo = self.combo
        self.close_menu()
        try:
            if combo.currentIndex() != i:
                combo.setCurrentIndex(i)
            combo.activated.emit(i)
            combo.textActivated.emit(combo.itemText(i))
        except RuntimeError:                     # the box went while its list was open
            pass

    def close_menu(self):
        if not getattr(self, "_gone", False):
            super().close_menu()

    def _dispose(self):
        self._gone = True
        try:
            self.combo.removeEventFilter(self)
            if getattr(self.combo, "_menu", None) is self:
                self.combo._menu = None
        except RuntimeError:
            pass
        for w in (self.veil, self.reveal, self):
            w.deleteLater()

    def eventFilter(self, obj, ev):
        if obj is self.combo and ev.type() in (QEvent.Type.Hide, QEvent.Type.EnabledChange):
            QTimer.singleShot(0, self.close_menu)
        return False

    _KEYS = {Qt.Key.Key_Up, Qt.Key.Key_Down, Qt.Key.Key_PageUp, Qt.Key.Key_PageDown, Qt.Key.Key_Home,
             Qt.Key.Key_End, Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space, Qt.Key.Key_Escape,
             Qt.Key.Key_Tab, Qt.Key.Key_Backtab, Qt.Key.Key_F4}

    def event(self, ev):
        if ev.type() == QEvent.Type.ShortcutOverride:
            mods = ev.modifiers() & ~(Qt.KeyboardModifier.ShiftModifier | Qt.KeyboardModifier.KeypadModifier)
            if ev.key() in self._KEYS or (not mods and ev.text() and ev.text().isprintable()):
                ev.accept()                      # the list's keys, not the window's shortcuts
                return True
        return super().event(ev)

    def keyPressEvent(self, e):
        k = e.key()
        rows = self.list
        if k == Qt.Key.Key_Up and e.modifiers() & Qt.KeyboardModifier.AltModifier:
            self.close_menu()
        elif k in (Qt.Key.Key_Up, Qt.Key.Key_Down):
            rows.move_active(-1 if k == Qt.Key.Key_Up else +1)
        elif k in (Qt.Key.Key_PageUp, Qt.Key.Key_PageDown):
            rows.move_active(-1 if k == Qt.Key.Key_PageUp else +1, page=True)
        elif k in (Qt.Key.Key_Home, Qt.Key.Key_End):
            rows.jump("first" if k == Qt.Key.Key_Home else "last")
        elif k in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            if rows.active >= 0 and rows.rows[rows.active][1]:
                self.choose(rows.active)
        elif k in (Qt.Key.Key_Escape, Qt.Key.Key_Tab, Qt.Key.Key_Backtab, Qt.Key.Key_F4):
            self.close_menu()
        elif e.text() and e.text().isprintable() and not e.text().isspace():
            rows.type_ahead(e.text())
        else:
            super().keyPressEvent(e)
        e.accept()


# ---------------------------------------------------------------------
# The canvas: the picture edge to edge, zoom, drag-to-pan, crop overlay,
# white-balance picker. It also keeps the 'scene' the glass panels bend.
# ---------------------------------------------------------------------

class Canvas(QWidget):
    zoomChanged = Signal(float)          # percent, 100 = one screen pixel per full-res pixel
    cropChanged = Signal(object)         # (x0, y0, x1, y1) while dragging
    cropFinished = Signal()
    pointPicked = Signal(float, float)   # fractions of the displayed image
    applyRequested = Signal()            # Enter / Esc / double-click inside the crop frame
    viewMoved = Signal()
    maskSelected = Signal(int)           # a mask's pin was clicked
    maskChanged = Signal(int, object)    # a mask's shape while it is dragged
    maskCreated = Signal(object)         # a new gradient drawn on the picture (shape only)
    strokePainted = Signal(object)       # a brush stroke, for the selected brush mask (or a new one)
    maskDeleteRequested = Signal()       # Delete / Backspace with the mask tool

    HANDLE = 14.0
    MIN_CROP = 0.03
    BG = QColor("#0d0d0e")

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setAttribute(Qt.WidgetAttribute.WA_OpaquePaintEvent, True)
        self._pix = None
        self._iw = self._ih = 1              # size of the pixmap
        self._fw = self._fh = 1              # size of the same picture at full resolution
        self._zoom = 1.0                     # device pixels per full-resolution pixel (target)
        self._cx = self._cy = 0.5            # which part of the picture sits in the middle of the free area
        self._fit = True
        self.tool = "pan"
        self._crop = (0.0, 0.0, 1.0, 1.0)
        self._aspect_k = None
        self._drag = None                    # ("pan"|"crop"|"pick"|"mask"|"paint"|"draw", ...)
        self._masks = ()                     # the open image's masks, its selected one and where they show
        self._msel = None
        self._vmap = None
        self.mask_mode = "edit"              # "edit", or "new_brush" / "new_linear" / "new_radial"
        self._brush = {"size": 0.03, "feather": 50, "erase": False}
        self._hover_at = None                # where the brush outline is drawn
        self._pix_cmp = None                 # the compare slider's left side (None: the picture itself)
        self._split_on = False               # the compare slider is shown
        self._split_at = 0.5                 # where it is: a fraction across the visible picture
        self._split_labels = ("Preview", "Export")
        self._free = QRectF(0, 0, 100, 100)  # the part of the window not covered by panels
        self._scene = None
        self._scene_dirty = True
        self._version = 0
        self._ambient = None
        self._base = None                    # (key, QImage): the backdrop without the picture
        self.shadow_targets = lambda: []     # set by the window: [(QRectF, kind, extra[, fade])] to cast shadows
        self._shadows_drawn = None           # [(area, look)] of each glass shadow as last drawn (None: unknown)
        self._drv = SpringDriver(self._view_frame)
        # zoom buttons, Fit and panel changes glide (quickly); the wheel, the zoom slider and dragging jump
        self._dz = self._drv.spring(1.0, 900, 58, 0.0002)
        self._dx = self._drv.spring(0.5, 900, 58, 0.00005)
        self._dy = self._drv.spring(0.5, 900, 58, 0.00005)
        self._apply_cursor(None)

    # ----- the glass source -----
    @property
    def origin(self):
        return self.window()

    def version(self):
        if self._scene_dirty or self._scene is None:
            self._render_scene()
        return self._version

    def scene(self):
        if self._scene_dirty or self._scene is None:
            self._render_scene()
        return self._scene

    def _invalidate(self):
        self._scene_dirty = True
        self._shown_extent = self._photo_extent()
        self.update()

    def _photo_extent(self):
        """The part of the window the picture and its shadow cover now (QRect), or None."""
        if self._pix is None:
            return None
        left, top, w, h = self._image_rect()
        return QRectF(left, top, w, h).adjusted(-72.0, -72.0, 72.0, 100.0).toAlignedRect()

    def _dpr(self):
        try:
            return max(1.0, float(self.devicePixelRatioF()))
        except Exception:
            return 1.0

    def _render_scene(self):
        """Draw the backdrop and the picture into the scene (the image the glass reads).
        This runs for every frame of a zoom or a drag, so it reuses one buffer and
        copies a cached backdrop instead of painting it again."""
        dpr = self._dpr()
        W, H = max(1, self.width()), max(1, self.height())
        dw, dh = int(math.ceil(W * dpr)), int(math.ceil(H * dpr))
        img = self._scene
        if img is None or img.width() != dw or img.height() != dh or img.devicePixelRatio() != dpr:
            img = QImage(dw, dh, QImage.Format.Format_ARGB32_Premultiplied)
            img.setDevicePixelRatio(dpr)
        p = QPainter(img)
        rect = None
        if self._pix is not None:
            left, top, w, h = self._image_rect()
            rect = QRectF(left, top, w, h)
        if rect is None or not (rect.left() <= 0 and rect.top() <= 0 and rect.right() >= W and rect.bottom() >= H):
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)
            p.drawImage(QPointF(0, 0), self._backdrop(dw, dh, dpr))
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        if rect is not None:
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            if w < W - 2 or h < H - 2:
                paint_shadow(p, rect, 0.0, (24.0, 64.0, 0.0, 0.65))
                paint_shadow(p, rect, 0.0, (4.0, 12.0, 0.0, 0.4))
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, (w / self._iw) < 3.0)
            geo = self._split_geometry()
            if geo is None:
                p.drawPixmap(rect, self._pix, QRectF(0.0, 0.0, float(self._iw), float(self._ih)))
            else:                                # the compare slider: the preview left of it, the export right
                sx = geo[0]
                left_pix = self._pix_cmp if self._pix_cmp is not None else self._pix
                p.save()
                p.setClipRect(QRectF(left, top, max(0.0, sx - left), h))
                p.drawPixmap(rect, left_pix, QRectF(0.0, 0.0, float(left_pix.width()), float(left_pix.height())))
                p.restore()
                p.save()
                p.setClipRect(QRectF(sx, top, max(0.0, left + w - sx), h))
                p.drawPixmap(rect, self._pix, QRectF(0.0, 0.0, float(self._iw), float(self._ih)))
                p.restore()
        p.end()
        self._scene = img
        self._scene_dirty = False
        self._version += 1

    def _backdrop(self, dw, dh, dpr):
        """The dark ground and, with a picture shown, the picture's own colours,
        very blurred, glowing around it (and under the glass). Cached per size."""
        amb = self._ambient if (self._pix is not None and APPEARANCE.get("ambient", True)) else None
        key = (dw, dh, dpr, id(amb) if amb is not None else 0)
        if self._base is None or self._base[0] != key:
            img = QImage(dw, dh, QImage.Format.Format_ARGB32_Premultiplied)
            img.setDevicePixelRatio(dpr)
            img.fill(self.BG)
            if amb is not None:
                W, H = dw / dpr, dh / dpr
                aw, ah = amb.width(), amb.height()
                s = max(W / float(aw), H / float(ah)) * 1.15
                tw, th = aw * s, ah * s
                q = QPainter(img)
                q.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
                q.setOpacity(0.5)
                q.drawImage(QRectF((W - tw) / 2.0, (H - th) / 2.0, tw, th), amb)
                q.end()
            self._base = (key, img)
        return self._base[1]

    # ----- geometry (plain floats, logical pixels) -----
    def set_free_rect(self, rect, animate=True):
        """The part of the window the picture is fitted into (between the panels)."""
        rect = QRectF(rect)
        if rect == self._free:
            return
        self._free = rect
        if self._pix is not None:
            if self._fit:
                self._zoom = self._fit_zoom()
                self._cx = self._cy = 0.5
                self.zoomChanged.emit(self._zoom * 100.0)
            self._clamp_centre()
            self._animate(animate)
        else:
            self._invalidate()

    def free_rect(self):
        return QRectF(self._free)

    def _pads(self):
        return (36.0, 30.0) if self.tool == "crop" else (8.0, 0.0)

    def _fit_zoom(self):
        px, py = self._pads()
        avail_w = max(32.0, self._free.width() - 2.0 * px)
        avail_h = max(32.0, self._free.height() - 2.0 * py)
        return min(avail_w / self._fw, avail_h / self._fh) * self._dpr()

    def _rect_for(self, zoom, cx, cy):
        s = zoom / self._dpr()
        w, h = self._fw * s, self._fh * s
        c = self._free.center()
        return c.x() - cx * w, c.y() - cy * h, w, h

    def _image_rect(self):
        """Where the picture is drawn now (follows the animation)."""
        return self._rect_for(self._dz.x, self._dx.x, self._dy.x)

    def _target_rect(self):
        return self._rect_for(self._zoom, self._cx, self._cy)

    def _clamp_centre(self):
        s = self._zoom / self._dpr()
        for axis, (size, view) in enumerate(((self._fw * s, self._free.width()),
                                             (self._fh * s, self._free.height()))):
            if size <= view:
                c = 0.5
            else:
                half = 0.5 * view / size
                c = min(max(self._cx if axis == 0 else self._cy, half), 1.0 - half)
            if axis == 0:
                self._cx = c
            else:
                self._cy = c

    def _animate(self, animate=True, k=None):
        self._dz.target, self._dx.target, self._dy.target = self._zoom, self._cx, self._cy
        if k is not None:
            for s in (self._dz, self._dx, self._dy):
                s.k, s.c = k
        if animate and motion_on() and self.isVisible() and self._pix is not None:
            self._drv.kick()
        else:
            for s in (self._dz, self._dx, self._dy):
                s.snap()
            self._view_frame()

    def _view_frame(self):
        """The picture moved or changed size. Only where it was and where it is now is
        repainted (the backdrop does not move), so panels it is not under keep their glass."""
        old, new = getattr(self, "_shown_extent", None), self._photo_extent()
        self._scene_dirty = True
        self._shown_extent = new
        if old is None or new is None:
            self.update()
        else:
            self.update(old.united(new))
        self.viewMoved.emit()

    def _set_now(self):
        """Jump the drawn view to the target (no animation), e.g. while dragging.
        Nothing is redrawn when the view is already there (a click to start a drag)."""
        moved = self._drv.running()
        self._drv.stop()
        for s, value in zip((self._dz, self._dx, self._dy), (self._zoom, self._cx, self._cy)):
            if s.x != value or s.v != 0.0:
                moved = True
            s.snap(value)
        if moved:
            self._view_frame()

    # ----- public API -----
    def has_image(self):
        return self._pix is not None

    def clear(self):
        self._pix = None
        self._ambient = None
        self._base = None
        self._invalidate()

    def set_image(self, arr, full_w, full_h, compare=None):
        """Show `arr` (uint8 RGB). full_w x full_h is the size this picture has at
        full resolution, so zoom percentages stay true at any preview resolution.
        The same picture at another size (the export preview's pixels and the
        preview's, say) keeps the view: same place, same size on screen.
        compare: the compare slider's left side, the same picture (None: `arr`)."""
        first = self._pix is None
        self._pix = array_to_pixmap(arr)
        self._pix_cmp = array_to_pixmap(compare) if compare is not None else None
        self._ih, self._iw = int(arr.shape[0]), int(arr.shape[1])
        fw, fh = max(1, int(full_w)), max(1, int(full_h))
        resized = (fw, fh) != (self._fw, self._fh)
        if resized and not first and not self._fit and abs(fw / fh - self._fw / self._fh) <= 0.01 * self._fw / self._fh:
            self._zoom = min(self._zoom * self._fw / fw, 16.0)   # the same size on screen, the same part shown
            resized = False
            self._fw, self._fh = fw, fh
            self._zoom = max(self._zoom, min(self._fit_zoom(), 1.0))
            self.zoomChanged.emit(self._zoom * 100.0)
            for spring, value in zip((self._dz, self._dx, self._dy), (self._zoom, self._cx, self._cy)):
                spring.snap(value)
        self._fw, self._fh = fw, fh
        self._make_ambient(arr)
        self._shown_extent = None                # the glow behind everything changed: repaint it all
        if self._fit or resized:
            self._fit = True
            self._zoom = self._fit_zoom()
            self._cx = self._cy = 0.5
            self.zoomChanged.emit(self._zoom * 100.0)
        self._clamp_centre()
        self._animate(animate=not first and not resized)

    def _make_ambient(self, arr):
        step = max(1, max(arr.shape[0], arr.shape[1]) // 96)
        small = np.ascontiguousarray(arr[::step, ::step]).astype(np.float32)
        small = gaussian_filter(small, sigma=(2.2, 2.2, 0))
        # mostly neutral: a coloured surround shifts how the picture's own colours are judged,
        # so the glow keeps the picture's light and only a trace of its hue
        luma = small[..., :3] @ np.array([0.2126, 0.7152, 0.0722], np.float32)
        small[..., :3] = luma[..., None] + (small[..., :3] - luma[..., None]) * 0.3
        small = np.clip(small * 0.9, 0, 255).astype(np.uint8)
        self._ambient = array_to_image(small)
        self._base = None

    def set_tool(self, tool):
        self.tool = tool
        self._drag = None
        self._apply_cursor(None)
        self._invalidate()

    # ----- the compare slider (the export preview's) -----
    def set_compare(self, on, labels=None):
        """Show or hide the compare slider; labels = (left side, right side)."""
        on = bool(on)
        labels = tuple(labels) if labels else self._split_labels
        if on == self._split_on and labels == self._split_labels:
            return
        self._split_on, self._split_labels = on, labels
        if not on and self._drag and self._drag[0] == "split":
            self._drag = None
        self._invalidate()

    def compare_shown(self):
        return self._split_geometry() is not None

    def compare_position(self):
        return self._split_at

    def set_compare_position(self, t):
        self._split_at = min(max(float(t), 0.0), 1.0)
        self._invalidate()

    def _split_geometry(self):
        """(x, (left, right), (top, bottom)) of the compare slider: its line, and the part
        of the picture it spans (what of it is in view, between the panels); or None."""
        if not self._split_on or self._pix is None or self.tool in ("crop", "mask"):
            return None
        left, top, w, h = self._image_rect()
        f = self._free
        a, b = max(left, f.left()), min(left + w, f.right())
        t, btm = max(top, f.top()), min(top + h, f.bottom())
        if b - a < 2.0 or btm - t < 2.0:
            return None
        return a + self._split_at * (b - a), (a, b), (t, btm)

    def _split_hit(self, x, y):
        geo = self._split_geometry()
        if geo is None:
            return False
        sx, _span, (t, btm) = geo
        cy = 0.5 * (t + btm)
        return (abs(x - sx) <= 8.0 and t <= y <= btm) or math.hypot(x - sx, y - cy) <= 20.0

    def _paint_split(self, p):
        geo = self._split_geometry()
        if geo is None:
            return
        sx, (a, b), (t, btm) = geo
        cy = 0.5 * (t + btm)
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor(0, 0, 0, 110), 3.0))           # a dark edge keeps the line clear on white
        p.drawLine(QPointF(sx, t), QPointF(sx, btm))
        p.setPen(QPen(QColor(255, 255, 255, 235), 1.5))
        p.drawLine(QPointF(sx, t), QPointF(sx, btm))
        r = 16.0                                              # the knob, with an arrow each way
        p.setPen(QPen(QColor(255, 255, 255, 220), 1.5))
        p.setBrush(QColor(22, 22, 24, 215))
        p.drawEllipse(QPointF(sx, cy), r, r)
        pen = QPen(QColor(255, 255, 255, 235), 1.6)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        for d in (-1.0, 1.0):
            tip = sx + d * 9.0
            p.drawPolyline(QPolygonF([QPointF(tip - d * 4.0, cy - 4.5), QPointF(tip, cy), QPointF(tip - d * 4.0, cy + 4.5)]))
        font = QFont(self.font())                            # which side is which, at the top
        font.setPixelSize(12)
        font.setWeight(QFont.Weight.Medium)
        p.setFont(font)
        fm = QFontMetricsF(font)
        for text, right_side in zip(self._split_labels, (False, True)):
            tw = fm.horizontalAdvance(text) + 16.0
            room = (b - sx) if right_side else (sx - a)
            if room < tw + 16.0:
                continue
            x = sx + 8.0 if right_side else sx - 8.0 - tw
            pill = QRectF(x, t + 8.0, tw, 22.0)
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor(22, 22, 24, 190))
            p.drawRoundedRect(pill, rad(11.0), rad(11.0))
            p.setPen(QColor(255, 255, 255, 235))
            p.drawText(pill, Qt.AlignmentFlag.AlignCenter, text)
        p.restore()

    def set_crop(self, crop):
        self._crop = tuple(float(v) for v in crop)
        self.update()

    def crop(self):
        return self._crop

    def dragging_crop(self):
        return bool(self._drag) and self._drag[0] == "crop"

    def set_aspect(self, k):
        """k = (crop height / frame height) / (crop width / frame width), or None for free."""
        self._aspect_k = k

    def zoom_percent(self):
        return self._zoom * 100.0

    def fit_percent(self):
        return self._fit_zoom() * 100.0

    def is_fit(self):
        return self._fit

    def request_fit(self):
        """Fit the next picture that is shown (used when its shape is about to change)."""
        self._fit = True

    def fit(self, animate=True):
        self._fit = True
        self._zoom = self._fit_zoom()
        self._cx = self._cy = 0.5
        self.zoomChanged.emit(self._zoom * 100.0)
        self._animate(animate)

    def set_zoom(self, zoom, at=None, animate=True):
        """Zoom keeping the point under `at` (widget x, y) fixed; default is the middle of the free area."""
        if self._pix is None:
            return
        fit = self._fit_zoom()
        zoom = min(max(zoom, min(fit, 1.0)), 16.0)       # never smaller than "fit" (or 100% for tiny crops)
        c = self._free.center()
        ax, ay = at if at else (c.x(), c.y())
        left, top, w, h = self._target_rect()
        u, v = (ax - left) / w, (ay - top) / h
        self._zoom = zoom
        self._fit = False
        s = zoom / self._dpr()
        w, h = self._fw * s, self._fh * s
        self._cx = (c.x() - (ax - u * w)) / w
        self._cy = (c.y() - (ay - v * h)) / h
        if abs(zoom - fit) <= fit * 0.001:
            self._zoom = fit
            self._fit = True
            self._cx = self._cy = 0.5
        self._clamp_centre()
        self.zoomChanged.emit(self._zoom * 100.0)
        self._animate(animate)

    def zoom_step(self, direction, at=None):
        self.set_zoom(self._zoom * (1.25 if direction > 0 else 0.8), at)

    def actual_size(self, at=None):
        self.set_zoom(1.0, at)

    # ----- painting -----
    def paintEvent(self, event):
        if self._scene_dirty or self._scene is None:
            self._render_scene()
        p = QPainter(self)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Source)    # the scene is opaque: a plain copy
        p.drawImage(QPointF(0, 0), self._scene)
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_SourceOver)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        clip = event.region()
        shadows = self._shadows_now()
        for (area, (rect, shadow, r, fade)) in shadows:
            if clip.intersects(area) and fade > 0.0:      # only those this repaint reaches
                p.setOpacity(min(1.0, fade))              # (a fading shadow is the same picture, fainter:
                paint_shadow(p, QRectF(*rect), r, shadow)  # no new blur for every step of the fade)
        p.setOpacity(1.0)
        if clip.rectCount() == 1 and clip.boundingRect().contains(self.rect()):
            self._shadows_drawn = shadows
        if self._pix is not None and self.tool == "crop":
            left, top, w, h = self._image_rect()
            self._paint_crop(p, left, top, w, h)
        if self._pix is not None and self.tool == "mask" and self._vmap is not None:
            self._paint_masks(p)
        self._paint_split(p)
        p.end()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._invalidate()

    @staticmethod
    def _shadow_spec(target):
        """(rect, kind, shadow, radius, fade) of a shadow_targets() entry."""
        rect, kind, extra = target[:3]
        fade = max(0.0, float(target[3])) if len(target) > 3 else 1.0
        spec = GLASS_KINDS[kind]
        shadow = (34.0, 60.0, -20.0, 0.7) if extra else spec["shadow"]
        return rect, kind, shadow, spec["r"], round(fade, 3)

    def _shadows_now(self):
        out = []
        for target in self.shadow_targets():
            rect, _kind, shadow, r, fade = self._shadow_spec(target)
            out.append((shadow_area(rect, shadow), (QRectF(rect).getRect(), shadow, r, fade)))
        return out

    def refresh_shadows(self):
        """A glass surface moved: repaint where its shadow was and where it is now, and
        nothing else (moving a widget repaints the place it left, but not its shadow,
        which reaches well beyond it, so a gliding scope used to leave a trail of
        shadows; and repainting every shadow made the panels redraw on every step)."""
        now = self._shadows_now()
        before = self._shadows_drawn
        region = QRegion()
        if before is None or len(before) != len(now):
            for area, _look in (before or []) + now:
                region += area
        else:
            for (a0, look0), (a1, look1) in zip(before, now):
                if look0 != look1:
                    region += a0
                    region += a1
        self._shadows_drawn = now
        if not region.isEmpty():
            self.update(region)

    def _crop_rect_px(self):
        left, top, w, h = self._image_rect()
        x0, y0, x1, y1 = self._crop
        return left + x0 * w, top + y0 * h, left + x1 * w, top + y1 * h

    def _paint_crop(self, p, left, top, w, h):
        cx0, cy0, cx1, cy1 = self._crop_rect_px()
        shade = QColor(0, 0, 0, 128)
        p.fillRect(QRectF(left, top, w, cy0 - top), shade)
        p.fillRect(QRectF(left, cy1, w, top + h - cy1), shade)
        p.fillRect(QRectF(left, cy0, cx0 - left, cy1 - cy0), shade)
        p.fillRect(QRectF(cx1, cy0, left + w - cx1, cy1 - cy0), shade)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.setPen(QPen(QColor(255, 255, 255, 150), 1.0))
        for i in (1, 2):
            x = cx0 + (cx1 - cx0) * i / 3.0
            y = cy0 + (cy1 - cy0) * i / 3.0
            p.drawLine(QPointF(x, cy0), QPointF(x, cy1))
            p.drawLine(QPointF(cx0, y), QPointF(cx1, y))
        p.setPen(QPen(QColor(255, 255, 255), 1.5))
        p.drawRect(QRectF(cx0, cy0, cx1 - cx0, cy1 - cy0))
        pen = QPen(QColor(255, 255, 255), 3.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        p.setPen(pen)
        n = min(18.0, (cx1 - cx0) / 3.0, (cy1 - cy0) / 3.0)
        for x, sx in ((cx0, 1.0), (cx1, -1.0)):
            for y, sy in ((cy0, 1.0), (cy1, -1.0)):
                p.drawLine(QPointF(x, y), QPointF(x + sx * n, y))
                p.drawLine(QPointF(x, y), QPointF(x, y + sy * n))
        mx, my = 0.5 * (cx0 + cx1), 0.5 * (cy0 + cy1)
        p.drawLine(QPointF(mx - n / 2.0, cy0), QPointF(mx + n / 2.0, cy0))
        p.drawLine(QPointF(mx - n / 2.0, cy1), QPointF(mx + n / 2.0, cy1))
        p.drawLine(QPointF(cx0, my - n / 2.0), QPointF(cx0, my + n / 2.0))
        p.drawLine(QPointF(cx1, my - n / 2.0), QPointF(cx1, my + n / 2.0))


    # ----- masks (v21.0.11) -----
    # Masks live on the sensor frame (see ViewMap); everything here is worked out in
    # sensor pixels, where lengths and angles are the same as on screen, then drawn.
    PIN = 6.5

    def set_masks(self, masks, sel, vmap, mode, brush):
        """What the mask tool shows: the masks, the selected one (index or None),
        where the picture lies on the sensor (ViewMap), the mode and the brush."""
        self._masks, self._msel, self._vmap = tuple(masks), sel, vmap
        self.mask_mode, self._brush = mode, dict(brush)
        if self.tool == "mask":
            if not (self._drag and self._drag[0] in ("mask", "paint", "draw")):
                self._apply_cursor(None)
            self.update()

    def _brush_on(self):
        sel = self._msel
        return self.mask_mode == "new_brush" or (
            self.mask_mode == "edit" and sel is not None and sel < len(self._masks)
            and self._masks[sel]["kind"] == "brush")

    def _w2s(self, x, y):
        """Widget point -> sensor pixels."""
        left, top, w, h = self._image_rect()
        s, t = self._vmap.to_sensor((x - left) / w, (y - top) / h)
        return s * self._vmap.sw, t * self._vmap.sh

    def _s2w(self, X, Y):
        left, top, w, h = self._image_rect()
        u, v = self._vmap.to_view(X / self._vmap.sw, Y / self._vmap.sh)
        return left + u * w, top + v * h

    def _scale(self):
        """Widget pixels per sensor pixel."""
        return self._vmap.view_scale(self._image_rect()[2])

    def _brush_radius(self):
        return self._brush["size"] * self._vmap.long * self._scale()

    def _shape(self, m):
        """A mask's shape in sensor pixels."""
        vm = self._vmap
        if m["kind"] == "linear":
            return (m["a"][0] * vm.sw, m["a"][1] * vm.sh), (m["b"][0] * vm.sw, m["b"][1] * vm.sh)
        if m["kind"] == "radial":
            a = math.radians(m["angle"])
            return ((m["c"][0] * vm.sw, m["c"][1] * vm.sh), m["rx"] * vm.long, m["ry"] * vm.long,
                    (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a)))
        return None

    def _pin(self, m):
        """Where a mask's pin sits (sensor pixels), or None (a brush mask not painted yet)."""
        if m["kind"] == "linear":
            (ax, ay), (bx, by) = self._shape(m)
            return 0.5 * (ax + bx), 0.5 * (ay + by)
        if m["kind"] == "radial":
            return self._shape(m)[0]
        for st in m["strokes"]:
            if not st["erase"] and st["pts"]:
                return st["pts"][0][0] * self._vmap.sw, st["pts"][0][1] * self._vmap.sh
        return None

    def _linear_lines(self, a, b):
        """The three lines of a linear gradient (where it is full, its middle, where it ends)
        as widget segments, long enough to cross the whole picture."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        n = math.hypot(dx, dy) or 1.0
        px, py = -dy / n * self._vmap.long * 3.0, dx / n * self._vmap.long * 3.0
        out = []
        for t in (0.0, 0.5, 1.0):
            cx, cy = a[0] + dx * t, a[1] + dy * t
            out.append((self._s2w(cx - px, cy - py), self._s2w(cx + px, cy + py)))
        return out

    def _ellipse_points(self, c, rx, ry, ax, ay, k=1.0, n=72):
        pts = []
        for i in range(n):
            t = 2.0 * math.pi * i / n
            ex, ey = math.cos(t) * rx * k, math.sin(t) * ry * k
            pts.append(QPointF(*self._s2w(c[0] + ex * ax[0] + ey * ay[0], c[1] + ex * ax[1] + ey * ay[1])))
        return pts

    def _radial_handles(self, m):
        c, rx, ry, ax, ay = self._shape(m)
        return {"rx+": (c[0] + rx * ax[0], c[1] + rx * ax[1]), "rx-": (c[0] - rx * ax[0], c[1] - rx * ax[1]),
                "ry+": (c[0] + ry * ay[0], c[1] + ry * ay[1]), "ry-": (c[0] - ry * ay[0], c[1] - ry * ay[1])}

    @staticmethod
    def _seg_dist(x, y, p0, p1):
        (x0, y0), (x1, y1) = p0, p1
        dx, dy = x1 - x0, y1 - y0
        n = dx * dx + dy * dy
        t = 0.0 if n < 1e-9 else min(1.0, max(0.0, ((x - x0) * dx + (y - y0) * dy) / n))
        return math.hypot(x - (x0 + t * dx), y - (y0 + t * dy))

    def _mask_hit(self, x, y):
        """What the pointer is over: (part, index). Parts of the selected mask first:
        'move', 'a', 'b', 'turn' (linear), 'move', 'rx+' ... 'ry-', 'edge' (radial);
        then any mask's pin ('pin'). None over nothing."""
        r = self.PIN + 4.0
        sel = self._msel
        if self.mask_mode == "edit" and sel is not None and sel < len(self._masks):
            m = self._masks[sel]
            pin = self._pin(m)
            if pin is not None and math.hypot(*(q - w for q, w in zip((x, y), self._s2w(*pin)))) <= r:
                return ("move", sel)
            if m["kind"] == "linear":
                lines = self._linear_lines(*self._shape(m))
                for part, seg in zip(("a", "turn", "b"), lines):
                    if self._seg_dist(x, y, *seg) <= 5.0:
                        return (part, sel)
            elif m["kind"] == "radial":
                for part, pt in self._radial_handles(m).items():
                    if math.hypot(x - self._s2w(*pt)[0], y - self._s2w(*pt)[1]) <= r:
                        return (part, sel)
                c, rx, ry, ax, ay = self._shape(m)
                X, Y = self._w2s(x, y)
                u = ((X - c[0]) * ax[0] + (Y - c[1]) * ax[1]) / max(rx, 1e-6)
                v = ((X - c[0]) * ay[0] + (Y - c[1]) * ay[1]) / max(ry, 1e-6)
                d = math.hypot(u, v)
                if abs(d - 1.0) * min(rx, ry) * self._scale() <= 6.0:
                    return ("edge", sel)
                if d < 1.0 and not self._brush_on():
                    return ("move", sel)
        for i, m in enumerate(self._masks):
            pin = self._pin(m)
            if i != sel and pin is not None:
                px, py = self._s2w(*pin)
                if math.hypot(x - px, y - py) <= r:
                    return ("pin", i)
        return None

    def _dragged_mask(self, drag, x, y):
        """The selected mask's new shape for a drag of one of its parts to (x, y)."""
        _, part, i, sx, sy, m = drag
        vm = self._vmap
        X0, Y0 = self._w2s(sx, sy)
        X, Y = self._w2s(x, y)
        dX, dY = X - X0, Y - Y0
        out = dict(m)
        if m["kind"] == "linear":
            a, b = self._shape(m)
            ux, uy = b[0] - a[0], b[1] - a[1]
            n = math.hypot(ux, uy) or 1.0
            ux, uy = ux / n, uy / n
            if part == "move":
                a, b = (a[0] + dX, a[1] + dY), (b[0] + dX, b[1] + dY)
            elif part in ("a", "b"):                    # an outer line slides along the gradient
                d = dX * ux + dY * uy
                if part == "a":
                    d = min(d, n - 2.0)
                    a = (a[0] + d * ux, a[1] + d * uy)
                else:
                    d = max(d, 2.0 - n)
                    b = (b[0] + d * ux, b[1] + d * uy)
            elif part == "turn":                        # the middle line turns it about its middle
                mx, my = 0.5 * (a[0] + b[0]), 0.5 * (a[1] + b[1])
                t = math.atan2(Y - my, X - mx) - math.atan2(Y0 - my, X0 - mx)
                ct, st = math.cos(t), math.sin(t)
                a = (mx + (a[0] - mx) * ct - (a[1] - my) * st, my + (a[0] - mx) * st + (a[1] - my) * ct)
                b = (mx + (b[0] - mx) * ct - (b[1] - my) * st, my + (b[0] - mx) * st + (b[1] - my) * ct)
            out["a"], out["b"] = list(vm.from_sensor_px(*a)), list(vm.from_sensor_px(*b))
        elif m["kind"] == "radial":
            c, rx, ry, ax, ay = self._shape(m)
            if part == "move":
                out["c"] = list(vm.from_sensor_px(c[0] + dX, c[1] + dY))
            elif part in ("rx+", "rx-", "ry+", "ry-"):
                axis = ax if part[1] == "x" else ay
                r = abs((X - c[0]) * axis[0] + (Y - c[1]) * axis[1])
                out["r" + part[1]] = min(max(r / vm.long, 0.002), 4.0)
            elif part == "edge":
                t = math.atan2(Y - c[1], X - c[0]) - math.atan2(Y0 - c[1], X0 - c[0])
                out["angle"] = (m["angle"] + math.degrees(t)) % 360.0
        return out

    def _drawn_mask(self, kind, sx, sy, x, y):
        """A gradient drawn from (sx, sy) to (x, y). A click with no drag gives a medium one."""
        vm = self._vmap
        if math.hypot(x - sx, y - sy) < 4.0:
            if kind == "linear":
                a, b = self._w2s(sx, sy - 60.0), self._w2s(sx, sy + 60.0)
            else:
                c = self._w2s(sx, sy)
                r = 90.0 / self._scale() / vm.long
                return new_mask("radial", "", c=list(vm.from_sensor_px(*c)), rx=r, ry=r, angle=0.0)
        else:
            a, b = self._w2s(sx, sy), self._w2s(x, y)
        if kind == "linear":
            return new_mask("linear", "", a=list(vm.from_sensor_px(*a)), b=list(vm.from_sensor_px(*b)))
        c = self._w2s(sx, sy)
        ex = self._w2s(sx + 1.0, sy)                  # the screen's across, on the sensor
        angle = math.degrees(math.atan2(ex[1] - c[1], ex[0] - c[0]))
        k = 1.0 / self._scale() / vm.long
        return new_mask("radial", "", c=list(vm.from_sensor_px(*c)), rx=max(abs(x - sx), 4.0) * k,
                        ry=max(abs(y - sy), 4.0) * k, angle=angle % 360.0)

    def _paint_masks(self, p):
        p.save()
        left, top, w, h = self._image_rect()
        p.setClipRect(QRectF(left, top, w, h))
        drag = self._drag
        sel = self._msel
        shown = list(self._masks)
        if drag and drag[0] == "draw":
            shown.append(self._drawn_mask(drag[1], drag[2], drag[3], drag[4], drag[5]))
            sel = len(shown) - 1
        outline = QPen(black(0.45), 3.2)
        outline.setCapStyle(Qt.PenCapStyle.RoundCap)
        if sel is not None and sel < len(shown) and self.mask_mode in ("edit", "new_linear", "new_radial"):
            m = shown[sel]
            if m["kind"] == "linear":
                for i, (p0, p1) in enumerate(self._linear_lines(*self._shape(m))):
                    pen = QPen(white(0.95 if i != 1 else 0.7), 1.4 if i != 1 else 1.0)
                    if i == 1:
                        pen.setStyle(Qt.PenStyle.DashLine)
                    for pn in (outline, pen):
                        p.setPen(pn)
                        p.drawLine(QPointF(*p0), QPointF(*p1))
            elif m["kind"] == "radial":
                c, rx, ry, ax, ay = self._shape(m)
                outer = QPolygonF(self._ellipse_points(c, rx, ry, ax, ay))
                for pn in (outline, QPen(white(0.95), 1.4)):
                    p.setPen(pn)
                    p.drawPolygon(outer)
                f = m["feather"] / 100.0
                if 0.02 < f < 0.98:
                    pen = QPen(white(0.7), 1.0)
                    pen.setStyle(Qt.PenStyle.DashLine)
                    p.setPen(pen)
                    p.drawPolygon(QPolygonF(self._ellipse_points(c, rx, ry, ax, ay, 1.0 - f)))
                p.setPen(QPen(black(0.5), 1.0))
                p.setBrush(QColor(255, 255, 255))
                for pt in self._radial_handles(m).values():
                    p.drawEllipse(QPointF(*self._s2w(*pt)), 4.0, 4.0)
        p.setClipping(False)
        for i, m in enumerate(shown):                 # the pins: the selected one filled with the accent
            pin = self._pin(m)
            if pin is None:
                continue
            at = QPointF(*self._s2w(*pin))
            if not QRectF(left, top, w, h).adjusted(-2, -2, 2, 2).contains(at):
                continue
            on = m.get("on", True)
            p.setPen(QPen(black(0.55), 1.0))
            p.setBrush(black(0.35))
            p.drawEllipse(at, self.PIN + 1.5, self.PIN + 1.5)
            p.setPen(QPen(QColor(255, 255, 255, 240 if on else 150), 1.6))
            p.setBrush(accent() if i == sel else (white(0.3) if on else Qt.BrushStyle.NoBrush))
            p.drawEllipse(at, self.PIN, self.PIN)
        if drag and drag[0] == "paint" and len(drag[1]["pts"]):
            r = self._brush_radius()
            path = QPainterPath(QPointF(*self._s2w(drag[1]["pts"][0][0] * self._vmap.sw,
                                                   drag[1]["pts"][0][1] * self._vmap.sh)))
            for q in drag[1]["pts"][1:]:
                path.lineTo(QPointF(*self._s2w(q[0] * self._vmap.sw, q[1] * self._vmap.sh)))
            if len(drag[1]["pts"]) == 1:
                path.lineTo(path.currentPosition() + QPointF(0.01, 0.0))
            pen = QPen(QColor(0, 0, 0, 90) if drag[1]["erase"] else QColor(*MASK_OVERLAY, 110), 2.0 * r)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setClipRect(QRectF(left, top, w, h))
            p.strokePath(path, pen)
            p.setClipping(False)
        if self._hover_at is not None and self._brush_on():
            r = self._brush_radius()
            inner = r * (1.0 - self._brush["feather"] / 100.0)
            at = QPointF(*self._hover_at)
            p.setBrush(Qt.BrushStyle.NoBrush)
            for rad, style in ((r, Qt.PenStyle.SolidLine), (inner, Qt.PenStyle.DashLine)):
                if rad < 1.5:
                    continue
                p.setPen(QPen(black(0.5), 2.6))
                p.drawEllipse(at, rad, rad)
                pen = QPen(white(0.9), 1.1)
                pen.setStyle(style)
                p.setPen(pen)
                p.drawEllipse(at, rad, rad)
        p.restore()

    def _brush_area(self, at):
        if at is None:
            return QRect()
        r = int(self._brush_radius()) + 6
        return QRect(int(at[0]) - r, int(at[1]) - r, 2 * r, 2 * r)

    def _mask_press(self, x, y, event):
        """Left button with the mask tool. True when it was used (else it pans)."""
        vm = self._vmap
        if vm is None:
            return False
        mode = self.mask_mode
        if mode in ("new_linear", "new_radial"):
            self._drag = ("draw", mode[4:], x, y, x, y)
            return True
        hit = self._mask_hit(x, y)
        if hit is not None and hit[0] == "pin":
            self.maskSelected.emit(hit[1])
            return True
        if hit is not None and not self._brush_on():
            self._drag = ("mask", hit[0], hit[1], x, y, self._masks[hit[1]])
            return True
        if self._brush_on():
            left, top, w, h = self._image_rect()
            if not (left <= x <= left + w and top <= y <= top + h):
                return False
            erase = bool(self._brush["erase"]) or bool(event.modifiers() & Qt.KeyboardModifier.AltModifier)
            st = {"pts": [list(vm.from_sensor_px(*self._w2s(x, y)))], "size": self._brush["size"],
                  "feather": self._brush["feather"], "erase": erase}
            self._drag = ("paint", st)
            self.update(self._brush_area((x, y)))
            return True
        if hit is not None:
            self._drag = ("mask", hit[0], hit[1], x, y, self._masks[hit[1]])
            return True
        return False

    def _mask_move(self, x, y):
        drag = self._drag
        if drag[0] == "mask":
            self.maskChanged.emit(drag[2], self._dragged_mask(drag, x, y))
        elif drag[0] == "draw":
            self._drag = drag[:4] + (x, y)
            self.update()
        elif drag[0] == "paint":
            st = drag[1]
            vm = self._vmap
            X, Y = self._w2s(x, y)
            lx, ly = st["pts"][-1][0] * vm.sw, st["pts"][-1][1] * vm.sh
            r = st["size"] * vm.long
            if math.hypot(X - lx, Y - ly) >= max(1.0, 0.15 * r) and len(st["pts"]) < 20000:
                st["pts"].append(list(vm.from_sensor_px(X, Y)))
            old, self._hover_at = self._hover_at, (x, y)
            self.update()

    def _mask_release(self, drag, x, y):
        if drag[0] == "draw":
            m = self._drawn_mask(drag[1], drag[2], drag[3], x, y)
            self.update()
            self.maskCreated.emit(m)
        elif drag[0] == "paint":
            self.update()
            self.strokePainted.emit(drag[1])
        elif drag[0] == "mask" and (x, y) != (drag[3], drag[4]):
            self.maskChanged.emit(drag[2], self._dragged_mask(drag, x, y))

    # ----- mouse -----
    def _hit(self, x, y):
        """Which part of the crop frame is under the pointer: a handle name, 'move' or None."""
        cx0, cy0, cx1, cy1 = self._crop_rect_px()
        r = self.HANDLE
        if x < cx0 - r or x > cx1 + r or y < cy0 - r or y > cy1 + r:
            return None
        name = ""
        if abs(y - cy0) <= r:
            name += "t"
        elif abs(y - cy1) <= r:
            name += "b"
        if abs(x - cx0) <= r:
            name += "l"
        elif abs(x - cx1) <= r:
            name += "r"
        return name or "move"

    def _apply_cursor(self, hit):
        shape = Qt.CursorShape.OpenHandCursor if self._pix is not None else Qt.CursorShape.ArrowCursor
        if self._drag and self._drag[0] == "pan":
            shape = Qt.CursorShape.ClosedHandCursor
        elif (self._drag and self._drag[0] == "split") or hit == "split":
            shape = Qt.CursorShape.SizeHorCursor
        elif self.tool == "pick" and self._pix is not None:
            shape = Qt.CursorShape.CrossCursor
        elif self.tool == "mask" and self._pix is not None and self._vmap is not None:
            if self._drag and self._drag[0] == "mask":
                shape = Qt.CursorShape.ClosedHandCursor
            elif hit:
                shape = Qt.CursorShape.PointingHandCursor
            elif self.mask_mode != "edit" or self._brush_on():
                shape = Qt.CursorShape.CrossCursor
        elif self.tool == "crop" and hit:
            shape = {"move": Qt.CursorShape.SizeAllCursor,
                     "l": Qt.CursorShape.SizeHorCursor, "r": Qt.CursorShape.SizeHorCursor,
                     "t": Qt.CursorShape.SizeVerCursor, "b": Qt.CursorShape.SizeVerCursor,
                     "tl": Qt.CursorShape.SizeFDiagCursor, "br": Qt.CursorShape.SizeFDiagCursor,
                     "tr": Qt.CursorShape.SizeBDiagCursor, "bl": Qt.CursorShape.SizeBDiagCursor}[hit]
        self.setCursor(QCursor(shape))

    def mousePressEvent(self, event):
        self.setFocus()
        if self._pix is None:
            return
        pos = event.position()
        x, y = pos.x(), pos.y()
        button = event.button()
        if button == Qt.MouseButton.LeftButton and self._split_hit(x, y):
            self._drag = ("split",)
            self._apply_cursor(None)
            return
        if button == Qt.MouseButton.LeftButton and self.tool == "crop":
            hit = self._hit(x, y)
            if hit:
                self._drag = ("crop", hit, x, y, self._crop)
                return
        if button == Qt.MouseButton.LeftButton and self.tool == "pick":
            self._drag = ("pick", x, y)
            return
        if button == Qt.MouseButton.LeftButton and self.tool == "mask" and self._mask_press(x, y, event):
            self._apply_cursor(None)
            return
        if button in (Qt.MouseButton.LeftButton, Qt.MouseButton.MiddleButton):
            self._set_now()
            self._drag = ("pan", x, y, self._cx, self._cy)
            self._apply_cursor(None)

    def mouseMoveEvent(self, event):
        pos = event.position()
        x, y = pos.x(), pos.y()
        if self.tool == "mask" and self._pix is not None and self._vmap is not None \
                and (not self._drag or self._drag[0] == "pan"):
            old, self._hover_at = self._hover_at, (x, y)
            if self._brush_on():
                self.update(self._brush_area(old).united(self._brush_area(self._hover_at)))
        if not self._drag:
            if self._pix is not None:
                hit = self._hit(x, y) if self.tool == "crop" else (
                    self._mask_hit(x, y) if self.tool == "mask" and self._vmap is not None else (
                        "split" if self._split_hit(x, y) else None))
                self._apply_cursor(hit)
            return
        if self._drag[0] == "split":
            geo = self._split_geometry()
            if geo is not None:
                a, b = geo[1]
                self.set_compare_position((x - a) / (b - a))
            return
        if self._drag[0] in ("mask", "draw", "paint"):
            self._mask_move(x, y)
            return
        left, top, w, h = self._image_rect()
        if self._drag[0] == "pan":
            _, sx, sy, cx, cy = self._drag
            self._cx, self._cy = cx - (x - sx) / w, cy - (y - sy) / h
            self._fit = False
            self._clamp_centre()
            self._set_now()
        elif self._drag[0] == "crop":
            _, hit, sx, sy, start = self._drag
            self._crop = self._dragged_crop(hit, start, (x - sx) / w, (y - sy) / h)
            self.cropChanged.emit(self._crop)
            self.update()

    def _dragged_crop(self, hit, start, du, dv):
        x0, y0, x1, y1 = start
        m = self.MIN_CROP
        if hit == "move":
            du = min(max(du, -x0), 1.0 - x1)
            dv = min(max(dv, -y0), 1.0 - y1)
            return (x0 + du, y0 + dv, x1 + du, y1 + dv)
        if "l" in hit:
            x0 = min(max(x0 + du, 0.0), x1 - m)
        if "r" in hit:
            x1 = max(min(x1 + du, 1.0), x0 + m)
        if "t" in hit:
            y0 = min(max(y0 + dv, 0.0), y1 - m)
        if "b" in hit:
            y1 = max(min(y1 + dv, 1.0), y0 + m)
        rect = (x0, y0, x1, y1)
        return constrain_aspect(rect, hit, self._aspect_k) if self._aspect_k else rect

    def mouseReleaseEvent(self, event):
        drag, self._drag = self._drag, None
        if not drag:
            return
        pos = event.position()
        x, y = pos.x(), pos.y()
        if drag[0] == "split":
            self._apply_cursor("split" if self._split_hit(x, y) else None)
            return
        if drag[0] == "crop":
            self.cropFinished.emit()
        elif drag[0] in ("mask", "draw", "paint"):
            self._mask_release(drag, x, y)
            self._apply_cursor(self._mask_hit(x, y) if self._vmap is not None else None)
            return
        elif drag[0] == "pick" and abs(x - drag[1]) < 5 and abs(y - drag[2]) < 5:
            left, top, w, h = self._image_rect()
            u, v = (x - left) / w, (y - top) / h
            if 0.0 <= u <= 1.0 and 0.0 <= v <= 1.0:
                self.pointPicked.emit(u, v)
        self._apply_cursor(self._hit(x, y) if self.tool == "crop" else None)

    def mouseDoubleClickEvent(self, event):
        if self._pix is None or self.tool == "pick" or (self.tool == "mask" and (
                self.mask_mode != "edit" or self._brush_on() or self._mask_hit(event.position().x(),
                                                                               event.position().y()))):
            if self.tool == "mask":                # a double click is two clicks: let the second one act
                self.mousePressEvent(event)
            return
        pos = event.position()
        if self._split_hit(pos.x(), pos.y()):          # the compare slider: back to the middle
            self._drag = None
            self.set_compare_position(0.5)
            return
        if self.tool == "crop" and self._hit(pos.x(), pos.y()):
            self._drag = None
            self.applyRequested.emit()
            return
        if self._fit:
            self.actual_size((pos.x(), pos.y()))
        else:
            self.fit()

    def wheelEvent(self, event):
        if self._pix is None:
            return
        dy = event.angleDelta().y()
        if dy:
            pos = event.position()                       # each notch lands at once: no glide to wait for
            self.set_zoom(self._zoom * (1.2 ** (dy / 120.0)), (pos.x(), pos.y()), animate=False)
        event.accept()

    def keyPressEvent(self, event):
        key = event.key()
        if self.tool == "mask" and key in (Qt.Key.Key_Delete, Qt.Key.Key_Backspace) and not event.modifiers():
            self.maskDeleteRequested.emit()
        elif self.tool != "pan" and key in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Escape):
            self.applyRequested.emit()
        else:
            super().keyPressEvent(event)

    def leaveEvent(self, event):
        if self._hover_at is not None:
            old, self._hover_at = self._hover_at, None
            if self.tool == "mask":
                self.update(self._brush_area(old))
        super().leaveEvent(event)


# ---------------------------------------------------------------------
# Scopes: histogram, waveform, RGB parade, vectorscope
# ---------------------------------------------------------------------

SCOPE_TYPES = ["Histogram", "Waveform", "RGB parade", "Vectorscope"]
SCOPE_DEFAULTS = {"type": "Histogram", "channels": "RGB", "scale": "Linear", "bins": 256, "clip": True,
                  "size": 100, "gain": 85, "graticule": True, "corner": "tl", "visible": True,
                  # moving it: a flick carries it on to the corner it was heading for (momentum: how far,
                  # 0..100), then it settles there (glide: how quickly, 0..100; bounce: overshoot, 0..100)
                  "flick": True, "momentum": 50, "glide": 50, "bounce": 0}


def scope_spring(glide, bounce):
    """Stiffness and damping of the scope's glide into its corner. Glide 50 with no bounce
    is the calm motion it always had (k 440, critically damped)."""
    k = 440.0 * 4.0 ** ((float(glide) - 50.0) / 50.0)
    zeta = 1.0 - 0.85 * max(0.0, min(100.0, float(bounce))) / 100.0
    return k, 2.0 * zeta * math.sqrt(k)


def flick_speed(momentum):
    """How fast (px/s) a release has to be to count as a flick: 1500 px/s at momentum 0,
    down to 150 at 100 (a gentle flick carries it)."""
    m = max(0.0, min(100.0, float(momentum))) / 100.0
    return 150.0 + (1.0 - m) * 1350.0


def flick_target(centre, velocity, corners, area, momentum=50, flick=True):
    """The corner a scope let go at `centre` (QPointF) while moving at `velocity`
    ((vx, vy), px/s) settles in. corners: {corner: QPointF where its centre sits there};
    area: the QRectF they share. A flick (fast enough for the momentum setting) goes to
    the corner that lies most nearly in the direction it was flicked; otherwise, or with
    flick off or momentum 0, it is the nearest corner (the quarter of the area it is in)."""
    vx, vy = velocity
    speed = math.hypot(vx, vy)
    if flick and momentum > 0 and speed >= flick_speed(momentum):
        best, best_cos = None, -2.0
        for key, pt in corners.items():
            dx, dy = pt.x() - centre.x(), pt.y() - centre.y()
            d = math.hypot(dx, dy)
            if d < 24.0:                         # (the corner it is already in has no direction)
                continue
            cos = (dx * vx + dy * vy) / (d * speed)
            if cos > best_cos:
                best, best_cos = key, cos
        if best is not None and best_cos > 0.0:  # never back against the flick
            return best
    return ("t" if centre.y() < area.center().y() else "b") + ("l" if centre.x() < area.center().x() else "r")


def glide_velocity(velocity, centre, target, k):
    """The release velocity carried into the glide: its part toward the target, no more
    than the glide can stop without overshooting (so a short flick does not leave the window)."""
    dx, dy = target.x() - centre.x(), target.y() - centre.y()
    d = math.hypot(dx, dy)
    if d < 1.0:
        return 0.0, 0.0
    ux, uy = dx / d, dy / d
    along = velocity[0] * ux + velocity[1] * uy
    along = max(0.0, min(along, 0.9 * math.sqrt(k) * d))
    return along * ux, along * uy


def scope_sample(img8, target=200_000):
    """A smaller copy of the picture for the scopes (every n-th pixel)."""
    if img8 is None or img8.size == 0:
        return None
    step = max(1, int(math.sqrt(img8.shape[0] * img8.shape[1] / float(target))))
    return np.ascontiguousarray(img8[::step, ::step])


def scope_histogram(sample):
    px = sample.reshape(-1, 3)
    r, g, b = px[:, 0], px[:, 1], px[:, 2]
    rgb = [np.bincount(ch, minlength=256)[:256].astype(np.float64) for ch in (r, g, b)]
    luma = (r * 0.2126 + g * 0.7152 + b * 0.0722 + 0.5).astype(np.int64)
    lum = np.bincount(np.clip(luma, 0, 255), minlength=256)[:256].astype(np.float64)
    n = float(max(1, px.shape[0]))
    clip_lo = float(np.count_nonzero((r == 0) & (g == 0) & (b == 0))) / n      # (all/any over axis 1
    clip_hi = float(np.count_nonzero((r == 255) | (g == 255) | (b == 255))) / n  # is several times slower)
    return {"r": rgb[0], "g": rgb[1], "b": rgb[2], "l": lum, "clip_lo": clip_lo, "clip_hi": clip_hi}


def scope_data(img8, kind):
    """What the scope shows for a picture, worked out on a render thread so the window
    only has to draw it. kind = (scope type, gain %), or None when the scope is hidden."""
    if kind is None or img8 is None:
        return None
    sample = scope_sample(img8)
    if sample is None:
        return None
    t, gain = kind
    pic = scope_image(sample, t, float(gain) / 100.0) if t != "Histogram" else None
    return {"sample": sample, "hist": scope_histogram(sample), "kind": (t, int(gain)), "img": pic}


def _wave_counts(values, cols, ncols, rows=128):
    v = (values.astype(np.int64) * rows) // 256
    return np.bincount((rows - 1 - v) * ncols + cols, minlength=rows * ncols)[:rows * ncols].reshape(rows, ncols)


def _tone(counts, gain=1.0):
    peak = max(1.0, float(np.percentile(counts[counts > 0], 99))) if (counts > 0).any() else 1.0
    return np.clip(np.log1p(counts) / np.log1p(peak) * gain, 0.0, 1.0)


def scope_image(sample, kind, gain=0.85):
    """The scope picture as an RGBA QImage: waveform (RGB overlay), RGB parade or vectorscope."""
    h, w = sample.shape[:2]
    if kind == "Vectorscope":
        n = 160
        px = sample.reshape(-1, 3).astype(np.float32) / 255.0
        cb = -0.168736 * px[:, 0] - 0.331264 * px[:, 1] + 0.5 * px[:, 2]
        cr = 0.5 * px[:, 0] - 0.418688 * px[:, 1] - 0.081312 * px[:, 2]
        xi = np.clip(((cb * 1.6 + 0.5) * (n - 1)).astype(np.int64), 0, n - 1)
        yi = np.clip(((0.5 - cr * 1.6) * (n - 1)).astype(np.int64), 0, n - 1)
        counts = np.bincount(yi * n + xi, minlength=n * n)[:n * n].reshape(n, n).astype(np.float32)
        t = _tone(counts, 1.0)
        ys, xs = np.mgrid[0:n, 0:n].astype(np.float32)
        cbg = (xs / (n - 1) - 0.5) / 1.6
        crg = (0.5 - ys / (n - 1)) / 1.6
        y0 = 0.6
        r = y0 + 1.402 * crg
        g = y0 - 0.344136 * cbg - 0.714136 * crg
        b = y0 + 1.772 * cbg
        col = np.clip(np.stack([r, g, b], axis=2), 0, 1) * 0.6 + 0.4
        rgba_ = np.zeros((n, n, 4), np.float32)
        a = np.clip(t * gain * 1.2, 0, 1)
        rgba_[:, :, :3] = col * a[:, :, None]
        rgba_[:, :, 3] = a
    else:
        ncols = 256
        cols = np.broadcast_to((np.arange(w) * ncols // max(1, w))[None, :], (h, w)).ravel()
        colours = ((1.0, 0.33, 0.33), (0.35, 1.0, 0.45), (0.35, 0.6, 1.0))
        if kind == "RGB parade":
            third = ncols // 3
            pc = np.broadcast_to((np.arange(w) * third // max(1, w))[None, :], (h, w)).ravel()
            out = np.zeros((128, third * 3, 3), np.float32)
            for c in range(3):
                t = _tone(_wave_counts(sample[:, :, c].ravel(), pc, third), 1.0)
                out[:, c * third:(c + 1) * third, :] = t[:, :, None] * np.array(colours[c], np.float32)
        else:
            out = np.zeros((128, ncols, 3), np.float32)
            for c in range(3):
                t = _tone(_wave_counts(sample[:, :, c].ravel(), cols, ncols), 1.0)
                out += t[:, :, None] * np.array(colours[c], np.float32) * 0.75
        a = np.clip(out.max(axis=2) * gain * 1.15, 0, 1)
        rgb_ = np.clip(out, 0, 1)
        rgba_ = np.zeros(out.shape[:2] + (4,), np.float32)
        rgba_[:, :, :3] = rgb_ * np.clip(gain * 1.15, 0, 1)
        rgba_[:, :, 3] = a
        rgba_[:, :, :3] = np.minimum(rgba_[:, :, :3], a[:, :, None])
    arr = np.ascontiguousarray((np.clip(rgba_, 0, 1) * 255).astype(np.uint8))
    hh, ww = arr.shape[:2]
    return QImage(arr.data, ww, hh, 4 * ww, QImage.Format.Format_RGBA8888_Premultiplied).copy()


class ScopeHud(GlassMixin, QWidget):
    """The floating scope. Drag it anywhere; let go and it springs into the
    nearest corner. Right-click (or Enter) for its options."""
    optionsRequested = Signal()
    cornerChanged = Signal(str)
    M = 14                                    # room around the glass for the wobble

    def __init__(self, parent):
        super().__init__(parent)
        self.glass_kind = "hud"
        self.opts = dict(SCOPE_DEFAULTS)
        self._sample = None
        self._hist = None
        self._img = None
        self._img_key = None
        self._drag = None
        self._dragging = False
        self._skew = 0.0
        self._wob = 1.0                        # 0..1 progress of the landing wobble
        self._place = None                     # callable(corner) -> QPoint (top-left of the widget)
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        self.setToolTip("Drag to move it to another corner. Right-click or press Enter for options.")
        self._drv = SpringDriver(self._frame, on_step=self._step)
        self._x = self._drv.spring(0.0, 220, 18, 0.2)
        self._y = self._drv.spring(0.0, 220, 18, 0.2)
        self._tune_glide()
        self._trail = collections.deque(maxlen=12)        # (time, global x, global y) while dragged
        self._sk = self._drv.spring(0.0, 300, 14, 0.02)
        self._appear = self._drv.spring(1.0, 300, 26, 0.004)
        self._resize_to_fit()

    # ----- size -----
    def body_size(self):
        k = float(self.opts["size"]) / 100.0
        W = int(round(232 * k))
        if self.opts["type"] == "Vectorscope":
            ph = W - 18
        else:
            ph = int(round(78 * k))
        return W, ph + 17

    def _resize_to_fit(self):
        w, h = self.body_size()
        self.resize(w + 2 * self.M, h + 2 * self.M)

    def glass_rect(self):
        return QRectF(self.M, self.M, self.width() - 2 * self.M, self.height() - 2 * self.M)

    def glass_geometry(self):
        """The glass body in parent coordinates (for its shadow)."""
        return QRectF(self.geometry()).adjusted(self.M, self.M, -self.M, -self.M)

    def _tune_glide(self):
        k, c = scope_spring(self.opts.get("glide", 50), self.opts.get("bounce", 0))
        for s in (self._x, self._y):
            s.k, s.c, s.own = k, c, True

    def release_velocity(self, now=None):
        """How fast (px/s, x and y) the pointer was moving as it let go: over the last
        80 ms of the drag, and nothing if it had come to rest first."""
        tr = self._trail
        if len(tr) < 2:
            return 0.0, 0.0
        now = time.monotonic() if now is None else now
        t1, x1, y1 = tr[-1]
        if now - t1 > 0.06:                      # it stopped before letting go
            return 0.0, 0.0
        t0, x0, y0 = next(((t, x, y) for t, x, y in tr if t1 - t <= 0.08), tr[0])
        if t1 - t0 < 0.008:
            t0, x0, y0 = tr[-2]
        dt = max(0.008, t1 - t0)
        return (x1 - x0) / dt, (y1 - y0) / dt

    def set_options(self, **kw):
        self.opts.update(kw)
        self._tune_glide()
        self._img_key = None
        self._resize_to_fit()
        self._recompute()
        if self._place is not None:
            self.move_to_corner(animate=True)
        self.update()

    # ----- data -----
    def set_image(self, img8, data=None):
        """data: what scope_data() worked out on a render thread, else it is done here."""
        if data is not None:
            self._sample, self._hist = data["sample"], data["hist"]
            t, gain = data["kind"]
            self._img = data["img"]
            self._img_key = (t, gain, id(self._sample)) if t != "Histogram" else ("Histogram", id(self._sample))
        else:
            self._sample = scope_sample(img8)
            self._hist = None
            self._img_key = None
        self._recompute()
        self.update()

    def data_kind(self):
        """What a render thread should work out for this scope: (type, gain), or None."""
        if not self.isVisible() and not self.opts.get("visible", True):
            return None
        return self.opts["type"], int(self.opts["gain"])

    def clip_fractions(self):
        if self._hist is None:
            return 0.0, 0.0
        return self._hist["clip_lo"], self._hist["clip_hi"]

    def _recompute(self):
        if self._sample is None:
            self._hist = None
            self._img = None
            return
        if self._hist is None:
            self._hist = scope_histogram(self._sample)
        t = self.opts["type"]
        if t != "Histogram":
            key = (t, int(self.opts["gain"]), id(self._sample))
            if key != self._img_key:
                self._img = scope_image(self._sample, t, float(self.opts["gain"]) / 100.0)
                self._img_key = key
        else:
            self._img_key = ("Histogram", id(self._sample))

    # ----- placement -----
    def corner(self):
        return self.opts["corner"]

    def move_to_corner(self, animate=True):
        if self._place is None:
            return
        target = self._place(self.opts["corner"])
        self._x.target, self._y.target = float(target.x()), float(target.y())
        if animate and motion_on() and self.isVisible():
            self._x.x, self._y.x = float(self.x()), float(self.y())
            self._drv.kick()
        else:
            self._x.snap()
            self._y.snap()
            self.move(target)

    def _frame(self):
        moved = False
        if not self._dragging:
            pos = QPoint(int(round(self._x.x)), int(round(self._y.x)))
            if pos != self.pos():
                self.move(pos)
                moved = True
        a = self.appear_amount()
        if moved or a != getattr(self, "_shadow_fade", 1.0):
            self._shadow_fade = a
            self._shadow_moved()
        self.update()

    def _shadow_moved(self):
        parent = self.parentWidget()
        if parent is not None and hasattr(parent, "canvas"):
            parent.canvas.refresh_shadows()

    def _step(self, dt):
        if self._wob < 1.0:
            self._wob = min(1.0, self._wob + dt / 0.7)

    # ----- appearing: the live glass fades and grows in from its corner -----
    def appear(self):
        """Show with the glass rendering live from the first frame (a still picture
        of the scope, moved and scaled, showed a stale backdrop and square corners)."""
        self._appear.snap(0.0)
        self._appear.target = 1.0
        self.show()
        self.raise_()
        self._shadow_moved()
        if motion_on():
            self._drv.kick()
        else:
            self._appear.snap(1.0)
            self.update()

    def appear_amount(self):
        return max(0.0, min(1.0, self._appear.x))

    # ----- mouse -----
    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.RightButton:
            self.optionsRequested.emit()
            return
        if e.button() != Qt.MouseButton.LeftButton:
            return
        self._drag = (e.globalPosition(), QPointF(self.pos()), e.globalPosition().x(), time.monotonic())
        self._dragging = False
        self._trail.clear()
        self._trail.append((time.monotonic(), e.globalPosition().x(), e.globalPosition().y()))
        self.setCursor(QCursor(Qt.CursorShape.ClosedHandCursor))

    def mouseMoveEvent(self, e):
        if self._drag is None:
            return
        start, pos0, lx, lt = self._drag
        d = e.globalPosition() - start
        if not self._dragging and abs(d.x()) + abs(d.y()) < 4:
            return
        if not self._dragging:
            self._dragging = True
            self._drv.stop()
            self.raise_()
        now = time.monotonic()
        self._trail.append((now, e.globalPosition().x(), e.globalPosition().y()))
        vx = (e.globalPosition().x() - lx) / max(0.001, (now - lt) * 1000.0)
        self._drag = (start, pos0, e.globalPosition().x(), now)
        if motion_lively():
            self._skew += (max(-12.0, min(12.0, -vx * 9.0)) - self._skew) * 0.25
        self._sk.snap(self._skew)
        x, y = pos0.x() + d.x(), pos0.y() + d.y()
        parent = self.parentWidget()
        if parent is not None:                    # past the window edge it drags like rubber
            def band(v, lo, hi):
                if v < lo:
                    return lo - (lo - v) * 0.3
                if v > hi:
                    return hi + (v - hi) * 0.3
                return v
            x = band(x, -self.M + 6, parent.width() - self.width() + self.M - 6)
            y = band(y, -self.M + 6, parent.height() - self.height() + self.M - 6)
        self.move(int(round(x)), int(round(y)))
        self.update()
        self._shadow_moved()

    def mouseReleaseEvent(self, e):
        if self._drag is None:
            return
        dragged = self._dragging
        self._drag = None
        self._dragging = False
        self.setCursor(QCursor(Qt.CursorShape.OpenHandCursor))
        if not dragged:
            return
        area = self.parentWidget().hud_area() if hasattr(self.parentWidget(), "hud_area") else None
        g = self.glass_geometry()
        self._trail.append((time.monotonic(), e.globalPosition().x(), e.globalPosition().y()))
        vx, vy = self.release_velocity()
        flick = bool(self.opts.get("flick", True))
        half = QPointF(self.width() / 2.0, self.height() / 2.0)
        here = QPointF(self.pos()) + half
        if area is not None and self._place is not None:     # a flick carries on to the corner it was heading for
            corners = {k: QPointF(self._place(k)) + half for k in ("tl", "tr", "bl", "br")}
            corner = flick_target(here, (vx, vy), corners, area, self.opts.get("momentum", 50), flick)
            if corner != self.opts["corner"]:
                self.opts["corner"] = corner
                self.cornerChanged.emit(corner)
        self._x.x, self._y.x = float(self.x()), float(self.y())
        if flick and self._place is not None:    # it glides on from the flick's speed, not from rest
            target = QPointF(self._place(self.opts["corner"])) + half
            self._x.v, self._y.v = glide_velocity((vx, vy), here, target, self._x.k)
        else:
            self._x.v = self._y.v = 0.0
        self._sk.x = self._skew
        self._sk.target = 0.0
        self._skew = 0.0
        self._wob = 0.0 if motion_lively() else 1.0
        self._drv.hold = lambda: self._wob < 1.0
        self.move_to_corner(animate=True)
        if not motion_on():
            self._sk.snap(0.0)
            self._wob = 1.0

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter, Qt.Key.Key_Space):
            self.optionsRequested.emit()
        else:
            super().keyPressEvent(e)

    def contextMenuEvent(self, e):
        e.accept()

    # ----- painting -----
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        body = self.glass_rect()
        c = body.center()
        sx = sy = 1.0
        if self._wob < 1.0:
            keys = ((0.0, 1.0, 1.0), (0.22, 1.1, 0.9), (0.48, 0.95, 1.06), (0.72, 1.03, 0.98), (1.0, 1.0, 1.0))
            t = self._wob
            for (t0, x0, y0), (t1, x1, y1) in zip(keys, keys[1:]):
                if t <= t1:
                    f = (t - t0) / (t1 - t0)
                    f = 1 - (1 - f) * (1 - f)
                    sx, sy = x0 + (x1 - x0) * f, y0 + (y1 - y0) * f
                    break
        skew = self._skew if self._dragging else self._sk.x
        tr = QTransform()
        a = self.appear_amount()
        if a < 1.0:                              # grows out of its corner while fading in
            o = self.opts.get("corner", "tl")
            ox = body.left() if o[1] == "l" else body.right()
            oy = body.top() if o[0] == "t" else body.bottom()
            s = 0.92 + 0.08 * a
            tr.translate(ox, oy)
            tr.scale(s, s)
            tr.translate(-ox, -oy)
            p.setOpacity(a)
        tr.translate(c.x(), c.y())
        tr.shear(math.tan(math.radians(skew)), 0.0)
        tr.scale(sx, sy)
        tr.translate(-c.x(), -c.y())
        p.setTransform(tr)
        self.paint_glass(p, body)
        plot = body.adjusted(9, 9, -9, -8)
        if self.opts["type"] == "Histogram":
            self._paint_histogram(p, plot)
        else:
            self._paint_scope(p, plot)
        if focus_visible(self):
            p.setPen(QPen(accent(), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(body.adjusted(1, 1, -1, -1), rad(14.0)))
        p.end()

    def _paint_histogram(self, p, r):
        h = self._hist
        if h is None:
            return
        ch = self.opts["channels"]
        key = (r.x(), r.y(), r.width(), r.height(), int(self.opts["bins"]), ch, self.opts["scale"])
        cached = getattr(self, "_hist_paths", None)
        if cached is None or cached[0] is not h or cached[1] != key:
            cached = (h, key, self._histogram_paths(h, r))         # the glass changes every frame of a drag,
            self._hist_paths = cached                              # the curves do not: build them once
        screened, luma = cached[2]
        p.save()
        p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
        for path, col in screened:
            p.fillPath(path, col)
        p.restore()
        if luma is not None:
            p.fillPath(luma, rgba(242, 242, 245, 0.85 if ch == "Luma" else 0.4))
        if self.opts["clip"]:
            for x, on, col in ((r.left() + 1, h["clip_lo"] > 0.0001, QColor("#5aa2ff")),
                               (r.right() - 7, h["clip_hi"] > 0.0001, QColor("#ff6a5a"))):
                p.fillPath(rounded(QRectF(x, r.top() + 1, 6, 6), rad(1.5)), col if on else white(0.2))

    def _histogram_paths(self, h, r):
        """The filled curves of the histogram in r: ([(path, colour)] screened together, luma path or None)."""
        bins = int(self.opts["bins"])
        per = 256 // bins

        def rebin(a):
            return a.reshape(bins, per).mean(axis=1)

        ch = self.opts["channels"]
        sets = {}
        if ch != "Luma":
            for c in "rgb":
                sets[c] = rebin(h[c])
        if ch != "RGB":
            sets["l"] = rebin(h["l"])
        peak = 1.0
        for a in sets.values():
            if bins > 2:
                peak = max(peak, float(a[1:-1].max()))
        log = self.opts["scale"] == "Log"

        def tf(v):
            if log:
                return np.minimum(1.0, np.log1p(v * 0.06) / math.log1p(peak * 0.06))
            return np.minimum(1.0, v / peak)

        def path(vals):
            t = tf(vals)
            bw = r.width() / bins
            ys = r.bottom() - t * r.height() * 0.97
            xs = r.left() + np.arange(bins + 1) * bw
            pts = [QPointF(r.left(), r.bottom())]
            for i in range(bins):
                y = float(ys[i])
                pts.append(QPointF(float(xs[i]), y))
                pts.append(QPointF(float(xs[i + 1]), y))
            pts.append(QPointF(r.right(), r.bottom()))
            pp = QPainterPath()
            pp.addPolygon(QPolygonF(pts))
            pp.closeSubpath()
            return pp

        screened = [(path(sets[c]), col) for c, col in (("r", rgba(229, 72, 77, 0.8)), ("g", rgba(70, 194, 106, 0.8)),
                                                        ("b", rgba(74, 144, 255, 0.8))) if c in sets]
        return screened, (path(sets["l"]) if "l" in sets else None)

    def _paint_scope(self, p, r):
        t = self.opts["type"]
        vec = t == "Vectorscope"
        if vec:
            side = min(r.width(), r.height())
            r = QRectF(r.center().x() - side / 2.0, r.top(), side, side)
        grat = self.opts["graticule"]
        if grat:
            p.setPen(Qt.PenStyle.NoPen)
            if vec:
                p.setPen(QPen(white(0.3), 1.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawEllipse(r.adjusted(0.5, 0.5, -0.5, -0.5))
                p.setPen(QPen(white(0.14), 1.0))
                p.drawLine(QPointF(r.center().x(), r.top()), QPointF(r.center().x(), r.bottom()))
                p.drawLine(QPointF(r.left(), r.center().y()), QPointF(r.right(), r.center().y()))
                p.setPen(QPen(rgba(255, 196, 150, 0.55), 1.0))
                a = math.radians(-123.0)
                c = r.center()
                p.drawLine(c, QPointF(c.x() + math.cos(a) * r.width() / 2.0, c.y() + math.sin(a) * r.width() / 2.0))
            else:
                for i, al in ((0, 0.2), (1, 0.1), (2, 0.1), (3, 0.1), (4, 0.2)):
                    y = r.top() + r.height() * i / 4.0
                    p.fillRect(QRectF(r.left(), min(y, r.bottom() - 1), r.width(), 1.0), white(al))
        if self._img is not None:
            p.save()
            if vec:
                clip = QPainterPath()
                clip.addEllipse(r)
                p.setClipPath(clip)
            p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
            p.setCompositionMode(QPainter.CompositionMode.CompositionMode_Screen)
            p.drawImage(r, self._img)
            p.restore()


class EmptyState(QWidget):
    """What the window shows before any raw file is added."""

    def __init__(self, parent=None):
        super().__init__(parent)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(36, 32, 36, 32)
        lay.setSpacing(12)
        t = SLabel("Drop .SRF files or folders here", "h1")
        t.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(t)
        n = SLabel("Anywhere in the window works, or choose them:", "note")
        n.setAlignment(Qt.AlignmentFlag.AlignCenter)
        lay.addWidget(n)
        row = QHBoxLayout()
        row.setSpacing(8)
        row.addStretch(1)
        self.btn_files = GlassButton("Add files…", None, "pri", "Ctrl+O")
        self.btn_files.setMinimumWidth(110)
        self.btn_folder = GlassButton("Add folder…", None, "btn", "Ctrl+Shift+O")
        row.addWidget(self.btn_files)
        row.addWidget(self.btn_folder, 0, Qt.AlignmentFlag.AlignVCenter)
        row.addStretch(1)
        lay.addLayout(row)
        self.setFixedWidth(420)
        self.adjustSize()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(white(0.22), 1.0)
        pen.setStyle(Qt.PenStyle.DashLine)
        pen.setDashPattern([4.0, 3.0])
        p.setPen(pen)
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(rounded(QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5), rad(14.0)))
        p.end()


class Toast(GlassMixin, QWidget):
    """A short message near the bottom of the picture, with optional buttons
    and a progress bar (used for exports)."""

    def __init__(self, parent):
        super().__init__(parent)
        self.glass_kind = "toast"
        self.lay = QHBoxLayout(self)
        self.lay.setContentsMargins(14, 8, 8, 8)
        self.lay.setSpacing(8)
        self.label = SLabel("", "text", wrap=False)
        self.lay.addWidget(self.label, 1)
        self._buttons = []
        self._progress = None
        self._timer = QTimer(self)
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.dismiss)
        self.reveal = Reveal(parent)
        self.on_place = None
        self.hide()

    def show_message(self, text, buttons=(), timeout=4000, progress=None):
        """buttons: [(label, callback)]. timeout 0 keeps it up."""
        for b in self._buttons:
            b.setParent(None)
            b.deleteLater()
        self._buttons = []
        self._set_text(text)
        for label, cb in buttons:
            b = GlassButton(label, None, "flat")
            b.clicked.connect(cb)
            self.lay.addWidget(b)
            b.show()                     # children added to a shown widget start hidden
            self._buttons.append(b)
        self._progress = progress
        self.lay.setContentsMargins(14, 8, 8 if buttons else 14, 8 + (4 if progress is not None else 0))
        self.adjustSize()
        was = self.isVisible()
        if self.on_place:
            self.on_place()
        if not was:
            self.hide()
            self.reveal.play(self, "b", (0.9, 0.8), (0.0, 18.0))
        self.raise_()
        self.update()
        if timeout:
            self._timer.start(timeout)
        else:
            self._timer.stop()

    def _set_text(self, text):
        self.label.setText(text)
        fm = QFontMetricsF(self.label.font())
        self.label.setMinimumWidth(int(min(560, fm.horizontalAdvance(text) + 4)))

    def set_progress(self, value, text=None):
        self._progress = value
        if text is not None and text != self.label.text():
            self._set_text(text)
            self.adjustSize()
            if self.on_place:
                self.on_place()
        self.update()

    def dismiss(self):
        self._timer.stop()
        self.reveal.finish()
        self.hide()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        self.paint_glass(p, r)
        if self._progress is not None:
            bar = QRectF(14, r.height() - 9, r.width() - 28, 3)
            p.fillPath(rounded(bar, 1.5), white(0.18))
            fill = QRectF(bar.x(), bar.y(), bar.width() * max(0.0, min(1.0, self._progress)), 3)
            if fill.width() > 0.5:
                p.fillPath(rounded(fill, 1.5), accent())
        p.end()


class TaskbarProgress:
    """The export's progress on the app's taskbar button, through Windows' ITaskbarList3.
    Elsewhere, or if Windows refuses, every call does nothing."""

    NONE, NORMAL, ERROR = 0, 2, 4                # TBPF_NOPROGRESS, TBPF_NORMAL, TBPF_ERROR

    def __init__(self, widget):
        self._widget = widget
        self._this = None
        self._failed = sys.platform != "win32"

    def _iface(self):
        if self._this is None and not self._failed:
            try:
                import ctypes
                from ctypes import wintypes

                class GUID(ctypes.Structure):
                    _fields_ = [("a", ctypes.c_uint32), ("b", ctypes.c_uint16), ("c", ctypes.c_uint16),
                                ("d", ctypes.c_ubyte * 8)]

                def guid(text):
                    h = text.replace("-", "")
                    return GUID(int(h[:8], 16), int(h[8:12], 16), int(h[12:16], 16),
                                (ctypes.c_ubyte * 8)(*bytes.fromhex(h[16:])))
                ole32 = ctypes.OleDLL("ole32")
                try:
                    ole32.CoInitialize(None)     # normally done by Qt already (then this just says so)
                except OSError:
                    pass
                clsid = guid("56FDF344-FD6D-11d0-958A-006097C9A090")      # CLSID_TaskbarList
                iid = guid("EA1AFB91-9E28-4B86-90E9-9E9F8A5EEFAF")        # IID_ITaskbarList3
                this = ctypes.c_void_p()
                ole32.CoCreateInstance(ctypes.byref(clsid), None, 1, ctypes.byref(iid), ctypes.byref(this))
                vtbl = ctypes.cast(this, ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
                proto = ctypes.WINFUNCTYPE
                ctypes.WINFUNCTYPE(ctypes.HRESULT, ctypes.c_void_p)(vtbl[3])(this)              # HrInit
                self._set_value = proto(ctypes.HRESULT, ctypes.c_void_p, wintypes.HWND, ctypes.c_ulonglong,
                                        ctypes.c_ulonglong)(vtbl[9])                          # SetProgressValue
                self._set_state = proto(ctypes.HRESULT, ctypes.c_void_p, wintypes.HWND, ctypes.c_int)(vtbl[10])
                self._this = this
            except Exception:
                self._failed = True
        return self._this

    def _call(self, fn, *args):
        this = self._iface()
        if this is None:
            return
        try:
            fn()(this, int(self._widget.winId()), *args)
        except Exception:
            pass

    def progress(self, done, total):
        """done of total images: a green bar on the taskbar button."""
        self._call(lambda: self._set_state, self.NORMAL)
        self._call(lambda: self._set_value, int(done), max(1, int(total)))

    def error(self):
        """A full red bar: the export ended with problems."""
        self._call(lambda: self._set_state, self.ERROR)
        self._call(lambda: self._set_value, 1, 1)

    def clear(self):
        self._call(lambda: self._set_state, self.NONE)


class ThumbRail(QWidget):
    """The thumbnails in the filmstrip: click to open, scroll sideways with the wheel."""
    openRequested = Signal(str)

    TW, TH, GAP = 56, 42, 8

    def __init__(self, parent=None):
        super().__init__(parent)
        self.entries = []                    # [(path, QPixmap or None, ticked, current, rating, flag, edited)]
        self._scroll = 0.0
        self._hover = -1
        self.setMouseTracking(True)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setFixedHeight(self.TH + 6)
        self._drv = SpringDriver(self.update)
        self._lift = self._drv.spring(0.0, 440, 13, 0.01)
        self._lift_i = -1

    def content_width(self):
        n = len(self.entries)
        return max(0, n * (self.TW + self.GAP) - self.GAP)

    def set_entries(self, entries):
        self.entries = entries
        self._scroll = min(self._scroll, max(0.0, self.content_width() - self.width()))
        self.update()

    def ensure_current_visible(self):
        for i, e in enumerate(self.entries):
            if e[3]:
                x = i * (self.TW + self.GAP)
                if x < self._scroll:
                    self._scroll = x
                elif x + self.TW > self._scroll + self.width():
                    self._scroll = x + self.TW - self.width()
        self.update()

    def _index_at(self, x):
        i = int((x + self._scroll) // (self.TW + self.GAP))
        if 0 <= i < len(self.entries) and (x + self._scroll) - i * (self.TW + self.GAP) <= self.TW:
            return i
        return -1

    def mouseMoveEvent(self, e):
        i = self._index_at(e.position().x())
        if i != self._hover:
            self._hover = i
            self._lift_i = i
            self._lift.snap(0.0)
            self._lift.target = -2.0
            self._drv.kick()
            if 0 <= i < len(self.entries):
                self.setToolTip(os.path.basename(self.entries[i][0]))

    def leaveEvent(self, e):
        self._hover = -1
        self._lift.target = 0.0
        self._drv.kick()

    def mouseReleaseEvent(self, e):
        i = self._index_at(e.position().x())
        if i >= 0 and e.button() == Qt.MouseButton.LeftButton:
            self.openRequested.emit(self.entries[i][0])

    def wheelEvent(self, e):
        d = e.angleDelta()
        delta = d.x() if abs(d.x()) > abs(d.y()) else d.y()
        self._scroll = min(max(0.0, self._scroll - delta * 0.5), max(0.0, self.content_width() - self.width()))
        self.update()
        e.accept()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        p.setClipRect(QRectF(self.rect()).adjusted(-2, -6, 2, 6))
        y0 = 4.0
        for i, (path, pix, ticked, current, rating, flag, edited) in enumerate(self.entries):
            x = i * (self.TW + self.GAP) - self._scroll
            if x > self.width() or x + self.TW < 0:
                continue
            dy = self._lift.x if i == self._lift_i else 0.0
            r = QRectF(x, y0 + dy, self.TW, self.TH)
            path_ = rounded(r, rad(2.0))
            paint_small_shadow(p, path_, 2.0, 0.55, steps=3)
            if pix is not None and not pix.isNull():
                p.save()
                p.setClipPath(path_)
                pw, ph = pix.width() / pix.devicePixelRatio(), pix.height() / pix.devicePixelRatio()
                s = max(r.width() / pw, r.height() / ph)
                tw, th = pw * s, ph * s
                p.drawPixmap(QRectF(r.center().x() - tw / 2, r.center().y() - th / 2, tw, th), pix,
                             QRectF(0, 0, pix.width(), pix.height()))
                p.restore()
            else:
                p.fillPath(path_, white(0.1))
            if flag < 0:                         # rejected: faded, with the reject mark
                p.fillPath(path_, black(0.55))
            if rating or flag or edited:
                self._paint_badges(p, r, rating, flag, edited)
            if current:
                p.setPen(QPen(accent(), 2.0))
                p.setBrush(Qt.BrushStyle.NoBrush)
                p.drawPath(rounded(r.adjusted(-1, -1, 1, 1), rad(2.0) + 1.0))
            if ticked:
                dot = QRectF(r.right() - 6, r.top() - 3, 9, 9)
                p.setPen(Qt.PenStyle.NoPen)
                p.setBrush(black(0.35))
                p.drawEllipse(dot.translated(0, 1))
                p.setBrush(accent())
                p.drawEllipse(dot)
        p.end()

    @staticmethod
    def _paint_badges(p, r, rating, flag, edited):
        """Small marks on a thumbnail: stars along the bottom, the flag top left, the
        edited mark bottom right, each on a dark pill so it reads over any picture."""
        p.save()
        p.setPen(Qt.PenStyle.NoPen)
        if rating:
            pill = QRectF(r.x() + 2, r.bottom() - 11, 4 + rating * 7.5, 9)
            p.setBrush(black(0.5))
            p.drawRoundedRect(pill, rad(4.5), rad(4.5))
            for i in range(rating):
                draw_icon(p, "star_f", QRectF(pill.x() + 2 + i * 7.5, pill.y() + 1, 7, 7), QColor(TEXT), stroke=1.0)
        if flag:
            box = QRectF(r.x() + 2, r.y() + 2, 11, 11)
            p.setBrush(black(0.5))
            p.drawEllipse(box)
            draw_icon(p, "flag_f" if flag > 0 else "reject", box.adjusted(2, 2, -2, -2),
                      QColor(TEXT if flag > 0 else REJECT_RED), stroke=2.0)
        if edited:
            box = QRectF(r.right() - 13, r.bottom() - 13, 11, 11)
            p.setBrush(black(0.5))
            p.drawEllipse(box)
            draw_icon(p, "edited", box.adjusted(2, 2, -2, -2), QColor(TEXT), stroke=2.2)
        p.restore()


# ---------------------------------------------------------------------
# Sheets: the export settings and sync dialogs slide up over the window
# ---------------------------------------------------------------------

class SheetFrame(GlassMixin, QFrame):
    def __init__(self, parent):
        super().__init__(parent)
        self.glass_kind = "sheet"

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        self.paint_glass(p, QRectF(self.rect()))
        p.end()


class SheetSeparator(QWidget):
    def __init__(self, alpha=0.08):
        super().__init__()
        self._a = alpha
        self.setFixedHeight(1)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.fillRect(self.rect(), white(self._a))
        p.end()


class PageStack(QWidget):
    """Pages of which one shows, and the stack is exactly as tall as that page.
    (QStackedWidget takes the tallest page's height for its width, which left
    gaps around the shorter pages.)"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self._lay = QVBoxLayout(self)
        self._lay.setContentsMargins(0, 0, 0, 0)
        self._lay.setSpacing(0)
        self._pages = []
        self._current = -1

    def addWidget(self, page):
        self._pages.append(page)
        self._lay.addWidget(page)
        page.setVisible(len(self._pages) - 1 == self._current)
        if self._current < 0:
            self.setCurrentIndex(0)
        return len(self._pages) - 1

    def count(self):
        return len(self._pages)

    def widget(self, index):
        return self._pages[index] if 0 <= index < len(self._pages) else None

    def currentIndex(self):
        return self._current

    def currentWidget(self):
        return self.widget(self._current)

    def setCurrentIndex(self, index):
        self._current = index
        for i, page in enumerate(self._pages):
            page.setVisible(i == index)
        self.updateGeometry()


class SheetDialog(QDialog):
    """A modal sheet: covers the main window with a still picture of it, dims
    it, and floats a glass sheet in the middle."""

    def __init__(self, parent, title, width=860):
        super().__init__(parent)
        self._width = width
        self._scrim = 0.0
        self._scroll = None
        self.sheet = None
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setModal(True)
        self._host = parent.window() if parent is not None else None
        self._bg = None
        if self._host is not None:
            pix = self._host.grab()
            self._bg = pix.toImage()
            self._bg.setDevicePixelRatio(pix.devicePixelRatio())
        self.sheet = SheetFrame(self)
        if self._bg is not None:
            self.sheet.glass_source = StaticSource(self._bg, self)
        v = QVBoxLayout(self.sheet)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        self.title = SLabel(title, "h1", wrap=True)
        self.title.setContentsMargins(18, 16, 18, 12)
        v.addWidget(self.title)
        v.addWidget(SheetSeparator())
        self.body = QWidget()
        self.body_layout = QHBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 0, 0)
        self.body_layout.setSpacing(0)
        v.addWidget(self.body, 1)
        v.addWidget(SheetSeparator(0.07))
        self.footer = QHBoxLayout()
        self.footer.setContentsMargins(18, 12, 18, 16)
        self.footer.setSpacing(8)
        v.addLayout(self.footer)
        self.primary = None
        self.reveal = Reveal(self)
        self._drv = SpringDriver(self.update)
        self._fade = self._drv.spring(0.0, 300, 35, 0.004)

    def scroll_column(self):
        """A scrolling column for the sheet's sections; returns its layout."""
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setAutoFillBackground(False)
        inner = QWidget()
        inner.setObjectName("clear")
        col = QVBoxLayout(inner)
        col.setContentsMargins(18, 4, 18, 12)
        col.setSpacing(0)
        scroll.setWidget(inner)
        self.body_layout.addWidget(scroll, 1)
        self._scroll = scroll
        return col

    def section(self, col, title):
        if col.count():                      # a line between sections; the footer draws the last one
            col.addWidget(SheetSeparator(0.07))
        box = QWidget()
        lay = QVBoxLayout(box)
        lay.setContentsMargins(0, 12, 0, 12)
        lay.setSpacing(2)
        cap = SLabel(title, "cap")
        cap.setContentsMargins(0, 0, 0, 4)
        lay.addWidget(cap)
        col.addWidget(box)
        return lay

    def showEvent(self, e):
        super().showEvent(e)
        if self._host is not None:
            top_left = self._host.mapToGlobal(QPoint(0, 0))
            self.setGeometry(QRect(top_left, self._host.size()))
        self._place_sheet()
        self.sheet.hide()
        if motion_on():
            self._fade.snap(0.0)
            self._fade.target = 1.0
            self._drv.kick()
        else:
            self._fade.snap(1.0)
        QTimer.singleShot(0, lambda: self.reveal.play(self.sheet, "c", (0.94, 0.94), (0.0, 10.0),
                                                      k=320.0, c=13.0))

    def _place_sheet(self):
        if self.sheet is None or self.sheet.layout() is None:
            return
        W, H = self.width(), self.height()
        w = min(self._width, W - 48)
        lay = self.sheet.layout()
        lay.activate()
        want = lay.totalSizeHint().height()
        if self._scroll is not None:
            # measured at the width the column really gets: wrapped notes are much taller at the
            # narrow width a plain size hint assumes, which left an empty band above the buttons
            inner = self._scroll.widget()
            bl = self.body_layout
            others = [bl.itemAt(i).widget() for i in range(bl.count())
                      if bl.itemAt(i).widget() not in (None, self._scroll)]
            iw = max(120, w - sum(o.minimumWidth() for o in others))
            ih = inner.heightForWidth(iw) if inner.hasHeightForWidth() else -1
            ih = max([ih if ih > 0 else inner.sizeHint().height()] + [o.sizeHint().height() for o in others])
            th = self.title.heightForWidth(w) if self.title.hasHeightForWidth() else -1
            want = (th if th > 0 else self.title.sizeHint().height()) + ih + 70
        h = min(max(240, want), H - 48)
        self.sheet.setGeometry((W - w) // 2, (H - h) // 2, w, h)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self._place_sheet()

    def paintEvent(self, _e):
        p = QPainter(self)
        if self._bg is not None:
            p.drawImage(QPointF(0, 0), self._bg)
        else:
            p.fillRect(self.rect(), QColor("#0d0d0e"))
        p.fillRect(self.rect(), black(0.38 * max(0.0, min(1.0, self._fade.x))))
        if self.sheet.isVisible():
            p.setRenderHint(QPainter.RenderHint.Antialiasing)
            p.setOpacity(self.reveal.live_amount(self.sheet))            # it fades in with the sheet
            paint_shadow(p, QRectF(self.sheet.geometry()), GLASS_KINDS["sheet"]["r"], GLASS_KINDS["sheet"]["shadow"])
        p.end()

    def layer_grab(self, rect, menu=None):
        """A still picture of the sheet and what is behind it under rect, for the glass of a
        menu opened in the sheet (a format list, say) to bend."""
        dpr = max(1.0, self.devicePixelRatioF())
        img = QImage(max(1, int(math.ceil(rect.width() * dpr))), max(1, int(math.ceil(rect.height() * dpr))),
                     QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(QColor("#0d0d0e"))
        p = QPainter(img)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.save()
        p.translate(-rect.x(), -rect.y())
        if self._bg is not None:
            p.drawImage(QPointF(0, 0), self._bg)
        p.fillRect(QRectF(self.rect()), black(0.38 * max(0.0, min(1.0, self._fade.x))))
        if self.sheet.isVisible():
            spec = GLASS_KINDS["sheet"]
            paint_shadow(p, QRectF(self.sheet.geometry()), spec["r"], spec["shadow"])
        p.restore()
        if self.sheet.isVisible():
            render_part(p, self.sheet, self.sheet.geometry(), rect)
        paint_open_menus(p, self, rect, menu)
        p.end()
        return img

    def keyPressEvent(self, e):
        if e.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter):
            fw = QApplication.focusWidget()
            if isinstance(fw, GlassButton) and self.isAncestorOf(fw) and fw.isEnabled():
                fw.click()                       # Enter presses the button that has the focus
                return
            if self.primary is not None and not isinstance(fw, (QComboBox, QAbstractButton)):
                self.primary.click()
                return
        super().keyPressEvent(e)

    def mousePressEvent(self, e):
        if not self.sheet.geometry().contains(e.position().toPoint()):
            e.accept()                       # a click on the dimmed window does nothing
            return
        super().mousePressEvent(e)


class ExportDialog(SheetDialog):
    """Everything about the output file: type, bit depth, compression, colour
    space, size, sharpening, metadata and destination. With settings_only it
    edits the settings without exporting (the export preview uses them too)."""

    LW = 120

    def _show_page(self, index):
        """Show one format's controls; the stack takes that page's height, not the tallest one's."""
        self.stack.setCurrentIndex(index)

    def __init__(self, parent, opts, heading, estimate=None, settings_only=False, sample=None):
        super().__init__(parent, heading, 860)
        self._estimate = estimate
        if sample is not None and sample[1] is None:    # read once here, not on every change
            try:
                sample = (sample[0], capture_time(sample[0]) or
                          datetime.datetime.fromtimestamp(os.path.getmtime(sample[0])))
            except OSError:
                sample = (sample[0], datetime.datetime.now())
        self._sample = sample                    # (raw path, capture time) for the file name example
        self._out_dir = opts.out_dir
        self._base = opts.copy()                 # anything this dialog has no control for is kept
        self._bits_wanted = int(opts.bits)       # the depth asked for, kept while a format cannot hold it
        self._space_wanted = opts.space          # ... and the colour space
        self._pct = None
        self._loading = False
        self._preset_on = -1
        self._preset_opts = None
        self._estimate_text = ""
        LW = self.LW

        # ---- presets column ----
        presets = PresetsBackground()
        presets.setFixedWidth(196)
        pl = QVBoxLayout(presets)
        pl.setContentsMargins(8, 12, 8, 12)
        pl.setSpacing(3)
        cap = SLabel("Presets", "muted", wrap=False)
        cap.setFont(ui_font(12.0, 500))
        cap.setContentsMargins(10, 0, 0, 6)
        pl.addWidget(cap)
        self._preset_buttons = []
        for i, (label, _values) in enumerate(EXPORT_PRESETS):
            short = label.split(":")[0]
            b = GlassButton(short, None, "pre", label, checkable=True)
            b.clicked.connect(lambda _c=False, i=i: self._preset_chosen(i))
            pl.addWidget(b)
            self._preset_buttons.append(b)
        pl.addStretch(1)
        self.body_layout.addWidget(presets, 0)
        self._presets_panel = presets
        col = self.scroll_column()

        def combo(items, tip=""):
            return combo_box(items, tip)

        def spin(lo, hi, step, suffix="", special="", tip=""):
            s = QSpinBox()
            s.setButtonSymbols(QAbstractSpinBox.ButtonSymbols.NoButtons)
            s.setRange(lo, hi)
            s.setSingleStep(step)
            s.setSuffix(suffix)
            s.setFixedHeight(28)
            s.setFont(ui_font(13.0))
            if special:
                s.setSpecialValueText(special)
            if tip:
                s.setToolTip(tip)
            return s

        def pair(a, b):
            box = QWidget()
            h = QHBoxLayout(box)
            h.setContentsMargins(0, 0, 0, 0)
            h.setSpacing(8)
            h.addWidget(a, 1)
            h.addWidget(b, 1)
            return box

        def row_widget(text, widget):
            box = QWidget()
            r = labelled_row(text, widget, LW)
            r.setContentsMargins(0, 0, 0, 0)
            box.setLayout(r)
            box.setMinimumHeight(30)
            return box

        def slider(*a, **k):
            k.setdefault("label_width", LW)
            return ParamSlider(*a, **k)

        def row(lay, text, widget):
            r = labelled_row(text, widget, LW)
            lay.addLayout(r)
            return r

        # ---- file type ----
        cl = self.section(col, "File type and quality")
        self.cmb_fmt = combo([])
        for key, (label, _ext, _bits) in EXPORT_FORMATS.items():
            ok = format_available(key)
            self.cmb_fmt.addItem(label if ok else f"{label}  (needs {FORMAT_NEEDS.get(key, 'imagecodecs')})", key)
            if not ok:
                self.cmb_fmt.model().item(self.cmb_fmt.count() - 1).setEnabled(False)
        row(cl, "Format", self.cmb_fmt)
        self.cmb_bits = combo([])
        row(cl, "Bit depth", self.cmb_bits)
        self.stack = PageStack()
        cl.addWidget(self.stack)
        self._pages = {}

        def page(key):
            wdg = QWidget()
            v = QVBoxLayout(wdg)
            v.setContentsMargins(0, 0, 0, 0)
            v.setSpacing(2)
            self.stack.addWidget(wdg)
            self._pages[key] = self.stack.count() - 1
            return v

        v = page("tiff")
        tiff_items = [("none", "None  (largest file, opens fastest)"),
                      ("deflate", "Deflate / ZIP  (lossless, smaller)")]
        if lzw_available():
            tiff_items.append(("lzw", "LZW  (lossless, widest compatibility)"))
        if zstd_available():
            tiff_items.append(("zstd", "Zstandard  (lossless, fast; newer programs only)"))
        self.cmb_tiff = combo(tiff_items)
        row(v, "Compression", self.cmb_tiff)
        v.addWidget(muted_label(
            "TIFF is lossless whatever the compression; it only changes the file size. 32-bit float "
            "is for HDR merging and very heavy editing." +
            ("" if lzw_available() else "  LZW and Zstandard appear once the optional 'imagecodecs' "
                                        "package is installed.")))

        v = page("dng")
        self.cmb_dng = combo([("linear", "Linear: demosaiced here, 4 colour planes (about 64 MB)"),
                              ("mosaic", "Mosaic: untouched sensor data, the raw converter demosaics "
                                         "(about 16 MB)")])
        row(v, "Contents", self.cmb_dng)
        self.cmb_dng_look = combo(DNG_LOOKS, "Embeds a camera profile fitted to Image Data Converter, so "
                                             "that Lightroom (or Camera Raw) renders the DNG with Sony's "
                                             "colour and tone curve, and sets the exposure to match IDC's. "
                                             "None: the raw converter's own profiles apply.")
        look_row = row_widget("Look", self.cmb_dng_look)
        look_row.setVisible(dng_looks_available())
        v.addWidget(look_row)
        self.sw_dng_profile = SwitchRow(
            "Make Lightroom use the embedded profile", True,
            "Names the camera 'Sony DSC-F828 RGBE (F828 Converter)', which Lightroom has no profile of "
            "its own for, so it has to use the profile in the file. Off: plain 'Sony DSC-F828', and "
            "Lightroom may prefer its built-in Adobe profile.")
        v.addWidget(self.sw_dng_profile)
        self.sw_dng_curve = SwitchRow(
            "Straight tone curve (render like this app)", False,
            "Embeds a linear tone curve so the raw converter adds no contrast of its own. Off: the "
            "raw converter's normal default curve. A Sony look brings its own curve instead.")
        v.addWidget(self.sw_dng_curve)
        v.addWidget(muted_label("A DNG stays raw. It carries your white balance, rotation and colour "
                                "matrices; a linear DNG also carries the demosaic, hot-pixel and "
                                "chromatic aberration fixes, crop and straighten. Exposure, the tone and "
                                "presence sliders, black point, roll-off, highlight reconstruction, IR mode, "
                                "noise reduction and defringe are left to the raw converter."))

        v = page("png")
        self.sl_png = slider("Compression effort", 1, 9, 6)
        v.addWidget(self.sl_png)
        v.addWidget(muted_label("PNG is always lossless. Higher effort = smaller file, slower to save."))

        v = page("jpeg")
        self.sl_jpeg = slider("Quality", 1, 100, 92)
        v.addWidget(self.sl_jpeg)
        self.cmb_sub = combo([("4:4:4", "4:4:4  (full colour detail, larger)"), ("4:2:2", "4:2:2"),
                              ("4:2:0", "4:2:0  (smallest)")])
        row(v, "Colour detail", self.cmb_sub)
        self.sw_prog = SwitchRow("Progressive (loads in passes on the web)")
        v.addWidget(self.sw_prog)

        v = page("webp")
        self.sl_webp = slider("Quality", 1, 100, 90)
        v.addWidget(self.sl_webp)
        self.sl_webp_effort = slider("Effort", 0, 6, 4,
                                     tip="Higher = smaller file at the same quality, slower to save")
        v.addWidget(self.sl_webp_effort)
        self.sw_webp_lossless = SwitchRow("Lossless")
        v.addWidget(self.sw_webp_lossless)
        v.addWidget(muted_label("WebP is 8-bit, and halves the colour resolution (4:2:0) when lossy."))

        v = page("avif")
        self.sl_avif = slider("Quality", 1, 100, 80)
        v.addWidget(self.sl_avif)
        self.sl_avif_speed = slider("Speed", 0, 10, 6,
                                    tip="Lower = smaller file at the same quality, much slower to save")
        v.addWidget(self.sl_avif_speed)
        self.cmb_avif_sub = combo([("4:4:4", "4:4:4  (full colour detail)"), ("4:2:0", "4:2:0  (smaller)")])
        row(v, "Colour detail", self.cmb_avif_sub)
        v.addWidget(muted_label("AVIF gives the smallest files at a given quality but is slow to encode."
                                + ("" if _ic_has("AVIF") else "  10 and 12-bit need the optional "
                                                             "'imagecodecs' package.")))

        v = page("jxl")
        self.sl_jxl = slider("Quality", 1, 100, 90, tip="90 looks the same as the original for most "
                                                        "pictures; 100 is near-lossless")
        v.addWidget(self.sl_jxl)
        self.sl_jxl_effort = slider("Effort", 1, 9, 7, tip="Higher = smaller file, slower to save")
        v.addWidget(self.sl_jxl_effort)
        self.sw_jxl_lossless = SwitchRow("Lossless")
        v.addWidget(self.sw_jxl_lossless)
        v.addWidget(muted_label("JPEG XL keeps 16-bit precision in a fraction of a TIFF's size. Photoshop, "
                                "Lightroom, macOS and iOS open it; some older programs do not."))

        v = page("heif")
        self.sl_heif = slider("Quality", 1, 100, 85)
        v.addWidget(self.sl_heif)
        self.cmb_heif_sub = combo([("4:2:0", "4:2:0  (what phones write)"), ("4:4:4", "4:4:4  (full colour detail)")])
        row(v, "Colour detail", self.cmb_heif_sub)
        v.addWidget(muted_label("HEIF / HEIC is what iPhones save. 10-bit keeps smooth skies free of banding."))

        v = page("jp2")
        self.sl_jp2 = slider("Quality", 20, 70, 45, suffix=" dB",
                             tip="Target signal-to-noise ratio: 40 dB is good, 50 dB is very hard to "
                                 "tell from the original")
        v.addWidget(self.sl_jp2)
        self.sw_jp2_lossless = SwitchRow("Lossless")
        v.addWidget(self.sw_jp2_lossless)
        v.addWidget(muted_label("JPEG 2000 is used by archives and digital cinema."
                                + ("" if _ic_has("JPEG2K") else "  16-bit needs the optional "
                                                               "'imagecodecs' package.")))

        v = page("exr")
        self.cmb_exr = combo(EXR_COMPRESSIONS)
        row(v, "Compression", self.cmb_exr)
        v.addWidget(muted_label("OpenEXR stores linear light as floating point, for compositing, 3D and "
                                "HDR work. Its colour space sets the primaries written into the file."))

        v = page("bmp")
        v.addWidget(muted_label("BMP is uncompressed 8-bit sRGB, with no metadata or colour profile."))

        self.spin_target = spin(0, 1000000, 50, " KB", "Off",
                                "Lossy formats: use the highest quality (up to the one set above) whose "
                                "file fits in this size. Off: the quality as set.")
        row(cl, "Fit in", self.spin_target)

        # ---- size and sharpening ----
        cl = self.section(col, "Size and sharpening")
        self.cmb_res = combo([("full", "Full: every pixel (8 MP), using the image's demosaic"),
                              ("half", "Half: 2x2 pixel binning, no interpolation, no moiré (2 MP)")])
        row(cl, "Resolution", self.cmb_res)
        self.cmb_size_mode = combo(SIZE_MODES)
        self.spin_edge = spin(0, 20000, 100, " px", "Keep size",
                              "Shrink to this size. Nothing is ever enlarged, except by a percentage.")
        row(cl, "Resize", pair(self.cmb_size_mode, self.spin_edge))
        self.cmb_resample = combo(RESAMPLE_MODES, "How pixels are combined when the picture is made smaller")
        row(cl, "Resampling", self.cmb_resample)
        self.cmb_sharpen = combo(SHARPEN_MODES)
        self.cmb_amount = combo(SHARPEN_AMOUNTS)
        row(cl, "Sharpen for", pair(self.cmb_sharpen, self.cmb_amount))
        cl.addWidget(muted_label("Output sharpening runs after resizing, on brightness only, tuned for "
                                 "the screen or paper the picture is made for. The export preview shows it."))

        # ---- colour ----
        cl = self.section(col, "Colour space")
        self.cmb_space = combo([])
        row(cl, "Convert to", self.cmb_space)
        self.lbl_space = muted_label("")
        cl.addWidget(self.lbl_space)
        self.lbl_chain = muted_label("")
        cl.addWidget(self.lbl_chain)
        self.sw_icc = SwitchRow("Embed the matching ICC profile", True,
                                "Without it, other programs have to guess the colour space (they assume sRGB)")
        cl.addWidget(self.sw_icc)

        # ---- metadata ----
        cl = self.section(col, "Metadata")
        self.sw_meta = SwitchRow("Copy EXIF from the raw file", True,
                                 "Camera, lens, exposure and date. Sony's private maker notes are left out "
                                 "because their internal pointers are only valid inside the .SRF.")
        cl.addWidget(self.sw_meta)
        self.sw_gps = SwitchRow("Leave out the GPS location", False,
                                "Keeps everything else and drops where the picture was taken. Worth "
                                "turning on for pictures you share.")
        cl.addWidget(self.sw_gps)
        self.spin_dpi = spin(0, 4800, 10, " ppi", "As in the raw file",
                             "Print resolution written into the file. It does not change the pixels.")
        row(cl, "Print ppi", self.spin_dpi)

        # ---- destination ----
        cl = self.section(col, "Save to")
        self.lbl_dest = muted_label("")
        cl.addWidget(self.lbl_dest)
        self.btn_same = GlassButton("Next to each raw file", None, "btn")
        self.btn_choose = GlassButton("Choose folder…", None, "btn")
        r = hrow(self.btn_same, self.btn_choose, None)
        r.setContentsMargins(0, 2, 0, 4)
        cl.addLayout(r)
        self.edit_name = QLineEdit()
        self.edit_name.setFixedHeight(28)
        self.edit_name.setPlaceholderText("{name}")
        self.edit_name.setToolTip("Type anything; these words in braces are filled in for each image:\n" +
                                  "\n".join(f"{tok}   {what}" for tok, _l, what in NAME_TOKENS))
        row(cl, "File name", self.edit_name)
        tokens = QHBoxLayout()
        tokens.setContentsMargins(LW + 10, 0, 0, 0)
        tokens.setSpacing(4)
        for tok, label, what in NAME_TOKENS:
            b = GlassButton(label, None, "btn", f"Add {tok}: {what}")
            b.clicked.connect(lambda _c=False, tok=tok: self._insert_token(tok))
            tokens.addWidget(b)
        tokens.addStretch(1)
        cl.addLayout(tokens)
        self.lbl_name = muted_label("")
        self.lbl_name.setContentsMargins(LW + 10, 0, 0, 4)
        cl.addWidget(self.lbl_name)
        self.sw_overwrite = SwitchRow("Replace files that already exist", False,
                                      "Off: a number is added to the name instead (DSC0001_1.tiff)")
        cl.addWidget(self.sw_overwrite)
        col.addStretch(1)

        # ---- footer ----
        self.lbl_estimate = SLabel("", "muted", wrap=True)
        self.lbl_estimate.setMinimumWidth(200)
        self.footer.addWidget(self.lbl_estimate, 1)
        self.btn_estimate = GlassButton("Estimate file size", None, "btn")
        self.btn_estimate.setEnabled(estimate is not None)
        self.footer.addWidget(self.btn_estimate)
        self.btn_cancel = GlassButton("Cancel", None, "btn")
        self.footer.addWidget(self.btn_cancel)
        self.btn_ok = GlassButton("Save settings" if settings_only else "Export", None, "pri")
        self.btn_ok.setMinimumWidth(88)
        self.footer.addWidget(self.btn_ok)
        self.primary = self.btn_ok

        self._load(opts)
        self.cmb_fmt.currentIndexChanged.connect(self._format_changed)
        self.cmb_bits.currentIndexChanged.connect(self._bits_changed)
        self.cmb_space.currentIndexChanged.connect(self._space_changed)
        self.cmb_size_mode.currentIndexChanged.connect(self._size_mode_changed)
        for wdg in (self.sw_webp_lossless, self.sw_jxl_lossless, self.sw_jp2_lossless, self.sw_meta):
            wdg.toggled.connect(self._refresh_notes)
        for wdg in (self.cmb_exr, self.cmb_sharpen, self.cmb_res, self.cmb_dng_look):
            wdg.currentIndexChanged.connect(self._refresh_notes)
        self.spin_edge.valueChanged.connect(self._refresh_notes)
        self.btn_same.clicked.connect(self._use_same_folder)
        self.btn_choose.clicked.connect(self._choose_folder)
        self.btn_estimate.clicked.connect(self._run_estimate)
        self.btn_cancel.clicked.connect(self.reject)
        self.btn_ok.clicked.connect(self.accept)
        # any change: the preset highlight goes, the summary follows
        for wdg in self.findChildren(ParamSlider):
            wdg.changed.connect(self._touched)
        for wdg in self.findChildren(SwitchRow):
            wdg.toggled.connect(self._touched)
        for wdg in self.findChildren(QComboBox):
            wdg.currentIndexChanged.connect(self._touched)
        for wdg in self.findChildren(QSpinBox):
            wdg.valueChanged.connect(self._touched)
        self.edit_name.textChanged.connect(self._touched)
        self._touched()

    @staticmethod
    def _select(combo, data):
        i = combo.findData(data)
        combo.setCurrentIndex(i if i >= 0 else 0)

    def _load(self, o):
        quiet = (self.cmb_fmt, self.cmb_bits, self.cmb_space, self.cmb_size_mode, self.spin_edge)
        self._loading = True
        for wdg in quiet:
            wdg.blockSignals(True)
        try:
            self._select(self.cmb_fmt, o.fmt if format_available(o.fmt) else "tiff")
            self._bits_wanted = int(o.bits)
            self._fill_bits()
            self._space_wanted = o.space
            self._fill_spaces()
            self._select(self.cmb_tiff, o.tiff_compression)
            self._select(self.cmb_dng, o.dng_kind)
            self._select(self.cmb_dng_look, o.dng_look)
            self.sw_dng_profile.setChecked(o.dng_own_profile)
            self.sw_dng_curve.setChecked(o.dng_linear_curve)
            self.sl_png.set_value(o.png_level)
            self.sl_jpeg.set_value(o.jpeg_quality)
            self._select(self.cmb_sub, o.jpeg_subsampling)
            self.sw_prog.setChecked(o.jpeg_progressive)
            self.sl_webp.set_value(o.webp_quality)
            self.sl_webp_effort.set_value(o.webp_effort)
            self.sw_webp_lossless.setChecked(o.webp_lossless)
            self.sl_avif.set_value(o.avif_quality)
            self.sl_avif_speed.set_value(o.avif_speed)
            self._select(self.cmb_avif_sub, o.avif_subsampling)
            self.sl_jxl.set_value(o.jxl_quality)
            self.sl_jxl_effort.set_value(o.jxl_effort)
            self.sw_jxl_lossless.setChecked(o.jxl_lossless)
            self.sl_heif.set_value(o.heif_quality)
            self._select(self.cmb_heif_sub, o.heif_subsampling)
            self.sl_jp2.set_value(o.jp2_quality)
            self.sw_jp2_lossless.setChecked(o.jp2_lossless)
            self._select(self.cmb_exr, o.exr_compression)
            self.spin_target.setValue(int(o.target_kb))
            self.sw_icc.setChecked(o.embed_icc)
            self._select(self.cmb_res, o.resolution)
            self._select(self.cmb_size_mode, o.size_mode)
            self._pct = None
            self._size_mode_changed()
            self.spin_edge.setValue(int(o.long_edge))
            self._select(self.cmb_resample, o.resample)
            self._select(self.cmb_sharpen, o.sharpen)
            self._select(self.cmb_amount, o.sharpen_amount)
            self.sw_meta.setChecked(o.copy_metadata)
            self.sw_gps.setChecked(o.strip_gps)
            self.spin_dpi.setValue(int(o.dpi))
            self._out_dir = o.out_dir
            self.edit_name.setText((o.name_template or "{name}") + (o.suffix or ""))
            self.sw_overwrite.setChecked(o.overwrite)
        finally:
            for wdg in quiet:
                wdg.blockSignals(False)
            self._loading = False
        self._show_page(self._pages[self.cmb_fmt.currentData()])
        self._refresh_notes()

    def _fill_bits(self):
        fmt = self.cmb_fmt.currentData()
        depths = format_bits(fmt)
        self.cmb_bits.blockSignals(True)
        self.cmb_bits.clear()
        for d in depths:
            if fmt == "exr":
                text = {16: "16-bit half float  (plenty for photographs)", 32: "32-bit full float"}[d]
            else:
                text = BIT_LABELS[d] + " per channel" + ("  (best for further editing)" if d == 16 else "")
            self.cmb_bits.addItem(text, d)
        self._select(self.cmb_bits, self._bits_wanted if self._bits_wanted in depths else depths[0])
        self.cmb_bits.setEnabled(len(depths) > 1)
        self.cmb_bits.blockSignals(False)

    def _fill_spaces(self):
        fmt, bits = self.cmb_fmt.currentData(), int(self.cmb_bits.currentData() or 8)
        allowed = format_spaces(fmt, bits) or COLOR_SPACE_ORDER
        self.cmb_space.blockSignals(True)
        self.cmb_space.clear()
        for key in COLOR_SPACE_ORDER:
            if key in allowed:
                self.cmb_space.addItem(COLOR_SPACES[key]["label"], key)
        self._select(self.cmb_space, self._space_wanted if self._space_wanted in allowed else allowed[0])
        self.cmb_space.blockSignals(False)

    def _format_changed(self, *_):
        self._fill_bits()
        self._fill_spaces()
        self._show_page(self._pages[self.cmb_fmt.currentData()])
        self._refresh_notes()

    def _bits_changed(self, *_):
        self._bits_wanted = int(self.cmb_bits.currentData() or self._bits_wanted)
        self._fill_spaces()
        self._refresh_notes()

    def _space_changed(self, *_):
        self._space_wanted = self.cmb_space.currentData() or self._space_wanted
        self._refresh_notes()

    def _size_mode_changed(self, *_):
        pct = self.cmb_size_mode.currentData() == "percent"
        if pct == self._pct:
            return
        switched = self._pct is not None
        self._pct = pct
        self.spin_edge.blockSignals(True)
        self.spin_edge.setRange(0, 200 if pct else 20000)
        self.spin_edge.setSingleStep(5 if pct else 100)
        self.spin_edge.setSuffix(" %" if pct else " px")
        if switched:                         # a pixel count means nothing as a percentage, and back
            self.spin_edge.setValue(50 if pct else 0)
        self.spin_edge.blockSignals(False)
        self._refresh_notes()

    def _preset_chosen(self, i):
        o = self.options()
        for key, value in EXPORT_PRESETS[i][1].items():
            setattr(o, key, value)
        if o.dng_look != "none" and not dng_looks_available():
            o.dng_look = "none"
        self._base = o.copy()
        self._load(o)
        self._preset_on = i
        self._preset_opts = self.options()          # a starting point, not a mode: edits are welcome
        self._touched()

    def _touched(self, *_):
        if self._loading:
            return
        o = self.options()
        if self._preset_on >= 0 and self._preset_opts is not None and o.__dict__ != self._preset_opts.__dict__:
            self._preset_on = -1
        for i, b in enumerate(self._preset_buttons):
            b.setChecked(i == self._preset_on)
        self._estimate_text = ""
        self.lbl_estimate.setText(export_summary(o))
        path, taken = self._sample or (os.path.join("DCIM", "DSC00687.SRF"), datetime.datetime(2026, 10, 13, 10, 58, 54))
        first = export_stem(path, o, 1, taken) + EXPORT_FORMATS[o.fmt][1]
        self.lbl_name.setText(f"For example {first}" + (". The number counts up through each export."
                                                         if "{num}" in o.name_template.lower() else ""))

    def _insert_token(self, tok):
        e = self.edit_name
        text, at = e.text(), e.cursorPosition()
        if not e.hasFocus() and not e.hasSelectedText():
            at = len(text)                       # clicked straight away: add at the end
        sep = "_" if at and text[at - 1:at] not in ("_", "-", " ", "") and tok != "{name}" else ""
        e.setText(text[:at] + sep + tok + text[at:])
        e.setCursorPosition(at + len(sep) + len(tok))
        e.setFocus(Qt.FocusReason.OtherFocusReason)

    def _refresh_notes(self, *_):
        o = self.options()
        fmt = o.fmt
        raw = fmt == "dng"
        for wdg in (self.cmb_space, self.cmb_res, self.cmb_size_mode, self.spin_edge, self.cmb_sharpen,
                    self.spin_dpi):
            wdg.setEnabled(not raw)                  # none of these apply to a raw file
        self.cmb_resample.setEnabled(not raw and o.long_edge > 0)
        self.cmb_amount.setEnabled(not raw and o.sharpen != "none")
        self.spin_target.setEnabled(format_lossy(o) and fmt in QUALITY_FIELD)
        self.sl_webp.setEnabled(not o.webp_lossless)
        self.sl_jxl.setEnabled(not o.jxl_lossless)
        self.sl_jp2.setEnabled(not o.jp2_lossless)
        self.sw_gps.setEnabled(o.copy_metadata)
        self.sw_dng_curve.setEnabled(o.dng_look == "none" or not dng_looks_available())   # a look has its own curve
        bits = o.effective_bits()
        cicp = fmt == "jxl" or (fmt == "avif" and (bits > 8 or not _pil_has("avif")))
        self.sw_icc.setEnabled(not raw and not cicp and fmt not in ("jp2", "bmp", "exr"))
        key = self.cmb_space.currentData() or "srgb"
        if raw:
            self.lbl_space.setText("Not used for DNG: the pixels stay in the camera's own colour and the "
                                   "file carries the matrices that describe it.")
            self.lbl_chain.setText("In the file: camera RGBE + ColorMatrix (Kelvin) + ForwardMatrix (colour) + "
                                   "as-shot neutral"
                                   + (" + the Sony look (embedded camera profile)"
                                      if o.dng_look != "none" and dng_looks_available() else ""))
        else:
            if fmt == "exr":
                note = ("OpenEXR is always linear light; this sets the primaries written into the file. "
                        + COLOR_SPACES[key]["note"])
            else:
                note = COLOR_SPACES[key]["note"]
                if key != "srgb" and bits == 8:
                    note += "  At 8-bit this space can show banding; prefer 16-bit."
            if cicp:
                note += ("  This format records its colour space as a code in the file instead of an "
                         "ICC profile, which exists for sRGB, Display P3, Rec. 2020 and linear sRGB only.")
            elif fmt in ("jp2", "bmp"):
                note += "  These files carry no colour profile here, so they are always sRGB."
            self.lbl_space.setText(note)
            trc = COLOR_SPACES[key]["trc"]
            curve = "no curve (linear)" if fmt == "exr" else {
                "srgb": "sRGB curve", "rec709": "Rec.709 curve", "linear": "no curve (linear)"}.get(
                trc[0], f"gamma {trc[1]:.2f}" if len(trc) > 1 else "")
            space = COLOR_SPACES[key]['label']
            self.lbl_chain.setText(f"Adobe-style colour: camera RGBE → white balance → XYZ (D50) → {space} "
                                   f"primaries → {curve}\n"
                                   "Sony colour: Sony matrix → white balance → camera tone curve → camera Y / "
                                   f"colour-difference stage → sRGB → {space} primaries → {curve}")
        self.lbl_dest.setText(self._out_dir if self._out_dir else "Next to each raw file")
        self._touched()

    def _use_same_folder(self, *_):
        self._out_dir = ""
        self._refresh_notes()

    def _choose_folder(self, *_):
        folder = QFileDialog.getExistingDirectory(self, "Export to folder", self._out_dir or "")
        if folder:
            self._out_dir = folder
            self._refresh_notes()

    def _run_estimate(self, *_):
        if not self._estimate:
            return
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        try:
            o = self.options()
            size, w, h, used = self._estimate(o)
            text = f"{human_size(size)}, {w} × {h} px"
            if used is not None:
                text += (f", quality {used}{' dB' if o.fmt == 'jp2' else ''} is the highest "
                         f"that fits {o.target_kb} KB")
            self.lbl_estimate.setText(text + " for the image on screen")
        except Exception as exc:
            self.lbl_estimate.setText(f"Could not estimate: {exc}")
        finally:
            QApplication.restoreOverrideCursor()

    def options(self):
        o = self._base.copy()
        o.fmt = self.cmb_fmt.currentData()
        o.bits = int(self._bits_wanted)
        o.space = self.cmb_space.currentData() or o.space
        o.embed_icc = self.sw_icc.isChecked()
        o.copy_metadata = self.sw_meta.isChecked()
        o.strip_gps = self.sw_gps.isChecked()
        o.dpi = int(self.spin_dpi.value())
        o.resolution = self.cmb_res.currentData()
        o.size_mode = self.cmb_size_mode.currentData()
        o.long_edge = int(self.spin_edge.value())
        o.resample = self.cmb_resample.currentData()
        o.sharpen = self.cmb_sharpen.currentData()
        o.sharpen_amount = self.cmb_amount.currentData()
        o.tiff_compression = self.cmb_tiff.currentData()
        o.jpeg_quality = int(round(self.sl_jpeg.value()))
        o.jpeg_subsampling = self.cmb_sub.currentData()
        o.jpeg_progressive = self.sw_prog.isChecked()
        o.png_level = int(round(self.sl_png.value()))
        o.webp_quality = int(round(self.sl_webp.value()))
        o.webp_lossless = self.sw_webp_lossless.isChecked()
        o.webp_effort = int(round(self.sl_webp_effort.value()))
        o.avif_quality = int(round(self.sl_avif.value()))
        o.avif_speed = int(round(self.sl_avif_speed.value()))
        o.avif_subsampling = self.cmb_avif_sub.currentData()
        o.jxl_quality = int(round(self.sl_jxl.value()))
        o.jxl_effort = int(round(self.sl_jxl_effort.value()))
        o.jxl_lossless = self.sw_jxl_lossless.isChecked()
        o.heif_quality = int(round(self.sl_heif.value()))
        o.heif_subsampling = self.cmb_heif_sub.currentData()
        o.jp2_quality = int(round(self.sl_jp2.value()))
        o.jp2_lossless = self.sw_jp2_lossless.isChecked()
        o.exr_compression = self.cmb_exr.currentData()
        o.target_kb = int(self.spin_target.value())
        o.dng_kind = self.cmb_dng.currentData()
        o.dng_own_profile = self.sw_dng_profile.isChecked()
        o.dng_linear_curve = self.sw_dng_curve.isChecked()
        o.dng_look = self.cmb_dng_look.currentData() if dng_looks_available() else "none"
        o.name_template = self.edit_name.text().strip() or "{name}"
        o.suffix = ""
        o.out_dir = self._out_dir
        o.overwrite = self.sw_overwrite.isChecked()
        return o


class PresetsBackground(QWidget):
    """The darker column the export presets sit in."""

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect())
        path = QPainterPath()
        path.moveTo(r.topLeft())
        path.lineTo(r.topRight())
        path.lineTo(r.bottomRight())
        path.lineTo(r.left() + 20, r.bottom())
        path.quadTo(r.bottomLeft(), QPointF(r.left(), r.bottom() - 20))
        path.closeSubpath()
        p.fillPath(path, black(0.2))
        p.end()


class GroupsDialog(SheetDialog):
    """Choose which parts of an image's edits to use: for Sync, Copy settings and Save
    as preset (which also asks for a name). checked: the groups switched on at first
    (None: everything but crop)."""

    def __init__(self, parent, title, action, checked=None, name=None, names=(), heading="What to copy"):
        super().__init__(parent, title, 440)
        col = self.scroll_column()
        self.name_edit = None
        self._names = {n.casefold() for n in names}
        self._action = action
        if name is not None:
            cl = self.section(col, "Name")
            self.name_edit = QLineEdit(name)
            self.name_edit.setFixedHeight(28)
            self.name_edit.setPlaceholderText("For example: Warm evening, or Studio flash")
            self.name_edit.setMaxLength(60)
            cl.addWidget(self.name_edit)
        cl = self.section(col, heading)
        self._rows = []
        for label, _fields in SYNC_GROUPS:
            row = SwitchRow(label, (label in checked) if checked is not None
                            else not label.startswith(("Crop", "Masks")))
            row.toggled.connect(self._check)
            self._rows.append((label, row))
            cl.addWidget(row)
        cl.addWidget(muted_label("'As shot' and 'Auto' white balance are measured again for every image "
                                 "rather than copied as a fixed Kelvin value. Sections you have turned off "
                                 "are copied as off."))
        col.addStretch(1)
        self.footer.addStretch(1)
        cancel = GlassButton("Cancel", None, "btn")
        self.ok = GlassButton(action, None, "pri")
        self.ok.setMinimumWidth(88)
        self.footer.addWidget(cancel)
        self.footer.addWidget(self.ok)
        self.primary = self.ok
        cancel.clicked.connect(self.reject)
        self.ok.clicked.connect(self.accept)
        if self.name_edit is not None:
            self.name_edit.textChanged.connect(self._check)
        self._check()

    def _check(self, *_):
        named = self.name_edit is None or bool(self.name())
        self.ok.setEnabled(named and bool(self.groups()))
        if self.name_edit is not None:            # saving under a name that exists replaces that preset
            self.ok.setText("Replace" if self.name().casefold() in self._names else self._action)

    def name(self):
        return self.name_edit.text().strip() if self.name_edit is not None else ""

    def groups(self):
        return {label for label, row in self._rows if row.isChecked()}


class SyncDialog(GroupsDialog):
    """Choose which parts of the current image's edits are copied to the ticked images."""

    def __init__(self, parent, count, checked=None):
        super().__init__(parent, f"Copy this image's edits to {count} ticked image{'s' if count != 1 else ''}",
                         "Sync", checked)


class Keycap(QWidget):
    """One key, drawn as a small cap: its name on a raised step with a hairline."""

    def __init__(self, text, parent=None):
        super().__init__(parent)
        self._text = text
        self.setFont(ui_font(12.0, 500))
        tw = QFontMetricsF(self.font()).horizontalAdvance(text)
        self.setFixedSize(int(math.ceil(max(24.0, tw + 14.0))), 24)

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -2.5)
        p.fillPath(rounded(r.translated(0, 2), rad(6.0)), black(0.32))
        path = rounded(r, rad(6.0))
        p.fillPath(path, rgba(58, 58, 64, 1.0))
        p.setPen(QPen(white(0.10), 1.0))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawPath(path)
        draw_text(p, r, int(Qt.AlignmentFlag.AlignCenter), self._text, TEXT, 0.0, self.font())
        p.end()


SHORTCUTS = (
    ("Files and export", (
        ("Add files", ("Ctrl+O",)),
        ("Add a folder", ("Ctrl+Shift+O",)),
        ("Export this image", ("Ctrl+E",)),
        ("Export the ticked images", ("Ctrl+Shift+E",)),
    )),
    ("Picture", (
        ("Fit in the window", ("F",)),
        ("One screen pixel per image pixel, or back to Fit", ("Z",)),
        ("Zoom in, zoom out", ("+", "−")),
        ("Before and after", ("\\",)),
        ("Show clipped highlights and shadows", ("J",)),
        ("Show or hide the scope", ("H",)),
        ("Hide the library, hide Develop", ("Tab", "Shift+Tab")),
    )),
    ("Tools and edits", (
        ("Move", ("V",)),
        ("Crop and straighten", ("C",)),
        ("Pick a white point", ("W",)),
        ("Rotate right, rotate left", ("R", "Shift+R")),
        ("Undo", ("Ctrl+Z",)),
        ("Redo", ("Ctrl+Shift+Z", "Ctrl+Y")),
        ("Copy settings, paste them", ("Ctrl+Shift+C", "Ctrl+Shift+V")),
    )),
    ("Masks", (
        ("New brush mask", ("K",)),
        ("New linear gradient, radial gradient", ("M", "Shift+M")),
        ("Show or hide the red overlay", ("O",)),
        ("Smaller brush, larger brush", ("[", "]")),
        ("Erase while you paint (hold)", ("Alt",)),
        ("Delete the selected mask", ("Delete",)),
    )),
    ("Tone curve, once it has focus", (
        ("Move the selected point", ("Arrow keys",)),
        ("Move it in bigger steps", ("Shift+Arrow keys",)),
        ("Select the previous or next point", ("[", "]")),
        ("Remove the selected point", ("Delete",)),
    )),
    ("Rating and flags", (
        ("No stars, 1 to 5 stars", ("0", "1 … 5")),
        ("Pick, reject", ("P", "X")),
        ("Clear the flag", ("U",)),
    )),
    ("Focus and menus", (
        ("Next or previous area", ("F6", "Shift+F6")),
        ("Next or previous control, once one has focus", ("Tab", "Shift+Tab")),
        ("Back to the picture", ("Esc",)),
        ("Appearance, shortcuts and about", ("Ctrl+,",)),
        ("This list", ("F1",)),
    )),
)


class MessageSheet(SheetDialog):
    """A short message, such as an error, as a glass sheet like the others (the system's
    message box still looked like the app before its redesign). Any details sit under
    it in small type, with a button that copies them."""

    def __init__(self, parent, title, text, details=""):
        super().__init__(parent, title, 560)
        col = self.scroll_column()
        msg = SLabel(text, "text", wrap=True)
        msg.setContentsMargins(0, 12, 0, 12 if not details else 4)
        col.addWidget(msg)
        if details:
            box = SLabel(details, "mono", wrap=True)
            box.setContentsMargins(0, 8, 0, 12)
            col.addWidget(box)
            copy = GlassButton("Copy details", None, "flat")
            copy.clicked.connect(lambda: QApplication.clipboard().setText(details))
            self.footer.addWidget(copy)
        col.addStretch(1)
        self.footer.addStretch(1)
        ok = GlassButton("OK", None, "pri")
        ok.setMinimumWidth(88)
        self.footer.addWidget(ok)
        self.primary = ok
        ok.clicked.connect(self.accept)
        ok.setFocus()


def show_message(parent, title, text, details=""):
    """A message sheet over the app's window, or the plain system box when there is none."""
    host = parent.window() if parent is not None else None
    if host is not None and host.isVisible():
        MessageSheet(parent, title, text, details).exec()
        return
    box = QMessageBox(parent)
    box.setIcon(QMessageBox.Icon.Warning)
    box.setWindowTitle(title)
    box.setText(text)
    if details:
        box.setDetailedText(details)
    box.exec()


class ShortcutsDialog(SheetDialog):
    """Every keyboard shortcut, grouped, with its keys drawn as caps."""

    def __init__(self, parent):
        super().__init__(parent, "Keyboard shortcuts", 880)
        col = self.scroll_column()
        pair = QHBoxLayout()
        pair.setContentsMargins(0, 0, 0, 0)
        pair.setSpacing(40)
        sides = (QVBoxLayout(), QVBoxLayout())
        for side in sides:
            side.setContentsMargins(0, 0, 0, 0)
            side.setSpacing(0)
            pair.addLayout(side, 1)
        col.addLayout(pair)
        for n, (title, rows) in enumerate(SHORTCUTS):
            lay = self.section(sides[n % 2], title)
            for label, combos in rows:
                row = QHBoxLayout()
                row.setContentsMargins(0, 0, 0, 0)
                row.setSpacing(4)
                text = SLabel(label, "text", wrap=False)
                row.addWidget(text, 1)
                for i, combo in enumerate(combos):
                    if i:
                        row.addSpacing(16)
                    for j, key in enumerate(combo.split("+") if combo != "+" else ["+"]):
                        row.addWidget(Keycap(key), 0, Qt.AlignmentFlag.AlignVCenter)
                box = QWidget()
                box.setLayout(row)
                box.setMinimumHeight(32)
                lay.addWidget(box)
        for side in sides:
            side.addStretch(1)
        col.addStretch(1)
        self.footer.addStretch(1)
        done = GlassButton("Close", None, "pri")
        done.setMinimumWidth(88)
        self.footer.addWidget(done)
        self.primary = done
        done.clicked.connect(self.accept)


# ---------------------------------------------------------------------
# Window chrome: separators, the draggable title strip, resize grips,
# the library list
# ---------------------------------------------------------------------

class GSep(QWidget):
    """The faint vertical line between button sets in a top bar group."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(7, 18)

    def paintEvent(self, _e):
        p = QPainter(self)
        g = QLinearGradient(QPointF(0, 0), QPointF(0, 18))
        g.setColorAt(0, white(0.0))
        g.setColorAt(0.5, white(0.3))
        g.setColorAt(1, white(0.0))
        p.fillRect(QRectF(3, 0, 1, 18), QBrush(g))
        p.end()


class TitleBar(QWidget):
    """The strip along the top: its empty parts move the window, a double-click maximises it."""

    def mousePressEvent(self, e):
        win = self.window()
        if e.button() == Qt.MouseButton.LeftButton and getattr(win, "frameless", False):
            handle = win.windowHandle()
            if handle is not None:
                handle.startSystemMove()

    def mouseDoubleClickEvent(self, e):
        win = self.window()
        if e.button() == Qt.MouseButton.LeftButton and getattr(win, "frameless", False):
            win.toggle_maximized()


class Grip(QWidget):
    """An invisible strip along the window edge that resizes the window."""

    def __init__(self, win, edges, cursor):
        super().__init__(win)
        self.edges = edges
        self.setCursor(QCursor(cursor))
        self.setAttribute(Qt.WidgetAttribute.WA_NoSystemBackground, True)

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                handle.startSystemResize(self.edges)

    def paintEvent(self, _e):
        pass


def _is_checked(value):
    if value is None:
        return False
    return value in (Qt.CheckState.Checked, 2) or getattr(value, "value", None) == 2


REJECT_RED = "#ff6a5a"                   # a rejected image's mark (the clipping markers' red)

# What the library shows and in which order (v21.0.10). The test gets (rating, flag, edited).
LIBRARY_SHOW = (
    ("all", "All images", lambda r, f, e: True),
    ("picks", "Picks", lambda r, f, e: f > 0),
    ("unrejected", "Not rejected", lambda r, f, e: f >= 0),
    ("unflagged", "Unflagged", lambda r, f, e: f == 0),
    ("rejected", "Rejected", lambda r, f, e: f < 0),
    ("r1", "1 star and up", lambda r, f, e: r >= 1),
    ("r2", "2 stars and up", lambda r, f, e: r >= 2),
    ("r3", "3 stars and up", lambda r, f, e: r >= 3),
    ("r4", "4 stars and up", lambda r, f, e: r >= 4),
    ("r5", "5 stars", lambda r, f, e: r >= 5),
    ("unrated", "Unrated", lambda r, f, e: r == 0),
    ("edited", "Edited", lambda r, f, e: e),
    ("unedited", "Not edited", lambda r, f, e: not e),
)
LIBRARY_SORT = (("name", "By name"), ("date", "By date taken"), ("rating", "By rating"),
                ("flag", "By flag"), ("edited", "Edited first"))

# list item roles beyond the path (UserRole)
ROLE_ORDER = Qt.ItemDataRole.UserRole + 4


class LibraryItem(QListWidgetItem):
    """A library row; sorting uses the order the window works out (ROLE_ORDER), so the
    list can be put in any order without losing the current row or the selection."""

    def __lt__(self, other):
        a, b = self.data(ROLE_ORDER), other.data(ROLE_ORDER)
        return (a if a is not None else 0) < (b if b is not None else 0)


def paint_marks(p, x, y, rating, flag, size=11.0, gap=1.5, empty=None, flag_hint=False):
    """Stars and the pick / reject mark in one line from (x, y) (top left), as in the
    library rows. empty: None draws nothing for unset stars, 'dots' small dots, 'stars'
    outlines (to click). Returns the rects of the 5 stars and of the flag."""
    stars = []
    for i in range(5):
        r = QRectF(x + i * (size + gap), y, size, size)
        stars.append(r)
        if i < rating:
            draw_icon(p, "star_f", r, QColor(TEXT), stroke=1.2)
        elif empty == "stars":
            draw_icon(p, "star", r, QColor(FAINT), stroke=1.4)
        elif empty == "dots":
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(white(0.22))
            p.drawEllipse(r.center(), 1.3, 1.3)
    fr = QRectF(x + 5 * (size + gap) + 5, y, size, size)
    if flag > 0:
        draw_icon(p, "flag_f", fr, QColor(TEXT), stroke=1.5)
    elif flag < 0:
        draw_icon(p, "reject", fr, QColor(REJECT_RED), stroke=2.0)
    elif flag_hint:
        draw_icon(p, "flag", fr, QColor(FAINT), stroke=1.5)
    return stars, fr


class MarkView(QWidget):
    """The open image's rating and flag, in the top bar next to its name (hidden while it has neither)."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.rating, self.flag = 0, 0
        self.setFixedHeight(16)
        self.hide()

    def set_marks(self, rating, flag):
        self.rating, self.flag = int(rating), int(flag)
        n = self.rating + (1 if self.flag else 0)
        self.setFixedWidth(max(1, int(round(n * 13 + (3 if self.flag and self.rating else 0)))))
        words = []
        if self.rating:
            words.append(f"{self.rating} star{'s' if self.rating != 1 else ''}")
        if self.flag:
            words.append("picked" if self.flag > 0 else "rejected")
        self.setToolTip((", ".join(words)).capitalize() + ".  Keys 0 to 5 rate, P picks, X rejects, U clears the flag")
        self.setVisible(n > 0)
        self.update()

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        y = (self.height() - 12) / 2.0
        x = 0.0
        for _i in range(self.rating):
            draw_icon(p, "star_f", QRectF(x, y, 12, 12), QColor(TEXT), shadow=True, stroke=1.2)
            x += 13
        if self.flag:
            x += 3 if self.rating else 0
            draw_icon(p, "flag_f" if self.flag > 0 else "reject", QRectF(x, y, 12, 12),
                      QColor(TEXT if self.flag > 0 else REJECT_RED), shadow=True, stroke=1.8)
        p.end()


class LibraryDelegate(QStyledItemDelegate):
    """One row of the library: tick box, thumbnail, name; under the name the rating
    (click a star), the pick / reject flag (click to pick) and an edited mark."""
    ROW = 52

    def __init__(self, view):
        super().__init__(view)
        self.view = view
        self.marks = lambda path: (0, 0, False)  # set by the window: path -> (rating, flag, edited)
        self.on_rate = None                      # (path, stars)
        self.on_flag = None                      # (path, flag)
        self._armed = False                      # the press began on the row that was already open
        view.viewport().installEventFilter(self)

    def eventFilter(self, obj, ev):
        # seen before the list moves its current row, so a click that opens a row never also rates it
        if ev.type() == QEvent.Type.MouseButtonPress:
            idx = self.view.indexAt(ev.position().toPoint())
            self._armed = idx.isValid() and idx == self.view.currentIndex()
        return False

    def clickable(self, index):
        """Are this row's stars and flag live? Only on the open image's row, and only when
        ratings and clicking them are on (a first click on a row just opens it)."""
        return ratings_on() and bool(APPEARANCE.get("rate_clicks", True)) and index == self.view.currentIndex()

    def sizeHint(self, opt, index):
        return QSize(200, self.ROW + 4)

    @staticmethod
    def _check_rect(rect):
        return QRectF(rect.x() + 9, rect.center().y() - 7.5, 16, 16)

    def paint(self, p, opt, index):
        p.save()
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        r = QRectF(opt.rect).adjusted(0, 1.5, 0, -1.5)
        cur = index == self.view.currentIndex()
        sel = bool(opt.state & QStyle.StateFlag.State_Selected)
        hover = bool(opt.state & QStyle.StateFlag.State_MouseOver)
        path = rounded(r, rad(8.0))
        if cur:
            paint_small_shadow(p, path, 2.0, 0.35)
            g = QLinearGradient(r.topLeft(), r.bottomLeft())
            g.setColorAt(0, white(0.2))
            g.setColorAt(1, white(0.11))
            p.fillPath(path, QBrush(g))
        elif sel:
            p.fillPath(path, white(0.12))
        elif hover:
            p.fillPath(path, white(0.07))
        cb = self._check_rect(opt.rect)
        cpath = rounded(cb, rad(4.0))
        if _is_checked(index.data(Qt.ItemDataRole.CheckStateRole)):
            p.fillPath(cpath, accent())
            pen = QPen(QColor("#ffffff"), 1.8)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
            p.setPen(pen)
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPolyline(QPolygonF([QPointF(cb.x() + 3.8, cb.y() + 8.3), QPointF(cb.x() + 6.8, cb.y() + 11.3),
                                      QPointF(cb.x() + 12.3, cb.y() + 4.8)]))
        else:
            p.fillPath(cpath, black(0.35))
            p.setPen(QPen(white(0.45), 1.0))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(cb.adjusted(0.5, 0.5, -0.5, -0.5), max(0.0, rad(4.0) - 0.5)))
        th = QRectF(cb.right() + 10, r.center().y() - 21, 56, 42)
        tpath = rounded(th, rad(2.0))
        paint_small_shadow(p, tpath, 2.0, 0.55, steps=3)
        icon = index.data(Qt.ItemDataRole.DecorationRole)
        pix = icon.pixmap(QSize(160, 120)) if isinstance(icon, QIcon) and not icon.isNull() else None
        if pix is not None and not pix.isNull():
            p.save()
            p.setClipPath(tpath)
            pw, ph = float(pix.width()), float(pix.height())
            s = max(th.width() / pw, th.height() / ph)
            tw, tht = pw * s, ph * s
            p.drawPixmap(QRectF(th.center().x() - tw / 2, th.center().y() - tht / 2, tw, tht), pix,
                         QRectF(0, 0, pw, ph))
            p.restore()
        else:
            p.fillPath(tpath, white(0.08))
        rating, flag, edited = self.marks(index.data(Qt.ItemDataRole.UserRole))
        if flag < 0:                                   # rejected: the thumbnail fades back
            p.fillPath(tpath, black(0.55))
        text = str(index.data(Qt.ItemDataRole.DisplayRole) or "")
        f = ui_font(13.0, 500 if cur else 400)
        tr = QRectF(th.right() + 10, r.center().y() - 19, r.right() - th.right() - 18, 18)
        text = QFontMetricsF(f).elidedText(text, Qt.TextElideMode.ElideRight, tr.width())
        draw_text(p, tr, int(Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft), text,
                  MUTED if flag < 0 else TEXT, 0.4, f)
        if ratings_on():
            live = self.clickable(index)             # outlines only where a click rates
            paint_marks(p, tr.x(), r.center().y() + 4, rating, flag, empty="stars" if live else "dots",
                        flag_hint=live)
        if edited:
            draw_icon(p, "edited", QRectF(tr.right() - 13, r.center().y() + 3.5, 13, 13), QColor(FAINT), stroke=1.6)
        if cur and focus_visible(self.view):           # keyboard focus sits on the current row
            p.setPen(QPen(accent(), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawPath(rounded(r.adjusted(0.75, 0.75, -0.75, -0.75), max(0.0, rad(8.0) - 0.75)))
        p.restore()

    def _mark_rects(self, rect):
        """Where paint_marks puts the 5 stars and the flag in a row."""
        r = QRectF(rect).adjusted(0, 1.5, 0, -1.5)
        x = self._check_rect(rect).right() + 10 + 56 + 10
        y = r.center().y() + 4
        stars = [QRectF(x + i * 12.5, y, 11, 11) for i in range(5)]
        return stars, QRectF(x + 5 * 12.5 + 5, y, 11, 11)

    def _mark_hit(self, rect, pos):
        """('star', n) / ('flag', None) under pos, with a little slack, or None."""
        stars, fr = self._mark_rects(rect)
        for i, sr in enumerate(stars):
            if sr.adjusted(-0.75, -4, 0.75, 4).contains(pos):
                return "star", i + 1
        if fr.adjusted(-3, -4, 3, 4).contains(pos):
            return "flag", None
        return None

    def editorEvent(self, event, model, opt, index):
        t = event.type()
        if t in (QEvent.Type.MouseButtonPress, QEvent.Type.MouseButtonRelease, QEvent.Type.MouseButtonDblClick):
            if event.button() != Qt.MouseButton.LeftButton:
                return False
            if self._check_rect(opt.rect).adjusted(-6, -8, 6, 8).contains(event.position()):
                if t == QEvent.Type.MouseButtonRelease:
                    on = _is_checked(index.data(Qt.ItemDataRole.CheckStateRole))
                    model.setData(index, (Qt.CheckState.Unchecked if on else Qt.CheckState.Checked).value,
                                  Qt.ItemDataRole.CheckStateRole)
                return True
            hit = self._mark_hit(opt.rect, event.position()) if self.clickable(index) else None
            if hit is not None and self._armed:
                if t == QEvent.Type.MouseButtonRelease:
                    path = index.data(Qt.ItemDataRole.UserRole)
                    rating, flag, _edited = self.marks(path)
                    if hit[0] == "star" and self.on_rate is not None:
                        self.on_rate(path, 0 if hit[1] == rating else hit[1])     # the same star again clears
                    elif hit[0] == "flag" and self.on_flag is not None:
                        self.on_flag(path, 0 if flag else 1)
                return True
        return False

    def helpEvent(self, event, view, opt, index):
        if event.type() == QEvent.Type.ToolTip and index.isValid() and self.clickable(index):
            hit = self._mark_hit(opt.rect, QPointF(event.pos()))
            tip = None
            if hit is not None and hit[0] == "star":
                tip = f"{hit[1]} star{'s' if hit[1] != 1 else ''}  ({hit[1]}). Click again to clear  (0)"
            elif hit is not None:
                tip = "Pick  (P), reject  (X), clear the flag  (U)"
            if tip:
                QToolTip.showText(event.globalPos(), tip, view)
                return True
        return super().helpEvent(event, view, opt, index)


# ---------------------------------------------------------------------
# Background threads
# ---------------------------------------------------------------------
# Nothing on these threads touches a widget. They run plain numpy functions and
# hand the result back through a signal, which Qt delivers on the interface
# thread. numpy releases Python's lock while it works, so the window keeps
# responding in the meantime.

class Worker(QThread):
    """Runs submitted jobs one after another. With latest_only, a newly
    submitted job replaces any that are still waiting (used for the preview:
    only the newest request matters)."""
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, latest_only=False, parent=None):
        super().__init__(parent)
        self._latest_only = latest_only
        self._cond = threading.Condition()
        self._jobs = collections.deque()
        self._busy = False
        self._quit = False
        self.start()

    def submit(self, fn, *args):
        with self._cond:
            if self._latest_only:
                self._jobs.clear()
            self._jobs.append((fn, args))
            self._cond.notify()

    def idle(self):
        with self._cond:
            return not self._jobs and not self._busy

    def run(self):
        while True:
            with self._cond:
                self._busy = False
                while not self._jobs and not self._quit:
                    self._cond.wait()
                if self._quit:
                    return
                fn, args = self._jobs.popleft()
                self._busy = True
            try:
                result = fn(*args)
            except Exception:
                self.failed.emit(traceback.format_exc())
                continue
            del fn, args
            if result is not None:
                self.done.emit(result)
            del result

    def shutdown(self):
        with self._cond:
            self._quit = True
            self._jobs.clear()
            self._cond.notify()
        self.wait(10000)


class ExportThread(QThread):
    """Exports a list of images one by one. Cancelling takes effect between images."""
    progress = Signal(int, str)              # index of the image being started, its file name
    finished_all = Signal(object, object)    # files written, error messages

    def __init__(self, jobs, opts, parent=None):
        super().__init__(parent)
        self._jobs = jobs                        # [(path, edit, sensor or None, metadata or None)]
        self._opts = opts
        self._cancel = False
        self.total = len(jobs)

    def cancel(self, *_):
        self._cancel = True

    def run(self):
        done, errors = [], []
        written = set()                          # never two images of this run under one name
        try:
            for i, (path, edit, sensor, meta) in enumerate(self._jobs):
                if self._cancel:
                    break
                name = os.path.basename(path)
                self.progress.emit(i, name)
                try:
                    if sensor is None:
                        sensor = read_sensor(path)
                    dst = export_path_for(path, self._opts, i + 1, reserved=written)
                    written.add(os.path.normcase(dst))
                    export_image(sensor, edit, self._opts, dst, meta)
                    done.append(dst)
                except Exception as exc:
                    errors.append(f"{name}: {exc}")
                sensor = None
                gc.collect()
        finally:
            self._jobs = []
            self.finished_all.emit(done, errors)


# ---------------------------------------------------------------------
# Develop sections and defaults
# ---------------------------------------------------------------------

class Entry:
    """One raw file in the library, its (non-destructive) edits, which Develop
    sections are switched off, and its undo history."""

    def __init__(self, path, edit=None):
        self.path = path
        self.edit = edit if edit is not None else Edit()
        self.edited = False
        self.off = set()
        self.history = []
        self.hpos = -1
        self.rating = 0                          # 0 .. 5 stars
        self.flag = 0                            # 1 pick, -1 reject, 0 neither
        self.marked = False                      # rated or flagged at some point: keep its record up to date
        self.taken = None                        # capture time (datetime), read on the thumbnail thread
        self.mtime = 0.0                         # the file's date, for sorting until `taken` is known


ASPECTS = [("Free", None), ("Original", "original"), ("1 : 1", 1.0), ("4 : 3", 4 / 3), ("3 : 2", 3 / 2),
           ("16 : 9", 16 / 9), ("5 : 4", 5 / 4), ("3 : 4  (portrait)", 3 / 4), ("2 : 3  (portrait)", 2 / 3),
           ("9 : 16  (portrait)", 9 / 16), ("4 : 5  (portrait)", 4 / 5)]

SECTION_FIELDS = {
    "colour": ("render", "sony_curve", "contrast", "saturation"),
    "curve": ("tone_curve",),
    "wb": ("wb_preset", "temp", "tint"),
    "light": ("exposure", "tone_highlights", "tone_shadows", "whites", "blacks", "black_point",
              "rolloff", "highlights", "ir"),
    "presence": ("texture", "clarity", "dehaze"),
    "crop": ("rot_k", "flip", "straighten", "crop"),
    "lens": ("ca_red", "ca_blue", "defringe"),
    "noise": ("chroma_nr",),
    "sensor": ("demosaic", "hot_pixels", "black_mode"),
    "masks": ("masks",),
}
DEFAULT_FIELDS = ("render", "sony_curve", "wb_preset", "temp", "tint", "exposure", "black_point", "rolloff",
                  "highlights", "ir", "black_mode", "demosaic", "hot_pixels", "ca_red", "ca_blue", "chroma_nr",
                  "defringe", "tone_curve") + BASIC_FIELDS
# v21's defaults for new images: Sony 'Real' colour, as-shot white balance, the edge-aware
# demosaic and the camera's own black level; everything else off or neutral.
BUILTIN_DEFAULTS = {"render": "sony", "sony_curve": "real", "wb_preset": "asshot", "demosaic": "guided",
                    "black_mode": "camera", "rolloff": False}
COLOUR_MODES = [("Sony Real", "real"), ("Sony Standard", "standard"), ("Adobe-style", "adobe")]
CARDS_OPEN_DEFAULT = {"colour": True, "curve": False, "wb": True, "light": True, "presence": True, "crop": False, "lens": False, "noise": False,
                      "sensor": False, "masks": True, "info": False}


def clean_defaults(d):
    """Keep only valid develop fields from stored defaults."""
    base = Edit()
    out = {}
    if not isinstance(d, dict):
        return out
    for k, v in d.items():
        if k not in DEFAULT_FIELDS:
            continue
        ref = getattr(base, k)
        if k == "tone_curve":
            c = clean_tone_curve(v)
            if c is not None:
                out[k] = c
        elif k in ("temp", "tint"):
            if v is None or (isinstance(v, (int, float)) and not isinstance(v, bool)):
                out[k] = None if v is None else float(v)
        elif isinstance(ref, bool):
            if isinstance(v, bool):
                out[k] = v
        elif isinstance(ref, float):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k] = float(v)
        elif isinstance(ref, int):
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                out[k] = int(v)
        elif isinstance(ref, str) and isinstance(v, str):
            out[k] = v
    choices = {"render": ("default", "sony"), "sony_curve": tuple(_SONY_CURVE_Y),
               "wb_preset": tuple(key for _, key, _ in WB_PRESETS),
               "black_mode": tuple(key for _, key in BLACK_MODES),
               "demosaic": tuple(key for _, key in DEMOSAIC_MODES if key != "idc" or idc_demosaic_available())}
    for k, allowed in choices.items():
        if k in out and out[k] not in allowed:
            del out[k]
    if out.get("wb_preset", "asshot") != "custom":
        out.pop("temp", None)
        out.pop("tint", None)
    for k, lo, hi in (("exposure", -5.0, 5.0), ("black_point", 0, 500), ("ca_red", -60.0, 60.0),
                      ("ca_blue", -60.0, 60.0), ("chroma_nr", 0, 100), ("defringe", 0, 100),
                      *((f, -100, 100) for f in BASIC_FIELDS),
                      ("temp", TEMP_MIN, TEMP_MAX), ("tint", TINT_MIN, TINT_MAX)):
        if out.get(k) is not None:
            out[k] = type(out[k])(min(max(out[k], lo), hi))
    return out


def edit_from_defaults(defaults):
    e = Edit()
    for k, v in defaults.items():
        setattr(e, k, v)
    if e.demosaic == "idc" and not idc_demosaic_available():
        e.demosaic = "guided"
    return e


# ---- each image's edits, kept between launches (v21.0.9)

def edits_store_path():
    """edits.json in the app's data folder (on Windows %APPDATA%\\F828 RGBE Converter);
    the F828_DATA_DIR environment variable puts it elsewhere (tests use that)."""
    base = os.environ.get("F828_DATA_DIR") or \
        QStandardPaths.writableLocation(QStandardPaths.StandardLocation.AppDataLocation)
    if not base:
        base = os.path.join(os.path.expanduser("~"), ".f828_converter")
    return os.path.join(base, "edits.json")


def clean_edit(d):
    """An Edit from a stored record. Develop fields go through clean_defaults(); anything
    missing, unknown or out of range stays at the plain default. Per-file white balance
    (as shot, auto, presets) is resolved again when the image opens."""
    if not isinstance(d, dict):
        return None
    e = Edit()
    for k, v in clean_defaults(d).items():
        setattr(e, k, v)
    num = lambda v: isinstance(v, (int, float)) and not isinstance(v, bool)
    rk = d.get("rot_k")
    if rk is None or (num(rk) and float(rk).is_integer()):
        e.rot_k = None if rk is None else int(rk) % 4
    if isinstance(d.get("flip"), bool):
        e.flip = d["flip"]
    if num(d.get("straighten")):
        e.straighten = float(min(max(d["straighten"], -20.0), 20.0))
    c = d.get("crop")
    if isinstance(c, (list, tuple)) and len(c) == 4 and all(num(v) for v in c):
        x0, y0, x1, y1 = (min(max(float(v), 0.0), 1.0) for v in c)
        if x1 - x0 > 1e-3 and y1 - y0 > 1e-3:
            e.crop = (x0, y0, x1, y1)
    e.masks = clean_masks(d.get("masks"))
    if e.demosaic == "idc" and not idc_demosaic_available():
        e.demosaic = "guided"
    return e


class EditStore:
    """Every edited image's settings, in one JSON file keyed by the raw file's path, so
    they come back when the app opens again. Nothing is written next to the raw files.
    A raw found under another path (a moved or copied folder) is matched by its name,
    size and modification time. Records of images that are no longer in the library
    are kept, so adding them again brings their edits back."""

    VERSION = 1

    def __init__(self, path):
        self.path = path
        self.records = self._read()

    def _read(self):
        try:
            with open(self.path, encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        recs = data.get("images") if isinstance(data, dict) else None
        if not isinstance(recs, dict):
            return {}
        return {k: v for k, v in recs.items() if isinstance(k, str) and isinstance(v, dict)}

    @staticmethod
    def _key(path):
        return os.path.normcase(os.path.normpath(os.path.abspath(path)))

    def find(self, path):
        """The stored record for this raw file (by path, else by name, size and date), or None."""
        try:
            st = os.stat(path)
        except OSError:
            return None
        rec = self.records.get(self._key(path))
        if rec is None or rec.get("size") != st.st_size:
            name = os.path.basename(path).lower()
            hits = [r for r in self.records.values()
                    if str(r.get("name", "")).lower() == name and r.get("size") == st.st_size
                    and isinstance(r.get("mtime"), (int, float)) and abs(r["mtime"] - st.st_mtime) <= 2.0]
            rec = max(hits, key=lambda r: r.get("saved", 0) if isinstance(r.get("saved"), (int, float)) else 0) \
                if hits else None
        return rec

    @staticmethod
    def unpack(rec):
        """(Edit or None when the image was only rated, switched-off sections, rating, flag)."""
        e = clean_edit(rec.get("edit"))
        off = rec.get("off")
        off = {k for k in off if isinstance(k, str) and k in SECTION_FIELDS} if isinstance(off, list) else set()
        rating, flag = rec.get("rating", 0), rec.get("flag", 0)
        rating = int(min(max(rating, 0), 5)) if isinstance(rating, int) and not isinstance(rating, bool) else 0
        flag = flag if flag in (-1, 0, 1) and not isinstance(flag, bool) else 0
        return e, (off if e is not None else set()), rating, flag

    def lookup(self, path):
        """(Edit, switched-off sections) stored for this raw file, or None."""
        rec = self.find(path)
        if rec is None:
            return None
        e, off, _rating, _flag = self.unpack(rec)
        return None if e is None else (e, off)

    @staticmethod
    def record(entry, now=None):
        """The stored form of one image: its edits (only once edited), rating and flag."""
        st = os.stat(entry.path)
        rec = {"name": os.path.basename(entry.path), "size": st.st_size, "mtime": st.st_mtime,
               "saved": time.time() if now is None else now}
        if entry.edited:
            d = asdict(entry.edit)
            d["crop"] = [float(v) for v in d["crop"]]
            d["masks"] = list(d["masks"])
            rec["edit"] = d
            rec["off"] = sorted(entry.off)
        if entry.rating:
            rec["rating"] = int(entry.rating)
        if entry.flag:
            rec["flag"] = int(entry.flag)
        return rec

    def save(self, entries):
        """Write the edits, ratings and flags of these images. What is in the file already
        (other images, or another window's) is read again first and kept. An image that
        is neither edited, rated nor flagged any more is dropped. False if the file cannot
        be written."""
        merged = self._read()
        now = time.time()
        for entry in entries:
            key = self._key(entry.path)
            try:
                rec = self.record(entry, now)
            except OSError:                       # the raw has gone (an unplugged drive): keep what is stored
                continue
            if "edit" in rec or "rating" in rec or "flag" in rec:
                merged[key] = rec
            else:
                merged.pop(key, None)
        try:
            os.makedirs(os.path.dirname(self.path), exist_ok=True)
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"version": self.VERSION, "app": APP_VERSION, "images": merged}, f,
                          separators=(",", ":"))
            os.replace(tmp, self.path)
        except OSError:
            return False
        self.records = merged
        return True


def build_stylesheet():
    arrow = _arrow_image_path()
    a = APPEARANCE["accent"]
    # Qt 6.12 squeezes the text field of a spin box without buttons to 1 px when a style sheet
    # sets its padding, so every number box shows blank. Anchoring the hidden buttons to the
    # border gives the text its width back (with less left padding). Earlier Qt needs nothing.
    qt = tuple(int(p) for p in qVersion().split(".")[:2])
    r8, r6 = int(round(rad(8.0))), int(round(rad(6.0)))
    spin_fix = ("QAbstractSpinBox::up-button, QAbstractSpinBox::down-button "
                "{ width: 0px; subcontrol-origin: border; }" if qt >= (6, 12) else "")
    return f"""
    QWidget {{ color: {TEXT}; }}
    QToolTip {{ background: #1e1e22; color: {TEXT}; border: 1px solid rgba(255,255,255,28); padding: 5px 9px; }}
    QLabel {{ background: transparent; }}
    QScrollArea {{ background: transparent; border: none; }}
    QScrollArea > QWidget > QWidget {{ background: transparent; }}
    QComboBox {{ background: rgba(0,0,0,92); border: none; border-top: 1px solid rgba(0,0,0,110);
        border-bottom: 1px solid rgba(255,255,255,20); border-radius: {r8}px; padding: 0 8px; color: {TEXT}; }}
    QComboBox:hover {{ background: rgba(0,0,0,115); }}
    QComboBox:focus {{ border: 1px solid {a}; }}
    QComboBox:disabled {{ color: rgba(240,240,243,100); }}
    QComboBox::drop-down {{ subcontrol-origin: padding; subcontrol-position: center right; width: 24px; border: none; }}
    QComboBox::down-arrow {{ image: url("{arrow}"); width: 10px; height: 6px; }}
    QComboBox QAbstractItemView {{ background: #222226; border: 1px solid rgba(255,255,255,30);
        selection-background-color: {a}; selection-color: #ffffff; outline: none; padding: 4px; }}
    QLineEdit, QAbstractSpinBox {{ background: rgba(0,0,0,92); border: none; border-top: 1px solid rgba(0,0,0,110);
        border-bottom: 1px solid rgba(255,255,255,20); border-radius: {r8}px; padding: 0 8px; color: {TEXT};
        selection-background-color: {a}; }}
    QLineEdit:focus, QAbstractSpinBox:focus {{ border: 1px solid {a}; }}
    QLineEdit:disabled, QAbstractSpinBox:disabled {{ color: rgba(240,240,243,100); }}
    QLineEdit#val {{ background: transparent; border: none; border-radius: {r6}px; padding: 0 4px; }}
    QLineEdit#val:hover {{ background: rgba(255,255,255,20); }}
    QLineEdit#val:focus {{ background: rgba(0,0,0,128); border: 1px solid {a}; }}
    {spin_fix}
    QListWidget {{ background: transparent; border: none; outline: none; }}
    QScrollBar:vertical {{ background: transparent; width: 8px; margin: 2px; }}
    QScrollBar::handle:vertical {{ background: rgba(255,255,255,56); border-radius: 2px; min-height: 30px; }}
    QScrollBar::handle:vertical:hover {{ background: rgba(255,255,255,90); }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: none; }}
    QScrollBar:horizontal {{ height: 0px; }}
    QMessageBox {{ background: #1b1b1f; }}
    QMessageBox QPushButton {{ background: rgba(255,255,255,30); border: none; border-radius: {r8}px;
        padding: 6px 14px; min-width: 64px; }}
    QMessageBox QPushButton:hover {{ background: rgba(255,255,255,50); }}
    """


def _arrow_image_path():
    """Small chevron for combo boxes (Qt style sheets need it as an image file)."""
    path = os.path.join(tempfile.gettempdir(), "f828_converter_chevron.png")
    try:
        pix = QPixmap(20, 12)
        pix.fill(QColor(0, 0, 0, 0))
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        pen = QPen(QColor(240, 240, 243, 220), 2.2)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        p.setPen(pen)
        p.drawPolyline(QPolygonF([QPointF(4.0, 3.0), QPointF(10.0, 9.0), QPointF(16.0, 3.0)]))
        p.end()
        pix.save(path, "PNG")
    except Exception:
        pass
    return path.replace("\\", "/")


# ---------------------------------------------------------------------
# Main window
# ---------------------------------------------------------------------

def open_error_text(path, exc):
    """Why a file could not be opened, in plain words (the raw decoder reports bytes such as
    b'Unsupported file format or not RAW file')."""
    if not os.path.exists(path):
        return "The file is not there any more. It may have been moved, renamed or deleted."
    try:
        if os.path.getsize(path) == 0:
            return "The file is empty (0 bytes). It may not have finished copying from the card."
    except OSError:
        pass
    detail = exc.args[0] if getattr(exc, "args", None) else exc
    if isinstance(detail, bytes):
        detail = detail.decode("utf-8", "replace")
    detail = str(detail).strip() or type(exc).__name__
    return ("This file could not be read as a Sony F828 raw file. It may be damaged, incomplete "
            "or from another camera.\n\nDetails: " + detail)


class MainWindow(QWidget):
    LIB_W, DEV_W, TOP, GAP, STRIP_H = 272, 336, 56, 8, 64

    def __init__(self):
        super().__init__()
        self.settings = QSettings("F828Converter", "F828Converter")
        self._load_appearance()
        self.frameless = not APPEARANCE.get("native_frame", False)
        if self.frameless:
            self.setWindowFlags(Qt.WindowType.Window | Qt.WindowType.FramelessWindowHint)
        self.setWindowTitle(f"F828 Converter (v{APP_VERSION})")
        self.resize(1500, 930)
        self.setMinimumSize(1100, 680)
        self.setAcceptDrops(True)

        self.entries = {}                # path -> Entry
        self.items = {}                  # path -> QListWidgetItem
        self.current = None              # path of the image being edited
        self.sensor = None
        self.meta = None
        self.edit = Edit()
        self._eff = self.edit            # the edit as rendered (sections switched off, Before)
        self._quarter = None             # 25% RGBE frame of the open image (DN)
        self._shown = None               # the picture currently on screen
        self._shown_scope = None         # what the scope shows for it, worked out on a render thread
        self._shown_cropping = False     # whether it is the whole frame for the crop tool
        self._shown_level = None         # ... and the preview level it was rendered at
        self._crop_size = (1, 1)
        self._token = 0                  # changes every time an image is opened
        self._gen = 0                    # changes every time the picture needs re-rendering
        self._shown_gen = -1             # the newest change the picture on screen shows
        self._waiting = False            # a sharper render has been requested and not arrived yet
        self._loading = False
        self._loading_proof = False
        self._shown_proof = None         # what the export preview reported for the picture on screen
        self.before_on = False
        level = str(self.settings.value("preview_level_v21", "full") or "full")
        self.preview_level = level if level in RESOLUTION_SCALE else "full"
        self.draft_on = str(self.settings.value("draft_v21", "true")).lower() != "false"
        self.proof_compare = str(self.settings.value("proof_compare_v21", "false")).lower() == "true"
        self.lib_open = str(self.settings.value("library_open", "true")).lower() != "false"
        self.dev_open = str(self.settings.value("develop_open", "true")).lower() != "false"
        self.user_defaults = self._load_user_defaults()
        self._sources, self._excluded, _last = self._load_library()   # remembered library
        self.cards_open = self._load_json("cards_open_v21", CARDS_OPEN_DEFAULT)
        view = self._load_json("library_view_v21", {})
        view = view if isinstance(view, dict) else {}
        self.lib_show = view.get("show") if view.get("show") in [k for k, _l, _t in LIBRARY_SHOW] else "all"
        self.lib_sort = view.get("sort") if view.get("sort") in [k for k, _l in LIBRARY_SORT] else "name"
        self.lib_reverse = view.get("reverse") is True
        self.presets = clean_presets(self._load_json("develop_presets_v21", []))
        groups = self._load_json("copy_groups_v21", None)
        # the last choice in Sync / Copy settings
        self._copy_groups = set(sync_group_labels(groups)) if isinstance(groups, list) else None
        self._copied = None                              # (Edit, groups, file name) after Copy settings
        masking = self._load_json("masking_v21", {"overlay": True, "size": 50, "feather": 50})
        self.mask_overlay = masking["overlay"]           # the red overlay on the selected mask (O)
        self.brush = {"size": min(max(int(masking["size"]), 1), 100),
                      "feather": min(max(int(masking["feather"]), 0), 100), "erase": False}
        self.mask_sel = None                             # the selected mask of the open image
        self._mask_path = None                           # ... and which image that was
        self.export_opts = self._load_export_options()

        self.renderer = PreviewRenderer()            # only ever used on the preview thread
        self.preview_worker = Worker(latest_only=True, parent=self)
        self.preview_worker.done.connect(self._preview_done)
        self.preview_worker.failed.connect(self._preview_failed)
        self.draft_worker = Worker(latest_only=True, parent=self)   # 25% drafts, so sliders never wait
        self.draft_worker.done.connect(self._draft_done)
        self.draft_worker.failed.connect(self._draft_failed)
        self._draft_busy = False         # a draft is being made, or drawn
        self._draft_next = None          # the newest draft asked for meanwhile
        self.thumb_worker = Worker(parent=self)
        self.thumb_worker.done.connect(self._thumb_done)
        self._export_thread = None

        self._refine = QTimer(self)                  # waits for a pause in slider movement
        self._refine.setSingleShot(True)
        self._refine.setInterval(160)
        self._refine.timeout.connect(self._refine_now)
        self._history_timer = QTimer(self)           # one undo step per pause in editing
        self._history_timer.setSingleShot(True)
        self._history_timer.setInterval(450)
        self._history_timer.timeout.connect(self._commit_history)
        self.edit_store = EditStore(edits_store_path())   # each image's edits, between launches
        self._edits_timer = QTimer(self)             # saved after a short pause in editing
        self._edits_timer.setSingleShot(True)
        self._edits_timer.setInterval(800)
        self._edits_timer.timeout.connect(self._save_edits)
        self._edits_warned = False
        self.taskbar = TaskbarProgress(self)          # the export's progress on the taskbar button (Windows)
        self._taskbar_clear = QTimer(self)
        self._taskbar_clear.setSingleShot(True)
        self._taskbar_clear.setInterval(15000)
        self._taskbar_clear.timeout.connect(lambda: self.taskbar.clear())
        self._sort_timer = QTimer(self)              # dates arrive one by one: sort once they pause
        self._sort_timer.setSingleShot(True)
        self._sort_timer.setInterval(250)
        self._sort_timer.timeout.connect(self._apply_sort)

        self._build_ui()
        self._connect()
        self.app_switches["rate_clicks"].setEnabled(ratings_on())
        if not ratings_on():
            self._fill_library_choices()
        self.edit = self._eff = self._new_edit()
        self._load_controls()
        self._update_enabled()
        self._update_counts()
        self._restore_geometry()
        self._layout(animate=False)

    # ------------------------------------------------------------ settings
    def _load_json(self, key, default):
        try:
            value = json.loads(self.settings.value(key, "") or "null")
        except Exception:
            value = None
        out = dict(default) if isinstance(default, dict) else default
        if isinstance(default, dict) and isinstance(value, dict):
            for k, v in value.items():
                if k in default and isinstance(v, type(default[k])):
                    out[k] = v
        return out

    def _load_appearance(self):
        stored = self._load_json("appearance_v21", APPEARANCE_DEFAULTS)
        try:                                 # motion was a plain on/off switch before v21.0.4
            raw = json.loads(self.settings.value("appearance_v21", "") or "{}")
        except Exception:
            raw = {}
        stored["motion"] = motion_style(raw["motion"]) if isinstance(raw, dict) and "motion" in raw else "calm"
        if not QColor(stored.get("accent", "")).isValid():
            stored["accent"] = APPEARANCE_DEFAULTS["accent"]
        for key, lo, hi in (("panel_tint", 0, 90), ("bar_tint", 0, 90), ("card_shade", 0, 90), ("blur", 0, 24),
                            ("refraction", 0, 100), ("corners", 0, 150)):
            stored[key] = int(min(max(int(stored[key]), lo), hi))
        APPEARANCE.update(stored)
        apply_corners()
        APPEARANCE_VERSION[0] += 1
        _CALM[0] = motion_style() != "lively"

    def _save_appearance(self):
        self.settings.setValue("appearance_v21", json.dumps(APPEARANCE))

    def _load_user_defaults(self):
        try:
            return clean_defaults(json.loads(self.settings.value("develop_defaults_v21", "") or "{}"))
        except Exception:
            return {}

    def _defaults(self):
        d = dict(BUILTIN_DEFAULTS)
        d.update(self.user_defaults)
        return d

    def _new_edit(self):
        return edit_from_defaults(self._defaults())

    def _load_export_options(self):
        opts = ExportOptions()
        try:
            stored = json.loads(self.settings.value("export_options", "") or "{}")
            for key, value in stored.items():
                if hasattr(opts, key) and isinstance(value, type(getattr(opts, key))):
                    setattr(opts, key, value)
        except Exception:
            pass
        # anything stored by another version, or that this installation cannot write, goes back to default
        default = ExportOptions()
        choices = {
            "fmt": available_formats(), "space": COLOR_SPACE_ORDER, "resolution": ("full", "half"),
            "size_mode": [k for k, _ in SIZE_MODES], "resample": [k for k, _ in RESAMPLE_MODES],
            "sharpen": [k for k, _ in SHARPEN_MODES], "sharpen_amount": [k for k, _ in SHARPEN_AMOUNTS],
            "tiff_compression": ["none", "deflate"] + (["lzw"] if lzw_available() else [])
                                + (["zstd"] if zstd_available() else []),
            "jpeg_subsampling": ("4:4:4", "4:2:2", "4:2:0"), "avif_subsampling": ("4:4:4", "4:2:0"),
            "heif_subsampling": ("4:4:4", "4:2:0"), "exr_compression": [k for k, _ in EXR_COMPRESSIONS],
            "dng_kind": ("linear", "mosaic"),
            "dng_look": [k for k, _ in DNG_LOOKS] if dng_looks_available() else ("none",)}
        for key, allowed in choices.items():
            if getattr(opts, key) not in allowed:
                setattr(opts, key, getattr(default, key))
        for key, lo, hi in (("jpeg_quality", 1, 100), ("webp_quality", 1, 100), ("avif_quality", 1, 100),
                            ("jxl_quality", 1, 100), ("heif_quality", 1, 100), ("jp2_quality", 20, 70),
                            ("png_level", 1, 9), ("webp_effort", 0, 6), ("avif_speed", 0, 10),
                            ("jxl_effort", 1, 9), ("dpi", 0, 4800), ("long_edge", 0, 20000),
                            ("target_kb", 0, 1000000), ("bits", 8, 32)):
            setattr(opts, key, int(min(max(int(getattr(opts, key)), lo), hi)))
        if opts.size_mode == "percent":
            opts.long_edge = min(opts.long_edge, 200)
        if opts.suffix:                          # v21.0.9 and older: a fixed suffix after the raw's name
            opts.name_template = (opts.name_template.strip() or "{name}") + opts.suffix
            opts.suffix = ""
        opts.name_template = opts.name_template.strip()[:120] or "{name}"
        return opts

    def _save_export_options(self):
        try:
            self.settings.setValue("export_options", json.dumps(self.export_opts.__dict__))
        except Exception:
            pass

    def _last_dir(self):
        return str(self.settings.value("last_dir", "") or "")

    def _restore_geometry(self):
        geo = self.settings.value("window_geometry_v21")
        if geo:
            try:
                self.restoreGeometry(geo)
            except Exception:
                pass

    # ------------------------------------------------------------ construction
    def _build_ui(self):
        self.canvas = Canvas(self)
        self.view = self.canvas
        self.canvas.shadow_targets = self._shadow_targets
        self.empty = EmptyState(self)
        self.topbar = self._build_topbar()
        self.lib_panel = self._build_library()
        self.dev_panel = self._build_inspector()
        self.strip = self._build_strip()
        self.hud = ScopeHud(self)
        self.hud._place = self._hud_pos
        self.hud.opts.update(self._load_json("scope_v21", SCOPE_DEFAULTS))
        if self.hud.opts["type"] not in SCOPE_TYPES:
            self.hud.opts["type"] = "Histogram"
        self.hud.opts["bins"] = int(self.hud.opts["bins"]) if int(self.hud.opts["bins"]) in (64, 128, 256) else 256
        self.hud.opts["size"] = int(min(max(int(self.hud.opts["size"]), 70), 170))
        self.hud.opts["gain"] = int(min(max(int(self.hud.opts["gain"]), 20), 100))
        for key in ("momentum", "glide", "bounce"):
            self.hud.opts[key] = int(min(max(int(self.hud.opts[key]), 0), 100))
        self.hud._tune_glide()
        self.hud._resize_to_fit()
        self.toast = Toast(self)
        self.toast.on_place = self._place_toast
        self.lib_slide = GlassSlide(self.lib_panel, self._glass_moved)
        self.dev_slide = GlassSlide(self.dev_panel, self._glass_moved)
        self.strip_slide = GlassSlide(self.strip, self._glass_moved)
        self._build_popovers()
        E, C = Qt.Edge, Qt.CursorShape
        self.grips = [Grip(self, E.LeftEdge, C.SizeHorCursor), Grip(self, E.RightEdge, C.SizeHorCursor),
                      Grip(self, E.TopEdge, C.SizeVerCursor), Grip(self, E.BottomEdge, C.SizeVerCursor),
                      Grip(self, E.TopEdge | E.LeftEdge, C.SizeFDiagCursor),
                      Grip(self, E.BottomEdge | E.RightEdge, C.SizeFDiagCursor),
                      Grip(self, E.TopEdge | E.RightEdge, C.SizeBDiagCursor),
                      Grip(self, E.BottomEdge | E.LeftEdge, C.SizeBDiagCursor)]
        self.lib_panel.setVisible(self.lib_open)
        self.dev_panel.setVisible(self.dev_open)
        self.hud.hide()                  # it appears with the first picture

    def _group(self, parent, margins=(4, 4, 4, 4), spacing=2):
        g = GlassPanel("grp", parent)
        h = QHBoxLayout(g)
        h.setContentsMargins(*margins)
        h.setSpacing(spacing)
        g.setFixedHeight(40)
        return g, h

    def _build_topbar(self):
        bar = TitleBar(self)
        lay = QHBoxLayout(bar)
        lay.setContentsMargins(8, 8, 8, 0)
        lay.setSpacing(8)
        self._bar_layout = lay
        tb = lambda text="", icon=None, tip="", check=False: GlassButton(text, icon, "tb", tip, check)  # noqa: E731

        g, h = self._group(bar)
        self.btn_lib = tb("", "sidebar_l", "Library (Tab)", True)
        self.btn_app = GlassButton("F828 Converter", None, "app", "Appearance, shortcuts and about  (Ctrl+,)")
        h.addWidget(self.btn_lib)
        h.addWidget(self.btn_app)
        lay.addWidget(g)
        self.grp_app = g

        g, h = self._group(bar, (12, 0, 12, 0), 10)
        self.lbl_file = SLabel("No image", "hudb", wrap=False)
        self.mark_view = MarkView()
        self.lbl_dims = SLabel("", "dim", wrap=False)
        self.lbl_flag = SLabel("", "accent", wrap=False)
        self.lbl_flag.setMaximumWidth(300)                  # longer export preview lines are shortened with …
        self.lbl_flag.setMinimumWidth(1)
        h.addWidget(self.lbl_file)
        h.addWidget(self.mark_view)
        h.addWidget(self.lbl_dims)
        h.addWidget(self.lbl_flag)
        lay.addWidget(g)
        self.grp_file = g

        g, h = self._group(bar)
        self.btn_zoom_out = tb("−", None, "Zoom out  (−)")
        self.sl_zoom = MicroSlider(1000, "zoom")
        self.sl_zoom.setFixedWidth(60)
        self.sl_zoom.setToolTip("Zoom (double-click: fit)")
        self.btn_zoom_in = tb("+", None, "Zoom in  (+)")
        self.lbl_zoom = SLabel("", "hud", wrap=False)
        self.lbl_zoom.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        self.lbl_zoom.setFixedWidth(42)
        self.btn_fit = tb("Fit", None, "Fit the picture in the window  (F)", True)
        self.btn_100 = tb("1:1", None, "One screen pixel per image pixel  (Z switches with Fit)", True)
        self.btn_quality = tb("", "quality", "Preview quality", True)
        for w in (self.btn_zoom_out, self.sl_zoom, self.btn_zoom_in, self.lbl_zoom, self.btn_fit, self.btn_100):
            h.addWidget(w)
        h.addWidget(GSep())
        h.addWidget(self.btn_quality)
        lay.addWidget(g)
        self.grp_zoom = g
        lay.addStretch(1)

        g, h = self._group(bar)
        self.btn_pan = tb("", "move", "Move: drag to move around the picture, scroll to zoom  (V)", True)
        self.btn_crop = tb("", "crop", "Crop: drag the frame; switch tool to apply  (C)", True)
        self.btn_pick = tb("", "pick", "Pick white: click something that should be neutral grey  (W)", True)
        self.btn_mask = tb("", "mask", "Masks: change part of the picture. Brush (K), linear gradient (M), "
                                       "radial gradient (Shift+M)", True)
        self.btn_undo = tb("", "undo", "Undo  (Ctrl+Z)")
        self.btn_redo = tb("", "redo", "Redo  (Ctrl+Shift+Z)")
        for w in (self.btn_pan, self.btn_crop, self.btn_pick, self.btn_mask):
            h.addWidget(w)
        h.addWidget(GSep())
        h.addWidget(self.btn_undo)
        h.addWidget(self.btn_redo)
        lay.addWidget(g)
        self.grp_tools = g

        g, h = self._group(bar)
        self.btn_before = tb("Before", "before", "See the picture without your edits  (\\)", True)
        self.btn_clip = tb("Clipping", "clipping", "Paint blown highlights red and crushed blacks blue  (J)", True)
        self.btn_proof = tb("Export preview", "eye", "Show the picture exactly as the export file will look", True)
        self.btn_proof_menu = tb("", "chev_d", "Export preview options", True)
        self.btn_proof_menu.icon_size = 10
        self.btn_proof_menu.setFixedWidth(22)
        h.addWidget(self.btn_before)
        h.addWidget(self.btn_clip)
        h.addWidget(GSep())
        h.addWidget(self.btn_proof)
        h.addWidget(self.btn_proof_menu)
        lay.addWidget(g)
        self.grp_view = g
        lay.addStretch(1)

        g, h = self._group(bar)
        self.btn_scope = tb("", "scope", "Scope  (H)", True)
        self.btn_dev = tb("", "sidebar_r", "Develop panel  (Shift+Tab)", True)
        # the Appearance menu also opens from the app name, but that hides in a narrow window
        self.btn_settings = tb("", "settings", "Appearance, shortcuts and about  (Ctrl+,)", True)
        h.addWidget(self.btn_scope)
        h.addWidget(self.btn_dev)
        h.addWidget(GSep())
        h.addWidget(self.btn_settings)
        lay.addWidget(g)
        self.grp_panels = g

        self.btn_min = GlassButton("", "min", "cap", "Minimise", parent=self)
        self.btn_max = GlassButton("", "max", "cap", "Maximise", parent=self)
        self.btn_close = GlassButton("", "close", "capx", "Close", parent=self)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            b.setFocusPolicy(Qt.FocusPolicy.NoFocus)
            b.setVisible(self.frameless)
        return bar

    def _build_library(self):
        panel = GlassPanel("panel", self)
        lay = QVBoxLayout(panel)
        lay.setContentsMargins(8, 8, 8, 0)
        lay.setSpacing(0)

        card, cl = make_card(spacing=8, margins=(8, 12, 8, 8))
        head = QHBoxLayout()
        head.setContentsMargins(4, 0, 4, 0)
        head.setSpacing(8)
        head.addWidget(SLabel("Library", "title", wrap=False))
        self.lbl_count = SLabel("", "muted", wrap=False)
        head.addWidget(self.lbl_count, 1)
        cl.addLayout(head)
        self.btn_add_files = GlassButton("Add files…", None, "btn", "Ctrl+O")
        self.btn_add_folder = GlassButton("Add folder…", None, "btn", "Ctrl+Shift+O")
        cl.addLayout(hrow(self.btn_add_files, self.btn_add_folder, stretch={0: 1, 1: 1}))
        self.sw_subfolders = SwitchRow("Include subfolders", self.settings.value("include_subfolders_v21", "0") == "1",
                                       style="muted")
        self.sw_subfolders.toggled.connect(
            lambda on: self.settings.setValue("include_subfolders_v21", "1" if on else "0"))
        self.sw_subfolders.setMinimumHeight(22)
        self.sw_subfolders.layout().setContentsMargins(4, 0, 0, 0)
        cl.addWidget(self.sw_subfolders)
        self.edit_filter = QLineEdit()
        self.edit_filter.setPlaceholderText("Filter by name")
        self.edit_filter.setClearButtonEnabled(True)
        self.edit_filter.setFixedHeight(28)
        cl.addWidget(self.edit_filter)
        self.cmb_show = combo_box([(k, label) for k, label, _t in LIBRARY_SHOW],
                                  "Show only some images: by flag (P picks, X rejects), by rating (keys 0 to 5) "
                                  "or by whether they are edited")
        self.cmb_sort = combo_box(LIBRARY_SORT, "The order of the library and the filmstrip")
        self.cmb_show.setCurrentIndex(max(0, self.cmb_show.findData(self.lib_show)))
        self.cmb_sort.setCurrentIndex(max(0, self.cmb_sort.findData(self.lib_sort)))
        self.btn_sort_dir = GlassButton("", "sort", "ib", "Reverse the order", True)
        self.btn_sort_dir.setChecked(self.lib_reverse)
        cl.addLayout(hrow(self.cmb_show, self.cmb_sort, self.btn_sort_dir, spacing=4, stretch={0: 1, 1: 1}))
        lay.addWidget(card)

        card, cl = make_card(spacing=0, margins=(4, 4, 0, 4))
        self.list = QListWidget()
        delegate = LibraryDelegate(self.list)
        delegate.marks = self._marks
        delegate.on_rate = lambda path, n: self._set_rating(n, [path])
        delegate.on_flag = lambda path, f: self._set_flag(f, [path])
        self.list.setItemDelegate(delegate)
        self.list.setIconSize(QSize(56, 42))
        self.list.setSelectionMode(QAbstractItemView.SelectionMode.ExtendedSelection)
        self.list.setVerticalScrollMode(QAbstractItemView.ScrollMode.ScrollPerPixel)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.list.setMouseTracking(True)
        self.list.viewport().setAutoFillBackground(False)
        self.list.setFrameShape(QFrame.Shape.NoFrame)
        cl.addWidget(self.list, 1)
        self.lbl_empty_lib = SLabel("No images yet.", "note")
        self.lbl_empty_lib.setContentsMargins(8, 8, 8, 8)
        cl.addWidget(self.lbl_empty_lib)
        lay.addWidget(card, 1)

        card, cl = make_card(spacing=4, margins=(4, 4, 4, 4))
        self.batch_row = QWidget()
        br = QHBoxLayout(self.batch_row)
        br.setContentsMargins(8, 0, 0, 4)
        br.setSpacing(4)
        self.lbl_ticked = SLabel("", "text", wrap=False)
        self.lbl_ticked.setFont(ui_font(13.0, 500))
        self.btn_sync = GlassButton("Sync edits…", None, "btn", "Copy this image's edits to the ticked images")
        self.btn_export_checked = GlassButton("Export…", None, "btn", "Export the ticked images  (Ctrl+Shift+E)")
        br.addWidget(self.lbl_ticked, 1)
        br.addWidget(self.btn_sync)
        br.addWidget(self.btn_export_checked)
        cl.addWidget(self.batch_row)
        # one button ticks every image shown, or unticks them once they all are
        self.btn_check_all = GlassButton("Tick all", None, "flat", "Tick every image in the list (or every "
                                                                     "image the filter shows)")
        self.btn_remove = GlassButton("Remove", None, "flat",
                                      "Remove the highlighted images from this list (files are not deleted)")
        cl.addLayout(hrow(self.btn_check_all, self.btn_remove, spacing=4, stretch={0: 1, 1: 1}))
        lay.addWidget(card)
        return panel

    def _build_inspector(self):
        panel = GlassPanel("panel", self)
        outer = QVBoxLayout(panel)
        outer.setContentsMargins(8, 8, 8, 8)
        outer.setSpacing(0)

        head = Card()
        head.setFixedHeight(40 + Card.SHADOW)
        hl = QHBoxLayout(head)
        hl.setContentsMargins(12, 0, 6, Card.SHADOW)
        hl.setSpacing(2)
        hl.addWidget(SLabel("Develop", "title", wrap=False), 1)
        self.btn_presets = GlassButton("Presets", None, "flat", "Saved settings to apply in one click, and copy "
                                                                 "and paste settings", True)
        self.btn_reset = GlassButton("Reset edits", None, "flat", "Back to the defaults for new images")
        self.btn_defaults = GlassButton("", "more", "ib", "Defaults for new images", True)
        hl.addWidget(self.btn_presets)
        hl.addWidget(self.btn_reset)
        hl.addWidget(self.btn_defaults)
        outer.addWidget(head)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.viewport().setAutoFillBackground(False)
        inner = QWidget()
        col = QVBoxLayout(inner)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(0)
        self.cards = {}

        def card(key, title, **kw):
            c = FoldCard(title, key, open_=self.cards_open.get(key, False), **kw)
            self.cards[key] = c
            col.addWidget(c)
            return c

        # colour
        c = card("colour", "Colour")
        self.seg_colour = SegmentedControl(COLOUR_MODES, "real")
        self.seg_colour.setToolTip(
            "Sony Real / Standard: Sony's own rendering as Image Data Converter SR does it: the camera's "
            "colour processor, set up from the registers stored in the .SRF (matrix, white balance, tone "
            "curve and the per-shot colour coefficients). Use the mode the camera was set to.\n"
            "Adobe-style: a plain colour matrix, sRGB curve and highlight roll-off (earlier versions' default).")
        c.addWidget(self.seg_colour)
        self.lbl_render = muted_label("")
        self.lbl_render.hide_when_empty = True
        self.lbl_render.hide()
        c.addWidget(self.lbl_render)

        def basic(title, tip):
            sl = ParamSlider(title, -100, 100, 0, step=1.0, style="centered", tip=tip)
            c.addWidget(sl)
            return sl

        # IDC's own contrast and saturation sit with the colour rendering, as in IDC (v21.0.13)
        self.sl_contrast = basic(
            "Contrast", "Image Data Converter's contrast, worked out exactly as IDC does it: brightness is pulled "
                        "towards Sony's own S curve (+) or flat curve (-). Colours keep their colour differences, "
                        "so darkened tones stay rich.")
        self.sl_saturation = basic(
            "Saturation", "Image Data Converter's saturation, worked out exactly as IDC does it: the camera's "
                          "colour-difference gains are moved towards their maximum (+) or towards zero (-100 = "
                          "black and white). As in IDC, + is strong: +10 is about a quarter more colour.")

        # tone curve (v21.0.13): IDC's tone curve palette
        c = card("curve", "Tone curve")
        self.seg_curve = SegmentedControl([(label, key) for key, label in TONE_CURVE_CHANNELS], "y")
        self.seg_curve.setToolTip("Which curve to edit: brightness (IDC's Y curve, which leaves colours as they "
                                  "are), or the red, green or blue curve")
        c.addWidget(self.seg_curve)
        self.curve_editor = CurveEditor()
        ce = QWidget()
        cl = QVBoxLayout(ce)
        cl.setContentsMargins(0, 4, 0, 2)
        cl.addWidget(self.curve_editor)
        c.addWidget(ce)
        self.lbl_curve = muted_label("")
        self.btn_curve_reset = GlassButton("Reset curve", None, "flat", "Make this curve a straight line again")
        r = hrow(self.lbl_curve, self.btn_curve_reset, stretch={0: 1})
        r.setContentsMargins(0, 0, 0, 2)
        c.addLayout(r)

        # white balance
        c = card("wb", "White balance")
        self.cmb_wb = combo_box([(key, label) for label, key, _tt in WB_PRESETS],
                                "With Sony colour, Daylight, Cloudy, Shade, Tungsten, Fluorescent and Flash "
                                "are Image Data Converter's own presets, exactly as it applies them.")
        self.btn_auto_wb = GlassButton("Auto", None, "btn", "Estimate the light from the picture itself")
        self.btn_pick_wb = GlassButton("Pick", None, "btn", "Click something that should be neutral grey  (W)", True)
        r = hrow(self.cmb_wb, self.btn_auto_wb, self.btn_pick_wb, stretch={0: 1})
        r.setContentsMargins(0, 1, 0, 3)
        c.addLayout(r)
        mired_lo, mired_hi = 1e6 / TEMP_MAX, 1e6 / TEMP_MIN
        self.sl_temp = ParamSlider(
            "Temperature", TEMP_MIN, TEMP_MAX, D65_TEMP_TINT[0], step=10.0, suffix=" K", style="temp",
            positions=900,
            to_value=lambda f: 1e6 / (mired_hi - (mired_hi - mired_lo) * f),
            to_frac=lambda v: (mired_hi - 1e6 / v) / (mired_hi - mired_lo),
            tip="Colour temperature of the light, in Kelvin. Left = cooler picture, right = warmer.")
        c.addWidget(self.sl_temp)
        self.sl_tint = ParamSlider("Tint", TINT_MIN, TINT_MAX, D65_TEMP_TINT[1], step=1.0, style="tint",
                                   tip="Left = greener picture, right = more magenta.")
        c.addWidget(self.sl_tint)
        self.lbl_asshot = muted_label("")
        self.lbl_asshot.hide_when_empty = True
        self.lbl_asshot.hide()
        c.addWidget(self.lbl_asshot)

        # tone (the light card)
        c = card("light", "Tone")
        self.sl_exp = ParamSlider("Exposure", -5.0, 5.0, 0.0, step=0.1, decimals=1, suffix=" EV", style="centered")
        c.addWidget(self.sl_exp)
        self.sl_tone_hi = basic("Highlights", "Brightens (+) or darkens (-) the bright areas, judged by the "
                                              "brightness around each pixel so detail inside them stays.")
        self.sl_tone_sh = basic("Shadows", "Brightens (+) or darkens (-) the dark areas, judged by the brightness "
                                           "around each pixel so detail inside them stays.")
        self.sl_whites = basic("Whites", "Moves the white end of the tone range: + brightens the brightest tones "
                                         "(towards white), - holds them back.")
        self.sl_blacks = basic("Blacks", "Moves the black end of the tone range: - deepens the darkest tones "
                                         "(towards black), + lifts them.")
        self.sl_black = ParamSlider("Black point", 0, 500, 0, step=1.0,
                                    tip="Neutral black point (equal in R, G and B).")
        c.addWidget(self.sl_black)
        self.sw_rolloff = SwitchRow("Highlight soft roll-off", False,
                                    "Eases the brightest tones into white instead of clipping them. The Sony "
                                    "colour modes have their own highlight shoulder, so it is only used with "
                                    "Adobe-style colour.", off_note="Adobe-style only")
        c.addWidget(self.sw_rolloff)
        self.sw_highlights = SwitchRow(
            "Highlight reconstruction", False,
            "Rebuilds channels that hit the sensor's limit from the ones that did not, instead of "
            "cutting everything at white. Gives the roll-off (or a lower exposure) real detail to "
            "bring back. Fully blown areas stay white.")
        c.addWidget(self.sw_highlights)
        self.sw_ir = SwitchRow("IR false colour (Aerochrome)", False)
        c.addWidget(self.sw_ir)

        # presence
        c = card("presence", "Presence")
        self.sl_texture = basic("Texture", "Fine detail such as foliage, fabric or skin: + brings it out, - "
                                           "smooths it. Edges and noise are left mostly alone.")
        self.sl_clarity = basic("Clarity", "Local contrast in the mid-tones: + adds punch, - softens. Strong "
                                           "edges are kept, so no halos.")
        self.sl_dehaze = basic("Dehaze", "Removes haze, mist or glare (+), or adds a veil of it (-). The haze's "
                                         "colour is taken from the picture itself.")

        # masks (v21.0.11)
        self._build_masks(card("masks", "Masks", tip="Turn every mask off without losing them"))

        # crop
        c = card("crop", "Crop and straighten")
        self.btn_ccw = GlassButton("", "rot_l", "btn", "Rotate 90° left  (Shift+R)")
        self.btn_cw = GlassButton("", "rot_r", "btn", "Rotate 90° right  (R)")
        self.btn_fliph = GlassButton("", "flip_h", "btn", "Mirror left-right")
        self.btn_flipv = GlassButton("", "flip_v", "btn", "Flip top-bottom")
        for b in (self.btn_ccw, self.btn_cw, self.btn_fliph, self.btn_flipv):
            b.setMinimumWidth(40)
        r = hrow(self.btn_ccw, self.btn_cw, self.btn_fliph, self.btn_flipv, stretch={0: 1, 1: 1, 2: 1, 3: 1})
        r.setContentsMargins(0, 1, 0, 3)
        c.addLayout(r)
        self.cmb_aspect = combo_box([(value, label) for label, value in ASPECTS])
        w = QWidget()
        w.setLayout(labelled_row("Shape", self.cmb_aspect))
        w.layout().setContentsMargins(0, 0, 0, 0)
        w.setMinimumHeight(32)
        c.addWidget(w)
        self.sl_straighten = ParamSlider("Straighten", -20.0, 20.0, 0.0, step=0.1, decimals=1,
                                         suffix="°", style="centered",
                                         tip="Positive turns the picture clockwise. The crop shrinks "
                                             "automatically so no empty corners show.")
        c.addWidget(self.sl_straighten)
        self.btn_crop_tool = GlassButton("Edit crop", None, "btn", "Drag the frame on the picture  (C)", True)
        self.btn_reset_crop = GlassButton("Reset crop", None, "btn")
        r = hrow(self.btn_crop_tool, self.btn_reset_crop, stretch={0: 1})
        r.setContentsMargins(0, 3, 0, 1)
        c.addLayout(r)
        self.lbl_crop = muted_label("")
        self.lbl_crop.hide_when_empty = True
        self.lbl_crop.hide()
        c.addWidget(self.lbl_crop)

        # lens
        c = card("lens", "Lens corrections")
        lab = SLabel("Chromatic aberration", "text", wrap=False)
        self.btn_auto_ca = GlassButton("Auto", None, "btn",
                                       "Measure the colour fringing from the picture itself and correct it")
        r = hrow(lab, self.btn_auto_ca, stretch={0: 1})
        r.setContentsMargins(0, 1, 0, 3)
        c.addLayout(r)
        self.sl_ca_red = ParamSlider(
            "Red / cyan", -60.0, 60.0, 0.0, step=0.5, decimals=1, style="centered",
            tip="Scales the red image against the green one, in 1/10000 of the frame. Removes red / cyan "
                "fringes that grow towards the corners.")
        c.addWidget(self.sl_ca_red)
        self.sl_ca_blue = ParamSlider(
            "Blue / yellow", -60.0, 60.0, 0.0, step=0.5, decimals=1, style="centered",
            tip="Scales the blue (and partly the emerald) image against the green one. Removes blue / "
                "yellow fringes that grow towards the corners.")
        c.addWidget(self.sl_ca_blue)
        self.lbl_ca = muted_label("")
        self.lbl_ca.hide_when_empty = True
        self.lbl_ca.hide()
        c.addWidget(self.lbl_ca)
        self.sl_defringe = ParamSlider(
            "Defringe", 0, 100, 0,
            tip="Removes the purple (and green) fringes along high-contrast edges, such as branches or "
                "window frames against a bright sky. Blue sky and purple objects away from such edges "
                "are left alone.")
        c.addWidget(self.sl_defringe)

        # noise
        c = card("noise", "Noise reduction")
        self.sl_chroma_nr = ParamSlider(
            "Colour noise", 0, 100, 0,
            tip="Smooths the coloured speckles and blotches of noise, guided by the picture's own edges so "
                "colours do not bleed. Brightness detail is left alone.")
        c.addWidget(self.sl_chroma_nr)

        # sensor
        c = card("sensor", "Sensor (advanced)")
        self.cmb_demosaic = combo_box([(key, text.replace("  ", " ")) for text, key in DEMOSAIC_MODES
                                       if key != "idc" or idc_demosaic_available()])
        self.cmb_demosaic.setToolTip(
            "How the full-colour picture is rebuilt from the sensor's RGBE mosaic.\n"
            "Gradient: the sharpest. Fills each colour along edges, judged from the green and emerald "
            "photosites together (they sit like green on an ordinary sensor). Takes several seconds at 100 %.\n"
            "Edge-aware: follows edges in every colour. A little more fine detail than IDC, but more "
            "colour noise and some colour fringing on fine lines.\n"
            "IDC: Sony Image Data Converter's own method, recreated. Smooth colour planes "
            "with a sharp brightness taken from the green and emerald photosites, and colour removed "
            "on the very hardest edges. With Sony colour it reproduces IDC's own files "
            "to within 1/255. Least colour noise and no colour fringes on fine lines.\n"
            "Bilinear: v15's. The softest.")
        w = QWidget()
        w.setLayout(labelled_row("Demosaic", self.cmb_demosaic))
        w.layout().setContentsMargins(0, 0, 0, 0)
        w.setMinimumHeight(32)
        c.addWidget(w)
        self.lbl_demosaic = muted_label("")
        c.addWidget(self.lbl_demosaic)
        self.sw_hot = SwitchRow(
            "Remove hot pixels", False,
            "Replaces stuck bright (or dead dark) photosites with their neighbours before the demosaic. "
            "Real points of light such as stars or glints are kept: they spread over photosites of "
            "every colour, a hot pixel does not.")
        c.addWidget(self.sw_hot)
        self.lbl_hot = muted_label("")
        c.addWidget(self.lbl_hot)
        self.cmb_black = combo_box([(key, text) for text, key in BLACK_MODES])
        w = QWidget()
        w.setLayout(labelled_row("Black level", self.cmb_black))
        w.layout().setContentsMargins(0, 0, 0, 0)
        w.setMinimumHeight(32)
        c.addWidget(w)
        self.sw_black_table = SwitchRow("Show the measured levels", False)
        c.addWidget(self.sw_black_table)
        self.lbl_black_info = muted_label("", mono=True)
        self.lbl_black_info.setVisible(False)
        c.addWidget(self.lbl_black_info)
        self._update_demosaic_note()

        # info
        c = card("info", "Image info", switchable=False, resettable=False)
        self.lbl_info = muted_label("No image loaded")
        self.lbl_info.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        c.addWidget(self.lbl_info)

        col.addStretch(1)
        scroll.setWidget(inner)
        outer.addWidget(scroll, 1)
        self.dev_scroll = scroll

        self.btn_export = GlassButton("Export this image…", None, "pri", "Ctrl+E")
        foot = QVBoxLayout()
        foot.setContentsMargins(0, 6, 0, 0)
        foot.addWidget(self.btn_export)
        outer.addLayout(foot)
        return panel

    MASK_TIPS = {
        "exposure": "Brightens (+) or darkens (-) where the mask reaches.",
        "contrast": "More (+) or less (-) contrast where the mask reaches.",
        "highlights": "Brightens (+) or darkens (-) the bright areas the mask reaches.",
        "shadows": "Brightens (+) or darkens (-) the dark areas the mask reaches.",
        "whites": "Moves the white end of the tone range where the mask reaches.",
        "blacks": "Moves the black end of the tone range where the mask reaches.",
        "temp": "Warmer (+) or cooler (-) where the mask reaches.",
        "tint": "More magenta (+) or greener (-) where the mask reaches.",
        "saturation": "More (+) or less (-) colour where the mask reaches.",
        "texture": "Brings out (+) or smooths (-) fine detail where the mask reaches.",
        "clarity": "Mid-tone local contrast where the mask reaches: + adds punch, - softens.",
        "dehaze": "Removes (+) or adds (-) haze where the mask reaches.",
    }

    def _build_masks(self, c):
        """The Masks section: add a brush or a gradient, the list of masks, and the
        selected mask's settings and adjustments."""
        self.btn_mask_brush = GlassButton("Brush", "brush", "btn", "Paint where the change goes  (K)", True)
        self.btn_mask_linear = GlassButton("Linear", "linear", "btn", "A gradient: drag from where the change "
                                           "is full to where it fades out  (M)", True)
        self.btn_mask_radial = GlassButton("Radial", "radial", "btn", "An oval: drag outwards from its middle  "
                                           "(Shift+M)", True)
        r = hrow(self.btn_mask_brush, self.btn_mask_linear, self.btn_mask_radial, stretch={0: 1, 1: 1, 2: 1})
        r.setContentsMargins(0, 1, 0, 3)
        c.addLayout(r)
        self.mask_rows = QWidget()
        self.mask_rows_lay = QVBoxLayout(self.mask_rows)
        self.mask_rows_lay.setContentsMargins(0, 2, 0, 2)
        self.mask_rows_lay.setSpacing(2)
        self._mask_rows_sig = None
        c.addWidget(self.mask_rows)
        self.lbl_mask_hint = muted_label("")
        self.lbl_mask_hint.hide_when_empty = True
        c.addWidget(self.lbl_mask_hint)

        self.mask_detail = QWidget()
        d = QVBoxLayout(self.mask_detail)
        d.setContentsMargins(0, 0, 0, 0)
        d.setSpacing(0)
        self.sw_mask_overlay = SwitchRow("Show overlay", self.mask_overlay,
                                         "Tint what the selected mask covers red  (O)")
        d.addWidget(self.sw_mask_overlay)
        self.sw_mask_invert = SwitchRow("Invert", False, "Change everything the mask does not cover instead")
        d.addWidget(self.sw_mask_invert)
        self.mask_brush_box = QWidget()
        b = QVBoxLayout(self.mask_brush_box)
        b.setContentsMargins(0, 0, 0, 0)
        b.setSpacing(0)
        self.seg_brush = SegmentedControl([("Paint", "paint"), ("Erase", "erase")], "paint")
        self.seg_brush.setToolTip("Erase takes paint away. Holding Alt while you paint erases too.")
        b.addLayout(labelled_row("Brush", self.seg_brush))
        self.sl_brush_size = ParamSlider("Size", 1, 100, self.brush["size"], tip="How wide the brush is. "
                                         "[ makes it smaller, ] larger.")
        b.addWidget(self.sl_brush_size)
        self.sl_brush_feather = ParamSlider("Feather", 0, 100, self.brush["feather"],
                                            tip="How softly the brush's edge fades out. For the next strokes.")
        b.addWidget(self.sl_brush_feather)
        d.addWidget(self.mask_brush_box)
        self.sl_mask_feather = ParamSlider("Feather", 0, 100, 50, tip="How softly the oval fades out towards "
                                                                       "its edge.")
        d.addWidget(self.sl_mask_feather)
        self.mask_sliders = {}
        for key, title, lo, hi in MASK_ADJ:
            if key == "exposure":
                sl = ParamSlider(title, lo, hi, 0.0, step=0.05, decimals=2, suffix=" EV", style="centered",
                                 tip=self.MASK_TIPS[key])
            else:
                sl = ParamSlider(title, lo, hi, 0, step=1.0, style=key if key in ("temp", "tint") else "centered",
                                 tip=self.MASK_TIPS[key])
            self.mask_sliders[key] = sl
            d.addWidget(sl)
        c.addWidget(self.mask_detail)
        self.mask_detail.hide()

    def _build_strip(self):
        strip = GlassPanel("strip", self)
        lay = QHBoxLayout(strip)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)
        self.btn_strip_add = GlassButton("+", None, "tb", "Add files…  (Ctrl+O)")
        lay.addWidget(self.btn_strip_add)
        self.rail = ThumbRail()
        lay.addWidget(self.rail, 1)
        self.strip_batch = QWidget()
        sb = QHBoxLayout(self.strip_batch)
        sb.setContentsMargins(0, 0, 0, 0)
        sb.setSpacing(4)
        sb.addWidget(GSep())
        self.lbl_strip_ticked = SLabel("", "dim", wrap=False)
        sb.addWidget(self.lbl_strip_ticked)
        self.btn_strip_sync = GlassButton("Sync…", None, "tb", "Copy this image's edits to the ticked images")
        self.btn_strip_export = GlassButton("Export…", None, "tb", "Export the ticked images")
        sb.addWidget(self.btn_strip_sync)
        sb.addWidget(self.btn_strip_export)
        lay.addWidget(self.strip_batch)
        strip.setFixedHeight(self.STRIP_H)
        strip.hide()
        return strip

    def _build_popovers(self):
        # preview quality
        pop = Popover(self, 304, "Preview quality")
        self.seg_res = SegmentedControl([("25%", "quarter"), ("50%", "half"), ("100%", "full")], self.preview_level)
        pop.lay.addLayout(labelled_row("Resolution", self.seg_res))
        self.sw_draft = SwitchRow("Draft while adjusting", self.draft_on,
                                  "Show a fast 25% draft while a slider moves, then sharpen")
        pop.lay.addWidget(self.sw_draft)
        self.lbl_res = muted_label("")
        pop.lay.addWidget(self.lbl_res)
        self.btn_full = GlassButton("Full quality now", None, "btn",
                                    "100% resolution, no draft step: every pixel exactly as a full-size "
                                    "lossless export holds it")
        pop.lay.addWidget(self.btn_full)
        self.pop_quality = pop

        # export preview
        pop = Popover(self, 304, "Export preview")
        self.cmb_proof_fmt = combo_box([], "The export's file type (the same setting as in Export settings)")
        pop.lay.addLayout(labelled_row("Format", self.cmb_proof_fmt))
        self.sl_proof_q = ParamSlider("Quality", 1, 100, 92, tip="The export's quality setting")
        pop.lay.addWidget(self.sl_proof_q)
        self.cmb_proof_view = combo_box([(key, label) for key, label in PROOF_VIEWS],
                                        "'What the compression changed' shows the difference between the "
                                        "compressed file and the same pixels uncompressed, 8 times brighter")
        pop.lay.addLayout(labelled_row("Show", self.cmb_proof_view))
        self.sw_proof_compare = SwitchRow("Compare with the preview", self.proof_compare,
                                          "A slider on the picture: the preview on its left, the export on its "
                                          "right. Drag it to compare; double-click it to centre it.")
        pop.lay.addWidget(self.sw_proof_compare)
        self.lbl_proof_opts = muted_label("")
        pop.lay.addWidget(self.lbl_proof_opts)
        self.lbl_proof = muted_label("")
        pop.lay.addWidget(self.lbl_proof)
        self.btn_export_settings = GlassButton("Export settings…", None, "btn",
                                               "Every export setting: size, sharpening, colour space, bit "
                                               "depth, compression, metadata, destination")
        pop.lay.addWidget(self.btn_export_settings)
        self.pop_proof = pop

        # defaults
        pop = Popover(self, 292, "Defaults for new images")
        self.lbl_def_summary = muted_label("")
        pop.lay.addWidget(self.lbl_def_summary)
        self.btn_save_defaults = GlassButton("Save current settings as defaults", None, "btn")
        self.btn_builtin_defaults = GlassButton("Restore built-in defaults", None, "flat")
        pop.lay.addWidget(self.btn_save_defaults)
        pop.lay.addWidget(self.btn_builtin_defaults)
        pop.lay.addWidget(muted_label("Reset edits returns an image to these. Crop and straighten are never "
                                      "saved as defaults."))
        self.pop_defaults = pop

        # develop presets, copy and paste (v21.0.10)
        pop = Popover(self, 292, "Presets")
        self.preset_rows = QWidget()
        self.preset_rows_lay = QVBoxLayout(self.preset_rows)
        self.preset_rows_lay.setContentsMargins(0, 0, 0, 0)
        self.preset_rows_lay.setSpacing(2)
        pop.lay.addWidget(self.preset_rows)
        self.btn_save_preset = GlassButton("Save current settings as a preset…", None, "btn")
        pop.lay.addWidget(self.btn_save_preset)
        self.btn_copy_settings = GlassButton("Copy settings…", None, "flat", "Ctrl+Shift+C")
        self.btn_paste_settings = GlassButton("Paste settings", None, "flat", "Ctrl+Shift+V")
        pop.lay.addLayout(hrow(self.btn_copy_settings, self.btn_paste_settings, spacing=4, stretch={0: 1, 1: 1}))
        pop.lay.addWidget(muted_label("A preset or a paste changes the open image, or every highlighted image "
                                      "while the library shows more than one."))
        self.pop_presets = pop

        # scope options
        pop = Popover(self, 286, "Scope options")
        o = self.hud.opts if hasattr(self, "hud") else SCOPE_DEFAULTS
        self.sl_scope_size = ParamSlider("Size", 70, 170, 100, step=5, suffix="%")
        pop.lay.addWidget(self.sl_scope_size)
        self.scope_hist_rows = QWidget()
        hl = QVBoxLayout(self.scope_hist_rows)
        hl.setContentsMargins(0, 0, 0, 0)
        hl.setSpacing(6)
        self.seg_scope_ch = SegmentedControl([("RGB", "RGB"), ("Luma", "Luma"), ("Both", "Both")], "RGB")
        hl.addLayout(labelled_row("Channels", self.seg_scope_ch))
        self.seg_scope_scale = SegmentedControl([("Linear", "Linear"), ("Log", "Log")], "Linear")
        hl.addLayout(labelled_row("Scale", self.seg_scope_scale))
        self.seg_scope_bins = SegmentedControl([("256", 256), ("128", 128), ("64", 64)], 256)
        hl.addLayout(labelled_row("Resolution", self.seg_scope_bins))
        self.sw_scope_clip = SwitchRow("Clipping markers", True,
                                       "Small squares that light up when any pixel is pure black (blue) or "
                                       "clipped (red)")
        hl.addWidget(self.sw_scope_clip)
        pop.lay.addWidget(self.scope_hist_rows)
        self.scope_other_rows = QWidget()
        ol = QVBoxLayout(self.scope_other_rows)
        ol.setContentsMargins(0, 0, 0, 0)
        ol.setSpacing(6)
        self.sl_scope_gain = ParamSlider("Brightness", 20, 100, 85, step=5, suffix="%")
        ol.addWidget(self.sl_scope_gain)
        self.sw_scope_grat = SwitchRow("Graticule", True)
        ol.addWidget(self.sw_scope_grat)
        pop.lay.addWidget(self.scope_other_rows)
        cap = SLabel("Moving it", "muted", wrap=False)
        cap.setFont(ui_font(12.0, 500))
        cap.setContentsMargins(0, 8, 0, 2)
        pop.lay.addWidget(cap)
        self.sw_scope_flick = SwitchRow("Flick to a corner", True,
                                        "Let go while the scope is still moving and it glides on to the corner "
                                        "it was heading for. Off: it goes to the corner nearest where you let go")
        pop.lay.addWidget(self.sw_scope_flick)
        self.sl_scope_momentum = ParamSlider("Momentum", 0, 100, SCOPE_DEFAULTS["momentum"], step=5, suffix="%",
                                             tip="How far a flick carries it: higher reaches a far corner with "
                                                 "a gentler flick")
        pop.lay.addWidget(self.sl_scope_momentum)
        self.sl_scope_glide = ParamSlider("Glide speed", 0, 100, SCOPE_DEFAULTS["glide"], step=5, suffix="%",
                                          tip="How quickly it settles into its corner")
        pop.lay.addWidget(self.sl_scope_glide)
        self.sl_scope_bounce = ParamSlider("Bounce", 0, 100, SCOPE_DEFAULTS["bounce"], step=5, suffix="%",
                                           tip="How far it overshoots its corner and springs back")
        pop.lay.addWidget(self.sl_scope_bounce)
        cap = SLabel("Advanced", "muted", wrap=False)
        cap.setFont(ui_font(12.0, 500))
        cap.setContentsMargins(0, 8, 0, 2)
        pop.lay.addWidget(cap)
        self.cmb_scope_type = combo_box([(t, t) for t in SCOPE_TYPES])
        pop.lay.addLayout(labelled_row("Scope", self.cmb_scope_type))
        self.btn_scope_hide = GlassButton("Hide", None, "flat", "Hide the scope  (H)")
        self.btn_scope_reset = GlassButton("Reset options", None, "flat", "Back to the standard histogram")
        pop.lay.addLayout(hrow(self.btn_scope_hide, self.btn_scope_reset, stretch={0: 1, 1: 1}))
        self.pop_scope = pop
        del o

        # appearance
        pop = Popover(self, 312, "Appearance")
        sw = QHBoxLayout()
        sw.setSpacing(8)
        sw.addWidget(SLabel("Accent", "text", wrap=False), 0)
        sw.addSpacing(54)
        self.accent_buttons = []
        for colour in ACCENT_CHOICES:
            b = AccentSwatch(colour)
            b.clicked.connect(lambda _c=False, colour=colour: self._set_appearance(accent=colour))
            sw.addWidget(b)
            self.accent_buttons.append(b)
        sw.addStretch(1)
        pop.lay.addLayout(sw)
        self.app_sliders = {}
        for key, label, hi, suffix in (("panel_tint", "Panel glass", 90, "%"), ("bar_tint", "Toolbar glass", 90, "%"),
                                       ("card_shade", "Card shade", 90, "%"), ("blur", "Blur", 24, " px"),
                                       ("refraction", "Edge refraction", 100, "%"),
                                       ("corners", "Corner radius", 150, "%")):
            s = ParamSlider(label, 0, hi, APPEARANCE_DEFAULTS[key], step=5 if key in ("refraction", "corners") else 1,
                            suffix=suffix, label_width=104,
                            tip="How round the corners of panels, cards, menus and buttons are: 100 % is the "
                                "original roundness, 75 % the standard. Switches and knobs stay round."
                            if key == "corners" else "")
            s.set_value(APPEARANCE[key])
            s.changed.connect(lambda v, key=key: self._set_appearance(**{key: int(round(v))}))
            pop.lay.addWidget(s)
            self.app_sliders[key] = s
        self.seg_motion = SegmentedControl([("Calm", "calm"), ("Lively", "lively"), ("Off", "off")],
                                           motion_style())
        self.seg_motion.setToolTip("Calm eases things into place, Lively adds jelly springs. "
                                   "Motion is always off while Windows' animation effects are off.")
        pop.lay.addLayout(labelled_row("Motion", self.seg_motion, 104))
        self.app_switches = {}
        for key, label, tip in (("ambient", "Ambient light", "A soft, mostly neutral glow from the picture "
                                                             "around it and under the glass"),
                                ("filmstrip", "Filmstrip", "Thumbnails along the bottom while the library is hidden"),
                                ("ratings", "Ratings and flags", "Stars and pick / reject flags in the library, the "
                                                                 "filmstrip and the top bar, and the keys 0 to 5, P, X "
                                                                 "and U. Off hides them and the keys do nothing; "
                                                                 "nothing is lost"),
                                ("rate_clicks", "Rate by clicking the stars", "Click the stars or the flag under the "
                                                                              "open image's name in the library. A "
                                                                              "click on another image only opens it"),
                                ("native_frame", "Standard title bar", "Use the normal Windows title bar instead "
                                                                       "of the built-in one (applies at once)")):
            s = SwitchRow(label, bool(APPEARANCE[key]), tip)
            s.toggled.connect(lambda on, key=key: self._set_appearance(**{key: bool(on)}))
            pop.lay.addWidget(s)
            self.app_switches[key] = s
        self.btn_app_reset = GlassButton("Reset appearance", None, "flat")
        self.btn_app_keys = GlassButton("Keyboard shortcuts", None, "flat", "F1")
        pop.lay.addLayout(hrow(self.btn_app_reset, self.btn_app_keys, spacing=4, stretch={0: 1, 1: 1}))
        about = muted_label(f"F828 Converter v{APP_VERSION}\ngithub.com/wuvshroom\n"
                            "PolyForm Noncommercial 1.0.0")
        pop.lay.addWidget(about)
        self.pop_appearance = pop

    # ------------------------------------------------------------ wiring
    def _connect(self):
        c = self.canvas
        self.btn_add_files.clicked.connect(self._add_files)
        self.btn_add_folder.clicked.connect(self._add_folder)
        self.empty.btn_files.clicked.connect(self._add_files)
        self.empty.btn_folder.clicked.connect(self._add_folder)
        self.btn_strip_add.clicked.connect(self._add_files)
        self.edit_filter.textChanged.connect(self._apply_filter)
        self.cmb_show.currentIndexChanged.connect(self._library_view_changed)
        self.cmb_sort.currentIndexChanged.connect(self._library_view_changed)
        self.btn_sort_dir.clicked.connect(self._library_view_changed)
        self.list.currentItemChanged.connect(self._current_item_changed)
        self.list.itemChanged.connect(self._update_counts)
        self.btn_check_all.clicked.connect(lambda *_: self._tick_all(not self._all_shown_ticked()))
        self.btn_remove.clicked.connect(self._remove_selected)
        self.rail.openRequested.connect(self._open_from_strip)

        self.btn_reset.clicked.connect(self._reset_edits)
        self.btn_defaults.clicked.connect(self._open_defaults_menu)
        self.btn_save_defaults.clicked.connect(self._save_defaults)
        self.btn_builtin_defaults.clicked.connect(self._restore_builtin_defaults)
        self.seg_colour.changed.connect(self._render_changed)
        self.cmb_wb.currentIndexChanged.connect(self._wb_preset_changed)
        self.btn_auto_wb.clicked.connect(lambda *_: self._apply_wb_preset("auto"))
        self.btn_pick_wb.clicked.connect(lambda *_: self._set_tool("pick" if self.btn_pick_wb.isChecked() else "pan"))
        self.sl_temp.changed.connect(self._temp_tint_changed)
        self.sl_tint.changed.connect(self._temp_tint_changed)
        self.sl_exp.changed.connect(self._tone_changed)
        self.sl_black.changed.connect(self._tone_changed)
        for sl in self._basic_sliders().values():
            sl.changed.connect(self._tone_changed)
        self.seg_curve.changed.connect(self._curve_channel_changed)
        self.curve_editor.changed.connect(self._curve_changed)
        self.curve_editor.picked.connect(self._update_curve_label)
        self.btn_curve_reset.clicked.connect(lambda *_: self.curve_editor.reset_channel())
        self.sw_rolloff.toggled.connect(self._tone_changed)
        self.sw_highlights.toggled.connect(self._tone_changed)
        self.sw_ir.toggled.connect(self._tone_changed)
        self.cmb_demosaic.currentIndexChanged.connect(self._demosaic_changed)
        self.sw_hot.toggled.connect(self._hot_changed)
        self.sl_ca_red.changed.connect(self._lens_changed)
        self.sl_ca_blue.changed.connect(self._lens_changed)
        self.btn_auto_ca.clicked.connect(self._auto_ca)
        self.sl_defringe.changed.connect(self._detail_changed)
        self.sl_chroma_nr.changed.connect(self._detail_changed)
        self.cmb_black.currentIndexChanged.connect(self._black_mode_changed)
        self.sw_black_table.toggled.connect(lambda on: self.lbl_black_info.setVisible(on))
        self.cmb_aspect.currentIndexChanged.connect(self._aspect_changed)
        self.sl_straighten.changed.connect(self._straighten_changed)
        self.btn_crop_tool.clicked.connect(lambda *_: self._set_tool("crop" if self.btn_crop_tool.isChecked() else "pan"))
        self.btn_reset_crop.clicked.connect(self._reset_crop)
        self.btn_cw.clicked.connect(lambda *_: self._orient("cw"))
        self.btn_ccw.clicked.connect(lambda *_: self._orient("ccw"))
        self.btn_fliph.clicked.connect(lambda *_: self._orient("fliph"))
        self.btn_flipv.clicked.connect(lambda *_: self._orient("flipv"))
        for key, card in self.cards.items():
            card.reset_clicked.connect(lambda key=key: self._reset_section(key))
            card.enabled_changed.connect(lambda on, key=key: self._section_switched(key, on))
            card.toggled_open.connect(lambda on, key=key: self._card_folded(key, on))

        self.btn_pan.clicked.connect(lambda *_: self._set_tool("pan"))
        self.btn_crop.clicked.connect(lambda *_: self._set_tool("crop"))
        self.btn_pick.clicked.connect(lambda *_: self._set_tool("pick"))
        self.btn_mask.clicked.connect(lambda *_: self._set_tool("mask"))
        self.btn_mask_brush.clicked.connect(lambda *_: self._mask_start("brush"))
        self.btn_mask_linear.clicked.connect(lambda *_: self._mask_start("linear"))
        self.btn_mask_radial.clicked.connect(lambda *_: self._mask_start("radial"))
        self.sw_mask_overlay.toggled.connect(self._overlay_toggled)
        self.sw_mask_invert.toggled.connect(self._mask_invert)
        self.seg_brush.changed.connect(self._brush_changed)
        self.sl_brush_size.changed.connect(self._brush_changed)
        self.sl_brush_feather.changed.connect(self._brush_changed)
        self.sl_mask_feather.changed.connect(self._mask_feather)
        for key, sl in self.mask_sliders.items():
            sl.changed.connect(lambda v, key=key: self._mask_adjusted(key, v))
        self.btn_undo.clicked.connect(self._undo)
        self.btn_redo.clicked.connect(self._redo)
        self.btn_zoom_in.clicked.connect(lambda *_: c.zoom_step(+1))
        self.btn_zoom_out.clicked.connect(lambda *_: c.zoom_step(-1))
        self.btn_fit.clicked.connect(lambda *_: c.fit())
        self.btn_100.clicked.connect(lambda *_: c.actual_size())
        self.sl_zoom.valueChanged.connect(self._zoom_slider_moved)
        self.btn_clip.toggled.connect(self._request)
        self.btn_before.toggled.connect(self._before_toggled)
        self.btn_proof.toggled.connect(self._proof_toggled)
        self.btn_proof_menu.clicked.connect(self._open_proof_menu)
        self.btn_quality.clicked.connect(self._open_quality_menu)
        self.btn_lib.clicked.connect(lambda *_: self._set_lib_open(self.btn_lib.isChecked()))
        self.btn_dev.clicked.connect(lambda *_: self._set_dev_open(self.btn_dev.isChecked()))
        self.btn_scope.clicked.connect(lambda *_: self._set_scope_visible(self.btn_scope.isChecked()))
        self.btn_app.clicked.connect(lambda *_: self._open_appearance_menu(source="app"))
        self.btn_settings.clicked.connect(lambda *_: self._open_appearance_menu(source="gear"))
        self.btn_min.clicked.connect(self.showMinimized)
        self.btn_max.clicked.connect(self.toggle_maximized)
        self.btn_close.clicked.connect(self.close)

        self.seg_res.changed.connect(self._preview_level_changed)
        self.sw_draft.toggled.connect(self._draft_toggled)
        self.btn_full.clicked.connect(self._full_quality)
        self.cmb_proof_fmt.currentIndexChanged.connect(self._proof_format_changed)
        self.sl_proof_q.changed.connect(self._proof_quality_changed)
        self.cmb_proof_view.currentIndexChanged.connect(lambda *_: (self._sync_compare(), self._request_proof()))
        self.sw_proof_compare.toggled.connect(self._proof_compare_toggled)
        self.btn_export_settings.clicked.connect(self._export_settings)
        self.btn_presets.clicked.connect(self._open_presets_menu)
        self.btn_save_preset.clicked.connect(self._save_preset)
        self.btn_copy_settings.clicked.connect(self._copy_settings)
        self.btn_paste_settings.clicked.connect(self._paste_settings)
        for pop, btn in ((self.pop_quality, self.btn_quality), (self.pop_proof, self.btn_proof_menu),
                         (self.pop_defaults, self.btn_defaults), (self.pop_appearance, self.btn_settings),
                         (self.pop_presets, self.btn_presets)):
            pop.closed.connect(lambda btn=btn: btn.setChecked(False))

        self.hud.optionsRequested.connect(self._open_scope_menu)
        self.hud.cornerChanged.connect(lambda *_: self._save_scope())
        self.sl_scope_size.changed.connect(lambda v: self._scope_option(size=int(round(v))))
        self.sl_scope_gain.changed.connect(lambda v: self._scope_option(gain=int(round(v))))
        self.seg_scope_ch.changed.connect(lambda k: self._scope_option(channels=k))
        self.seg_scope_scale.changed.connect(lambda k: self._scope_option(scale=k))
        self.seg_scope_bins.changed.connect(lambda k: self._scope_option(bins=int(k)))
        self.sw_scope_clip.toggled.connect(lambda on: self._scope_option(clip=bool(on)))
        self.sw_scope_grat.toggled.connect(lambda on: self._scope_option(graticule=bool(on)))
        self.sw_scope_flick.toggled.connect(lambda on: (self._scope_option(flick=bool(on)),
                                                        self.sl_scope_momentum.setEnabled(bool(on))))
        self.sl_scope_momentum.changed.connect(lambda v: self._scope_option(momentum=int(round(v))))
        self.sl_scope_glide.changed.connect(lambda v: self._scope_option(glide=int(round(v))))
        self.sl_scope_bounce.changed.connect(lambda v: self._scope_option(bounce=int(round(v))))
        self.cmb_scope_type.currentIndexChanged.connect(
            lambda *_: self._scope_option(type=self.cmb_scope_type.currentData()))
        self.btn_scope_hide.clicked.connect(lambda *_: (self.pop_scope.close_menu(), self._set_scope_visible(False)))
        self.btn_scope_reset.clicked.connect(self._reset_scope)
        self.btn_app_reset.clicked.connect(self._reset_appearance)
        self.seg_motion.changed.connect(lambda k: self._set_appearance(motion=k))
        self.btn_app_keys.clicked.connect(self._show_shortcuts)

        c.cropChanged.connect(self._crop_dragged)
        c.cropFinished.connect(self._crop_finished)
        c.pointPicked.connect(self._picked)
        c.applyRequested.connect(self._apply_requested)
        c.maskSelected.connect(self._select_mask)
        c.maskChanged.connect(self._mask_changed)
        c.maskCreated.connect(self._mask_created)
        c.strokePainted.connect(self._stroke_painted)
        c.maskDeleteRequested.connect(lambda: self._delete_mask())
        c.zoomChanged.connect(self._zoom_changed)

        self.seg_res.set_key(self.preview_level, animate=False)
        self._sync_proof_controls()
        self._update_res_note()

        self.btn_sync.clicked.connect(self._sync)
        self.btn_strip_sync.clicked.connect(self._sync)
        self.btn_export.clicked.connect(lambda *_: self._export(False))
        self.btn_export_checked.clicked.connect(lambda *_: self._export(True))
        self.btn_strip_export.clicked.connect(lambda *_: self._export(True))

        for keys, slot in (("Ctrl+O", self._add_files), ("Ctrl+Shift+O", self._add_folder),
                           ("Ctrl+E", lambda: self._export(False)), ("Ctrl+Shift+E", lambda: self._export(True)),
                           ("V", lambda: self._set_tool("pan")), ("C", lambda: self._set_tool("crop")),
                           ("W", lambda: self._set_tool("pick")), ("R", lambda: self._orient("cw")),
                           ("Shift+R", lambda: self._orient("ccw")), ("F", lambda: self.canvas.fit()),
                           ("Z", self._zoom_toggle), ("+", lambda: self.canvas.zoom_step(+1)),
                           ("=", lambda: self.canvas.zoom_step(+1)), ("-", lambda: self.canvas.zoom_step(-1)),
                           ("J", lambda: self.btn_clip.toggle()), ("\\", lambda: self.btn_before.toggle()),
                           ("H", lambda: self._set_scope_visible(not self.hud.opts.get("visible", True))),
                           ("Ctrl+Z", self._undo), ("Ctrl+Shift+Z", self._redo), ("Ctrl+Y", self._redo),
                           ("Tab", lambda: self._tab_key(False)), ("Shift+Tab", lambda: self._tab_key(True)),
                           ("F6", lambda: self._move_focus(True, region=True)),
                           ("Shift+F6", lambda: self._move_focus(False, region=True)),
                           ("F1", self._show_shortcuts), ("?", self._show_shortcuts),
                           ("Ctrl+,", lambda: self._open_appearance_menu(source="gear")),
                           *((key + str(n), lambda n=n: self._set_rating(n)) for n in range(6) for key in ("", "Num+")),
                           ("P", lambda: self._set_flag(1)), ("X", lambda: self._set_flag(-1)),
                           ("U", lambda: self._set_flag(0)),
                           ("Ctrl+Shift+C", self._copy_settings), ("Ctrl+Shift+V", self._paste_settings),
                           ("K", lambda: self._mask_start("brush")), ("M", lambda: self._mask_start("linear")),
                           ("Shift+M", lambda: self._mask_start("radial")), ("O", lambda: self._overlay_toggled()),
                           ("[", lambda: self._brush_step(-1)), ("]", lambda: self._brush_step(+1))):
            shortcut = QShortcut(QKeySequence(keys), self)
            shortcut.activated.connect(slot)
        QApplication.instance().focusChanged.connect(note_focus_change)

    def _zoom_toggle(self):
        """Z: 100 % (one screen pixel per image pixel), or back to Fit when already there."""
        if self.btn_100.isChecked():
            self.canvas.fit()
        else:
            self.canvas.actual_size()

    def _show_shortcuts(self, *_):
        for pop in self._popovers():
            if pop.is_open():
                pop.close_menu()
        ShortcutsDialog(self).exec()

    # ------------------------------------------------------------ keyboard focus
    def _tab_key(self, shift):
        """With the picture (or nothing) focused, Tab hides the library and
        Shift+Tab the Develop panel. Once a control has the keyboard focus (F6,
        or typing in a text box), and inside an open menu, they move the focus."""
        fw = QApplication.focusWidget()
        typing = isinstance(fw, (QLineEdit, QAbstractSpinBox))
        navigating = _KEYBOARD_FOCUS[0] and fw is not None and fw is not self.canvas and fw.window() is self
        if typing or navigating or any(p.is_open() for p in self._popovers()):
            self._move_focus(not shift)
        elif shift:
            self._set_dev_open(not self.dev_open)
        else:
            self._set_lib_open(not self.lib_open)

    def _focus_regions(self):
        """The parts of the window, in reading order. An open menu keeps the focus inside itself."""
        open_menus = [p for p in self._popovers() if p.isVisible()]
        if open_menus:
            return [open_menus[-1]]
        return [self.topbar, self.empty, self.lib_panel, self.strip, self.hud, self.dev_panel, self.toast]

    def _focus_chain(self, root):
        """The controls Tab reaches inside root, row by row, left to right."""
        found = []
        for w in [root] + root.findChildren(QWidget):
            if (w.focusPolicy().value & 1 and w.isEnabled() and w.isVisible() and w.window() is self
                    and not isinstance(w, (QScrollArea, Popover, Canvas))):
                p = w.mapTo(self, QPoint(0, 0))
                found.append((p.y() + w.height() / 2.0, p.x(), w.height(), w))
        found.sort(key=lambda t: t[0])
        rows = []
        for cy, x, h, w in found:                # a row: centres closer than half the shorter control
            if rows and abs(cy - rows[-1][0]) <= max(6.0, min(h, rows[-1][1]) / 2.0):
                rows[-1][2].append((x, w))
            else:
                rows.append([cy, h, [(x, w)]])
        return [w for _cy, _h, row in rows for _x, w in sorted(row, key=lambda t: t[0])]

    def _move_focus(self, forward=True, region=False):
        """Tab / Shift+Tab: the next or previous control. F6 / Shift+F6: the first
        control of the next or previous part of the window."""
        chains = [c for c in (self._focus_chain(r) for r in self._focus_regions() if r.isVisible()) if c]
        if not chains:
            return
        step = 1 if forward else -1
        fw = QApplication.focusWidget()
        at = None
        for i, chain in enumerate(chains):
            for j, w in enumerate(chain):
                if fw is not None and (w is fw or w.isAncestorOf(fw)):
                    at = (i, j)
        if region:
            i = (at[0] if at else (-1 if forward else 0)) + step
            target = chains[i % len(chains)][0]
        else:
            flat = [w for chain in chains for w in chain]
            k = flat.index(chains[at[0]][at[1]]) + step if at else (0 if forward else -1)
            target = flat[k % len(flat)]
        target.setFocus(Qt.FocusReason.TabFocusReason if forward else Qt.FocusReason.BacktabFocusReason)
        _KEYBOARD_FOCUS[0] = True
        if self.dev_scroll.isAncestorOf(target):
            self.dev_scroll.ensureWidgetVisible(target, 0, 24)
        target.update()

    def keyPressEvent(self, e):
        fw = QApplication.focusWidget()
        if (e.key() == Qt.Key.Key_Escape and fw is not None and fw is not self.canvas
                and not any(p.is_open() for p in self._popovers())):
            self.canvas.setFocus(Qt.FocusReason.OtherFocusReason)     # back to the picture: Tab hides panels again
            return
        super().keyPressEvent(e)

    def _popovers(self):
        return [self.pop_quality, self.pop_proof, self.pop_defaults, self.pop_scope, self.pop_appearance,
                self.pop_presets]

    # ------------------------------------------------------------ layout
    def _column(self):
        W = self.width()
        left = self.GAP + (self.LIB_W + self.GAP if self.lib_open else 0)
        right = W - self.GAP - (self.DEV_W + self.GAP if self.dev_open else 0)
        return left, right

    def _strip_on(self):
        return (not self.lib_open) and bool(APPEARANCE.get("filmstrip", True)) and bool(self.entries)

    def hud_area(self):
        left, right = self._column()
        bottom = self.height() - self.GAP - (self.STRIP_H + 14 if self._strip_on() else 0)
        return QRectF(left, self.TOP, max(10, right - left), max(10, bottom - self.TOP))

    def _hud_pos(self, corner):
        area = self.hud_area()
        bw, bh = self.hud.body_size()
        x = area.left() if corner[1] == "l" else area.right() - bw
        y = area.top() if corner[0] == "t" else area.bottom() - bh
        return QPoint(int(round(x)) - ScopeHud.M, int(round(y)) - ScopeHud.M)

    def _layout(self, animate=True):
        W, H = self.width(), self.height()
        self.canvas.setGeometry(0, 0, W, H)
        cap_w = 3 * 46 if self.frameless else 0
        self._bar_layout.setContentsMargins(8, 8, 8 + cap_w, 0)
        self.topbar.setGeometry(0, 0, W, 48)
        for i, b in enumerate((self.btn_min, self.btn_max, self.btn_close)):
            b.setGeometry(W - cap_w + i * 46, 0, 46, 32)
            b.raise_()
        ph = H - self.TOP - self.GAP
        self.lib_slide.place(QRect(self.GAP, self.TOP, self.LIB_W, ph))
        self.dev_slide.place(QRect(W - self.GAP - self.DEV_W, self.TOP, self.DEV_W, ph))
        left, right = self._column()
        strip_on = self._strip_on()
        if strip_on:
            self._update_strip()
            content = self.rail.content_width() + 12 + 26 + 8 + 8 + (self.strip_batch.sizeHint().width() + 8
                                                                     if self.strip_batch.isVisible() else 0)
            sw = int(min(right - left, content + 12))
            self.strip_slide.place(QRect(int(left + (right - left - sw) / 2), H - self.GAP - self.STRIP_H, sw,
                                         self.STRIP_H))
            if not self.strip.isVisible():
                self.strip_slide.slide_in(0, self.STRIP_H + self.GAP + 64)
        else:
            self.strip_slide.stop()
            self.strip.hide()
        bottom = H - self.GAP - (self.STRIP_H + 14 if strip_on else 0)
        free = QRectF(left, self.TOP, max(40, right - left), max(40, bottom - self.TOP))
        self.canvas.set_free_rect(free, animate=animate)
        self.empty.adjustSize()
        self.empty.move(int(free.center().x() - self.empty.width() / 2),
                        int(free.center().y() - self.empty.height() / 2))
        self.empty.setVisible(not self.entries)
        self.hud.move_to_corner(animate=animate)
        self._place_toast()
        g = 5
        maximised = self.isMaximized() or self.isFullScreen()
        for grip, rect in zip(self.grips, (QRect(0, g, g, H - 2 * g), QRect(W - g, g, g, H - 2 * g),
                                           QRect(g, 0, W - 2 * g - cap_w, g), QRect(g, H - g, W - 2 * g, g),
                                           QRect(0, 0, g, g), QRect(W - g, H - g, g, g),
                                           QRect(W - g, 0, g, g), QRect(0, H - g, g, g))):
            grip.setGeometry(rect)
            grip.setVisible(self.frameless and not maximised)
            grip.raise_()
        self._fit_topbar()
        self.btn_lib.setChecked(self.lib_open)
        self.btn_dev.setChecked(self.dev_open)
        self.btn_scope.setChecked(bool(self.hud.opts.get("visible", True)))
        self.canvas.update()

    def _fit_topbar(self):
        """Narrow windows (or a long file name and export preview line): drop the
        button labels, then the picture size, then the app name, until the bar fits.
        Without this the groups squeeze into each other and clip their contents."""
        W = self.width()
        cap_w = 3 * 46 if self.frameless else 0
        has_dims = bool(self.lbl_dims.text())
        for level in range(4):
            for b in (self.btn_before, self.btn_clip, self.btn_proof):
                b.set_label_visible(level < 1)
            self.lbl_dims.setVisible(has_dims and level < 2)
            self.btn_app.setVisible(level < 3)
            self._bar_layout.invalidate()
            need = sum(g.sizeHint().width() for g in (self.grp_app, self.grp_file, self.grp_zoom, self.grp_tools,
                                                       self.grp_view, self.grp_panels))
            # the state line ("Before", "As exported", "Rendering…") comes and goes and shortens itself with …
            # to fit what is left, so it never decides what else is shown (that would make the bar flicker)
            need -= self.lbl_flag.sizeHint().width() if self.lbl_flag.text() else 0
            need += 5 * self._bar_layout.spacing() + 12 + cap_w + 8
            if need <= W:
                break

    def _place_toast(self):
        if not hasattr(self, "toast"):
            return
        left, right = self._column()
        self.toast.adjustSize()
        w = min(self.toast.sizeHint().width(), int(right - left - 24))
        self.toast.resize(max(120, w), self.toast.sizeHint().height())
        bottom = self.height() - self.GAP - (self.STRIP_H + 14 if self._strip_on() else 0) - 14
        x = int(left + (right - left - self.toast.width()) / 2)
        y = int(bottom - self.toast.height())
        if self.hud.isVisible() and self.hud.opts.get("corner", "tl")[0] == "b":
            g = self.hud.glass_geometry()               # keep clear of a scope in a bottom corner
            if QRectF(x, y, self.toast.width(), self.toast.height()).intersects(g.adjusted(-8, -8, 8, 8)):
                y = int(g.top() - 10 - self.toast.height())
        self.toast.move(x, y)

    def _shadow_targets(self):
        out = []
        for g in (self.grp_app, self.grp_file, self.grp_zoom, self.grp_tools, self.grp_view, self.grp_panels):
            if g.isVisible() and self.topbar.isVisible():
                out.append((QRectF(g.geometry()).translated(QPointF(self.topbar.pos())), "grp", False))
        for w, kind in ((self.lib_panel, "panel"), (self.dev_panel, "panel"), (self.strip, "strip")):
            if w.isVisible():
                out.append((QRectF(w.geometry()), kind, False))
        if self.toast.isVisible():                   # its shadow fades in with it
            out.append((QRectF(self.toast.geometry()), "toast", False, self.toast.reveal.live_amount(self.toast)))
        if self.hud.isVisible():
            out.append((self.hud.glass_geometry(), "hud", self.hud._dragging, self.hud.appear_amount()))
        return out

    def layer_grab(self, rect, menu=None):
        """A still picture of the window under rect for the glass of `menu` to bend: the
        window without that menu (other open menus, under it, are in it, with their shadows)."""
        dpr = max(1.0, self.devicePixelRatioF())
        img = QImage(max(1, int(math.ceil(rect.width() * dpr))), max(1, int(math.ceil(rect.height() * dpr))),
                     QImage.Format.Format_ARGB32_Premultiplied)
        img.setDevicePixelRatio(dpr)
        img.fill(Canvas.BG)
        p = QPainter(img)
        for w in (self.canvas, self.empty, self.topbar, self.lib_panel, self.dev_panel, self.strip, self.hud,
                  self.btn_min, self.btn_max, self.btn_close):
            if w.isVisible():
                render_part(p, w, w.geometry(), rect)
        paint_open_menus(p, self, rect, menu)
        p.end()
        return img

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._layout(animate=False)
        for pop in self._popovers() + self.findChildren(ComboMenu):
            pop.close_menu()

    def event(self, ev):
        if ev.type() == QEvent.Type.WindowActivate and self._taskbar_clear.isActive():
            self._taskbar_clear.stop()
            self.taskbar.clear()
        return super().event(ev)

    def changeEvent(self, event):
        super().changeEvent(event)
        if event.type() == QEvent.Type.WindowStateChange:
            maxed = self.isMaximized()
            self.btn_max.set_icon("restore" if maxed else "max")
            self.btn_max.setToolTip("Restore" if maxed else "Maximise")
            self._layout(animate=False)

    def toggle_maximized(self):
        if self.isMaximized():
            self.showNormal()
        else:
            self.showMaximized()

    def showEvent(self, event):
        super().showEvent(event)
        if self.frameless and sys.platform == "win32":
            try:                                        # Windows 11: rounded window corners
                import ctypes
                pref = ctypes.c_int(2)
                ctypes.windll.dwmapi.DwmSetWindowAttribute(int(self.winId()), 33, ctypes.byref(pref), 4)
            except Exception:
                pass

    # ------------------------------------------------------------ panels
    def _set_lib_open(self, on):
        on = bool(on)
        self.btn_lib.setChecked(on)
        if on == self.lib_open:
            return
        self.lib_open = on
        self.settings.setValue("library_open", "true" if on else "false")
        if on:
            self._layout()
            self.lib_slide.slide_in(-(self.LIB_W + self.GAP + 64), 0)
        else:
            self.lib_slide.stop()
            self.lib_panel.hide()
            self._layout()
            self.canvas.refresh_shadows()

    def _set_dev_open(self, on):
        on = bool(on)
        self.btn_dev.setChecked(on)
        if on == self.dev_open:
            return
        self.dev_open = on
        self.settings.setValue("develop_open", "true" if on else "false")
        if on:
            self._layout()
            self.dev_slide.slide_in(self.DEV_W + self.GAP + 64, 0)
        else:
            self.dev_slide.stop()
            self.dev_panel.hide()
            self._layout()
            self.canvas.refresh_shadows()

    def _glass_moved(self):
        self.canvas.refresh_shadows()

    def _set_scope_visible(self, on):
        on = bool(on)
        self.btn_scope.setChecked(on)
        if self.hud.opts.get("visible", True) != on:
            self.hud.opts["visible"] = on
            self._save_scope()
        on = on and self._shown is not None      # without a picture it waits for the next one
        if on == self.hud.isVisible():
            return
        if on:
            self.hud.set_image(self._shown, self._shown_scope)
            self.hud.move_to_corner(animate=False)
            self.hud.appear()
        else:
            self.pop_scope.close_menu()
            self.hud.hide()
            self.canvas.refresh_shadows()

    def _update_strip(self):
        entries = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.isHidden():
                continue
            path = item.data(Qt.ItemDataRole.UserRole)
            icon = item.icon()
            pix = icon.pixmap(QSize(160, 120)) if not icon.isNull() else None
            entries.append((path, pix, item.checkState() == Qt.CheckState.Checked, path == self.current)
                           + self._marks(path))
        self.rail.set_entries(entries)
        k = len(self._checked_paths())
        self.strip_batch.setVisible(k > 0)
        self.lbl_strip_ticked.setText(f"{k} ticked")
        self.rail.setFixedWidth(max(56, min(self.rail.content_width(), max(56, self.width() - 760))))
        self.rail.ensure_current_visible()

    # ------------------------------------------------------------ menus
    def _anchor_below(self, widget, right=False):
        g = widget.mapTo(self, QPoint(0, 0))
        grp = widget.parentWidget()
        y = grp.mapTo(self, QPoint(0, grp.height())).y() + 6 if grp is not None else g.y() + widget.height() + 6
        x = g.x() + (widget.width() if right else 0)
        if grp is not None and isinstance(grp, GlassPanel):
            gx = grp.mapTo(self, QPoint(0, 0)).x()
            x = gx + grp.width() if right else gx
        return QPoint(x, y)

    def _open_quality_menu(self, *_):
        if self.pop_quality.is_open():
            self.pop_quality.close_menu()
            return
        self.btn_quality.setChecked(True)
        self.pop_quality.open_at(self._anchor_below(self.btn_quality), "tl")

    def _open_proof_menu(self, *_):
        if self.pop_proof.is_open():
            self.pop_proof.close_menu()
            return
        self._sync_proof_controls()
        self.btn_proof_menu.setChecked(True)
        self.pop_proof.open_at(self._anchor_below(self.btn_proof_menu, right=True), "tr")

    def _open_defaults_menu(self, *_):
        if self.pop_defaults.is_open():
            self.pop_defaults.close_menu()
            return
        self.lbl_def_summary.setText(self._defaults_summary())
        self.btn_defaults.setChecked(True)
        g = self.btn_defaults.mapTo(self, QPoint(self.btn_defaults.width() + 6, self.btn_defaults.height() + 13))
        self.pop_defaults.open_at(g, "tr")

    def _open_appearance_menu(self, *_, source=None):
        if self.pop_appearance.is_open():
            self.pop_appearance.close_menu()
            return
        if source is not None:
            self._appearance_from = source
        from_gear = getattr(self, "_appearance_from", "gear") == "gear" or not self.btn_app.isVisible()
        for key, s in self.app_sliders.items():
            s.set_value(APPEARANCE[key])
        for key, s in self.app_switches.items():
            s.switch.blockSignals(True)
            s.setChecked(bool(APPEARANCE[key]))
            s.switch.blockSignals(False)
        self.seg_motion.set_key(motion_style(), animate=False)
        for b in self.accent_buttons:
            b.update()
        if from_gear:
            self.btn_settings.setChecked(True)
            self.pop_appearance.open_at(self._anchor_below(self.btn_settings, right=True), "tr")
        else:
            self.btn_settings.setChecked(False)
            self.pop_appearance.open_at(self._anchor_below(self.btn_app), "tl")

    def _open_scope_menu(self):
        if self.pop_scope.is_open():
            self.pop_scope.close_menu()
            return
        o = self.hud.opts
        self._loading = True
        try:
            self.sl_scope_size.set_value(o["size"])
            self.sl_scope_gain.set_value(o["gain"])
            self.seg_scope_ch.set_key(o["channels"], animate=False)
            self.seg_scope_scale.set_key(o["scale"], animate=False)
            self.seg_scope_bins.set_key(int(o["bins"]), animate=False)
            self.sw_scope_clip.setChecked(o["clip"])
            self.sw_scope_grat.setChecked(o["graticule"])
            self.sw_scope_flick.setChecked(bool(o["flick"]))
            self.sl_scope_momentum.set_value(o["momentum"])
            self.sl_scope_momentum.setEnabled(bool(o["flick"]))
            self.sl_scope_glide.set_value(o["glide"])
            self.sl_scope_bounce.set_value(o["bounce"])
            self.cmb_scope_type.setCurrentIndex(max(0, self.cmb_scope_type.findData(o["type"])))
        finally:
            self._loading = False
        self._scope_rows()
        self.pop_scope.open_at(*self._scope_menu_anchor())

    def _scope_rows(self):
        hist = self.hud.opts["type"] == "Histogram"
        self.scope_hist_rows.setVisible(hist)
        self.scope_other_rows.setVisible(not hist)

    def _scope_option(self, **kw):
        if self._loading:
            return
        self.hud.set_options(**kw)
        if "type" in kw:
            self._scope_rows()
        self._save_scope()
        if self.pop_scope.is_open():             # the menu stays beside the scope as it resizes
            self.pop_scope.move_to(*self._scope_menu_anchor())
        self.canvas.update()

    def _scope_menu_anchor(self):
        """Where the scope menu hangs: under the scope (above it in a bottom corner),
        from where the scope is heading rather than where it is mid-spring."""
        corner = self.hud.opts["corner"]
        pos = self._hud_pos(corner)
        bw, bh = self.hud.body_size()
        x = pos.x() + ScopeHud.M + (0 if corner[1] == "l" else bw)
        y = pos.y() + ScopeHud.M + (bh + 6 if corner[0] == "t" else -6)
        return QPoint(int(x), int(y)), ("t" if corner[0] == "t" else "b") + corner[1]

    def _reset_scope(self, *_):
        corner = self.hud.opts["corner"]
        self.hud.opts = dict(SCOPE_DEFAULTS, corner=corner)
        self.hud.set_options()
        self.pop_scope.close_menu()
        self._save_scope()

    def _save_scope(self):
        self.settings.setValue("scope_v21", json.dumps(self.hud.opts))

    def _set_appearance(self, **kw):
        if self._loading:
            return
        old_accent = APPEARANCE["accent"]
        old_frame = APPEARANCE["native_frame"]
        old_corners = APPEARANCE["corners"]
        old_ratings = (APPEARANCE["ratings"], APPEARANCE["rate_clicks"])
        APPEARANCE.update(kw)
        apply_corners()
        APPEARANCE_VERSION[0] += 1
        _CALM[0] = motion_style() != "lively"
        self._save_appearance()
        if APPEARANCE["accent"] != old_accent:
            QApplication.instance().setStyleSheet(build_stylesheet())
            QApplication.instance().setPalette(dark_palette())
        elif APPEARANCE["corners"] != old_corners:      # the text fields' corners: once the slider rests
            if getattr(self, "_qss_timer", None) is None:
                self._qss_timer = QTimer(self)
                self._qss_timer.setSingleShot(True)
                self._qss_timer.setInterval(200)
                self._qss_timer.timeout.connect(lambda: QApplication.instance().setStyleSheet(build_stylesheet()))
            self._qss_timer.start()
        if APPEARANCE["native_frame"] != old_frame:
            QTimer.singleShot(0, self._apply_frame)
        if (APPEARANCE["ratings"], APPEARANCE["rate_clicks"]) != old_ratings:
            self._ratings_switched()
        self.canvas._base = None
        self.canvas._invalidate()
        self._layout(animate=True)
        for b in self.accent_buttons:
            b.update()
        self.update()
        self.pop_appearance.refresh_backdrop()

    def _apply_frame(self):
        self.pop_appearance.close_menu()
        self.frameless = not APPEARANCE["native_frame"]
        geo = self.geometry()
        flags = Qt.WindowType.Window
        if self.frameless:
            flags |= Qt.WindowType.FramelessWindowHint
        self.setWindowFlags(flags)
        for b in (self.btn_min, self.btn_max, self.btn_close):
            b.setVisible(self.frameless)
        self.show()
        self.setGeometry(geo)
        self._layout(animate=False)

    def _reset_appearance(self, *_):
        values = dict(APPEARANCE_DEFAULTS)
        for key in ("native_frame", "ratings", "rate_clicks"):     # behaviour, not looks: kept
            values[key] = APPEARANCE[key]
        self._set_appearance(**values)
        self._open_appearance_menu()
        self._open_appearance_menu()

    # ------------------------------------------------------------ library
    def _add_files(self, *_):
        paths, _filter = QFileDialog.getOpenFileNames(
            self, "Add raw files", self._last_dir(), "Sony RAW (*.srf *.SRF);;All files (*)")
        if paths:
            self.settings.setValue("last_dir", os.path.dirname(paths[0]))
            self.add_paths(paths)

    def _add_folder(self, *_):
        folder = QFileDialog.getExistingDirectory(self, "Add a folder of raw files", self._last_dir())
        if folder:
            self.settings.setValue("last_dir", folder)
            self.add_paths([folder])

    @staticmethod
    def _norm(path):
        return os.path.normpath(os.path.abspath(path))

    def add_paths(self, paths, remember=True, quiet=False, recursive=None, select=True):
        """Add files and/or folders to the library. Returns how many new images were added.
        remember: keep these folders / files for the next launch. quiet: no message when
        nothing is found (used when the remembered library is restored)."""
        if recursive is None:
            recursive = self.sw_subfolders.isChecked()
        paths = [self._norm(p) for p in paths if p]
        try:
            files = [self._norm(p) for p in find_raw_files(paths, recursive=recursive)]
        except OSError as exc:                   # a folder that cannot be read
            if not quiet:
                self._message(f"Could not read that folder: {exc.strerror or exc}")
            return 0
        keys = {os.path.normcase(f) for f in files}
        if remember:
            changed = False
            for p in paths:                      # remember only what gave us raws
                pk = os.path.normcase(p)
                under = pk in keys or (os.path.isdir(p) and any(k.startswith(pk.rstrip(os.sep) + os.sep)
                                                                for k in keys))
                if under and self._sources.get(p) != recursive:
                    self._sources[p] = bool(recursive)
                    changed = True
            if self._excluded & keys:            # added again on purpose: no longer left out
                self._excluded -= keys
                changed = True
            if changed:
                self._save_library()
        else:
            files = [f for f in files if os.path.normcase(f) not in self._excluded]
        have = {os.path.normcase(p) for p in self.entries}
        new = []
        for f in files:
            k = os.path.normcase(f)
            if k not in have:
                have.add(k)
                new.append(f)
        if not files:
            if not quiet:
                self._message("No .SRF files were found there." +
                              ("" if recursive else " Turn on 'Include subfolders' to look deeper."))
            return 0
        first = None
        for p in new:
            entry = self.entries[p] = Entry(p, self._new_edit())
            rec = self.edit_store.find(p)
            if rec is not None:                      # edited, rated or flagged in an earlier session
                edit, off, entry.rating, entry.flag = EditStore.unpack(rec)
                if edit is not None:
                    entry.edit, entry.off = edit, off
                    entry.edited = True
                entry.marked = bool(entry.rating or entry.flag)
            try:
                entry.mtime = os.path.getmtime(p)
            except OSError:
                pass
            item = LibraryItem(os.path.basename(p))
            item.setData(Qt.ItemDataRole.UserRole, p)
            item.setToolTip(p)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.items[p] = item
            self.list.addItem(item)
            if first is None:
                first = item
        for p in new:
            self._queue_thumb(p)
        self._apply_sort()
        self._apply_filter()
        self._update_counts()
        if select and first is not None and self.current is None:
            self.list.setCurrentItem(first)
        self._layout()
        return len(new)

    # ----- the library is remembered between launches
    def _load_library(self):
        try:
            data = json.loads(self.settings.value("library_v21", "") or "{}")
        except Exception:
            data = {}
        sources = {}
        for item in data.get("sources", []) if isinstance(data, dict) else []:
            if isinstance(item, (list, tuple)) and len(item) == 2 and isinstance(item[0], str):
                sources[item[0]] = bool(item[1])
        excluded = {str(x) for x in data.get("excluded", [])} if isinstance(data, dict) else set()
        last = data.get("current") if isinstance(data, dict) else None
        return sources, excluded, last if isinstance(last, str) else None

    def _save_library(self):
        data = {"sources": [[p, r] for p, r in self._sources.items()],
                "excluded": sorted(self._excluded), "current": self.current}
        self.settings.setValue("library_v21", json.dumps(data))

    def restore_library(self):
        """Bring back the folders and files of the last session. Folders are read again,
        so raws added to them since show up; images removed by hand stay out."""
        sources, _excluded, last = self._load_library()
        for rec in (False, True):
            group = [p for p, r in sources.items() if r == rec and os.path.exists(p)]
            if group:
                self.add_paths(group, remember=False, quiet=True, recursive=rec, select=False)
        if not self.entries or self.current is not None:
            return
        target = None
        if last:
            target = self.items.get(self._norm(last))
        if target is None and self.list.count():
            target = self.list.item(0)
        if target is not None:
            self.list.setCurrentItem(target)

    def _prune_sources(self):
        """Forget remembered folders and files that no longer hold any image in the library."""
        def covers(src_key, key):
            return key == src_key or key.startswith(src_key.rstrip(os.sep) + os.sep)
        keys = [os.path.normcase(p) for p in self.entries]
        for src in list(self._sources):
            if not any(covers(os.path.normcase(src), k) for k in keys):
                del self._sources[src]
        left = [os.path.normcase(src) for src in self._sources]       # exclusions only matter under these
        self._excluded = {x for x in self._excluded if any(covers(sk, x) for sk in left)}

    def _apply_filter(self, *_):
        needle = self.edit_filter.text().strip().lower()
        test = {k: t for k, _l, t in LIBRARY_SHOW}[self.lib_show]
        for path, item in self.items.items():
            e = self.entries[path]
            hide = (bool(needle) and needle not in os.path.basename(path).lower()) or \
                not test(e.rating, e.flag, e.edited)
            if item.isHidden() != hide:
                item.setHidden(hide)
        self._update_counts()                # also flips Tick all / Untick all for what is shown

    def _library_view_changed(self, *_):
        """The Show / Sort choices under the name filter: apply and remember them."""
        self.lib_show = self.cmb_show.currentData() or "all"
        self.lib_sort = self.cmb_sort.currentData() or "name"
        self.lib_reverse = self.btn_sort_dir.isChecked()
        self.settings.setValue("library_view_v21", json.dumps(
            {"show": self.lib_show, "sort": self.lib_sort, "reverse": self.lib_reverse}))
        self._apply_sort()
        self._apply_filter()

    def _sort_key(self, path):
        """The library order: the chosen key, then the file name (then the folder)."""
        e = self.entries[path]
        name = (os.path.basename(path).lower(), os.path.dirname(path).lower())
        if self.lib_sort == "date":
            when = e.taken.timestamp() if e.taken is not None else e.mtime
            return (when,) + name
        if self.lib_sort == "rating":
            return (-e.rating,) + name                 # the best first
        if self.lib_sort == "flag":
            return (-e.flag,) + name                   # picks, then unflagged, then rejects
        if self.lib_sort == "edited":
            return (not e.edited,) + name
        return name

    def _apply_sort(self, *_):
        """Put the library (and so the filmstrip) in the chosen order. The current row and
        the selection stay as they are."""
        self._sort_timer.stop()
        paths = sorted(self.items, key=self._sort_key, reverse=self.lib_reverse)
        for i, path in enumerate(paths):
            self.items[path].setData(ROLE_ORDER, i)
        self.list.blockSignals(True)
        self.list.sortItems(Qt.SortOrder.AscendingOrder)
        self.list.blockSignals(False)
        cur = self.list.currentItem()
        if cur is not None:
            self.list.scrollToItem(cur)
        if self.strip.isVisible():
            self._update_strip()

    def _update_empty_lib(self):
        """The library's empty states: nothing added yet, or nothing matches the filters."""
        n = len(self.entries)
        shown = sum(1 for item in self.items.values() if not item.isHidden())
        needle = self.edit_filter.text().strip()
        if n == 0:
            text = "No images yet."
        elif shown:
            text = ""
        elif self.lib_show == "all":
            text = f"No file names contain \u201c{needle}\u201d."
        else:
            label = {k: l for k, l, _t in LIBRARY_SHOW}[self.lib_show]
            text = f"Nothing to show for \u201c{label}\u201d" + (f" and \u201c{needle}\u201d." if needle else ".")
        self.lbl_empty_lib.setText(text)
        self.lbl_empty_lib.setVisible(bool(text))
        self.list.setVisible(bool(n and shown))

    # ----- ratings and flags (v21.0.10)
    def _marks(self, path):
        e = self.entries.get(path)
        if e is None:
            return 0, 0, False
        return (e.rating, e.flag, e.edited) if ratings_on() else (0, 0, e.edited)

    def _mark_targets(self):
        """What a rating, flag, paste or preset applies to: every highlighted image while
        the library is open and more than one is highlighted, otherwise the open image."""
        if self.lib_open:
            chosen = [item.data(Qt.ItemDataRole.UserRole) for item in self.list.selectedItems()
                      if not item.isHidden()]
            if len(chosen) > 1:
                return chosen
        return [self.current] if self.current in self.entries else []

    def _set_rating(self, stars, paths=None):
        self._set_marks(paths, rating=int(min(max(stars, 0), 5)))

    def _set_flag(self, flag, paths=None):
        self._set_marks(paths, flag=int(flag))

    def _set_marks(self, paths, rating=None, flag=None):
        if not ratings_on():                     # switched off in Appearance: the keys do nothing
            return
        paths = self._mark_targets() if paths is None else [p for p in paths if p in self.entries]
        if not paths:
            return
        for p in paths:
            e = self.entries[p]
            if rating is not None:
                e.rating = rating
            if flag is not None:
                e.flag = flag
            e.marked = True
        self._edits_timer.start()
        self._marks_changed()

    def _marks_changed(self):
        """A rating, flag or edited mark changed: redraw it, and follow it in the
        Show filter and the sort order."""
        if self.lib_sort in ("rating", "flag", "edited"):
            self._apply_sort()
        if self.lib_show != "all":
            self._apply_filter()
        self.list.viewport().update()
        if self.strip.isVisible():
            self._update_strip()
        self._update_marks_view()

    def _set_edited(self, entry):
        if not entry.edited:
            entry.edited = True
            self._marks_changed()
        self._edits_timer.start()

    def _update_marks_view(self):
        e = self.entries.get(self.current) if ratings_on() else None
        self.mark_view.set_marks(e.rating if e else 0, e.flag if e else 0)
        self._fit_topbar()

    _RATING_SHOWS = {"picks", "unrejected", "unflagged", "rejected", "r1", "r2", "r3", "r4", "r5", "unrated"}

    def _fill_library_choices(self):
        """The Show and Sort lists, without the rating and flag entries while ratings are off.
        The remembered choice comes back when they are turned on again."""
        try:
            saved = json.loads(self.settings.value("library_view_v21", "") or "{}")
        except Exception:
            saved = {}
        on = ratings_on()
        shows = [(k, label) for k, label, _t in LIBRARY_SHOW if on or k not in self._RATING_SHOWS]
        sorts = [(k, label) for k, label in LIBRARY_SORT if on or k not in ("rating", "flag")]
        want_show = saved.get("show", self.lib_show) if isinstance(saved, dict) else self.lib_show
        want_sort = saved.get("sort", self.lib_sort) if isinstance(saved, dict) else self.lib_sort
        for cmb, items, want, fallback in ((self.cmb_show, shows, want_show, "all"),
                                           (self.cmb_sort, sorts, want_sort, "name")):
            cmb.blockSignals(True)
            cmb.clear()
            for k, label in items:
                cmb.addItem(label, k)
            i = cmb.findData(want)
            cmb.setCurrentIndex(i if i >= 0 else cmb.findData(fallback))
            cmb.blockSignals(False)
        self.lib_show = self.cmb_show.currentData() or "all"
        self.lib_sort = self.cmb_sort.currentData() or "name"
        self._apply_sort()
        self._apply_filter()

    def _ratings_switched(self):
        self.app_switches["rate_clicks"].setEnabled(ratings_on())
        self._fill_library_choices()
        self._marks_changed()

    def _checked_paths(self):
        out = []
        for i in range(self.list.count()):
            item = self.list.item(i)
            if item.checkState() == Qt.CheckState.Checked:
                out.append(item.data(Qt.ItemDataRole.UserRole))
        return out

    def _tick_all(self, on):
        self.list.blockSignals(True)
        for item in self.items.values():
            if not item.isHidden():
                item.setCheckState(Qt.CheckState.Checked if on else Qt.CheckState.Unchecked)
        self.list.blockSignals(False)
        self.list.viewport().update()
        self._update_counts()

    def _remove_selected(self, *_):
        paths = [item.data(Qt.ItemDataRole.UserRole) for item in self.list.selectedItems()]
        if not paths and self.current:
            paths = [self.current]
        if not paths:
            return
        closing_current = self.current in paths
        if closing_current:
            self._close_current()
        self.list.blockSignals(True)
        for p in paths:
            item = self.items.pop(p, None)
            self.entries.pop(p, None)
            self._excluded.add(os.path.normcase(p))
            if item is not None:
                self.list.takeItem(self.list.row(item))
        self.list.blockSignals(False)
        self._prune_sources()
        self._save_library()
        self._update_counts()
        if closing_current and self.list.count():
            row = max(0, self.list.currentRow())
            self.list.setCurrentRow(-1)
            self.list.setCurrentRow(min(row, self.list.count() - 1))
        self._layout()

    def _all_shown_ticked(self):
        shown = [item for item in self.items.values() if not item.isHidden()]
        return bool(shown) and all(item.checkState() == Qt.CheckState.Checked for item in shown)

    def _update_counts(self, *_):
        n, k = len(self.entries), len(self._checked_paths())
        shown = sum(1 for item in self.items.values() if not item.isHidden())
        self.lbl_count.setText("" if not n else f"{n} image{'s' if n != 1 else ''}" if shown == n else
                               f"{shown} of {n} shown")
        self.lbl_ticked.setText(f"{k} ticked")
        all_on = self._all_shown_ticked()
        self.btn_check_all.setText("Untick all" if all_on else "Tick all")
        self.btn_check_all.setToolTip("Untick every image shown" if all_on else
                                      "Tick every image in the list (or every image the filter shows)")
        self.btn_check_all.setEnabled(any(not item.isHidden() for item in self.items.values()))
        self.btn_remove.setEnabled(n > 0)
        self.batch_row.setVisible(k > 0)
        self._update_empty_lib()
        self.btn_export_checked.setEnabled(k > 0 and self._export_thread is None)
        self.btn_strip_export.setEnabled(k > 0 and self._export_thread is None)
        self.btn_sync.setEnabled(self.sensor is not None and k > 0)
        self.btn_strip_sync.setEnabled(self.sensor is not None and k > 0)
        if self._strip_on():
            self._layout()

    def _queue_thumb(self, path):
        """Ask the thumbnail thread for this image's thumbnail (camera preview
        for untouched images, a real develop once it has edits)."""
        entry = self.entries.get(path)
        if entry is not None:
            self.thumb_worker.submit(make_thumbnail, path, self._effective(entry, resolve=False, before=False),
                                     not entry.edited, 160, entry.taken is None)

    def _thumb_done(self, result):
        entry = self.entries.get(result["path"])
        if entry is not None and result.get("taken") is not None and entry.taken is None:
            entry.taken = result["taken"]
            if self.lib_sort == "date":
                self._sort_timer.start()
        item = self.items.get(result["path"])
        # the open image normally takes its thumbnail from what is on screen, but that is not used while
        # Before, the export preview or the crop tool is showing, so a new image would stay blank
        if item is not None and result["thumb"] is not None and (result["path"] != self.current
                                                                 or item.icon().isNull()):
            item.setIcon(QIcon(array_to_pixmap(result["thumb"])))
            if self.strip.isVisible():
                self._update_strip()

    def _update_current_thumb(self):
        if (self._shown is None or self.current not in self.items or self.canvas.tool == "crop" or self.before_on
                or self._shown_proof is not None):
            return
        step = max(1, max(self._shown.shape[:2]) // 160)
        self.items[self.current].setIcon(QIcon(array_to_pixmap(self._shown[::step, ::step])))
        if self.strip.isVisible():
            self._update_strip()

    def _open_from_strip(self, path):
        item = self.items.get(path)
        if item is not None:
            self.list.setCurrentItem(item)

    # ------------------------------------------------------------ opening an image
    def _current_item_changed(self, item, _previous=None):
        if item is None:
            return
        path = item.data(Qt.ItemDataRole.UserRole)
        if path and path != self.current:
            self._open(path)

    def _close_current(self):
        self._flush_history()
        self._refine.stop()
        self._token += 1
        self._gen += 1
        self._waiting = False
        self.current, self.sensor, self.meta = None, None, None
        self._quarter, self._shown, self._shown_level, self._shown_proof = None, None, None, None
        self.preview_worker.submit(self.renderer.forget)        # let go of the old image's memory
        self.edit = self._eff = self._new_edit()
        self.canvas.clear()
        self.hud.set_image(None)
        self.hud.hide()
        self._load_controls()
        for lbl in (self.lbl_black_info, self.lbl_asshot, self.lbl_render, self.lbl_crop, self.lbl_hot, self.lbl_ca):
            lbl.setText("")
        self.lbl_info.setText("No image loaded")
        self._update_enabled()
        self.mark_view.set_marks(0, 0)
        self._update_status()
        gc.collect()

    def _open(self, path):
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        try:
            sensor = read_sensor(path)
            meta = read_metadata(path)
        except Exception as exc:
            QApplication.restoreOverrideCursor()
            show_message(self, "Could not open the file", f"{os.path.basename(path)}\n\n{open_error_text(path, exc)}")
            previous = self.items.get(self.current)
            self.list.blockSignals(True)
            if previous is None:
                self.list.setCurrentRow(-1)
            else:
                self.list.setCurrentItem(previous)
            self.list.blockSignals(False)
            return
        try:
            self._flush_history()
            self._refine.stop()
            self._token += 1
            self.current, self.sensor, self.meta = path, sensor, meta
            self._quarter, self._shown, self._shown_level, self._shown_proof = None, None, None, None
            entry = self.entries[path]
            self.edit = entry.edit
            resolve_edit(self.edit, sensor, self._quarter_dn())
            if not entry.history:
                entry.history = [(self.edit.copy(), frozenset(entry.off))]
                entry.hpos = 0
            if self.canvas.tool == "crop":
                self._set_tool("pan", refresh=False)
            self._load_controls()
            self._update_info()
            self._update_enabled()
            self.canvas.request_fit()
            self._request()
            self._update_current_thumb()
            self._update_marks_view()
            if self.strip.isVisible():
                self._update_strip()
            self._save_library()
        finally:
            QApplication.restoreOverrideCursor()
            gc.collect()

    def _update_enabled(self):
        on = self.sensor is not None
        for wdg in (self.btn_reset, self.cmb_wb, self.btn_auto_wb, self.btn_pick_wb, self.sl_temp, self.sl_tint,
                    self.sl_exp, self.sl_black, self.sw_rolloff, self.sw_highlights, self.sw_ir, self.cmb_black,
                    *self._basic_sliders().values(), self.seg_curve, self.curve_editor, self.btn_curve_reset,
                    self.seg_colour, self.cmb_demosaic, self.sw_hot, self.cmb_aspect,
                    self.btn_auto_ca, self.sl_ca_red, self.sl_ca_blue, self.sl_defringe, self.sl_chroma_nr,
                    self.sl_straighten, self.btn_crop_tool, self.btn_reset_crop, self.btn_export,
                    self.btn_pan, self.btn_crop, self.btn_pick, self.btn_mask, self.btn_mask_brush,
                    self.btn_mask_linear, self.btn_mask_radial, self.btn_cw, self.btn_ccw, self.btn_fliph,
                    self.btn_flipv, self.btn_zoom_in, self.btn_zoom_out, self.btn_fit, self.btn_100, self.btn_clip,
                    self.btn_before, self.sl_zoom):
            wdg.setEnabled(on)
        for card in self.cards.values():
            card.switch.setEnabled(on)
            card.btn_reset.setEnabled(on)
        self.btn_export.setEnabled(on and self._export_thread is None)
        self.btn_sync.setEnabled(on and bool(self._checked_paths()))
        self._update_render_controls()
        self._update_history_buttons()
        self._update_curve_label()

    def _update_render_controls(self):
        """Controls that only mean something for one of the two renderings."""
        on = self.sensor is not None
        sony = on and self.edit.render == "sony"
        self.sw_rolloff.setEnabled(on and not sony)       # Sony's curve has its own highlight shoulder
        self.sw_rolloff.show_off_note(sony)
        if not on:
            self.lbl_render.setText("")
        elif self.edit.ir and sony:
            self.lbl_render.setText("IR false colour is on, so it is used instead of Sony colour.")
        elif sony and self.sensor.get("camera") is None:
            self.lbl_render.setText("This file has no readable camera registers, so the approximate Sony "
                                    "rendering (matrix + tone curve) is used.")
        elif sony:
            mode = "Real" if self.edit.sony_curve == "real" else "Standard"
            self.lbl_render.setText(f"The camera's {mode} mode: Sony colour and tone curve, matching Image "
                                    "Data Converter.")
        else:
            self.lbl_render.setText("Adobe-style colour matrix, sRGB curve and the highlight roll-off "
                                    "(the default rendering of earlier versions).")

    def _load_controls(self):
        """Push the current image's edits into the controls without triggering re-renders."""
        e = self.edit
        entry = self.entries.get(self.current)
        self._loading = True
        try:
            self.seg_colour.set_key("adobe" if e.render != "sony" else e.sony_curve)
            self.cmb_wb.setCurrentIndex(max(0, self.cmb_wb.findData(e.wb_preset)))
            self.sl_temp.set_value(e.temp)
            self.sl_tint.set_value(e.tint)
            self.sl_exp.set_value(e.exposure)
            self.sl_black.set_value(e.black_point)
            for f, sl in self._basic_sliders().items():
                sl.set_value(getattr(e, f))
            self.curve_editor.set_curves(e.tone_curve)
            self.sw_rolloff.setChecked(e.rolloff)
            self.sw_highlights.setChecked(e.highlights)
            self.sw_ir.setChecked(e.ir)
            self.cmb_demosaic.setCurrentIndex(max(0, self.cmb_demosaic.findData(e.demosaic)))
            self._update_demosaic_note()
            self.sw_hot.setChecked(e.hot_pixels)
            self.sl_ca_red.set_value(e.ca_red)
            self.sl_ca_blue.set_value(e.ca_blue)
            self.sl_defringe.set_value(e.defringe)
            self.sl_chroma_nr.set_value(e.chroma_nr)
            self.lbl_ca.setText("")
            self.sl_straighten.set_value(e.straighten)
            self.cmb_black.setCurrentIndex(max(0, self.cmb_black.findData(e.black_mode)))
            self.cmb_aspect.setCurrentIndex(0)
            self.canvas.set_aspect(None)
            for key, card in self.cards.items():
                card.set_on(entry is None or key not in entry.off)
        finally:
            self._loading = False
        self._update_render_controls()
        self._update_hot_info()
        self._update_black_info()
        self._load_mask_controls()
        self._update_curve_label()
        self._update_cards()

    def _update_info(self):
        s = self.sensor
        if s is None:
            return
        h, w = s["cfa"].shape
        rows = [("File", os.path.basename(self.current)), ("Sensor", f"{w} × {h}  RGBE")]
        rows += describe_metadata(self.meta or {})
        if not (self.meta or {}).get("exif"):
            rows.append(("EXIF", "none found in this file"))
        self.lbl_info.setText("\n".join(f"{k}:  {v}" for k, v in rows))
        tt = sensor_asshot(s)
        if tt and s.get("asshot_source") == "camera":
            self.lbl_asshot.setText(f"Camera as-shot: {tt[0]:.0f} K, tint {tt[1]:+.0f}")
        elif tt and s.get("asshot_source") == "preview":
            self.lbl_asshot.setText(f"Camera as-shot (from its preview): {tt[0]:.0f} K, tint {tt[1]:+.0f}")
        elif tt:
            self.lbl_asshot.setText(f"Stored WB tags: {tt[0]:.0f} K, tint {tt[1]:+.0f}. The preview could "
                                    "not be measured; these tags are the same in every F828 file, so "
                                    "check the colour.")
        else:
            self.lbl_asshot.setText("No as-shot white balance could be found; 'As shot' uses the "
                                    f"matrix-neutral {D65_TEMP_TINT[0]:.0f} K.")
        self._update_black_info()

    def _update_black_info(self):
        if self.sensor is None:
            self.lbl_black_info.setText("")
            return
        active = self.edit.black_mode
        lines = [" " * 8 + " ".join(f"{n:>6}" for n in "RGBE")]
        for key in ("camera", "border", "fixed", "libraw"):
            val = self.sensor["black"].get(key)
            vals = "   n/a" if val is None else " ".join(f"{x:6.1f}" for x in val)
            lines.append(f"{'>' if key == active else ' '}{key:<6} {vals}")
        lines.append(f" white  {self.sensor['white']:6.0f}")
        self.lbl_black_info.setText("\n".join(lines))

    # ------------------------------------------------------------ sections, defaults, history
    def _effective(self, entry=None, resolve=True, before=True):
        """The edit as it is rendered and exported: sections that are switched
        off act as neutral, and Before shows the defaults (with this crop)."""
        entry = entry or self.entries.get(self.current)
        if entry is None:
            return self.edit
        e = entry.edit.copy()
        off = entry.off
        if before and self.before_on and entry.path == self.current:
            d = self._new_edit()
            for f in DEFAULT_FIELDS:
                setattr(e, f, getattr(d, f))
            e.masks = ()
        if "masks" in off:
            e.masks = ()
        if "colour" in off:
            e.render = "default"
            e.contrast = e.saturation = 0
        if "curve" in off:
            e.tone_curve = ()
        if "wb" in off:
            e.wb_preset, e.temp, e.tint = "asshot", None, None
        if "light" in off:
            e.exposure, e.black_point, e.rolloff, e.highlights, e.ir = 0.0, 0, False, False, False
            e.tone_highlights = e.tone_shadows = e.whites = e.blacks = 0
        if "presence" in off:
            e.texture = e.clarity = e.dehaze = 0
        if "crop" in off:
            e.rot_k, e.flip, e.straighten, e.crop = None, False, 0.0, (0.0, 0.0, 1.0, 1.0)
        if "lens" in off:
            e.ca_red, e.ca_blue, e.defringe = 0.0, 0.0, 0
        if "noise" in off:
            e.chroma_nr = 0
        if "sensor" in off:
            e.hot_pixels, e.black_mode = False, "camera"
        if resolve and self.sensor is not None and entry.path == self.current:
            resolve_edit(e, self.sensor, self._quarter_dn())
        return e

    def _section_dirty(self, key):
        """Does this section differ from the defaults for new images?"""
        if self.sensor is None:
            return False
        e, d = self.edit, self._new_edit()
        if key == "crop":
            return (e.rot_k != int(self.sensor.get("quarter_turns", 0)) or e.flip or abs(e.straighten) > 1e-6
                    or tuple(e.crop) != (0.0, 0.0, 1.0, 1.0))
        if key == "wb":
            if e.wb_preset != d.wb_preset:
                return True
            return d.wb_preset == "custom" and (e.temp, e.tint) != (d.temp, d.tint)
        if key == "colour" and e.render != "sony" and d.render != "sony":
            return (e.contrast, e.saturation) != (d.contrast, d.saturation)
        return any(getattr(e, f) != getattr(d, f) for f in SECTION_FIELDS.get(key, ()))

    def _update_cards(self):
        on = self.sensor is not None
        e = self.edit
        for key, card in self.cards.items():
            card.set_dirty(self._section_dirty(key) if on else False)
        if not on:
            for card in self.cards.values():
                card.set_summary("")
            return
        cw, ch = self._crop_size
        ca = abs(e.ca_red) >= 0.05 or abs(e.ca_blue) >= 0.05
        lens = ", ".join(x for x in ("CA" if ca else "", f"defringe {e.defringe}" if e.defringe else "") if x)
        black = {"border": "border black", "fixed": "fixed black", "libraw": "LibRaw black"}.get(e.black_mode)
        straighten = f", {e.straighten:+.1f}°" if abs(e.straighten) >= 0.05 else ""
        summaries = {                            # short enough to fit beside the title, joined with commas
            "colour": self._colour_summary(e),
            "curve": self._curve_summary(e),
            "wb": f"{self.cmb_wb.currentText()}, {e.temp:.0f} K" if e.temp else self.cmb_wb.currentText(),
            "light": f"{e.exposure:+.1f} EV" + (", tone" if any(getattr(e, f) for f in
                                                                 ("tone_highlights", "tone_shadows", "whites",
                                                                  "blacks")) else "")
                     + (", IR" if e.ir else ""),
            "presence": self._presence_summary(e),
            "crop": f"{cw} × {ch}{straighten}",
            "lens": (lens[:1].upper() + lens[1:]) if lens else "None",
            "noise": f"Colour {e.chroma_nr}" if e.chroma_nr else "None",
            "masks": (f"{len(e.masks)} mask" + ("s" if len(e.masks) != 1 else "")) if e.masks else "None",
            "sensor": self.cmb_demosaic.currentText().split(" (")[0].strip() + (f", {black}" if black else ""),
            "info": os.path.basename(self.current or ""),
        }
        entry = self.entries.get(self.current)
        for key, card in self.cards.items():
            text = summaries.get(key, "")
            if entry is not None and key in entry.off:
                text = "Off"                     # 'Off' only ever means the section's switch is off
            card.set_summary(text)

    def _card_folded(self, key, on):
        self.cards_open[key] = bool(on)
        self.settings.setValue("cards_open_v21", json.dumps(self.cards_open))
        if key == "curve" and on and self._shown_scope is None and self.sensor is not None:
            self._request()                      # the curve's histogram

    def _section_switched(self, key, on):
        entry = self.entries.get(self.current)
        if entry is None:
            return
        if on:
            entry.off.discard(key)
        else:
            entry.off.add(key)
        self._changed()

    def _reset_section(self, key):
        if self.sensor is None:
            return
        e, d = self.edit, self._new_edit()
        if key == "crop":
            e.rot_k, e.flip, e.straighten, e.crop = None, False, 0.0, (0.0, 0.0, 1.0, 1.0)
            if self.canvas.tool == "crop":
                self._set_tool("pan", refresh=False)
            self.canvas.request_fit()
        elif key == "wb":
            e.wb_preset, e.temp, e.tint = d.wb_preset, d.temp, d.tint
        else:
            for f in SECTION_FIELDS.get(key, ()):
                setattr(e, f, getattr(d, f))
        resolve_edit(e, self.sensor, self._quarter_dn())
        entry = self.entries.get(self.current)
        if entry is not None:
            entry.off.discard(key)
        self._load_controls()
        self._changed()

    def _defaults_summary(self):
        d = self._defaults()
        colour = "Adobe-style colour" if d["render"] != "sony" else (
            "Sony Real" if d["sony_curve"] == "real" else "Sony Standard")
        wb = dict((key, label) for label, key, _ in WB_PRESETS).get(d["wb_preset"], d["wb_preset"])
        wb = wb.lower()                                   # the names sit inside a sentence
        dem = dict((key, text.split("(")[0].strip()) for text, key in DEMOSAIC_MODES).get(d["demosaic"], d["demosaic"])
        dem = dem if dem.isupper() else dem.lower()
        black = {"camera": "camera", "border": "measured border", "fixed": "fixed",
                 "libraw": "LibRaw"}.get(d["black_mode"], d["black_mode"])
        base = Edit()
        core = {"render", "sony_curve", "wb_preset", "demosaic", "black_mode", "rolloff", "temp", "tint"}
        more = [k for k, v in self.user_defaults.items() if k not in core and v != getattr(base, k)]
        if self.user_defaults.get("rolloff", False):
            more.append("rolloff")
        tail = (f", plus {len(more)} more setting{'s' if len(more) != 1 else ''} of your own." if more else
                ". Everything else is off or neutral.")
        return f"Now: {colour}, {wb} white balance, {dem} demosaic and {black} black level{tail}"

    def _save_defaults(self, *_):
        if self.sensor is None:
            self._message("Open an image first: its settings become the defaults.")
            return
        e = self.edit
        d = {f: getattr(e, f) for f in DEFAULT_FIELDS}
        if e.wb_preset != "custom":
            d["temp"] = d["tint"] = None
        self.user_defaults = clean_defaults(d)
        self.settings.setValue("develop_defaults_v21", json.dumps(self.user_defaults))
        self.lbl_def_summary.setText(self._defaults_summary())
        self._update_cards()
        self._message("Saved: new images start with these settings.")

    def _restore_builtin_defaults(self, *_):
        self.user_defaults = {}
        self.settings.remove("develop_defaults_v21")
        self.lbl_def_summary.setText(self._defaults_summary())
        self._update_cards()
        self._message("New images start with the built-in defaults again.")

    def _changed(self, rerender=True):
        """Any edit of the open image: mark it, schedule an undo step, refresh."""
        if self.sensor is None:
            return
        entry = self.entries.get(self.current)
        if entry is not None:
            self._set_edited(entry)
        if self.before_on:
            self.btn_before.blockSignals(True)
            self.btn_before.setChecked(False)
            self.btn_before.blockSignals(False)
            self.before_on = False
        self._history_timer.start()
        self._update_cards()
        if rerender:
            self._request()

    def _flush_history(self):
        if self._history_timer.isActive():
            self._history_timer.stop()
            self._commit_history()

    def _commit_history(self):
        entry = self.entries.get(self.current)
        if entry is None:
            return
        snap = (entry.edit.copy(), frozenset(entry.off))
        if 0 <= entry.hpos < len(entry.history) and entry.history[entry.hpos][0] == snap[0] \
                and entry.history[entry.hpos][1] == snap[1]:
            return
        del entry.history[entry.hpos + 1:]
        entry.history.append(snap)
        if len(entry.history) > 200:
            del entry.history[0]
        entry.hpos = len(entry.history) - 1
        self._update_history_buttons()

    def _update_history_buttons(self):
        entry = self.entries.get(self.current)
        pending = self._history_timer.isActive()
        self.btn_undo.setEnabled(entry is not None and (entry.hpos > 0 or pending))
        self.btn_redo.setEnabled(entry is not None and entry.hpos < len(entry.history) - 1 and not pending)

    def _undo(self, *_):
        entry = self.entries.get(self.current)
        if entry is None:
            return
        self._flush_history()
        if entry.hpos > 0:
            entry.hpos -= 1
            self._apply_snapshot(entry, entry.history[entry.hpos])

    def _redo(self, *_):
        entry = self.entries.get(self.current)
        if entry is None:
            return
        self._flush_history()
        if entry.hpos < len(entry.history) - 1:
            entry.hpos += 1
            self._apply_snapshot(entry, entry.history[entry.hpos])

    def _apply_snapshot(self, entry, snap):
        geometry = (self.edit.rot_k, self.edit.flip, self.edit.straighten, tuple(self.edit.crop))
        entry.edit = self.edit = snap[0].copy()
        entry.off = set(snap[1])
        self._set_edited(entry)
        if self.canvas.tool == "crop":
            self._set_tool("pan", refresh=False)
        self._load_controls()
        if geometry != (self.edit.rot_k, self.edit.flip, self.edit.straighten, tuple(self.edit.crop)):
            self.canvas.request_fit()
        self._update_history_buttons()
        self._request()

    # ------------------------------------------------------------ rendering
    def _quarter_dn(self):
        """The 25% frame. Cheap, so it stays on this thread: drafts, auto white
        balance and the white picker all use it."""
        if self._quarter is None:
            self._quarter = sensor_rgbe_dn(self.sensor, "quarter")
        return self._quarter

    def _frame_size(self, e=None):
        e = e or self._eff
        h, w = self.sensor["cfa"].shape
        rot = e.rot_k if e.rot_k is not None else int(self.sensor.get("quarter_turns", 0))
        return oriented_size(w, h, rot)

    def _view_options(self):
        return {"cropping": self.canvas.tool == "crop", "clip": self.btn_clip.isChecked(),
                "mask": self._overlay_mask()}

    def _proof_options(self):
        """The export settings when the picture should be shown as the export file, else None."""
        if not self.btn_proof.isChecked() or self.export_opts.fmt == "dng" or self.canvas.tool in ("crop", "mask") \
                or self.before_on:
            return None
        return self.export_opts.copy()

    def _needs_full_frame(self, e=None):
        """Edits that the quick 25% superpixel frame cannot show."""
        e = e or self._eff
        return e.hot_pixels or abs(e.ca_red) >= 1e-3 or abs(e.ca_blue) >= 1e-3

    def _request(self, *_):
        """Something that changes the picture happened. Ask the draft thread for a 25%
        draft (a few hundredths of a second) and, a moment after the last change, the
        preview thread for the real thing. The window never waits for either, so a
        slider keeps up with the mouse however long a picture takes."""
        if self.sensor is None:
            return
        self._eff = self._effective()
        self._sync_canvas_masks()
        self._sync_compare()
        proof = self._proof_options()
        final = self.preview_level == "quarter" and proof is None and not self._needs_full_frame()
        self._request_proof(final)
        if final or self.draft_on or self._shown is None:
            frame = self._frame_size()
            proof_frame = proof_level(self._eff, frame, proof)[1:] if proof is not None else None
            job = {"gen": self._gen, "token": self._token, "sensor": self.sensor, "dn": self._quarter,
                   "edit": self._eff.copy(), "frame": frame, "options": self._view_options(),
                   "proof_frame": proof_frame, "final": final, "scope": self._scope_kind()}
            if self._shown is not None and self._shown_cropping != job["options"]["cropping"]:
                self._show_draft(render_draft(job))    # the crop tool came or went: change in step with it
            elif self._draft_busy:
                self._draft_next = job
            else:
                self._draft_busy = True
                self.draft_worker.submit(render_draft, job)

    def _draft_done(self, r):
        self._show_draft(r)
        QTimer.singleShot(0, self._draft_free)   # the next draft starts once this one is drawn, so the
                                                 # two never share the processor (or Python's lock)

    def _draft_failed(self, text):
        self._draft_free()
        self._preview_failed(text)

    def _draft_free(self):
        self._draft_busy = False
        job, self._draft_next = self._draft_next, None
        if job is not None and job["token"] == self._token and self.sensor is not None:
            self._draft_busy = True
            self.draft_worker.submit(render_draft, job)

    def _show_draft(self, r):
        if r["token"] != self._token or self.sensor is None:
            return                           # another image is open now
        if self._quarter is None:
            self._quarter = r["quarter"]
        if r["gen"] <= self._shown_gen or r["cropping"] != (self.canvas.tool == "crop"):
            return                           # the picture already shows this change or a newer one
        self._shown_gen = r["gen"]
        self._display(r, "quarter")
        if r["final"] and r["gen"] == self._gen and not self._refine.isActive():
            self._update_current_thumb()     # the draft is the finished picture at 25%

    def _request_proof(self, final=False):
        """Ask for a new render without a draft: for changes to the export settings
        only, where the picture on screen is still right until the new one arrives."""
        if self.sensor is None:
            return
        self._gen += 1                       # whatever is still being rendered is now out of date
        self._waiting = not final
        self._refine.start()
        self._update_status()

    def _refine_now(self):
        """A moment after the last change: hand the job to the preview thread."""
        if self.sensor is None:
            return
        proof = self._proof_options()
        if self.preview_level == "quarter" and proof is None and not self._needs_full_frame():
            self._waiting = False
            self._update_status()
            if self._shown_gen == self._gen:     # else the draft does it when it arrives
                self._update_current_thumb()
            return
        job = {"gen": self._gen, "token": self._token, "sensor": self.sensor, "edit": self._eff.copy(),
               "level": self.preview_level, "frame": self._frame_size(), "options": self._view_options(),
               "proof": proof, "proof_view": self.cmb_proof_view.currentData(),
               "compare": proof is not None and self.proof_compare, "scope": self._scope_kind()}
        self.preview_worker.submit(render_preview, self.renderer, job)

    def _preview_done(self, result):
        if result.get("gen") != self._gen or result.get("token") != self._token or self.sensor is None:
            return                           # superseded by a newer change, or another image is open now
        self._waiting = False
        self._shown_gen = result["gen"]
        self._display(result, result["level"])
        self._update_current_thumb()
        self._update_hot_info()

    def _preview_failed(self, text):
        sys.stderr.write(text)
        self._waiting = False
        self._update_status()
        self._message("The preview could not be rendered: " + text.strip().splitlines()[-1], timeout=8000)

    def _display(self, r, level):
        if r["cropping"] and not self.canvas.dragging_crop():
            self.canvas.set_crop(r["crop"])
        img, frame = r["img"], r["frame"]
        self._shown_proof = r.get("proof")
        if self._shown_proof is not None:
            self._show_proof_result(self._shown_proof)
        self._shown, self._shown_level, self._crop_size = img, level, r["crop_size"]
        self._shown_scope, self._shown_cropping = r.get("scope"), r["cropping"]
        self.curve_editor.set_histogram(self._shown_scope["hist"] if self._shown_scope else None)
        if self.hud.isVisible():
            self.hud.set_image(img, self._shown_scope)
        elif self.hud.opts.get("visible", True):
            self._set_scope_visible(True)
        self._sync_compare()
        self.canvas.set_image(r["view"], frame[0], frame[1], r.get("compare"))
        cw, ch = r["crop_size"]
        self.lbl_crop.setText(f"Output: {cw} × {ch} px" + ("   Double-click inside the frame, or "
                              "press 'Done cropping', to apply." if r["cropping"] else ""))
        self._update_status()
        self._update_cards()

    def _update_status(self):
        """The file name, size and state in the top bar."""
        if self.sensor is None:
            self.lbl_file.setText("No image")
            self.lbl_dims.setText("")
            self.lbl_flag.setText("")
            self.lbl_dims.hide()
            self._fit_topbar()
            return
        name = os.path.basename(self.current)
        self.lbl_file.setText(name)
        self.lbl_file.setMinimumWidth(min(200, int(QFontMetricsF(self.lbl_file.font()).horizontalAdvance(name)) + 2))
        if self._shown_level is None:
            return
        fw, fh = self._frame_size()
        cw, ch = self._crop_size
        dims = f"{fw} × {fh}" if (cw, ch) == (fw, fh) else f"{fw} × {fh}  →  {cw} × {ch}"
        proof = self._shown_proof
        if proof is None and self._shown_level != "full" and not self._waiting:
            dims += f", preview {int(RESOLUTION_SCALE[self._shown_level] * 100)}%"
        self.lbl_dims.setText(dims)
        flags = []
        if self.before_on:
            flags.append("Before")
        if proof is not None:                    # the full details are in the export preview menu
            text = "As exported: " + EXPORT_FORMATS[proof['fmt']][0].split('  (')[0]
            if proof["bytes"] is not None:
                text += f", {human_size(proof['bytes'])}"
            flags.append(text)
        if self._waiting:
            flags.append("Rendering…")
        self.lbl_flag.setText("      ".join(flags))          # a gap, not a separator glyph
        self._fit_topbar()

    def _message(self, text, timeout=4000):
        self.toast.show_message(text, timeout=timeout)

    def _zoom_changed(self, z):
        self.lbl_zoom.setText(f"{z:.0f}%")
        fit = self.canvas.fit_percent()
        self.btn_fit.setChecked(self.canvas.is_fit())
        self.btn_100.setChecked(abs(z - 100.0) < 0.5)
        if not self.sl_zoom.isSliderDown():
            top = 1600.0
            f = 0.0 if fit >= top else math.log(max(z, fit) / fit) / math.log(top / fit)
            self.sl_zoom.blockSignals(True)
            self.sl_zoom.setValue(int(round(min(max(f, 0.0), 1.0) * self.sl_zoom.maximum())), animate=True)
            self.sl_zoom.blockSignals(False)

    def _zoom_slider_moved(self, pos):
        fit = self.canvas.fit_percent()
        top = 1600.0
        if fit >= top:
            return
        f = pos / float(self.sl_zoom.maximum())
        z = fit * (top / fit) ** f
        self.canvas.set_zoom(z / 100.0, animate=False)

    # ------------------------------------------------------------ develop controls
    def _busy(self):
        return self._loading or self.sensor is None

    def _wb_preset_changed(self, *_):
        if not self._busy():
            self._apply_wb_preset(self.cmb_wb.currentData())

    def _apply_wb_preset(self, key):
        if self.sensor is None:
            return
        e = self.edit
        e.wb_preset = key
        if key != "custom":
            e.temp = e.tint = None
            resolve_edit(e, self.sensor, self._quarter_dn())
        self._loading = True
        try:
            self.cmb_wb.setCurrentIndex(max(0, self.cmb_wb.findData(key)))
            self.sl_temp.set_value(e.temp)
            self.sl_tint.set_value(e.tint)
        finally:
            self._loading = False
        self._changed()

    def _temp_tint_changed(self, *_):
        if self._busy():
            return
        e = self.edit
        e.temp, e.tint, e.wb_preset = self.sl_temp.value(), self.sl_tint.value(), "custom"
        self._loading = True
        try:
            self.cmb_wb.setCurrentIndex(max(0, self.cmb_wb.findData("custom")))
        finally:
            self._loading = False
        self._changed()

    def _basic_sliders(self):
        """The Lightroom-style basic sliders by Edit field."""
        return {"contrast": self.sl_contrast, "tone_highlights": self.sl_tone_hi, "tone_shadows": self.sl_tone_sh,
                "whites": self.sl_whites, "blacks": self.sl_blacks, "texture": self.sl_texture,
                "clarity": self.sl_clarity, "dehaze": self.sl_dehaze, "saturation": self.sl_saturation}

    @staticmethod
    def _presence_summary(e):
        names = {"texture": "Texture", "clarity": "Clarity", "dehaze": "Dehaze"}
        moved = [(names[f], getattr(e, f)) for f in names if getattr(e, f)]
        if not moved:
            return "None"
        if len(moved) == 1:
            return f"{moved[0][0]} {moved[0][1]:+d}"
        return f"{len(moved)} changes"

    @staticmethod
    def _colour_summary(e):
        mode = dict((k, l) for l, k in COLOUR_MODES).get("adobe" if e.render != "sony" else e.sony_curve, "")
        moved = [(n, v) for n, v in (("contrast", e.contrast), ("saturation", e.saturation)) if v]
        if len(moved) == 1:
            return f"{mode}, {moved[0][0]} {moved[0][1]:+d}"
        return f"{mode}, contrast and saturation" if moved else mode

    @staticmethod
    def _curve_summary(e):
        bent = [label for i, (_k, label) in enumerate(TONE_CURVE_CHANNELS)
                if tone_curve_points(e.tone_curve, i) != TONE_CURVE_LINE]
        if not bent:
            return "None"
        return bent[0] if len(bent) == 1 else f"{len(bent)} curves"

    def _scope_kind(self):
        """What the render threads work out for the scope, and for the tone curve's histogram
        while its card is open."""
        kind = self.hud.data_kind()
        if kind is None and "curve" in self.cards and self.cards["curve"].is_open():
            kind = ("Histogram", 100)
        return kind

    def _curve_channel_changed(self, key):
        i = [k for k, _l in TONE_CURVE_CHANNELS].index(key)
        self.curve_editor.set_channel(i)
        self._update_curve_label()

    def _curve_changed(self):
        if self._busy():
            return
        self.edit.tone_curve = self.curve_editor.curves()
        self._update_curve_label()
        self._changed()

    def _update_curve_label(self):
        sel = self.curve_editor.selected()
        if sel is None:
            n = len(tone_curve_points(self.edit.tone_curve, self.curve_editor.channel()))
            self.lbl_curve.setText("Click the line to add a point." if n < TONE_CURVE_POINTS else
                                   "7 points, the most a curve takes.")
        else:                                    # on the 0..255 scale people know, from IDC's 0..511
            self.lbl_curve.setText(f"Input {sel[0] * 255 / TONE_CURVE_MAX:.0f}, "
                                   f"output {sel[1] * 255 / TONE_CURVE_MAX:.0f}")
        self.btn_curve_reset.setEnabled(self.sensor is not None and tone_curve_points(
            self.edit.tone_curve, self.curve_editor.channel()) != TONE_CURVE_LINE)

    def _tone_changed(self, *_):
        if self._busy():
            return
        e = self.edit
        e.exposure = round(self.sl_exp.value(), 2)
        e.black_point = int(round(self.sl_black.value()))
        for f, sl in self._basic_sliders().items():
            setattr(e, f, int(round(sl.value())))
        e.rolloff = self.sw_rolloff.isChecked()
        e.highlights = self.sw_highlights.isChecked()
        e.ir = self.sw_ir.isChecked()
        self._update_render_controls()
        self._changed()

    def _render_changed(self, *_):
        if self._busy():
            return
        e = self.edit
        key = self.seg_colour.key()
        if key == "adobe":
            e.render = "default"
        else:
            e.render, e.sony_curve = "sony", key
        self._update_render_controls()
        if e.wb_preset in IDC_WB_PRESETS:                   # Sony colour uses IDC's own preset gains
            self._apply_wb_preset(e.wb_preset)
            return
        self._changed()

    def _update_demosaic_note(self):
        key = self.cmb_demosaic.currentData() or "guided"
        self.lbl_demosaic.setText(DEMOSAIC_NOTES.get(key, "") + " Used by every preview size and by "
                                  "full-size exports; half-size exports bin 2x2 pixels instead.")

    def _demosaic_changed(self, *_):
        self._update_demosaic_note()
        if self._busy():
            return
        self.edit.demosaic = self.cmb_demosaic.currentData() or "guided"
        self._changed()

    def _hot_changed(self, *_):
        if self._busy():
            return
        self.edit.hot_pixels = self.sw_hot.isChecked()
        self._update_hot_info()
        self._changed()

    def _update_hot_info(self):
        if self.sensor is None or not self.edit.hot_pixels:
            self.lbl_hot.setText("")
            self.lbl_hot.setVisible(False)
            return
        self.lbl_hot.setVisible(True)
        n = self.sensor.get("hot_pixels_found")
        if n is None:
            self.lbl_hot.setText("Looking for hot pixels…")
        elif n == 0:
            self.lbl_hot.setText("No hot or dead pixels found in this picture.")
        else:
            self.lbl_hot.setText(f"{n} hot or dead pixel{'s' if n != 1 else ''} replaced.")

    def _lens_changed(self, *_):
        if self._busy():
            return
        self.edit.ca_red = round(self.sl_ca_red.value(), 2)
        self.edit.ca_blue = round(self.sl_ca_blue.value(), 2)
        self.lbl_ca.setText("")
        self._changed()

    def _auto_ca(self, *_):
        if self.sensor is None:
            return
        QApplication.setOverrideCursor(QCursor(Qt.CursorShape.WaitCursor))
        try:
            found = estimate_lateral_ca(self.sensor)
        finally:
            QApplication.restoreOverrideCursor()
        if found is None:
            self.lbl_ca.setText("This picture has too little fine detail to measure the fringing. Set it "
                                "by eye at 1:1, on edges near a corner.")
            return
        e = self.edit
        e.ca_red, e.ca_blue = round(found[0], 1), round(found[1], 1)
        self._loading = True
        try:
            self.sl_ca_red.set_value(e.ca_red)
            self.sl_ca_blue.set_value(e.ca_blue)
        finally:
            self._loading = False
        self.lbl_ca.setText(f"Measured in this picture: red {e.ca_red:+.1f}, blue {e.ca_blue:+.1f}. It "
                            "changes with the zoom, so measure each focal length.")
        self._changed()

    def _detail_changed(self, *_):
        if self._busy():
            return
        self.edit.defringe = int(round(self.sl_defringe.value()))
        self.edit.chroma_nr = int(round(self.sl_chroma_nr.value()))
        self._changed()

    def _black_mode_changed(self, *_):
        if self._busy():
            return
        self.edit.black_mode = self.cmb_black.currentData()
        self._update_black_info()
        self._changed()

    def _picked(self, u, v):
        """White-balance picker: (u, v) are fractions of the picture as displayed."""
        if self.sensor is None:
            return
        e = self._eff
        dn = self._quarter_dn()
        rgbe = apply_orientation(
            normalise_rgbe(dn, black_for(self.sensor, e.black_mode), self.sensor["white"]), e.rot_k, e.flip)
        h, w = rgbe.shape[:2]
        fw, fh = self._frame_size()
        x0, y0, x1, y1 = effective_crop(e.crop, e.straighten, fw, fh)
        col, row = frame_point_to_source(x0 + u * (x1 - x0), y0 + v * (y1 - y0), e.straighten, w, h)
        c, r = int(round(col)), int(round(row))
        patch = rgbe[max(0, r - 3):r + 4, max(0, c - 3):c + 4]
        tt = picked_white_balance(patch) if patch.size else None
        if tt is None:
            self._message("That spot is clipped or too dark to measure. Try a mid-grey area.")
            return
        e = self.edit
        e.temp, e.tint, e.wb_preset = tt[0], tt[1], "custom"
        entry = self.entries.get(self.current)
        if entry is not None:
            entry.off.discard("wb")
        self._loading = True
        try:
            self.cmb_wb.setCurrentIndex(max(0, self.cmb_wb.findData("custom")))
            self.sl_temp.set_value(e.temp)
            self.sl_tint.set_value(e.tint)
            self.cards["wb"].set_on(True)
        finally:
            self._loading = False
        self._changed()

    def _reset_edits(self, *_):
        if self.sensor is None:
            return
        entry = self.entries[self.current]
        entry.edit = self.edit = resolve_edit(self._new_edit(), self.sensor, self._quarter_dn())
        entry.off = set()
        if self.canvas.tool == "crop":
            self._set_tool("pan", refresh=False)
        self._load_controls()
        self.canvas.request_fit()
        self._changed()

    def _before_toggled(self, on):
        self.before_on = bool(on)
        self._request()

    # ------------------------------------------------------------ geometry
    def _set_tool(self, tool, refresh=True):
        if self.sensor is None:
            tool = "pan"
        was = self.canvas.tool
        entry = self.entries.get(self.current)
        if tool == "crop" and entry is not None and "crop" in entry.off:
            entry.off.discard("crop")
            self.cards["crop"].set_on(True)
        if tool == "mask" and entry is not None and "masks" in entry.off:
            entry.off.discard("masks")
            self.cards["masks"].set_on(True)
            self._changed(rerender=False)
        if tool != "mask":
            self.canvas.mask_mode = "edit"
        self.canvas.set_tool(tool)
        for name, b in (("pan", self.btn_pan), ("crop", self.btn_crop), ("pick", self.btn_pick),
                        ("mask", self.btn_mask)):
            b.setChecked(name == tool)
        self.btn_pick_wb.setChecked(tool == "pick")
        self.btn_crop_tool.setChecked(tool == "crop")
        self.btn_crop_tool.setText("Done cropping" if tool == "crop" else "Edit crop")
        if tool == "crop" and not self.cards["crop"].is_open():
            self.cards["crop"].set_open(True)
        if tool == "mask" and not self.cards["masks"].is_open():
            self.cards["masks"].set_open(True)
        self._load_mask_controls()
        if self.sensor is None or not refresh:
            return
        if (was == "mask") != (tool == "mask") and (was == "crop") == (tool == "crop"):
            self._sync_proof_controls()
            self._request()                  # the overlay and the export preview come or go
        if (was == "crop") != (tool == "crop"):
            if was == "crop":
                self._crop_finished()
                self._changed(rerender=False)
            self._sync_proof_controls()
            self.canvas.request_fit()
            self._request()

    # ------------------------------------------------------------ masks (v21.0.11)
    def _selected_mask(self):
        masks = self.edit.masks if self.sensor is not None else ()
        i = self.mask_sel
        return (i, masks[i]) if i is not None and 0 <= i < len(masks) else (None, None)

    def _mask_name(self, kind):
        base = {"brush": "Brush", "linear": "Linear", "radial": "Radial"}[kind]
        used = set()
        for m in self.edit.masks:
            head, _sp, tail = m["name"].rpartition(" ")
            if head == base and tail.isdigit():
                used.add(int(tail))
        n = 1
        while n in used:
            n += 1
        return f"{base} {n}"

    def _brush_radius(self):
        """The brush's radius as a fraction of the sensor's long edge: size 1 is a few
        pixels across, 50 about a thirtieth of the frame, 100 about half of it."""
        return 0.004 * 60.0 ** ((self.brush["size"] - 1) / 99.0)

    def _mask_section_on(self):
        entry = self.entries.get(self.current)
        if entry is not None and "masks" in entry.off:
            entry.off.discard("masks")
            self.cards["masks"].set_on(True)

    def _overlay_mask(self):
        """The mask the picture shows tinted red: the selected one, with the mask tool."""
        if self.canvas.tool != "mask" or not self.mask_overlay or self.before_on:
            return None
        entry = self.entries.get(self.current)
        if entry is not None and "masks" in entry.off:
            return None
        return self._selected_mask()[1]

    def _sync_canvas_masks(self):
        if self.sensor is None:
            self.canvas.set_masks((), None, None, "edit", {"size": 0.03, "feather": 50, "erase": False})
            return
        h, w = self.sensor["cfa"].shape
        i, _m = self._selected_mask()
        self.canvas.set_masks(self.edit.masks, i, ViewMap(self._eff, (w, h)), self.canvas.mask_mode,
                              {"size": self._brush_radius(), "feather": self.brush["feather"],
                               "erase": self.brush["erase"]})

    def _sync_masks(self):
        self._load_mask_controls()
        if self.sensor is not None:
            self._sync_canvas_masks()

    def _mask_hint(self, m, mode):
        if self.sensor is None:
            return ""
        if mode == "new_brush":
            return "Paint on the picture to make a new brush mask. Hold Alt to erase; [ and ] change the size."
        if mode == "new_linear":
            return "Drag on the picture from where the change is full to where it fades out."
        if mode == "new_radial":
            return "Drag on the picture outwards from the middle of the oval."
        if not self.edit.masks:
            return ("Masks change part of the picture. Paint one with the brush, or draw a linear or radial "
                    "gradient.")
        if m is None:
            return "Click a mask to change it."
        if self.canvas.tool != "mask":
            text = "Click the mask again to see it on the picture."
        elif m["kind"] == "brush":
            text = "Paint to add to this mask. Hold Alt to erase; [ and ] change the size."
        elif m["kind"] == "linear":
            text = "Drag the pin to move it, an outer line to change how far it fades, or the middle line to turn it."
        else:
            text = "Drag the pin to move it, a handle to change its size, or its edge to turn it."
        if not mask_active(m) and m.get("on", True):
            text += " Then move a slider below."
        return text

    def _load_mask_controls(self):
        """The mask list, the selected mask's settings and the hint, from the open image."""
        on = self.sensor is not None
        masks = self.edit.masks if on else ()
        if self._mask_path != self.current:
            self._mask_path = self.current
            self.mask_sel = None
            self.canvas.mask_mode = "edit"
        if self.mask_sel is not None and not 0 <= self.mask_sel < len(masks):
            self.mask_sel = None
        sel = self.mask_sel
        sig = (tuple((m["name"], m["kind"], m["on"]) for m in masks), sel, on)
        if sig != self._mask_rows_sig:
            self._mask_rows_sig = sig
            lay = self.mask_rows_lay
            while lay.count():
                w = lay.takeAt(0).widget()
                if w is not None:
                    w.setParent(None)
                    w.deleteLater()
            for i, m in enumerate(masks):
                row = QWidget()
                name = GlassButton(m["name"], m["kind"], "pre", "Select this mask", True)
                name.setChecked(i == sel)
                name.clicked.connect(lambda _c=False, i=i: self._select_mask(i))
                sw = Switch(m["on"], small=True)
                sw.setToolTip("Turn this mask off without losing it")
                sw.toggled.connect(lambda v, i=i: self._mask_switched(i, v))
                delete = GlassButton("", "close", "ib", f"Delete “{m['name']}”  (Delete)")
                delete.clicked.connect(lambda _c=False, i=i: self._delete_mask(i))
                row.setLayout(hrow(name, sw, delete, spacing=6, stretch={0: 1}))
                lay.addWidget(row)
            self.mask_rows.setVisible(bool(masks))
        m = masks[sel] if sel is not None else None
        self._loading = True
        try:
            self.mask_detail.setVisible(m is not None)
            if m is not None:
                self.sw_mask_invert.setChecked(m["invert"])
                self.mask_brush_box.setVisible(m["kind"] == "brush")
                self.sl_mask_feather.setVisible(m["kind"] == "radial")
                if m["kind"] == "radial":
                    self.sl_mask_feather.set_value(m["feather"])
                for k, sl in self.mask_sliders.items():
                    if sl.value() != m["adj"][k]:
                        sl.set_value(m["adj"][k])
            self.sw_mask_overlay.setChecked(self.mask_overlay)
            self.seg_brush.set_key("erase" if self.brush["erase"] else "paint")
            self.sl_brush_size.set_value(self.brush["size"])
            self.sl_brush_feather.set_value(self.brush["feather"])
        finally:
            self._loading = False
        mode = self.canvas.mask_mode if self.canvas.tool == "mask" else "edit"
        for b, k in ((self.btn_mask_brush, "new_brush"), (self.btn_mask_linear, "new_linear"),
                     (self.btn_mask_radial, "new_radial")):
            b.setChecked(mode == k)
        self.lbl_mask_hint.setText(self._mask_hint(m, mode))
        self.lbl_mask_hint.setVisible(bool(self.lbl_mask_hint.text()))

    def _mask_start(self, kind):
        """K, M, Shift+M and the Brush, Linear and Radial buttons: the next brush stroke, or
        the next gradient drawn on the picture, makes a new mask. Again: back to the selected one."""
        if self.sensor is None:
            self._load_mask_controls()
            return
        mode = "new_" + kind
        again = self.canvas.tool == "mask" and self.canvas.mask_mode == mode
        if self.canvas.tool != "mask":
            self._set_tool("mask")
        self.canvas.mask_mode = "edit" if again else mode
        self._sync_masks()

    def _apply_requested(self):
        """Enter, Esc or a double-click in the crop frame: leave the tool (with the mask tool,
        Esc first gives up drawing a new mask)."""
        if self.canvas.tool == "mask" and self.canvas.mask_mode != "edit":
            self.canvas.mask_mode = "edit"
            self._sync_masks()
            return
        self._set_tool("pan")

    def _select_mask(self, i):
        if self.sensor is None or not 0 <= i < len(self.edit.masks):
            return
        self.mask_sel = i
        self.canvas.mask_mode = "edit"
        if self.canvas.tool != "mask":
            self._set_tool("mask")           # (asks for the picture with the overlay)
            return
        self._sync_masks()
        self._request()                      # the overlay follows the selection

    def _set_masks(self, masks):
        self.edit.masks = tuple(masks)
        self._changed()
        self._load_mask_controls()

    def _replace_mask(self, i, m):
        masks = list(self.edit.masks)
        if 0 <= i < len(masks) and masks[i] != m:
            masks[i] = m
            self._set_masks(masks)

    def _mask_changed(self, i, m):
        self._replace_mask(i, m)

    def _mask_adjusted(self, key, value):
        if self._loading:
            return
        i, m = self._selected_mask()
        if m is None:
            return
        adj = dict(m["adj"])
        adj[key] = round(float(value), 2) if key == "exposure" else int(round(value))
        self._replace_mask(i, dict(m, adj=adj))

    def _mask_invert(self, on):
        if self._loading:
            return
        i, m = self._selected_mask()
        if m is not None:
            self._replace_mask(i, dict(m, invert=bool(on)))

    def _mask_feather(self, value):
        if self._loading:
            return
        i, m = self._selected_mask()
        if m is not None and m["kind"] == "radial":
            self._replace_mask(i, dict(m, feather=int(round(value))))

    def _mask_switched(self, i, on):
        if 0 <= i < len(self.edit.masks):
            self._replace_mask(i, dict(self.edit.masks[i], on=bool(on)))

    def _mask_created(self, m):
        """A gradient was drawn on the picture."""
        if self.sensor is None:
            return
        self._mask_section_on()
        m = dict(m, name=self._mask_name(m["kind"]))
        self.mask_sel = len(self.edit.masks)
        self.canvas.mask_mode = "edit"
        self._set_masks(self.edit.masks + (m,))

    def _stroke_painted(self, stroke):
        """A brush stroke: it goes into the selected brush mask, or starts a new one."""
        if self.sensor is None:
            return
        self._mask_section_on()
        stroke = dict(stroke, pts=[[round(q[0], 5), round(q[1], 5)] for q in stroke["pts"]],
                      size=round(stroke["size"], 6))          # (a hundredth of a pixel: keeps the edits file small)
        masks = list(self.edit.masks)
        i, m = self._selected_mask()
        if self.canvas.mask_mode == "new_brush" or m is None or m["kind"] != "brush":
            if stroke["erase"]:
                return                       # nothing to take paint away from
            m = new_mask("brush", self._mask_name("brush"))
            i = len(masks)
            masks.append(m)
            self.mask_sel = i
            self.canvas.mask_mode = "edit"
        masks[i] = dict(m, strokes=list(m["strokes"]) + [stroke])
        self._set_masks(masks)

    def _delete_mask(self, i=None):
        i = self.mask_sel if i is None else i
        masks = list(self.edit.masks) if self.sensor is not None else []
        if i is None or not 0 <= i < len(masks):
            return
        gone = masks.pop(i)
        if self.mask_sel == i:
            self.mask_sel = None
        elif self.mask_sel is not None and self.mask_sel > i:
            self.mask_sel -= 1
        self._set_masks(masks)
        self._note(f"Deleted “{gone['name']}”. Undo (Ctrl+Z) brings it back.")

    def _save_masking(self):
        self.settings.setValue("masking_v21", json.dumps({"overlay": bool(self.mask_overlay),
                                                          "size": self.brush["size"],
                                                          "feather": self.brush["feather"]}))

    def _overlay_toggled(self, on=None):
        if self._loading:
            return
        self.mask_overlay = (not self.mask_overlay) if on is None else bool(on)
        self._save_masking()
        self._load_mask_controls()
        if self.canvas.tool == "mask" and self.sensor is not None:
            self._request()

    def _brush_changed(self, *_):
        if self._loading:
            return
        self.brush["size"] = int(round(self.sl_brush_size.value()))
        self.brush["feather"] = int(round(self.sl_brush_feather.value()))
        self.brush["erase"] = self.seg_brush.key() == "erase"
        self._save_masking()
        if self.sensor is not None:
            self._sync_canvas_masks()

    def _brush_step(self, direction):
        """[ and ]: the brush a step smaller or larger."""
        self.brush["size"] = min(100, max(1, self.brush["size"] + 5 * direction))
        self._loading = True
        try:
            self.sl_brush_size.set_value(self.brush["size"])
        finally:
            self._loading = False
        self._save_masking()
        if self.sensor is not None:
            self._sync_canvas_masks()


    def _orient(self, what):
        if self.sensor is None:
            return
        e = self.edit
        if what in ("cw", "ccw"):
            op_rotate(e, what == "cw")
        else:
            op_flip(e, what == "fliph")
        self._loading = True
        try:
            self.sl_straighten.set_value(e.straighten)
            self.cmb_aspect.setCurrentIndex(0)
            self.canvas.set_aspect(None)
        finally:
            self._loading = False
        self.canvas.request_fit()
        self._changed()

    def _straighten_changed(self, *_):
        if self._busy():
            return
        self.edit.straighten = round(self.sl_straighten.value(), 2)
        self._changed()

    def _aspect_changed(self, *_):
        if self._busy():
            return
        value = self.cmb_aspect.currentData()
        fw, fh = self._frame_size(self.edit)
        if value is None:
            self.canvas.set_aspect(None)
            return
        ratio = fw / float(fh) if value == "original" else float(value)
        self.canvas.set_aspect(fw / (ratio * fh))
        self.edit.crop = fit_aspect(effective_crop(self.edit.crop, self.edit.straighten, fw, fh), ratio, fw, fh)
        if self.canvas.tool != "crop":
            self._set_tool("crop")
            self._changed(rerender=False)
        else:
            self._changed()

    def _crop_dragged(self, rect):
        if self.sensor is None:
            return
        self.edit.crop = tuple(rect)
        fw, fh = self._frame_size()
        cw, ch = round((rect[2] - rect[0]) * fw), round((rect[3] - rect[1]) * fh)
        self.lbl_crop.setText(f"Output: {cw} × {ch} px")

    def _crop_finished(self):
        if self.sensor is None:
            return
        fw, fh = self._frame_size(self.edit)
        self.edit.crop = effective_crop(self.edit.crop, self.edit.straighten, fw, fh)
        self.canvas.set_crop(self.edit.crop)
        self._changed(rerender=False)

    def _reset_crop(self, *_):
        if self.sensor is None:
            return
        self.edit.crop = (0.0, 0.0, 1.0, 1.0)
        self.edit.straighten = 0.0
        self._loading = True
        try:
            self.sl_straighten.set_value(0.0)
            self.cmb_aspect.setCurrentIndex(0)
            self.canvas.set_aspect(None)
        finally:
            self._loading = False
        self.canvas.request_fit()
        self._changed()

    # ------------------------------------------------------------ preview quality
    def _update_res_note(self):
        self.lbl_res.setText(dict((k, label) for k, label, _s in RESOLUTIONS)[self.preview_level])

    def _preview_level_changed(self, key):
        if key and key != self.preview_level:
            self.preview_level = key
            self.settings.setValue("preview_level_v21", key)
            self._update_res_note()
            self._request()

    def _draft_toggled(self, on):
        self.draft_on = bool(on)
        self.settings.setValue("draft_v21", "true" if on else "false")

    def _full_quality(self, *_):
        self.sw_draft.setChecked(False)
        self.btn_proof.setChecked(False)
        self.seg_res.set_key("full", emit=True)
        self.pop_quality.close_menu()

    def _sync_proof_controls(self):
        """Show the current export settings in the export preview menu."""
        o = self.export_opts
        self._loading_proof = True
        try:
            self.cmb_proof_fmt.clear()
            for key in available_formats():
                self.cmb_proof_fmt.addItem(EXPORT_FORMATS[key][0].split("  (")[0], key)
            self.cmb_proof_fmt.setCurrentIndex(max(0, self.cmb_proof_fmt.findData(o.fmt)))
            field = QUALITY_FIELD.get(o.fmt)
            if field:
                lo, hi = QUALITY_RANGE.get(o.fmt, (1, 100))
                self.sl_proof_q.set_range(lo, hi, " dB" if o.fmt == "jp2" else "")
                self.sl_proof_q.set_value(getattr(o, field))
            self.sl_proof_q.setVisible(bool(field) and format_lossy(o))
            self.lbl_proof_opts.setText(export_summary(o))
        finally:
            self._loading_proof = False
        on = self.btn_proof.isChecked()
        self.cmb_proof_view.setEnabled(on and format_lossy(o) and o.fmt != "dng")
        self.sw_proof_compare.setEnabled(on and o.fmt != "dng")
        if not on:
            self.lbl_proof.setText("Turn on Export preview to see the picture as this file will hold it.")
        elif o.fmt == "dng":
            self.lbl_proof.setText("A DNG stays raw: Lightroom or another raw converter develops it, so the "
                                   "picture shown is this app's own rendering.")
        elif self.canvas.tool == "crop":
            self.lbl_proof.setText("The export preview comes back when you finish cropping.")
        elif self.canvas.tool == "mask":
            self.lbl_proof.setText("The export preview comes back when you leave the mask tool.")
        elif self._shown_proof is not None:
            self._show_proof_result(self._shown_proof)

    def _show_proof_result(self, p):
        """What the export preview found: the file's size, and anything to know about it."""
        w, h = p["size"]
        lines = [f"{w} × {h} px"]
        if p["bytes"] is not None:
            lines[0] += f", about {human_size(p['bytes'])}"
            if p["quality"] is not None:
                lines.append(f"Quality {p['quality']}{' dB' if p['fmt'] == 'jp2' else ''} is the highest "
                             f"that fits {p['target_kb']} KB.")
        else:
            lines.append("Lossless: the file holds exactly these pixels.")
        if p["out_of_gamut"] >= 0.001:
            lines.append(f"{p['out_of_gamut'] * 100:.1f}% of the picture has colours outside "
                         f"{COLOR_SPACES[p['space']]['label']} (magenta with Clipping on).")
        self.lbl_proof.setText("\n".join(lines))

    def _proof_toggled(self, *_):
        self._sync_proof_controls()
        if not self.btn_proof.isChecked():
            self._shown_proof = None
        self._request()                          # (the view stays where it is: Canvas.set_image keeps it)

    def _proof_compare_toggled(self, on):
        self.proof_compare = bool(on)
        self.settings.setValue("proof_compare_v21", "true" if on else "false")
        self._sync_compare()
        if self._proof_options() is not None:
            self._request_proof()                # the export preview brings the preview's side too

    def _sync_compare(self):
        """The compare slider shows while the export preview does and it is switched on."""
        right = "Difference" if self.cmb_proof_view.currentData() == "difference" else "Export"
        self.canvas.set_compare(self.proof_compare and self._proof_options() is not None, ("Preview", right))

    def _export_options_changed(self):
        self._save_export_options()
        self._sync_proof_controls()
        self._sync_compare()
        if self._proof_options() is not None:
            self._request_proof()
        elif self._shown_proof is not None:      # a DNG has no export preview: back to the plain preview
            self._shown_proof = None
            self._request()

    def _proof_format_changed(self, *_):
        if self._loading_proof:
            return
        fmt = self.cmb_proof_fmt.currentData()
        if fmt and fmt != self.export_opts.fmt:
            self.export_opts.fmt = fmt
            self._export_options_changed()

    def _proof_quality_changed(self, *_):
        if self._loading_proof:
            return
        field = QUALITY_FIELD.get(self.export_opts.fmt)
        if field:
            setattr(self.export_opts, field, int(round(self.sl_proof_q.value())))
            self._export_options_changed()

    def _export_settings(self, *_):
        """The full export settings, without exporting (the export preview follows them)."""
        self.pop_proof.close_menu()
        estimate = None
        if self.sensor is not None:
            eff = self._effective(before=False)
            estimate = lambda o: estimate_export_size(self.sensor, eff, o, self.meta)  # noqa: E731
        sample = (self.current, self.entries[self.current].taken) if self.current in self.entries else None
        dlg = ExportDialog(self, self.export_opts, "Export settings", estimate, settings_only=True, sample=sample)
        if dlg.exec():
            self.export_opts = dlg.options()
            self._export_options_changed()

    # ------------------------------------------------------------ batch: sync + export
    def _sync(self, *_):
        if self.sensor is None:
            return
        targets = [p for p in self._checked_paths() if p != self.current]
        if not targets:
            self._message("Tick the other images you want to copy these edits to.")
            return
        dlg = SyncDialog(self, len(targets), self._copy_groups)
        if not dlg.exec():
            return
        groups = dlg.groups()
        if not groups:
            return
        self._remember_groups(groups)
        self._apply_settings(self._effective(resolve=False, before=False), groups, targets)
        self._message(f"Edits copied to {len(targets)} image{'s' if len(targets) != 1 else ''}.")

    # ----- copy, paste and presets (v21.0.10)
    def _remember_groups(self, groups):
        self._copy_groups = set(groups)
        self.settings.setValue("copy_groups_v21", json.dumps(sorted(groups)))

    def _note(self, text):
        """A short confirmation; left out while an export shows its progress in the same place."""
        if self._export_thread is None:
            self._message(text, 3000)

    def _apply_settings(self, source, groups, paths, only=None):
        """Copy these groups of `source` (an Edit) onto each image (with `only`, just those
        fields). The open image changes at once (one undo step); the others get new
        thumbnails. Sections the copy touches are switched on, so what was copied shows."""
        sections = {section_of_field(f) for label, fields in SYNC_GROUPS if label in groups for f in fields
                    if only is None or f in only}
        for p in paths:
            entry = self.entries.get(p)
            if entry is None:
                continue
            new = sync_edit(source, entry.edit, groups, only)
            entry.off -= sections
            if p == self.current and self.sensor is not None:
                self._flush_history()
                geometry = (self.edit.rot_k, self.edit.flip, self.edit.straighten, tuple(self.edit.crop))
                resolve_edit(new, self.sensor, self._quarter_dn())
                entry.edit = self.edit = new
                if self.canvas.tool == "crop":
                    self._set_tool("pan", refresh=False)
                self._load_controls()
                if geometry != (new.rot_k, new.flip, new.straighten, tuple(new.crop)):
                    self.canvas.request_fit()
                self._changed()
            else:
                entry.edit = new
                self._set_edited(entry)
                self._queue_thumb(p)
        self._save_edits()

    def _copy_settings(self, *_):
        """Ctrl+Shift+C: choose what to copy from the open image."""
        if self.sensor is None:
            self._message("Open an image first.")
            return
        self.pop_presets.close_menu()
        name = os.path.basename(self.current)
        dlg = GroupsDialog(self, f"Copy the settings of {name}", "Copy", self._copy_groups)
        if not dlg.exec() or not dlg.groups():
            return
        self._remember_groups(dlg.groups())
        self._copied = (self._effective(resolve=False, before=False), dlg.groups(), name)
        self._note("Settings copied. Ctrl+Shift+V pastes them.")

    def _paste_settings(self, *_):
        """Ctrl+Shift+V: the copied settings onto the open image, or every highlighted one."""
        self.pop_presets.close_menu()
        if self._copied is None:
            self._message("Copy an image's settings first  (Ctrl+Shift+C).")
            return
        paths = self._mark_targets()
        if not paths:
            self._message("Open an image first.")
            return
        source, groups, name = self._copied
        self._apply_settings(source, groups, paths)
        self._note(f"Pasted the settings of {name} onto " +
                   (os.path.basename(paths[0]) if len(paths) == 1 else f"{len(paths)} images") + ".")

    def _store_presets(self):
        self.settings.setValue("develop_presets_v21", json.dumps(self.presets))

    def _open_presets_menu(self, *_):
        if self.pop_presets.is_open():
            self.pop_presets.close_menu()
            return
        self._fill_presets_menu()
        self.btn_presets.setChecked(True)
        g = self.btn_defaults.mapTo(self, QPoint(self.btn_defaults.width() + 6, self.btn_defaults.height() + 13))
        self.pop_presets.open_at(g, "tr")

    def _fill_presets_menu(self):
        lay = self.preset_rows_lay
        while lay.count():
            w = lay.takeAt(0).widget()
            if w is not None:
                w.setParent(None)
                w.deleteLater()
        on = self.sensor is not None
        if not self.presets:
            lay.addWidget(muted_label("No presets yet. Set an image up the way you like, then save its "
                                      "settings here to use them again in one click."))
        for i, preset in sorted(enumerate(self.presets), key=lambda t: t[1]["name"].casefold()):
            row = QWidget()
            groups = [label for label, _f in SYNC_GROUPS if label in preset["groups"]]
            apply = GlassButton(preset["name"], None, "pre", "Holds: " + "; ".join(groups))
            apply.setEnabled(on)
            apply.clicked.connect(lambda _c=False, i=i: self._apply_preset(i))
            delete = GlassButton("", "close", "ib", f"Delete the preset \u201c{preset['name']}\u201d")
            delete.clicked.connect(lambda _c=False, i=i: self._delete_preset(i))
            h = hrow(apply, delete, spacing=2, stretch={0: 1})
            row.setLayout(h)
            lay.addWidget(row)
        self.btn_save_preset.setEnabled(on)
        self.btn_copy_settings.setEnabled(on)
        self.btn_paste_settings.setEnabled(on and self._copied is not None)

    def _apply_preset(self, index):
        if not 0 <= index < len(self.presets):
            return
        paths = self._mark_targets()
        if not paths:
            self._message("Open an image first.")
            return
        preset = self.presets[index]
        self.pop_presets.close_menu()
        # only what the preset holds: one saved before v21.0.13 has no contrast in its colour group
        self._apply_settings(clean_edit(preset["edit"]), set(preset["groups"]), paths, only=set(preset["edit"]))
        self._note(f"Applied \u201c{preset['name']}\u201d to " +
                   (os.path.basename(paths[0]) if len(paths) == 1 else f"{len(paths)} images") + ".")

    def _save_preset(self, *_):
        if self.sensor is None:
            self._message("Open an image first.")
            return
        self.pop_presets.close_menu()
        dlg = GroupsDialog(self, "Save the settings as a preset", "Save", None, name="",
                           names=[p["name"] for p in self.presets], heading="What the preset holds")
        if not dlg.exec() or not dlg.name() or not dlg.groups():
            return
        name, groups = dlg.name(), dlg.groups()
        rec = {"name": name, "groups": [label for label, _f in SYNC_GROUPS if label in groups],
               "edit": edit_groups_values(self._effective(resolve=False, before=False), groups)}
        for i, p in enumerate(self.presets):
            if p["name"].casefold() == name.casefold():
                self.presets[i] = rec
                break
        else:
            self.presets.append(rec)
        self._store_presets()
        self._note(f"Saved the preset \u201c{name}\u201d.")

    def _delete_preset(self, index):
        if not 0 <= index < len(self.presets):
            return
        gone = self.presets.pop(index)
        self._store_presets()
        self._fill_presets_menu()

        def undo():
            self.presets.insert(min(index, len(self.presets)), gone)
            self._store_presets()
            if self.pop_presets.is_open():
                self._fill_presets_menu()
            self.toast.dismiss()
        if self._export_thread is None:
            self.toast.show_message(f"Deleted the preset \u201c{gone['name']}\u201d.", [("Undo", undo)], 6000)

    def _export(self, ticked):
        paths = self._checked_paths() if ticked else ([self.current] if self.current else [])
        if not paths:
            self._message("Tick some images in the library first." if ticked else "Open an image first.")
            return
        heading = (f"Export {len(paths)} ticked image{'s' if len(paths) != 1 else ''}" if ticked
                   else f"Export {os.path.basename(paths[0])}")
        estimate = None
        if self.sensor is not None:
            eff = self._effective(before=False)
            estimate = lambda o: estimate_export_size(self.sensor, eff, o, self.meta)  # noqa: E731
        dlg = ExportDialog(self, self.export_opts, heading, estimate, sample=(paths[0], self.entries[paths[0]].taken))
        if not dlg.exec():
            return
        self.export_opts = dlg.options()
        self._export_options_changed()
        self._run_export(paths, self.export_opts)

    def _run_export(self, paths, opts):
        """Start the export on its own thread; a small card near the bottom reports it."""
        if self._export_thread is not None:
            self._message("An export is already running.")
            return
        if opts.out_dir:
            try:
                os.makedirs(opts.out_dir, exist_ok=True)
            except OSError as exc:
                show_message(self, "Cannot export to that folder", str(exc))
                return
        jobs = []
        for path in paths:                       # snapshot the edits: later changes do not affect this run
            current = path == self.current and self.sensor is not None
            edit = self._effective(self.entries[path], resolve=False, before=False)
            jobs.append((path, edit, self.sensor if current else None,
                         self.meta if current and opts.copy_metadata else None))
        thread = ExportThread(jobs, opts, self)
        thread.progress.connect(self._export_progress)
        thread.finished_all.connect(self._export_finished)
        self._export_thread = thread
        self._update_enabled()
        self._update_counts()
        self.toast.show_message(f"Preparing to export {len(jobs)} image{'s' if len(jobs) != 1 else ''}…",
                                [("Cancel", thread.cancel)], timeout=0, progress=0.0)
        self._taskbar_clear.stop()
        self.taskbar.progress(0, len(jobs))
        thread.start()

    def _export_progress(self, index, name):
        thread = self._export_thread
        if thread is None:
            return
        self.toast.set_progress(index / float(max(1, thread.total)),
                                f"Exporting {index + 1} of {thread.total}: {name}")
        self.taskbar.progress(index, thread.total)

    def _export_finished(self, done, errors):
        thread = self._export_thread
        total = thread.total if thread is not None else len(done) + len(errors)
        self._export_thread = None
        if thread is not None:
            thread.wait(5000)
            thread.deleteLater()
        self._update_enabled()
        self._update_counts()
        text = f"Exported {len(done)} of {total} image{'s' if total != 1 else ''}"
        buttons = []
        if done:
            folder = os.path.dirname(done[-1])
            buttons.append(("Open folder", lambda: QDesktopServices.openUrl(QUrl.fromLocalFile(folder))))
        if errors:
            text += f", {len(errors)} failed"

            def details():
                show_message(self, "Export problems",
                             f"{len(errors)} image{'s' if len(errors) != 1 else ''} could not be exported.",
                             "\n".join(errors))
            buttons.append(("Details", details))
        buttons.append(("OK", self.toast.dismiss))
        self.toast.show_message(text, buttons, timeout=0 if errors else 12000)
        if errors:
            self.taskbar.error()                 # red until the window is used again (or a while passes)
            self._taskbar_clear.start()
        else:
            self.taskbar.clear()
        if not self.isActiveWindow():
            QApplication.alert(self)             # flash the taskbar button: the export has finished

    # ------------------------------------------------------------ closing
    def stop_threads(self):
        """Stop the background threads (safe to call more than once). An export in
        progress finishes the image it is writing first."""
        if self._export_thread is not None:
            self._export_thread.cancel()
            self._export_thread.wait(60000)
        for worker in (self.preview_worker, self.draft_worker, self.thumb_worker):
            if worker.isRunning():
                worker.shutdown()

    def _save_edits(self, quiet=False):
        """Write every edited, rated or flagged image to the edits file (see EditStore)."""
        self._edits_timer.stop()
        ok = self.edit_store.save([e for e in self.entries.values() if e.edited or e.marked])
        if not ok and not quiet and not self._edits_warned:
            self._edits_warned = True
            self._message("Your edits could not be saved for next time: "
                          f"{os.path.dirname(self.edit_store.path)} cannot be written to.")
        return ok

    def closeEvent(self, event):
        try:
            self.settings.setValue("window_geometry_v21", self.saveGeometry())
        except Exception:
            pass
        self._save_edits(quiet=True)
        self.hide()                              # disappear at once; a job in flight may need a moment to end
        self.stop_threads()
        super().closeEvent(event)

    # ------------------------------------------------------------ drag & drop
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        paths = [u.toLocalFile() for u in event.mimeData().urls() if u.isLocalFile()]
        if paths:
            event.acceptProposedAction()
            self.add_paths(paths)


class AccentSwatch(PressMixin, QAbstractButton):
    """A round colour choice in the Appearance menu."""

    def __init__(self, colour):
        super().__init__()
        self.colour = colour
        self.setFixedSize(22, 22)
        self.setCursor(QCursor(Qt.CursorShape.PointingHandCursor))
        self.setToolTip(colour)
        self._init_press()
        self.pressed.connect(lambda: self._press(True))
        self.released.connect(lambda: self._press(False))

    def paintEvent(self, _e):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        r = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        self._apply_press(p, r)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(QColor(self.colour))
        p.drawEllipse(r.adjusted(2, 2, -2, -2))
        if QColor(self.colour).name() == accent().name():
            p.setPen(QPen(QColor("#ffffff"), 1.5))
            p.setBrush(Qt.BrushStyle.NoBrush)
            p.drawEllipse(r)
        p.end()


def _install_error_dialog():
    """Show unexpected errors in a window (with the traceback to copy) instead of
    closing the program."""
    state = {"showing": False, "seen": set()}

    def hook(kind, value, tb):
        text = "".join(traceback.format_exception(kind, value, tb))
        sys.stderr.write(text)
        if state["showing"] or text in state["seen"]:
            return                       # e.g. an error inside painting would otherwise repeat forever
        state["seen"].add(text)
        state["showing"] = True
        try:
            while QApplication.overrideCursor() is not None:
                QApplication.restoreOverrideCursor()
            box = QMessageBox()
            box.setIcon(QMessageBox.Icon.Critical)
            box.setWindowTitle("Unexpected error")
            box.setText(f"{kind.__name__}: {value}\n\nThe program is still running. "
                        "Open the details to copy the full error.")
            box.setDetailedText(text)
            box.exec()
        except Exception:
            pass
        finally:
            state["showing"] = False
    sys.excepthook = hook


def main():
    QApplication.setHighDpiScaleFactorRoundingPolicy(Qt.HighDpiScaleFactorRoundingPolicy.PassThrough)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setStyle("Fusion")
    settings = QSettings("F828Converter", "F828Converter")
    try:
        stored = json.loads(settings.value("appearance_v21", "") or "{}")
        if isinstance(stored, dict) and QColor(str(stored.get("accent", ""))).isValid():
            APPEARANCE["accent"] = str(stored["accent"])
    except Exception:
        pass
    app.setFont(ui_font(13.0))
    app.setPalette(dark_palette())
    app.setStyleSheet(build_stylesheet())
    _install_error_dialog()
    if HAVE_NUMBA:                       # compile the fast paths while the window opens
        threading.Thread(target=_warm_up_or_fall_back, name="numba-warm-up", daemon=True).start()
    window = MainWindow()
    screen = app.primaryScreen()
    if screen is not None and not settings.value("window_geometry_v21"):
        area = screen.availableGeometry()             # never open larger than the screen
        window.resize(max(window.minimumWidth(), min(1500, area.width() - 40)),
                      max(window.minimumHeight(), min(930, area.height() - 60)))
        window.move(area.x() + (area.width() - window.width()) // 2,
                    area.y() + (area.height() - window.height()) // 2)
    window.show()
    app.aboutToQuit.connect(window.stop_threads)
    app.aboutToQuit.connect(lambda: window._save_edits(quiet=True))
    window.restore_library()
    startup = [p for p in sys.argv[1:] if os.path.exists(p)]
    if startup:
        window.add_paths(startup)
    code = app.exec()
    window.stop_threads()
    sys.exit(code)


if __name__ == '__main__':
    main()
