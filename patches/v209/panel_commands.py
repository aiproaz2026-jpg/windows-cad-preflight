# -*- coding: utf-8 -*-
"""Arabic command: control panel heat and wire duct fill. GPL-3.0-or-later."""
from . import panel_calc as P


class _Calc:
    def GetResources(self):
        return {'MenuText': 'حاسبة حرارة لوحة التحكم وامتلاء المجرى', 'ToolTip': 'تقدير أولي بمعادلات من مراجع منشورة. يراجعه مهندس مؤهل قبل أي استخدام فعلي'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        t = 'حاسبة لوحة التحكم'

        def num(label, val, lo, hi, dec):
            v, ok = QtWidgets.QInputDialog.getDouble(None, t, label, val, lo, hi, dec)
            return v if ok else None
        vals = []
        for label, val, lo, hi, dec in (
                ('الحرارة المفقودة داخل الصندوق (واط)', 300.0, 0.0, 100000.0, 1), ('ارتفاع الصندوق (م)', 0.8, 0.1, 5.0, 2),
                ('عرض الصندوق (م)', 0.6, 0.1, 5.0, 2), ('عمق الصندوق (م)', 0.25, 0.05, 3.0, 2),
                ('حرارة الغرفة (°م)', 35.0, -20.0, 70.0, 1), ('أقصى حرارة مسموحة داخل الصندوق (°م)', 45.0, 0.0, 90.0, 1),
                ('مساحة المقطع الداخلي لمجرى الأسلاك (مم²)، صفر للتخطي', 0.0, 0.0, 100000.0, 0)):
            v = num(label, val, lo, hi, dec)
            if v is None:
                return
            vals.append(v)
        wires = []
        if vals[6] > 0:
            while True:
                n = num('عدد الأسلاك من هذا النوع، صفر للانتهاء', 0.0, 0.0, 10000.0, 0)
                if not n:
                    break
                a = num('مساحة السلك بعزله (مم²) من ورقة بيانات السلك', 5.7, 0.1, 500.0, 1)
                if a is None:
                    break
                wires.append((n, a))
        QtWidgets.QMessageBox.information(None, t, P.report_ar(vals[0], vals[1], vals[2], vals[3], vals[4], vals[5], wires, vals[6]))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_PanelCalc', _Calc())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_pan_patched', False):
        return
    DeltaWorkbench._pan_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('لوحات التحكم', ['Delta_PanelCalc'])
        self.appendMenu('لوحات التحكم', ['Delta_PanelCalc'])
    DeltaWorkbench.Initialize = Initialize
