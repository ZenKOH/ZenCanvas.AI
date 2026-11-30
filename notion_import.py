"""Bounded Notion ZIP inspection, never extracts paths or executes content."""
import argparse, hashlib, json, stat, zipfile
from pathlib import PurePosixPath,Path
from datetime import datetime,timezone
LIMIT=50_000_000
def read_archive(path):
    records=[];manifest=[];seen=set();total=0
    with zipfile.ZipFile(path) as z:
        infos=z.infolist()
        if len(infos)>5000: raise ValueError("too many archive entries")
        for info in infos:
            name=info.filename;p=PurePosixPath(name)
            if "\\" in name or p.is_absolute() or ".." in p.parts or ":" in name or stat.S_ISLNK(info.external_attr>>16): raise ValueError("unsafe path")
            if info.is_dir(): continue
            normalized=p.as_posix().casefold()
            if normalized in seen: raise ValueError("duplicate path")
            seen.add(normalized);total+=info.file_size
            if total>LIMIT or info.file_size>10_000_000 or info.file_size>max(1,info.compress_size)*1000: raise ValueError("archive limits exceeded")
            with z.open(info) as f: b=f.read(info.file_size+1)
            if len(b)!=info.file_size: raise ValueError("archive size mismatch")
            ext=p.suffix.lower()
            manifest.append({"path":name,"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"imported":ext in (".md",".markdown",".csv")})
            if ext not in (".md",".markdown",".csv"): continue
            body=b.decode("utf-8-sig")
            if len(body)>500000 or len(records)>=2000: raise ValueError("record limits exceeded")
            records.append({"id":hashlib.sha256(name.encode()).hexdigest(),"kind":"document","title":p.stem[:500],"body":body,"status":"draft","source":("Notion archive: "+name)[:4000],"updated":datetime.now(timezone.utc).isoformat(),"links":[]})
    return {"version":1,"items":records,"nodes":[],"edges":[]},manifest
def main():
    p=argparse.ArgumentParser();p.add_argument("archive");p.add_argument("output");a=p.parse_args()
    workspace,manifest=read_archive(a.archive)
    with Path(a.output).open("x",encoding="utf-8") as f: json.dump(workspace,f,ensure_ascii=False,indent=2)
    with Path(a.output+".manifest.json").open("x",encoding="utf-8") as f: json.dump(manifest,f,ensure_ascii=False,indent=2)
if __name__=="__main__":main()
