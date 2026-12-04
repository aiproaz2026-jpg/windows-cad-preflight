import os, sys, json, math, types, traceback
import FreeCAD as App
OUT = 'C:/seed/pump218'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from DeltaEngineering import pump_curves as P
    okall = True

    # 1 curve fit reproduces its own three points exactly
    pts = [(0.0, 40.0), (0.02, 34.0), (0.04, 18.0)]
    c = P.fit_quadratic(pts)
    fit_err = max(abs(P.head(c, q) - h) for q, h in pts)
    fit_ok = fit_err < 1e-9 and abs(P.shutoff_head(c) - 40.0) < 1e-9
    # a two point fit is a straight line
    c2 = P.fit_quadratic([(0.0, 30.0), (0.05, 20.0)])
    fit2_ok = abs(P.head(c2, 0.025) - 25.0) < 1e-12
    r['steps']['fit'] = {'ok': fit_ok and fit2_ok, 'max_error_m': fit_err, 'coef': c}

    # 2 affinity laws: q with the ratio, h with its square, p with its cube
    a = P.affinity(100.0, 40.0, 20.0, n_ratio=1.1)
    b = P.affinity(100.0, 40.0, 20.0, d_ratio=0.95)
    aff_ok = (abs(a['q'] - 110.0) < 1e-9 and abs(a['h'] - 48.4) < 1e-9 and abs(a['p'] - 26.62) < 1e-9
              and abs(b['q'] - 95.0) < 1e-9 and abs(b['h'] - 36.1) < 1e-9 and abs(b['p'] - 17.1475) < 1e-9)
    r['steps']['affinity'] = {'ok': aff_ok, 'speed_1.1': {'q': a['q'], 'h': a['h'], 'p': a['p']},
                              'diameter_0.95': {'q': b['q'], 'h': b['h'], 'p': b['p']}}

    # 3 operating point against the closed form: 50-20000q^2 = 10+10000q^2
    coef = {'a': 50.0, 'b': 0.0, 'c': -20000.0, 'n': 3, 'rms': 0.0}
    op = P.operating_point(coef, 10.0, 10000.0)
    q_ex = math.sqrt(40.0 / 30000.0)
    op_ok = abs(op['q'] - q_ex) < 1e-9 and abs(op['h'] - (10.0 + 10000.0 * q_ex * q_ex)) < 1e-9
    r['steps']['operating_point'] = {'ok': op_ok, 'q_m3s': op['q'], 'h_m': op['h'], 'exact_q_m3s': q_ex}

    # 4 system curve coefficient from one design point
    k = P.k_from_design(0.0365, 12.0)
    k_ok = abs(P.system_head(15.0, k, 0.0365) - 27.0) < 1e-9 and abs(P.system_head(15.0, k, 0.0) - 15.0) < 1e-9
    r['steps']['system_curve'] = {'ok': k_ok, 'k': k}

    # 5 NPSH margin rule: greater of the ratio and the absolute margin
    m1 = P.npsh_margin(4.0, 2.5)
    m2 = P.npsh_margin(3.0, 2.5)
    m3 = P.npsh_margin(10.0, 4.0)
    npsh_ok = (abs(m1['need'] - 3.5) < 1e-12 and m1['ok'] and not m2['ok']
               and abs(m3['need'] - 5.0) < 1e-12 and m3['ok'])
    r['steps']['npsh_margin'] = {'ok': npsh_ok, 'need_ratio_m': m1['need_ratio'], 'need_abs_m': m1['need_abs'],
                                 'need_m': m1['need'], 'available_4_required_2.5': m1['ok'],
                                 'available_3_required_2.5': m2['ok']}

    # 6 IEC motor rating steps
    mt = [P.motor_rating(x) for x in (0.1, 3.8, 4.2, 13.1, 320.0)]
    mot_ok = (mt[0]['kw'] == 0.12 and mt[1]['kw'] == 4.0 and mt[1]['alt'] == 3.7 and mt[1]['alt_covers'] is False and mt[2]['kw'] == 5.5
              and mt[3]['kw'] == 15.0 and mt[4]['kw'] is None)
    r['steps']['motor'] = {'ok': mot_ok, 'picks': [{'need': m['need'], 'kw': m['kw'], 'alt': m['alt'], 'alt_covers': m.get('alt_covers')} for m in mt]}

    # 7 specific speed and efficiency interpolation
    nq = P.specific_speed(1450.0, q_ex, 23.3333)
    nq_ok = abs(nq - 1450.0 * math.sqrt(q_ex) / 23.3333 ** 0.75) < 1e-12
    eff_ok = abs(P.efficiency([(0.0, 0.2), (0.05, 0.8)], 0.025) - 0.5) < 1e-12 and P.efficiency([(0.0, 0.2)], 0.1) is None
    r['steps']['specific_speed'] = {'ok': nq_ok and eff_ok, 'nq': nq, 'type': P.impeller_type(nq)}

    # 8 selection over three illustrative pumps: the middle one fits, one is rejected on NPSH, one on its operating region
    cands = [P.example_pump('A', 0.030, 32.0, 42.0), P.example_pump('B', 0.050, 22.0, 30.0), P.example_pump('C', 0.010, 60.0, 70.0)]
    res = P.select(cands, 0.030, 25.0, 15.0, k, npsha=6.0)
    reasons = dict((c['name'], c['reasons']) for c in res['candidates'])
    sel_ok = (res['best'] == 'B' and 'npsh_margin' in reasons['A'] and 'outside_por' in reasons['C']
              and not reasons['B'])
    r['steps']['selection'] = {'ok': sel_ok, 'best': res['best'], 'reasons': reasons,
                               'op': dict((c['name'], (round(c['q_op'] * 1000.0, 2), round(c['h_op'], 3))) for c in res['candidates'] if 'q_op' in c),
                               'eta': dict((c['name'], round(c['eta'], 4)) for c in res['candidates'] if c.get('eta')),
                               'motor_kw': dict((c['name'], (c.get('motor') or {}).get('kw')) for c in res['candidates'])}
    okall = okall and all(r['steps'][s]['ok'] for s in ('fit', 'affinity', 'operating_point', 'system_curve',
                                                        'npsh_margin', 'motor', 'specific_speed', 'selection'))
    # 9 the report text is Arabic and carries the numbers
    rep = P.report_ar(res)
    r['steps']['report'] = {'ok': ('الاختيار المقترح' in rep and 'لتر/ث' in rep and 'كيلوواط' in rep), 'text': rep}

    # 10 sheets: one per candidate that reached an operating point, plus the CSV
    sheets = {}
    for cand in res['candidates']:
        if 'q_op' not in cand:
            continue
        stem = OUT + '/sel_' + ('best' if cand['name'] == res['best'] else 'cand')
        info = P.draw_pdf(stem + '_A3.pdf', res, res['duty'], cand)
        png = P.draw_png(stem + '_A3.png', res, res['duty'], cand)
        head = open(stem + '_A3.pdf', 'rb').read(5)
        sheets[cand['name']] = {'pdf_bytes': info['bytes'], 'png_bytes': png, 'pdf_magic': head == b'%PDF-'}
        if cand['name'] == res['best']:
            break
    csvb = P.results_csv(OUT + '/selection.csv', res)
    sh_ok = bool(sheets) and all(v['pdf_magic'] and v['pdf_bytes'] > 5000 and v['png_bytes'] > 20000 for v in sheets.values()) and csvb > 100
    r['steps']['sheets'] = {'ok': sh_ok, 'files': sheets, 'csv_bytes': csvb}
    okall = okall and sh_ok

    # 11 the real command, driven through Activated() with scripted dialog answers
    import PySide
    from PySide import QtCore, QtGui
    fake = types.SimpleNamespace()
    answers = [30.0, 25.0, 15.0, 12.0, 6.0, 42.0, 35.0, 32.0, 55.0, 18.0, 72.0, 3.0, 1450.0]
    state = {'i': 0, 'mode': 0}

    class QInputDialog:
        @staticmethod
        def getDouble(parent, title, label, val, lo, hi, dec):
            i = state['i']
            state['i'] += 1
            return answers[i], True

        @staticmethod
        def getItem(parent, title, label, items, cur, editable):
            return items[0 if state['mode'] == 0 else 1], True

    class QFileDialog:
        @staticmethod
        def getSaveFileName(*a, **kw):
            return OUT + ('/cmd218.pdf' if state['mode'] == 0 else '/cmd218b.pdf'), 'PDF'

    shown = []

    class QMessageBox:
        @staticmethod
        def information(parent, title, text):
            shown.append(text)

        @staticmethod
        def warning(parent, title, text):
            shown.append('WARN ' + text)

    fake.QInputDialog = QInputDialog
    fake.QFileDialog = QFileDialog
    fake.QMessageBox = QMessageBox
    stub = types.ModuleType('PySide')
    stub.QtGui = QtGui
    stub.QtCore = QtCore
    stub.QtWidgets = fake
    real = sys.modules['PySide']
    sys.modules['PySide'] = stub
    try:
        from DeltaEngineering import pump_commands as PC
        PC._Cmd().Activated()          # manual curve entry
        state['mode'] = 1
        state['i'] = 0
        PC._Cmd().Activated()          # illustrative curves
    finally:
        sys.modules['PySide'] = real
    cmd_ok = (len(shown) == 2
              and os.path.exists(OUT + '/cmd218_A3.pdf') and os.path.exists(OUT + '/cmd218.csv')
              and os.path.exists(OUT + '/cmd218b_A3.pdf') and 'نقطة التشغيل' in shown[0])
    r['steps']['command'] = {'ok': cmd_ok, 'messages': shown,
                             'files': [f for f in ('cmd218_A3.pdf', 'cmd218_A3.png', 'cmd218.csv', 'cmd218b_A3.pdf', 'cmd218b_A3.png', 'cmd218b.csv')
                                       if os.path.exists(OUT + '/' + f)]}
    okall = okall and cmd_ok
    r['ok'] = okall
except Exception:
    r['error'] = traceback.format_exc()[-1200:]
r['done'] = True
open(OUT + '/result.json', 'w', encoding='utf-8').write(json.dumps(r, indent=2, ensure_ascii=False, default=str))
try:
    sys.stdout.flush()
    sys.stderr.flush()
except Exception:
    pass
os._exit(0)
