"""Interference (collision) check and parts list for assemblies. GPL-3.0-or-later.
Geometric check on the solids as they are placed now: pairwise boolean common volume. It finds overlapping
solids and touching solids. It does not check clearances, tolerances, fits, motion paths or loads."""
import csv
import FreeCAD as App

VOL_TOL = 1e-3      # mm^3: common volume at or below this is not counted as an overlap
TOUCH_TOL = 1e-6    # mm: distance at or below this counts as touching


def _solids(objs):
    return [o for o in objs if hasattr(o, 'Shape') and not o.Shape.isNull() and o.Shape.Volume > 0]


def interference(objs, vol_tol=VOL_TOL, touch_tol=TOUCH_TOL):
    """Return a list of dicts for every pair: a, b (labels), status 'overlap' | 'touch', volume (mm^3, overlap only).
    Pairs that are apart are not listed. Bounding boxes are used only to skip pairs that cannot meet."""
    objs = _solids(objs)
    rows = []
    for i in range(len(objs)):
        for j in range(i + 1, len(objs)):
            a, b = objs[i], objs[j]
            ba, bb = a.Shape.BoundBox, b.Shape.BoundBox
            if ba.XMax < bb.XMin - touch_tol or bb.XMax < ba.XMin - touch_tol or ba.YMax < bb.YMin - touch_tol or bb.YMax < ba.YMin - touch_tol or ba.ZMax < bb.ZMin - touch_tol or bb.ZMax < ba.ZMin - touch_tol:
                continue
            try:
                v = a.Shape.common(b.Shape).Volume
            except Exception as e:
                rows.append({'a': a.Label, 'b': b.Label, 'status': 'error', 'volume': 0.0, 'note': str(e)[:120]})
                continue
            if v > vol_tol:
                rows.append({'a': a.Label, 'b': b.Label, 'status': 'overlap', 'volume': v})
                continue
            try:
                d = a.Shape.distToShape(b.Shape)[0]
            except Exception:
                d = None
            if d is not None and d <= touch_tol:
                rows.append({'a': a.Label, 'b': b.Label, 'status': 'touch', 'volume': 0.0})
    return rows


def parts_list(objs):
    """Grouped parts list. Identical parts (same shape type, volume and bounding box to 0.01) are counted together.
    Columns: item, name, qty, volume_mm3, size_x, size_y, size_z (mm, bounding box in world axes)."""
    groups = {}
    order = []
    for o in _solids(objs):
        s = o.Shape
        bb = s.BoundBox
        key = (s.ShapeType, round(s.Volume, 2), round(bb.XLength, 2), round(bb.YLength, 2), round(bb.ZLength, 2))
        if key not in groups:
            groups[key] = {'name': o.Label, 'qty': 0, 'volume_mm3': s.Volume, 'size': (bb.XLength, bb.YLength, bb.ZLength), 'labels': []}
            order.append(key)
        groups[key]['qty'] += 1
        groups[key]['labels'].append(o.Label)
    rows = []
    for n, k in enumerate(order, 1):
        g = groups[k]
        rows.append({'item': n, 'name': g['name'], 'qty': g['qty'], 'volume_mm3': round(g['volume_mm3'], 2),
                     'size_x': round(g['size'][0], 2), 'size_y': round(g['size'][1], 2), 'size_z': round(g['size'][2], 2),
                     'labels': g['labels']})
    return rows


HEAD_AR = ['البند', 'الاسم', 'العدد', 'الحجم (مم3)', 'الطول س (مم)', 'العرض ص (مم)', 'الارتفاع ع (مم)']


def write_csv(rows, path):
    """UTF-8 with BOM so Excel shows the Arabic headers correctly."""
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(HEAD_AR)
        for r in rows:
            w.writerow([r['item'], r['name'], r['qty'], r['volume_mm3'], r['size_x'], r['size_y'], r['size_z']])
    return path


def summary_ar(rows):
    ov = [r for r in rows if r['status'] == 'overlap']
    tc = [r for r in rows if r['status'] == 'touch']
    er = [r for r in rows if r['status'] == 'error']
    if not rows:
        return 'لا يوجد تداخل ولا تلامس بين القطع المحددة (فحص هندسي للمجسمات في أماكنها الحالية فقط)'
    lines = []
    for r in ov:
        lines.append('تداخل: %s مع %s بحجم %.2f مم3' % (r['a'], r['b'], r['volume']))
    for r in tc:
        lines.append('تلامس: %s مع %s' % (r['a'], r['b']))
    for r in er:
        lines.append('تعذر الفحص: %s مع %s' % (r['a'], r['b']))
    return '\n'.join(lines)
