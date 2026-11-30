"""Frozen diagnostic benchmark: no tuning, preserve every per-query ranking."""
import argparse,json,math,time,statistics,sys
from pathlib import Path
from semantic_retrieval import Encoder,Index,bm25,overlap,fuse
def metrics(ranked,relevant,k=3):
    rel=set(relevant)
    if not rel:return None
    hits=[int(i in rel) for i,_ in ranked[:k]]
    dcg=sum(v/math.log2(j+2) for j,v in enumerate(hits))
    ideal=sum(1/math.log2(j+2) for j in range(min(k,len(rel))))
    return {"recall3":sum(hits)/len(rel),"mrr3":next((1/(j+1) for j,v in enumerate(hits) if v),0),"ndcg3":dcg/ideal,"top1":int(bool(hits) and hits[0])}
def main():
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    f=json.loads(Path("benchmarks/retrieval-fixture.json").read_text());rows=f["records"];t=time.perf_counter();idx=Index(rows,Encoder(a.model_dir));setup_ms=(time.perf_counter()-t)*1000
    report={"fixture":f["description"],"model_setup_ms":setup_ms,"results":[],"summary":{}}
    for q in f["queries"]:
        t=time.perf_counter();dense=idx.rank(q["query"]);elapsed=(time.perf_counter()-t)*1000
        lexical=bm25(rows,q["query"]);ranks={"overlap":overlap(rows,q["query"]),"bm25":lexical,"dense":dense,"rrf":fuse(lexical,dense)}
        report["results"].append({"id":q["id"],"query":q["query"],"relevant":q["relevant"],"dense_ms":elapsed,"ranks":ranks,"metrics":{n:metrics(r,q["relevant"]) for n,r in ranks.items()}})
    for n in ("overlap","bm25","dense","rrf"):
        valid=[r["metrics"][n] for r in report["results"] if r["relevant"]]
        report["summary"][n]={k:statistics.mean(x[k] for x in valid) for k in valid[0]}
        report["summary"][n]["unanswerable_top_score"]=[{"id":r["id"],"score":r["ranks"][n][0][1]} for r in report["results"] if not r["relevant"]]
    report["dense_query_median_ms"]=statistics.median(r["dense_ms"] for r in report["results"])
    Path(a.output).write_text(json.dumps(report,indent=2,ensure_ascii=False))
    print(json.dumps({"summary":report["summary"],"model_setup_ms":setup_ms,"dense_query_median_ms":report["dense_query_median_ms"],"cases":len(report["results"])}))
    # Negative results are reported, not converted into success criteria.
    assert len(report["results"])==20
if __name__=="__main__":main()
