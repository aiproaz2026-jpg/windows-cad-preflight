# CI test (headless FreeCAD): v175 drawing sheet groups identical parts (item number + quantity). Evidence only.
import os, sys, json, glob, traceback
import FreeCAD as App
OUT = r'C:/seed/group175'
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
    from DeltaEngineering.documents import new_project, model_objects
    d = new_project('Group175')
    # 4 identical plates (names with trailing numbers), 2 identical pins, 1 unique base, 1 plate of a different size
    for i in range(4):
        b = d.addObject('Part::Box', 'Plate%d' % i); b.Length = 60; b.Width = 40; b.Height = 8
        b.Placement.Base = App.Vector(i * 80, 0, 20); b.Label = 'لوح %d' % (i + 1)
    for i in range(2):
        c = d.addObject('Part::Cylinder', 'Pin%d' % i); c.Radius = 6; c.Height = 30
        c.Placement.Base = App.Vector(i * 160 + 30, 20, 0); c.Label = 'مسمار %d' % (i + 1)
    base = d.addObject('Part::Box', 'Base'); base.Length = 300; base.Width = 60; base.Height = 12
    base.Placement.Base = App.Vector(-10, -10, -12); base.Label = 'قاعدة'
    big = d.addObject('Part::Box', 'Plate9'); big.Length = 90; big.Width = 40; big.Height = 8
    big.Placement.Base = App.Vector(340, 0, 20); big.Label = 'لوح 5'
    for o in d.Objects:
        if o.TypeId in ('Part::Box','Part::Cylinder') and o.Name.startswith(('Plate','Pin')):
            o.addProperty('App::PropertyString','DeltaMaterial','Delta','material')
            o.DeltaMaterial = 'فولاذ كربوني' if o.Name.startswith('Plate') else 'ستانلس'
    d.recompute()
    R['n_model_objects'] = len(model_objects(d))
    for view in ('Front', 'Top'):
        done = None
        for den in (1, 2, 3, 5):
            path = OUT + '/group-' + view + '.pdf'
            try:
                r = SO.export_scaled(d, path, den, view_name=view); done = (den, r); break
            except ValueError as e:
                R['steps'][view + '_den%d_rejected' % den] = str(e)[:90]
        R['steps'][view] = {'den': done[0] if done else None, 'result': done[1] if done else None}
        save()
    R['ok'] = all(R['steps'][v]['den'] for v in ('Front', 'Top'))
except Exception:
    R['error'] = traceback.format_exc()[-3000:]
R['done'] = True
save()
