# -*- coding: utf-8 -*-
"""Electrical symbol picker: choose a symbol from the gallery and edit its label, terminals and drawing. GPL-3.0-or-later.

This replaces the raw JSON box that the library editor used to open: the same file (elec_symbols.json) and the same
validate/save path, but the symbol is picked from a drawn gallery and edited in form fields and a table of drawing
elements. A JSON import button stays available for pasting a symbol someone already has.
"""
import os, math

KIND_AR = {'L': 'خط', 'C': 'دائرة', 'A': 'قوس'}
LRO, PDF = '\u202d', '\u202c'


def ltr(text):
    """Wrap a value in a left-to-right override so numbers keep their order inside a right-to-left table."""
    return LRO + str(text) + PDF


def un_ltr(text):
    return str(text).replace(LRO, '').replace(PDF, '').strip()
KIND_EN = {'خط': 'L', 'دائرة': 'C', 'قوس': 'A'}
TILE = 76

_CLS = []


def load_symbols():
    """key -> (label, terminals, prims) for the whole library, user file included."""
    from . import elec_libedit as LE
    LE.reload_library()
    from . import symbols as S
    out = {}
    for k, v in S.V60_LIB.items():
        out[k] = (v[0], tuple(str(t) for t in v[1]), [list(p) for p in v[2]])
    return out


def _arc_points(x, y, r, a0, a1, n=24):
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / float(n))
        pts.append((x + r * math.cos(a), y - r * math.sin(a)))
    return pts


def bbox(prims):
    xs, ys = [], []
    for p in prims:
        k = p[0]
        if k == 'L':
            for q in p[1]:
                xs.append(q[0]); ys.append(q[1])
        elif k in ('C', 'A'):
            x, y, r = p[1], p[2], p[3]
            xs += [x - r, x + r]; ys += [y - r, y + r]
    if not xs:
        return None
    return min(xs), min(ys), max(xs), max(ys)


def draw_prims(painter, prims, w, h, margin=7.0, color='#10263b', width=1.4, QtCore=None, QtGui=None):
    """Draw the symbol inside a w x h box, keeping the aspect ratio. Symbol y points up, screen y points down."""
    bb = bbox(prims)
    if bb is None:
        return
    x0, y0, x1, y1 = bb
    sw = max(x1 - x0, 1e-6)
    sh = max(y1 - y0, 1e-6)
    sc = min((w - 2 * margin) / sw, (h - 2 * margin) / sh)
    cx, cy = (x0 + x1) / 2.0, (y0 + y1) / 2.0
    X = lambda x: w / 2.0 + (x - cx) * sc
    Y = lambda y: h / 2.0 - (y - cy) * sc
    pen = QtGui.QPen(QtGui.QColor(color), width)
    pen.setCapStyle(QtCore.Qt.RoundCap)
    painter.setPen(pen)
    painter.setBrush(QtCore.Qt.NoBrush)
    for p in prims:
        k = p[0]
        if k == 'L':
            path = QtGui.QPainterPath()
            path.moveTo(X(p[1][0][0]), Y(p[1][0][1]))
            for q in p[1][1:]:
                path.lineTo(X(q[0]), Y(q[1]))
            painter.drawPath(path)
        elif k == 'C':
            x, y, r = p[1], p[2], p[3]
            painter.drawEllipse(QtCore.QPointF(X(x), Y(y)), r * sc, r * sc)
        elif k == 'A':
            path = QtGui.QPainterPath()
            pts = _arc_points(p[1], p[2], p[3], p[4], p[5])
            path.moveTo(X(pts[0][0]), Y(pts[0][1]))
            for q in pts[1:]:
                path.lineTo(X(q[0]), Y(q[1]))
            painter.drawPath(path)


def parse_rows(rows):
    """rows: list of (kind_ar, values_text). Returns (prims, errors)."""
    prims, errs = [], []
    for i, (kind, txt) in enumerate(rows):
        k = KIND_EN.get(kind, kind)
        nums = []
        for chunk in un_ltr(txt).replace(';', ',').split(','):
            chunk = chunk.strip()
            if not chunk:
                continue
            try:
                nums.append(float(chunk))
            except ValueError:
                errs.append('السطر %d: قيمة غير رقمية' % (i + 1))
                break
        else:
            if k == 'L':
                if len(nums) < 4 or len(nums) % 2:
                    errs.append('السطر %d: الخط يحتاج زوجين على الأقل من الإحداثيات' % (i + 1))
                    continue
                prims.append(['L', [[nums[j], nums[j + 1]] for j in range(0, len(nums), 2)]])
            elif k == 'C':
                if len(nums) != 3 or nums[2] <= 0:
                    errs.append('السطر %d: الدائرة تحتاج س، ص، نصف قطر موجب' % (i + 1))
                    continue
                prims.append(['C', nums[0], nums[1], nums[2]])
            elif k == 'A':
                if len(nums) != 5 or nums[2] <= 0:
                    errs.append('السطر %d: القوس يحتاج س، ص، نصف قطر موجب، زاوية البداية، زاوية النهاية' % (i + 1))
                    continue
                prims.append(['A', nums[0], nums[1], nums[2], nums[3], nums[4]])
            else:
                errs.append('السطر %d: نوع غير معروف' % (i + 1))
    return prims, errs


def prim_text(p):
    k = p[0]
    if k == 'L':
        return ', '.join('%g, %g' % (q[0], q[1]) for q in p[1])
    if k == 'C':
        return '%g, %g, %g' % (p[1], p[2], p[3])
    return '%g, %g, %g, %g, %g' % (p[1], p[2], p[3], p[4], p[5])


def dialog_class():
    if _CLS:
        return _CLS[0]
    from PySide import QtCore, QtGui, QtWidgets

    class PickerDialog(QtWidgets.QDialog):
        def __init__(self, parent=None):
            QtWidgets.QDialog.__init__(self, parent)
            self.setWindowTitle('مكتبة الرموز الكهربائية: اختر رمزاً من المعرض')
            self.resize(1000, 680)
            self.setLayoutDirection(QtCore.Qt.RightToLeft)
            self.symbols = load_symbols()
            self.saved = None
            self._icons = {}
            root = QtWidgets.QVBoxLayout(self)

            head = QtWidgets.QHBoxLayout()
            head.addWidget(QtWidgets.QLabel('ابحث عن رمز:'))
            self.search = QtWidgets.QLineEdit()
            self.search.setPlaceholderText('اكتب جزءاً من الاسم العربي أو الإنجليزي')
            head.addWidget(self.search, 1)
            root.addLayout(head)

            body = QtWidgets.QHBoxLayout()
            self.grid = QtWidgets.QListWidget()
            self.grid.setViewMode(QtWidgets.QListView.IconMode)
            self.grid.setIconSize(QtCore.QSize(TILE, TILE))
            self.grid.setGridSize(QtCore.QSize(TILE + 58, TILE + 34))
            self.grid.setResizeMode(QtWidgets.QListView.Adjust)
            self.grid.setMovement(QtWidgets.QListView.Static)
            self.grid.setWordWrap(True)
            body.addWidget(self.grid, 3)

            right = QtWidgets.QVBoxLayout()
            self.preview = QtWidgets.QLabel()
            self.preview.setFixedHeight(190)
            self.preview.setAlignment(QtCore.Qt.AlignCenter)
            self.preview.setStyleSheet('background:#ffffff;border:1px solid #b8c4cf;')
            right.addWidget(self.preview)
            form = QtWidgets.QFormLayout()
            self.key_edit = QtWidgets.QLineEdit()
            self.key_edit.setReadOnly(True)
            self.label_edit = QtWidgets.QLineEdit()
            self.term_edit = QtWidgets.QLineEdit()
            form.addRow('المفتاح', self.key_edit)
            form.addRow('الاسم العربي', self.label_edit)
            form.addRow('الأطراف (بفاصلة)', self.term_edit)
            right.addLayout(form)
            self.table = QtWidgets.QTableWidget(0, 2)
            self.table.setHorizontalHeaderLabels(['النوع', 'القيم'])
            self.table.horizontalHeader().setStretchLastSection(True)
            self.table.setSelectionBehavior(QtWidgets.QAbstractItemView.SelectRows)
            right.addWidget(self.table, 1)
            rowbtns = QtWidgets.QHBoxLayout()
            for txt, kind in (('إضافة خط', 'L'), ('إضافة دائرة', 'C'), ('إضافة قوس', 'A')):
                b = QtWidgets.QPushButton(txt)
                b.clicked.connect(lambda _=False, k=kind: self.add_row(k))
                rowbtns.addWidget(b)
            bdel = QtWidgets.QPushButton('حذف السطر')
            bdel.clicked.connect(self.del_row)
            rowbtns.addWidget(bdel)
            right.addLayout(rowbtns)
            self.note = QtWidgets.QLabel('')
            self.note.setWordWrap(True)
            right.addWidget(self.note)
            body.addLayout(right, 2)
            root.addLayout(body)

            btns = QtWidgets.QHBoxLayout()
            b1 = QtWidgets.QPushButton('حفظ على هذا المفتاح')
            b1.clicked.connect(self.save_here)
            b2 = QtWidgets.QPushButton('حفظ كرمز جديد')
            b2.clicked.connect(self.save_new)
            b3 = QtWidgets.QPushButton('استيراد JSON')
            b3.clicked.connect(self.import_json)
            b4 = QtWidgets.QPushButton('إلغاء')
            b4.clicked.connect(self.reject)
            for b in (b1, b2, b3):
                btns.addWidget(b)
            btns.addStretch(1)
            btns.addWidget(b4)
            root.addLayout(btns)

            self.search.textChanged.connect(self.fill_grid)
            self.grid.currentItemChanged.connect(self.on_pick)
            self.table.itemChanged.connect(lambda *_: self.refresh_preview())
            self.fill_grid()
            if self.grid.count():
                self.grid.setCurrentRow(0)

        # ---- gallery
        def icon_for(self, key):
            if key in self._icons:
                return self._icons[key]
            pm = QtGui.QPixmap(TILE, TILE)
            pm.fill(QtGui.QColor('white'))
            p = QtGui.QPainter(pm)
            p.setRenderHint(QtGui.QPainter.Antialiasing, True)
            try:
                draw_prims(p, self.symbols[key][2], TILE, TILE, 8.0, QtCore=QtCore, QtGui=QtGui)
            finally:
                p.end()
            ic = QtGui.QIcon(pm)
            self._icons[key] = ic
            return ic

        def fill_grid(self, *_):
            text = self.search.text().strip().lower()
            self.grid.clear()
            for key in self.symbols:
                label = self.symbols[key][0]
                if text and text not in key.lower() and text not in str(label).lower():
                    continue
                it = QtWidgets.QListWidgetItem(self.icon_for(key), str(label))
                it.setData(QtCore.Qt.UserRole, key)
                it.setToolTip('المفتاح: %s\nالاسم: %s' % (key, label))
                self.grid.addItem(it)

        def on_pick(self, cur, prev=None):
            if cur is None:
                return
            key = cur.data(QtCore.Qt.UserRole)
            self.key_edit.setText(key)
            label, terms, prims = self.symbols[key]
            self.label_edit.setText(str(label))
            self.term_edit.setText(', '.join(terms))
            self.table.blockSignals(True)
            self.table.setRowCount(0)
            for p in prims:
                r = self.table.rowCount()
                self.table.insertRow(r)
                self.table.setItem(r, 0, QtWidgets.QTableWidgetItem(KIND_AR.get(p[0], p[0])))
                self.table.setItem(r, 1, QtWidgets.QTableWidgetItem(ltr(prim_text(p))))
            self.table.blockSignals(False)
            self.refresh_preview()

        # ---- editing
        def rows(self):
            out = []
            for r in range(self.table.rowCount()):
                a = self.table.item(r, 0)
                b = self.table.item(r, 1)
                out.append((a.text().strip() if a else '', un_ltr(b.text()) if b else ''))
            return out

        def add_row(self, kind='L'):
            r = self.table.rowCount()
            self.table.blockSignals(True)
            self.table.insertRow(r)
            self.table.setItem(r, 0, QtWidgets.QTableWidgetItem(KIND_AR[kind]))
            default = '-30, 0, 30, 0' if kind == 'L' else ('0, 0, 12' if kind == 'C' else '0, 0, 20, 0, 180')
            self.table.setItem(r, 1, QtWidgets.QTableWidgetItem(ltr(default)))
            self.table.blockSignals(False)
            self.table.setCurrentCell(r, 1)
            self.refresh_preview()

        def del_row(self):
            r = self.table.currentRow()
            if r < 0:
                return
            self.table.blockSignals(True)
            self.table.removeRow(r)
            self.table.blockSignals(False)
            self.refresh_preview()

        def set_cell(self, row, col, text):
            it = self.table.item(row, col)
            if it is None:
                it = QtWidgets.QTableWidgetItem()
                self.table.setItem(row, col, it)
            it.setText(ltr(text))

        def current_prims(self):
            return parse_rows(self.rows())

        def refresh_preview(self):
            prims, errs = self.current_prims()
            self.note.setText('؛ '.join(errs) if errs else '')
            pm = QtGui.QPixmap(max(120, self.preview.width()), self.preview.height())
            pm.fill(QtGui.QColor('white'))
            p = QtGui.QPainter(pm)
            p.setRenderHint(QtGui.QPainter.Antialiasing, True)
            try:
                draw_prims(p, prims, pm.width(), pm.height(), 14.0, QtCore=QtCore, QtGui=QtGui)
            finally:
                p.end()
            self.preview.setPixmap(pm)

        def entry(self):
            prims, errs = self.current_prims()
            if errs:
                raise ValueError('\n'.join(errs))
            terms = [t.strip() for t in self.term_edit.text().replace(';', ',').split(',') if t.strip()]
            if not terms:
                raise ValueError('أدخل طرفاً واحداً على الأقل')
            label = self.label_edit.text().strip()
            if not label:
                raise ValueError('أدخل اسماً عربياً للرمز')
            return {'label': label, 'terminals': terms, 'prims': prims}

        def save_here(self):
            key = self.key_edit.text().strip()
            if not key:
                return None
            return self._save(key)

        def save_new(self):
            key, ok = QtWidgets.QInputDialog.getText(self, 'رمز جديد', 'مفتاح الرمز الجديد (حروف إنجليزية وأرقام وشرطة سفلية):')
            key = str(key).strip()
            if not ok or not key:
                return None
            return self._save(key)

        def _save(self, key):
            from . import elec_libedit as LE
            try:
                data = {key: self.entry()}
                path = LE.save(data)
                n = LE.reload_library()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, 'تعذر الحفظ', str(e))
                return None
            self.saved = {'key': key, 'path': path, 'count': n}
            self.symbols = load_symbols()
            self._icons = {}
            self.fill_grid()
            QtWidgets.QMessageBox.information(self, 'تم', 'حُفظ الرمز %s في الملف:\n%s\nعدد رموز المكتبة الآن: %d' % (key, path, n))
            return self.saved

        def import_json(self):
            from . import elec_libedit as LE
            text, ok = QtWidgets.QInputDialog.getMultiLineText(self, 'استيراد رمز بصيغة JSON', 'الصق تعريف الرمز:', LE.EXAMPLE)
            if not ok:
                return None
            import json as _json
            try:
                data = _json.loads(text)
                path = LE.save(data)
                n = LE.reload_library()
            except Exception as e:
                QtWidgets.QMessageBox.warning(self, 'تعذر الاستيراد', str(e))
                return None
            self.saved = {'key': ','.join(data.keys()), 'path': path, 'count': n}
            self.symbols = load_symbols()
            self._icons = {}
            self.fill_grid()
            return self.saved

    _CLS.append(PickerDialog)
    return PickerDialog


def open_picker(parent=None):
    return dialog_class()(parent)


RESOURCES = {'MenuText': 'تحرير مكتبة الرموز الكهربائية',
             'ToolTip': 'اختر رمزاً من معرض الرموز وعدّل اسمه وأطرافه وعناصر رسمه في جدول، بدل كتابة JSON. '
                        'الرموز رسومات توضيحية أصلية تتبع اصطلاحات IEC 60617 و ANSI-IEEE 315، وليست معتمدة'}


def run_picker():
    """Open the gallery picker and report the saved symbol. Used by every entry point."""
    from PySide import QtWidgets
    dlg = open_picker()
    if not dlg.exec_():
        return None
    if not dlg.saved:
        return None
    QtWidgets.QMessageBox.information(None, 'تم', 'حُفظ الرمز %s\n%s\nعدد رموز المكتبة الآن: %d' % (
        dlg.saved['key'], dlg.saved['path'], dlg.saved['count']))
    return dlg.saved


class _Cmd:
    def GetResources(self):
        return dict(RESOURCES)

    def IsActive(self):
        return True

    def Activated(self):
        run_picker()


def register():
    """Make the gallery picker the way in, and keep the JSON import as a button inside it.

    The library editor registers Delta_Elec_LibEdit with the raw JSON dialog. Rather than registering a second
    command under the same name (FreeCAD keeps the first object), the already registered command's class is
    repointed, so the existing toolbar and menu button opens the gallery picker.
    """
    import FreeCADGui as Gui
    try:
        from . import elec_libedit as LE
        LE._Cmd.GetResources = lambda self: dict(RESOURCES)
        LE._Cmd.Activated = lambda self: run_picker()
    except Exception as e:
        import FreeCAD as _A
        _A.Console.PrintWarning('library editor not repointed: ' + str(e) + '\n')
    Gui.addCommand('Delta_Elec_LibPick', _Cmd())
