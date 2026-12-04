# -*- coding: utf-8 -*-
"""Arabic command: import a pump curve from a CSV, Excel or text PDF file the engineer supplies.

The file is parsed, the points are shown in a table for confirmation, and nothing is written until the
engineer presses the save button. GPL-3.0-or-later.
"""
import os
from . import pump_import as P

TITLE = 'استيراد منحنى مضخة من ملف'
CMD_ID = 'Delta_Pump_Import'
FILTER = 'جداول المنحنيات (*.csv *.tsv *.txt *.xlsx *.xlsm *.pdf);;كل الملفات (*)'
MENU = 'حسابات هندسية'
TOOLBAR = 'استيراد المنحنيات'


def confirm_dialog(curve, source_name, parent=None):
    """The confirmation screen: what was read, the points, and the notes, before anything is saved."""
    from PySide import QtCore, QtWidgets
    dlg = QtWidgets.QDialog(parent)
    dlg.setWindowTitle(TITLE)
    dlg.setLayoutDirection(QtCore.Qt.RightToLeft)
    dlg.resize(660, 560)
    outer = QtWidgets.QVBoxLayout(dlg)

    head = QtWidgets.QLabel('راجع الأرقام التي قرأها البرنامج من ملفك قبل الحفظ')
    head.setStyleSheet('font-weight:bold;')
    outer.addWidget(head)
    outer.addWidget(QtWidgets.QLabel('الملف المصدر'))
    src = QtWidgets.QLabel(source_name or '')
    src.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
    outer.addWidget(src)

    s = P.curve_summary(curve)
    rows = [('عدد النقاط', str(s['points'])),
            ('أقل تدفق، لتر في الثانية', '%.2f' % s['q_min_l_s']),
            ('أعلى تدفق، لتر في الثانية', '%.2f' % s['q_max_l_s']),
            ('أقصى رفع، متر', '%.2f' % s['h_max_m']),
            ('الرفع عند أقصى تدفق، متر', '%.2f' % s['h_at_qmax_m'])]
    if s.get('bep'):
        rows.append(('أفضل نقطة، التدفق باللتر في الثانية', '%.2f' % s['bep']['q_l_s']))
        rows.append(('أفضل نقطة، الرفع بالمتر', '%.2f' % s['bep']['h_m']))
        rows.append(('أفضل نقطة، الكفاءة بالمئة', '%.1f' % s['bep']['eta_pct']))
    grid = QtWidgets.QGridLayout()
    for i, (k, v) in enumerate(rows):
        lab = QtWidgets.QLabel(k)
        val = QtWidgets.QLabel(v)
        val.setStyleSheet('font-weight:bold;')
        grid.addWidget(lab, i, 0)
        grid.addWidget(val, i, 1)
    outer.addLayout(grid)

    table = QtWidgets.QTableWidget(len(curve['points']), 4)
    table.setHorizontalHeaderLabels(['التدفق لتر/ث', 'الرفع م', 'الكفاءة %', 'الشفط المطلوب م'])
    for i, p in enumerate(curve['points']):
        cells = ['%.2f' % (p['q'] * 1000.0), '%.2f' % p['h'],
                 '' if p.get('eta') is None else '%.1f' % (p['eta'] * 100.0),
                 '' if p.get('npshr') is None else '%.2f' % p['npshr']]
        for j, c in enumerate(cells):
            it = QtWidgets.QTableWidgetItem(c)
            it.setTextAlignment(QtCore.Qt.AlignCenter)
            table.setItem(i, j, it)
    table.resizeColumnsToContents()
    outer.addWidget(table)

    warn = list(curve.get('warnings') or [])
    wlab = QtWidgets.QLabel('\n'.join(warn) if warn else 'لا ملاحظات على القراءة')
    wlab.setWordWrap(True)
    outer.addWidget(wlab)
    note = QtWidgets.QLabel('الأرقام مسؤولية من أدخلها. البرنامج لا يضمن صحتها، ويجب أن يراجعها مهندس مؤهل قبل استخدامها في التصميم.')
    note.setWordWrap(True)
    outer.addWidget(note)

    bb = QtWidgets.QDialogButtonBox()
    okb = bb.addButton('حفظ المنحنى', QtWidgets.QDialogButtonBox.AcceptRole)
    canb = bb.addButton('إلغاء', QtWidgets.QDialogButtonBox.RejectRole)
    okb.clicked.connect(dlg.accept)
    canb.clicked.connect(dlg.reject)
    outer.addWidget(bb)

    dlg.table = table
    dlg.summary = s
    dlg.summary_rows = rows
    dlg.warnings = warn
    return dlg


class _Cmd:
    def GetResources(self):
        return {'MenuText': TITLE,
                'ToolTip': 'يقرأ جدول منحنى المضخة من ملف CSV أو Excel أو PDF بنص قابل للقراءة، ويعرض النقاط في جدول '
                           'للمراجعة قبل الحفظ. الملف الممسوح ضوئياً يُرفض برسالة واضحة. الأرقام من ملفك ومسؤوليتك، '
                           'والبرنامج لا يضمن صحتها'}

    def IsActive(self):
        return True

    def Activated(self):
        from PySide import QtWidgets
        path, _sel = QtWidgets.QFileDialog.getOpenFileName(None, TITLE, os.path.expanduser('~'), FILTER)
        if not path:
            return
        try:
            table = P.parse_any(path)
            curve = P.normalise(table)
        except P.ScannedPdf as e:
            QtWidgets.QMessageBox.warning(None, 'الملف ممسوح ضوئياً', str(e))
            return
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر قراءة الملف', str(e))
            return

        dlg = confirm_dialog(curve, os.path.basename(path))
        if dlg.exec_() != QtWidgets.QDialog.Accepted:
            return

        folder = QtWidgets.QFileDialog.getExistingDirectory(None, 'مجلد حفظ المنحنى', os.path.expanduser('~'))
        if not folder:
            return
        stem = os.path.splitext(os.path.basename(path))[0]
        name, ok = QtWidgets.QInputDialog.getText(None, TITLE, 'اسم المنحنى', text=stem)
        if not ok or not str(name).strip():
            return
        try:
            jp, cp = P.save_curve(curve, folder, str(name).strip())
        except Exception as e:
            QtWidgets.QMessageBox.warning(None, 'تعذر حفظ المنحنى', str(e))
            return
        lines = ['تم حفظ المنحنى', '', 'اسم المنحنى', str(name).strip(), '',
                 'ملف البيانات', jp, '', 'ملف النقاط', cp]
        if curve.get('warnings'):
            lines += ['', 'راجع ملاحظات القراءة التي ظهرت في شاشة المراجعة']
        QtWidgets.QMessageBox.information(None, 'تم الحفظ', '\n'.join(lines))


def register():
    import FreeCADGui as Gui
    Gui.addCommand(CMD_ID, _Cmd())
    try:
        from .gui import DeltaWorkbench
    except Exception:
        return
    if getattr(DeltaWorkbench, '_pumpimp_patched', False):
        return
    DeltaWorkbench._pumpimp_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar(TOOLBAR, [CMD_ID])
        self.appendMenu(MENU, [CMD_ID])
    DeltaWorkbench.Initialize = Initialize
