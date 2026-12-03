"""Best-effort public-web answer lookup. Only accepts explicit answer statements
on pages that also contain a close match to the question text. Uncertain cases stay UNVERIFIED.
"""
import json, re, sys, time, random
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(sys.argv[1]) if len(sys.argv) > 1 else Path('.')
BANK = ROOT / 'assets/generated-data.json'
OUT = ROOT / 'answers/online-answers.json'

STOP = set('câu hỏi nào là của và các những trong trên dưới được một một số với theo từ để khi thì là'.split())

def norm(s):
    s = re.sub(r'[^\w\s]', ' ', (s or '').lower())
    return [x for x in s.split() if len(x) > 2 and x not in STOP]

def overlap(question, body):
    a, b = set(norm(question)), set(norm(body))
    return len(a & b) / max(1, len(a))

def extract_explicit(text, number):
    patterns = [
        r'(?:đáp\s*án\s*(?:đúng)?|đáp\s*án\s*là|correct\s*answer|answer\s*key)\s*[:：\-]?\s*\(?([A-H])\)?\b',
        rf'(?:câu|question)\s*0*{number}\s*[\.)\:\-]+\s*\(?([A-H])\)?\b',
    ]
    found = []
    for pat in patterns:
        found += [m.group(1).lower() for m in re.finditer(pat, text or '', re.I)]
    found = list(dict.fromkeys(found))
    return found[0] if len(found) == 1 else None

def main():
    target_qid = sys.argv[2] if len(sys.argv) > 2 and sys.argv[2] else ''
    target_subject = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else ''
    if not BANK.exists():
        return
    data = json.loads(BANK.read_text(encoding='utf-8'))
    try:
        from ddgs import DDGS
        import requests
        from bs4 import BeautifulSoup
    except Exception as e:
        print('Online lookup unavailable:', e)
        return

    cache = {}
    try:
        if OUT.exists():
            cache = json.loads(OUT.read_text(encoding='utf-8')).get('answers', {})
    except Exception:
        pass

    found = 0
    questions_to_search = [
        q for q in data.get('questions', [])
        if (not target_qid or q.get('id') == target_qid)
        and (not target_subject or q.get('subject') == target_subject)
        and not q.get('answer')
        and q.get('verification', {}).get('status') == 'UNVERIFIED'
        and q['id'] not in cache
        and len(q.get('q', '').strip()) >= 15
    ]

    print(f'Searching {len(questions_to_search)} unverified questions…')

    with DDGS() as ddgs:
        for q in questions_to_search:
            question = q.get('q', '').strip()
            number_match = re.search(r'-(\d+)$', q['id'])
            number = number_match.group(1) if number_match else ''
            queries = [
                f'"{question[:180]}" đáp án',
                f'"{question[:180]}" "correct answer"'
            ]
            candidates = []
            for query in queries:
                try:
                    candidates.extend(list(ddgs.text(query, max_results=5)))
                except Exception as e:
                    print('search warning:', e)
                    continue

            seen_urls = set()
            for item in candidates:
                url = item.get('href') or item.get('url')
                if not url or url in seen_urls:
                    continue
                seen_urls.add(url)
                body = (item.get('body') or '') + ' ' + (item.get('title') or '')
                try:
                    r = requests.get(url, timeout=8, headers={
                        'User-Agent': 'Mozilla/5.0 StudyHubAnswerResearch/1.0'
                    })
                    if r.ok and 'text/html' in r.headers.get('content-type', ''):
                        body += ' ' + BeautifulSoup(r.text, 'html.parser').get_text(' ', strip=True)[:150000]
                except Exception:
                    pass

                score = overlap(question, body)
                if score < 0.72:
                    continue
                ans = extract_explicit(body, number)
                if not ans:
                    continue
                letters = [chr(97 + i) for i in range(len(q.get('opts', [])))]
                if ans not in letters:
                    continue

                cache[q['id']] = {
                    'answer': ans,
                    'question': question,
                    'status': 'VERIFIED',
                    'confidence': 0.85,
                    'sources': [url],
                    'method': 'web_explicit_key',
                    'match_score': round(score, 3)
                }
                found += 1
                break

            # Randomized delay to avoid rate limiting / fingerprinting
            time.sleep(random.uniform(0.5, 1.5))

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({'answers': cache}, ensure_ascii=False, indent=2), encoding='utf-8')
    print(f'Online lookup added {found} explicit answer matches; total cached {len(cache)}')

if __name__ == '__main__':
    main()
