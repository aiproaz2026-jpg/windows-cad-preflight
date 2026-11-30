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
    out.recompute()
    return out
