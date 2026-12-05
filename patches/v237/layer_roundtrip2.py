"""Runner python. Multi-layer round trip. Exits 1 on any failed check."""
import json
import os
import sys

here = os.path.dirname(os.path.abspath(__file__))
work, out = sys.argv[1], sys.argv[2]
mod_dir = sys.argv[3] if len(sys.argv) > 3 else here
sys.path.insert(0, mod_dir)
import dxf_export as X  # noqa: E402

with open(os.path.join(work, 'probe_report.json'), encoding='ascii') as fh:
    rep = json.load(fh)
res = {'checks': {}, 'files': {}, 'module': X.__file__}
fails = []


def check(name, ok, detail=''):
    res['checks'][name] = {'ok': bool(ok), 'detail': str(detail)}
    if not ok:
        fails.append(name)


def audit(path):
    with open(path, encoding='utf-8', errors='replace') as fh:
        return X.layer_audit(fh.read())


check('probe_ran_to_completion', rep.get('done') and 'error' not in rep, rep.get('error', '')[-800:])
if rep.get('done'):
    want = sorted(rep['expected_layers'])
    for p in rep['dxf_paths']:
        n = os.path.basename(p)
        a = audit(p)
        res['files'][n] = a
        check('dxf_declares_every_used_layer:' + n, not a['undeclared'] and a['entities'] > 0, a['undeclared'])
        check('dxf_uses_the_three_layers:' + n, sorted(a['entities_per_layer']) == want, a['entities_per_layer'])
    a = res['files'][os.path.basename(rep['front_dxf'])]
    check('dwg_written', rep.get('dwg_convert', {}).get('bytes', 0) > 0)
    back = rep.get('dwg_back_dxf')
    if back and os.path.exists(back):
        b = audit(back)
        res['files']['dwg_read_back(front)'] = b
        check('dwg_declares_every_used_layer', not b['undeclared'] and b['entities'] > 0, b['undeclared'])
        check('dwg_total_entities_equal_front_dxf', b['entities'] == a['entities'], '%s vs %s' % (b['entities'], a['entities']))
        check('dwg_per_layer_counts_equal_front_dxf', b['entities_per_layer'] == a['entities_per_layer'],
              '%s vs %s' % (b['entities_per_layer'], a['entities_per_layer']))
        check('dwg_app_reader_agrees', rep['dwg_read_back'].get('entities') == b['entities'],
              '%s vs %s' % (rep['dwg_read_back'].get('entities'), b['entities']))
    else:
        check('dwg_read_back_present', False, back)
    check('guard_raises_on_real_export_with_stripped_layer', rep.get('guard_on_real_export') == 'raised' and rep.get('stripped_layer') == 'Cylinder',
          '%s %s %s' % (rep.get('guard_on_real_export'), rep.get('stripped_layer'), rep.get('guard_message')))
    check('stripped_export_wrote_no_file', not rep.get('stripped_files_written'), rep.get('stripped_files_written'))
os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8') as fh:
    json.dump(res, fh, indent=2)
for k, v in res['checks'].items():
    print('PASS' if v['ok'] else 'FAIL', k, v['detail'][:300])
sys.exit(1 if fails else 0)
