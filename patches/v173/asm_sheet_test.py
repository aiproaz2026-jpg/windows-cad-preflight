# CI test (headless FreeCAD): drawing sheets (Front/Top/Right, balloons, parts list) of a posed assembly. Evidence only.
import os, sys, json, glob, shutil, traceback
import FreeCAD as App
OUT = r'C:/seed/asmsheet173'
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
    from DeltaEngineering.documents import model_objects
    src = r'C:/asm_gui_pose.FCStd'
    d = App.openDocument(src)
    d.recompute()
    mo = model_objects(d)
    R['objects'] = [(o.Name, o.Label, o.TypeId) for o in d.Objects][:40]
    R['n_model_objects'] = len(mo)
    for view in ('Front', 'Top', 'Right'):
        done = None
        for den in (1, 2, 3, 5, 8, 10, 15, 20, 30, 50):
            path = OUT + '/asmsheet-' + view + '.pdf'
            try:
                r = SO.export_scaled(d, path, den, view_name=view); done = (den, r); break
            except ValueError as e:
                R['steps'][view + '_den%d_rejected' % den] = str(e)[:90]
        R['steps'][view] = {'den': done[0] if done else None, 'result': done[1] if done else None,
                            'bytes': os.path.getsize(path) if done else 0}
        save()
    R['ok'] = all(R['steps'][v]['den'] for v in ('Front', 'Top', 'Right'))
except Exception:
    R['error'] = traceback.format_exc()[-3000:]
R['done'] = True
save()
