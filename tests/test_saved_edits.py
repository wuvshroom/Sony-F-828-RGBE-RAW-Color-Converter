"""v21.0.9: each image's edits survive closing the app. Needs DSC00098.SRF and DSC00687.SRF (set RAW_DIR).

    RAW_DIR=path\\to\\raws python tests/test_saved_edits.py
"""
import os, sys, time, json, shutil, importlib.util, traceback
os.environ["QT_QPA_PLATFORM"] = "offscreen"
import tempfile
SCR = os.path.join(tempfile.gettempdir(), "f828_saved_edits_test")
shutil.rmtree(SCR, ignore_errors=True); os.makedirs(SCR)
os.environ["F828_DATA_DIR"] = os.path.join(SCR, "data")
SRC = os.environ.get("SRC", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "f828_converter.py"))
spec = importlib.util.spec_from_file_location("c", SRC); c = importlib.util.module_from_spec(spec); spec.loader.exec_module(c)
import numpy as np
from PySide6.QtWidgets import QApplication
from PySide6.QtCore import QSettings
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
        if not w._waiting and w._shown_gen == w._gen and w.preview_worker.idle() and w.draft_worker.idle() and not w._draft_busy: break
    pump(0.3)
RAW = os.environ.get("RAW_DIR", "/mnt/user-data/uploads/f-828")
A = os.path.join(RAW, "DSC00098.SRF"); B = os.path.join(RAW, "DSC00687.SRF")
store = os.path.join(SCR, "data", "edits.json")

# ---- session 1: edit A, leave B alone
w = c.MainWindow(); w.resize(1500, 930); w.show()
w.add_paths([A, B]); settle(w)
ok("A opens", w.current == A)
w.sl_exp.set_value(0.7); w.sl_exp.changed.emit(0.7)
w.sl_contrast.set_value(25); w.sl_contrast.changed.emit(25)
w._section_switched("noise", False)
w.edit.crop = (0.1, 0.05, 0.9, 0.95); w._changed()
w._orient("cw") if hasattr(w, "_orient") else None
settle(w)
pump(1.2)
ok("saved after a pause in editing", os.path.exists(store))
shown1 = w._shown.copy(); eff1 = w._effective(w.entries[A], resolve=False, before=False)
edit1 = w.entries[A].edit.copy(); off1 = set(w.entries[A].off)
w.close(); pump(0.5)
data = json.load(open(store))
ok("only the edited image is stored", list(data["images"]) == [os.path.normcase(os.path.abspath(A))], list(data["images"]))
rec = data["images"][os.path.normcase(os.path.abspath(A))]
ok("record holds exposure, contrast, crop, rotation and the switched-off section",
   rec["edit"]["exposure"] == 0.7 and rec["edit"]["contrast"] == 25 and rec["edit"]["crop"] == [float(v) for v in edit1.crop]
   and tuple(edit1.crop) != (0.0, 0.0, 1.0, 1.0) and rec["off"] == ["noise"] and rec["edit"]["rot_k"] == edit1.rot_k,
   (rec["edit"]["exposure"], rec["edit"]["contrast"], rec["edit"]["crop"], edit1.crop, rec["edit"]["rot_k"], edit1.rot_k, rec["off"]))

# ---- session 2: same library comes back with the edits
QSettings("F828Converter", "F828Converter").clear()
w = c.MainWindow(); w.resize(1500, 930); w.show()
w.add_paths([A, B]); settle(w)
ea, eb = w.entries[A], w.entries[B]
ok("A comes back edited, B untouched", ea.edited and not eb.edited)
same = all(getattr(ea.edit, f) == getattr(edit1, f) for f in ("exposure", "contrast", "crop", "rot_k", "flip", "straighten", "demosaic", "render", "wb_preset"))
ok("A's settings are the same", same and ea.off == off1)
ok("A's picture is the same as before closing", w.current == A and np.array_equal(w._shown, shown1), (w._shown.shape, shown1.shape))
ok("undo starts at the restored state", ea.hpos == 0 and not w.btn_undo.isEnabled())
# reset, then sync B from A
w.sl_exp.set_value(-0.3); w.sl_exp.changed.emit(-0.3); settle(w); pump(1.2)
w.items[B].setCheckState(c.Qt.CheckState.Checked)
w.entries[B].edit = c.sync_edit(w._effective(resolve=False, before=False), w.entries[B].edit, ["Exposure, tone, black point, highlights"])
w.entries[B].edited = True; w._save_edits()
w.close(); pump(0.5)
data = json.load(open(store))
ok("a later change and a synced image are stored", data["images"][os.path.normcase(os.path.abspath(A))]["edit"]["exposure"] == -0.3
   and data["images"][os.path.normcase(os.path.abspath(B))]["edit"]["exposure"] == -0.3)

# ---- moved folder: same name, size and date elsewhere
moved = os.path.join(SCR, "moved"); os.makedirs(moved)
A2 = os.path.join(moved, os.path.basename(A)); shutil.copy2(A, A2)
QSettings("F828Converter", "F828Converter").clear()
w = c.MainWindow(); w.resize(1500, 930); w.show()
w.add_paths([A2]); settle(w)
ok("a moved copy finds its edits", w.entries[A2].edited and w.entries[A2].edit.exposure == -0.3)
w.close(); pump(0.5)
os.utime(A2, (time.time(), time.time() - 3600))   # a different file with that name: other date
QSettings("F828Converter", "F828Converter").clear()
os.remove(store + ".tmp") if os.path.exists(store + ".tmp") else None
d = json.load(open(store)); d["images"].pop(os.path.normcase(os.path.abspath(A2)), None); json.dump(d, open(store, "w"))
w = c.MainWindow(); w.resize(1500, 930); w.show()
w.add_paths([A2]); settle(w)
ok("a different file with the same name does not take them", not w.entries[A2].edited)
w.close(); pump(0.5)

# ---- records of other images are kept; a broken or unwritable file does no harm
d = json.load(open(store)); n_before = len(d["images"])
QSettings("F828Converter", "F828Converter").clear()
w = c.MainWindow(); w.show(); w.add_paths([B]); settle(w)
w.sl_exp.set_value(0.2); w.sl_exp.changed.emit(0.2); settle(w); w.close(); pump(0.5)
ok("images not in the library keep their records", len(json.load(open(store))["images"]) >= n_before)
open(store, "w").write("{ not json")
w = c.MainWindow(); w.show(); w.add_paths([A, B]); settle(w)
ok("a damaged file opens as no edits", not any(e.edited for e in w.entries.values()))
w.close(); pump(0.5)
ok("and is replaced by a good one on close", isinstance(json.load(open(store)), dict))
bad = c.clean_edit({"exposure": "x", "crop": [0.5, 0.5, 0.2, 9], "rot_k": 7, "demosaic": "nope", "contrast": 900, "flip": 1, "straighten": 99})
ok("junk values fall back to plain defaults or are clamped", bad.exposure == 0.0 and bad.crop == (0.0, 0.0, 1.0, 1.0) and bad.rot_k == 3
   and bad.contrast == 100 and bad.flip is False and bad.straighten == 20.0 and bad.demosaic in ("idc", "guided"), bad)
blocker = os.path.join(SCR, "a-file"); open(blocker, "w").write("x")
ro = os.path.join(blocker, "data")                    # a folder that cannot be made: its parent is a file
os.environ["F828_DATA_DIR"] = ro
w = c.MainWindow(); w.show(); w.add_paths([B]); settle(w)
msgs = []
orig = w._message; w._message = lambda t, *a, **k: (msgs.append(t), orig(t, *a, **k))
w.sl_exp.set_value(0.4); w.sl_exp.changed.emit(0.4); settle(w); pump(1.2)
w.sl_exp.set_value(0.5); w.sl_exp.changed.emit(0.5); settle(w); pump(1.2)
ok("an unwritable folder is said once", len([m for m in msgs if "could not be saved" in m]) == 1, msgs)
w.close(); pump(0.5)
print("RESULTS", sum(res), "passed,", len(res) - sum(res), "failed; errors", len(errors))
for e in errors: print(e)
sys.exit(0 if all(res) and not errors else 1)
