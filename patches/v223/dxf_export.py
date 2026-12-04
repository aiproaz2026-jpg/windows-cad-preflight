# -*- coding: utf-8 -*-
"""DXF export of the drawn solids: project them in one or more directions and write DXF files that other programs can open. GPL-3.0-or-later.

Uses FreeCAD's own TechDraw projector for the projection and FreeCAD's own DXF reader for the round trip.
No third-party converter is involved, and no DWG file is produced.
"""
import os

VIEWS = (('front', 'الأمامي', (0.0, -1.0, 0.0)),
         ('top', 'العلوي', (0.0, 0.0, 1.0)),
         ('right', 'الجانبي', (1.0, 0.0, 0.0)))
ALL = 'الثلاثة معاً'
ENTITY_KINDS = ('LINE', 'ARC', 'CIRCLE', 'SPLINE', 'LWPOLYLINE', 'POLYLINE', 'ELLIPSE')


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


def frame(body):
    """Wrap the projector's entity records in the minimal DXF frame so other programs can open the file."""
    return '0\nSECTION\n2\nENTITIES\n' + body.replace('\r\n', '\n').strip('\n') + '\n0\nENDSEC\n0\nEOF\n'


def count_entities(text):
    lines = text.split('\n')
    kinds = {}
    for i, l in enumerate(lines):
        if l.strip() == '0' and i + 1 < len(lines):
            k = lines[i + 1].strip()
            kinds[k] = kinds.get(k, 0) + 1
    return kinds, sum(v for k, v in kinds.items() if k in ENTITY_KINDS)


def export(doc, folder, stem, views=('front', 'top', 'right')):
    """Write one DXF per requested view into folder. Returns what was written."""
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
        body = TechDraw.projectToDXF(shape, App.Vector(d[0], d[1], d[2]))
        text = frame(body)
        path = os.path.join(folder, stem + '-' + key + '.dxf')
        with open(path, 'w', encoding='utf-8', newline='') as f:
            f.write(text)
        kinds, ent = count_entities(text)
        made.append({'view': key, 'label': label, 'path': path, 'bytes': len(text.encode('utf-8')),
                     'entities': ent, 'kinds': kinds})
    return {'files': made, 'objects': len(objs), 'solids': len(shape.Solids)}
