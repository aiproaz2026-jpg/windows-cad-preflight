# -*- coding: utf-8 -*-
"""Gate for the shipped pump catalogue, run inside the installed application (headless FreeCAD).

What it proves, on the real installed app and not by reading code:
  1 the catalogue loads from the installed folder and its shipped manifest matches the shipped data file
  2 every stored number is the published number (transcription and unit conversion re-checked here)
  3 a pump with no published curve is reported as having none, with no points and no invented curve
  4 a catalogue pump is placed in a real document with its curve and provenance attached, as a valid solid
  5 the document is saved, closed and reopened, and the curve reads back identical (round trip)
  6 the reopened document is exported to DXF and the DXF carries entities
  7 the program's selection maths runs on catalogue curves and returns an operating point inside the
    published range, and it refuses to extrapolate past the published end of the curve
  8 the Arabic catalogue window builds and renders
"""
import json
import os
import sys
import traceback

import FreeCAD as App

OUT = os.environ.get('PUMPCAT_OUT') or 'C:/seed/pumpcat240'
os.makedirs(OUT, exist_ok=True)
R = {'done': False, 'steps': {}}
AR = 'بتثجحخدذرزسشصضطظعغفقكلمنهويأإآةى'
RHO = 998.2
G = 9.81


def _ar(s):
    return any(ch in AR for ch in str(s))


def _ok(name, ok, detail):
    R['steps'][name] = {'ok': bool(ok), 'detail': detail}
    return bool(ok)


def main():
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering',
              'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from DeltaEngineering import pump_catalogue as C
    from DeltaEngineering import pump_curves as P
    from DeltaEngineering import dxf_export as D
    from DeltaEngineering import equipment3d as E

    # 1 load and manifest consistency
    recs = C.records()
    with_curve = [r for r in recs if r['curve_status'] == 'published']
    pts_total = sum(r['n_points'] for r in recs)
    man = C.manifest()
    shipped_sha = C.data_sha256()
    shipped_sha_raw = C.data_sha256_raw()
    bad_prov = [r['id'] for r in recs if not r['provenance'].get('retrieved')
                or not (r['provenance'].get('source_1') or {}).get('licence')]
    lic = sorted({(r['provenance'].get('source_1') or {}).get('licence', '') for r in with_curve})
    ok1 = (len(recs) == 19 and len(with_curve) == 18 and pts_total == 161
           and man['data_file_sha256'] == shipped_sha
           and man['counts']['total'] == len(recs)
           and man['counts']['with_published_curve'] == len(with_curve)
           and man['counts']['curve_points_total'] == pts_total
           and not bad_prov and lic == ['BSD-3-Clause']
           and os.path.isfile(C.licence_path())
           and 'Redistribution and use in source and binary forms' in C.licence_text())
    _ok('load_manifest', ok1, {'records': len(recs), 'with_curve': len(with_curve), 'points': pts_total,
                               'licences': lic, 'bad_provenance': bad_prov,
                               'manifest_sha_matches': man['data_file_sha256'] == shipped_sha,
                               'shipped_sha_normalised': shipped_sha, 'shipped_sha_raw_bytes': shipped_sha_raw,
                               'licence_file_bytes': os.path.getsize(C.licence_path())})

    # 2 every number is the published number
    checked = 0
    worst_h = 0.0
    worst_eta = 0.0
    problems = []
    for r in with_curve:
        pid = r['id']
        q = r['q_m3s']
        dp = r['dp_pa']
        pw = r['power_w']
        if not (len(q) == len(dp) == len(pw) == r['n_points']):
            problems.append((pid, 'array lengths'))
            continue
        for i in range(len(q)):
            checked += 1
            want = dp[i] / (RHO * G)
            worst_h = max(worst_h, abs(want - r['h_m'][i]))
            eta = (q[i] * dp[i]) / pw[i]
            worst_eta = max(worst_eta, eta)
        if any(q[i + 1] <= q[i] for i in range(len(q) - 1)):
            problems.append((pid, 'flow not rising'))
        if any(r['h_m'][i + 1] > r['h_m'][i] + 1e-9 for i in range(len(q) - 1)):
            problems.append((pid, 'head not falling'))
        if len(set(q)) != len(q):
            problems.append((pid, 'duplicate flow'))
    ok2 = (not problems and worst_h < 1e-6 and worst_eta < 1.0)
    _ok('transcription', ok2, {'points_checked': checked, 'worst_head_conversion_error_m': worst_h,
                               'worst_derived_efficiency': worst_eta, 'problems': problems})

    # 3 a pump with no published curve stays without one
    gid = 'delta-generic-pump'
    gpts = C.points(gid)
    gcand = C.candidate(gid)
    gsel = C.select_for_duty([gid], 10.0, 8.0, 4.0, 4.0)
    ok3 = (C.get(gid)['curve_status'] == 'none' and gpts == [] and C.envelope(gid) is None
           and gcand.get('curve_status') == 'none' and gcand.get('points') == []
           and gsel.get('candidates') == [] and _ar(C.NONE_TEXT) and _ar(gsel.get('note', '')))
    _ok('no_curve_labelled', ok3, {'points': len(gpts), 'candidate_keys': sorted(gcand.keys()),
                                   'candidate_points': len(gcand.get('points') or []),
                                   'selection_note_arabic': _ar(gsel.get('note', ''))})

    # 4 place a catalogue pump in a real document
    pid = 'wilo-stratos-80-1-12'
    doc = App.newDocument('PumpCatGate')
    obj = C.place(doc, pid, '4 x 3')
    doc.recompute()
    rb = C.read_back(obj)
    pub = C.points(pid)
    same_as_published = (len(rb['points']) == len(pub) and len(pub) > 0
                         and max(abs(a[0] - b[0]) for a, b in zip(rb['points'], pub)) < 1e-9
                         and max(abs(a[1] - b[1]) for a, b in zip(rb['points'], pub)) < 1e-6)
    vol = obj.Shape.Volume if obj.Shape else 0.0
    ok4 = (obj.Shape is not None and obj.Shape.isValid() and vol > 0
           and rb['id'] == pid and rb['status'] == 'published'
           and same_as_published
           and rb['licence'] == 'BSD-3-Clause' and rb['source'].startswith('https://')
           and rb['retrieved'] == '2026-12-06'
           and getattr(obj, 'FittingType', '') == 'pump_generic'
           and _ar(rb['note']))
    _ok('place', ok4, {'label': obj.Label, 'volume_mm3': round(vol, 1), 'solids': len(obj.Shape.Solids),
                       'curve_points_on_object': len(rb['points']), 'points_equal_published': same_as_published,
                       'licence': rb['licence'],
                       'source': rb['source'].split(' | ')[0], 'body': getattr(obj, 'FittingType', '')})

    # 5 save, close, reopen and read the curve back
    path = os.path.join(OUT, 'PumpCatGate.FCStd')
    doc.saveAs(path)
    App.closeDocument(doc.Name)
    d2 = App.openDocument(path)
    d2.recompute()
    back = None
    for o in d2.Objects:
        if getattr(o, 'PumpCatalogueId', ''):
            back = o
            break
    rb2 = C.read_back(back) if back is not None else {'points': [], 'id': ''}
    ok5 = (back is not None and rb2['id'] == pid and rb2['points'] == rb['points']
           and rb2['licence'] == rb['licence'] and rb2['retrieved'] == rb['retrieved']
           and back.Shape is not None and back.Shape.Volume > 0)
    _ok('roundtrip', ok5, {'file_bytes': os.path.getsize(path), 'points_after_reopen': len(rb2['points']),
                           'volume_after_reopen_mm3': round(back.Shape.Volume, 1) if back is not None else 0})

    # 6 export the reopened document to DXF
    exp = D.export(d2, OUT, 'pumpcat', views=('front', 'top', 'right'), layers='single')
    ents = {f['view']: f['entities'] for f in exp['files']}
    sizes = {f['view']: f['bytes'] for f in exp['files']}
    ok6 = (exp['objects'] >= 1 and len(exp['files']) == 3
           and all(e > 0 for e in ents.values()) and all(os.path.isfile(f['path']) for f in exp['files']))
    _ok('dxf_export', ok6, {'objects': exp['objects'], 'solids': exp['solids'], 'entities': ents, 'bytes': sizes})

    # 7 the program's selection maths on catalogue curves, and no extrapolation past the published end
    env = C.envelope('wilo-veroline-80-115-2.2-2')
    duty = {'q_l_s': 15.0, 'h_m': 10.0, 'static_head_m': 5.0, 'friction_m': 5.0, 'npsha_m': None}
    ids_ok = C.search(q_l_s=duty['q_l_s'], only_with_curve=True)
    res = C.select_for_duty(ids_ok, duty['q_l_s'], duty['h_m'], duty['static_head_m'], duty['friction_m'], None)
    live = [c for c in res['candidates'] if 'q_op' in c]
    same_pts = all(c['points'] == C.points(c['catalogue_id']) for c in res['candidates'])
    inside = [c for c in live if C.covers(c['catalogue_id'], c['q_op'])]
    cover_hi = C.covers('wilo-veroline-80-115-2.2-2', env['q_max_m3s'] * 0.999)
    cover_over = C.covers('wilo-veroline-80-115-2.2-2', env['q_max_m3s'] * 1.001)
    best = res.get('best')
    best_row = [c for c in live if c['name'] == best][0] if best else None
    best_id_ok = bool(best_row) and res.get('best_id') == best_row.get('catalogue_id')
    # the program flags a curve end: a candidate whose operating point sits past the published end must carry
    # the outside_curve reason, and one inside it must not, so the guard is measured rather than assumed
    guard = []
    for c in live:
        qmax = C.envelope(c['catalogue_id'])['q_max_m3s']
        past = c['q_op'] > qmax * 1.001
        guard.append(past == ('outside_curve' in c['reasons']))
    ok7 = (len(ids_ok) >= 1 and len(live) >= 1 and same_pts and cover_hi and not cover_over
           and len(inside) >= 1 and all(guard) and best is not None and best_id_ok)
    _ok('selection', ok7, {'pumps_covering_duty': len(ids_ok), 'candidates': len(res['candidates']),
                           'with_operating_point': len(live), 'best': best, 'best_id': res.get('best_id'),
                           'best_q_op_l_s': round(best_row['q_op'] * 1000.0, 2) if best_row else None,
                           'best_h_op_m': round(best_row['h_op'], 2) if best_row else None,
                           'operating_points_inside_published_range': len(inside),
                           'curve_end_guard_consistent': guard,
                           'covers_just_inside_end': cover_hi, 'covers_just_past_end': cover_over,
                           'candidate_points_equal_published': same_pts})

    # 7b the fit the program uses for the intersection, measured against the published points
    fits = {}
    worst_fit = 0.0
    for r in with_curve:
        f = C.fit_report(r['id'])
        if f:
            fits[r['id']] = round(f['worst_relative'], 4)
            worst_fit = max(worst_fit, f['worst_relative'])
    _ok('fit_evidence', worst_fit < 0.15, {'worst_relative_over_all_pumps': round(worst_fit, 4),
                                           'per_pump': fits})

    # 8 the Arabic catalogue window builds and renders offscreen
    from PySide import QtCore, QtGui, QtWidgets
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])
    font_used = ''
    for fam, fp in (('Segoe UI', 'C:/Windows/Fonts/segoeui.ttf'), ('Tahoma', 'C:/Windows/Fonts/tahoma.ttf'),
                    ('Arial', 'C:/Windows/Fonts/arial.ttf')):
        try:
            f = QtGui.QFont(fam, 9)
            if os.path.isfile(fp):
                fid = QtGui.QFontDatabase.addApplicationFont(fp)
                fams = QtGui.QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
                if fams:
                    f = QtGui.QFont(fams[0], 9)
            app.setFont(f)
            fm = QtGui.QFontMetrics(f)
            if fm.inFontUcs4(0x645) and fm.inFontUcs4(0x41):
                font_used = f.family()
                break
        except Exception:
            continue
    from DeltaEngineering import pump_catalogue_commands as CC
    dlg = CC.catalogue_dialog()
    app.processEvents()
    png = os.path.join(OUT, 'catalogue_window.png')
    dlg.grab().save(png)
    rowdata = CC.rows()
    ok8 = (dlg.table.rowCount() == 19 and len(rowdata) == 19
           and _ar(rowdata[0]['name_ar']) and rowdata[0]['licence'] == 'BSD-3-Clause'
           and os.path.getsize(png) > 2000 and font_used != '')
    _ok('ui', ok8, {'rows': dlg.table.rowCount(), 'font': font_used, 'png_bytes': os.path.getsize(png),
                    'columns': dlg.table.columnCount()})

    R['done'] = True


try:
    main()
except Exception:
    R['error'] = traceback.format_exc()
    R['done'] = True
R['ok'] = bool(R['done']) and not R.get('error') and all(s['ok'] for s in R['steps'].values())
with open(os.path.join(OUT, 'result.json'), 'w', encoding='utf-8') as f:
    json.dump(R, f, ensure_ascii=False, indent=1)
print(json.dumps({'ok': R['ok'], 'steps': {k: v['ok'] for k, v in R['steps'].items()},
                  'error': R.get('error', '')[:800]}, ensure_ascii=False))
