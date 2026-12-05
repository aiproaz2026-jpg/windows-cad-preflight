"""Runner python. Asserts: every layer used by an entity is declared in the LAYER table, entity and
per-layer counts match between our DXF and the DWG read back. Exits 1 on any failure."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import dxf_export as X  # same module the app ships, loaded without FreeCAD

work, out = sys.argv[1], sys.argv[2]
with open(os.path.join(work, 'probe_report.json'), encoding='ascii') as fh:
    rep = json.load(fh)
res = {'checks': {}, 'files': {}}
fails = []


def audit(path):
    with open(path, encoding='utf-8', errors='replace') as fh:
        return X.layer_audit(fh.read())


def check(name, ok, detail=''):
    res['checks'][name] = {'ok': bool(ok), 'detail': detail}
    if not ok:
        fails.append(name)


check('probe_ran_to_completion', rep.get('done') and 'error' not in rep, rep.get('error', '')[-600:])
check('guard_fires_on_undeclared_layer', rep.get('guard_fires') is True)
if rep.get('done'):
    for p in rep['dxf_paths']:
        a = audit(p)
        res['files'][os.path.basename(p)] = a
        check('dxf_layers_declared:' + os.path.basename(p), not a['undeclared'] and a['entities'] > 0, str(a['undeclared']))
    first = rep['dxf_paths'][0]
    a = res['files'][os.path.basename(first)]
    back = rep.get('dwg_back_dxf')
    check('dwg_written', rep.get('dwg_convert', {}).get('bytes', 0) > 0)
    if back and os.path.exists(back):
        b = audit(back)
        res['files']['dwg_read_back'] = b
        check('dwg_layers_declared', not b['undeclared'] and b['entities'] > 0, str(b['undeclared']))
        check('dwg_entity_count_equals_dxf', b['entities'] == a['entities'], '%s vs %s' % (b['entities'], a['entities']))
        check('dwg_per_layer_counts_equal_dxf', b['entities_per_layer'] == a['entities_per_layer'],
              '%s vs %s' % (b['entities_per_layer'], a['entities_per_layer']))
    else:
        check('dwg_read_back_present', False, str(back))
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8') as fh:
    json.dump(res, fh, indent=2, ensure_ascii=True)
for k, v in res['checks'].items():
    print('PASS' if v['ok'] else 'FAIL', k, v['detail'])
sys.exit(1 if fails else 0)
