"""Arabic command: exploded drawing sheet of the active assembly. GPL-3.0-or-later."""


class _Explode:
    def GetResources(self):
        return {'MenuText': 'رسم تفجيري للتجميع (PDF)', 'ToolTip': 'ينشئ نسخة مفككة مؤقتة من القطع المرئية (تبعد كل قطعة عن مركز التجميع) ويحفظ ورقة A3 بالمسقط المختار مع أرقام القطع. لا يغير النموذج الأصلي. توضيحي وليس رسم تصنيع'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        from .gui import active
        from . import explode
        doc = active()
        views = ['أمامي (Front)', 'علوي (Top)', 'جانبي (Right)']
        names = ['Front', 'Top', 'Right']
        item, ok = QtWidgets.QInputDialog.getItem(None, 'رسم تفجيري', 'المسقط:', views, 0, False)
        if not ok:
            return
        view = names[views.index(item)]
        path, _f = QtWidgets.QFileDialog.getSaveFileName(None, 'حفظ الرسم التفجيري', 'exploded_%s.pdf' % view, 'PDF (*.pdf)')
        if not path:
            return
        try:
            info = explode.export_exploded(doc, path, view)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'رسم تفجيري', 'تعذر الإنشاء: %s' % e)
            return
        QtWidgets.QMessageBox.information(None, 'رسم تفجيري', 'تم الحفظ: %s\nالمقياس 1:%g' % (path, info['scale_denominator']))


def command_keys():
    return ['Delta_Asm_Explode']


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Asm_Explode', _Explode())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_asm3_patched', False):
        return
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('رسم تفجيري', command_keys())
        self.appendMenu('رسم تفجيري', command_keys())
    DeltaWorkbench._asm3_patched = True
    DeltaWorkbench.Initialize = Initialize
