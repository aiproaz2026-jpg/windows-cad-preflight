import sys, json, os, traceback
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
OUT = 'C:/seed/elecbasis203'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False}
try:
    from DeltaEngineering import elec_lib_data as d
    lib, std = d.LIB, d.STD
    res['count'] = len(lib)
    res['missing_basis'] = [k for k in lib if k not in std]
    res['few_sources'] = [k for k in lib if len(std.get(k, {}).get('sources', [])) < 2 and 'GENERIC' not in std.get(k, {}).get('convention', '')]
    res['generic'] = [k for k in lib if 'GENERIC' in std.get(k, {}).get('convention', '')]
    need = ['Breaker 3P (illustr.)', 'Contactor 3P (illustr.)', 'Overload relay (illustr.)', 'Motor 3-phase (illustr.)']
    res['keys_ok'] = all(k in lib for k in need)
    res['no_illustr_label'] = [k for k, v in lib.items() if 'توضيحي' in v[0]]
    res['ok'] = (len(lib) >= 41 and not res['missing_basis'] and not res['few_sources'] and res['keys_ok']
                 and not res['no_illustr_label'] and sorted(res['generic']) == ['PLC block (illustr.)', 'VFD block (illustr.)'])
except Exception:
    res['error'] = traceback.format_exc()[-400:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w'))
