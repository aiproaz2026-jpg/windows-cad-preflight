# -*- coding: utf-8 -*-
"""Gate: the DXF export writes a complete DXF that strict readers accept. GPL-3.0-or-later.

Checks the structure of every written file without any third-party library, then re-imports each
file with FreeCAD's own DXF reader and compares the bounding box with the projection.
"""
import json
import os
import sys
import traceback

import FreeCAD as App

OUT = 'C:/seed/frame227'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtCore, QtGui, QtWidgets
    from DeltaEngineering import dxf_export as X, dxf_commands as C
    import Part
    import TechDraw
    import importDXF
    okall = True

    # 1 a document with real solids, the way the command finds them
    d = App.newDocument('Frame227')
    a = d.addObject('Part::Feature', 'Base')
    a.Shape = Part.makeBox(120.0, 80.0, 40.0)
    b = d.addObject('Part::Feature', 'Boss')
    b.Shape = Part.makeCylinder(20.0, 60.0, App.Vector(60.0, 40.0, 40.0))
    d.recompute()
    App.setActiveDocument(d.Name)
    found = X.solids(d)
    r['steps']['solids'] = {'ok': len(found) == 2, 'count': len(found)}
    okall = okall and len(found) == 2


    def structure(text):
        """Read the file as DXF pairs and report what a strict reader needs."""
        lines = text.replace('\r\n', '\n').split('\n')
        if lines and lines[-1] == '':
            lines.pop()
        pairs = []
        i = 0
        while i + 1 < len(lines):
            pairs.append((lines[i].strip(), lines[i + 1]))
            i += 2
        sections = []
        handles = []
        used = set()
        defined = set()
        block_records = set()
        spline_degrees = []
        entities = 0
        cur = None
        for idx, (code, val) in enumerate(pairs):
            if code == '0':
                cur = val.strip()
                if cur in X.ENTITY_KINDS:
                    entities += 1
            elif code == '5':
                handles.append(val.strip())
            elif code == '2' and idx >= 1 and pairs[idx - 1][0] == '0' and pairs[idx - 1][1].strip() == 'SECTION':
                sections.append(val.strip())
            elif code == '8' and cur in X.ENTITY_KINDS:
                used.add(val.strip())
            elif code == '2' and cur == 'LAYER':
                defined.add(val.strip())
            elif code == '2' and cur == 'BLOCK_RECORD':
                block_records.add(val.strip())
            elif code == '71' and cur == 'SPLINE':
                try:
                    spline_degrees.append(int(float(val)))
                except Exception:
                    pass
        seed = None
        for idx, (code, val) in enumerate(pairs):
            if code == '9' and val.strip() == '$HANDSEED' and idx + 1 < len(pairs):
                seed = pairs[idx + 1][1].strip()
                if seed in handles:
                    handles.remove(seed)
        nums = []
        for h in handles:
            try:
                nums.append(int(h, 16))
            except Exception:
                pass
        out = {'sections': sections,
               'entities': entities,
               'acadver': 'AC1015' in [v.strip() for _c, v in pairs if _c == '1'],
               'insunits': any(c == '9' and v.strip() == '$INSUNITS' for c, v in pairs),
               'layers_used': sorted(used),
               'layers_defined': sorted(defined),
               'blocks_missing': sorted(l for l in used if l not in defined),
               'block_records': sorted(block_records),
               'handles': len(handles),
               'handles_unique': len(set(handles)) == len(handles),
               'handseed': seed,
               'handseed_above_max': (int(seed, 16) > max(nums)) if (seed and nums) else False,
               'spline_degrees_left': spline_degrees}
        want = ['HEADER', 'TABLES', 'BLOCKS', 'ENTITIES', 'OBJECTS']
        out['sections_ok'] = out['sections'][:len(want)] == want
        out['ok'] = bool(out['sections_ok'] and out['acadver'] and out['insunits'] and out['entities'] > 0
                         and not out['blocks_missing'] and out['handles_unique'] and out['handseed_above_max']
                         and all(dg != 1 for dg in spline_degrees)
                         and '*Model_Space' in block_records and '*Paper_Space' in block_records)
        return out

    # 2 the export command end to end, dialogs answered by stubs
    shown = []

    class _MB:
        @staticmethod
        def information(parent, title, text):
            shown.append(['OK', str(title), str(text)])

        @staticmethod
        def warning(parent, title, text):
            shown.append(['WARN', str(title), str(text)])

    answers = {'item': (X.ALL, True), 'dir': OUT + '/three', 'text': ('frame', True)}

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
        cmd.Activated()
    finally:
        QtWidgets.QMessageBox, QtWidgets.QInputDialog, QtWidgets.QFileDialog = real

    files = []
    for key, label, dv in X.VIEWS:
        path = OUT + '/three/frame-' + key + '.dxf'
        if not os.path.isfile(path):
            files.append({'view': key, 'missing': True})
            okall = False
            continue
        text = open(path, encoding='utf-8').read()
        st = structure(text)
        st['view'] = key
        st['bytes'] = len(text.encode('utf-8'))
        files.append(st)
        okall = okall and st['ok']
    r['steps']['structure'] = {'ok': all(f.get('ok') for f in files), 'files': files, 'menu': res.get('MenuText')}
    okall = okall and r['steps']['structure']['ok']

    # 3 every written file re-read by FreeCAD's own DXF importer, size compared with the projection
    shape = Part.makeCompound([o.Shape for o in found])
    rt = []
    for f in files:
        if f.get('missing'):
            continue
        dv = [v for v in X.VIEWS if v[0] == f['view']][0][2]
        pr = TechDraw.projectEx(shape, App.Vector(dv[0], dv[1], dv[2]))
        pb = App.BoundBox()
        for q in pr:
            if hasattr(q, 'BoundBox') and not q.isNull():
                pb.add(q.BoundBox)
        name = 'rt' + f['view']
        d2 = App.newDocument(name)
        importDXF.insert(OUT + '/three/frame-' + f['view'] + '.dxf', d2.Name)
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

    r['ok'] = bool(okall)
except Exception:
    r['ok'] = False
    r['error'] = traceback.format_exc()[-2500:]
finally:
    r['done'] = True
    with open(OUT + '/result.json', 'w', encoding='utf-8') as f:
        json.dump(r, f, ensure_ascii=False, indent=1)
    print(json.dumps({'done': r['done'], 'ok': r.get('ok'), 'error': r.get('error', '')[:300]}, ensure_ascii=False))
