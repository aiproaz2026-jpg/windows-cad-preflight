# -*- coding: utf-8 -*-
"""Pump curve fitting, affinity scaling, operating point and pump selection (pure Python, SI units). GPL-3.0-or-later.

Every formula and constant below is taken from public references fetched while this module was written (see PUMP_SOURCES).
This is a design aid, not a certified selection: a qualified engineer must check the pump data, the system curve and the
result before real use. Pump curves themselves come from the manufacturer or from the engineer; the example curves in
example_pump() are generated shapes for testing the maths and are labelled as such.

Internal units: flow m3/s, head m, power kW, speed rpm, length m.
"""
import math, csv, os

G = 9.81
RHO_WATER_20 = 998.2

PUMP_SOURCES = [
    # affinity laws: flow with speed and diameter, head with their square, power with their cube
    'https://www.engineeringtoolbox.com/affinity-laws-d_408.html',
    'https://mcnallyinstitute.org/02-html/2-01.html',
    # specific speed nq = n*sqrt(Q)/H^0.75 (Q m3/s, H m), US Ns = N*sqrt(Q)/H^0.75 (gpm, ft), nq ~ Ns/51.6
    'https://pumpcalcs.com/calculators/specific-speed/',
    'https://www.ksb.com/en-global/centrifugal-pump-lexicon/article/specific-speed-1116898',
    # NPSH margin: ANSI/HI 9.6.1 and API 610, use whichever is greater, a ratio of about 1.1 or about 1.0 m
    'https://www.nationalpumpcompany.com/blog/net-positive-suction-head-npsh-margin',
    'https://www.michael-smith-engineers.co.uk/resources/useful-info/npsh',
    'https://chemprocal.com/blog/npsh-margin-guidelines/',
    # preferred operating region 70-120 % of best efficiency flow (API 610 6.1.11 and ANSI/HI 9.6.3)
    'https://pumpsdesign.com/preferred-operating-region/',
    'https://www.nationalpumpcompany.com/blog/understanding-preferred-allowable-operating-regions',
    # IEC 60034-1 preferred power ratings (R20 series)
    'https://www.mechify.nl/en/calculators/motor-specification',
    'https://industrialmonitordirect.com/blogs/knowledgebase/vfd-power-rating-selection-iecnema-standard-kw-increments-explained',
]

PUMP_NOTE = ('Recorded conflict: the two motor pages agree on the IEC 60034-1 R20 series except at one step, where '
             'mechify.nl lists 4.0 kW and industrialmonitordirect lists 3.7 kW for the same 5 HP frame. The R20 value is '
             'used and the other value is reported next to it when the shaft power falls between them. '
             'Recorded limit: the impeller type bands (radial, mixed, axial) by specific speed come with numbers from one '
             'page only, so the type is printed as an approximate guide and never used as a pass or fail check.')

# IEC 60034-1 preferred outputs, R20 series, as listed by mechify.nl (source above)
IEC_KW = [0.12, 0.18, 0.25, 0.37, 0.55, 0.75, 1.1, 1.5, 2.2, 3.0, 4.0, 5.5, 7.5, 11.0, 15.0, 18.5, 22.0, 30.0,
          37.0, 45.0, 55.0, 75.0, 90.0, 110.0, 132.0, 160.0, 200.0, 250.0, 315.0]
# the other page lists 3.7 kW where R20 has 4.0 kW
IEC_KW_ALT = {4.0: 3.7}

# preferred operating region, fraction of best efficiency flow (API 610 6.1.11 / ANSI-HI 9.6.3)
POR_LO = 0.70
POR_HI = 1.20
# NPSH margin defaults: use whichever is greater (ANSI/HI 9.6.1 and API 610)
NPSH_RATIO = 1.10
NPSH_ABS_M = 1.0


def _solve3(A, b):
    """Solve a 3x3 system by Gauss elimination with partial pivoting."""
    M = [list(A[i]) + [b[i]] for i in range(3)]
    for c in range(3):
        p = max(range(c, 3), key=lambda r: abs(M[r][c]))
        if abs(M[p][c]) < 1e-15:
            raise ValueError('singular system')
        M[c], M[p] = M[p], M[c]
        piv = M[c][c]
        for r in range(c + 1, 3):
            f = M[r][c] / piv
            for k in range(c, 4):
                M[r][k] -= f * M[c][k]
    x = [0.0, 0.0, 0.0]
    for r in (2, 1, 0):
        s = M[r][3] - sum(M[r][k] * x[k] for k in range(r + 1, 3))
        x[r] = s / M[r][r]
    return x


def fit_quadratic(points):
    """Least squares fit of H = a + b*q + c*q^2 through (q, h) points. Three points give an exact fit."""
    pts = [(float(q), float(h)) for q, h in points]
    if len(pts) < 2:
        raise ValueError('at least two curve points are needed')
    n = float(len(pts))
    sq = sum(q for q, _ in pts)
    sq2 = sum(q * q for q, _ in pts)
    sq3 = sum(q ** 3 for q, _ in pts)
    sq4 = sum(q ** 4 for q, _ in pts)
    sh = sum(h for _, h in pts)
    sqh = sum(q * h for q, h in pts)
    sq2h = sum(q * q * h for q, h in pts)
    if len(pts) == 2:
        # straight line through two points: H = a + b*q
        q1, h1 = pts[0]
        q2, h2 = pts[1]
        if abs(q2 - q1) < 1e-15:
            raise ValueError('two curve points share the same flow')
        b = (h2 - h1) / (q2 - q1)
        return {'a': h1 - b * q1, 'b': b, 'c': 0.0, 'n': 2, 'rms': 0.0}
    a, b, c = _solve3([[n, sq, sq2], [sq, sq2, sq3], [sq2, sq3, sq4]], [sh, sqh, sq2h])
    res = [a + b * q + c * q * q - h for q, h in pts]
    rms = math.sqrt(sum(r * r for r in res) / len(res))
    return {'a': a, 'b': b, 'c': c, 'n': len(pts), 'rms': rms}


def head(coef, q):
    return coef['a'] + coef['b'] * q + coef['c'] * q * q


def shutoff_head(coef):
    return coef['a']


def interp(points, q):
    """Piecewise linear interpolation over sorted (x, y) points; None outside the range or when no points are given."""
    if not points:
        return None
    pts = sorted((float(x), float(y)) for x, y in points)
    if not pts or q < pts[0][0] or q > pts[-1][0]:
        return None
    for i in range(len(pts) - 1):
        x1, y1 = pts[i]
        x2, y2 = pts[i + 1]
        if x1 <= q <= x2:
            if abs(x2 - x1) < 1e-15:
                return max(y1, y2)
            return y1 + (y2 - y1) * (q - x1) / (x2 - x1)
    return pts[-1][1]


def affinity(q, h, p, n_ratio=1.0, d_ratio=1.0):
    """Affinity laws: q with n*d, head with (n*d)^2, power with (n*d)^3 (see PUMP_SOURCES)."""
    r = n_ratio * d_ratio
    return {'q': q * r, 'h': h * r * r, 'p': p * r * r * r, 'ratio': r}


def system_head(static_head, k, q):
    return static_head + k * q * q


def k_from_design(q, h_friction):
    """System curve coefficient from one design point: h_friction is the friction part only, at flow q."""
    if q <= 0:
        raise ValueError('design flow must be positive')
    return h_friction / (q * q)


def operating_point(coef, static_head, k, q_max=None):
    """Where pump head meets system head. Returns {'q','h','on_curve':bool} or None when they do not meet."""
    qmax = q_max or _curve_qmax(coef)
    if qmax is None or qmax <= 0:
        return None
    f = lambda q: head(coef, q) - system_head(static_head, k, q)
    n = 400
    prev_q = 0.0
    prev = f(prev_q)
    if abs(prev) < 1e-12:
        return {'q': 0.0, 'h': system_head(static_head, k, 0.0), 'on_curve': True}
    for i in range(1, n + 1):
        q = qmax * i / n
        cur = f(q)
        if cur == 0.0 or (cur < 0.0) != (prev < 0.0):
            lo, hi = prev_q, q
            for _ in range(200):
                mid = (lo + hi) / 2.0
                fm = f(mid)
                if (fm < 0.0) == (prev < 0.0):
                    lo, prev = mid, fm
                else:
                    hi = mid
                if hi - lo < 1e-14:
                    break
            qop = (lo + hi) / 2.0
            return {'q': qop, 'h': system_head(static_head, k, qop), 'on_curve': True}
        prev_q, prev = q, cur
    return None


def _curve_qmax(coef):
    """Highest positive flow where the fitted curve still has positive head."""
    a, b, c = coef['a'], coef['b'], coef['c']
    if abs(c) < 1e-18:
        if abs(b) < 1e-18:
            return None
        return -a / b if b < 0 else None
    disc = b * b - 4.0 * c * a
    if disc < 0:
        return None
    r1 = (-b + math.sqrt(disc)) / (2.0 * c)
    r2 = (-b - math.sqrt(disc)) / (2.0 * c)
    pos = [r for r in (r1, r2) if r > 0]
    return min(pos) if pos else None


def efficiency(eff_points, q):
    if not eff_points:
        return None
    return interp(eff_points, q)


def power_kw(q, h, rho=RHO_WATER_20, eta=0.7):
    """Shaft power: p = rho*g*q*h/eta, q in m3/s, h in m, eta as a fraction."""
    if eta <= 0:
        raise ValueError('efficiency must be positive')
    return rho * G * q * h / eta / 1000.0


def hydraulic_power_kw(q, h, rho=RHO_WATER_20):
    return rho * G * q * h / 1000.0


def npsh_margin(npsha, npshr, ratio=NPSH_RATIO, abs_m=NPSH_ABS_M):
    """ANSI/HI 9.6.1 / API 610 style check: NPSHa must clear both the ratio and the absolute margin."""
    need_ratio = ratio * npshr
    need_abs = npshr + abs_m
    need = max(need_ratio, need_abs)
    return {'need': need, 'need_ratio': need_ratio, 'need_abs': need_abs, 'margin': npsha - npshr,
            'ratio_actual': (npsha / npshr) if npshr > 0 else None, 'ok': npsha >= need}


def specific_speed(n_rpm, q, h):
    """Metric specific speed nq = n*sqrt(Q)/H^0.75, Q in m3/s, H in m per stage (KSB and pumpcalcs.com)."""
    if h <= 0 or q <= 0:
        raise ValueError('flow and head must be positive')
    return n_rpm * math.sqrt(q) / (h ** 0.75)


def us_specific_speed(n_rpm, q_gpm, h_ft):
    """US Ns = N*sqrt(Q)/H^0.75 with Q in gpm and H in ft."""
    if h_ft <= 0 or q_gpm <= 0:
        raise ValueError('flow and head must be positive')
    return n_rpm * math.sqrt(q_gpm) / (h_ft ** 0.75)


def impeller_type(nq):
    """Approximate impeller shape from the metric specific speed. Bands come from one page only: a guide, not a check."""
    if nq is None:
        return None
    if nq < 80.0:
        return 'radial'
    if nq < 175.0:
        return 'mixed'
    return 'axial'


def motor_rating(p_kw, service_factor=1.0, series=None):
    """Next IEC 60034-1 R20 rating at or above p_kw*service_factor."""
    need = p_kw * service_factor
    series = series or IEC_KW
    for kw in series:
        if kw + 1e-12 >= need:
            alt = IEC_KW_ALT.get(kw)
            return {'need': need, 'kw': kw, 'alt': alt,
                    'alt_covers': (alt is not None and alt + 1e-12 >= need)}
    return {'need': need, 'kw': None, 'alt': None, 'alt_covers': False}


def example_pump(name, q_bep, h_bep, h_shutoff, eta_bep=0.72, npshr_bep=3.0, speed=1450.0, d_imp=250.0):
    """A generated, illustrative curve (NOT manufacturer data): a parabola through shutoff and the best point,
    an efficiency parabola peaking at the best point and a rising NPSHr line. Used for testing the maths."""
    coef = {'a': h_shutoff, 'b': 0.0, 'c': (h_bep - h_shutoff) / (q_bep * q_bep), 'n': 3, 'rms': 0.0}
    qmax = q_bep * 1.5
    pts = []
    for i in range(0, 11):
        q = qmax * i / 10.0
        pts.append((q, head(coef, q)))
    eff = []
    for i in range(0, 11):
        q = qmax * i / 10.0
        r = (q - q_bep) / q_bep
        eff.append((q, max(0.05, eta_bep * (1.0 - 0.55 * r * r))))
    npshr = []
    for i in range(0, 11):
        q = qmax * i / 10.0
        npshr.append((q, npshr_bep * (1.0 + 0.9 * (q / q_bep) ** 2)))
    return {'name': name, 'points': pts, 'eff': eff, 'npshr': npshr, 'speed': speed, 'd_imp': d_imp,
            'q_bep': q_bep, 'illustrative': True}


def _bep_flow(cand):
    if cand.get('q_bep'):
        return cand['q_bep']
    eff = cand.get('eff')
    if eff:
        return max(eff, key=lambda p: p[1])[0]
    return None


def evaluate(cand, duty_q, duty_h, static_head, k, npsha=None, rho=RHO_WATER_20, service_factor=1.0):
    """One candidate against the duty. Reasons are short English keys; report_ar turns them into Arabic."""
    out = {'name': cand['name'], 'ok': False, 'reasons': [], 'illustrative': bool(cand.get('illustrative'))}
    coef = fit_quadratic(cand['points'])
    out['coef'] = coef
    out['qmax'] = _curve_qmax(coef)
    op = operating_point(coef, static_head, k, out['qmax'])
    if op is None:
        out['reasons'].append('no_operating_point')
        return out
    out['q_op'] = op['q']
    out['h_op'] = op['h']
    out['eff_curve'] = cand.get('eff')
    out['npshr_curve'] = cand.get('npshr')
    if out.get('qmax') and op['q'] > out['qmax'] * 1.001:
        out['reasons'].append('outside_curve')
    out['duty_q'] = duty_q
    out['duty_h'] = duty_h
    q_bep = _bep_flow(cand)
    out['q_bep'] = q_bep
    if q_bep:
        out['por_lo'] = POR_LO * q_bep
        out['por_hi'] = POR_HI * q_bep
        out['bep_frac'] = op['q'] / q_bep
        if not (POR_LO <= out['bep_frac'] <= POR_HI):
            out['reasons'].append('outside_por')
    eta = efficiency(cand.get('eff'), op['q'])
    if eta is None:
        eta = cand.get('eta_rated')
    if eta is None:
        out['reasons'].append('outside_curve' if cand.get('eff') else 'no_efficiency')
        return out
    out['eta'] = eta
    out['p_hyd'] = hydraulic_power_kw(op['q'], op['h'], rho)
    out['p_shaft'] = power_kw(op['q'], op['h'], rho, eta)
    out['motor'] = motor_rating(out['p_shaft'], service_factor)
    if out['motor']['kw'] is None:
        out['reasons'].append('no_motor_rating')
    if op['h'] < duty_h - 1e-9:
        out['reasons'].append('head_below_duty')
    if npsha is not None:
        npshr = interp(cand.get('npshr'), op['q']) if cand.get('npshr') else cand.get('npshr_rated')
        if npshr is None:
            out['reasons'].append('outside_curve' if cand.get('npshr') else 'no_npshr')
        else:
            out['npshr'] = npshr
            out['npsh'] = npsh_margin(npsha, npshr)
            if not out['npsh']['ok']:
                out['reasons'].append('npsh_margin')
    out['nq'] = specific_speed(cand.get('speed', 1450.0), op['q'], op['h'])
    out['nq_type'] = impeller_type(out['nq'])
    out['speed'] = cand.get('speed', 1450.0)
    out['score'] = abs(out['bep_frac'] - 1.0) if out.get('bep_frac') else 9.99
    out['ok'] = not out['reasons']
    return out


def select(cands, duty_q, duty_h, static_head, k, npsha=None, rho=RHO_WATER_20, service_factor=1.0):
    """Evaluate every candidate, then pick the passing one that runs closest to its best efficiency flow."""
    res = {'duty': {'q': duty_q, 'h': duty_h, 'static_head': static_head, 'k': k, 'npsha': npsha},
           'candidates': [], 'best': None}
    for c in cands:
        res['candidates'].append(evaluate(c, duty_q, duty_h, static_head, k, npsha, rho, service_factor))
    good = [c for c in res['candidates'] if c['ok']]
    good.sort(key=lambda c: c['score'])
    if good:
        res['best'] = good[0]['name']
    return res


def report_ar(res):
    """Arabic report lines, one script per cell, lines start with Arabic."""
    d = res['duty']
    lines = ['اختيار المضخة: مرجع تصميمي وليس اختيارًا معتمدًا، ويجب أن يراجعه مهندس مؤهل',
             'المطلوب: تدفق %.1f لتر/ث عند رفع %.2f م' % (d['q'] * 1000.0, d['h'])]
    lines.append('الرفع الاستاتيكي %.2f م، ومعامل منحنى الشبكة %.1f' % (d['static_head'], d['k']))
    if d['npsha'] is not None:
        lines.append('ارتفاع الشفط الصافي المتاح %.2f م' % d['npsha'])
    for c in res['candidates']:
        head_line = 'المضخة %s: ' % c['name']
        if 'q_op' not in c:
            lines.append(head_line + 'لا يوجد تقاطع مع منحنى الشبكة')
            continue
        lines.append(head_line + 'نقطة التشغيل %.1f لتر/ث عند %.2f م' % (c['q_op'] * 1000.0, c['h_op']))
        if c.get('q_bep'):
            lines.append('  نسبة التدفق إلى أفضل كفاءة %.2f، %s'
                         % (c['bep_frac'], 'داخل النطاق المفضل' if POR_LO <= c['bep_frac'] <= POR_HI else 'خارج النطاق المفضل'))
        if c.get('eta'):
            lines.append('  الكفاءة %.1f بالمئة، القدرة على العمود %.2f كيلوواط' % (c['eta'] * 100.0, c['p_shaft']))
        if c.get('motor', {}).get('kw'):
            lines.append('  قدرة المحرك القياسية %.2f كيلوواط' % c['motor']['kw'])
        if c.get('npsh'):
            lines.append('  الشفط الصافي المطلوب من المنحنى %.2f م' % c['npshr'])
            lines.append('  الحد الأدنى بعد الهامش %.2f م، والمتاح %.2f م، %s'
                         % (c['npsh']['need'], d['npsha'], 'كاف' if c['npsh']['ok'] else 'غير كاف'))
        if c.get('nq'):
            lines.append('  السرعة النوعية %.1f' % c['nq'])
        if c['reasons']:
            lines.append('  ملاحظات: ' + '، '.join(REASON_AR.get(r, r) for r in c['reasons']))
    if res['best']:
        lines.append('الاختيار المقترح: %s' % res['best'])
    else:
        lines.append('لا توجد مضخة في القائمة تحقق كل الشروط')
    return '\n'.join(lines)


REASON_AR = {'no_operating_point': 'لا تقاطع بين منحنى المضخة ومنحنى الشبكة',
             'outside_por': 'نقطة التشغيل خارج النطاق المفضل حول أفضل كفاءة',
             'no_efficiency': 'لا يوجد منحنى كفاءة أو قيمة كفاءة',
             'no_motor_rating': 'القدرة أكبر من أكبر مقاس قياسي في القائمة',
             'head_below_duty': 'الرفع عند نقطة التشغيل أقل من الرفع المطلوب',
             'no_npshr': 'لا يوجد منحنى شفط صافي مطلوب',
             'npsh_margin': 'هامش الشفط الصافي غير كاف',
             'outside_curve': 'نقطة التشغيل بعد نهاية منحنى المضخة المنشور'}

TYPE_AR = {'radial': 'قطري', 'mixed': 'مختلط', 'axial': 'محوري'}


# ---------------------------------------------------------------- drawing (Qt)
def _qt():
    try:
        from PySide import QtCore, QtGui
    except ImportError:
        from PySide6 import QtCore, QtGui
    return QtCore, QtGui


_APP = []


def ensure_app(font='Tahoma'):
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


def _nice_step(span, target=6):
    if span <= 0:
        return 1.0
    raw = span / float(target)
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1.0, 2.0, 2.5, 5.0, 10.0):
        if raw <= m * mag:
            return m * mag
    return 10.0 * mag


def _paint(p, w, h, res, duty, cand, font, title):
    QtCore, QtGui = _qt()
    info = {}
    p.fillRect(QtCore.QRectF(0, 0, w, h), QtGui.QColor('white'))
    p.setRenderHint(QtGui.QPainter.Antialiasing, True)
    p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 1.5)); p.setBrush(QtCore.Qt.NoBrush)
    p.drawRect(QtCore.QRectF(20, 20, w - 40, h - 40))

    panel_w = 470.0
    has_low = bool(cand.get('eff_curve') or cand.get('npshr_curve'))
    # the lower chart is only drawn when the pump comes with an efficiency or NPSHr curve, so the main chart grows when it does not
    ch = (96.0, 80.0, w - panel_w - 156.0, h - (300.0 if has_low else 170.0))
    sh = (96.0, h - 170.0, w - panel_w - 156.0, 105.0)
    coef = cand['coef']
    qmax = cand.get('qmax') or duty['q'] * 2.0
    qtop = max(qmax, duty['q'] * 1.4)
    hs = []
    qs = []
    for i in range(0, 121):
        q = qtop * i / 120.0
        qs.append(q)
        hs.append(head(coef, q))
    hmax = max([max(hs), duty['h'], system_head(duty['static_head'], duty['k'], qtop)] + [duty['h'] * 1.2])
    hmax = max(hmax * 1.08, 1.0)
    X = lambda q: ch[0] + ch[2] * (q / qtop)
    Y = lambda hh: ch[1] + ch[3] - ch[3] * (hh / hmax)
    # grid
    p.setPen(QtGui.QPen(QtGui.QColor('#d5dde5'), 0.6))
    p.setFont(QtGui.QFont(font, 7))
    sx = _nice_step(qtop)
    qv = 0.0
    while qv <= qtop + 1e-9:
        p.drawLine(QtCore.QPointF(X(qv), ch[1]), QtCore.QPointF(X(qv), ch[1] + ch[3]))
        qv += sx
    sy = _nice_step(hmax)
    hv = 0.0
    while hv <= hmax + 1e-9:
        p.drawLine(QtCore.QPointF(ch[0], Y(hv)), QtCore.QPointF(ch[0] + ch[2], Y(hv)))
        hv += sy
    p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 1.2))
    p.drawLine(QtCore.QPointF(ch[0], ch[1] + ch[3]), QtCore.QPointF(ch[0] + ch[2], ch[1] + ch[3]))
    p.drawLine(QtCore.QPointF(ch[0], ch[1]), QtCore.QPointF(ch[0], ch[1] + ch[3]))
    # axis numbers and captions
    p.setFont(QtGui.QFont(font, 7)); p.setPen(QtGui.QColor('#444444'))
    qv = 0.0
    while qv <= qtop + 1e-9:
        p.drawText(QtCore.QRectF(X(qv) - 24, ch[1] + ch[3] + 3, 48, 12), int(QtCore.Qt.AlignCenter), '%.0f' % (qv * 1000.0))
        qv += sx
    hv = 0.0
    while hv <= hmax + 1e-9:
        p.drawText(QtCore.QRectF(ch[0] - 40, Y(hv) - 6, 34, 12), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), '%.0f' % hv)
        hv += sy
    p.setFont(QtGui.QFont(font, 9, QtGui.QFont.Bold)); p.setPen(QtGui.QColor('#111111'))
    p.drawText(QtCore.QRectF(ch[0], ch[1] + ch[3] + 18, ch[2], 16), int(QtCore.Qt.AlignCenter), 'التدفق (لتر/ث)')
    p.drawText(QtCore.QRectF(ch[0] - 20, ch[1] - 18, 110, 16), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), 'الرفع (م)')
    # preferred operating region band
    if cand.get('por_lo'):
        p.setPen(QtCore.Qt.NoPen); p.setBrush(QtGui.QColor(230, 240, 250, 160))
        x0, x1 = X(max(0.0, cand['por_lo'])), X(min(qtop, cand['por_hi']))
        p.drawRect(QtCore.QRectF(x0, ch[1], max(1.0, x1 - x0), ch[3]))
        p.setBrush(QtCore.Qt.NoBrush)
    # pump curve
    pen = QtGui.QPen(QtGui.QColor('#1f5fa8'), 2.2); p.setPen(pen)
    path = QtGui.QPainterPath(); path.moveTo(X(qs[0]), Y(hs[0]))
    for q, hh in zip(qs[1:], hs[1:]):
        path.lineTo(X(q), Y(hh))
    p.drawPath(path)
    # system curve
    pen = QtGui.QPen(QtGui.QColor('#a8431f'), 2.0); pen.setStyle(QtCore.Qt.DashLine); p.setPen(pen)
    path = QtGui.QPainterPath()
    path.moveTo(X(0.0), Y(system_head(duty['static_head'], duty['k'], 0.0)))
    for i in range(1, 121):
        q = qtop * i / 120.0
        path.lineTo(X(q), Y(system_head(duty['static_head'], duty['k'], q)))
    p.drawPath(path)
    # BEP line
    if cand.get('q_bep'):
        p.setPen(QtGui.QPen(QtGui.QColor('#2f7d32'), 1.2, QtCore.Qt.DotLine))
        p.drawLine(QtCore.QPointF(X(cand['q_bep']), ch[1]), QtCore.QPointF(X(cand['q_bep']), ch[1] + ch[3]))
    # operating point
    qop, hop = cand['q_op'], cand['h_op']
    p.setPen(QtGui.QPen(QtGui.QColor('#b00020'), 1.4)); p.setBrush(QtGui.QColor('#b00020'))
    p.drawEllipse(QtCore.QPointF(X(qop), Y(hop)), 5.5, 5.5)
    p.setBrush(QtCore.Qt.NoBrush)
    p.setFont(QtGui.QFont(font, 8)); p.setPen(QtGui.QColor('#b00020'))
    lab = 'نقطة التشغيل: %.1f لتر/ث' % (qop * 1000.0)
    fm = QtGui.QFontMetricsF(p.font())
    lw = fm.horizontalAdvance(lab) + 8
    lx2, ly2 = X(qop) + 12, Y(hop) - 26
    p.fillRect(QtCore.QRectF(lx2 - 4, ly2, lw, 14), QtGui.QColor('white'))
    p.drawText(QtCore.QRectF(lx2, ly2, lw, 14), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), lab)
    lab2 = 'الرفع عند التشغيل: %.2f م' % hop
    lw2 = fm.horizontalAdvance(lab2) + 8
    p.fillRect(QtCore.QRectF(lx2 - 4, ly2 + 15, lw2, 14), QtGui.QColor('white'))
    p.drawText(QtCore.QRectF(lx2, ly2 + 15, lw2, 14), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), lab2)
    info['op'] = (qop, hop)
    # legend
    p.setFont(QtGui.QFont(font, 8))
    lx, ly = ch[0] + ch[2] - 190, ch[1] + 10
    p.setPen(QtGui.QPen(QtGui.QColor('#1f5fa8'), 2.2))
    p.drawLine(QtCore.QPointF(lx, ly + 6), QtCore.QPointF(lx + 26, ly + 6))
    p.setPen(QtGui.QColor('#111111'))
    p.drawText(QtCore.QRectF(lx + 32, ly, 150, 14), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), 'منحنى المضخة')
    p.setPen(QtGui.QPen(QtGui.QColor('#a8431f'), 2.0, QtCore.Qt.DashLine))
    p.drawLine(QtCore.QPointF(lx, ly + 24), QtCore.QPointF(lx + 26, ly + 24))
    p.setPen(QtGui.QColor('#111111'))
    p.drawText(QtCore.QRectF(lx + 32, ly + 18, 150, 14), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), 'منحنى الشبكة')

    # lower chart: efficiency and NPSHr against flow
    if cand.get('eff_curve') or cand.get('npshr_curve'):
        EX = lambda q: sh[0] + sh[2] * (q / qtop)
        p.setPen(QtGui.QPen(QtGui.QColor('#b8c4cf'), 0.9))
        p.drawLine(QtCore.QPointF(sh[0], sh[1] + sh[3]), QtCore.QPointF(sh[0] + sh[2], sh[1] + sh[3]))
        p.drawLine(QtCore.QPointF(sh[0], sh[1]), QtCore.QPointF(sh[0], sh[1] + sh[3]))
        p.setFont(QtGui.QFont(font, 8))
        if cand.get('eff_curve'):
            emax = max([y for _, y in cand['eff_curve']] + [0.1]) * 1.15
            EY = lambda v: sh[1] + sh[3] - sh[3] * (v / emax)
            p.setPen(QtGui.QPen(QtGui.QColor('#2f7d32'), 2.0))
            pts = sorted(cand['eff_curve'])
            path = QtGui.QPainterPath()
            path.moveTo(EX(pts[0][0]), EY(pts[0][1]))
            for q, v in pts[1:]:
                path.lineTo(EX(q), EY(v))
            p.drawPath(path)
            p.setPen(QtGui.QColor('#2f7d32'))
            p.drawText(QtCore.QRectF(sh[0] - 58, sh[1] - 12, 52, 12), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), '%.0f%%' % (emax * 100))
            p.drawText(QtCore.QRectF(sh[0] + 4, sh[1] + 1, 120, 12), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), 'الكفاءة')
        if cand.get('npshr_curve'):
            nmax = max([y for _, y in cand['npshr_curve']] + [1.0]) * 1.25
            NY = lambda v: sh[1] + sh[3] - sh[3] * (v / nmax)
            p.setPen(QtGui.QPen(QtGui.QColor('#6a1b9a'), 1.6, QtCore.Qt.DashLine))
            pts = sorted(cand['npshr_curve'])
            path = QtGui.QPainterPath()
            path.moveTo(EX(pts[0][0]), NY(pts[0][1]))
            for q, v in pts[1:]:
                path.lineTo(EX(q), NY(v))
            p.drawPath(path)
            p.setPen(QtGui.QColor('#6a1b9a'))
            p.drawText(QtCore.QRectF(sh[0] - 58, sh[1] + 3, 52, 12), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), '%.1f' % nmax)
            p.drawText(QtCore.QRectF(sh[0] + 4, sh[1] + 15, 190, 12), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), 'الشفط الصافي المطلوب (م)')
        p.setPen(QtGui.QPen(QtGui.QColor('#b00020'), 1.0, QtCore.Qt.DotLine))
        p.drawLine(QtCore.QPointF(EX(qop), sh[1]), QtCore.QPointF(EX(qop), sh[1] + sh[3]))
        p.setPen(QtGui.QColor('#444444')); p.setFont(QtGui.QFont(font, 7))
        qv = 0.0
        while qv <= qtop + 1e-9:
            p.drawText(QtCore.QRectF(EX(qv) - 24, sh[1] + sh[3] + 2, 48, 12), int(QtCore.Qt.AlignCenter), '%.0f' % (qv * 1000.0))
            qv += sx
        p.setFont(QtGui.QFont(font, 8))
        p.drawText(QtCore.QRectF(sh[0], sh[1] + sh[3] + 15, sh[2], 14), int(QtCore.Qt.AlignCenter), 'التدفق (لتر/ث)')

    # right panel
    px = w - panel_w - 40.0
    p.setPen(QtGui.QColor('#111111')); p.setFont(QtGui.QFont(font, 13, QtGui.QFont.Bold))
    p.drawText(QtCore.QRectF(px, 36, panel_w, 26), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), title)
    ty = 70.0
    p.setFont(QtGui.QFont(font, 9)); p.setPen(QtGui.QColor('#111111'))
    p.drawText(QtCore.QRectF(px, ty, panel_w, 16), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter),
               'المطلوب: تدفق %.1f لتر/ث عند رفع %.2f م' % (duty['q'] * 1000.0, duty['h'])); ty += 20
    p.drawText(QtCore.QRectF(px, ty, panel_w, 16), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter),
               'الرفع الاستاتيكي %.2f م' % duty['static_head']); ty += 20
    if duty.get('npsha') is not None:
        p.drawText(QtCore.QRectF(px, ty, panel_w, 16), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter),
                   'الشفط الصافي المتاح %.2f م' % duty['npsha']); ty += 20
    ty += 6
    rows = [('المضخة', cand['name']),
            ('نقطة التشغيل (لتر/ث)', '%.1f' % (cand['q_op'] * 1000.0)),
            ('الرفع عند التشغيل (م)', '%.2f' % cand['h_op']),
            ('الكفاءة', '%.1f بالمئة' % (cand['eta'] * 100.0)),
            ('القدرة على العمود (كيلوواط)', '%.2f' % cand['p_shaft']),
            ('المحرك القياسي (كيلوواط)', '%.2f' % cand['motor']['kw'] if cand['motor']['kw'] else 'خارج القائمة'),
            ('السرعة النوعية', '%.1f' % cand['nq'])]
    if cand.get('npsh'):
        rows.append(('الشفط الصافي المطلوب (م)', '%.2f' % cand['npshr']))
        rows.append(('الحد الأدنى بعد الهامش (م)', '%.2f' % cand['npsh']['need']))
    row_h = 18.0
    box_h = row_h * len(rows) + 8
    p.setPen(QtGui.QPen(QtGui.QColor('#16283b'), 0.8))
    p.drawRect(QtCore.QRectF(px, ty, panel_w, box_h))
    for i, (k, v) in enumerate(rows):
        yy = ty + 4 + row_h * i
        # one script per cell: the label right aligned, the value left aligned in its own box
        p.setFont(QtGui.QFont(font, 9)); p.setPen(QtGui.QColor('#333333'))
        p.drawText(QtCore.QRectF(px + 6, yy, panel_w - 12, row_h), int(QtCore.Qt.AlignRight | QtCore.Qt.AlignVCenter), k)
        p.setPen(QtGui.QColor('#111111'))
        p.drawText(QtCore.QRectF(px + 6, yy, 120, row_h), int(QtCore.Qt.AlignLeft | QtCore.Qt.AlignVCenter), v)
    ty += box_h + 10
    p.setFont(QtGui.QFont(font, 8)); p.setPen(QtGui.QColor('#111111'))
    notes = ['النطاق المفضل: أدنى تدفق مسموح %.0f بالمئة من تدفق أفضل كفاءة.' % (POR_LO * 100),
             'النطاق المفضل: أعلى تدفق مسموح %.0f بالمئة من تدفق أفضل كفاءة.' % (POR_HI * 100),
             'هامش الشفط الصافي: نسبة لا تقل عن %.2f من المطلوب.' % NPSH_RATIO,
             'هامش الشفط الصافي: أو زيادة لا تقل عن %.1f م، أيهما أكبر.' % NPSH_ABS_M]
    if cand.get('illustrative'):
        notes.append('منحنى المضخة هنا منحنى توضيحي مُولّد للاختبار وليس بيانات مُصنّع.')
    notes += ['رسم توضيحي وليس اختيارًا معتمدًا: يجب أن يراجعه مهندس مؤهل قبل الاستخدام.',
              'الصيغ والقيم من مراجع منشورة مذكورة في قائمة المصادر داخل البرنامج.']
    for ln in notes:
        p.drawText(QtCore.QRectF(px, ty, panel_w, 30), int(QtCore.Qt.AlignRight | QtCore.Qt.TextWordWrap), ln)
        ty += 30
    return info


def draw_pdf(path, res, duty, cand, font='Tahoma', title='منحنى المضخة ونقطة التشغيل'):
    QtCore, QtGui = _qt()
    font = ensure_app(font)
    wr = QtGui.QPdfWriter(path)
    wr.setPageSize(QtGui.QPageSize(QtGui.QPageSize.A3))
    wr.setPageOrientation(QtGui.QPageLayout.Landscape)
    wr.setResolution(72)
    wr.setTitle(title)
    p = QtGui.QPainter()
    if not p.begin(wr):
        raise IOError('cannot start PDF writer')
    try:
        info = _paint(p, float(wr.width()), float(wr.height()), res, duty, cand, font, title)
    finally:
        p.end()
    info['bytes'] = os.path.getsize(path)
    return info


def draw_png(path, res, duty, cand, font='Tahoma', title='منحنى المضخة ونقطة التشغيل', scale=1.5):
    QtCore, QtGui = _qt()
    font = ensure_app(font)
    w, h = 1190, 842
    img = QtGui.QImage(int(w * scale), int(h * scale), QtGui.QImage.Format_RGB32)
    p = QtGui.QPainter(img)
    p.scale(scale, scale)
    try:
        _paint(p, float(w), float(h), res, duty, cand, font, title)
    finally:
        p.end()
    img.save(path)
    return os.path.getsize(path)


def results_csv(path, res):
    """One row per candidate, so the numbers can be checked outside the program."""
    with open(path, 'w', encoding='utf-8-sig', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['pump', 'q_op_lps', 'h_op_m', 'q_bep_lps', 'bep_frac', 'eta', 'p_shaft_kw', 'motor_kw', 'nq', 'ok', 'reasons'])
        for c in res['candidates']:
            wr.writerow([c['name'],
                         '%.2f' % (c['q_op'] * 1000.0) if 'q_op' in c else '',
                         '%.3f' % c['h_op'] if 'h_op' in c else '',
                         '%.2f' % (c['q_bep'] * 1000.0) if c.get('q_bep') else '',
                         '%.3f' % c['bep_frac'] if c.get('bep_frac') else '',
                         '%.3f' % c['eta'] if c.get('eta') else '',
                         '%.3f' % c['p_shaft'] if c.get('p_shaft') else '',
                         '%.2f' % c['motor']['kw'] if c.get('motor', {}).get('kw') else '',
                         '%.1f' % c['nq'] if c.get('nq') else '',
                         '1' if c['ok'] else '0',
                         ';'.join(c['reasons'])])
    return os.path.getsize(path)
