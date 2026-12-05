# -*- coding: utf-8 -*-
"""Compare a DXF we wrote with a DXF another program wrote from it.

Reads the source file and every .dxf in the given folder with ezdxf, and prints entity counts per type,
the drawing extents and the layer names on each side. Exit code 1 if the other program's file cannot be
read or loses geometry, so a gate can act on it.
"""
import glob
import json
import os
import sys

import ezdxf


def stat(path):
    doc = ezdxf.readfile(path)
    msp = doc.modelspace()
    ents = list(msp)
    kinds = {}
    for e in ents:
        kinds[e.dxftype()] = kinds.get(e.dxftype(), 0) + 1
    ext = None
    try:
        lo = doc.header.get('$EXTMIN')
        hi = doc.header.get('$EXTMAX')
        if lo and hi and isinstance(lo, (list, tuple)) and isinstance(hi, (list, tuple)):
            ext = [round(float(lo[0]), 2), round(float(lo[1]), 2), round(float(hi[0]), 2), round(float(hi[1]), 2)]
    except Exception:
        ext = None
    return {'file': os.path.basename(path), 'dxfversion': doc.dxfversion, 'entities': len(ents),
            'kinds': kinds, 'extents': ext,
            'layers': sorted(l.dxf.name for l in doc.layers if not l.dxf.name.startswith('Defpoints'))}


def main():
    if len(sys.argv) < 3:
        print('usage: interop_compare.py <source.dxf> <folder with the other program output>')
        return 2
    src_path, folder = sys.argv[1], sys.argv[2]
    out = []
    problems = []
    try:
        src = stat(src_path)
    except Exception as e:
        print(json.dumps({'error': 'the source dxf could not be read: ' + str(e)[:200]}, ensure_ascii=False))
        return 1
    out.append(src)
    for p in sorted(glob.glob(os.path.join(folder, '*.dxf'))):
        try:
            out.append(stat(p))
        except Exception as e:
            out.append({'file': os.path.basename(p), 'error': str(e)[:200]})
    others = out[1:]
    if not others:
        problems.append('the other program wrote no dxf at all')
    for o in others:
        if 'error' in o:
            problems.append(o['file'] + ' could not be read: ' + o['error'])
            continue
        if o['entities'] < src['entities']:
            problems.append('%s has %d entities, the source has %d' % (o['file'], o['entities'], src['entities']))
        if src['extents'] and o['extents']:
            if any(abs(a - b) > 1.0 for a, b in zip(src['extents'], o['extents'])):
                problems.append('%s extents %s differ from the source %s' % (o['file'], o['extents'], src['extents']))
    result = {'ok': not problems, 'problems': problems, 'files': out}
    print(json.dumps(result, ensure_ascii=False, indent=1))
    return 0 if not problems else 1


if __name__ == '__main__':
    sys.exit(main())
