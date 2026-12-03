import sys, json, os, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/pan209'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False, 'checks': {}}
def chk(name, got, want, tol):
    res['checks'][name] = {'got': got, 'want': want, 'tol': tol, 'ok': abs(got - want) <= tol}
try:
    from DeltaEngineering import panel_calc as P, panel_commands
    # engineerunderground: 800 x 600 x 250 (H x W x D), 300 W, 35 C ambient, 45 C limit
    a1 = P.effective_surface(0.8, 0.6, 0.25); chk('A_800x600x250', a1, 1.43, 0.01)
    chk('rise_300W', P.temp_rise(300, a1), 38.0, 0.1); chk('dissipation_10K', P.dissipation(a1, 10), 79, 1.0)
    a2 = P.effective_surface(1.2, 0.8, 0.3); chk('A_1200x800x300', a2, 2.71, 0.01); chk('rise_big', P.temp_rise(300, a2), 20.1, 0.1)
    # plantaxiom: 800 W, 800 x 2000 x 600 (W x H x D), 35 -> 40 C
    a3 = P.effective_surface(2.0, 0.8, 0.6); chk('A_free_standing', a3, 5.71, 0.01)
    chk('inside_temp', 35 + P.temp_rise(800, a3), 60.5, 0.1); chk('sheds_5K', P.dissipation(a3, 5.0), 157, 1.0)
    chk('fan_net', P.fan_flow_net(800, P.dissipation(a3, 5.0), 5.0), 399, 2.0)
    # ajpowerapps: 600 W, 10 K, effective area given as 6.08 m2
    chk('capacity_ajpower', P.dissipation(6.08, 10), 334.4, 0.1); chk('fan_ajpower', P.fan_flow(600, 10), 186, 0.5)
    # leipole duct example: 120 x 5.7 + 24 x 11.9 = 970 mm2
    tot, pct = P.duct_fill_pct([(120, 5.7), (24, 11.9)], 1600.0)
    chk('wire_total', tot, 970, 0.5); chk('fill_40x40', pct, 60.6, 0.1)
    chk('min_area_50', P.duct_min_area(970, 50), 1940, 1); chk('min_area_40', P.duct_min_area(970, 40), 2425, 1)
    chk('fill_50x60', P.duct_fill_pct([(120, 5.7), (24, 11.9)], 3000.0)[1], 32.3, 0.1)
    chk('fill_60x60', P.duct_fill_pct([(120, 5.7), (24, 11.9)], 3600.0)[1], 26.9, 0.1)
    txt = P.report_ar(300, 0.8, 0.6, 0.25, 35, 45, [(120, 5.7), (24, 11.9)], 3000.0)
    res['report_arabic'] = any('\u0600' <= ch <= '\u06ff' for ch in txt)
    res['report_has_fan'] = 'مروحة' in txt
    res['command_class'] = hasattr(panel_commands, 'register')
    res['sources'] = len(P.PANEL_SOURCES)
    res['ok'] = (all(v['ok'] for v in res['checks'].values()) and res['report_arabic'] and res['report_has_fan']
                 and res['command_class'] and res['sources'] >= 5)
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w'))
