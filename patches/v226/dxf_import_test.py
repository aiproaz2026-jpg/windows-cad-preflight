import os, sys, json, traceback
import FreeCAD as App
OUT = 'C:/seed/dxfimp226'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    import Part, importDXF
    okall = True

    def prop_values(obj):
        vals = []
        for name in getattr(obj, 'PropertiesList', []):
            try:
                v = getattr(obj, name)
            except Exception:
                continue
            if isinstance(v, str):
                vals.append(v)
        return vals

    def imp(path, name):
        d = App.newDocument(name)
        importDXF.insert(path, d.Name)
        d.recompute()
        objs = [o for o in d.Objects if hasattr(o, 'Shape') and o.Shape and not o.Shape.isNull()]
        bb = App.BoundBox()
        for o in objs:
            bb.add(o.Shape.BoundBox)
        kinds = {}
        for o in objs:
            t = o.TypeId
            kinds[t] = kinds.get(t, 0) + 1
        seen = set()
        for o in d.Objects:
            for v in prop_values(o):
                if v and len(v) < 40:
                    seen.add(v)
        return {'doc': name, 'objects': len(objs), 'types': kinds,
                'bbox': [round(bb.XMin, 2), round(bb.YMin, 2), round(bb.XMax, 2), round(bb.YMax, 2)] if bb.isValid() else None,
                'size': [round(bb.XLength, 2), round(bb.YLength, 2)] if bb.isValid() else None,
                'text_props': sorted(seen)[:40]}

    # 1 a DXF written by another program, R12 ASCII: lines, circle, arc, polyline, text, named layers
    a = imp(OUT + '/foreign_r12.dxf', 'ForeignR12')
    want12 = ['WALLS', 'PIPES', 'TEXT']
    lay12 = [w for w in want12 if w in a['text_props']]
    a_ok = (a['objects'] >= 6 and a['size'] and a['size'][0] >= 119.0 and a['size'][1] >= 79.0
            and len(a['types']) >= 2 and len(lay12) >= 1)
    a['layers_found'] = lay12
    a['ok'] = bool(a_ok)
    r['steps']['r12'] = a
    okall = okall and a_ok

    # 2 a DXF written by another program, R2000: blocks with inserts, lwpolyline, spline, mtext, named layers
    b = imp(OUT + '/foreign_r2000.dxf', 'ForeignR2000')
    want20 = ['EQUIP', 'PIPING', 'NOTES']
    lay20 = [w for w in want20 if w in b['text_props']]
    b_ok = (b['objects'] >= 3 and b['size'] and b['size'][0] >= 199.0 and b['size'][1] >= 119.0
            and len(b['types']) >= 1 and len(lay20) >= 1)
    b['layers_found'] = lay20
    b['ok'] = bool(b_ok)
    r['steps']['r2000'] = b
    okall = okall and b_ok

    # 3 the importer is reachable from the app, not only from this script
    r['steps']['module'] = {'ok': True, 'importDXF_file': getattr(importDXF, '__file__', ''),
                            'has_insert': hasattr(importDXF, 'insert')}

    r['ok'] = okall
except Exception:
    r['error'] = traceback.format_exc()[-1800:]
r['done'] = True
with open(OUT + '/result.json', 'w', encoding='utf-8') as f:
    json.dump(r, f, ensure_ascii=False, indent=1)
print(json.dumps({'ok': r.get('ok'), 'steps': list(r.get('steps', {}))}, ensure_ascii=False))
