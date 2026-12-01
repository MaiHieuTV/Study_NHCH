import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
OUT = ROOT / 'assets' / 'generated-data.json'
REPORT = ROOT / 'assets' / 'unverified-report.json'
SUPPORTED = {'.pdf', '.docx', '.txt', '.md', '.json', '.csv'}
NAME_MAP = {
    'triet':'Triết học Mác-Lênin', 'triet-hoc':'Triết học Mác-Lênin', 'triet-hoc-mac-lenin':'Triết học Mác-Lênin',
    'vat-ly':'Vật lý', 'ly':'Vật lý', 'physics':'Vật lý',
    'tieng-trung':'Tiếng Trung', 'trung':'Tiếng Trung', 'chinese':'Tiếng Trung',
    'nls':'Năng lực số và ứng dụng trí tuệ nhân tạo'
}
CODE_MAP = {'triet':'TRIẾT','triet-hoc':'TRIẾT','triet-hoc-mac-lenin':'TRIẾT','vat-ly':'LÝ','ly':'LÝ','physics':'LÝ','tieng-trung':'中文','trung':'中文','chinese':'中文','nls':'NLS'}
ICON_MAP = {'vat-ly':'V','ly':'V','physics':'V','tieng-trung':'中','trung':'中','chinese':'中','triet':'T','triet-hoc':'T','triet-hoc-mac-lenin':'T','nls':'N'}


def read_text(path):
    ext = path.suffix.lower()
    if ext == '.pdf':
        from pypdf import PdfReader
        return '\n'.join(p.extract_text() or '' for p in PdfReader(str(path)).pages)
    if ext == '.docx':
        from docx import Document
        d = Document(str(path))
        return '\n'.join(p.text for p in d.paragraphs)
    return path.read_text(encoding='utf-8', errors='ignore')


def parse_questions(text, source):
    qpat = re.compile(r'(?ims)^\s*Câu\s*(\d+)\s*[:\.]?\s*(.*?)(?=^\s*Câu\s*\d+\s*[:\.]?|\Z)')
    opat = re.compile(r'(?ims)^\s*([A-H])\s*[\.\):]\s*(.+?)(?=^\s*[A-H]\s*[\.\):]\s*|\Z)')
    chapter_re = re.compile(r'(?im)^\s*(CHƯƠNG\s+\d+\s*\.\s*.+?)\s*$')
    chapters = [(m.start(), re.sub(r'\s+', ' ', m.group(1)).strip()) for m in chapter_re.finditer(text)]
    out = []
    for m in qpat.finditer(text):
        block = re.sub(r'\s+', ' ', m.group(2)).strip()
        opts = [(k.lower(), v.strip()) for k, v in opat.findall(m.group(2))]
        if not opts:
            continue
        first = re.search(r'(?im)^\s*[A-H]\s*[\.\):]\s*', m.group(2))
        q = re.sub(r'\s+', ' ', m.group(2)[:first.start()] if first else m.group(2)).strip()
        chap = 'Chưa xác định'
        for pos, title in chapters:
            if pos < m.start(): chap = title
            else: break
        out.append({
            'id': f'{source.stem}-{m.group(1)}', 'q': q, 'opts': [v for _, v in opts],
            'answer': None, 'chapter': chap, 'type': 'Trắc nghiệm', 'level': None,
            'verified': False, 'confidence': 0, 'verification': {
                'status': 'UNVERIFIED', 'confidence': 0, 'sources': [], 'method': None
            }, 'source': str(source.as_posix())
        })
    return out


def subject_name(slug):
    return NAME_MAP.get(slug.lower(), re.sub(r'[-_]+', ' ', slug).strip().title())


def load_meta(d, slug):
    meta = d / 'subject.json'
    if meta.exists():
        try:
            x = json.loads(meta.read_text(encoding='utf-8'))
            return x.get('name') or subject_name(slug), x.get('code') or CODE_MAP.get(slug.lower(), slug.upper()), x.get('icon') or ICON_MAP.get(slug.lower(), 'S')
        except Exception:
            pass
    return subject_name(slug), CODE_MAP.get(slug.lower(), slug.upper()), ICON_MAP.get(slug.lower(), 'S')


def load_manual_answers():
    path = ROOT / 'answers' / 'manual-answers.json'
    if not path.exists(): return {}
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if isinstance(data, dict) and 'answers' in data: data = data['answers']
        return {str(k): str(v).strip().lower() for k, v in data.items() if str(v).strip().lower() in 'abcdefgh'}
    except Exception as e:
        print(f'WARN {path}: {e}', file=sys.stderr)
        return {}


def load_online_answers():
    path = ROOT / 'answers' / 'online-answers.json'
    if not path.exists(): return {}
    try: return json.loads(path.read_text(encoding='utf-8')).get('answers', {})
    except Exception as e:
        print(f'WARN {path}: {e}', file=sys.stderr); return {}

def apply_online_answers(questions, online):
    for q in questions:
        item = online.get(q['id'])
        if not item: continue
        if item.get('question') and re.sub(r'\s+', ' ', item['question']).strip().casefold() != re.sub(r'\s+', ' ', q.get('q','')).strip().casefold(): continue
        a = str(item.get('answer', '')).lower()
        if a in [chr(97+i) for i in range(len(q['opts']))]:
            q['answer'] = a; q['verified'] = True; q['confidence'] = float(item.get('confidence', 0.85))
            q['verification'] = {'status':'VERIFIED', 'confidence':q['confidence'], 'sources':item.get('sources', []), 'method':item.get('method', 'web_explicit_key')}

def apply_manual_answers(questions, manual):
    for q in questions:
        a = manual.get(q['id'])
        if a:
            idx = ord(a) - ord('a')
            if idx < len(q['opts']):
                q['answer'] = a
                q['verified'] = False
                q['confidence'] = 0
                q['verification'] = {
                    'status': 'MANUAL', 'confidence': 0, 'sources': ['answers/manual-answers.json'],
                    'method': 'manual'
                }


def main():
    subjects, questions = [], []
    manual = load_manual_answers()
    online = load_online_answers()
    sroot = ROOT / 'subjects'
    dirs = sorted([p for p in sroot.iterdir() if p.is_dir()] if sroot.exists() else [])
    for d in dirs:
        # Support both compact layout (subjects/<subject>/*.pdf) and legacy layout
        # (subjects/<subject>/sources/*.pdf). Either way, only actual source files count.
        roots = [d]
        src = d / 'sources'
        if src.exists(): roots = [src]
        files = sorted({p for root in roots for p in root.rglob('*') if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith('.')})
        if not files: continue
        name, code, icon = load_meta(d, d.name)
        subq = []
        for f in files:
            try: subq.extend(parse_questions(read_text(f), f.relative_to(ROOT)))
            except Exception as e: print(f'WARN {f}: {e}', file=sys.stderr)
        apply_online_answers(subq, online)
        apply_manual_answers(subq, manual)
        for q in subq: q['subject'] = d.name; questions.append(q)
        chapters = []
        for q in subq:
            if q['chapter'] != 'Chưa xác định' and q['chapter'] not in chapters: chapters.append(q['chapter'])
        subjects.append({'id': d.name, 'name': name, 'code': code, 'icon': icon, 'chapters': chapters,
                         'count': len(subq), 'sources': [str(f.relative_to(ROOT).as_posix()) for f in files]})
    report = []
    for q in questions:
        if q.get('verification', {}).get('status') == 'UNVERIFIED':
            report.append({'id': q['id'], 'subject': q['subject'], 'chapter': q['chapter'], 'question': q['q'], 'source': q['source']})
    data = {'version': 3, 'subjects': subjects, 'questions': questions,
            'verification': {'total': len(questions), 'verified': sum(q.get('verified', False) for q in questions),
                             'manual': sum(q.get('verification', {}).get('status') == 'MANUAL' for q in questions),
                             'unverified': len(report)}}
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    REPORT.write_text(json.dumps({'count': len(report), 'questions': report}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Built {len(subjects)} subjects / {len(questions)} questions / {len(report)} unverified -> {OUT}')

if __name__ == '__main__': main()
