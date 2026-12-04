import os, sys, json, glob, types, math, traceback
import FreeCAD as App
OUT = 'C:/seed/iso217'; os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod','C:/DeltaTest/Mod/DeltaEngineering','C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'): sys.path.insert(0,p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from DeltaEngineering import network as N, iso_spool as S, net_export as X
    V = App.Vector
    nodes = {'A': V(0, 0, 0), 'B': V(3000, 0, 0), 'C': V(3000, 0, 2500), 'D': V(3000, 2500, 2500), 'F': V(3000, 0, 4500), 'G': V(6000, 0, 4500)}
    edges = [('A', 'B'), ('B', 'C'), ('C', 'F'), ('C', 'D'), ('F', 'G')]
    doc = App.newDocument('ISO')
    res = N.build(doc, nodes, edges, '4', 'SCH 40')
    chk = N.check(doc, res, nodes)
    r['steps']['network_3d'] = {'pipes': len(res['pipes']), 'fittings': {n: f.FittingKind for n, f in res['fittings'].items()}, 'joint_gap_mm': chk['max_joint_gap_mm'], 'bad': chk['bad']}
    # projection math: X axis -> (cos30, sin30), Y -> (-cos30, sin30), Z -> (0, 1)
    ix, iy, iz = S.iso((1, 0, 0)), S.iso((0, 1, 0)), S.iso((0, 0, 1))
    r['steps']['projection'] = {'x': ix, 'y': iy, 'z': iz, 'ok': abs(ix[0] - math.cos(math.radians(30))) < 1e-12 and abs(ix[1] - 0.5) < 1e-12 and abs(iy[0] + math.cos(math.radians(30))) < 1e-12 and abs(iy[1] - 0.5) < 1e-12 and iz == (0.0, 1.0)}
    total = sum(s['length'] for s in res['plan']['segments'])
    nfit = len(res['plan']['fittings'])
    okall = r['steps']['projection']['ok'] and not chk['bad']
    for ml in (6000, 4000, 1000):
        out = S.from_network(nodes, edges, res, '4', 'SCH 40', ml, OUT + '/iso%d' % ml)
        sp = out['spools']
        edges_covered = sorted(p['from_to'] for s in sp for p in s['pipes'])
        want = sorted('%s-%s' % e for e in edges)
        fit_sum = sum(c for s in sp for c in s['fittings'].values())
        fw = sum(s['field_welds'] for s in sp); sw = sum(s['shop_welds'] for s in sp)
        over = [s['id'] for s in sp if s['total_cut_mm'] > ml + 1e-6]
        flagged = [s['id'] for s in sp if s['exceeds_max']]
        pdf = open(out['pdf'], 'rb').read(5)
        ok = (edges_covered == want and abs(sum(s['total_cut_mm'] for s in sp) - total) < 0.2 * len(edges) and fit_sum == nfit
              and fw == len(sp) - 1 and over == flagged and pdf == b'%PDF-' and out['pdf_bytes'] > 5000 and out['png_bytes'] > 5000 and out['csv_bytes'] > 200)
        # welds: fitting nodes weld every incident pipe, plain joints weld once. Here B, C, F are fittings with 2+3+2 legs = 7 welds
        ok = ok and (fw + sw == 7)
        r['steps']['spools_max%d' % ml] = {'ok': ok, 'spools': len(sp), 'cut_mm': [s['total_cut_mm'] for s in sp], 'shop': sw, 'field': fw, 'exceeding': flagged,
                                          'pdf_bytes': out['pdf_bytes'], 'png_bytes': out['png_bytes'], 'csv_bytes': out['csv_bytes'], 'fittings_per_spool': [s['fittings'] for s in sp]}
        okall = okall and ok
    # the real command Activated(): real Qt for drawing, scripted dialog answers
    import PySide
    from PySide import QtCore, QtGui
    fake = types.SimpleNamespace()
    class QInputDialog:
        @staticmethod
        def getDouble(parent, title, label, val, lo, hi, dec): return 4000.0, True
    class QFileDialog:
        @staticmethod
        def getSaveFileName(*a, **k): return OUT + '/cmd217.pdf', 'PDF'
    shown = []
    class QMessageBox:
        @staticmethod
        def information(parent, title, text): shown.append(text)
        @staticmethod
        def warning(parent, title, text): shown.append('WARN ' + text)
    fake.QInputDialog = QInputDialog; fake.QFileDialog = QFileDialog; fake.QMessageBox = QMessageBox
    stub = types.ModuleType('PySide'); stub.QtGui = QtGui; stub.QtCore = QtCore; stub.QtWidgets = fake
    real = sys.modules['PySide']; sys.modules['PySide'] = stub
    try:
        from DeltaEngineering import iso_commands as IC
        X.remember(nodes, edges, res, '4', 'SCH 40')
        IC._Cmd().Activated()
    finally:
        sys.modules['PySide'] = real
    r['steps']['command'] = {'message': shown[-1] if shown else None, 'pdf': os.path.exists(OUT + '/cmd217_iso_A3.pdf'), 'csv': os.path.exists(OUT + '/cmd217_spools.csv'),
                             'ok': bool(shown) and not shown[-1].startswith('WARN') and 'عدد الوحدات: 4' in shown[-1] and os.path.exists(OUT + '/cmd217_iso_A3.pdf')}
    okall = okall and r['steps']['command']['ok']
    r['ok'] = okall
except Exception:
    r['error'] = traceback.format_exc()[-800:]
r['done'] = True
open(OUT + '/result.json', 'w', encoding='utf-8').write(json.dumps(r, indent=2, ensure_ascii=False, default=str))
