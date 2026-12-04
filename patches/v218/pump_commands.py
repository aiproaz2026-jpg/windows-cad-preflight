# -*- coding: utf-8 -*-
"""Arabic command: pump curve sheet and pump selection from the duty point. GPL-3.0-or-later."""
import os
from . import pump_curves as P


class _Cmd:
    def GetResources(self):
        return {'MenuText': 'منحنى المضخة واختيارها',
                'ToolTip': 'يرسم منحنى المضخة مع منحنى الشبكة ونقطة التشغيل على ورقة A3، ويحسب الكفاءة والقدرة ومقاس المحرك وهامش الشفط الصافي. '
                           'مرجع تصميمي بمعادلات من مراجع منشورة، ويجب أن يراجعه مهندس مؤهل'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        t = 'منحنى المضخة واختيارها'
        num = lambda label, val, lo, hi, dec: QtWidgets.QInputDialog.getDouble(None, t, label, val, lo, hi, dec)
        q, ok = num('التدفق المطلوب (لتر/ث)', 30.0, 0.1, 100000.0, 1)
        if not ok:
            return
        h, ok = num('الرفع المطلوب عند هذا التدفق (م)', 25.0, 0.1, 5000.0, 2)
        if not ok:
            return
        hs, ok = num('الرفع الاستاتيكي (م)، الفرق في المنسوب بين السحب والطرد', 15.0, -100.0, 5000.0, 2)
        if not ok:
            return
        hf, ok = num('فاقد الاحتكاك والوصلات عند التدفق المطلوب (م)', 12.0, 0.0, 5000.0, 2)
        if not ok:
            return
        npsha, ok = num('ارتفاع الشفط الصافي المتاح (م)، صفر للتخطي', 6.0, 0.0, 100.0, 2)
        if not ok:
            return
        src, ok = QtWidgets.QInputDialog.getItem(None, t, 'بيانات منحنى المضخة',
                                                ['إدخال نقاط منحنى مضخة واحدة', 'منحنيات توضيحية للاختبار (ثلاث مضخات)'], 0, False)
        if not ok:
            return
        cands = []
        if src.startswith('إدخال'):
            h0, ok = num('الرفع عند تدفق صفر (م)', 42.0, 0.1, 5000.0, 2)
            if not ok:
                return
            qb, ok = num('التدفق عند أفضل كفاءة (لتر/ث)', 35.0, 0.01, 100000.0, 1)
            if not ok:
                return
            hb, ok = num('الرفع عند أفضل كفاءة (م)', 32.0, 0.1, 5000.0, 2)
            if not ok:
                return
            qm, ok = num('أقصى تدفق منشور على المنحنى (لتر/ث)', 55.0, 0.02, 100000.0, 1)
            if not ok:
                return
            hm, ok = num('الرفع عند أقصى تدفق (م)', 18.0, 0.0, 5000.0, 2)
            if not ok:
                return
            eta, ok = num('الكفاءة عند أفضل كفاءة (بالمئة)', 72.0, 1.0, 95.0, 1)
            if not ok:
                return
            nrh, ok = num('الشفط الصافي المطلوب عند أفضل كفاءة (م)', 3.0, 0.0, 100.0, 2)
            if not ok:
                return
            spd, ok = num('سرعة المضخة (دورة/دقيقة)', 1450.0, 100.0, 6000.0, 0)
            if not ok:
                return
            cands.append({'name': 'المضخة المدخلة',
                          'points': [(0.0, h0), (qb / 1000.0, hb), (qm / 1000.0, hm)],
                          'eta_rated': eta / 100.0, 'npshr_rated': nrh, 'q_bep': qb / 1000.0, 'speed': spd})
        else:
            cands = [P.example_pump('توضيحية A', 0.035, 32.0, 42.0),
                     P.example_pump('توضيحية B', 0.050, 26.0, 34.0),
                     P.example_pump('توضيحية C', 0.020, 45.0, 55.0)]
        duty = {'q': q / 1000.0, 'h': h, 'static_head': hs, 'k': P.k_from_design(q / 1000.0, hf),
                'npsha': (npsha if npsha > 0 else None)}
        res = P.select(cands, duty['q'], duty['h'], hs, duty['k'], duty['npsha'])
        best = [c for c in res['candidates'] if c['name'] == res['best']]
        live = [c for c in res['candidates'] if 'q_op' in c]
        # when nothing passes every check, draw the candidate closest to passing so the sheet still shows the numbers
        pick = best[0] if best else (min(live, key=lambda c: len(c['reasons'])) if live else res['candidates'][0])
        if 'q_op' not in pick:
            QtWidgets.QMessageBox.warning(None, t, 'لا يوجد تقاطع بين منحنى المضخة ومنحنى الشبكة.\n' + P.report_ar(res))
            return
        pth, _ = QtWidgets.QFileDialog.getSaveFileName(None, 'اسم الملف (بدون امتداد)', os.path.expanduser('~/pump_curve'), 'PDF (*.pdf)')
        if not pth:
            return
        stem = pth[:-4] if pth.lower().endswith('.pdf') else pth
        try:
            info = P.draw_pdf(stem + '_A3.pdf', res, duty, pick)
            png = P.draw_png(stem + '_A3.png', res, duty, pick)
            csvb = P.results_csv(stem + '.csv', res)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر الرسم', str(e))
            return
        txt = P.report_ar(res) + '\n\n%s\n%s\n%s' % (stem + '_A3.pdf', stem + '_A3.png', stem + '.csv')
        QtWidgets.QMessageBox.information(None, 'تم', txt)


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Pump_Curve', _Cmd())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_pump_patched', False):
        return
    DeltaWorkbench._pump_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('حسابات هندسية', ['Delta_Pump_Curve'])
        self.appendMenu('حسابات هندسية', ['Delta_Pump_Curve'])
    DeltaWorkbench.Initialize = Initialize
