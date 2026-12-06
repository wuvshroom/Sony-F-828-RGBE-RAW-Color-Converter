"""Checks for v21.0.7's gradient demosaic and the tone / presence sliders.

    python tests/test_gradient_and_tone.py

No .SRF needed: synthetic mosaics and pictures. Exits with status 1 on any failure.
"""
import importlib.util
import os
import sys

import numpy as np

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
HERE = os.path.dirname(os.path.abspath(__file__))
_spec = importlib.util.spec_from_file_location("f828_converter", os.path.join(HERE, "..", "f828_converter.py"))
c = importlib.util.module_from_spec(_spec)
sys.modules["f828_converter"] = c
_spec.loader.exec_module(c)

FAILS = []


def check(name, cond, extra=""):
    print(("ok    " if cond else "FAIL  ") + name, extra)
    if not cond:
        FAILS.append(name)


PAT = np.array([[3, 0], [2, 1]], dtype=np.uint8)          # the F828's E R / B G
BLACK = np.array([494.0, 492.0, 495.0, 493.0], dtype=np.float32)
WHITE = 16368.0


def mosaic(img):
    h, w, _ = img.shape
    cm = np.tile(PAT, ((h + 1) // 2, (w + 1) // 2))[:h, :w]
    return np.take_along_axis(img, cm[..., None].astype(np.intp), 2)[..., 0].astype(np.float32), cm


rng = np.random.default_rng(7)
# 1. a flat colour comes back flat, in DN, odd sides included
flat = np.ones((61, 83, 4), np.float32) * (np.array([0.3, 0.5, 0.2, 0.4], np.float32) * (WHITE - BLACK) + BLACK)
cfa, cm = mosaic(flat)
out = c.demosaic_gradient(cfa, cm, BLACK, WHITE)
check("flat colour reproduced", out.shape == flat.shape and np.abs(out - flat).max() < 0.05,
      f"max error {np.abs(out - flat).max():.4f} DN")

# 2. measured photosites are kept
img = np.clip(rng.random((64, 80, 4)).astype(np.float32), 0, 1) * (WHITE - BLACK) + BLACK
from scipy.ndimage import gaussian_filter
img = gaussian_filter(img, (1.5, 1.5, 0))
cfa, cm = mosaic(img)
out = c.demosaic_gradient(cfa, cm, BLACK, WHITE)
kept = np.take_along_axis(out, cm[..., None].astype(np.intp), 2)[..., 0]
check("measured photosites kept", np.abs(kept - cfa).max() < 0.05, f"max {np.abs(kept - cfa).max():.4f} DN")

# 3. a grey edge in any direction: closer than bilinear
yy, xx = np.mgrid[0:96, 0:96].astype(np.float32)
for name, field in (("vertical", xx - 47.3), ("horizontal", yy - 51.6), ("diagonal", xx + yy - 95.2)):
    grey = np.where(field > 0, 0.7, 0.15)[..., None].repeat(4, 2) * (WHITE - BLACK) + BLACK
    grey = gaussian_filter(grey.astype(np.float32), (0.7, 0.7, 0))
    cfa, cm = mosaic(grey)
    e_g = np.abs(c.demosaic_gradient(cfa, cm, BLACK, WHITE) - grey)[6:-6, 6:-6].mean()
    e_b = np.abs(c.demosaic_bilinear(cfa, cm) - grey)[6:-6, 6:-6].mean()
    check(f"grey {name} edge sharper than bilinear", e_g < 0.6 * e_b, f"{e_g:.1f} vs {e_b:.1f} DN")

# 4. tone / presence: all zero changes nothing, every slider stays finite and in range
# a picture with the whole tone range: a dark-to-bright ramp with some texture on it
ramp_x = np.linspace(0.0, 1.0, 160, dtype=np.float32) ** 2.2
lin = np.clip(ramp_x[None, :, None] * (0.8 + 0.4 * gaussian_filter(rng.random((120, 160, 3)).astype(np.float32), (2, 2, 0))),
              0, 1).astype(np.float32)
e = c.Edit()
check("neutral sliders change nothing", c.apply_basic(lin, e) is lin)
for f in c.BASIC_FIELDS:
    for v in (-100, 100):
        e = c.Edit()
        setattr(e, f, v)
        o = c.apply_basic(lin, e, 0.5)
        good = o.shape == lin.shape and np.isfinite(o).all() and o.min() >= 0 and o.max() <= 1
        moved = np.abs(o - lin).mean() > 1e-4
        check(f"{f} {v:+d}", good and moved, f"mean change {np.abs(o - lin).mean():.4f}")

# 5. strips on several threads give the single-thread result, bit for bit
e = c.Edit()
for f, v in zip(c.BASIC_FIELDS, (20, -40, 35, 15, -10, 30, 25, 10, 12)):
    setattr(e, f, v)
big = np.clip(gaussian_filter(rng.random((700, 300, 3)).astype(np.float32), (2, 2, 0)) * 1.3 - 0.15, 0, 1)
check("threads == one thread", np.array_equal(c.apply_basic(big, e, 1.0, parallel=True),
                                              c.apply_basic(big, e, 1.0, parallel=False)))

# 6. saturation -100 is black and white; contrast keeps tones in order
e = c.Edit(); e.saturation = -100
o = c.apply_basic(lin, e)
check("saturation -100 is grey", np.abs(o - o.mean(axis=2, keepdims=True)).max() < 1e-4)
ramp = np.repeat(np.linspace(0, 1, 256, dtype=np.float32)[None, :, None], 3, 2).repeat(4, 0)
for v in (-100, 100):
    e = c.Edit(); e.contrast = v
    o = c.apply_basic(ramp, e)[0, :, 1]
    check(f"contrast {v:+d} keeps tones in order", np.all(np.diff(o) >= -1e-6))
f = c.idc_chroma_factors(10)
check("saturation +10 is about IDC's 1.22-1.35x", np.all((f > 1.21) & (f < 1.36)), np.round(f, 3))

print("ALL PASSED" if not FAILS else f"{len(FAILS)} FAILED: {', '.join(FAILS)}")
sys.exit(1 if FAILS else 0)
