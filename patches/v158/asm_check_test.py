# CI test (headless FreeCAD): interference check and parts list. Evidence only.
import os, sys, json, glob, traceback, csv
import FreeCAD as App
OUT = r'C:/seed/asmchk'
os.makedirs(OUT, exist_ok=True)
R = {'steps': {}}
def save():
    open(OUT + '/asm-check.json', 'w', encoding='utf-8').write(json.dumps(R, ensure_ascii=True, indent=1, default=str))
try:
    try:
        from DeltaEngineering import asm_check as AC
    except ImportError:
        for p in glob.glob(r'C:/DeltaTest/Mod/*'):
            if os.path.isdir(p) and p not in sys.path: sys.path.append(p)
        from DeltaEngineering import asm_check as AC
    import Part
    doc = App.newDocument('Chk')
    def box(n, x, y=0, z=0, l=100, w=20, h=20):
        o = doc.addObject('Part::Box', n); o.Length = l; o.Width = w; o.Height = h
        o.Placement.Base = App.Vector(x, y, z); return o
    a = box('A', 0); b = box('B', 90)            # overlap 10 x 20 x 20 = 4000
    c = box('C', 190)                            # touches B face at x=190
    d = box('D', 500)                            # far away
    e = box('E', 0, 50)                          # same size as A, apart in y
    cyl = doc.addObject('Part::Cylinder', 'Cyl'); cyl.Radius = 5; cyl.Height = 100
    cyl.Placement.Base = App.Vector(50, 10, -40)  # crosses A (A is z 0..20): 20 mm of cylinder inside A, area pi*25
    doc.recompute()
    rows = AC.interference([a, b, c, d, e, cyl])
    R['steps']['pairs'] = rows
    def find(x, y):
        for r in rows:
            if {r['a'], r['b']} == {x, y}: return r
    R['expect'] = {}
    ab = find('A', 'B'); R['expect']['A_B_overlap_4000'] = bool(ab and ab['status'] == 'overlap' and abs(ab['volume'] - 4000) < 1e-3)
    bc = find('B', 'C'); R['expect']['B_C_touch'] = bool(bc and bc['status'] == 'touch')
    R['expect']['D_not_listed'] = find('A', 'D') is None and find('B', 'D') is None and find('C', 'D') is None
    R['expect']['A_E_not_listed'] = find('A', 'E') is None
    import math
    ac = find('A', 'Cyl'); R['expect']['A_Cyl_overlap_pi25x20'] = bool(ac and ac['status'] == 'overlap' and abs(ac['volume'] - math.pi * 25 * 20) < 0.5)
    R['expect']['A_C_not_listed'] = find('A', 'C') is None
    save()
    pl = AC.parts_list([a, b, c, d, e, cyl])
    R['steps']['parts_list'] = pl
    R['expect']['parts_list_groups_5'] = len(pl) == 2 and sum(r['qty'] for r in pl) == 6 or len(pl)  # recorded below
    # A,B,C,D,E are identical boxes (qty 5) and the cylinder is a second item
    R['expect']['parts_list_groups_5'] = (len(pl) == 2 and sorted(r['qty'] for r in pl) == [1, 5])
    p = AC.write_csv(pl, OUT + '/parts_list.csv')
    raw = open(p, 'rb').read()
    R['steps']['csv_bom'] = raw[:3] == b'\xef\xbb\xbf'
    R['steps']['csv_rows'] = list(csv.reader(open(p, encoding='utf-8-sig')))
    R['expect']['csv_has_arabic_header_and_3_lines'] = len(R['steps']['csv_rows']) == 3 and R['steps']['csv_rows'][0][1] == 'الاسم'
    R['steps']['summary_ar'] = AC.summary_ar(rows)
    R['steps']['summary_empty_ar'] = AC.summary_ar([])
    try:
        from DeltaEngineering import asm_commands2 as C2
        R['steps']['commands2_keys'] = C2.command_keys()
    except Exception as ex:
        R['steps']['commands2_import'] = repr(ex)
    R['all_expect_ok'] = all(R['expect'].values())
except Exception:
    R['error'] = traceback.format_exc()[-2500:]
R['done'] = True
save()
