"""Report what our own DXF holds, for the interop comparison. Writes json next to the repo root."""
import json
import sys

import ezdxf
from ezdxf import bbox

src = sys.argv[1] if len(sys.argv) > 1 else "dist/v21h6/dxf216/station-Front.dxf"
dst = sys.argv[2] if len(sys.argv) > 2 else "dist/v21h6/interop/ezdxf.json"

out = {"ezdxf": ezdxf.__version__, "file": src}
doc = ezdxf.readfile(src)
msp = doc.modelspace()
out["dxf_entities"] = len(list(msp))
out["dxf_layers"] = [layer.dxf.name for layer in doc.layers]
out["dxf_audit_errors"] = len(doc.audit().errors)
ext = bbox.extents(msp)
out["dxf_extents_mm"] = (
    [round(v, 2) for v in (ext.extmin.x, ext.extmin.y, ext.extmax.x, ext.extmax.y)]
    if ext.has_data
    else None
)
with open(dst, "w", encoding="utf-8") as fh:
    json.dump(out, fh, indent=2, ensure_ascii=False)
print(json.dumps(out, indent=2, ensure_ascii=False))
