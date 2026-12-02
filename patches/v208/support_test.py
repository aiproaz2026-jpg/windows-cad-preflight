import sys, json, os, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/sup208'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False}
# Source A: hardhatengineer (MSS SP-69 chart, ft: water, vapor). Source B: engineeringtoolbox (ft: water, steam).
# Source C: stsindustrial (subset, water, steam/gas/air).
A = {'1/2': (7, 8), '3/4': (7, 9), '1': (7, 9), '1 1/2': (9, 12), '2': (10, 13), '2 1/2': (11, 14), '3': (12, 15), '4': (14, 17),
     '6': (17, 21), '8': (19, 24), '10': (22, 26), '12': (23, 30), '14': (25, 32), '16': (27, 35), '18': (28, 37), '20': (30, 39), '24': (32, 42)}
B = {'1/2': (7, 8), '3/4': (7, 9), '1': (7, 9), '1 1/2': (9, 12), '2': (10, 13), '2 1/2': (11, 14), '3': (12, 15), '4': (14, 17),
     '6': (17, 21), '8': (19, 24), '10': (22, 26), '12': (23, 30), '14': (25, 32), '16': (27, 35), '18': (28, 37), '20': (30, 39), '24': (32, 42)}
C = {'1': (7, 9), '2': (10, 13), '3': (12, 15), '4': (14, 17), '6': (17, 21), '8': (19, 24), '12': (23, 30), '16': (27, 35), '20': (30, 39), '24': (32, 42)}
try:
    from DeltaEngineering import pipe_support as P, pipe_support_commands as pc
    res['count'] = len(P.SPAN_FT)
    res['matches_A'] = P.SPAN_FT == A
    res['matches_B'] = P.SPAN_FT == B
    res['matches_C'] = all(P.SPAN_FT[k] == v for k, v in C.items())
    res['metric_ok'] = abs(P.max_span_m('6', 'water') - 5.18) < 0.01 and abs(P.max_span_m('2', 'steam') - 3.96) < 0.01
    # A prints metric as 5.2 and 4.0 (rounded to 0.1)
    res['metric_vs_source_rounded'] = round(P.max_span_m('6', 'water'), 1) == 5.2 and round(P.max_span_m('2', 'steam'), 1) == 4.0
    res['supports_ok'] = P.supports_needed(20.0, '6', 'water') == 5 and P.supports_needed(5.18, '6', 'water') == 2 and P.supports_needed(5.2, '6', 'water') == 3
    txt = P.report_ar('6', 'water', 20.0)
    res['report_arabic'] = any('\u0600' <= ch <= '\u06ff' for ch in txt)
    res['command_class'] = hasattr(pc, 'register')
    res['sources'] = len(P.SUPPORT_SOURCES)
    res['ok'] = all([res['matches_A'], res['matches_B'], res['matches_C'], res['metric_ok'], res['metric_vs_source_rounded'],
                     res['supports_ok'], res['report_arabic'], res['command_class'], res['sources'] >= 3])
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w'))
