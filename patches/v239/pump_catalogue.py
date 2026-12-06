# -*- coding: utf-8 -*-
"""Pump catalogue: published pump curves from a licence-permitted source, plus placement of a catalogue pump.

GPL-3.0-or-later for this module. The 18 pump curve records in pump_catalogue_data.json are 3-clause BSD
data from the Modelica Buildings Library (LBNL), shipped with its copyright notice and licence text in
LICENSE-Buildings-BSD-3-Clause.txt. The manifest pump_catalogue_manifest.json carries the source URL,
licence, retrieved date and the exclusion list.

Rules this module keeps:
  every point is a published point; nothing is invented, interpolated or smoothed
  a pump with no published curve in a permitted source is stored with curve_status 'none' and no points
  efficiency is computed at read time from the published pressure and power, and is labelled derived
  a qualified engineer must verify any selection before real use
"""
import hashlib
import json
import os

DATA_NAME = 'pump_catalogue_data.json'
MANIFEST_NAME = 'pump_catalogue_manifest.json'
LICENCE_FILE = 'LICENSE-Buildings-BSD-3-Clause.txt'

RHO = 998.2
G = 9.81

SCOPE_TEXT = ('منحنيات منشورة من مصدر يسمح بالتوزيع، منقولة كما هي بدون استيفاء أو تنعيم. '
              'الكفاءة محسوبة من الرفع والقدرة المنشورين. مرجع تصميمي وليس اختيارًا معتمدًا، ويجب أن يراجعه مهندس مؤهل.')
NONE_TEXT = ('لا يوجد منحنى منشور لهذه الطلمبة في أي مصدر يسمح بالتوزيع، فسُجّلت بدون منحنى ولم يُختَرع لها منحنى.')

_cache = {}


def folder():
    return os.path.dirname(os.path.abspath(__file__))


def data_path():
    return os.path.join(folder(), DATA_NAME)


def manifest_path():
    return os.path.join(folder(), MANIFEST_NAME)


def licence_path():
    return os.path.join(folder(), LICENCE_FILE)


def load(path=None):
    """The whole catalogue as a dict. Cached per path."""
    p = path or data_path()
    if p in _cache:
        return _cache[p]
    with open(p, encoding='utf-8') as f:
        data = json.load(f)
    _cache[p] = data
    return data


def data_sha256(path=None):
    """sha256 of the data file with CRLF normalised to LF.

    A Windows checkout turns the newlines into CRLF, so the bytes on disk differ from the bytes the manifest
    recorded even though the content is identical. Normalising here keeps the check meaningful on both.
    """
    raw = open(path or data_path(), 'rb').read().replace(b'\r\n', b'\n')
    return hashlib.sha256(raw).hexdigest()


def data_sha256_raw(path=None):
    return hashlib.sha256(open(path or data_path(), 'rb').read()).hexdigest()


def manifest():
    with open(manifest_path(), encoding='utf-8') as f:
        return json.load(f)


def licence_text():
    with open(licence_path(), encoding='utf-8') as f:
        return f.read()


def records():
    return list(load()['pumps'])


def ids():
    return [r['id'] for r in records()]


def get(pump_id):
    for r in records():
        if r['id'] == pump_id:
            return r
    raise KeyError('pump not in catalogue: %s' % pump_id)


def has_curve(pump_id):
    return get(pump_id)['curve_status'] == 'published' and bool(get(pump_id)['n_points'])


def points(pump_id):
    """Published curve points as (flow m3/s, head m). Head is the published pressure converted to metres.
    Empty list when the pump has no published curve."""
    r = get(pump_id)
    if r['curve_status'] != 'published':
        return []
    return [(float(q), float(h)) for q, h in zip(r['q_m3s'], r['h_m'])]


def pressure_points(pump_id):
    """Published points as (flow m3/s, pressure Pa), exactly as the source prints them."""
    r = get(pump_id)
    if r['curve_status'] != 'published':
        return []
    return [(float(q), float(dp)) for q, dp in zip(r['q_m3s'], r['dp_pa'])]


def power_points(pump_id):
    """Published shaft power points as (flow m3/s, power W)."""
    r = get(pump_id)
    if r['curve_status'] != 'published':
        return []
    return [(float(q), float(p)) for q, p in zip(r['q_m3s'], r['power_w'])]


def efficiency_points(pump_id):
    """DERIVED, not published: eta = q * dp / P at every published point. Returns (flow, eta) pairs."""
    out = []
    for (q, dp), (_q, p) in zip(pressure_points(pump_id), power_points(pump_id)):
        if p > 0:
            out.append((q, (q * dp) / p))
    return out


def envelope(pump_id):
    """Published range of the curve. None when the pump has no curve."""
    pts = points(pump_id)
    if not pts:
        return None
    qs = [q for q, _h in pts]
    hs = [h for _q, h in pts]
    pw = [p for _q, p in power_points(pump_id)]
    eff = efficiency_points(pump_id)
    return {'points': len(pts), 'q_min_m3s': min(qs), 'q_max_m3s': max(qs),
            'q_min_l_s': round(min(qs) * 1000.0, 2), 'q_max_l_s': round(max(qs) * 1000.0, 2),
            'h_max_m': round(max(hs), 2), 'h_min_m': round(min(hs), 2),
            'power_max_kw': round(max(pw) / 1000.0, 3) if pw else None,
            'eta_max_pct': round(max(e for _q, e in eff) * 100.0, 1) if eff else None,
            'q_bep_l_s': round(bep(pump_id)['q_m3s'] * 1000.0, 2) if bep(pump_id) else None}


def bep(pump_id):
    """The published point with the highest derived efficiency. A published point, not a fitted maximum."""
    eff = efficiency_points(pump_id)
    if not eff:
        return None
    q, e = max(eff, key=lambda p: p[1])
    for qq, hh in points(pump_id):
        if abs(qq - q) < 1e-12:
            return {'q_m3s': q, 'h_m': hh, 'eta': e}
    return None


def covers(pump_id, q_m3s, h_m=None):
    """True when the duty flow (and head, when given) falls inside the published curve range.
    Inside the published range only; nothing is extrapolated."""
    pts = points(pump_id)
    if not pts:
        return False
    qs = [q for q, _h in pts]
    if not (min(qs) <= q_m3s <= max(qs)):
        return False
    if h_m is None:
        return True
    hs = [h for _q, h in pts]
    return min(hs) <= h_m <= max(hs)


def search(text=None, q_l_s=None, h_m=None, only_with_curve=False):
    """Catalogue ids filtered by name text and by the published range. Order is the catalogue order."""
    out = []
    t = (text or '').strip().lower()
    for r in records():
        if only_with_curve and r['curve_status'] != 'published':
            continue
        if t and t not in (r['name'] + ' ' + r['name_ar'] + ' ' + str(r.get('family', ''))).lower():
            continue
        if q_l_s is not None and not covers(r['id'], q_l_s / 1000.0):
            continue
        if h_m is not None:
            env = envelope(r['id'])
            if env is None or env['h_max_m'] < h_m:
                continue
        out.append(r['id'])
    return out


def candidate(pump_id):
    """A candidate dict for pump_curves.select(). Points are published points; the fit inside pump_curves is
    derived by the program's maths and is not catalogue data."""
    r = get(pump_id)
    pts = points(pump_id)
    if not pts:
        return {'name': r['name'], 'points': [], 'curve_status': 'none',
                'note': NONE_TEXT, 'catalogue_id': pump_id}
    eff = efficiency_points(pump_id)
    b = bep(pump_id)
    return {'name': r['name'], 'points': pts, 'eff': eff, 'q_bep': b['q_m3s'] if b else None,
            'speed': r.get('speed_rpm') or 1450.0, 'illustrative': False,
            'catalogue_id': pump_id, 'curve_status': 'published',
            'curve_source': provenance(pump_id)['source_urls'], 'derived_eff': True}


def candidates(pump_ids=None):
    return [candidate(i) for i in (pump_ids or ids()) if has_curve(i)]


def select_for_duty(pump_ids, q_l_s, h_m, static_head_m, friction_m, npsha_m=None, rho=RHO, service_factor=1.0):
    """Run the program's pump selection over catalogue pumps. Same maths as the existing pump sheet command."""
    from . import pump_curves as P
    q = float(q_l_s) / 1000.0
    k = P.k_from_design(q, float(friction_m))
    cands = [candidate(i) for i in pump_ids if has_curve(i)]
    if not cands:
        return {'duty': {'q': q, 'h': float(h_m)}, 'candidates': [], 'best': None,
                'note': 'لا يوجد في الكتالوج منحنى منشور يغطي هذا التدفق'}
    res = P.select(cands, q, float(h_m), float(static_head_m), k,
                   (None if npsha_m in (None, 0) else float(npsha_m)), rho, service_factor)
    # carry the catalogue identity and the published points back onto each result, so the window can name the
    # pump and place it, and so a test can compare the points it used with the published ones
    by_name = {c['name']: c for c in cands}
    for out in res['candidates']:
        src = by_name.get(out['name'])
        if src:
            out['catalogue_id'] = src['catalogue_id']
            out['points'] = src['points']
            out['curve_status'] = src['curve_status']
    res['best_id'] = by_name.get(res.get('best') or '', {}).get('catalogue_id')
    return res


def fit_report(pump_id):
    """How far the program's quadratic fit sits from the published points. Evidence, not catalogue data."""
    from . import pump_curves as P
    pts = points(pump_id)
    if len(pts) < 3:
        return None
    coef = P.fit_quadratic(pts)
    worst = 0.0
    for q, h in pts:
        got = P.head(coef, q)
        worst = max(worst, abs(got - h) / max(abs(h), 1e-9))
    return {'rms': coef['rms'], 'worst_relative': worst, 'points': len(pts)}


def provenance(pump_id):
    r = get(pump_id)
    p = r['provenance']
    urls = []
    for key in ('source_1', 'source_2'):
        if p.get(key, {}).get('record_url'):
            urls.append(p[key]['record_url'])
    return {'id': r['id'], 'name': r['name'], 'name_ar': r['name_ar'], 'curve_status': r['curve_status'],
            'licence': (p.get('source_1', {}) or {}).get('licence', ''),
            'source_urls': urls, 'retrieved': p.get('retrieved', ''),
            'manufacturer_datasheet_cited_in_source': p.get('manufacturer_datasheet_cited_in_source'),
            'agreement': p.get('agreement', ''), 'npshr': p.get('npshr', ''),
            'scope': SCOPE_TEXT}


# ------------------------------------------------------------------ placed object
CURVE_PROPS = ('PumpCatalogueId', 'PumpModel', 'PumpCurveStatus', 'PumpCurvePoints',
               'PumpCurveSource', 'PumpCurveLicence', 'PumpCurveRetrieved', 'PumpCurveNote')


def encode_points(pts):
    return ';'.join('%.9f:%.6f' % (q, h) for q, h in pts)


def decode_points(text):
    out = []
    for chunk in (text or '').split(';'):
        chunk = chunk.strip()
        if not chunk:
            continue
        q, h = chunk.split(':')
        out.append((float(q), float(h)))
    return out


def stamp(obj, pump_id):
    """Write the catalogue identity and the published curve onto a placed pump object, read only."""
    r = get(pump_id)
    for key in CURVE_PROPS:
        if not hasattr(obj, key):
            obj.addProperty('App::PropertyString', key, 'Pump curve provenance')
        obj.setEditorMode(key, 1)
    pv = provenance(pump_id)
    obj.PumpCatalogueId = r['id']
    obj.PumpModel = r['name']
    obj.PumpCurveStatus = r['curve_status']
    obj.PumpCurvePoints = encode_points(points(pump_id))
    obj.PumpCurveSource = ' | '.join(pv['source_urls']) if pv['source_urls'] else pv['licence']
    obj.PumpCurveLicence = pv['licence']
    obj.PumpCurveRetrieved = pv['retrieved']
    obj.PumpCurveNote = NONE_TEXT if r['curve_status'] != 'published' else SCOPE_TEXT
    return obj


def place(doc, pump_id, preset='4 x 3', label=None):
    """Place a catalogue pump in the document: the generic pump body with the published curve attached."""
    from . import equipment3d as E
    r = get(pump_id)
    sizes = E.presets('pump')
    if preset not in sizes:
        raise ValueError('مقاس غير متاح للطلمبة: %s' % preset)
    obj = E.create(doc, 'pump', preset)
    stamp(obj, pump_id)
    obj.Label = (label or r['name']) + ' | ' + preset
    doc.recompute()
    return obj


def read_back(obj):
    """Read the catalogue identity and the published curve back off a placed (or reopened) object."""
    return {'id': getattr(obj, 'PumpCatalogueId', ''), 'model': getattr(obj, 'PumpModel', ''),
            'status': getattr(obj, 'PumpCurveStatus', ''), 'points': decode_points(getattr(obj, 'PumpCurvePoints', '')),
            'source': getattr(obj, 'PumpCurveSource', ''), 'licence': getattr(obj, 'PumpCurveLicence', ''),
            'retrieved': getattr(obj, 'PumpCurveRetrieved', ''), 'note': getattr(obj, 'PumpCurveNote', '')}


def summary_ar(pump_id):
    """Two or three Arabic lines for a list row."""
    r = get(pump_id)
    env = envelope(pump_id)
    if env is None:
        return '%s\nبدون منحنى منشور' % r['name_ar']
    return ('%s\n%d نقطة منشورة، التدفق %.2f إلى %.2f لتر/ث، أقصى رفع %.2f م، ترخيص %s'
            % (r['name_ar'], env['points'], env['q_min_l_s'], env['q_max_l_s'], env['h_max_m'], provenance(pump_id)['licence']))
