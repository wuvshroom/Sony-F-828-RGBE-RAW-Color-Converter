"""v21.0.14: library clicks never rate by accident, the ratings switches, the corner radius
setting, and flicking the scope into a corner with its momentum settings. Needs
DSC00098.SRF and DSC00067.SRF (set RAW_DIR).

    RAW_DIR=path\\to\\raws python tests/test_ratings_corners_flick.py
"""
import os, sys, time, json, shutil, importlib.util, traceback, tempfile
os.environ["QT_QPA_PLATFORM"] = "offscreen"
SCR = os.path.join(tempfile.gettempdir(), "f828_flick_test")
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
os.environ["F828_DATA_DIR"] = os.path.join(SCR, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(SCR, "config")
SRC = os.environ.get("SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f828_converter.py"))
spec = importlib.util.spec_from_file_location("c", SRC); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt, QPoint, QPointF, QRectF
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

# ---------------------------------------------------------------- pure parts
area = QRectF(0, 0, 1000, 800)
corners = {"tl": QPointF(150, 100), "tr": QPointF(850, 100), "bl": QPointF(150, 700), "br": QPointF(850, 700)}
here = QPointF(250, 160)                           # just out of the top left corner
ok("a slow release goes to the nearest corner", c.flick_target(here, (80, 60), corners, area) == "tl")
ok("a flick goes to the corner most nearly in its direction", c.flick_target(here, (1400, 1000), corners, area) == "br"
   and c.flick_target(here, (1400, 300), corners, area) == "tr" and c.flick_target(here, (100, 1500), corners, area) == "bl")
ok("momentum 0 or flick off: nearest corner", c.flick_target(here, (1400, 1000), corners, area, 0) == "tl"
   and c.flick_target(here, (1400, 1000), corners, area, 100, flick=False) == "tl")
ok("more momentum, a gentler flick counts", c.flick_target(here, (400, 0), corners, area, 100) == "tr"
   and c.flick_target(here, (400, 0), corners, area, 30) == "tl")
ok("a flick back into its own corner stays there", c.flick_target(here, (-1500, -900), corners, area) == "tl")
vx, vy = c.glide_velocity((3000, 500), QPointF(150, 100), QPointF(850, 100), 440.0)
ok("the glide carries the flick's speed toward the corner, no sideways drift", 2500 < vx <= 3000 and vy == 0, (vx, vy))
vx, vy = c.glide_velocity((9000, 0), QPointF(750, 100), QPointF(850, 100), 440.0)
ok("... but no faster than it can stop in (no shooting past a near corner)", vx <= 0.9 * 440 ** 0.5 * 100 + 1e-6, vx)
k, d = c.scope_spring(50, 0)
ok("glide 50, no bounce: the calm glide it had (k 440, critically damped)", abs(k - 440) < 1e-6 and abs(d - 2 * 440 ** 0.5) < 1e-6)
k2, d2 = c.scope_spring(100, 100)
ok("faster glide is stiffer, bounce lowers the damping", k2 > k and d2 < 2 * k2 ** 0.5 * 0.2)
c.APPEARANCE["corners"] = 75; c.apply_corners()
ok("standard corners are 75 % of the original radii", c.GLASS_KINDS["panel"]["r"] == 15.0 and c.GLASS_KINDS["pop"]["r"] == 10.5
   and c.rad(8.0) == 6.0, (c.GLASS_KINDS["panel"]["r"], c.GLASS_KINDS["pop"]["r"]))

# ---------------------------------------------------------------- the window
RAW = os.environ.get("RAW_DIR", "/mnt/user-data/uploads/f-828")
A, B = os.path.join(RAW, "DSC00098.SRF"), os.path.join(RAW, "DSC00067.SRF")
w = c.MainWindow(); w.resize(1500, 950); w.show(); w.activateWindow()
w.add_paths([A, B]); settle(w)
lst = w.list
def row_of(path):
    return next(i for i in range(lst.count()) if lst.item(i).data(Qt.ItemDataRole.UserRole) == path)
def star_point(path, n):
    rect = lst.visualItemRect(lst.item(row_of(path)))
    stars, flag = lst.itemDelegate()._mark_rects(rect)
    return (stars[n - 1] if n else flag).center().toPoint()
lst.setCurrentRow(row_of(A)); settle(w)
ok("A is open", w.current == A)
QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, star_point(B, 3)); pump(0.3)
settle(w)
ok("a click on another photo's stars opens it and does not rate it", w.current == B and w.entries[B].rating == 0,
   (os.path.basename(w.current), w.entries[B].rating))
QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, star_point(B, 3)); pump(0.3)
ok("a click on the open photo's stars rates it", w.entries[B].rating == 3)
QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, star_point(A, 0)); pump(0.3)
settle(w)
ok("a click on another photo's flag only opens it", w.current == A and w.entries[A].flag == 0)
QTest.mouseDClick(lst.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, star_point(B, 5)); pump(0.3)
settle(w)
ok("a double-click on another photo's stars does not rate it", w.entries[B].rating == 3, w.entries[B].rating)
lst.setCurrentRow(row_of(A)); settle(w)

w._set_appearance(rate_clicks=False); pump(0.2)
QTest.mouseClick(lst.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, star_point(A, 4)); pump(0.3)
ok("Rate by clicking the stars off: clicks never rate", w.entries[A].rating == 0)
QTest.keyClick(w.canvas, Qt.Key.Key_4); pump(0.2)
ok("... the keys still do", w.entries[A].rating == 4)
w._set_appearance(rate_clicks=True)

show_items = [w.cmb_show.itemData(i) for i in range(w.cmb_show.count())]
w.cmb_show.setCurrentIndex(w.cmb_show.findData("r3")); pump(0.3)
ok("Show 3 stars and up", w.lib_show == "r3" and sum(not lst.item(i).isHidden() for i in range(lst.count())) == 2)
w._set_appearance(ratings=False); pump(0.3)
ok("Ratings and flags off: the rating entries leave Show and Sort", w.cmb_show.count() < len(show_items)
   and w.cmb_show.findData("picks") < 0 and w.cmb_sort.findData("rating") < 0 and w.lib_show == "all")
ok("... every photo shows again", all(not lst.item(i).isHidden() for i in range(lst.count())))
ok("... the marks are hidden everywhere", w._marks(A)[:2] == (0, 0) and not w.mark_view.isVisible())
QTest.keyClick(w.canvas, Qt.Key.Key_2); QTest.keyClick(w.canvas, Qt.Key.Key_X); pump(0.2)
ok("... the keys do nothing, and nothing is lost", w.entries[A].rating == 4 and w.entries[A].flag == 0)
ok("... and Rate by clicking is greyed out", not w.app_switches["rate_clicks"].isEnabled())
w._set_appearance(ratings=True); pump(0.3)
ok("on again: the remembered Show choice comes back", w.lib_show == "r3" and w._marks(A)[0] == 4, w.lib_show)
w.cmb_show.setCurrentIndex(w.cmb_show.findData("all")); pump(0.2)

# corner radius
w._set_appearance(corners=100); pump(0.4)
ok("Corner radius 100 %: the original radii", c.GLASS_KINDS["panel"]["r"] == 20.0 and w.cards["colour"].radius == 12.0)
w._set_appearance(corners=0); pump(0.4)
ok("0 %: square corners, and the glass still draws", c.GLASS_KINDS["panel"]["r"] == 0.0 and not errors)
w.grab(); pump(0.2)
w._set_appearance(corners=75); pump(0.5)
ok("the text fields follow once the slider rests", "border-radius: 6px" in app.styleSheet())
w._reset_appearance(); pump(0.3); w.pop_appearance.close_menu(); pump(0.2)
ok("Reset appearance keeps the ratings switches", c.APPEARANCE["ratings"] and c.APPEARANCE["corners"] == 75)

# flicking the scope
hud = w.hud
if not hud.isVisible():
    w._toggle_scope() if hasattr(w, "_toggle_scope") else hud.appear()
pump(0.6)
hud.opts["corner"] = "tl"; hud.move_to_corner(animate=False); pump(0.2)
def drag(steps, dx, dy, dt, rest=0.0):
    """Press in the middle of the scope, move the pointer by (dx, dy) per step (screen
    coordinates: the scope moves under it), wait `rest`, let go."""
    g0 = hud.mapToGlobal(hud.rect().center())
    QTest.mousePress(hud, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, hud.rect().center())
    for i in range(1, steps + 1):
        QTest.mouseMove(hud, hud.mapFromGlobal(g0 + QPoint(dx * i, dy * i))); time.sleep(dt); app.processEvents()
    time.sleep(rest)
    QTest.mouseRelease(hud, Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier,
                       hud.mapFromGlobal(g0 + QPoint(dx * steps, dy * steps)))
drag(6, 14, 9, 0.008)
vx, vy = hud._x.v, hud._y.v
ok("a quick short flick down-right sends it to the bottom right", hud.opts["corner"] == "br", hud.opts["corner"])
ok("... and it keeps moving toward that corner", vx > 300 and vy > 200, (round(vx), round(vy)))
pump(1.5)
target = w._hud_pos("br")
ok("... and settles there", abs(hud.x() - target.x()) <= 1 and abs(hud.y() - target.y()) <= 1, (hud.pos(), target))
drag(6, -14, 0, 0.008, rest=0.12)               # it comes to rest before letting go
ok("a drag that stops before letting go just takes the nearest corner", hud.opts["corner"] == "br", hud.opts["corner"])
pump(1.2)
w._open_scope_menu(); pump(0.6)
ok("the scope menu has the momentum settings", all(x.isVisible() for x in (w.sw_scope_flick, w.sl_scope_momentum,
                                                                          w.sl_scope_glide, w.sl_scope_bounce)))
w.sl_scope_bounce.set_value(60); w.sl_scope_bounce.changed.emit(60.0); pump(0.1)
w.sw_scope_flick.setChecked(False); pump(0.1)
ok("settings reach the scope and are kept", hud.opts["bounce"] == 60 and hud.opts["flick"] is False
   and json.loads(w.settings.value("scope_v21"))["bounce"] == 60 and hud._x.c < 2 * hud._x.k ** 0.5)
ok("Momentum greys out with Flick off", not w.sl_scope_momentum.isEnabled())
w.pop_scope.close_menu(); pump(0.3)

w.close(); pump(0.3)
ok("no errors", not errors, "\n".join(errors[:3]))
print(f"RESULTS {sum(res)} passed, {len(res) - sum(res)} failed; errors {len(errors)}")
sys.exit(0 if all(res) and not errors else 1)
