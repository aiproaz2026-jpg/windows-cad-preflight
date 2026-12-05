import os, sys, json, types, traceback
import FreeCAD as App
OUT = 'C:/seed/pumpimp228'
FIX = OUT + '/fixtures'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
AR = 'بتثجحخدذرزسشصضطظعغفقكلمنهويأإآةى'


def _ar(s):
    return any(ch in AR for ch in str(s))


try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtCore, QtGui, QtWidgets
    from DeltaEngineering import pump_import as P, pump_import_commands as C
    okall = True

    # 1 every readable fixture parses to the same six points
    readable = ['ar.csv', 'en.csv', 'ar.xlsx', 'text.pdf']
    per = {}
    for fn in readable:
        path = os.path.join(FIX, fn)
        table = P.parse_any(path)
        curve = P.normalise(table)
        s = P.curve_summary(curve)
        per[fn] = {'points': s['points'], 'q_min_l_s': s['q_min_l_s'], 'q_max_l_s': s['q_max_l_s'],
                   'h_max_m': s['h_max_m'], 'h_at_qmax_m': s['h_at_qmax_m'],
                   'bep': s.get('bep'), 'npshr_range': [min(p['npshr'] for p in curve['points'] if p.get('npshr') is not None),
                                                        max(p['npshr'] for p in curve['points'] if p.get('npshr') is not None)],
                   'flow_unit': curve['flow_unit'], 'head_unit': curve['head_unit'],
                   'warnings': len(curve['warnings'])}
    parse_ok = True
    for fn, d in per.items():
        if not (d['points'] == 6 and abs(d['q_min_l_s']) < 0.01 and abs(d['q_max_l_s'] - 50.0) < 0.01
                and abs(d['h_max_m'] - 42.0) < 0.01 and d['bep'] and abs(d['bep']['q_l_s'] - 30.0) < 0.01
                and abs(d['bep']['eta_pct'] - 74.0) < 0.5
                and abs(d['npshr_range'][0] - 1.8) < 0.01 and abs(d['npshr_range'][1] - 5.1) < 0.01):
            parse_ok = False
    r['steps']['parse'] = {'ok': parse_ok, 'files': per}
    r['parse_files'] = len(per)
    okall = okall and parse_ok

    # 2 a scanned PDF is refused with an Arabic message, and an unknown extension too
    try:
        P.parse_any(os.path.join(FIX, 'scan.pdf'))
        scanned = {'raised': False, 'kind': ''}
    except P.ScannedPdf as e:
        scanned = {'raised': True, 'kind': 'ScannedPdf', 'arabic': _ar(e), 'message': str(e)[:120]}
    except Exception as e:
        scanned = {'raised': True, 'kind': type(e).__name__, 'arabic': _ar(e), 'message': str(e)[:120]}
    try:
        P.parse_any(os.path.join(FIX, 'curve.dwg'))
        unknown = {'raised': False}
    except P.ScannedPdf as e:
        unknown = {'raised': True, 'kind': 'ScannedPdf'}
    except Exception as e:
        unknown = {'raised': True, 'kind': type(e).__name__, 'arabic': _ar(e)}
    refuse_ok = (scanned.get('raised') and scanned.get('kind') == 'ScannedPdf' and scanned.get('arabic')
                 and unknown.get('raised') and unknown.get('kind') == 'ValueError' and unknown.get('arabic'))
    r['steps']['refuse'] = {'ok': bool(refuse_ok), 'scanned': scanned, 'unknown_extension': unknown}
    okall = okall and refuse_ok

    # 3 the confirmation screen on the offscreen platform, with a font that carries Arabic
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    font_used = ''
    for fam, fp in (('Segoe UI', 'C:/Windows/Fonts/segoeui.ttf'), ('Arial', 'C:/Windows/Fonts/arial.ttf'),
                    ('Tahoma', 'C:/Windows/Fonts/tahoma.ttf'), ('Calibri', 'C:/Windows/Fonts/calibri.ttf')):
        try:
            f = QtGui.QFont(fam, 9)
            if os.path.isfile(fp):
                fid = QtGui.QFontDatabase.addApplicationFont(fp)
                fams = QtGui.QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
                if fams:
                    f = QtGui.QFont(fams[0], 9)
            app.setFont(f)
            fm = QtGui.QFontMetrics(f)
            if fm.inFontUcs4(0x645) and fm.inFontUcs4(0x41):
                font_used = f.family()
                break
        except Exception:
            continue

    curve_ar = P.normalise(P.parse_any(os.path.join(FIX, 'ar.csv')))
    dlg = C.confirm_dialog(curve_ar, 'ar.csv')
    app.processEvents()
    png = OUT + '/confirm_screen.png'
    dlg.grab().save(png)
    first = [dlg.table.item(0, j).text() for j in range(4)]
    last = [dlg.table.item(dlg.table.rowCount() - 1, j).text() for j in range(4)]
    labels = [k for k, _v in dlg.summary_rows]
    dlg_ok = (dlg.table.rowCount() == 6 and dlg.table.columnCount() == 4
              and first == ['0.00', '42.00', '0.0', '1.80'] and last[0] == '50.00'
              and dlg.summary['points'] == 6
              and all(_ar(k) for k in labels)
              and _ar(dlg.windowTitle())
              and os.path.isfile(png) and os.path.getsize(png) > 5000)
    r['steps']['dialog'] = {'ok': bool(dlg_ok), 'rows': dlg.table.rowCount(), 'first_row': first, 'last_row': last,
                            'summary': dlg.summary, 'labels': labels, 'png_bytes': os.path.getsize(png) if os.path.isfile(png) else 0,
                            'font': font_used}
    okall = okall and dlg_ok

    # 4 the command end to end through Activated(), the real dialog grabbed once, then accepted
    shown = []
    shots = []

    class _MB:
        @staticmethod
        def information(parent, title, text):
            shown.append(['OK', str(title), str(text)])

        @staticmethod
        def warning(parent, title, text):
            shown.append(['WARN', str(title), str(text)])

    class _ID:
        text_value = ('منحنى تجريبي', True)

        @staticmethod
        def getText(parent, title, label, text=''):
            return _ID.text_value

    class _FD:
        open_path = ''
        folder = ''
        cancel = False

        @staticmethod
        def getOpenFileName(parent, title, start='', flt=''):
            return (_FD.open_path, '')

        @staticmethod
        def getExistingDirectory(parent, title, start=''):
            return _FD.folder

    real_cd = C.confirm_dialog
    verdict = {'answer': QtWidgets.QDialog.Accepted}

    def wrapped(curve, name, parent=None):
        d = real_cd(curve, name, parent)
        app.processEvents()
        p = OUT + '/command_screen_%d.png' % len(shots)
        d.grab().save(p)
        shots.append({'file': name, 'rows': d.table.rowCount(), 'png': os.path.basename(p)})
        d.exec_ = lambda: verdict['answer']
        return d

    real = (QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog)
    cmd = C._Cmd()
    res = cmd.GetResources()
    C.confirm_dialog = wrapped
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.open_path = os.path.join(FIX, 'ar.csv')
        _FD.folder = OUT + '/saved'
        _FD.cancel = False
        active = cmd.IsActive()
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
        C.confirm_dialog = real_cd
    saved = sorted(os.listdir(OUT + '/saved')) if os.path.isdir(OUT + '/saved') else []
    data = {}
    jp = OUT + '/saved/منحنى تجريبي.json'
    if os.path.isfile(jp):
        data = json.load(open(jp, encoding='utf-8'))
    csvp = OUT + '/saved/منحنى تجريبي.csv'
    csv_lines = len(open(csvp, encoding='utf-8').read().strip().split('\n')) if os.path.isfile(csvp) else 0
    msg = shown[-1][2] if shown else ''
    # snapshot the screenshots taken so far: later steps append to the same list
    screens = list(shots)
    # Windows writes the folder separator as a backslash, so compare with one separator
    msg_norm = msg.replace(chr(92), '/')
    jp_norm = jp.replace(chr(92), '/')
    cp_norm = csvp.replace(chr(92), '/')
    cmd_ok = (bool(active) and len(saved) == 2 and len(data.get('points', [])) == 6
              and abs(data['points'][0]['h_m'] - 42.0) < 0.01 and csv_lines == 7
              and bool(shown) and shown[-1][0] == 'OK'
              and jp_norm in msg_norm and cp_norm in msg_norm
              and len(screens) == 1 and screens[0]['rows'] == 6 and _ar(msg))
    r['steps']['command'] = {'ok': bool(cmd_ok), 'saved': saved, 'points_in_json': len(data.get('points', [])),
                             'csv_lines': csv_lines, 'message': msg[:300], 'screens': screens,
                             'menu': res.get('MenuText')}
    okall = okall and cmd_ok

    # 5 the scanned PDF through the command: one warning, nothing written
    n_before = len(shown)
    shots_before = len(shots)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.open_path = os.path.join(FIX, 'scan.pdf')
        _FD.folder = OUT + '/scanned'
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    scan_ok = (len(shown) == n_before + 1 and shown[-1][0] == 'WARN' and _ar(shown[-1][2])
               and not os.path.isdir(OUT + '/scanned') and len(shots) == shots_before)
    r['steps']['command_scanned'] = {'ok': bool(scan_ok), 'message': shown[-1][2][:160] if shown else ''}
    okall = okall and scan_ok

    # 6 cancelling the confirmation screen writes nothing
    n_before = len(shown)
    verdict['answer'] = QtWidgets.QDialog.Rejected
    C.confirm_dialog = wrapped
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.open_path = os.path.join(FIX, 'en.csv')
        _FD.folder = OUT + '/cancelled'
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
        C.confirm_dialog = real_cd
    cancel_ok = len(shown) == n_before and not os.path.isdir(OUT + '/cancelled')
    r['steps']['command_cancel'] = {'ok': bool(cancel_ok), 'messages': len(shown) - n_before}
    okall = okall and cancel_ok

    # 7 the file dialog being dismissed writes nothing
    n_before = len(shown)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.open_path = ''
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    nodialog_ok = len(shown) == n_before
    r['steps']['command_no_file'] = {'ok': bool(nodialog_ok)}
    okall = okall and nodialog_ok

    # 7b the v218 pump curve command still exists under its own module and its own command id
    try:
        from DeltaEngineering import pump_commands as PC, pump_curves as PV
        curve_res = PC._Cmd().GetResources()
        v218_ok = (PC.__name__.endswith('pump_commands') and hasattr(PV, 'select')
                   and C.CMD_ID == 'Delta_Pump_Import' and _ar(curve_res.get('MenuText', ''))
                   and 'منحنى' in curve_res.get('MenuText', ''))
        v218_info = {'module': PC.__name__, 'menu': curve_res.get('MenuText'),
                     'has_select': hasattr(PV, 'select'), 'import_module': C.__name__}
    except Exception as e:
        v218_ok = False
        v218_info = {'error': str(e)[:200]}
    r['steps']['v218_kept'] = {'ok': bool(v218_ok), 'info': v218_info}
    okall = okall and v218_ok

    # 8 registration adds the command twice safely and patches the workbench once
    added = []
    fake = types.ModuleType('FreeCADGui')
    fake.addCommand = lambda name, obj=None: added.append(name)
    real_gui = sys.modules.get('FreeCADGui')
    sys.modules['FreeCADGui'] = fake
    try:
        C.register()
        C.register()
    finally:
        if real_gui is not None:
            sys.modules['FreeCADGui'] = real_gui
        else:
            sys.modules.pop('FreeCADGui', None)
    wiring_ok = added.count(C.CMD_ID) == 2 and C.CMD_ID == 'Delta_Pump_Import'
    r['steps']['wiring'] = {'ok': bool(wiring_ok), 'added': added}
    okall = okall and wiring_ok

    # 9 every label the user sees carries Arabic
    labels_all = [res.get('MenuText', ''), res.get('ToolTip', '')] + [s[1] for s in shown] + labels
    ar_ok = _ar(res.get('MenuText', '')) and all(_ar(x) for x in labels_all if x)
    r['steps']['arabic'] = {'ok': bool(ar_ok), 'menu': res.get('MenuText')}
    okall = okall and ar_ok

    r['ok'] = bool(okall)
except Exception:
    r['error'] = traceback.format_exc()[-1800:]
r['done'] = True
open(OUT + '/result.json', 'w', encoding='utf-8').write(json.dumps(r, indent=2, ensure_ascii=False, default=str))
try:
    sys.stdout.flush()
    sys.stderr.flush()
except Exception:
    pass
os._exit(0)
