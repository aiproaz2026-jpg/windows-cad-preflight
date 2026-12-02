# -*- coding: utf-8 -*-
"""Arabic command: motor current and cable voltage drop. GPL-3.0-or-later."""
from . import cable_calc as C


class _Calc:
    def GetResources(self):
        return {'MenuText': 'حاسبة تيار المحرك وهبوط جهد الكابل', 'ToolTip': 'بمعادلات من مراجع منشورة، ولا تشمل سعة تحمل التيار. يراجعها مهندس مؤهل قبل أي استخدام فعلي'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        t = 'حاسبة تيار المحرك وهبوط جهد الكابل'

        def num(label, val, lo, hi, dec):
            v, ok = QtWidgets.QInputDialog.getDouble(None, t, label, val, lo, hi, dec)
            return v if ok else None
        p = num('قدرة العمود (كيلوواط)', 11.0, 0.01, 100000.0, 2)
        if p is None: return
        u = num('جهد الخط (فولت)', 400.0, 12.0, 100000.0, 0)
        if u is None: return
        c = num('معامل القدرة', 0.85, 0.1, 1.0, 2)
        if c is None: return
        e = num('الكفاءة', 0.9, 0.1, 1.0, 2)
        if e is None: return
        ln = num('طول الكابل (م)', 30.0, 0.1, 100000.0, 1)
        if ln is None: return
        a = num('مقطع الموصل (مم²)', 6.0, 0.5, 2000.0, 1)
        if a is None: return
        lim = num('حد الهبوط المسموح (بالمئة)', 5.0, 0.1, 50.0, 1)
        if lim is None: return
        mat, ok = QtWidgets.QInputDialog.getItem(None, t, 'مادة الموصل', ['نحاس', 'ألمنيوم'], 0, False)
        if not ok: return
        kap = C.KAPPA['copper' if mat == 'نحاس' else 'aluminium']
        i = C.motor_current(p * 1000.0, u, c, e)
        dv = C.vdrop_kappa(i, ln, a, kap) * c
        size = C.smallest_size_for_drop(i, ln, kap, u, lim)
        inp = {'p_kw': p, 'u': u, 'cos': c, 'eta': e, 'length': ln, 'area': a, 'limit': lim}
        QtWidgets.QMessageBox.information(None, t, C.report_ar(inp, i, dv, C.percent(dv, u), size))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_CableCalc', _Calc())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_cab_patched', False):
        return
    DeltaWorkbench._cab_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('حسابات الكابلات', ['Delta_CableCalc'])
        self.appendMenu('حسابات الكابلات', ['Delta_CableCalc'])
    DeltaWorkbench.Initialize = Initialize
