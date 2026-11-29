# -*- coding: utf-8 -*-
"""v155: Arabic A3 plan PDF (Qt, dimensions, title block, illustrative fitting symbols; falls back to the old Latin-only writer). Export of the last built pipe network: A3 plan PDF and CSV schedule (Arabic headers, UTF-8 with BOM). GPL-3.0-or-later."""
import math, csv, os
import FreeCAD as App

LAST = {}


def remember(nodes, edges, res, nps, sch):
    LAST.clear(); LAST.update(nodes=nodes, edges=edges, res=res, nps=nps, sch=sch)


def _label_offset(nodes, edges, n):
    dirs = []
    cx = sum(v.x for v in nodes.values()) / max(1, len(nodes)); cy = sum(v.y for v in nodes.values()) / max(1, len(nodes))
    for a, b in edges:
        if n in (a, b):
            o = b if a == n else a
            dx, dy = nodes[o].x - nodes[n].x, nodes[o].y - nodes[n].y
            dirs.append(math.atan2(dy, dx))
            # direction of this edge's dimension line (outward from the plan centre), so labels avoid its arrowheads
            px, py = -dy, dx
            mx, my = (nodes[a].x + nodes[b].x) / 2.0 - cx, (nodes[a].y + nodes[b].y) / 2.0 - cy
            if px * mx + py * my < 0:
                px, py = -px, -py
            if math.hypot(px, py) > 1e-9:
                dirs.append(math.atan2(py, px))
    best, bs = (6, 6), -1
    for ox, oy in ((6, 6), (-62, 6), (6, -12), (-62, -12), (6, 0), (-62, 0)):
        ang = math.atan2(oy + 4, ox + 12 if ox > 0 else -20)
        s = min([abs(math.atan2(math.sin(ang - d), math.cos(ang - d))) for d in dirs] or [3.0])
        if s > bs + 1e-9:
            bs, best = s, (ox, oy)
    return best


def plan_pdf_minipdf(path, nodes, edges, res, nps, sch, rows, cnt, tot, title='Pipe network plan'):
    from . import minipdf
    pw, ph = 1190.55, 841.89
    xs = [v.x for v in nodes.values()]; ys = [v.y for v in nodes.values()]
    x0, x1, y0, y1 = min(xs) - 500, max(xs) + 500, min(ys) - 500, max(ys) + 500
    sc = min((pw - 440) / (x1 - x0), (ph - 140) / (y1 - y0)); ox, oy = 40, 80
    X = lambda x: ox + (x - x0) * sc
    Y = lambda y: oy + (y - y0) * sc
    pg = minipdf.Page(pw, ph); pg.rect(20, 20, pw - 40, ph - 40, 1.5)
    for s in res['plan']['segments']:
        a = s['start']; b = a + s['dir'] * s['length']
        pg.line([(X(a.x), Y(a.y)), (X(b.x), Y(b.y))], 2.2, (0.1, 0.25, 0.5))
    for n in res['plan']['fittings']:
        p = nodes[n]
        pg.line([(X(p.x) - 4, Y(p.y) - 4), (X(p.x) + 4, Y(p.y) + 4)], 1.5, (0.8, 0.2, 0.1))
        pg.line([(X(p.x) - 4, Y(p.y) + 4), (X(p.x) + 4, Y(p.y) - 4)], 1.5, (0.8, 0.2, 0.1))
    for n, p in nodes.items():
        o = _label_offset(nodes, edges, n)
        k = res['plan']['fittings'].get(n)
        pg.text(X(p.x) + o[0], Y(p.y) + o[1], n + (' [' + k['kind'] + ']' if k else ''), 8)
    tx = pw - 400; ty = ph - 60
    pg.text(tx, ty, '%s, NPS %s, %s (ILLUSTRATIVE, generic)' % (title, nps, sch), 9); ty -= 16
    for r in rows:
        pg.text(tx, ty, '%s  %s  %s  %.1f mm' % r, 8); ty -= 12
    ty -= 8; pg.text(tx, ty, 'Fittings: ' + (', '.join('%s x%d' % kv for kv in cnt.items()) or '-'), 8); ty -= 12
    pg.text(tx, ty, 'Total straight pipe: %.1f mm' % tot, 8); ty -= 12
    pg.text(tx, ty, 'Fitting dims: ASME B16.9 tables as published (see fittings library).', 6.5)
    pg.save(path)
    return os.path.getsize(path)


KIND_AR = {'tee_eq': 'تي متساوي', 'elbow90lr': 'كوع 90 درجة نصف قطر طويل', 'elbow90sr': 'كوع 90 درجة نصف قطر قصير',
           'elbow45': 'كوع 45 درجة', 'reducer_con': 'مخفّض متحد المحور', 'reducer_ecc': 'مخفّض لامركزي'}
ENGINE = {}


FONT = 'Tahoma'


def _ensure_app():
    import os
    global FONT
    from PySide import QtGui
    app = QtGui.QGuiApplication.instance()
    if app is None:
        try:
            ENGINE['app'] = QtGui.QGuiApplication([])
            ENGINE['platform'] = 'default'
        except Exception as e:
            ENGINE['platform_error'] = repr(e)[:300]
            os.environ['QT_QPA_PLATFORM'] = 'offscreen'
            ENGINE['app'] = QtGui.QGuiApplication([])
            ENGINE['platform'] = 'offscreen'
    ok = []
    wd = os.environ.get('WINDIR', 'C:/Windows')
    for fn in ('tahoma.ttf', 'arial.ttf', 'segoeui.ttf'):
        pth = os.path.join(wd, 'Fonts', fn)
        if os.path.exists(pth):
            fid = QtGui.QFontDatabase.addApplicationFont(pth)
            if fid >= 0:
                ok.extend(QtGui.QFontDatabase.applicationFontFamilies(fid))
    if ok:
        FONT = ok[0]
    ENGINE['font'] = FONT; ENGINE['fonts_loaded'] = ', '.join(ok)
    return QtGui.QGuiApplication.instance() is not None


def _kind_name(k):
    return KIND_AR.get(k, KIND_AR.get(str(k).split('(')[0], str(k)))


def _symbol(p, x, y, kind):
    """Illustrative fitting symbol (not IEC or ANSI): ring with a small mark that tells the kind apart."""
    from PySide import QtCore, QtGui
    p.setPen(QtGui.QPen(QtGui.QColor('#7a1f10'), 1.4)); p.setBrush(QtGui.QColor('white'))
    p.drawEllipse(QtCore.QPointF(x, y), 7.0, 7.0)
    k = str(kind)
    if k.startswith('tee'):
        p.drawLine(QtCore.QPointF(x - 4, y - 2), QtCore.QPointF(x + 4, y - 2)); p.drawLine(QtCore.QPointF(x, y - 2), QtCore.QPointF(x, y + 4))
    elif k.startswith('elbow90'):
        p.drawLine(QtCore.QPointF(x - 3, y - 4), QtCore.QPointF(x - 3, y + 3)); p.drawLine(QtCore.QPointF(x - 3, y + 3), QtCore.QPointF(x + 4, y + 3))
    elif k.startswith('elbow45'):
        p.drawLine(QtCore.QPointF(x - 4, y + 3), QtCore.QPointF(x, y + 3)); p.drawLine(QtCore.QPointF(x, y + 3), QtCore.QPointF(x + 3, y - 2))
    elif k.startswith('reducer'):
        p.drawLine(QtCore.QPointF(x - 4, y - 4), QtCore.QPointF(x + 4, y - 2)); p.drawLine(QtCore.QPointF(x + 4, y - 2), QtCore.QPointF(x + 4, y + 2))
        p.drawLine(QtCore.QPointF(x + 4, y + 2), QtCore.QPointF(x - 4, y + 4)); p.drawLine(QtCore.QPointF(x - 4, y + 4), QtCore.QPointF(x - 4, y - 4))
    else:
        p.drawLine(QtCore.QPointF(x - 3, y - 3), QtCore.QPointF(x + 3, y + 3)); p.drawLine(QtCore.QPointF(x - 3, y + 3), QtCore.QPointF(x + 3, y - 3))


def _dimension(p, a, b, side, text):
    import math
    from PySide import QtCore, QtGui
    dx, dy = b[0] - a[0], b[1] - a[1]
    L = math.hypot(dx, dy)
    if L < 30:
        return
    ux, uy = dx / L, dy / L
    nx, ny = -uy * side, ux * side
    off = 24.0
    a2 = (a[0] + nx * off, a[1] + ny * off); b2 = (b[0] + nx * off, b[1] + ny * off)
    p.setPen(QtGui.QPen(QtGui.QColor('#444444'), 0.8))
    for q in (a, b):
        p.drawLine(QtCore.QPointF(q[0] + nx * 3, q[1] + ny * 3), QtCore.QPointF(q[0] + nx * (off + 4), q[1] + ny * (off + 4)))
    p.drawLine(QtCore.QPointF(*a2), QtCore.QPointF(*b2))
    p.setBrush(QtGui.QColor('#444444'))
    for q, s in ((a2, 1), (b2, -1)):
        tip = QtCore.QPointF(*q)
        base = (q[0] + ux * s * 8, q[1] + uy * s * 8)
        poly = QtGui.QPolygonF([tip, QtCore.QPointF(base[0] + nx * 2.6, base[1] + ny * 2.6), QtCore.QPointF(base[0] - nx * 2.6, base[1] - ny * 2.6)])
        p.drawPolygon(poly)
    ang = math.degrees(math.atan2(dy, dx))
    if ang > 90 or ang < -90:
        ang += 180
    mx, my = (a2[0] + b2[0]) / 2.0, (a2[1] + b2[1]) / 2.0
    p.save(); p.translate(mx, my); p.rotate(ang)
    p.setFont(QtGui.QFont(FONT, 8))
    fm = QtGui.QFontMetricsF(p.font()); tw = fm.horizontalAdvance(text) + 6 if hasattr(fm, 'horizontalAdvance') else fm.width(text) + 6
    p.fillRect(QtCore.QRectF(-tw / 2, -7, tw, 14), QtGui.QColor('white'))
    p.setPen(QtGui.QColor('#222222'))
    p.drawText(QtCore.QRectF(-tw / 2, -7, tw, 14), int(QtCore.Qt.AlignCenter), text)
    p.restore()


def plan_pdf_qt(path, nodes, edges, res, nps, sch, rows, cnt, tot, title):
    import math, datetime
    from PySide import QtCore, QtGui
    if not _ensure_app():
        raise RuntimeError('no Qt application')
    wr = QtGui.QPdfWriter(path)
    wr.setPageSize(QtGui.QPageSize(QtGui.QPageSize.A3)); wr.setPageOrientation(QtGui.QPageLayout.Landscape)
    wr.setResolution(72); wr.setTitle('مخطط شبكة المواسير')
    p = QtGui.QPainter()
    if not p.begin(wr):
        raise IOError('Cannot start PDF writer')
    try:
        w, h = float(wr.width()), float(wr.height())
        p.fillRect(QtCore.QRectF(0, 0, w, h), QtGui.QColor('white'))
        p.setRenderHint(QtGui.QPainter.Antialiasing, True)
        p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 1.5)); p.setBrush(QtCore.Qt.NoBrush)
        p.drawRect(QtCore.QRectF(20, 20, w - 40, h - 40))
        panel_w = 400.0
        xs = [v.x for v in nodes.values()]; ys = [v.y for v in nodes.values()]
        x0, x1, y0, y1 = min(xs) - 500, max(xs) + 500, min(ys) - 500, max(ys) + 500
        area = (60.0, 60.0, w - panel_w - 120.0, h - 140.0)
        sc = min(area[2] / (x1 - x0), area[3] / (y1 - y0))
        X = lambda x: area[0] + (x - x0) * sc
        Y = lambda y: area[1] + area[3] - (y - y0) * sc
        pts = dict((n, (X(v.x), Y(v.y))) for n, v in nodes.items())
        cx = sum(q[0] for q in pts.values()) / len(pts); cy = sum(q[1] for q in pts.values()) / len(pts)
        pen = QtGui.QPen(QtGui.QColor('#1a3d80'), 3.0)
        try:
            pen.setCapStyle(QtCore.Qt.FlatCap)
        except Exception:
            pass
        segs = []
        for s in res['plan']['segments']:
            a = s['start']; b = a + s['dir'] * s['length']
            segs.append(((X(a.x), Y(a.y)), (X(b.x), Y(b.y)), s['length']))
            p.setPen(pen); p.drawLine(QtCore.QPointF(X(a.x), Y(a.y)), QtCore.QPointF(X(b.x), Y(b.y)))
        for (a, b, ln) in segs:
            mid = ((a[0] + b[0]) / 2.0, (a[1] + b[1]) / 2.0)
            dxm, dym = b[0] - a[0], b[1] - a[1]
            nx, ny = -dym, dxm
            side = 1 if (nx * (mid[0] - cx) + ny * (mid[1] - cy)) >= 0 else -1
            _dimension(p, a, b, side, '%d' % round(ln))
        fit = res['plan']['fittings']
        for n, k in fit.items():
            _symbol(p, pts[n][0], pts[n][1], k['kind'])
        p.setFont(QtGui.QFont(FONT, 10, QtGui.QFont.Bold)); p.setPen(QtGui.QColor('#111111'))
        for n, q in pts.items():
            o = _label_offset(nodes, edges, n)
            p.drawText(QtCore.QPointF(q[0] + (o[0] + 4 if o[0] > 0 else o[0] + 40), q[1] - o[1] + (4 if o[1] <= 0 else 0)), n)
        px = w - panel_w - 40.0
        p.setFont(QtGui.QFont(FONT, 11, QtGui.QFont.Bold)); p.setPen(QtGui.QColor('#111111'))
        p.drawText(QtCore.QRectF(px, 40, panel_w, 24), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), 'جدول المواسير (NPS %s، %s)' % (nps, sch))
        cols = [('الطول (مم)', 90.0), ('الوصف', 160.0), ('من-إلى', 80.0), ('رقم', 70.0)]
        ty = 70.0; rh = 20.0
        def row(vals, bold=False, fill=None):
            nonlocal ty
            cxp = px
            if fill:
                p.fillRect(QtCore.QRectF(px, ty, panel_w, rh), QtGui.QColor(fill))
            p.setFont(QtGui.QFont(FONT, 9, QtGui.QFont.Bold if bold else QtGui.QFont.Normal)); p.setPen(QtGui.QColor('#111111'))
            for (nm, cw), v in zip(cols, vals):
                p.drawRect(QtCore.QRectF(cxp, ty, cw, rh))
                p.drawText(QtCore.QRectF(cxp + 3, ty, cw - 6, rh), int(QtCore.Qt.AlignCenter), v)
                cxp += cw
            ty += rh
        p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 0.8)); p.setBrush(QtCore.Qt.NoBrush)
        row([c[0] for c in cols], True, '#dfe6f0')
        for r in rows:
            row(['%.1f' % r[3], str(r[2]).replace(' pipe', ' ماسورة'), str(r[1]), str(r[0])])
        row(['%.1f' % tot, 'إجمالي المواسير المستقيمة', '', ''], True, '#f1f1f1')
        ty += 18
        p.setFont(QtGui.QFont(FONT, 11, QtGui.QFont.Bold)); p.setPen(QtGui.QColor('#111111'))
        p.drawText(QtCore.QRectF(px, ty, panel_w, 22), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), 'مفتاح الرموز (رموز توضيحية، ليست IEC أو ANSI)'); ty += 28
        seen = []
        for n, k in fit.items():
            if k['kind'] not in seen:
                seen.append(k['kind'])
        p.setPen(pen); p.drawLine(QtCore.QPointF(px + panel_w - 40, ty + 10), QtCore.QPointF(px + panel_w - 10, ty + 10))
        p.setFont(QtGui.QFont(FONT, 9)); p.setPen(QtGui.QColor('#111111'))
        p.drawText(QtCore.QRectF(px, ty, panel_w - 50, 20), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), 'ماسورة مستقيمة'); ty += 24
        for k in seen:
            _symbol(p, px + panel_w - 25, ty + 10, k)
            p.setFont(QtGui.QFont(FONT, 9)); p.setPen(QtGui.QColor('#111111'))
            p.drawText(QtCore.QRectF(px, ty, panel_w - 50, 20), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), '%s (%d)' % (_kind_name(k), cnt.get(k, 0))); ty += 24
        # title block
        tb_h = 6 * 22.0; tby = h - 40.0 - tb_h
        scale_n = max(1, int(round(1.0 / (sc * 0.352778))))
        info = [('العنوان', 'مخطط شبكة المواسير'), ('المقاس والجدول', 'NPS %s، %s' % (nps, sch)), ('الوحدات', 'مليمتر'),
                ('المقياس', 'ملاءمة للصفحة (تقريباً 1:%d)' % scale_n), ('التاريخ', datetime.date.today().isoformat()),
                ('الحالة', 'توضيحي، غير معتمد للتنفيذ')]
        for i, (k, v) in enumerate(info):
            yy = tby + i * 22.0
            p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 1.0)); p.setBrush(QtCore.Qt.NoBrush)
            p.drawRect(QtCore.QRectF(px, yy, 270, 22)); p.drawRect(QtCore.QRectF(px + 270, yy, 130, 22))
            p.setPen(QtGui.QColor('#111111'))
            p.setFont(QtGui.QFont(FONT, 9)); p.drawText(QtCore.QRectF(px + 4, yy, 262, 22), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), v)
            p.setFont(QtGui.QFont(FONT, 9, QtGui.QFont.Bold)); p.drawText(QtCore.QRectF(px + 274, yy, 122, 22), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), k)
        p.setFont(QtGui.QFont(FONT, 7)); p.setPen(QtGui.QColor('#444444'))
        p.drawText(QtCore.QRectF(40, h - 62, w - panel_w - 100, 16), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter),
                   'أبعاد الوصلات حسب جداول ASME B16.9 كما هي منشورة (انظر مكتبة الوصلات). الأبعاد على الرسم بالمليمتر.')
    finally:
        p.end()
    return os.path.getsize(path)


def plan_pdf(path, nodes, edges, res, nps, sch, rows, cnt, tot, title='Pipe network plan'):
    try:
        n = plan_pdf_qt(path, nodes, edges, res, nps, sch, rows, cnt, tot, title)
        ENGINE['last'] = 'qt'
        return n
    except Exception:
        import traceback
        ENGINE['last'] = 'minipdf-fallback'; ENGINE['error'] = traceback.format_exc()
        return plan_pdf_minipdf(path, nodes, edges, res, nps, sch, rows, cnt, tot, title)



def schedule_csv(path, rows, cnt, tot):
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        w = csv.writer(f)
        w.writerow(['رقم', 'من-إلى', 'الوصف', 'الطول (مم)'])
        for r in rows:
            w.writerow(list(r))
        w.writerow([])
        w.writerow(['الوصلات', 'العدد'])
        for k, v in cnt.items():
            w.writerow([k, v])
        w.writerow(['إجمالي طول المواسير المستقيمة (مم)', tot])
    return os.path.getsize(path)


def export_last(stem):
    from . import network as N
    if not LAST:
        raise ValueError('لا توجد شبكة منشأة في هذه الجلسة')
    rows, cnt, tot = N.schedule_rows(LAST['res'], LAST['nps'], LAST['sch'])
    a = plan_pdf(stem + '_plan_A3.pdf', LAST['nodes'], LAST['edges'], LAST['res'], LAST['nps'], LAST['sch'], rows, cnt, tot)
    b = schedule_csv(stem + '_schedule.csv', rows, cnt, tot)
    return stem + '_plan_A3.pdf', stem + '_schedule.csv', a, b


class _Cmd:
    def GetResources(self):
        return {'MenuText': 'تصدير مخطط الشبكة وجدولها', 'ToolTip': 'يصدّر آخر شبكة مواسير تم إنشاؤها إلى ملف PDF بمقاس A3 وجدول CSV'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        if not LAST:
            QtWidgets.QMessageBox.warning(None, 'تصدير الشبكة', 'أنشئ شبكة مواسير أولاً')
            return
        p, _ = QtWidgets.QFileDialog.getSaveFileName(None, 'اسم الملف (بدون امتداد)', os.path.expanduser('~/network'), 'PDF (*.pdf)')
        if not p:
            return
        stem = p[:-4] if p.lower().endswith('.pdf') else p
        try:
            r = export_last(stem)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر التصدير', str(e))
            return
        QtWidgets.QMessageBox.information(None, 'تم التصدير', '%s\n%s' % (r[0], r[1]))


def register():
    import FreeCADGui as Gui
    from . import net_commands as NC, network as N
    Gui.addCommand('Delta_Net_Export', _Cmd())
    if not getattr(N, '_remember_patched', False):
        orig = N.build

        def build(doc, nodes, edges, nps, schedule='SCH 40'):
            r = orig(doc, nodes, edges, nps, schedule)
            remember(nodes, edges, r, nps, schedule)
            return r
        N.build = build
        N._remember_patched = True
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_netexp_patched', False):
        return
    o = DeltaWorkbench.Initialize

    def Initialize(self):
        o(self)
        self.appendToolbar('تصدير الشبكة', ['Delta_Net_Export'])
        self.appendMenu('تصدير الشبكة', ['Delta_Net_Export'])
    DeltaWorkbench._netexp_patched = True
    DeltaWorkbench.Initialize = Initialize
