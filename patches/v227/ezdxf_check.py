# -*- coding: utf-8 -*-
"""Read the DXFs the installed app wrote with a strict third-party reader (ezdxf) and report what it found. GPL-3.0-or-later.

Usage: python ezdxf_check.py <folder with dxf files> <result json path>
"""
import glob
import json
import os
import sys

import ezdxf
from ezdxf import bbox


def main(folder, out_path):
    res = {'reader': 'ezdxf', 'version': ezdxf.__version__, 'folder': folder, 'files': [], 'ok': True}
    for p in sorted(glob.glob(os.path.join(folder, '*.dxf'))):
        item = {'file': os.path.basename(p), 'bytes': os.path.getsize(p)}
        try:
            doc = ezdxf.readfile(p)
            audit = doc.audit()
            msp = doc.modelspace()
            kinds = {}
            for e in msp:
                kinds[e.dxftype()] = kinds.get(e.dxftype(), 0) + 1
            box = bbox.extents(msp, fast=True)
            item.update({'version': doc.dxfversion,
                         'entities': len(msp),
                         'kinds': kinds,
                         'layers': sorted(l.dxf.name for l in doc.layers),
                         'bbox': [round(v, 2) for v in (box.extmin.x, box.extmin.y, box.extmax.x, box.extmax.y)] if box.has_data else None,
                         'audit_errors': len(audit.errors),
                         'audit_fixes': len(audit.fixes),
                         'audit_messages': [getattr(x, 'message', str(x)) for x in (audit.errors + audit.fixes)][:8]})
            item['ok'] = bool(item['audit_errors'] == 0 and item['entities'] > 0 and item['bbox'])
        except Exception as e:
            item.update({'ok': False, 'error': '%s: %s' % (type(e).__name__, str(e)[:300])})
        res['files'].append(item)
        res['ok'] = res['ok'] and item['ok']
    if not res['files']:
        res['ok'] = False
        res['error'] = 'no dxf files found in ' + folder
    with open(out_path, 'w', encoding='utf-8') as f:
        json.dump(res, f, ensure_ascii=False, indent=1)
    print(json.dumps({'ok': res['ok'], 'version': res['version'], 'files': len(res['files']),
                      'summary': [(i['file'], i.get('entities'), i.get('audit_errors'), i.get('ok')) for i in res['files']]},
                     ensure_ascii=False))
    return 0 if res['ok'] else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
