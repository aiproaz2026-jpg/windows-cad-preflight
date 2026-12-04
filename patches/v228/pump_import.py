# -*- coding: utf-8 -*-
"""Read a pump curve table from a CSV, XLSX or text PDF file the engineer supplies, and turn it into curve points. GPL-3.0-or-later.

Only the Python standard library is used: the spreadsheet is read with zipfile and xml.etree, the PDF with
zlib and the text operators of its content streams. No pump data is shipped with the program; whatever the
engineer imports stays on his machine and is saved next to the curve he names.

A PDF that carries no text layer at all (a scan or a photo) is refused with a clear Arabic message instead of
being guessed at. Everything parsed is shown to the engineer in a table before anything is saved.
"""
import csv
import io
import os
import re
import zipfile
import zlib
import xml.etree.ElementTree as ET

# column names seen in manufacturer tables, English and Arabic
ALIASES = {
    'q': ('q', 'flow', 'capacity', 'discharge', 'q(l/s)', 'q (l/s)', 'q m3/h', 'q(m3/h)', 'q m³/h',
          'التدفق', 'تدفق', 'التصريف', 'السعة'),
    'h': ('h', 'head', 'total head', 'h(m)', 'h (m)', 'h m', 'الرفع', 'رفع', 'الرفع الكلي', 'العلو'),
    'eta': ('eta', 'efficiency', 'eff', 'efficiency(%)', 'eff (%)', 'الكفاءة', 'كفاءة'),
    'npshr': ('npshr', 'npsh-r', 'npsh r', 'npsh_r', 'npsh required', 'npsh (m)',
              'الشفط الصافي المطلوب', 'الشفط الصافي المطلوب م'),
}

# flow units to m3/s, head units to m
FLOW_UNITS = {'l/s': 1e-3, 'lps': 1e-3, 'l/min': 1e-3 / 60.0, 'm3/h': 1.0 / 3600.0, 'm3/s': 1.0,
              'gpm': 6.30902e-5, 'usgpm': 6.30902e-5}
HEAD_UNITS = {'m': 1.0, 'ft': 0.3048, 'bar': 10.19716, 'kpa': 0.1019716, 'psi': 0.703070}
DEFAULT_FLOW_UNIT = 'l/s'
DEFAULT_HEAD_UNIT = 'm'

SCANNED_MESSAGE = ('الملف ممسوح ضوئياً ولا يحتوي على نص يمكن قراءته. صوّر الجدول أو اكتبه في ملف CSV أو Excel '
                   'ثم استورده، أو أدخل نقاط المنحنى يدوياً.')


class ScannedPdf(ValueError):
    """Raised when a PDF has no text layer at all."""

    def __init__(self, message=SCANNED_MESSAGE):
        ValueError.__init__(self, message)


def _read_bytes(path):
    with open(path, 'rb') as f:
        return f.read()


def _decode_text(raw):
    for enc in ('utf-8-sig', 'utf-8', 'cp1256', 'latin-1'):
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode('utf-8', 'replace')


def _norm_name(s):
    s = (s or '').strip().lower()
    s = s.replace('³', '3').replace('²', '2')
    s = re.sub(r'[\u064b-\u065f]', '', s)
    return re.sub(r'\s+', ' ', s)


def _column_key(name):
    n = _norm_name(name)
    for key, names in ALIASES.items():
        if n in names:
            return key
    # substring pass: only names long enough to be unambiguous, longest first, so 'npshr' is not read as 'h'
    cands = []
    for key, names in ALIASES.items():
        for cand in names:
            if len(cand) >= 3 and cand in n:
                cands.append((len(cand), key))
    if cands:
        cands.sort(reverse=True)
        return cands[0][1]
    return None


def _num(text):
    """A number out of a cell: accepts 12.5, 12,5, 1 234,5 and 12.5 m."""
    if text is None:
        return None
    s = str(text).strip().replace('\u00a0', ' ')
    if not s:
        return None
    s = re.sub(r'(?i)\b(m3/h|l/s|gpm|m|ft|bar|kpa|psi|%)\b', '', s).strip()
    s = s.replace(' ', '')
    if s.count(',') and s.count('.'):
        s = s.replace(',', '')
    elif s.count(',') == 1 and s.count('.') == 0:
        s = s.replace(',', '.')
    else:
        s = s.replace(',', '')
    try:
        return float(s)
    except Exception:
        return None


def _unit_from_header(name):
    n = _norm_name(name)
    for u in ('m3/h', 'm³/h', 'l/s', 'l/min', 'gpm', 'm3/s'):
        if u in n:
            return u.replace('³', '3')
    return None


def _head_unit_from_header(name):
    n = _norm_name(name)
    for u in ('ft', 'bar', 'kpa', 'psi'):
        if u in n:
            return u
    return None


def _table_from_rows(rows, source, warnings=None):
    """Turn raw rows (list of lists of text) into columns, units and records."""
    warnings = list(warnings or [])
    header_at = None
    for i, row in enumerate(rows[:20]):
        keys = [_column_key(c) for c in row]
        if keys.count('q') and keys.count('h'):
            header_at = i
            break
    if header_at is None:
        # no readable header (an Arabic header in a PDF often comes out as unreadable bytes):
        # fall back to column order, and say so, because the confirmation screen shows this warning
        first = None
        width = 0
        for i, row in enumerate(rows):
            nums = [_num(c) for c in row]
            good = [n for n in nums if n is not None]
            if len(good) >= 2:
                first = i
                width = len(row)
                break
        if first is None:
            raise ValueError('لم أجد في الملف أي صف يحمل أرقاماً للتدفق والرفع')
        cols = {'q': 0, 'h': 1}
        if width >= 3:
            cols['eta'] = 2
        if width >= 4:
            cols['npshr'] = 3
        warnings.append('لم أجد صف عناوين واضحاً في الملف، فاستخدمت ترتيب الأعمدة: التدفق ثم الرفع ثم الكفاءة ثم '
                        'الشفط الصافي المطلوب. راجع الأرقام في الشاشة قبل الحفظ')
        records = []
        for row in rows[first:]:
            q = _num(row[0]) if len(row) > 0 else None
            h = _num(row[1]) if len(row) > 1 else None
            if q is None or h is None:
                continue
            rec = {'q_raw': q, 'h_raw': h}
            if len(row) > 2:
                v = _num(row[2])
                if v is not None:
                    rec['eta'] = v
            if len(row) > 3:
                v = _num(row[3])
                if v is not None:
                    rec['npshr'] = v
            records.append(rec)
        if len(records) < 3:
            raise ValueError('الجدول يحتوي على أقل من ثلاث نقاط صالحة للمنحنى')
        return {'source': source, 'columns': sorted(cols.keys()), 'flow_unit': DEFAULT_FLOW_UNIT,
                'head_unit': DEFAULT_HEAD_UNIT, 'records': records, 'warnings': warnings}
    header = rows[header_at]
    cols = {}
    for idx, name in enumerate(header):
        key = _column_key(name)
        if key and key not in cols:
            cols[key] = idx
    flow_unit = DEFAULT_FLOW_UNIT
    head_unit = DEFAULT_HEAD_UNIT
    for name in header:
        key = _column_key(name)
        fu = _unit_from_header(name)
        hu = _head_unit_from_header(name)
        if key == 'q' and fu:
            flow_unit = fu
        if key == 'h' and hu:
            head_unit = hu
    records = []
    for row in rows[header_at + 1:]:
        if not any(str(c).strip() for c in row):
            continue
        q = _num(row[cols['q']]) if cols['q'] < len(row) else None
        h = _num(row[cols['h']]) if cols['h'] < len(row) else None
        if q is None or h is None:
            continue
        rec = {'q_raw': q, 'h_raw': h}
        for key in ('eta', 'npshr'):
            if key in cols and cols[key] < len(row):
                v = _num(row[cols[key]])
                if v is not None:
                    rec[key] = v
        records.append(rec)
    if len(records) < 3:
        raise ValueError('الجدول يحتوي على أقل من ثلاث نقاط صالحة للمنحنى')
    return {'source': source, 'columns': sorted(cols.keys()), 'flow_unit': flow_unit,
            'head_unit': head_unit, 'records': records, 'warnings': warnings}


def parse_csv(path):
    raw = _read_bytes(path)
    text = _decode_text(raw)
    sample = text[:4000]
    delim = ','
    for cand in ('\t', ';', ','):
        if sample.count(cand) > sample.count(delim):
            delim = cand
    rows = [r for r in csv.reader(io.StringIO(text), delimiter=delim)]
    return _table_from_rows(rows, os.path.basename(path))


def _xlsx_cells(path):
    """Rows of cell text from the first worksheet of an xlsx file, using only the standard library."""
    z = zipfile.ZipFile(path)
    names = z.namelist()
    shared = []
    if 'xl/sharedStrings.xml' in names:
        root = ET.fromstring(z.read('xl/sharedStrings.xml'))
        for si in root:
            shared.append(''.join(t.text or '' for t in si.iter() if t.tag.endswith('}t')))
    sheets = sorted(n for n in names if re.match(r'xl/worksheets/sheet\d+\.xml$', n))
    if not sheets:
        raise ValueError('الملف لا يحتوي على ورقة عمل يمكن قراءتها')
    root = ET.fromstring(z.read(sheets[0]))
    rows = []
    for row in root.iter():
        if not row.tag.endswith('}row'):
            continue
        cells = {}
        for c in row:
            if not c.tag.endswith('}c'):
                continue
            ref = c.get('r') or ''
            col = re.match(r'([A-Z]+)', ref)
            if not col:
                continue
            letters = col.group(1)
            idx = 0
            for ch in letters:
                idx = idx * 26 + (ord(ch) - 64)
            idx -= 1
            t = c.get('t')
            v = None
            for child in c:
                if child.tag.endswith('}v'):
                    v = child.text
                elif child.tag.endswith('}is'):
                    v = ''.join(x.text or '' for x in child.iter() if x.tag.endswith('}t'))
            if t == 's' and v is not None:
                try:
                    v = shared[int(v)]
                except Exception:
                    pass
            if v is not None:
                cells[idx] = v
        if cells:
            width = max(cells) + 1
            rows.append([cells.get(i, '') for i in range(width)])
    return rows


def parse_xlsx(path):
    return _table_from_rows(_xlsx_cells(path), os.path.basename(path))


_TJ = re.compile(rb'\((?:\\.|[^\\()])*\)\s*Tj|\[(?:[^\[\]]|\\.)*\]\s*TJ|T\*|Td|TD|ET')


def _a85(chunk):
    import base64
    data = chunk.strip()
    for adobe in (True, False):
        try:
            return base64.a85decode(data, adobe=adobe)
        except Exception:
            continue
    return None


def _decode_stream(chunk, dic):
    """Apply the filters named in the stream dictionary, in the order they are listed."""
    data = chunk.strip(b'\r\n')
    names = re.findall(rb'/(FlateDecode|ASCII85Decode|ASCIIHexDecode|RunLengthDecode)', dic)
    if not names:
        try:
            return zlib.decompress(data)
        except Exception:
            return data
    for name in names:
        if name == b'FlateDecode':
            try:
                data = zlib.decompress(data)
            except Exception:
                try:
                    data = zlib.decompressobj().decompress(data)
                except Exception:
                    return b''
        elif name == b'ASCII85Decode':
            out = _a85(data)
            if out is None:
                return b''
            data = out
        elif name == b'ASCIIHexDecode':
            import binascii
            clean = re.sub(rb'[^0-9A-Fa-f]', b'', data.split(b'>')[0])
            if len(clean) % 2:
                clean += b'0'
            try:
                data = binascii.unhexlify(clean)
            except Exception:
                return b''
        elif name == b'RunLengthDecode':
            out = bytearray()
            i = 0
            while i < len(data):
                n = data[i]
                if n == 128:
                    break
                if n < 128:
                    out += data[i + 1:i + 2 + n]
                    i += 2 + n
                else:
                    out += data[i + 1:i + 2] * (257 - n)
                    i += 2
            data = bytes(out)
    return data


def _pdf_streams(raw):
    out = []
    for m in re.finditer(rb'stream\r?\n', raw):
        start = m.end()
        end = raw.find(b'endstream', start)
        if end < 0:
            continue
        head = raw[max(0, m.start() - 400):m.start()]
        dic = head[head.rfind(b'<<'):] if b'<<' in head else head
        out.append(_decode_stream(raw[start:end], dic))
    return out


def _pdf_text_items(stream):
    """Text items in reading order from one content stream: (text, x, y)."""
    items = []
    cur_x = cur_y = 0.0
    pat = (rb'([-\d.]+)\s+([-\d.]+)\s+Td'
           rb'|([-\d.]+)\s+([-\d.]+)\s+TD'
           rb'|([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+([-\d.]+)\s+Tm'
           rb'|\((.*?)\)\s*Tj'
           rb'|\[(.*?)\]\s*TJ'
           rb'|T\*')
    for m in re.finditer(pat, stream, re.S):
        if m.group(1) is not None:
            cur_x += float(m.group(1))
            cur_y += float(m.group(2))
        elif m.group(3) is not None:
            cur_x += float(m.group(3))
            cur_y += float(m.group(4))
        elif m.group(5) is not None:
            cur_x = float(m.group(9))
            cur_y = float(m.group(10))
        elif m.group(11) is not None:
            items.append((_pdf_str(_pdf_unescape(m.group(11))), cur_x, cur_y))
        elif m.group(12) is not None:
            parts = re.findall(rb'\((.*?)\)', m.group(12), re.S)
            items.append((_pdf_str(_pdf_unescape(b''.join(parts))), cur_x, cur_y))
        else:
            cur_y -= 12.0
    return items


def _pdf_str(b):
    """PDF text bytes as a string: UTF-16 when it carries a byte order mark, Latin-1 otherwise."""
    if b[:2] in (b'\xfe\xff', b'\xff\xfe'):
        try:
            return b.decode('utf-16')
        except Exception:
            pass
    return b.decode('latin-1', 'replace')


def _pdf_unescape(b):
    out = bytearray()
    i = 0
    while i < len(b):
        ch = b[i]
        if ch == 0x5c and i + 1 < len(b):
            nxt = b[i + 1:i + 2]
            if nxt in (b'n', b'r', b't', b'b', b'f'):
                out += {b'n': b'\n', b'r': b'\r', b't': b'\t', b'b': b'\b', b'f': b'\f'}[nxt]
                i += 2
                continue
            if nxt.isdigit():
                m = re.match(rb'[0-7]{1,3}', b[i + 1:i + 4])
                out.append(int(m.group(0), 8) & 0xFF)
                i += 1 + len(m.group(0))
                continue
            out += nxt
            i += 2
            continue
        out.append(ch)
        i += 1
    return bytes(out)


def pdf_text(path):
    """All text in the file's content streams, one line per text row. Raises ScannedPdf when there is none."""
    raw = _read_bytes(path)
    if not raw.startswith(b'%PDF'):
        raise ValueError('الملف ليس ملف PDF صالحاً')
    items = []
    for stream in _pdf_streams(raw):
        items.extend(_pdf_text_items(stream))
    if not items:
        raise ScannedPdf()
    # group by the y coordinate, so a table row comes out as one line of cells
    lines = {}
    for text, _x, y in items:
        lines.setdefault(round(y, 1), []).append(text)
    out = []
    for y in sorted(lines, reverse=True):
        out.append(' '.join(t for t in lines[y] if t.strip()))
    joined = '\n'.join(out).strip()
    if not re.search(r'\d', joined):
        raise ScannedPdf()
    return joined


def parse_pdf(path):
    text = pdf_text(path)
    rows = [re.split(r'\s{1,}', ln.strip()) for ln in text.split('\n') if ln.strip()]
    table = _table_from_rows(rows, os.path.basename(path))
    table['warnings'].append('قُرئ الجدول من طبقة النص في ملف PDF، فراجع الأرقام في الشاشة قبل الحفظ')
    return table


def parse_any(path):
    ext = os.path.splitext(str(path))[1].lower()
    if ext in ('.csv', '.txt', '.tsv'):
        return parse_csv(path)
    if ext in ('.xlsx', '.xlsm'):
        return parse_xlsx(path)
    if ext == '.pdf':
        return parse_pdf(path)
    raise ValueError('صيغة الملف غير مدعومة. استخدم CSV أو Excel أو PDF بنص قابل للقراءة')


def normalise(table):
    """Curve points in internal units: q m3/s, h m, eta as a fraction, npshr m."""
    fu = FLOW_UNITS.get(_norm_name(table['flow_unit']), FLOW_UNITS[DEFAULT_FLOW_UNIT])
    hu = HEAD_UNITS.get(_norm_name(table['head_unit']), HEAD_UNITS[DEFAULT_HEAD_UNIT])
    rows = []
    warns = list(table.get('warnings', []))
    for rec in table['records']:
        q = rec['q_raw'] * fu
        h = rec['h_raw'] * hu
        eta = rec.get('eta')
        if eta is not None and eta > 1.5:
            eta = eta / 100.0
        npshr = rec.get('npshr')
        rows.append({'q': q, 'h': h, 'eta': eta, 'npshr': npshr})
    rows.sort(key=lambda r: r['q'])
    clean = []
    for r in rows:
        if clean and abs(r['q'] - clean[-1]['q']) < 1e-12:
            warns.append('نقطتان بنفس التدفق، احتُفظ بواحدة')
            continue
        clean.append(r)
    if len(clean) < 3:
        raise ValueError('بعد التنظيف بقيت أقل من ثلاث نقاط صالحة')
    if any(clean[i + 1]['h'] > clean[i]['h'] for i in range(len(clean) - 1)):
        warns.append('الرفع لا ينخفض مع زيادة التدفق في بعض الصفوف، راجع البيانات')
    return {'points': clean, 'flow_unit': table['flow_unit'], 'head_unit': table['head_unit'],
            'source': table.get('source', ''), 'warnings': warns}


def curve_summary(curve):
    """What the confirmation screen shows above the table."""
    pts = curve['points']
    best = None
    for p in pts:
        if p.get('eta') is not None and (best is None or p['eta'] > best['eta']):
            best = p
    out = {'points': len(pts),
           'q_min_l_s': round(pts[0]['q'] * 1000.0, 2),
           'q_max_l_s': round(pts[-1]['q'] * 1000.0, 2),
           'h_max_m': round(max(p['h'] for p in pts), 2),
           'h_at_qmax_m': round(pts[-1]['h'], 2),
           'flow_unit': curve['flow_unit'], 'head_unit': curve['head_unit'],
           'warnings': curve['warnings']}
    if best is not None:
        out['bep'] = {'q_l_s': round(best['q'] * 1000.0, 2), 'h_m': round(best['h'], 2),
                      'eta_pct': round(best['eta'] * 100.0, 1)}
    return out


def save_curve(curve, folder, name):
    """Write the curve as JSON and as a CSV next to it. Returns the two paths."""
    import json
    if not os.path.isdir(folder):
        os.makedirs(folder, exist_ok=True)
    safe = re.sub(r'[^\w\u0600-\u06ff\- ]+', '_', name or 'curve').strip() or 'curve'
    jp = os.path.join(folder, safe + '.json')
    cp = os.path.join(folder, safe + '.csv')
    data = {'name': name, 'source': curve.get('source', ''), 'flow_unit': curve['flow_unit'],
            'head_unit': curve['head_unit'], 'warnings': curve['warnings'],
            'points': [{'q_m3s': p['q'], 'h_m': p['h'], 'eta': p.get('eta'), 'npshr_m': p.get('npshr')}
                       for p in curve['points']],
            'note': 'نقاط مستوردة من ملف المهندس. البيانات مسؤوليته، والبرنامج لا يضمن صحتها.'}
    with io.open(jp, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=1)
    with io.open(cp, 'w', encoding='utf-8', newline='') as f:
        wr = csv.writer(f)
        wr.writerow(['q_m3s', 'h_m', 'eta', 'npshr_m'])
        for p in curve['points']:
            wr.writerow(['%.6f' % p['q'], '%.4f' % p['h'],
                         '' if p.get('eta') is None else '%.4f' % p['eta'],
                         '' if p.get('npshr') is None else '%.3f' % p['npshr']])
    return jp, cp
