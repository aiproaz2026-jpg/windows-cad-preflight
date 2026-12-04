# -*- coding: utf-8 -*-
"""Isometric pipe drawing with spool split and per-spool bill of materials. GPL-3.0-or-later.

Input is the pipe network the program already builds (nodes, edges, fittings, straight segments with cut lengths).
Spool rule (a plain, stated rule, not a fabrication standard): pipes are grouped into connected spools in depth-first
order from a start node, and a spool takes the next pipe only while the sum of its cut lengths stays within the maximum
spool length the user typed. Every fitting goes to the spool of the pipe it was reached by. A weld between pieces of
the same spool is a shop weld, a weld between two spools is a field weld. Generic drawing, not a design: the user
sets the maximum length, and a qualified engineer or fabricator must check it before use.
Projection: x_iso = (x - y) cos 30, y_iso = z + (x + y) sin 30 (true isometric axes, equal foreshortening)."""
import math, csv, os

C30, S30 = math.cos(math.radians(30)), math.sin(math.radians(30))
KIND_AR = {'tee_eq': 'تي متساوي', 'elbow90lr': 'كوع 90 درجة نصف قطر طويل', 'elbow90sr': 'كوع 90 درجة نصف قطر قصير',
           'elbow45': 'كوع 45 درجة', 'reducer_con': 'مخفّض متحد المحور', 'reducer_ecc': 'مخفّض لامركزي'}
COLORS = ['#1a3d80', '#b5530a', '#1b7a3a', '#8a1f7a', '#0e7c86', '#9c7a00', '#a31515', '#444444']


def iso(p):
    x, y, z = p
    return ((x - y) * C30, z + (x + y) * S30)


def split_spools(nodes, edges, fittings, lengths, max_len, start=None):
    """nodes {n:(x,y,z)}, edges [(a,b)], fittings {node: kind}, lengths {(a,b): cut length mm}, max_len mm.
    Returns {'spools': [...], 'edge_spool': {(a,b): id}, 'node_spool': {node: id}, 'welds': [...]}."""
    if max_len <= 0:
        raise ValueError('max spool length must be positive')
    adj = {n: [] for n in nodes}
    for a, b in edges:
        adj[a].append(b); adj[b].append(a)
    if start is None:
        start = sorted(n for n in nodes if len(adj[n]) == 1)[0] if any(len(v) == 1 for v in adj.values()) else sorted(nodes)[0]
    key = lambda a, b: (a, b) if (a, b) in lengths else (b, a)
    spools = []   # each: {'id','edges':[], 'len':0.0}
    edge_sp = {}; node_sp = {}; seen_edges = set(); seen_nodes = {start}
    def new_spool():
        s = {'id': 'S%d' % (len(spools) + 1), 'edges': [], 'len': 0.0, 'exceeds': False}; spools.append(s); return s
    stack = [(start, None)]
    while stack:
        n, cur = stack.pop()
        for m in sorted(adj[n], reverse=True):
            k = key(n, m)
            if k in seen_edges:
                continue
            seen_edges.add(k)
            ln = lengths[k]
            sp = cur
            if sp is None or sp['len'] + ln > max_len + 1e-9:
                sp = new_spool()
            sp['edges'].append(k); sp['len'] += ln
            if sp['len'] > max_len + 1e-9:
                sp['exceeds'] = True
            edge_sp[k] = sp['id']
            if m not in node_sp:
                node_sp[m] = sp['id']
            if n not in node_sp:
                node_sp[n] = sp['id']
            if m not in seen_nodes:
                seen_nodes.add(m); stack.append((m, sp))
    if len(seen_edges) != len(set(key(a, b) for a, b in edges)):
        raise ValueError('network is not connected: spool split needs one connected network')
    # welds: a fitting node has one weld per incident pipe; a plain two-pipe joint has one weld in total
    welds = []
    for n in nodes:
        deg = len(adj[n])
        if deg == 1:
            continue
        if deg == 2 and n not in fittings:
            e1, e2 = key(n, adj[n][0]), key(n, adj[n][1])
            if edge_sp[e1] == edge_sp[e2]:
                welds.append({'node': n, 'edge': e1, 'spool': edge_sp[e1], 'kind': 'shop'})
            else:
                e = e1 if edge_sp[e1] != node_sp[n] else e2
                welds.append({'node': n, 'edge': e, 'spool': edge_sp[e], 'kind': 'field'})
            continue
        for m in adj[n]:
            k = key(n, m)
            welds.append({'node': n, 'edge': k, 'spool': edge_sp[k], 'kind': 'shop' if edge_sp[k] == node_sp[n] else 'field'})
    return {'spools': spools, 'edge_spool': edge_sp, 'node_spool': node_sp, 'welds': welds, 'start': start}


def spool_bom(split, fittings, nps, sch, segments):
    """segments: [{'a','b','length'}]. Returns list of per-spool dicts with pipe rows, fitting counts, weld counts."""
    seglen = {}
    for s in segments:
        seglen[(s['a'], s['b'])] = s['length']
    out = []
    for sp in split['spools']:
        pipes = [{'tag': 'P%d' % (i + 1), 'from_to': '%s-%s' % k, 'nps': nps, 'sch': sch, 'cut_mm': round(seglen[k], 1)} for i, k in enumerate(sp['edges'])]
        fit = {}
        for n, sid in split['node_spool'].items():
            if sid == sp['id'] and n in fittings:
                fit[fittings[n]] = fit.get(fittings[n], 0) + 1
        sh = sum(1 for w in split['welds'] if w['spool'] == sp['id'] and w['kind'] == 'shop')
        fw = sum(1 for w in split['welds'] if w['spool'] == sp['id'] and w['kind'] == 'field')
        out.append({'id': sp['id'], 'pipes': pipes, 'fittings': fit, 'shop_welds': sh, 'field_welds': fw,
                    'total_cut_mm': round(sum(p['cut_mm'] for p in pipes), 1), 'exceeds_max': sp['exceeds']})
    return out


def bom_csv(path, bom, nps, sch, max_len):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['جدول مواد الوحدات المسبقة التصنيع (NPS %s، %s)' % (nps, sch), 'أقصى طول للوحدة (مم)', max_len])
        w.writerow(['الوحدة', 'البند', 'الوصف', 'من-إلى', 'الكمية', 'طول القص (مم)'])
        for s in bom:
            for p in s['pipes']:
                w.writerow([s['id'], p['tag'], 'ماسورة NPS %s %s' % (p['nps'], p['sch']), p['from_to'], 1, p['cut_mm']])
            for k, c in s['fittings'].items():
                w.writerow([s['id'], 'وصلة', KIND_AR.get(k, k) + ' NPS ' + str(nps), '', c, ''])
            w.writerow([s['id'], 'لحام', 'لحام ورشة', '', s['shop_welds'], ''])
            w.writerow([s['id'], 'لحام', 'لحام موقع', '', s['field_welds'], ''])
            w.writerow([s['id'], 'المجموع', 'إجمالي طول القص', '', '', s['total_cut_mm']])
    return os.path.getsize(path)


def _qt():
    try:
        from PySide import QtCore, QtGui
    except ImportError:
        from PySide6 import QtCore, QtGui
    return QtCore, QtGui


_APP = []


def ensure_app(font='Tahoma'):
    """Qt application for PDF drawing (offscreen fallback) and a font that has Arabic letters (Tahoma or Arial from Windows)."""
    QtCore, QtGui = _qt()
    if QtGui.QGuiApplication.instance() is None:
        try:
            _APP.append(QtGui.QGuiApplication([]))
        except Exception:
            os.environ['QT_QPA_PLATFORM'] = 'offscreen'
            _APP.append(QtGui.QGuiApplication([]))
    wd = os.environ.get('WINDIR', 'C:/Windows')
    for fn in ('tahoma.ttf', 'arial.ttf', 'segoeui.ttf'):
        pth = os.path.join(wd, 'Fonts', fn)
        if os.path.exists(pth):
            fid = QtGui.QFontDatabase.addApplicationFont(pth)
            fam = QtGui.QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
            if fam:
                return fam[0]
    return font


def _paint(p, w, h, nodes, edges, fittings, segments, bom, split, nps, sch, max_len, font, title):
    QtCore, QtGui = _qt()
    import math as m
    info = {'spools': len(bom)}
    p.fillRect(QtCore.QRectF(0, 0, w, h), QtGui.QColor('white')); p.setRenderHint(QtGui.QPainter.Antialiasing, True)
    p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 1.5)); p.setBrush(QtCore.Qt.NoBrush); p.drawRect(QtCore.QRectF(20, 20, w - 40, h - 40))
    panel_w = 430.0
    pts2 = dict((n, iso(v)) for n, v in nodes.items())
    xs = [q[0] for q in pts2.values()]; ys = [q[1] for q in pts2.values()]
    pad = 700.0
    x0, x1, y0, y1 = min(xs) - pad, max(xs) + pad, min(ys) - pad, max(ys) + pad
    area = (50.0, 90.0, w - panel_w - 110.0, h - 180.0)
    sc = min(area[2] / (x1 - x0), area[3] / (y1 - y0))
    X = lambda x: area[0] + (x - x0) * sc
    Y = lambda y: area[1] + area[3] - (y - y0) * sc
    P = dict((n, (X(q[0]), Y(q[1]))) for n, q in pts2.items())
    col = {}
    for i, s in enumerate(bom):
        col[s['id']] = QtGui.QColor(COLORS[i % len(COLORS)])
    segd = dict(((s['a'], s['b']), s) for s in segments)
    # pipes: draw whole node-to-node run lightly (fitting setbacks are small), then the cut part heavily
    for k, spid in split['edge_spool'].items():
        a, b = k
        pen = QtGui.QPen(col[spid], 3.2); pen.setCapStyle(QtCore.Qt.FlatCap); p.setPen(pen)
        p.drawLine(QtCore.QPointF(*P[a]), QtCore.QPointF(*P[b]))
    # cut length labels along each pipe
    p.setFont(QtGui.QFont(font, 8)); fm = QtGui.QFontMetricsF(p.font())
    for k, spid in split['edge_spool'].items():
        a, b = k
        ax, ay = P[a]; bx, by = P[b]
        ang = m.degrees(m.atan2(by - ay, bx - ax))
        if ang > 90 or ang < -90:
            ang += 180
        txt = '%d' % round(segd[k]['length'])
        tw = fm.horizontalAdvance(txt) + 6
        p.save(); p.translate((ax + bx) / 2.0, (ay + by) / 2.0); p.rotate(ang)
        p.fillRect(QtCore.QRectF(-tw / 2, -17, tw, 12), QtGui.QColor('white')); p.setPen(QtGui.QColor('#222222'))
        p.drawText(QtCore.QRectF(-tw / 2, -17, tw, 12), int(QtCore.Qt.AlignCenter), txt); p.restore()
    # fittings: ring with a mark
    for n, kind in fittings.items():
        x, y = P[n]
        p.setPen(QtGui.QPen(QtGui.QColor('#7a1f10'), 1.4)); p.setBrush(QtGui.QColor('white'))
        p.drawEllipse(QtCore.QPointF(x, y), 6.0, 6.0)
        p.drawLine(QtCore.QPointF(x - 3, y - 3), QtCore.QPointF(x + 3, y + 3)); p.drawLine(QtCore.QPointF(x - 3, y + 3), QtCore.QPointF(x + 3, y - 3))
    # field welds: filled diamond on the pipe, 12 px from the node along the pipe
    nfw = 0
    for wd in split['welds']:
        if wd['kind'] != 'field':
            continue
        a, b = wd['edge']; n = wd['node']; o = b if a == n else a
        nx_, ny_ = P[n]; ox, oy = P[o]; L = m.hypot(ox - nx_, oy - ny_) or 1.0
        fx, fy = nx_ + (ox - nx_) / L * 14, ny_ + (oy - ny_) / L * 14
        p.setPen(QtGui.QPen(QtGui.QColor('black'), 1)); p.setBrush(QtGui.QColor('black'))
        p.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(fx, fy - 5), QtCore.QPointF(fx + 5, fy), QtCore.QPointF(fx, fy + 5), QtCore.QPointF(fx - 5, fy)])); nfw += 1
    info['field_weld_marks'] = nfw
    # spool tags: circle with id on the first pipe of each spool, offset from the line
    p.setFont(QtGui.QFont(font, 9, QtGui.QFont.Bold))
    for s in bom:
        sp = [x for x in split['spools'] if x['id'] == s['id']][0]
        a, b = sp['edges'][0]
        mx, my = P[a][0] + (P[b][0] - P[a][0]) * 0.22, P[a][1] + (P[b][1] - P[a][1]) * 0.22
        dx, dy = P[b][0] - P[a][0], P[b][1] - P[a][1]; L = m.hypot(dx, dy) or 1.0
        tx, ty = mx + (-dy / L) * 26, my + (dx / L) * 26
        p.setPen(QtGui.QPen(col[s['id']], 1.6)); p.setBrush(QtGui.QColor('white'))
        p.drawLine(QtCore.QPointF(mx, my), QtCore.QPointF(tx, ty)); p.drawEllipse(QtCore.QPointF(tx, ty), 13, 13)
        p.setPen(col[s['id']]); p.drawText(QtCore.QRectF(tx - 13, ty - 9, 26, 18), int(QtCore.Qt.AlignCenter), s['id'])
    # node names
    p.setFont(QtGui.QFont(font, 8)); p.setPen(QtGui.QColor('#555555'))
    for n, q in P.items():
        p.drawText(QtCore.QPointF(q[0] + 7, q[1] - 7), n)
    # axes legend (bottom-left of the drawing area)
    ox, oy = area[0] + 40, area[1] + area[3] - 20
    p.setPen(QtGui.QPen(QtGui.QColor('#333333'), 1.2)); p.setFont(QtGui.QFont(font, 8))
    for lab, vec in (('X', (C30, S30)), ('Y', (-C30, S30)), ('Z', (0.0, 1.0))):
        p.drawLine(QtCore.QPointF(ox, oy), QtCore.QPointF(ox + vec[0] * 40, oy - vec[1] * 40)); p.drawText(QtCore.QPointF(ox + vec[0] * 44 - 3, oy - vec[1] * 44 - 2), lab)
    # panel: title, BOM per spool
    px = w - panel_w - 40.0
    p.setFont(QtGui.QFont(font, 12, QtGui.QFont.Bold)); p.setPen(QtGui.QColor('#111111'))
    p.drawText(QtCore.QRectF(px, 36, panel_w, 24), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), title)
    p.setFont(QtGui.QFont(font, 9)); ty = 66.0
    p.drawText(QtCore.QRectF(px, ty, panel_w, 18), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), 'المقاس NPS %s، %s، أقصى طول للوحدة %d مم' % (nps, sch, round(max_len))); ty += 22
    for s in bom:
        p.setPen(QtGui.QPen(col[s['id']], 0.8)); p.setBrush(QtCore.Qt.NoBrush)
        rows = [('h', 'الوحدة %s: طول القص %.1f مم' % (s['id'], s['total_cut_mm']))]
        rows += [('p', q) for q in s['pipes']]
        if s['fittings']:
            rows.append(('t', 'وصلات: ' + '، '.join('%s (العدد %d)' % (KIND_AR.get(k, k), c) for k, c in s['fittings'].items())))
        rows.append(('t', 'لحام ورشة %d، لحام موقع %d' % (s['shop_welds'], s['field_welds']) + ('، تتجاوز الحد' if s['exceeds_max'] else '')))
        hh = 15.0 * len(rows) + 6
        p.drawRect(QtCore.QRectF(px, ty, panel_w, hh))
        for i, (kind, val) in enumerate(rows):
            yy = ty + 3 + 15 * i
            if kind == 'p':
                # one cell per column, each cell has one kind of text, so the order never depends on bidi rules
                p.setFont(QtGui.QFont(font, 9)); p.setPen(QtGui.QColor('#111111'))
                p.drawText(QtCore.QRectF(px + panel_w - 70, yy, 64, 15), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), val['tag'])
                p.drawText(QtCore.QRectF(px + panel_w - 170, yy, 90, 15), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), val['from_to'])
                p.drawText(QtCore.QRectF(px + 40, yy, 70, 15), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), '%.1f' % val['cut_mm'])
                p.drawText(QtCore.QRectF(px + 114, yy, 40, 15), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), 'مم')
            else:
                p.setFont(QtGui.QFont(font, 9, QtGui.QFont.Bold if kind == 'h' else QtGui.QFont.Normal)); p.setPen(col[s['id']] if kind == 'h' else QtGui.QColor('#111111'))
                p.drawText(QtCore.QRectF(px + 4, yy, panel_w - 8, 15), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), val)
        ty += hh + 8
    p.setPen(QtGui.QColor('#111111')); p.setFont(QtGui.QFont(font, 8))
    for ln in ('◆ = لحام موقع (بين وحدتين)، الأرقام على المواسير = طول القص بالمليمتر (حقيقي وليس بمقياس الرسم)',
               'رسم توضيحي عام وليس تصميماً: يجب أن يراجعه مهندس أو مصنّع مؤهل قبل الاستخدام.',
               'أبعاد الوصلات من جداول ASME B16.9 المنشورة (مكتبة الوصلات في البرنامج).'):
        p.drawText(QtCore.QRectF(px, ty, panel_w, 34), int(QtCore.Qt.AlignRight | QtCore.Qt.TextWordWrap), ln); ty += 38
    return info


def draw_pdf(path, nodes, edges, fittings, segments, bom, split, nps, sch, max_len, font='Tahoma', title='رسم أيزومتري للمواسير'):
    QtCore, QtGui = _qt()
    font = ensure_app(font)
    wr = QtGui.QPdfWriter(path)
    wr.setPageSize(QtGui.QPageSize(QtGui.QPageSize.A3)); wr.setPageOrientation(QtGui.QPageLayout.Landscape)
    wr.setResolution(72); wr.setTitle(title)
    p = QtGui.QPainter()
    if not p.begin(wr):
        raise IOError('Cannot start PDF writer')
    try:
        info = _paint(p, float(wr.width()), float(wr.height()), nodes, edges, fittings, segments, bom, split, nps, sch, max_len, font, title)
    finally:
        p.end()
    info['bytes'] = os.path.getsize(path)
    return info


def draw_png(path, nodes, edges, fittings, segments, bom, split, nps, sch, max_len, font='Tahoma', title='رسم أيزومتري للمواسير', scale=1.5):
    """Same drawing as the PDF, rendered to a PNG so it can be looked at (A3 landscape at 72 dpi times scale)."""
    QtCore, QtGui = _qt()
    font = ensure_app(font)
    w, h = 1190, 842
    img = QtGui.QImage(int(w * scale), int(h * scale), QtGui.QImage.Format_RGB32)
    p = QtGui.QPainter(img); p.scale(scale, scale)
    try:
        _paint(p, float(w), float(h), nodes, edges, fittings, segments, bom, split, nps, sch, max_len, font, title)
    finally:
        p.end()
    img.save(path)
    return os.path.getsize(path)


def from_network(nodes_vec, edges, res, nps, sch, max_len, stem, start=None, font='Tahoma'):
    """res is the dict returned by network.build (res['plan'] holds fittings and segments). Writes stem_iso_A3.pdf and stem_spools.csv."""
    nodes = dict((n, (v.x, v.y, v.z)) for n, v in nodes_vec.items())
    fit = dict((n, f['kind']) for n, f in res['plan']['fittings'].items())
    segs = [{'a': s['a'], 'b': s['b'], 'length': s['length']} for s in res['plan']['segments']]
    lengths = dict(((s['a'], s['b']), s['length']) for s in segs)
    split = split_spools(nodes, edges, fit, lengths, max_len, start)
    bom = spool_bom(split, fit, nps, sch, segs)
    info = draw_pdf(stem + '_iso_A3.pdf', nodes, edges, fit, segs, bom, split, nps, sch, max_len, font)
    png = draw_png(stem + '_iso_A3.png', nodes, edges, fit, segs, bom, split, nps, sch, max_len, font)
    csvb = bom_csv(stem + '_spools.csv', bom, nps, sch, max_len)
    return {'pdf': stem + '_iso_A3.pdf', 'csv': stem + '_spools.csv', 'pdf_bytes': info['bytes'], 'csv_bytes': csvb, 'png': stem + '_iso_A3.png', 'png_bytes': png, 'spools': bom, 'split': split, 'field_weld_marks': info['field_weld_marks']}
