import sys, json, os, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/hyd206'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False, 'checks': {}}
def chk(name, got, want, tol):
    res['checks'][name] = {'got': got, 'want': want, 'tol': tol, 'ok': abs(got - want) <= tol}
try:
    from DeltaEngineering import hydraulics as H, hyd_commands
    # civilkit worked example (two outputs): 25 L/s, 150 mm, 300 m, eps 0.045 mm, 5 C, rise 5 m, K 2.5
    r = H.pump_duty(0.025, 0.15, 300, 0.045, 5, 5.0, 2.5)
    chk('velocity', r['v'], 1.41, 0.01); chk('re', r['re'], 139610, 20)
    chk('f', r['f'], 0.0186, 0.0001); chk('hf', r['hf'], 3.79, 0.03)
    chk('hm', r['hm'], 0.255, 0.002); chk('tdh', r['tdh'], 9.05, 0.04)
    chk('dp_kpa', r['dp_kpa'], 39.72, 0.2); chk('power_kw', r['p_hyd_kw'], 2.22, 0.02)
    # Hazen-Williams: unseel (6.4 m) and engineeringbible (4.80 m)
    chk('hw_unseel', H.hazen_williams(0.10, 0.30, 1000, 130), 6.4, 0.05)
    chk('hw_eb', H.hazen_williams(0.03155, 0.1524, 304.8, 150), 4.80, 0.02)
    # NPSHa fluidprops 3.31 m
    chk('npsha', H.npsh_available(101300, 31200, 977.765, -3.0, 1.0), 3.31, 0.02)
    # laminar sanity: f = 64/Re
    res['laminar_ok'] = abs(H.friction_colebrook(1000, 0.001) - 0.064) < 1e-9
    # Swamee-Jain within 1 percent of Colebrook in turbulent range
    c = H.friction_colebrook(139610, 0.0003); s = H.friction_swamee_jain(139610, 0.0003)
    res['sj_close'] = abs(c - s) / c < 0.01
    txt = H.report_ar({'q': 0.025, 'd': 0.15, 'length': 300}, r)
    res['report_arabic'] = any('\u0600' <= ch <= '\u06ff' for ch in txt)
    res['command_class'] = hasattr(hyd_commands, 'register')
    res['sources'] = len(H.HYD_SOURCES)
    res['ok'] = (all(v['ok'] for v in res['checks'].values()) and res['laminar_ok'] and res['sj_close']
                 and res['report_arabic'] and res['command_class'] and res['sources'] >= 4)
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w'))
