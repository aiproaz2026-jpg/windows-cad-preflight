# -*- coding: utf-8 -*-
"""Arabic command: export the drawn solids as DXF drawings in one or more projections. GPL-3.0-or-later."""
import os
from . import dxf_export as X


class _Cmd:
    def GetResources(self):
        return {'MenuText': 'تصدير رسومات DXF',
                'ToolTip': 'يُسقط المجسمات المرسومة في المستند (أمامي أو علوي أو جانبي أو الثلاثة) ويكتب ملف DXF لكل مسقط في مجلد تختاره. صيغة DWG غير مدعومة.'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        import FreeCAD as App
        t = 'تصدير رسومات DXF'
        doc = App.ActiveDocument
        if doc is None:
            QtWidgets.QMessageBox.warning(None, t, 'افتح مستنداً فيه مجسمات أولاً')
            return
        try:
            n = len(X.solids(doc))
        except Exception:
            n = 0
        if not n:
            QtWidgets.QMessageBox.warning(None, t, 'لا توجد مجسمات في المستند لتصديرها')
            return
        choice, ok = QtWidgets.QInputDialog.getItem(
            None, t, 'المسقط المطلوب', [X.VIEWS[0][1], X.VIEWS[1][1], X.VIEWS[2][1], X.ALL], 3, False)
        if not ok:
            return
        views = [v[0] for v in X.VIEWS] if choice == X.ALL else [v[0] for v in X.VIEWS if v[1] == choice]
        folder = QtWidgets.QFileDialog.getExistingDirectory(None, 'مجلد الحفظ', os.path.expanduser('~/dxf_export'))
        if not folder:
            return
        stem, ok = QtWidgets.QInputDialog.getText(None, t, 'اسم الملف الأساسي', 'drawing')
        if not ok:
            return
        stem = (stem or 'drawing').strip()
        if not stem:
            stem = 'drawing'
        try:
            r = X.export(doc, folder, stem, views)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر التصدير', str(e))
            return
        lines = ['عدد المجسمات: %d' % r['objects'], '']
        for f in r['files']:
            lines.append('%s: %s' % (f['label'], os.path.basename(f['path'])))
            lines.append('عدد العناصر: %d' % f['entities'])
        lines.append('')
        lines.append('صيغة DWG غير مدعومة، والملفات مفتوحة المصدر يمكن قراءتها ببرامج CAD التي تقبل DXF.')
        QtWidgets.QMessageBox.information(None, 'تم', '\n'.join(lines))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Dxf_Export', _Cmd())
    try:
        from .gui import DeltaWorkbench
    except Exception:
        return
    if getattr(DeltaWorkbench, '_dxfcmd_patched', False):
        return
    DeltaWorkbench._dxfcmd_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('تصدير DXF', ['Delta_Dxf_Export'])
        self.appendMenu('تصدير DXF', ['Delta_Dxf_Export'])
    DeltaWorkbench.Initialize = Initialize
