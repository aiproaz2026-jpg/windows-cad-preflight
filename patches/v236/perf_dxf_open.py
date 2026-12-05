"""Time the app's own DXF import of one file, in process. GPL-3.0-or-later.

Reads PERF_DXF (input path) and PERF_OUT (json path) from the environment so the
same script can time any drawing without editing it.
"""
import json
import os
import sys
import time
import traceback

import FreeCAD as App

src = os.environ.get('PERF_DXF', '')
out = os.environ.get('PERF_OUT', 'C:/seed/perf/dxf_open.json')
result = {'file': src, 'done': False}

try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    import importDXF

    started = time.perf_counter()
    doc = App.newDocument('perfdxf')
    importDXF.insert(src, doc.Name)
    doc.recompute()
    elapsed = int((time.perf_counter() - started) * 1000)

    shapes = [o for o in doc.Objects if hasattr(o, 'Shape') and o.Shape and not o.Shape.isNull()]
    result.update({
        'done': True,
        'ms': elapsed,
        'objects': len(shapes),
        'bytes': os.path.getsize(src) if os.path.exists(src) else None,
    })
except Exception:
    result['error'] = traceback.format_exc()

with open(out, 'w', encoding='utf-8') as fh:
    json.dump(result, fh, indent=2, ensure_ascii=False)
print(json.dumps(result, indent=2, ensure_ascii=False))
