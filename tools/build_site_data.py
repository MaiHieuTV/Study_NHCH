import json, re, sys
from pathlib import Path

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
OUT = ROOT / 'assets' / 'generated-data.json'
SUPPORTED = {'.pdf','.docx','.txt','.md','.json','.csv'}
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
    # The supplied PDF uses lowercase a/b/c/d and "Câu 1:"; be case-insensitive.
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
            if pos < m.start():
                chap = title
            else:
                break
        out.append({
            'id': f'{source.stem}-{m.group(1)}',
            'q': q,
            'opts': [v for _, v in opts],
            'answer': None,
            'chapter': chap,
            'type': 'Trắc nghiệm',
            'level': None,
            'verified': False,
            'confidence': 0,
            'source': str(source.as_posix())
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


def main():
    subjects, questions = [], []
    sroot = ROOT / 'subjects'
    dirs = sorted([p for p in sroot.iterdir() if p.is_dir()] if sroot.exists() else [])
    for d in dirs:
        src = d / 'sources'
        # Only real supported source files count. Placeholder files such as "temp" do not.
        files = sorted([p for p in src.rglob('*') if p.is_file() and p.suffix.lower() in SUPPORTED and not p.name.startswith('.')]) if src.exists() else []
        if not files:
            continue
        name, code, icon = load_meta(d, d.name)
        subq = []
        for f in files:
            try:
                subq.extend(parse_questions(read_text(f), f.relative_to(ROOT)))
            except Exception as e:
                print(f'WARN {f}: {e}', file=sys.stderr)
        for q in subq:
            q['subject'] = d.name
            questions.append(q)
        chapters = []
        for q in subq:
            if q['chapter'] != 'Chưa xác định' and q['chapter'] not in chapters:
                chapters.append(q['chapter'])
        subjects.append({
            'id': d.name, 'name': name, 'code': code, 'icon': icon,
            'chapters': chapters, 'count': len(subq),
            'sources': [str(f.relative_to(ROOT).as_posix()) for f in files]
        })
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'version': 2, 'subjects': subjects, 'questions': questions}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Built {len(subjects)} subjects / {len(questions)} questions -> {OUT}')

if __name__ == '__main__':
    main()
