# -*- coding: utf-8 -*-
"""CI diagnostic: why do PLC wires W1,W3,W4,W7,W8 fall back to 'no path'? Evidence only.
Headless FreeCAD, CI only. GPL-3.0-or-later."""
import sys, json, os, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/diag194'; os.makedirs(OUT, exist_ok=True)
res = {'done': False}
try:
    from DeltaEngineering import wire_route as R
    res['has_soft'] = hasattr(R, '_route_soft')
    try:
        from DeltaEngineering import term_ends2 as TE
        TE.install()
    except Exception:
        pass
    R.uninstall()
    d = App.openDocument('C:/seed/plc.FCStd')
    d.recompute()
    ctx = R._ctx(d)
    rects = ctx['rects']; index = ctx['index']
    res['n_rects'] = len(rects)
    res['rects'] = [[round(v, 1) for v in r] for r in rects]
    res['n_labels'] = len(ctx['labels'])
    res['consts'] = {k: getattr(R, k) for k in ('STUB', 'LANE', 'BEND', 'LOOP_MAX', 'LOOP_SLACK', 'MAX_POPS') if hasattr(R, k)}
    done = []
    rows = []
    wl = [o for o in d.Objects if hasattr(o, 'SourceTerminal') and o.SourceDevice and o.TargetDevice]
    def _len(o):
        e = R._ends(o, rects, index, ctx)
        return abs(e[0][0] - e[1][0]) + abs(e[0][1] - e[1][1])
    wl.sort(key=_len)
    res['order'] = [o.WireId for o in wl]
    for obj in wl:
        pa, pb, da, db, ia, ib, la, lb = R._ends(obj, rects, index, ctx)
        labs = R._labels(d, pa, pb, R._label_zone(la, lb))
        row = {'wire': obj.WireId, 'pa': pa, 'pb': pb, 'da': da, 'db': db, 'ia': ia, 'ib': ib, 'la': la, 'lb': lb,
               'n_label_obstacles': len(labs), 'used': len(done)}
        def attempt(name, obstacles, used, **kw):
            try:
                pts, ok, why = R.route_ex(pa, pb, da, db, obstacles, used, a_stub=kw.pop('a_stub', la),
                                          b_stub=kw.pop('b_stub', lb), **kw)
                row[name] = [ok, why, [(round(x, 1), round(y, 1)) for x, y in pts]]
            except Exception as e:
                row[name] = 'ERR ' + repr(e)
        attempt('base', rects + labs, done)
        attempt('rects_only_used', rects, done)
        attempt('rects_only_no_used', rects, [])
        attempt('rects_only_no_stub_used', rects, [u for u in done if not (len(u) == 2 and u[1] == 'stub')])
        def _bb(u):
            (x1, y1), (x2, y2) = u[0]
            return (min(x1, x2), min(y1, y2), max(x1, x2), max(y1, y2))
        attempt('rects_only_used_near_ends', rects, [u for u in done if R._near_box(pa, _bb(u), 60.0) or R._near_box(pb, _bb(u), 60.0)])
        attempt('rects_only_short_stub', rects, done, a_stub=6.0, b_stub=6.0)
        # blocked-endpoint checks
        sa, ea = R._stub(pa, R._unit(da), rects + labs, ia, la, done)
        sb, eb = R._stub(pb, R._unit(db), rects + labs, ib, lb, done)
        row['n_used_stub_flag'] = sum(1 for u in done if len(u) == 2 and u[1] == 'stub'); row['stub_a'] = [sa, ea]; row['stub_b'] = [sb, eb]
        rows.append(row)
        # keep the same cumulative state as the real run: write the base result then mark it
        pts, ok, why = R._route_soft(pa, pb, da, db, rects, labs, done, a_stub=la, b_stub=lb)
        R._write(obj, pts)
        fa = ia >= 0 and bool(R._fan(obj.SourceDevice, rects[ia], ctx))
        fb = ib >= 0 and bool(R._fan(obj.TargetDevice, rects[ib], ctx))
        done += R._marks(R.segments(obj.Shape), fa, fb)
    res['rows'] = rows
    res['done'] = True
except Exception:
    res['error'] = traceback.format_exc()
json.dump(res, open(OUT + '/result.json', 'w', encoding='utf-8'), ensure_ascii=False, indent=1, default=str)
print(json.dumps({'done': res['done'], 'error': res.get('error')}))
