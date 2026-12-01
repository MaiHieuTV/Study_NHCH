"""Reporter Agent: publish a compact machine-readable report for the web."""
from pathlib import Path
import sys,json
ROOT=Path(sys.argv[1]) if len(sys.argv)>1 else Path('.')
sys.path.insert(0,str(ROOT/'tools/agents')); from common import write_json,now_log,log_line

def main():
    m=json.loads((ROOT/'assets/agent-manager.json').read_text(encoding='utf-8')); s=json.loads((ROOT/'assets/agent-supervisor.json').read_text(encoding='utf-8')); qs=m['questions']
    counts={'total':len(qs),'verified':sum(1 for q in qs if q.get('verification',{}).get('status')=='VERIFIED'),'manual':sum(1 for q in qs if q.get('verification',{}).get('status')=='MANUAL'),'unsure':sum(1 for q in qs if q.get('verification',{}).get('status')=='UNSURE'),'missing':sum(1 for q in qs if not q.get('answer'))}
    sources={}
    for q in qs:
        method=q.get('verification',{}).get('method') or 'missing'; sources[method]=sources.get(method,0)+1
    report={'version':1,'agent':'reporter','timestamp':now_log(),'counts':counts,'sources':sources,'issues':s['issue_count'],'status':'OK' if not s['issues'] else 'REVIEW_REQUIRED'}
    write_json(ROOT/'assets/agent-report.json',report)
    (ROOT/'assets/agent-run.log').open('a',encoding='utf-8').write(log_line(f'Reporter: {counts}, issues={s["issue_count"]}')+'\n')
if __name__=='__main__':main()
