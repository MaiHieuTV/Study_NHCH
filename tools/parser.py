"""StudyHub parser.
Reads PDF/DOCX/TXT/MD and emits a normalized question-bank JSON.
Dependencies for Actions: pypdf, python-docx.
The parser intentionally does not invent answers when the source has none.
"""
import re, json, sys
from pathlib import Path

def read_text(path):
    ext=path.suffix.lower()
    if ext==".pdf":
        from pypdf import PdfReader
        return "\n".join(p.extract_text() or "" for p in PdfReader(str(path)).pages)
    if ext==".docx":
        from docx import Document
        d=Document(str(path))
        return "\n".join(p.text for p in d.paragraphs)
    return path.read_text(encoding="utf-8", errors="ignore")

def detect_subject(text, folder):
    t=text.lower()+" "+folder.lower()
    keys={"triet-hoc-mac-lenin":["triết","mac-lenin","mác-lênin","duy vật"],
          "vat-ly":["vật lý","vat ly","động lượng","điện trường","newton"],
          "tieng-trung":["tiếng trung","中文","hán ngữ","pinyin"]}
    return max(keys, key=lambda k:sum(v in t for v in keys[k])) if any(v in t for v in keys[max(keys,key=lambda k:len(keys[k]))]) else folder

def parse_questions(text):
    # Flexible parser for common Vietnamese MCQ layouts.
    pat=re.compile(r"(?m)^\s*Câu\s*(\d+)\s*[\.:]?\s*(.*?)(?=^\s*Câu\s*\d+\s*[\.:]?|\Z)",re.S)
    out=[]
    for m in pat.finditer(text):
        block=m.group(2).strip()
        opts=re.findall(r"(?m)^\s*([A-H])[\.\):]\s*(.+?)(?=^\s*[A-H][\.\):]|\Z)",block,re.S)
        clean=re.sub(r"(?m)^\s*[A-H][\.\):]\s*.+?(?=\s*[A-H][\.\):]|\Z)","",block).strip()
        out.append({"id":f"q-{m.group(1)}","question":clean,"options":{k:v.strip() for k,v in opts},"answer":None,
                    "chapter":"Chưa xác định","type":"Chưa phân loại","level":None,
                    "verification":{"status":"UNVERIFIED","confidence":0,"sources":[]}})
    return out

def main(src, out):
    files=[p for p in Path(src).rglob("*") if p.suffix.lower() in {".pdf",".docx",".txt",".md"}]
    allq=[]
    for f in files:
        try: allq += parse_questions(read_text(f))
        except Exception as e: print("WARN",f,e)
    Path(out).parent.mkdir(parents=True,exist_ok=True)
    json.dump({"version":1,"questions":allq},open(out,"w",encoding="utf8"),ensure_ascii=False,indent=2)
    print(f"generated {len(allq)} questions -> {out}")

if __name__=="__main__":
    main(sys.argv[1],sys.argv[2])
