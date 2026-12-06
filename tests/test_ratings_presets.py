"""v21.0.10: ratings, pick / reject flags, the library's Show and Sort choices, copy and paste
settings, develop presets, export file name templates and the taskbar progress (a no-op off
Windows). Needs DSC00067.SRF, DSC00098.SRF and DSC00687.SRF (set RAW_DIR).

    RAW_DIR=path\\to\\raws python tests/test_ratings_presets.py
"""
import os, sys, time, json, shutil, importlib.util, traceback, tempfile, datetime
os.environ["QT_QPA_PLATFORM"] = "offscreen"
SCR = os.path.join(tempfile.gettempdir(), "f828_ratings_test")
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
os.environ["F828_DATA_DIR"] = os.path.join(SCR, "data")
os.environ["XDG_CONFIG_HOME"] = os.path.join(SCR, "config")          # QSettings of this run only (Linux)
SRC = os.environ.get("SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f828_converter.py"))
spec = importlib.util.spec_from_file_location("c", SRC); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings, Qt, QPoint, QEvent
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
def settle(w, limit=40):
    end = time.time() + limit
    while time.time() < end:
        pump(0.2)
        if (not w._waiting and w._shown_gen == w._gen and w.preview_worker.idle() and w.draft_worker.idle()
                and not w._draft_busy and w.thumb_worker.idle()):
            break
    pump(0.3)
def order(w):
    return [os.path.basename(w.list.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(w.list.count())]
def shown(w):
    return [os.path.basename(w.list.item(i).data(Qt.ItemDataRole.UserRole)) for i in range(w.list.count())
            if not w.list.item(i).isHidden()]

RAW = os.environ.get("RAW_DIR", "/mnt/user-data/uploads/f-828")
# a copy of DSC00098 named to sort first by name but last by date (its EXIF dates moved to 2027)
LIB = os.path.join(SCR, "raws"); os.makedirs(LIB)
for n in ("DSC00067.SRF", "DSC00687.SRF"):
    shutil.copy(os.path.join(RAW, n), LIB)
raw = open(os.path.join(RAW, "DSC00098.SRF"), "rb").read()
old_date = b"2026:07:09 16:26:55"
ok("test copy: the date string is in the file", raw.count(old_date) >= 2, raw.count(old_date))
open(os.path.join(LIB, "AAA.SRF"), "wb").write(raw.replace(old_date, b"2027:01:01 09:00:00"))
A, B, C = (os.path.join(LIB, n) for n in ("AAA.SRF", "DSC00067.SRF", "DSC00687.SRF"))
ok("capture_time reads EXIF", c.capture_time(A) == datetime.datetime(2027, 1, 1, 9, 0, 0), c.capture_time(A))

w = c.MainWindow(); w.resize(1500, 930); w.show(); w.activateWindow()
w.add_paths([LIB]); settle(w)
ok("library sorted by name", order(w) == ["AAA.SRF", "DSC00067.SRF", "DSC00687.SRF"], order(w))
ok("dates arrive from the thumbnail thread", all(w.entries[p].taken is not None for p in (A, B, C)))

# ---- ratings and flags from the keyboard
w.list.setCurrentItem(w.items[B]); settle(w)
w.canvas.setFocus(); pump(0.1)
QTest.keyClick(w.canvas, Qt.Key.Key_3); pump(0.1)
ok("key 3 rates the open image", w.entries[B].rating == 3, w.entries[B].rating)
QTest.keyClick(w.canvas, Qt.Key.Key_P); pump(0.1)
ok("P picks it", w.entries[B].flag == 1)
ok("the top bar shows its marks", w.mark_view.isVisible() and (w.mark_view.rating, w.mark_view.flag) == (3, 1))
QTest.keyClick(w.canvas, Qt.Key.Key_X); pump(0.1)
QTest.keyClick(w.canvas, Qt.Key.Key_U); pump(0.1)
ok("X rejects, U clears", w.entries[B].flag == 0)
w._set_rating(5, [C]); w._set_flag(1, [C]); w._set_flag(-1, [A])
QTest.keyClick(w.canvas, Qt.Key.Key_Z); pump(0.3)
ok("Z goes to 100 %", w.btn_100.isChecked())
QTest.keyClick(w.canvas, Qt.Key.Key_Z); pump(0.3)
ok("and back to fit", w.btn_fit.isChecked() and not w.btn_100.isChecked())
# typing a digit into a slider's value box is not a rating
w.sl_exp.spin.setFocus(); pump(0.05)
QTest.keyClick(w.sl_exp.spin, Qt.Key.Key_1); pump(0.1)
ok("digits typed into a value box do not rate", w.entries[B].rating == 3)
w.canvas.setFocus()

# ---- several highlighted images take one rating
w.list.clearSelection()
for p in (A, C):
    w.items[p].setSelected(True)
w.items[B].setSelected(True)
w._set_rating(2); pump(0.1)
ok("a rating goes to every highlighted image", [w.entries[p].rating for p in (A, B, C)] == [2, 2, 2])
w._set_rating(5, [C]); w._set_rating(3, [B]); w._set_rating(0, [A])
w.list.clearSelection(); w.items[B].setSelected(True)

# ---- clicking a star in a row
d = w.list.itemDelegate()
rect = w.list.visualItemRect(w.items[A])
stars, flag = d._mark_rects(rect)
# v21.0.14: a click on another image's marks only opens it; the open image's row takes ratings
QTest.mouseClick(w.list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, stars[3].center().toPoint())
pump(0.1); settle(w)
ok("a click on another image's stars opens it, without rating it", w.current == A and w.entries[A].rating == 0)
rect = w.list.visualItemRect(w.items[A])
stars, flag = d._mark_rects(rect)
QTest.mouseClick(w.list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, stars[3].center().toPoint())
pump(0.1)
ok("clicking the 4th star rates 4", w.entries[A].rating == 4, w.entries[A].rating)
QTest.mouseClick(w.list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, stars[3].center().toPoint())
pump(0.1)
ok("clicking it again clears", w.entries[A].rating == 0)
QTest.mouseClick(w.list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, flag.center().toPoint())
pump(0.1)
ok("clicking a rejected image's flag clears it", w.entries[A].flag == 0)
QTest.mouseClick(w.list.viewport(), Qt.MouseButton.LeftButton, Qt.KeyboardModifier.NoModifier, flag.center().toPoint())
ok("and clicking again picks it", w.entries[A].flag == 1)
ok("clicks on the open image's marks keep it open", w.current == A)
w._set_flag(-1, [A])
w.list.clearSelection(); w.list.setCurrentItem(w.items[B]); settle(w)
w.grab().save(os.path.join(SCR, "library.png"))

# ---- Show and Sort
w.cmb_show.setCurrentIndex(w.cmb_show.findData("picks")); pump(0.1)
ok("Show picks", shown(w) == ["DSC00687.SRF"], shown(w))
ok("count says how many are shown", w.lbl_count.text() == "1 of 3 shown", w.lbl_count.text())
w.cmb_show.setCurrentIndex(w.cmb_show.findData("unrejected")); pump(0.1)
ok("Show not rejected", shown(w) == ["DSC00067.SRF", "DSC00687.SRF"], shown(w))
w.cmb_show.setCurrentIndex(w.cmb_show.findData("r4")); pump(0.1)
ok("Show 4 stars and up", shown(w) == ["DSC00687.SRF"], shown(w))
w.edit_filter.setText("067"); pump(0.1)
ok("with a name filter too: nothing, and it says why",
   shown(w) == [] and "4 stars and up" in w.lbl_empty_lib.text() and w.lbl_empty_lib.isVisible(), w.lbl_empty_lib.text())
w.edit_filter.setText(""); w.cmb_show.setCurrentIndex(0); pump(0.1)
w.cmb_sort.setCurrentIndex(w.cmb_sort.findData("date")); pump(0.1)
ok("sort by date taken", order(w) == ["DSC00067.SRF", "DSC00687.SRF", "AAA.SRF"], order(w))
w.btn_sort_dir.click(); pump(0.1)
ok("reversed", order(w) == ["AAA.SRF", "DSC00687.SRF", "DSC00067.SRF"], order(w))
w.btn_sort_dir.click()
w.cmb_sort.setCurrentIndex(w.cmb_sort.findData("rating")); pump(0.1)
ok("sort by rating, best first", order(w) == ["DSC00687.SRF", "DSC00067.SRF", "AAA.SRF"], order(w))
w.cmb_sort.setCurrentIndex(w.cmb_sort.findData("flag")); pump(0.1)
ok("sort by flag: picks, unflagged, rejects", order(w) == ["DSC00687.SRF", "DSC00067.SRF", "AAA.SRF"], order(w))
ok("sorting keeps the open image", w.current == B and w.list.currentItem() is w.items[B])
w._set_rating(1, [C]); w.cmb_sort.setCurrentIndex(w.cmb_sort.findData("rating")); pump(0.1)
w._set_rating(5, [A]); pump(0.1)
ok("a new rating re-sorts", order(w)[0] == "AAA.SRF", order(w))
w._set_rating(5, [C]); w._set_rating(0, [A])

# filmstrip badges
w._set_lib_open(False); pump(0.6)
ok("filmstrip entries carry the marks", any(e[4] == 5 and e[5] == 1 for e in w.rail.entries) and
   any(e[5] == -1 for e in w.rail.entries), [e[2:] for e in w.rail.entries])
w.grab().save(os.path.join(SCR, "filmstrip.png"))
w._set_lib_open(True); pump(0.6)
w.cmb_sort.setCurrentIndex(0)

# ---- copy and paste
c.GroupsDialog.exec = lambda self: 1                 # accept the sheets with their first choices
w.list.setCurrentItem(w.items[B]); settle(w)
w.sl_exp.set_value(0.8); w.sl_exp.changed.emit(0.8); settle(w)
w._section_switched("presence", False)
w._copy_settings()
ok("copy remembers the open image's settings", w._copied is not None and abs(w._copied[0].exposure - 0.8) < 1e-9
   and w._copied[2] == "DSC00067.SRF")
w.list.setCurrentItem(w.items[C]); settle(w)
w.entries[C].off.add("light")
w._paste_settings(); settle(w)
ok("paste changes the open image and switches the section on",
   abs(w.edit.exposure - 0.8) < 1e-9 and "light" not in w.entries[C].off and w.entries[C].edited)
ok("the paste is one undo step", w.btn_undo.isEnabled())
w._undo(); settle(w)
ok("undo takes it back", abs(w.edit.exposure) < 1e-9, w.edit.exposure)
w.list.clearSelection()
for p in (A, C):
    w.items[p].setSelected(True)
w._paste_settings(); settle(w)
ok("paste onto two highlighted images", abs(w.entries[A].edit.exposure - 0.8) < 1e-9 and
   abs(w.entries[C].edit.exposure - 0.8) < 1e-9 and w.entries[A].edited)
ok("crop is not copied by default", tuple(w.entries[A].edit.crop) == (0.0, 0.0, 1.0, 1.0))

# ---- presets
w.list.clearSelection(); w.list.setCurrentItem(w.items[B]); settle(w)
w.sl_contrast.set_value(30); w.sl_contrast.changed.emit(30); settle(w)
orig_name = c.GroupsDialog.name
c.GroupsDialog.name = lambda self: "Punchy"
w._save_preset()
ok("save a preset", len(w.presets) == 1 and w.presets[0]["name"] == "Punchy" and w.presets[0]["edit"]["contrast"] == 30
   and "Crop, rotation, straighten" not in w.presets[0]["groups"], w.presets)
w._save_preset()
ok("the same name replaces it", len(w.presets) == 1)
c.GroupsDialog.name = orig_name
stored = json.loads(QSettings("F828Converter", "F828Converter").value("develop_presets_v21"))
ok("presets are stored", stored and stored[0]["name"] == "Punchy")
w.list.setCurrentItem(w.items[A]); settle(w)
w._open_presets_menu(); pump(0.6)
ok("the menu lists the preset", any(isinstance(b, c.GlassButton) and b.text() == "Punchy"
                                    for b in w.preset_rows.findChildren(c.GlassButton)))
w.grab().save(os.path.join(SCR, "presets.png"))
w._apply_preset(0); settle(w)
ok("apply the preset to the open image", w.edit.contrast == 30 and abs(w.edit.exposure - 0.8) < 1e-9
   and not w.pop_presets.isVisible())
w._delete_preset(0)
ok("delete", w.presets == [])
undo = [b for b in w.toast._buttons if b.text() == "Undo"]
undo[0].click() if undo else None
ok("and undo the delete", len(w.presets) == 1)

# ---- ratings and edits are kept between sessions
w._set_rating(4, [B]); w._set_flag(1, [B]); w._set_flag(-1, [A]); w._set_rating(0, [C]); w._set_flag(0, [C])
pump(1.2)
w.close(); pump(0.5)
data = json.load(open(os.path.join(SCR, "data", "edits.json")))["images"]
rb = data[os.path.normcase(os.path.abspath(B))]
ok("rating and flag stored", rb.get("rating") == 4 and rb.get("flag") == 1 and "edit" in rb)
QSettings("F828Converter", "F828Converter").setValue("library_view_v21", json.dumps({"show": "all", "sort": "name"}))
w = c.MainWindow(); w.resize(1500, 930); w.show()
w.add_paths([LIB]); settle(w)
ok("marks come back", (w.entries[B].rating, w.entries[B].flag, w.entries[A].flag) == (4, 1, -1)
   and w.entries[A].edited)
# a rating alone keeps no edit; clearing it drops the record
w._set_rating(2, [C]); w._set_flag(0, [C]); w.entries[C].edited = False; w._save_edits()
rc = json.load(open(os.path.join(SCR, "data", "edits.json")))["images"].get(os.path.normcase(os.path.abspath(C)), {})
w2 = c.EditStore(os.path.join(SCR, "data", "edits.json"))
ok("a rated, unedited image is stored without edits", rc.get("rating") == 2 and "edit" not in rc and
   w2.lookup(C) is None)
w._set_rating(0, [C]); w._save_edits()
data = json.load(open(os.path.join(SCR, "data", "edits.json")))["images"]
ok("cleared: its record goes", os.path.normcase(os.path.abspath(C)) not in data)
w.close(); pump(0.3)

# ---- export file names
o = c.ExportOptions(); o.fmt = "jpeg"; o.name_template = "{date}_{num}_{name}"
ok("template tokens", c.export_stem(A, o, 7) == "2027-01-01_007_AAA", c.export_stem(A, o, 7))
o.name_template = 'a<b>:c|{time}?'
ok("characters Windows cannot use are replaced", c.export_stem(A, o, 1) == "a-b--c-09-00-00-", c.export_stem(A, o, 1))
o.name_template = "{folder}/{unknown}"
ok("unknown tokens stay as typed", c.export_stem(A, o, 1) == "raws-{unknown}", c.export_stem(A, o, 1))
o.name_template = " .. "
ok("an empty name falls back to the raw's", c.export_stem(A, o, 1) == "AAA")
OUT = os.path.join(SCR, "out"); os.makedirs(OUT)
o = c.ExportOptions(); o.fmt = "jpeg"; o.resolution = "half"; o.long_edge = 400; o.out_dir = OUT
o.name_template = "shoot"; o.overwrite = True
t = c.ExportThread([(B, c.Edit(), None, None), (C, c.Edit(), None, None)], o)
got = []
t.finished_all.connect(lambda d, e: got.append((d, e)))
t.start(); t.wait(120000); pump(0.3)
ok("two images under one name never replace each other", got and sorted(os.listdir(OUT)) == ["shoot.jpg", "shoot_1.jpg"],
   (os.listdir(OUT), got))
# an older version's suffix becomes part of the template
s = QSettings("F828Converter", "F828Converter")
s.setValue("export_options", json.dumps({"fmt": "jpeg", "suffix": "_edit"}))
w = c.MainWindow()
ok("an old name suffix is kept", w.export_opts.name_template == "{name}_edit" and w.export_opts.suffix == "",
   (w.export_opts.name_template, w.export_opts.suffix))
dlg = c.ExportDialog(w, w.export_opts, "Export", sample=(A, None))
ok("the dialog shows the template and an example", dlg.edit_name.text() == "{name}_edit" and
   "AAA_edit.jpg" in dlg.lbl_name.text(), dlg.lbl_name.text())
dlg.edit_name.setText("{name}")
dlg.edit_name.setCursorPosition(len("{name}"))
[b for b in dlg.findChildren(c.GlassButton) if b.text() == "Number"][0].click()
ok("token buttons add at the cursor", dlg.edit_name.text() == "{name}_{num}" and dlg.options().name_template == "{name}_{num}",
   dlg.edit_name.text())
dlg.grab().save(os.path.join(SCR, "export.png"))
dlg.reject()

# ---- taskbar progress does nothing off Windows, without errors
tb = c.TaskbarProgress(w)
tb.progress(1, 3); tb.error(); tb.clear()
ok("taskbar progress is a quiet no-op here", tb._this is None)

# ---- every listed shortcut exists
keys = {s.key().toString() for s in w.findChildren(c.QShortcut)}
listed = [k for _g, rows in c.SHORTCUTS for _l, combos in rows for k in combos]
missing = [k for k in listed if k not in keys and k not in ("1 … 5", "−", "Tab", "Shift+Tab", "Esc", "Alt", "Delete", "Arrow keys",
                                                          "Shift+Arrow keys")]
ok("every shortcut in the list is wired", not missing, missing)
w.close()

ok("no errors", not errors, "\n".join(errors[:3]))
print(f"RESULTS {sum(res)} passed, {len(res) - sum(res)} failed; errors {len(errors)}")
