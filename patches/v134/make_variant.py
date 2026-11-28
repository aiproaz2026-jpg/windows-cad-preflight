"""Make a layout variant of a gallery script. Usage: make_variant.py SRC DST 'pos json' 'sides json'
pos = {tag: [x_or_null, y_or_null]}, sides = {tag: {terminal: Left|Right}}. The source file is not edited;
the variant is a new file. Position overrides apply when the device is created; side overrides are
applied before the first wire is made."""
import sys, json
src, dst, pos, sides = sys.argv[1:5]
s = open(src, encoding='utf-8').read()
a = "from DeltaEngineering.symbols import create\n"
b = "from DeltaEngineering.domain import add_terminal_wire, netlist\n"
assert a in s and b in s, 'anchors not found in ' + src
pre_a = a + """    import os as _os, json as _json
    _ov = _json.loads(_os.environ.get('SV_POS', '{}')); _sd = _json.loads(_os.environ.get('SV_SIDES', '{}'))
    _create0 = create
    def create(d, kind, tag, pos):
        if tag in _ov:
            x, y = _ov[tag]
            pos = App.Vector(pos.x if x is None else x, pos.y if y is None else y, pos.z)
        return _create0(d, kind, tag, pos)
"""
pre_b = b + """    _aw0 = add_terminal_wire; _applied = set()
    def add_terminal_wire(d, a, sa, b, sb, wid, *r, **k):
        from DeltaEngineering.electrical import set_terminal_sides as _sts
        for _o in d.Objects:
            if hasattr(_o, 'Terminals') and hasattr(_o, 'Tag') and _o.Tag in _sd and (d.Name, _o.Tag) not in _applied:
                _applied.add((d.Name, _o.Tag))
                _m = dict((t, v) for t, v in _sd[_o.Tag].items() if t in [str(x) for x in _o.Terminals])
                if _m:
                    _sts(d, _o, _m)
        return _aw0(d, a, sa, b, sb, wid, *r, **k)
"""
s = s.replace(a, pre_a, 1).replace(b, pre_b, 1)
open(dst, 'w', encoding='utf-8').write(s)
