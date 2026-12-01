"""Worker Agent: parse question-bank sources and extract embedded images."""
from pathlib import Path
import json, re, hashlib, shutil, csv

SUPPORTED={'.xlsx','.xls','.csv','.docx','.pdf','.txt','.md','.json'}

def slug(s):
    s=s.strip().lower(); s=re.sub(r'[^\w\s-]','',s,flags=re.UNICODE); return re.sub(r'[-\s]+','-',s).strip('-')

def classify(q):
    text=(q.get('q','')+' '+' '.join(q.get('opts',[]))).lower()
    calc=bool(re.search(r'\b(tính|calculate|giá trị|vận tốc|gia tốc|khối lượng|công suất|phương trình|\d+\s*[+\-*/=]\s*\d+)\b',text))
    if q.get('type') in ('Tính toán','Lý thuyết'): calc=q['type']=='Tính toán'
    q['type']='Tính toán' if calc else 'Lý thuyết'
    if q.get('level') not in (1,2,3):
        # Conservative heuristic; model/manager may refine later.
        q['level']=3 if calc and len(text)>220 else (2 if len(text)>120 else 1)
    return q

def parse_xlsx(path):
    from openpyxl import load_workbook
    wb=load_workbook(path,data_only=True)
    out=[]
    for ws in wb.worksheets:
        headers=[str(c.value or '').strip().lower() for c in ws[1]]
        aliases={'question':['question','câu hỏi','cau hoi','q'], 'a':['a','đáp án a','option a'], 'b':['b','đáp án b','option b'], 'c':['c','đáp án c','option c'], 'd':['d','đáp án d','option d'], 'answer':['answer','đáp án','dap an','correct'], 'chapter':['chapter','chương','chuong'], 'type':['type','dạng bài','dang bai'], 'level':['level','mức độ','muc do'], 'solution':['solution','lời giải','loi giai']}
        idx={}
        for key,vals in aliases.items():
            for i,h in enumerate(headers):
                if h in vals: idx[key]=i; break
        if 'question' not in idx: continue
        for r,row in enumerate(ws.iter_rows(min_row=2,values_only=True),2):
            q=str(row[idx['question']] or '').strip()
            if not q: continue
            opts=[str(row[idx[k]] or '').strip() for k in ('a','b','c','d') if k in idx and str(row[idx[k]] or '').strip()]
            item={'id':f'{path.stem}-{r}','q':q,'opts':opts,'source':str(path.as_posix()),'line':r,'chapter':str(row[idx['chapter']] or 'Chưa xác định').strip() if 'chapter' in idx else 'Chưa xác định'}
            if 'answer' in idx and str(row[idx['answer']] or '').strip(): item['answer']=str(row[idx['answer']]).strip().lower()[:1]
            if 'type' in idx and str(row[idx['type']] or '').strip(): item['type']=str(row[idx['type']]).strip()
            if 'level' in idx:
                try:item['level']=int(row[idx['level']])
                except:pass
            if 'solution' in idx and str(row[idx['solution']] or '').strip(): item['solution']=str(row[idx['solution']]).strip()
            out.append(classify(item))
    return out

def parse_csv(path):
    import csv
    with path.open('r',encoding='utf-8-sig',errors='ignore',newline='') as f:
        rows=list(csv.DictReader(f))
    out=[]
    for i,r in enumerate(rows,2):
        low={str(k).strip().lower():v for k,v in r.items()}
        q=(low.get('question') or low.get('câu hỏi') or low.get('q') or '').strip()
        if not q: continue
        opts=[(low.get(k) or '').strip() for k in ('a','b','c','d') if (low.get(k) or '').strip()]
        item={'id':f'{path.stem}-{i}','q':q,'opts':opts,'source':str(path.as_posix()),'line':i,'chapter':(low.get('chapter') or low.get('chương') or 'Chưa xác định').strip()}
        a=(low.get('answer') or low.get('đáp án') or '').strip().lower()
        if a:item['answer']=a[:1]
        if low.get('type'):item['type']=low['type'].strip()
        if low.get('level'):
            try:item['level']=int(low['level'])
            except:pass
        if low.get('solution'):item['solution']=low['solution'].strip()
        out.append(classify(item))
    return out

def copy_docx_images(path, dest):
    from zipfile import ZipFile
    n=0
    with ZipFile(path) as z:
        for name in z.namelist():
            if name.startswith('word/media/') and not name.endswith('/'):
                target=dest/(f'{n+1:03d}-'+Path(name).name); target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(z.read(name)); n+=1
    return n

def copy_pdf_images(path,dest):
    from pypdf import PdfReader
    n=0; reader=PdfReader(str(path))
    for pi,page in enumerate(reader.pages,1):
        for ii,img in enumerate(getattr(page,'images',[]) or [],1):
            target=dest/f'p{pi:03d}-{ii:02d}-{img.name}'; target.parent.mkdir(parents=True,exist_ok=True); target.write_bytes(img.data); n+=1
    return n

def parse_generic(path):
    from parser import parse_file
    return parse_file(path)

def main(root, subject):
    root=Path(root); s=root/'subjects'/subject; src=s/'sources'; src.mkdir(parents=True,exist_ok=True); images=s/'images'; images.mkdir(parents=True,exist_ok=True)
    questions=[]; errors=[]; files=[]
    for f in sorted(src.rglob('*')):
        if not f.is_file() or f.suffix.lower() not in SUPPORTED: continue
        files.append(str(f.relative_to(root).as_posix()))
        try:
            parsed=parse_xlsx(f) if f.suffix.lower()=='.xlsx' else parse_csv(f) if f.suffix.lower()=='.csv' else parse_generic(f)
            for q in parsed:
                q['subject']=subject; q.setdefault('source',str(f.relative_to(root).as_posix())); q.setdefault('line',q.get('_num','')); classify(q)
            questions.extend(parsed)
            if f.suffix.lower()=='.docx': copy_docx_images(f,images/f.stem)
            elif f.suffix.lower()=='.pdf': copy_pdf_images(f,images/f.stem)
        except Exception as e:
            errors.append({'source':str(f.relative_to(root)),'error':str(e)})
    # de-duplicate exact normalized question text
    seen={}; dup=[]
    for q in questions:
        key=re.sub(r'\s+',' ',q.get('q','')).strip().casefold()
        if key in seen: dup.append({'id':q['id'],'duplicate_of':seen[key],'question':q['q'],'source':q['source']})
        else: seen[key]=q['id']
    for q in questions:
        q['id']=hashlib.sha1(f"{subject}|{q.get('source')}|{q.get('line')}|{q.get('q')}".encode('utf-8')).hexdigest()[:16]
        if str(q.get('answer') or '').lower()[:1] in 'abcd':
            q['answer']=str(q.get('answer')).lower()[:1]
            q['verified']=True; q.setdefault('confidence',0.95); q.setdefault('verification',{'status':'VERIFIED','confidence':q['confidence'],'sources':[q['source']],'method':'file'})
        else:
            q['verified']=False; q['verification']={'status':'UNVERIFIED','confidence':0,'sources':[],'method':'missing'}
    data={'version':6,'subject':subject,'questions':questions,'files':files,'errors':errors,'duplicates':dup,'image_dir':str(images.relative_to(root).as_posix())}
    out=root/'assets'/'agent-worker.json'; out.parent.mkdir(parents=True,exist_ok=True); out.write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding='utf-8')
    return data
if __name__=='__main__':
    import sys
    main(sys.argv[1] if len(sys.argv)>1 else '.',sys.argv[2] if len(sys.argv)>2 else 'default')
