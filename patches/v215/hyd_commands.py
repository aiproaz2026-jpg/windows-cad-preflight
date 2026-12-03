# -*- coding: utf-8 -*-
"""Arabic command: pump-station hydraulic calculator. GPL-3.0-or-later."""
from . import hydraulics as H


def _ask(QtWidgets):
    def num(title, label, val, lo, hi, dec):
        v, ok = QtWidgets.QInputDialog.getDouble(None, title, label, val, lo, hi, dec)
        return v if ok else None
    return num


class _Calc:
    def GetResources(self):
        return {'MenuText': 'حاسبة هيدروليكا محطة الضخ', 'ToolTip': 'فاقد الاحتكاك والرفع الكلي والقدرة، بمعادلات من مراجع منشورة. يراجعها مهندس مؤهل قبل أي استخدام فعلي'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        t = 'حاسبة هيدروليكا محطة الضخ'
        num = _ask(QtWidgets)
        q = num(t, 'التدفق (لتر/ث)', 25.0, 0.01, 100000.0, 2)
        if q is None: return
        d = num(t, 'القطر الداخلي (مم)', 150.0, 5.0, 5000.0, 1)
        if d is None: return
        L = num(t, 'طول الماسورة (م)', 300.0, 0.1, 1000000.0, 1)
        if L is None: return
        e = num(t, 'خشونة الجدار (مم)، فولاذ تجاري 0.045', 0.045, 0.0001, 10.0, 4)
        if e is None: return
        s = num(t, 'الارتفاع الاستاتيكي (م)', 5.0, -1000.0, 10000.0, 2)
        if s is None: return
        k = num(t, 'مجموع معاملات الفواقد K للوصلات والمحابس', 2.5, 0.0, 1000.0, 2)
        if k is None: return
        temps = ['5', '20', '40']
        tc, ok = QtWidgets.QInputDialog.getItem(None, t, 'درجة حرارة الماء (°م)', temps, 1, False)
        if not ok: return
        meth, ok = QtWidgets.QInputDialog.getItem(None, t, 'طريقة حساب الاحتكاك', ['دارسي-ويسباخ', 'هازن-ويليامز (ماء فقط)'], 0, False)
        if not ok: return
        inp = {'q': q / 1000.0, 'd': d / 1000.0, 'length': L}
        if meth.startswith('هازن'):
            cw = num(t, 'معامل هازن-ويليامز C من جدول أو ورقة بيانات (مثال 130 لحديد زهر جديد، 150 للبلاستيك الأملس)', 130.0, 40.0, 160.0, 0)
            if cw is None: return
            r = H.pump_duty_hw(inp['q'], inp['d'], L, cw, int(tc), s, k)
        else:
            r = H.pump_duty(inp['q'], inp['d'], L, e, int(tc), s, k)
        text = H.report_ar(inp, r)
        npsh, ok = QtWidgets.QInputDialog.getItem(None, t, 'حساب ارتفاع الشفط الصافي المتاح (NPSH)؟', ['لا', 'نعم'], 0, False)
        if not ok: return
        if npsh == 'نعم':
            ps = num(t, 'الضغط المطلق على سطح السائل (كيلوباسكال)، 101.3 لخزان مفتوح', 101.3, 1.0, 100000.0, 1)
            if ps is None: return
            pv = num(t, 'ضغط بخار الماء المطلق (كيلوباسكال) من جدول عند درجة الحرارة، مثال 31.2 عند 70°م', 31.2, 0.0, 100000.0, 2)
            if pv is None: return
            rho = num(t, 'كثافة السائل (كجم/م³) من جدول، مثال 977.8 عند 70°م', 977.8, 500.0, 2000.0, 1)
            if rho is None: return
            zs = num(t, 'ارتفاع سطح السائل فوق محور المضخة (م)، سالب إذا كان تحته (شفط)', -3.0, -20.0, 1000.0, 2)
            if zs is None: return
            hs = num(t, 'فاقد الاحتكاك في خط السحب (م)', 1.0, 0.0, 1000.0, 2)
            if hs is None: return
            nr = num(t, 'ارتفاع الشفط الصافي المطلوب (NPSH) من منحنى المضخة (م)، صفر للتخطي', 0.0, 0.0, 1000.0, 2)
            if nr is None: return
            text += '\n' + H.report_npsh_ar(H.npsh_available(ps * 1000.0, pv * 1000.0, rho, zs, hs), nr)
        QtWidgets.QMessageBox.information(None, t, text)


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Hydraulics', _Calc())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_hyd_patched', False):
        return
    DeltaWorkbench._hyd_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('حسابات هندسية', ['Delta_Hydraulics'])
        self.appendMenu('حسابات هندسية', ['Delta_Hydraulics'])
    DeltaWorkbench.Initialize = Initialize
