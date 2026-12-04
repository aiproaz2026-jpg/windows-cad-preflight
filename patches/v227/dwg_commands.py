# -*- coding: utf-8 -*-
"""Arabic command: open a DWG file by converting it with the bundled LibreDWG converter. GPL-3.0-or-later."""
import os
from . import dwg_import as D

TITLE = 'فتح ملف DWG'


class _Cmd:
    def GetResources(self):
        return {'MenuText': TITLE,
                'ToolTip': 'يفتح ملف DWG في مستند جديد. يحوّل الملف داخلياً إلى DXF بأداة LibreDWG المرفقة مع البرنامج ثم يقرأه، ويعرض عدد العناصر والطبقات والحدود. لا يعدّل الملف الأصلي.'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        import FreeCAD as App
        if not D.available():
            QtWidgets.QMessageBox.warning(None, TITLE, 'أداة قراءة DWG غير موجودة في هذا التثبيت. أعد تثبيت البرنامج كاملاً.')
            return
        path, _sel = QtWidgets.QFileDialog.getOpenFileName(None, 'اختر ملف DWG', os.path.expanduser('~'), 'DWG (*.dwg *.DWG)')
        if not path:
            return
        try:
            r = D.import_dwg(path)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر فتح الملف', str(e))
            return
        lines = ['الملف: %s' % os.path.basename(path), '',
                 'عدد العناصر: %d' % r['objects'],
                 'حجم الرسم بالمليمتر: %.2f في %.2f' % (r['size'][0], r['size'][1]) if r['size'] else 'حجم الرسم: غير معروف',
                 'الطبقات: %s' % (', '.join(r['layers']) if r['layers'] else 'بدون'),
                 '',
                 'التحويل تم بأداة LibreDWG المرفقة مع البرنامج، وهي حرة الترخيص ومصدرها مرفق داخل مجلد البرنامج.',
                 'راجع الرسم بعد الفتح: التحويل لا يضمن تطابق كل التفاصيل مع البرنامج الذي كتب الملف.']
        if r['warnings']:
            lines.append('')
            lines.append('ملاحظات التحويل: %d' % len(r['warnings']))
        QtWidgets.QMessageBox.information(None, 'تم فتح الملف', '\n'.join(lines))


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Dwg_Open', _Cmd())
    try:
        from .gui import DeltaWorkbench
    except Exception:
        return
    if getattr(DeltaWorkbench, '_dwgcmd_patched', False):
        return
    DeltaWorkbench._dwgcmd_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('فتح DWG', ['Delta_Dwg_Open'])
        self.appendMenu('فتح DWG', ['Delta_Dwg_Open'])
    DeltaWorkbench.Initialize = Initialize
