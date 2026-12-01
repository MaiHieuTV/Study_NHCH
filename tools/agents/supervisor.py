"""Supervisor Agent: validate integrity, duplicates and low-confidence answers."""
from pathlib import Path
import sys,json,re
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
sys.path.insert(0,str(ROOT/'tools/agents')); from common import write_json,norm,now_log,log_line

def main():
    p=ROOT/'assets/agent-manager.json'; data=json.loads(p.read_text(encoding='utf-8')); qs=data.get('questions',[]); issues=[]; seen={}
    for q in qs:
        opts=q.get('opts') or []
        if len(opts)<2: issues.append({'id':q['id'],'type':'MISSING_OPTIONS','severity':'RED'})
        key=norm(q.get('q'))
        if key and key in seen: issues.append({'id':q['id'],'type':'DUPLICATE','severity':'RED','with':seen[key]})
        else: seen[key]=q['id']
        v=q.get('verification',{}); c=float(v.get('confidence',0) or 0)
        if q.get('answer') and v.get('status')=='VERIFIED' and c<.70: q['verification']['status']='UNSURE'; q['_unsure']=True; issues.append({'id':q['id'],'type':'LOW_CONFIDENCE','severity':'YELLOW','confidence':c})
    # Keep only the newest 10 log files, while retaining a consolidated run log.
    logs=sorted((ROOT/'logs').glob('*.log'),key=lambda x:x.stat().st_mtime,reverse=True) if (ROOT/'logs').exists() else []
    for old in logs[10:]: old.unlink(missing_ok=True)
    write_json(ROOT/'assets/agent-supervisor.json',{'agent':'supervisor','timestamp':now_log(),'issues':issues,'issue_count':len(issues),'questions':qs})
    (ROOT/'assets/agent-run.log').open('a',encoding='utf-8').write(log_line(f'Supervisor: {len(issues)} cảnh báo/lỗi')+'\n')
    write_json(ROOT/'assets/unverified-report.json',{'count':sum(1 for q in qs if not q.get('answer')),'questions':[{'id':q['id'],'subject':q['subject'],'chapter':q.get('chapter'),'question':q.get('q'),'source':q.get('source')} for q in qs if not q.get('answer')]})
if __name__=='__main__':main()
