# -*- coding: utf-8 -*-
"""Arabic command: isometric drawing of the last pipe network, split into spools, with a bill of materials per spool. GPL-3.0-or-later."""
import os
from . import iso_spool as S


class _Cmd:
    def GetResources(self):
        return {'MenuText': 'رسم أيزومتري للشبكة مع وحدات مسبقة التصنيع',
                'ToolTip': 'يرسم آخر شبكة مواسير بصيغة أيزومتري على ورقة A3 PDF ويقسمها إلى وحدات حسب أقصى طول تحدده، مع جدول مواد لكل وحدة بصيغة CSV'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        from . import net_export as X
        t = 'رسم أيزومتري للشبكة'
        if not X.LAST:
            QtWidgets.QMessageBox.warning(None, t, 'أنشئ شبكة مواسير أولاً')
            return
        ml, ok = QtWidgets.QInputDialog.getDouble(None, t, 'أقصى طول للوحدة المسبقة التصنيع (مم)، مجموع أطوال قص المواسير', 6000.0, 300.0, 24000.0, 0)
        if not ok:
            return
        p, _ = QtWidgets.QFileDialog.getSaveFileName(None, 'اسم الملف (بدون امتداد)', os.path.expanduser('~/network_iso'), 'PDF (*.pdf)')
        if not p:
            return
        stem = p[:-4] if p.lower().endswith('.pdf') else p
        L = X.LAST
        try:
            r = S.from_network(L['nodes'], L['edges'], L['res'], L['nps'], L['sch'], ml, stem)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر الرسم', str(e))
            return
        n = len(r['spools'])
        QtWidgets.QMessageBox.information(None, 'تم', 'عدد الوحدات: %d\nلحام الموقع: %d\n%s\n%s\n%s\n\nرسم توضيحي عام وليس تصميماً، ويجب أن يراجعه مهندس أو مصنّع مؤهل.' % (
            n, sum(s['field_welds'] for s in r['spools']), r['pdf'], r['png'], r['csv']))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Net_Iso', _Cmd())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_iso_patched', False):
        return
    DeltaWorkbench._iso_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('رسم أيزومتري', ['Delta_Net_Iso'])
        self.appendMenu('رسم أيزومتري', ['Delta_Net_Iso'])
    DeltaWorkbench.Initialize = Initialize
