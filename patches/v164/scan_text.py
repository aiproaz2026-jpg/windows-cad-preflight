import os, re, sys, json, ast
root = sys.argv[1]
out = sys.argv[2]
ind = re.compile('[\u0660-\u0669\u06f0-\u06f9]')
tat = re.compile('\u0640')
dbl = re.compile('[\u0600-\u06ff]  +[\u0600-\u06ff]')
res = {"files": 0, "digits": {}, "tatweel": {}, "double_space": {}, "samples": []}
for dp, dn, fn in os.walk(root):
    if '__pycache__' in dp:
        continue
    for f in fn:
        if not f.endswith('.py'):
            continue
        p = os.path.join(dp, f)
        try:
            src = open(p, encoding='utf-8').read()
            tree = ast.parse(src)
        except Exception as e:
            res.setdefault("unparsed", []).append(p)
            continue
        res["files"] += 1
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str):
                s = node.value
                for name, rx in (("digits", ind), ("tatweel", tat), ("double_space", dbl)):
                    n = len(rx.findall(s))
                    if n:
                        res[name][p] = res[name].get(p, 0) + n
                        if len(res["samples"]) < 60:
                            res["samples"].append([name, os.path.relpath(p, root), node.lineno, s[:70]])
res["totals"] = {k: sum(res[k].values()) for k in ("digits", "tatweel", "double_space")}
json.dump(res, open(out, 'w'), ensure_ascii=False, indent=1)
print(res["files"], res["totals"])
