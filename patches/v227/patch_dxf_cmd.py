# -*- coding: utf-8 -*-
"""Point the DXF export command's closing line at the new DWG open command. GPL-3.0-or-later."""
import io
import sys

OLD_TIP = 'صيغة DWG غير مدعومة.'
NEW_TIP = 'صيغة DWG للتصدير غير مدعومة بعد.'
OLD_MSG = 'صيغة DWG غير مدعومة، والملفات مفتوحة المصدر يمكن قراءتها ببرامج CAD التي تقبل DXF.'
NEW_MSG = 'صيغة DWG للتصدير غير مدعومة بعد. لفتح ملف DWG استخدم أمر فتح ملف DWG.'


def main(path):
    with io.open(path, encoding='utf-8') as f:
        src = f.read()
    n = 0
    for old, new in ((OLD_TIP, NEW_TIP), (OLD_MSG, NEW_MSG)):
        if old in src:
            src = src.replace(old, new)
            n += 1
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(src)
    print('dxf command text lines changed: %d' % n)
    return 0 if n == 2 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
