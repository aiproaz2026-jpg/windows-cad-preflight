import sys, json, os, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/pid205'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False, 'bad': [], 'symbols': {}}
try:
    from DeltaEngineering import symbols, pid_lib
    from DeltaEngineering.symbols import create, TEMPLATES
    keys = list(pid_lib.LIB_PID)
    res['count'] = len(keys)
    res['registered'] = [k for k in keys if k in symbols.V60_LIB and k in TEMPLATES]
    res['missing_basis'] = [k for k in keys if k not in pid_lib.STD]
    res['few_sources'] = [k for k in keys if len(pid_lib.STD.get(k, {}).get('sources', [])) < 2]
    res['v60_count'] = len(symbols.V60_LIB)
    d = App.newDocument('PID')
    for i, k in enumerate(keys):
        try:
            o = create(d, k, 'P%d' % i, App.Vector((i % 5) * 200, -(i // 5) * 160, 0))
            d.recompute()
            sh = o.Shape
            ok = (not sh.isNull()) and len(sh.Edges) > 0 and list(o.Terminals) == list(TEMPLATES[k][1])
            res['symbols'][k] = {'ok': ok, 'edges': len(sh.Edges), 'terminals': len(o.Terminals)}
            if not ok: res['bad'].append(k)
        except Exception:
            res['bad'].append(k); res['symbols'][k] = {'ok': False, 'error': traceback.format_exc()[-300:]}
    res['ok'] = (len(keys) == 14 and len(res['registered']) == 14 and not res['bad'] and not res['missing_basis']
                 and not res['few_sources'] and res['v60_count'] >= 46 + 14)
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w'))
