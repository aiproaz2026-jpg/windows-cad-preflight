# -*- coding: utf-8 -*-
"""Arabic in-program help window: one menu command, one sectioned window. GPL-3.0-or-later."""
from PySide import QtCore, QtWidgets
from . import help_text as H


def _section_html(sec):
    out = ['<h3 style="color:#1b4f8a; margin-bottom:2px; margin-top:7px;">%s</h3>' % sec['title'],
           '<ul style="margin-top:0px;">']
    for ln in sec['lines']:
        out.append('<li style="margin-bottom:2px;">%s</li>' % ln)
    out.append('</ul>')
    return '\n'.join(out)


def html():
    """Two columns so the whole guide fits a normal window without long scrolling."""
    half = (len(H.SECTIONS) + 1) // 2
    cols = [H.SECTIONS[:half], H.SECTIONS[half:]]
    out = ['<html><body dir="rtl" style="font-size:10pt; line-height:116%;">',
           '<h2 style="color:#123a63; margin-bottom:6px;">%s</h2>' % H.TITLE,
           '<p style="margin-top:0px;">%s</p>' % H.INTRO,
           '<table width="100%" cellspacing="0" cellpadding="0"><tr>']
    for col in cols:
        out.append('<td width="50%" valign="top" style="padding-left:16px;">')
        out.extend(_section_html(sec) for sec in col)
        out.append('</td>')
    out.append('</tr></table>')
    out.append('</body></html>')
    return '\n'.join(out)


class HelpDialog(QtWidgets.QDialog):
    """Sectioned Arabic help. Sized to fit a normal window without sideways scrolling."""

    def __init__(self, parent=None):
        QtWidgets.QDialog.__init__(self, parent)
        self.setObjectName('DeltaHelpDialog')
        self.setWindowTitle(H.TITLE)
        self.setLayoutDirection(QtCore.Qt.RightToLeft)
        self.resize(940, 720)
        self.setMinimumSize(720, 520)
        lay = QtWidgets.QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 8)
        self.browser = QtWidgets.QTextBrowser(self)
        self.browser.setObjectName('DeltaHelpBrowser')
        self.browser.setLayoutDirection(QtCore.Qt.RightToLeft)
        self.browser.setOpenExternalLinks(False)
        self.browser.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.browser.document().setDocumentMargin(2)
        self.browser.setHtml(html())
        lay.addWidget(self.browser, 1)
        row = QtWidgets.QHBoxLayout()
        row.addStretch(1)
        self.close_btn = QtWidgets.QPushButton('إغلاق', self)
        self.close_btn.setObjectName('DeltaHelpClose')
        self.close_btn.setMinimumWidth(120)
        self.close_btn.clicked.connect(self.accept)
        row.addWidget(self.close_btn)
        lay.addLayout(row)

    def plain_text(self):
        return self.browser.toPlainText()


def open_help(parent=None):
    return HelpDialog(parent)


class _Cmd:
    def GetResources(self):
        return {'MenuText': 'دليل الاستخدام',
                'ToolTip': 'يفتح نافذة مساعدة عربية تشرح الأوامر الأحدث: الرسم الأيزومتري مع جدول المواد، ومنحنى المضخة واختيارها، ومعرض الرموز، وتصدير DXF، وحدود الاستخدام.'}

    def IsActive(self):
        return True

    def Activated(self):
        try:
            import FreeCADGui
            mw = FreeCADGui.getMainWindow()
        except Exception:
            mw = None
        d = open_help(mw)
        d.exec_()
        return d


def register():
    import FreeCADGui as Gui
    Gui.addCommand('Delta_Help', _Cmd())
    try:
        from .gui import DeltaWorkbench
    except Exception:
        return
    if getattr(DeltaWorkbench, '_helpcmd_patched', False):
        return
    DeltaWorkbench._helpcmd_patched = True
    orig = DeltaWorkbench.Initialize

    def Initialize(self):
        orig(self)
        self.appendToolbar('دليل الاستخدام', ['Delta_Help'])
        self.appendMenu('دليل الاستخدام', ['Delta_Help'])
    DeltaWorkbench.Initialize = Initialize
