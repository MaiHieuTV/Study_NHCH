"""Worker Agent: parse sources and enrich question metadata."""
from pathlib import Path
import sys, json, re
sys.path.insert(0, str(Path(__file__).resolve().parent))
from common import now_log, write_json
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
sys.path.insert(0,str(ROOT/'tools'))
from parser import parse_file
SUPPORTED={'.pdf','.docx','.txt','.md','.json','.csv','.xlsx'}

def classify(q):
    # Prefer explicit source metadata. Otherwise conservative heuristics.
    t=(q.get('q') or '').lower()
    if q.get('level') in (1,2,3,'1','2','3'): level=int(q['level'])
    elif any(x in t for x in ['tính', 'calculate','bao nhiêu', 'phương trình','giá trị của','vận tốc','gia tốc']): level=3
    elif any(x in t for x in ['giải thích','vì sao','phân tích','so sánh','nhận xét']): level=2
    else: level=1
    typ=q.get('type')
    if typ not in ('Tính toán','Lý thuyết'): typ='Tính toán' if any(x in t for x in ['tính','phương trình','đạo hàm','tích phân','vận tốc','gia tốc','calculate']) else 'Lý thuyết'
    q['level']=level; q['type']=typ; q['classification_source']=q.get('classification_source','worker_heuristic')
    return q

def main():
    out=ROOT/'assets'/'agent-worker.json'; results=[]; errors=[]
    for src in (ROOT/'subjects').glob('*/sources'):
        for f in sorted(src.rglob('*')):
            if not f.is_file() or f.suffix.lower() not in SUPPORTED: continue
            sid=src.parent.name
            try:
                qs=parse_file(f)
                for q in qs:
                    q['subject']=sid; q.setdefault('source',str(f.relative_to(ROOT))); classify(q); results.append(q)
            except Exception as e:
                errors.append({'subject':sid,'source':str(f.relative_to(ROOT)),'error':str(e)})
    data={'agent':'worker','timestamp':now_log(),'count':len(results),'errors':errors,'questions':results}
    write_json(out,data)

if __name__=='__main__': main()
