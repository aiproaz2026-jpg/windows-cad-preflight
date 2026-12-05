import os, sys, json, types, traceback
import FreeCAD as App
OUT = 'C:/seed/dwgexp233'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
AR = 'بتثجحخدذرزسشصضطظعغفقكلمنهويأإآةى'


def _ar(s):
    return any(ch in AR for ch in str(s))


try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtWidgets
    from DeltaEngineering import dxf_export as X, dwg_export as W, dwg_export_commands as C
    import Part
    okall = True

    # 1 the bundled converter and reader are found inside the install
    tools = {'converter': W.converter(), 'reader': W.reader(), 'available': W.available()}
    tools_ok = bool(tools['converter']) and os.path.isfile(tools['converter']) and bool(tools['reader'])
    r['steps']['tools'] = {'ok': bool(tools_ok), 'paths': tools,
                           'converter_bytes': os.path.getsize(tools['converter']) if tools['converter'] else 0}
    okall = okall and tools_ok

    # 2 a document with two real solids, the way the command finds them
    d = App.newDocument('DwgExp')
    a = d.addObject('Part::Feature', 'Base')
    a.Shape = Part.makeBox(120.0, 80.0, 40.0)
    b = d.addObject('Part::Feature', 'Boss')
    b.Shape = Part.makeCylinder(20.0, 60.0, App.Vector(60.0, 40.0, 40.0))
    d.recompute()
    App.setActiveDocument(d.Name)
    solids = X.solids(d)
    r['steps']['solids'] = {'ok': len(solids) == 2, 'count': len(solids)}
    okall = okall and len(solids) == 2

    # 3 the command end to end, all three views, version 2004
    shown = []

    class _MB:
        @staticmethod
        def information(parent, title, text):
            shown.append(['OK', str(title), str(text)])

        @staticmethod
        def warning(parent, title, text):
            shown.append(['WARN', str(title), str(text)])

    class _ID:
        items = []
        text_value = ('gate', True)

        @staticmethod
        def getItem(parent, title, label, items, current=0, editable=False):
            if _ID.items:
                return _ID.items.pop(0)
            return (items[0], True)

        @staticmethod
        def getText(parent, title, label, text=''):
            return _ID.text_value

    class _FD:
        folder = ''

        @staticmethod
        def getExistingDirectory(parent, title, start=''):
            return _FD.folder

    real = (QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog)
    cmd = C._Cmd()
    res = cmd.GetResources()

    def run(folder, version_label, stem='gate'):
        _ID.items = [(X.ALL, True), (version_label, True)]
        _FD.folder = folder
        _ID.text_value = (stem, True)
        n0 = len(shown)
        try:
            QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
            cmd.Activated()
        finally:
            QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
        return shown[n0:]

    msgs = run(OUT + '/v2004', 'إصدار 2004')
    v2004 = []
    for view in ('front', 'top', 'right'):
        p = OUT + '/v2004/gate-' + view + '.dwg'
        if os.path.isfile(p):
            back = W.read_back(p, OUT + '/v2004/back')
            v2004.append({'view': view, 'bytes': os.path.getsize(p), 'entities_back': back.get('entities', 0),
                          'back_ok': bool(back.get('ok'))})
    src_files = sorted(os.listdir(OUT + '/v2004/dxf_source')) if os.path.isdir(OUT + '/v2004/dxf_source') else []
    msg = msgs[-1][2] if msgs else ''
    c1 = {
        'three_files': len(v2004) == 3,
        'sizes': bool(v2004) and all(f['bytes'] > 2000 for f in v2004),
        'read_back': bool(v2004) and all(f['entities_back'] > 0 for f in v2004),
        'dxf_source_kept': len(src_files) == 3,
        'message_ok': bool(msgs) and msgs[-1][0] == 'OK',
        'message_experimental': 'تجريبي' in msg,
        'message_counts': bool(msg) and all(str(f['entities_back']) in msg for f in v2004),
    }
    ok2004 = all(c1.values())
    r['steps']['v2004'] = {'ok': bool(ok2004), 'checks': c1, 'files': v2004, 'dxf_source': src_files,
                           'message': msg[:400], 'title': msgs[-1][1] if msgs else ''}
    okall = okall and ok2004

    # 4 version 2000 reads back too
    msgs2 = run(OUT + '/v2000', 'إصدار 2000', 'gate2000')
    v2000 = []
    for view in ('front', 'top', 'right'):
        p = OUT + '/v2000/gate2000-' + view + '.dwg'
        if os.path.isfile(p):
            back = W.read_back(p, OUT + '/v2000/back')
            v2000.append({'view': view, 'bytes': os.path.getsize(p), 'entities_back': back.get('entities', 0)})
    ok2000 = (len(v2000) == 3 and all(f['bytes'] > 2000 and f['entities_back'] > 0 for f in v2000)
              and bool(msgs2) and msgs2[-1][0] == 'OK')
    r['steps']['v2000'] = {'ok': bool(ok2000), 'files': v2000}
    okall = okall and ok2000

    # 5 version 2007 is recorded honestly: the gate does not fail on it, it reports what came back
    msgs3 = run(OUT + '/v2007', 'إصدار 2007، قد لا يفتح في بعض البرامج', 'gate2007')
    v2007 = []
    for view in ('front', 'top', 'right'):
        p = OUT + '/v2007/gate2007-' + view + '.dwg'
        if os.path.isfile(p):
            back = W.read_back(p, OUT + '/v2007/back')
            v2007.append({'view': view, 'bytes': os.path.getsize(p), 'entities_back': back.get('entities', 0),
                          'back_ok': bool(back.get('ok')), 'reason': back.get('reason', '')})
    r['steps']['v2007'] = {'ok': True, 'files': v2007, 'message_ok': bool(msgs3) and msgs3[-1][0] == 'OK',
                           'note': 'informational: LibreDWG 2007 output is not read back by every reader'}
    okall = okall and bool(msgs3) and msgs3[-1][0] == 'OK'

    # 6 no converter anywhere: one warning, nothing written. An empty DELTA_DWG_DIR on its own is not
    # enough, because the install falls back to its own bundled converter, so the documented test hook
    # switches that fallback off for this one case.
    empty = OUT + '/noconv'
    os.makedirs(empty, exist_ok=True)
    old = os.environ.get('DELTA_DWG_DIR')
    oldb = os.environ.get('DELTA_DWG_DISABLE_BUNDLE')
    os.environ['DELTA_DWG_DIR'] = empty
    os.environ['DELTA_DWG_DISABLE_BUNDLE'] = '1'
    n0 = len(shown)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.folder = OUT + '/missing'
        _ID.items = [(X.ALL, True), ('إصدار 2004', True)]
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
        if old is None:
            os.environ.pop('DELTA_DWG_DIR', None)
        else:
            os.environ['DELTA_DWG_DIR'] = old
        if oldb is None:
            os.environ.pop('DELTA_DWG_DISABLE_BUNDLE', None)
        else:
            os.environ['DELTA_DWG_DISABLE_BUNDLE'] = oldb
    missing_ok = (len(shown) == n0 + 1 and shown[-1][0] == 'WARN' and _ar(shown[-1][2])
                  and not os.path.isdir(OUT + '/missing'))
    r['steps']['missing_tool'] = {'ok': bool(missing_ok), 'shown': len(shown) - n0,
                                  'message': shown[-1][2][:160] if shown else ''}
    okall = okall and missing_ok

    # 6b the fallback that case 6 switches off: an empty DELTA_DWG_DIR alone still finds the bundled
    # converter, which is what happens for a user who never sets the variable
    os.environ['DELTA_DWG_DIR'] = empty
    try:
        fb = W.converter()
    finally:
        if old is None:
            os.environ.pop('DELTA_DWG_DIR', None)
        else:
            os.environ['DELTA_DWG_DIR'] = old
    fallback_ok = bool(fb) and os.path.isfile(fb) and bool(tools['converter']) and (
        os.path.normcase(os.path.abspath(fb)) == os.path.normcase(os.path.abspath(tools['converter'])))
    r['steps']['bundle_fallback'] = {'ok': bool(fallback_ok), 'found': fb}
    okall = okall and fallback_ok

    # 7 cancelling the version list writes nothing
    n0 = len(shown)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.folder = OUT + '/cancelled'
        _ID.items = [(X.ALL, True), ('', False)]
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    cancel_ok = len(shown) == n0 and not os.path.isdir(OUT + '/cancelled')
    r['steps']['cancel'] = {'ok': bool(cancel_ok)}
    okall = okall and cancel_ok

    # 8 an empty document is refused before anything is written
    e = App.newDocument('DwgExpEmpty')
    App.setActiveDocument(e.Name)
    n0 = len(shown)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        _FD.folder = OUT + '/empty_doc'
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    empty_ok = len(shown) == n0 + 1 and shown[-1][0] == 'WARN' and not os.path.isdir(OUT + '/empty_doc')
    r['steps']['empty_doc'] = {'ok': bool(empty_ok), 'message': shown[-1][2][:120] if shown else ''}
    okall = okall and empty_ok

    # 9 registration and the experimental label the user sees in the menu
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
    menu = res.get('MenuText', '')
    wiring_ok = (added.count(C.CMD_ID) == 2 and C.CMD_ID == 'Delta_Dwg_Export'
                 and 'تجريبي' in menu and _ar(menu) and _ar(res.get('ToolTip', '')))
    r['steps']['wiring'] = {'ok': bool(wiring_ok), 'added': added, 'menu': menu}
    okall = okall and wiring_ok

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
