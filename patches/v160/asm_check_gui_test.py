# -*- coding: utf-8 -*-
"""Delta v160 (v159 + sets the App active document, which the command reads): drive the interference-check and parts-list commands through the real GUI dispatch and dialogs.
FCMacro on the installed app (CI Windows Server 2022, Mesa software GL). Result: $DELTA_OUT/asmchk-gui-result.json. The save-file dialog is
replaced by a fixed path in the test only (a native file dialog cannot be driven here). GPL-3.0-or-later."""
import os, json, time, traceback, csv
OUT = os.environ.get('DELTA_OUT', 'C:/seed/asmchkgui')
os.makedirs(OUT, exist_ok=True)
res = {'steps': {}, 'done': False}


def save():
    open(OUT + '/asmchk-gui-result.json', 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1, default=str))


try:
    import FreeCAD as App, FreeCADGui as Gui
    from PySide import QtCore, QtWidgets

    def pump(n=5):
        for _ in range(n):
            QtWidgets.QApplication.processEvents()

    def run(name, fn):
        t0 = time.time()
        try:
            res['steps'][name] = {'ok': True, 'secs': round(time.time() - t0, 2), 'detail': fn()}
        except Exception:
            res['steps'][name] = {'ok': False, 'secs': round(time.time() - t0, 2), 'detail': traceback.format_exc()}
        save()

    seen = []

    def closer():
        timer = QtCore.QTimer()

        def tick():
            w = QtWidgets.QApplication.activeModalWidget()
            if w is None:
                return
            texts = [l.text() for l in w.findChildren(QtWidgets.QLabel) if l.text()]
            seen.append({'title': w.windowTitle(), 'text': '\n'.join(texts)})
            w.close()
        timer.timeout.connect(tick)
        timer.start(250)
        return timer

    def step():
        from DeltaEngineering.gui import register as wb_register
        if 'DeltaWorkbench' not in Gui.listWorkbenches():
            wb_register()
        Gui.activateWorkbench('DeltaWorkbench')
        pump(20)

        def box(d, n, x, l=100):
            o = d.addObject('Part::Box', n); o.Length = l; o.Width = 20; o.Height = 20
            o.Placement.Base = App.Vector(x, 0, 0); return o

        st = {}

        def s_registered():
            mw = Gui.getMainWindow()
            out = {'check': Gui.Command.get('Delta_Asm_Check') is not None, 'parts': Gui.Command.get('Delta_Asm_Parts') is not None}
            tbs = [t for t in mw.findChildren(QtWidgets.QToolBar) if t.windowTitle() == 'فحص التجميع']
            out['toolbar_count'] = len(tbs)
            out['toolbar_actions'] = [a.text() for a in tbs[0].actions()] if tbs else []
            assert out['check'] and out['parts'] and len(tbs) == 1, out
            return out
        run('commands_and_toolbar', s_registered)

        def s_check_selected():
            d = App.newDocument('ChkGui1')
            a = box(d, 'A', 0); b = box(d, 'B', 90); c = box(d, 'C', 500)
            d.recompute(); st['d'] = d; st['objs'] = (a, b, c)
            Gui.ActiveDocument = Gui.getDocument(d.Name); App.setActiveDocument(d.Name)
            Gui.Selection.clearSelection(); Gui.Selection.addSelection(a); Gui.Selection.addSelection(b)
            seen.clear(); tm = closer()
            Gui.runCommand('Delta_Asm_Check', 0)
            tm.stop(); pump(10)
            out = {'seen': list(seen)}
            assert seen and 'تداخل' in seen[0]['text'] and '4000.00' in seen[0]['text'], out
            return out
        run('check_two_selected_reports_overlap_4000', s_check_selected)

        def s_check_none_selected():
            d = st['d']
            Gui.Selection.clearSelection()
            seen.clear(); tm = closer()
            Gui.runCommand('Delta_Asm_Check', 0)
            tm.stop(); pump(10)
            out = {'seen': list(seen)}
            assert seen and '3' in seen[0]['title'] and 'تداخل' in seen[0]['text'], out
            return out
        run('check_no_selection_checks_all_3', s_check_none_selected)

        def s_check_apart():
            d = App.newDocument('ChkGui2')
            a = box(d, 'A', 0); b = box(d, 'B', 300); d.recompute()
            Gui.ActiveDocument = Gui.getDocument(d.Name); App.setActiveDocument(d.Name)
            Gui.Selection.clearSelection(); Gui.Selection.addSelection(a); Gui.Selection.addSelection(b)
            seen.clear(); tm = closer()
            Gui.runCommand('Delta_Asm_Check', 0)
            tm.stop(); pump(10)
            out = {'seen': list(seen)}
            assert seen and 'لا يوجد تداخل' in seen[0]['text'], out
            return out
        run('check_apart_reports_none', s_check_apart)

        def s_check_single():
            d = App.newDocument('ChkGui3')
            box(d, 'A', 0); d.recompute()
            Gui.ActiveDocument = Gui.getDocument(d.Name); App.setActiveDocument(d.Name)
            Gui.Selection.clearSelection()
            seen.clear(); tm = closer()
            Gui.runCommand('Delta_Asm_Check', 0)
            tm.stop(); pump(10)
            out = {'seen': list(seen)}
            assert seen and 'قطعتان' in seen[0]['text'], out
            return out
        run('check_single_part_shows_message', s_check_single)

        def s_parts_csv():
            d = st['d']
            Gui.ActiveDocument = Gui.getDocument(d.Name); App.setActiveDocument(d.Name)
            p = OUT + '/parts_gui.csv'
            orig = QtWidgets.QFileDialog.getSaveFileName
            QtWidgets.QFileDialog.getSaveFileName = staticmethod(lambda *a, **k: (p, 'CSV (*.csv)'))
            try:
                Gui.Selection.clearSelection()
                seen.clear(); tm = closer()
                Gui.runCommand('Delta_Asm_Parts', 0)
                tm.stop(); pump(10)
            finally:
                QtWidgets.QFileDialog.getSaveFileName = orig
            rows = list(csv.reader(open(p, encoding='utf-8-sig')))
            out = {'seen': list(seen), 'rows': rows}
            assert len(rows) == 2 and rows[1][2] == '3' and rows[0][1] == 'الاسم', out
            assert seen and 'x3' in seen[0]['text'], out
            return out
        run('parts_list_csv_via_command', s_parts_csv)
        res['done'] = True
        save()
        QtCore.QTimer.singleShot(1500, lambda: os._exit(0))

    QtCore.QTimer.singleShot(6000, step)
except Exception:
    res['error'] = traceback.format_exc()
    res['done'] = True
    save()
