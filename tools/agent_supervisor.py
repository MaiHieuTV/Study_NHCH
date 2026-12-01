"""Supervisor Agent: validate integrity and mark low-confidence answers UNSURE."""
from pathlib import Path
import json,sys,re

def main(root,subject):
    root=Path(root); s=root/'subjects'/subject; data=json.loads((s/'questions.json').read_text(encoding='utf-8'))
    errors=[]; seen={}; yellow=[]; missing=[]
    for q in data['questions']:
        if len(q.get('opts',[]))<4: errors.append({'id':q['id'],'reason':'Thiếu phương án','source':q.get('source'),'line':q.get('line')})
        key=re.sub(r'\s+',' ',q.get('q','')).strip().casefold()
        if key in seen: errors.append({'id':q['id'],'reason':f'Trùng câu hỏi với {seen[key]}','source':q.get('source'),'line':q.get('line')})
        else:seen[key]=q['id']
        conf=float(q.get('confidence',0) or 0)
        if q.get('answer') and conf<0.8:
            q['verification']={'status':'UNSURE','confidence':conf,'sources':q.get('verification',{}).get('sources',[]),'method':q.get('verification',{}).get('method','unknown')}; q['_unsure']=True; yellow.append(q)
        if not q.get('answer') or not q.get('verified'): missing.append(q)
    data['supervisor']={'errors':len(errors),'yellow':len(yellow),'missing':len(missing)}
    (s/'questions.json').write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    (s/'supervisor-report.json').write_text(json.dumps({'subject':subject,'errors':errors,'yellow':[q['id'] for q in yellow],'missing':[q['id'] for q in missing]},ensure_ascii=False,indent=2),encoding='utf-8')
    return {'errors':len(errors),'yellow':len(yellow),'missing':len(missing)}
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else '.',sys.argv[2] if len(sys.argv)>2 else 'default')
