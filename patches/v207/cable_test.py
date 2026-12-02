import sys, json, os, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/cab207'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False, 'checks': {}}
def chk(name, got, want, tol):
    res['checks'][name] = {'got': got, 'want': want, 'tol': tol, 'ok': abs(got - want) <= tol}
try:
    from DeltaEngineering import cable_calc as C, cable_commands
    # calcometer: 32 A, 60 m, copper kappa 56, 400 V
    chk('3ph_6mm', C.vdrop_kappa(32, 60, 6), 9.90, 0.01); chk('3ph_6mm_pct', C.percent(C.vdrop_kappa(32, 60, 6), 400), 2.47, 0.01)
    chk('3ph_4mm', C.vdrop_kappa(32, 60, 4), 14.85, 0.01); chk('3ph_10mm', C.vdrop_kappa(32, 60, 10), 5.94, 0.01)
    chk('1ph_6mm', C.vdrop_kappa(32, 60, 6, phases=1), 11.43, 0.01); chk('1ph_6mm_pct', C.percent(C.vdrop_kappa(32, 60, 6, phases=1), 230), 4.97, 0.01)
    # engineerunderground: 20.5 A, 30 m, copper at 70 C (0.0175*1.2 ohm mm2/m), 6 mm2, X 0.08 mohm/m: about 3.2 V, 0.80 percent
    r = 0.0175 * 1.2 / 6.0
    dv = C.vdrop_rx(20.5, 30, r, 0.00008, 0.85); chk('rx_6mm', dv, 3.2, 0.15); chk('rx_6mm_pct', C.percent(dv, 400), 0.80, 0.05)
    chk('rx_4mm_pct', C.percent(C.vdrop_rx(20.5, 30, 0.0175 * 1.2 / 4.0, 0.00008, 0.85), 400), 1.20, 0.08)
    # drgmotor formula without efficiency, 380 V
    for nm, p, pf, want in (('m2_2', 2200, .85, 3.93), ('m7_5', 7500, .84, 13.57), ('m22', 22000, .86, 38.87), ('m75', 75000, .88, 129.49)):
        chk(nm, C.motor_current(p, 380, pf), want, 0.01)
    s = C.smallest_size_for_drop(32, 60, 56.0, 400, 3.0)
    res['size_3pct_32A_60m'] = s
    res['size_ok'] = (s == 6 and C.smallest_size_for_drop(32, 60, 56.0, 400, 1.5) == 10)
    txt = C.report_ar({'p_kw': 11, 'u': 400, 'cos': .85, 'eta': .9, 'length': 30, 'area': 6, 'limit': 5}, 20.0, 3.0, .75, 4)
    res['report_arabic'] = any('\u0600' <= ch <= '\u06ff' for ch in txt)
    res['no_ampacity_claim'] = 'سعة تحمل التيار' in txt
    res['command_class'] = hasattr(cable_commands, 'register')
    res['sources'] = len(C.CABLE_SOURCES)
    res['ok'] = (all(v['ok'] for v in res['checks'].values()) and res['size_ok'] and res['report_arabic']
                 and res['no_ampacity_claim'] and res['command_class'] and res['sources'] >= 3)
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w'))
