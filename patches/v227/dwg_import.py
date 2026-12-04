# -*- coding: utf-8 -*-
"""Read a DWG file with the bundled LibreDWG converter and load the result into a FreeCAD document. GPL-3.0-or-later.

The DWG format is not readable by FreeCAD on its own. This module ships with LibreDWG's
dwg2dxf.exe (GPL-3.0-or-later, https://www.gnu.org/software/libredwg/ , source tarball next to
the program in dwg/source/) and uses it only to turn the DWG into a DXF, which FreeCAD's own
DXF reader then opens. Nothing is sent anywhere and no other program is installed.
"""
import os
import subprocess
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DWG_DIR = os.path.join(HERE, 'dwg')
TIMEOUT_SECONDS = 180


def converter():
    """Path of the bundled dwg2dxf executable, or None when this install has no converter."""
    for name in ('dwg2dxf.exe', 'dwg2dxf'):
        p = os.path.join(DWG_DIR, name)
        if os.path.isfile(p):
            return p
    return None


def available():
    return converter() is not None


def _run(args):
    """Run the converter without a console window and return (returncode, text)."""
    kw = {}
    if os.name == 'nt':
        si = subprocess.STARTUPINFO()
        si.dwFlags |= subprocess.STARTF_USESHOWWINDOW
        si.wShowWindow = 0
        kw['startupinfo'] = si
        kw['creationflags'] = 0x08000000
    p = subprocess.run(args, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                       timeout=TIMEOUT_SECONDS, **kw)
    text = p.stdout.decode('utf-8', 'replace') if p.stdout else ''
    return p.returncode, text


def convert(dwg_path, out_dxf=None):
    """Convert one DWG to DXF with the bundled converter. Returns (dxf_path, warnings)."""
    exe = converter()
    if exe is None:
        raise ValueError('أداة قراءة DWG غير موجودة في هذا التثبيت')
    dwg_path = str(dwg_path or '').strip()
    if not dwg_path or not os.path.isfile(dwg_path):
        raise ValueError('ملف DWG غير موجود في المسار المحدد')
    if out_dxf is None:
        folder = tempfile.mkdtemp(prefix='dwg_import_')
        out_dxf = os.path.join(folder, 'converted.dxf')
    code, text = _run([exe, dwg_path, '-y', '-o', out_dxf, '-v2000'])
    warns = [ln.strip() for ln in text.split('\n') if ('arning' in ln or 'rror' in ln) and ln.strip()]
    if code != 0 or not os.path.isfile(out_dxf) or os.path.getsize(out_dxf) < 200:
        raise ValueError('تعذر تحويل ملف DWG. تأكد أن الملف غير تالف وغير محمي بكلمة سر.')
    return out_dxf, warns


def _layer_names(doc):
    """Layer names that the imported objects carry, read from their string properties."""
    found = set()
    for o in doc.Objects:
        for name in getattr(o, 'PropertiesList', []):
            try:
                v = getattr(o, name)
            except Exception:
                continue
            if isinstance(v, str) and v and len(v) < 60 and name.lower() in ('layer', 'group', 'label'):
                found.add(v.strip())
    return sorted(found)


def import_dwg(dwg_path, doc_name=None):
    """Convert and load a DWG into a new document. Returns what was imported."""
    import FreeCAD as App
    import importDXF
    dxf_path, warns = convert(dwg_path)
    base = os.path.splitext(os.path.basename(str(dwg_path)))[0] or 'dwg'
    name = doc_name or ('DWG_' + base)
    doc = App.newDocument(name)
    importDXF.insert(dxf_path, doc.Name)
    doc.recompute()
    objs = [o for o in doc.Objects if hasattr(o, 'Shape') and o.Shape and not o.Shape.isNull()]
    bb = App.BoundBox()
    for o in objs:
        bb.add(o.Shape.BoundBox)
    kinds = {}
    for o in objs:
        kinds[o.TypeId] = kinds.get(o.TypeId, 0) + 1
    return {'doc': doc.Name,
            'objects': len(objs),
            'types': kinds,
            'layers': _layer_names(doc),
            'bbox': [round(bb.XMin, 2), round(bb.YMin, 2), round(bb.XMax, 2), round(bb.YMax, 2)] if bb.isValid() else None,
            'size': [round(bb.XLength, 2), round(bb.YLength, 2)] if bb.isValid() else None,
            'dxf_bytes': os.path.getsize(dxf_path),
            'warnings': warns[:10]}
