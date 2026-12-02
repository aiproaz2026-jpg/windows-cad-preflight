# -*- coding: utf-8 -*-
"""Arabic command: pipe support spacing. GPL-3.0-or-later."""
from . import pipe_support as P


class _Calc:
    def GetResources(self):
        return {'MenuText': 'مسافة تثبيت الأنابيب', 'ToolTip': 'أقصى مسافة بين المساند وعدد المساند من جدول مرجعي منشور. يراجعها مهندس مؤهل قبل أي استخدام فعلي'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        t = 'مسافة تثبيت الأنابيب'
        nps, ok = QtWidgets.QInputDialog.getItem(None, t, 'المقاس (NPS بالبوصة)', P.sizes(), 4, False)
        if not ok: return
        sv, ok = QtWidgets.QInputDialog.getItem(None, t, 'الخدمة', ['ماء', 'بخار أو غاز أو هواء'], 0, False)
        if not ok: return
        ln, ok = QtWidgets.QInputDialog.getDouble(None, t, 'طول الخط المستقيم (م)', 20.0, 0.1, 100000.0, 1)
        if not ok: return
        QtWidgets.QMessageBox.information(None, t, P.report_ar(nps, 'water' if sv == 'ماء' else 'steam', ln))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_PipeSupport', _Calc())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_sup_patched', False):
        return
    DeltaWorkbench._sup_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('مساند الأنابيب', ['Delta_PipeSupport'])
        self.appendMenu('مساند الأنابيب', ['Delta_PipeSupport'])
    DeltaWorkbench.Initialize = Initialize
