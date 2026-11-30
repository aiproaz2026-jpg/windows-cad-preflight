# v176: exploded copy of a model. Each part moves away from the assembly centre by `factor` times its own offset, plus a minimum step so parts that sit on the centre still separate. The source document is not changed.
import FreeCAD as App
import Part

def exploded_document(doc, factor=0.6, min_step=0.0, name='Exploded'):
    from .documents import model_objects, world_shape
    objs = model_objects(doc)
    if not objs:
        raise ValueError('No model geometry to explode')
    shapes = [world_shape(o) for o in objs]
    boxes = [s.BoundBox for s in shapes]
    bb = App.BoundBox()
    for b in boxes:
        bb.add(b)
    centre = bb.Center
    out = App.newDocument(name)
    size = max(bb.XLength, bb.YLength, bb.ZLength, 1.0)
    step = min_step or size * 0.08
    for i, (o, s, b) in enumerate(zip(objs, shapes, boxes)):
        v = b.Center.sub(centre)
        d = App.Vector(v.x * factor, v.y * factor, v.z * factor)
        if d.Length < 1e-6:
            d = App.Vector(0, 0, step * (i + 1))
        elif d.Length < step:
            d.normalize()
            d = App.Vector(d.x * step, d.y * step, d.z * step)
        c = s.copy()
        c.translate(d)
        f = out.addObject('Part::Feature', 'E%d' % i)
        f.Shape = c
        f.Label = o.Label
        # v181: ghost of the original position (drawn dashed, not counted as a part)
        try:
            if d.Length > 1e-6:
                g = out.addObject('Part::Feature', 'G%d' % i)
                g.Shape = s.copy()
                g.Label = 'ghost %d' % (i + 1)
                g.addProperty('App::PropertyBool', 'DeltaGhost', 'Delta', 'original position ghost')
                g.DeltaGhost = True
        except Exception:
            pass
        # v179: trace line from the original centre to the exploded centre (drawn on the sheet, not counted as a part)
        try:
            if d.Length > 1e-6:
                ln = Part.makeLine(b.Center, b.Center.add(d))
                t = out.addObject('Part::Feature', 'T%d' % i)
                t.Shape = ln
                t.Label = 'trace %d' % (i + 1)
                t.addProperty('App::PropertyBool', 'DeltaTrace', 'Delta', 'explode trace line')
                t.DeltaTrace = True
        except Exception:
            pass
    out.recompute()
    return out


def export_exploded(doc, path, view_name='Front', factor=0.6, dens=(1, 2, 3, 5, 8, 10, 15, 20, 30, 50)):
    """Build the exploded copy, write one A3 sheet, close the temporary copy. Returns the sheet info."""
    from . import scaled_output as SO
    ex = exploded_document(doc, factor=factor, name='Exploded_' + doc.Name)
    try:
        ex.Label = doc.Label + ' (تفجيري)'
    except Exception:
        pass
    try:
        last = None
        for den in dens:
            try:
                info = SO.export_scaled(ex, path, den, view_name=view_name)
                info['explode_factor'] = factor
                return info
            except ValueError as e:
                last = e
        raise ValueError(str(last))
    finally:
        try:
            App.closeDocument(ex.Name)
        except Exception:
            pass
