# CI test (headless FreeCAD): v176 exploded copy and its drawing sheets. Evidence only.
import os, sys, json, glob, traceback, importlib.util
import FreeCAD as App
OUT = r'C:/seed/explode176'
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
    import DeltaEngineering
    from DeltaEngineering import scaled_output as SO
    from DeltaEngineering.documents import model_objects, world_shape
    # load explode.py as a submodule of the package so its relative import works
    spec = importlib.util.spec_from_file_location('DeltaEngineering.explode176', r'C:/explode176.py')
    EX = importlib.util.module_from_spec(spec); spec.loader.exec_module(EX)
    src = App.openDocument(r'C:/asm_gui_pose.FCStd'); src.recompute()
    n = len(model_objects(src))
    before = [tuple(round(x, 3) for x in world_shape(o).BoundBox.Center) for o in model_objects(src)]
    ex = EX.exploded_document(src, factor=0.8, name='ExplodedAsm')
    after = [tuple(round(x, 3) for x in world_shape(o).BoundBox.Center) for o in model_objects(ex)]
    R['n_src'] = n; R['n_exploded'] = len(model_objects(ex))
    R['src_unchanged'] = before == [tuple(round(x, 3) for x in world_shape(o).BoundBox.Center) for o in model_objects(src)]
    R['moved'] = [list(a) != list(b) for a, b in zip(before, after)]
    for view in ('Front', 'Top'):
        done = None
        for den in (1, 2, 3, 5, 8, 10, 15, 20, 30, 50):
            path = OUT + '/explode-' + view + '.pdf'
            try:
                r = SO.export_scaled(ex, path, den, view_name=view); done = (den, r); break
            except ValueError as e:
                R['steps'][view + '_den%d_rejected' % den] = str(e)[:90]
        R['steps'][view] = {'den': done[0] if done else None, 'result': done[1] if done else None}
        save()
    R['ok'] = R['n_src'] == R['n_exploded'] and R['src_unchanged'] and all(R['moved']) and all(R['steps'][v]['den'] for v in ('Front', 'Top'))
except Exception:
    R['error'] = traceback.format_exc()[-3000:]
R['done'] = True
save()
