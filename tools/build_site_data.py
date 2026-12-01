"""
Build generated-data.json từ tất cả file trong subjects/*/sources/
Tích hợp parser.py mới hỗ trợ auto-detect đáp án từ file nguồn.
"""
import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
OUT  = ROOT / 'assets' / 'generated-data.json'
REPORT = ROOT / 'assets' / 'unverified-report.json'
SUPPORTED = {'.pdf', '.docx', '.txt', '.md', '.json', '.csv', '.xlsx'}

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
        q['verified'] = True          # manual means admin confirmed it
        q['confidence'] = 1.0
        q['verification'] = {
            'status': 'MANUAL',
            'confidence': 1.0,
            'sources': ['answers/manual-answers.json'],
            'method': 'manual',
        }


def main():
    # Import parser after setting up path
    sys.path.insert(0, str(ROOT / 'tools'))
    try:
        from parser import parse_file
        use_rich_parser = True
    except Exception as e:
        print(f'WARN: parser.py not found, using fallback: {e}', file=sys.stderr)
        use_rich_parser = False

    subjects, questions = [], []
    parse_errors = []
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
                    parsed = parse_file(f)
                else:
                    parsed = fallback_parse(f)

                # Tag with subject and source
                for q in parsed:
                    q['subject'] = d.name
                    q.setdefault('source', str(f.relative_to(ROOT).as_posix()))
                subq.extend(parsed)
            except Exception as e:
                msg = str(e)
                parse_errors.append({'subject': d.name, 'source': str(f.relative_to(ROOT).as_posix()), 'error': msg})
                print(f'  ERROR {f}: {msg}', file=sys.stderr)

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

    # Create a subject-local queue containing ONLY questions that still need an answer.
    for d in dirs:
        sid = d.name
        missing = [x for x in report if x['subject'] == sid]
        (d / 'missing-answers.json').write_text(
            json.dumps({
                'subject': sid,
                'count': len(missing),
                'status': 'NEEDS_MANUAL_INPUT' if missing else 'COMPLETE',
                'questions': missing
            }, ensure_ascii=False, indent=2),
            encoding='utf-8'
        )

    # Duplicate detection: same normalized question text inside the same subject.
    seen = {}
    duplicates = []
    for q in questions:
        key = re.sub(r'\\s+', ' ', q.get('q','')).strip().casefold()
        if not key:
            continue
        prev = seen.get(q['subject']+'|'+key)
        if prev:
            duplicates.append({'subject':q['subject'],'question':q['q'],'ids':[prev,q['id']]})
        else:
            seen[q['subject']+'|'+key]=q['id']

    (ROOT / 'assets' / 'parse-errors.json').write_text(
        json.dumps({'count':len(parse_errors),'errors':parse_errors,
                    'duplicates':duplicates,'duplicate_count':len(duplicates)},
                   ensure_ascii=False, indent=2), encoding='utf-8')

    data = {
        'version': 4,
        'subjects': subjects,
        'questions': questions,
        'validation': {
            'parse_errors': len(parse_errors),
            'duplicates': len(duplicates),
            'missing_answer_files': [str((d / 'missing-answers.json').relative_to(ROOT).as_posix()) for d in dirs],
        },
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
    REPORT.write_text(json.dumps({'count': len(report), 'questions': report}, ensure_ascii=False, indent=2), encoding='utf-8')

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
    opat = re.compile(r'(?ims)^\s*([A-Da-d])\s*[\.\)\:]\s*(.+?)(?=^\s*[A-Da-d]\s*[\.\)\:]\s*|\Z)')
    out = []
    for m in qpat.finditer(text):
        opts = opat.findall(m.group(2))
        if not opts:
            continue
        first = re.search(r'(?im)^\s*[A-Da-d]\s*[\.\)\:]', m.group(2))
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
