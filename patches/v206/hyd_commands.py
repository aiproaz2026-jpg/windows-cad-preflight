# -*- coding: utf-8 -*-
"""Arabic command: pump-station hydraulic calculator. GPL-3.0-or-later."""
from . import hydraulics as H


def _ask(QtWidgets):
    def num(title, label, val, lo, hi, dec):
        v, ok = QtWidgets.QInputDialog.getDouble(None, title, label, val, lo, hi, dec)
        return v if ok else None
    return num


class _Calc:
    def GetResources(self):
        return {'MenuText': 'حاسبة هيدروليكا محطة الضخ', 'ToolTip': 'فاقد الاحتكاك والرفع الكلي والقدرة، بمعادلات من مراجع منشورة. يراجعها مهندس مؤهل قبل أي استخدام فعلي'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        t = 'حاسبة هيدروليكا محطة الضخ'
        num = _ask(QtWidgets)
        q = num(t, 'التدفق (لتر/ث)', 25.0, 0.01, 100000.0, 2)
        if q is None: return
        d = num(t, 'القطر الداخلي (مم)', 150.0, 5.0, 5000.0, 1)
        if d is None: return
        L = num(t, 'طول الماسورة (م)', 300.0, 0.1, 1000000.0, 1)
        if L is None: return
        e = num(t, 'خشونة الجدار (مم)، فولاذ تجاري 0.045', 0.045, 0.0001, 10.0, 4)
        if e is None: return
        s = num(t, 'الارتفاع الاستاتيكي (م)', 5.0, -1000.0, 10000.0, 2)
        if s is None: return
        k = num(t, 'مجموع معاملات الفواقد K للوصلات والمحابس', 2.5, 0.0, 1000.0, 2)
        if k is None: return
        temps = ['5', '20', '40']
        tc, ok = QtWidgets.QInputDialog.getItem(None, t, 'درجة حرارة الماء (°م)', temps, 1, False)
        if not ok: return
        inp = {'q': q / 1000.0, 'd': d / 1000.0, 'length': L}
        r = H.pump_duty(inp['q'], inp['d'], L, e, int(tc), s, k)
        QtWidgets.QMessageBox.information(None, t, H.report_ar(inp, r))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Hydraulics', _Calc())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_hyd_patched', False):
        return
    DeltaWorkbench._hyd_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('حسابات هندسية', ['Delta_Hydraulics'])
        self.appendMenu('حسابات هندسية', ['Delta_Hydraulics'])
    DeltaWorkbench.Initialize = Initialize
