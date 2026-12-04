import os, sys, json, types, traceback
import FreeCAD as App
OUT = 'C:/seed/help225'
os.makedirs(OUT, exist_ok=True)
r = {'done': False, 'steps': {}}
try:
    for p in ('C:/DeltaTest/Mod', 'C:/DeltaTest/Mod/DeltaEngineering', 'C:/DeltaTest/Mod/DeltaEngineering/DeltaEngineering'):
        sys.path.insert(0, p)
    os.environ['QT_QPA_PLATFORM'] = 'offscreen'
    from PySide import QtCore, QtGui, QtWidgets
    from DeltaEngineering import help_text as H, help_commands as C
    okall = True

    # 1 the text itself: sections, required topics, no placeholders, no Latin-first lines, no lone digits
    def is_ar(ch):
        return '\u0600' <= ch <= '\u06ff' or '\u0750' <= ch <= '\u077f'
    arabic = 'بتثجحخدذرزسشصضطظعغفقكلمنهويأإآةى'
    secs = H.SECTIONS
    all_lines = [ln for s in secs for ln in s['lines']]
    joined = '\n'.join([H.TITLE, H.INTRO] + [s['title'] for s in secs] + all_lines)
    missing = [w for w in H.REQUIRED if w not in joined]
    found_bad = [w for w in H.FORBIDDEN if w in joined]
    latin_first = [ln for ln in all_lines if not (ln.strip()[:1] and is_ar(ln.strip()[0]))]
    digits = [ln for ln in all_lines if any(ch.isdigit() for ch in ln)]
    thin = [s['title'] for s in secs if len(s['lines']) < 2]
    text_ok = (len(secs) >= 5 and not missing and not found_bad and not latin_first and not digits and not thin
               and all(ln.strip() for ln in all_lines) and len(joined) > 700)
    r['steps']['text'] = {'ok': text_ok, 'sections': len(secs), 'lines': len(all_lines), 'chars': len(joined),
                          'missing': missing, 'forbidden': found_bad, 'latin_first': latin_first[:3],
                          'digits': digits[:3], 'thin': thin}
    okall = okall and text_ok

    # 2 Qt application, then a Windows font that carries Arabic glyphs (offscreen starts with none)
    app = QtWidgets.QApplication.instance() or QtWidgets.QApplication([])

    def _covers(fm, cp):
        try:
            return bool(fm.inFontUcs4(cp))
        except Exception:
            pass
        try:
            return bool(fm.inFont(chr(cp)))
        except Exception:
            return None

    cands = [('Segoe UI', 'C:/Windows/Fonts/segoeui.ttf'), ('Arial', 'C:/Windows/Fonts/arial.ttf'),
             ('Tahoma', 'C:/Windows/Fonts/tahoma.ttf'), ('Calibri', 'C:/Windows/Fonts/calibri.ttf')]
    font_ok, font_used, font_tried = False, '', []
    for fam, fp in cands:
        try:
            f = QtGui.QFont(fam, 9)
            if os.path.isfile(fp):
                fid = QtGui.QFontDatabase.addApplicationFont(fp)
                fams = QtGui.QFontDatabase.applicationFontFamilies(fid) if fid >= 0 else []
                if fams:
                    f = QtGui.QFont(fams[0], 9)
            app.setFont(f)
            fm = QtGui.QFontMetrics(f)
            ar, la = _covers(fm, 0x645), _covers(fm, 0x41)
            font_tried.append({'want': fam, 'family': f.family(), 'arabic': ar, 'latin': la})
            if ar and la:
                font_ok, font_used = True, f.family()
                break
        except Exception as e:
            font_tried.append({'want': fam, 'error': str(e)[:120]})
    r['steps']['font'] = {'ok': font_ok, 'family': font_used, 'tried': font_tried}
    okall = okall and font_ok

    # 3 the command end to end: Activated() builds the window, it renders, the screenshot proves pixels
    seen = {}

    def _fake_exec(self):
        self.show()
        app.processEvents()
        self.browser.verticalScrollBar().setValue(0)
        app.processEvents()
        png = OUT + '/help_window.png'
        pm = self.grab()
        saved = pm.save(png)
        img = pm.toImage()
        dark, tot = 0, 0
        for y in range(0, img.height(), 3):
            for x in range(0, img.width(), 3):
                tot += 1
                if img.pixelColor(x, y).lightness() < 200:
                    dark += 1
        txt = self.plain_text()
        seen.update({'w': self.width(), 'h': self.height(), 'png_saved': bool(saved),
                     'png_bytes': os.path.getsize(png) if os.path.isfile(png) else 0,
                     'hmax': self.browser.horizontalScrollBar().maximum(),
                     'vmax': self.browser.verticalScrollBar().maximum(),
                     'text_len': len(txt), 'text': txt,
                     'dark_ratio': round(dark / float(tot or 1), 4),
                     'title': self.windowTitle(), 'rtl': self.layoutDirection() == QtCore.Qt.RightToLeft})
        self.close()
        return 0

    cmd = C._Cmd()
    res = cmd.GetResources()
    real_exec = QtWidgets.QDialog.exec_
    QtWidgets.QDialog.exec_ = _fake_exec
    try:
        active = cmd.IsActive()
        cmd.Activated()
    finally:
        QtWidgets.QDialog.exec_ = real_exec
    dlg_ok = (active and seen.get('png_saved') and seen.get('png_bytes', 0) > 20000
              and seen.get('dark_ratio', 0) > 0.01 and 700 <= seen.get('w', 0) <= 1100
              and 500 <= seen.get('h', 0) <= 800 and seen.get('hmax', 1) == 0
              and seen.get('vmax', 9999) <= 60
              and seen.get('text_len', 0) > 900 and seen.get('rtl'))
    r['steps']['window'] = dict(seen, ok=bool(dlg_ok))
    okall = okall and dlg_ok

    # 4 the window text is the help text: every section title and every required topic is on screen
    shown = seen.get('text') or ''
    onscreen = [s['title'] for s in secs if s['title'] in shown]
    miss2 = [w for w in H.REQUIRED if w not in shown]
    bad2 = [w for w in H.FORBIDDEN if w in shown]
    body_ok = len(onscreen) == len(secs) and not miss2 and not bad2
    r['steps']['content'] = {'ok': body_ok, 'titles_on_screen': onscreen, 'missing': miss2, 'forbidden': bad2}
    okall = okall and body_ok

    # 5 registration adds the command and the workbench patch, both guarded against a second call
    added = []
    fake = types.ModuleType('FreeCADGui')
    fake.addCommand = lambda name, obj=None: added.append(name)
    real_gui = sys.modules.get('FreeCADGui')
    sys.modules['FreeCADGui'] = fake
    try:
        C.register()
        C.register()
    finally:
        if real_gui is not None:
            sys.modules['FreeCADGui'] = real_gui
        else:
            sys.modules.pop('FreeCADGui', None)
    wiring_ok = added.count('Delta_Help') == 2
    r['steps']['wiring'] = {'ok': wiring_ok, 'added': added}
    okall = okall and wiring_ok

    # 6 every label the user sees carries Arabic
    labels = [res.get('MenuText', ''), res.get('ToolTip', ''), seen.get('title', '')]
    ar_ok = len(labels) == 3 and all(any(is_ar(ch) for ch in str(x)) for x in labels if x)
    r['steps']['arabic'] = {'ok': ar_ok, 'labels': labels}
    okall = okall and ar_ok

    r['ok'] = okall
except Exception:
    r['error'] = traceback.format_exc()[-1800:]
r['done'] = True
with open(OUT + '/result.json', 'w', encoding='utf-8') as f:
    json.dump(r, f, ensure_ascii=False, indent=1)
print(json.dumps({'ok': r.get('ok'), 'steps': list(r.get('steps', {}))}, ensure_ascii=False))
