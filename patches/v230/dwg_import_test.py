# -*- coding: utf-8 -*-
"""Gate: open real DWG files through the installed app's own command. GPL-3.0-or-later.

Every DWG is imported through the menu command with the dialogs answered by stubs, and the object
count, bounding box and layer names are recorded. A broken file must produce an Arabic warning and
must not raise.
"""
import json
import os
import sys
import traceback

import FreeCAD as App

OUT = 'C:/seed/dwgimp227'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtCore, QtGui, QtWidgets
    from DeltaEngineering import dwg_commands as C, dwg_import as D
    okall = True

    exe = D.converter()
    r['steps']['converter'] = {'ok': bool(exe and os.path.isfile(exe)), 'path': exe,
                              'available': D.available(),
                              'dlls': sorted(f for f in os.listdir(os.path.dirname(exe or OUT))
                                             if f.lower().endswith('.dll')) if exe else []}
    okall = okall and r['steps']['converter']['ok']

    shown = []

    class _MB:
        @staticmethod
        def information(parent, title, text):
            shown.append(['OK', str(title), str(text)])

        @staticmethod
        def warning(parent, title, text):
            shown.append(['WARN', str(title), str(text)])

    class _FD:
        path = ''

        @staticmethod
        def getOpenFileName(parent, title, start, filt=''):
            return (_FD.path, filt)

    real = (QtWidgets.QMessageBox, QtWidgets.QFileDialog)
    cmd = C._Cmd()
    res = cmd.GetResources()

    def run(path):
        _FD.path = path
        n_before = len(App.listDocuments())
        before = len(shown)
        try:
            QtWidgets.QMessageBox, QtWidgets.QFileDialog = _MB, _FD
            cmd.Activated()
        finally:
            QtWidgets.QMessageBox, QtWidgets.QFileDialog = real
        # FreeCAD 1.1.4 returns a dict here, so take the names first and slice the list of names
        names = App.listDocuments()
        names = list(names.keys()) if hasattr(names, 'keys') else list(names)
        new = [App.getDocument(n) for n in names[n_before:]]
        doc = new[-1] if new else None
        objs = [o for o in doc.Objects if hasattr(o, 'Shape') and o.Shape and not o.Shape.isNull()] if doc else []
        bb = App.BoundBox()
        for o in objs:
            bb.add(o.Shape.BoundBox)
        layers = set()
        for o in objs:
            for name in getattr(o, 'PropertiesList', []):
                try:
                    v = getattr(o, name)
                except Exception:
                    continue
                if isinstance(v, str) and v and len(v) < 60 and name.lower() in ('layer', 'group', 'label'):
                    layers.add(v.strip())
        return {'file': os.path.basename(path), 'doc': doc.Name if doc else None,
                'objects': len(objs),
                'types': _count(objs),
                'bbox': [round(bb.XMin, 2), round(bb.YMin, 2), round(bb.XMax, 2), round(bb.YMax, 2)] if bb.isValid() else None,
                'size': [round(bb.XLength, 2), round(bb.YLength, 2)] if bb.isValid() else None,
                'layers': sorted(layers),
                'message': shown[-1][2][:400] if len(shown) > before else '',
                'message_kind': shown[-1][0] if len(shown) > before else ''}

    def _count(objs):
        out = {}
        for o in objs:
            out[o.TypeId] = out.get(o.TypeId, 0) + 1
        return out

    # 1 a DWG written by another program: block inserts with attributes, polyline, spline, mtext, named layers
    a = run(OUT + '/foreign_v227.dwg')
    a['ok'] = bool(a['objects'] >= 3 and a['size'] and a['size'][0] > 50 and a['size'][1] > 50)
    r['steps']['foreign'] = a
    okall = okall and a['ok']

    # 2 a heavier DWG: block attributes and a paper-space layout
    b = run(OUT + '/heavy_v227.dwg')
    b['ok'] = bool(b['objects'] >= 2 and b['size'] and b['size'][0] > 20)
    r['steps']['heavy'] = b
    okall = okall and b['ok']

    # 3 a broken file: an Arabic warning, no exception, no half-built document
    bad = OUT + '/broken.dwg'
    with open(bad, 'w', encoding='utf-8') as f:
        f.write('this is not a dwg file\n')
    c = run(bad)
    c['ok'] = bool(c['message_kind'] == 'WARN' and c['objects'] == 0)
    r['steps']['broken'] = c
    okall = okall and c['ok']

    r['menu'] = res.get('MenuText')
    r['ok'] = bool(okall)
except Exception:
    r['ok'] = False
    r['error'] = traceback.format_exc()[-2500:]
finally:
    r['done'] = True
    with open(OUT + '/result.json', 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(json.dumps({'done': r['done'], 'ok': r.get('ok'), 'error': r.get('error', '')[:300]}, ensure_ascii=False))
