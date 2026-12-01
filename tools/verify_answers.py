"""Conservative answer verifier.
Manual answers are stored in answers/manual-answers.json and are labelled MANUAL,
not VERIFIED, because they were entered by a human and have no independent evidence.
"""
import json, sys
from pathlib import Path


def verify(bank):
    p = Path(bank)
    data = json.loads(p.read_text(encoding='utf-8'))
    for q in data.get('questions', []):
        v = q.setdefault('verification', {'status': 'UNVERIFIED', 'confidence': 0, 'sources': [], 'method': None})
        if q.get('answer') and v.get('status') not in {'VERIFIED', 'MANUAL'}:
            v['status'] = 'MANUAL'
            v['method'] = 'manual'
            v['sources'] = ['answers/manual-answers.json']
    p.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding='utf-8')
    print('verified', sum(q.get('verification', {}).get('status') == 'VERIFIED' for q in data.get('questions', [])), '/', len(data.get('questions', [])))

if __name__ == '__main__': verify(sys.argv[1])
