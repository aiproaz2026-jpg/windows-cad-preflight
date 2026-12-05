"""Runs inside FreeCADCmd. Three solids on three named layers; export front/top/right, DWG from the
front DXF, DWG read back with the app's own read_back (the reader the DWG gate uses). Also runs the
guard against a real export whose writer output has one LAYER record stripped. ASCII-only report."""
import json
import os
import sys
import traceback

import FreeCAD as App
import Part

WORK = os.environ.get('LAYER_WORK', 'C:/seed/layerprobe3')
PKG = os.environ.get('LAYER_PKG', 'C:/probepkg')
os.makedirs(WORK, exist_ok=True)
rep = {'done': False, 'pkg': PKG}
try:
    for p in (PKG, os.path.dirname(PKG)):
        sys.path.insert(0, p)
    from DeltaEngineering import dxf_export as X
    from DeltaEngineering import dwg_export as D
    rep['dxf_export_file'] = X.__file__
    doc = App.newDocument('LP3')
    specs = [('Box', Part.makeBox(40, 30, 20)),
             ('Cylinder', Part.makeCylinder(8, 50, App.Vector(60, 10, 0))),
             ('Plate', Part.makeBox(120, 5, 60, App.Vector(-20, 40, 0)))]
    for name, shape in specs:
        o = doc.addObject('Part::Feature', name)
        o.Label = name
        o.Shape = shape
    doc.recompute()
    ex = X.export(doc, os.path.join(WORK, 'out'), 'probe', views=('front', 'top', 'right'), layers='by_object')
    rep['dxf_export'] = ex
    rep['dxf_paths'] = [f['path'] for f in ex['files']]
    rep['expected_layers'] = [n for n, _ in specs]
    front = [f['path'] for f in ex['files'] if f['view'] == 'front'][0]
    rep['front_dxf'] = front
    rep['dwg_available'] = D.available()
    dwg = os.path.join(WORK, 'out', 'probe-front.dwg')
    rep['dwg_convert'] = D.convert(front, dwg)
    rep['dwg_read_back'] = D.read_back(dwg, os.path.join(WORK, 'back'))
    rep['dwg_back_dxf'] = rep['dwg_read_back'].get('path')
    # diagnostics: what the projector hands back for each object and view, before and after relayering
    import TechDraw
    rep['diag'] = {}
    for key, vec in (('front', (0, -1, 0)), ('top', (0, 0, 1)), ('right', (1, 0, 0))):
        rep['diag'][key] = {}
        for o in doc.Objects:
            b = TechDraw.projectToDXF(o.Shape, App.Vector(*vec))
            ls = b.replace('\r\n', '\n').replace('\r', '\n').split('\n')
            r = X._relayer(b, 'L_' + o.Label)
            rl = r.split('\n')
            rep['diag'][key][o.Label] = {'lines': len(ls), 'ends_blank': ls[-1] == '', 'crlf': '\r' in b,
                                         'head': ls[:14], 'codes8_in_body': sum(1 for i in range(0, len(ls) - 1, 2) if ls[i].strip() == '8'),
                                         'layers_after': sorted(set(rl[i + 1] for i in range(0, len(rl) - 1, 2) if rl[i].strip() == '8'))}
    # guard against our own writer's output: strip one LAYER record, then export for real
    real_frame = X.frame

    def stripped_frame(body, units=4, title=''):
        text = real_frame(body, units=units, title=title)
        lines = text.replace('\r\n', '\n').split('\n')
        out, i, dropped = [], 0, None
        while i < len(lines):
            if (i + 3 < len(lines) and lines[i].strip() == '0' and lines[i + 1].strip() == 'LAYER'
                    and dropped is None):
                j = i + 2
                name = None
                while j < len(lines) and lines[j].strip() != '0':
                    if lines[j].strip() == '2':
                        name = lines[j + 1].strip()
                    j += 2
                if name == 'Cylinder':
                    dropped = name
                    i = j
                    continue
            out.append(lines[i])
            i += 1
        rep['stripped_layer'] = dropped
        return '\n'.join(out)

    X.frame = stripped_frame
    try:
        X.export(doc, os.path.join(WORK, 'stripped'), 'stripped', views=('front',), layers='by_object')
        rep['guard_on_real_export'] = 'NOT RAISED'
    except ValueError as e:
        rep['guard_on_real_export'] = 'raised'
        rep['guard_message'] = str(e).encode('ascii', 'replace').decode('ascii')
    finally:
        X.frame = real_frame
    rep['stripped_files_written'] = sorted(os.listdir(os.path.join(WORK, 'stripped'))) if os.path.isdir(os.path.join(WORK, 'stripped')) else []
    rep['done'] = True
except Exception:
    rep['error'] = traceback.format_exc()
with open(os.path.join(WORK, 'probe_report.json'), 'w', encoding='ascii') as fh:
    json.dump(rep, fh, indent=2, default=str)
print('probe2 done=%s error=%s guard=%s' % (rep['done'], 'error' in rep, rep.get('guard_on_real_export')))
