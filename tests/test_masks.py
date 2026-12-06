"""v21.0.11: local adjustments with brush, linear and radial masks. The mask maths, where a
mask lands in the preview, the export (both the exact Sony path and the turned one) and the
thumbnail, and the mask tool in the window: drawing, dragging, painting, erasing, the
overlay, deleting, undo, the section switch, saving between sessions and copy / paste.
Needs DSC00098.SRF and DSC00687.SRF (set RAW_DIR).

    RAW_DIR=path\\to\\raws python tests/test_masks.py
"""
import os, sys, time, json, shutil, importlib.util, traceback, tempfile, itertools
os.environ["QT_QPA_PLATFORM"] = "offscreen"
SCR = os.path.join(tempfile.gettempdir(), "f828_masks_test")
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
os.environ["F828_DATA_DIR"] = os.path.join(SCR, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(SCR, "config")          # QSettings of this run only (Linux)
SRC = os.environ.get("SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f828_converter.py"))
spec = importlib.util.spec_from_file_location("c", SRC); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt, QPoint
from PySide6.QtTest import QTest
QSettings("F828Converter", "F828Converter").clear()
app = QApplication(sys.argv[:1])
app.setStyle("Fusion"); app.setFont(c.ui_font(13.0)); app.setPalette(c.dark_palette()); app.setStyleSheet(c.build_stylesheet())
c._warm_up_glass()
errors = []
sys.excepthook = lambda *a: errors.append("".join(traceback.format_exception(*a)))
res = []
def ok(name, cond, extra=""):
    res.append(bool(cond)); print(("PASS " if cond else "FAIL ") + name, extra, flush=True)
def pump(t=1.0):
    end = time.time() + t
    while time.time() < end:
        app.processEvents(); time.sleep(0.003)
def settle(w, limit=60):
    end = time.time() + limit
    while time.time() < end:
        pump(0.2)
        if (not w._waiting and w._shown_gen == w._gen and w.preview_worker.idle() and w.draft_worker.idle()
                and not w._draft_busy and w.thumb_worker.idle()):
            break
    pump(0.3)
def centroid(diff):
    ys, xs = np.nonzero(diff)
    return ((xs + 0.5).mean() / diff.shape[1], (ys + 0.5).mean() / diff.shape[0]) if len(xs) else (None, None)

RAW = os.environ.get("RAW_DIR", "/mnt/user-data/uploads/f-828")
A, B = os.path.join(RAW, "DSC00098.SRF"), os.path.join(RAW, "DSC00687.SRF")

# ---------------------------------------------------------------- the maths
bad = [{"kind": "linear", "a": [0.5, 0.5], "b": [0.5, 0.5]}, {"kind": "blob"}, "x",
       {"kind": "radial", "c": [0.5, "x"], "rx": 0.1, "ry": 0.1},
       {"kind": "radial", "c": [0.5, 0.5], "rx": 9.0, "ry": -1, "feather": 500, "angle": 400,
        "adj": {"exposure": 9, "clarity": 300, "bogus": 1}}]
m = c.clean_masks(bad)
ok("malformed masks are left out, numbers clamped", len(m) == 1 and m[0]["rx"] == 4.0 and m[0]["ry"] == 1e-3
   and m[0]["feather"] == 100 and m[0]["angle"] == 40.0 and m[0]["adj"]["exposure"] == 4.0
   and m[0]["adj"]["clarity"] == 100 and "bogus" not in m[0]["adj"], m)
lin_m = c.new_mask("linear", "L", a=[0.5, 0.2], b=[0.5, 0.6])
wl = c.mask_raster(lin_m, 100, 200)
ok("linear: full before a, none after b, half between", wl[10, 100] == 1.0 and wl[70, 100] == 0.0
   and abs(wl[40, 100] - 0.5) < 0.05, (wl[10, 100], wl[40, 100], wl[70, 100]))
rad = c.new_mask("radial", "R", c=[0.25, 0.5], rx=0.1, ry=0.05, feather=0)
wr = c.mask_raster(rad, 100, 200)
ok("radial: inside 1, outside 0", wr[50, 50] == 1.0 and wr[50, 75] == 0.0 and wr[50, 69] == 1.0 and wr[62, 50] == 0.0)
ok("invert", np.allclose(c.mask_raster(dict(rad, invert=True), 100, 200), 1.0 - wr))
st = {"pts": [[0.1, 0.5], [0.9, 0.5]], "size": 0.05, "feather": 0, "erase": False}
er = {"pts": [[0.5, 0.2], [0.5, 0.8]], "size": 0.05, "feather": 0, "erase": True}
wb = c.mask_raster(c.new_mask("brush", "B", strokes=[st]), 100, 200)
wbe = c.mask_raster(c.new_mask("brush", "B", strokes=[st, er]), 100, 200)
ok("brush paints along its stroke", wb[50, 40] == 1.0 and wb[50, 160] == 1.0 and wb[20, 100] == 0.0)
ok("erase takes paint away", wbe[50, 100] == 0.0 and wbe[50, 40] == 1.0)

# the picture -> mask mapping against the real view geometry
H, W = 300, 400
worst, rt_worst = 0.0, 0.0
for rot, flip, ang, crop in itertools.product(range(4), (False, True), (0.0, 7.5, -12.0), ((0, 0, 1, 1), (0.1, 0.2, 0.8, 0.9))):
    e = c.Edit(rot_k=rot, flip=flip, straighten=ang, crop=crop)
    fw, fh = c.oriented_size(W, H, rot)
    vm = c.ViewMap(e, (W, H))
    for s, t in ((0.5, 0.5), (0.42, 0.55), (0.6, 0.45)):
        base = np.zeros((H, W, 3), np.uint8)
        x, y = int(s * W), int(t * H)
        base[y - 1:y + 2, x - 1:x + 2] = 255
        out = c.compose_view(base, e, (fw, fh))["img"]
        ys, xs = np.nonzero(out[..., 0] > 60)
        if not len(xs):
            continue
        wt = out[ys, xs, 0].astype(float)
        u, v = vm.to_view((x + 0.5) / W, (y + 0.5) / H)
        worst = max(worst, abs(u - ((xs + 0.5) * wt).sum() / wt.sum() / out.shape[1]) * out.shape[1],
                    abs(v - ((ys + 0.5) * wt).sum() / wt.sum() / out.shape[0]) * out.shape[0])
        s2, t2 = vm.to_sensor(u, v)
        rt_worst = max(rt_worst, abs(s2 - (x + 0.5) / W), abs(t2 - (y + 0.5) / H))
ok("ViewMap follows turn, mirror, straighten and crop (within a pixel)", worst < 1.0 and rt_worst < 1e-9, (worst, rt_worst))

sensor = c.read_sensor(A)
sh, sw = sensor["cfa"].shape
spot = c.new_mask("radial", "Spot", c=[0.3, 0.4], rx=0.06, ry=0.06, feather=20)
spot["adj"]["exposure"] = 1.5
spot = c.clean_masks([spot])[0]
e0 = c.resolve_edit(c.Edit(render="sony", demosaic="guided", rot_k=1, flip=True, straighten=4.0,
                           crop=(0.05, 0.1, 0.9, 0.95)), sensor)
e1 = e0.copy(); e1.masks = (spot,)
expect = c.ViewMap(e1, (sw, sh)).to_view(0.3, 0.4)

# preview (quarter frame, as the draft makes it)
dn = c.sensor_rgbe_dn(sensor, "quarter")
fr = c.oriented_size(sw, sh, e0.rot_k)
v0 = c.compose_view(c.develop_preview(dn, sensor, e0), e0, fr)["img"].astype(int)
v1 = c.compose_view(c.develop_preview(dn, sensor, e1), e1, fr)["img"].astype(int)
cu = centroid(np.abs(v1 - v0).sum(axis=2) > 30)
ok("preview: the change sits where the mask is drawn", cu[0] is not None and abs(cu[0] - expect[0]) < 0.02
   and abs(cu[1] - expect[1]) < 0.02, (cu, expect))
lin = c.develop_preview(dn, sensor, e1, linear=True)
ok("finish_preview = develop_preview", np.array_equal(c.finish_preview(lin, dn, sensor, e1), c.develop_preview(dn, sensor, e1)))
far = (np.abs(v1 - v0).sum(axis=2) > 0).mean()
ok("pixels far from the mask are untouched", far < 0.1, far)

# exports: half size (turned before developing: `place`) and full size Sony (exact, turned after)
for res_, label in (("half", "turned before developing"), ("full", "exact Sony path")):
    opts = c.ExportOptions(); opts.fmt = "png"; opts.resolution = res_; opts.sharpen = "none"
    x0 = c.develop_export(sensor, e0, opts)
    x1 = c.develop_export(sensor, e1, opts)
    cu = centroid(np.abs(x1 - x0).sum(axis=2) > 0.05)
    ok(f"export ({label}): the change sits where the mask is drawn", cu[0] is not None
       and abs(cu[0] - expect[0]) < 0.01 and abs(cu[1] - expect[1]) < 0.01, (cu, expect))
    del x0, x1
t0 = c.developed_thumbnail(sensor, e0, 160).astype(int)
t1 = c.developed_thumbnail(sensor, e1, 160).astype(int)
cu = centroid(np.abs(t1 - t0).sum(axis=2) > 30)
ok("thumbnail shows the mask in the right place", cu[0] is not None and abs(cu[0] - expect[0]) < 0.04
   and abs(cu[1] - expect[1]) < 0.04, (cu, expect))

# ---------------------------------------------------------------- the window
w = c.MainWindow(); w.resize(1500, 930); w.show(); w.activateWindow()
w.add_paths([A, B]); settle(w)
w._open(A) if w.current != A else None
settle(w)
cv = w.canvas
ok("a Masks section and a mask tool", "masks" in w.cards and hasattr(w, "btn_mask"))
before_img = w._shown.copy()

def drag(points, mods=Qt.KeyboardModifier.NoModifier):
    QTest.mouseMove(cv, QPoint(*points[0]))
    QTest.mousePress(cv, Qt.MouseButton.LeftButton, mods, QPoint(*points[0]))
    for pt in points[1:]:
        QTest.mouseMove(cv, QPoint(*pt))
    QTest.mouseRelease(cv, Qt.MouseButton.LeftButton, mods, QPoint(*points[-1]))
    app.processEvents()

def at(u, v):
    left, top, iw, ih = cv._image_rect()
    return int(left + u * iw), int(top + v * ih)

# radial: Shift+M, then drag out from the middle
QTest.keyClick(w, Qt.Key.Key_M, Qt.KeyboardModifier.ShiftModifier); pump(0.2)
ok("Shift+M waits for a radial gradient", cv.tool == "mask" and cv.mask_mode == "new_radial"
   and w.btn_mask_radial.isChecked() and w.cards["masks"].is_open())
cx, cy = at(0.35, 0.45)
drag([(cx, cy), (cx + 40, cy + 20), (cx + 90, cy + 50)])
ok("dragging draws one radial mask, selected", len(w.edit.masks) == 1 and w.edit.masks[0]["kind"] == "radial"
   and w.mask_sel == 0 and cv.mask_mode == "edit" and w.edit.masks[0]["name"] == "Radial 1", w.edit.masks)
vm = c.ViewMap(w._eff, (sw, sh))
u, v = vm.to_view(*w.edit.masks[0]["c"])
ok("its middle is where the drag started", abs(at(u, v)[0] - cx) <= 1 and abs(at(u, v)[1] - cy) <= 1)
ok("the card shows its settings", w.mask_detail.isVisible() and w.sl_mask_feather.isVisible()
   and not w.mask_brush_box.isVisible())
settle(w)
ok("the overlay tints the view, not the picture", np.array_equal(w._shown, before_img))
w.mask_sliders["exposure"].set_value(1.0); w.mask_sliders["exposure"].changed.emit(1.0)
settle(w)
ok("the slider sets the mask's exposure", w.edit.masks[0]["adj"]["exposure"] == 1.0)
diff = np.abs(w._shown.astype(int) - before_img.astype(int)).sum(axis=2) > 30
cu = centroid(diff)
ok("the picture brightens around the mask", cu[0] is not None and abs(cu[0] - u) < 0.03 and abs(cu[1] - v) < 0.03, (cu, (u, v)))
R = c.PreviewRenderer()
job = {"gen": 0, "token": w._token, "sensor": w.sensor, "edit": w._effective().copy(), "level": w.preview_level,
       "frame": w._frame_size(), "options": {"cropping": False, "clip": False}, "proof": None}
ok("the preview equals a fresh render", np.array_equal(R.render(job)["img"], w._shown))
ok("the summary counts the masks", w.cards["masks"].header.summary == "1 mask", w.cards["masks"].header.summary)

# drag its pin
old_c = list(w.edit.masks[0]["c"])
drag([(cx, cy), (cx - 30, cy + 10), (cx - 60, cy + 20)])
nu, nv = c.ViewMap(w._eff, (sw, sh)).to_view(*w.edit.masks[0]["c"])
ok("dragging the pin moves it", abs(at(nu, nv)[0] - (cx - 60)) <= 1 and abs(at(nu, nv)[1] - (cy + 20)) <= 1,
   (old_c, w.edit.masks[0]["c"]))
# a handle resizes, the edge turns it
m0 = w.edit.masks[0]
hx, hy = cv._s2w(*cv._radial_handles(m0)["rx+"])
drag([(int(hx), int(hy)), (int(hx) + 30, int(hy))])
ok("a handle changes the size", w.edit.masks[0]["rx"] > m0["rx"] * 1.1 and w.edit.masks[0]["ry"] == m0["ry"])
m1 = w.edit.masks[0]
c0, rx, ry, ax, ay = cv._shape(m1)
ex, ey = cv._s2w(c0[0] + ry * ay[0] * 0 + rx * (0.7071 * ax[0] + 0.7071 * ay[0] * ry / rx),
                 c0[1] + rx * (0.7071 * ax[1] + 0.7071 * ay[1] * ry / rx))
hit = cv._mask_hit(ex, ey)
ok("the edge between handles turns it", hit is not None and hit[0] == "edge", hit)
mx, my = cv._s2w(*c0)
drag([(int(ex), int(ey)), (int(mx + (ey - my)), int(my - (ex - mx)))])
ok("turning changes the angle only", abs(w.edit.masks[0]["angle"] - m1["angle"]) > 30
   and w.edit.masks[0]["rx"] == m1["rx"], (m1["angle"], w.edit.masks[0]["angle"]))

# linear: M, then drag from full to fade-out
QTest.keyClick(w, Qt.Key.Key_M); pump(0.2)
ok("M waits for a linear gradient", cv.mask_mode == "new_linear")
QTest.keyClick(cv, Qt.Key.Key_Escape); pump(0.1)
ok("Esc gives up drawing, keeps the tool", cv.mask_mode == "edit" and cv.tool == "mask")
QTest.keyClick(w, Qt.Key.Key_M); pump(0.1)
p0, p1 = at(0.5, 0.05), at(0.5, 0.4)
drag([p0, (p0[0], p0[1] + 40), p1])
lm = w.edit.masks[-1]
ok("dragging draws a linear mask", len(w.edit.masks) == 2 and lm["kind"] == "linear" and w.mask_sel == 1
   and lm["name"] == "Linear 1")
a_v = c.ViewMap(w._eff, (sw, sh)).to_view(*lm["a"])
ok("it starts where the drag started", abs(at(*a_v)[0] - p0[0]) <= 1 and abs(at(*a_v)[1] - p0[1]) <= 1)
lines = cv._linear_lines(*cv._shape(lm))
mid = ((lines[1][0][0] + lines[1][1][0]) / 2, (lines[1][0][1] + lines[1][1][1]) / 2)
tx, ty = at(0.8, 0.225)
ok("the middle line turns it", cv._mask_hit(tx, ty) == ("turn", 1), cv._mask_hit(tx, ty))
before_ab = (list(lm["a"]), list(lm["b"]))
drag([(tx, ty), (tx, ty + 60)])
lm2 = w.edit.masks[1]
ok("turning keeps its middle and length", np.allclose(np.add(lm2["a"], lm2["b"]), np.add(*before_ab), atol=1e-6)
   and abs(np.hypot(*(np.subtract(lm2["a"], lm2["b"]) * (sw, sh))) - np.hypot(*(np.subtract(*before_ab) * (sw, sh)))) < 1e-6
   and lm2["a"] != before_ab[0])

# brush: K, paint, then Alt erases
QTest.keyClick(w, Qt.Key.Key_K); pump(0.1)
ok("K waits for a brush stroke", cv.mask_mode == "new_brush" and cv._brush_on())
QTest.keyClick(w, Qt.Key.Key_BracketRight); pump(0.05)
ok("] makes the brush larger", w.brush["size"] == 55 and w.sl_brush_size.value() == 55)
QTest.keyClick(w, Qt.Key.Key_BracketLeft); pump(0.05)
pts = [at(0.6 + 0.01 * k, 0.7) for k in range(25)]
drag(pts)
bm = w.edit.masks[-1]
ok("a stroke makes a brush mask", len(w.edit.masks) == 3 and bm["kind"] == "brush" and len(bm["strokes"]) == 1
   and w.mask_sel == 2 and cv.mask_mode == "edit" and w.mask_brush_box.isVisible())
drag([at(0.62, 0.68), at(0.62, 0.72)])
ok("the next stroke adds to the same mask", len(w.edit.masks) == 3 and len(w.edit.masks[2]["strokes"]) == 2)
drag([at(0.65, 0.65), at(0.65, 0.75)], Qt.KeyboardModifier.AltModifier)
ok("Alt erases", w.edit.masks[2]["strokes"][-1]["erase"] is True)
ww = c.mask_raster(w.edit.masks[2], sh // 4, sw // 4)
vm = c.ViewMap(w._eff, (sw, sh))
s_, t_ = vm.to_sensor(0.6, 0.7)
s2, t2 = vm.to_sensor(0.65, 0.7)
ok("paint where painted, none where erased", ww[int(t_ * sh / 4), int(s_ * sw / 4)] > 0.9
   and ww[int(t2 * sh / 4), int(s2 * sw / 4)] < 0.05)

# overlay
settle(w)
view_on = cv._pix.toImage()
QTest.keyClick(w, Qt.Key.Key_O); settle(w)
ok("O turns the overlay off", not w.mask_overlay and not w.sw_mask_overlay.isChecked())
ok("... and the view loses its tint", w._view_options()["mask"] is None and cv._pix.toImage() != view_on)
QTest.keyClick(w, Qt.Key.Key_O); settle(w)

# select by clicking a pin, then delete, then undo
pin = cv._s2w(*cv._pin(w.edit.masks[0]))
QTest.mouseClick(cv, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(int(pin[0]), int(pin[1])))
pump(0.1)
ok("clicking a pin selects its mask", w.mask_sel == 0)
n_before = len(w.edit.masks)
cv.setFocus(); QTest.keyClick(cv, Qt.Key.Key_Delete); pump(0.1)
ok("Delete removes the selected mask", len(w.edit.masks) == n_before - 1 and w.edit.masks[0]["kind"] == "linear"
   and w.mask_sel is None)
w._undo(); pump(0.2)
ok("undo brings it back", len(w.edit.masks) == n_before and w.edit.masks[0]["kind"] == "radial")

# the row switch, invert, the section switch
w._mask_switched(1, False); settle(w)
ok("a mask can be turned off", w.edit.masks[1]["on"] is False)
w._mask_switched(1, True)
w._select_mask(0)
w.sw_mask_invert.setChecked(True); pump(0.1)
ok("invert", w.edit.masks[0]["invert"] is True)
w.sw_mask_invert.setChecked(False); pump(0.1)
settle(w)
masked = w._shown.copy()
w.cards["masks"].switch.setChecked(False); settle(w)
ok("the section switch turns every mask off", w._effective().masks == ()
   and np.abs(w._shown.astype(int) - before_img.astype(int)).max() <= 1)
w.cards["masks"].switch.setChecked(True); settle(w)
ok("... and back on", np.array_equal(w._shown, masked))

# before view hides the masks and the overlay
w.btn_before.setChecked(True); settle(w)
ok("Before shows the picture without masks", w._effective().masks == () and w._view_options()["mask"] is None)
w.btn_before.setChecked(False); settle(w)

# copy / paste with the masks group
saved = w.edit.masks
w._copied = (w.edit.copy(), {"Masks (local adjustments)"}, os.path.basename(A))
w._open(B); settle(w)
ok("another image starts with no masks and nothing selected", w.edit.masks == () and w.mask_sel is None)
w._paste_settings(); settle(w)
ok("pasting the masks group brings the masks", w.edit.masks == saved)
w._undo(); pump(0.2)

# the export preview steps aside in the mask tool
w.btn_proof.setChecked(True); pump(0.2)
ok("no export preview in the mask tool", w._proof_options() is None)
w.btn_proof.setChecked(False)
w._set_tool("pan"); pump(0.1)
ok("leaving the tool hides the overlay", w._view_options()["mask"] is None)

# keep between sessions
w._open(A); settle(w)
keep = w.edit.masks
w._save_edits(quiet=True)
w.close(); pump(0.3)
w2 = c.MainWindow(); w2.resize(1500, 930); w2.show()
settle(w2)
if A not in w2.entries:
    w2.add_paths([A]); settle(w2)
if w2.current != A:
    w2._open(A); settle(w2)
ok("masks come back next time", w2.edit.masks == keep, (len(w2.edit.masks), len(keep)))
data = json.load(open(os.path.join(SCR, "data", "edits.json")))
ok("they are stored as plain lists", any(isinstance(r.get("edit", {}).get("masks"), list) and r["edit"]["masks"]
                                         for r in (data.get("images") or data).values() if isinstance(r, dict)))
ok("the shortcuts list has the mask keys", all(any(k in combos for _g, rows in c.SHORTCUTS for _l, combos in rows)
                                              for k in ("K", "M", "Shift+M", "O", "[", "]")))
w2.close()

ok("no errors", not errors, "\n".join(errors[:3]))
print(f"RESULTS {sum(res)} passed, {len(res) - sum(res)} failed; errors {len(errors)}")
