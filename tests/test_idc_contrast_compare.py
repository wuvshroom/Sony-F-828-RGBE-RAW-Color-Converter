"""v21.0.12: Contrast and Saturation in Image Data Converter's own arithmetic, the export
preview keeping the zoom, and the export preview's compare slider.

  1. the registers: IDC's luma table and chroma gains for every slider value (against IDC's
     model in idc_adjust.py when IDC_AUDIT points at it, and against fixed values always);
  2. the processor renders them: the full-size export (IDC's integer arithmetic) and the
     preview (floating point) agree, and apply_basic leaves them to the processor;
  3. the same maths on a finished picture (Adobe-style rendering, masks) lands close to the
     processor's result;
  4. the window: turning the export preview on and off keeps the zoom and the place, also
     when the export is smaller; the compare slider shows only with the export preview,
     follows a drag, centres on a double-click, names its sides and is remembered.
Needs DSC00098.SRF (set RAW_DIR).

    RAW_DIR=path\\to\\raws python tests/test_idc_contrast_compare.py
"""
import os, sys, time, shutil, importlib.util, traceback, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
SCR = os.path.join(tempfile.gettempdir(), "f828_idc_contrast_test")
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
os.environ["F828_DATA_DIR"] = os.path.join(SCR, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(SCR, "config")          # QSettings of this run only (Linux)
SRC = os.environ.get("SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f828_converter.py"))
spec = importlib.util.spec_from_file_location("c", SRC); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
import numpy as np

res = []
def ok(name, cond, extra=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name, extra, flush=True)

RAW = os.environ.get("RAW_DIR", "/mnt/user-data/uploads/f-828")
A = os.path.join(RAW, "DSC00098.SRF")

# ---------------------------------------------------------------- 1. the registers
ok("contrast +100 / -100 are IDC's two target tables",
   c.idc_contrast_lut(1.0) == list(c.IDC_CONTRAST_T_PLUS) and c.idc_contrast_lut(-1.0) == list(c.IDC_CONTRAST_T_MINUS))
ok("contrast 0 leaves the table alone", c.idc_contrast_lut(0.0) == c.IDC_LUT_Y_IDENTITY)
ok("contrast +37 and -23: IDC's single-precision, truncated values",
   c.idc_contrast_lut(c.idc_slider(37))[:12] == [10, 20, 31, 42, 54, 66, 78, 91, 103, 117, 130, 144]
   and c.idc_contrast_lut(c.idc_slider(-23))[60:66] == [967, 986, 1004, 1022, 1039, 1056])
real = (72, 57, 77, 65)
ok("saturation on the Real gains: +10, -10, +100, -100",
   [c.idc_toward_limit(g, c.idc_slider(10), 8) for g in real] == [90, 76, 94, 84]
   and [c.idc_toward_limit(g, c.idc_slider(-10), 8) for g in real] == [64, 51, 69, 58]
   and [c.idc_toward_limit(g, c.idc_slider(100), 8) for g in real] == [255] * 4
   and [c.idc_toward_limit(g, c.idc_slider(-100), 8) for g in real] == [0] * 4)
cam = c.read_srf_camera(A)
adj = c.idc_adjusted_camera(cam, 40, -25)
st = adj["stage"]
ok("the adjusted registers reach both renderers (stage and float)",
   st["lut_y"] == adj["lut_y"] == c.idc_contrast_lut(c.idc_slider(40), cam["stage"]["lut_y"])
   and (st["g68c"], st["g68e"]) == tuple(adj["cb_gain"]) and (st["g68d"], st["g68f"]) == tuple(adj["cr_gain"])
   and cam["stage"]["lut_y"] == c.IDC_LUT_Y_IDENTITY and c.idc_adjusted_camera(cam, 0, 0) is cam)
audit = os.environ.get("IDC_AUDIT", "/mnt/project-files/idc-re/audit")
if os.path.exists(os.path.join(audit, "idc_adjust.py")):
    sys.path.insert(0, audit)
    import idc_adjust as ia
    base = dict(cam, lut_y=list(cam["stage"]["lut_y"]))
    bad = 0
    for v in range(-100, 101):
        for con, sat in ((v, 0), (0, v), (v, -v)):
            a = c.idc_adjusted_camera(cam, con, sat)
            ref = ia.idc_adjusted_params(base, contrast=ia.slider_unit(con + 100), saturation=ia.slider_unit(sat + 100))
            bad += list(a.get("lut_y", base["lut_y"])) != list(ref["lut_y"]) or \
                tuple(a["cb_gain"]) != tuple(ref["cb_gain"]) or tuple(a["cr_gain"]) != tuple(ref["cr_gain"])
    ok("every slider value gives IDC's registers (idc_adjust.py)", bad == 0, f"{bad} differ")
else:
    print("(idc_adjust.py not found: set IDC_AUDIT to check against IDC's model)")

# ---------------------------------------------------------------- 2. the processor renders them
sensor = c.read_sensor(A)
e0 = c.resolve_edit(c.Edit(render="sony"), sensor)
dn = c.sensor_rgbe_dn(sensor, "full", e0.demosaic, e0.hot_pixels, (e0.ca_red, e0.ca_blue))
rgbe = c.normalise_rgbe(dn, c.black_for(sensor, e0.black_mode), sensor["white"])[900:1300]
del dn
wb, M, s12 = c.wb_from_temp_tint(e0.temp, e0.tint), c.output_matrix(e0, "srgb"), c.dsp_input_scale(sensor, e0)
enc = lambda lin: c.encode_trc(np.clip(lin, 0, 1), "srgb") * 255.0
rms = lambda a, b: float(np.sqrt(np.mean((a - b) ** 2)))
plain = c.develop_finished(rgbe, e0, wb, M, dsp=c.sony_dsp_setup(sensor, e0), scale12=s12, exact=True)
for con, sat in ((100, 0), (-100, 0), (45, 0), (0, 60), (0, -60), (30, 30)):
    e = c.resolve_edit(c.Edit(render="sony", contrast=con, saturation=sat), sensor)
    dsp = c.sony_dsp_setup(sensor, e)
    ex = c.develop_finished(rgbe, e, wb, M, dsp=dsp, scale12=s12, exact=True)
    fl = c.develop_finished(rgbe, e, wb, M, dsp=dsp, scale12=s12, exact=False)
    on_output = c.apply_basic(plain, c.Edit(contrast=con, saturation=sat), 1.0, c.sony_dsp_setup(sensor, e0)[0])
    moved, agree, close = rms(enc(ex), enc(plain)), rms(enc(ex), enc(fl)), rms(enc(ex), enc(on_output))
    ok(f"contrast {con:+d} saturation {sat:+d}: export and preview agree, the picture changes",
       agree < 1.0 and moved > 2.0, f"(export vs preview {agree:.2f}/255, change {moved:.1f}/255)")
    ok(f"contrast {con:+d} saturation {sat:+d}: the same maths on the finished picture is close",
       close < 2.0, f"({close:.2f}/255)")
e = c.Edit(contrast=50, saturation=-30)
lin = np.random.default_rng(1).random((40, 60, 3)).astype(np.float32)
ok("apply_basic leaves contrast and saturation to the processor",
   c.apply_basic(lin, e, processor=True) is lin and not np.array_equal(c.apply_basic(lin, e), lin))
ramp = np.repeat(np.linspace(0, 1, 512, dtype=np.float32)[None, :, None], 3, 2)
for v in (-100, -40, 40, 100):
    o = c.apply_basic(ramp, c.Edit(contrast=v))[0, :, 1]
    ok(f"contrast {v:+d} on a finished picture keeps tones in order", np.all(np.diff(o) >= -1e-6))

# ---------------------------------------------------------------- 4. the window
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt, QPoint
from PySide6.QtTest import QTest
QSettings("F828Converter", "F828Converter").clear()
app = QApplication(sys.argv[:1])
app.setStyle("Fusion"); app.setFont(c.ui_font(13.0)); app.setPalette(c.dark_palette()); app.setStyleSheet(c.build_stylesheet())
c._warm_up_glass()
errors = []
sys.excepthook = lambda *a: errors.append("".join(traceback.format_exception(*a)))
def pump(t=1.0):
    end = time.time() + t
    while time.time() < end:
        app.processEvents(); time.sleep(0.003)
def settle(w, limit=90):
    end = time.time() + limit
    while time.time() < end:
        pump(0.2)
        if (not w._waiting and w._shown_gen == w._gen and w.preview_worker.idle() and w.draft_worker.idle()
                and not w._draft_busy and w.thumb_worker.idle()):
            break
    pump(0.3)

w = c.MainWindow(); w.resize(1500, 930); w.show(); w.activateWindow()
w.add_paths([A]); settle(w)
if w.current != A:
    w._open(A); settle(w)
cv = w.canvas
view = lambda: np.array(cv._image_rect())
cv.set_zoom(cv._fit_zoom() * 2.5, animate=False)
cv._cx, cv._cy = 0.3, 0.4
cv._clamp_centre(); cv._animate(False); pump(0.2)
v0, z0 = view(), cv.zoom_percent()
w.export_opts.fmt, w.export_opts.jpeg_quality, w.export_opts.long_edge = "jpeg", 8, 0
w._export_options_changed()
w.btn_proof.setChecked(True); settle(w)
ok("export preview on: the zoom and the place stay", w._shown_proof is not None
   and np.abs(view() - v0).max() < 0.5 and abs(cv.zoom_percent() - z0) < 1e-6, (view() - v0).round(2))
w.btn_proof.setChecked(False); settle(w)
ok("export preview off: the same", np.abs(view() - v0).max() < 0.5 and not cv.is_fit())
w.export_opts.long_edge, w.export_opts.size_mode = 1600, "long"
w._export_options_changed()
w.btn_proof.setChecked(True); settle(w)
ok("a smaller export: the picture keeps its size on screen (the zoom counts export pixels)",
   w._shown_proof["size"][0] == 1600 and np.abs(view() - v0).max() < 1.0 and cv.zoom_percent() > z0 * 1.9,
   f"{cv.zoom_percent():.0f}%")
w.btn_proof.setChecked(False); settle(w)
ok("and back", np.abs(view() - v0).max() < 1.0 and abs(cv.zoom_percent() - z0) < 0.01)

ok("the compare switch is off at first and greyed out without the export preview",
   not w.sw_proof_compare.isChecked() and not w.sw_proof_compare.isEnabled())
w.sw_proof_compare.setChecked(True); pump(0.2)
ok("compare on, export preview off: no slider", not cv.compare_shown())
w.export_opts.long_edge = 0
w._export_options_changed()
w.btn_proof.setChecked(True); settle(w)
ok("export preview on: the slider shows, with the uncompressed picture on its left",
   cv.compare_shown() and cv._pix_cmp is not None and w.sw_proof_compare.isEnabled()
   and cv._split_labels == ("Preview", "Export"))
cv.fit(animate=False); pump(0.3)
sx, (a, b), (t, bt) = cv._split_geometry()
ok("the two sides are drawn from different pictures (JPEG quality 8 against no compression)",
   cv._pix_cmp.toImage() != cv._pix.toImage())
mid = int((t + bt) / 2)
QTest.mousePress(cv, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(sx), mid))
QTest.mouseMove(cv, QPoint(int(a + 0.2 * (b - a)), mid))
QTest.mouseRelease(cv, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(a + 0.2 * (b - a)), mid))
pump(0.2)
ok("dragging moves the slider, not the picture", abs(cv.compare_position() - 0.2) < 0.01 and cv.is_fit(),
   round(cv.compare_position(), 3))
QTest.mouseDClick(cv, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(cv._split_geometry()[0]), mid))
pump(0.2)
ok("a double-click centres it", cv.compare_position() == 0.5 and cv.is_fit())
w.cmb_proof_view.setCurrentIndex(w.cmb_proof_view.findData("difference")); settle(w)
ok("the difference view names its side", cv._split_labels == ("Preview", "Difference"))
w.cmb_proof_view.setCurrentIndex(w.cmb_proof_view.findData("export")); settle(w)
w._set_tool("crop"); settle(w)
ok("no slider while cropping", not cv.compare_shown())
w._set_tool("pan"); settle(w)
ok("back after cropping", cv.compare_shown())
w.btn_proof.setChecked(False); settle(w)
ok("export preview off: the slider goes", not cv.compare_shown() and cv._pix_cmp is None)
w2 = c.MainWindow()
ok("the compare switch is remembered", w2.sw_proof_compare.isChecked())
w2.close()
w.close(); pump(0.3)
ok("no errors", not errors, "\n".join(errors)[-2000:])
print(f"{sum(res)}/{len(res)} passed")
os._exit(0 if all(res) else 1)
