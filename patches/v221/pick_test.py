import os, sys, json, types, traceback
import FreeCAD as App
OUT = 'C:/seed/pick221'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtCore, QtGui, QtWidgets
    from DeltaEngineering import elec_libpick as LP, elec_libedit as LE
    okall = True

    # 1 the gallery is filled from the real library
    syms = LP.load_symbols()
    lib_ok = len(syms) >= 40 and all(len(v) == 3 and v[2] for v in syms.values())
    r['steps']['library'] = {'ok': lib_ok, 'symbols': len(syms), 'sample': list(syms)[:5]}

    # 2 row parsing: the three element kinds, and the errors it must refuse
    prims, errs = LP.parse_rows([('خط', '-30, 0, 30, 0'), ('دائرة', '0, 0, 12'), ('قوس', '0, 0, 20, 0, 180')])
    good = (not errs and len(prims) == 3 and prims[0] == ['L', [[-30.0, 0.0], [30.0, 0.0]]]
            and prims[1] == ['C', 0.0, 0.0, 12.0] and prims[2] == ['A', 0.0, 0.0, 20.0, 0.0, 180.0])
    p2, e2 = LP.parse_rows([('خط', '0, 0, 10'), ('دائرة', '0, 0, 0'), ('قوس', '1, 2, 3'), ('خط', 'a, b')])
    bad = (len(e2) == 4 and not p2)
    rt = LP.prim_text(['L', [[-30.0, 0.0], [30.0, 0.0]]]) == '-30, 0, 30, 0'
    bb = LP.bbox([['C', 0.0, 0.0, 12.0]]) == (-12.0, -12.0, 12.0, 12.0)
    r['steps']['parse'] = {'ok': good and bad and rt and bb, 'prims': prims, 'errors': e2, 'text': LP.prim_text(prims[2]), 'bbox': bb}
    okall = okall and good and bad and rt and bb

    # 3 Qt application for the dialog, then the dialog itself on the offscreen platform
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    # the offscreen platform starts with no usable font, so the grabbed dialog drew empty boxes for every
    # letter. Find a Windows font that carries Arabic glyphs and make it the application font before the
    # dialog is built. The dialog steps run either way so a font problem never hides a functional result.
    def _covers(fm, cp):
        try:
            return bool(fm.inFontUcs4(cp))
        except Exception:
            pass
        try:
            return bool(fm.inFont(chr(cp)))
        except Exception:
            return None

    cands = [('Segoe UI', 'C:/Windows/Fonts/segoeui.ttf'), ('Arial', 'C:/Windows/Fonts/arial.ttf'),
             ('Tahoma', 'C:/Windows/Fonts/tahoma.ttf'), ('Calibri', 'C:/Windows/Fonts/calibri.ttf')]
    font_ok, font_used, font_tried = False, '', []
    for fam, fp in cands:
        try:
            f = QtGui.QFont(fam, 9)
            if os.path.isfile(fp):
                fid = QtGui.QFontDatabase.addApplicationFont(fp)
                fams = QtGui.QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
                if fams:
                    f = QtGui.QFont(fams[0], 9)
            app.setFont(f)
            fm = QtGui.QFontMetrics(f)
            ar, la = _covers(fm, 0x645), _covers(fm, 0x41)
            font_tried.append({'want': fam, 'family': f.family(), 'arabic': ar, 'latin': la})
            if ar and la:
                font_ok, font_used = True, f.family()
                break
        except Exception as e:
            font_tried.append({'want': fam, 'error': str(e)[:120]})
    r['steps']['font'] = {'ok': font_ok, 'family': font_used, 'tried': font_tried,
                          'families': len(QtGui.QFontDatabase.families()), 'app_font': app.font().family()}
    shown = []

    class _MB:
        @staticmethod
        def information(parent, title, text):
            shown.append('OK ' + str(text))

        @staticmethod
        def warning(parent, title, text):
            shown.append('WARN ' + str(text))

    class _ID:
        @staticmethod
        def getText(parent, title, label, text=''):
            return 'UserPickTest', True

        @staticmethod
        def getMultiLineText(parent, title, label, text=''):
            return '{"UserJsonTest": {"label": "رمز مستورد", "terminals": ["1","2"], "prims": [["L", [[-20,0],[20,0]]]]}}', True

    real_mb, real_id = QtWidgets.QMessageBox, QtWidgets.QInputDialog
    QtWidgets.QMessageBox = _MB
    QtWidgets.QInputDialog = _ID
    try:
        dlg = LP.open_picker()
        dlg.resize(1000, 680)
        dlg.show()
        app.processEvents()
        grid_all = dlg.grid.count()
        dlg.search.setText('مقاومة')
        grid_filtered = dlg.grid.count()
        dlg.search.setText('')
        key0 = list(syms)[3]
        for i in range(dlg.grid.count()):
            if dlg.grid.item(i).data(QtCore.Qt.UserRole) == key0:
                dlg.grid.setCurrentRow(i)
                break
        filled = (dlg.key_edit.text() == key0 and dlg.label_edit.text() != '' and dlg.term_edit.text() != ''
                  and dlg.table.rowCount() == len(syms[key0][2]))
        app.processEvents()
        dlg.grab().save(OUT + '/picker_open.png')
        # edit: rename the Arabic label, change a terminal and add a drawn line
        dlg.label_edit.setText('رمز تجريبي من المعرض')
        dlg.term_edit.setText('1, 2, 3')
        dlg.add_row('L')
        dlg.set_cell(dlg.table.rowCount() - 1, 1, '-40, -20, 40, -20')
        dlg.refresh_preview()
        app.processEvents()
        dlg.grab().save(OUT + '/picker_edited.png')
        nrows = dlg.table.rowCount()
        res = dlg._save('UserPickTest')
        saved_ok = bool(res) and res.get('key') == 'UserPickTest'
    finally:
        QtWidgets.QMessageBox = real_mb
        QtWidgets.QInputDialog = real_id
    user_path = LE.user_file()
    written = json.load(open(user_path, encoding='utf-8')) if os.path.isfile(user_path) else {}
    entry = written.get('UserPickTest') or {}
    disk_ok = (entry.get('label') == 'رمز تجريبي من المعرض' and entry.get('terminals') == ['1', '2', '3']
               and len(entry.get('prims', [])) == len(syms[key0][2]) + 1
               and entry['prims'][-1] == ['L', [[-40.0, -20.0], [40.0, -20.0]]])
    after = LP.load_symbols()
    reload_ok = 'UserPickTest' in after and after['UserPickTest'][0] == 'رمز تجريبي من المعرض'
    png1 = os.path.getsize(OUT + '/picker_open.png')
    png2 = os.path.getsize(OUT + '/picker_edited.png')
    dlg_ok = (grid_all >= 40 and 0 < grid_filtered < grid_all and filled and nrows == len(syms[key0][2]) + 1
              and saved_ok and disk_ok and reload_ok and png1 > 20000 and png2 > 20000)
    r['steps']['dialog'] = {'ok': dlg_ok, 'grid_all': grid_all, 'grid_filtered': grid_filtered, 'picked': key0,
                            'rows_after_add': nrows, 'saved': res, 'on_disk': disk_ok, 'reload': reload_ok,
                            'png_open': png1, 'png_edited': png2, 'messages': shown}

    # 4 the JSON import button still works and merges into the same file
    QtWidgets.QMessageBox = _MB
    QtWidgets.QInputDialog = _ID
    try:
        dlg2 = LP.open_picker()
        jr = dlg2.import_json()
    finally:
        QtWidgets.QMessageBox = real_mb
        QtWidgets.QInputDialog = real_id
    jw = json.load(open(user_path, encoding='utf-8'))
    json_ok = bool(jr) and 'UserJsonTest' in jw and 'UserPickTest' in jw and 'UserJsonTest' in LP.load_symbols()
    r['steps']['json_import'] = {'ok': json_ok, 'result': jr, 'keys_on_disk': list(jw)[-3:]}
    okall = okall and dlg_ok and json_ok

    # 5 the already registered library editor command is repointed to the picker, and a picker command is added
    added = []
    fake_gui = types.ModuleType('FreeCADGui')
    fake_gui.addCommand = lambda name, obj=None: added.append(name)
    real_gui = sys.modules.get('FreeCADGui')
    sys.modules['FreeCADGui'] = fake_gui
    try:
        LP.register()
    finally:
        if real_gui is not None:
            sys.modules['FreeCADGui'] = real_gui
        else:
            sys.modules.pop('FreeCADGui', None)
    res_old = LE._Cmd().GetResources()
    wired = ('Delta_Elec_LibPick' in added and 'JSON' in res_old.get('ToolTip', '')
             and LE._Cmd.Activated is not None and getattr(LE._Cmd.Activated, '__name__', '') == '<lambda>')
    r['steps']['wiring'] = {'ok': wired, 'added': added, 'menu': res_old.get('MenuText'), 'tooltip': res_old.get('ToolTip')}
    okall = okall and wired
    r['ok'] = okall and font_ok
    r['functional_ok'] = okall
except Exception:
    r['error'] = traceback.format_exc()[-1500:]
r['done'] = True
open(OUT + '/result.json', 'w', encoding='utf-8').write(json.dumps(r, indent=2, ensure_ascii=False, default=str))
try:
    sys.stdout.flush()
    sys.stderr.flush()
except Exception:
    pass
os._exit(0)
