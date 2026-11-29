# -*- coding: utf-8 -*-
"""v163 text consistency pass over the installed module files (build time). Usage: python fix_text.py <module dir> [<module dir> ...]
1. Arabic-Indic digits become Western digits (0-9) everywhere in .py files (they only occur inside strings and comments).
2. Two stray tatweel phrases are rewritten in plain Arabic.
3. Double spaces between two Arabic words become one space.
Prints a count per change. Does nothing to files that need no change."""
import sys, os, re, glob
TR = {ord('\u0660') + i: ord('0') + i for i in range(10)}
PHRASES = [('التبرع لـ FreeCAD', 'التبرع إلى FreeCAD'), ('تصدير مقطع XY كـ DXF', 'تصدير مقطع XY بصيغة DXF')]
DBL = re.compile('(?<=[\u0600-\u06FF]) {2}(?=[\u0600-\u06FF])')
tot = {'digits': 0, 'phrases': 0, 'double_spaces': 0, 'files': 0}
for root in sys.argv[1:]:
    for f in glob.glob(os.path.join(root, '**', '*.py'), recursive=True):
        try:
            s = open(f, encoding='utf-8').read()
        except Exception:
            continue
        o = s
        out = []; nd = 0; np_ = 0; ns = 0
        for line in s.split('\n'):
            # keep input-normalising tables and regex ranges untouched (they must still recognise Arabic-Indic digits)
            if 'maketrans' in line or 'translate(' in line or '\u0660\u0661\u0662' in line or '\u0660-\u0669' in line or '\\u0660' in line:
                out.append(line); continue
            nd += sum(1 for ch in line if '\u0660' <= ch <= '\u0669')
            line = line.translate(TR)
            for a, b in PHRASES:
                c = line.count(a)
                if c:
                    line = line.replace(a, b); np_ += c
            line, k = DBL.subn(' ', line); ns += k
            out.append(line)
        s = '\n'.join(out)
        if s != o:
            open(f, 'w', encoding='utf-8', newline='').write(s)
            tot['files'] += 1; tot['digits'] += nd; tot['phrases'] += np_; tot['double_spaces'] += ns
            print('fixed', os.path.basename(f), 'digits', nd, 'phrases', np_, 'double_spaces', ns)
print('TOTAL', tot)
