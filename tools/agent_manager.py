"""Manager Agent: merge worker results and enforce subject overwrite rules."""
from pathlib import Path
import json,sys

def main(root,subject,overwrite=False):
    root=Path(root); worker=json.loads((root/'assets/agent-worker.json').read_text(encoding='utf-8'))
    subjects=root/'subjects'; subjects.mkdir(exist_ok=True); s=subjects/subject; s.mkdir(exist_ok=True)
    meta=s/'subject.json'
    if not meta.exists(): meta.write_text(json.dumps({'name':subject,'code':subject.upper()[:6],'type':'auto'},ensure_ascii=False,indent=2),encoding='utf-8')
    qs=worker['questions']
    # Apply configured/manual answers if present.
    manual_path=root/'answers'/'manual-answers.json'; manual={}
    if manual_path.exists():
        raw=json.loads(manual_path.read_text(encoding='utf-8')); manual=raw.get('answers',raw) if isinstance(raw,dict) else {}
    for q in qs:
        a=str(manual.get(q['id'],'')).lower()[:1]
        if a in 'abcd':
            q['answer']=a;q['verified']=True;q['confidence']=1.0;q['verification']={'status':'MANUAL','confidence':1.0,'sources':['answers/manual-answers.json'],'method':'manual'}
    qout=s/'questions.json'; qout.write_text(json.dumps({'version':6,'subject':subject,'questions':qs},ensure_ascii=False,indent=2),encoding='utf-8')
    missing=[q for q in qs if not q.get('answer') or not q.get('verified')]
    (s/'missing-answers.json').write_text(json.dumps({'subject':subject,'count':len(missing),'questions':missing},ensure_ascii=False,indent=2),encoding='utf-8')
    report={'subject':subject,'total':len(qs),'missing_answers':len(missing),'duplicates':len(worker.get('duplicates',[])),'errors':len(worker.get('errors',[])),'overwrite':bool(overwrite)}
    (root/'assets'/'agent-manager.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    return report
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else '.',sys.argv[2] if len(sys.argv)>2 else 'default',sys.argv[3].lower()=='true' if len(sys.argv)>3 else False)
