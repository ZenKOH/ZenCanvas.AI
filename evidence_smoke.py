"""Real-model evidence plumbing smoke test; not a relevance or sufficiency guarantee."""
import argparse,json
from pathlib import Path
from semantic_retrieval import Encoder
from evidence_v6 import retrieve,check_span,review
def main():
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--results",required=True);a=p.parse_args()
    fixture=json.loads(Path("benchmarks/evidential-fixture.json").read_text())
    rows=fixture["records"];encoder=Encoder(a.model_dir)
    policy=json.loads(Path(a.results).read_text())["summary"]["dense"]
    q=next(q["query"] for q in fixture["heldout"] if q["id"]=="h03")
    relations=[{"from":"c","to":"d","type":"contradicts"}]
    r=retrieve(rows,relations,q,encoder,policy["threshold"],policy["margin"])
    assert r["candidates"] and all(check_span(rows,c) for c in r["candidates"])
    assert r["conflicts"] and {c["id"] for c in r["candidates"]}>={"c","d"}
    assert not review(rows,r,"gait speed improved",r["candidates"][:1],"REVIEW CLAIM")["accepted"]
    print(json.dumps({"real_model_citations":len(r["candidates"]),"contradictions":r["conflicts"],"abstains":r["retrieval_abstains"],"review_denied":True}))
if __name__=="__main__":main()
