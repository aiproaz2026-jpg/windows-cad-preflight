# CI test (headless FreeCAD): v161 scaled drawing sheet on a small model. Evidence only.
import os, sys, json, glob, traceback
import FreeCAD as App
OUT = r'C:/seed/sheet166'
os.makedirs(OUT, exist_ok=True)
R = {'steps': {}}
def save():
    open(OUT + '/result.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=True, indent=1, default=str))
try:
    for p in glob.glob(r'C:/DeltaTest/Mod/*'):
        if os.path.isdir(p) and p not in sys.path: sys.path.append(p)
    os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
    from PySide import QtGui
    if QtGui.QGuiApplication.instance() is None:
        R['app'] = QtGui.QGuiApplication([])
    from DeltaEngineering import scaled_output as SO
    from DeltaEngineering.documents import new_project
    import Part
    d = new_project('Sheet161')
    def tube(name, ro, ri, ln, pos, rot=None):
        o = d.addObject('Part::Cylinder', name + '_o'); o.Radius = ro; o.Height = ln
        i = d.addObject('Part::Cylinder', name + '_i'); i.Radius = ri; i.Height = ln
        c = d.addObject('Part::Cut', name); c.Base = o; c.Tool = i
        for x in (o, i):
            x.Placement = App.Placement(pos, rot or App.Rotation())
        c.Label = 'ماسورة ' + name
        return c
    tube('P1', 44.45, 38.95, 1200, App.Vector(300, 0, 200), App.Rotation(App.Vector(0, 1, 0), 90))
    tube('P2', 44.45, 38.95, 900, App.Vector(300, 0, 200))
    tube('P3', 57, 50, 700, App.Vector(1500, 0, 200), App.Rotation(App.Vector(0, 1, 0), 90))
    b = d.addObject('Part::Box', 'Pump'); b.Length = 400; b.Width = 250; b.Height = 300; b.Placement.Base = App.Vector(-100, -125, 50); b.Label = 'مضخة'
    v = d.addObject('Part::Sphere', 'Valve'); v.Radius = 80; v.Placement.Base = App.Vector(900, 0, 200); v.Label = 'صمام'
    k = d.addObject('Part::Cone', 'Red'); k.Radius1 = 57; k.Radius2 = 44.45; k.Height = 150; k.Placement = App.Placement(App.Vector(1350, 0, 200), App.Rotation(App.Vector(0, 1, 0), 90)); k.Label = 'مخفض'
    d.recompute()
    R['n_model_objects'] = len(__import__('DeltaEngineering.documents', fromlist=['x']).model_objects(d))
    for view in ('Top', 'Front', 'Right'):
        done = None
        for den in (5, 8, 10, 15, 20, 30, 50):
            path = OUT + '/sheet-' + view + '.pdf'
            try:
                r = SO.export_scaled(d, path, den, view_name=view); done = (den, r); break
            except ValueError as e:
                R['steps'][view + '_den%d_rejected' % den] = str(e)[:90]
        R['steps'][view] = {'den': done[0] if done else None, 'result': done[1] if done else None,
                            'bytes': os.path.getsize(path) if done else 0}
        save()
    R['ok'] = all(R['steps'][v]['den'] for v in ('Top', 'Front', 'Right'))
except Exception:
    R['error'] = traceback.format_exc()[-3000:]
R['done'] = True
save()
