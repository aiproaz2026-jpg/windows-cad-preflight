"""Pre-dispatch lint. For every workflow file given: parse the YAML, then syntax-check every run step.
bash steps: bash -n. pwsh steps: PowerShell parser (needs pwsh on the machine; if absent and a pwsh step
exists, that is reported as UNCHECKED and fails unless --allow-unchecked). Exit 1 on any problem."""
import os
import subprocess
import sys
import tempfile

import yaml

args = [a for a in sys.argv[1:] if not a.startswith('--')]
allow_unchecked = '--allow-unchecked' in sys.argv
bad, unchecked, checked = [], [], 0
def _bash():
    import shutil
    for cand in ('C:/Program Files/Git/bin/bash.exe', 'C:/Program Files/Git/usr/bin/bash.exe'):
        if os.path.isfile(cand):
            return cand
    found = shutil.which('bash')
    return found or 'bash'


BASH = _bash()
have_pwsh = subprocess.run('pwsh -NoProfile -Command 1', shell=True, capture_output=True).returncode == 0
PS_PARSE = ("param([string]$Target)\n$e=$null;$t=$null\n"
            "[void][System.Management.Automation.Language.Parser]::ParseFile($Target,[ref]$t,[ref]$e)\n"
            "if($e.Count){$e|ForEach-Object{'{0}:{1} {2}' -f $_.Extent.StartLineNumber,$_.Extent.StartColumnNumber,$_.Message};exit 1}\n")
_pf = tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False, encoding='utf-8')
_pf.write(PS_PARSE)
_pf.close()
for path in args:
    try:
        with open(path, encoding='utf-8') as fh:
            doc = yaml.safe_load(fh)
    except Exception as e:
        bad.append('%s: YAML does not parse: %s' % (path, str(e)[:200]))
        continue
    for jname, job in (doc.get('jobs') or {}).items():
        default_shell = 'pwsh' if str(job.get('runs-on', '')).startswith('windows') else 'bash'
        for i, st in enumerate(job.get('steps') or []):
            if 'run' not in st:
                continue
            shell = (st.get('shell') or default_shell).split()[0]
            label = '%s [%s step %d] %s' % (path, jname, i, st.get('name', ''))
            body = st['run']
            if shell == 'bash':
                r = subprocess.run([BASH, '-n'], input=body.replace('\r\n', '\n'), capture_output=True, text=True)
                checked += 1
                if r.returncode:
                    bad.append(label + ' bash (exit %d): ' % r.returncode + (r.stderr + r.stdout).strip()[:300])
            elif shell in ('pwsh', 'powershell'):
                if not have_pwsh:
                    unchecked.append(label)
                    continue
                with tempfile.NamedTemporaryFile('w', suffix='.ps1', delete=False, encoding='utf-8') as f:
                    f.write(body)
                r = subprocess.run(['pwsh', '-NoProfile', '-File', _pf.name, f.name], capture_output=True, text=True)
                os.unlink(f.name)
                checked += 1
                if r.returncode:
                    bad.append(label + ' pwsh: ' + (r.stdout + r.stderr).strip()[:300])
            else:
                unchecked.append(label + ' (shell %s)' % shell)
print('steps syntax-checked:', checked, ' unchecked:', len(unchecked), ' problems:', len(bad))
for u in unchecked:
    print('UNCHECKED', u)
for b in bad:
    print('PROBLEM', b)
sys.exit(1 if bad or (unchecked and not allow_unchecked) else 0)
