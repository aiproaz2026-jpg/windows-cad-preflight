import os, sys, json, types, traceback
import FreeCAD as App
OUT = 'C:/seed/dxfcmd227'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}


def _complete(t):
    """A complete DXF: header first, the four sections a reader needs, EOF last, no CR."""
    return (t.startswith('0\nSECTION\n2\nHEADER\n') and t.endswith('0\nENDSEC\n0\nEOF\n')
            and '\n2\nTABLES\n' in t and '\n2\nENTITIES\n' in t and '\n2\nOBJECTS\n' in t
            and '\n2\nBLOCKS\n' in t and '\r' not in t)

try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtCore, QtGui, QtWidgets
    from DeltaEngineering import dxf_export as X, dxf_commands as C
    import Part, TechDraw, importDXF
    okall = True

    # 1 a document with real solids, the way the command finds them
    d = App.newDocument('DxfCmd')
    a = d.addObject('Part::Feature', 'Base')
    a.Shape = Part.makeBox(120.0, 80.0, 40.0)
    b = d.addObject('Part::Feature', 'Boss')
    b.Shape = Part.makeCylinder(20.0, 60.0, App.Vector(60.0, 40.0, 40.0))
    d.recompute()
    App.setActiveDocument(d.Name)
    found = X.solids(d)
    r['steps']['solids'] = {'ok': len(found) == 2, 'count': len(found), 'names': [o.Name for o in found]}
    okall = okall and len(found) == 2

    # 2 the DXF frame and the entity counter on a known body
    body = '0\nLINE\n8\n0\n10\n0.0\n20\n0.0\n11\n10.0\n21\n5.0\n0\nCIRCLE\n8\n0\n10\n5.0\n20\n5.0\n40\n2.0'
    text = X.frame(body)
    kinds, ent = X.count_entities(text)
    frame_ok = (_complete(text) and ent == 2)
    r['steps']['frame'] = {'ok': frame_ok, 'entities': ent, 'head': text[:40], 'tail': text[-20:]}
    okall = okall and frame_ok

    # 3 the command end to end through Activated(), dialogs answered by stubs
    shown = []

    class _MB:
        @staticmethod
        def information(parent, title, text):
            shown.append(['OK', str(title), str(text)])

        @staticmethod
        def warning(parent, title, text):
            shown.append(['WARN', str(title), str(text)])

    answers = {'item': (X.ALL, True), 'dir': OUT + '/three', 'text': ('station', True)}

    class _ID:
        @staticmethod
        def getItem(parent, title, label, items, current=0, editable=False):
            return answers['item']

        @staticmethod
        def getText(parent, title, label, text=''):
            return answers['text']

    class _FD:
        @staticmethod
        def getExistingDirectory(parent, title, start=''):
            return answers['dir']

    real = (QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog)
    cmd = C._Cmd()
    res = cmd.GetResources()
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        active = cmd.IsActive()
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    three = []
    for key, label, dv in X.VIEWS:
        p = OUT + '/three/station-' + key + '.dxf'
        if os.path.isfile(p):
            t = open(p, encoding='utf-8').read()
            k, e = X.count_entities(t)
            three.append({'view': key, 'path': p, 'bytes': len(t.encode('utf-8')), 'entities': e,
                          'framed': _complete(t)})
    msg3 = shown[-1][2] if shown else ''
    # size floor per entity instead of a flat byte count: a correct small projection
    # (top view of the test solid: 4 lines + 1 circle = 5 entities in 440 bytes) is not a defect
    ch = {
        'active': bool(active),
        'three_files': len(three) == 3,
        'framed': bool(three) and all(f['framed'] for f in three),
        'entities': bool(three) and all(f['entities'] > 0 for f in three),
        'size_per_entity': bool(three) and all(f['bytes'] >= 40 * max(1, f['entities']) for f in three),
        'dialog_ok': bool(shown) and shown[-1][0] == 'OK',
        'labels': bool(msg3) and all(v[1] in msg3 for v in X.VIEWS),
        'dwg_note': 'DWG' in msg3,
    }
    three_ok = all(ch.values())
    r['steps']['command_three'] = {'ok': bool(three_ok), 'checks': ch, 'files': three, 'message': msg3[:300],
                                   'menu': res.get('MenuText'), 'tooltip': res.get('ToolTip')}
    okall = okall and three_ok

    # 4 every written file re-read by FreeCAD's own DXF importer, and the size compared with the projection
    shape = Part.makeCompound([o.Shape for o in found])
    rt = []
    for f in three:
        dv = [v for v in X.VIEWS if v[0] == f['view']][0][2]
        pr = TechDraw.projectEx(shape, App.Vector(dv[0], dv[1], dv[2]))
        pb = App.BoundBox()
        for q in pr:
            if hasattr(q, 'BoundBox') and not q.isNull():
                pb.add(q.BoundBox)
        name = 'rt' + f['view']
        d2 = App.newDocument(name)
        importDXF.insert(f['path'], d2.Name)
        d2.recompute()
        objs = [o for o in d2.Objects if hasattr(o, 'Shape') and o.Shape and not o.Shape.isNull()]
        bb = App.BoundBox()
        for o in objs:
            bb.add(o.Shape.BoundBox)
        rt.append({'view': f['view'], 'objects': len(objs),
                   'reimport_bbox_mm': [round(bb.XLength, 2), round(bb.YLength, 2)] if bb.isValid() else None,
                   'projected_bbox_mm': [round(pb.XLength, 2), round(pb.YLength, 2)] if pb.isValid() else None})
    rt_ok = True
    for s in rt:
        a1, b1 = s['reimport_bbox_mm'], s['projected_bbox_mm']
        if not a1 or not b1 or s['objects'] < 1 or abs(a1[0] - b1[0]) > 1.0 or abs(a1[1] - b1[1]) > 1.0:
            rt_ok = False
    r['steps']['roundtrip'] = {'ok': rt_ok, 'views': rt}
    okall = okall and rt_ok

    # 5 one projection only writes one file
    App.setActiveDocument(d.Name)
    answers.update({'item': (X.VIEWS[1][1], True), 'dir': OUT + '/top', 'text': ('top_only', True)})
    n_before = len(shown)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    top_files = sorted(os.listdir(OUT + '/top')) if os.path.isdir(OUT + '/top') else []
    one_ok = top_files == ['top_only-top.dxf']
    r['steps']['command_single'] = {'ok': one_ok, 'files': top_files,
                                    'message': (shown[-1][2][:200] if len(shown) > n_before else '')}
    okall = okall and one_ok

    # 6 an empty document is refused with a warning and writes nothing
    e = App.newDocument('DxfEmpty')
    App.setActiveDocument(e.Name)
    answers['dir'] = OUT + '/empty'
    n_before = len(shown)
    try:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = _MB, _ID, _FD
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real
    empty_ok = (len(shown) == n_before + 1 and shown[-1][0] == 'WARN' and not os.path.isdir(OUT + '/empty'))
    r['steps']['command_empty'] = {'ok': empty_ok, 'message': shown[-1][2] if shown else ''}
    okall = okall and empty_ok

    # 7 registration adds the command and the workbench patch, both guarded against a second call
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
    wiring_ok = (added.count('Delta_Dxf_Export') == 2)
    r['steps']['wiring'] = {'ok': wiring_ok, 'added': added}
    okall = okall and wiring_ok

    # 8 every label the user sees carries Arabic
    arabic = 'بتثجحخدذرزسشصضطظعغفقكلمنهويأإآةى'
    labels = [res.get('MenuText', ''), res.get('ToolTip', '')] + [s[1] for s in shown] + [s[2][:40] for s in shown]
    ar_ok = (any(ch in arabic for ch in res.get('MenuText', ''))
             and all(any(ch in arabic for ch in str(x)) for x in labels if x))
    r['steps']['arabic'] = {'ok': ar_ok, 'labels': labels[:6]}
    okall = okall and ar_ok

    r['ok'] = okall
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
