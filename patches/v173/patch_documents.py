# v173: model_objects must not crash when a parent Part has no ViewObject (headless FreeCADCmd, or a document whose
# view providers do not exist yet). A parent without a ViewObject counts as visible. Usage: python patch_documents.py <documents.py>
import sys
p = sys.argv[1]
s = open(p, encoding='utf-8').read()
old = "hasattr(parent,'ViewObject') and not parent.ViewObject.Visibility"
new = "getattr(parent,'ViewObject',None) is not None and not parent.ViewObject.Visibility"
n = s.count(old)
if n != 1:
    print('PATCH v173 FAIL: expected 1 occurrence, found', n); sys.exit(2)
open(p, 'w', encoding='utf-8', newline='').write(s.replace(old, new))
print('PATCH v173 ok')
