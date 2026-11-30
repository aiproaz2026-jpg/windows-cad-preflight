"""Arabic commands: exploded drawing sheet and part material. GPL-3.0-or-later."""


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


MATERIALS = ['فولاذ كربوني', 'ستانلس ستيل', 'حديد زهر', 'ألومنيوم', 'نحاس أصفر', 'بي في سي', 'بولي إيثيلين', 'أخرى (اكتب الاسم)', 'مسح الخامة']


class _SetMaterial:
    def GetResources(self):
        return {'MenuText': 'تحديد خامة القطع المحددة', 'ToolTip': 'حدد قطعة أو أكثر ثم اختر الخامة. تظهر الخامة بين قوسين في قائمة الأجزاء بالرسم. نص توضيحي فقط، لا يحسب كتلة أو مقاومة'}

    def IsActive(self):
        return True

    def Activated(self):
        import FreeCADGui as Gui
        from PySide import QtWidgets
        sel = [o for o in Gui.Selection.getSelection() if hasattr(o, 'Shape')]
        if not sel:
            QtWidgets.QMessageBox.information(None, 'الخامة', 'حدد قطعة واحدة على الأقل.')
            return
        item, ok = QtWidgets.QInputDialog.getItem(None, 'الخامة', 'الخامة:', MATERIALS, 0, False)
        if not ok:
            return
        if item == MATERIALS[-1]:
            value = ''
        elif item == MATERIALS[-2]:
            value, ok2 = QtWidgets.QInputDialog.getText(None, 'الخامة', 'اسم الخامة:')
            if not ok2:
                return
            value = value.strip()
        else:
            value = item
        for o in sel:
            if 'DeltaMaterial' not in o.PropertiesList:
                o.addProperty('App::PropertyString', 'DeltaMaterial', 'Delta', 'material')
            o.DeltaMaterial = value
        sel[0].Document.recompute()
        QtWidgets.QMessageBox.information(None, 'الخامة', 'تم تحديد الخامة لعدد %d قطعة.' % len(sel))


def command_keys():
    return ['Delta_Asm_Explode', 'Delta_Set_Material']


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Asm_Explode', _Explode())
    Gui.addCommand('Delta_Set_Material', _SetMaterial())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_asm3_patched', False):
        return
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('رسم تفجيري والخامة', command_keys())
        self.appendMenu('رسم تفجيري والخامة', command_keys())
    DeltaWorkbench._asm3_patched = True
    DeltaWorkbench.Initialize = Initialize
