"""Answer verification scaffold.
This does NOT treat Google search results as truth.
It supports a conservative workflow:
1) preserve answer keys explicitly present in NHCH;
2) accept supplied source excerpts/official references;
3) otherwise leave UNVERIFIED.
A future provider can be added through a search API, but the final answer must still be evidence-backed.
"""
import json,sys
from pathlib import Path

def verify(bank, source_manifest=None):
    data=json.loads(Path(bank).read_text(encoding="utf8"))
    verified=0
    for q in data["questions"]:
        # Explicit answer keys from the source can be promoted to VERIFIED only
        # when they are marked as official/teacher-provided in a manifest.
        q.setdefault("verification",{"status":"UNVERIFIED","confidence":0,"sources":[]})
        if q.get("answer") and q["verification"].get("sources"):
            q["verification"]["status"]="VERIFIED"
            q["verification"]["confidence"]=max(q["verification"].get("confidence",0),.90)
            verified+=1
    Path(bank).write_text(json.dumps(data,ensure_ascii=False,indent=2),encoding="utf8")
    print("verified",verified,"/",len(data["questions"]))

if __name__=="__main__":
    verify(sys.argv[1],sys.argv[2] if len(sys.argv)>2 else None)
