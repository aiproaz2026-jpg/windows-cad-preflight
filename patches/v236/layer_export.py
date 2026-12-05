"""Export one drawing through the app's own DXF and DWG writers, for the layer comparison.

Runs inside FreeCADCmd. Writes the exported files plus a report of what the document
itself carries, so a separate reader can compare three layer lists.
"""
import json
import os
import sys
import traceback

import FreeCAD as App

SRC = os.environ.get('LAYER_SRC', 'dist/v21h6/dxf216/station-Front.dxf')
WORK = os.environ.get('LAYER_WORK', 'C:/seed/layerprobe')
OUT = os.path.join(WORK, 'doc_report.json')
os.makedirs(WORK, exist_ok=True)

report = {'source_file': SRC, 'done': False, 'steps': {}}

try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    import importDXF
    from DeltaEngineering import dxf_export as X

    doc = App.newDocument('LayerProbe')
    importDXF.insert(SRC, doc.Name)
    doc.recompute()

    objects = [o for o in doc.Objects if hasattr(o, 'Shape') and o.Shape and not o.Shape.isNull()]
    report['steps']['import'] = {'objects': len(objects), 'source_bytes': os.path.getsize(SRC)}

    # what layer information the document itself holds, if any
    layer_values = {}
    for o in objects:
        for holder in (o, getattr(o, 'ViewObject', None)):
            if holder is None:
                continue
            for name in ('Layer', 'layer', 'LayerName'):
                try:
                    v = getattr(holder, name)
                except Exception:
                    continue
                if isinstance(v, str) and v:
                    layer_values[v] = layer_values.get(v, 0) + 1
    report['steps']['document_layers'] = {
        'values_found': layer_values,
        'note': 'empty means the document carries no layer name on its objects',
    }

    exported = X.export(doc, os.path.join(WORK, 'out'), 'layerprobe', views=('front',))
    report['steps']['dxf_export'] = exported

    dxf_path = exported['files'][0]['path'] if exported.get('files') else None
    report['steps']['dxf_path'] = dxf_path

    if dxf_path:
        try:
            from DeltaEngineering import dwg_export as D
            dwg_path = os.path.join(WORK, 'out', 'layerprobe.dwg')
            report['steps']['dwg_available'] = D.available()
            conv = D.convert(dxf_path, dwg_path)
            report['steps']['dwg_export'] = conv if isinstance(conv, (dict, list, str, int, float, bool)) else str(conv)
            report['steps']['dwg_path'] = dwg_path if os.path.exists(dwg_path) else None
            if report['steps']['dwg_path']:
                back = os.path.join(WORK, 'back')
                os.makedirs(back, exist_ok=True)
                rb = D.read_back(dwg_path, back)
                report['steps']['dwg_read_back'] = rb if isinstance(rb, (dict, list, str, int, float, bool)) else str(rb)
                cands = [os.path.join(back, f) for f in os.listdir(back) if f.lower().endswith('.dxf')]
                report['steps']['dwg_back_dxf'] = cands[0] if cands else None
        except Exception:
            report['steps']['dwg_error'] = traceback.format_exc()
    report['done'] = True
except Exception:
    report['error'] = traceback.format_exc()

with open(OUT, 'w', encoding='utf-8') as fh:
    json.dump(report, fh, indent=2, ensure_ascii=False)
print(json.dumps(report, indent=2, ensure_ascii=False))
