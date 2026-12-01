"""
Multi-format NHCH parser với tự động nhận diện đáp án.

Thứ tự ưu tiên nhận diện đáp án (cao → thấp):
  1. Đáp án inline bold/màu trong file Word (.docx)
  2. Bảng đáp án cuối file (dạng "1. C  2. A  3. B …")
  3. Section đáp án riêng (dạng "Câu 1: C")
  4. Đáp án đánh dấu (*) trong text
  5. Không tìm thấy → UNVERIFIED
"""

import re
import sys
from pathlib import Path


# ─────────────────────────── text extraction ───────────────────────────

def read_text_plain(path: Path) -> str:
    """Đọc file thành plain text. Fallback chung."""
    ext = path.suffix.lower()
    if ext == '.pdf':
        from pypdf import PdfReader
        return '\n'.join(p.extract_text() or '' for p in PdfReader(str(path)).pages)
    if ext in ('.txt', '.md', '.csv'):
        return path.read_text(encoding='utf-8', errors='ignore')
    if ext == '.json':
        import json
        raw = json.loads(path.read_text(encoding='utf-8'))
        # Nếu là list câu hỏi dạng JSON thì xử lý riêng
        return ''
    return ''


def read_docx_rich(path: Path):
    """
    Đọc .docx và trả về:
      - text: plain text toàn bộ
      - bold_spans: list[(text, is_bold)] theo đoạn
      - tables: list[list[list[str]]] - [table][row][cell]
    """
    from docx import Document
    doc = Document(str(path))
    paragraphs_rich = []  # list of (full_text, list_of_(run_text, is_bold, color))
    for para in doc.paragraphs:
        runs = []
        for run in para.runs:
            color = None
            if run.font.color and run.font.color.type is not None:
                try:
                    rgb = run.font.color.rgb
                    color = str(rgb) if rgb else None
                except Exception:
                    pass
            runs.append((run.text, bool(run.bold), color))
        paragraphs_rich.append((para.text, runs))

    full_text = '\n'.join(p for p, _ in paragraphs_rich)

    tables = []
    for tbl in doc.tables:
        table_data = []
        for row in tbl.rows:
            row_data = [cell.text.strip() for cell in row.cells]
            table_data.append(row_data)
        tables.append(table_data)

    return full_text, paragraphs_rich, tables


def read_json_questions(path: Path) -> list:
    """
    Đọc file JSON theo chuẩn:
    [{"q": "...", "opts": ["A","B","C","D"], "answer": "a"}, ...]
    hoặc {"questions": [...]}
    """
    import json
    raw = json.loads(path.read_text(encoding='utf-8'))
    if isinstance(raw, list):
        return raw
    if isinstance(raw, dict):
        return raw.get('questions', raw.get('items', []))
    return []


# ─────────────────────────── answer key extraction ───────────────────────────

# Dạng 1: "1. C  2. A  3. B" hoặc "1 - C  2 - A"
_KEY_INLINE = re.compile(
    r'(?:câu\s*)?(\d{1,3})\s*[:\.\-\s]\s*([A-Da-d])\b',
    re.I
)

# Dạng 2: Section đáp án
_KEY_SECTION = re.compile(
    r'(?:đáp\s*án|answer\s*key|bảng\s*đáp\s*án|key\s*answer)',
    re.I
)

# Dạng 3: Đáp án đánh dấu * hoặc [] trong text
_MARKED_OPT = re.compile(r'^\s*[\*\[\(]\s*([A-Da-d])\s*[\*\]\)]?\s*[\.\):]', re.M)


def extract_answer_key_from_text(text: str) -> dict:
    """
    Tìm bảng đáp án trong text thuần.
    Trả về {question_number_str: letter} ví dụ {'1': 'c', '2': 'a'}
    """
    answers = {}

    # Tìm section đáp án
    sec_match = _KEY_SECTION.search(text)
    search_zone = text[sec_match.start():] if sec_match else text

    # Tìm pattern "N. X" hoặc "N - X" hoặc "Câu N: X"
    for m in _KEY_INLINE.finditer(search_zone):
        num = m.group(1)
        letter = m.group(2).lower()
        # Chỉ chấp nhận nếu chưa có, để lấy lần đầu tiên (thường là đúng)
        if num not in answers:
            answers[num] = letter

    return answers


def extract_answer_key_from_table(tables: list) -> dict:
    """
    Tìm đáp án trong bảng Word. Hỗ trợ:
    - Bảng 2 cột: [Câu, Đáp án]
    - Bảng N cột xen kẽ: [1, A, 2, B, 3, C ...]
    """
    answers = {}
    for table in tables:
        # Kiểm tra header
        if not table:
            continue
        header = [c.lower() for c in table[0]]
        has_header = any('câu' in h or 'question' in h or 'đáp' in h or 'answer' in h for h in header)

        for row in (table[1:] if has_header else table):
            # Dạng 2 cột: [số câu, đáp án]
            if len(row) == 2:
                num = re.search(r'\d+', row[0])
                ans = re.match(r'^\s*([A-Da-d])\s*$', row[1])
                if num and ans:
                    answers[num.group()] = ans.group(1).lower()
                continue

            # Dạng N cột xen kẽ: 1 A 2 B 3 C
            flat = row
            i = 0
            while i + 1 < len(flat):
                num = re.search(r'^\s*(\d{1,3})\s*$', flat[i])
                ans = re.match(r'^\s*([A-Da-d])\s*$', flat[i + 1])
                if num and ans:
                    answers[num.group(1)] = ans.group(1).lower()
                    i += 2
                else:
                    i += 1

    return answers


def extract_bold_answers_from_docx(paragraphs_rich: list, questions: list) -> dict:
    """
    Với file Word: đáp án đúng thường được in đậm hoặc màu khác.
    Heuristic: trong block options của mỗi câu, nếu đúng 1 option có run bold/màu
    thì coi đó là đáp án.

    questions: list câu đã parse (cần có vị trí dòng)
    paragraphs_rich: [(para_text, [(run_text, is_bold, color), ...])]
    """
    # Ghép toàn bộ paragraphs thành indexed list để tra cứu
    # Mỗi para là 1 phần tử
    answers = {}

    # Với mỗi câu hỏi, tìm các dòng option trong paragraphs_rich
    opt_pat = re.compile(r'^\s*[A-Da-d]\s*[\.\):\s]')

    # Đánh index para theo text để match
    para_index = [(i, t, runs) for i, (t, runs) in enumerate(paragraphs_rich)]

    q_number_map = {str(q['_num']): q for q in questions if '_num' in q}

    # Strategy: quét toàn bộ para, nếu para là option (match opt_pat)
    # và có run bold → coi đây là đáp án
    # Map ngược: tìm câu hỏi gần nhất phía trước

    current_q_num = None
    opts_in_current_q = []  # list of (letter, is_bold, para_text)

    for i, para_text, runs in para_index:
        # Kiểm tra có phải header câu hỏi không
        q_match = re.match(r'^\s*[Cc]âu\s*(\d+)\s*[:\.]', para_text)
        if q_match:
            # Lưu kết quả câu trước
            if current_q_num and opts_in_current_q:
                bold_opts = [l for l, bold, _ in opts_in_current_q if bold]
                if len(bold_opts) == 1:
                    answers[current_q_num] = bold_opts[0]
            current_q_num = q_match.group(1)
            opts_in_current_q = []
            continue

        # Kiểm tra có phải option không
        opt_match = opt_pat.match(para_text)
        if opt_match and current_q_num:
            letter_match = re.match(r'^\s*([A-Da-d])', para_text)
            if letter_match:
                letter = letter_match.group(1).lower()
                # Kiểm tra bold trong runs
                is_bold = any(bold for _, bold, _ in runs if bold)
                # Kiểm tra màu highlight (không phải màu đen/None)
                has_color = any(
                    color and color not in ('000000', '000000',)
                    for _, _, color in runs
                    if color
                )
                opts_in_current_q.append((letter, is_bold or has_color, para_text))

    # Lưu câu cuối
    if current_q_num and opts_in_current_q:
        bold_opts = [l for l, bold, _ in opts_in_current_q if bold]
        if len(bold_opts) == 1:
            answers[current_q_num] = bold_opts[0]

    return answers


# ─────────────────────────── question parser ───────────────────────────

# Format câu hỏi
_Q_PAT = re.compile(
    r'(?ims)^\s*[Cc]âu\s*(\d+)\s*[:\.]?\s*(.*?)(?=^\s*[Cc]âu\s*\d+\s*[:\.]?|\Z)'
)

# Format option: hỗ trợ cả a. b. c. d. và A. B. C. D. và A) a) [A] (a)
_OPT_PAT = re.compile(
    r'(?ims)^\s*([A-Da-d])\s*[\.\)\:\-]\s*(.+?)(?=^\s*[A-Da-d]\s*[\.\)\:\-]\s*|\Z)'
)

# Chương
_CHAPTER_PAT = re.compile(
    r'(?im)^\s*((?:CHƯƠNG|PHẦN|PHẦN|MODULE|TOPIC)\s+[\dIVX]+[\s\.\:\-]+.+?)\s*$'
)


def parse_questions_from_text(text: str, source_stem: str) -> list:
    """
    Parse câu hỏi từ text. Trả về list dict câu hỏi (chưa có answer).
    """
    chapters = [(m.start(), re.sub(r'\s+', ' ', m.group(1)).strip())
                for m in _CHAPTER_PAT.finditer(text)]

    questions = []
    for m in _Q_PAT.finditer(text):
        block = m.group(2)
        opts = _OPT_PAT.findall(block)
        if not opts:
            continue

        first_opt = re.search(r'(?im)^\s*[A-Da-d]\s*[\.\)\:\-]\s*', block)
        q_text = re.sub(r'\s+', ' ', block[:first_opt.start()] if first_opt else block).strip()
        # Bỏ các dòng "Trang N" ở cuối
        q_text = re.sub(r'\s*Trang\s+\d+\s*$', '', q_text, flags=re.I).strip()

        # Xác định chương
        chapter = 'Chưa xác định'
        for pos, title in chapters:
            if pos < m.start():
                chapter = title
            else:
                break

        num = m.group(1)
        q_opts = [re.sub(r'\s+', ' ', v).strip().split('\nTrang')[0].strip()
                  for _, v in opts]

        questions.append({
            'id': f'{source_stem}-{num}',
            '_num': num,
            'q': q_text,
            'opts': q_opts,
            'answer': None,
            'chapter': chapter,
            'type': 'Trắc nghiệm',
            'level': None,
            'verified': False,
            'confidence': 0,
            'verification': {
                'status': 'UNVERIFIED',
                'confidence': 0,
                'sources': [],
                'method': None,
            },
        })

    return questions


def parse_json_questions(path: Path) -> list:
    """Parse file JSON đã có cấu trúc câu hỏi."""
    items = read_json_questions(path)
    out = []
    for i, item in enumerate(items, 1):
        q = str(item.get('q', item.get('question', ''))).strip()
        opts_raw = item.get('opts', item.get('options', item.get('answers', [])))
        opts = [str(o).strip() for o in opts_raw]
        answer = str(item.get('answer', '')).strip().lower() or None
        if answer and answer not in 'abcdefgh':
            answer = None
        out.append({
            'id': item.get('id', f'{path.stem}-{i}'),
            '_num': str(i),
            'q': q,
            'opts': opts,
            'answer': answer,
            'chapter': str(item.get('chapter', 'Chưa xác định')),
            'type': str(item.get('type', 'Trắc nghiệm')),
            'level': item.get('level'),
            'verified': bool(answer),
            'confidence': 1.0 if answer else 0,
            'verification': {
                'status': 'MANUAL' if answer else 'UNVERIFIED',
                'confidence': 1.0 if answer else 0,
                'sources': [str(path)],
                'method': 'json_embedded' if answer else None,
            },
        })
    return out


def parse_xlsx(path: Path) -> list:
    """Read a simple question-bank workbook."""
    import openpyxl
    wb = openpyxl.load_workbook(path, read_only=True, data_only=True)
    ws = wb.active
    rows = list(ws.iter_rows(values_only=True))
    if not rows:
        return []
    headers = [str(x or '').strip().lower() for x in rows[0]]
    def idx(*names):
        for n in names:
            if n in headers: return headers.index(n)
        return None
    qi = idx('question','q','câu hỏi','cau hoi')
    ai = [idx('a'),idx('b'),idx('c'),idx('d')]
    oi = idx('options','opts','phương án')
    ansi = idx('answer','đáp án','dap an','correct')
    chi = idx('chapter','chương','chuong')
    ti = idx('type','dạng bài','dang bai')
    li = idx('level','mức','muc','difficulty')
    if qi is None:
        raise ValueError('XLSX thiếu cột question/q/câu hỏi')
    out=[]
    for rno,row in enumerate(rows[1:],2):
        q=str(row[qi] or '').strip()
        if not q: continue
        if oi is not None and row[oi]:
            opts=[x.strip() for x in re.split(r'\s*\|\s*',str(row[oi])) if x.strip()]
        else:
            opts=[str(row[i]).strip() for i in ai if i is not None and row[i] is not None and str(row[i]).strip()]
        raw=str(row[ansi] or '').strip().lower() if ansi is not None else ''
        answer=raw if len(raw)==1 and raw in 'abcdefgh' else (chr(96+int(raw)) if raw.isdigit() and 1<=int(raw)<=len(opts) else None)
        out.append({
            'id': f'{path.stem}-{rno}', '_num': str(rno), 'q': q, 'opts': opts,
            'answer': answer, 'chapter': str(row[chi] or 'Chưa xác định').strip() if chi is not None else 'Chưa xác định',
            'type': str(row[ti] or 'Trắc nghiệm').strip() if ti is not None else 'Trắc nghiệm',
            'level': row[li] if li is not None else None, 'verified': bool(answer),
            'confidence': 1.0 if answer else 0,
            'verification': {'status':'self_contained_key' if answer else 'UNVERIFIED',
                             'confidence':1.0 if answer else 0,'sources':[str(path)],
                             'method':'xlsx_embedded' if answer else None}
        })
    return out

# ─────────────────────────── main entry ───────────────────────────

def parse_file(path: Path) -> list:
    """
    Parse một file và trả về list câu hỏi đã cố gắng nhận diện đáp án.
    """
    ext = path.suffix.lower()
    source_stem = path.stem

    # ── XLSX ──
    if ext == '.xlsx':
        return parse_xlsx(path)

    # ── JSON: xử lý riêng ──
    if ext == '.json':
        return parse_json_questions(path)

    questions = []
    answer_key = {}  # {question_number_str: letter}

    # ── DOCX: đọc rich để detect bold answer ──
    if ext == '.docx':
        full_text, paragraphs_rich, tables = read_docx_rich(path)

        # Parse câu hỏi từ text
        questions = parse_questions_from_text(full_text, source_stem)

        # Lớp 1: Tìm đáp án bold trong Word
        bold_ans = extract_bold_answers_from_docx(paragraphs_rich, questions)
        if bold_ans:
            print(f'  [DOCX bold] Tìm thấy {len(bold_ans)} đáp án từ định dạng bold/màu', file=sys.stderr)
            answer_key.update(bold_ans)

        # Lớp 2: Tìm bảng đáp án
        table_ans = extract_answer_key_from_table(tables)
        if table_ans:
            print(f'  [DOCX table] Tìm thấy {len(table_ans)} đáp án từ bảng', file=sys.stderr)
            for k, v in table_ans.items():
                if k not in answer_key:
                    answer_key[k] = v

        # Lớp 3: Tìm section đáp án trong text
        text_ans = extract_answer_key_from_text(full_text)
        if text_ans:
            print(f'  [DOCX text] Tìm thấy {len(text_ans)} đáp án từ text section', file=sys.stderr)
            for k, v in text_ans.items():
                if k not in answer_key:
                    answer_key[k] = v

    # ── PDF / TXT / MD ──
    else:
        full_text = read_text_plain(path)
        questions = parse_questions_from_text(full_text, source_stem)

        # Tìm section đáp án trong text
        text_ans = extract_answer_key_from_text(full_text)
        if text_ans:
            print(f'  [PDF text] Tìm thấy {len(text_ans)} đáp án từ text section', file=sys.stderr)
            answer_key.update(text_ans)

    # ── Áp dụng answer_key vào câu hỏi ──
    applied = 0
    for q in questions:
        num = q.get('_num', '')
        if num in answer_key:
            letter = answer_key[num]
            # Validate: letter phải nằm trong range options
            idx = ord(letter) - ord('a')
            if 0 <= idx < len(q['opts']):
                q['answer'] = letter
                q['verified'] = True
                q['confidence'] = 0.95
                q['verification'] = {
                    'status': 'VERIFIED',
                    'confidence': 0.95,
                    'sources': [str(path)],
                    'method': 'self_contained_key',
                }
                applied += 1

    if applied:
        print(f'  [Auto-key] Áp dụng {applied}/{len(questions)} đáp án tìm được trong file', file=sys.stderr)

    # Xóa field tạm
    for q in questions:
        q.pop('_num', None)

    return questions
