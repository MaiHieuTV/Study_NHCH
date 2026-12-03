"""
Build generated-data.json từ tất cả file trong subjects/*/sources/
Tích hợp parser.py mới hỗ trợ auto-detect đáp án từ file nguồn.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
OUT  = ROOT / 'assets' / 'generated-data.json'
REPORT = ROOT / 'assets' / 'unverified-report.json'
SUPPORTED = {'.pdf', '.docx', '.xlsx', '.xls', '.txt', '.md', '.json', '.csv'}
DATA_VERSION = 6  # unified with agent pipeline

NAME_MAP = {
    'triet':'Triết học Mác-Lênin','triet-hoc':'Triết học Mác-Lênin',
    'triet-hoc-mac-lenin':'Triết học Mác-Lênin',
    'vat-ly':'Vật lý','ly':'Vật lý','physics':'Vật lý',
    'tieng-trung':'Tiếng Trung','trung':'Tiếng Trung','chinese':'Tiếng Trung',
    'nls':'Năng lực số và ứng dụng trí tuệ nhân tạo',
    'ktct':'Kinh tế chính trị Mác-Lênin',
    'ktct-mac':'Kinh tế chính trị Mác-Lênin',
    'cnxhkh':'Chủ nghĩa xã hội khoa học',
    'ls-dang':'Lịch sử Đảng Cộng sản Việt Nam',
    'tdtt':'Thể dục thể thao',
}
CODE_MAP = {
    'triet':'TRIẾT','triet-hoc':'TRIẾT','triet-hoc-mac-lenin':'TRIẾT',
    'vat-ly':'LÝ','ly':'LÝ','physics':'LÝ',
    'tieng-trung':'中文','trung':'中文','chinese':'中文',
    'nls':'NLS','ktct':'KTCT','ktct-mac':'KTCT',
    'cnxhkh':'CNXH','ls-dang':'LS-ĐCS','tdtt':'TDTT',
}


def subject_name(slug):
    return NAME_MAP.get(slug.lower(),
        re.sub(r'[-_]+', ' ', slug).strip().title())


def load_meta(d, slug):
    meta = d / 'subject.json'
    if meta.exists():
        try:
            x = json.loads(meta.read_text(encoding='utf-8'))
            return (x.get('name') or subject_name(slug),
                    x.get('code') or CODE_MAP.get(slug.lower(), slug.upper()[:6]),
                    x.get('icon') or slug[0].upper())
        except Exception:
            pass
    return (subject_name(slug),
            CODE_MAP.get(slug.lower(), slug.upper()[:6]),
            slug[0].upper())


def load_manual_answers():
    path = ROOT / 'answers' / 'manual-answers.json'
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(data, dict) and 'answers' in data:
            data = data['answers']
        return {str(k): str(v).strip().lower()
                for k, v in data.items()
                if str(v).strip().lower() in 'abcdefgh'}
    except Exception as e:
        print(f'WARN manual-answers: {e}', file=sys.stderr)
        return {}


def load_online_answers():
    path = ROOT / 'answers' / 'online-answers.json'
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding='utf-8')).get('answers', {})
    except Exception as e:
        print(f'WARN online-answers: {e}', file=sys.stderr)
        return {}


def apply_online(questions, online):
    for q in questions:
        item = online.get(q['id'])
        if not item:
            continue
        # Verify question text match
        if item.get('question'):
            norm = lambda s: re.sub(r'\s+', ' ', s).strip().casefold()
            if norm(item['question']) != norm(q.get('q', '')):
                continue
        a = str(item.get('answer', '')).lower()
        if a not in [chr(97 + i) for i in range(len(q['opts']))]:
            continue
        q['answer'] = a
        q['verified'] = True
        q['confidence'] = float(item.get('confidence', 0.85))
        q['verification'] = {
            'status': 'VERIFIED',
            'confidence': q['confidence'],
            'sources': item.get('sources', []),
            'method': item.get('method', 'web'),
        }


def apply_manual(questions, manual):
    """Manual answers override everything (highest priority)."""
    for q in questions:
        a = manual.get(q['id'])
        if not a:
            continue
        idx = ord(a) - ord('a')
        if idx >= len(q['opts']):
            continue
        q['answer'] = a
        q['verified'] = True
        q['confidence'] = 1.0
        q['verification'] = {
            'status': 'MANUAL',
            'confidence': 1.0,
            'sources': ['answers/manual-answers.json'],
            'method': 'manual',
        }


def parse_xlsx(path):
    from openpyxl import load_workbook
    wb = load_workbook(path, data_only=True)
    out = []
    for ws in wb.worksheets:
        rows = list(ws.iter_rows(values_only=True))
        if not rows:
            continue
        h = [str(x or '').strip().lower() for x in rows[0]]
        idx = {name: i for i, name in enumerate(h)}
        qidx = next((idx[k] for k in ('question', 'câu hỏi', 'q') if k in idx), None)
        if qidx is None:
            continue
        for n, row in enumerate(rows[1:], 2):
            q = str(row[qidx] or '').strip()
            if not q:
                continue
            opts = [str(row[idx[k]] or '').strip()
                    for k in ('a', 'b', 'c', 'd')
                    if k in idx and str(row[idx[k]] or '').strip()]
            ch_val = str(row[idx['chapter']] or 'Chưa xác định').strip() \
                if 'chapter' in idx else 'Chưa xác định'
            item = {
                'id': f'{path.stem}-{n}',
                'q': q, 'opts': opts,
                'chapter': ch_val,
                'source': str(path), 'line': n
            }
            if 'answer' in idx and str(row[idx['answer']] or '').strip():
                item['answer'] = str(row[idx['answer']]).strip().lower()[:1]
            if 'type' in idx:
                item['type'] = str(row[idx['type']] or '').strip()
            if 'level' in idx:
                try:
                    item['level'] = int(row[idx['level']])
                except Exception:
                    pass
            if 'solution' in idx and str(row[idx.get('solution', -1)] or '').strip():
                item['solution'] = str(row[idx['solution']]).strip()
            out.append(item)
    return out


def parse_csv(path):
    import csv
    with path.open('r', encoding='utf-8-sig', errors='ignore', newline='') as f:
        rows = list(csv.DictReader(f))
    out = []
    for n, r in enumerate(rows, 2):
        low = {str(k).strip().lower(): v for k, v in r.items()}
        q = str(low.get('question') or low.get('câu hỏi') or low.get('q') or '').strip()
        if not q:
            continue
        opts = [str(low.get(k) or '').strip()
                for k in ('a', 'b', 'c', 'd')
                if str(low.get(k) or '').strip()]
        item = {
            'id': f'{path.stem}-{n}', 'q': q, 'opts': opts,
            'chapter': str(low.get('chapter') or low.get('chương') or 'Chưa xác định').strip(),
            'source': str(path), 'line': n
        }
        a = str(low.get('answer') or low.get('đáp án') or '').strip().lower()
        if a:
            item['answer'] = a[:1]
        if low.get('type'):
            item['type'] = str(low['type']).strip()
        if low.get('level'):
            try:
                item['level'] = int(low['level'])
            except Exception:
                pass
        if low.get('solution'):
            item['solution'] = str(low['solution']).strip()
        out.append(item)
    return out


def main():
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        from parser import parse_file
        use_rich_parser = True
    except Exception as e:
        print(f'WARN: parser.py not found, using fallback: {e}', file=sys.stderr)
        use_rich_parser = False

    subjects, questions = [], []
    manual  = load_manual_answers()
    online  = load_online_answers()

    sroot = ROOT / 'subjects'
    dirs = sorted([p for p in sroot.iterdir() if p.is_dir()]) if sroot.exists() else []

    for d in dirs:
        src = d / 'sources'
        search_root = src if src.exists() else d
        files = sorted({
            p for p in search_root.rglob('*')
            if p.is_file()
            and p.suffix.lower() in SUPPORTED
            and not p.name.startswith('.')
            and p.name != 'temp'
        })
        if not files:
            continue

        name, code, icon = load_meta(d, d.name)
        subq = []

        for f in files:
            print(f'  Parsing {f.relative_to(ROOT)}…', file=sys.stderr)
            try:
                if use_rich_parser:
                    if f.suffix.lower() in {'.xlsx', '.xls'}:
                        parsed = parse_xlsx(f)
                    elif f.suffix.lower() == '.csv':
                        parsed = parse_csv(f)
                    else:
                        parsed = parse_file(f)
                else:
                    parsed = fallback_parse(f)

                if not parsed:
                    print(f'  WARN: {f.name} → 0 câu, kiểm tra format file', file=sys.stderr)

                for q in parsed:
                    q['subject'] = d.name
                    q.setdefault('source', str(f.relative_to(ROOT).as_posix()))
                subq.extend(parsed)
            except Exception as e:
                print(f'  ERROR {f}: {e}', file=sys.stderr)

        # Apply answers: order = online → manual (manual wins)
        apply_online(subq, online)
        apply_manual(subq, manual)

        for q in subq:
            questions.append(q)

        chapters = list(dict.fromkeys(
            q['chapter'] for q in subq
            if q.get('chapter') and q['chapter'] != 'Chưa xác định'
        ))
        subjects.append({
            'id':       d.name,
            'name':     name,
            'code':     code,
            'icon':     icon,
            'chapters': chapters,
            'count':    len(subq),
            'sources':  [str(f.relative_to(ROOT).as_posix()) for f in files],
        })

    # Build report of unverified
    report = [
        {'id': q['id'], 'subject': q['subject'],
         'chapter': q['chapter'], 'question': q['q'], 'source': q['source']}
        for q in questions
        if q.get('verification', {}).get('status') == 'UNVERIFIED'
    ]

    data = {
        'version': DATA_VERSION,
        'subjects': subjects,
        'questions': questions,
        'verification': {
            'total':      len(questions),
            'verified':   sum(q.get('verified', False) for q in questions),
            'manual':     sum(q.get('verification', {}).get('status') == 'MANUAL' for q in questions),
            'self_key':   sum(q.get('verification', {}).get('method') == 'self_contained_key' for q in questions),
            'unverified': len(report),
        },
    }

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    REPORT.write_text(json.dumps(
        {'count': len(report), 'questions': report},
        ensure_ascii=False, indent=2), encoding='utf-8')

    v = data['verification']
    print(f'✓ Built {len(subjects)} môn / {len(questions)} câu '
          f'| {v["verified"]} có ĐA ({v["manual"]} thủ công, {v["self_key"]} từ file) '
          f'| {v["unverified"]} chưa có → {OUT}')


def fallback_parse(path):
    """Minimal fallback parser if parser.py missing."""
    import re
    ext = path.suffix.lower()
    if ext == '.pdf':
        from pypdf import PdfReader
        text = '\n'.join(p.extract_text() or '' for p in PdfReader(str(path)).pages)
    elif ext == '.docx':
        from docx import Document
        text = '\n'.join(p.text for p in Document(str(path)).paragraphs)
    else:
        text = path.read_text(encoding='utf-8', errors='ignore')

    qpat = re.compile(r'(?ims)^\s*[Cc]âu\s*(\d+)\s*[:\.]?\s*(.*?)(?=^\s*[Cc]âu\s*\d+\s*[:\.]?|\Z)')
    opat = re.compile(r'(?ims)^\s*([A-Da-d])\s*[\.)\:]\s*(.+?)(?=^\s*[A-Da-d]\s*[\.)\:]\s*|\Z)')
    out = []
    for m in qpat.finditer(text):
        opts = opat.findall(m.group(2))
        if not opts:
            continue
        first = re.search(r'(?im)^\s*[A-Da-d]\s*[\.)\:]', m.group(2))
        q = re.sub(r'\s+', ' ', m.group(2)[:first.start()] if first else m.group(2)).strip()
        out.append({
            'id': f'{path.stem}-{m.group(1)}',
            'q': q,
            'opts': [re.sub(r'\s+', ' ', v).strip() for _, v in opts],
            'answer': None, 'chapter': 'Chưa xác định',
            'type': 'Trắc nghiệm', 'level': None,
            'verified': False, 'confidence': 0,
            'verification': {'status': 'UNVERIFIED', 'confidence': 0, 'sources': [], 'method': None},
        })
    return out


if __name__ == '__main__':
    main()
