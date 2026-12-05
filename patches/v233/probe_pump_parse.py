# -*- coding: utf-8 -*-
"""Fast probe: the pump import parser against its fixtures, with no FreeCAD and no Qt.

This is the part of the pump import gate that can run anywhere. It is here so a two minute probe run
can prove the parser still reads the fixtures and still refuses a scanned PDF, before a full build spends
an hour proving it again inside FreeCAD.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'v228'))
import pump_import as P

FIX = os.path.join(os.path.dirname(HERE), 'v228', 'fixtures')
bad = []


def check(cond, msg):
    if not cond:
        bad.append(msg)


summary = {}
for fn in ('ar.csv', 'en.csv', 'ar.xlsx', 'text.pdf'):
    curve = P.normalise(P.parse_any(os.path.join(FIX, fn)))
    s = P.curve_summary(curve)
    summary[fn] = {'points': s['points'], 'q_min': s['q_min_l_s'], 'q_max': s['q_max_l_s'],
                   'h_max': s['h_max_m'], 'bep_q': (s.get('bep') or {}).get('q_l_s'),
                   'bep_eta': (s.get('bep') or {}).get('eta_pct')}
    check(s['points'] == 6, fn + ': expected 6 points, got ' + str(s['points']))
    check(abs(s['q_max_l_s'] - 50.0) < 0.01, fn + ': expected 50 l/s top flow')
    check(abs(s['h_max_m'] - 42.0) < 0.01, fn + ': expected 42 m shutoff head')
    check(abs(((s.get('bep') or {}).get('eta_pct') or 0) - 74.0) < 0.5, fn + ': expected 74 percent best efficiency')

try:
    P.parse_any(os.path.join(FIX, 'scan.pdf'))
    bad.append('scan.pdf was accepted; it must be refused')
except P.ScannedPdf:
    pass

try:
    P.parse_any(os.path.join(FIX, 'curve.dwg'))
    bad.append('an unknown extension was accepted; it must be refused')
except P.ScannedPdf:
    bad.append('an unknown extension raised ScannedPdf instead of a plain refusal')
except ValueError:
    pass

out = {'ok': not bad, 'problems': bad, 'fixtures': summary}
print(json.dumps(out, ensure_ascii=False, indent=1))
open(os.path.join(os.environ.get('PROBE_OUT', '.'), 'pump_parse.json'), 'w', encoding='utf-8').write(
    json.dumps(out, ensure_ascii=False, indent=1))
sys.exit(0 if not bad else 1)
