"""Pinned local NLI cross-encoder. No network during inference."""
import argparse,json
from pathlib import Path
from semantic_retrieval import sha
MODEL="cross-encoder/nli-MiniLM2-L6-H768"
REV="9aa22b250d25a10ac39ab4a6b2bc28213507cb0c"
FILES=("tokenizer.json","config.json","onnx/model.onnx")
def setup(directory):
    from huggingface_hub import snapshot_download
    p=Path(directory);p.mkdir(parents=True,exist_ok=True)
    snapshot_download(MODEL,revision=REV,allow_patterns=list(FILES),local_dir=p)
    (p/"manifest.json").write_text(json.dumps({"model":MODEL,"revision":REV,"files":{f:sha(p/f) for f in FILES}},indent=2))
class NLI:
    def __init__(self,directory):
        import numpy as np,onnxruntime as ort
        from tokenizers import Tokenizer
        self.np=np;p=Path(directory);m=json.loads((p/"manifest.json").read_text())
        if m.get("model")!=MODEL or m.get("revision")!=REV or set(m.get("files",{}))!=set(FILES):raise ValueError("manifest mismatch")
        for f in FILES:
            if sha(p/f)!=m["files"][f]:raise ValueError("model file altered")
        labels=json.loads((p/"config.json").read_text())["id2label"]
        self.labels=[labels[str(i)].lower() for i in range(3)]
        if set(self.labels)!={"entailment","neutral","contradiction"}:raise ValueError("unexpected labels")
        self.tok=Tokenizer.from_file(str(p/"tokenizer.json"));self.tok.enable_truncation(max_length=256);self.tok.enable_padding(pad_id=1,pad_token="<pad>")
        opt=ort.SessionOptions();opt.intra_op_num_threads=2;opt.inter_op_num_threads=1
        self.model=ort.InferenceSession(str(p/"onnx/model.onnx"),sess_options=opt,providers=["CPUExecutionProvider"])
    def predict(self,pairs):
        np=self.np;out=[]
        for i in range(0,len(pairs),16):
            e=self.tok.encode_batch(pairs[i:i+16]);inputs={"input_ids":np.array([x.ids for x in e],dtype=np.int64),"attention_mask":np.array([x.attention_mask for x in e],dtype=np.int64),"token_type_ids":np.array([x.type_ids for x in e],dtype=np.int64)}
            logits=self.model.run(None,{x.name:inputs[x.name] for x in self.model.get_inputs()})[0]
            if logits.shape!=(len(e),3) or not np.isfinite(logits).all():raise ValueError("invalid NLI output")
            prob=np.exp(logits-logits.max(axis=1,keepdims=True));prob/=prob.sum(axis=1,keepdims=True)
            out.extend(dict(zip(self.labels,map(float,r))) for r in prob)
        return out
if __name__=="__main__":
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--setup",action="store_true");a=p.parse_args()
    if a.setup:setup(a.model_dir)
    else:print(json.dumps(NLI(a.model_dir).predict([("The cat is sleeping.","The cat is asleep."),("The cat is sleeping.","The cat is awake.")])))
