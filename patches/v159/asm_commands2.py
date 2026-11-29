"""Arabic commands: assembly interference check and parts list. GPL-3.0-or-later."""
from . import asm_check as AC


def _targets(doc):
    import FreeCADGui as Gui
    sel = [o for o in Gui.Selection.getSelection() if hasattr(o, 'Shape')]
    if len(sel) >= 2:
        return sel, 'المحدد'
    def consumed(o):
        return any(p.TypeId.startswith('Part::') for p in getattr(o, 'InList', []))
    return [o for o in doc.Objects if hasattr(o, 'Shape') and o.TypeId.startswith('Part::') and not o.Shape.isNull() and o.Shape.Volume > 0 and not consumed(o)], 'كل القطع'


class _Check:
    def GetResources(self):
        return {'MenuText': 'فحص التداخل بين القطع', 'ToolTip': 'حدد قطعتين أو أكثر (أو لا تحدد لفحص كل القطع). فحص هندسي للمجسمات في أماكنها الحالية: تداخل أو تلامس. لا يفحص الخلوص أو الحركة أو الأحمال'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        from .gui import active
        doc = active()
        objs, what = _targets(doc)
        if len(objs) < 2:
            QtWidgets.QMessageBox.information(None, 'فحص التداخل', 'يلزم قطعتان على الأقل.')
            return
        rows = AC.interference(objs)
        QtWidgets.QMessageBox.information(None, 'فحص التداخل (%s: %d قطعة)' % (what, len(objs)), AC.summary_ar(rows))


class _Parts:
    def GetResources(self):
        return {'MenuText': 'قائمة القطع (تصدير CSV)', 'ToolTip': 'قائمة مجمعة بالقطع المحددة (أو كل القطع): الاسم والعدد والحجم وأبعاد الصندوق المحيط. تُحفظ بصيغة CSV تفتح في Excel'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        from .gui import active
        doc = active()
        objs, what = _targets(doc)
        if not objs:
            QtWidgets.QMessageBox.information(None, 'قائمة القطع', 'لا توجد قطع.')
            return
        rows = AC.parts_list(objs)
        path, _f = QtWidgets.QFileDialog.getSaveFileName(None, 'حفظ قائمة القطع', 'parts_list.csv', 'CSV (*.csv)')
        if path:
            AC.write_csv(rows, path)
        QtWidgets.QMessageBox.information(None, 'قائمة القطع', '\n'.join('%d  %s  x%d  %.1f مم3' % (r['item'], r['name'], r['qty'], r['volume_mm3']) for r in rows))


def command_keys():
    return ['Delta_Asm_Check', 'Delta_Asm_Parts']


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Asm_Check', _Check())
    Gui.addCommand('Delta_Asm_Parts', _Parts())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_asm2_patched', False):
        return
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('فحص التجميع', command_keys())
        self.appendMenu('فحص التجميع', command_keys())
    DeltaWorkbench._asm2_patched = True
    DeltaWorkbench.Initialize = Initialize
