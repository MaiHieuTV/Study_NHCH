"""Reporter Agent: produce final run report and keep 10 newest logs."""
from pathlib import Path
from datetime import datetime,timezone,timedelta
import json,sys

def main(root,subject):
    root=Path(root); s=root/'subjects'/subject
    w=json.loads((root/'assets/agent-worker.json').read_text()); m=json.loads((root/'assets/agent-manager.json').read_text()); sv=json.loads((s/'supervisor-report.json').read_text())
    tz=timezone(timedelta(hours=7)); now=datetime.now(tz); stamp=now.strftime('%Y-%m-%d %I:%M:%S %p (UTC+7)')
    report={'timestamp':stamp,'subject':subject,'status':'completed','total':w['questions'].__len__(),'valid':len(w['questions'])-len(sv['errors']),'missing_answers':len(sv['missing']),'yellow':len(sv['yellow']),'errors':len(sv['errors']),'sources':{'File gốc':sum(q.get('verification',{}).get('method') in ('file','self_contained_key') for q in w['questions']),'Nhập thủ công':sum(q.get('verification',{}).get('method')=='manual' for q in w['questions']),'Tự tìm kiếm':sum(q.get('verification',{}).get('method')=='search' for q in w['questions']),'Nguồn mạng':sum(bool(q.get('verification',{}).get('sources')) and q.get('verification',{}).get('method') not in ('file','self_contained_key','manual') for q in w['questions'])},'log':f'{stamp} - [Agent run {subject}: {len(w["questions"])} câu, {len(sv["missing"])} thiếu đáp án, {len(sv["yellow"])} chưa chắc, {len(sv["errors"])} lỗi]'}
    (root/'assets'/'agent-report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    logdir=root/'logs';logdir.mkdir(exist_ok=True); (logdir/(now.strftime('%Y%m%d-%H%M%S')+'.json')).write_text(json.dumps(report,ensure_ascii=False,indent=2),encoding='utf-8')
    logs=sorted(logdir.glob('*.json'),key=lambda p:p.stat().st_mtime,reverse=True)
    for old in logs[10:]: old.unlink()
    return report
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else '.',sys.argv[2] if len(sys.argv)>2 else 'default')
