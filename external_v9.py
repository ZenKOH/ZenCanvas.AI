"""External published-corpus replay and transfer, no threshold tuning on evaluation."""
import argparse,json,time,hashlib
from pathlib import Path
from external_v8 import REV,FILE,GRID,baseline,metrics
from semantic_retrieval import sha
from nli_v7 import NLI
MODEL="cross-encoder/nli-deberta-v3-small"
REV_D="98f45e15fc3e6c918f51a7e858cda1139cbc9e59"
SNLI="a3e210cb0c45836fc2a7ba0742e0ecf0ed233c75"
SNFILE="plain_text/validation-00000-of-00001.parquet"
FILES=("tokenizer.json","config.json","onnx/model.onnx")
def setup(root):
    from huggingface_hub import snapshot_download,hf_hub_download
    d=root/"deberta";d.mkdir(parents=True,exist_ok=True)
    snapshot_download(MODEL,revision=REV_D,allow_patterns=list(FILES),local_dir=d)
    (d/"manifest.json").write_text(json.dumps({"revision":REV_D,"files":{f:sha(d/f) for f in FILES}}))
    hf_hub_download("nyu-mll/glue",FILE,repo_type="dataset",revision=REV,local_dir=root/"rte")
    hf_hub_download("stanfordnlp/snli",SNFILE,repo_type="dataset",revision=SNLI,local_dir=root/"snli")
class Deberta(NLI):
    def __init__(self,d):
        import numpy as np,onnxruntime as ort
        from tokenizers import Tokenizer
        self.np=np;m=json.loads((d/"manifest.json").read_text())
        if m["revision"]!=REV_D or set(m["files"])!=set(FILES) or any(sha(d/f)!=m["files"][f] for f in FILES):raise ValueError("model manifest")
        config=json.loads((d/"config.json").read_text());self.labels=[config["id2label"][str(i)].lower() for i in range(3)]
        if set(self.labels)!={"entailment","contradiction","neutral"}:raise ValueError("labels")
        self.tok=Tokenizer.from_file(str(d/"tokenizer.json"));self.tok.enable_truncation(max_length=256);self.tok.enable_padding(pad_id=config["pad_token_id"],pad_token="[PAD]")
        opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
        self.model=ort.InferenceSession(str(d/"onnx/model.onnx"),sess_options=opt,providers=["CPUExecutionProvider"])
def select(rows,name):
    good=[]
    for t in GRID:
        m=metrics(rows,name,t)
        if m["accepted"]>=10 and m["risk_wilson95"][1]<=.20:good.append((m["correct"],-m["wrong"],t))
    return max(good)[2] if good else 1.01
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--minilm",required=True);p.add_argument("--setup",action="store_true");a=p.parse_args();root=Path(a.root)
    if a.setup:setup(root);return
    import pyarrow.parquet as pq
    rpath=root/"rte"/FILE;spath=root/"snli"/SNFILE
    rte=pq.read_table(rpath).to_pylist()
    assert len(rte)==277
    rte.sort(key=lambda r:hashlib.sha256(str(r["idx"]).encode()).hexdigest())
    sn=[(i,r) for i,r in enumerate(pq.read_table(spath).to_pylist()) if r["label"] in (0,1,2)]
    sn.sort(key=lambda r:hashlib.sha256(str(r[0]).encode()).hexdigest());assert len(sn)>=500
    data={"rte":[(r["idx"],r["sentence1"],r["sentence2"],r["label"]==0) for r in rte],"snli":[(i,r["premise"],r["hypothesis"],r["label"]==0) for i,r in sn[:500]]}
    models={"minilm":NLI(a.minilm),"deberta":Deberta(root/"deberta")};results={};timing={}
    for name,rows in data.items():
        records=[{"idx":i,"gold":gold,"lexical":baseline(p,h)[0],"veto":baseline(p,h)[1]} for i,p,h,gold in rows]
        timing[name]={}
        for m,model in models.items():
            start=time.perf_counter();scores=model.predict([(p,h) for _,p,h,_ in rows]);timing[name][m]=time.perf_counter()-start
            for r,s in zip(records,scores):r[m]=s["entailment"]
        cut=100 if name=="rte" else 200;results[name]={"calibration":records[:cut],"heldout":records[cut:]}
    summary={}
    for src in data:
        for target in data:
            key=src+"->"+target;summary[key]={}
            for m in ("minilm","deberta","lexical","veto"):
                t=select(results[src]["calibration"],m);test=metrics(results[target]["heldout"],m,t)
                summary[key][m]={"threshold":t,"calibration":metrics(results[src]["calibration"],m,t),"heldout":test,"gate":test["correct"]>=20 and test["risk"] is not None and test["risk"]<=.2 and test["risk_wilson95"][1]<=.3,"curve":[{"threshold":v,**metrics(results[target]["heldout"],m,v)} for v in GRID]}
    out={"source_hashes":{"rte":sha(rpath),"snli":sha(spath)},"rows":results,"summary":summary,"timing_seconds":timing}
    Path("external-v9-results.json").write_text(json.dumps(out,indent=2))
    print("EXTERNAL9 "+json.dumps({"summary":{k:{m:{x:y for x,y in v.items() if x!="curve"} for m,v in r.items()} for k,r in summary.items()},"timing":timing}))
if __name__=="__main__":main()
