# -*- coding: utf-8 -*-
"""Write a DWG file from the DXF our own export path produces, using the bundled LibreDWG dxf2dwg converter.

This writer is experimental. It is LibreDWG 0.15.9511, which writes DWG versions 2000 and 2004 that read back
cleanly here, and a 2007 file that some readers refuse, so the command labels itself experimental and says so in
its own result message. Every written file is read back with the bundled dwg2dxf and its object count reported,
so the engineer sees whether the file carries the drawing before he hands it to anyone. GPL-3.0-or-later.
"""
import os
import subprocess

VERSIONS = [('r2000', 'إصدار 2000'),
            ('r2004', 'إصدار 2004'),
            ('r2007', 'إصدار 2007، قد لا يفتح في بعض البرامج')]
DEFAULT_VERSION = 'r2004'
EXPERIMENTAL_NOTE = ('هذا التصدير تجريبي. الملف يكتبه LibreDWG، وهو برنامج حر لكن كاتبه غير مكتمل. '
                     'إصدارا 2000 و2004 هما الأنسب، وإصدار 2007 قد لا يفتح في بعض البرامج. '
                     'افتح الملف في برنامج CAD وراجعه قبل أي تسليم.')


def _here():
    return os.path.dirname(os.path.abspath(__file__))


def _dwg_dir():
    return os.path.join(_here(), 'dwg')


def _tool(name):
    """Find a bundled LibreDWG program, allowing an override for a test install."""
    env = os.environ.get('DELTA_DWG_DIR')
    cands = []
    if env:
        cands.append(os.path.join(env, name))
    # DELTA_DWG_DISABLE_BUNDLE=1 is a test hook. It lets the gate prove the message a user sees when the
    # install really carries no converter, without moving or renaming anything inside the installation.
    if os.environ.get('DELTA_DWG_DISABLE_BUNDLE', '') != '1':
        cands.append(os.path.join(_dwg_dir(), name))
    for c in cands:
        if os.path.isfile(c):
            return c
    for c in cands:
        if os.path.isfile(c + '.exe'):
            return c + '.exe'
    return ''


def converter():
    return _tool('dxf2dwg')


def reader():
    return _tool('dwg2dxf')


def available():
    return bool(converter())


def convert(dxf_path, dwg_path, version=DEFAULT_VERSION, timeout=240):
    """Run dxf2dwg on one DXF. Returns the warning lines it printed, the size and the paths."""
    exe = converter()
    if not exe:
        raise RuntimeError('أداة كتابة DWG غير موجودة في هذا التثبيت. أعد تثبيت البرنامج كاملاً.')
    if not os.path.isfile(dxf_path):
        raise RuntimeError('ملف DXF المصدر غير موجود')
    out_dir = os.path.dirname(os.path.abspath(dwg_path))
    if out_dir and not os.path.isdir(out_dir):
        os.makedirs(out_dir, exist_ok=True)
    cmd = [exe, '-y', '--as', version, '-o', dwg_path, dxf_path]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        raw, _ = p.communicate(timeout=timeout)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass
        raise RuntimeError('توقفت أداة كتابة DWG بدون نتيجة')
    text = (raw or b'').decode('utf-8', 'replace')
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    warn = [ln for ln in lines if ('WARN' in ln.upper() or 'ERROR' in ln.upper())]
    if not os.path.isfile(dwg_path):
        raise RuntimeError('لم تُكتب أي ملف DWG. رسالة الأداة: ' + (' | '.join(lines[-4:]) or 'بدون رسالة'))
    return {'path': dwg_path, 'bytes': os.path.getsize(dwg_path), 'version': version,
            'warnings': warn, 'lines': lines[-8:], 'exit': p.returncode}


def read_back(dwg_path, tmp_dir, version=DEFAULT_VERSION, timeout=240):
    """Read the written DWG back with the bundled dwg2dxf and count what came out."""
    exe = reader()
    if not exe:
        return {'ok': False, 'reason': 'أداة قراءة DWG غير موجودة في هذا التثبيت', 'entities': 0}
    if not os.path.isdir(tmp_dir):
        os.makedirs(tmp_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(dwg_path))[0]
    back = os.path.join(tmp_dir, stem + '_back.dxf')
    cmd = [exe, dwg_path, '-y', '-o', back, '-v2000']
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    try:
        raw, _ = p.communicate(timeout=timeout)
    except Exception:
        try:
            p.kill()
        except Exception:
            pass
        return {'ok': False, 'reason': 'توقفت أداة القراءة بدون نتيجة', 'entities': 0}
    text = (raw or b'').decode('utf-8', 'replace')
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    if not os.path.isfile(back):
        return {'ok': False, 'reason': (' | '.join(lines[-3:]) or 'لم يُقرأ الملف'), 'entities': 0,
                'path': back, 'exit': p.returncode}
    from . import dxf_export as X
    try:
        body = open(back, encoding='utf-8', errors='replace').read()
        _kinds, n = X.count_entities(body)
    except Exception:
        n = 0
    return {'ok': n > 0, 'entities': n, 'path': back, 'bytes': os.path.getsize(back),
            'exit': p.returncode, 'lines': lines[-6:]}


def report_lines(results):
    """The lines the command shows after writing: one block per file, then the experimental note."""
    out = []
    for r in results:
        out.append(os.path.basename(r['path']))
        out.append('الإصدار')
        out.append(r['version'])
        out.append('حجم الملف بالبايت')
        out.append(str(r['bytes']))
        out.append('عدد العناصر عند إعادة القراءة')
        out.append(str(r.get('read_back', {}).get('entities', 0)))
        if r.get('warnings'):
            out.append('عدد ملاحظات الكاتب')
            out.append(str(len(r['warnings'])))
        else:
            out.append('لا ملاحظات من الكاتب')
        out.append('')
    out.append(EXPERIMENTAL_NOTE)
    return out
