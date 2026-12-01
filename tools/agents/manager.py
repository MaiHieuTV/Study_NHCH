"""Manager Agent: merge worker output with stored answers and prepare queues."""
from pathlib import Path
import sys,json,re
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
sys.path.insert(0,str(ROOT/'tools/agents')); from common import write_json, norm, now_log, log_line

def load(p,default):
    try:return json.loads(p.read_text(encoding='utf-8'))
    except:return default

def main():
    w=load(ROOT/'assets/agent-worker.json',{'questions':[]}); manual=load(ROOT/'answers/manual-answers.json',{}); online=load(ROOT/'answers/online-answers.json',{'answers':{}})
    manual=manual.get('answers',manual) if isinstance(manual,dict) else {}; online=online.get('answers',{})
    qs=w.get('questions',[])
    for q in qs:
        a=manual.get(q['id']) or online.get(q['id'],{}).get('answer')
        if a and a.lower() in [chr(97+i) for i in range(len(q.get('opts',[])))]:
            src='manual' if q['id'] in manual else 'web'
            q['answer']=a.lower(); q['verified']=True; q['verification']={'status':'MANUAL' if src=='manual' else 'VERIFIED','confidence':1.0 if src=='manual' else online[q['id']].get('confidence',.85),'sources':online[q['id']].get('sources',[]) if src=='web' else ['answers/manual-answers.json'],'method':src}
        else:
            q.setdefault('verification',{'status':'UNVERIFIED','confidence':0,'sources':[],'method':None})
    by={}
    for q in qs: by.setdefault(q['subject'],[]).append(q)
    for sid,items in by.items():
        d=ROOT/'subjects'/sid; missing=[{'id':q['id'],'chapter':q.get('chapter'),'question':q.get('q'),'source':q.get('source')} for q in items if not q.get('answer')]
        write_json(d/'missing-answers.json',{'subject':sid,'count':len(missing),'status':'NEEDS_MANUAL_INPUT' if missing else 'COMPLETE','questions':missing})
    write_json(ROOT/'assets/agent-manager.json',{'agent':'manager','timestamp':now_log(),'questions':qs,'batches':{k:len(v) for k,v in by.items()}})
    (ROOT/'assets/agent-run.log').open('a',encoding='utf-8').write(log_line(f'Manager: {len(qs)} câu, {sum(1 for q in qs if not q.get("answer"))} thiếu đáp án')+'\n')
if __name__=='__main__':main()
