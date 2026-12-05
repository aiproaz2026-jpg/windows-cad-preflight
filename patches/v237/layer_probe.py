"""Runs inside FreeCADCmd. Builds a small solid model, exports it with the app's DXF writer
(which now refuses to write an undeclared layer), converts to DWG, reads the DWG back.
Writes an ASCII-only report so a Windows console encoding can never break the run."""
import json
import os
import sys
import traceback

import FreeCAD as App
import Part

WORK = os.environ.get('LAYER_WORK', 'C:/seed/layerprobe2')
PKG = os.environ.get('LAYER_PKG', 'C:/probepkg')
os.makedirs(WORK, exist_ok=True)
rep = {'done': False}
try:
    sys.path.insert(0, PKG)
    from DeltaEngineering import dxf_export as X
    from DeltaEngineering import dwg_export as D
    doc = App.newDocument('LP')
    b = doc.addObject('Part::Feature', 'Box')
    b.Shape = Part.makeBox(40, 30, 20)
    c = doc.addObject('Part::Feature', 'Cyl')
    c.Shape = Part.makeCylinder(8, 50, App.Vector(60, 10, 0))
    doc.recompute()
    ex = X.export(doc, os.path.join(WORK, 'out'), 'probe', views=('front', 'top', 'right'))
    rep['dxf_export'] = ex
    first = ex['files'][0]['path']
    rep['dxf_paths'] = [f['path'] for f in ex['files']]
    rep['dwg_available'] = D.available()
    dwg = os.path.join(WORK, 'out', 'probe-front.dwg')
    rep['dwg_convert'] = D.convert(first, dwg)
    back = os.path.join(WORK, 'back')
    rep['dwg_read_back'] = D.read_back(dwg, back)
    rep['dwg_back_dxf'] = rep['dwg_read_back'].get('path')
    # the guard itself: a document-free check that a DXF with an undeclared layer is refused
    bad = '0\nSECTION\n2\nENTITIES\n0\nLINE\n8\nnot_declared\n10\n0\n20\n0\n30\n0\n11\n1\n21\n1\n31\n0\n0\nENDSEC\n0\nEOF\n'
    try:
        X.check_layers(bad)
        rep['guard_fires'] = False
    except ValueError:
        rep['guard_fires'] = True
    rep['done'] = True
except Exception:
    rep['error'] = traceback.format_exc()
with open(os.path.join(WORK, 'probe_report.json'), 'w', encoding='ascii') as fh:
    json.dump(rep, fh, indent=2)
print('probe done=%s error=%s' % (rep['done'], 'error' in rep))
