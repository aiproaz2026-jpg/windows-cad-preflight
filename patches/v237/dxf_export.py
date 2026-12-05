# -*- coding: utf-8 -*-
"""DXF export of the drawn solids: project them in one or more directions and write DXF files that other programs can open. GPL-3.0-or-later.

Uses FreeCAD's own TechDraw projector for the projection and FreeCAD's own DXF reader for the round trip.
No third-party converter is involved, and no DWG file is produced.

The projector returns bare entity records. This module wraps them in a complete DXF (AC1015 / R2000):
HEADER with $ACADVER, $INSUNITS and the drawing extents, TABLES with an LTYPE, LAYER, STYLE, APPID,
DIMSTYLE and BLOCK_RECORD entry for every name used, BLOCKS with the model and paper space blocks,
the ENTITIES section with a unique handle on every record, and the OBJECTS section with the root
dictionary. Splines of degree 1 (what the projector writes for flattened curves) become LWPOLYLINE,
which is the same polyline without the knot vector that strict readers reject.
"""
import os

VIEWS = (('front', 'الأمامي', (0.0, -1.0, 0.0)),
         ('top', 'العلوي', (0.0, 0.0, 1.0)),
         ('right', 'الجانبي', (1.0, 0.0, 0.0)))
ALL = 'الثلاثة معاً'
ENTITY_KINDS = ('LINE', 'ARC', 'CIRCLE', 'SPLINE', 'LWPOLYLINE', 'POLYLINE', 'ELLIPSE')

# entity record kinds this writer knows how to give handles and subclass markers to
_GEOMETRY = ('LINE', 'ARC', 'CIRCLE', 'SPLINE', 'LWPOLYLINE', 'POLYLINE', 'ELLIPSE', 'POINT',
             'TEXT', 'MTEXT', 'SOLID', '3DFACE', 'INSERT', 'HATCH')


def solids(doc):
    """Every object that carries a real solid, in document order."""
    out = []
    for o in doc.Objects:
        try:
            sh = getattr(o, 'Shape', None)
            if sh is not None and not sh.isNull() and sh.Solids:
                out.append(o)
        except Exception:
            pass
    return out


def _pairs(body):
    """The projector body as (code, value) pairs, newlines normalised."""
    lines = body.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    out = []
    i = 0
    while i + 1 < len(lines):
        out.append((lines[i].strip(), lines[i + 1]))
        i += 2
    return out


def _records(pairs):
    """Split the pairs into entity records: [(kind, [(code, value), ...]), ...]."""
    recs = []
    cur = None
    for code, val in pairs:
        if code == '0':
            if cur is not None:
                recs.append(cur)
            cur = (val.strip(), [])
        elif cur is not None:
            cur[1].append((code, val))
    if cur is not None:
        recs.append(cur)
    return recs


def _get(fields, code, default=None):
    for c, v in fields:
        if c == code:
            return v
    return default


def _getall(fields, code):
    return [v for c, v in fields if c == code]


def _num(v, default=0.0):
    try:
        return float(str(v).strip())
    except Exception:
        return default


class _Handles(object):
    def __init__(self, start=0x100):
        self.n = start

    def next(self):
        h = '%X' % self.n
        self.n += 1
        return h


def _spline_to_points(fields):
    """Vertices of a degree 1 spline, or None when the spline is a real curve."""
    degree = int(_num(_get(fields, '71', '0'), 0))
    if degree != 1:
        return None
    xs = [_num(v) for v in _getall(fields, '10')]
    ys = [_num(v) for v in _getall(fields, '20')]
    zs = [_num(v) for v in _getall(fields, '30')]
    if len(xs) < 2 or len(xs) != len(ys):
        return None
    pts = []
    for i in range(len(xs)):
        z = zs[i] if i < len(zs) else 0.0
        pts.append((xs[i], ys[i], z))
    return pts


def _entity_lines(kind, fields, layer, h):
    """One entity record as DXF lines, with handle, subclass markers and layer."""
    out = ['0', kind, '5', h, '100', 'AcDbEntity', '8', layer]
    if kind == 'LINE':
        out += ['100', 'AcDbLine',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0'),
                '11', _get(fields, '11', '0.0'), '21', _get(fields, '21', '0.0'), '31', _get(fields, '31', '0.0')]
    elif kind == 'CIRCLE':
        out += ['100', 'AcDbCircle',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0'),
                '40', _get(fields, '40', '0.0')]
    elif kind == 'ARC':
        out += ['100', 'AcDbCircle',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0'),
                '40', _get(fields, '40', '0.0'),
                '100', 'AcDbArc',
                '50', _get(fields, '50', '0.0'), '51', _get(fields, '51', '360.0')]
    elif kind == 'ELLIPSE':
        out += ['100', 'AcDbEllipse',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0'),
                '11', _get(fields, '11', '1.0'), '21', _get(fields, '21', '0.0'), '31', _get(fields, '31', '0.0'),
                '40', _get(fields, '40', '1.0'),
                '41', _get(fields, '41', '0.0'), '42', _get(fields, '42', str(6.283185307179586))]
    elif kind == 'LWPOLYLINE':
        xs = _getall(fields, '10')
        ys = _getall(fields, '20')
        out += ['100', 'AcDbPolyline', '90', str(len(xs)), '70', _get(fields, '70', '0')]
        for i in range(len(xs)):
            out += ['10', xs[i], '20', ys[i] if i < len(ys) else '0.0']
    elif kind == 'POINT':
        out += ['100', 'AcDbPoint',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0')]
    elif kind == 'TEXT':
        out += ['100', 'AcDbText',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0'),
                '40', _get(fields, '40', '2.5'), '1', _get(fields, '1', ''),
                '50', _get(fields, '50', '0.0'), '7', 'Standard',
                '100', 'AcDbText', '73', _get(fields, '73', '0')]
    elif kind == 'MTEXT':
        out += ['100', 'AcDbMText',
                '10', _get(fields, '10', '0.0'), '20', _get(fields, '20', '0.0'), '30', _get(fields, '30', '0.0'),
                '40', _get(fields, '40', '2.5'), '41', _get(fields, '41', '0.0'),
                '71', _get(fields, '71', '1'), '72', _get(fields, '72', '1'),
                '1', _get(fields, '1', ''), '7', 'Standard']
    elif kind == 'SPLINE':
        out += ['100', 'AcDbSpline',
                '70', _get(fields, '70', '8'), '71', _get(fields, '71', '3'),
                '72', _get(fields, '72', str(len(_getall(fields, '40')))),
                '73', _get(fields, '73', str(len(_getall(fields, '10')))),
                '74', _get(fields, '74', '0')]
        for v in _getall(fields, '40'):
            out += ['40', v]
        xs, ys, zs = _getall(fields, '10'), _getall(fields, '20'), _getall(fields, '30')
        for i in range(len(xs)):
            out += ['10', xs[i], '20', ys[i] if i < len(ys) else '0.0',
                    '30', zs[i] if i < len(zs) else '0.0']
    else:
        # a kind this writer has no layout for: keep the record, add handle, layer and subclass marker
        out += ['100', 'AcDb' + kind.capitalize()]
        for c, v in fields:
            if c in ('5', '8', '100'):
                continue
            out += [c, v]
    return out


def _lwpolyline_from_points(pts, layer, h):
    out = ['0', 'LWPOLYLINE', '5', h, '100', 'AcDbEntity', '8', layer,
           '100', 'AcDbPolyline', '90', str(len(pts)), '70', '0']
    for x, y, _z in pts:
        out += ['10', '%.6f' % x, '20', '%.6f' % y]
    return out


def _table_head(name, h, count):
    return ['0', 'TABLE', '2', name, '5', h, '100', 'AcDbSymbolTable', '70', str(count)]


def frame(body, units=4, title=''):
    """Wrap the projector's entity records in a complete R2000 DXF that other programs can open.

    units: DXF $INSUNITS code, 4 = millimetres, 1 = inches.
    """
    recs = _records(_pairs(body))
    used_layers = []
    for kind, fields in recs:
        lay = (_get(fields, '8', '0') or '0').strip() or '0'
        if lay not in used_layers:
            used_layers.append(lay)
    if '0' not in used_layers:
        used_layers.insert(0, '0')

    hs = _Handles(0x100)
    # entity records first, so the extents and the handle seed are known
    ent_lines = []
    xs, ys = [], []
    for kind, fields in recs:
        lay = (_get(fields, '8', '0') or '0').strip() or '0'
        if kind == 'SPLINE':
            pts = _spline_to_points(fields)
            if pts is not None:
                ent_lines += _lwpolyline_from_points(pts, lay, hs.next())
                xs += [p[0] for p in pts]
                ys += [p[1] for p in pts]
                continue
        if kind == 'POLYLINE':
            ent_lines += _entity_lines('LWPOLYLINE', fields, lay, hs.next())
            xs += [_num(v) for v in _getall(fields, '10')]
            ys += [_num(v) for v in _getall(fields, '20')]
            continue
        if kind not in _GEOMETRY:
            continue
        ent_lines += _entity_lines(kind, fields, lay, hs.next())
        for code, bucket in (('10', xs), ('11', xs), ('20', ys), ('21', ys)):
            bucket += [_num(v) for v in _getall(fields, code)]

    xmin, xmax = (min(xs), max(xs)) if xs else (0.0, 0.0)
    ymin, ymax = (min(ys), max(ys)) if ys else (0.0, 0.0)
    ext = [xmin, ymin, xmax, ymax]

    out = ['0', 'SECTION', '2', 'HEADER',
           '9', '$ACADVER', '1', 'AC1015',
           '9', '$INSUNITS', '70', str(units),
           '9', '$MEASUREMENT', '70', '1' if units == 4 else '0',
           '9', '$LUNITS', '70', '2',
           '9', '$LUPREC', '70', '4',
           '9', '$LTSCALE', '40', '1.0',
           '9', '$TEXTSTYLE', '7', 'Standard',
           '9', '$CLAYER', '8', '0',
           '9', '$DIMSTYLE', '2', 'Standard',
           '9', '$EXTMIN', '10', '%.6f' % ext[0], '20', '%.6f' % ext[1], '30', '0.0',
           '9', '$EXTMAX', '10', '%.6f' % ext[2], '20', '%.6f' % ext[3], '30', '0.0',
           '9', '$HANDSEED', '5', 'HANDSEEDPLACEHOLDER',
           '0', 'ENDSEC']

    # TABLES
    out += ['0', 'SECTION', '2', 'TABLES']
    out += _table_head('VPORT', '8', 1)
    out += ['0', 'VPORT', '5', '94', '100', 'AcDbSymbolTableRecord', '100', 'AcDbViewportTableRecord',
            '2', '*ACTIVE', '70', '0',
            '10', '0.0', '20', '0.0', '11', '1.0', '21', '1.0',
            '12', '%.6f' % ((ext[0] + ext[2]) / 2.0), '22', '%.6f' % ((ext[1] + ext[3]) / 2.0),
            '13', '0.0', '23', '0.0', '14', '10.0', '24', '10.0', '15', '10.0', '25', '10.0',
            '16', '0.0', '26', '0.0', '36', '1.0', '17', '0.0', '27', '0.0', '37', '0.0',
            '40', '%.6f' % max(1.0, (ext[3] - ext[1]) * 1.1 or 297.0), '41', '1.5',
            '42', '50.0', '43', '0.0', '44', '0.0', '50', '0.0', '51', '0.0',
            '71', '0', '72', '100', '73', '1', '74', '3', '75', '0', '76', '0', '77', '0', '78', '0']
    out += ['0', 'ENDTAB']
    out += _table_head('LTYPE', '5', 3)
    for name, desc in (('ByBlock', ''), ('ByLayer', ''), ('CONTINUOUS', 'Solid line')):
        out += ['0', 'LTYPE', '5', hs.next(), '100', 'AcDbSymbolTableRecord', '100', 'AcDbLinetypeTableRecord',
                '2', name, '70', '0', '3', desc, '72', '65', '73', '0', '40', '0.0']
    out += ['0', 'ENDTAB']
    out += _table_head('LAYER', '2', len(used_layers))
    for lay in used_layers:
        out += ['0', 'LAYER', '5', hs.next(), '100', 'AcDbSymbolTableRecord', '100', 'AcDbLayerTableRecord',
                '2', lay, '70', '0', '62', '7', '6', 'CONTINUOUS']
    out += ['0', 'ENDTAB']
    out += _table_head('STYLE', '3', 1)
    out += ['0', 'STYLE', '5', hs.next(), '100', 'AcDbSymbolTableRecord', '100', 'AcDbTextStyleTableRecord',
            '2', 'Standard', '70', '0', '40', '0.0', '41', '1.0', '50', '0.0', '71', '0', '42', '2.5',
            '3', 'txt', '4', '']
    out += ['0', 'ENDTAB']
    out += _table_head('VIEW', '6', 0)
    out += ['0', 'ENDTAB']
    out += _table_head('UCS', '7', 0)
    out += ['0', 'ENDTAB']
    out += _table_head('APPID', '9', 1)
    out += ['0', 'APPID', '5', hs.next(), '100', 'AcDbSymbolTableRecord', '100', 'AcDbRegAppTableRecord',
            '2', 'ACAD', '70', '0']
    out += ['0', 'ENDTAB']
    out += _table_head('DIMSTYLE', 'A', 1)
    out += ['0', 'DIMSTYLE', '105', hs.next(), '100', 'AcDbSymbolTableRecord', '100', 'AcDbDimStyleTableRecord',
            '2', 'Standard', '70', '0']
    out += ['0', 'ENDTAB']
    out += _table_head('BLOCK_RECORD', '1', 2)
    out += ['0', 'BLOCK_RECORD', '5', '1F', '100', 'AcDbSymbolTableRecord', '100', 'AcDbBlockTableRecord',
            '2', '*Model_Space']
    out += ['0', 'BLOCK_RECORD', '5', '1B', '100', 'AcDbSymbolTableRecord', '100', 'AcDbBlockTableRecord',
            '2', '*Paper_Space']
    out += ['0', 'ENDTAB']
    out += ['0', 'ENDSEC']

    # BLOCKS: the two space blocks every DXF must carry
    out += ['0', 'SECTION', '2', 'BLOCKS']
    for bname, hb, he in (('*Model_Space', '20', '21'), ('*Paper_Space', '1C', '1D')):
        out += ['0', 'BLOCK', '5', hb, '330', '1F' if bname == '*Model_Space' else '1B',
                '100', 'AcDbEntity', '8', '0', '100', 'AcDbBlockBegin',
                '2', bname, '70', '0', '10', '0.0', '20', '0.0', '30', '0.0', '3', bname, '1', '']
        out += ['0', 'ENDBLK', '5', he, '330', '1F' if bname == '*Model_Space' else '1B',
                '100', 'AcDbEntity', '8', '0', '100', 'AcDbBlockEnd']
    out += ['0', 'ENDSEC']

    # ENTITIES
    out += ['0', 'SECTION', '2', 'ENTITIES']
    out += ent_lines
    out += ['0', 'ENDSEC']

    # OBJECTS: the root dictionary
    out += ['0', 'SECTION', '2', 'OBJECTS']
    out += ['0', 'DICTIONARY', '5', 'C', '330', '0', '100', 'AcDbDictionary', '281', '1',
            '3', 'ACAD_GROUP', '350', 'D']
    out += ['0', 'DICTIONARY', '5', 'D', '330', 'C', '100', 'AcDbDictionary', '281', '1']
    out += ['0', 'ENDSEC', '0', 'EOF']
    # the seed has to sit above every handle in the file, and the tables are written after the header
    text = '\n'.join(out) + '\n'
    return text.replace('HANDSEEDPLACEHOLDER', '%X' % (hs.n + 0x40))


def count_entities(text):
    lines = text.split('\n')
    kinds = {}
    for i, l in enumerate(lines):
        if l.strip() == '0' and i + 1 < len(lines):
            k = lines[i + 1].strip()
            kinds[k] = kinds.get(k, 0) + 1
    return kinds, sum(v for k, v in kinds.items() if k in ENTITY_KINDS)


def _layer_name(label, index):
    """A DXF-safe layer name from an object label: letters, digits and underscore only."""
    keep = ''.join(ch if (ch.isalnum() and ord(ch) < 128) or ch == '_' else '_' for ch in str(label))
    keep = keep.strip('_') or ('PART_%d' % (index + 1))
    return keep[:60]


def _relayer(body, layer):
    """Put every entity record of a projector body on one named layer (code 8)."""
    lines = body.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    if lines and lines[-1] == '':
        lines.pop()
    for i in range(0, len(lines) - 1, 2):
        if lines[i].strip() == '8':
            lines[i + 1] = layer
    return '\n'.join(lines) + '\n'


def layer_audit(text):
    """Read a DXF text with no outside library: which layers the LAYER table declares, how many
    entities sit on each layer, and which layers entities use without declaring them."""
    lines = text.replace('\r\n', '\n').replace('\r', '\n').split('\n')
    pairs = [(lines[i].strip(), lines[i + 1].strip()) for i in range(0, len(lines) - 1, 2)]
    declared = []
    section = ''
    table = ''
    i = 0
    while i < len(pairs):
        code, val = pairs[i]
        if code == '0' and val == 'SECTION' and i + 1 < len(pairs) and pairs[i + 1][0] == '2':
            section = pairs[i + 1][1]
        elif code == '0' and val == 'ENDSEC':
            section = ''
        elif section == 'TABLES' and code == '0' and val == 'TABLE' and i + 1 < len(pairs):
            table = pairs[i + 1][1]
        elif section == 'TABLES' and table == 'LAYER' and code == '0' and val == 'LAYER':
            j = i + 1
            while j < len(pairs) and pairs[j][0] != '0':
                if pairs[j][0] == '2':
                    declared.append(pairs[j][1])
                j += 1
        i += 1
    # per-layer counts: an entity's layer is read after the 0 record that starts it
    per_layer = {}
    section = ''
    cur = None
    for code, val in pairs:
        if code == '0' and val == 'SECTION':
            section = 'PENDING'
            continue
        if section == 'PENDING' and code == '2':
            section = val
            continue
        if code == '0' and val == 'ENDSEC':
            if cur is not None:
                per_layer[cur] = per_layer.get(cur, 0) + 1
            cur = None
            section = ''
            continue
        if section != 'ENTITIES':
            continue
        if code == '0':
            if cur is not None:
                per_layer[cur] = per_layer.get(cur, 0) + 1
            cur = '0' if (val in ENTITY_KINDS or val in _GEOMETRY) else None
        elif code == '8' and cur is not None:
            cur = val
    missing = sorted(l for l in per_layer if l not in declared)
    return {'declared': sorted(set(declared)), 'entities_per_layer': per_layer,
            'entities': sum(per_layer.values()), 'undeclared': missing}


def check_layers(text):
    """Raise when any entity uses a layer the LAYER table does not declare."""
    a = layer_audit(text)
    if a['undeclared']:
        raise ValueError('layers used by entities but not declared in the LAYER table: ' + ', '.join(a['undeclared']))
    return a


def export(doc, folder, stem, views=('front', 'top', 'right'), units=4, layers='single'):
    """Write one DXF per requested view into folder. Returns what was written.

    layers: 'single' keeps the projector's one layer; 'by_object' projects each solid on its own
    and puts it on a layer named after the object.
    """
    import FreeCAD as App
    import Part
    import TechDraw
    objs = solids(doc)
    if not objs:
        raise ValueError('لا توجد مجسمات في المستند لتصديرها')
    if not views:
        raise ValueError('لم تُحدد أي مسقط للتصدير')
    if not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    shape = Part.makeCompound([o.Shape for o in objs])
    made = []
    for key, label, d in VIEWS:
        if key not in views:
            continue
        if layers == 'by_object':
            parts = []
            used = set()
            for n, o in enumerate(objs):
                name = _layer_name(getattr(o, 'Label', None) or getattr(o, 'Name', ''), n)
                while name in used:
                    name += '_%d' % (n + 1)
                used.add(name)
                parts.append(_relayer(TechDraw.projectToDXF(o.Shape, App.Vector(d[0], d[1], d[2])), name))
            body = ''.join(parts)
        else:
            body = TechDraw.projectToDXF(shape, App.Vector(d[0], d[1], d[2]))
        text = frame(body, units=units)
        layers = check_layers(text)
        path = os.path.join(folder, stem + '-' + key + '.dxf')
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        kinds, ent = count_entities(text)
        made.append({'view': key, 'label': label, 'path': path, 'bytes': len(text.encode('utf-8')),
                     'entities': ent, 'kinds': kinds, 'layers': layers})
    return {'files': made, 'objects': len(objs), 'solids': len(shape.Solids)}
