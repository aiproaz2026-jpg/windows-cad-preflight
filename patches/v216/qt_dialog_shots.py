import os, json, time, traceback
OUT = os.environ.get('DELTA_OUT', 'C:/qt216')
os.makedirs(OUT, exist_ok=True)
res = {'runs': {}, 'dialogs': [], 'done': False}
def save():
    open(OUT + '/qt-result.json', 'w', encoding='utf-8').write(json.dumps(res, ensure_ascii=False, indent=1, default=str))
try:
    import FreeCAD as App, FreeCADGui as Gui
    from PySide import QtCore, QtWidgets, QtGui
    from DeltaEngineering.gui import register
    if 'DeltaWorkbench' not in Gui.listWorkbenches(): register()
    Gui.activateWorkbench('DeltaWorkbench')
    mw = Gui.getMainWindow()
    res['platform'] = QtWidgets.QApplication.platformName()
    res['layout_direction'] = 'RTL' if QtWidgets.QApplication.layoutDirection() == QtCore.Qt.RightToLeft else 'LTR'
    res['font'] = QtWidgets.QApplication.font().family()
    res['arabic_font_families'] = [f for f in QtGui.QFontDatabase.families() if 'arab' in f.lower() or f in ('Tahoma', 'Segoe UI', 'Arial', 'Times New Roman')][:12]
    plan = {'name': 'x', 'ans': {}, 'n': 0}
    def handle():
        w = QtWidgets.QApplication.activeModalWidget()
        if not w: return
        plan['n'] += 1
        n = plan['n']; info = {'n': n, 'run': plan['name'], 'cls': type(w).__name__, 'title': w.windowTitle(), 'size': [w.width(), w.height()]}
        try:
            fn = '%s-%02d.png' % (plan['name'], n)
            if isinstance(w, QtWidgets.QInputDialog):
                label = w.labelText(); info['label'] = label
                items = list(w.comboBoxItems()) if w.inputMode() == QtWidgets.QInputDialog.TextInput and w.comboBoxItems() else []
                info['items'] = items
                for key, v in plan['ans'].items():
                    if key in label:
                        if items: w.setTextValue(v)
                        else: w.setDoubleValue(float(v))
                        info['answered'] = v
                if plan.get('finish') and plan['finish'] in label:
                    w.setDoubleValue(0.0)
                w.grab().save(OUT + '/' + fn); info['png'] = fn
                w.accept()
            elif isinstance(w, QtWidgets.QMessageBox):
                info['text'] = w.text(); w.grab().save(OUT + '/' + fn); info['png'] = fn; w.accept()
            else:
                w.grab().save(OUT + '/' + fn); info['png'] = fn; w.reject()
        except Exception:
            info['err'] = traceback.format_exc()
        res['dialogs'].append(info); save()
    t = QtCore.QTimer(); t.setInterval(600); t.timeout.connect(handle); t.start()
    def pump(n=10):
        for _ in range(n): QtWidgets.QApplication.processEvents()
    def run(name, cmd, ans=None, finish=None):
        plan.update({'name': name, 'ans': ans or {}, 'finish': finish}); n0 = len(res['dialogs'])
        try:
            Gui.runCommand(cmd); pump(); res['runs'][name] = {'ok': True, 'dialogs': len(res['dialogs']) - n0}
        except Exception:
            res['runs'][name] = {'ok': False, 'err': traceback.format_exc()[-400:]}
        save()
    def step():
        run('hyd-darcy', 'Delta_Hydraulics')
        run('hyd-hw-npsh', 'Delta_Hydraulics', {'طريقة': 'هازن-ويليامز (ماء فقط)', 'الشفط الصافي المتاح': 'نعم'})
        run('cable', 'Delta_CableCalc', finish='للانتهاء')
        run('support', 'Delta_PipeSupport')
        run('panel', 'Delta_PanelCalc', finish='للانتهاء')
        run('elec-libedit', 'Delta_Elec_LibEdit')
        try: mw.grab().save(OUT + '/main-window.png')
        except Exception: pass
        res['done'] = True; save()
        QtCore.QTimer.singleShot(1500, lambda: os._exit(0))
    QtCore.QTimer.singleShot(6000, step)
except Exception:
    res['error'] = traceback.format_exc(); res['done'] = True; save()
