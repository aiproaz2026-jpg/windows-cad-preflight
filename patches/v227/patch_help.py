# -*- coding: utf-8 -*-
"""Add the DWG import section to the in-program help text. GPL-3.0-or-later."""
import io
import sys

SEC = """SECTIONS.append({'title': 'فتح ملفات DWG',
     'lines': [
         'من قائمة فتح DWG اختر: فتح ملف DWG.',
         'يحوّل الأمر الملف داخلياً إلى DXF بأداة LibreDWG المرفقة مع البرنامج، ثم يفتحه في مستند جديد.',
         'يعرض بعد الفتح عدد العناصر والطبقات وحجم الرسم، ولا يعدّل الملف الأصلي.',
         'الأداة حرة الترخيص، ومصدرها مرفق داخل مجلد البرنامج مع نص الترخيص.',
         'راجع الرسم بعد الفتح، فالتحويل قد لا يحفظ كل تفاصيل البرنامج الذي كتب الملف.',
     ]})
"""

MARK = "SECTIONS.append({'title': 'فتح ملفات DWG'"


def main(path):
    with io.open(path, encoding='utf-8') as f:
        src = f.read()
    if MARK in src:
        print('help text already carries the DWG section')
        return 0
    with io.open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write(src.rstrip('\n') + '\n\n\n' + SEC)
    print('help text: DWG section appended')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
