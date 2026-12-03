import sys, json, os, types, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/dlg210'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False, 'cmds': {}}
# A stub PySide lets the Activated() code paths of the four calculator commands run headless with default answers.
# This exercises the dialog logic, not real Qt widgets. Real Qt dialogs on real hardware remain untested.
shown = []
class QInputDialog:
    @staticmethod
    def getDouble(parent, title, label, val, lo, hi, dec):
        if 'للانتهاء' in label:
            return 0.0, True
        return val, True
    @staticmethod
    def getItem(parent, title, label, items, cur, editable):
        return items[cur], True
class QMessageBox:
    @staticmethod
    def information(parent, title, text):
        shown.append(text)
qtw = types.SimpleNamespace(QInputDialog=QInputDialog, QMessageBox=QMessageBox)
ps = types.ModuleType('PySide'); ps.QtWidgets = qtw
sys.modules['PySide'] = ps
try:
    for modname, expect in (('hyd_commands', ['8.85', 'م/ث']), ('cable_commands', ['أمبير', 'سعة تحمل التيار']),
                            ('pipe_support_commands', ['أقصى مسافة', 'أقل عدد مساند']), ('panel_commands', ['السطح الفعّال', 'ارتفاع الحرارة'])):
        try:
            mod = __import__('DeltaEngineering.' + modname, fromlist=['x'])
            cls = [v for k, v in vars(mod).items() if k == '_Calc'][0]
            c = cls()
            n0 = len(shown)
            r = c.GetResources()
            c.Activated()
            text = shown[-1] if len(shown) > n0 else ''
            res['cmds'][modname] = {'active': bool(c.IsActive()), 'menu': r.get('MenuText', ''), 'shown': len(shown) > n0,
                                    'expect_ok': all(e in text for e in expect), 'arabic': any('\u0600' <= ch <= '\u06ff' for ch in text),
                                    'first_line': text.split('\n')[0][:80]}
        except Exception:
            res['cmds'][modname] = {'error': traceback.format_exc()[-300:]}
    res['ok'] = (len(res['cmds']) == 4 and all(v.get('active') and v.get('shown') and v.get('expect_ok') and v.get('arabic') for v in res['cmds'].values()))
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w', encoding='utf-8'), ensure_ascii=False)
