import sys, json, os, types, traceback
import FreeCAD as App
sys.path.insert(0, 'C:/DeltaTest/Mod'); sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering')
sys.path.insert(0, 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering')
OUT = 'C:/seed/hyd215'; os.makedirs(OUT, exist_ok=True)
res = {'done': False, 'ok': False, 'runs': {}}
# Stub Qt: answers by label so the real Activated() path of the hydraulics command runs headless.
# It checks the dialog logic and the numbers shown, not real widgets.
shown = []
ANS = {}
class QInputDialog:
    @staticmethod
    def getDouble(parent, title, label, val, lo, hi, dec):
        for key, v in ANS.get('double', {}).items():
            if key in label:
                return v, True
        return val, True
    @staticmethod
    def getItem(parent, title, label, items, cur, editable):
        for key, v in ANS.get('item', {}).items():
            if key in label:
                return v, True
        return items[cur], True
class QMessageBox:
    @staticmethod
    def information(parent, title, text):
        shown.append(text)
ps = types.ModuleType('PySide'); ps.QtWidgets = types.SimpleNamespace(QInputDialog=QInputDialog, QMessageBox=QMessageBox)
sys.modules['PySide'] = ps
def run(name, ans, must):
    global ANS
    ANS = ans; n0 = len(shown)
    from DeltaEngineering import hyd_commands
    hyd_commands._Calc().Activated()
    text = shown[-1] if len(shown) > n0 else ''
    res['runs'][name] = {'shown': len(shown) > n0, 'has': {m: (m in text) for m in must}, 'ok': len(shown) > n0 and all(m in text for m in must),
                         'lines': text.split('\n')[1:]}
try:
    # 1. default flow stays Darcy-Weisbach (same numbers as v210: total head 8.85 m at 20 C)
    run('darcy_default', {}, ['8.85', 'معامل الاحتكاك'])
    # 2. Hazen-Williams: unseel example 100 L/s, 300 mm, 1000 m, C 130 gives 6.42 m; no static head, no K
    run('hazen_williams', {'double': {'التدفق': 100.0, 'القطر': 300.0, 'طول': 1000.0, 'الارتفاع الاستاتيكي': 0.0, 'مجموع معاملات': 0.0, 'هازن': 130.0},
                          'item': {'طريقة': 'هازن-ويليامز (ماء فقط)'}}, ['هازن-ويليامز', '6.42'])
    # 3. NPSH: fluidprops example 101.3 kPa, 31.2 kPa, 977.765 kg/m3, -3 m, 1 m gives 3.31 m; NPSHr 2.5 gives margin 0.81 m
    run('npsh', {'double': {'الضغط المطلق': 101.3, 'ضغط بخار': 31.2, 'كثافة': 977.765, 'ارتفاع سطح': -3.0, 'فاقد الاحتكاك في خط': 1.0, 'الشفط الصافي المطلوب': 2.5},
                 'item': {'الشفط الصافي المتاح': 'نعم'}}, ['المتاح (NPSH) عند السحب: 3.31', 'الهامش: 0.81'])
    res['ok'] = all(v['ok'] for v in res['runs'].values()) and len(res['runs']) == 3
except Exception:
    res['error'] = traceback.format_exc()[-500:]
res['done'] = True
json.dump(res, open(OUT + '/result.json', 'w', encoding='utf-8'), ensure_ascii=False)
