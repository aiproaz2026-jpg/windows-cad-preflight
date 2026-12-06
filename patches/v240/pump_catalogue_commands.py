# -*- coding: utf-8 -*-
"""Arabic command: browse the shipped pump catalogue, read a published curve, select against a duty point and
place the pump in the drawing. GPL-3.0-or-later.

The curves are published points from a 3-clause BSD source (see pump_catalogue_manifest.json and
LICENSE-Buildings-BSD-3-Clause.txt). Nothing is invented or smoothed, and a qualified engineer must verify
any selection before real use.
"""
import os

from . import pump_catalogue as C

TITLE = 'كتالوج الطلمبات'
CMD_ID = 'Delta_Pump_Catalogue'
CMD_INSERT = 'Delta_Pump_Catalogue_Insert'
MENU = 'حسابات هندسية'
TOOLBAR = 'كتالوج الطلمبات'


def _qt():
    from PySide import QtCore, QtWidgets
    return QtCore, QtWidgets


def rows(ids=None):
    """One row per catalogue pump, for the table and for the tests."""
    out = []
    for pid in (ids or C.ids()):
        r = C.get(pid)
        env = C.envelope(pid)
        pv = C.provenance(pid)
        out.append({'id': pid, 'name': r['name'], 'name_ar': r['name_ar'],
                    'status': r['curve_status'],
                    'points': env['points'] if env else 0,
                    'q_min_l_s': env['q_min_l_s'] if env else None,
                    'q_max_l_s': env['q_max_l_s'] if env else None,
                    'h_max_m': env['h_max_m'] if env else None,
                    'power_max_kw': env['power_max_kw'] if env else None,
                    'licence': pv['licence'], 'retrieved': pv['retrieved'],
                    'source': pv['source_urls'][0] if pv['source_urls'] else ''})
    return out


def catalogue_dialog(ids=None, parent=None):
    """The catalogue window: the pumps, their published range and licence, and the buttons that act on them."""
    QtCore, QtWidgets = _qt()
    dlg = QtWidgets.QDialog(parent)
    dlg.setWindowTitle(TITLE)
    dlg.setLayoutDirection(QtCore.Qt.RightToLeft)
    dlg.resize(980, 560)
    outer = QtWidgets.QVBoxLayout(dlg)

    head = QtWidgets.QLabel('منحنيات منشورة من مصدر يسمح بالتوزيع. لا يوجد أي استيفاء أو تنعيم، '
                            'والطلمبات التي لا منحنى منشور لها تظهر بدون منحنى.')
    head.setWordWrap(True)
    head.setStyleSheet('font-weight:bold;')
    outer.addWidget(head)

    data = rows(ids)
    cols = ['الطلمبة', 'النقاط', 'أقل تدفق لتر/ث', 'أعلى تدفق لتر/ث', 'أقصى رفع م', 'أقصى قدرة كيلوواط', 'الترخيص']
    table = QtWidgets.QTableWidget(len(data), len(cols))
    table.setHorizontalHeaderLabels(cols)
    table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
    table.setSelectionMode(QtWidgets.QAbstractItemView.ExtendedSelection)
    for i, row in enumerate(data):
        cells = [row['name_ar'],
                 str(row['points']) if row['points'] else 'بدون منحنى',
                 '' if row['q_min_l_s'] is None else '%.2f' % row['q_min_l_s'],
                 '' if row['q_max_l_s'] is None else '%.2f' % row['q_max_l_s'],
                 '' if row['h_max_m'] is None else '%.2f' % row['h_max_m'],
                 '' if row['power_max_kw'] is None else '%.3f' % row['power_max_kw'],
                 row['licence']]
        for j, text in enumerate(cells):
            item = QtWidgets.QTableWidgetItem(text)
            item.setTextAlignment(QtCore.Qt.AlignCenter)
            if j == 0:
                item.setToolTip(row['name'])
            table.setItem(i, j, item)
    table.resizeColumnsToContents()
    outer.addWidget(table)

    info = QtWidgets.QLabel('')
    info.setWordWrap(True)
    outer.addWidget(info)

    def show_details():
        sel = dlg.selected_ids()
        if not sel:
            info.setText('اختر طلمبة من الجدول لعرض نقاط منحنيها ومصدرها')
            return
        pid = sel[0]
        pv = C.provenance(pid)
        lines = ['الطلمبة: %s (%s)' % (pv['name'], pv['name_ar']),
                 'حالة المنحنى: %s' % ('منشور' if pv['curve_status'] == 'published' else 'بدون منحنى منشور'),
                 'الترخيص: %s' % pv['licence'],
                 'تاريخ السحب: %s' % pv['retrieved']]
        for u in pv['source_urls']:
            lines.append('المصدر: %s' % u)
        if pv['manufacturer_datasheet_cited_in_source']:
            lines.append('ورقة المصنع المذكورة داخل المصدر: %s' % pv['manufacturer_datasheet_cited_in_source'])
        if pv['agreement']:
            lines.append(pv['agreement'])
        if pv['curve_status'] == 'published':
            lines.append('النقاط المنشورة (تدفق لتر/ث، رفع م):')
            lines.append('، '.join('%.2f / %.2f' % (q * 1000.0, h) for q, h in C.points(pid)))
        else:
            lines.append(C.NONE_TEXT)
        lines.append(C.SCOPE_TEXT)
        info.setText('\n'.join(lines))

    table.itemSelectionChanged.connect(show_details)

    bb = QtWidgets.QDialogButtonBox()
    okb = bb.addButton('إدراج الطلمبة المختارة', QtWidgets.QDialogButtonBox.AcceptRole)
    canb = bb.addButton('إغلاق', QtWidgets.QDialogButtonBox.RejectRole)
    okb.clicked.connect(dlg.accept)
    canb.clicked.connect(dlg.reject)
    outer.addWidget(bb)

    dlg.table = table
    dlg.info = info
    dlg.data = data

    def selected_ids():
        out = []
        for idx in sorted({i.row() for i in table.selectedIndexes()}):
            out.append(data[idx]['id'])
        return out

    dlg.selected_ids = selected_ids
    return dlg


def ask_duty(parent=None):
    """Duty point questions, the same set the pump sheet command asks."""
    QtCore, QtWidgets = _qt()
    num = lambda label, val, lo, hi, dec: QtWidgets.QInputDialog.getDouble(parent, TITLE, label, val, lo, hi, dec)
    q, ok = num('التدفق المطلوب (لتر/ث)', 10.0, 0.01, 100000.0, 2)
    if not ok:
        return None
    h, ok = num('الرفع المطلوب عند هذا التدفق (م)', 8.0, 0.01, 5000.0, 2)
    if not ok:
        return None
    hs, ok = num('الرفع الاستاتيكي (م)', 4.0, -100.0, 5000.0, 2)
    if not ok:
        return None
    hf, ok = num('فاقد الاحتكاك عند التدفق المطلوب (م)', 4.0, 0.0, 5000.0, 2)
    if not ok:
        return None
    npsha, ok = num('ارتفاع الشفط الصافي المتاح (م)، صفر للتخطي', 0.0, 0.0, 100.0, 2)
    if not ok:
        return None
    return {'q_l_s': q, 'h_m': h, 'static_head_m': hs, 'friction_m': hf, 'npsha_m': (npsha or None)}


def run_selection(pump_ids, duty):
    """Select among catalogue pumps for a duty. No GUI, so the test can call it."""
    return C.select_for_duty(pump_ids, duty['q_l_s'], duty['h_m'], duty['static_head_m'],
                             duty['friction_m'], duty.get('npsha_m'))


def insert(doc, pump_id, preset='4 x 3'):
    return C.place(doc, pump_id, preset)


class _InsertCmd:
    def GetResources(self):
        return {'MenuText': 'إدراج طلمبة من الكتالوج',
                'ToolTip': 'يعرض طلمبات الكتالوج بمنحنياتها المنشورة ويرسم الطلمبة المختارة في المستند مع منحناها ومصدرها وترخيصها'}

    def IsActive(self):
        return True

    def Activated(self):
        from .gui import active
        QtCore, QtWidgets = _qt()
        doc = active()
        dlg = catalogue_dialog(parent=None)
        if dlg.exec_() != QtWidgets.QDialog.Accepted:
            return
        sel = dlg.selected_ids()
        if not sel:
            QtWidgets.QMessageBox.warning(None, TITLE, 'لم تختر طلمبة')
            return
        from . import equipment3d as E
        sizes = E.presets('pump')
        default = '4 x 3' if '4 x 3' in sizes else sizes[0]
        size, ok = QtWidgets.QInputDialog.getItem(None, TITLE, 'مقاس فتحتي السحب والطرد (بوصة)', sizes,
                                                 sizes.index(default), False)
        if not ok:
            return
        made = []
        for pid in sel:
            obj = insert(doc, pid, str(size))
            made.append(obj.Label)
        QtWidgets.QMessageBox.information(None, 'تم الإدراج', '\n'.join(made))


class _Cmd:
    def GetResources(self):
        return {'MenuText': TITLE,
                'ToolTip': 'كتالوج طلمبات بمنحنيات منشورة من مصدر يسمح بالتوزيع: يعرض النقاط والمدى والترخيص، '
                           'ويحسب نقطة التشغيل مقابل نقطة تصميم، ويرسم الطلمبة في المستند. مرجع تصميمي ويجب أن يراجعه مهندس مؤهل'}

    def IsActive(self):
        return True

    def Activated(self):
        QtCore, QtWidgets = _qt()
        duty = ask_duty()
        if duty is None:
            return
        ids = C.search(q_l_s=duty['q_l_s'], only_with_curve=True)
        dlg = catalogue_dialog(ids or C.ids())
        if dlg.exec_() != QtWidgets.QDialog.Accepted:
            return
        sel = dlg.selected_ids()
        if not sel:
            QtWidgets.QMessageBox.warning(None, TITLE, 'لم تختر طلمبة')
            return
        try:
            res = run_selection(sel, duty)
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر الحساب', str(e))
            return
        from . import pump_curves as P
        txt = P.report_ar(res) if res.get('candidates') else res.get('note', '')
        QtWidgets.QMessageBox.information(None, 'نقطة التشغيل', txt)
        if not res.get('best_id'):
            return
        ans = QtWidgets.QMessageBox.question(None, TITLE,
                                            'هل تريد إدراج الطلمبة المختارة (%s) في المستند؟' % res['best'],
                                            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No)
        if ans != QtWidgets.QMessageBox.Yes:
            return
        from .gui import active
        from . import equipment3d as E
        sizes = E.presets('pump')
        default = '4 x 3' if '4 x 3' in sizes else sizes[0]
        size, ok = QtWidgets.QInputDialog.getItem(None, TITLE, 'مقاس فتحتي السحب والطرد (بوصة)', sizes,
                                                 sizes.index(default), False)
        if not ok:
            return
        obj = insert(active(), res['best_id'], str(size))
        QtWidgets.QMessageBox.information(None, 'تم الإدراج', obj.Label)


def register():
    import FreeCADGui as Gui
    Gui.addCommand(CMD_ID, _Cmd())
    Gui.addCommand(CMD_INSERT, _InsertCmd())
    from .gui import DeltaWorkbench
    if getattr(DeltaWorkbench, '_pumpcat_patched', False):
        return
    DeltaWorkbench._pumpcat_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar(TOOLBAR, [CMD_ID, CMD_INSERT])
        self.appendMenu(MENU, [CMD_ID, CMD_INSERT])
    DeltaWorkbench.Initialize = Initialize
