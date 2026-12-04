# -*- coding: utf-8 -*-
"""Arabic command: write DWG files from the drawn solids with the bundled LibreDWG writer. Experimental.

The menu label and the result message both say experimental, because the writer is LibreDWG and its output is
not the same as a commercial DWG writer. Versions 2000 and 2004 read back here; 2007 may not open elsewhere.
Every written file is read back with the bundled reader and the object count is shown before the engineer uses
the file. GPL-3.0-or-later.
"""
import os
from . import dxf_export as X
from . import dwg_export as W

TITLE = 'تصدير DWG (تجريبي)'
CMD_ID = 'Delta_Dwg_Export'
MENU = 'تصدير'
TOOLBAR = 'تصدير DWG'


class _Cmd:
    def GetResources(self):
        return {'MenuText': TITLE,
                'ToolTip': 'يكتب ملف DWG من المسقط الذي تختاره بأداة LibreDWG المرفقة مع البرنامج. تجريبي: '
                           'الكاتب غير مكتمل، وإصدارا 2000 و2004 هما الأنسب، وإصدار 2007 قد لا يفتح في بعض البرامج. '
                           'يُقرأ كل ملف بعد كتابته ويُعرض عدد عناصره، وملف DXF المصدر يبقى محفوظاً بجانبه'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        import FreeCAD as App
        doc = App.ActiveDocument
        if doc is None:
            QtWidgets.QMessageBox.warning(None, TITLE, 'افتح مستنداً فيه مجسمات أولاً')
            return
        if not W.available():
            QtWidgets.QMessageBox.warning(None, TITLE,
                                          'أداة كتابة DWG غير موجودة في هذا التثبيت. أعد تثبيت البرنامج كاملاً، '
                                          'أو استخدم تصدير DXF.')
            return
        try:
            n = len(X.solids(doc))
        except Exception:
            n = 0
        if not n:
            QtWidgets.QMessageBox.warning(None, TITLE, 'لا توجد مجسمات في المستند لتصديرها')
            return
        choice, ok = QtWidgets.QInputDialog.getItem(
            None, TITLE, 'المسقط المطلوب', [X.VIEWS[0][1], X.VIEWS[1][1], X.VIEWS[2][1], X.ALL], 3, False)
        if not ok:
            return
        labels = [v[1] for v in W.VERSIONS]
        vlab, ok = QtWidgets.QInputDialog.getItem(None, TITLE, 'إصدار ملف DWG', labels, 1, False)
        if not ok:
            return
        version = W.VERSIONS[max(0, labels.index(vlab))][0] if vlab in labels else W.DEFAULT_VERSION
        folder = QtWidgets.QFileDialog.getExistingDirectory(None, 'مجلد الحفظ', os.path.expanduser('~/dwg_export'))
        if not folder:
            return
        stem, ok = QtWidgets.QInputDialog.getText(None, TITLE, 'اسم الملف الأساسي', 'drawing')
        if not ok:
            return
        stem = (stem or 'drawing').strip() or 'drawing'
        views = [v[0] for v in X.VIEWS] if choice == X.ALL else [v[0] for v in X.VIEWS if v[1] == choice]
        src = os.path.join(folder, 'dxf_source')
        try:
            made = X.export(doc, src, stem, views)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر تجهيز ملف DXF', str(e))
            return
        results = []
        try:
            for f in made['files']:
                dwg = os.path.join(folder, os.path.splitext(os.path.basename(f['path']))[0] + '.dwg')
                r = W.convert(f['path'], dwg, version)
                r['read_back'] = W.read_back(dwg, os.path.join(folder, 'dwg_read_back'), version)
                r['dxf_entities'] = f['entities']
                r['view'] = f['view']
                results.append(r)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر كتابة ملف DWG', str(e))
            return
        lines = ['عدد المجسمات', str(made['objects']), ''] + W.report_lines(results)
        QtWidgets.QMessageBox.information(None, 'تم، وهذا التصدير تجريبي', '\n'.join(lines))


def register():
    import FreeCADGui as Gui
    Gui.addCommand(CMD_ID, _Cmd())
    try:
        from .gui import DeltaWorkbench
    except Exception:
        return
    if getattr(DeltaWorkbench, '_dwgexp_patched', False):
        return
    DeltaWorkbench._dwgexp_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar(TOOLBAR, [CMD_ID])
        self.appendMenu(MENU, [CMD_ID])
    DeltaWorkbench.Initialize = Initialize
