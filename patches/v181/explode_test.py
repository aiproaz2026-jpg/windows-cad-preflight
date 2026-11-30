# CI test (headless FreeCAD): v181 export_exploded on the posed assembly (3 views) and on a 4-part model. Evidence only.
import os, sys, json, glob, traceback, importlib.util
import FreeCAD as App
OUT = r'C:/seed/explode181'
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
    from DeltaEngineering.documents import model_objects, new_project
    spec = importlib.util.spec_from_file_location('DeltaEngineering.explode', r'C:/explode181.py')
    EX = importlib.util.module_from_spec(spec); spec.loader.exec_module(EX)
    # command module must import without the GUI present (register is not called here)
    spec3 = importlib.util.spec_from_file_location('DeltaEngineering.asm_commands3', r'C:/asm_commands3.py')
    m3 = importlib.util.module_from_spec(spec3); spec3.loader.exec_module(m3)
    R['command_keys'] = m3.command_keys()
    src = App.openDocument(r'C:/asm_gui_pose.FCStd'); src.recompute()
    for view in ('Front', 'Top', 'Right'):
        R['steps']['asm_' + view] = EX.export_exploded(src, OUT + '/asm-' + view + '.pdf', view, 0.8)
        save()
    d = new_project('Four')
    for i, (L, W, H, x, y, z) in enumerate([(120, 60, 10, 0, 0, 0), (40, 40, 40, 20, 10, 10), (30, 30, 60, 80, 15, 10), (60, 20, 20, 0, 70, 0)]):
        b = d.addObject('Part::Box', 'P%d' % i); b.Length = L; b.Width = W; b.Height = H
        b.Placement.Base = App.Vector(x, y, z); b.Label = 'قطعة %d' % (i + 1)
    d.recompute()
    names_before = sorted(o.Name for o in App.ActiveDocument.Objects) if App.ActiveDocument else []
    R['steps']['four_Front'] = EX.export_exploded(d, OUT + '/four-Front.pdf', 'Front', 0.8)
    R['steps']['four_Top'] = EX.export_exploded(d, OUT + '/four-Top.pdf', 'Top', 0.8)
    R['open_docs_after'] = sorted(App.listDocuments().keys())
    R['four_unchanged'] = [tuple(o.Placement.Base) for o in model_objects(d)] == [(0, 0, 0), (20, 10, 10), (80, 15, 10), (0, 70, 0)]
    chk = EX.exploded_document(d, 0.8, name='chk')
    R['trace_features'] = [o.Name for o in chk.Objects if o.Name.startswith('T')]
    R['trace_flag_ok'] = all(getattr(o, 'DeltaTrace', False) for o in chk.Objects if o.Name.startswith('T'))
    R['ghost_features'] = [o.Name for o in chk.Objects if o.Name.startswith('G')]
    App.closeDocument(chk.Name)
    R['ok'] = all(os.path.getsize(OUT + '/' + f) > 1000 for f in ('asm-Front.pdf', 'asm-Top.pdf', 'asm-Right.pdf', 'four-Front.pdf', 'four-Top.pdf')) and not any(k.startswith('Exploded') for k in R['open_docs_after']) and R['four_unchanged'] and len(R['trace_features']) == 4 and len(R['ghost_features']) == 4 and R['trace_flag_ok']
except Exception:
    R['error'] = traceback.format_exc()[-3000:]
R['done'] = True
save()
