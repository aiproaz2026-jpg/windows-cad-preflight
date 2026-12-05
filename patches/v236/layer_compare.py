"""Compare three layer lists for one drawing: source file, our DXF export, our DWG export.

Runs with the runner python (ezdxf available). Reads the doc report written by
patches/v236/layer_export.py inside the app and writes the merged result.
"""
import json
import os
import sys

import ezdxf

work = sys.argv[1] if len(sys.argv) > 1 else 'C:/seed/layerprobe'
out = sys.argv[2] if len(sys.argv) > 2 else 'dist/v21h7/layers/layer_lists.json'

with open(os.path.join(work, 'doc_report.json'), encoding='utf-8') as fh:
    report = json.load(fh)

steps = report.get('steps', {})


def layers_of(path):
    if not path or not os.path.exists(path):
        return {'file': path, 'error': 'missing'}
    doc = ezdxf.readfile(path)
    names = sorted(layer.dxf.name for layer in doc.layers)
    used = {}
    for entity in doc.modelspace():
        name = entity.dxf.get('layer', '0')
        used[name] = used.get(name, 0) + 1
    return {
        'file': os.path.basename(path),
        'bytes': os.path.getsize(path),
        'layers': names,
        'entities_per_layer': used,
        'audit_errors': len(doc.audit().errors),
    }


result = {
    'source_file': os.path.basename(report.get('source_file', '')),
    'drawing': os.path.basename(report.get('source_file', '')),
    'ezdxf': ezdxf.__version__,
    'source_layers': layers_of(report.get('source_file')),
    'document_layers': steps.get('document_layers'),
    'dxf_export_layers': layers_of(steps.get('dxf_path')),
    'dwg_export_layers': layers_of(steps.get('dwg_back_dxf')),
    'dxf_export_step': steps.get('dxf_export'),
    'dwg_export_step': steps.get('dwg_export'),
    'errors': {k: v for k, v in steps.items() if 'error' in k},
}

os.makedirs(os.path.dirname(out), exist_ok=True)
with open(out, 'w', encoding='utf-8') as fh:
    json.dump(result, fh, indent=2, ensure_ascii=False)

print('source layers      :', result['source_layers'].get('layers'))
print('document layers    :', result['document_layers'])
print('dxf export layers  :', result['dxf_export_layers'].get('layers'))
print('dwg export layers  :', result['dwg_export_layers'].get('layers'))
print('entities per layer (dxf):', result['dxf_export_layers'].get('entities_per_layer'))
