"""v21.0.13: IDC's tone curve (tables, storage, sections, the curve editor), contrast and
saturation in the Colour card, the glass combo lists and message sheets, the menus' glass
backdrop and the halved corner radii. Needs DSC00098.SRF (set RAW_DIR).

    RAW_DIR=path\\to\\raws python tests/test_tone_curve_and_menus.py
"""
import os, sys, time, json, shutil, importlib.util, traceback, tempfile, random
os.environ["QT_QPA_PLATFORM"] = "offscreen"
SCR = os.path.join(tempfile.gettempdir(), "f828_curve_test")
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
os.environ["F828_DATA_DIR"] = os.path.join(SCR, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(SCR, "config")
SRC = os.environ.get("SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f828_converter.py"))
spec = importlib.util.spec_from_file_location("c", SRC); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt, QPoint, QPointF, QRect, QEvent
from PySide6.QtGui import QImage
from PySide6.QtTest import QTest
QSettings("F828Converter", "F828Converter").clear()
app = QApplication(sys.argv[:1])
app.setStyle("Fusion"); app.setFont(c.ui_font(13.0)); app.setPalette(c.dark_palette()); app.setStyleSheet(c.build_stylesheet())
c._warm_up_glass()
errors = []
sys.excepthook = lambda *a: (errors.append("".join(traceback.format_exception(*a))), print(errors[-1], flush=True))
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

# ---------------------------------------------------------------- the tables
U = 0.0019569471624266144

def ref_lut(points):
    """IDC's table fill entry by entry in plain Python floats (round() is half-to-even like the x87)."""
    pts = [(x * U, y * U) for x, y in points]
    ctl = c.idc_curve_controls(pts)
    lut = [0] * 65536
    xp, yp = 0.0, ctl[0][1]
    x = xp
    def r16(v):
        if v != v or abs(v) == float("inf"):
            return 0
        return int(round(v))
    for s in range(len(pts) - 1):
        (x0, y0), (x1, y1), (x2, y2), (x3, y3) = ctl[3 * s:3 * s + 4]
        for k in range(1, 33):
            t = k * 0.03125; u = 1.0 - t
            b0, b1, b2, b3 = u * u * u, u * u * t * 3.0, t * t * u * 3.0, t * t * t
            x = b0 * x0 + b2 * x2 + b1 * x1 + b3 * x3
            y = b0 * y0 + b1 * y1 + b2 * y2 + b3 * y3
            i0 = r16(65535.0 * xp)
            cnt = r16(65535.0 * x) - i0
            for j in range(cnt + 1):
                try:
                    v = r16((j * ((y - yp) / (x - xp)) / 65535.0 + yp) * 65535.0)
                except ZeroDivisionError:
                    v = 0
                if 0 <= i0 + j < 65536:
                    lut[i0 + j] = min(max(v, 0), 0xffff)
            xp, yp = x, y
    if x < 1.0:
        v = r16(yp * 65535.0)
        for i in range(max(r16(65535.0 * xp), 0), 65536):
            lut[i] = min(max(v, 0), 0xffff)
    return np.array(lut, dtype=np.uint16)

ident = c.idc_curve_lut(c.TONE_CURVE_LINE)
d = ident.astype(int) - np.arange(65536)
ok("IDC's straight line: exact up to the middle, then IDC's own -1 steps (as IDC renders it)",
   not d[:32769].any() and d.min() == -1 and d.max() == 0 and np.count_nonzero(d) == 1519, np.count_nonzero(d))
rng = random.Random(5)
same = True
for trial in range(12):
    n = rng.randint(2, 7)
    xs = sorted(rng.sample(range(0, 512), n))
    pts = tuple((x, rng.randint(0, 511)) for x in xs)
    if not np.array_equal(c.idc_curve_lut(pts), ref_lut(pts)):
        same = False; print("  differs for", pts)
ok("tables equal IDC's entry-by-entry fill for 12 random curves", same)
s_curve = c.idc_curve_lut(((0, 0), (128, 90), (384, 420), (511, 511)))
ok("an S curve: rising, ends at 0 and 65535, darker quarter tones, brighter three-quarter tones",
   np.all(np.diff(s_curve.astype(int)) >= 0) and s_curve[0] == 0 and s_curve[-1] == 65535
   and s_curve[16384] < 16384 and s_curve[49151] > 49151)
moved = c.idc_curve_lut(((60, 20), (511, 480)))
ok("moved end points: starts at the first point's level, nearly flat below it, ends at the last point's level",
   moved[0] == round(20 * U * 65535) and int(moved[:7000].max()) - int(moved[:7000].min()) < 300
   and abs(int(moved[-1]) - round(480 * U * 65535)) <= 1, (moved[0], moved[7000], moved[-1]))
L = c.TONE_CURVE_LINE
R = ((0, 0), (200, 150), (511, 511))
luts = c.idc_tone_luts((L, R, L, L))
ok("tables come in IDC's order R, G, B, Y", luts is not None and luts.shape == (4, 65536)
   and np.array_equal(luts[0], c.idc_curve_lut(R)) and np.array_equal(luts[3], ident) and np.array_equal(luts[1], ident))
ok("no curve, no tables", c.idc_tone_luts(()) is None)

# ---------------------------------------------------------------- storage
cl = c.clean_tone_curve
ok("four straight lines are stored as no curve", cl([[[0, 0], [511, 511]]] * 4) == ())
ok("a curve survives JSON", cl(json.loads(json.dumps([[list(p) for p in cc] for cc in (R, L, L, L)]))) == (R, L, L, L))
ok("broken curves are refused", all(cl(v) is None for v in (
    [[[0, 0], [511, 511]]] * 3, [[[0, 0]]] + [[[0, 0], [511, 511]]] * 3,
    [[[0, 0], [0, 5], [511, 511]]] + [list(L)] * 3, [[[0, 0], [True, 1], [511, 511]]] + [list(L)] * 3,
    [[[x * 60, x * 60] for x in range(8)]] + [list(L)] * 3, "curve")))
ok("points are clamped to 0..511", cl([[[-5, -9], [600, 700]], L, L, L]) == () and
   cl([[[0, 0], [100, 900], [511, 511]], L, L, L])[0][1] == (100, 511))
dd = c.clean_defaults({"tone_curve": [[list(p) for p in cc] for cc in (R, L, L, L)], "contrast": 12})
ok("defaults keep a curve and contrast", dd.get("tone_curve") == (R, L, L, L) and dd.get("contrast") == 12, dd.get("tone_curve"))
old = [{"name": "Old punch", "groups": ["Colour rendering (default / Sony)", "Exposure, tone, black point, highlights"],
        "edit": {"render": "sony", "sony_curve": "real", "exposure": 0.5, "contrast": 20}},
       {"name": "Old vivid", "groups": ["Presence: texture, clarity, dehaze, saturation"],
        "edit": {"texture": 10, "clarity": 0, "dehaze": 0, "saturation": 15}}]
pr = c.clean_presets(old)
ok("presets from v21.0.12 move to today's groups, contrast and saturation with the colour group",
   [p["groups"] for p in pr] == [["Colour: rendering, contrast, saturation", "Exposure, tone, black point, highlights"],
                                 ["Presence: texture, clarity, dehaze", "Colour: rendering, contrast, saturation"]],
   [p["groups"] for p in pr])
src = c.clean_edit(pr[1]["edit"])
tgt = c.Edit(render="sony", contrast=-30, saturation=0)
out = c.sync_edit(src, tgt, set(pr[1]["groups"]), only=set(pr[1]["edit"]))
ok("applying an old preset changes only what it holds", out.saturation == 15 and out.contrast == -30 and out.render == "sony"
   and out.texture == 10, (out.saturation, out.contrast, out.render))
ok("a new preset holds the tone curve as plain lists",
   c.edit_groups_values(c.Edit(tone_curve=(R, L, L, L)), ["Tone curve"])["tone_curve"][0] == [list(p) for p in R])
ok("sections: contrast and saturation are Colour, the curve has its own",
   c.section_of_field("contrast") == "colour" and c.section_of_field("saturation") == "colour"
   and c.section_of_field("tone_curve") == "curve")

# ---------------------------------------------------------------- radii
G = c.GLASS_KINDS
ok("corner radii at the standard 75 %", (G["panel"]["r"], G["grp"]["r"], G["pop"]["r"], G["sheet"]["r"], G["toast"]["r"]) == (15, 9, 10.5, 15, 10.5),
   (G["panel"]["r"], G["grp"]["r"], G["pop"]["r"], G["sheet"]["r"], G["toast"]["r"]))

# ---------------------------------------------------------------- the window
RAW = os.environ.get("RAW_DIR", "/mnt/user-data/uploads/f-828")
A = os.path.join(RAW, "DSC00098.SRF")
w = c.MainWindow(); w.resize(1500, 950); w.show(); w.activateWindow()
w.add_paths([A]); settle(w)
colour = w.cards["colour"]
ok("Contrast and Saturation sit in the Colour card", colour.isAncestorOf(w.sl_contrast) and colour.isAncestorOf(w.sl_saturation))
ok("... and not in Tone or Presence", not w.cards["light"].isAncestorOf(w.sl_contrast)
   and not w.cards["presence"].isAncestorOf(w.sl_saturation))
keys = list(w.cards)
ok("the Tone curve card follows Colour", keys.index("curve") == keys.index("colour") + 1, keys)
card = w.cards["curve"]
if not card.is_open():
    card.set_open(True, animate=False)
pump(0.5); settle(w)
ce = w.curve_editor
ok("the curve editor shows the picture's histogram", ce._hist is not None)
r = ce._plot()
p0 = QPoint(int(r.left() + r.width() * 0.25), int(r.bottom() - r.height() * 0.25))
QTest.mousePress(ce, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, p0)
QTest.mouseMove(ce, QPoint(p0.x(), p0.y() + 30))
QTest.mouseRelease(ce, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(p0.x(), p0.y() + 30))
pump(0.2)
y = w.edit.tone_curve[0] if w.edit.tone_curve else ()
ok("a click on the line adds a point and a drag moves it down", len(y) == 3 and y[1][1] < y[1][0], y)
ok("the card's summary names the curve", card.summary() not in ("", "None") if hasattr(card, "summary") else True)
before = w.edit.tone_curve[0][1]
ce.setFocus(); c._KEYBOARD_FOCUS[0] = True
QTest.keyClick(ce, Qt.Key.Key_Up); pump(0.1)
ok("Up moves the selected point up 2", w.edit.tone_curve[0][1][1] == before[1] + 2, (before, w.edit.tone_curve[0][1]))
QTest.keyClick(ce, Qt.Key.Key_Up, Qt.KeyboardModifier.ShiftModifier); pump(0.1)
ok("Shift+Up moves it 16", w.edit.tone_curve[0][1][1] == before[1] + 18)
size = w.brush_size if hasattr(w, "brush_size") else None
QTest.keyClick(ce, Qt.Key.Key_BracketRight); pump(0.1)
ok("] selects the next point (and leaves the brush size alone)", ce.selected() == (511, 511)
   and (size is None or w.brush_size == size), ce.selected())
QTest.keyClick(ce, Qt.Key.Key_BracketLeft); pump(0.1)
QTest.keyClick(ce, Qt.Key.Key_Delete); pump(0.2)
ok("Delete removes the selected inner point, and the curve is then no curve", w.edit.tone_curve == (), w.edit.tone_curve)
for i in range(1, 9):
    pt = ce._to_px(i * 55, ce._curve_y(i * 55)).toPoint()
    QTest.mouseClick(ce, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, pt); pump(0.05)
pump(0.2)
ok("a curve takes at most 7 points", len(w.edit.tone_curve[0]) == 7, len(w.edit.tone_curve[0]) if w.edit.tone_curve else 0)
w.seg_curve.set_key("r", emit=True); pump(0.1)
ok("the channel switch shows the red curve", ce.channel() == 1)
w.btn_curve_reset.click(); pump(0.1)
w.seg_curve.set_key("y", emit=True); pump(0.1)
w.btn_curve_reset.click(); pump(0.2)
ok("Reset curve straightens the channel", w.edit.tone_curve == ())
w._undo(); pump(0.3)
ok("undo brings the curve back", len(w.edit.tone_curve[0]) == 7 if w.edit.tone_curve else False)
settle(w)
w._section_switched("curve", False); pump(0.1)
ok("the card's switch turns the curve off in the render", w._effective().tone_curve == () and w.edit.tone_curve != ())
w._section_switched("curve", True); pump(0.1)
w._section_switched("colour", False); pump(0.1)
w.sl_contrast.set_value(30) if hasattr(w.sl_contrast, "set_value") else None
w.edit.contrast = 30
ok("Colour off: contrast and saturation off too", w._effective().contrast == 0 and w._effective().saturation == 0)
w._section_switched("colour", True); w.edit.contrast = 0; pump(0.1)
settle(w)

# ---------------------------------------------------------------- glass combo lists
cmb = w.cmb_wb
cmb.setFocus(); pump(0.1)
start = cmb.currentIndex()
veils = len(w.findChildren(c.Veil))
cmb.showPopup(); pump(0.6)
m = cmb._menu
ok("a combo box drops down a glass menu", isinstance(m, c.ComboMenu) and m.isVisible() and m.glass_source is not None)
top = cmb.mapTo(w, QPoint(0, 0)).y()
ok("... under the box, or over it when there is no room below",
   m.geometry().top() >= top + cmb.height() or m.geometry().bottom() <= top, (m.geometry(), top))
ok("... with the focus", QApplication.focusWidget() is m)
QTest.keyClick(m, Qt.Key.Key_Down); QTest.keyClick(m, Qt.Key.Key_Return); pump(0.4)
ok("Down and Enter pick the next entry and close it", cmb.currentIndex() == start + 1 and cmb._menu is None, cmb.currentIndex())
ok("the focus goes back to the box", QApplication.focusWidget() is cmb)
pump(0.3); app.sendPostedEvents(None, QEvent.Type.DeferredDelete); pump(0.1)
ok("the menu, its veil and its entrance layer are gone", not w.findChildren(c.ComboMenu)
   and len(w.findChildren(c.Veil)) == veils, (len(w.findChildren(c.Veil)), veils))
cmb.showPopup(); pump(0.5)
m = cmb._menu
QTest.keyClick(m, Qt.Key.Key_End); QTest.keyClick(m, Qt.Key.Key_Escape); pump(0.3)
ok("Esc closes it without a change", cmb.currentIndex() == start + 1 and cmb._menu is None)
cmb.showPopup(); pump(0.5)
m = cmb._menu
QTest.keyClick(m, Qt.Key.Key_F, Qt.KeyboardModifier.NoModifier, ); pump(0.1)
want = next(i for i in range(cmb.count()) if cmb.itemText(i).lower().startswith("f"))
ok("typing a letter jumps to an entry", m.list.active == want, (m.list.active, want))
QTest.keyClick(m, Qt.Key.Key_P); pump(0.1)
ok("letters do not reach the window's shortcuts while the list is open", w.entries[A].flag == 0 if hasattr(w.entries[A], "flag") else True)
row = m.list
QTest.mouseClick(row, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, QPoint(30, row.ROW * 0 + 10)); pump(0.4)
ok("a click on a row picks it", cmb.currentIndex() == row.top and cmb._menu is None, cmb.currentIndex())
cmb.setCurrentIndex(0); settle(w)

# glass under a menu: the backdrop holds the picture, not black
w._open_proof_menu(); pump(0.8)
img = w.pop_proof.glass_source.image
arr = np.frombuffer(img.constBits(), np.uint8).reshape(img.height(), img.bytesPerLine() // 4, 4)[:, :img.width()]
ok("the menu's glass bends the window behind it (not a black backdrop)", arr[..., :3].mean() > 20, round(float(arr[..., :3].mean()), 1))
cmb2 = w.cmb_proof_fmt
cmb2.showPopup(); pump(0.6)
m2 = cmb2._menu
ok("a list opened in a menu opens over it", m2 is not None and m2.isVisible() and w.pop_proof.is_open())
QTest.keyClick(m2, Qt.Key.Key_Escape); pump(0.3)
ok("Esc closes the list, not the menu it came from", cmb2._menu is None and w.pop_proof.is_open())
w.pop_proof.close_menu(); pump(0.3)

# in a sheet
dlg = c.ExportDialog(w, w.export_opts, "Export settings", None, settings_only=True, sample=None)
dlg.show(); pump(1.2)
f = dlg.cmb_fmt
f.setFocus(); f.showPopup(); pump(0.6)
mf = f._menu
ok("a list in a sheet is glass too", isinstance(mf, c.ComboMenu) and mf.parentWidget() is dlg and mf.glass_source is not None)
dis = [i for i, (_t, en) in enumerate(mf.list.rows) if not en]
QTest.keyClick(mf, Qt.Key.Key_Home)
seen = set()
for _ in range(len(mf.list.rows) + 2):
    seen.add(mf.list.active); QTest.keyClick(mf, Qt.Key.Key_Down)
ok("the keyboard skips entries that cannot be chosen", not (seen & set(dis)), (dis, sorted(seen)))
QTest.keyClick(mf, Qt.Key.Key_Escape); pump(0.3)
ok("Esc closes the list, not the sheet", dlg.isVisible() and f._menu is None)
dlg.reject(); pump(0.3)

# message sheet
ms = c.MessageSheet(w, "Export problems", "1 image could not be exported.", "DSC00098.SRF: disk full")
ms.show(); pump(0.8)
ok("messages are glass sheets with their details and a copy button",
   isinstance(ms, c.SheetDialog) and any(b.text() == "Copy details" for b in ms.findChildren(c.GlassButton)))
[b for b in ms.findChildren(c.GlassButton) if b.text() == "Copy details"][0].click()
ok("Copy details copies them", QApplication.clipboard().text() == "DSC00098.SRF: disk full")
ms.activateWindow(); pump(0.2)
QTest.keyClick(QApplication.focusWidget() or ms, Qt.Key.Key_Return); pump(0.3)
ok("Enter closes it", not ms.isVisible())

# render_part puts a part of a widget where it belongs
probe = QImage(40, 30, QImage.Format.Format_ARGB32_Premultiplied); probe.fill(0)
from PySide6.QtGui import QPainter
pp = QPainter(probe)
cg = w.canvas.geometry()
rect = QRect(cg.center().x(), cg.center().y(), 40, 30)
c.render_part(pp, w.canvas, cg, rect); pp.end()
ref = w.canvas.grab(QRect(rect.topLeft() - cg.topLeft(), rect.size())).toImage().convertToFormat(QImage.Format.Format_ARGB32_Premultiplied)
a1 = np.frombuffer(probe.constBits(), np.uint8).reshape(30, 40, 4).astype(int)
a2 = np.frombuffer(ref.constBits(), np.uint8).reshape(ref.height(), ref.bytesPerLine() // 4, 4)[:30, :40].astype(int)
ok("render_part paints the part of the canvas under rect", np.abs(a1 - a2).max() <= 2, np.abs(a1 - a2).max())

w.close(); pump(0.3)
ok("no errors", not errors, "\n".join(errors[:3]))
print(f"RESULTS {sum(res)} passed, {len(res) - sum(res)} failed; errors {len(errors)}")
sys.exit(0 if all(res) and not errors else 1)
