"""Offline MiniLM inference. Only setup downloads public model files; retrieval is local."""
import argparse, hashlib, json, math, os, re, time
from collections import Counter
from pathlib import Path
from mcp_reader import load_snapshot
MODEL="sentence-transformers/all-MiniLM-L6-v2"
REV="c9745ed1d9f207416be6d2e6f8de32d1f16199bf"
FILES=("tokenizer.json","onnx/model.onnx")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda:f.read(1<<20),b""):h.update(b)
    return h.hexdigest()
def setup(directory):
    from huggingface_hub import snapshot_download
    p=Path(directory);p.mkdir(parents=True,exist_ok=True)
    snapshot_download(MODEL,revision=REV,allow_patterns=list(FILES),local_dir=p)
    (p/"zen-manifest.json").write_text(json.dumps({"model":MODEL,"revision":REV,"files":{f:sha(p/f) for f in FILES}},indent=2))
class Encoder:
    def __init__(self,directory):
        import numpy as np, onnxruntime as ort
        from tokenizers import Tokenizer
        self.np=np;p=Path(directory);m=json.loads((p/"zen-manifest.json").read_text())
        if m.get("model")!=MODEL or m.get("revision")!=REV or set(m.get("files",{}))!=set(FILES):raise ValueError("model manifest mismatch")
        for f in FILES:
            if sha(p/f)!=m["files"][f]:raise ValueError("model file integrity mismatch")
        self.tok=Tokenizer.from_file(str(p/"tokenizer.json"));self.tok.enable_truncation(max_length=256);self.tok.enable_padding(pad_id=0,pad_token="[PAD]")
        opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
        self.model=ort.InferenceSession(str(p/"onnx/model.onnx"),sess_options=opt,providers=["CPUExecutionProvider"])
    def encode(self,texts):
        np=self.np;result=[]
        for i in range(0,len(texts),32):
            e=self.tok.encode_batch(texts[i:i+32]);mask=np.array([x.attention_mask for x in e],dtype=np.int64)
            all_inputs={"input_ids":np.array([x.ids for x in e],dtype=np.int64),"attention_mask":mask,"token_type_ids":np.array([x.type_ids for x in e],dtype=np.int64)}
            raw=self.model.run(None,{v.name:all_inputs[v.name] for v in self.model.get_inputs()})[0]
            if raw.ndim!=3:raise ValueError("unexpected embedding output")
            pooled=(raw*mask[:,:,None]).sum(1)/np.maximum(mask.sum(1)[:,None],1)
            result.extend(pooled/np.maximum(np.linalg.norm(pooled,axis=1,keepdims=True),1e-12))
        return np.asarray(result,dtype=np.float32)
def words(x):return re.findall(r"\w+",x.lower())
def bm25(rows,q):
    docs=[Counter(words(r["title"]+" "+r["body"])) for r in rows];N=len(docs);avg=max(1,sum(map(lambda d:sum(d.values()),docs))/max(1,N))
    query=set(words(q));df={w:sum(w in d for d in docs) for w in query}
    def score(d):
        length=sum(d.values())
        return sum(math.log(1+(N-df[w]+.5)/(df[w]+.5))*d[w]*2.2/(d[w]+1.2*(.25+.75*length/avg)) for w in query if d[w])
    return sorted([(r["id"],score(d)) for r,d in zip(rows,docs)],key=lambda a:(-a[1],a[0]))
def overlap(rows,q):
    t=set(words(q))
    return sorted([(r["id"],len(t&set(words(r["title"]+" "+r["body"])))) for r in rows],key=lambda a:(-a[1],a[0]))
class Index:
    def __init__(self,rows,encoder):
        self.rows=rows;self.encoder=encoder;self.ids=[];texts=[]
        for r in rows:
            body=r["body"]
            chunks=[body[i:i+600] for i in range(0,len(body),500)] or [""]
            for chunk in chunks:
                texts.append(r["title"][:200]+" "+chunk);self.ids.append(r["id"])
            if len(texts)>5000:raise ValueError("chunk limit exceeded; select fewer records")
        self.vectors=encoder.encode(texts)
    def rank(self,q):
        if not isinstance(q,str) or not q.strip() or len(q)>2000:raise ValueError("invalid query")
        v=self.encoder.encode([q])[0];scores={}
        for ident,val in zip(self.ids,self.vectors@v):scores[ident]=max(scores.get(ident,-1),float(val))
        return sorted(scores.items(),key=lambda a:(-a[1],a[0]))
def fuse(a,b):
    scores=Counter()
    for ranking in (a,b):
        for i,(ident,score) in enumerate(ranking):
            if ranking is a and score<=0:continue
            scores[ident]+=1/(60+i+1)
    return sorted(scores.items(),key=lambda a:(-a[1],a[0]))
def main():
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--setup",action="store_true");p.add_argument("--snapshot");p.add_argument("--query");p.add_argument("--approve-read-only",action="store_true");a=p.parse_args()
    if a.setup:setup(a.model_dir);return
    if not a.approve_read_only or not a.snapshot or not a.query:p.error("explicit snapshot, query and read-only approval required")
    rows=load_snapshot(a.snapshot);idx=Index(rows,Encoder(a.model_dir));rank=fuse(bm25(rows,a.query),idx.rank(a.query));lookup={r["id"]:r for r in rows}
    print(json.dumps([{"id":i,"score":s,"title":lookup[i]["title"],"source":lookup[i]["source"],"excerpt":lookup[i]["body"][:500]} for i,s in rank[:10]],ensure_ascii=False,indent=2))
if __name__=="__main__":main()
